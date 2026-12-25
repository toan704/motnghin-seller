from fastapi import APIRouter, Request

from app.api.deps import body, day_range, need_admin, to_int
from app.core import database as db
from app.core.errors import BizError
from app.services.orders import fulfill, order_view, reconcile_pending, release_hold, deliver_by_hand

router = APIRouter()


@router.get("/api/admin/orders")
async def adm_orders(r: Request):
    need_admin(r)
    a, b = day_range(r)
    qp = r.query_params
    where, args = (["o.created_at BETWEEN ? AND ?"], [a, b])
    if qp.get("channel"):
        where.append("o.channel=?")
        args.append(qp["channel"])
    if qp.get("user"):
        where.append("u.username=?")
        args.append(qp["user"])
    if qp.get("product"):
        where.append("o.product_id=?")
        args.append(to_int(qp["product"]))
    if qp.get("q"):
        like = f"%{qp['q'].strip()}%"
        where.append(
            "(o.code LIKE ? OR u.username LIKE ? OR o.product_name LIKE ? OR o.client_ref LIKE ? OR o.accounts LIKE ?)"
        )
        args += [like] * 5
    base_nostatus = f"FROM orders o JOIN users u ON u.id=o.user_id WHERE {' AND '.join(where)}"
    counts = {
        x["status"]: x["n"] for x in db.q(f"SELECT o.status, COUNT(*) n {base_nostatus} GROUP BY o.status", tuple(args))
    }
    if qp.get("status"):
        where.append("o.status=?")
        args.append(qp["status"])
    w = " AND ".join(where)
    sort = {
        "new": "o.created_at DESC, o.id DESC",
        "old": "o.created_at ASC, o.id ASC",
        "amount": "o.total DESC",
        "profit": "(o.total-o.refund-o.cost_total) DESC",
    }.get(qp.get("sort", "new"), "o.created_at DESC, o.id DESC")
    page, size = (max(1, to_int(qp.get("page"), 1)), max(10, min(200, to_int(qp.get("size"), 20))))
    base = f"FROM orders o JOIN users u ON u.id=o.user_id WHERE {w}"
    agg = db.one(
        f"SELECT COUNT(*) n, COALESCE(SUM(CASE WHEN o.status<>'processing' THEN o.total-o.refund END),0) rev, COALESCE(SUM(CASE WHEN o.status<>'processing' THEN o.total-o.refund-o.cost_total END),0) pro, COUNT(DISTINCT CASE WHEN o.status NOT IN ('processing','failed') THEN o.user_id END) buyers, COALESCE(SUM(o.refund),0) refund, SUM(o.refund>0) refunds, COALESCE(SUM(o.delivered),0) sold {base}",
        tuple(args),
    )
    rows = db.q(
        f"SELECT o.*, u.username, u.full_name, u.picture {base} ORDER BY {sort} LIMIT ? OFFSET ?", tuple(args + [size, (page - 1) * size])
    )
    src = {}
    if rows:
        ids = ",".join(str(int(o["id"])) for o in rows)
        for x in db.q(f"SELECT p.order_id, GROUP_CONCAT(DISTINCT s.id) i, GROUP_CONCAT(DISTINCT s.name) n FROM order_parts p JOIN suppliers s ON s.id=p.supplier_id WHERE p.order_id IN ({ids}) GROUP BY p.order_id"):
            src[x["order_id"]] = [x["n"].replace(",", ", "), [int(k) for k in x["i"].split(",")]]
    # Đường biến động trong kỳ cho ô chỉ số: đơn, doanh thu, lãi chia 16 khoảng đều nhau
    lo = db.one(f"SELECT MIN(o.created_at) m {base}", tuple(args))["m"] or a
    lo, hi = max(a, min(lo, b) if a <= 0 else a), max(a + 1, min(b, db.now() + 1))
    step = max(1, (hi - lo + 16) // 16)
    line = {"n": [0] * 16, "rev": [0] * 16, "pro": [0] * 16}
    for x in db.q(
        f"SELECT (o.created_at-{int(lo)})/{int(step)} i, COUNT(*) n, SUM(o.total-o.refund) rev, SUM(o.total-o.refund-o.cost_total) pro {base} GROUP BY i", tuple(args)
    ):
        k = max(0, min(15, int(x["i"])))
        for f in line:
            line[f][k] += int(x[f] or 0)
    return {
        "ok": True,
        "line": line,
        "rows": [{**order_view(o, True), "source": src.get(o["id"], ["", []])} for o in rows],
        "buyers": agg["buyers"],
        "refund": agg["refund"],
        "refunds": agg["refunds"] or 0,
        "sold": agg["sold"],
        "total": agg["n"],
        "revenue": agg["rev"],
        "profit": agg["pro"],
        "counts": counts,
    }


@router.get("/api/admin/orders/{code}")
async def adm_order(code: str, r: Request):
    need_admin(r)
    o = db.one("SELECT o.*, u.username, u.full_name FROM orders o JOIN users u ON u.id=o.user_id WHERE o.code=?", (code,))
    if not o:
        raise BizError(404, "Không tìm thấy đơn")
    parts = db.q(
        "SELECT p.*, s.name AS supplier, si.code AS item_code FROM order_parts p JOIN suppliers s ON s.id=p.supplier_id JOIN supplier_items si ON si.id=p.item_id WHERE p.order_id=? ORDER BY p.id",
        (o["id"],),
    )
    ev = db.q("SELECT at, level, msg FROM order_events WHERE order_id=? ORDER BY id", (o["id"],))
    return {"ok": True, "order": order_view(o, True), "parts": parts, "events": ev}


@router.post("/api/admin/orders/{code}/release")
async def adm_release(code: str, r: Request):
    a = need_admin(r)
    db.audit(a["username"], "order.release", code)
    return {"ok": True, "order": order_view(await release_hold(code, a["username"]), True)}


@router.post("/api/admin/orders/{code}/deliver")
async def adm_deliver(code: str, r: Request):
    a = need_admin(r)
    d = await body(r)
    lines = [x.strip()[:500] for x in str(d.get("lines") or "").splitlines() if x.strip()]
    o = await deliver_by_hand(code, lines, max(0, to_int(d.get("cost"), 0)), a["username"])
    db.audit(a["username"], "order.deliver", code, str(len(lines)))
    return {"ok": True, "order": order_view(o, True)}


@router.post("/api/admin/orders/{code}/retry")
async def adm_retry(code: str, r: Request):
    a = need_admin(r)
    o = db.one("SELECT * FROM orders WHERE code=?", (code,))
    if not o or o["status"] != "processing":
        raise BizError(400, "Chỉ thử lại đơn đang xử lý")
    db.audit(a["username"], "order.retry", code)
    await reconcile_pending()
    await fulfill(o["id"])
    return {"ok": True}

