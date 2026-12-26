"""Bộ dữ liệu thử: tách khỏi dữ liệu thật, đủ tình huống, xóa sạch."""

import asyncio

from fastapi.testclient import TestClient
from test_partner import _adm, _calm  # noqa: F401
from test_core import _user, client  # noqa: F401

import server
from app.core import database as db
from app.jobs import sample_data, trial_data
from app.services import commercial, orders

TABLES = ("users", "products", "suppliers", "supplier_items", "product_sources", "orders", "order_parts", "order_events", "wallet_tx", "topups", "bank_tx", "warranty_claims", "claim_msgs", "claim_files", "product_guides", "api_keys", "notifs", "restock_waits", "sup_incidents", "sup_ledger")


def _count():
    return {t: db.one(f"SELECT COUNT(*) n FROM {t}")["n"] for t in TABLES}


def test_trial(client):  # noqa: F811
    a, real = _adm(), _user(client, "t_real")
    mau = db.ex("INSERT INTO users(username, pass_hash, created_at) VALUES('maulinh@gmail.com','x',1)")
    n0, bal0 = _count(), db.one("SELECT balance FROM users WHERE username='admin'")["balance"]
    assert a.post("/api/admin/sample").json()["created"]
    assert not a.post("/api/admin/sample").json()["created"]
    assert not db.q("SELECT id FROM users u WHERE balance<>(SELECT COALESCE(SUM(amount),0) FROM wallet_tx WHERE user_id=u.id) AND username LIKE 'thu_%'")
    assert {r["status"] for r in db.q("SELECT DISTINCT status FROM orders")} == {"completed", "failed", "refunded", "processing"}, "nguồn chỉ giao đủ hoặc thất bại, không có đơn giao một phần"
    cf = a.get("/api/admin/cashflow?from=0&to=4102444800").json()
    assert cf["checks"][3]["ok"], "chuyển thiếu so với mã nạp vẫn phải khớp sổ"
    # khách thật không thấy, không mua được hàng thử; tài khoản thử không mua được hàng thật
    sku = lambda c: {p["sku"] for p in c.get("/api/products").json()["products"]}  # noqa: E731
    assert not [s for s in sku(real) | sku(TestClient(server.app)) if s.startswith("THU-")]
    ids = {r["sku"]: r["id"] for r in db.q("SELECT id, sku FROM products")}
    assert real.post("/api/orders", json={"product_id": ids["THU-02"], "qty": 1}).status_code == 404
    u = TestClient(server.app)
    assert u.post("/api/auth/login", json={"username": "thu_tatca", "password": trial_data.PASSWORD}).status_code == 200
    soon = {p["sku"]: p["soon"] for p in u.get("/api/products").json()["products"]}
    assert not soon["THU-02"] and soon.get("THU-10", 1) and soon.get("THU-11", 1), "bật mà chưa bán được thì hiện Sắp có"
    other = next(i for s, i in ids.items() if not s.startswith("THU-"))
    r = u.post("/api/orders", json={"product_id": other, "qty": 1})
    assert r.status_code in (403, 404)
    b = TestClient(server.app)
    assert b.post("/api/auth/login", json={"username": "thu_bikhoa", "password": trial_data.PASSWORD}).status_code != 200
    # từng tình huống khi mua thật
    db.ex("UPDATE users SET balance=balance+2000000 WHERE username IN ('thu_tatca','admin')")
    buy = lambda s, q=1, **k: u.post("/api/orders", json={"product_id": ids[s], "qty": q, **k}).json()  # noqa: E731
    assert buy("THU-01")["order"]["status"] == "completed"
    o = buy("THU-03", 4)["order"]
    assert (o["status"], o["delivered"], o["refund"]) == ("completed", 4, 0)
    # bộ thử cũ có đơn giao một phần: tidy() đổi thành thất bại, hoàn đủ, sổ ví vẫn khớp
    x = db.one("SELECT * FROM orders WHERE code=?", (o["code"],))
    with db.tx() as c:
        c.execute("UPDATE orders SET status='partial', delivered=2, refund=48000 WHERE id=?", (x["id"],))
        db.wallet_change(c, x["user_id"], 48000, "refund", x["code"], "Hoàn 2 sản phẩm còn thiếu")
    assert trial_data.tidy() == 1 and trial_data.tidy() == 0
    y = db.one("SELECT status, refund, delivered FROM orders WHERE id=?", (x["id"],))
    assert (y["status"], y["refund"], y["delivered"]) == ("failed", 4 * 24000, 0)
    assert buy("THU-04")["order"]["status"] == "failed"
    assert buy("THU-08")["code"] == "out_of_stock"
    assert buy("THU-05")["code"] == "need_email"
    s, n = buy("THU-05", email="a@example.com")["order"], buy("THU-06")["order"]
    assert s["status"] == n["status"] == "processing"
    db.ex("UPDATE order_parts SET created_at=created_at-60 WHERE ref LIKE ?", (n["code"] + "%",))
    p = db.one("SELECT id, ext_code FROM order_parts WHERE ref LIKE ?", (s["code"] + "%",))
    db.ex("UPDATE order_parts SET checked_at=0, ext_code=? WHERE id=?", ("THU-1-1", p["id"]))
    asyncio.run(orders.reconcile_pending())
    st = {x["code"]: x["status"] for x in u.get("/api/orders").json()["orders"]}
    assert st[s["code"]] == st[n["code"]] == "completed"
    assert a.post("/api/orders", json={"product_id": ids["THU-02"], "qty": 2}).status_code == 200
    # xóa sạch, dữ liệu thật và số dư quản trị giữ nguyên
    a.delete("/api/admin/sample")
    n1 = _count()
    assert n1 == {**n0, "users": n1["users"], "orders": n1["orders"], "wallet_tx": n1["wallet_tx"], **{k: n1[k] for k in ("order_parts", "order_events", "topups", "warranty_claims", "claim_msgs", "claim_files", "api_keys", "restock_waits", "products", "product_sources", "notifs")}}
    assert not trial_data.exists() and db.one("SELECT balance FROM users WHERE username='admin'")["balance"] == bal0 + 2000000
    assert db.one("SELECT id FROM users WHERE id=?", (mau,)), "không được xóa khách thật tên bắt đầu bằng mau"
    assert not sample_data.exists() and any(x["id"] == mau for x in commercial.preview()["others"])
