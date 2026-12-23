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
from app.services.notify import alert, config_url, fmt_msg, notify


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
        "accounts": json.loads(o["accounts"] or "[]"),
        "email": buyer_of(o).get("email", ""),
        "created_at": o["created_at"],
        "warranty_until": o["warranty_until"],
        "error": o["error"] if o["status"] in ("failed", "partial") else "",
    }
    if admin:
        v.update(
            {
                "user_id": o["user_id"],
                "username": o.get("username"),
                "full_name": o.get("full_name") or "",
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
    held = int(db.one("SELECT COALESCE(SUM(qty),0) n FROM orders WHERE product_id=? AND status='processing'", (prod["id"],))["n"])
    prod["stock"] = max(0, prod["stock"] - held)
    prod["avail"] = max(0, prod["avail"] - held)
    if prod["stock"] < qty:
        raise BizError(400, f"Chỉ còn {prod['stock']}", "out_of_stock")
    if prod["avail"] < qty and (ops.get("short") != "partial" or prod["avail"] <= 0):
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
    if not lock.locked():
        _order_locks.pop(oid, None)


async def _fulfill(oid: int) -> None:
    o = db.one("SELECT * FROM orders WHERE id=?", (oid,))
    if not o or o["status"] != "processing":
        return
    parts = db.q("SELECT * FROM order_parts WHERE order_id=?", (oid,))
    if any(p["status"] in ("unknown", "waiting") for p in parts):
        return
    accounts: List[str] = json.loads(o["accounts"] or "[]")
    got = sum(p["qty"] for p in parts if p["status"] == "ok")
    cost = sum(p["qty"] * p["unit_cost"] for p in parts if p["status"] == "ok")
    remaining = o["qty"] - got
    p = db.get_section("pricing")
    tried = {p_["item_id"] for p_ in parts}
    pr = db.one("SELECT route FROM products WHERE id=?", (o["product_id"],)) or {}
    all_src = sources().get(o["product_id"], [])
    if not parts:
        for s_ in all_src:
            if s_["block"] and s_["enabled"]:
                log_order(oid, f"Bỏ qua {s_['sup_name']}: {guard.WHY[s_['block']]}", "warn")
    srcs = route(all_src, ROUTES.get(pr.get("route") or "", p.get("routing", "priority")))
    n = len(parts)
    for src in srcs:
        if remaining <= 0:
            break
        if src["item_id"] in tried or src["stock"] <= 0:
            continue
        if o["channel"] != "warranty" and src["cost"] >= o["unit_price"]:
            log_order(oid, f"Bỏ qua {src['sup_name']}: vốn {fmt(src['cost'])} không có lãi", "warn")
            continue
        if src["need"] and not buyer_of(o).get("email"):
            log_order(oid, f"Bỏ qua {src['sup_name']}: hàng cần email khách mà đơn không có", "warn")
            continue
        take = min(remaining, src["stock"])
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
                log_order(oid, f"{src['sup_name']} không phản hồi, sẽ thử lại cùng mã {ref}", "warn")
                return
            db.ex("UPDATE order_parts SET status='failed', error=? WHERE id=?", (e.message, pid))
            log_order(oid, f"{src['sup_name']} từ chối: {e.message}", "error")
            if e.kind == "balance":
                notify("supplier", f"<b>Ví nguồn hàng không đủ</b>\n{src['sup_name']}, đơn {o['code']}", cooldown=600)
            if e.kind == "stock":
                db.ex("UPDATE supplier_items SET stock=0 WHERE id=?", (src["item_id"],))
            continue
        if res.get("pending"):
            _wait_part(oid, pid, res, src["cost"], take, src["supplier_id"], src["sup_name"])
            return
        accs = list(res.get("accounts") or [])[:take]
        unit_cost = int(res["total"] / take) if res.get("total") else src["cost"]
        got_n = len(accs)
        if got_n < take:
            log_order(oid, f"{src['sup_name']} chỉ giao {got_n}/{take} tài khoản", "warn")
        accounts += accs
        with db.tx() as c:
            c.execute(
                "UPDATE order_parts SET status='ok', ext_code=?, unit_cost=?, qty=? WHERE id=?",
                (res.get("ext_code", ""), unit_cost, got_n, pid),
            )
            c.execute(
                "UPDATE orders SET accounts=?, updated_at=? WHERE id=?",
                (json.dumps(accounts, ensure_ascii=False), db.now(), oid),
            )
        db.ex("UPDATE supplier_items SET stock=MAX(0, stock-?) WHERE id=?", (got_n, src["item_id"]))
        supwallet.bought(src["supplier_id"], pid, oid, int(res.get("total") or 0) or unit_cost * got_n)
        if res.get("balance_after") is not None:
            db.ex("UPDATE suppliers SET balance=? WHERE id=?", (int(res["balance_after"]), src["supplier_id"]))
        cost += unit_cost * got_n
        remaining -= got_n
        log_order(
            oid,
            f"Nhận {len(accs)} tài khoản từ {src['sup_name']}" + (" (đơn cũ)" if res.get("duplicated") else ""),
            "ok",
        )
    _finalize(oid, accounts, cost, remaining)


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
                c.execute("UPDATE order_parts SET status='ok' WHERE id=? AND status='waiting'", (part["id"],))
                c.execute("UPDATE orders SET accounts=? WHERE id=?", (json.dumps(accs, ensure_ascii=False), o["id"]))
            log_order(o["id"], f"{sup['name']} báo hoàn tất", "ok")
            await fulfill(o["id"])
        elif st in DEAD_ST:
            db.ex("UPDATE order_parts SET status='failed', error=? WHERE id=?", (f"Nguồn báo {st}", part["id"]))
            log_order(o["id"], f"{sup['name']} hủy đơn {part['ext_code']} ({st})", "error")
            await fulfill(o["id"])
        elif db.now() - int(part["created_at"]) > 86400:
            alert(f"<b>Đơn chờ nguồn quá 24 giờ</b>\n{o['code']} {o['product_name']}, mã nguồn {part['ext_code']}. Hỏi {sup['name']}.", f"Đơn {o['code']} chờ nguồn quá lâu", cooldown=43200, key=f"wait{part['id']}")


def _finalize(oid: int, accounts: List[str], cost: int, remaining: int) -> None:
    o = db.one("SELECT * FROM orders WHERE id=?", (oid,))
    delivered = o["qty"] - remaining
    status = "completed" if remaining == 0 else "partial" if delivered > 0 else "failed"
    refund = remaining * o["unit_price"]
    prod = db.one("SELECT warranty_days FROM products WHERE id=?", (o["product_id"],)) or {"warranty_days": 0}
    wu = (
        int(o["warranty_until"] or 0)
        if o["channel"] == "warranty"
        else db.now() + int(prod["warranty_days"] or 0) * 86400
        if delivered > 0 and int(prod["warranty_days"] or 0) > 0
        else 0
    )
    err = (
        ""
        if status == "completed"
        else f"Đơn không xử lý được, đã hoàn {fmt(refund)} vào ví."
        if delivered == 0
        else fmt_msg(
            (db.get_section("ops").get("refund_msg") or "").replace("đã giao {k}", "nhận được {k}"),
            "Hệ thống đang quá tải, nhận được {k}/{q}, hoàn {amount} vào ví.",
            k=delivered,
            q=o["qty"],
            amount=refund,
        )
    )
    with db.tx() as c:
        cur = c.execute(
            "UPDATE orders SET status=?, delivered=?, accounts=?, cost_total=?, refund=?, error=?, warranty_until=?, updated_at=? WHERE id=? AND status='processing'",
            (status, delivered, json.dumps(accounts, ensure_ascii=False), cost, refund, err, wu, db.now(), oid),
        )
        if cur.rowcount == 0:
            return
        if refund:
            db.wallet_change(c, o["user_id"], refund, "refund", o["code"], f"Hoàn {remaining} sản phẩm còn thiếu")
        if delivered:
            c.execute("UPDATE products SET sold=sold+? WHERE id=?", (delivered, o["product_id"]))
    if refund:
        log_order(oid, f"Hoàn {fmt(refund)} về ví", "warn")
    log_order(
        oid,
        {"completed": "Hoàn tất", "partial": f"Giao {delivered}/{o['qty']}", "failed": "Thất bại, đã hoàn tiền"}[
            status
        ],
        "ok" if status == "completed" else "error",
    )
    if status != "completed":
        alert(
            f"<b>Đơn không giao đủ</b>\n{o['code']} {o['product_name']}: giao {delivered}/{o['qty']}, đã hoàn {fmt(refund)}. Kiểm tra ví và API nguồn hàng.",
            f"Đơn {o['code']} không giao đủ",
            cooldown=60,
            key=o["code"],
        )
    if status != "failed" and o["total"] >= 0:
        notify("order", f"<b>Đơn mới</b>\n{o['code']} {o['product_name']} x{delivered}\n{fmt(o['total'] - refund)}")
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
    elif status == "failed" and o["channel"] != "warranty":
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


async def reconcile_pending() -> None:
    await _check_waiting()
    db.ex("UPDATE order_parts SET status='unknown' WHERE status='pending' AND created_at<?", (db.now() - 120,))
    for part in db.q("SELECT * FROM order_parts WHERE status='unknown'"):
        src = db.one("SELECT si.*, si.id AS item_id FROM supplier_items si WHERE id=?", (part["item_id"],))
        if not src:
            continue
        try:
            po = db.one("SELECT * FROM orders WHERE id=?", (part["order_id"],)) or {}
            res = await _call_supplier(src, part["qty"], part["ref"], buyer_of(po))
        except suppliers.SupplierError as e:
            att = part["attempts"] + 1
            if e.kind == "network" and att >= 30:
                db.ex("UPDATE order_parts SET attempts=?, error=? WHERE id=?", (att, e.message, part["id"]))
                if att == 30:
                    notify(
                        "fail",
                        f"<b>Đơn chưa rõ kết quả</b>\nPhần {part['ref']} chưa xác nhận được với nguồn hàng, kiểm tra tay trước khi hoàn tiền",
                    )
                continue
            if e.kind != "network":
                db.ex(
                    "UPDATE order_parts SET status='failed', attempts=?, error=? WHERE id=?",
                    (att, e.message, part["id"]),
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
        got = list(res.get("accounts") or [])[: part["qty"]]
        accs = json.loads(o["accounts"] or "[]") + got
        unit_cost = int(res["total"] / part["qty"]) if res.get("total") and part["qty"] else part["unit_cost"]
        db.ex(
            "UPDATE order_parts SET status='ok', ext_code=?, unit_cost=?, qty=? WHERE id=?",
            (res.get("ext_code", ""), unit_cost, len(got), part["id"]),
        )
        db.ex("UPDATE supplier_items SET stock=MAX(0, stock-?) WHERE id=?", (len(got), part["item_id"]))
        supwallet.bought(part["supplier_id"], part["id"], o["id"], int(res.get("total") or 0) or unit_cost * len(got))
        db.ex("UPDATE orders SET accounts=? WHERE id=?", (json.dumps(accs, ensure_ascii=False), o["id"]))
        log_order(o["id"], f"Xác nhận phần {part['ref']}: nhận {len(res.get('accounts') or [])} tài khoản", "ok")
        await fulfill(o["id"])
    stale = db.q(
        "SELECT id FROM orders o WHERE status='processing' AND updated_at<? "
        "AND NOT EXISTS (SELECT 1 FROM order_parts p WHERE p.order_id=o.id AND p.status IN ('unknown','waiting'))",
        (db.now() - 60,),
    )
    for o in stale:
        await fulfill(o["id"])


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
