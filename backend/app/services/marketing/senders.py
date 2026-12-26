"""Kho Gmail: giữ mật khẩu, email và số khôi phục (mã hóa), đồng thời là tài khoản gửi thư khi có mật khẩu ứng dụng.

Trạng thái: stored (chỉ cất giữ, chưa gửi được), active, paused, error.
"""

import base64
import json
import re
import smtplib
import ssl
import threading
import time
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from typing import Any, Dict, List, Optional

from app.core import database as db
from app.core import security
from app.core.errors import BizError
from app.integrations.mailer import EMAIL_RE
from app.services.marketing import design, schema

GMAIL = ("smtp.gmail.com", 587, "starttls")
PROBE_EVERY = 600
NEVER_AGAIN = 4_000_000_000
FAIL_LIMIT = 3
STOP = "HUYNHANTHU"  # tiêu đề thư khi người nhận bấm Hủy đăng ký ngay trong Gmail
MAX_ADD = 500


class SendError(Exception):
    """kind: auth | busy | quota | recipient | other_perm | temp | conn"""

    def __init__(self, kind: str, msg: str):
        super().__init__(msg)
        self.kind, self.msg = kind, msg


def today() -> str:
    return time.strftime("%Y%m%d")


def _creds(row: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return json.loads(security.unseal(row.get("credentials_encrypted") or "") or "{}")
    except ValueError:
        return {}


def _vault(row: Dict[str, Any]) -> Dict[str, str]:
    try:
        k = json.loads(security.unseal(row.get("vault_enc") or "") or "{}")
    except ValueError:
        return {}
    if not k.get("totp"):  # bản trước chưa có ô 2FA nên mã hay nằm chung ô mật khẩu
        m = _IN_PW.search(k.get("pw") or "")
        if m:
            k["pw"], k["totp"] = k["pw"][: m.start()].strip(), re.sub(r"\s+", "", m.group(1)).upper()
    return k


_IN_PW = re.compile(r"[\s|/,;-]*\b2\s?fa\b\s*[:=]?\s*((?:[a-z2-7]{4}\s?){4,16})\s*$", re.I)
TOTP = re.compile(r"[A-Z2-7]{16,64}")


def totp_key(v: Any) -> str:
    """Khóa 2FA: nhận cả chuỗi có khoảng trắng lẫn đường dẫn otpauth trong mã QR."""
    s = str(v or "").strip()
    m = re.search(r"[?&]secret=([^&\s]+)", s, re.I)
    s = re.sub(r"^2\s?fa\s*[:=]?|[\s-]+|=+$", "", m.group(1) if m else s, flags=re.I).upper()
    if s and not TOTP.fullmatch(s):
        raise BizError(400, "Mã 2FA là chuỗi chữ và số Google cho khi bật xác minh, từ 16 ký tự")
    return s


def view(r: Dict[str, Any]) -> Dict[str, Any]:
    """Đủ mọi thông tin đã cất, kể cả mật khẩu: kho này để quản trị xem và chép thẳng. Chỉ quản trị gọi được; trong cơ sở dữ liệu vẫn mã hóa."""
    c, k = _creds(r), _vault(r)
    sent = r["sent_today"] if r["quota_day"] == today() else 0
    em = c.get("username", "")
    cap = r.get("cap", r["daily_quota"])
    return {
        "id": r["id"],
        "provider": r["provider"],
        "from_name": r["from_name"],
        "email": em,
        "pw": k.get("pw", ""),
        "password": _spaced(c.get("password", "")),
        "totp": k.get("totp", ""),
        "remail": k.get("remail", ""),
        "rphone": k.get("rphone", ""),
        "label": "" if r["label"] == em else r["label"],
        "link": [k for k, on in (("app", c.get("password")), ("google", c.get("refresh_token"))) if on],
        "status": r["status"],
        "daily_quota": r["daily_quota"],
        "cap": cap,
        "sent_today": sent,
        "left_today": left(r),
        "bench": bool(r.get("bench")),
        "rest_until": r["rest_until"] if r["rest_until"] > db.now() else 0,
        "last_error": r["last_error"],
        "spam_at": r["spam_at"],
        "spam_why": r["spam_why"],
        "good_at": r["good_at"],
        "last_used_at": r["last_used_at"],
    }


def _spaced(p: str) -> str:
    """Mật khẩu ứng dụng viết theo nhóm bốn chữ như Google hiển thị."""
    return " ".join(p[i : i + 4] for i in range(0, len(p), 4))


def all_rows() -> List[Dict[str, Any]]:
    schema.ensure()
    return db.q("SELECT * FROM sender_accounts ORDER BY id")


def get(i: int) -> Dict[str, Any]:
    schema.ensure()
    r = db.one("SELECT * FROM sender_accounts WHERE id=?", (int(i),))
    if not r:
        raise BizError(404, "Không tìm thấy tài khoản gửi")
    return r


# Số thư mỗi ngày trong những ngày gửi đầu tiên của một Gmail. Google khuyên tăng dần, không cho con số; đây là mức thận trọng của hệ thống.
RAMP = (50, 80, 120, 180, 260, 350, 450)
LIMIT_GMAIL, LIMIT_WORK = 500, 2000  # trần Google công bố cho 24 giờ: Gmail thường và Google Workspace
_hist: Dict[str, Any] = {"t": 0.0, "db": "", "m": {}}


def _history() -> Dict[int, Dict[str, int]]:
    """Mỗi Gmail: đã gửi trong bao nhiêu ngày trước hôm nay, và bao nhiêu thư trong 24 giờ qua. Nhớ tạm 30 giây."""
    from app.core import config

    if time.time() - _hist["t"] > 30 or _hist["db"] != str(config.DB_PATH):
        rows = db.q(
            "SELECT sender_account_id i, COUNT(DISTINCT CASE WHEN date(sent_at,'unixepoch','localtime')<date('now','localtime') THEN date(sent_at,'unixepoch','localtime') END) days, "
            "SUM(sent_at>?) h24 FROM campaign_logs WHERE sent_at IS NOT NULL GROUP BY sender_account_id",
            (db.now() - 86400,),
        )
        _hist.update(t=time.time(), db=str(config.DB_PATH), m={r["i"]: r for r in rows})
    return _hist["m"]


def warmup() -> bool:
    schema.ensure()
    return bool(db.one("SELECT warmup FROM marketing_settings WHERE id=1")["warmup"])


def set_warmup(on: Any) -> None:
    schema.ensure()
    db.ex("UPDATE marketing_settings SET warmup=? WHERE id=1", (1 if on else 0,))


def live() -> List[Dict[str, Any]]:
    """Mọi Gmail kèm `cap`: số thư được gửi hôm nay sau khi tính tăng dần và trần 24 giờ của Google."""
    st = db.one("SELECT warmup, daily_max, max_gmails FROM marketing_settings WHERE id=1")
    warm, h, out, on = bool(st["warmup"]), _history(), [], 0
    for r in all_rows():
        r = roll_day(r)
        x = h.get(r["id"]) or {"days": 0, "h24": 0}
        cap = min(r["daily_quota"], RAMP[min(x["days"], len(RAMP) - 1)]) if warm and x["days"] < len(RAMP) else r["daily_quota"]
        top = LIMIT_GMAIL if r["provider"] != "gmail_oauth" or r["daily_quota"] <= LIMIT_GMAIL else LIMIT_WORK
        old = max(0, x["h24"] - r["sent_today"])  # thư gửi tối qua vẫn nằm trong 24 giờ
        r["cap"] = max(0, min(cap, st["daily_max"], top - old))
        r["day"] = min(r["daily_quota"], st["daily_max"])
        if r["status"] == "active" and r["rest_until"] <= db.now():
            on += 1
            if st["max_gmails"] and on > st["max_gmails"]:  # dự phòng: chỉ vào thay khi Gmail phía trước lỗi hoặc phải nghỉ
                r["bench"], r["cap"], r["day"] = True, 0, 0
        out.append(r)
    return out


def listing() -> List[Dict[str, Any]]:
    run = {r["id"]: r["name"] for r in db.q("SELECT id, name FROM campaigns WHERE status='running'")}
    box = {r["acc_id"]: r["error"] for r in db.q("SELECT acc_id, error FROM box_sync WHERE error<>''")}
    pic = {r["e"]: r["picture"] for r in db.q("SELECT lower(email) e, picture FROM users WHERE email<>'' AND picture<>''")}
    return [{**(v := view(r)), "pic": pic.get(v["email"], ""), "run": run.get(r["run_id"], ""), "read_error": box.get(r["id"], "") if r["status"] != "stored" else ""} for r in live()]


_mail: Dict[str, str] = {}


def email(r: Dict[str, Any]) -> str:
    """Địa chỉ của một Gmail, nhớ lại để khỏi giải mã mỗi nhịp."""
    k = r["credentials_encrypted"]
    if k not in _mail:
        if len(_mail) > 5000:
            _mail.clear()
        _mail[k] = _creds(r).get("username") or r["label"]
    return _mail[k]


def brief(rows: List[Dict[str, Any]], size: int = 60) -> Dict[str, Any]:
    """Gmail nào đang làm gì: đang gửi cho đợt nào, rảnh, nghỉ tới mai, hay có lỗi. Đang gửi đứng trước."""
    run = {r["id"]: r["name"] for r in db.q("SELECT id, name FROM campaigns WHERE status='running'")}
    out = []
    for r in rows:
        if r["status"] == "stored":
            continue
        st = "err" if r["status"] == "error" else "off" if r["status"] != "active" else "bench" if r.get("bench") else "rest" if not usable(r) else "run" if r["run_id"] in run else "idle"
        out.append({"id": r["id"], "email": email(r), "st": st, "run": run.get(r["run_id"], "") if st == "run" else "", "run_id": r["run_id"] if st == "run" else 0, "sent": r["sent_today"] if r["quota_day"] == today() else 0, "cap": r["cap"]})
    order = {"run": 0, "idle": 1, "err": 2, "rest": 3, "bench": 4, "off": 5}
    out.sort(key=lambda x: (order[x["st"]], x["run_id"], x["id"]))
    return {"n": {k: sum(1 for x in out if x["st"] == k) for k in order}, "rows": out[:size]}


def per_day(r: Dict[str, Any]) -> int:
    """Số thư một ngày của những ngày sau, để tính lúc nào xong."""
    return min(r.get("day", r["daily_quota"]), r["daily_quota"], r.get("cap") or r["daily_quota"])


def left(r: Dict[str, Any]) -> int:
    if r["status"] != "active" or r.get("rest_until", 0) > db.now():
        return 0
    return max(0, r.get("cap", r["daily_quota"]) - (r["sent_today"] if r["quota_day"] == today() else 0))


def usable(r: Dict[str, Any]) -> bool:
    return left(r) > 0


def _vault_in(d: Dict[str, Any], old: Dict[str, str]) -> Dict[str, str]:
    k = dict(old)
    if d.get("pw") is not None:
        k["pw"] = str(d["pw"]).strip()[:200]
    if d.get("totp") is not None:
        k["totp"] = totp_key(d["totp"])
    if d.get("remail") is not None:
        k["remail"] = str(d["remail"]).strip().lower()
        if k["remail"] and not EMAIL_RE.match(k["remail"]):
            raise BizError(400, "Email khôi phục không đúng")
    if d.get("rphone") is not None:
        k["rphone"] = re.sub(r"[^\d+]", "", str(d["rphone"]))
        if k["rphone"] and not re.fullmatch(r"\+?\d{8,15}", k["rphone"]):
            raise BizError(400, "Số điện thoại khôi phục không đúng")
    return k


def save(d: Dict[str, Any], sid: int = 0) -> Dict[str, Any]:
    """d: email, pw (mật khẩu Gmail), password (mật khẩu ứng dụng), remail, rphone, label (ghi chú), from_name, daily_quota."""
    schema.ensure()
    old = get(sid) if sid else {}
    c = _creds(old) if old else {}
    c["host"], c["port"], c["security"] = GMAIL
    if d.get("email") is not None and old.get("provider") != "gmail_oauth":
        c["username"] = str(d["email"]).strip().lower()
    if not EMAIL_RE.match(c.get("username") or ""):
        raise BizError(400, "Địa chỉ Gmail không đúng")
    if not c["username"].endswith(("@gmail.com", "@googlemail.com")):
        raise BizError(400, "Chỉ dùng được tài khoản có đuôi @gmail.com")
    if any(r["id"] != sid and _creds(r).get("username") == c["username"] for r in all_rows()):
        raise BizError(409, "Gmail này đã có trong kho")
    if d.get("password") == "" and old:
        c.pop("password", None)
    elif d.get("password"):
        c["password"] = re.sub(r"[\s-]+", "", str(d["password"]))
        if not re.fullmatch(r"[a-z]{16}", c["password"], re.I):
            raise BizError(400, "Mật khẩu ứng dụng gồm đúng 16 chữ cái do Google cấp")
    k = _vault_in(d, _vault(old) if old else {})
    try:
        quota = int(d.get("daily_quota") if d.get("daily_quota") not in (None, "") else old.get("daily_quota", LIMIT_GMAIL))
    except (TypeError, ValueError) as e:
        raise BizError(400, "Hạn mức ngày phải là số") from e
    if not 1 <= quota <= (LIMIT_WORK if old.get("provider") == "gmail_oauth" else LIMIT_GMAIL):
        raise BizError(400, "Google chỉ cho Gmail thường gửi 500 thư mỗi ngày, nhập từ 1 đến 500")
    label = str(d["label"] if d.get("label") is not None else old.get("label") or "").strip()[:200] or c["username"]
    from_name = str(d["from_name"] if d.get("from_name") is not None else old.get("from_name") or "").strip()[:60]
    st = old.get("status", "stored")
    if not (c.get("password") or c.get("refresh_token")):
        st = "stored"
    elif st == "stored" or (st == "error" and d.get("password")):
        st = "active"
    v = (label, security.seal(json.dumps(c)), security.seal(json.dumps(k, ensure_ascii=False)), from_name, st, quota)
    if old:
        db.ex("UPDATE sender_accounts SET label=?, credentials_encrypted=?, vault_enc=?, from_name=?, status=?, daily_quota=?, fail_streak=0 WHERE id=?", (*v, sid))
        return view(get(sid))
    return view(get(db.ex("INSERT INTO sender_accounts(label, credentials_encrypted, vault_enc, from_name, status, daily_quota, quota_day, created_at) VALUES(?,?,?,?,?,?,?,?)", (*v, today(), db.now()))))


def set_status(sid: int, status: str) -> Dict[str, Any]:
    if status not in ("active", "paused"):
        raise BizError(400, "Trạng thái không đúng")
    if get(sid)["status"] == "stored":
        raise BizError(400, "Gmail này chưa nối nên chưa gửi được")
    db.ex("UPDATE sender_accounts SET status=?, fail_streak=0, last_error=CASE WHEN ?='active' THEN '' ELSE last_error END WHERE id=?", (status, status, sid))
    if status == "active":  # quản trị đã xem và cho dùng lại: chỉ tính thư từ lúc này
        db.ex("UPDATE sender_accounts SET spam_at=0, spam_why='', spam_ok=? WHERE id=? AND spam_at>0", (db.now(), sid))
    return view(get(sid))


def spam(sid: int, why: str) -> None:
    """Thư của Gmail này đang vào Spam: ngừng dùng ngay, đợt nào đang gửi bằng nó cũng tạm dừng để người xem lại nội dung, không đẩy sang Gmail khác."""
    r = get(sid)
    if r["spam_at"]:
        return
    from app.services.marketing import mailbox, queue

    em = email(r)
    db.ex("UPDATE sender_accounts SET spam_at=?, spam_why=?, status=CASE WHEN status='active' THEN 'paused' ELSE status END WHERE id=?", (db.now(), why[:200], sid))
    runs = db.q("SELECT id, name FROM campaigns WHERE status='running' AND (id=? OR id IN (SELECT campaign_id FROM campaign_logs WHERE sender_account_id=? AND sent_at>?))", (r["run_id"], sid, db.now() - 86400))
    for c in runs:
        queue.pause(c["id"], "system")
        db.ex("UPDATE campaigns SET note=? WHERE id=?", (f"{em} đang vào Spam. Xem lại nội dung thư rồi hãy gửi tiếp", c["id"]))
    db.ex("UPDATE sender_accounts SET run_id=0 WHERE id=?", (sid,))
    db.audit("system", "marketing.spam", em, why[:160])
    mailbox.live("spam", email=em, runs=len(runs))


def remove(sid: int) -> None:
    get(sid)
    db.ex("DELETE FROM sender_accounts WHERE id=?", (sid,))


def classify(e: Exception) -> SendError:
    """Đổi lỗi SMTP thành loại để worker quyết định: thử lại, bỏ email, hay ngắt tài khoản gửi."""
    if isinstance(e, SendError):
        return e
    s = str(e)
    low = s.lower()
    if isinstance(e, smtplib.SMTPAuthenticationError) and 400 <= int(e.smtp_code or 0) < 500 or "too many login" in low:
        return SendError("busy", "Google tạm giữ, tự thử lại")
    if isinstance(e, smtplib.SMTPAuthenticationError) or "535" in s or "username and password not accepted" in low:
        return SendError("auth", "Sai mật khẩu ứng dụng")
    if any(k in low for k in ("daily user sending", "sending limit", "5.4.5", "quota exceeded", "rate limit", "too many messages")):
        return SendError("quota", "Hết hạn mức gửi trong ngày")
    if re.search(r"5\.7\.\d+.*(unsolicited|spam|suspicious|likely)|(unsolicited|spam|suspicious).*5\.7\.|message (was )?blocked", low, re.S):
        return SendError("spam", "Google chặn vì nghi là thư rác")
    code = getattr(e, "smtp_code", None)
    if isinstance(e, smtplib.SMTPRecipientsRefused):
        vals = [v[0] for v in e.recipients.values()] or [0]
        code = vals[0]
        low = " ".join(str(v[1]) for v in e.recipients.values()).lower()
    if code and 400 <= code < 500:
        return SendError("temp", f"Lỗi tạm thời ({code}), sẽ thử lại")
    if code and 500 <= code < 600:
        if code in (550, 551, 553, 554) and re.search(r"user|mailbox|recipient|address|unknown|invalid|not exist|no such|rejected", low):
            return SendError("recipient", "Hộp thư không tồn tại hoặc từ chối nhận")
        return SendError("other_perm", f"Máy chủ nhận từ chối ({code})")
    if isinstance(e, (smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError, TimeoutError, ConnectionError, OSError, ssl.SSLError)):
        return SendError("conn", "Mất kết nối")
    return SendError("temp", s[:120] or "Lỗi gửi thư")


def _open(c: Dict[str, Any]) -> smtplib.SMTP:
    ctx = ssl.create_default_context()
    if c.get("security") == "ssl":
        s: smtplib.SMTP = smtplib.SMTP_SSL(c["host"], int(c["port"]), timeout=20, context=ctx)
    else:
        s = smtplib.SMTP(c["host"], int(c["port"]), timeout=20)
        s.starttls(context=ctx)
    if c.get("password"):  # mật khẩu ứng dụng không có hạn nên dùng trước; hỏng mới tới đăng nhập Google (D-249)
        try:
            s.login(c["username"], c["password"])
            return s
        except smtplib.SMTPAuthenticationError:
            if not c.get("refresh_token"):
                raise
            s.close()
            return _open({k: v for k, v in c.items() if k != "password"})
    from app.services.marketing import oauth

    tok = oauth.access_token(c)
    s.ehlo()
    code, resp = s.docmd("AUTH", "XOAUTH2 " + base64.b64encode(f"user={c['username']}\x01auth=Bearer {tok}\x01\x01".encode()).decode())
    if code != 235:
        raise smtplib.SMTPAuthenticationError(code, resp)
    return s


def smtp_send(row: Dict[str, Any], to: str, subject: str, html: str, text: str, unsub_url: str, extra: Any = ()) -> str:
    """Chạy trong luồng riêng. Trả mã thư để nhận ra khi khách trả lời. Ném SendError đã phân loại."""
    c = _creds(row)
    m = EmailMessage()
    m["Subject"] = subject
    m["From"] = formataddr((row["from_name"] or c["username"], c["username"]))
    m["To"] = to
    m["Message-ID"] = make_msgid(domain=c["username"].split("@")[-1])
    if unsub_url:
        m["List-Unsubscribe"] = f"<{unsub_url}>, <mailto:{c['username']}?subject={STOP}%20{unsub_url.rsplit('/', 1)[-1]}>"
        m["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
    m.set_content(text)
    html, files = design.attach(html)
    m.add_alternative(html, subtype="html")
    for cid, p in files.items():
        kind = {"jpg": "jpeg"}.get(p.suffix[1:].lower(), p.suffix[1:].lower())
        m.get_payload()[1].add_related(p.read_bytes(), "image", kind, cid=f"<{cid}>", filename=p.name, disposition="inline")
    for f in extra:
        a, _, b = f["type"].partition("/")
        m.add_attachment(f["b"], maintype=a, subtype=b or "octet-stream", filename=f["name"])
    deliver(row["id"], c, m)
    return m["Message-ID"]


# Giữ kết nối vài phút để thư sau khỏi đăng nhập lại: đăng nhập dồn dập là lý do hay gặp nhất khiến Google chặn một Gmail (D-258)
HOLD = 280
_conn: Dict[int, Any] = {}
_locks: Dict[int, Any] = {}


def _alive(sid: int, c: Dict[str, Any]) -> Any:
    x = _conn.pop(sid, None)
    if not x:
        return None
    s, at, key = x
    try:
        if time.time() - at < HOLD and key == (c.get("username"), c.get("password")) and s.noop()[0] == 250:
            return s
    except (smtplib.SMTPException, OSError):
        pass
    s.close()
    return None


def deliver(sid: int, c: Dict[str, Any], m: EmailMessage) -> None:
    """Gửi một thư bằng kết nối đang mở, hết hạn thì mở lại. Mỗi Gmail chỉ một thư tại một lúc."""
    with _locks.setdefault(sid, threading.Lock()):
        s = None
        try:
            s = _alive(sid, c) or _open(c)
            s.send_message(m)
        except Exception as e:
            if s:
                s.close()
            raise classify(e) from e
        _conn[sid] = (s, time.time(), (c.get("username"), c.get("password")))


def sweep_conn() -> None:
    """Đóng các kết nối để không quá lâu."""
    for sid, (s, at, _) in list(_conn.items()):
        if time.time() - at > HOLD:
            with _locks.setdefault(sid, threading.Lock()):
                if _conn.get(sid, (None, 0))[1] == at:
                    _conn.pop(sid)[0].close()


def probe(row: Dict[str, Any]) -> Optional[SendError]:
    """Thử đăng nhập Gmail. Trả None nếu được."""
    c = _creds(row)
    if not c.get("host"):
        return SendError("auth", "Chưa có mật khẩu ứng dụng")
    try:
        _open(c).quit()
        return None
    except Exception as e:
        return classify(e)


def test(sid: int) -> Dict[str, Any]:
    r = get(sid)
    if r["status"] == "stored":
        return {"ok": False, "error": "Gmail này chưa nối"}
    err = probe(r)
    if err:
        mark_error(sid, err)
        if err.kind in ("busy", "conn", "temp"):
            return {"ok": False, "error": err.msg}
    else:
        db.ex("UPDATE sender_accounts SET status=CASE WHEN status='error' THEN 'active' ELSE status END, last_error='', fail_streak=0 WHERE id=?", (sid,))
    from app.services.marketing import mailbox

    read = mailbox.probe(r)  # gửi được mà không đọc được thư thì vẫn là chưa ổn, báo cùng một chỗ
    return {"ok": not err and not read, "error": err.msg if err else read}


APP_PASS = re.compile(r"(?:[a-z]{4}[ -]?){3}[a-z]{4}", re.I)
PHONE = re.compile(r"(?:\+?84|0)[\d .-]{8,13}")
COLS = ("email", "pw", "password", "totp", "remail", "rphone", "label")
HEAD = {
    "email": r"^(gmail|email|e-?mail|tài khoản|tai khoan|user.*|địa chỉ.*)$",
    "password": r".*(ứng dụng|ung dung|app).*",
    "totp": r".*(2\s?fa|totp|secret|xác (thực|minh)|xac (thuc|minh)).*",
    "remail": r".*(mail|email).*(khôi phục|khoi phuc|recovery|phụ).*|recovery.*mail.*|(khôi phục|khoi phuc).*mail.*",
    "rphone": r".*(sđt|sdt|điện thoại|dien thoai|phone|số).*",
    "pw": r"^(mật khẩu.*|mat khau.*|pass.*|mk)$",
    "label": r".*(tên|ten|nhãn|ghi chú|label|name|note).*",
}


def _split(ln: str) -> List[str]:
    if re.search(r"[|\t;]", ln):
        return [x.strip() for x in re.split(r"[|\t;]", ln)]
    m = APP_PASS.search(ln[ln.find("@") :]) if " " in ln and "," not in ln else None  # "a@gmail.com abcd efgh ijkl mnop"
    if m:
        at = ln.find("@") + m.start()
        return [*ln[:at].split(), m.group(0), *([ln[at + len(m.group(0)) :].strip()] if ln[at + len(m.group(0)) :].strip() else [])]
    return [x.strip() for x in re.split(r"\s*,\s*|\s+", ln.strip())]


def _head(cells: List[str]) -> Dict[int, str]:
    """Dòng tiêu đề khi chép từ Excel: biết cột nào là gì."""
    if any("@" in x for x in cells):
        return {}
    out: Dict[int, str] = {}
    for i, x in enumerate(cells):
        for k in ("password", "totp", "remail", "rphone", "email", "pw", "label"):
            if k not in out.values() and re.match(HEAD[k], x.strip().lower()):
                out[i] = k
                break
    return out if "email" in out.values() else {}


def parse(text: Any) -> List[Dict[str, str]]:
    """Đọc danh sách dán vào hoặc bảng của file: tự nhận từng ô là Gmail, mật khẩu, mật khẩu ứng dụng, email hay số khôi phục, ghi chú."""
    out, head = [], {}
    table = [[str(x or "").strip() for x in r] for r in text] if isinstance(text, list) else [_split(x) for x in str(text or "").splitlines() if x.strip()]
    for n, cells in enumerate(r for r in table if any(r)):
        if n == 0:
            head = _head(cells)
            if head:
                continue
        r = dict.fromkeys(COLS, "")
        if head:
            for i, x in enumerate(cells):
                if i in head:
                    r[head[i]] = x
        else:
            for x in (x for x in cells if x):
                if not r["email"]:
                    r["email"] = x
                elif EMAIL_RE.match(x.lower()) and not r["remail"]:
                    r["remail"] = x
                elif APP_PASS.fullmatch(x) and not r["password"]:
                    r["password"] = x
                elif not r["totp"] and (re.match(r"2\s?fa\b", x, re.I) or (len(re.sub(r"\s", "", x)) >= 20 and TOTP.fullmatch(re.sub(r"\s", "", x).upper()) and x.upper() != x.lower() and (x == x.upper() or x == x.lower()))):
                    r["totp"] = re.sub(r"^2\s?fa\s*[:=]?\s*", "", x, flags=re.I)
                elif PHONE.fullmatch(x) and not r["rphone"] and (r["pw"] or r["password"]):
                    r["rphone"] = x
                elif not r["pw"] and not r["label"] and " " not in x and not r["password"]:
                    r["pw"] = x
                else:
                    r["label"] = (r["label"] + " " + x).strip()
        out.append(r)
        if len(out) >= MAX_ADD:
            break
    return out


def add_rows(rows: Any, quota: Any, from_name: str = "") -> Dict[str, Any]:
    """Cất nhiều Gmail cùng lúc. Gmail đã có thì chỉ điền thêm ô mới nhập, ô để trống giữ nguyên."""
    schema.ensure()
    rows = [r for r in rows if isinstance(r, dict) and any(str(r.get(k) or "").strip() for k in COLS)] if isinstance(rows, list) else []
    if not rows:
        raise BizError(400, "Nhập ít nhất một Gmail")
    if len(rows) > MAX_ADD:
        raise BizError(400, f"Tối đa {MAX_ADD} Gmail mỗi lần")
    have = {_creds(r).get("username"): r["id"] for r in all_rows()}
    out: Dict[str, Any] = {"created": 0, "updated": 0, "errors": [], "ids": []}
    for r in rows:
        d = {k: str(r.get(k) or "").strip() for k in COLS}
        d["email"] = d["email"].lower()
        sid = have.get(d["email"], 0)
        d = {k: v for k, v in d.items() if v or not sid}
        if not sid or quota not in (None, ""):
            d["daily_quota"] = quota
        if from_name or not sid:
            d["from_name"] = from_name
        try:
            v = save(d, sid)
        except BizError as e:
            out["errors"].append({"row": {k: str(r.get(k) or "") for k in COLS}, "msg": e.message})
            continue
        out["updated" if sid else "created"] += 1
        have[v["email"]] = v["id"]
        if d.get("password"):
            out["ids"].append(v["id"])
    return out


def bulk(ids: List[int], act: str, d: Dict[str, Any]) -> int:
    """Đổi nhiều Gmail một lượt. Gmail chưa có mật khẩu ứng dụng thì bỏ qua khi bật hay tạm dừng."""
    n = 0
    for i in ids:
        if act == "delete":
            remove(i)
        elif act in ("active", "paused"):
            if get(i)["status"] == "stored":
                continue
            set_status(i, act)
        elif act == "set":
            save({k: d[k] for k in ("daily_quota", "from_name") if d.get(k) not in (None, "")}, i)
        else:
            raise BizError(400, "Không có thao tác này")
        n += 1
    return n


EXPORT = (("Gmail", "email"), ("Mật khẩu", "pw"), ("Mật khẩu ứng dụng", "password"), ("2FA", "totp"), ("Email khôi phục", "remail"), ("SĐT khôi phục", "rphone"), ("Ghi chú", "label"))


def export(kind: str) -> bytes:
    """Cả kho ra một bảng, đúng thứ tự cột lúc nhập nên mang sang nơi khác hay nhập ngược lại đều dùng ngay."""
    from app.services.marketing import importer

    return importer.dump([[h for h, _ in EXPORT], *([v[k] for _, k in EXPORT] for v in listing())], kind)


def roll_day(r: Dict[str, Any]) -> Dict[str, Any]:
    """Sang ngày mới thì đưa số đã gửi về 0."""
    if r["quota_day"] != today():
        db.ex("UPDATE sender_accounts SET sent_today=0, quota_day=? WHERE id=?", (today(), r["id"]))
        r = {**r, "sent_today": 0, "quota_day": today()}
    return r


def mark_error(sid: int, e: SendError) -> None:
    """Sai mật khẩu thì chờ người sửa, không tự đăng nhập lại (thử sai nhiều lần Google sẽ khóa). Lỗi mạng thì 10 phút sau tự thử."""
    if e.kind == "busy":
        rest(sid, e)
        return
    r = db.one("SELECT last_used_at, next_probe_at, status FROM sender_accounts WHERE id=?", (sid,)) or {}
    again = e.kind == "auth" and r.get("status") != "error" and (r.get("last_used_at") or 0) > db.now() - 7 * 86400  # mới gửi được đó thì thử lại đúng một lần, phòng Google báo nhầm
    nxt = db.now() + 1800 if again else NEVER_AGAIN if e.kind == "auth" else db.now() + PROBE_EVERY
    db.ex("UPDATE sender_accounts SET status=CASE WHEN status='paused' THEN status ELSE 'error' END, last_error=?, next_probe_at=? WHERE id=?", (e.msg, nxt, sid))


def rest(sid: int, e: SendError, sec: int = 900) -> None:
    """Google giữ tạm thì Gmail nghỉ một lát rồi tự chạy tiếp, không coi là hỏng."""
    db.ex("UPDATE sender_accounts SET rest_until=MAX(rest_until,?), next_probe_at=MAX(next_probe_at,?), last_error=? WHERE id=?", (db.now() + sec, db.now() + sec, e.msg, sid))


def probe_due() -> None:
    sweep_conn()
    for r in db.q("SELECT * FROM sender_accounts WHERE status='error' AND next_probe_at<=?", (db.now(),)):
        test(r["id"])
