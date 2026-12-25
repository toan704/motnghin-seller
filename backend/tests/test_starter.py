"""Bộ sản phẩm gốc CapCut, Canva và số đã bán thật (D-245, D-246)."""

from test_core import client  # noqa: F401


def test_starter_products(client):  # noqa: F811
    """Bộ CapCut và Canva: chưa gắn nguồn thì khách không thấy, xóa rồi không tự tạo lại, số đã bán chỉ đếm đơn thật."""
    from app.core import database as db
    from app.services import catalog as cat
    from app.services import starter

    assert starter.ensure() == 0, "đã tạo lúc khởi động"
    p = db.one("SELECT * FROM products WHERE sku='CAPCUT-14D'")
    assert p and p["enabled"] and p["warranty_days"] == 14 and "\n" in p["description"]
    assert p["id"] not in [x["id"] for x in client.get("/api/products").json()["products"]]
    r = {**cat.catalog(p["id"])[0], "sold_mode": "sim", "sold_base": 900, "sold": 3, "retail_price": 1000}
    assert cat.public_product(r)["sold"] == 3


def test_starter_mails(client):  # noqa: F811
    from app.core import database as db
    from app.services import starter

    db.ex("UPDATE marketing_settings SET starter=0 WHERE id=1")
    starter.mails()
    assert starter.mails() == 0
    names = [r["name"] for r in db.q("SELECT name FROM email_templates")]
    assert all(names.count(m[0]) == 1 for m in starter.MAILS), "đủ tám mẫu, không trùng"
