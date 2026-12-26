import asyncio
import re
import smtplib
import ssl
import time
from email.message import EmailMessage
from email.utils import formataddr

from app.core import database as db

EMAIL_RE = re.compile("^[A-Za-z0-9._%+\\-]{1,64}@[A-Za-z0-9.\\-]{1,190}\\.[A-Za-z]{2,}$")
JOBS = {}
_sent_day = {"d": "", "n": 0}
DAILY_LIMIT = 450


def cfg() -> dict:
    return db.get_section("mail")


def ready() -> bool:
    c = cfg()
    return bool(c.get("on") and c.get("user") and c.get("pass"))


def clean_pass(p: str) -> str:
    return re.sub("\\s+", "", p or "")


def _err_text(e: Exception) -> str:
    s = str(e)
    if isinstance(e, smtplib.SMTPAuthenticationError) or "535" in s or "Username and Password" in s:
        return "Gmail hoặc mật khẩu ứng dụng chưa đúng. Cần bật xác minh 2 bước rồi tạo mật khẩu ứng dụng 16 ký tự."
    if isinstance(e, (TimeoutError, OSError)):
        return "Không kết nối được Gmail. Kiểm tra mạng của máy chủ."
    return s[:160] or "Gửi thư lỗi"


def _send_sync(user: str, pw: str, from_name: str, to: str, subject: str, html_body: str, text_body: str, images: dict = None) -> None:
    m = EmailMessage()
    m["Subject"] = " ".join(str(subject).split())  # tiêu đề có xuống dòng thì thư không gửi được
    m["From"] = formataddr((from_name or user, user))
    m["To"] = to
    m["Auto-Submitted"] = "auto-generated"  # thư máy: hộp thư khác không tự trả lời, Hộp thư của web cũng bỏ qua
    m.set_content(text_body or re.sub("<[^>]+>", "", html_body))
    m.add_alternative(html_body, subtype="html")
    for cid, path in (images or {}).items():  # ảnh nằm trong thư, không phụ thuộc web có mở ra ngoài hay không
        m.get_payload()[1].add_related(path.read_bytes(), "image", path.suffix[1:], cid=f"<{cid}>", filename=f"{cid}{path.suffix}", disposition="inline")
    ctx = ssl.create_default_context()
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as s:
        s.starttls(context=ctx)
        s.login(user, pw)
        s.send_message(m)


async def send(
    to: str, subject: str, html_body: str, text_body: str = "", *, user: str = "", pw: str = "", from_name: str = "", images: dict = None
) -> tuple:
    c = cfg()
    user, pw, from_name = (
        user or c.get("user", ""),
        clean_pass(pw or c.get("pass", "")),
        from_name or c.get("from_name", "") or db.get_section("shop").get("name", ""),
    )
    if not user or not pw:
        return (False, "Chưa nhập Gmail và mật khẩu ứng dụng")
    if not EMAIL_RE.match(to or ""):
        return (False, "Địa chỉ nhận không hợp lệ")
    day = time.strftime("%Y%m%d")
    if _sent_day["d"] != day:
        _sent_day.update(d=day, n=0)
    if _sent_day["n"] >= DAILY_LIMIT:
        return (False, "Đã chạm giới hạn thư mỗi ngày của Gmail")
    try:
        await asyncio.to_thread(_send_sync, user, pw, from_name, to, subject, html_body, text_body, images)
        _sent_day["n"] += 1
        return (True, "")
    except Exception as e:
        return (False, _err_text(e))


def email_of(u: dict) -> str:
    e = (u.get("email") or "").strip()
    if not e and "@" in (u.get("username") or ""):
        e = u["username"]
    return e if EMAIL_RE.match(e or "") else ""


def fire(user_row: dict, kind: str, title: str, lines: list, data: dict = None, rows: list = None) -> None:
    """Báo cho khách: vào hộp thông báo trên web, và gửi thư theo mẫu `kind` nếu chủ shop bật."""
    from app.services import inbox, mailtpl

    event = mailtpl.KINDS[kind]["ev"]
    try:
        inbox.to_user(int(user_row.get("id") or 0), event, title, lines)
    except Exception:
        pass
    try:
        if not ready() or not (cfg().get("events") or {}).get(event, False) or user_row.get("mail_off"):
            return
        to = email_of(user_row)
        if not to:
            return
        m = mailtpl.render(kind, {"ten": name_of(user_row), "taikhoan": user_row.get("username") or "", **(data or {})}, rows)

        async def run():
            ok, err = await send(to, m["subject"], m["html"], m["text"], images=m["images"])
            if not ok:
                db.audit("system", "mail.fail", to, err)

        asyncio.get_running_loop().create_task(run())
    except RuntimeError:
        pass
    except Exception as e:
        db.audit("system", "mail.fail", str(user_row.get("username") or ""), str(e)[:160])


def name_of(u: dict) -> str:
    n = (u.get("full_name") or "").strip()
    return n or (u.get("username") or "bạn").split("@")[0]


def audience_rows(kind: str) -> list:
    base = "SELECT id, username, email, balance, mail_off FROM users WHERE role<>'admin' AND blocked=0"
    if kind == "balance":
        base += " AND balance>0"
    elif kind == "idle":
        base += f" AND id NOT IN (SELECT user_id FROM orders WHERE created_at>{db.now() - 30 * 86400})"
    elif kind == "buyers":
        base += " AND id IN (SELECT user_id FROM orders WHERE delivered>0)"
    rows = db.q(base)
    out = []
    for r in rows:
        if r["mail_off"]:
            continue
        e = email_of(r)
        if e:
            out.append({"id": r["id"], "email": e, "name": name_of(r)})
    return out


async def bulk(job_id: str, kind: str, subject: str, text: str, actor: str) -> None:
    from app.services import mailtpl

    j = JOBS[job_id]
    rows = audience_rows(kind)
    j.update(total=len(rows), sent=0, failed=0, state="running", err="")
    for r in rows:
        m = mailtpl.render("bulk", {"ten": r["name"]}, None, {"subject": subject, "title": subject, "body": text})
        ok, err = await send(r["email"], m["subject"], m["html"], m["text"], images=m["images"])
        if ok:
            j["sent"] += 1
        else:
            j["failed"] += 1
            j["err"] = err
            if "giới hạn" in err or "mật khẩu ứng dụng" in err:
                break
        await asyncio.sleep(0.7)
    j["state"] = "done"
    db.audit(actor, "mail.bulk", job_id, f"{j['sent']}/{j['total']} thư")
