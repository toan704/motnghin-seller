import re
import time as tm

import pytest

from app.core import database as db
from app.core.errors import BizError
from app.services import catalog, share, team


@pytest.fixture
def two(monkeypatch):
    got = []
    monkeypatch.setattr(team, "notify", lambda ev, text, people=(), **k: got.append((ev, text, [m["name"] for m in people])))
    team._init()
    for t in ("share_members", "team_events", "team_sent"):
        db.ex(f"DELETE FROM {t}")
    for n in ("An", "Bình"):
        db.ex("INSERT INTO share_members(name, created_at) VALUES(?,1)", (n,))
    return [m["id"] for m in db.q("SELECT id FROM share_members ORDER BY id")] + [got]


def _on(d, who):
    return [e["kind"] for e in team.view(d, d)["events"] if e["kind"] != "meet" and who in e["who"]]


def test_mark_free_busy(two):
    a, b, got = two
    team.mark(a, "2026-12-24", "free", "Sau 19:00")
    team.mark(a, "2026-12-24", "busy")
    assert _on("2026-12-24", a) == ["busy"] and _on("2026-12-24", b) == [], "đổi thì thay, không chồng hai dòng"
    team.mark(a, "2026-12-24", "")
    assert _on("2026-12-24", a) == [] and not got, "rảnh bận không làm phiền ai"
    # lịch nghỉ nhiều ngày của bản cũ hiện là Bận, sửa một ngày thì các ngày khác và người khác giữ nguyên
    db.ex("INSERT INTO team_events(kind, who, d1, d2, note, created_at) VALUES('off',?,'2026-12-10','2026-12-13','',1)", (f"[{a}, {b}]",))
    team.mark(a, "2026-12-11", "free")
    assert [_on(f"2026-12-{d}", a) for d in (10, 11, 12, 13)] == [["busy"], ["free"], ["busy"], ["busy"]]
    assert all(_on(f"2026-12-{d}", b) == ["busy"] for d in (10, 11, 12, 13))
    for bad in ((a, "2026-12-11", "task"), (999, "2026-12-11", "free"), (a, "mai", "free")):
        with pytest.raises(BizError):
            team.mark(*bad)


def test_meeting_reminder_once(two):
    a, b, got = two
    day = 1798131600 - 1798131600 % 86400 - 25200 + 86400 * 400  # 0 giờ một ngày bất kỳ, giờ Việt Nam
    d = tm.strftime("%Y-%m-%d", tm.gmtime(day + 25200))
    team.meet({"day": d, "at": "10:00", "note": "Chốt giá"})
    assert [(g[0], g[2]) for g in got] == [("team_new", ["An", "Bình"])]
    got.clear()
    h = lambda x: day + int(x * 3600)  # noqa: E731
    assert team.tick(h(9.2)) == 0 and team.tick(h(9.6)) == 1 and team.tick(h(9.7)) == 0 and "còn 24 phút" in got[0][1]
    e = team.view(d, d)["events"][0]["id"]
    team.meet({"id": e, "day": d, "at": "20:00", "note": "Chốt giá"})
    assert team.tick(h(19.8)) == 1, "đổi giờ thì nhắc lại theo giờ mới"
    team.meet_del(e)
    assert got[-1][1].startswith("<b>Hủy họp") and not team.view(d, d)["events"]
    with pytest.raises(BizError):
        team.meet({"day": d, "at": "25:00"})


def test_show_mode_per_product():
    r = {"stock": 50, "avail": 7, "reach": 40}
    assert catalog._shown({**r, "show_mode": "wallet"}) == 7
    assert catalog._shown({**r, "show_mode": "exact"}) == 40
    assert catalog._shown(r) == 40  # mặc định nhận đơn chờ nạp ví, giữ như trước khi có cài đặt riêng


def test_every_event_reaches_bell():
    from app.services import inbox

    assert set(db.EVENTS) == set(inbox.ADMIN_GROUP)
    assert set(db.DEFAULT_SETTINGS["telegram"]["events"]) == set(db.EVENTS) == set(db.DEFAULT_SETTINGS["mail"]["owner_events"])


def test_members_are_system_accounts():
    """Người trong nhóm là tài khoản có sẵn: tìm ra, thêm vào, tên đi theo tài khoản; người nhập tên tay từ trước gắn lại không mất tiền góp."""
    share._init()
    db.ex("DELETE FROM share_members")
    ids = [db.ex("INSERT OR REPLACE INTO users(username, pass_hash, full_name, email, role, blocked, created_at) VALUES(?,'x',?,?,?,?,1)", x) for x in (("tm_cau", "Cậu Admin", "cau@x.vn", "admin", 0), ("tm_lan", "", "lan@x.vn", "user", 0), ("tm_khoa", "Bị khóa", "", "user", 1))]
    try:
        assert ids[0] in [u["id"] for u in share.accounts("")] and ids[1] not in [u["id"] for u in share.accounts("")], "chưa gõ thì chỉ gợi ý quản trị"
        assert [u["name"] for u in share.accounts("tm_")] == ["Cậu Admin", "tm_lan"], "tài khoản bị khóa không hiện"
        a = share.member_add(ids[0])
        assert ids[0] not in [u["id"] for u in share.accounts("tm_")]
        for bad in (ids[0], ids[2], 0, 999999):
            with pytest.raises(BizError):
                share.member_add(bad)
        db.ex("UPDATE users SET full_name='Cậu Mới' WHERE id=?", (ids[0],))
        m = share.people(True)[0]
        assert (m["name"], m["email"], m["username"]) == ("Cậu Mới", "cau@x.vn", "tm_cau")
        share.member_off(a)
        assert share.member_add(ids[0]) == a, "quay lại đúng dòng cũ"
        old = db.ex("INSERT INTO share_members(name, created_at) VALUES('Huy gõ tay',1)")
        assert share.member_add(ids[1], old) == old and share.people()[-1]["name"] == "tm_lan"
        share.member_set(old, 2, "lan@x.vn", "")
        assert db.one("SELECT email, part FROM share_members WHERE id=?", (old,)) == {"email": "", "part": 2}, "trùng email tài khoản thì không chép riêng"
    finally:
        db.ex("DELETE FROM share_members")
        db.ex("DELETE FROM users WHERE username LIKE 'tm_%'")


def test_tasks():
    """Giao việc cho tài khoản trong nhóm: phải có người, đánh dấu xong được, xóa được."""
    share._init()
    db.ex("DELETE FROM share_members")
    i = db.ex("INSERT INTO share_members(name, created_at) VALUES('An',1)")
    for bad in ({"title": "", "who": [i]}, {"title": "Đăng bài", "who": []}, {"title": "Đăng bài", "who": [999]}):
        with pytest.raises(BizError):
            team.task_save(bad, "admin")
    a = team.task_save({"title": "Đăng bài CapCut", "who": [i], "due": "2026-12-30"}, "admin")
    b = team.task_save({"title": "Kiểm kho", "who": [i]}, "admin")
    assert [t["id"] for t in team.tasks()] == [a, b], "có hạn đứng trước"
    team.task_done(a, True, "cauadmin")
    assert [(t["id"], t["done_by"]) for t in team.tasks()] == [(b, ""), (a, "cauadmin")]
    team.task_del(a)
    team.task_del(b)
    assert not team.tasks()
    db.ex("DELETE FROM share_members")


def test_note_mails_are_small_and_typed():
    """Thư nội bộ: mỗi loại một nhãn, cùng một khung, nút mở đúng trang, chữ lạ không chạy thành mã."""
    from app.services import mailtpl

    assert set(db.EVENTS) - {"team_new", "team_soon", "team_fund"} <= set(mailtpl.NOTE)
    for k, (label, _, btn, go) in mailtpl.NOTE.items():
        m = mailtpl.note(k, "<b>x</b>", rows=[("Hạn", "27/12"), ("Trống", "")])
        assert label in m["html"] and btn in m["html"] and "/#" + go in m["html"], k
        assert "<img" not in m["html"] and not m["images"] and ("Thời gian" in m["html"] or "Gửi lúc" in m["html"]) and "<b>x" not in m["html"] and "Trống" not in m["html"] and len(m["html"]) < 5000, k
        assert not re.search(r"font-weight:[5-9]|text-align:(center|right)|<b>|<strong>", m["html"]), k
    assert "50.000đ" in mailtpl.note("out", "Khoản chi mới", rows=[("Số tiền", "50.000đ")])["text"]
    s = mailtpl.short("vừa giao việc, vừa thống kê thu chi, vừa chat, vừa meeting luôn anh em đang phát triển")
    assert len(s) <= 61 and s.endswith("…") and s[:-1].split()[-1] in "vừa giao việc, vừa thống kê thu chi, vừa chat, vừa meeting luôn"
