"""Ghi chú nhiều dòng giữ nguyên xuống dòng (D-301)."""
from test_core import client  # noqa: F401
from test_partner import _adm, _calm  # noqa: F401

from app.core import database as db
from app.services import book, mailtpl, share, team


def test_multiline_notes(client):  # noqa: F811
    t = "Mua tên miền\n- motnghin.cv\n- gia hạn 2 năm\n" + "x" * 300
    share.people()
    bid = book.add("out", 0, 150000, t.replace("\n", "\r\n"))
    assert db.one("SELECT note FROM team_book WHERE id=?", (bid,))["note"] == t
    db.ex("DELETE FROM team_book WHERE id=?", (bid,))
    h = mailtpl.note("out", "Quỹ vừa chi", [], [("Nội dung", "dòng một\ndòng <hai>")])["html"]
    assert "dòng một<br>dòng &lt;hai&gt;" in h
    r = _adm().post("/api/admin/team/meet", json={"day": __import__("time").strftime("%Y-%m-%d"), "at": "23:58", "note": "Chốt giá\nBàn CapCut"})
    assert r.status_code == 200, r.text
    e = db.one("SELECT * FROM team_events WHERE at='23:58' ORDER BY id DESC")
    assert e["note"] == "Chốt giá\nBàn CapCut"
    db.ex("DELETE FROM team_events WHERE id=?", (e["id"],))
    assert team
