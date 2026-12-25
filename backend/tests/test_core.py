"""Kiểm thử luồng chính: đăng ký, nạp, mua, hoàn tiền, chống mua trùng, IMAP, Telegram.
Chạy: pytest -q tests"""

import os
import sys
import tempfile
from pathlib import Path

os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["DEMO_MODE"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

import server
from app.core import database as db
from app.integrations.payments import payment_client
from app.jobs import scheduler
from app.services.catalog import sold_show
from app.services.notify import _tg_safe

ROOT = Path(__file__).resolve().parents[1]
scheduler.start = lambda: None  # vòng tự đồng bộ chạy nền chen giữa hai phép đo làm kết quả lúc đạt lúc không


@pytest.fixture(scope="module")
def client():
    with TestClient(server.app) as c:
        yield c


def _user(client, name):
    c = TestClient(server.app)
    r = c.post(
        "/api/auth/register", json={"username": f"{name}@gmail.com", "password": "Pass1234!", "phone": "0900000000"}
    )
    assert r.status_code == 200
    return c


def _topup(c, amount):
    t = c.post("/api/topups", json={"amount": amount}).json()["topup"]
    b = db.get_section("bank")
    b["webhook_token"] = "tok"
    db.put_section("bank", b)
    r = TestClient(server.app).post(
        "/api/pay/webhook",
        json={
            "token": "tok",
            "payment": {
                "transaction_id": "T" + t["code"],
                "amount": amount,
                "content": t["code"] + " chuyen tien",
                "gate": "VCB",
            },
        },
    )
    assert r.status_code == 200
    return t


def _product(c):
    for p in c.get("/api/products").json()["products"]:
        if p["stock"] > 2:
            return p
    raise AssertionError("không có sản phẩm còn hàng")


def test_topup_buy_and_idempotency(client):
    c = _user(client, "t_buy")
    before = c.get("/api/me").json()["user"]["balance"]
    _topup(c, 200000)
    funded = c.get("/api/me").json()["user"]["balance"]
    assert funded > before
    p = _product(c)
    body = {"product_id": p["id"], "qty": 1, "client_ref": "REF-1"}
    a = c.post("/api/orders", json=body).json()
    b = c.post("/api/orders", json=body).json()
    assert a["order"]["code"] == b["order"]["code"]
    me = c.get("/api/me").json()["user"]
    assert me["balance"] == funded - p["price"]


def test_insufficient_balance(client):
    c = _user(client, "t_poor")
    p = _product(c)
    r = c.post("/api/orders", json={"product_id": p["id"], "qty": 1})
    assert r.status_code == 402


def test_refund_needs_admin_and_caps(client):
    c = _user(client, "t_ref")
    _topup(c, 100000)
    p = _product(c)
    o = c.post("/api/orders", json={"product_id": p["id"], "qty": 1}).json()["order"]
    assert c.post("/api/admin/warranty", json={"order": o["code"]}).status_code in (401, 403)
    adm = TestClient(server.app)
    assert adm.post("/api/auth/login", json={"username": "admin", "password": "admin123"}).status_code == 200
    r = adm.post("/api/admin/warranty", json={"order": o["code"], "reason": "Lỗi nguồn"})
    assert r.status_code == 200
    cid = r.json()["claim"]["id"]
    assert (
        adm.post(f"/api/admin/warranty/{cid}/resolve", json={"action": "refund", "note": "Lỗi nguồn"}).status_code
        == 200
    )
    assert db.one("SELECT refund, total FROM orders WHERE code=?", (o["code"],)) == {
        "refund": o["total"],
        "total": o["total"],
    }
    r2 = adm.post(f"/api/admin/warranty/{cid}/resolve", json={"action": "refund", "note": "lần hai"})
    assert r2.status_code == 400


def test_telegram_escape():
    out = _tg_safe("<b>Nạp</b>\nkhách <script>&")
    assert "<b>Nạp</b>" in out and "<script>" not in out and "&amp;" in out


def test_backup(client):
    adm = TestClient(server.app)
    adm.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    r = adm.post("/api/admin/backups")
    assert r.status_code == 200 and r.json()["items"]


def test_sold_sim_monotonic():
    r = {
        "id": 3,
        "sold": 5,
        "sold_mode": "sim",
        "sold_base": 1200,
        "sold_min": 20,
        "sold_max": 60,
        "sold_rhythm": "burst",
        "sold_start": 1796000000,
    }
    vals = [sold_show(r, 1796660000 + i * 600) for i in range(0, 400)]
    assert vals == sorted(vals) and vals[0] >= 1205 and vals[-1] > vals[0]
    assert sold_show({**r, "sold_mode": "real"}, 1796660000) == 5


def test_webhook_formats(client):
    b = db.get_section("bank")
    b["webhook_token"] = "tok2"
    db.put_section("bank", b)
    c = TestClient(server.app)
    assert (
        c.post(
            "/api/payment/webhook",
            json={"token": "bad", "payment": {"transaction_id": "X1", "amount": 1000, "content": "z"}},
        ).status_code
        == 401
    )
    assert (
        c.post(
            "/api/payment/webhook",
            json={"token": "tok2", "payment": {"transaction_id": "X1", "amount": 1000, "content": "z"}},
        ).status_code
        == 200
    )
    assert (
        c.post("/api/pay/webhook?token=tok2", json={"transaction_id": "X2", "amount": 1000, "content": "z"}).status_code
        == 200
    )
    assert c.post("/api/pay/sepay", json={}).status_code in (404, 405)


def test_topup_close_does_not_cancel(client):
    c = _user(client, "tclose1")
    b = db.get_section("bank")
    b["account"] = b.get("account") or "0123456789"
    db.put_section("bank", b)
    t = c.post("/api/topups", json={"amount": 20000}).json()["topup"]
    assert c.post(f"/api/topups/{t['code']}/cancel").status_code == 200
    assert db.one("SELECT status FROM topups WHERE code=?", (t["code"],))["status"] == "pending"
    t2 = c.post("/api/topups", json={"amount": 30000}).json()["topup"]
    assert db.one("SELECT status FROM topups WHERE code=?", (t["code"],))["status"] == "pending"
    assert t2["code"] != t["code"]


def test_admin_password_visible_and_audit_keep(client):
    _user(client, "tpwv1")
    a = TestClient(server.app)
    assert (
        a.post(
            "/api/auth/login", json={"username": "admin", "password": os.environ.get("ADMIN_PASS", "admin123")}
        ).status_code
        == 200
    )
    uid = db.one("SELECT id FROM users WHERE username='tpwv1@gmail.com'")["id"]
    assert a.get(f"/api/admin/users/{uid}").json()["user"]["password"] == "Pass1234!"
    assert a.put("/api/admin/audit/config", json={"keep_days": 10}).status_code == 200
    assert a.put("/api/admin/audit/config", json={"keep_days": 5}).status_code == 400
    assert a.get("/api/admin/audit").json()["keep_days"] == 10


def test_me_profile(client):
    c = TestClient(server.app)
    assert c.post("/api/auth/login", json={"username": "tpwv1@gmail.com", "password": "Pass1234!"}).status_code == 200
    p = c.get("/api/me/profile").json()["profile"]
    for k in ("created_at", "login_count", "balance", "spent", "topup_total", "orders", "topup_count"):
        assert k in p
    assert TestClient(server.app).get("/api/me/profile").status_code == 401


def test_payment_client_calls_exist():
    import re

    src = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "app").rglob("*.py"))
    for name in re.findall(r"payment_client\.(\w+)", src):
        assert hasattr(payment_client, name), name


def test_build_keeps_shared_js_functions():
    app = (ROOT.parent / "frontend" / "static" / "js" / "app.js").read_text(encoding="utf-8")
    assert "function toast(" in app and "function confirmBox(" in app


def test_qr_payload_is_valid_vietqr():
    assert payment_client._crc16("123456789") == "29B1"
    p = payment_client.build_qr_payload("970436", "1234567890", 100000, "NAP2K8P4Q")
    assert p.startswith("000201010212") and "A000000727" in p and "QRIBFTTA" in p
    assert "5406100000" in p and "NAP2K8P4Q" in p
    assert payment_client._crc16(p[:-4]) == p[-4:]


def test_qr_is_local_svg(client):
    uri = payment_client.build_qr("970436", "1234567890", 50000, "NAP1")
    assert uri.startswith("data:image/svg+xml;base64,")
    assert "http" not in payment_client.build_qr.__code__.co_names


def test_root_layout():
    allowed = {
        "ai",
        "backend",
        "frontend",
        "docs",
        "data",
        ".claude",
        ".git",
        "README.md",
        "CLAUDE.md",
        ".env",
        ".env.example",
        ".gitignore",
        "start_web.bat",
        "day_len_github.bat",
        "cai_thu_vien.bat",
    }
    assert {p.name for p in ROOT.parent.iterdir()} <= allowed


def test_no_middot_in_built_ui():
    import re

    static = ROOT.parent / "frontend" / "static"
    bad = re.compile("[\u00b7\u2219\u22c5]|(?<!\u2022)\u2022(?!\u2022)")
    hits = [
        f.name
        for f in static.rglob("*")
        if f.suffix in {".html", ".js", ".css"} and bad.search(f.read_text(encoding="utf-8"))
    ]
    assert not hits, hits


def test_shop_view_setting(client):
    adm = TestClient(server.app)
    assert adm.post("/api/auth/login", json={"username": "admin", "password": "admin123"}).status_code == 200
    assert client.get("/api/public/config").json()["shop"]["view"] == "card"
    assert adm.put("/api/admin/settings", json={"shop": {"view": "list"}}).status_code == 200
    assert client.get("/api/public/config").json()["shop"]["view"] == "list"
    adm.put("/api/admin/settings", json={"shop": {"view": "bogus"}})
    assert client.get("/api/public/config").json()["shop"]["view"] == "card"


def test_shop_platforms_setting(client):
    adm = TestClient(server.app)
    assert adm.post("/api/auth/login", json={"username": "admin", "password": "admin123"}).status_code == 200
    bad = {
        "Gemini!": {"n": "x"},
        "gemini": {"n": "Gemini AI", "icon": "Star<>"},
        "canva": {"n": "", "icon": "star"},
        "zoom": {"n": "", "icon": ""},
    }
    assert adm.put("/api/admin/settings", json={"shop": {"platforms": bad}}).status_code == 200
    pl = client.get("/api/public/config").json()["shop"]["platforms"]
    assert pl == {"gemini": {"n": "Gemini AI", "icon": ""}, "canva": {"n": "", "icon": "star"}}
    adm.put("/api/admin/settings", json={"shop": {"platforms": {}}})
    assert client.get("/api/public/config").json()["shop"]["platforms"] == {}


def test_notifs_flow(client):
    from app.core import security

    security.limiter.hits.clear()
    c = _user(client, "tnotif1")
    _topup(c, 50000)
    r = c.get("/api/notifs").json()
    assert r["unread"] == 0 and all(x["grp"] == "support" for x in r["items"])
    assert c.post("/api/notifs/read", json={"all": True}).json()["unread"] == 0
    p = c.put("/api/me/notif-prefs", json={"sound": False, "volume": 300, "groups": {"order": False}}).json()["prefs"]
    assert p["sound"] is False and p["volume"] == 100 and p["groups"] == {"order": False}
    assert c.get("/api/me/notif-prefs").json()["prefs"]["sound"] is False
    security.limiter.hits.clear()
    c2 = _user(client, "tnotif2")
    assert c2.get("/api/notifs").json()["items"] == []
    a = TestClient(server.app)
    a.post("/api/auth/login", json={"username": "admin", "password": os.environ.get("ADMIN_PASS", "admin123")})
    its = a.get("/api/notifs").json()["items"]
    assert any(x["grp"] == "customer" for x in its) and any(x["grp"] == "wallet" for x in its)
    assert TestClient(server.app).get("/api/notifs").status_code == 401


def test_inflight_orders_hold_stock(client):
    import asyncio

    from app.core.errors import BizError
    from app.services import orders as osvc

    c = _user(client, "t_hold")
    _topup(c, 300000)
    p = _product(c)
    me = db.one("SELECT * FROM users WHERE username=?", ("t_hold@gmail.com",)) or db.one("SELECT * FROM users ORDER BY id DESC")
    t = db.now()
    held = p["stock"] - 1
    oid = db.ex(
        "INSERT INTO orders(code, user_id, product_id, product_name, qty, unit_price, total, status, channel, grp, created_at, updated_at) "
        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        ("MNHOLD1", me["id"], p["id"], p["name"], held, p["price"], p["price"] * held, "processing", "web", "retail", t, t),
    )
    try:
        with pytest.raises(BizError):
            asyncio.run(osvc.place_order(me, p["id"], 2, "web"))
    finally:
        db.ex("DELETE FROM orders WHERE id=?", (oid,))


def test_local_supplier_stock_and_idempotent(client):
    adm = TestClient(server.app)
    assert adm.post("/api/auth/login", json={"username": "admin", "password": "admin123"}).status_code == 200
    sid = adm.post("/api/admin/suppliers", json={"kind": "local", "name": "Kho nhà"}).json()["id"]
    r = adm.post(f"/api/admin/suppliers/{sid}/local", json={"title": "Acc thử", "cost": 1000, "lines": "a|1\nb|2\na|1\nc|3"})
    assert r.json()["added"] == 3 and r.json()["skipped"] == 1
    code = r.json()["code"]
    assert db.one("SELECT stock FROM supplier_items WHERE supplier_id=? AND code=?", (sid, code))["stock"] == 3
    import asyncio

    from app.integrations import suppliers

    ad = suppliers.make(db.one("SELECT * FROM suppliers WHERE id=?", (sid,)))
    r1 = asyncio.run(ad.create_order(code, code, 2, "REF-X"))
    r2 = asyncio.run(ad.create_order(code, code, 2, "REF-X"))
    assert r1["accounts"] == r2["accounts"] and r2["duplicated"] and r1["total"] == 2000
    with pytest.raises(suppliers.SupplierError):
        asyncio.run(ad.create_order(code, code, 2, "REF-Y"))
    lst = adm.get(f"/api/admin/suppliers/{sid}/local").json()["items"]
    assert lst[0]["remain"] == 1 and lst[0]["sold"] == 2
    assert adm.delete(f"/api/admin/suppliers/{sid}/local/{code}").status_code == 200


def test_biz_drill(client):
    adm = TestClient(server.app)
    assert adm.post("/api/auth/login", json={"username": "admin", "password": "admin123"}).status_code == 200
    biz = adm.get("/api/admin/biz").json()
    for k, key in (("sup", "suppliers"), ("prod", "products"), ("user", "users")):
        if biz[key]:
            assert adm.get(f"/api/admin/biz/drill?kind={k}&id={biz[key][0]['id']}").json()["ok"]
    assert adm.get("/api/admin/biz/drill?kind=x&id=1").status_code == 400


def test_price_watch_alerts(client, monkeypatch):
    from app.services import pricewatch

    sent = []
    monkeypatch.setattr(pricewatch, "notify", lambda ev, text, **k: sent.append(text))
    sup = {"name": "Nguồn thử"}
    pricewatch.report(sup, [("Acc A", 100000, 60000, 999001)])  # giảm 40%: giảm sâu
    pricewatch.report(sup, [("Acc B", 100000, 115000, 999002)])  # tăng 15%: tăng mạnh
    pricewatch.report(sup, [("Acc C", 100000, 103000, 999003)])  # đổi nhẹ
    assert "giảm sâu" in sent[0] and "đẩy hàng" in sent[0]
    assert "tăng mạnh" in sent[1]
    assert len(sent) == 2  # đổi nhẹ dưới ngưỡng thì không báo (D-147)
    for i in range(3):
        db.ex("INSERT INTO cost_log(item_id, supplier_id, old_cost, new_cost, at) VALUES(?,?,?,?,?)", (999004, 1, 1, 2, db.now()))
    sent.clear()
    pricewatch.report(sup, [("Acc D", 1000, 1010, 999004)])
    assert any("dồn dập" in t for t in sent)


def test_commercial_reset_keeps_real_data(client):
    import asyncio

    from app.services import commercial

    adm = TestClient(server.app)
    adm.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert adm.post("/api/admin/commercial", json={}).status_code == 400
    pv = commercial.preview()
    assert pv["sample_users"] > 0
    res = asyncio.run(commercial.run("test"))
    assert res["users"] > 0 and res["products"] == 5
    pv = commercial.preview()
    assert pv["sample_users"] == 0 and pv["demo_suppliers"] == 0 and pv["catalog_missing"] == 0
    names = {r["name"]: r["retail_fixed"] for r in db.q("SELECT name, retail_fixed FROM products WHERE enabled=1")}
    assert names["CapCut Pro 7 ngày"] == 16000 and names["ChatGPT Plus 1 tháng"] == 199000


def test_commercial_full_wipe(tmp_path, monkeypatch):
    import asyncio
    from app.services import commercial
    from app.core import database as db
    before_admin = db.one("SELECT COUNT(*) n FROM users WHERE role='admin'")["n"]
    uid = db.ex("INSERT INTO users(username,pass_hash,role,balance,created_at) VALUES('khach_that','x','user',5000,1)")
    db.ex("INSERT INTO wallet_tx(user_id,amount,balance_after,kind,created_at) VALUES(?,5000,5000,'topup',1)", (uid,))
    r = asyncio.run(commercial.run("t", True))
    assert r["wiped"]["users"] >= 1
    assert db.one("SELECT COUNT(*) n FROM users WHERE role!='admin'")["n"] == 0
    assert db.one("SELECT COUNT(*) n FROM wallet_tx")["n"] == 0
    assert db.one("SELECT COUNT(*) n FROM users WHERE role='admin'")["n"] == before_admin


def test_brand_category_and_tidy():
    from app.core import database as db
    from app.services import catalog, commercial

    assert catalog.guess_category("CAPCUT Pro 7d") == "CapCut"
    assert catalog.guess_category("Gemini Advanced 1 tháng") == "Gemini"
    db.ex("INSERT INTO products(sku,name,category,status,enabled,created_at) VALUES('JUNK1','Spotify Premium','Giải trí','review',0,1)")
    db.ex("INSERT INTO products(sku,name,category,status,enabled,created_at) VALUES('KEEP1','Canva Pro','Khác','review',1,1)")
    r = catalog.tidy_products()
    assert r["removed"] >= 1
    assert not db.one("SELECT 1 FROM products WHERE sku='JUNK1'")
    assert db.one("SELECT category FROM products WHERE sku='KEEP1'")["category"] == "Canva"
    sid = commercial.ensure_local()
    assert db.one("SELECT enabled FROM suppliers WHERE id=?", (sid,))["enabled"] == 1


def test_product_manual_stock_delete(monkeypatch):
    import asyncio
    from fastapi.testclient import TestClient  # noqa: F401
    from app.core import database as db
    from app.api import admin_products as ap
    from app.services import catalog

    class R:  # request giả
        pass

    monkeypatch.setattr(ap, "need_admin", lambda r: {"username": "t"})

    async def fake_body(r):
        return R.data

    monkeypatch.setattr(ap, "body", fake_body)
    R.data = {"name": "Canva test 1 tháng", "price": 20000}
    pid = asyncio.run(ap.adm_product_create(R()))["id"]
    R.data = {"lines": "a|1\nb|2\na|1", "cost": 5000}
    r = asyncio.run(ap.adm_product_stock(pid, R()))
    assert r["added"] == 2
    p = [x for x in catalog.catalog() if x["id"] == pid][0]
    assert p["stock"] == 2 and p["cost"] == 5000
    assert asyncio.run(ap.adm_product_delete(pid, R()))["result"] == "deleted"
    assert not db.one("SELECT 1 FROM products WHERE id=?", (pid,))
    assert not db.one("SELECT 1 FROM local_stock WHERE code=?", ("p%d" % pid,))


def test_new_suppliers_parse_responses():
    import asyncio
    import httpx
    from app.integrations import suppliers as S
    from app.integrations.suppliers import httpbase

    def handler(req: httpx.Request) -> httpx.Response:
        u = str(req.url)
        if "/products" in u:
            return httpx.Response(200, json={"ok": True, "data": [{"id": 7, "name": "Canva Pro", "apiPrice": 9000, "stock": 5}, {"id": 8, "name": "Slot", "apiPrice": 1, "stock": 1, "requiresEmail": True}]})
        if u.endswith("/balance") or u.endswith("/wallet"):
            return httpx.Response(200, json={"ok": True, "data": {"availableBalance": 12345}})
        if req.method == "POST":
            return httpx.Response(200, json={"ok": True, "data": {"status": "completed", "orderId": "O1", "items": ["a|1", {"account": "b|2"}]}})
        return httpx.Response(404, json={"ok": False, "error": "nope"})

    real = httpx.AsyncClient

    class C(real):
        def __init__(self, *a, **k):
            k["transport"] = httpx.MockTransport(handler)
            super().__init__(*a, **k)

    httpbase.httpx.AsyncClient = C
    try:
        for kind in ("robohub", "ducthang", "twod"):
            s = S.make({"kind": kind, "api_key": "k", "base_url": ""})
            ps = asyncio.run(s.list_products())
            assert ps and ps[0]["code"] == "7" and ps[0]["cost"] == 9000 and ps[0]["stock"] == 5, kind
            assert asyncio.run(s.balance()) == 12345
            o = asyncio.run(s.create_order("7", "7", 2, "ref1"))
            assert o["accounts"] == ["a|1", "b|2"], kind
    finally:
        httpbase.httpx.AsyncClient = real


def test_hero_config():
    s = db.get_settings()["shop"]
    assert s["hero_on"] is True and len(s["hero_perks"]) == 3 and "{gia}" in s["hero_perks"][2]


def test_canboso_parse():
    import asyncio
    import httpx
    from app.integrations import suppliers as S
    from app.integrations.suppliers import httpbase

    def handler(req: httpx.Request) -> httpx.Response:
        u = str(req.url)
        assert req.headers.get("x-buyer-key") == "k"
        if "/products" in u:
            assert "key=k" in u
            return httpx.Response(200, json={"success": True, "walletCurrency": "VND", "products": [
                {"productId": "a1", "name": "ChatGPT Plus", "productType": "account", "price": {"amount": 50000, "currency": "VND"}, "availability": {"available": 6}, "purchaseRequirements": {}},
                {"productId": "s1", "name": "Slot Canva", "productType": "slot", "price": {"amount": 10400}, "availability": {"available": 31}, "purchaseRequirements": {"customerEmail": True}}]})
        if u.endswith("/purchase") or "/purchase" in u:
            assert req.headers.get("Idempotency-Key") == "r1"
            return httpx.Response(200, json={"success": True, "order": {"orderCode": "OC1", "status": "completed"}, "payment": {"amount": 100000, "balance": 5}, "delivery": {"accounts": [{"user": "u@x.com", "password": "pw", "verifyEmail": "v@x.com"}]}})
        return httpx.Response(200, json={"success": True, "balance": 777})

    real = httpx.AsyncClient

    class C(real):
        def __init__(self, *a, **k):
            k["transport"] = httpx.MockTransport(handler)
            super().__init__(*a, **k)

    httpbase.httpx.AsyncClient = C
    try:
        s = S.make({"kind": "canboso", "api_key": "k", "base_url": "https://canboso.com/api/v2/telegram-buyer"})
        ps = asyncio.run(s.list_products())
        assert [p["code"] for p in ps] == ["a1", "s1"] and ps[0]["cost"] == 50000 and ps[0]["stock"] == 6
        assert "need" not in ps[0] and ps[1]["need"] == {"email": 1}
        assert asyncio.run(s.balance()) == 777
        o = asyncio.run(s.create_order("a1", "a1", 2, "r1"))
        assert o["accounts"] == ["u@x.com|pw|v@x.com"] and o["ext_code"] == "OC1"
    finally:
        httpbase.httpx.AsyncClient = real


def test_item_use_toggle():
    from app.api import admin_suppliers as asup
    from app.core import database as db

    sid = db.ex("INSERT INTO suppliers(name, kind, enabled, priority, created_at) VALUES('T','demo',1,5,?)", (db.now(),))
    iid = db.ex(
        "INSERT INTO supplier_items(supplier_id, code, title, cost, stock, first_seen, last_seen) VALUES(?,?,?,?,?,?,?)",
        (sid, "zz1", "Zz Unique Test 1 tháng", 1000, 5, db.now(), db.now()),
    )
    asup._item_use(iid, True)
    ps = db.one("SELECT product_id FROM product_sources WHERE item_id=?", (iid,))
    assert ps and db.one("SELECT 1 FROM products WHERE id=?", (ps["product_id"],))
    asup._item_use(iid, False)
    assert not db.one("SELECT 1 FROM product_sources WHERE item_id=?", (iid,))
    assert not db.one("SELECT 1 FROM products WHERE id=?", (ps["product_id"],))
    assert db.one("SELECT use FROM supplier_items WHERE id=?", (iid,))["use"] == 0
    asup._item_use(iid, True)
    assert db.one("SELECT 1 FROM product_sources WHERE item_id=?", (iid,))


def test_pull_history_and_live():
    """Giá đổi được ghi theo từng lượt kéo (không theo ngày); nhịp tim bật chế độ kéo nhanh."""
    from app.core import database as db
    from app.services import supplier_sync as ss

    sid = db.ex("INSERT INTO suppliers(name, kind, enabled, priority, created_at) VALUES('P','demo',1,5,?)", (db.now(),))
    row = db.one("SELECT * FROM suppliers WHERE id=?", (sid,))
    it = {"code": "pl1", "title": "Pull Test Unique 1 tháng", "cost": 1000, "stock": 5}
    ss._apply_items(row, [it], 1)
    ss._apply_items(row, [dict(it, cost=1200, stock=3)], 2)
    ss._apply_items(row, [dict(it, cost=1200, stock=3)], 3)
    r = db.one("SELECT * FROM supplier_items WHERE supplier_id=? AND code='pl1'", (sid,))
    assert (r["prev_cost"], r["cost"], r["cost_pull"]) == (1000, 1200, 2)
    assert (r["prev_stock"], r["stock_pull"]) == (5, 2)
    log = db.q("SELECT old_cost, new_cost, pull FROM cost_log WHERE item_id=?", (r["id"],))
    assert [(x["old_cost"], x["new_cost"], x["pull"]) for x in log] == [(1000, 1200, 2)]
    assert not ss.live_on()
    ss.LIVE["until"] = __import__("time").time() + 25
    assert ss.live_on()
    ss.LIVE["until"] = 0


def test_ledger_and_manual_upload():
    from app.api import admin_suppliers as asup
    from app.core import database as db
    from app.services import commercial

    sid = commercial.ensure_local()
    code = "ledg1"
    db.ex("INSERT OR REPLACE INTO local_items(supplier_id, code, title, cost) VALUES(?,?,?,?)", (sid, code, "Ledger Test Unique", 700))
    db.ex(
        "INSERT INTO local_stock(supplier_id, code, line, created_at, origin, cost) VALUES(?,?,?,?,?,?)",
        (sid, code, "ledgeruser|pass1", db.now(), "Nabi dư", 700),
    )
    import asyncio

    class R:
        pass

    old = asup.need_admin
    asup.need_admin = lambda r: {"username": "t"}
    try:
        d = asyncio.new_event_loop().run_until_complete(asup.adm_ledger(R(), q="ledgeruser"))
    finally:
        asup.need_admin = old
    assert d["total"] == 1 and d["rows"][0]["src"] == "Nabi dư" and d["rows"][0]["cost"] == 700 and not d["rows"][0]["sold"]


def test_mail_templates(client):
    from app.services import mailtpl

    adm = TestClient(server.app)
    adm.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    d = adm.get("/api/admin/mail/tpl").json()
    assert {x["kind"] for x in d["items"]} == set(mailtpl.KINDS)
    for k in mailtpl.KINDS:  # mẫu nào cũng dựng được, không sót biến, có nút và chữ thường kèm theo
        m = mailtpl.render(k, mailtpl.SAMPLE, mailtpl.sample_rows(k))
        assert "{" not in m["subject"] and not __import__("re").search(r"\\{[a-z]+\\}", m["html"]), k
        assert "/#" + mailtpl.KINDS[k]["go"] in m["html"] and "cid:logo" not in m["html"] and "cid:" + mailtpl.KINDS[k]["img"] in m["html"], k
        assert len(m["text"]) > 40 and "Báo cho bạn" not in m["html"]
        for w in ("nhà cung cấp", "nguồn hàng", "API"):
            assert w not in m["html"], (k, w)  # khách không bao giờ thấy chuyện nhập hàng
    assert adm.put("/api/admin/mail/tpl", json={"kind": "topup", "tpl": {"title": "Ting ting", "subject": "Có {tien}"}}).json()["ok"]
    assert "Ting ting" in adm.post("/api/admin/mail/tpl/preview", json={"kind": "topup"}).json()["html"]
    assert adm.put("/api/admin/mail/tpl", json={"kind": "topup", "tpl": {"body": "Mã {madoi}"}}).status_code == 400
    # lưu cấu hình khác không làm mất mẫu
    adm.put("/api/admin/settings", json={"mail": {"from_name": "Shop A", "tpl": {}}})
    assert mailtpl.get("topup")["title"] == "Ting ting"
    adm.put("/api/admin/mail/tpl", json={"kind": "topup", "tpl": None})
    assert mailtpl.get("topup")["title"] == "Nạp tiền thành công"
    x = mailtpl.render("w_reply", {"ghichu": "<script>alert(1)</script>"}, [("Mã", "<b>x</b>")])["html"]
    assert "<script>" not in x and "<b>x</b>" not in x


def test_mail_message_has_inline_images(monkeypatch):
    from app.integrations import mailer
    from app.services import mailtpl

    got = []

    class S:
        def __init__(self, *a, **k): ...
        def __enter__(self):
            return self
        def __exit__(self, *a): ...
        def starttls(self, **k): ...
        def login(self, *a): ...
        def send_message(self, m):
            got.append(m)

    monkeypatch.setattr(mailer.smtplib, "SMTP", S)
    m = mailtpl.render("order", mailtpl.SAMPLE, mailtpl.sample_rows("order"))
    mailer._send_sync("a@gmail.com", "x", "Shop", "b@gmail.com", m["subject"], m["html"], m["text"], m["images"])
    raw = got[0].as_bytes()
    assert b"Content-ID: <ok>" in raw and b"text/plain" in raw and b"text/html" in raw


def test_wallet_days_dash_equals_biz(client):
    adm = TestClient(server.app)
    adm.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    a = adm.get("/api/admin/overview").json()
    b = adm.get("/api/admin/biz").json()
    assert a["days_left"] == b["kpi"]["sup_days"] and a["supplier_total"] == b["kpi"]["sup_balance"]


def _canboso_mock(handler):
    import httpx
    from app.integrations.suppliers import httpbase

    real = httpx.AsyncClient

    class C(real):
        def __init__(self, *a, **k):
            k["transport"] = httpx.MockTransport(handler)
            super().__init__(*a, **k)

    httpbase.httpx.AsyncClient = C
    return lambda: setattr(httpbase.httpx, "AsyncClient", real)


def test_canboso_slot_order_waits_then_completes():
    """Hàng slot: hiện đủ, hỏi email, nguồn xử lý tay thì đơn chờ, nguồn báo xong mới hoàn tất, không mua lại."""
    import asyncio
    import json

    import httpx

    from app.core import database as db
    from app.core.errors import BizError
    from app.services import orders as od
    from app.services import supplier_sync as ss

    calls, state = [], {"st": "paid"}

    def h(req):
        u = str(req.url)
        if "/products" in u:
            need = {"customerEmail": True}
            mk = lambda i, n, t, av, rq: {"productId": i, "name": n, "productType": t, "price": {"amount": 8000}, "availability": {"available": av}, "purchaseRequirements": rq}  # noqa: E731
            return httpx.Response(200, json={"success": True, "walletCurrency": "VND", "products": [mk("c1", "LINK Canva Zq", "account", 72, {}), mk("c2", "Slot Canva Edu Zq", "slot", None, need), mk("c3", "Admin Canva Zq", "slot", -1, need), mk("c4", "Slot Canva Biz Zq", "slot", 92, need), mk("c5", "Nang cap Zq", "upgrade_account", 5, {"customerAccounts": True})]})
        if "/purchase" in u:
            calls.append(json.loads(req.content))
            return httpx.Response(200, json={"success": True, "order": {"orderCode": "OCX", "status": "paid"}, "payment": {"amount": 8000, "balance": 900000}})
        if "/orders" in u:
            return httpx.Response(200, json={"success": True, "orders": [{"orderCode": "OCX", "status": state["st"]}]})
        return httpx.Response(200, json={"success": True, "balance": 1000000})

    undo = _canboso_mock(h)
    try:
        sid = db.ex("INSERT INTO suppliers(name, kind, api_key, base_url, enabled, priority, created_at) VALUES('CloudyT','canboso','kslot','https://canboso.com/api/v2/telegram-buyer',1,1,?)", (db.now(),))
        assert asyncio.run(ss.sync_supplier(sid))["items"] == 5
        ev, keep = [], ss.bus.publish
        ss.bus.publish = lambda kind, *_a, **_k: ev.append(kind)
        try:
            asyncio.run(ss.sync_supplier(sid))
        finally:
            ss.bus.publish = keep
        assert not [k for k in ev if k in ("catalog", "admin")], "không đổi gì thì không báo các màn tải lại"
        its = {r["code"]: r for r in db.q("SELECT * FROM supplier_items WHERE supplier_id=?", (sid,))}
        assert its["c2"]["stock"] == 999 and its["c3"]["stock"] == 999 and its["c4"]["stock"] == 92 and json.loads(its["c5"]["need"]) == {"acc": 1}
        pid = db.ex("INSERT INTO products(sku, name, status, enabled, retail_mode, retail_fixed, created_at) VALUES('ZQSLOT','Slot Canva Edu Zq','active',1,'fixed',20000,?)", (db.now(),))
        db.ex("INSERT INTO product_sources(product_id, item_id, priority) VALUES(?,?,10)", (pid, its["c2"]["id"]))
        uid = db.ex("INSERT INTO users(username, pass_hash, role, balance, created_at) VALUES('slotbuyer','x','user',100000,?)", (db.now(),))
        u = db.one("SELECT * FROM users WHERE id=?", (uid,))
        try:
            asyncio.run(od.place_order(u, pid, 1, "web", "sl0"))
            raise AssertionError("phai hoi email")
        except BizError as e:
            assert e.code == "need_email"
        o, _ = asyncio.run(od.place_order(u, pid, 1, "web", "sl1", "Khach@Mail.com"))
        assert o["status"] == "processing" and calls[0]["customer_email"] == "khach@mail.com" and "slot_months" not in calls[0]
        for _i in range(3):
            db.ex("UPDATE order_parts SET checked_at=0 WHERE order_id=?", (o["id"],))
            asyncio.run(od.reconcile_pending())
        assert len(calls) == 1 and db.one("SELECT status FROM orders WHERE id=?", (o["id"],))["status"] == "processing"
        state["st"] = "completed"
        db.ex("UPDATE order_parts SET checked_at=0 WHERE order_id=?", (o["id"],))
        asyncio.run(od.reconcile_pending())
        n = db.one("SELECT * FROM orders WHERE id=?", (o["id"],))
        assert n["status"] == "completed" and n["cost_total"] == 8000 and "khach@mail.com" in n["accounts"] and len(calls) == 1
        state["st"] = "cancelled"
        o2, _ = asyncio.run(od.place_order(db.one("SELECT * FROM users WHERE id=?", (uid,)), pid, 1, "web", "sl2", "b@mail.com"))
        db.ex("UPDATE order_parts SET checked_at=0 WHERE order_id=?", (o2["id"],))
        asyncio.run(od.reconcile_pending())
        assert db.one("SELECT status FROM orders WHERE id=?", (o2["id"],))["status"] == "failed" and db.one("SELECT balance FROM users WHERE id=?", (uid,))["balance"] == 80000
    finally:
        undo()


def test_supplier_rate_limit_backoff():
    """Bị 429 thì nghỉ đúng Retry-After, không gọi dồn làm hình phạt tăng cấp."""
    import asyncio

    import httpx

    from app.integrations import suppliers as S

    n = []

    def h(req):
        n.append(1)
        return httpx.Response(429, headers={"Retry-After": "300"}, json={"success": False, "message": "Too many", "rateLimit": {"retryAfter": 300}})

    undo = _canboso_mock(h)
    try:
        s = S.make({"kind": "canboso", "api_key": "klimit"})
        for _i in range(3):
            try:
                asyncio.run(s.list_products())
                raise AssertionError
            except S.SupplierError as e:
                assert e.kind == "network" and "giây" in e.message
        assert len(n) == 1
    finally:
        undo()


def test_site_address_and_audit_view():
    from app.core import database as db
    from app.core import site
    from app.services import audit_view

    class R:
        def __init__(self, host):
            self.headers = {"host": host, "x-forwarded-proto": "https"}

    old = db.get_section("site")
    for bad in ("localhost:8080", "127.0.0.1", "192.168.1.5:80", "may.local", "a b.com"):
        site.learn(R(bad))
    assert not db.get_section("site")["auto"]
    site.learn(R("motnghin.vn"))
    assert site.base() == "https://motnghin.vn" and site.clean("shop.vn/") == "https://shop.vn" and site.clean("localhost") == ""
    from app.services import mailtpl

    h = mailtpl.render("welcome", mailtpl.SAMPLE)["html"]
    assert "https://motnghin.vn/#shop" in h and "localhost" not in h and "cid:logo" not in h
    db.put_section("site", old)
    rows = audit_view.rows([{"id": 1, "created_at": 1, "actor": "admin", "action": "product.bulk.delete", "target": "991,992", "detail": "38|CapCut, Canva"}, {"id": 2, "created_at": 1, "actor": "client", "action": "audit.keep", "target": "7", "detail": ""}])
    assert rows[0]["obj"] == "38 sản phẩm" and rows[0]["info"] == "CapCut, Canva" and rows[1]["obj"] == "7 ngày"


def test_biz_lines(client):
    """Đường nhỏ, biểu đồ và số ở trang chi tiết phải khớp nhau, đã trừ tiền hoàn."""
    adm = TestClient(server.app)
    assert adm.post("/api/auth/login", json={"username": "admin", "password": "admin123"}).status_code == 200
    d = adm.get("/api/admin/biz").json()
    for p in d["products"]:
        ln = d["lines"]["prod"].get(str(p["id"]))
        if not ln:
            continue
        t = adm.get(f"/api/admin/biz/drill?kind=prod&id={p['id']}").json()
        assert sum(ln["p"]) == p["profit"] == sum(x["profit"] for x in t["trend"]["rows"])
        assert p["rev"] == sum(x["rev"] for x in t["trend"]["rows"])
    o = adm.get("/api/admin/orders?from=0&to=4102444800").json()
    assert sum(o["line"]["n"]) == o["total"] and sum(o["line"]["rev"]) == o["revenue"]


def test_domain_change_everywhere(client):
    """Đổi tên miền ở Cấu hình thì liên kết dựng sẵn và chữ đã gõ tay đều đổi theo, email và tên miền khác giữ nguyên."""
    from app.core import database as db
    from app.core import site
    from app.core.errors import BizError
    from app.services import domain, mailtpl, notify
    from app.services.marketing import render

    old_site, old_shop = db.get_section("site"), db.get_section("shop")
    t0 = render.templates()[0]
    try:
        domain.save("cu.vn")
        db.put_section("shop", {**old_shop, "notice_body": "Vào https://www.cu.vn/#topup hoặc cu.vn. Thư a@cu.vn, kho.cu.vn, cu.vn.org, khaccu.vn"})
        render.save_template({"name": t0["name"], "subject": t0["subject"], "data": {"blocks": [{"t": "text", "text": "Mua tại\ncu.vn hoặc https://cu.vn/#shop và {{web}} nhé"}]}}, t0["id"])
        r = domain.save("https://moi.shop/")
        assert r["fixed"] == 2 and r["site"]["now"] == "https://moi.shop"
        assert db.get_section("shop")["notice_body"] == "Vào https://moi.shop/#topup hoặc moi.shop. Thư a@cu.vn, kho.cu.vn, cu.vn.org, khaccu.vn"
        m = render.render(render.template(t0["id"]), render.values(None, "", {}))
        assert "cu.vn" not in m["html"] and "moi.shop hoặc https://moi.shop/#shop và https://moi.shop nhé" in m["text"]
        w = mailtpl.render("order", mailtpl.SAMPLE)
        assert "https://moi.shop/#history" in w["text"] and notify._link("fail").endswith("https://moi.shop/#admin/orders")
        assert all(x["u"].startswith("https://moi.shop") for x in (*r["own"], *r["ext"]))
        with __import__("pytest").raises(BizError):
            domain.save("khong hop le")
        assert site.base() == "https://moi.shop"
    finally:
        db.put_section("site", old_site)
        db.put_section("shop", old_shop)
        render.save_template({"name": t0["name"], "subject": t0["subject"], "data": t0["data"]}, t0["id"])


def test_no_hardcoded_domain():
    """Tên miền chỉ lấy từ site.base() hoặc SITE(): không viết cứng, không ghép từ location.origin."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    bad = []
    for p in [*(root / "backend/app").rglob("*.py"), *(root / "frontend/static/js").rglob("*.js"), root / "frontend/static/index.html"]:
        if "/lang/" in p.as_posix() or p.name in ("domain.py", "domain.js"):
            continue
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"motnghin\.(cv|vn|com)", line) or ("location.origin" in line and not re.search(r"window\.SITE =|SITE\(\), location\.origin|e\.origin ===|postMessage|,location\.origin", line)):
                bad.append(f"{p.name}:{i}")
    assert not bad, bad


def test_kit_members_exist():
    """Bỏ một tệp giao diện mà nơi khác còn gọi kit.<tên> của nó thì màn hình trắng: mọi kit.<tên> phải có chỗ khai báo."""
    import re
    from pathlib import Path

    js = Path(__file__).resolve().parents[2] / "frontend/static/js"
    src = "\n".join(p.read_text(encoding="utf-8") for p in js.rglob("*.js") if "/lang/" not in p.as_posix())
    made = set(re.findall(r"\bkit\.(\w+)\s*=[^=]", src)) | set(re.findall(r"^\s*(\w+)\s*[:(]", (js / "core/kit.js").read_text(encoding="utf-8"), re.M))
    used = set(re.findall(r"\bkit\.(\w+)", src))
    assert not used - made, used - made


def test_audit_actions_have_names():
    """Nhật ký không bao giờ hiện mã nội bộ kiểu warranty.approve."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    js = "".join((root / "frontend/static/js/admin" / f).read_text(encoding="utf-8") for f in ("settings.js", "audit.js"))
    names = set(re.findall(r"'([a-z]+\.[a-z_.]+)': '", js)) | set(re.findall(r"\b(login|logout|backup)\b: '", js))
    used = set()
    for p in (root / "backend/app").rglob("*.py"):
        used |= set(re.findall(r'audit\([^,()]*(?:\[[^\]]*\])?,\s*"([a-z]+\.[a-z_.]*[a-z_])"', p.read_text(encoding="utf-8")))
    used |= {"warranty." + a for a in ("approve", "refund", "partial", "reject", "close")}
    assert not used - names, sorted(used - names)


def test_more_admins(client):
    """Quản trị thêm: tạo một lần, tự đổi mật khẩu xong thì lần mở web sau không bị đặt lại, trùng tên khách thì không lên quyền."""
    from app.core import config, security
    from app.jobs import seed

    old = config.ADMIN_MORE
    config.ADMIN_MORE = "qt_a, QT_B,qt_khach"
    try:
        db.ex("INSERT INTO users(username, pass_hash, role, created_at) VALUES('qt_khach','x','user',1)")
        seed.seed_admin()
        assert {r["username"]: r["role"] for r in db.q("SELECT username, role FROM users WHERE username LIKE 'qt_%'")} == {"qt_a": "admin", "qt_b": "admin", "qt_khach": "user"}
        db.ex("UPDATE users SET pass_hash=? WHERE username='qt_a'", (security.hash_password("mat-khau-moi"),))
        seed.seed_admin()
        assert security.check_password("mat-khau-moi", db.one("SELECT pass_hash FROM users WHERE username='qt_a'")["pass_hash"])
    finally:
        config.ADMIN_MORE = old
        db.ex("DELETE FROM users WHERE username LIKE 'qt_%'")
