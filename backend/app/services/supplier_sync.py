import asyncio
import contextlib
import json
import re
import sqlite3
import time
from typing import Any, Dict, List

from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.core.text import fmt, strip_accents
from app.integrations import suppliers
from app.services import supwallet
from app.services.catalog import guess_category, merge_key, pretty_title, sync_locks
from app.services import guard, pricewatch
from app.services.notify import notify
from app.services.waitlist import check_waits


def _kind(msg: str) -> str:
    m = strip_accents(msg).lower()
    if "token" in m or "key" in m or "dang nhap" in m or "401" in m or "403" in m:
        return "auth"
    if "het tien" in m or "so du" in m or "balance" in m:
        return "wallet"
    return "down"


def _incident(sid: int, msg: str) -> None:
    """Ghi sự cố nguồn hàng: mở khi lỗi đầu tiên, cộng dồn khi còn lỗi, đóng khi gọi lại thành công."""
    cur = db.one("SELECT id FROM sup_incidents WHERE supplier_id=? AND ended_at=0", (sid,))
    if cur:
        db.ex("UPDATE sup_incidents SET fails=fails+1, message=? WHERE id=?", (msg[:200], cur["id"]))
    else:
        db.ex(
            "INSERT INTO sup_incidents(supplier_id, started_at, kind, message) VALUES(?,?,?,?)",
            (sid, db.now(), _kind(msg), msg[:200]),
        )


LIVE: Dict[str, Any] = {"until": 0.0, "ver": 0}
# Mặc định đồng bộ KHÔNG tự tạo sản phẩm: hàng mới chỉ nằm ở màn Nguồn, chủ shop tự gắn. Chỉ bản demo ban đầu bật.
AUTO_MAP: Dict[str, bool] = {"on": False}


@contextlib.contextmanager
def auto_map():
    AUTO_MAP["on"] = True
    try:
        yield
    finally:
        AUTO_MAP["on"] = False


def live_on() -> bool:
    return time.time() < LIVE["until"]


def _on(sid: int) -> bool:
    r = db.one("SELECT enabled FROM suppliers WHERE id=?", (sid,))
    return bool(r and r["enabled"])


async def sync_supplier(sid: int) -> Dict[str, Any]:
    lock = sync_locks.setdefault(sid, asyncio.Lock())
    async with lock:
        row = db.one("SELECT * FROM suppliers WHERE id=?", (sid,))
        if not row:
            raise BizError(404, "Không tìm thấy nguồn hàng")
        if not row["enabled"]:  # tạm dừng thì không gọi API của nguồn (D-299)
            return {"ok": False, "paused": True, "error": "Nguồn này đang tạm dừng"}
        t0, at0 = time.perf_counter(), db.now()
        try:
            ad = suppliers.make(row)
            items = await ad.list_products()
            bal = await ad.balance()
        except suppliers.SupplierError as e:
            if not _on(sid):
                return {"ok": False, "paused": True, "error": "Nguồn này đang tạm dừng"}
            fc = int(row["fail_count"]) + 1
            db.ex(
                "UPDATE suppliers SET status='err', last_error=?, fail_count=?, last_sync=?, latency_ms=? WHERE id=?",
                (e.message[:200], fc, db.now(), int((time.perf_counter() - t0) * 1000), sid),
            )
            _incident(sid, e.message)
            if fc == 3:
                notify("supplier", f"<b>Nguồn hàng lỗi</b>\n{row['name']}: {e.message}")
            if row.get("status") != "err":
                bus.publish("admin", {"what": "supplier"}, admin_only=True)
            return {"ok": False, "error": e.message}
        if not _on(sid):  # vừa bấm tạm dừng giữa lúc đang lấy hàng: bỏ kết quả, không báo gì
            return {"ok": False, "paused": True, "error": "Nguồn này đang tạm dừng"}
        lat = int((time.perf_counter() - t0) * 1000)
        db.ex("UPDATE sup_incidents SET ended_at=? WHERE supplier_id=? AND ended_at=0", (db.now(), sid))
        seq = int(row.get("pull_seq") or 0) + 1
        changed = _apply_items(row, items, seq)
        db.ex(
            "UPDATE suppliers SET status='ok', last_error='', fail_count=0, last_sync=?, latency_ms=?, balance=?, pull_seq=? WHERE id=?",
            (db.now(), lat, 0 if row["kind"] == "local" else bal, seq, sid),
        )
        if row["kind"] != "local":
            with contextlib.suppress(Exception):
                supwallet.seen(sid, int(bal or 0), int(row["balance"] or 0), at0)
        if changed or row.get("status") != "ok":
            LIVE["ver"] += 1
        if row["kind"] != "local" and bal < int(row["warn_balance"] or 0):
            notify("supplier", f"<b>Ví nguồn hàng thấp</b>\n{row['name']}: {fmt(bal)}", cooldown=3600, subject=f"Ví {row['name']} còn {fmt(bal)}", card={"event": "supplier", "title": f"Ví {row['name']} đã hết tiền" if bal <= 0 else f"Ví {row['name']} sắp hết tiền", "lines": ["Nạp thêm để đơn mới không bị dừng."], "rows": [("Nguồn hàng", row["name"]), ("Số dư", fmt(bal))]})
        if changed:
            bus.publish("catalog")
        with contextlib.suppress(Exception):
            guard.watch()
        with contextlib.suppress(Exception):
            check_waits()
        moved = row["kind"] != "local" and int(bal or 0) != int(row["balance"] or 0)
        if changed or moved or row.get("status") != "ok":  # không đổi gì thì không bắt mọi màn quản trị tải lại
            bus.publish("admin", {"what": "supplier"}, admin_only=True)
        return {"ok": True, "items": len(items), "changed": changed, "latency_ms": lat, "balance": bal}


def _apply_items(sup: Dict[str, Any], items: List[Dict[str, Any]], seq: int = 0) -> int:
    sid, t = (sup["id"], db.now())
    existing = {r["code"]: r for r in db.q("SELECT * FROM supplier_items WHERE supplier_id=?", (sid,))}
    seen, changed, cost_moves = (set(), 0, [])
    with db.tx() as c:
        for it in items:
            code = it["code"]
            seen.add(code)
            ex = existing.get(code)
            if ex:
                if ex["cost"] != it["cost"]:
                    c.execute(
                        "UPDATE supplier_items SET prev_cost=cost, cost=?, cost_changed_at=?, cost_pull=? WHERE id=?",
                        (it["cost"], t, seq, ex["id"]),
                    )
                    c.execute("INSERT INTO cost_log(item_id, supplier_id, old_cost, new_cost, at, pull) VALUES(?,?,?,?,?,?)", (ex["id"], sid, ex["cost"], it["cost"], t, seq))
                    cost_moves.append((it["title"], ex["cost"], it["cost"], ex["id"]))
                    changed += 1
                if ex["stock"] != it["stock"]:
                    c.execute("UPDATE supplier_items SET prev_stock=?, stock_pull=? WHERE id=?", (ex["stock"], seq, ex["id"]))
                need = json.dumps(it["need"]) if it.get("need") else ""
                if ex["stock"] != it["stock"] or not ex["present"] or ex["title"] != it["title"] or (ex["need"] or "") != need:
                    changed += 1
                c.execute(
                    "UPDATE supplier_items SET stock=?, present=1, last_seen=?, title=?, ext_id=?, need=? WHERE id=?",
                    (it["stock"], t, it["title"], it.get("ext_id", ""), need, ex["id"]),
                )
            else:
                cur = c.execute(
                    "INSERT INTO supplier_items(supplier_id, code, ext_id, title, cost, prev_cost, stock, present, first_seen, last_seen, need) VALUES(?,?,?,?,?,?,?,1,?,?,?)",
                    (sid, code, it.get("ext_id", ""), it["title"], it["cost"], it["cost"], it["stock"], t, t, json.dumps(it["need"]) if it.get("need") else ""),
                )
                if AUTO_MAP["on"]:
                    _auto_map(c, cur.lastrowid, sup, it)
                else:
                    c.execute("UPDATE supplier_items SET use=0 WHERE id=?", (cur.lastrowid,))
                changed += 1
        for code, ex in existing.items():
            if code not in seen and ex["present"]:
                c.execute("UPDATE supplier_items SET present=0, stock=0 WHERE id=?", (ex["id"],))
                changed += 1
    pricewatch.report(sup, cost_moves)
    return changed


def _auto_map(c: sqlite3.Connection, item_id: int, sup: Dict[str, Any], it: Dict[str, Any]) -> None:
    name = pretty_title(it["title"])
    key = merge_key(name)
    for p in c.execute("SELECT id, name FROM products").fetchall():
        if merge_key(p["name"]) == key:
            c.execute(
                "INSERT OR IGNORE INTO product_sources(product_id, item_id, priority) VALUES(?,?,?)",
                (p["id"], item_id, int(sup["priority"])),
            )
            return
    base = re.sub("[^A-Z0-9]", "", strip_accents(it["code"]).upper())[:10] or "SP"
    sku = base
    i = 2
    while c.execute("SELECT 1 FROM products WHERE sku=?", (sku,)).fetchone():
        sku = f"{base}{i}"
        i += 1
    cur = c.execute(
        "INSERT INTO products(sku, name, category, status, enabled, created_at) VALUES(?,?,?,?,?,?)",
        (sku, name, guess_category(name), "review", 0, db.now()),
    )
    c.execute(
        "INSERT INTO product_sources(product_id, item_id, priority) VALUES(?,?,?)",
        (cur.lastrowid, item_id, int(sup["priority"])),
    )
