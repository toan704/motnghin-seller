"""Tiền chung của nhóm (D-231): góp vào, chi ra, cuối kỳ máy tự chia lại.
Mỗi người nhận = tiền mình đã góp + phần của mình trong (lãi bán hàng - khoản chi). Tổng luôn khớp từng đồng.
Tự trả một khoản chi bằng tiền túi thì khoản đó tính luôn là đã góp."""

import json
import secrets
from contextlib import suppress
from typing import Any, Dict, List, Optional

from app.core import config
from app.core import database as db
from app.core.errors import BizError
from app.core.text import fmt
from app.services import share
from app.services.notify import notify
from app.services.warranty import SUP_MIME, _sniff

MAX = 10**11
PICS, PIC_MAX = 6, 5 * 1024 * 1024  # số ảnh mỗi khoản, dung lượng mỗi ảnh
DIR = config.DATA_DIR / "book"  # để ngoài /uploads vì ảnh chuyển khoản chỉ quản trị được xem


def _init() -> None:
    share._init()
    db.ex("CREATE TABLE IF NOT EXISTS team_pics (id INTEGER PRIMARY KEY AUTOINCREMENT, book_id INTEGER NOT NULL, stored TEXT NOT NULL, mime TEXT NOT NULL, size INTEGER NOT NULL, at INTEGER NOT NULL)")
    if db.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='team_book'"):
        return
    db.ex("CREATE TABLE IF NOT EXISTS team_book (id INTEGER PRIMARY KEY AUTOINCREMENT, round_id INTEGER NOT NULL, kind TEXT NOT NULL, member_id INTEGER NOT NULL DEFAULT 0, amount INTEGER NOT NULL, note TEXT NOT NULL DEFAULT '', at INTEGER NOT NULL)")
    _import()


def _import() -> None:
    """Một lần duy nhất: đưa chi phí của kỳ đang chạy và quỹ thử nguồn kiểu cũ vào sổ mới. Bảng cũ giữ nguyên."""
    r = share._open()
    rows: List[tuple] = []
    fund = db.q("SELECT * FROM fund_moves ORDER BY at, id") if db.one("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fund_moves'") else []
    here = {c["id"]: c for c in db.q("SELECT * FROM share_costs WHERE round_id=?", (r["id"],))}
    cover = {m["cost_id"] for m in fund if m["kind"] == "cover"}
    for c in here.values():
        if c["id"] not in cover:  # khoản bù lỗ thử nguồn đã nằm trong từng lần mua thử bên dưới
            rows.append(("out", 0, c["amount"], c["name"], c["at"]))
    for m in fund:
        if m["kind"] == "in":
            rows.append(("in", m["member_id"], m["amount"], m["note"], m["at"]))
        elif m["kind"] == "out":
            rows.append(("in", m["member_id"], -m["amount"], m["note"] or "Rút lại", m["at"]))
        elif m["kind"] == "test":
            what = "Mua thử " + " ".join(x for x in (m["item"], "ở " + m["src"] if m["src"] else "") if x)
            if m["amount"] > m["back"]:
                rows.append(("out", 0, m["amount"] - m["back"], what, m["at"]))
            if m["member_id"]:
                rows.append(("in", m["member_id"], m["amount"], "Ứng " + what[0].lower() + what[1:], m["at"]))
        elif m["cost_id"] not in here:  # đã bù từ lợi nhuận của kỳ cũ thì coi như tiền góp thêm
            rows += [("in", int(i), int(v), m["note"], m["at"]) for i, v in json.loads(m["split"] or "{}").items() if int(v)]
    for k, w, a, n, t in rows:
        db.ex("INSERT INTO team_book(round_id, kind, member_id, amount, note, at) VALUES(?,?,?,?,?,?)", (r["id"], k, w, a, n[:120], t))


def _cut(total: int, ms: List[Dict[str, Any]]) -> List[int]:
    """Chia một số tiền, âm cũng được, đều theo phần; tổng khớp từng đồng."""
    tot, left, out = sum(m["part"] for m in ms), total, []
    for i, m in enumerate(ms):
        v = left if i == len(ms) - 1 else int(total * m["part"] / tot)
        left -= v
        out.append(v)
    return out


def _live(r: Dict[str, Any], end: int = share.ALL) -> Dict[str, Any]:
    s = share.income(r["start_at"], end)
    s["late"] = share._late(r)
    rows = db.q("SELECT id, kind, member_id who, amount, note, at FROM team_book WHERE round_id=? ORDER BY at DESC, id DESC", (r["id"],))
    put: Dict[int, int] = {}
    for x in rows:
        if x["who"]:
            put[x["who"]] = put.get(x["who"], 0) + x["amount"]
    ms = [m for m in db.q("SELECT id, name, part, active FROM share_members ORDER BY id") if m["active"] or put.get(m["id"])]
    s["spend"] = sum(x["amount"] for x in rows if x["kind"] == "out")
    s["put"] = sum(put.values())
    s["profit"] = s["net"] + s["late"]
    s["pot"] = s["profit"] - s["spend"]
    live = [m for m in ms if m["active"]]
    cut = dict(zip((m["id"] for m in live), _cut(s["pot"], live))) if live else {}
    s["rows"] = rows
    s["members"] = [{"id": m["id"], "name": m["name"], "part": m["part"], "put": put.get(m["id"], 0), "share": cut.get(m["id"], 0), "amount": put.get(m["id"], 0) + cut.get(m["id"], 0)} for m in ms]
    s["total"] = s["put"] + s["pot"]
    return s


def _snap(x: Dict[str, Any]) -> Dict[str, Any]:
    """Kỳ chốt từ bản cũ không có phần góp: hiện như góp 0."""
    s = json.loads(x["snap"])
    s.setdefault("put", 0)
    s.setdefault("profit", s["net"] + s["late"])
    s.setdefault("total", max(0, s["pot"]))
    s.setdefault("rows", [{"id": 0, "kind": "out", "who": 0, "amount": c["amount"], "note": c["name"], "at": c["at"]} for c in s.get("costs", [])])
    for m in s["members"]:
        m.setdefault("put", 0)
    return s


def view(no: int = 0) -> Dict[str, Any]:
    _init()
    cur = share._open()
    r = db.one("SELECT * FROM share_rounds WHERE no=?", (no,)) if no else cur
    if not r:
        raise BizError(404, "Không tìm thấy đợt này")
    rounds = []
    for x in db.q("SELECT * FROM share_rounds ORDER BY no DESC"):
        s = _snap(x) if x["end_at"] else _live(x)
        rounds.append({"no": x["no"], "start": x["start_at"], "end": x["end_at"], "n": len(s["members"]), **{k: s[k] for k in ("rev", "put", "profit", "spend", "pot", "total")}})
    d = _snap(r) if r["end_at"] else _live(r)
    pics: Dict[int, List[int]] = {}
    for x in db.q("SELECT id, book_id FROM team_pics ORDER BY id"):
        pics.setdefault(x["book_id"], []).append(x["id"])
    for x in d["rows"]:
        x["pics"] = pics.get(x["id"], []) if x["id"] else []
    pic = {m["id"]: m["pic"] for m in share.people()}
    for m in d["members"]:
        m["pic"] = pic.get(m["id"], "")
    return {"round": {"no": r["no"], "start": r["start_at"], "end": r["end_at"], "last": bool(r["end_at"]) and r["no"] == cur["no"] - 1, "first": not r["end_at"] and r["no"] == 1, **d}, "rounds": rounds}


def add(kind: str, who: int, amount: int, note: str) -> int:
    _init()
    if kind not in ("in", "out"):
        raise BizError(400, "Chọn Góp hoặc Chi")
    if not 0 < amount <= MAX:
        raise BizError(400, "Nhập số tiền")
    m = db.one("SELECT name FROM share_members WHERE id=? AND active=1", (who,)) if who else None
    if (who or kind == "in") and not m:
        raise BizError(400, "Chọn người góp" if kind == "in" else "Người này không còn trong nhóm")
    note = note.replace("\r", "").strip()[:1000]
    if kind == "out" and not note:
        raise BizError(400, "Ghi chi cho việc gì")
    bid = db.ex("INSERT INTO team_book(round_id, kind, member_id, amount, note, at) VALUES(?,?,?,?,?,?)", (share._open()["id"], kind, who, amount, note, db.now()))
    head = f"{m['name']} góp {fmt(amount)}" if kind == "in" else f"Chi {fmt(amount)}"
    _tell(head, (note + ". " if note else "") + (f"{m['name']} trả trước." if kind == "out" and m else ""), {"event": kind, "title": f"{m['name']} vừa góp {fmt(amount)}" if kind == "in" else f"Quỹ vừa chi {fmt(amount)}", "rows": [("Nội dung", note), ("Người trả", "" if kind == "in" else m["name"] if m else "Tiền chung")]})
    return bid


def _mine(bid: int) -> Dict[str, Any]:
    x = db.one("SELECT * FROM team_book WHERE id=?", (bid,))
    if not x:
        raise BizError(404, "Khoản này đã bị xóa")
    if x["round_id"] != share._open()["id"]:
        raise BizError(400, "Đợt này đã tất toán nên không sửa được ảnh")
    return x


def pic_add(bid: int, raw: bytes) -> int:
    """Ảnh hóa đơn, chuyển khoản làm minh chứng. Nhìn nội dung tệp chứ không tin đuôi tệp."""
    _init()
    _mine(bid)
    kind = _sniff(raw)
    if kind not in ("png", "jpg", "webp", "gif"):
        raise BizError(400, "Chỉ nhận ảnh")
    if len(raw) > PIC_MAX:
        raise BizError(413, "Ảnh quá lớn, tối đa 5 MB")
    if db.one("SELECT COUNT(*) n FROM team_pics WHERE book_id=?", (bid,))["n"] >= PICS:
        raise BizError(400, f"Mỗi khoản tối đa {PICS} ảnh")
    DIR.mkdir(parents=True, exist_ok=True)
    name = secrets.token_hex(16) + ".bin"
    (DIR / name).write_bytes(raw)
    return db.ex("INSERT INTO team_pics(book_id, stored, mime, size, at) VALUES(?,?,?,?,?)", (bid, name, SUP_MIME[kind], len(raw), db.now()))


def pic_get(pid: int) -> Dict[str, Any]:
    _init()
    x = db.one("SELECT * FROM team_pics WHERE id=?", (pid,))
    if not x or not (DIR / x["stored"]).exists():
        raise BizError(404, "Không tìm thấy ảnh")
    return {"raw": (DIR / x["stored"]).read_bytes(), "mime": x["mime"]}


def pics_drop(where: str, i: int) -> None:
    for x in db.q(f"SELECT id, stored FROM team_pics WHERE {where}=?", (i,)):  # noqa: S608 - where chỉ là id hoặc book_id
        with suppress(OSError):
            (DIR / x["stored"]).unlink()
        db.ex("DELETE FROM team_pics WHERE id=?", (x["id"],))


def pic_del(pid: int) -> None:
    _init()
    x = db.one("SELECT book_id FROM team_pics WHERE id=?", (pid,))
    if x:
        _mine(x["book_id"])
        pics_drop("id", pid)


def drop(i: int) -> Optional[Dict[str, Any]]:
    _init()
    x = db.one("SELECT * FROM team_book WHERE id=?", (i,))
    if x and x["round_id"] != share._open()["id"]:
        raise BizError(400, "Đợt này đã tất toán nên không xóa được")
    db.ex("DELETE FROM team_book WHERE id=?", (i,))
    pics_drop("book_id", i)
    return x


def close(actor: str, total: Optional[int]) -> Dict[str, Any]:
    _init()
    r, now = share._open(), db.now() + 1  # gồm cả đơn vừa tạo trong giây này
    s = _live(r, now)
    if not s["members"]:
        raise BizError(400, "Thêm người trong nhóm trước")
    if total is not None and total != s["total"]:
        raise BizError(409, "Số liệu vừa thay đổi, xem lại rồi tất toán", "changed")
    with db.tx() as c:
        if c.execute("UPDATE share_rounds SET end_at=?, snap=?, closed_by=? WHERE id=? AND end_at=0", (now, json.dumps(s, ensure_ascii=False), actor, r["id"])).rowcount != 1:
            raise BizError(400, "Vừa có người tất toán rồi")
        c.execute("INSERT INTO share_rounds(no, start_at) VALUES(?,?)", (r["no"] + 1, now))
    db.audit(actor, "share.close", f"Đợt {r['no']}", str(s["total"]))
    _tell(f"Đã tất toán đợt {r['no']}", ", ".join(f"{m['name']} {fmt(m['amount'])}" for m in s["members"]), {"event": "close", "title": f"Đợt {r['no']} đã chốt, đây là phần mỗi người", "rows": [(m["name"], fmt(m["amount"])) for m in s["members"]]})
    return view(r["no"])


def reopen(actor: str, no: int) -> Dict[str, Any]:
    """Bấm nhầm thì mở lại lần vừa chia, các khoản ghi sau đó gộp về."""
    _init()
    cur, r = share._open(), db.one("SELECT * FROM share_rounds WHERE no=? AND end_at>0", (no,))
    if not r or cur["no"] != no + 1:
        raise BizError(400, "Chỉ mở lại được đợt vừa tất toán")
    fresh = not db.one("SELECT 1 FROM team_book WHERE round_id=?", (r["id"],))
    with db.tx() as c:
        if fresh:  # kỳ chốt từ bản cũ: đưa chi phí của kỳ đó vào sổ mới
            c.execute("INSERT INTO team_book(round_id, kind, amount, note, at) SELECT ?, 'out', amount, name, at FROM share_costs WHERE round_id=?", (r["id"], r["id"]))
        c.execute("UPDATE team_book SET round_id=? WHERE round_id=?", (r["id"], cur["id"]))
        c.execute("DELETE FROM share_rounds WHERE id=?", (cur["id"],))
        c.execute("UPDATE share_rounds SET end_at=0, snap='', closed_by='' WHERE id=?", (r["id"],))
    db.audit(actor, "share.reopen", f"Đợt {no}", "")
    return view()


def _tell(title: str, text: str, card: Dict[str, Any]) -> None:
    notify("team_fund", f"<b>{title}</b>\n{text}", people=share.people(True), card=card)
