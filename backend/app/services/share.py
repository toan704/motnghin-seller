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


def _init() -> None:
    db.ex("CREATE TABLE IF NOT EXISTS share_members (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, part REAL NOT NULL DEFAULT 1, active INTEGER NOT NULL DEFAULT 1, created_at INTEGER NOT NULL)")
    db.ex("CREATE TABLE IF NOT EXISTS share_rounds (id INTEGER PRIMARY KEY AUTOINCREMENT, no INTEGER NOT NULL UNIQUE, start_at INTEGER NOT NULL, end_at INTEGER NOT NULL DEFAULT 0, snap TEXT NOT NULL DEFAULT '', closed_by TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '')")
    db.ex("CREATE TABLE IF NOT EXISTS share_costs (id INTEGER PRIMARY KEY AUTOINCREMENT, round_id INTEGER NOT NULL, kind TEXT NOT NULL, name TEXT NOT NULL, amount INTEGER NOT NULL, at INTEGER NOT NULL, auto INTEGER NOT NULL DEFAULT 0)")
    have = {r["name"] for r in db.q("PRAGMA table_info(share_members)")}
    for col in ("email", "tg"):
        if col not in have:
            db.ex(f"ALTER TABLE share_members ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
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


def member_save(mid: int, name: str, part: Optional[float], email: Optional[str] = None, tg: Optional[str] = None) -> None:
    _init()
    name = name.strip()[:40]
    if not name:
        raise BizError(400, "Nhập tên thành viên")
    old = db.one("SELECT * FROM share_members WHERE id=?", (mid,)) if mid else None
    if mid and not old:
        raise BizError(404, "Người này không còn trong nhóm")
    old = old or {"part": 1, "email": "", "tg": ""}
    part = old["part"] if part is None else part
    email = old["email"] if email is None else email.strip().lower()[:120]
    tg = old["tg"] if tg is None else tg.strip()[:40]
    if email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", email):
        raise BizError(400, "Email chưa đúng")
    if tg and not re.fullmatch(r"-?\d{5,20}", tg):
        raise BizError(400, "Chat ID Telegram là dãy số, ví dụ 123456789")
    if not 0 < part <= 1000:
        raise BizError(400, "Số phần phải lớn hơn 0")
    if db.one("SELECT 1 FROM share_members WHERE active=1 AND id<>? AND lower(name)=lower(?)", (mid, name)):
        raise BizError(400, "Tên này đã có trong nhóm")
    if mid:
        db.ex("UPDATE share_members SET name=?, part=?, email=?, tg=? WHERE id=?", (name, part, email, tg, mid))
    else:
        db.ex("INSERT INTO share_members(name, part, email, tg, created_at) VALUES(?,?,?,?,?)", (name, part, email, tg, db.now()))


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
