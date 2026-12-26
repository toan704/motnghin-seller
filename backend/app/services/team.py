"""HĐQT (D-231, D-252): giao việc cho tài khoản trong nhóm; lịch ai rảnh, ai bận, họp lúc nào."""

import json
import re
import time
from datetime import date, timedelta
from typing import Any, Dict, List

from app.core import database as db
from app.core.errors import BizError
from app.services import mailtpl, share
from app.services.notify import notify

KINDS = ("meet", "free", "busy")
OLD = {"off": "busy", "sick": "busy", "task": "busy"}  # lịch kiểu cũ vẫn giữ trong dữ liệu, chỉ gom về Bận khi hiện


def _init() -> None:
    share._init()
    db.ex("CREATE TABLE IF NOT EXISTS team_events (id INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT NOT NULL, who TEXT NOT NULL DEFAULT '[]', d1 TEXT NOT NULL, d2 TEXT NOT NULL, at TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '', done INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL)")
    db.ex("CREATE TABLE IF NOT EXISTS team_sent (k TEXT PRIMARY KEY, at INTEGER NOT NULL)")


def _day(v: Any) -> date:
    try:
        return date.fromisoformat(str(v or ""))
    except ValueError:
        raise BizError(400, "Chọn ngày trên lịch") from None


def _ev(r: Dict[str, Any]) -> Dict[str, Any]:
    return {"id": r["id"], "kind": OLD.get(r["kind"], r["kind"]), "who": json.loads(r["who"]), "d1": r["d1"], "d2": r["d2"], "at": r["at"], "note": r["note"]}


def _all() -> List[Dict[str, Any]]:
    return share.people(True)


def _dm(d: str) -> str:
    return f"{d[8:]}/{d[5:7]}"


def _local(now: int) -> time.struct_time:
    return time.gmtime(now + share.TZ)


def _told(e: Dict[str, Any], head: str) -> None:
    """Báo cả nhóm khi có lịch họp mới, đổi hoặc hủy. Buổi đã qua thì thôi."""
    today = time.strftime("%Y-%m-%d", _local(db.now()))
    if e["kind"] == "meet" and e["d1"] >= today:
        day = "hôm nay" if e["d1"] == today else _dm(e["d1"])
        notify("team_new", f"<b>{head}</b>\n{e['note'] or 'Họp nhóm'}. {e['at'] + ' ' if e['at'] else ''}{day}", people=_all(), card={"event": "meet", "title": f"{e['at']} {day}: {(e['note'] or 'Họp nhóm').splitlines()[0]}".strip(), "lines": [{"Lịch mới": "Cả đội sắp xếp vào đúng giờ nhé.", "Đổi lịch": "Lịch vừa đổi sang giờ này.", "Hủy họp": "Buổi họp này đã hủy."}.get(head, "")]})


def tick(now: int = 0) -> int:
    """Chạy mỗi nửa phút: nhắc trước giờ họp, mỗi buổi nhắc một lần."""
    _init()
    now, n = now or db.now(), 0
    lt, before = _local(now), int(db.get_section("ops").get("team_before") or 30)
    today, mins = time.strftime("%Y-%m-%d", lt), lt.tm_hour * 60 + lt.tm_min
    for e in db.q("SELECT * FROM team_events WHERE kind='meet' AND at<>'' AND d1<=? AND d2>=? ORDER BY at", (today, today)):
        left, k = int(e["at"][:2]) * 60 + int(e["at"][3:]) - mins, f"{e['id']}:s:{today}"
        if 0 < left <= before and not db.one("SELECT 1 FROM team_sent WHERE k=?", (k,)):
            db.ex("INSERT OR IGNORE INTO team_sent(k, at) VALUES(?,?)", (k, now))
            notify("team_soon", f"<b>Sắp họp</b>\n{e['note'] or 'Họp nhóm'}. {e['at']}, còn {left} phút.", people=_all(), card={"event": "meet", "title": f"{e['at']} họp: {(e['note'] or 'Họp nhóm').splitlines()[0]}", "lines": [f"Còn {left} phút nữa bắt đầu."]})
            n += 1
    db.ex("DELETE FROM team_sent WHERE at<?", (now - 40 * 86400,))
    return n


def view(d1: str, d2: str) -> Dict[str, Any]:
    _init()
    a, b = _day(d1), _day(d2)
    if not 0 <= (b - a).days <= 62:
        raise BizError(400, "Xem tối đa hai tháng một lần")
    ev = db.q("SELECT * FROM team_events WHERE d1<=? AND d2>=? ORDER BY d1, at, id", (b.isoformat(), a.isoformat()))
    return {"members": share.people(), "events": [_ev(x) for x in ev]}


def mark(who: int, day: Any, kind: str, note: str = "") -> None:
    """Đặt một người rảnh hay bận trong một ngày; kind rỗng là bỏ chọn. Lịch dài nhiều ngày thì chỉ tách đúng ngày đó ra."""
    _init()
    d = _day(day)
    s = d.isoformat()
    if kind not in ("free", "busy", ""):
        raise BizError(400, "Chọn Rảnh hoặc Bận")
    if not db.one("SELECT 1 FROM share_members WHERE id=? AND active=1", (who,)):
        raise BizError(400, "Người này không còn trong nhóm")
    ins = "INSERT INTO team_events(kind, who, d1, d2, at, note, created_at) VALUES(?,?,?,?,'',?,?)"
    with db.tx() as c:
        for e in c.execute("SELECT * FROM team_events WHERE kind<>'meet' AND d1<=? AND d2>=?", (s, s)).fetchall():
            ids = json.loads(e["who"])
            if who not in ids:
                continue
            rest = [i for i in ids if i != who]
            if rest:
                c.execute("UPDATE team_events SET who=? WHERE id=?", (json.dumps(rest), e["id"]))
            else:
                c.execute("DELETE FROM team_events WHERE id=?", (e["id"],))
            for x, y in ((e["d1"], (d - timedelta(days=1)).isoformat()), ((d + timedelta(days=1)).isoformat(), e["d2"])):
                if x <= y:
                    c.execute(ins, (e["kind"], json.dumps([who]), x, y, e["note"], e["created_at"]))
        if kind:
            c.execute(ins, (kind, json.dumps([who]), s, s, note.strip()[:60], db.now()))


def meet(d: Dict[str, Any]) -> int:
    _init()
    day, at, note = _day(d.get("day")).isoformat(), str(d.get("at") or "").strip(), str(d.get("note") or "").replace("\r", "").strip()[:1000]
    if at and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", at):
        raise BizError(400, "Nhập giờ theo dạng 20:00")
    eid = d.get("id")
    old = db.one("SELECT * FROM team_events WHERE id=? AND kind='meet'", (eid,)) if isinstance(eid, int) and eid else None
    if eid and not old:
        raise BizError(404, "Buổi họp này đã bị xóa")
    if old:
        db.ex("UPDATE team_events SET d1=?, d2=?, at=?, note=? WHERE id=?", (day, day, at, note, eid))
        if (old["d1"], old["at"]) != (day, at):
            db.ex("DELETE FROM team_sent WHERE k LIKE ?", (f"{eid}:%",))  # đổi giờ thì nhắc lại theo giờ mới
    else:
        eid = db.ex("INSERT INTO team_events(kind, who, d1, d2, at, note, created_at) VALUES('meet','[]',?,?,?,?,?)", (day, day, at, note, db.now()))
    _told(db.one("SELECT * FROM team_events WHERE id=?", (eid,)), "Đổi lịch" if old else "Lịch mới")
    return 0 if old else eid


def meet_del(eid: int) -> None:
    _init()
    e = db.one("SELECT * FROM team_events WHERE id=? AND kind='meet'", (eid,))
    if e:
        db.ex("DELETE FROM team_events WHERE id=?", (eid,))
        _told(e, "Hủy họp")


# ---------- giao việc (D-252) ----------


def _names(ids: List[int]) -> str:
    n = {m["id"]: m["name"] for m in share.people()}
    return ", ".join(n[i] for i in ids if i in n)


def tasks() -> List[Dict[str, Any]]:
    """Việc chưa xong xếp theo hạn, rồi 40 việc xong gần nhất."""
    _init()
    db.ex("CREATE TABLE IF NOT EXISTS team_tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, who TEXT NOT NULL DEFAULT '[]', due TEXT NOT NULL DEFAULT '', by TEXT NOT NULL DEFAULT '', done_by TEXT NOT NULL DEFAULT '', done_at INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL)")
    a = db.q("SELECT * FROM team_tasks WHERE done_at=0 ORDER BY due='', due, id DESC") + db.q("SELECT * FROM team_tasks WHERE done_at>0 ORDER BY done_at DESC LIMIT 40")
    return [{**r, "who": json.loads(r["who"])} for r in a]


def task_save(d: Dict[str, Any], actor: str) -> int:
    tasks()
    title = re.sub(r"\n{3,}", "\n\n", "\n".join(x.rstrip() for x in str(d.get("title") or "").replace("\r", "").split("\n"))).strip()[:4000]  # giữ xuống dòng: việc dài viết được nhiều ý
    ok = {m["id"] for m in _all()}
    who = [i for i in d.get("who") or [] if i in ok]
    due = _day(d["due"]).isoformat() if d.get("due") else ""
    if not title:
        raise BizError(400, "Nhập việc cần làm")
    if not who:
        raise BizError(400, "Chọn người phụ trách")
    tid = d.get("id") if isinstance(d.get("id"), int) else 0
    old = db.one("SELECT * FROM team_tasks WHERE id=?", (tid,)) if tid else None
    if tid and not old:
        raise BizError(404, "Việc này đã bị xóa")
    if old:
        db.ex("UPDATE team_tasks SET title=?, who=?, due=? WHERE id=?", (title, json.dumps(who), due, tid))
    else:
        tid = db.ex("INSERT INTO team_tasks(title, who, due, by, created_at) VALUES(?,?,?,?,?)", (title, json.dumps(who), due, actor, db.now()))
    new = [i for i in who if not old or i not in json.loads(old["who"])]
    if new:
        notify("team_new", f"<b>Công việc mới</b>\n{title}\n\nPhụ trách: {_names(new)}{', hạn ' + _dm(due) if due else ''}", subject="Công việc mới: " + mailtpl.short(title.splitlines()[0]), people=[m for m in _all() if m["id"] in new], card={"event": "task", "title": title.splitlines()[0], "lines": title.splitlines()[1:], "rows": [("Hạn", _dm(due) if due else ""), ("Phụ trách", _names(new)), ("Người tạo", actor)]})
    return tid


def task_done(tid: int, on: bool, actor: str) -> None:
    tasks()
    db.ex("UPDATE team_tasks SET done_at=?, done_by=? WHERE id=?", (db.now() if on else 0, actor if on else "", tid))


def task_del(tid: int) -> None:
    tasks()
    db.ex("DELETE FROM team_tasks WHERE id=?", (tid,))


def adopt_admins() -> int:
    """Nhóm còn trống thì các tài khoản quản trị vào nhóm sẵn, làm đúng một lần; ai không tham gia thì cho rời nhóm."""
    _init()
    if db.one("SELECT 1 FROM settings WHERE k='team_admins'"):
        return 0
    n = 0
    if not db.one("SELECT 1 FROM share_members"):
        for u in db.q("SELECT id FROM users WHERE role='admin' AND blocked=0 ORDER BY id"):
            share.member_add(u["id"])
            n += 1
    db.ex("INSERT OR IGNORE INTO settings(k, v) VALUES('team_admins', '1')")
    return n
