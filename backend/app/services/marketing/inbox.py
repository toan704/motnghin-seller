"""Đọc thư báo lỗi và thư xin hủy nhận trong hộp thư của chính các Gmail gửi, để không gửi tiếp vào địa chỉ hỏng hay người đã hủy.

Gmail nhận thư xong mới báo hộp thư không tồn tại bằng một thư từ mailer-daemon, nên lúc gửi không biết được.
Chỉ mở ở chế độ chỉ đọc, chỉ tìm hai loại thư trên, không xem thư khác, không đánh dấu hay xóa gì.
"""

import email
import email.policy
import imaplib
import re
import time
from typing import Any, Dict, List, Tuple

from app.core import database as db
from app.services.marketing import queue, senders

EVERY = 900  # mỗi Gmail 15 phút một lần, chỉ khi có gửi trong 3 ngày qua
_ADDR = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def fetch(row: Dict[str, Any], since: int) -> Tuple[List[str], List[str]]:
    """Trả (địa chỉ bị trả lại hẳn, mã hủy nhận)."""
    c = senders._creds(row)
    day = time.strftime("%d-%b-%Y", time.gmtime(since))
    bad, stop = [], []
    m = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=20)
    try:
        m.login(c["username"], c["password"])
        m.select("INBOX", readonly=True)
        for q, out in ((f'(FROM "mailer-daemon@googlemail.com" SINCE {day})', bad), (f'(SUBJECT "{senders.STOP}" SINCE {day})', stop)):
            ids = m.search(None, q)[1][0].split()[-200:]
            for i in ids:
                raw = m.fetch(i, "(BODY.PEEK[])")[1][0][1]
                if out is bad and _blocked(raw, row.get("spam_ok") or 0):
                    senders.spam(row["id"], "Thư bị trả lại vì nghi là thư rác")
                out += _bounced(raw) if out is bad else re.findall(senders.STOP + r"\s+([\w-]{8,})", str(email.message_from_bytes(raw, policy=email.policy.default)["Subject"]))
    finally:
        try:
            m.logout()
        except Exception:
            pass
    return bad, stop


def _blocked(raw: bytes, after: int) -> bool:
    """Thư bị trả lại với mã 5.7 và lời lẽ về thư rác, mới trong 3 ngày và sau lần cho dùng lại gần nhất."""
    from app.services.marketing import mailbox

    t = raw.decode("utf-8", "replace")
    d = re.search(r"^Date:\s*(.+)$", t, re.M)
    at = mailbox._when(d.group(1).strip()) if d else 0
    return at > max(after, db.now() - 3 * 86400) and bool(re.search(r"^Status:\s*5\.7", t, re.M) and re.search(r"unsolicited|spam|suspicious|likely|reputation|blocked", t, re.I))


def _bounced(raw: bytes) -> List[str]:
    """Chỉ lấy địa chỉ bị từ chối hẳn (5.x.x); báo chậm (4.x.x) thì bỏ qua. Mã 5.7 là bị chặn vì nội dung, không phải hộp thư hỏng."""
    t = raw.decode("utf-8", "replace")
    st = re.search(r"^Status:\s*(\d)\.(\d)", t, re.M)
    if not st or st.group(1) != "5" or st.group(2) == "7":
        return []
    x = re.search(r"^Final-Recipient:[^;\n]*;\s*(.+)$", t, re.M) or re.search(r"^X-Failed-Recipients:\s*(.+)$", t, re.M)
    return [a.lower() for a in _ADDR.findall(x.group(1))] if x else []


def apply(bad: List[str], stop: List[str]) -> int:
    n = 0
    for a in set(bad):
        c = db.one("SELECT id FROM contacts WHERE email=? AND status NOT IN ('unsubscribed','bounced') AND send_count>0", (a,))
        if c:
            queue.bounced(c["id"], "Hộp thư không tồn tại, thư bị trả lại")
            n += 1
    for k in set(stop):
        c = db.one("SELECT id FROM contacts WHERE unsub_token=? AND status<>'unsubscribed'", (k,))
        if c:
            queue.suppress(c["id"], "unsubscribed", "Người nhận tự hủy nhận thư")
            n += 1
    return n


def due() -> None:
    t = db.now()
    for r in db.q("SELECT * FROM sender_accounts WHERE status='active' AND provider<>'gmail_oauth' AND last_used_at>? AND inbox_at<? ORDER BY inbox_at LIMIT 2", (t - 3 * 86400, t - EVERY)):
        db.ex("UPDATE sender_accounts SET inbox_at=? WHERE id=?", (t, r["id"]))
        try:
            apply(*fetch(r, (r["inbox_at"] or t) - 86400))
        except Exception as e:  # hộp thư chưa bật IMAP hoặc mạng lỗi thì lần sau đọc lại, không ảnh hưởng việc gửi
            db.audit("system", "marketing.inbox", str(r["id"]), str(e)[:160])
