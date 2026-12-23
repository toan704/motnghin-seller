import json
import secrets

from fastapi import APIRouter, Request

from app.api.deps import body, to_int
from app.core import database as db
from app.core.errors import BizError
from app.services.wallet import on_payment

router = APIRouter()


def _check_token(r: Request, extra: str = "") -> None:
    tok = str(db.get_section("bank").get("webhook_token") or "")
    got = (
        extra
        or r.headers.get("authorization", "").replace("Apikey", "").replace("Bearer", "").strip()
        or r.headers.get("secure-token", "")
        or r.query_params.get("token", "")
    )
    if not tok or not secrets.compare_digest(tok, str(got)):
        raise BizError(401, "Sai token webhook")


@router.post("/api/pay/webhook")
@router.post("/api/payment/webhook")
async def pay_generic(r: Request):
    d = await body(r)
    _check_token(r, str(d.get("token") or ""))
    p = d.get("payment") if isinstance(d.get("payment"), dict) else d
    rows = d.get("data") if isinstance(d.get("data"), list) else [p]
    n = 0
    for q in rows:
        if not isinstance(q, dict):
            continue
        if str(q.get("transferType") or "in").lower() == "out":
            continue
        tx = q.get("transaction_id") or q.get("id") or q.get("tid") or q.get("referenceCode") or q.get("reference")
        amt = to_int(q.get("amount") or q.get("transferAmount") or q.get("transfer_amount"))
        cont = q.get("content") or q.get("description") or q.get("transferContent") or ""
        if not tx or amt <= 0:
            db.audit("webhook", "webhook.unparsed", "", json.dumps(q, ensure_ascii=False)[:300])
            continue
        await on_payment(
            {"transaction_id": tx, "gate": q.get("gate") or q.get("gateway") or "BANK", "amount": amt, "content": cont}
        )
        n += 1
    if not n:
        raise BizError(400, "Không đọc được giao dịch trong webhook")
    return {"ok": True}
