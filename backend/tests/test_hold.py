"""Khách mua nhiều hơn số tiền trong ví nguồn: giữ đơn, báo nạp, tự giao nốt, quá giờ tự hoàn (D-191). Canboso nhiều bot (D-192)."""

import asyncio
import itertools
import json

import httpx
import pytest
from fastapi.testclient import TestClient
from test_core import _canboso_mock, _user, client  # noqa: F401
from test_partner import _adm, _calm  # noqa: F401

import server
from app.api import public
from app.core import database as db
from app.integrations import suppliers as S
from app.integrations.suppliers import httpbase
from app.services import orders as od

_n = itertools.count(1)


@pytest.fixture
def shop(client, monkeypatch):  # noqa: F811
    """Một nguồn giá 10.000đ còn 50 cái, ví đủ đúng một cái; khách có 500.000đ."""
    k = next(_n)
    ops = db.get_section("ops")
    db.put_section("ops", {**ops, "short": "wait", "hold_min": 120})
    sid = db.ex("INSERT INTO suppliers(name, kind, enabled, priority, balance, status, last_sync, poll_sec, created_at) VALUES(?,'trial',1,1,10000,'ok',?,99999,?)", (f"Ví cạn {k}", db.now(), db.now()))
    iid = db.ex("INSERT INTO supplier_items(supplier_id, code, ext_id, title, cost, stock, present, first_seen, last_seen) VALUES(?,?,?,?,10000,50,1,?,?)", (sid, "OK-H", "OK-H", f"Hàng chờ {k}", db.now(), db.now()))
    pid = db.ex("INSERT INTO products(sku, name, status, enabled, retail_mode, retail_fixed, warranty_days, max_qty, created_at) VALUES(?,?,'active',1,'fixed',20000,30,20,?)", (f"HOLD{k}", f"Hàng chờ {k}", db.now()))
    db.ex("INSERT INTO product_sources(product_id, item_id, priority) VALUES(?,?,1)", (pid, iid))
    c = _user(client, f"t_hold{k}")
    uid = db.one("SELECT MAX(id) i FROM users")["i"]
    db.ex("UPDATE users SET balance=500000 WHERE id=?", (uid,))
    sent = []
    monkeypatch.setattr(od, "alert", lambda t, s, **kw: sent.append(t))
    yield {"c": c, "sid": sid, "pid": pid, "uid": uid, "sent": sent}
    for q in ("local_stock WHERE code", "local_items WHERE code", "supplier_items WHERE code"):
        db.ex(f"DELETE FROM {q}=?", (f"p{pid}",))
    ids = [x["id"] for x in db.q("SELECT id FROM orders WHERE product_id=?", (pid,))]
    for i in ids:
        for t in ("order_parts", "order_events", "sup_ledger"):
            db.ex(f"DELETE FROM {t} WHERE order_id=?", (i,))
    for q, v in (("orders WHERE product_id", pid), ("product_sources WHERE product_id", pid), ("products WHERE id", pid), ("supplier_items WHERE supplier_id", sid), ("sup_ledger WHERE supplier_id", sid), ("suppliers WHERE id", sid), ("wallet_tx WHERE user_id", uid), ("sessions WHERE user_id", uid), ("users WHERE id", uid)):
        db.ex(f"DELETE FROM {q}=?", (v,))
    db.put_section("ops", ops)
    public._PROD_CACHE["v"] = -1


def _buy(s, qty):
    r = s["c"].post("/api/orders", json={"product_id": s["pid"], "qty": qty, "client_ref": f"h{next(_n)}"})
    assert r.status_code == 200, r.text
    return r.json()["order"]


def _bal(s):
    return db.one("SELECT balance FROM users WHERE id=?", (s["uid"],))["balance"]


def _src(s, name, bal, cost, stock, kind="trial"):
    sid = db.ex("INSERT INTO suppliers(name, kind, enabled, priority, balance, status, last_sync, poll_sec, created_at) VALUES(?,?,1,5,?,'ok',?,99999,?)", (name, kind, bal, db.now(), db.now()))
    iid = db.ex("INSERT INTO supplier_items(supplier_id, code, ext_id, title, cost, stock, present, first_seen, last_seen) VALUES(?,?,'x','x',?,?,1,?,?)", (sid, f"OK-{name}", cost, stock, db.now(), db.now()))
    db.ex("INSERT INTO product_sources(product_id, item_id, priority) VALUES(?,?,5)", (s["pid"], iid))
    return sid


def _ord(code):
    return db.one("SELECT * FROM orders WHERE code=?", (code,))


def test_hold_all_or_nothing(shop):
    """Ví nguồn đủ 1, khách mua 10: không mua lẻ, không giao lẻ; nạp đủ mới mua một lần và giao đủ."""
    p = next(x for x in shop["c"].get("/api/products").json()["products"] if x["id"] == shop["pid"])
    assert p["stock"] == 50, "khách thấy đủ hàng đang có, không bị bó theo ví"
    o = _buy(shop, 10)
    assert o["status"] == "processing" and set(o["hold"]) == {"until"} and o["accounts"] == [] and o["delivered"] == 0
    assert len(shop["sent"]) == 1 and "90.000đ" in shop["sent"][0]
    n = lambda: db.one("SELECT COUNT(*) n FROM order_parts p JOIN orders o ON o.id=p.order_id WHERE o.code=?", (o["code"],))["n"]  # noqa: E731
    db.ex("UPDATE suppliers SET balance=35000 WHERE id=?", (shop["sid"],))
    for _ in range(3):
        asyncio.run(od.resume_holds())
    assert n() == 0 and len(shop["sent"]) == 1 and _ord(o["code"])["hold_need"] == 65000, "chưa đủ cả đơn thì chưa mua gì"
    db.ex("UPDATE suppliers SET balance=900000 WHERE id=?", (shop["sid"],))
    asyncio.run(od.resume_holds())
    v = _ord(o["code"])
    assert n() == 1 and v["status"] == "completed" and v["delivered"] == 10 and v["cost_total"] == 100000 and len(set(json.loads(v["accounts"]))) == 10
    assert _bal(shop) == 300000 and db.one("SELECT balance FROM suppliers WHERE id=?", (shop["sid"],))["balance"] == 800000


def test_three_sources_small_wallets(shop):
    """Ba nguồn đều nhiều hàng nhưng ví mỗi nơi chỉ đủ 1 đến 2 cái: mua 4 thì gom đủ từ ba nơi, mua 20 thì báo nạp một nơi và nêu nơi khác."""
    b, c = _src(shop, "Hai", 22000, 11000, 200), _src(shop, "Ba", 24000, 12000, 200)
    o = _buy(shop, 4)
    assert o["status"] == "completed" and len(o["accounts"]) == 4
    o = _buy(shop, 20)
    pl = json.loads(_ord(o["code"])["hold_plan"])
    assert o["status"] == "processing" and len(pl["best"]) == 1 and len(pl["more"]) == 2 and "Hoặc" in shop["sent"][0]
    db.ex("UPDATE suppliers SET balance=1000000 WHERE id=?", (c,))
    asyncio.run(od.resume_holds())
    assert _ord(o["code"])["status"] == "completed", "nạp vào nguồn nào đủ cũng giao được"
    for i in (b, c):
        db.ex("DELETE FROM supplier_items WHERE supplier_id=?", (i,))
        db.ex("DELETE FROM sup_ledger WHERE supplier_id=?", (i,))
        db.ex("DELETE FROM suppliers WHERE id=?", (i,))


def test_refuse_then_refund_no_smaller_try(shop, monkeypatch):
    """Nguồn báo còn 50 nhưng từ chối bán 5: không thử 4, 3, 2; hết nguồn thì hoàn đủ ngay."""
    db.ex("UPDATE suppliers SET balance=900000 WHERE id=?", (shop["sid"],))
    asked = []

    async def no(src, qty, ref, buyer=None):
        asked.append(qty)
        raise S.SupplierError("stock", "Hết hàng")

    monkeypatch.setattr(od, "_call_supplier", no)
    o = _buy(shop, 5)
    assert asked == [5] and o["status"] == "failed" and o["refund"] == 100000 and _bal(shop) == 500000
    assert not any(w in o["error"].lower() for w in ("nguồn", "api", "cung cấp"))


def test_short_delivery_saved_to_own_stock(shop, monkeypatch):
    """Nguồn chỉ giao 3 trên 5 và không nơi nào bù: khách được hoàn đủ, 3 tài khoản lỡ mua vào Kho riêng, đơn sau bán được."""
    db.ex("UPDATE suppliers SET balance=900000 WHERE id=?", (shop["sid"],))

    async def three(src, qty, ref, buyer=None):
        return {"accounts": [f"a{i}@x|{ref}" for i in range(3)], "total": 30000}

    real = od._call_supplier
    monkeypatch.setattr(od, "_call_supplier", three)
    o = _buy(shop, 5)
    assert o["status"] == "failed" and o["refund"] == 100000 and _bal(shop) == 500000 and o["accounts"] == []
    monkeypatch.setattr(od, "_call_supplier", real)
    left = db.q("SELECT line, cost FROM local_stock WHERE code=? AND sold_ref IS NULL", (f"p{shop['pid']}",))
    assert len(left) == 3 and left[0]["cost"] == 10000
    o2 = _buy(shop, 3)
    assert o2["status"] == "completed" and set(o2["accounts"]) == {x["line"] for x in left}


def test_deliver_by_hand(shop):
    o = _buy(shop, 3)
    a = _adm()
    assert a.post(f"/api/admin/orders/{o['code']}/deliver", json={"lines": ""}).status_code == 400
    r = a.post(f"/api/admin/orders/{o['code']}/deliver", json={"lines": "h1|1\nh2|2", "cost": 9000}).json()["order"]
    assert r["status"] == "completed" and {"h1|1", "h2|2"} <= set(r["accounts"]) and len(r["accounts"]) == 3, "hai tài khoản nhập tay cộng một cái ví nguồn mua nổi"
    assert a.post(f"/api/admin/orders/{o['code']}/deliver", json={"lines": "h3|3"}).status_code == 400


def test_hold_timeout_and_cancel(shop):
    a = _buy(shop, 3)
    db.ex("UPDATE orders SET hold_until=? WHERE code=?", (db.now() - 1, a["code"]))
    asyncio.run(od.resume_holds())
    v = _ord(a["code"])
    assert v["status"] == "failed" and v["delivered"] == 0 and v["refund"] == 60000 and _bal(shop) == 500000
    b = _buy(shop, 2)
    assert shop["c"].post(f"/api/orders/{b['code']}/release").status_code in (404, 405), "khách không hủy được đơn đang chuẩn bị (D-202)"
    assert _ord(b["code"])["status"] == "processing"
    r = _adm().post(f"/api/admin/orders/{b['code']}/release").json()["order"]
    assert r["status"] == "failed" and r["refund"] == 40000 and _bal(shop) == 500000
    assert _adm().post(f"/api/admin/orders/{b['code']}/release").status_code == 400


def test_unknown_result_admin_can_close(shop, monkeypatch):
    """Nguồn không trả lời: khách không tự hủy được vì có thể đã mua, quản trị hỏi nguồn rồi mới đóng và hoàn tiền."""
    db.ex("UPDATE suppliers SET balance=900000 WHERE id=?", (shop["sid"],))

    async def dead(src, qty, ref, buyer=None):
        raise S.SupplierError("network", "Hết thời gian chờ")

    monkeypatch.setattr(od, "_call_supplier", dead)
    o = _buy(shop, 2)
    assert o["status"] == "processing" and shop["c"].post(f"/api/orders/{o['code']}/release").status_code in (404, 405)
    r = _adm().post(f"/api/admin/orders/{o['code']}/release").json()["order"]
    assert r["status"] == "failed" and _bal(shop) == 500000


def test_hold_only_when_topup_helps(shop):
    """Hết hàng thật thì không giữ khách chờ; chế độ chặn vẫn báo số tối đa."""
    db.ex("UPDATE supplier_items SET stock=5 WHERE supplier_id=?", (shop["sid"],))
    assert shop["c"].post("/api/orders", json={"product_id": shop["pid"], "qty": 6, "client_ref": "x2"}).json()["code"] == "out_of_stock"
    db.put_section("ops", {**db.get_section("ops"), "short": "reject"})
    assert shop["c"].post("/api/orders", json={"product_id": shop["pid"], "qty": 4, "client_ref": "x3"}).status_code in (400, 409)


def test_canboso_two_shops_two_keys(client):  # noqa: F811
    """Hai bot cùng tên miền canboso là hai người bán: mỗi khóa một danh sách, dán trùng khóa thì báo ngay."""

    def h(req):
        k = req.headers["x-buyer-key"]
        if "/products" in str(req.url):
            return httpx.Response(200, json={"success": True, "walletCurrency": "VND", "products": [{"productId": k + "1", "name": "Slot Canva " + k, "productType": "slot", "price": {"amount": 10400}, "availability": {"available": None}, "purchaseRequirements": {"customerEmail": True}}]})
        return httpx.Response(200, json={"success": True, "balance": 5000})

    a = _adm()
    undo = _canboso_mock(h)
    try:
        ids = [a.post("/api/admin/suppliers", json={"kind": "canboso", "name": "Bot " + k, "api_key": k}).json()["id"] for k in ("ka", "kb")]
        from app.services.supplier_sync import sync_supplier

        for i in ids:
            assert asyncio.run(sync_supplier(i))["ok"]
        got = [[r["title"] for r in db.q("SELECT title FROM supplier_items WHERE supplier_id=?", (i,))] for i in ids]
        assert got == [["Slot Canva ka"], ["Slot Canva kb"]]
        r = a.post("/api/admin/suppliers", json={"kind": "canboso", "name": "Bot c", "api_key": "ka"})
        assert r.status_code == 400 and "Bot ka" in r.json()["error"]
        assert a.put(f"/api/admin/suppliers/{ids[1]}", json={"api_key": "ka"}).status_code == 400
        assert a.put(f"/api/admin/suppliers/{ids[0]}", json={"api_key": "ka"}).status_code == 200
    finally:
        undo()
        for i in ids:
            db.ex("UPDATE suppliers SET enabled=0 WHERE id=?", (i,))


def test_canboso_ip_penalty_and_errors():
    rep = {}

    def h(req):
        return httpx.Response(rep["s"], headers=rep.get("h", {}), json={"success": False, "message": rep["m"]})

    undo = _canboso_mock(h)
    mk = lambda k: S.make({"kind": "canboso", "api_key": k, "base_url": ""})  # noqa: E731

    def kind(k="z1"):
        with pytest.raises(S.SupplierError) as e:
            asyncio.run(mk(k).balance())
        return e.value.kind

    try:
        for s, m, want in ((400, "Wallet balance is not enough", "balance"), (409, "Inventory not enough", "stock"), (409, "Purchase in progress", "network"), (400, "Tài khoản không hợp lệ", "other"), (503, "Purchase protection is temporarily unavailable", "network"), (401, "Invalid API key", "auth")):
            rep.update(s=s, m=m)
            assert kind() == want, m
        rep.update(s=429, m="Too many", h={"Retry-After": "60", "X-RateLimit-Scope": "products_buyer"})
        assert kind("z2") == "network" and "z2" in httpbase._COOL and "host:canboso.com" not in httpbase._COOL
        rep["h"]["X-RateLimit-Scope"] = "penalty_ip"
        assert kind("z3") == "network" and "host:canboso.com" in httpbase._COOL
        rep.update(s=400, m="Wallet balance is not enough")
        assert kind("z4") == "network", "bị phạt theo IP thì khóa khác cũng phải nghỉ"
    finally:
        undo()
        httpbase._COOL.clear()


def test_hold_rings_admin_bell(shop, monkeypatch):
    """Đơn chờ nạp ví phải hiện ở chuông quản trị, không phụ thuộc Telegram hay email."""
    from app.services import notify

    monkeypatch.setattr(od, "alert", notify.alert)
    o = _buy(shop, 4)
    n = db.one("SELECT * FROM notifs WHERE user_id=0 ORDER BY id DESC LIMIT 1")
    assert n["grp"] == "order" and n["link"] == "orders" and o["code"] in n["body"] and "30.000đ" in n["body"]
    db.ex("DELETE FROM notifs WHERE id=?", (n["id"],))


def test_replacement_fail_keeps_claim_open(shop, monkeypatch):
    """Đổi bảo hành không lấy được hàng thì yêu cầu vẫn mở; có hàng rồi bấm đổi lại được."""
    db.ex("UPDATE suppliers SET balance=900000 WHERE id=?", (shop["sid"],))
    o = _buy(shop, 1)
    cid = shop["c"].post("/api/warranty", json={"code": o["code"], "order": o["code"], "kind": "replace", "qty": 1, "reason": "Sai mật khẩu"}).json()
    cid = db.one("SELECT id FROM warranty_claims ORDER BY id DESC LIMIT 1")["id"]
    a, real = _adm(), od._call_supplier

    async def no(src, qty, ref, buyer=None):
        raise S.SupplierError("stock", "Hết hàng")

    monkeypatch.setattr(od, "_call_supplier", no)
    r = a.post(f"/api/admin/warranty/{cid}/resolve", json={"action": "approve"})
    assert r.status_code == 400 and db.one("SELECT status FROM warranty_claims WHERE id=?", (cid,))["status"] == "pending"
    monkeypatch.setattr(od, "_call_supplier", real)
    r = a.post(f"/api/admin/warranty/{cid}/resolve", json={"action": "approve"})
    assert r.status_code == 200, r.text
    assert db.one("SELECT status, resolution FROM warranty_claims WHERE id=?", (cid,)) == {"status": "done", "resolution": "replace"}
    db.ex("DELETE FROM claim_msgs WHERE claim_id=?", (cid,))
    db.ex("DELETE FROM warranty_claims WHERE id=?", (cid,))


def _rich(s, v=900000):
    db.ex("UPDATE suppliers SET balance=? WHERE id=?", (v, s["sid"]))


def _sold(code):
    return db.one("SELECT COALESCE(SUM(p.qty),0) n FROM order_parts p JOIN orders o ON o.id=p.order_id WHERE o.code=? AND p.status='ok'", (code,))["n"]


def test_restart_while_buying_never_buys_twice(shop, monkeypatch):
    o = _ord(_buy(shop, 3)["code"])
    _rich(shop)
    db.ex("INSERT INTO order_parts(order_id,supplier_id,item_id,ref,qty,unit_cost,status,attempts,created_at) SELECT ?,?,id,?,3,10000,'pending',1,? FROM supplier_items WHERE supplier_id=?", (o["id"], shop["sid"], o["code"] + "-1", db.now() - 300, shop["sid"]))
    asked = []

    async def ok(src, q, ref, buyer=None):
        asked.append(ref)
        return {"accounts": [f"{ref}-{i}|p" for i in range(q)], "total": 10000 * q}

    monkeypatch.setattr(od, "_call_supplier", ok)
    asyncio.run(od.fulfill(o["id"]))
    assert asked == []
    asyncio.run(od.reconcile_pending())
    assert asked == [o["code"] + "-1"] and _ord(o["code"])["status"] == "completed" and _sold(o["code"]) == 3


def test_parallel_runs_buy_once(shop, monkeypatch):
    o = _ord(_buy(shop, 3)["code"])
    _rich(shop)
    asked = []

    async def slow(src, q, ref, buyer=None):
        asked.append(ref)
        await asyncio.sleep(0.02)
        return {"accounts": [f"{ref}-{i}|p" for i in range(q)], "total": 10000 * q}

    monkeypatch.setattr(od, "_call_supplier", slow)

    async def go():
        await asyncio.gather(*(od.fulfill(o["id"]) for _ in range(5)), od.reconcile_pending(), od.reconcile_pending())

    asyncio.run(go())
    assert len(asked) == 1 and _sold(o["code"]) == 3 and len(json.loads(_ord(o["code"])["accounts"])) == 3


def test_source_blip_keeps_waiting(shop):
    o = _buy(shop, 3)
    db.ex("UPDATE suppliers SET status='err' WHERE id=?", (shop["sid"],))
    asyncio.run(od.resume_holds())
    assert _ord(o["code"])["status"] == "processing"
    db.ex("UPDATE suppliers SET status='ok' WHERE id=?", (shop["sid"],))
    _rich(shop)
    asyncio.run(od.resume_holds())
    assert _ord(o["code"])["status"] == "completed"


def test_topup_reserved_for_waiting_order(shop):
    """Vừa nạp đủ cho đơn đang chờ thì đơn mới không giành mất."""
    a = _buy(shop, 5)
    _rich(shop, 55000)
    b = _buy(shop, 1)
    assert b["status"] == "processing"
    asyncio.run(od.resume_holds())
    assert _ord(a["code"])["status"] == "completed" and _ord(b["code"])["status"] == "processing"


def test_balance_refusal_not_asked_smaller(shop, monkeypatch):
    _rich(shop)
    _src(shop, "Bon", 20000, 11000, 200)
    asked = []

    async def no(src, q, ref, buyer=None):
        asked.append((src["sup_name"], q))
        raise S.SupplierError("balance", "Wallet balance is not enough")

    monkeypatch.setattr(od, "_call_supplier", no)
    o = _buy(shop, 5)
    assert len(asked) == 1 and asked[0][1] == 5 and o["status"] == "processing" and "hold" in o
    db.ex("DELETE FROM supplier_items WHERE code='OK-Bon'")
    db.ex("DELETE FROM suppliers WHERE name='Bon'")


def test_blank_accounts_not_delivered(shop, monkeypatch):
    _rich(shop)

    async def blank(src, q, ref, buyer=None):
        return {"accounts": ["", " "], "total": 20000}

    monkeypatch.setattr(od, "_call_supplier", blank)
    o = _buy(shop, 2)
    assert o["status"] == "failed" and o["refund"] == 40000 and any("không trả tài khoản" in x for x in shop["sent"])


def test_hand_delivery_blank_cost_keeps_price(shop):
    o = _buy(shop, 2)
    r = _adm().post(f"/api/admin/orders/{o['code']}/deliver", json={"lines": "k1|1\nk2|2\nk3|3"}).json()["order"]
    assert r["status"] == "completed" and r["cost_total"] == 20000
    assert next(x for x in shop["c"].get("/api/products").json()["products"] if x["id"] == shop["pid"])["price"] == 20000
