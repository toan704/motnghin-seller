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
    share.member_save(0, "An", None)
    share.member_save(0, "Bình", None)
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
