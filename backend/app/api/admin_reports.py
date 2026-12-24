from typing import Dict

from fastapi import APIRouter, Request

from app.api.deps import body, day_range, day_range_opt, need_admin, sums, to_int
from app.core import config
from app.core import database as db
from app.core.errors import BizError
from app.services import supwallet
from app.services.analytics import biz_report, order_stats, part_rows, risk_report, wallet_days
from app.services.catalog import catalog, sellable
from app.services.lines import detail, sparks
from app.services.warranty import admin_open_claim, claims_views, resolve_claim

router = APIRouter()


@router.get("/api/admin/biz")
async def adm_biz(r: Request):
    need_admin(r)
    a, b = day_range_opt(r)
    try:
        up = float(r.query_params.get("up") or 5)
    except ValueError:
        up = 5.0
    out = biz_report(a, b, up)
    out["costlog"] = _costlog(a, b)
    out["lines"] = sparks(a, b)
    out["audience"] = _audience(a, b)
    out["incidents"] = [
        dict(r)
        for r in db.q(
            "SELECT i.*, s.name AS sup FROM sup_incidents i JOIN suppliers s ON s.id=i.supplier_id "
            "WHERE i.started_at<? AND (i.ended_at=0 OR i.ended_at>=?) ORDER BY i.started_at DESC LIMIT 500",
            (b, a),
        )
    ]
    return {"ok": True, **out}


@router.get("/api/admin/risk")
async def adm_risk(r: Request):
    need_admin(r)
    a, b = day_range_opt(r)
    return {"ok": True, **risk_report(a, b)}


def _claim_facts(rows: list, views: list) -> None:
    """Số liệu để quyết hoàn hay đổi mà không thiệt: khách mua mấy đơn, đã đòi mấy lần, đơn còn lãi bao nhiêu, mã đơn ở nguồn. Chỉ gửi cho quản trị."""
    if not rows:
        return
    cf = db.get_section("risk")
    n = {x["u"]: x["n"] for x in db.q("SELECT user_id u, COUNT(*) n FROM orders WHERE channel<>'warranty' AND delivered>0 GROUP BY user_id")}
    k = {x["u"]: x["n"] for x in db.q("SELECT user_id u, COUNT(*) n FROM warranty_claims WHERE status<>'cancelled' GROUP BY user_id")}
    ids = ",".join(str(int(x["order_id"])) for x in rows)
    od = {x["id"]: x for x in db.q(f"SELECT id, total-refund-cost_total p FROM orders WHERE id IN ({ids})")}
    src = {x["order_id"]: x for x in db.q(f"SELECT p.order_id, p.ext_code, s.name, s.contact FROM order_parts p JOIN suppliers s ON s.id=p.supplier_id WHERE p.status='ok' AND p.order_id IN ({ids}) GROUP BY p.order_id")}
    for w, v in zip(rows, views, strict=True):
        a, b, s = n.get(w["user_id"], 0), k.get(w["user_id"], 0), src.get(w["order_id"]) or {}
        v["adm"] = {"orders": a, "claims": b, "risk": bool(b >= cf["user_claims"] and a and 100 * b / a >= cf["user_rate"]), "profit": (od.get(w["order_id"]) or {"p": 0})["p"], "sup": s.get("name") or "", "ext": s.get("ext_code") or "", "contact": s.get("contact") or ""}


@router.get("/api/admin/warranty")
async def adm_warranty(r: Request):
    need_admin(r)
    st = r.query_params.get("status", "pending")
    where, args = ("", ()) if st == "all" else ("WHERE w.status=?", (st,))
    oc = r.query_params.get("order", "").strip()
    if oc:
        where, args = (where + (" AND " if where else "WHERE ") + "o.code=?", (*args, oc))
    rows = db.q(
        f"SELECT w.*, o.code, o.product_name, o.total o_total, o.unit_price o_unit, o.warranty_until o_until, u.username, u.email, u.full_name, u.picture, u.note unote, o.created_at o_at, o.qty o_qty, o.refund o_refund, o.accounts o_acc, o.channel o_ch FROM warranty_claims w JOIN orders o ON o.id=w.order_id JOIN users u ON u.id=w.user_id {where} ORDER BY (w.status='pending') DESC, w.id DESC LIMIT 1000",
        args,
    )
    cl = claims_views(rows)
    _claim_facts(rows, cl)
    unread = db.q(
        "SELECT w.id FROM warranty_claims w WHERE w.status='pending' AND EXISTS (SELECT 1 FROM claim_msgs m WHERE m.claim_id=w.id AND m.sender='user' AND m.created_at>w.admin_seen)"
    )
    return {
        "ok": True,
        "claims": cl,
        "pending": db.one("SELECT COUNT(*) n FROM warranty_claims WHERE status='pending'")["n"],
        "unread": len(unread),
    }


@router.post("/api/admin/warranty/{cid}/resolve")
async def adm_warranty_resolve(cid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    act = str(d.get("action", ""))
    if act not in ("approve", "refund", "partial", "reject", "close"):
        raise BizError(400, "Hành động không hợp lệ")
    return {
        "ok": True,
        "claim": await resolve_claim(
            cid, act, str(d.get("note", "")), a["username"], to_int(d.get("amount"), 0) or None
        ),
    }


@router.post("/api/admin/warranty")
async def adm_warranty_open(r: Request):
    a = need_admin(r)
    d = await body(r)
    return {"ok": True, "claim": admin_open_claim(str(d.get("order", "")), a["username"], str(d.get("reason", "")), str(d.get("kind", "")))}


def _flows(a: int = 0, b: int = 4102444800) -> Dict[str, int]:
    rows = db.q(
        "SELECT w.kind, COALESCE(SUM(w.amount),0) s, COUNT(*) n FROM wallet_tx w JOIN users u ON u.id=w.user_id\n        WHERE u.role<>'admin' AND w.created_at BETWEEN ? AND ? GROUP BY w.kind",
        (a, b),
    )
    f = {r["kind"]: (r["s"], r["n"]) for r in rows}

    def g(k):
        return f.get(k, (0, 0))

    topup, bonus, adjust, order, refund = (g("topup")[0], g("bonus")[0], g("adjust")[0], g("order")[0], g("refund")[0])
    return {
        "topup": topup,
        "topup_n": g("topup")[1],
        "bonus": bonus,
        "adjust": adjust,
        "buy": -order,
        "buy_n": g("order")[1],
        "refund": refund,
        "revenue": -order - refund,
        "net": topup + bonus + adjust + order + refund,
    }


@router.get("/api/admin/cashflow")
async def adm_cashflow(r: Request):
    need_admin(r)
    a, b = day_range(r)
    if a <= 0:
        a = 0
    cur = _flows(a, b)
    st = order_stats(a, b)
    cur["cost"] = st["cost"]
    cur["revenue"] = st["revenue"]
    cur["profit"] = st["profit"]
    # So đúng cùng một tập đơn: đơn tạo trong kỳ và đã xong. Đơn đang xử lý chưa là doanh thu, khoản hoàn hôm nay của đơn hôm qua thuộc về hôm qua.
    cur["ledger_revenue"] = -db.one(
        "SELECT COALESCE(SUM(w.amount),0) s FROM wallet_tx w JOIN orders o ON o.code=w.ref AND o.user_id=w.user_id JOIN users u ON u.id=o.user_id "
        "WHERE u.role<>'admin' AND w.kind IN ('order','refund') AND o.status<>'processing' AND o.created_at BETWEEN ? AND ?",
        (a, b),
    )["s"]
    snap = db.one(
        "SELECT COALESCE(SUM(balance),0) s, SUM(CASE WHEN balance>0 THEN 1 ELSE 0 END) h, COUNT(*) n FROM users WHERE role<>'admin'"
    )
    allf = _flows()
    ledger_bal = allf["net"]
    ord_total = db.one(
        "SELECT COALESCE(SUM(o.total),0) t, COALESCE(SUM(o.refund),0) r FROM orders o JOIN users u ON u.id=o.user_id WHERE u.role<>'admin'"
    )
    top_paid = db.one(
        "SELECT COALESCE(SUM(t.credited-t.bonus),0) s FROM topups t JOIN users u ON u.id=t.user_id WHERE t.status='paid' AND u.role<>'admin'"
    )["s"]
    checks = [
        {"k": "Số dư ví khách = tổng giao dịch ví", "a": snap["s"], "b": ledger_bal},
        {"k": "Tiền mua = tổng đơn hàng", "a": ord_total["t"], "b": allf["buy"]},
        {"k": "Tiền hoàn = tổng hoàn trên đơn", "a": ord_total["r"], "b": allf["refund"]},
        {"k": "Tiền nạp = tổng nạp đã thanh toán", "a": top_paid, "b": allf["topup"]},
    ]
    for x in checks:
        x["ok"] = x["a"] == x["b"]
    sup = db.one("SELECT COALESCE(SUM(balance),0) s FROM suppliers WHERE enabled=1")["s"]
    pu = db.q(
        "SELECT u.username, u.balance bal,\n        COALESCE(SUM(CASE WHEN w.kind='topup' THEN w.amount END),0) dep, COALESCE(SUM(CASE WHEN w.kind='bonus' THEN w.amount END),0) bonus,\n        COALESCE(SUM(CASE WHEN w.kind='adjust' THEN w.amount END),0) adj, COALESCE(-SUM(CASE WHEN w.kind='order' THEN w.amount END),0) buy,\n        COALESCE(SUM(CASE WHEN w.kind='refund' THEN w.amount END),0) refund\n        FROM users u LEFT JOIN wallet_tx w ON w.user_id=u.id AND w.created_at BETWEEN ? AND ? WHERE u.role<>'admin' GROUP BY u.id ORDER BY u.balance DESC, dep DESC",
        (a, b),
    )
    return {
        "ok": True,
        "users": pu,
        "range": cur,
        "all": allf,
        "now": {
            "balance": snap["s"],
            "holders": snap["h"] or 0,
            "users": snap["n"],
            "supplier": sup,
            "avg": int(snap["s"] / snap["h"]) if snap["h"] else 0,
        },
        "checks": checks,
        "balanced": all(x["ok"] for x in checks),
    }


@router.get("/api/admin/overview")
async def adm_overview(r: Request):
    need_admin(r)
    a, b = day_range(r)
    alltime = a <= 0
    if alltime:
        first = db.one("SELECT MIN(created_at) m FROM orders")["m"]
        a = first or b - 30 * 86400
    span = b - a
    cur = sums(0 if alltime else a, b)
    prev = {"orders": 0, "revenue": 0, "profit": 0, "fail": 0, "api": 0} if alltime else sums(a - span - 1, a - 1)
    hourly = span <= 2 * 86400
    step = 3600 if hourly else 86400 if span <= 400 * 86400 else 7 * 86400
    start = a - (a + 7 * 3600) % step
    rows = db.q(
        "SELECT created_at, user_id, total-refund AS rev, total-refund-cost_total AS pro FROM orders WHERE created_at BETWEEN ? AND ? AND status<>'processing'",
        (a, b),
    )
    buckets = [{"t": x, "rev": 0, "pro": 0, "n": 0} for x in range(start, b + 1, step)]
    for o in rows:
        i = (o["created_at"] - start) // step
        if 0 <= i < len(buckets):
            buckets[i]["rev"] += o["rev"]
            buckets[i]["pro"] += o["pro"]
            buckets[i]["n"] += 1
    buy = "SELECT COUNT(DISTINCT user_id) n FROM orders WHERE created_at BETWEEN ? AND ? AND status NOT IN ('processing','failed')"
    cur["buyers"] = db.one(buy, (a, b))["n"]
    prev["buyers"] = 0 if alltime else db.one(buy, (a - span - 1, a - 1))["n"]
    cur["newu"] = db.one("SELECT COUNT(*) n FROM users WHERE role<>'admin' AND created_at BETWEEN ? AND ?", (a, b))["n"]
    top = db.q(
        "SELECT product_id, product_name, SUM(delivered) qty, SUM(total-refund-cost_total) pro FROM orders\n        WHERE created_at BETWEEN ? AND ? AND delivered>0 GROUP BY product_id ORDER BY pro DESC LIMIT 6",
        (a, b),
    )
    sups = db.q(
        "SELECT id, name, kind, enabled, status, balance, warn_balance, latency_ms, last_sync, last_error FROM suppliers ORDER BY priority, id"
    )
    cat = catalog()
    todo = {
        "failed": db.one(
            "SELECT COUNT(*) n FROM orders WHERE status IN ('failed','partial') AND created_at>?", (db.now() - 86400,)
        )["n"],
        "processing": db.one("SELECT COUNT(*) n FROM orders WHERE status='processing'")["n"],
        **db.one("SELECT COUNT(*) hold, COALESCE(SUM(hold_need),0) hold_need, MIN(code) hold_code FROM orders WHERE status='processing' AND hold_until>0"),
        "review": sum(1 for p in cat if p["status"] == "review"),
        "low_stock": sum(1 for p in cat if sellable(p) and p["stock"] < 10),
        "cost_up": sum(1 for p in cat if p["cost_delta"] > 0 and p["status"] == "active"),
        "low_margin": sum(1 for p in cat if p["low_margin"] and p["status"] == "active"),
        "bank": db.one("SELECT COUNT(*) n FROM bank_tx WHERE status='unmatched'")["n"],
        "warranty": db.one("SELECT COUNT(*) n FROM warranty_claims WHERE status='pending'")["n"],
        "warranty_unread": db.one(
            "SELECT COUNT(*) n FROM warranty_claims w WHERE w.status='pending' AND EXISTS (SELECT 1 FROM claim_msgs m WHERE m.claim_id=w.id AND m.sender='user' AND m.created_at>w.admin_seen)"
        )["n"],
        "sup_err": sum(1 for s in sups if s["enabled"] and s["status"] == "err"),
        "sup_low": sum(1 for s in sups if s["enabled"] and s["balance"] < s["warn_balance"]),
    }
    return {
        "ok": True,
        "cur": cur,
        "prev": prev,
        "today": sums(db.now() - (db.now() + 7 * 3600) % 86400, db.now()),
        "yday": sums(db.now() - (db.now() + 7 * 3600) % 86400 - 86400, db.now() - 86400),
        "series": buckets,
        "hourly": hourly,
        "top": top,
        "suppliers": sups,
        "supplier_total": sum(s["balance"] for s in sups if s["enabled"]),
        "days_left": wallet_days(sum(s["balance"] for s in sups if s["enabled"])),
        "todo": todo,
    }


def _costlog(a: int, b: int) -> Dict:
    """Lịch sử thay đổi giá nhập theo từng nguồn trong kỳ, kèm tỷ trọng mua của nguồn trong sản phẩm."""
    rows = db.q(
        "SELECT l.at, l.old_cost, l.new_cost, si.title, s.name AS sup, COALESCE(p.name,'') AS prod, si.id AS item_id "
        "FROM cost_log l JOIN supplier_items si ON si.id=l.item_id JOIN suppliers s ON s.id=l.supplier_id "
        "LEFT JOIN product_sources ps ON ps.item_id=si.id LEFT JOIN products p ON p.id=ps.product_id "
        "WHERE l.at>=? AND l.at<? ORDER BY l.at DESC LIMIT 1000",
        (a, b),
    )
    qty = {
        r["item_id"]: (r["q"], r["c"])
        for r in db.q(
            "SELECT item_id, SUM(qty) q, SUM(qty*unit_cost) c FROM order_parts WHERE status='ok' AND created_at>=? AND created_at<? GROUP BY item_id",
            (a, b),
        )
    }
    tot = sum(v[0] for v in qty.values()) or 1
    src = {}
    for r in rows:
        x = src.setdefault(
            r["item_id"], {"item_id": r["item_id"], "prod": r["prod"], "sup": r["sup"], "title": r["title"], "n": 0, "up": 0, "down": 0, "first": r["old_cost"], "last": r["new_cost"], "min": r["new_cost"], "max": r["new_cost"]}
        )
        x["n"] += 1
        x["up" if r["new_cost"] > r["old_cost"] else "down"] += 1
        x["first"] = r["old_cost"]
        x["min"] = min(x["min"], r["new_cost"], r["old_cost"])
        x["max"] = max(x["max"], r["new_cost"], r["old_cost"])
    for i, x in src.items():
        q = qty.get(i, (0, 0))
        x["bought"] = q[0]
        x["share"] = round(100 * q[0] / tot, 1)
        x["avg"] = round(q[1] / q[0]) if q[0] else 0
    return {"rows": [dict(r) for r in rows], "sources": sorted(src.values(), key=lambda v: -v["bought"])}


def _audience(a: int, b: int) -> Dict:
    """Khách hoạt động trong kỳ: thiết bị, hệ điều hành, trình duyệt, khu vực. Mỗi khách tính một lần theo lần đăng nhập mới nhất."""
    rows = db.q(
        "SELECT l.user_id, l.device, l.os, l.browser, l.country, l.region, l.city, "
        "(SELECT COUNT(*) FROM orders o WHERE o.user_id=l.user_id AND o.delivered>0) n, "
        "(SELECT COALESCE(SUM(o.total-o.refund),0) FROM orders o WHERE o.user_id=l.user_id AND o.delivered>0) spent "
        "FROM login_log l JOIN users u ON u.id=l.user_id WHERE u.role<>'admin' AND l.id IN "
        "(SELECT MAX(id) FROM login_log WHERE at BETWEEN ? AND ? GROUP BY user_id)",
        (a, b),
    )

    def agg(key):
        m: Dict[str, Dict[str, int]] = {}
        for r in rows:
            k = key(r) or "Chưa rõ"
            x = m.setdefault(k, {"users": 0, "buyers": 0, "orders": 0, "spent": 0})
            x["users"] += 1
            x["buyers"] += 1 if r["n"] else 0
            x["orders"] += r["n"]
            x["spent"] += r["spent"]
        return [{"k": k, **v} for k, v in sorted(m.items(), key=lambda t: -t[1]["spent"] - t[1]["users"])]

    return {
        "total": len(rows),
        "device": agg(lambda r: r["device"]),
        "os": agg(lambda r: r["os"]),
        "browser": agg(lambda r: r["browser"]),
        "region": agg(lambda r: r["region"] or r["country"]),
    }


@router.get("/api/admin/biz/drill")
async def adm_biz_drill(r: Request):
    """Chi tiết bấm từ bảng Kinh doanh: nguồn hàng theo sản phẩm, sản phẩm theo nguồn và khách, khách theo sản phẩm."""
    need_admin(r)
    a, b = day_range_opt(r)
    kind = r.query_params.get("kind", "")
    i = to_int(r.query_params.get("id"), 0)
    if kind == "sup":
        s = db.one("SELECT id, name, kind, enabled, status, balance, last_error, logo, contact FROM suppliers WHERE id=?", (i,))
        if not s:
            raise BizError(404, "Không thấy nguồn hàng")
        rows = db.q(
            "SELECT o.product_id id, o.product_name name, SUM(op.qty) qty, SUM(op.qty*op.unit_cost) cost, CAST(ROUND(SUM(op.qty*1.0*(o.total-o.refund)/MAX(1,(SELECT SUM(x.qty) FROM order_parts x WHERE x.order_id=o.id AND x.status='ok')))) AS INTEGER) rev, COUNT(DISTINCT o.id) orders "
            "FROM order_parts op JOIN orders o ON o.id=op.order_id WHERE op.supplier_id=? AND op.status='ok' AND op.created_at BETWEEN ? AND ? "
            "GROUP BY o.product_id ORDER BY rev DESC LIMIT 100",
            (i, a, b),
        )
        f = db.one(
            "SELECT SUM(CASE WHEN status='failed' THEN 1 ELSE 0 END) failed, COUNT(*) n FROM order_parts WHERE supplier_id=? AND created_at BETWEEN ? AND ?",
            (i, a, b),
        )
        inc = db.q(
            "SELECT started_at, ended_at, kind, message FROM sup_incidents WHERE supplier_id=? AND started_at<? AND (ended_at=0 OR ended_at>=?) ORDER BY started_at DESC LIMIT 50",
            (i, b, a),
        )
        users = db.q(
            "SELECT u.id, u.username name, COUNT(DISTINCT o.id) orders, SUM(op.qty) qty, CAST(ROUND(SUM(op.qty*1.0*(o.total-o.refund)/MAX(1,(SELECT SUM(x.qty) FROM order_parts x WHERE x.order_id=o.id AND x.status='ok')))) AS INTEGER) rev, MAX(o.created_at) last "
            "FROM order_parts op JOIN orders o ON o.id=op.order_id JOIN users u ON u.id=o.user_id WHERE op.supplier_id=? AND op.status='ok' AND u.role<>'admin' AND op.created_at BETWEEN ? AND ? GROUP BY u.id ORDER BY rev DESC LIMIT 200",
            (i, a, b),
        )
        errs = db.q(
            "SELECT op.created_at at, op.error, o.code, o.product_name name FROM order_parts op JOIN orders o ON o.id=op.order_id WHERE op.supplier_id=? AND op.status='failed' AND op.created_at BETWEEN ? AND ? ORDER BY op.created_at DESC LIMIT 100",
            (i, a, b),
        )
        war = db.one(
            "SELECT COUNT(DISTINCT w.id) n FROM warranty_claims w JOIN order_parts op ON op.order_id=w.order_id AND op.status='ok' WHERE op.supplier_id=? AND w.status NOT IN ('rejected','cancelled') AND w.created_at BETWEEN ? AND ?",
            (i, a, b),
        )["n"]
        tr = detail(kind, i, a, b)
        for x, v in zip(tr["rows"], supwallet.series(i, [x["t"] for x in tr["rows"]])):
            x["bal"] = v
        week = sum(int(x["cost"] or 0) for x in part_rows(db.now() - 7 * 86400, None) if x["supplier_id"] == i) / 7.0
        return {"ok": True, "kind": kind, "head": s, "rows": rows, "fail": f, "incidents": inc, "trend": tr, "users": users, "errs": errs, "war": war,
                "wal": supwallet.totals().get(i) or {"nap": 0, "dung": 0, "back": 0, "khac": 0, "n": 0, "open": 0, "top_at": 0}, "days": round(s["balance"] / week, 1) if week > 0 else None}
    if kind == "prod":
        p = db.one("SELECT id, name, enabled FROM products WHERE id=?", (i,))
        if not p:
            raise BizError(404, "Không thấy sản phẩm")
        by_sup = db.q(
            "SELECT s.id, s.name, s.logo, SUM(op.qty) qty, SUM(op.qty*op.unit_cost) cost, CAST(ROUND(SUM(op.qty*1.0*(o.total-o.refund)/MAX(1,(SELECT SUM(x.qty) FROM order_parts x WHERE x.order_id=o.id AND x.status='ok')))) AS INTEGER) rev "
            "FROM order_parts op JOIN orders o ON o.id=op.order_id JOIN suppliers s ON s.id=op.supplier_id "
            "WHERE o.product_id=? AND op.status='ok' AND op.created_at BETWEEN ? AND ? GROUP BY s.id ORDER BY rev DESC",
            (i, a, b),
        )
        by_user = db.q(
            "SELECT u.id, u.username name, COUNT(*) orders, SUM(o.delivered) qty, SUM(o.total-o.refund) rev FROM orders o JOIN users u ON u.id=o.user_id "
            "WHERE o.product_id=? AND u.role<>'admin' AND o.created_at BETWEEN ? AND ? GROUP BY u.id ORDER BY rev DESC LIMIT 100",
            (i, a, b),
        )
        return {"ok": True, "kind": kind, "head": p, "by_sup": by_sup, "by_user": by_user, "trend": detail(kind, i, a, b)}
    if kind == "user":
        u = db.one("SELECT id, username, balance FROM users WHERE id=?", (i,))
        if not u:
            raise BizError(404, "Không thấy khách")
        rows = db.q(
            "SELECT o.product_id id, o.product_name name, COUNT(*) orders, SUM(o.delivered) qty, SUM(o.total-o.refund) rev, SUM(o.total-o.refund-o.cost_total) profit "
            "FROM orders o WHERE o.user_id=? AND o.created_at BETWEEN ? AND ? GROUP BY o.product_id ORDER BY rev DESC LIMIT 50",
            (i, a, b),
        )
        return {"ok": True, "kind": kind, "head": u, "rows": rows, "trend": detail(kind, i, a, b)}
    raise BizError(400, "Loại chi tiết không hợp lệ")
