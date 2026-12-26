"""Hộp thư chung: gom thư khách trả lời ở mọi Gmail của hệ thống về một chỗ và trả lời lại đúng từ Gmail đó.

Thư gửi từ web được ghi vào đây ngay lúc gửi. Thư tới và thư gửi thẳng trong Gmail hay điện thoại thì Gmail báo tức thì (xem idle.py).
Lấy mọi thư đã gửi và mọi thư do người viết tới (D-292). Thư máy gửi (thông báo, mã đăng nhập, bản tin) không tải nội dung, không lưu.
Gmail được mở ở chế độ chỉ đọc nên không đổi gì bên Gmail. Mỗi thư nhận ra bằng Message-ID nên không trùng.
Mục Spam chỉ đọc để tìm khách phản hồi bị lọc nhầm, và để biết Gmail nào của mình đang bị đưa vào Spam mà ngừng gửi.
"""

import asyncio
import base64
import contextlib
import email
import email.policy
import html as H
import imaplib
import json
import mimetypes
import re
import shutil
import sqlite3
import time
import unicodedata
from datetime import UTC
from email.message import EmailMessage
from email.utils import formataddr, getaddresses, make_msgid, parsedate_to_datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.core import config
from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.services.marketing import dedup, design, letter, schema, senders

DIR = Path(config.DATA_DIR) / "mailbox"
EVERY, SLOW, KEEP_DAYS, LANES = 60, 900, 3, 8  # Gmail gửi hoặc có khách trong 3 ngày đọc mỗi phút, còn lại 15 phút, tám cái một lúc
MAX_FILE, MAX_ALL, FIRST = 25 * 1024 * 1024, 25 * 1024 * 1024, 14
FIELDS = "FROM TO SUBJECT DATE MESSAGE-ID IN-REPLY-TO REFERENCES AUTO-SUBMITTED X-GOOGLE-ORIGINAL-MESSAGE-ID LIST-UNSUBSCRIBE LIST-ID PRECEDENCE"
ROBOT = re.compile(r"(^|[._+-])(no-?reply|do-?not-?reply|notifications?|newsletter|mailer|bounces?|alerts?|mailer-daemon|postmaster)([._+@-]|$)", re.I)
FOLDERS = {
    "all": "t.trash=0",
    "inbox": "t.trash=0 AND t.got>0",
    "unread": "t.trash=0 AND t.unread>0",
    "wait": "t.trash=0 AND t.got>0 AND t.last_self=0",
    "sent": "t.trash=0 AND t.sent>0",
}
_done: Dict[str, Any] = {"path": "", "fts": False}
_busy: set = set()


def ensure() -> None:
    schema.ensure()
    if _done["path"] == str(config.DB_PATH):
        return
    c = db.connect()
    try:
        c.execute("UPDATE box_msgs SET status='failed', error='Web tắt giữa lúc gửi, xem mục Đã gửi trong Gmail trước khi gửi lại' WHERE status='sending'")
        if c.execute("SELECT box_sent FROM marketing_settings WHERE id=1").fetchone()[0] < 2:  # bản trước bỏ sót thư gửi thử và thư soạn thẳng trong Gmail: đọc lại vài ngày một lần để bù
            c.execute("UPDATE box_sync SET out_uid=0, out_v='', in_uid=0, in_v='', at=0")
            c.execute("UPDATE marketing_settings SET box_sent=2 WHERE id=1")
        # Thư nhận từ bản trước chưa ghi khách và đợt gửi: nối lại một lần theo địa chỉ
        c.execute("UPDATE box_threads SET contact_id=COALESCE((SELECT id FROM contacts WHERE email=peer),0) WHERE contact_id=0")
        c.execute("UPDATE box_threads SET campaign_id=COALESCE((SELECT campaign_id FROM campaign_logs l WHERE l.contact_id=box_threads.contact_id AND l.status='sent' ORDER BY l.id DESC LIMIT 1),0) WHERE campaign_id=0 AND contact_id<>0 AND got>0")
        try:
            new = not c.execute("SELECT 1 FROM sqlite_master WHERE name='box_fts'").fetchone()
            c.executescript("CREATE VIRTUAL TABLE IF NOT EXISTS box_fts USING fts5(body); CREATE TRIGGER IF NOT EXISTS tr_box_fts AFTER DELETE ON box_msgs BEGIN DELETE FROM box_fts WHERE rowid=OLD.id; END;")
            if new:
                for m in c.execute("SELECT m.id, t.name, t.peer, t.subject, m.text FROM box_msgs m JOIN box_threads t ON t.id=m.thread_id").fetchall():
                    c.execute("INSERT INTO box_fts(rowid, body) VALUES(?,?)", (m[0], _fold(" ".join(m[1:])[:20_000])))
            _done["fts"] = True
        except sqlite3.OperationalError:
            _done["fts"] = False  # máy thiếu FTS5: tìm bằng cách dò chữ, chậm hơn nhưng vẫn đúng
        for a in _sys():  # thư báo của chính web lỡ gom vào từ bản trước: ẩn đi (trash=2), không xóa
            c.execute("UPDATE box_threads SET trash=2 WHERE peer=? AND trash=0", (a,))
        c.commit()
    finally:
        c.close()
    _done["path"] = str(config.DB_PATH)


def _sys() -> List[str]:
    """Địa chỉ web dùng để gửi thư báo (đơn hàng, lịch, nhắc việc). Thư từ đó là thư máy, không phải khách."""
    from app.integrations import mailer

    u = str(mailer.cfg().get("user") or "").strip().lower()
    return [u] if u else []


def _fold(s: str) -> str:
    """Bỏ dấu để gõ 'hoa don' vẫn ra 'hóa đơn'."""
    return "".join(ch for ch in unicodedata.normalize("NFD", s.lower().replace("đ", "d")) if not unicodedata.combining(ch))


# ---------- đọc nội dung thư ----------

_QH = re.compile(r'<div[^>]+class="[^"]*gmail_quote|<blockquote\b|<div[^>]+id="(?:appendonsend|divRplyFwdMsg)"|<hr[^>]+id="stopSpelling"', re.I)
_QT = re.compile(r"^(?:On .{6,200} wrote:|Vào .{6,200} đã viết:|(?:Vào|Ngày) .{6,200} viết:|-{3,} ?(?:Original Message|Forwarded message|Thư gốc).*|_{10,})\s*$|^>", re.M | re.S)
_URL = re.compile(r"(https?://[^\s<]+[^\s<.,;:!?)\]])")


def _plain(h: str) -> str:
    h = re.sub(r"(?is)<(style|script|head|title)\b.*?</\1>", " ", h)
    h = re.sub(r"(?i)<br\s*/?>|</(p|div|tr|li|h[1-6])>", "\n", h)
    return re.sub(r"[ \t\u00a0]+", " ", re.sub(r"\n\s*\n+", "\n\n", H.unescape(re.sub(r"<[^>]+>", "", h)))).strip()


def _clean(h: str) -> str:
    """Bỏ mã chạy được. Khung hiện thư còn chặn thêm lần nữa: sandbox không cho script và chính sách chỉ cho ảnh, kiểu chữ."""
    h = re.sub(r"(?is)<(script|iframe|object|embed|form|noscript|template|svg|math)\b.*?</\1\s*>", "", h)
    h = re.sub(r"(?is)<(script|iframe|object|embed|form|input|button|textarea|select|link|meta|base|frame|frameset|audio|video|source)\b[^>]*>|</(form|button|select|textarea|iframe|object)>", "", h)
    h = re.sub(r"""(?is)\s(on\w+|srcdoc|formaction|ping|srcset|background)\s*=\s*("[^"]*"|'[^']*'|[^\s>]+)""", "", h)
    return re.sub(r"""(?is)(href|src|action)\s*=\s*(["']?)\s*(javascript|vbscript|data:text)[^"'>\s]*""", r"\1=\2#", h)


def _split(h: str, t: str) -> Tuple[str, str, str]:
    """(html phần mới, html phần trích thư cũ, chữ phần mới)."""
    if h:
        body = re.search(r"(?is)<body[^>]*>(.*)</body>", h)
        style = "".join(re.findall(r"(?is)<style\b.*?</style>", h))[:60_000]
        h = _clean(body.group(1) if body else re.sub(r"(?is)</?(html|body|head)[^>]*>|<!doctype[^>]*>|<title>.*?</title>", "", h))
        q = _QH.search(h)
        a, b = (h[: q.start()], h[q.start() :]) if q else (h, "")
        if q and not _plain(a):  # cả thư là phần trích (thư chuyển tiếp) thì hiện hết
            a, b = h, ""
        return style + a, b, _plain(a)
    q = _QT.search(t)
    a, b = (t[: q.start()], t[q.start() :]) if q and t[: q.start()].strip() else (t, "")
    return "", H.escape(b.strip()).replace("\n", "<br>"), a.strip()


def _addr(v: Any) -> Tuple[str, str]:
    x = getaddresses([str(v or "")])
    return (x[0][0].strip(), x[0][1].strip().lower()) if x else ("", "")


def _ids(*v: Any) -> List[str]:
    return re.findall(r"<[^<>\s]+>", " ".join(str(x or "") for x in v))


def _when(v: Any) -> int:
    try:
        t = parsedate_to_datetime(str(v))
        return min(int((t if t.tzinfo else t.replace(tzinfo=UTC)).timestamp()), db.now())  # đuôi -0000 là giờ UTC, không phải giờ máy
    except (TypeError, ValueError, IndexError, OverflowError):
        return db.now()


def _topic(s: str) -> str:
    return re.sub(r"^\s*((re|fwd?|tr|trả lời|chuyển tiếp)\s*:\s*)+", "", s or "", flags=re.I).strip()


def _head(raw: bytes) -> Dict[str, Any]:
    m = email.message_from_bytes(raw, policy=email.policy.default)
    g = lambda k: str(m[k] or "")  # noqa: E731
    name, addr = _addr(g("From"))
    mid = (_ids(g("Message-ID")) or [""])[0]
    return {
        "mid": mid,
        "was": (_ids(g("X-Google-Original-Message-ID")) or [""])[0],
        "name": name,
        "addr": addr,
        "to": _addr(g("To")),
        "subject": re.sub(r"\s+", " ", g("Subject")).strip()[:300],
        "refs": _ids(g("References"), g("In-Reply-To")),
        "at": _when(m["Date"]),
        "auto": g("Auto-Submitted").strip().lower() not in ("", "no"),
        "bulk": bool(g("List-Unsubscribe") or g("List-Id") or g("Precedence").strip().lower() in ("bulk", "list", "junk")),
    }


def _body(raw: bytes) -> Dict[str, Any]:
    m = email.message_from_bytes(raw, policy=email.policy.default)
    h = t = ""
    files: List[Dict[str, Any]] = []
    for p in m.walk():
        if p.is_multipart():
            continue
        ct, cid, name = p.get_content_type(), (p.get("Content-ID") or "").strip("<> "), p.get_filename()
        try:
            if ct in ("text/plain", "text/html") and p.get_content_disposition() != "attachment" and not name:
                s = p.get_content()
                if ct == "text/html":
                    h += s
                else:
                    t += s
                continue
            b = p.get_payload(decode=True) or b""
        except Exception:
            continue
        if b and len(b) <= MAX_FILE:
            files.append({"name": _name(name or f"tep{mimetypes.guess_extension(ct) or '.bin'}"), "type": ct, "cid": cid, "size": len(b), "b": b, "inline": bool(cid and p.get_content_disposition() != "attachment")})
    return {"html": h, "text": t.replace("\r\n", "\n"), "files": files}


def _name(s: str) -> str:
    return re.sub(r'[\x00-\x1f/\\:*?"<>|]+', "_", str(s)).strip(". ")[-120:] or "tep"


# ---------- cất vào web ----------


def _known(aid: int, h: Dict[str, Any], out: bool, strict: bool = False) -> Optional[Dict[str, Any]]:
    """Thư này thuộc luồng nào, hoặc là thư mới. None là thư máy gửi, bỏ qua không lưu. strict: chỉ nhận thư nối với thư mình đã gửi."""
    who = h["to"][1] if out else h["addr"]
    if not who or re.match(r"(mailer-daemon|postmaster)@", who) or senders.STOP in h["subject"] or (not out and who in _sys()):
        return None
    refs = h["refs"][-30:]
    ph = ",".join("?" * len(refs))
    th = db.one(f"SELECT m.thread_id i, t.peer, t.got FROM box_msgs m JOIN box_threads t ON t.id=m.thread_id WHERE m.acc_id=? AND m.mid IN ({ph}) ORDER BY m.id DESC LIMIT 1", (aid, *refs)) if refs else None
    if th and (out or th["got"] or th["peer"] == who):  # thư của đợt gửi mà người khác trả lời thay thì mở cuộc thư riêng, để phản hồi về đúng địa chỉ
        return {"thread": th["i"]}
    same = lambda t: not h["subject"] or _topic(t["subject"]).lower() == _topic(h["subject"]).lower()  # noqa: E731
    if out:
        own = [x for x in (h["mid"], h["was"]) if x]
        lg = db.one(
            f"SELECT l.contact_id, k.id run, COALESCE(NULLIF(k.tpl_name,''),k.name) tpl FROM campaign_logs l JOIN campaigns k ON k.id=l.campaign_id WHERE l.msgid<>'' AND l.msgid IN ({','.join('?' * len(own))}) LIMIT 1", tuple(own)
        ) if own else None
        if lg:
            return {"thread": 0, "about": lg["tpl"], "contact": lg["contact_id"], "run": lg["run"]}
        if h["auto"]:  # thư báo của web đi từ một Gmail cũng nằm trong kho
            return None
        old = db.one("SELECT id, subject FROM box_threads WHERE acc_id=? AND peer=? ORDER BY last_at DESC LIMIT 1", (aid, who))
        con = db.one("SELECT id FROM contacts WHERE email=?", (who,))
        return {"thread": old["id"]} if old and refs and same(old) else {"thread": 0, "contact": con["id"] if con else 0}
    lg = db.one(f"SELECT l.contact_id, k.id run, COALESCE(NULLIF(k.tpl_name,''),k.name) tpl, k.name FROM campaign_logs l JOIN campaigns k ON k.id=l.campaign_id WHERE l.msgid IN ({ph}) LIMIT 1", tuple(refs)) if refs else None
    if not lg:
        lg = db.one("SELECT c.id contact_id, k.id run, COALESCE(NULLIF(k.tpl_name,''),k.name) tpl, k.name FROM contacts c JOIN campaign_logs l ON l.contact_id=c.id AND l.status='sent' JOIN campaigns k ON k.id=l.campaign_id WHERE c.email=? ORDER BY l.id DESC LIMIT 1", (who,))
    old = db.one("SELECT id, subject FROM box_threads WHERE acc_id=? AND peer=? ORDER BY last_at DESC LIMIT 1", (aid, who))
    if old and same(old):
        return {"thread": old["id"]}
    if not lg and not old and (strict or h["auto"] or h["bulk"] or ROBOT.search(who) or who in _own()):
        return None
    return {"thread": 0, "about": lg["tpl"] if lg else "", "contact": lg["contact_id"] if lg else 0, "run": lg["run"] if lg else 0}


def _put(aid: int, h: Dict[str, Any], b: Dict[str, Any], k: Dict[str, Any], out: bool) -> int:
    """Trả id luồng, 0 nếu thư đã có."""
    mid = h["mid"] or f"<{aid}-{h['at']}-{h['addr']}@khong-co-ma>"
    if db.one("SELECT 1 FROM box_msgs WHERE acc_id=? AND mid IN (?,?)", (aid, mid, h["was"] or mid)):
        if h["was"] and h["was"] != mid:  # Gmail đổi mã lúc gửi: nhớ mã thật để thư trả lời của khách nối đúng luồng
            db.ex("UPDATE OR IGNORE box_msgs SET mid=? WHERE acc_id=? AND mid=?", (mid, aid, h["was"]))
        return 0
    who, name = (h["to"][1], h["to"][0]) if out else (h["addr"], h["name"])
    if not out and name and "@" not in name:  # khách phản hồi thì biết tên họ, ghi vào Kho email nếu còn trống
        db.ex("UPDATE contacts SET name=? WHERE email=? AND name=''", (re.sub(r"\s+", " ", name).strip()[:80], who))
    new, quote, text = _split(b["html"], b["text"])
    if out and db.one("SELECT 1 FROM box_msgs WHERE thread_id=? AND self=1 AND text=? AND ABS(at-?)<600", (k["thread"], text, h["at"])):
        return 0
    with db.tx() as c:
        t = k["thread"] or c.execute("INSERT INTO box_threads(acc_id, contact_id, campaign_id, peer, name, subject, about) VALUES(?,?,?,?,?,?,?)", (aid, k.get("contact", 0), k.get("run", 0), who, name or who.split("@")[0], _topic(h["subject"]) or "Không có tiêu đề", k.get("about", ""))).lastrowid
        i = c.execute(
            "INSERT INTO box_msgs(thread_id, acc_id, mid, self, addr, name, text, html, quote, refs, at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (t, aid, mid, int(out), h["addr"], h["name"], text[:200_000], new[:900_000], quote[:900_000], " ".join(h["refs"][-20:]), h["at"]),
        ).lastrowid
        _index(c, i, t, text)
        fs = _save(i, b["files"])
        for f in fs:
            if f["cid"]:
                new, quote = (re.sub(rf"cid:{re.escape(f['cid'])}(?=[\"'\s>)])", f"/api/admin/mailbox/files/{i}/{f['n']}", x) for x in (new, quote))
        c.execute("UPDATE box_msgs SET files=?, html=?, quote=? WHERE id=?", (json.dumps(fs, ensure_ascii=False), new[:900_000], quote[:900_000], i))
        if not out:
            c.execute("UPDATE box_threads SET unread=unread+?, done=CASE WHEN ? THEN done ELSE 0 END, trash=CASE WHEN ? THEN trash ELSE 0 END WHERE id=?", (int(not h["auto"] and not h.get("seen")), h["auto"], h["auto"], t))
        elif not c.execute("SELECT 1 FROM box_msgs m JOIN box_threads x ON x.id=m.thread_id WHERE x.peer=? AND m.self=0 AND m.at>? LIMIT 1", (who, h["at"])).fetchone():
            c.execute("UPDATE box_threads SET unread=0 WHERE peer=?", (who,))  # đã phản hồi từ Gmail hay điện thoại
    touch(t)
    return t


_loop: Dict[str, Any] = {}


def _own() -> Dict[str, int]:
    """Địa chỉ của mọi Gmail trong kho."""
    return {senders.email(r).lower(): r["id"] for r in db.q("SELECT * FROM sender_accounts WHERE status<>'stored'")}


def look(to: str) -> None:
    """Vừa gửi tới một Gmail trong kho: đọc Gmail đó sau vài giây để biết thư vào hộp chính hay Spam."""
    i, main = _own().get(to.lower()), _loop.get("main")
    if not i or not main:
        return

    async def go(sec: int) -> None:
        await asyncio.sleep(sec)
        r = db.one("SELECT * FROM sender_accounts WHERE id=? AND status IN ('active','paused')", (i,))
        if r and i not in _busy:
            await _one(r)

    def put() -> None:
        for sec in (6, 25, 90):
            k = main.create_task(go(sec))
            _tasks.add(k)
            k.add_done_callback(_tasks.discard)

    main.call_soon_threadsafe(put)


def log_sent(acc: Dict[str, Any], con: Dict[str, Any], camp: Dict[str, Any], m: Dict[str, Any], mid: str, files: List[Dict[str, Any]], at: int) -> int:
    """Thư của đợt gửi vừa đi: cất vào Hộp thư để mục Đã gửi có đủ và thư trả lời nối đúng vào đó."""
    ensure()
    me = senders.email(acc)
    if not mid or db.one("SELECT 1 FROM box_msgs WHERE acc_id=? AND mid=?", (acc["id"], mid)):
        return 0
    html = re.sub(r'(?s)<p style="[^"]*">(?:(?!</p>).)*/api/marketing/unsub/.*?</p>', "", m["html"])  # người xem trong web không bấm nhầm hủy nhận của khách
    text = re.sub(r"\n+[^\n]*/api/marketing/unsub/\S*\s*$", "", m["text"]).strip()
    with db.tx() as c:
        t = c.execute(
            "INSERT INTO box_threads(acc_id, contact_id, campaign_id, peer, name, subject, about) VALUES(?,?,?,?,?,?,?)",
            (acc["id"], con["id"], camp["id"], con["email"], con.get("name") or con["email"].split("@")[0], _topic(m["subject"]) or "Không có tiêu đề", camp["tpl_name"] or camp["name"]),
        ).lastrowid
        i = c.execute(
            "INSERT INTO box_msgs(thread_id, acc_id, mid, self, addr, name, text, html, at) VALUES(?,?,?,1,?,?,?,?,?)", (t, acc["id"], mid, me, acc["from_name"], text[:200_000], _clean(html)[:900_000], at)
        ).lastrowid
        _index(c, i, t, text)
        if files:
            c.execute("UPDATE box_msgs SET files=? WHERE id=?", (json.dumps(_save(i, [{**f, "size": len(f["b"])} for f in files]), ensure_ascii=False), i))
    touch(t)
    live("list")
    look(con["email"])
    return t


def _index(c: Any, i: int, t: int, text: str) -> None:
    if _done["fts"]:
        h = c.execute("SELECT name, peer, subject FROM box_threads WHERE id=?", (t,)).fetchone()
        c.execute("INSERT OR REPLACE INTO box_fts(rowid, body) VALUES(?,?)", (i, _fold(" ".join([*h, text])[:20_000])))


def _save(i: int, files: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for n, f in enumerate(files[:30]):
        p = DIR / str(i)
        p.mkdir(parents=True, exist_ok=True)
        (p / str(n)).write_bytes(f["b"])
        out.append({"n": n, "name": f["name"], "type": f["type"], "size": f["size"], "cid": f.get("cid", ""), "inline": f.get("inline", False)})
    return out


def touch(t: int) -> None:
    """Dòng tóm tắt của luồng luôn tính lại từ thư thật."""
    m = db.one("SELECT self AND status<>'failed' self, text, at, files FROM box_msgs WHERE thread_id=? ORDER BY at DESC, id DESC LIMIT 1", (t,))
    if not m:
        return
    n = db.one("SELECT SUM(self=0) got, SUM(self=1) sent, SUM(files LIKE '%\"inline\": false%') f FROM box_msgs WHERE thread_id=?", (t,))
    s = re.sub(r"\s+", " ", m["text"])[:200] or ", ".join(f["name"] for f in json.loads(m["files"]))
    db.ex("UPDATE box_threads SET last_at=?, last_text=?, last_self=?, got=?, sent=?, files=? WHERE id=?", (m["at"], s, m["self"], n["got"], n["sent"], n["f"], t))


# ---------- nối Gmail ----------


def _imap(row: Dict[str, Any]) -> Any:
    c = senders._creds(row)
    m = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=25)
    try:
        ok = False
        if c.get("password"):
            try:
                m.login(c["username"], c["password"])
                ok = True
            except imaplib.IMAP4.error:
                if not c.get("refresh_token"):
                    raise
        if not ok:
            from app.services.marketing import oauth

            tok = oauth.access_token(c)
            m.authenticate("XOAUTH2", lambda _: f"user={c['username']}\x01auth=Bearer {tok}\x01\x01".encode())
    except Exception:
        _bye(m)
        raise
    return m


def _bye(m: Any) -> None:
    with contextlib.suppress(Exception):
        m.logout()


RETRY = "Mất kết nối"


def _why(e: Exception) -> str:
    s = str(e)
    if re.search(r"AUTHENTICATIONFAILED|Invalid credentials|Application-specific|\bLOGIN\b|invalid_grant", s, re.I):
        return "Sai mật khẩu ứng dụng"
    if re.search(r"IMAP access is disabled|not enabled for IMAP|web browser", s, re.I):
        return "Gmail đang tắt IMAP hoặc bị Google chặn"
    if isinstance(e, BizError):
        return e.message[:160]
    return RETRY


def _place(aid: int, h: Dict[str, Any], own: Dict[str, int], spam: bool) -> bool:
    """Thư của một Gmail trong kho gửi tới Gmail khác trong kho: nằm ở Spam thì ngừng gửi, ở hộp chính thì ghi là tốt."""
    i = own.get(h["addr"])
    if not i or i == aid:
        return False
    if h["at"] > db.now() - 3 * 86400:
        r = db.one("SELECT spam_ok FROM sender_accounts WHERE id=?", (i,))
        if spam and r and h["at"] > r["spam_ok"]:
            senders.spam(i, f"Thư gửi tới {next((k for k, v in own.items() if v == aid), '')} nằm trong mục Spam")
        elif not spam:
            db.ex("UPDATE sender_accounts SET good_at=MAX(good_at,?) WHERE id=?", (h["at"], i))
    return True


def _scan(m: Any, aid: int, box: str, last: int, uv: str, out: bool, days: int = FIRST, spam: bool = False) -> Tuple[int, str, List[int]]:
    """Đọc các thư mới hơn lần trước. Chỉ tải đủ nội dung của thư cần lấy, thư khác chỉ xem phần đầu rồi bỏ qua.

    Một thư hỏng định dạng thì ghi nhật ký rồi đi tiếp, không để nó chặn mọi thư sau. Đang tải mà đứt mạng thì dừng ngay trước thư đó, lần sau đọc tiếp.
    """
    if m.select(box, readonly=True)[0] != "OK":
        return last, uv, []
    v = str((m.response("UIDVALIDITY")[1] or [b""])[0] or b"")
    if v != uv:
        last = 0
    q = f"UID {last + 1}:*" if last else f"SINCE {time.strftime('%d-%b-%Y', time.gmtime(time.time() - days * 86400))}"
    ids = [int(x) for x in (m.uid("SEARCH", None, q)[1][0] or b"").split()]
    ids = sorted(x for x in ids if x > last)[-1000:]
    got: List[int] = []
    own = {} if out else _own()
    for i in range(0, len(ids), 100):
        part = ids[i : i + 100]
        rs = m.uid("FETCH", ",".join(map(str, part)), f"(UID FLAGS BODY.PEEK[HEADER.FIELDS ({FIELDS})])")[1] or []
        for n, r in enumerate(rs):
            if not isinstance(r, tuple):
                continue
            tail = rs[n + 1] if n + 1 < len(rs) and isinstance(rs[n + 1], bytes) else b""
            u = re.search(rb"UID (\d+)", r[0] + b" " + tail)
            if not u:
                continue
            uid = int(u.group(1))
            try:
                h = _head(r[1])
                h["seen"] = b"\\Seen" in r[0] + tail
                mine = not out and _place(aid, h, own, spam)
                if not out and h["addr"].startswith("mailer-daemon@"):
                    db.ex("UPDATE sender_accounts SET inbox_at=0 WHERE id=?", (aid,))  # có thư báo lỗi: đọc ngay ở nhịp tới thay vì chờ 15 phút
                k = None if mine and spam else _known(aid, h, out, spam)
            except Exception as e:
                db.audit("system", "mailbox.head", f"{aid}:{uid}", str(e)[:160])
                continue
            if not k:
                continue
            raw = next((x[1] for x in m.uid("FETCH", str(uid), "(BODY.PEEK[])")[1] or [] if isinstance(x, tuple)), None)
            if not raw:
                return max(last, uid - 1), v, got
            try:
                t = _put(aid, h, _body(raw), k, out)
            except Exception as e:
                db.audit("system", "mailbox.put", f"{aid}:{uid}", str(e)[:160])
                continue
            if t and not out and not h["auto"] and not h["seen"]:
                got.append(t)
            elif t:
                got.append(-t)
        last = max(last, part[-1])
    return last, v, got


def _box(m: Any, flag: str) -> str:
    """Tên thư mục theo vai trò (\\Sent, \\Junk), Gmail đổi tên theo ngôn ngữ."""
    for r in m.list()[1] or []:
        s = r.decode("utf-8", "replace") if isinstance(r, bytes) else str(r)
        if flag in s:
            return s[s.index('"/"') + 3 :].strip() if '"/"' in s else s.split()[-1]
    return ""


def note(aid: int, e: Exception) -> None:
    """Ghi lỗi đọc thư. Mạng chập chờn thì hỏng ba lần liền mới báo, sai mật khẩu hay tắt IMAP thì báo ngay."""
    s, was = _why(e), db.one("SELECT fails, error FROM box_sync WHERE acc_id=?", (aid,)) or {"fails": 0, "error": ""}
    show = s if s != RETRY or was["fails"] >= 2 else ""
    db.ex("UPDATE box_sync SET error=?, fails=fails+1 WHERE acc_id=?", (show, aid))
    if show != was["error"]:
        live("state")


def probe(row: Dict[str, Any]) -> str:
    """Thử đọc thư ngay, dùng chung cho nút Kiểm tra: được thì tắt cảnh báo cũ và hẹn đọc lại liền, hỏng thì trả lý do."""
    ensure()
    db.ex("INSERT OR IGNORE INTO box_sync(acc_id) VALUES(?)", (row["id"],))
    try:
        m = _imap(row)
        try:
            if m.select("INBOX", readonly=True)[0] != "OK":
                raise OSError("INBOX")
        finally:
            _bye(m)
    except Exception as e:
        db.ex("UPDATE box_sync SET error=?, fails=fails+1 WHERE acc_id=?", (_why(e), row["id"]))
        live("state")
        return _why(e)
    db.ex("UPDATE box_sync SET error='', fails=0, at=0 WHERE acc_id=?", (row["id"],))
    live("state")
    return ""


def sync(row: Dict[str, Any]) -> List[int]:
    """Đọc một Gmail, chạy ở luồng riêng. Trả id luồng có thư khách mới (số âm là đổi nhưng không cần báo)."""
    ensure()
    aid = row["id"]
    db.ex("INSERT OR IGNORE INTO box_sync(acc_id) VALUES(?)", (aid,))
    s = db.one("SELECT * FROM box_sync WHERE acc_id=?", (aid,))
    db.ex("UPDATE box_sync SET at=? WHERE acc_id=?", (db.now(), aid))
    try:
        m = _imap(row)
        try:
            back = 2 if s["ok_at"] else FIRST
            iu, iv, got = _scan(m, aid, "INBOX", s["in_uid"], s["in_v"], False, back)
            ou, ov, su, sv = s["out_uid"], s["out_v"], s["spam_uid"], s["spam_v"]
            sent, junk = _box(m, "\\Sent"), _box(m, "\\Junk")
            if junk:
                su, sv, g3 = _scan(m, aid, junk, su, sv, False, back, spam=True)
                got += g3
            if not s["ok_at"]:  # lần đọc đầu lấy cả thư cũ: hiện lên nhưng không báo dồn dập
                got = [-abs(x) for x in got]
            if sent:
                ou, ov, g2 = _scan(m, aid, sent, ou, ov, True, back)
                got += [-abs(x) for x in g2]
        finally:
            _bye(m)
    except Exception as e:
        note(aid, e)
        return []
    db.ex("UPDATE box_sync SET in_uid=?, in_v=?, out_uid=?, out_v=?, spam_uid=?, spam_v=?, ok_at=?, error='', fails=0 WHERE acc_id=?", (iu, iv, ou, ov, su, sv, db.now(), aid))
    return got


def due(force: bool = False) -> List[Dict[str, Any]]:
    """Gmail tới lượt đọc: mới gửi hoặc đang có khách nhắn thì mỗi phút, còn lại 15 phút. Vòng này chỉ là lưới đỡ, thư mới do idle.py báo ngay."""
    ensure()
    t = db.now()
    return [
        r
        for r in db.q(
            "SELECT a.*, COALESCE(s.at,0) sat, COALESCE(s.fails,0) serr, (a.last_used_at>? OR EXISTS(SELECT 1 FROM box_threads b WHERE b.acc_id=a.id AND b.last_at>?)) hot FROM sender_accounts a LEFT JOIN box_sync s ON s.acc_id=a.id "
            "WHERE a.status IN ('active','paused') ORDER BY sat",
            (t - KEEP_DAYS * 86400, t - KEEP_DAYS * 86400),
        )
        if r["id"] not in _busy and t - r["sat"] >= (5 if force else SLOW if r["serr"] > 5 or not r["hot"] else EVERY)
    ]


def watched() -> List[Dict[str, Any]]:
    """Mỗi Gmail giữ hai đường nghe, hộp đến và Đã gửi: thư tới hay thư gửi bằng điện thoại đều biết trong một hai giây."""
    ensure()
    return db.q("SELECT * FROM sender_accounts WHERE status IN ('active','paused') ORDER BY last_used_at DESC LIMIT 60")


def live(what: str, **k: Any) -> None:
    bus.publish("mail", {"what": what, **k}, admin_only=True)


async def _one(row: Dict[str, Any]) -> None:
    _busy.add(row["id"])
    try:
        got = await asyncio.to_thread(sync, row)
    except Exception as e:
        db.audit("system", "mailbox.sync", str(row["id"]), str(e)[:160])
        return
    finally:
        _busy.discard(row["id"])
    for t in dict.fromkeys(x for x in got if x > 0):
        x = db.one("SELECT id, peer, name, subject, last_text FROM box_threads WHERE id=?", (t,))
        live("new", thread=t, peer=x["peer"], name=x["name"], text=x["last_text"][:120] or x["subject"])
    if any(x < 0 for x in got):
        live("list")


_tasks: set = set()


def refresh() -> int:
    """Bấm Làm mới: đọc ngay mọi Gmail ở nền rồi báo xong, có hàng trăm Gmail cũng không treo trang."""
    rows = due(True)

    async def run() -> None:
        gate = asyncio.Semaphore(LANES)

        async def one(r: Dict[str, Any]) -> None:
            async with gate:
                if r["id"] not in _busy:
                    await _one(r)

        await asyncio.gather(*(one(r) for r in rows))
        live("synced")

    k = asyncio.create_task(run())
    _tasks.add(k)
    k.add_done_callback(_tasks.discard)
    return len(rows)


async def loop() -> None:
    from app.services.marketing import idle

    await asyncio.sleep(12)
    tasks: set = set()
    n, main = 0, asyncio.get_running_loop()
    _loop["main"] = main
    wait: Dict[int, bool] = {}

    def ring(row: Dict[str, Any]) -> None:
        """Gmail vừa báo có thư: đọc ngay. Đang đọc dở thì chờ xong rồi đọc lại."""

        async def go() -> None:
            await asyncio.sleep(0.3)  # hai đường nghe báo cùng lúc thì gộp một lần đọc
            while row["id"] in _busy:
                await asyncio.sleep(0.3)
            wait.pop(row["id"], None)
            await _one(row)

        def put() -> None:
            if wait.get(row["id"]):
                return
            wait[row["id"]] = True
            k = main.create_task(go())
            _tasks.add(k)
            k.add_done_callback(_tasks.discard)

        main.call_soon_threadsafe(put)

    while True:
        try:
            if n % 15 == 0:
                await asyncio.to_thread(idle.keep, watched(), ring)
            n += 1
            for r in due()[: max(0, LANES - len(tasks))]:
                k = asyncio.create_task(_one(r))
                tasks.add(k)
                k.add_done_callback(tasks.discard)
        except Exception as e:
            db.audit("system", "mailbox.loop", "", str(e)[:160])
        await asyncio.sleep(2)


# ---------- xem ----------


def badge() -> int:
    ensure()
    return db.one(f"SELECT COUNT(DISTINCT t.peer) n FROM box_threads t WHERE {FOLDERS['unread']}")["n"]


def state() -> Dict[str, Any]:
    ensure()
    from app.services.zalo import hub

    sy = {r["acc_id"]: r for r in db.q("SELECT * FROM box_sync")}
    acc = [{"id": r["id"], "email": senders.email(r), "error": (sy.get(r["id"]) or {}).get("error", ""), "can": r["status"] in ("active", "paused")} for r in senders.all_rows() if r["status"] != "stored"]
    runs = db.q("SELECT k.id, k.name, COUNT(*) n FROM box_threads t JOIN campaigns k ON k.id=t.campaign_id WHERE t.trash=0 AND t.got>0 GROUP BY k.id ORDER BY k.id DESC LIMIT 200")
    lot = db.q("SELECT o.id, o.name, x.n FROM (SELECT z.lot_id i, COUNT(*) n FROM box_threads t CROSS JOIN lot_contacts z ON z.contact_id=t.contact_id WHERE t.trash=0 AND t.got>0 GROUP BY z.lot_id) x JOIN email_lots o ON o.id=x.i ORDER BY o.id DESC")
    return {"counts": {"unread": badge(), "wait": threads({"f": "wait"}, size=0)["total"]}, "accounts": acc, "runs": runs, "lots": lot, "quick": hub.quick(), "at": max((r["ok_at"] for r in sy.values()), default=0)}


def _where(d: Any) -> Tuple[str, List[Any]]:
    """Mục đang xem cùng mọi bộ lọc. Danh sách và thao tác hàng loạt dùng chung nên không bao giờ lệch nhau."""
    w, a = FOLDERS.get(str(d.get("f") or "")) or FOLDERS["inbox"], []
    q = str(d.get("q") or "").strip()[:200]
    if q:  # tìm thì tìm ở mọi mục, trừ thùng rác
        ws = re.findall(r"\w+", _fold(q))
        if _done["fts"] and ws:
            w = "t.trash=0 AND t.id IN (SELECT m.thread_id FROM box_msgs m WHERE m.id IN (SELECT rowid FROM box_fts WHERE box_fts MATCH ?))"
            a.append(" ".join(f'"{x}"*' for x in ws))
        else:
            w = "t.trash=0 AND (t.peer LIKE ? OR t.name LIKE ? OR t.subject LIKE ? OR EXISTS(SELECT 1 FROM box_msgs m WHERE m.thread_id=t.id AND m.text LIKE ?))"
            a += [f"%{q}%"] * 4
    n = lambda k: int(d.get(k) or 0) if str(d.get(k) or "").isdigit() else 0  # noqa: E731
    for k, x in (("acc", "t.acc_id=?"), ("run", "t.campaign_id=?"), ("lot", "t.contact_id IN (SELECT contact_id FROM lot_contacts WHERE lot_id=?)")):
        if n(k):
            w += f" AND {x}"
            a.append(n(k))
    return w, a


def _top(d: Any) -> Tuple[str, List[Any]]:
    """Mỗi người một dòng: chỉ giữ cuộc thư mới nhất của họ trong những cuộc đang lọc (D-293).

    Cần phản hồi thì xét trên mọi cuộc thư: mình vừa viết ở cuộc khác nghĩa là đã phản hồi.
    """
    w, a = _where(d)
    whole = str(d.get("f") or "") == "wait" and not str(d.get("q") or "").strip()
    wx, ax = ("x.trash=0", []) if whole else (re.sub(r"\bt\.", "x.", w), a)
    return f"{w} AND NOT EXISTS(SELECT 1 FROM box_threads x WHERE x.peer=t.peer AND (x.last_at, x.id)>(t.last_at, t.id) AND {wx})", [*a, *ax]


def threads(d: Any, before: int = 0, size: int = 50) -> Dict[str, Any]:
    ensure()
    w, a = _top(d)
    tot = db.one(f"SELECT COUNT(*) n FROM box_threads t WHERE {w}", tuple(a))["n"]
    if not size:
        return {"total": tot, "rows": []}
    if before:
        w += " AND (t.last_at, t.id) < (SELECT last_at, id FROM box_threads WHERE id=?)"
        a.append(before)
    rows = db.q(f"SELECT t.id, t.acc_id, t.contact_id, t.campaign_id, t.peer, t.name, t.subject, t.last_at, t.last_text, t.last_self, t.got, t.sent, t.files, (SELECT u.picture FROM users u WHERE u.email=t.peer AND u.email<>'' LIMIT 1) pic, (SELECT COUNT(*) FROM box_threads y JOIN box_msgs m ON m.thread_id=y.id WHERE y.peer=t.peer AND y.trash=0) n, (SELECT SUM(y.unread) FROM box_threads y WHERE y.peer=t.peer AND y.trash=0) unread FROM box_threads t WHERE {w} ORDER BY t.last_at DESC, t.id DESC LIMIT ?", (*a, min(400, max(10, size))))
    return {"total": tot, "rows": rows}


def thread(i: int) -> Dict[str, Any]:
    ensure()
    t = db.one("SELECT * FROM box_threads WHERE id=?", (i,))
    if not t:
        raise BizError(404, "Không tìm thấy thư này")
    return t


def _msg(m: Dict[str, Any]) -> Dict[str, Any]:
    return {**{k: m[k] for k in ("id", "self", "addr", "name", "text", "html", "quote", "status", "error", "at")}, "files": list(json.loads(m["files"]))}


def detail(i: int) -> Dict[str, Any]:
    """Mọi thư qua lại với người của cuộc thư này, ở mọi Gmail. Phản hồi thì đi đúng cuộc thư i."""
    t = thread(i)
    every = db.q("SELECT id, subject, campaign_id, unread, trash FROM box_threads WHERE peer=? AND (trash=0 OR id=?) ORDER BY last_at DESC", (t["peer"], i))
    t["unread"], t["campaign_id"] = sum(x["unread"] for x in every), t["campaign_id"] or next((x["campaign_id"] for x in every if x["campaign_id"]), 0)
    subj = {x["id"]: x["subject"] for x in every}
    ms = db.q(f"SELECT * FROM (SELECT * FROM box_msgs WHERE thread_id IN ({','.join('?' * len(subj))}) ORDER BY at DESC, id DESC LIMIT 200) ORDER BY at, id", tuple(subj))
    acc = db.one("SELECT * FROM sender_accounts WHERE id=?", (t["acc_id"],))
    con = db.one("SELECT id, email, status, send_count FROM contacts WHERE id=? OR email=? ORDER BY id=? DESC LIMIT 1", (t["contact_id"], t["peer"], t["contact_id"]))
    lot = db.q("SELECT o.id, o.name FROM lot_contacts z JOIN email_lots o ON o.id=z.lot_id WHERE z.contact_id=? ORDER BY o.id DESC", (con["id"],)) if con else []
    run = db.one("SELECT id, name FROM campaigns WHERE id=?", (t["campaign_id"],)) if t["campaign_id"] else None
    usr = db.one("SELECT id, username, full_name, picture, balance FROM users WHERE lower(email)=? AND email<>''", (t["peer"],))
    return {"thread": t, "acc": {"id": t["acc_id"], "email": senders.email(acc) if acc else "", "name": acc["from_name"] if acc else "", "ok": bool(acc and acc["status"] != "stored")}, "contact": con, "lots": lot, "run": run, "user": usr, "msgs": [{**_msg(m), "subject": subj[m["thread_id"]]} for m in ms]}


ACTS = {"read": "unread=0", "unread": "unread=MAX(unread,1)"}


def act(ids: List[int], a: str, every: Any = None) -> int:
    """Thao tác trên các thư đã chọn, hoặc mọi thư đang lọc (every là bộ lọc)."""
    ensure()
    if every is not None:
        w, arg = _top(every)
        pick = f"SELECT t.id FROM box_threads t WHERE {w}"
    else:
        arg = [int(i) for i in ids if str(i).isdigit()][:1000]
        pick = ",".join("?" * len(arg))
    if not arg and every is None:
        raise BizError(400, "Chưa chọn thư nào")
    if a not in ACTS and a != "delete":
        raise BizError(404, "Không có thao tác này")
    if a != "unread":  # một dòng là một người: đọc hay xóa thì áp dụng cho mọi cuộc thư với người đó
        pick = f"SELECT id FROM box_threads WHERE trash=0 AND peer IN (SELECT peer FROM box_threads WHERE id IN ({pick}))"
    gone: List[int] = []
    with db.tx() as c:
        if a == "delete":  # chỉ mất ở đây, thư gốc trong Gmail vẫn còn
            gone = [x[0] for x in c.execute(f"SELECT m.id FROM box_msgs m JOIN box_threads t ON t.id=m.thread_id WHERE m.files<>'[]' AND t.id IN ({pick})", tuple(arg))]
            n = c.execute(f"DELETE FROM box_threads WHERE id IN ({pick})", tuple(arg)).rowcount
        else:
            n = c.execute(f"UPDATE box_threads SET {ACTS[a]} WHERE id IN ({pick})", tuple(arg)).rowcount
    for m in gone:
        shutil.rmtree(DIR / str(m), ignore_errors=True)
    live("list")
    return n


# ---------- trả lời, chuyển tiếp, soạn mới ----------


def _files_in(d: Dict[str, Any]) -> List[Dict[str, Any]]:
    out, tot = [], 0
    for f in (d.get("files") or [])[:20]:
        try:
            b = base64.b64decode(str(f.get("data") or ""), validate=True)
        except (ValueError, AttributeError) as e:
            raise BizError(400, "Tệp đính kèm không đọc được") from e
        n = _name(f.get("name") or "tep")
        out.append({"name": n, "type": mimetypes.guess_type(n)[0] or "application/octet-stream", "size": len(b), "b": b})
    if d.get("fwd"):
        m = db.one("SELECT id, files FROM box_msgs WHERE id=?", (int(d["fwd"]),))
        for f in json.loads(m["files"]) if m else []:
            p = DIR / str(m["id"]) / str(f["n"])
            if not f["inline"] and p.is_file():
                out.append({"name": f["name"], "type": f["type"], "size": f["size"], "b": p.read_bytes()})
    tot = sum(f["size"] for f in out)
    if tot > MAX_ALL:
        raise BizError(400, "Tổng tệp đính kèm lớn hơn 25 MB, Gmail không nhận")
    if any(not f["b"] for f in out):
        raise BizError(400, "Có tệp trống")
    return out


def _new(t: Dict[str, Any], d: Dict[str, Any], quote: str, refs: str) -> int:
    html = letter.wash(d.get("html")) if d.get("html") else ""
    text = (letter.plain(html) if html else str(d.get("text") or "")).replace("\r\n", "\n").strip()[:100_000]
    if not text and "<img" in html:
        text = "Ảnh"
    files = _files_in(d)
    if not text and not files:
        raise BizError(400, "Nhập nội dung thư")
    acc = db.one("SELECT * FROM sender_accounts WHERE id=?", (t["acc_id"],))
    if not acc:
        raise BizError(400, "Gmail nhận thư này không còn trong hệ thống")
    me = senders.email(acc)
    i = db.ex(
        "INSERT INTO box_msgs(thread_id, acc_id, mid, self, addr, name, text, html, quote, refs, status, at) VALUES(?,?,?,1,?,?,?,?,?,?,'sending',?)",
        (t["id"], t["acc_id"], make_msgid(domain=me.split("@")[-1]), me, acc["from_name"], text, html, quote, refs, db.now()),
    )
    db.ex("UPDATE box_msgs SET files=? WHERE id=?", (json.dumps(_save(i, files), ensure_ascii=False), i))
    with db.tx() as c:
        _index(c, i, t["id"], text)
    db.ex("UPDATE box_threads SET unread=0 WHERE id=?", (t["id"],))
    touch(t["id"])
    return i


def _cite(m: Dict[str, Any]) -> str:
    """Trích thư trước ở cuối thư trả lời, đúng kiểu Gmail."""
    body = m["html"] or H.escape(m["text"]).replace("\n", "<br>")
    body = re.sub(r"(?is)<style\b.*?</style>", "", body)
    body = re.sub(r"""(?is)<img[^>]+/api/admin/mailbox/files/[^>]*>""", "", body)
    who = H.escape(f"{m['name']} <{m['addr']}>" if m["name"] else m["addr"])
    return f'<div class="gmail_quote"><div class="gmail_attr">Vào {time.strftime("%H:%M %d/%m/%Y", time.localtime(m["at"]))}, {who} đã viết:<br></div><blockquote class="gmail_quote" style="margin:0 0 0 .8ex;border-left:1px solid #ccc;padding-left:1ex">{body}</blockquote></div>'


def reply(i: int, d: Dict[str, Any]) -> Dict[str, Any]:
    t = thread(i)
    ms = db.q("SELECT * FROM box_msgs WHERE thread_id=? AND status='sent' ORDER BY at, id", (i,))
    last = next((m for m in reversed(ms) if not m["self"]), ms[-1] if ms else None)
    refs = " ".join(dict.fromkeys([*(last["refs"].split() if last else []), *([last["mid"]] if last else [])][-20:]))
    return _msg(db.one("SELECT * FROM box_msgs WHERE id=?", (_new(t, d, _cite(last) if last else "", refs),)))


def compose(d: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
    """Thư mới hoặc chuyển tiếp: mở một luồng riêng với người nhận."""
    ensure()
    to = dedup.norm(d.get("to"))
    if not dedup.valid(to):
        raise BizError(400, "Địa chỉ người nhận không đúng")
    subj = re.sub(r"\s+", " ", str(d.get("subject") or "")).strip()[:300]
    if not subj:
        raise BizError(400, "Nhập tiêu đề thư")
    acc = db.one("SELECT * FROM sender_accounts WHERE id=?", (int(d.get("acc") or 0),))
    if not acc or acc["status"] not in ("active", "paused"):
        raise BizError(400, "Chọn Gmail để gửi")
    q = ""
    if d.get("fwd"):
        m = db.one("SELECT * FROM box_msgs WHERE id=?", (int(d["fwd"]),))
        q = _cite(m) if m else ""
    con = db.one("SELECT id FROM contacts WHERE email=?", (to,))
    t = db.ex("INSERT INTO box_threads(contact_id, acc_id, peer, name, subject, last_at) VALUES(?,?,?,?,?,?)", (con["id"] if con else 0, acc["id"], to, to.split("@")[0], subj, db.now()))
    try:
        i = _new(thread(t), {**d, "text": d.get("text") or ("Chuyển tiếp thư bên dưới." if q and not letter.plain(str(d.get("html") or "")) else ""), "html": d.get("html") if letter.plain(str(d.get("html") or "")) or "<img" in str(d.get("html") or "") else ""}, q, "")
    except BizError:
        db.ex("DELETE FROM box_threads WHERE id=?", (t,))
        raise
    return t, _msg(db.one("SELECT * FROM box_msgs WHERE id=?", (i,)))


def build(i: int) -> Tuple[Dict[str, Any], EmailMessage, str]:
    m = db.one("SELECT * FROM box_msgs WHERE id=?", (i,))
    t = thread(m["thread_id"])
    acc = senders.get(m["acc_id"])
    me = senders.email(acc)
    first = db.one("SELECT MIN(id) i FROM box_msgs WHERE thread_id=?", (t["id"],))["i"] == i
    e = EmailMessage()
    e["Subject"] = t["subject"] if first else f"Re: {t['subject']}"
    e["From"] = formataddr((acc["from_name"] or me, me))
    e["To"] = t["peer"]
    e["Message-ID"] = m["mid"]
    if m["refs"]:
        e["In-Reply-To"] = m["refs"].split()[-1]
        e["References"] = m["refs"]
    q = _plain(m["quote"])
    e.set_content(m["text"] + ("\n\n" + "\n".join("> " + x for x in q.splitlines()) if q else "") + "\n")
    body = _URL.sub(r'<a href="\1">\1</a>', H.escape(m["text"], quote=False)).replace("\n", "<br>")
    body, pics = design.attach(f'<div dir="ltr" style="{letter.BASE}">{m["html"]}</div>' if m["html"] else f'<div dir="ltr">{body}</div>')
    e.add_alternative(body + ("<br>" + m["quote"] if m["quote"] else ""), subtype="html")
    for cid, p in pics.items():
        e.get_payload()[1].add_related(p.read_bytes(), "image", {"jpg": "jpeg"}.get(p.suffix[1:].lower(), p.suffix[1:].lower()), cid=f"<{cid}>", filename=p.name, disposition="inline")
    for f in json.loads(m["files"]):
        a, _, b = f["type"].partition("/")
        e.add_attachment((DIR / str(i) / str(f["n"])).read_bytes(), maintype=a, subtype=b or "octet-stream", filename=f["name"])
    return acc, e, t["peer"]


def _smtp(acc: Dict[str, Any], e: EmailMessage) -> None:
    senders.deliver(acc["id"], senders._creds(acc), e)


async def deliver(i: int) -> Dict[str, Any]:
    """Gửi một thư đã cất. Lỗi thì thư vẫn còn trong luồng kèm nút Gửi lại."""
    m = db.one("SELECT * FROM box_msgs WHERE id=?", (i,))
    if not m or not m["self"]:
        raise BizError(404, "Không tìm thấy thư này")
    try:
        acc, e, _ = build(i)
        await asyncio.to_thread(_smtp, acc, e)
    except senders.SendError as x:
        db.ex("UPDATE box_msgs SET status='failed', error=? WHERE id=?", (x.msg[:200], i))
    except (BizError, OSError) as x:
        db.ex("UPDATE box_msgs SET status='failed', error=? WHERE id=?", (getattr(x, "message", "Không đọc được tệp đính kèm")[:200], i))
    else:
        db.ex("UPDATE box_msgs SET status='sent', error='', at=? WHERE id=?", (db.now(), i))
        db.ex("UPDATE sender_accounts SET sent_today=CASE WHEN quota_day=? THEN sent_today+1 ELSE 1 END, quota_day=?, last_used_at=? WHERE id=?", (senders.today(), senders.today(), db.now(), acc["id"]))
    touch(m["thread_id"])
    live("list")
    return _msg(db.one("SELECT * FROM box_msgs WHERE id=?", (i,)))


def retry(i: int) -> None:
    with db.tx() as c:
        if not c.execute("UPDATE box_msgs SET status='sending', error='' WHERE id=? AND status='failed'", (i,)).rowcount:
            raise BizError(400, "Thư này không ở trạng thái lỗi")


def file(mid: int, n: int) -> Tuple[Path, Dict[str, Any]]:
    ensure()
    m = db.one("SELECT files FROM box_msgs WHERE id=?", (mid,))
    f = next((x for x in json.loads(m["files"]) if x["n"] == n), None) if m else None
    p = DIR / str(int(mid)) / str(int(n))
    if not f or not p.is_file():
        raise BizError(404, "Tệp không còn")
    return p, f
