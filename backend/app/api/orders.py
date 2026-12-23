from fastapi import APIRouter, Request

from app.api.deps import body, limit, need_user, to_int
from app.core import database as db
from app.services.orders import order_view, place_order
from app.services.waitlist import my_waits, wait_add
from app.services.warranty import claims_views, war_info

router = APIRouter()


@router.post("/api/orders")
async def create_order(r: Request):
    u = need_user(r)
    limit(r, "order", 10, 10)
    d = await body(r)
    o, dup = await place_order(u, to_int(d.get("product_id")), to_int(d.get("qty"), 1), "web", d.get("client_ref"), str(d.get("email") or ""))
    bal = db.one("SELECT balance FROM users WHERE id=?", (u["id"],))["balance"]
    return {"ok": True, "order": order_view(o), "duplicated": dup, "balance": bal}


@router.post("/api/me/waitlist")
async def wait_post(r: Request):
    u = need_user(r)
    limit(r, "wait", 10, 60)
    d = await body(r)
    wait_add(u, to_int(d.get("product_id")), to_int(d.get("qty"), 1))
    return {"ok": True}


@router.get("/api/me/waitlist")
async def wait_get(r: Request):
    u = need_user(r)
    return {"ok": True, "products": my_waits(u["id"])}


@router.get("/api/orders")
async def my_orders(r: Request, limit_: int = 100, q: str = ""):
    u = need_user(r)
    rows = db.q("SELECT * FROM orders WHERE user_id=? ORDER BY created_at DESC, id DESC LIMIT ?", (u["id"], max(1, min(2000, limit_))))
    out = [order_view(o) for o in rows]
    ids = [o["id"] for o in rows]
    if ids:
        cls = db.q(
            f"SELECT w.*, o.code, o.product_name FROM warranty_claims w JOIN orders o ON o.id=w.order_id WHERE w.order_id IN ({','.join(str(int(i)) for i in ids)}) ORDER BY w.id DESC"
        )
        by: dict = {}
        for c in claims_views(cls):
            by.setdefault(c["order"], []).append({**c, "admin_note": c["note"]})
        nowt = db.now()
        for o, v in zip(rows, out, strict=False):
            v["war"] = war_info(o, by.get(o["code"], []), nowt)
    if q:
        ql = q.lower()
        out = [
            o
            for o in out
            if ql in o["code"].lower() or ql in o["product_name"].lower() or any(ql in a.lower() for a in o["accounts"])
        ]
    return {"ok": True, "orders": out}
