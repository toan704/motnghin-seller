import secrets
import sqlite3
from typing import Any, Dict

from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.core.text import fmt, normalize
from app.integrations import mailer
from app.integrations.payments import payment_client
from app.services.notify import notify
from app.services.orders import BANK_BINS


def bonus_pct(amount: int, w: Dict[str, Any]) -> float:
    tiers = sorted(w.get("tiers") or [], key=lambda t: -int(t.get("from", 0)))
    for t_ in tiers:
        if amount >= int(t_.get("from", 0)):
            return float(t_.get("pct", 0))
    return float(w.get("bonus_default", 0))


def topup_view(t: Dict[str, Any]) -> Dict[str, Any]:
    b = db.get_section("bank")
    exp = t["created_at"] + int(b.get("expire_sec", 900))
    return {
        "code": t["code"],
        "amount": t["amount"],
        "bonus": t["bonus"],
        "credited": t["credited"],
        "status": t["status"],
        "created_at": t["created_at"],
        "paid_at": t["paid_at"],
        "expires_at": exp,
        "bank": b.get("bank"),
        "account": b.get("account"),
        "owner": b.get("owner"),
        "qr": payment_client.build_qr(
            BANK_BINS.get(b.get("bank"), "970422"), b.get("account") or "0", t["amount"], t["code"]
        )
        if b.get("account") and t["status"] == "pending" and exp > db.now()  # mã đã xong hoặc hết hạn thì không vẽ QR
        else "",
    }


def create_topup(user: Dict[str, Any], amount: int) -> Dict[str, Any]:
    w = db.get_section("wallet")
    if amount < int(w["min_topup"]) or amount > int(w["max_topup"]):
        raise BizError(400, f"Nạp từ {fmt(w['min_topup'])} đến {fmt(w['max_topup'])}")
    if not db.get_section("bank").get("account"):
        raise BizError(503, "Hệ thống chưa cấu hình tài khoản nhận tiền, bạn gửi yêu cầu hỗ trợ giúp chúng tôi")
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    while True:
        code = "".join(secrets.choice(alphabet) for _ in range(10))
        if not db.one("SELECT 1 FROM topups WHERE code=?", (code,)):
            break
    bonus = int(amount * bonus_pct(amount, w) / 100)
    tid = db.ex(
        "INSERT INTO topups(code, user_id, amount, bonus, status, created_at) VALUES(?,?,?,?,?,?)",
        (code, user["id"], amount, bonus, "pending", db.now()),
    )
    t = db.one("SELECT * FROM topups WHERE id=?", (tid,))
    bus.publish("me", {"what": "topup", "code": t["code"]}, user_id=t["user_id"])
    bus.publish("admin", {"what": "bank"}, admin_only=True)
    return topup_view(t)


def credit_topup(t: Dict[str, Any], amount: int, tx_ref: str, actor: str = "bank") -> int:
    w = db.get_section("wallet")
    bonus = int(amount * bonus_pct(amount, w) / 100)
    with db.tx() as c:
        row = c.execute("SELECT status FROM topups WHERE id=?", (t["id"],)).fetchone()
        if row["status"] == "paid":
            return 0
        db.wallet_change(c, t["user_id"], amount, "topup", t["code"], "Nạp tiền", actor)
        if bonus:
            db.wallet_change(c, t["user_id"], bonus, "bonus", t["code"], f"Thưởng nạp {bonus_pct(amount, w):g}%", actor)
        c.execute(
            "UPDATE topups SET status='paid', credited=?, bonus=?, tx_ref=?, paid_at=? WHERE id=?",
            (amount + bonus, bonus, tx_ref, db.now(), t["id"]),
        )
    u = db.one("SELECT * FROM users WHERE id=?", (t["user_id"],))
    mailer.fire(
        u,
        "topup",
        "Nạp tiền thành công",
        [f"Đã cộng {fmt(amount + bonus)} vào ví" + (f" (gồm thưởng {fmt(bonus)})" if bonus else "")],
        {"tien": fmt(amount), "thuong": fmt(bonus) if bonus else "", "sodu": fmt(u["balance"]), "ma": t["code"]},
        [("Số tiền nạp", fmt(amount)), ("Thưởng", fmt(bonus) if bonus else ""), ("Mã giao dịch", t["code"]), ("Số dư ví", fmt(u["balance"]))],
    )
    notify("topup", f"<b>Nạp tiền</b>\n{u['username']}: {fmt(amount)}" + (f" + thưởng {fmt(bonus)}" if bonus else ""), card={"event": "topup", "title": f"{u['username']} vừa nạp {fmt(amount)}", "rows": [("Thưởng thêm", fmt(bonus) if bonus else "")]})
    bus.publish("me", {"what": "topup", "code": t["code"]}, user_id=t["user_id"])
    bus.publish("admin", {"what": "bank"}, admin_only=True)
    return amount + bonus


def _claim_bank(bid: int) -> bool:
    with db.tx() as c:
        return c.execute("UPDATE bank_tx SET status='matched' WHERE id=? AND status!='matched'", (bid,)).rowcount == 1


def _release_bank(bid: int) -> None:
    db.ex("UPDATE bank_tx SET status='unmatched' WHERE id=? AND status='matched' AND (ref IS NULL OR ref='')", (bid,))


async def on_payment(p: Dict[str, Any]) -> None:
    tx_id = str(p.get("transaction_id") or p.get("id") or "").strip()
    amount = int(p.get("amount") or 0)
    content = str(p.get("content") or "")
    if not tx_id or amount <= 0 or db.one("SELECT 1 FROM bank_seen WHERE tx_id=?", (tx_id,)):
        return
    try:
        bid = db.ex(
            "INSERT INTO bank_tx(tx_id, gate, amount, content, status, created_at) VALUES(?,?,?,?,?,?)",
            (tx_id, str(p.get("gate") or "BANK")[:20], amount, content[:300], "unmatched", db.now()),
        )
    except sqlite3.IntegrityError:
        return
    norm = normalize(content)
    for t in db.q(
        "SELECT * FROM topups WHERE status IN ('pending','expired','cancelled') AND created_at>? ORDER BY id DESC",
        (db.now() - 3 * 86400,),
    ):
        if t["code"] in norm:
            if not _claim_bank(bid):
                return
            if credit_topup(t, amount, tx_id) > 0:
                db.ex("UPDATE bank_tx SET ref=? WHERE id=?", (t["code"], bid))
                return
            _release_bank(bid)
            continue
    notify("unmatched", f"<b>Tiền vào chưa khớp</b>\n{fmt(amount)}\n{content[:80]}", card={"event": "unmatched", "title": f"{fmt(amount)} chưa rõ của khách nào", "rows": [("Nội dung chuyển", content[:120])]})
    bus.publish("admin", {"what": "bank"}, admin_only=True)


def match_bank_tx(bid: int, username: str, actor: str) -> None:
    b = db.one("SELECT * FROM bank_tx WHERE id=?", (bid,))
    if not b or b["status"] == "matched":
        raise BizError(400, "Giao dịch đã khớp hoặc không tồn tại")
    u = db.one("SELECT * FROM users WHERE username=?", (username.strip(),))
    if not u:
        raise BizError(404, "Không tìm thấy khách")
    if not _claim_bank(bid):
        raise BizError(400, "Giao dịch đã khớp hoặc không tồn tại")
    code = "".join(secrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(10))
    try:
        tid = db.ex(
            "INSERT INTO topups(code, user_id, amount, status, created_at) VALUES(?,?,?,?,?)",
            (code, u["id"], b["amount"], "pending", db.now()),
        )
        credit_topup(db.one("SELECT * FROM topups WHERE id=?", (tid,)), b["amount"], b["tx_id"], actor)
    except Exception:
        _release_bank(bid)
        raise
    db.ex("UPDATE bank_tx SET ref=? WHERE id=?", (code, bid))
    db.audit(actor, "bank.match", b["tx_id"], f"{username} {fmt(b['amount'])}")


def expire_topups() -> None:
    sec = int(db.get_section("bank").get("expire_sec", 900))
    rows = db.q(
        "SELECT t.code, t.amount, COALESCE(u.username,'?') AS username FROM topups t LEFT JOIN users u ON u.id=t.user_id "
        "WHERE t.status='pending' AND t.created_at<?",
        (db.now() - sec,),
    )
    if not rows:
        return
    db.ex("UPDATE topups SET status='expired' WHERE status='pending' AND created_at<?", (db.now() - sec,))
    for t in rows[:5]:
        notify("expired", f"<b>Mã nạp hết hạn</b>\n{t['username']}: {fmt(t['amount'])}, {t['code']}", cooldown=60)
