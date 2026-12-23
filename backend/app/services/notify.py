import asyncio
import contextlib
import html
import re
import time
from typing import Any, Dict

from app.core import site
from app.core import database as db
from app.core.text import fmt
from app.integrations import mailer
from app.integrations.payments import payment_client
from app.services import inbox, mailtpl

_tg_last: Dict[str, float] = {}


def _tg_safe(text: str) -> str:
    t = html.escape(str(text), quote=False)
    return t.replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>")


def notify(event: str, text: str, cooldown: int = 0, subject: str = "", key: str = "") -> None:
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
    to_tg = bool(tg.get("on") and tg.get("token") and tg.get("chat_id") and (tg.get("events") or {}).get(event))
    owner = (ml.get("owner") or "").strip()
    to_mail = bool(
        owner and mailer.EMAIL_RE.match(owner) and mailer.ready() and (ml.get("owner_events") or {}).get(event)
    )
    if not (to_tg or to_mail):
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    if to_tg:
        loop.create_task(payment_client.send_telegram_message(tg["token"], tg["chat_id"], _tg_safe(text)))
    if to_mail:
        plain = re.sub("</?b>", "", text)
        ls = [x for x in plain.split("\n") if x.strip()]
        sub = subject or (ls[0] + (f": {ls[1]}" if len(ls) > 1 else ""))[:90]
        tag = mailtpl.OWNER_TAG.get(event)
        if tag and not sub.startswith("["):
            sub = f"[{tag}] {sub}"
        m = mailtpl.owner(sub, plain.split("\n"))
        loop.create_task(mailer.send(owner, sub, m["html"], m["text"], images=m["images"]))


def config_url() -> str:
    return site.base()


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
