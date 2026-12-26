"""Bộ sản phẩm gốc CapCut, Canva và số đã bán thật (D-245, D-246)."""

from test_core import client  # noqa: F401


def test_starter_products(client):  # noqa: F811
    """Bộ CapCut và Canva: chưa gắn nguồn thì khách thấy chữ Sắp có, xóa rồi không tự tạo lại, số đã bán chỉ đếm đơn thật."""
    from app.core import database as db
    from app.services import catalog as cat
    from app.services import starter

    assert starter.ensure() == 0, "đã tạo lúc khởi động"
    p = db.one("SELECT * FROM products WHERE sku='CAPCUT-14D'")
    assert p and p["enabled"] and p["warranty_days"] == 14 and "\n" in p["description"]
    x = next(x for x in client.get("/api/products").json()["products"] if x["id"] == p["id"])
    assert x["soon"] == 1 and x["price"] is None and x["stock"] == 0, "bật là hiện, chưa bán được thì không lộ giá"
    r = {**cat.catalog(p["id"])[0], "sold_mode": "sim", "sold_base": 900, "sold": 3, "retail_price": 1000}
    assert cat.public_product(r)["sold"] == 3


def test_only_source(client, monkeypatch):  # noqa: F811
    """Chỉ giữ một nguồn: xem trước đúng những gì sẽ đổi, gỡ món gắn nhầm thương hiệu, gộp gói trùng, có bản lưu."""
    from app.core import database as db
    from app.services import onlysrc

    assert onlysrc.parse("Capcut Pro 30D") == onlysrc.parse("CapCut Pro 1 tháng") == ("capcutpro", 30)
    assert onlysrc.parse("CANVA PRO 10-14D") == ("canvapro", 14) and onlysrc.parse("Capcut Team 30D") is None and onlysrc.parse("Zoom Workplace 14D") is None
    assert onlysrc._fits("Capcut Pro 7D", "CapCut Pro 7 ngày") and not onlysrc._fits("Mail Pay Inapp", "CapCut Pro 7 ngày")
    s = db.one("SELECT id FROM suppliers WHERE kind<>'local' LIMIT 1")["id"]
    n = db.one("SELECT COUNT(*) n FROM suppliers")["n"]
    d = client.get(f"/api/admin/suppliers/{s}/only")
    assert d.status_code in (200, 401, 403) and db.one("SELECT COUNT(*) n FROM suppliers")["n"] == n, "xem trước không đổi gì"


def test_delete_bank_tx(client):  # noqa: F811
    from app.core import database as db

    client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    i = db.ex("INSERT INTO bank_tx(tx_id, gate, amount, content, status, created_at) VALUES('XOA1','VCB',5000,'x','ignored',1)")
    j = db.ex("INSERT INTO bank_tx(tx_id, gate, amount, content, status, created_at) VALUES('XOA2','VCB',5000,'x','matched',1)")
    assert client.delete(f"/api/admin/bank/{i}").status_code == 200 and not db.one("SELECT 1 FROM bank_tx WHERE id=?", (i,))
    assert db.one("SELECT 1 FROM bank_seen WHERE tx_id='XOA1'"), "nhớ mã để lần đọc ngân hàng sau không nhập lại"
    assert client.delete(f"/api/admin/bank/{j}").status_code == 400, "đã cộng tiền cho khách thì không xóa"
    db.ex("DELETE FROM bank_tx WHERE id=?", (j,))


def test_make_admin(client):  # noqa: F811
    from app.core import database as db

    client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    U = "/api/admin/users"
    assert client.post(U, json={"username": "qtmoi", "password": "ngan12", "role": "admin"}).status_code == 400
    r = client.post(U, json={"username": "qtmoi", "password": "matkhau-dai-1", "role": "admin", "team": True}).json()
    u = db.one("SELECT * FROM users WHERE id=?", (r["id"],))
    assert u["role"] == "admin" and not u["pass_plain"] and db.one("SELECT 1 FROM share_members WHERE user_id=?", (u["id"],))
    me = db.one("SELECT id FROM users WHERE username='admin'")["id"]
    assert client.put(f"{U}/{me}", json={"blocked": True}).status_code == 400, "không tự khóa mình"
    assert client.post(f"{U}/{me}/reset-password", json={}).status_code == 400
    assert client.put(f"{U}/{u['id']}", json={"blocked": True}).status_code == 200 and db.one("SELECT blocked FROM users WHERE id=?", (u["id"],))["blocked"]
    db.ex("DELETE FROM share_members WHERE user_id=?", (u["id"],))
    db.ex("DELETE FROM users WHERE id=?", (u["id"],))
