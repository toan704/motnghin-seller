from fastapi import APIRouter, Request

from app.api.deps import body, day_range, need_admin
from app.core import database as db
from app.services.wallet import match_bank_tx

router = APIRouter()


def bank_link() -> dict:
    """Trạng thái kết nối đọc giao dịch ngân hàng, để admin thấy ngay khi nạp tiền không chạy."""
    from app.jobs.scheduler import BANK_ERR

    b = db.get_section("bank")
    bn = str(b.get("bank") or "").lower()
    if not (b.get("vcb_login") and b.get("vcb_pass") and b.get("account")):
        return {"mode": "off", "text": "Chưa bật tự động, giao dịch ghép tay hoặc qua webhook"}
    if not ("vietcombank" in bn or bn == "vcb"):
        return {"mode": "off", "text": "Tự động chỉ hỗ trợ Vietcombank, ngân hàng khác dùng webhook"}
    if BANK_ERR.get("msg"):
        return {"mode": "err", "text": BANK_ERR["msg"]}
    try:
        from app.integrations.payments.vcb_client import _vcb_singleton as v

        s = v.status_dict()
    except Exception as e:
        return {"mode": "err", "text": f"Thiếu thư viện: {e}"}
    if s["last_error"]:
        return {"mode": "err", "text": s["last_error"]}
    if s["last_ok_at"]:
        return {"mode": "ok", "text": "Đang đọc giao dịch Vietcombank", "at": s["last_ok_at"]}
    return {"mode": "wait", "text": "Đang kết nối Vietcombank"}


@router.get("/api/admin/bank")
async def adm_bank(r: Request):
    need_admin(r)
    a, b = day_range(r)
    st = r.query_params.get("status", "")
    rows = db.q(
        "SELECT * FROM bank_tx WHERE created_at BETWEEN ? AND ?"
        + (" AND status=?" if st else "")
        + " ORDER BY created_at DESC, id DESC LIMIT 5000",
        (a, b, st) if st else (a, b),
    )
    tops = db.q(
        "SELECT t.*, u.username FROM topups t JOIN users u ON u.id=t.user_id WHERE t.created_at BETWEEN ? AND ? ORDER BY t.created_at DESC, t.id DESC LIMIT 5000",
        (a, b),
    )
    ledger = db.q(
        "SELECT w.*, u.username FROM wallet_tx w JOIN users u ON u.id=w.user_id WHERE w.created_at BETWEEN ? AND ? ORDER BY w.id DESC LIMIT 500",
        (a, b),
    )
    return {"ok": True, "bank": rows, "topups": tops, "ledger": ledger, "link": bank_link()}


@router.post("/api/admin/bank/{bid}/match")
async def adm_bank_match(bid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    match_bank_tx(bid, str(d.get("username", "")), a["username"])
    return {"ok": True}


@router.post("/api/admin/bank/{bid}/ignore")
async def adm_bank_ignore(bid: int, r: Request):
    a = need_admin(r)
    db.ex("UPDATE bank_tx SET status='ignored' WHERE id=? AND status='unmatched'", (bid,))
    db.audit(a["username"], "bank.ignore", str(bid))
    return {"ok": True}
