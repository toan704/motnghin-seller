"""Phân chia lợi nhuận (D-194). Mỗi lúc chỉ có một kỳ đang chạy, kỳ sau nối liền kỳ trước.
Tiền chia = lãi hệ thống (doanh thu đã trừ hoàn, tiền nhập gồm cả hàng đổi bảo hành, thưởng nạp) trừ chi phí tự kê.
Tất toán là chụp lại toàn bộ số liệu, không bao giờ xóa. Đơn của kỳ cũ được hoàn hay giao muộn sau khi chốt thì phần lệch tự cộng vào kỳ đang chạy."""

import calendar
import json
import time
from typing import Any, Dict, List, Optional

from app.core import database as db
from app.core.errors import BizError

KINDS = ("server", "power", "risk", "fee", "warranty", "ads", "salary", "tool", "other")
TZ = 7 * 3600
ALL = 4102444800


def _init() -> None:
    db.ex("CREATE TABLE IF NOT EXISTS share_members (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, part REAL NOT NULL DEFAULT 1, active INTEGER NOT NULL DEFAULT 1, created_at INTEGER NOT NULL)")
    db.ex("CREATE TABLE IF NOT EXISTS share_rounds (id INTEGER PRIMARY KEY AUTOINCREMENT, no INTEGER NOT NULL UNIQUE, start_at INTEGER NOT NULL, end_at INTEGER NOT NULL DEFAULT 0, snap TEXT NOT NULL DEFAULT '', closed_by TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '')")
    db.ex("CREATE TABLE IF NOT EXISTS share_costs (id INTEGER PRIMARY KEY AUTOINCREMENT, round_id INTEGER NOT NULL, kind TEXT NOT NULL, name TEXT NOT NULL, amount INTEGER NOT NULL, at INTEGER NOT NULL, auto INTEGER NOT NULL DEFAULT 0)")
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


def split(pot: int, members: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Chia theo phần, tổng khớp từng đồng. Lỗ thì không ai nhận."""
    tot, left, out = sum(m["part"] for m in members), max(0, pot), []
    for i, m in enumerate(members):
        v = 0 if tot <= 0 else left if i == len(members) - 1 else int(max(0, pot) * m["part"] / tot)
        left -= v
        out.append({"id": m["id"], "name": m["name"], "part": m["part"], "pct": round(100 * m["part"] / tot, 1) if tot > 0 else 0, "amount": v})
    return out


def _open() -> Dict[str, Any]:
    _init()
    return db.one("SELECT * FROM share_rounds WHERE end_at=0 ORDER BY no DESC LIMIT 1")


def _late(cur: Dict[str, Any]) -> int:
    """Phần lệch của các kỳ đã chốt tính tới lúc này, trừ phần đã đưa vào các kỳ sau."""
    rows = [(r, json.loads(r["snap"])) for r in db.q("SELECT * FROM share_rounds WHERE end_at>0")]
    if not rows:
        return 0
    return income(min(r["start_at"] for r, _ in rows), cur["start_at"])["net"] - sum(s["net"] + s["late"] for _, s in rows)


def _live(r: Dict[str, Any], end: int = ALL) -> Dict[str, Any]:
    s = income(r["start_at"], end)
    costs = db.q("SELECT id, kind, name, amount, at, auto FROM share_costs WHERE round_id=? ORDER BY at DESC, id DESC", (r["id"],))
    ms = db.q("SELECT id, name, part FROM share_members WHERE active=1 ORDER BY id")
    s.update(late=_late(r), costs=costs, spend=sum(c["amount"] for c in costs))
    s["pot"] = s["net"] + s["late"] - s["spend"]
    s["members"] = split(s["pot"], ms)
    return s


def view(no: int = 0) -> Dict[str, Any]:
    cur = _open()
    r = db.one("SELECT * FROM share_rounds WHERE no=?", (no,)) if no else cur
    if not r:
        raise BizError(404, "Không tìm thấy kỳ này")
    hist = []
    for x in db.q("SELECT * FROM share_rounds ORDER BY no DESC"):
        s = json.loads(x["snap"]) if x["end_at"] else _live(x)
        hist.append({"no": x["no"], "start": x["start_at"], "end": x["end_at"], "rev": s["rev"], "net": s["net"] + s["late"], "spend": s["spend"], "pot": s["pot"], "n": len(s["members"]), "by": x["closed_by"]})
    d = json.loads(r["snap"]) if r["end_at"] else _live(r)
    return {"round": {"no": r["no"], "start": r["start_at"], "end": r["end_at"], "by": r["closed_by"], "note": r["note"], "last": bool(r["end_at"]) and r["no"] == cur["no"] - 1, "first": not r["end_at"] and r["no"] == 1, **d}, "rounds": hist}


def cost_add(kind: str, name: str, amount: int, at: int) -> None:
    if kind not in KINDS:
        raise BizError(400, "Chọn loại chi phí")
    if not 0 < amount <= 10**11:
        raise BizError(400, "Nhập số tiền lớn hơn 0")
    db.ex("INSERT INTO share_costs(round_id, kind, name, amount, at) VALUES(?,?,?,?,?)", (_open()["id"], kind, name.strip()[:80], amount, at or db.now()))


def cost_del(cid: int) -> str:
    r = _open()
    x = db.one("SELECT * FROM share_costs WHERE id=? AND round_id=? AND auto=0", (cid, r["id"]))
    if not x:
        raise BizError(400, "Kỳ đã tất toán thì không sửa được chi phí")
    db.ex("DELETE FROM share_costs WHERE id=?", (cid,))
    return f"{x['name'] or x['kind']}, {x['amount']:,}đ".replace(",", ".").replace(". ", ", ", 1)


def cost_copy() -> int:
    """Chép các chi phí của kỳ liền trước, vì máy chủ hay điện thường lặp lại."""
    r = _open()
    p = db.one("SELECT id FROM share_rounds WHERE no=?", (r["no"] - 1,))
    rows = db.q("SELECT kind, name, amount FROM share_costs WHERE round_id=? AND auto=0 AND kind IN ('server','power','tool','salary') ORDER BY id", (p["id"],)) if p else []
    for c in rows:
        db.ex("INSERT INTO share_costs(round_id, kind, name, amount, at) VALUES(?,?,?,?,?)", (r["id"], c["kind"], c["name"], c["amount"], db.now()))
    return len(rows)


def member_save(mid: int, name: str, part: float) -> None:
    _init()
    name = name.strip()[:40]
    if not name:
        raise BizError(400, "Nhập tên thành viên")
    if not 0 < part <= 1000:
        raise BizError(400, "Số phần phải lớn hơn 0")
    if db.one("SELECT 1 FROM share_members WHERE active=1 AND id<>? AND lower(name)=lower(?)", (mid, name)):
        raise BizError(400, "Tên này đã có trong nhóm")
    if mid:
        db.ex("UPDATE share_members SET name=?, part=? WHERE id=?", (name, part, mid))
    else:
        db.ex("INSERT INTO share_members(name, part, created_at) VALUES(?,?,?)", (name, part, db.now()))


def member_off(mid: int) -> None:
    db.ex("UPDATE share_members SET active=0 WHERE id=?", (mid,))


def start_at(t: int) -> None:
    r = _open()
    if r["no"] != 1:
        raise BizError(400, "Kỳ này nối liền kỳ trước nên không đổi ngày bắt đầu")
    if not 0 < t <= db.now():
        raise BizError(400, "Ngày bắt đầu phải trước hôm nay")
    db.ex("UPDATE share_rounds SET start_at=? WHERE id=?", (t, r["id"]))


def close(actor: str, pot: Optional[int], note: str = "") -> Dict[str, Any]:
    r = _open()
    now = db.now()
    now += 1  # gồm cả đơn vừa tạo trong giây này
    s = _live(r, now)
    if not s["members"]:
        raise BizError(400, "Thêm ít nhất một thành viên trước khi tất toán")
    if pot is not None and pot != s["pot"]:
        raise BizError(409, "Số liệu vừa thay đổi, xem lại rồi tất toán", "changed")
    with db.tx() as c:
        if c.execute("UPDATE share_rounds SET end_at=?, snap=?, closed_by=?, note=? WHERE id=? AND end_at=0", (now, json.dumps(s, ensure_ascii=False), actor, note.strip()[:200], r["id"])).rowcount != 1:
            raise BizError(400, "Kỳ này vừa được tất toán")
        nid = c.execute("INSERT INTO share_rounds(no, start_at) VALUES(?,?)", (r["no"] + 1, now)).lastrowid
        if s["pot"] < 0:  # kỳ lỗ thì phần lỗ thành chi phí của kỳ sau, không ai phải bù ngay
            c.execute("INSERT INTO share_costs(round_id, kind, name, amount, at, auto) VALUES(?,'other',?,?,?,1)", (nid, f"Lỗ chuyển từ kỳ {r['no']}", -s["pot"], now))
    db.audit(actor, "share.close", f"Kỳ {r['no']}", str(s["pot"]))
    return view(r["no"])


def reopen(actor: str, no: int) -> Dict[str, Any]:
    """Bấm nhầm thì mở lại kỳ vừa chốt: kỳ mới gộp trở lại, chi phí đã kê ở kỳ mới vẫn giữ."""
    cur = _open()
    r = db.one("SELECT * FROM share_rounds WHERE no=? AND end_at>0", (no,))
    if not r or cur["no"] != no + 1:
        raise BizError(400, "Chỉ mở lại được kỳ vừa tất toán")
    with db.tx() as c:
        c.execute("DELETE FROM share_costs WHERE round_id=? AND auto=1", (cur["id"],))
        c.execute("UPDATE share_costs SET round_id=? WHERE round_id=?", (r["id"], cur["id"]))
        c.execute("DELETE FROM share_rounds WHERE id=?", (cur["id"],))
        c.execute("UPDATE share_rounds SET end_at=0, snap='', closed_by='' WHERE id=?", (r["id"],))
    db.audit(actor, "share.reopen", f"Kỳ {no}", "")
    return view()
