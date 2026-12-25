"""Hộp thông báo trong ứng dụng: ghi vào DB rồi đẩy qua luồng SSE để hiện pop-up và phát âm thanh."""

import json
import re
from typing import Any, Dict, List

from app.core import database as db
from app.core.events import bus

ADMIN = 0
SUPPORT = "support"

ADMIN_GROUP = {
    "order": "order",
    "fail": "order",
    "short": "order",
    "topup": "wallet",
    "unmatched": "wallet",
    "bank": "wallet",
    "expired": "wallet",
    "warranty": "support",
    "newuser": "customer",
    "cost": "cost",
    "supplier": "source",
    "stock": "source",
    "risk": "source",
    "security": "sys",
    **dict.fromkeys(("team_new", "team_soon", "team_fund"), "team"),
}
REPEAT = {"short", "bank", "risk", "supplier", "stock"}
USER_GROUP = {"welcome": "account", "order": "order", "topup": "wallet", "warranty": "support", "restock": "shop"}
ADMIN_LINK = {"order": "orders", "wallet": "tx", "support": "sup", "customer": "users", "cost": "products", "source": "sources", "sys": "log", "team": "team"}
USER_LINK = {"order": "history", "wallet": "topup", "support": "support", "shop": "shop", "account": "account"}

DEFAULT_PREFS: Dict[str, Any] = {
    "on": True,
    "popup": True,
    "sound": True,
    "volume": 60,
    "groups": {},
}


def _plain(t: str) -> str:
    return re.sub(r"</?b>", "", str(t or ""))


def _skip(group, title, body, link, ref, t):
    return {
        "id": 0,
        "grp": group,
        "title": str(title)[:120],
        "body": str(body)[:300],
        "link": link,
        "ref": ref,
        "created_at": t,
        "read": True,
    }


def push(to: int, group: str, title: str, body: str = "", link: str = "", ref: str = "") -> Dict[str, Any]:
    """to = 0 gửi cho quản trị, còn lại là id khách. Khách chỉ nhận thông báo hỗ trợ; quản trị nhận thêm đơn, ví, khách mới, giá nhập đổi."""
    t = db.now()
    if group != SUPPORT and not (to == ADMIN and group in ADMIN_GROUP.values()):
        return _skip(group, title, body, link, ref, t)
    if (db.get_section("ops").get("web_events") or {}).get(ref, True) is False:
        return _skip(group, title, body, link, ref, t)
    nid = db.ex(
        "INSERT INTO notifs(user_id, grp, title, body, link, ref, created_at, read_at) VALUES(?,?,?,?,?,?,?,0)",
        (int(to), group, str(title)[:120], str(body)[:300], link, str(ref)[:60], t),
    )
    n = {
        "id": nid,
        "grp": group,
        "title": str(title)[:120],
        "body": str(body)[:300],
        "link": link,
        "ref": ref,
        "created_at": t,
        "read": False,
    }
    bus.publish("notif", {"to": int(to), "n": n}, user_id=(None if to == ADMIN else int(to)), admin_only=(to == ADMIN))
    if db.one("SELECT COUNT(*) c FROM notifs WHERE user_id=?", (int(to),))["c"] > 400:
        db.ex(
            "DELETE FROM notifs WHERE user_id=? AND id NOT IN (SELECT id FROM notifs WHERE user_id=? ORDER BY id DESC LIMIT 300)",
            (int(to), int(to)),
        )
    return n


def from_admin_event(event: str, text: str) -> None:
    lines = [x.strip() for x in _plain(text).split("\n") if x.strip()]
    if not lines:
        return
    g = ADMIN_GROUP.get(event)
    if not g:
        return
    if g == "cost" and len(lines) > 1:  # một mặt hàng, một loại tin: trong 6 giờ chỉ cập nhật tin cũ, không thêm dòng mới
        t, body = db.now(), " ".join(lines[1:])
        o = db.one(
            "SELECT id FROM notifs WHERE user_id=? AND grp='cost' AND title=? AND substr(body,1,?)=? AND created_at>? ORDER BY id DESC",
            (ADMIN, lines[0][:120], len(lines[1]) + 1, lines[1] + " ", t - 6 * 3600),
        )
        if o:
            db.ex("UPDATE notifs SET body=? WHERE id=?", (body[:300], o["id"]))
            return
    # Cùng một nội dung trong 6 giờ thì không báo lại, kể cả khi máy chủ vừa khởi động lại (hết hàng rồi có rồi lại hết)
    if event in REPEAT and db.one("SELECT 1 FROM notifs WHERE user_id=? AND title=? AND body=? AND created_at>?", (ADMIN, lines[0][:120], " ".join(lines[1:])[:300], db.now() - 6 * 3600)):
        return
    push(ADMIN, g, lines[0], " ".join(lines[1:]), ADMIN_LINK.get(g, ""), event)


def to_user(user_id: int, event: str, title: str, lines: List[str]) -> None:
    if not user_id:
        return
    g = USER_GROUP.get(event, "account")
    push(int(user_id), g, title, " ".join(str(x) for x in lines[:2]), USER_LINK.get(g, ""), event)


def view(r: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": r["id"],
        "grp": r["grp"],
        "title": r["title"],
        "body": r["body"],
        "link": r["link"],
        "ref": r["ref"],
        "created_at": r["created_at"],
        "read": bool(r["read_at"]),
    }


def prefs_of(u: Dict[str, Any]) -> Dict[str, Any]:
    try:
        p = json.loads(u.get("notif_prefs") or "{}")
    except ValueError:
        p = {}
    out = {**DEFAULT_PREFS, **{k: p[k] for k in ("on", "popup", "sound", "volume", "groups") if k in p}}
    if not isinstance(out["groups"], dict):
        out["groups"] = {}
    return out


def clean_prefs(d: Dict[str, Any]) -> Dict[str, Any]:
    g = d.get("groups") if isinstance(d.get("groups"), dict) else {}
    try:
        vol = max(0, min(100, int(d.get("volume", 60))))
    except (TypeError, ValueError):
        vol = 60
    return {
        "on": bool(d.get("on", True)),
        "popup": bool(d.get("popup", True)),
        "sound": bool(d.get("sound", True)),
        "volume": vol,
        "groups": {re.sub("[^a-z]", "", str(k))[:12]: bool(v) for k, v in list(g.items())[:12]},
    }
