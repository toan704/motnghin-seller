import asyncio
import json
import time
from typing import Any, Dict, List, Optional, Tuple

from app.core import database as db

from .base import SupplierError
from .httpbase import HttpSupplier, as_int, items_of, pick

_CACHE: Dict[str, Dict[str, Tuple[float, List[Dict[str, Any]]]]] = {}  # khóa -> mã sản phẩm -> (lúc lấy, các gói)
_LOCKS: Dict[Any, asyncio.Lock] = {}
DEAD = ("canceled", "cancelled", "failed", "refunded", "rejected", "expired")


def _lines(d: Dict[str, Any]) -> List[str]:
    """Một phần giao có thể là một tài khoản, hoặc nhiều dòng tài khoản dồn vào một ô."""
    acc = [x.strip() for x in str(pick(d, "account", default="")).splitlines() if x.strip()]
    pw, more = str(pick(d, "password", default="")).strip(), " ".join(str(pick(d, "additional_info", default="")).split())
    if len(acc) > 1 and not pw:
        return acc
    one = "|".join(x for x in (" ".join(acc), pw, more) if x)
    return [one] if one else []


class Roboticvn(HttpSupplier):
    """Roboticvn Customer API v2 (D-300). Mỗi sản phẩm có nhiều gói; mã hàng ở đây là mã gói.

    API tạo đơn không nhận mã chống trùng, nên trước khi mua phải ghi lại các đơn đang có. Mất mạng giữa chừng thì tìm đơn mới xuất hiện
    để nhận lại, chỉ mua lần nữa khi chắc chắn bên đó không có đơn.
    """

    kind = "roboticvn"
    label = "Roboticvn"
    default_url = "https://api.roboticvn.com/api/v2"
    default_contact = "https://t.me/hiroboticvn_bot"
    auth_header = "x-api-key"
    ok_key = None
    host_rpm = 15  # 120 lượt mỗi phút, mà mỗi lần lấy hàng tốn khoảng 12 lượt
    BATCH = 10
    SURE = 90  # quá bằng này giây mà bên đó không có đơn thì coi như lệnh mua chưa tới nơi

    # ---------- lấy hàng ----------
    async def _titles(self) -> Dict[str, str]:
        out: Dict[str, str] = {}
        for off in range(0, 2000, 100):
            d = await self.req("GET", "/products", params={"limit": 100, "offset": off, "locale": "vi-VN"})
            rows = items_of(d, "data")
            if not rows and not isinstance(pick(d, "data"), list):
                raise self.shape_error("danh sách sản phẩm", d)
            out.update({str(p["id"]): str(pick(p, "title", default=p["id"])).strip() for p in rows if isinstance(p, dict) and p.get("id")})
            if len(rows) < 100:
                break
        return out

    async def _detail(self, pid: str, title: str) -> List[Dict[str, Any]]:
        d = pick(await self.req("GET", f"/products/{pid}", params={"locale": "vi-VN"}), "data", default={})
        out = []
        for v in pick(d, "variants", default=[]) or []:
            cost = as_int(pick(pick(v, "prices", default={}), "vnd", default=0))
            if not v.get("id") or cost <= 0:
                continue  # gói không bán bằng tiền Việt
            name, n, hand = str(pick(v, "title", default="")).strip(), as_int(pick(v, "available_quantity", default=0)), bool(v.get("manual_upgrade"))
            it = {
                "code": str(v["id"]),
                "ext_id": pid,
                "title": title if not name or name.lower() in title.lower() or name.lower().startswith("default") else f"{title} {name}",
                "cost": cost,
                "stock": 0 if v.get("in_stock") is False else n if n > 0 else 999 if hand else 0,
            }
            if hand:
                it["need"] = {"acc": 1}
            out.append(it)
        return out

    async def list_products(self) -> List[Dict[str, Any]]:
        names, now = await self._titles(), time.time()
        have = _CACHE.setdefault(self.api_key, {})
        for gone in set(have) - set(names):
            del have[gone]
        sid = int(self.row.get("id") or 0)
        used = {r["e"] for r in db.q("SELECT DISTINCT i.ext_id e FROM supplier_items i JOIN product_sources s ON s.item_id=i.id WHERE i.supplier_id=?", (sid,))} if sid else set()
        old = sorted(have, key=lambda p: have[p][0])
        first = [p for p in old if p in used][: self.BATCH - 2]  # hàng đang bán được xem lại mỗi lượt, hàng khác xoay vòng
        turn = first + [p for p in old if p not in first][: self.BATCH - len(first)]
        fresh, gate = [p for p in names if p not in have], asyncio.Semaphore(5)

        async def one(p: str) -> None:
            async with gate:
                try:
                    have[p] = (time.time(), await self._detail(p, names[p]))
                except SupplierError as e:
                    if e.kind == "notfound":
                        have[p] = (now, [])
                    elif p not in have:
                        raise

        for i in range(0, len(fresh), 90):
            if i:
                await asyncio.sleep(61)
            await asyncio.gather(*(one(p) for p in fresh[i : i + 90]))
        await asyncio.gather(*(one(p) for p in turn))
        return [x for p in names for x in have[p][1]]

    async def balance(self) -> int:
        d = await self.req("GET", "/wallet/balance")
        return as_int(pick(pick(d, "data", default={}), "vnd", default=0))

    # ---------- mua hàng ----------
    async def _recent(self) -> List[Dict[str, Any]]:
        d = await self.req("GET", "/orders", params={"limit": 50, "offset": 0})
        rows = [x for x in items_of(d, "data") if isinstance(x, dict) and x.get("id")]
        n = as_int(pick(pick(d, "meta", default={}), "count", default=0))
        if n > 50 and len(rows) > 1 and as_int(rows[0].get("display_id")) < as_int(rows[-1].get("display_id")):  # bên đó xếp cũ trước
            d = await self.req("GET", "/orders", params={"limit": 50, "offset": n - 50})
            rows = [x for x in items_of(d, "data") if isinstance(x, dict) and x.get("id")]
        return rows

    async def _find(self, t: Dict[str, Any]) -> str:
        """Đơn mới xuất hiện sau lúc gửi lệnh, đúng gói và số lượng, chưa thuộc lệnh nào khác."""
        seen = set(json.loads(t["seen"]))
        for o in await self._recent():
            i = str(o["id"])
            if i in seen or db.one("SELECT 1 FROM sup_tries WHERE ext=?", (i,)):
                continue
            d = pick(await self.req("GET", f"/orders/{i}"), "data", default={})
            if any(str(x.get("variant_id")) == t["variant"] and as_int(x.get("quantity")) == t["qty"] for x in pick(d, "items", default=[]) or []):
                return i
        return ""

    async def create_order(self, code: str, ext_id: str, qty: int, ref: str, buyer: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        need, mail = (buyer or {}).get("need") or {}, str((buyer or {}).get("email") or "")
        if need and not mail:
            raise SupplierError("other", "Đơn thiếu email khách")
        db.ex("CREATE TABLE IF NOT EXISTS sup_tries (ref TEXT PRIMARY KEY, seen TEXT NOT NULL, variant TEXT NOT NULL, qty INTEGER NOT NULL, at INTEGER NOT NULL, ext TEXT NOT NULL DEFAULT '', total INTEGER NOT NULL DEFAULT 0)")
        async with _LOCKS.setdefault((id(asyncio.get_running_loop()), self.api_key), asyncio.Lock()):
            t = db.one("SELECT * FROM sup_tries WHERE ref=?", (ref,))
            again = bool(t)
            if t and not t["ext"]:
                t["ext"] = await self._find(t)
                if t["ext"]:
                    db.ex("UPDATE sup_tries SET ext=? WHERE ref=?", (t["ext"], ref))
                elif db.now() - t["at"] < self.SURE:
                    raise SupplierError("network", "Đang chờ nguồn xác nhận đơn")
                else:
                    t = None
            if not t:
                t = await self._buy(code, int(qty), ref, [mail] * int(qty) if need else [])
        ext, base = t["ext"], {"ext_code": t["ext"], "total": t["total"], "balance_after": None, "duplicated": again}
        if need:
            return {**base, "accounts": [], "pending": True}
        for wait in (0, 1, 2):
            await asyncio.sleep(wait)
            d = await self.req("GET", f"/orders/{ext}/delivery")
            acc = [x for r in pick(d, "delivered_accounts", "deliveredAccount", default=[]) or [] if isinstance(r, dict) for x in _lines(r)]
            if len(acc) >= qty:
                return {**base, "accounts": acc}
        st = (await self.get_order(ext))["status"]
        if st in DEAD:
            raise SupplierError("other", f"Nguồn báo đơn {st}")
        if acc and db.now() - t["at"] > 300:  # chờ đủ lâu mà vẫn thiếu thì nhận phần đã có
            return {**base, "accounts": acc}
        raise SupplierError("network", "Nguồn đã nhận đơn, đang chờ giao hàng")

    async def _buy(self, code: str, qty: int, ref: str, accounts: List[str]) -> Dict[str, Any]:
        seen = [str(x["id"]) for x in await self._recent()]
        db.ex("INSERT OR REPLACE INTO sup_tries(ref, seen, variant, qty, at) VALUES(?,?,?,?,?)", (ref, json.dumps(seen), code, qty, db.now()))
        item: Dict[str, Any] = {"variant_id": code, "quantity": qty}
        if accounts:
            item["accounts"] = accounts
        try:
            d = await self.req("POST", "/orders", json={"items": [item], "currency_code": "vnd", "payment_method": "wallet"})
        except SupplierError as e:
            if e.kind != "network" or e.message.startswith("Nguồn đang giới hạn"):  # nguồn đã từ chối rõ ràng: chắc chắn chưa có đơn
                db.ex("DELETE FROM sup_tries WHERE ref=?", (ref,))
            raise
        o = pick(d, "data", default={})
        ext, total = str(pick(o, "order_id", default="")), as_int(pick(pick(o, "payment", default={}), "amount", default=0))
        if not ext:
            raise SupplierError("network", "Đang chờ nguồn xác nhận đơn")
        db.ex("UPDATE sup_tries SET ext=?, total=? WHERE ref=?", (ext, total, ref))
        return db.one("SELECT * FROM sup_tries WHERE ref=?", (ref,))

    async def get_order(self, ext_code: str) -> Dict[str, Any]:
        o = pick(await self.req("GET", f"/orders/{ext_code}"), "data", default={}) or {}
        up, st, pay = (str(pick(o, k, default="")).lower() for k in ("upgrade_status", "status", "payment_status"))
        return {**o, "status": "completed" if up == "done" else "canceled" if up == "canceled" or pay in ("refunded", "canceled") else st if not up or st in DEAD else "pending"}
