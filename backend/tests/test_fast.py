"""Tốc độ đường dữ liệu (D-208) và thông báo không lặp (D-209)."""
from test_core import _topup, _user, client  # noqa: F401

from app.core import database as db
from app.services import inbox


def test_read_reuses_connection_and_sees_new_data(client, monkeypatch):  # noqa: F811
    c = _user(client, "t_fast")
    c.get("/api/warranty")
    n, real = [0], db.connect
    monkeypatch.setattr(db, "connect", lambda: n.__setitem__(0, n[0] + 1) or real())
    for _ in range(3):
        assert c.get("/api/warranty").status_code == 200
    assert n[0] <= 4
    k = db.one("SELECT COUNT(*) n FROM audit")["n"]
    db.audit("t", "x.y", "1", "")
    assert db.one("SELECT COUNT(*) n FROM audit")["n"] == k + 1


def test_wallet_draws_qr_only_for_live_topup(client):  # noqa: F811
    c = _user(client, "t_qr")
    b = db.get_section("bank")
    db.put_section("bank", {**b, "bank": "Vietcombank", "account": "0123456789", "owner": "A"})
    try:
        t = c.post("/api/topups", json={"amount": 50000}).json()["topup"]
        assert t["qr"]
        assert c.get("/api/wallet").json()["topups"][0]["qr"]
        db.ex("UPDATE topups SET status='expired' WHERE code=?", (t["code"],))
        assert c.get("/api/wallet").json()["topups"][0]["qr"] == ""
    finally:
        db.put_section("bank", b)


def test_same_notice_once_in_six_hours(client):  # noqa: F811
    n = lambda: db.one("SELECT COUNT(*) n FROM notifs WHERE user_id=0 AND title='Hết nguồn mua được' AND body LIKE 'Hàng thử lặp%'")["n"]  # noqa: E731
    for _ in range(3):
        inbox.from_admin_event("short", "<b>Hết nguồn mua được</b>\nHàng thử lặp đang bán nhưng hết.")
    assert n() == 1
    db.ex("UPDATE notifs SET created_at=created_at-22000 WHERE body LIKE 'Hàng thử lặp%'")
    inbox.from_admin_event("short", "<b>Hết nguồn mua được</b>\nHàng thử lặp đang bán nhưng hết.")
    assert n() == 2
