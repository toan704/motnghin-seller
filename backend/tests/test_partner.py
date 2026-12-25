"""API cho khách, hướng dẫn sản phẩm, kênh liên hệ, tiêu đề thư."""

import pytest
from fastapi.testclient import TestClient
from test_core import _topup, _user, client  # noqa: F401

import server
from app.core import database as db
from app.core import security
from app.services import content, mailtpl


@pytest.fixture(autouse=True)
def _calm():
    security.limiter.hits.clear()
    if db.connect().execute("SELECT 1 FROM sqlite_master WHERE name='settings'").fetchone():
        db.put_section("bank", {**db.get_section("bank"), "account": "0123456789"})


def _product(c):
    return next(p for p in c.get("/api/products").json()["products"] if p["stock"] > 0 and not p["need"])


def _adm():
    c = TestClient(server.app)
    assert c.post("/api/auth/login", json={"username": "admin", "password": "admin123"}).status_code == 200
    return c


def _key(c, **k):
    r = c.post("/api/me/keys", json={"name": "Bot", **k})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["key"]}


def test_partner_flow(client):  # noqa: F811
    c = _user(client, "t_api")
    h, x = _key(c), TestClient(server.app)
    raw = h["Authorization"][7:]
    assert not db.one("SELECT 1 a FROM api_keys WHERE key_hash=? OR prefix=?", (raw, raw))
    assert raw not in c.get("/api/me/keys").text
    assert x.get("/api/v1/balance", headers=h).json()["balance"] == 0
    p = _product(c)
    l = x.get("/api/v1/products?in_stock=1", headers=h)
    assert p["id"] in [q["id"] for q in l.json()["products"]]
    for word in ("cost", "supplier", "provider", "avail"):
        assert f'"{word}' not in l.text
    b = {"product_id": p["id"], "qty": 1, "ref": "A1", "email": "a@gmail.com"}
    assert x.post("/api/v1/orders", json=b, headers=h).json()["code"] == "insufficient_balance"
    t = x.post("/api/v1/topups", json={"amount": 200000}, headers=h).json()["topup"]
    assert t["status"] == "pending" and t["content"] == t["code"]
    _topup(c, 200000)
    bal = x.get("/api/v1/balance", headers=h).json()["balance"]
    a = x.post("/api/v1/orders", json=b, headers=h).json()
    d = x.post("/api/v1/orders", json=b, headers=h).json()
    assert a["order"]["code"] == d["order"]["code"] and d["duplicated"] and not a["duplicated"]
    assert d["balance"] == bal - p["price"] and a["order"]["status"] == "completed"
    assert x.post("/api/v1/orders", json={**b, "qty": 2}, headers=h).json()["code"] == "ref_used"
    assert x.post("/api/v1/orders", json={"product_id": p["id"]}, headers=h).json()["code"] == "need_ref"
    assert x.get("/api/v1/orders?ref=A1", headers=h).json()["total"] == 1
    assert x.get("/api/v1/orders/" + a["order"]["code"], headers=h).json()["order"]["ref"] == "A1"
    assert db.one("SELECT channel FROM orders WHERE code=?", (a["order"]["code"],))["channel"] == "api"
    assert x.get("/api/v1/wallet?limit=1", headers=h).json()["entries"][0]["amount"] == -p["price"]
    # người khác không xem được đơn, mã nạp
    h2 = _key(_user(client, "t_api2"))
    assert x.get("/api/v1/orders/" + a["order"]["code"], headers=h2).status_code == 404
    assert x.get("/api/v1/topups/" + t["code"], headers=h2).status_code == 404


def test_partner_guards(client):  # noqa: F811
    c, x = _user(client, "t_guard"), TestClient(server.app)
    assert x.get("/api/v1/balance").json()["code"] == "no_key"
    assert x.get("/api/v1/balance", headers={"X-API-Key": "mn_sai"}).status_code == 401
    c2 = _user(client, "t_guard2")
    ro = _key(c, buy=False)
    assert x.get("/api/v1/balance", headers=ro).status_code == 200
    assert x.post("/api/v1/orders", json={"product_id": 1, "ref": "z"}, headers=ro).json()["code"] == "read_only"
    assert x.get("/api/v1/balance", headers=_key(c2, ips="10.0.0.0/8")).json()["code"] == "ip_denied"
    assert c.post("/api/me/keys", json={"ips": "abc"}).status_code == 400
    # khóa của bản API cũ không sống lại
    db.ex("INSERT INTO api_keys(user_id, name, prefix, key_hash, created_at) VALUES(1,'cu','mn_cu',?,1)", (security.hash_key("mn_cu_123"),))
    assert x.get("/api/v1/balance", headers={"X-API-Key": "mn_cu_123"}).status_code == 401
    # khóa API không dùng được cho trang quản trị, phiên web không dùng được cho API
    assert x.get("/api/admin/api", headers=ro).status_code == 401
    assert c.get("/api/v1/balance").status_code == 401 and c.get("/api/admin/api").status_code == 403
    a = _adm()
    kid = c.get("/api/me/keys").json()["keys"][-1]["id"]
    assert _user(client, "t_other").delete(f"/api/me/keys/{kid}").status_code == 404
    assert a.delete(f"/api/admin/api/keys/{kid}").status_code == 200
    assert x.get("/api/v1/balance", headers=ro).json()["code"] == "bad_key"
    old = _key(c)
    assert c.post("/api/me/keys", json={}).json()["code"] == "too_many_keys"
    new = _key(c, replace=True)
    assert x.get("/api/v1/balance", headers=old).json()["code"] == "bad_key" and x.get("/api/v1/balance", headers=new).status_code == 200
    assert len(c.get("/api/me/keys").json()["keys"]) == 1
    live = _key(_user(client, "t_live"))
    a.put("/api/admin/api", json={"on": False})
    assert x.get("/api/v1/balance", headers=live).json()["code"] == "api_off"
    a.put("/api/admin/api", json={"on": True, "rate": 10})
    assert [x.get("/api/v1/balance", headers=live).status_code for _ in range(11)][-1] == 429
    a.put("/api/admin/api", json={"rate": 120})


def test_guides(client):  # noqa: F811
    a, c = _adm(), _user(client, "t_gd")
    pid = _product(c)["id"]
    u = f"/api/admin/products/{pid}/guides"
    assert c.post(u, json={"body": "x"}).status_code == 403
    assert a.post(u, json={"url": "javascript:alert(1)"}).status_code == 400
    assert a.post(u, json={"url": "https://youtu.be/abc"}).json()["guide"]["kind"] == "video"
    g = a.post(u, json={"title": "Bí mật", "body": "chỉ người mua", "buyers": True}).json()["guide"]
    f = a.post(u + "/file", content=b"%PDF-1.4 thu", headers={"x-filename": "huong-dan.pdf"}).json()["guide"]
    for name, data in (("a.exe", b"MZ"), ("a.html", b"<script>"), ("a.png", b"khong phai anh")):
        assert a.post(u + "/file", content=data, headers={"x-filename": name}).status_code == 400
    seen = c.get(f"/api/products/{pid}/guides")
    assert "chỉ người mua" not in seen.text and [i for i in seen.json()["guides"] if i["id"] == g["id"]][0]["lock"] == 1
    assert c.get(f"/api/guides/{f['id']}/file").status_code == 200
    a.put(f"/api/admin/guides/{f['id']}", json={"buyers": True})
    assert c.get(f"/api/guides/{f['id']}/file").status_code == 403
    _topup(c, 200000)
    assert c.post("/api/orders", json={"product_id": pid, "qty": 1, "email": "a@gmail.com"}).status_code == 200
    assert c.get(f"/api/guides/{f['id']}/file").status_code == 200
    assert "chỉ người mua" in c.get(f"/api/products/{pid}/guides").text
    path = content.GUIDE_DIR / content.guide(f["id"])["path"]
    assert path.exists() and a.delete(f"/api/admin/guides/{f['id']}").status_code == 200 and not path.exists()
    rows = a.get("/api/admin/audit").json()["items"]
    assert all(not i["obj"].isdigit() for i in rows if i["action"].startswith("guide."))


def test_contacts_and_mail(client):  # noqa: F811
    h = content.contact_href
    assert h("zalo", "0912 345 678") == "https://zalo.me/0912345678" and h("telegram", "@shop") == "https://t.me/shop"
    assert not h("link", "javascript:alert(1)") and not h("facebook", 'x" onclick="a')
    for k, tag in mailtpl.TAG.items():
        m = mailtpl.render(k, {})
        assert m["subject"].startswith(f"[{tag}]"), (k, m["subject"])
        assert len(m["subject"]) <= 78, m["subject"]


def test_key_one_tap(client):  # noqa: F811
    """Bấm một nút là có khóa: không gửi tên, quyền hay địa chỉ IP (D-185)."""
    client = _user(client, "t_onetap")
    d = client.post("/api/me/keys", json={}).json()
    assert d["ok"] and len(d["key"]) > 30 and len(d["keys"]) == 1 and d["keys"][0]["buy"] and not d["keys"][0]["ips"]
    r = client.get("/api/v1/balance", headers={"Authorization": "Bearer " + d["key"]}).json()
    assert r["ok"] and r["balance"] == 0


def test_try_in_docs_with_session(client):  # noqa: F811
    """Trang tài liệu gọi thử được ngay bằng phiên đăng nhập; không phiên thì từ chối, đang xem hộ khách thì cũng từ chối."""
    c, h = _user(client, "t_try"), {"Authorization": "Bearer KHOA_CUA_BAN"}
    assert c.get("/api/v1/balance", headers=h).json()["username"] .startswith("t_try")
    assert c.get("/api/v1/balance").status_code == 401
    assert TestClient(server.app).get("/api/v1/balance", headers=h).status_code == 401
    c.cookies.set("mn_back", "x")
    assert c.get("/api/v1/balance", headers=h).status_code == 403
