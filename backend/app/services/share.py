"""Người trong nhóm, các lần chia và lãi bán hàng của từng khoảng. Phần góp, chi, chia nằm ở `book.py`."""

import calendar
import json
import re
import time
from typing import Any, Dict, List, Optional

from app.core import database as db
from app.core.errors import BizError

TZ = 7 * 3600
ALL = 4102444800
NAME = "COALESCE(NULLIF(TRIM(u.full_name),''), u.username)"


def _init() -> None:
    db.ex("CREATE TABLE IF NOT EXISTS share_members (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, part REAL NOT NULL DEFAULT 1, active INTEGER NOT NULL DEFAULT 1, created_at INTEGER NOT NULL)")
    db.ex("CREATE TABLE IF NOT EXISTS share_rounds (id INTEGER PRIMARY KEY AUTOINCREMENT, no INTEGER NOT NULL UNIQUE, start_at INTEGER NOT NULL, end_at INTEGER NOT NULL DEFAULT 0, snap TEXT NOT NULL DEFAULT '', closed_by TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '')")
    db.ex("CREATE TABLE IF NOT EXISTS share_costs (id INTEGER PRIMARY KEY AUTOINCREMENT, round_id INTEGER NOT NULL, kind TEXT NOT NULL, name TEXT NOT NULL, amount INTEGER NOT NULL, at INTEGER NOT NULL, auto INTEGER NOT NULL DEFAULT 0)")
    have = {r["name"] for r in db.q("PRAGMA table_info(share_members)")}
    for col in ("email", "tg"):
        if col not in have:
            db.ex(f"ALTER TABLE share_members ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
    if "user_id" not in have:
        db.ex("ALTER TABLE share_members ADD COLUMN user_id INTEGER NOT NULL DEFAULT 0")
    for r in db.q(f"SELECT m.id, {NAME} name FROM share_members m JOIN users u ON u.id=m.user_id WHERE m.name<>{NAME}"):
        db.ex("UPDATE share_members SET name=? WHERE id=?", (r["name"], r["id"]))  # đổi tên tài khoản thì tên trong nhóm đổi theo
    if not db.one("SELECT 1 FROM share_rounds"):
        t = time.gmtime(db.now() + TZ)
        db.ex("INSERT OR IGNORE INTO share_rounds(no, start_at) VALUES(1, ?)", (calendar.timegm((t.tm_year, t.tm_mon, 1, 0, 0, 0)) - TZ,))


def income(a: int, b: int) -> Dict[str, int]:
    """Số liệu hệ thống trong khoảng a tới trước b. Cộng hai khoảng liền nhau luôn bằng cả khoảng."""
    o = db.one(
        "SELECT COALESCE(SUM(o.total-o.refund),0) rev, COALESCE(SUM(o.cost_total),0) cost, COALESCE(SUM(o.refund),0) refund, COALESCE(SUM(CASE WHEN o.channel='warranty' THEN o.cost_total END),0) war, COALESCE(SUM(o.delivered>0),0) n "
        "FROM orders o JOIN users u ON u.id=o.user_id WHERE u.role<>'admin' AND o.status<>'processing' AND o.created_at>=? AND o.created_at<?",
        (a, b),
    )
    bon = db.one("SELECT COALESCE(SUM(w.amount),0) s FROM wallet_tx w JOIN users u ON u.id=w.user_id WHERE u.role<>'admin' AND w.kind='bonus' AND w.created_at>=? AND w.created_at<?", (a, b))["s"]
    return {"rev": o["rev"], "cost": o["cost"], "refund": o["refund"], "war": o["war"], "orders": o["n"], "bonus": bon, "net": o["rev"] - o["cost"] - bon}


def _open() -> Dict[str, Any]:
    _init()
    return db.one("SELECT * FROM share_rounds WHERE end_at=0 ORDER BY no DESC LIMIT 1")


def _late(cur: Dict[str, Any]) -> int:
    """Phần lệch của các kỳ đã chốt tính tới lúc này, trừ phần đã đưa vào các kỳ sau."""
    rows = [(r, json.loads(r["snap"])) for r in db.q("SELECT * FROM share_rounds WHERE end_at>0")]
    if not rows:
        return 0
    return income(min(r["start_at"] for r, _ in rows), cur["start_at"])["net"] - sum(s["net"] + s["late"] for _, s in rows)


def people(active: bool = False) -> List[Dict[str, Any]]:
    """Người trong nhóm kèm tài khoản hệ thống của họ. Email lấy từ tài khoản nếu chưa đặt riêng."""
    _init()
    return db.q(
        "SELECT m.id, m.name, m.part, m.active, m.tg, COALESCE(NULLIF(m.email,''), u.email, '') email, m.user_id user, COALESCE(u.username,'') username, COALESCE(u.picture,'') pic "
        "FROM share_members m LEFT JOIN users u ON u.id=m.user_id" + (" WHERE m.active=1" if active else "") + " ORDER BY m.id"
    )


def accounts(q: str) -> List[Dict[str, Any]]:
    """Tài khoản trong hệ thống chưa ở trong nhóm. Chưa gõ gì thì gợi ý các quản trị."""
    _init()
    w, k = "u.role='admin'", ()
    if q.strip():
        k = ("%" + re.sub(r"([!%_])", r"!\1", q.strip()) + "%",) * 4
        w = "(u.username LIKE ? ESCAPE '!' OR u.full_name LIKE ? ESCAPE '!' OR u.email LIKE ? ESCAPE '!' OR u.phone LIKE ? ESCAPE '!')"
    return db.q(
        f"SELECT u.id, u.username, {NAME} name, u.email, u.picture pic, u.role='admin' admin FROM users u WHERE u.blocked=0 AND {w} "
        "AND u.id NOT IN (SELECT user_id FROM share_members WHERE active=1) ORDER BY u.role='admin' DESC, u.last_seen DESC, u.id LIMIT 8", k)


def member_add(uid: int, mid: int = 0) -> int:
    """Thêm một tài khoản có sẵn vào nhóm, hoặc gắn tài khoản cho người từng được nhập tên tay để giữ nguyên tiền đã góp."""
    _init()
    u = db.one(f"SELECT u.id, {NAME} name FROM users u WHERE u.id=? AND u.blocked=0", (uid,))
    if not u:
        raise BizError(400, "Chọn một tài khoản trong hệ thống")
    if db.one("SELECT 1 FROM share_members WHERE active=1 AND user_id=?", (uid,)):
        raise BizError(400, "Tài khoản này đã ở trong nhóm")
    if mid:
        if not db.one("SELECT 1 FROM share_members WHERE id=? AND active=1", (mid,)):
            raise BizError(404, "Người này không còn trong nhóm")
        db.ex("UPDATE share_members SET user_id=?, name=? WHERE id=?", (uid, u["name"], mid))
        return mid
    old = db.one("SELECT id FROM share_members WHERE user_id=? ORDER BY id DESC", (uid,))
    if old:  # từng rời nhóm thì quay lại đúng dòng cũ
        db.ex("UPDATE share_members SET active=1 WHERE id=?", (old["id"],))
        return old["id"]
    return db.ex("INSERT INTO share_members(name, user_id, created_at) VALUES(?,?,?)", (u["name"], uid, db.now()))


def member_set(mid: int, part: Optional[float], email: Optional[str] = None, tg: Optional[str] = None) -> None:
    """Sửa số phần khi chia, email và Telegram nhận lịch. Tên thì theo tài khoản."""
    old = next((m for m in people() if m["id"] == mid), None)
    if not old:
        raise BizError(404, "Người này không còn trong nhóm")
    part = old["part"] if part is None else part
    email = old["email"] if email is None else email.strip().lower()[:120]
    tg = old["tg"] if tg is None else tg.strip()[:40]
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", email):
        raise BizError(400, "Email chưa đúng")
    if tg and not re.fullmatch(r"-?\d{5,20}", tg):
        raise BizError(400, "Chat ID Telegram là dãy số, ví dụ 123456789")
    if not 0 < part <= 1000:
        raise BizError(400, "Số phần phải lớn hơn 0")
    u = db.one("SELECT email FROM users WHERE id=?", (old["user"],))
    db.ex("UPDATE share_members SET part=?, email=?, tg=? WHERE id=?", (part, "" if u and u["email"] == email else email, tg, mid))


def member_off(mid: int) -> None:
    db.ex("UPDATE share_members SET active=0 WHERE id=?", (mid,))


def start_at(t: int) -> None:
    """Chỉ đợt đầu tiên đổi được ngày bắt đầu, các đợt sau nối liền đợt trước."""
    r = _open()
    if r["no"] != 1:
        raise BizError(400, "Đợt này nối liền đợt trước nên không đổi ngày bắt đầu")
    if not 0 < t <= db.now():
        raise BizError(400, "Ngày bắt đầu phải trước hôm nay")
    db.ex("UPDATE share_rounds SET start_at=? WHERE id=?", (t, r["id"]))
