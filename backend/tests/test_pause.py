"""Tạm dừng nguồn hàng (D-299): không gọi API, không báo, ẩn hàng; bật lại thì về như cũ."""
import asyncio

from test_core import _user, client  # noqa: F401
from test_hold import _src, shop  # noqa: F401
from test_partner import _adm, _calm  # noqa: F401

from app.api import public
from app.core import database as db
from app.jobs import scheduler
from app.services import guard, supplier_sync


def _seen(s):
    public._PROD_CACHE["v"] = -1
    return any(x["id"] == s["pid"] for x in s["c"].get("/api/products").json()["products"])


def test_pause_supplier(shop, monkeypatch):  # noqa: F811
    a, sid, pid = _adm(), shop["sid"], shop["pid"]
    calls, told = [], []
    monkeypatch.setattr(supplier_sync.suppliers, "make", lambda row: calls.append(row["id"]) or (_ for _ in ()).throw(supplier_sync.suppliers.SupplierError("hỏng")))
    monkeypatch.setattr(supplier_sync, "notify", lambda *x, **k: told.append(x))
    monkeypatch.setattr(scheduler, "notify", lambda *x, **k: told.append(x))
    monkeypatch.setattr("app.services.notify.notify", lambda *x, **k: told.append(x))
    assert _seen(shop)
    guard.watch()
    scheduler._out_t, scheduler._out_ready = 0, False
    scheduler._stock_watch()
    assert a.put(f"/api/admin/suppliers/{sid}", json={"enabled": 0}).json()["n"] == 1
    r = asyncio.run(supplier_sync.sync_supplier(sid))
    assert r["paused"] and not calls, "tạm dừng thì không gọi API"
    assert a.post(f"/api/admin/suppliers/{sid}/sync").json()["paused"] and not calls
    guard.watch()
    scheduler._out_t = 0
    scheduler._stock_watch()
    assert not told, "tạm dừng thì không báo gì"
    assert not _seen(shop), "khách không thấy hàng của nguồn tạm dừng"
    assert shop["c"].post("/api/orders", json={"product_id": pid, "qty": 1, "client_ref": "pz1"}).status_code == 404
    row = next(x for x in a.get("/api/admin/cat/products").json()["products"] if x["id"] == pid)
    assert row["paused"] == 1 and row["on"] == 1 and row["seen"] == 0, "công tắc Bán giữ nguyên"
    assert not any(x["sid"] == sid for x in a.get("/api/admin/cat/items").json()["items"])
    # còn một nguồn khác đang dùng thì vẫn bán
    other = _src(shop, "Khac", 900000, 9000, 5)
    assert _seen(shop)
    db.ex("DELETE FROM product_sources WHERE item_id IN (SELECT id FROM supplier_items WHERE supplier_id=?)", (other,))
    db.ex("DELETE FROM supplier_items WHERE supplier_id=?", (other,))
    db.ex("DELETE FROM suppliers WHERE id=?", (other,))
    monkeypatch.setattr("app.api.admin_suppliers.sync_supplier", supplier_sync.sync_supplier)
    assert a.put(f"/api/admin/suppliers/{sid}", json={"enabled": 1}).json()["n"] == 1
    assert _seen(shop), "bật lại là hiện như cũ"


def test_pause_mid_sync(shop, monkeypatch):  # noqa: F811
    """Bấm tạm dừng đúng lúc đang gọi nguồn: bỏ kết quả, không báo ví thấp."""
    told = []

    class Ad:
        async def list_products(self):
            db.ex("UPDATE suppliers SET enabled=0 WHERE id=?", (shop["sid"],))
            return []

        async def balance(self):
            return 0

    monkeypatch.setattr(supplier_sync.suppliers, "make", lambda row: Ad())
    monkeypatch.setattr(supplier_sync, "notify", lambda *x, **k: told.append(x))
    r = asyncio.run(supplier_sync.sync_supplier(shop["sid"]))
    assert r["paused"] and not told
    assert db.one("SELECT present FROM supplier_items WHERE supplier_id=?", (shop["sid"],))["present"] == 1, "không xóa hàng"
