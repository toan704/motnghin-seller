"""Sổ ví nguồn (D-174) và thứ tự tin nhắn hỗ trợ (D-172)."""

import time

import pytest
from test_core import _user, client  # noqa: F401
from test_partner import _adm, _calm  # noqa: F401

from app.core import database as db
from app.core.errors import BizError
from app.jobs import trial_data
from app.services import supwallet as w


def _sup(bal=1000000, name="Nguồn sổ", kind="trial"):
    return db.ex("INSERT INTO suppliers(name, kind, balance, enabled, created_at) VALUES(?,?,?,1,?)", (name, kind, bal, db.now() - 40 * 86400))


def _part(sid, cost, ago=0, st="ok"):
    return db.ex("INSERT INTO order_parts(order_id, supplier_id, item_id, ref, qty, unit_cost, status, created_at) VALUES(0,?,0,?,1,?,?,?)", (sid, f"L{sid}{time.time_ns()}", cost, st, db.now() - ago))


def _ok(sid, left):
    t = w.totals()[sid]
    assert t["nap"] + t["back"] - t["dung"] - t["khac"] == left
    run = 0
    for r in db.q("SELECT * FROM sup_ledger WHERE supplier_id=? ORDER BY at, id", (sid,)):
        run += r["amount"]
        assert run == r["balance_after"] and run >= 0
    assert run == left
    return t


def test_ledger(client):  # noqa: F811
    sid = _sup(700000)
    for i in (30, 20, 10):
        _part(sid, 100000, i * 86400)
    w.ensure(sid)
    assert _ok(sid, 700000)["open"] == 1000000, "số dư ban đầu = còn lại + đã mua"
    p = _part(sid, 50000)
    w.bought(sid, p, 0, 50000)
    w.bought(sid, p, 0, 50000)
    _ok(sid, 650000)
    now = db.now()
    w.seen(sid, 650000, 650000, now + 5)
    assert w.totals()[sid]["n"] == 0, "số dư khớp thì không ghi gì"
    w.seen(sid, 1650000, 650000, now + 5)
    t = _ok(sid, 1650000)
    assert t["n"] == 1 and t["top_amt"] == 1000000
    w.seen(sid, 0, 1650000, now + 5)
    _ok(sid, 1650000)
    q = _part(sid, 9000, st="pending")
    w.seen(sid, 1641000, 1650000, now + 5)
    _ok(sid, 1650000)
    db.ex("UPDATE order_parts SET status='ok' WHERE id=?", (q,))
    w.bought(sid, q, 0, 9000)
    w.seen(sid, 1650000, 1650000, now - 5)
    assert _ok(sid, 1641000)["n"] == 1, "số dư đọc trước lúc mua xong không được thành một lần nạp giả"
    db.ex("UPDATE order_parts SET status='failed' WHERE id=?", (q,))
    w.seen(sid, 1650000, 1641000, now + 5)
    assert _ok(sid, 1650000)["back"] == 9000, "đơn hỏng được trả tiền là hoàn lại, không phải nạp"
    w.seen(sid, 1500000, 1650000, now + 5)
    assert _ok(sid, 1500000)["khac"] == 150000


def test_old_topups(client):  # noqa: F811
    sid = _sup(200000, "Nguồn cũ")
    _part(sid, 300000, 10 * 86400)
    w.ensure(sid)
    day = db.now() - 20 * 86400
    with pytest.raises(BizError):
        w.note_topup(sid, 900000, day)
    with pytest.raises(BizError):
        w.note_topup(sid, 400000, db.now() - 86400)
    _ok(sid, 200000)
    w.note_topup(sid, 400000, day)
    t = _ok(sid, 200000)
    assert (t["nap"], t["open"], t["n"]) == (500000, 100000, 1)
    w.note_topup(sid, 100000, day + 5)
    assert _ok(sid, 200000)["open"] == 0
    a = _adm()
    rows = a.get(f"/api/admin/suppliers/{sid}/wallet?kind=in").json()["rows"]
    assert len(rows) == 2 and a.delete(f"/api/admin/suppliers/{sid}/wallet/{rows[0]['id']}").status_code == 200
    assert _ok(sid, 200000)["nap"] == 500000
    assert a.put(f"/api/admin/suppliers/{sid}", json={"logo": "cat:3"}).status_code == 200
    assert db.one("SELECT logo FROM suppliers WHERE id=?", (sid,))["logo"] == "cat:3"
    a.put(f"/api/admin/suppliers/{sid}", json={"logo": "<img>"})
    assert db.one("SELECT logo FROM suppliers WHERE id=?", (sid,))["logo"] == ""


def test_buy_and_support_order(client):  # noqa: F811
    trial_data.create()
    try:
        s = db.one("SELECT id, balance FROM suppliers WHERE name='Kho Số Gia Bảo'")
        assert _ok(s["id"], s["balance"])["n"] >= 4
        from fastapi.testclient import TestClient

        import server

        c = TestClient(server.app)
        assert c.post("/api/auth/login", json={"username": "thu_daily", "password": trial_data.PASSWORD}).status_code == 200
        pid = db.one("SELECT id FROM products WHERE sku='THU-02'")["id"]
        o = c.post("/api/orders", json={"product_id": pid, "qty": 2, "client_ref": "sowvi1"}).json()["order"]
        for _ in range(40):
            if db.one("SELECT status FROM orders WHERE code=?", (o["code"],))["status"] != "processing":
                break
            time.sleep(0.1)
        now = db.one("SELECT balance FROM suppliers WHERE id=?", (s["id"],))["balance"]
        assert now == s["balance"] - 13000
        _ok(s["id"], now)
        a = _adm()
        top = a.get(f"/api/admin/suppliers/{s['id']}/wallet").json()["rows"][0]
        assert (top["kind"], top["amount"], top["code"], top["user"]) == ("buy", -13000, o["code"], "thu_daily")
        cl = c.post("/api/warranty", json={"order": o["code"], "kind": "replace", "qty": 1, "reason": "Sai mật khẩu"}).json()["claim"]
        f = c.post(f"/api/warranty/{cl['id']}/file", content=trial_data._png(), headers={"x-filename": "a.png", "content-type": "application/octet-stream"}).json()["file"]
        m = c.post(f"/api/warranty/{cl['id']}/say", json={"text": "", "atts": [f["id"]], "first": True}).json()["claim"]["msgs"]
        assert [x["from"] for x in m] == ["user", "sys"] and len(m[0]["atts"]) == 1, "ảnh của khách đi cùng lời nhắn đầu, phản hồi tự động đứng sau"
        assert m[1]["at"] >= m[0]["at"]
    finally:
        trial_data.remove()
