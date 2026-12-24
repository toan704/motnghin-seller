"""Ăn chia đội nhóm (D-194): chốt không mất dữ liệu, tổng khớp từng đồng, lệch sau khi chốt chuyển sang đợt sau."""

import pytest
from test_core import _user, client  # noqa: F401
from test_partner import _adm, _calm  # noqa: F401

from app.core import database as db
from app.services import analytics, share


@pytest.fixture
def clean(client):  # noqa: F811
    share._init()
    for t in ("share_members", "share_rounds", "share_costs"):
        db.ex(f"DELETE FROM {t}")
    _user(client, "t_share") if not db.one("SELECT 1 FROM users WHERE username='t_share@gmail.com'") else None
    uid = db.one("SELECT id FROM users WHERE username='t_share@gmail.com'")["id"]
    db.ex("DELETE FROM orders WHERE user_id=?", (uid,))
    db.ex("INSERT INTO share_rounds(no, start_at) VALUES(1, ?)", (db.now() - 5000,))
    old = share.income(0, share.ALL)
    yield uid, old
    db.ex("DELETE FROM orders WHERE user_id=?", (uid,))


def _o(uid, total, cost, ago, st="completed", ch="web"):
    t = db.now() - ago
    return db.ex("INSERT INTO orders(code,user_id,product_id,product_name,qty,delivered,unit_price,total,cost_total,status,channel,created_at,updated_at) VALUES(?,?,1,'x',1,1,?,?,?,?,?,?,?)", (f"SH{uid}{ago}{total}", uid, total, total, cost, st, ch, t, t))


def test_share_round_trip(clean):
    uid, _ = clean
    a = _adm()
    b0 = share.view()["round"]["net"]
    oid = _o(uid, 1000001, 400000, 300)
    _o(uid, 0, 50000, 200, ch="warranty")
    _o(uid, 900000, 0, 100, st="processing")
    r = a.get("/api/admin/share").json()["round"]
    assert r["net"] - b0 == 550001, "trừ cả tiền nhập hàng đổi bảo hành, đơn đang xử lý chưa tính"
    assert a.post("/api/admin/share/close", json={}).status_code == 400, "chưa có thành viên"
    for n, p in (("An", 1), ("Bình", 1), ("Chi", 2)):
        assert a.post("/api/admin/share/member", json={"name": n, "part": p}).status_code == 200
    assert a.post("/api/admin/share/member", json={"name": "an"}).status_code == 400
    assert a.post("/api/admin/share/cost", json={"kind": "server", "name": "VPS", "amount": 100000}).status_code == 200
    r = a.post("/api/admin/share/cost", json={"kind": "risk", "name": "Khách lừa", "amount": 30000}).json()["round"]
    assert r["pot"] == r["net"] - 130000 and sum(m["amount"] for m in r["members"]) == max(0, r["pot"])
    assert abs(r["members"][2]["amount"] - 2 * r["members"][0]["amount"]) <= 3
    assert a.post("/api/admin/share/close", json={"pot": r["pot"] + 1}).status_code == 409, "số vừa đổi thì phải xem lại"
    v = a.post("/api/admin/share/close", json={"pot": r["pot"]}).json()
    assert v["round"]["no"] == 1 and v["round"]["end"] and [x["no"] for x in v["rounds"]] == [2, 1]
    cur = a.get("/api/admin/share").json()["round"]
    assert cur["no"] == 2 and cur["rev"] == 0 and cur["spend"] == 0 and cur["pot"] == 0, "đợt mới bắt đầu từ số 0"
    db.ex("UPDATE orders SET refund=total, status='refunded' WHERE id=?", (oid,))
    cur, old = a.get("/api/admin/share").json()["round"], a.get("/api/admin/share?no=1").json()["round"]
    assert cur["late"] == -1000001 and old["pot"] == r["pot"] and len(old["costs"]) == 2, "hoàn tiền sau khi chốt trừ vào đợt sau, đợt cũ giữ nguyên"
    v2 = a.post("/api/admin/share/close", json={"pot": cur["pot"]}).json()
    assert all(m["amount"] == 0 for m in v2["round"]["members"])
    c3 = a.get("/api/admin/share").json()["round"]
    assert c3["no"] == 3 and c3["late"] == 0 and c3["pot"] == cur["pot"], "lỗ chuyển sang, không tính trùng phần lệch"
    assert a.post("/api/admin/share/reopen", json={"no": 1}).status_code == 400
    b = a.post("/api/admin/share/reopen", json={"no": 2}).json()["round"]
    assert b["no"] == 2 and b["pot"] == cur["pot"]
    db.ex("UPDATE orders SET refund=0, status='completed' WHERE id=?", (oid,))


def test_share_matches_business_page(clean):
    uid, _ = clean
    _o(uid, 700000, 300000, 60)
    a, b = db.now() - 86400, db.now()
    k, s = analytics.biz_report(a, b)["kpi"], share.income(a, b + 1)
    assert s["rev"] == k["revenue"] and s["rev"] - s["cost"] == k["profit"]


def test_share_needs_admin(client):  # noqa: F811
    c = _user(client, "t_share2")
    assert c.get("/api/admin/share").status_code in (401, 403) and c.post("/api/admin/share/close", json={}).status_code in (401, 403)


def test_war_off_toggle(clean):
    """Khách bị khóa bảo hành phải mở lại được từ trang quản trị (D-195)."""
    a, uid = _adm(), clean[0]
    for v in (1, 0):
        assert a.put(f"/api/admin/users/{uid}", json={"war_off": v}).status_code == 200
        assert a.get(f"/api/admin/users/{uid}").json()["user"]["war_off"] == v
        assert next(u for u in a.get("/api/admin/users").json()["users"] if u["id"] == uid)["war_off"] == v


def test_admin_storefront_same_as_guest(client):  # noqa: F811
    """Chủ cửa hàng xem Cửa hàng phải thấy đúng những gì khách thấy, không lẫn hàng thử (D-197)."""
    from fastapi.testclient import TestClient

    db.ex("INSERT INTO products(sku,name,enabled,retail_mode,retail_fixed,created_at) VALUES('THU-SAME','Hàng thử',1,'fixed',9000,?)", (db.now(),))
    ids = lambda c: [p["id"] for p in c.get("/api/products").json()["products"]]
    assert ids(_adm()) == ids(TestClient(client.app))


def test_biz_hours_match_overview(clean):
    """Doanh thu từng giờ ở Kinh doanh phải nằm đúng giờ (D-198)."""
    now = db.now()
    d0 = (now + 25200) // 86400 * 86400 - 25200
    _o(clean[0], 7777000, 1000, now - d0 - 60)  # 00:01 hôm nay
    rows = analytics.biz_report(d0, now)["trend"]["rows"]
    assert rows[0]["t"] == d0 and rows[0]["rev"] >= 7777000
    assert all(r["t"] % 3600 == 0 for r in rows)


def test_audit_on_off(clean):
    a = _adm()
    db.ex("INSERT OR IGNORE INTO products(sku,name,enabled,created_at) VALUES('ONOFF-1','Món nhật ký',1,?)", (db.now(),))
    pid = db.one("SELECT id FROM products WHERE sku='ONOFF-1'")["id"]
    for v, w in ((0, "Tắt bán"), (1, "Bật bán")):
        pr = a.put(f"/api/admin/products/{pid}", json={"enabled": v})
        assert pr.status_code == 200, pr.text
        got = [x["info"] for x in a.get("/api/admin/audit").json()["items"] if x["action"] == "product.update"]
        assert got[0] == w


def test_glass_setting(client):  # noqa: F811
    """Gương mờ: mặc định tắt, mức bị kẹp 0 đến 100, khách đọc được (D-201)."""
    adm = _adm()
    assert adm.get("/api/public/config").json()["shop"]["glass_on"] is False
    adm.put("/api/admin/settings", json={"shop": {"glass_on": True, "glass": 999}})
    s = adm.get("/api/public/config").json()["shop"]
    assert (s["glass_on"], s["glass"]) == (True, 100)
    adm.put("/api/admin/settings", json={"shop": {"glass_on": False, "glass": "x"}})
    s = adm.get("/api/public/config").json()["shop"]
    assert (s["glass_on"], s["glass"]) == (False, 60)
