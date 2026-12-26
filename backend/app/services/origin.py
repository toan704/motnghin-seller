"""Khách đến từ đâu (D-264): từ thư Gmail marketing hay tự đến.

Mọi liên kết trong thư đi qua /g/<số đợt>, trang đó ghi một cookie rồi mở web. Đường dẫn chỉ mang số đợt, không mang email hay tên người nhận.
Lúc khách tạo tài khoản thì đọc cookie; mở ở máy khác không có cookie thì xem email đó đã nhận thư trước khi đăng ký chưa.
"""

from typing import Any, Dict, Tuple

from app.core import database as db

COOKIE, KEEP = "tu", 90 * 86400
_COLS = (("came", "TEXT NOT NULL DEFAULT ''"), ("came_run", "INTEGER NOT NULL DEFAULT 0"))
_SENT = "SELECT l.campaign_id FROM campaign_logs l JOIN contacts c ON c.id=l.contact_id WHERE c.email=? AND l.status='sent' AND l.sent_at<=? ORDER BY l.sent_at DESC LIMIT 1"
_done: Dict[str, bool] = {}


def ensure() -> None:
    from app.core import config
    from app.services.marketing import schema

    p = str(config.DB_PATH)
    if _done.get(p):
        return
    schema.ensure()
    with db.tx() as c:
        have = {r[1] for r in c.execute("PRAGMA table_info(users)")}
        for k, ddl in _COLS:
            if k not in have:
                c.execute(f"ALTER TABLE users ADD COLUMN {k} {ddl}")
        if "came" not in have:  # khách cũ: từng nhận thư trước khi đăng ký thì tính là đến từ Gmail
            for i, e, t in c.execute("SELECT id, lower(email), created_at FROM users WHERE role<>'admin' AND email<>''").fetchall():
                x = c.execute(_SENT, (e, t)).fetchone()
                if x:
                    c.execute("UPDATE users SET came='gmail', came_run=? WHERE id=?", (x[0], i))
    _done[p] = True


def _of(cookie: str, email: str) -> Tuple[str, int]:
    if cookie.isdigit() and len(cookie) < 10:
        return "gmail", int(cookie)
    x = db.one(_SENT, (email.strip().lower(), db.now())) if email else None
    return ("gmail", x["campaign_id"]) if x else ("", 0)


def mark(r: Any, uid: int, email: str) -> None:
    """Ghi lúc vừa tạo tài khoản, sau đó không đổi nữa. Hỏng thì bỏ qua, không được làm khách không đăng ký được."""
    try:
        ensure()
        k, n = _of(r.cookies.get(COOKIE, ""), email)
        if k:
            db.ex("UPDATE users SET came=?, came_run=? WHERE id=?", (k, n, uid))
    except Exception as e:
        db.audit("system", "origin.mark", str(uid), str(e)[:160])
