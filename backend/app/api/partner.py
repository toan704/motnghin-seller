"""API cho đại lý (/api/v1) và phần quản lý khóa trong web. Đại lý không bao giờ thấy nguồn hàng, giá nhập."""

from typing import Any, Dict

from fastapi import APIRouter, Request

from app.api.deps import COOKIE_BACK, body, ip_of, limit, me, need_admin, need_user, to_int
from app.core import database as db
from app.core import security
from app.core.errors import BizError
from app.core.events import bus
from app.services import partner as pt
from app.services.catalog import can_see, catalog, public_product, sellable
from app.services.orders import order_view, place_order
from app.services.wallet import create_topup, topup_view

router = APIRouter()


def agent(r: Request, buy: bool = False) -> Dict[str, Any]:
    h = r.headers.get("authorization", "")
    raw = h[7:].strip() if h[:7].lower() == "bearer " else r.headers.get("x-api-key", "").strip()
    if not raw:
        raise BizError(401, "Thiếu khóa API trong tiêu đề Authorization", "no_key")
    if raw == pt.TRY:
        return pt.auth_session(me(r), bool(r.cookies.get(COOKIE_BACK)))
    return pt.auth(raw, ip_of(r), buy)


def _prod(p: Dict[str, Any]) -> Dict[str, Any]:
    v = public_product(p)
    return {
        "id": v["id"],
        "sku": v["sku"],
        "name": v["name"],
        "category": v["category"],
        "description": v["description"],
        "image": v["image"],
        "price": v["price"],
        "stock": v["stock"],
        "max_qty": v["max_qty"],
        "need_email": bool(v["need"]),
        "warranty_days": v["warranty_days"],
    }


def _order(o: Dict[str, Any], full: bool = True) -> Dict[str, Any]:
    v = order_view(o)
    out = {k: v[k] for k in ("code", "status", "product_id", "product_name", "qty", "delivered", "unit_price", "total", "refund", "email", "created_at", "warranty_until", "error")}
    out["ref"] = v["client_ref"] or ""
    if full:
        out["accounts"] = v["accounts"]
    return out


def _topup(t: Dict[str, Any]) -> Dict[str, Any]:
    v = topup_view(t)
    return {k: v[k] for k in ("code", "status", "amount", "bonus", "credited", "bank", "account", "owner", "qr", "created_at", "expires_at", "paid_at")} | {"content": v["code"]}


def _page(r: Request) -> tuple:
    return max(1, to_int(r.query_params.get("page"), 1)), max(1, min(100, to_int(r.query_params.get("limit"), 20)))


def _bal(uid: int) -> int:
    return db.one("SELECT balance FROM users WHERE id=?", (uid,))["balance"]


@router.get("/api/v1/balance")
async def v1_balance(r: Request):
    u = agent(r)
    return {"ok": True, "username": u["username"], "balance": u["balance"]}


@router.get("/api/v1/products")
async def v1_products(r: Request):
    u = agent(r)
    q = r.query_params.get("q", "").strip().lower()
    stock = r.query_params.get("in_stock") in ("1", "true")
    l = [_prod(p) for p in catalog() if sellable(p) and can_see(p, u)]
    return {"ok": True, "products": [p for p in l if (not q or q in p["name"].lower() or q in p["sku"].lower()) and (not stock or p["stock"] > 0)]}


@router.get("/api/v1/products/{pid}")
async def v1_product(pid: int, r: Request):
    u = agent(r)
    l = catalog(pid)
    if not l or not sellable(l[0]) or not can_see(l[0], u):
        raise BizError(404, "Sản phẩm không tồn tại hoặc tạm ngừng bán", "not_found")
    return {"ok": True, "product": _prod(l[0])}


@router.post("/api/v1/orders")
async def v1_order(r: Request):
    u = agent(r, True)
    if not security.limiter.allow(f"apiorder:{u['id']}", max(1, int(pt.conf().get("order_per_min") or 30)), 60):
        raise BizError(429, "Đặt đơn quá nhanh, thử lại sau ít giây", "rate_limited")
    d = await body(r)
    pid, qty, ref = to_int(d.get("product_id")), to_int(d.get("qty"), 1), str(d.get("ref") or "").strip()
    if not ref:
        raise BizError(400, "Thiếu ref, mã riêng của bạn cho đơn này", "need_ref")
    if len(ref) > 64:
        raise BizError(400, "Mã ref dài tối đa 64 ký tự", "bad_ref")
    o, dup = await place_order(u, pid, qty, "api", ref, str(d.get("email") or ""))
    if dup and (o["product_id"] != pid or o["qty"] != qty):
        raise BizError(409, "Mã ref này đã dùng cho một đơn khác", "ref_used")
    return {"ok": True, "duplicated": dup, "order": _order(o), "balance": _bal(u["id"])}


@router.get("/api/v1/orders")
async def v1_orders(r: Request):
    u = agent(r)
    pg, n = _page(r)
    w, a = "user_id=?", [u["id"]]
    for col, key in (("client_ref", "ref"), ("status", "status")):
        if r.query_params.get(key):
            w += f" AND {col}=?"
            a.append(r.query_params[key])
    tot = db.one(f"SELECT COUNT(*) n FROM orders WHERE {w}", tuple(a))["n"]
    rows = db.q(f"SELECT * FROM orders WHERE {w} ORDER BY id DESC LIMIT ? OFFSET ?", (*a, n, (pg - 1) * n))
    return {"ok": True, "total": tot, "page": pg, "orders": [_order(o, False) for o in rows]}


@router.get("/api/v1/orders/{code}")
async def v1_order_get(code: str, r: Request):
    u = agent(r)
    o = db.one("SELECT * FROM orders WHERE user_id=? AND code=?", (u["id"], code))
    if not o:
        raise BizError(404, "Không tìm thấy đơn hàng", "not_found")
    return {"ok": True, "order": _order(o)}


@router.post("/api/v1/topups")
async def v1_topup(r: Request):
    u = agent(r, True)
    if not security.limiter.allow(f"apitopup:{u['id']}", 6, 60):
        raise BizError(429, "Tạo mã nạp quá nhanh, thử lại sau ít giây", "rate_limited")
    t = create_topup(u, to_int((await body(r)).get("amount")))
    return {"ok": True, "topup": _topup(db.one("SELECT * FROM topups WHERE code=?", (t["code"],)))}


@router.get("/api/v1/topups/{code}")
async def v1_topup_get(code: str, r: Request):
    u = agent(r)
    t = db.one("SELECT * FROM topups WHERE user_id=? AND code=?", (u["id"], code))
    if not t:
        raise BizError(404, "Không tìm thấy mã nạp", "not_found")
    return {"ok": True, "topup": _topup(t), "balance": u["balance"]}


@router.get("/api/v1/wallet")
async def v1_wallet(r: Request):
    u = agent(r)
    pg, n = _page(r)
    tot = db.one("SELECT COUNT(*) n FROM wallet_tx WHERE user_id=?", (u["id"],))["n"]
    rows = db.q(
        "SELECT amount, balance_after, kind, ref, created_at FROM wallet_tx WHERE user_id=? ORDER BY id DESC LIMIT ? OFFSET ?",
        (u["id"], n, (pg - 1) * n),
    )
    return {"ok": True, "total": tot, "page": pg, "balance": u["balance"], "entries": rows}


# Quản lý khóa trong web: dùng phiên đăng nhập, không dùng khóa API


def _owner(r: Request) -> Dict[str, Any]:
    u = need_user(r)
    if r.cookies.get(COOKIE_BACK):
        raise BizError(403, "Đang xem hộ khách nên không tạo hoặc xóa khóa API được", "forbidden")
    return u


@router.get("/api/me/keys")
async def my_keys(r: Request):
    return {"ok": True, "keys": pt.keys_of(need_user(r)["id"]), "max": pt.MAX_KEYS}


@router.post("/api/me/keys")
async def my_key_new(r: Request):
    u = _owner(r)
    limit(r, "apikey", 10, 600)
    d = await body(r)
    out = pt.create(u["id"], str(d.get("name") or ""), bool(d.get("buy", True)), d.get("ips"), bool(d.get("replace")))
    db.audit(u["username"], "api.key", str(u["id"]), str(d.get("name") or "")[:40])
    return {"ok": True, **out}


@router.delete("/api/me/keys/{kid}")
async def my_key_del(kid: int, r: Request):
    u = _owner(r)
    k = pt.revoke(kid, u["id"])
    db.audit(u["username"], "api.revoke", str(u["id"]), k["name"])
    return {"ok": True, "keys": pt.keys_of(u["id"])}


@router.get("/api/admin/api")
async def adm_api(r: Request):
    need_admin(r)
    return {"ok": True, **pt.admin_view()}


@router.put("/api/admin/api")
async def adm_api_put(r: Request):
    a = need_admin(r)
    d, cf = await body(r), dict(pt.conf())
    if "on" in d:
        cf["api_on"] = bool(d["on"])
    if "rate" in d:
        cf["rate_per_min"] = max(10, min(600, to_int(d["rate"], 120)))
    db.put_section("agent", cf)
    db.audit(a["username"], "settings.update", "agent")
    bus.publish("catalog")
    return {"ok": True, **pt.admin_view()}


@router.delete("/api/admin/api/keys/{kid}")
async def adm_api_del(kid: int, r: Request):
    a = need_admin(r)
    k = pt.revoke(kid)
    db.audit(a["username"], "api.revoke", str(k["user_id"]), k["name"])
    return {"ok": True, **pt.admin_view()}
