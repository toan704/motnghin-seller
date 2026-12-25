"""Lịch rảnh bận và sổ góp chi mẫu (D-231). Chỉ tạo khi nhóm còn trống, nhớ lại đúng những dòng đã tạo để xóa sạch."""

import json
from datetime import date, timedelta

from app.core import database as db
from app.services import book, share, team

KEY = "trial_team"


def create() -> bool:
    team._init()
    book._init()
    if db.one("SELECT 1 FROM share_members") or db.one("SELECT 1 FROM team_events"):
        return False
    now, t = db.now(), date.fromtimestamp(db.now())
    us = db.q("SELECT id FROM users WHERE blocked=0 ORDER BY role='admin' DESC, id LIMIT 4")
    if len(us) < 4:
        return False
    m = [share.member_add(u["id"]) for u in us]
    day = lambda n: (t + timedelta(days=n)).isoformat()  # noqa: E731
    ev = [
        ("meet", [], -14, "20:00", "Chốt giá bán tháng này"), ("busy", [1], -9, "", ""), ("busy", [3], -5, "", "Về quê"), ("free", [0, 2], -5, "", ""), ("free", [0, 1, 2, 3], -2, "", ""),
        ("busy", [2], 0, "", "Đi khám"), ("free", [0, 3], 0, "", "Sau 19:00"), ("busy", [2], 1, "", ""), ("free", [0, 1], 1, "", ""), ("free", [0, 1, 2, 3], 2, "", ""), ("meet", [], 2, "20:00", "Soát đơn cuối tuần"),
        ("free", [3], 3, "", "Cả ngày"), ("busy", [0], 4, "", ""), ("free", [1, 2], 5, "", "Buổi tối"),
    ]
    e = [db.ex("INSERT INTO team_events(kind, who, d1, d2, at, note, created_at) VALUES(?,?,?,?,?,?,?)", (k, json.dumps([m[i] for i in w]), day(a), day(a), h, n, now)) for k, w, a, h, n in ev]
    r = share._open()["id"]
    mv = [
        ("in", 0, 2000000, "Góp đầu tháng", 20), ("in", 1, 1000000, "Góp đầu tháng", 20), ("in", 2, 1000000, "Góp đầu tháng", 19), ("in", 3, 1000000, "Góp đầu tháng", 19),
        ("out", None, 450000, "Thuê máy chủ", 15), ("out", None, 300000, "Mua thử ChatGPT ở Kho Sao Mai", 12), ("out", None, 250000, "Mua thử Netflix, bị lừa", 9), ("out", 1, 820000, "Điện và mạng", 5), ("out", None, 2300000, "Quảng cáo Facebook", 3),
    ]
    f = [db.ex("INSERT INTO team_book(round_id, kind, member_id, amount, note, at) VALUES(?,?,?,?,?,?)", (r, k, 0 if w is None else m[w], a, n, now - d * 86400)) for k, w, a, n, d in mv]
    db.ex("INSERT INTO settings(k, v) VALUES(?, ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (KEY, json.dumps({"m": m, "e": e, "b": f})))
    return True


def remove() -> None:
    r = db.one("SELECT v FROM settings WHERE k=?", (KEY,))
    if not r:
        return
    d = json.loads(r["v"])
    have = {r["name"] for r in db.q("SELECT name FROM sqlite_master WHERE type='table'")}
    for i in d.get("b", []):
        book._init()
        book.pics_drop("book_id", int(i))
    for t, k in (("team_events", "e"), ("team_book", "b"), ("team_msgs", "x"), ("share_costs", "c"), ("fund_moves", "f")):
        if t not in have:
            continue
        db.ex(f"DELETE FROM {t} WHERE id IN ({','.join(str(int(i)) for i in d.get(k, [])) or 0})")
    for i in d["m"]:  # người đã có trong kỳ tất toán thì chỉ cho rời nhóm, giữ tên trong kỳ cũ
        db.ex("UPDATE share_members SET active=0 WHERE id=?", (int(i),))
        if not db.one("SELECT 1 FROM share_rounds WHERE end_at>0"):
            db.ex("DELETE FROM share_members WHERE id=?", (int(i),))
    db.ex("DELETE FROM settings WHERE k=?", (KEY,))
