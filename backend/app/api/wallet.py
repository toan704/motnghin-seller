from fastapi import APIRouter, Request

from app.api.deps import body, limit, need_user, to_int
from app.core import database as db
from app.core.errors import BizError
from app.services.wallet import create_topup, topup_view

router = APIRouter()


@router.get("/api/wallet")
async def my_wallet(r: Request):
    u = need_user(r)
    tx = db.q(
        "SELECT amount, balance_after, kind, ref, note, created_at FROM wallet_tx WHERE user_id=? ORDER BY created_at DESC, id DESC LIMIT 2000",
        (u["id"],),
    )
    tops = [topup_view(t) for t in db.q("SELECT * FROM topups WHERE user_id=? ORDER BY id DESC LIMIT 50", (u["id"],))]
    return {"ok": True, "balance": u["balance"], "ledger": tx, "topups": tops}


@router.post("/api/topups")
async def new_topup(r: Request):
    u = need_user(r)
    limit(r, "topup", 6, 60)
    d = await body(r)
    return {"ok": True, "topup": create_topup(u, to_int(d.get("amount")))}


@router.get("/api/topups/{code}")
async def topup_status(code: str, r: Request):
    u = need_user(r)
    t = db.one("SELECT * FROM topups WHERE code=? AND user_id=?", (code, u["id"]))
    if not t:
        raise BizError(404, "Không tìm thấy mã nạp")
    return {
        "ok": True,
        "topup": topup_view(t),
        "balance": db.one("SELECT balance FROM users WHERE id=?", (u["id"],))["balance"],
    }


@router.post("/api/topups/{code}/cancel")
async def topup_cancel(code: str, r: Request):
    need_user(r)
    return {"ok": True}
