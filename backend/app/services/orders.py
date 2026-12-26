import asyncio
import json
import re
import secrets
import sqlite3
import time
from typing import Any, Dict, List, Optional, Tuple

from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.core.text import fmt
from app.integrations import mailer, suppliers
from app.services import supwallet
from app.services import guard, inbox
from app.services.catalog import TRIAL_SKU, can_see, trial_user, ROUTES, catalog, route, sellable, sources
from app.services.notify import alert, fmt_msg, notify


def order_code(c: sqlite3.Connection) -> str:
    d = time.strftime("%y%m%d")
    while True:
        code = f"MN{d}{secrets.randbelow(10000):04d}"
        if not c.execute("SELECT 1 FROM orders WHERE code=?", (code,)).fetchone():
            return code


def log_order(order_id: int, msg: str, level: str = "info") -> None:
    db.ex("INSERT INTO order_events(order_id, at, level, msg) VALUES(?,?,?,?)", (order_id, time.time(), level, msg))


def buyer_of(o: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return json.loads(o.get("buyer") or "{}")
    except ValueError:
        return {}


def order_view(o: Dict[str, Any], admin: bool = False) -> Dict[str, Any]:
    v = {
        "code": o["code"],
        "product_id": o["product_id"],
        "product_name": o["product_name"],
        "qty": o["qty"],
        "delivered": o["delivered"],
        "unit_price": o["unit_price"],
        "total": o["total"],
        "refund": o["refund"],
        "status": o["status"],
        "channel": o["channel"],
        "client_ref": o["client_ref"],
        "accounts": [] if o["status"] == "processing" else json.loads(o["accounts"] or "[]"),
        "email": buyer_of(o).get("email", ""),
        "created_at": o["created_at"],
        "cancelled": o["status"] == "failed" and str(o["error"] or "").startswith(CANCEL),
        "warranty_until": o["warranty_until"],
        "error": o["error"] if o["status"] in ("failed", "partial") else "",
    }
    if o["status"] == "processing" and o.get("hold_until"):
        v["hold"] = {"until": o["hold_until"]}
        if admin:
            v["hold"].update(need=o["hold_need"], have=len(json.loads(o["accounts"] or "[]")), **json.loads(o["hold_plan"] or "{}"))
    if admin:
        v.update(
            {
                "user_id": o["user_id"],
                "username": o.get("username"),
                "full_name": o.get("full_name") or "",
                "picture": o.get("picture") or "",
                "cost_total": o["cost_total"],
                "profit": o["total"] - o["refund"] - o["cost_total"],
                "error": o["error"],
            }
        )
    return v


async def place_order(
    user: Dict[str, Any], product_id: int, qty: int, channel: str, client_ref: Optional[str] = None, email: str = ""
) -> Tuple[Dict[str, Any], bool]:
    s = db.get_settings()
    if s["shop"].get("maintenance"):
        raise BizError(503, "Hệ thống đang bảo trì", "maintenance")
    if user["blocked"]:
        raise BizError(403, "Tài khoản đã bị khoá", "blocked")
    client_ref = (client_ref or "").strip()[:64] or None
    if client_ref:
        ex = db.one("SELECT * FROM orders WHERE user_id=? AND client_ref=?", (user["id"], client_ref))
        if ex:
            return (ex, True)
    rows = catalog(product_id)
    if not rows or not sellable(rows[0]):
        raise BizError(404, "Sản phẩm không tồn tại hoặc tạm ngừng bán", "not_found")
    prod = rows[0]
    if not can_see(prod, user):
        raise BizError(404, "Sản phẩm không tồn tại hoặc tạm ngừng bán", "not_found")
    if trial_user(user) and not prod["sku"].startswith(TRIAL_SKU):
        raise BizError(403, "Tài khoản thử chỉ mua được sản phẩm thử, để không tốn tiền ví nguồn thật", "trial")
    who = "retail"
    email = email.strip().lower()[:120]
    if prod["need"] and not re.match(r"^[^@\s|,;]+@[^@\s|,;]+\.[^@\s|,;]{2,}$", email):
        raise BizError(400, "Nhập email cần kích hoạt", "need_email")
    buyer = json.dumps({"email": email}) if prod["need"] else ""
    max_q = int(prod["max_qty"])
    if qty < 1 or qty > max_q:
        raise BizError(400, f"Số lượng từ 1 đến {max_q}", "bad_qty")
    ops = db.get_section("ops")
    # Đơn đang xử lý chưa trừ tồn nguồn: tính là hàng đã giữ chỗ để hai đơn đồng thời không bán quá tồn
    wait = ops.get("short") == "wait"
    held = int(db.one("SELECT COALESCE(SUM(qty),0) n FROM orders WHERE product_id=? AND status='processing'", (prod["id"],))["n"])
    prod["stock"] = max(0, prod["stock"] - held)
    prod["avail"] = max(0, prod["avail"] - held)
    if prod["stock"] < qty or (wait and prod["reach"] - held < qty):
        raise BizError(400, f"Chỉ còn {max(0, min(prod['stock'], prod['reach'] - held) if wait else prod['stock'])}", "out_of_stock")
    if not wait and prod["avail"] < qty:
        n = prod["avail"]
        msg = (
            fmt_msg(
                ops.get("short_msg"),
                "Hệ thống đang quá tải, hiện chỉ mua được tối đa {n}.",
                n=min(n, prod["stock"]),
                q=qty,
            )
            if n > 0
            else "Hệ thống đang quá tải, vui lòng thử lại sau ít phút."
        )
        alert(
            f"<b>Khách bị từ chối vì ví nguồn hàng</b>\n{prod['name']}: muốn {qty}, ví chỉ đủ {n}. Nạp thêm ví nguồn hàng.",
            "Khách không mua được, ví nguồn hàng thiếu",
            cooldown=900,
            key=f"short{prod['id']}",
        )
        raise BizError(409, msg, "busy")
    unit = int(prod["retail_price"])
    total = unit * qty
    t = db.now()
    try:
        with db.tx() as c:
            code = order_code(c)
            cur = c.execute(
                "INSERT INTO orders(code, user_id, product_id, product_name, qty, unit_price, total, status, channel, grp, client_ref, buyer, created_at, updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    code,
                    user["id"],
                    prod["id"],
                    prod["name"],
                    qty,
                    unit,
                    total,
                    "processing",
                    channel,
                    who,
                    client_ref,
                    buyer,
                    t,
                    t,
                ),
            )
            oid = cur.lastrowid
            try:
                db.wallet_change(c, user["id"], -total, "order", code, prod["name"])
            except ValueError:
                raise BizError(402, "Số dư không đủ", "insufficient_balance")
    except sqlite3.IntegrityError:
        ex = db.one("SELECT * FROM orders WHERE user_id=? AND client_ref=?", (user["id"], client_ref))
        if ex:
            return (ex, True)
        raise
    log_order(oid, f"Tạo đơn {qty} x {fmt(unit)} qua {('API' if channel == 'api' else 'web')}, trừ ví {fmt(total)}")
    bus.publish("me", {"what": "balance"}, user_id=user["id"])
    bus.publish("admin", {"what": "order", "code": code}, admin_only=True)
    await fulfill(oid)
    return (db.one("SELECT * FROM orders WHERE id=?", (oid,)), False)


async def _call_supplier(src: Dict[str, Any], qty: int, ref: str, buyer: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    sup = db.one("SELECT * FROM suppliers WHERE id=?", (src["supplier_id"],))
    ad = suppliers.make(sup)
    last: Optional[suppliers.SupplierError] = None
    for _attempt in range(2):
        try:
            if src.get("need"):
                return await ad.create_order(src["code"], src["ext_id"], qty, ref, buyer={**(buyer or {}), "need": json.loads(src["need"])})
            return await ad.create_order(src["code"], src["ext_id"], qty, ref)
        except suppliers.SupplierError as e:
            last = e
            if e.kind != "network":
                raise
            await asyncio.sleep(1.5)
    raise last


NO_MONEY = "Ví nguồn không đủ tiền"
CANCEL = "Bạn đã hủy đơn"
OPEN_PART = ("pending", "unknown", "waiting")
_order_locks: Dict[int, asyncio.Lock] = {}


async def fulfill(oid: int) -> None:
    lock = _order_locks.setdefault(oid, asyncio.Lock())
    async with lock:
        try:
            await _fulfill(oid)
        except Exception as e:
            log_order(oid, f"Lỗi xử lý nội bộ: {str(e)[:120]}", "error")
            alert(
                f"<b>Đơn kẹt do lỗi hệ thống</b>\nĐơn #{oid}: {str(e)[:120]}. Kiểm tra và hoàn tiền tay nếu cần.",
                "Đơn bị kẹt",
                cooldown=300,
                key=f"stuck{oid}",
            )
    # không gỡ khóa: lượt đang chờ sẽ giữ khóa cũ còn lượt đến sau tạo khóa mới, hai lượt cùng mua một đơn


def _reserved() -> Dict[int, int]:
    """Tiền ở ví nguồn vừa nạp đủ cho đơn đang chờ thì để dành cho đơn đó, đơn mới không giành."""
    out: Dict[int, int] = {}
    for o in db.q("SELECT hold_plan FROM orders WHERE status='processing' AND hold_until>0"):
        for b in json.loads(o["hold_plan"] or "{}").get("best", []):
            out[b["id"]] = out.get(b["id"], 0) + int(b.get("cost") or 0)
    return out


def _plan(srcs: List[Dict[str, Any]], qty: int, rich: bool = False, reserve: Optional[Dict[int, int]] = None) -> List[Tuple[Dict[str, Any], int]]:
    """Chia đủ qty cho các nguồn, không đủ thì trả danh sách rỗng. Một nguồn lo được cả đơn thì dùng một nguồn. rich: giả sử ví nguồn đủ tiền."""
    bal: Dict[int, int] = {}
    for s in srcs:
        sid = s["supplier_id"]
        if sid not in bal:
            free = rich or s["sup_kind"] == "local" or s["sup_status"] == "new"
            bal[sid] = 10**15 if free else int((db.one("SELECT balance FROM suppliers WHERE id=?", (sid,)) or {"balance": 0})["balance"] or 0)
            keep = (reserve or {}).get(sid, 0)
            if not free and bal[sid] >= keep:
                bal[sid] -= keep
    for s in srcs:
        if s["stock"] >= qty and bal[s["supplier_id"]] >= s["cost"] * qty:
            return [(s, qty)]
    out, left = [], qty
    for s in srcs:
        k = min(left, s["stock"], bal[s["supplier_id"]] // max(1, s["cost"]))
        if k > 0:
            out.append((s, k))
            bal[s["supplier_id"]] -= k * s["cost"]
            left -= k
        if left <= 0:
            return out
    return []


async def _fulfill(oid: int) -> None:
    """Giao đủ một lần hoặc hoàn đủ tiền (D-191). Lập kế hoạch đủ số lượng rồi mới mua; ví nguồn thiếu thì chưa mua gì, báo nạp và chờ.
    Nguồn từ chối số lượng nào thì bỏ nguồn đó, không thử giảm số."""
    o = db.one("SELECT * FROM orders WHERE id=?", (oid,))
    if not o or o["status"] != "processing":
        return
    parts = db.q("SELECT * FROM order_parts WHERE order_id=?", (oid,))
    if any(p["status"] in OPEN_PART for p in parts):  # chưa rõ kết quả thì tuyệt đối không mua thêm; 'pending' ở đây là dấu vết lần tắt máy giữa chừng
        return
    accounts: List[str] = json.loads(o["accounts"] or "[]")
    got = sum(p["qty"] for p in parts if p["status"] == "ok")
    cost = sum(p["qty"] * p["unit_cost"] for p in parts if p["status"] == "ok")
    left = o["qty"] - got
    due = int(o["hold_until"] or 0)
    if left <= 0 or (due and due <= db.now()):
        await _finalize(oid, accounts, cost, left)
        return
    p = db.get_section("pricing")
    pr = db.one("SELECT route FROM products WHERE id=?", (o["product_id"],)) or {}
    tried = {x["item_id"] for x in parts if x["error"] and x["error"] != NO_MONEY}
    email, n = buyer_of(o).get("email"), len(parts)
    dry: set = set()  # nguồn vừa báo hết tiền: lượt này không hỏi lại với số nhỏ hơn, nạp xong mới hỏi
    if not parts and not due:
        for s_ in sources().get(o["product_id"], []):
            if s_["block"] and s_["enabled"] and s_["sup_enabled"]:
                log_order(oid, f"Bỏ qua {s_['sup_name']}: {guard.WHY[s_['block']]}", "warn")
    while left > 0:
        srcs = [
            s for s in route(sources().get(o["product_id"], []), ROUTES.get(pr.get("route") or "", p.get("routing", "priority")))
            if s["item_id"] not in tried and s["stock"] > 0 and s["sup_status"] != "err"
            and (o["channel"] == "warranty" or s["sup_kind"] == "local" or s["cost"] < o["unit_price"]) and (email or not s["need"])
        ]
        plan = _plan([s for s in srcs if s["item_id"] not in dry], left, reserve=None if due else _reserved()) if n < 15 else []
        if not plan:
            rich = _plan(sorted(srcs, key=guard.trust_key), left, True) if db.get_section("ops").get("short") == "wait" and n < 15 else []
            if rich:
                _hold(oid, srcs, left, rich)
                return
            if due and any(s["enabled"] and s["sup_enabled"] and s["item_id"] not in tried for s in sources().get(o["product_id"], [])):
                return  # nguồn chớp lỗi hoặc tạm hết hàng: còn giờ hẹn thì chờ tiếp
            log_order(oid, "Không còn nguồn nào giao đủ số lượng", "error")
            break
        src, take = plan[0]
        n += 1
        ref = f"{o['code']}-{n}"
        pid = db.ex(
            "INSERT INTO order_parts(order_id, supplier_id, item_id, ref, qty, unit_cost, status, attempts, created_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (oid, src["supplier_id"], src["item_id"], ref, take, src["cost"], "pending", 1, db.now()),
        )
        log_order(oid, f"Gửi {src['sup_name']} {take} x {src['code']}")
        try:
            res = await _call_supplier(src, take, ref, buyer_of(o))
        except suppliers.SupplierError as e:
            if e.kind == "network":
                db.ex("UPDATE order_parts SET status='unknown', error=? WHERE id=?", (e.message, pid))
                log_order(oid, f"{src['sup_name']} không phản hồi, sẽ hỏi lại cùng mã {ref}", "warn")
                return
            db.ex("UPDATE order_parts SET status='failed', error=? WHERE id=?", (NO_MONEY if e.kind == "balance" else e.message or "Nguồn từ chối", pid))
            log_order(oid, f"{src['sup_name']} từ chối: {e.message}", "error")
            if e.kind == "balance":
                db.ex("UPDATE suppliers SET balance=MIN(balance, ?) WHERE id=?", (max(0, src["cost"] * take - 1), src["supplier_id"]))
                dry.add(src["item_id"])
            else:
                tried.add(src["item_id"])
            continue
        if res.get("pending"):
            _wait_part(oid, pid, res, src["cost"], take, src["supplier_id"], src["sup_name"])
            return
        accs = [str(x).strip() for x in res.get("accounts") or [] if str(x).strip()]
        if not accs:
            _lost(oid, pid, src, ref, o["code"])
            tried.add(src["item_id"])
            continue
        if len(accs) > take:
            log_order(oid, f"{src['sup_name']} tặng thêm {len(accs) - take}: " + ", ".join(accs[take:])[:600], "ok")
        accs = accs[:take]
        got_n = len(accs)
        unit_cost = int(res["total"] / max(1, got_n)) if res.get("total") else src["cost"]
        if got_n < take:
            tried.add(src["item_id"])
            log_order(oid, f"{src['sup_name']} chỉ giao {got_n}/{take}, lấy phần thiếu ở nguồn khác", "warn")
        accounts += accs
        with db.tx() as c:
            c.execute(
                "UPDATE order_parts SET status='ok', ext_code=?, unit_cost=?, qty=?, error=? WHERE id=?",
                (res.get("ext_code", ""), unit_cost, got_n, "Giao thiếu" if got_n < take else "", pid),
            )
            c.execute("UPDATE orders SET accounts=?, updated_at=? WHERE id=?", (json.dumps(accounts, ensure_ascii=False), db.now(), oid))
        db.ex("UPDATE supplier_items SET stock=MAX(0, stock-?) WHERE id=?", (got_n, src["item_id"]))
        supwallet.bought(src["supplier_id"], pid, oid, int(res.get("total") or 0) or unit_cost * got_n)
        if res.get("balance_after") is not None:
            db.ex("UPDATE suppliers SET balance=? WHERE id=?", (int(res["balance_after"]), src["supplier_id"]))
        cost += unit_cost * got_n
        left -= got_n
        log_order(oid, f"Nhận {got_n} tài khoản từ {src['sup_name']}" + (" (đơn cũ)" if res.get("duplicated") else ""), "ok")
    await _finalize(oid, accounts, cost, left)


def _lost(oid: int, pid: int, src: Dict[str, Any], ref: str, code: str) -> None:
    db.ex("UPDATE order_parts SET status='failed', error='Nguồn nhận đơn nhưng không trả tài khoản' WHERE id=?", (pid,))
    log_order(oid, f"{src.get('sup_name') or 'Nguồn'} nhận đơn {ref} nhưng không trả tài khoản", "error")
    alert(f"<b>Nguồn nhận đơn nhưng không trả tài khoản</b>\n{code}, mã gửi {ref}, {src.get('sup_name') or 'nguồn'}. Kiểm tra ví nguồn có bị trừ không để đòi lại.", f"Đơn {code}: nguồn không trả tài khoản", cooldown=60, key=f"lost{pid}")


def _hold(oid: int, srcs: List[Dict[str, Any]], left: int, rich: List[Tuple[Dict[str, Any], int]]) -> None:
    """Ví nguồn chưa đủ cho cả đơn: chưa mua gì thêm, báo quản trị nạp bao nhiêu vào nguồn nào. Có tiền hoặc có hàng nhập tay là tự giao đủ; quá giờ tự hoàn đủ tiền."""
    o = db.one("SELECT * FROM orders WHERE id=?", (oid,))
    bal = {s["supplier_id"]: int((db.one("SELECT balance FROM suppliers WHERE id=?", (s["supplier_id"],)) or {"balance": 0})["balance"] or 0) for s in srcs}

    def short(plan):
        by: Dict[int, List[Any]] = {}
        for s, k in plan:
            x = by.setdefault(s["supplier_id"], [s["sup_name"], 0, s["sup_kind"], s.get("trust")])
            x[1] += k * s["cost"]
        return [{"id": i, "name": v[0], "need": max(0, v[1] - bal[i]), "cost": v[1], "trust": v[3]} for i, v in by.items() if v[2] != "local" and v[1] > bal[i]]

    best = short(rich)
    # các nguồn khác cũng lo được cả đơn, để quản trị chọn chỗ tiện nạp
    more = [short([(s, left)])[0] for s in sorted(srcs, key=guard.trust_key) if s["stock"] >= left and s["sup_kind"] != "local" and s["cost"] * left > bal[s["supplier_id"]] and s["supplier_id"] not in {b["id"] for b in best}][:2]
    need = sum(b["need"] for b in best)
    plan = json.dumps({"best": best, "more": more}, ensure_ascii=False)
    sid = best[0]["id"] if best else 0
    if o["hold_until"]:
        db.ex("UPDATE orders SET hold_need=?, hold_sup=?, hold_plan=? WHERE id=?", (need, sid, plan, oid))
        if need > int(o["hold_need"]) > 0:
            alert(f"<b>Số cần nạp đã tăng</b>\n{o['code']} {o['product_name']} x{o['qty']}: nạp " + " và ".join(f"{fmt(b['need'])} vào {b['name']}" for b in best) + ".", f"Đơn {o['code']} cần nạp thêm", cooldown=600, key=f"short-more{oid}")
        return
    mins = max(15, min(1440, int(db.get_section("ops").get("hold_min") or 120)))
    until = db.now() + mins * 60
    db.ex("UPDATE orders SET hold_until=?, hold_need=?, hold_sup=?, hold_plan=?, updated_at=? WHERE id=?", (until, need, sid, plan, db.now(), oid))
    at = _hm(until)
    what = " và ".join(f"{fmt(b['need'])} vào {b['name']}" for b in best)
    other = " hoặc ".join(f"{fmt(m['need'])} vào {m['name']}" for m in more)
    log_order(oid, f"Chờ nạp {what}, hạn {at}", "warn")
    u = db.one("SELECT username FROM users WHERE id=?", (o["user_id"],)) or {"username": ""}
    alert(
        f"<b>Khách đang chờ, ví nguồn thiếu tiền</b>\n{o['code']} {o['product_name']} x{o['qty']}, {u['username']} đã trả {fmt(o['total'])}\nNạp {what} là tự giao đủ."
        + (f" Hoặc {other}." if more else "")
        + f"\nCó hàng riêng thì mở đơn, bấm Nhập tài khoản. Quá {at} tự hoàn đủ tiền cho khách.",
        f"Nạp {what} để giao đơn {o['code']}",
        cooldown=60,
        key=f"short-hold{oid}",
    )
    bus.publish("me", {"what": "order", "code": o["code"]}, user_id=o["user_id"])
    bus.publish("admin", {"what": "order", "code": o["code"]}, admin_only=True)


def _hm(t: int) -> str:
    return time.strftime("%H:%M %d/%m", time.gmtime(t + 7 * 3600))


async def resume_holds() -> None:
    """Xem lại mọi đơn đang chờ, đơn cũ trước: đủ tiền hoặc đủ hàng thì giao, hết hạn thì hoàn."""
    for o in db.q("SELECT id, code, product_name, hold_until FROM orders WHERE status='processing' AND hold_until>0 ORDER BY id"):
        await fulfill(o["id"])
        v = db.one("SELECT status, hold_until, hold_need, hold_plan FROM orders WHERE id=?", (o["id"],))
        if v["status"] == "processing" and 0 < v["hold_until"] - db.now() < 1800:
            what = " và ".join(f"{fmt(b['need'])} vào {b['name']}" for b in json.loads(v["hold_plan"] or "{}").get("best", []))
            alert(f"<b>Sắp hết giờ chờ</b>\n{o['code']} {o['product_name']}: nạp {what} trước {_hm(v['hold_until'])}, quá giờ tự hoàn tiền cho khách.", f"Đơn {o['code']} sắp tự hoàn tiền", cooldown=86400, key=f"short-last{o['id']}")


async def deliver_by_hand(code: str, lines: List[str], cost: int, actor: str) -> Dict[str, Any]:
    """Quản trị có sẵn tài khoản: nhập vào Kho riêng rồi giao cho đơn đang chờ."""
    from app.services import stockin

    o = db.one("SELECT * FROM orders WHERE code=?", (code,))
    if not o or o["status"] != "processing" or not o["hold_until"]:
        raise BizError(400, "Đơn không ở trạng thái chờ hàng")
    if not lines:
        raise BizError(400, "Nhập danh sách tài khoản")
    if cost <= 0:  # để trống giá nhập thì lấy giá đang có, không để sản phẩm mất giá bán
        old = db.one("SELECT cost FROM local_items WHERE code=?", ("p%d" % o["product_id"],)) or {}
        cost = int(old.get("cost") or 0) or int(next((x["cost"] or 0 for x in catalog(o["product_id"])), 0))
    r = await stockin.add(o["product_id"], lines, cost, "Giao đơn " + code)
    if not r["added"]:
        raise BizError(400, "Các tài khoản này đã có trong Kho riêng")
    log_order(o["id"], f"{actor} nhập {r['added']} tài khoản vào Kho riêng", "ok")
    await fulfill(o["id"])
    return db.one("SELECT * FROM orders WHERE id=?", (o["id"],))


async def release_hold(code: str, actor: str) -> Dict[str, Any]:
    """Quản trị không chờ nữa: đóng đơn, hoàn đủ tiền. Khách không hủy được đơn đang chuẩn bị (D-202)."""
    o = db.one("SELECT * FROM orders WHERE code=?", (code,))
    if not o:
        raise BizError(404, "Không tìm thấy đơn")
    if o["status"] != "processing":
        raise BizError(400, "Đơn đang được giao, không hủy được nữa")
    db.ex("UPDATE order_parts SET status='failed', error='Quản trị hủy chờ' WHERE order_id=? AND status IN ('pending','unknown','waiting')", (o["id"],))
    db.ex("UPDATE orders SET hold_until=1, error='' WHERE id=? AND status='processing'", (o["id"],))
    log_order(o["id"], f"{actor} không chờ nữa, hoàn đủ tiền", "warn")
    await fulfill(o["id"])
    return db.one("SELECT * FROM orders WHERE id=?", (o["id"],))


def adopt_wait() -> None:
    """Chủ shop chốt cách nhận đơn rồi giao đủ (D-191): đổi một lần cho máy đang chạy kiểu cũ, sau đó tùy chủ shop chỉnh."""
    if db.one("SELECT 1 FROM settings WHERE k='mig_wait2'"):
        return
    ops, ml = db.get_section("ops"), db.get_section("mail")
    if ops.get("short") != "wait":
        db.put_section("ops", {**ops, "short": "wait"})
    if ml.get("owner"):  # đã nhập email nhận tin thì bật luôn ba loại cần xử lý ngay
        db.put_section("mail", {**ml, "owner_events": {**(ml.get("owner_events") or {}), "short": True, "fail": True, "supplier": True}})
    db.ex("INSERT OR IGNORE INTO settings(k, v) VALUES('mig_wait2', '1')")


def _wait_part(oid: int, pid: int, res: Dict[str, Any], cost: int, qty: int, sid: int, sup: str) -> None:
    """Nguồn đã nhận tiền nhưng còn xử lý tay (thêm slot, nâng cấp): giữ đơn ở trạng thái đang xử lý, hỏi lại theo mã đơn nguồn."""
    unit = int(res["total"] / qty) if res.get("total") else cost
    db.ex("UPDATE order_parts SET status='waiting', ext_code=?, unit_cost=?, error='', checked_at=? WHERE id=?", (res.get("ext_code", ""), unit, db.now(), pid))
    supwallet.bought(sid, pid, oid, int(res.get("total") or 0) or unit * qty)
    if res.get("balance_after") is not None:
        db.ex("UPDATE suppliers SET balance=? WHERE id=?", (int(res["balance_after"]), sid))
    log_order(oid, f"{sup} đã nhận đơn {res.get('ext_code', '')}, đang xử lý", "info")


DONE_ST = {"completed", "delivered", "done", "success", "fulfilled"}
DEAD_ST = {"cancelled", "canceled", "failed", "refunded", "rejected", "expired"}


async def _check_waiting() -> None:
    """Hỏi lại tối đa 10 đơn mỗi lượt, mỗi đơn cách nhau ít nhất 60 giây để không chạm giới hạn gọi của nguồn."""
    for part in db.q("SELECT * FROM order_parts WHERE status='waiting' AND checked_at<? ORDER BY checked_at LIMIT 10", (db.now() - 60,)):
        db.ex("UPDATE order_parts SET checked_at=?, attempts=attempts+1 WHERE id=?", (db.now(), part["id"]))
        sup = db.one("SELECT * FROM suppliers WHERE id=?", (part["supplier_id"],))
        o = db.one("SELECT * FROM orders WHERE id=?", (part["order_id"],))
        if not sup or not o:
            continue
        try:
            st = str((await suppliers.make(sup).get_order(part["ext_code"])).get("status") or "").lower()
        except suppliers.SupplierError:
            continue
        if st in DONE_ST:
            mail = buyer_of(o).get("email", "")
            accs = json.loads(o["accounts"] or "[]") + [f"Đã kích hoạt cho {mail}"] * part["qty"]
            with db.tx() as c:
                if c.execute("UPDATE order_parts SET status='ok' WHERE id=? AND status='waiting'", (part["id"],)).rowcount != 1:
                    continue
                c.execute("UPDATE orders SET accounts=? WHERE id=? AND status='processing'", (json.dumps(accs, ensure_ascii=False), o["id"]))
            log_order(o["id"], f"{sup['name']} báo hoàn tất", "ok")
            await fulfill(o["id"])
        elif st in DEAD_ST:
            db.ex("UPDATE order_parts SET status='failed', error=? WHERE id=?", (f"Nguồn báo {st}", part["id"]))
            log_order(o["id"], f"{sup['name']} hủy đơn {part['ext_code']} ({st})", "error")
            await fulfill(o["id"])
        elif db.now() - int(part["created_at"]) > 86400:
            alert(f"<b>Đơn chờ nguồn quá 24 giờ</b>\n{o['code']} {o['product_name']}, mã nguồn {part['ext_code']}. Hỏi {sup['name']}.", f"Đơn {o['code']} chờ nguồn quá lâu", cooldown=43200, key=f"wait{part['id']}")


async def _finalize(oid: int, accounts: List[str], cost: int, remaining: int) -> None:
    """Đủ hàng thì giao, thiếu dù chỉ một cái thì hoàn đủ tiền. Tài khoản lỡ mua cất vào Kho riêng để bán lại, không mất tiền nhập."""
    o = db.one("SELECT * FROM orders WHERE id=?", (oid,))
    if o["status"] != "processing":
        return
    spare = accounts if remaining > 0 else []
    if remaining > 0:
        accounts, remaining = [], o["qty"]
    delivered = o["qty"] - remaining
    status = "completed" if remaining == 0 else "failed"
    refund = remaining * o["unit_price"]
    prod = db.one("SELECT warranty_days FROM products WHERE id=?", (o["product_id"],)) or {"warranty_days": 0}
    wu = (
        int(o["warranty_until"] or 0)
        if o["channel"] == "warranty"
        else db.now() + int(prod["warranty_days"] or 0) * 86400
        if delivered > 0 and int(prod["warranty_days"] or 0) > 0
        else 0
    )
    if status == "failed":
        cost = 0
    quit_ = status == "failed" and o["error"] == CANCEL
    err = "" if status == "completed" else f"{CANCEL}, đã hoàn {fmt(refund)} vào ví." if quit_ else f"Đơn chưa giao được, đã hoàn {fmt(refund)} vào ví."
    with db.tx() as c:
        cur = c.execute(
            "UPDATE orders SET status=?, delivered=?, accounts=?, cost_total=?, refund=?, error=?, warranty_until=?, updated_at=? WHERE id=? AND status='processing'",
            (status, delivered, json.dumps(accounts, ensure_ascii=False), cost, refund, err, wu, db.now(), oid),
        )
        if cur.rowcount == 0:
            return
        if refund:
            db.wallet_change(c, o["user_id"], refund, "refund", o["code"], "Đơn chưa giao được")
        if delivered:
            c.execute("UPDATE products SET sold=sold+? WHERE id=?", (delivered, o["product_id"]))
    if refund:
        log_order(oid, f"Hoàn {fmt(refund)} về ví", "warn")
    if status == "failed" and o["channel"] == "warranty":  # đổi mới không thành thì mở lại yêu cầu, không để khách mất quyền lợi
        db.ex("UPDATE warranty_claims SET status='pending', resolution='', new_code='', resolved_at=0, actor='' WHERE new_code=? AND status='done'", (o["code"],))
    if spare and not buyer_of(o).get("email"):
        from app.services import stockin

        unit = db.one("SELECT COALESCE(SUM(qty*unit_cost)/MAX(1,SUM(qty)),0) c FROM order_parts WHERE order_id=? AND status='ok'", (oid,))["c"]
        await stockin.add(o["product_id"], spare, int(unit), "Từ đơn hoàn " + o["code"], keep_cost=True)
        log_order(oid, f"Cất {len(spare)} tài khoản đã mua vào Kho riêng để bán lại", "ok")
    log_order(
        oid,
        {"completed": "Hoàn tất", "failed": "Không giao được, đã hoàn đủ tiền"}[
            status
        ],
        "ok" if status == "completed" else "error",
    )
    if status != "completed" and not quit_:
        alert(
            f"<b>Đơn không giao được</b>\n{o['code']} {o['product_name']} x{o['qty']}: đã hoàn {fmt(refund)} cho khách." + (f" {len(spare)} tài khoản lỡ mua đã cất vào Kho riêng." if spare else "") + "\nMở đơn xem nguồn nào từ chối.",
            f"Đơn {o['code']} không giao được, đã hoàn tiền",
            cooldown=60,
            key=o["code"],
        )
    if status != "failed" and o["total"] >= 0:
        notify("order", f"<b>Đơn mới</b>\n{o['code']} {o['product_name']} x{delivered}\n{fmt(o['total'] - refund)}", card={"event": "order", "title": f"Đơn mới {fmt(o['total'] - refund)}", "rows": [("Sản phẩm", o["product_name"]), ("Số lượng", delivered), ("Mã đơn", o["code"])]})
    if delivered and o["channel"] != "warranty":
        ou = db.one("SELECT * FROM users WHERE id=?", (o["user_id"],))
        wd = int(db.one("SELECT warranty_days FROM products WHERE id=?", (o["product_id"],))["warranty_days"] or 0) if o["product_id"] else 0
        paid = fmt(o["total"] - refund)
        mailer.fire(
            ou,
            "order",
            "Đơn hàng đã hoàn tất",
            [f"{o['product_name']} x{delivered}, tổng {paid}."],
            {"ma": o["code"], "sanpham": o["product_name"], "soluong": delivered, "tien": paid},
            [("Mã đơn", o["code"]), ("Sản phẩm", o["product_name"]), ("Số lượng", str(delivered) + (f"/{o['qty']}" if delivered < o["qty"] else "")), ("Bảo hành", f"{wd} ngày" if wd else ""), ("Đã hoàn vào ví", fmt(refund) if refund else ""), ("Tổng tiền", paid)],
        )
    elif status == "failed" and not quit_ and o["channel"] != "warranty":
        mailer.fire(
            db.one("SELECT * FROM users WHERE id=?", (o["user_id"],)),
            "order_fail",
            "Đơn không giao được",
            [f"{o['product_name']}: đã hoàn {fmt(refund)} vào ví của bạn."],
            {"ma": o["code"], "sanpham": o["product_name"], "soluong": o["qty"], "tien": fmt(refund)},
            [("Mã đơn", o["code"]), ("Sản phẩm", o["product_name"]), ("Hoàn vào ví", fmt(refund))],
        )
    bus.publish("me", {"what": "order", "code": o["code"]}, user_id=o["user_id"])
    bus.publish("catalog")
    bus.publish("admin", {"what": "order", "code": o["code"]}, admin_only=True)


_rec: Dict[str, Any] = {"busy": False}


async def reconcile_pending() -> None:
    """Chỉ một lượt chạy tại một thời điểm: quản trị bấm Thử lại trùng vòng nền thì không hỏi nguồn hai lần."""
    if _rec["busy"]:
        return
    _rec["busy"] = True
    try:
        await _reconcile()
    finally:
        _rec["busy"] = False


async def _reconcile() -> None:
    await _check_waiting()
    db.ex("UPDATE order_parts SET status='unknown' WHERE status='pending' AND created_at<?", (db.now() - 120,))
    for part in db.q("SELECT * FROM order_parts WHERE status='unknown'"):
        src = db.one("SELECT si.*, si.id AS item_id FROM supplier_items si WHERE id=?", (part["item_id"],))
        po = db.one("SELECT * FROM orders WHERE id=?", (part["order_id"],)) or {}
        late = bool(po.get("hold_until")) and po["hold_until"] <= db.now()
        if not src or (late and po.get("channel") != "warranty" and src["cost"] >= po["unit_price"]):
            # mặt hàng đã gỡ, hoặc quá giờ hẹn mà giá đã vượt giá bán: không gửi lại lệnh mua, để quản trị hỏi nguồn rồi đóng
            alert(f"<b>Đơn cần kiểm tra tay</b>\n{po.get('code', part['ref'])}: chưa rõ nguồn đã bán chưa, mã gửi {part['ref']}. Hỏi nguồn rồi mở đơn bấm Hoàn tiền.", f"Đơn {po.get('code', '')} cần kiểm tra tay", cooldown=3600, key=f"hand{part['id']}")
            continue
        try:
            res = await _call_supplier(src, part["qty"], part["ref"], buyer_of(po))
        except suppliers.SupplierError as e:
            att = part["attempts"] + 1
            if e.kind == "network" and (att == 5 or att % 240 == 0):
                sn = (db.one("SELECT name FROM suppliers WHERE id=?", (part["supplier_id"],)) or {"name": "Nguồn"})["name"]
                notify("fail", f"<b>Đơn chưa rõ kết quả</b>\n{po.get('code', part['ref'])} {po.get('product_name', '')}: {sn} không trả lời. Hệ thống vẫn hỏi lại cùng mã {part['ref']} nên không mua trùng. Hỏi {sn} trước khi hoàn tiền.")
            if e.kind != "network":
                db.ex(
                    "UPDATE order_parts SET status='failed', attempts=?, error=? WHERE id=?",
                    (att, NO_MONEY if e.kind == "balance" else e.message or "Nguồn từ chối", part["id"]),
                )
                log_order(part["order_id"], f"Bỏ phần {part['ref']}: {e.message}", "error")
                await fulfill(part["order_id"])
            else:
                db.ex("UPDATE order_parts SET attempts=? WHERE id=?", (att, part["id"]))
            continue
        if res.get("pending"):
            nm = (db.one("SELECT name FROM suppliers WHERE id=?", (part["supplier_id"],)) or {}).get("name", "Nguồn")
            _wait_part(part["order_id"], part["id"], res, part["unit_cost"], part["qty"], part["supplier_id"], nm)
            continue
        o = db.one("SELECT * FROM orders WHERE id=?", (part["order_id"],))
        got = [str(x).strip() for x in res.get("accounts") or [] if str(x).strip()][: part["qty"]]
        if not got:
            _lost(o["id"], part["id"], {"sup_name": (db.one("SELECT name FROM suppliers WHERE id=?", (part["supplier_id"],)) or {}).get("name")}, part["ref"], o["code"])
            await fulfill(o["id"])
            continue
        accs = json.loads(o["accounts"] or "[]") + got
        unit_cost = int(res["total"] / max(1, len(got))) if res.get("total") else part["unit_cost"]
        with db.tx() as c:
            mine = c.execute(
                "UPDATE order_parts SET status='ok', ext_code=?, unit_cost=?, qty=?, error=? WHERE id=? AND status='unknown'",
                (res.get("ext_code", ""), unit_cost, len(got), "Giao thiếu" if len(got) < part["qty"] else "", part["id"]),
            ).rowcount == 1
            if mine:
                c.execute("UPDATE orders SET accounts=? WHERE id=? AND status='processing'", (json.dumps(accs, ensure_ascii=False), o["id"]))
        if not mine:  # quản trị vừa đóng đơn trong lúc hỏi: hàng về trễ thì cất vào Kho riêng, không bỏ phí
            from app.services import stockin

            if not buyer_of(o).get("email"):
                await stockin.add(o["product_id"], got, unit_cost, "Từ đơn hoàn " + o["code"], keep_cost=True)
                log_order(o["id"], f"Hàng về sau khi đóng đơn, cất {len(got)} tài khoản vào Kho riêng", "ok")
            continue
        db.ex("UPDATE supplier_items SET stock=MAX(0, stock-?) WHERE id=?", (len(got), part["item_id"]))
        supwallet.bought(part["supplier_id"], part["id"], o["id"], int(res.get("total") or 0) or unit_cost * len(got))
        log_order(o["id"], f"Xác nhận phần {part['ref']}: nhận {len(res.get('accounts') or [])} tài khoản", "ok")
        await fulfill(o["id"])
    stale = db.q(
        "SELECT id FROM orders o WHERE status='processing' AND updated_at<? "
        "AND hold_until=0 AND NOT EXISTS (SELECT 1 FROM order_parts p WHERE p.order_id=o.id AND p.status IN ('unknown','waiting'))",
        (db.now() - 60,),
    )
    for o in stale:
        await fulfill(o["id"])
    await resume_holds()


def admin_refund(code: str, amount: Optional[int], actor: str, note: str = "") -> Dict[str, Any]:
    o = db.one("SELECT * FROM orders WHERE code=?", (code,))
    if not o:
        raise BizError(404, "Không tìm thấy đơn")
    if o["status"] == "processing":
        raise BizError(400, "Đơn đang xử lý, chờ xong rồi hoàn tiền")
    left = o["total"] - o["refund"]
    amt = left if amount is None else int(amount)
    if amt <= 0 or amt > left:
        raise BizError(400, f"Hoàn tối đa {fmt(left)}")
    with db.tx() as c:
        cur = c.execute(
            "UPDATE orders SET refund=refund+?, status=CASE WHEN refund+?>=total THEN 'refunded' ELSE status END, updated_at=? WHERE id=? AND refund+?<=total AND status!='processing'",
            (amt, amt, db.now(), o["id"], amt),
        )
        if cur.rowcount != 1:
            raise BizError(400, "Đơn vừa thay đổi, tải lại rồi thử lại")
        db.wallet_change(c, o["user_id"], amt, "refund", code, note or "Hoàn tiền đơn", actor)
    log_order(o["id"], f"{actor} hoàn {fmt(amt)}" + (f": {note}" if note else ""), "warn")
    db.audit(actor, "order.refund", code, fmt(amt))
    bus.publish("me", {"what": "balance"}, user_id=o["user_id"])
    return db.one("SELECT * FROM orders WHERE id=?", (o["id"],))


BANK_BINS = {
    "MB Bank": "970422",
    "Vietcombank": "970436",
    "ACB": "970416",
    "TPBank": "970423",
    "BIDV": "970418",
    "Techcombank": "970407",
    "VPBank": "970432",
    "Sacombank": "970403",
    "VietinBank": "970415",
    "Agribank": "970405",
}
