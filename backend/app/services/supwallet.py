"""Sổ ví từng nguồn (D-174): nạp bao nhiêu, mua hết bao nhiêu, còn bao nhiêu, từng lần lúc nào.
Nguồn chỉ cho biết số dư hiện tại, nên sổ tự suy ra: mỗi lần mua ghi một dòng trừ; khi đồng bộ thấy số dư nhiều hơn sổ thì đó là lần nạp,
ít hơn là tiền trừ ngoài hệ thống. Luôn đúng: đã nạp + nguồn trả lại - đã dùng - trừ khác = còn lại."""

import contextlib
from typing import Any, Dict, List, Optional

from app.core import database as db
from app.core.errors import BizError
from app.core.text import fmt

LIVE = "('pending','unknown')"
_T = {"open": "+", "topup": "+", "back": "+", "buy": "-", "out": "-"}


def _last(sid: int) -> Optional[Dict[str, Any]]:
    return db.one("SELECT * FROM sup_ledger WHERE supplier_id=? ORDER BY at DESC, id DESC LIMIT 1", (sid,))


def _add(sid: int, kind: str, amount: int, bal: int, at: int = 0, note: str = "", order_id: int = 0, part_id: int = 0, auto: int = 1) -> int:
    return db.ex(
        "INSERT INTO sup_ledger(supplier_id, kind, amount, balance_after, at, note, order_id, part_id, auto) VALUES(?,?,?,?,?,?,?,?,?)",
        (sid, kind, int(amount), int(bal), at or db.now(), note[:120], order_id, part_id, auto),
    )


def ensure(sid: int, bal: Optional[int] = None, skip: int = 0) -> None:
    """Lần đầu theo dõi một nguồn: dựng lại sổ từ các đơn đã mua. Số tiền có trước đó = còn lại + đã dùng."""
    if _last(sid):
        return
    s = db.one("SELECT kind, balance, created_at FROM suppliers WHERE id=?", (sid,))
    if not s or s["kind"] == "local":
        return
    left = int(s["balance"] or 0) if bal is None else int(bal)
    parts = db.q("SELECT id, order_id, qty*unit_cost c, created_at FROM order_parts WHERE supplier_id=? AND status IN ('ok','waiting') AND id<>? ORDER BY created_at, id", (sid, skip))
    used = sum(p["c"] for p in parts)
    if not used and not left:
        return
    run = left + used
    rows = [(sid, "open", run, run, min(parts[0]["created_at"] - 1, s["created_at"]) if parts else db.now(), "", 0, 0, 1)]
    for p in parts:
        run -= p["c"]
        rows.append((sid, "buy", -p["c"], run, p["created_at"], "", p["order_id"], p["id"], 1))
    with db.tx() as c:
        if not c.execute("SELECT 1 FROM sup_ledger WHERE supplier_id=?", (sid,)).fetchone():
            c.executemany("INSERT INTO sup_ledger(supplier_id, kind, amount, balance_after, at, note, order_id, part_id, auto) VALUES(?,?,?,?,?,?,?,?,?)", rows)


def backfill() -> None:
    for s in db.q("SELECT id FROM suppliers WHERE kind<>'local' AND id NOT IN (SELECT DISTINCT supplier_id FROM sup_ledger)"):
        ensure(s["id"])


def bought(sid: int, pid: int, oid: int, total: int) -> None:
    """Sổ lỗi không bao giờ được làm hỏng việc giao hàng."""
    with contextlib.suppress(Exception):
        _bought(sid, pid, oid, total)


def _bought(sid: int, pid: int, oid: int, total: int) -> None:
    """Ghi một lần mua. Không đối chiếu số dư ở đây vì đơn khác có thể đang chạy song song; việc đó để lượt đồng bộ."""
    if db.one("SELECT 1 FROM sup_ledger WHERE part_id=? AND kind='buy'", (pid,)):
        return
    s = db.one("SELECT kind FROM suppliers WHERE id=?", (sid,))
    if not s or s["kind"] == "local" or total <= 0:
        return
    ensure(sid, skip=pid)
    last = _last(sid)
    _add(sid, "buy", -total, (last["balance_after"] if last else 0) - total, order_id=oid, part_id=pid)


def seen(sid: int, bal: int, before: int, t0: int) -> None:
    """Đồng bộ vừa đọc được số dư thật. before là số dư lần trước, t0 là lúc bắt đầu đọc."""
    ensure(sid, bal)
    last = _last(sid)
    if not last:
        return
    diff = int(bal) - int(last["balance_after"])
    if not diff:
        return
    if bal == 0 and before != 0:  # nguồn trả thiếu dữ liệu một lượt thì chưa vội ghi hết tiền
        return
    if db.one(f"SELECT 1 FROM order_parts WHERE supplier_id=? AND status IN {LIVE}", (sid,)) or db.one("SELECT 1 FROM sup_ledger WHERE supplier_id=? AND kind='buy' AND at>=? AND id=?", (sid, t0, last["id"])):
        return  # đang mua dở, số dư đọc được có thể là trước hoặc sau khi trừ
    if abs(diff) < 100:
        _add(sid, "back" if diff > 0 else "out", diff, bal, note="Làm tròn")
        return
    if diff < 0:
        _add(sid, "out", diff, bal, note="Trừ ở nguồn, không qua đơn của web")
        return
    dead = db.one(
        "SELECT l.order_id, l.part_id FROM sup_ledger l JOIN order_parts p ON p.id=l.part_id WHERE l.supplier_id=? AND l.kind='buy' AND l.amount=? AND p.status='failed' "
        "AND NOT EXISTS (SELECT 1 FROM sup_ledger b WHERE b.kind='back' AND b.part_id=l.part_id) ORDER BY l.id DESC LIMIT 1",
        (sid, -diff),
    )
    if dead:
        _add(sid, "back", diff, bal, order_id=dead["order_id"], part_id=dead["part_id"])
    else:
        _add(sid, "topup", diff, bal)


def _rerun(c, sid: int) -> int:
    """Tính lại số dư sau từng dòng, trả về mức thấp nhất."""
    run, low, ups = 0, 0, []
    for r in c.execute("SELECT id, amount, balance_after FROM sup_ledger WHERE supplier_id=? ORDER BY at, id", (sid,)).fetchall():
        run += r["amount"]
        low = min(low, run)
        if run != r["balance_after"]:
            ups.append((run, r["id"]))
    c.executemany("UPDATE sup_ledger SET balance_after=? WHERE id=?", ups)
    return low


def note_topup(sid: int, amount: int, at: int, note: str = "") -> None:
    """Chủ shop ghi lại một lần nạp cũ: tách ra từ khoản chưa rõ ngày, tổng không đổi."""
    ensure(sid)
    op = db.one("SELECT * FROM sup_ledger WHERE supplier_id=? AND kind='open'", (sid,))
    left = op["amount"] if op else 0
    if amount <= 0:
        raise BizError(400, "Nhập số tiền đã nạp")
    if amount > left:
        raise BizError(400, f"Chỉ còn {fmt(left)} chưa rõ ngày nạp. Lần nạp mới được ghi tự động khi số dư ở nguồn tăng.")
    if at <= 0 or at > db.now():
        raise BizError(400, "Chọn ngày đã nạp")
    with db.tx() as c:
        c.execute("INSERT INTO sup_ledger(supplier_id, kind, amount, balance_after, at, note, order_id, part_id, auto) VALUES(?,'topup',?,0,?,?,0,0,0)", (sid, amount, at, note[:120]))
        c.execute("UPDATE sup_ledger SET amount=amount-?, at=MIN(at, ?) WHERE id=?", (amount, at, op["id"]))
        c.execute("DELETE FROM sup_ledger WHERE id=? AND amount=0", (op["id"],))
        if _rerun(c, sid) < 0:
            raise BizError(400, "Ngày này muộn hơn các đơn đã mua bằng số tiền đó, chọn ngày sớm hơn")


def undo_topup(sid: int, lid: int) -> None:
    r = db.one("SELECT * FROM sup_ledger WHERE id=? AND supplier_id=? AND kind='topup' AND auto=0", (lid, sid))
    if not r:
        raise BizError(404, "Chỉ xóa được lần nạp ghi tay")
    with db.tx() as c:
        op = c.execute("SELECT id FROM sup_ledger WHERE supplier_id=? AND kind='open'", (sid,)).fetchone()
        first = c.execute("SELECT MIN(at) m FROM sup_ledger WHERE supplier_id=?", (sid,)).fetchone()["m"]
        c.execute("DELETE FROM sup_ledger WHERE id=?", (lid,))
        if op:
            c.execute("UPDATE sup_ledger SET amount=amount+? WHERE id=?", (r["amount"], op["id"]))
        else:
            c.execute("INSERT INTO sup_ledger(supplier_id, kind, amount, balance_after, at, note, order_id, part_id, auto) VALUES(?,'open',?,0,?,'',0,0,1)", (sid, r["amount"], first - 1))
        _rerun(c, sid)


def totals() -> Dict[int, Dict[str, int]]:
    """Mỗi nguồn: tổng nạp, đã dùng, nguồn trả lại, trừ khác, lần nạp gần nhất. Tính từ trước đến nay."""
    out = {}
    for r in db.q(
        "SELECT supplier_id sid, SUM(CASE WHEN kind IN ('open','topup') THEN amount ELSE 0 END) nap, -SUM(CASE WHEN kind='buy' THEN amount ELSE 0 END) dung, "
        "SUM(CASE WHEN kind='back' THEN amount ELSE 0 END) back, -SUM(CASE WHEN kind='out' THEN amount ELSE 0 END) khac, SUM(kind='topup') n, "
        "SUM(CASE WHEN kind='open' THEN amount ELSE 0 END) open, MAX(CASE WHEN kind='topup' THEN at END) top_at FROM sup_ledger GROUP BY supplier_id"
    ):
        out[r["sid"]] = {k: int(r[k] or 0) for k in ("nap", "dung", "back", "khac", "n", "open", "top_at")}
    for r in db.q("SELECT l.supplier_id sid, l.amount FROM sup_ledger l WHERE l.kind='topup' AND l.id=(SELECT x.id FROM sup_ledger x WHERE x.supplier_id=l.supplier_id AND x.kind='topup' ORDER BY x.at DESC, x.id DESC LIMIT 1)"):
        out[r["sid"]]["top_amt"] = int(r["amount"])
    return out


def rows(sid: int, kind: str = "", page: int = 1, size: int = 40, a: int = 0, b: int = 0) -> Dict[str, Any]:
    w, args = "l.supplier_id=?", [sid]
    if kind == "in":
        w += " AND l.kind IN ('open','topup')"
    elif kind in _T:
        w += " AND l.kind=?"
        args.append(kind)
    elif kind == "other":
        w += " AND l.kind IN ('back','out')"
    if b:
        w += " AND l.at BETWEEN ? AND ?"
        args += [a, b]
    n = db.one(f"SELECT COUNT(*) n FROM sup_ledger l WHERE {w}", tuple(args))["n"]
    l = db.q(
        "SELECT l.id, l.kind, l.amount, l.balance_after bal, l.at, l.note, l.auto, o.code, o.product_name name, o.product_id pid, u.username user, u.picture upic, p.qty "
        f"FROM sup_ledger l LEFT JOIN orders o ON o.id=l.order_id LEFT JOIN users u ON u.id=o.user_id LEFT JOIN order_parts p ON p.id=l.part_id WHERE {w} ORDER BY l.at DESC, l.id DESC LIMIT ? OFFSET ?",
        (*args, size, (max(1, page) - 1) * size),
    )
    return {"total": n, "rows": l, "more": n > max(1, page) * size}


def series(sid: int, marks: List[int]) -> List[int]:
    """Số dư tại từng mốc thời gian (tăng dần)."""
    led = db.q("SELECT at, balance_after b FROM sup_ledger WHERE supplier_id=? ORDER BY at, id", (sid,))
    out, i, cur = [], 0, 0
    for t in marks:
        while i < len(led) and led[i]["at"] <= t:
            cur = led[i]["b"]
            i += 1
        out.append(int(cur))
    return out
