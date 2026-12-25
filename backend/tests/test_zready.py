"""Dọn để bán thật (D-254), rà cấu hình (D-256), mật khẩu quản trị (D-255), địa chỉ khách sau Cloudflare (D-257)."""

import asyncio

import pytest
from fastapi.testclient import TestClient

import server
from app.core import config, security
from app.core import database as db
from app.core.errors import BizError
from app.jobs import seed, trial_data
from app.services import commercial, ready, wallet
from test_core import client  # noqa: F401

KEEP_T = ("suppliers", "local_items", "local_stock", "email_templates")


def _user(n):
    return db.ex("INSERT INTO users(username, pass_hash, role, balance, created_at) VALUES(?,'x','user',5000,1)", (n,))


def test_wipe(client, tmp_path):  # noqa: F811
    a = TestClient(server.app)
    a.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    trial_data.create()
    k, x = _user("giu@gmail.com"), _user("bo@gmail.com")
    pid = db.one("SELECT id FROM products WHERE sku NOT LIKE 'THU-%' LIMIT 1")["id"]
    for u in (k, x):
        db.ex("INSERT INTO topups(code, user_id, amount, credited, status, tx_ref, created_at) VALUES(?,?,5000,5000,'paid',?,1)", (f"MA{u}", u, f"NH{u}"))
        db.ex("INSERT INTO bank_tx(tx_id, gate, amount, content, status, ref, created_at) VALUES(?,'VCB',5000,'','matched',?,1)", (f"NH{u}", f"MA{u}"))
        db.ex("INSERT INTO wallet_tx(user_id, amount, balance_after, kind, created_at) VALUES(?,5000,5000,'topup',1)", (u,))
        db.ex("INSERT INTO orders(code, user_id, product_id, product_name, qty, delivered, unit_price, total, status, channel, grp, created_at, updated_at) VALUES(?,?,?,'x',1,1,1,1,'completed','web','retail',1,1)", (f"D{u}", u, pid))
    db.ex("INSERT INTO bank_tx(tx_id, gate, amount, content, status, created_at) VALUES('LOOSE','VCB',500000,'?','unmatched',1)")
    sid = commercial.ensure_local()
    db.ex("INSERT INTO local_stock(supplier_id, code, line, sold_ref, created_at) VALUES(?,'zz','da ban','D1-1',1)", (sid,))
    demo = {r["id"] for r in db.q("SELECT id FROM suppliers WHERE kind IN ('trial','demo')")}
    before = {t: [r for r in db.q(f"SELECT * FROM {t}") if r.get("supplier_id", r["id"] if t == "suppliers" else 0) not in demo] for t in KEEP_T}
    cfg = {r["k"]: r["v"] for r in db.q("SELECT k, v FROM settings")}
    adm = db.q("SELECT id, username, pass_hash FROM users WHERE role='admin' ORDER BY id")

    assert a.post("/api/admin/commercial", json={}).status_code == 400
    assert TestClient(server.app).get("/api/admin/commercial").status_code in (401, 403)
    pv = a.get("/api/admin/commercial").json()
    assert {k, x} <= {u["id"] for u in pv["others"]} and not any(u["username"].startswith("thu_") for u in pv["others"])

    db.ex("UPDATE orders SET status='processing' WHERE code=?", (f"D{x}",))
    assert a.post("/api/admin/commercial", json={"confirm": True}).status_code == 409, "đơn thật đang mua dở thì chưa được xóa"
    db.ex("UPDATE orders SET status='completed' WHERE code=?", (f"D{x}",))

    r = a.post("/api/admin/commercial", json={"confirm": True, "keep": [k]}).json()
    snap = config.DATA_DIR / "backup" / r["backup"] / "motnghin.db"
    assert snap.exists() and snap.stat().st_size > 100000
    assert db.q("SELECT id, username, pass_hash FROM users WHERE role='admin' ORDER BY id") == adm
    assert [u["id"] for u in db.q("SELECT id FROM users WHERE role!='admin'")] == [k]
    for t in ("orders", "topups", "wallet_tx"):
        assert [u["user_id"] for u in db.q(f"SELECT user_id FROM {t}")] == [k], t
    assert {b["tx_id"] for b in db.q("SELECT tx_id FROM bank_tx WHERE status='matched' OR tx_id='LOOSE'")} == {f"NH{k}", "LOOSE"}
    assert not trial_data.exists() and not db.q("SELECT 1 FROM products WHERE sku LIKE 'THU-%'")
    for t in KEEP_T:
        assert db.q(f"SELECT * FROM {t}") == before[t], t
    now = {r["k"]: r["v"] for r in db.q("SELECT k, v FROM settings")}
    assert {q for q in set(cfg) | set(now) if cfg.get(q) != now.get(q)} <= {"live_at", "trial_big", "trial_once", "trial_team", "bank"}
    # ngân hàng trả lại lịch sử cũ thì không báo lại, giao dịch mới vẫn nhận
    asyncio.run(wallet.on_payment({"id": f"NH{x}", "amount": 5000, "content": f"MA{x}"}))
    asyncio.run(wallet.on_payment({"id": "MOI1", "amount": 7000, "content": "la"}))
    assert not db.one("SELECT 1 FROM bank_tx WHERE tx_id=?", (f"NH{x}",)) and db.one("SELECT 1 FROM bank_tx WHERE tx_id='MOI1'")
    # đã bán thật thì khóa hẳn
    assert a.post("/api/admin/commercial", json={"confirm": True}).status_code == 409
    with pytest.raises(BizError):
        asyncio.run(commercial.run("t"))
    db.ex("DELETE FROM settings WHERE k='live_at'")


def test_admin_pass_not_reset(client):  # noqa: F811
    row = db.one("SELECT id, pass_hash FROM users WHERE username='admin'")
    try:
        assert any("admin" in c["d"] for c in ready.checks() if c["go"] == "acc")
        db.ex("UPDATE users SET pass_hash=? WHERE id=?", (security.hash_password("MatKhauMoi9"), row["id"]))
        seed.seed_admin()
        assert security.check_password("MatKhauMoi9", db.one("SELECT pass_hash FROM users WHERE id=?", (row["id"],))["pass_hash"]), "mở lại web không được đặt lại mật khẩu"
        old, config.ADMIN_PASS = config.ADMIN_PASS, "TuEnv99"
        seed.seed_admin()
        assert security.check_password("TuEnv99", db.one("SELECT pass_hash FROM users WHERE id=?", (row["id"],))["pass_hash"]), "đổi ADMIN_PASS trong .env thì vẫn cứu được mật khẩu quên"
        config.ADMIN_PASS = old
    finally:
        db.ex("UPDATE users SET pass_hash=? WHERE id=?", (row["pass_hash"], row["id"]))
        db.ex("DELETE FROM settings WHERE k='admin_pass_env'")
        seed.seed_admin()


def test_ip_behind_tunnel():
    from types import SimpleNamespace as N

    from app.api.deps import https_on, ip_of

    h = {"cf-connecting-ip": "1.2.3.4", "cf-ray": "x", "x-forwarded-proto": "https"}
    t, out = N(client=N(host="127.0.0.1"), headers=h), N(client=N(host="9.9.9.9"), headers=h)
    assert ip_of(t) == "1.2.3.4" and https_on(t)
    assert ip_of(out) == "9.9.9.9" and not https_on(out), "gọi thẳng vào cổng thì không giả được địa chỉ"


def test_checks_bonus_and_cost(client):  # noqa: F811
    w = db.get_section("wallet")
    try:
        db.put_section("wallet", {**w, "tiers": [{"from": 100000, "pct": 100}]})
        assert any("bán lỗ" in c["t"] for c in ready.checks())
    finally:
        db.put_section("wallet", w)
