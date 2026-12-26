import asyncio
import contextlib
import html
import re
import time
from typing import Any, Dict, Optional, Sequence

from app.core import site
from app.core import database as db
from app.core.text import fmt
from app.integrations import mailer
from app.integrations.payments import payment_client
from app.services import inbox, mailtpl

_tg_last: Dict[str, float] = {}
_KV = re.compile(r"([^:.,]{1,24}): (.{1,70})")  # dòng "tên: giá trị" thì thành một dòng trong bảng của thư
# Trang mở ra khi bấm liên kết trong tin Telegram
_GO = {
    **dict.fromkeys(("fail", "short", "order"), "admin/orders"),
    **dict.fromkeys(("unmatched", "topup", "expired", "bank"), "admin/tx"),
    **dict.fromkeys(("stock", "cost", "supplier", "risk"), "admin/products"),
    "warranty": "support",
    "newuser": "admin/users",
}


def _link(event: str) -> str:
    b = site.base()
    if not site.is_public(re.sub(r"^https?://", "", b)):
        return ""
    return f"\n\n{b}/#{'admin/team' if event.startswith('team_') else _GO.get(event, 'admin/dash')}"


def _tg_safe(text: str) -> str:
    t = html.escape(str(text), quote=False)
    return t.replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>")


def notify(event: str, text: str, cooldown: int = 0, subject: str = "", key: str = "", people: Sequence[Dict[str, Any]] = (), card: Optional[Dict[str, Any]] = None) -> None:
    """card: phần riêng của thư theo loại (event, title, lines, rows, big của mailtpl.note), không có thì lấy từ text. people: thành viên nhóm liên quan, ai có email hay Telegram riêng thì nhận thêm bản gửi thẳng."""
    k = key or event + text[:40]
    if cooldown and time.time() - _tg_last.get(k, 0) < cooldown:
        return
    if cooldown:
        if len(_tg_last) > 500:
            _tg_last.clear()
        _tg_last[k] = time.time()
    with contextlib.suppress(Exception):
        inbox.from_admin_event(event, text)
    tg, ml = (db.get_section("telegram"), db.get_section("mail"))
    chats = {str(x).strip() for x in (tg.get("chat_id"), *(m.get("tg") for m in people)) if str(x or "").strip()}
    mails = {str(x).strip().lower() for x in (ml.get("owner"), *(m.get("email") for m in people)) if mailer.EMAIL_RE.match(str(x or "").strip())}
    if not (tg.get("on") and tg.get("token") and (tg.get("events") or {}).get(event)):
        chats = set()
    if not (mails and mailer.ready() and (ml.get("owner_events") or {}).get(event)):
        mails = set()
    if not (chats or mails):
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    for c in chats:
        loop.create_task(payment_client.send_telegram_message(tg["token"], c, _tg_safe(text + _link(event))))
    if mails:
        plain = re.sub("</?b>", "", text)
        ls = [x for x in plain.split("\n") if x.strip()]
        sub = mailtpl.short(subject or (ls[0] + (f": {ls[1]}" if len(ls) > 1 else "")), 78)
        m = mailtpl.note(**card) if card else mailtpl.note(event, ls[0], [x for x in ls[1:] if not _KV.fullmatch(x)], [_KV.fullmatch(x).groups() for x in ls[1:] if _KV.fullmatch(x)])
        for to in mails:
            loop.create_task(mailer.send(to, sub, m["html"], m["text"], images=m["images"]))


def fmt_msg(tpl: Any, default: str, **kw: Any) -> str:

    def sub(t: str) -> str:
        return re.sub(
            "\\{(n|q|k|amount)\\}",
            lambda m: (
                (fmt(int(kw[m.group(1)])) if m.group(1) == "amount" else str(int(kw.get(m.group(1), 0))))
                if m.group(1) in kw
                else m.group(0)
            ),
            t,
        )

    try:
        t = str(tpl or "").strip()[:200]
        if t and (not re.search("nhà cung cấp|nguồn hàng|nguồn|supplier|\\bapi\\b|đại lý|ví nhập", t, re.I)):
            return sub(t)
    except Exception:
        pass
    return sub(default)


_ALERT_EV = (
    ("short", "short"),
    ("sup", "supplier"),
    ("bal", "supplier"),
    ("rp", "risk"),
    ("ru", "risk"),
    ("rh", "risk"),
)


def alert(tg_text: str, subject: str, cooldown: int = 600, key: str = "", event: str = "") -> None:
    k = key or subject
    ev = event or next((e for pre, e in _ALERT_EV if k.startswith(pre)), "fail")
    notify(ev, tg_text, cooldown, subject, "al:" + k)
