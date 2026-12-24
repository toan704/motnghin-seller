"""Kiểm thử logic Sản phẩm và Nguồn (nguồn đang dùng, lãi, tình trạng, gắn/gỡ, Kho riêng, migration)."""

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("DATA_DIR", tempfile.mkdtemp())
os.environ.setdefault("DEMO_MODE", "1")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import asyncio
import itertools

import pytest
from fastapi.testclient import TestClient

import server
from app.core import database as db
from app.services import guard, pricing
from app.services.supplier_sync import _apply_items

_n = itertools.count(1)


@pytest.fixture(scope="module")
def adm():
    with TestClient(server.app) as c:
        r = c.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
        assert r.status_code == 200
        yield c


def sup(name=None, status="ok", enabled=1, kind="demo"):
    return db.ex(
        "INSERT INTO suppliers(name, kind, enabled, status, priority, created_at) VALUES(?,?,?,?,?,?)",
        (name or f"Nguon{next(_n)}", kind, enabled, status, 10, db.now()),
    )


def item(sid, cost, stock, title=None, present=1):
    code = f"c{next(_n)}"
    return db.ex(
        "INSERT INTO supplier_items(supplier_id, code, title, cost, prev_cost, stock, present, first_seen, last_seen, use) VALUES(?,?,?,?,?,?,?,?,?,0)",
        (sid, code, title or f"Hang {code}", cost, cost, stock, present, db.now(), db.now()),
    )


def prod(name=None, enabled=1, mode="fixed", fixed=79000, route=""):
    n = next(_n)
    return db.ex(
        "INSERT INTO products(sku, name, category, status, enabled, retail_mode, retail_fixed, route, created_at) VALUES(?,?,?,?,?,?,?,?,?)",
        (f"T{n}", name or f"SP Test {n}", "Test", "active", enabled, mode, fixed if mode == "fixed" else None, route, db.now()),
    )


def link(pid, iid, pri=10, enabled=1):
    db.ex("INSERT INTO product_sources(product_id, item_id, priority, enabled) VALUES(?,?,?,?)", (pid, iid, pri, enabled))


def get(adm, pid):
    r = adm.get(f"/api/admin/cat/products/{pid}")
    assert r.status_code == 200, r.text
    return r.json()["product"]


def row(adm, pid):
    return next(x for x in adm.get("/api/admin/cat/products").json()["products"] if x["id"] == pid)


def used(p):
    return [s["item"] for s in p["sources"] if s["use"]]


def test_l01_order_priority(adm):
    p = prod()
    a, b = item(sup(), 49000, 5), item(sup(), 45000, 5)
    link(p, a, 10), link(p, b, 20)
    assert used(get(adm, p)) == [a]


def test_l02_cheapest_route(adm):
    p = prod(route="cheap")
    a, b = item(sup(), 49000, 5), item(sup(), 45000, 5)
    link(p, a, 10), link(p, b, 20)
    assert used(get(adm, p)) == [b]


def test_l03_out_of_stock_falls_through(adm):
    p = prod()
    a, b = item(sup(), 49000, 0), item(sup(), 45000, 5)
    link(p, a, 10), link(p, b, 20)
    d = get(adm, p)
    assert used(d) == [b]
    assert next(s for s in d["sources"] if s["item"] == a)["why"] == "out"


def test_l04_loss_source_skipped(adm):
    p = prod(fixed=50000)
    a, b = item(sup(), 55000, 9), item(sup(), 40000, 9)
    link(p, a, 10), link(p, b, 20)
    d = get(adm, p)
    assert used(d) == [b]
    assert next(s for s in d["sources"] if s["item"] == a)["why"] == "loss"
    assert row(adm, p)["loss"] == 0 and row(adm, p)["lossn"] == 1 and row(adm, p)["profit"] == 10000  # đang lãi thì không ghi Bán lỗ


def test_l05_supplier_down_skipped(adm):
    p = prod()
    a, b = item(sup(status="err"), 40000, 9), item(sup(), 50000, 9)
    link(p, a, 10), link(p, b, 20)
    assert used(get(adm, p)) == [b]


def test_l06_l07_l08_states(adm):
    out = prod()
    link(out, item(sup(), 40000, 0))
    assert row(adm, out)["state"] == "out"
    assert row(adm, prod())["state"] == "nosrc"
    off = prod(enabled=0)
    link(off, item(sup(), 40000, 5))
    assert row(adm, off)["state"] == "off"
    live = prod()
    link(live, item(sup(), 40000, 5))
    assert row(adm, live)["state"] == "selling"


def test_l09_auto_price_follows_cost(adm):
    p = prod(mode="rule")
    iid = item(sup(), 40000, 9)
    link(p, iid)
    cfg = db.get_section("pricing")
    r1 = row(adm, p)
    assert r1["price"] == pricing.price_for({"retail_mode": "rule", "category": "Test"}, 40000, cfg, "retail")
    db.ex("UPDATE supplier_items SET cost=60000 WHERE id=?", (iid,))
    r2 = row(adm, p)
    assert r2["price"] > r1["price"] and r2["own"] == 0


def test_l10_fixed_price_keeps(adm):
    p = prod(fixed=90000)
    iid = item(sup(), 40000, 9)
    link(p, iid)
    assert row(adm, p)["price"] == 90000 and row(adm, p)["profit"] == 50000
    db.ex("UPDATE supplier_items SET cost=70000 WHERE id=?", (iid,))
    assert row(adm, p)["price"] == 90000 and row(adm, p)["profit"] == 20000 and row(adm, p)["own"] == 1


def test_l11_attach_moves_between_products(adm):
    x, y = prod(), prod()
    i = item(sup(), 40000, 5)
    link(x, i)
    r = adm.post("/api/admin/cat/attach", json={"item_ids": [i], "product_id": y}).json()
    assert r["ok"] and r["moved"] == [{"item": i, "from": x}]
    assert row(adm, x)["state"] == "nosrc" and row(adm, y)["n"] == 1


def test_l12_new_product_and_duplicate_name(adm):
    i, j = item(sup(), 40000, 5), item(sup(), 41000, 5)
    r = adm.post("/api/admin/cat/attach", json={"item_ids": [i], "new": {"name": "Canva Pro Rieng Biet", "sell_now": False}}).json()
    assert r["ok"] and row(adm, r["product_id"])["on"] == 0
    dup = adm.post("/api/admin/cat/attach", json={"item_ids": [j], "new": {"name": "canva pro rieng biet"}})
    assert dup.status_code == 400 and "Đã có sản phẩm tên này" in dup.text
    items = {x["id"]: x for x in adm.get("/api/admin/cat/items").json()["items"]}
    assert items[j]["pid"] == 0 and items[i]["pid"] == r["product_id"]


def test_l13_local_lines_dedupe(adm):
    p = prod(fixed=80000)
    r = adm.post(f"/api/admin/products/{p}/stock", json={"lines": "cat-a|1\ncat-b|2\n\ncat-a|1\ncat-c|3", "cost": 40000, "origin": "Test"}).json()
    assert r["added"] == 3 and r["skipped"] == 1
    d = get(adm, p)
    assert d["loc"] == 3 and d["sources"][0]["local"] == 1 and used(d)
    ls = adm.get(f"/api/admin/cat/products/{p}/local").json()["rows"]
    assert len(ls) == 3
    assert adm.delete(f"/api/admin/cat/local/{ls[0]['id']}").status_code == 200
    assert get(adm, p)["loc"] == 2


def test_l15_migration_twice():
    before = db.one("SELECT COUNT(*) n FROM products")["n"]
    db.init()
    db.init()
    assert db.one("SELECT COUNT(*) n FROM products")["n"] == before
    assert "route" in [c["name"] for c in db.q("PRAGMA table_info(products)")]
    assert db.one("SELECT COUNT(*) n FROM products WHERE status='review'")["n"] == 0


def test_l16_sync_does_not_create_products_but_suggests(adm):
    p = prod(name="Spotify Premium Test")
    s = db.one("SELECT * FROM suppliers WHERE id=?", (sup(),))
    n0 = db.one("SELECT COUNT(*) n FROM products")["n"]
    _apply_items(s, [{"code": "sp-new", "title": "SPOTIFY PREMIUM TEST", "cost": 30000, "stock": 3}])
    assert db.one("SELECT COUNT(*) n FROM products")["n"] == n0
    it = next(x for x in adm.get("/api/admin/cat/items").json()["items"] if x["c"] == "sp-new")
    assert it["pid"] == 0 and it["sug"]["id"] == p and it["new"] == 1


def test_l17_delete_with_orders_archives(adm):
    p = prod()
    link(p, item(sup(), 40000, 5))
    db.ex(
        "INSERT INTO orders(code, user_id, product_id, product_name, qty, unit_price, total, status, created_at, updated_at) VALUES('TX1',1,?,?,1,1,1,'completed',1,1)",
        (p, "x"),
    )
    assert adm.delete(f"/api/admin/products/{p}").json()["result"] == "archived"
    assert all(x["id"] != p for x in adm.get("/api/admin/cat/products").json()["products"])


def test_l18_reorder_sources_and_detach(adm):
    p = prod()
    a, b, c = item(sup(), 40000, 5), item(sup(), 41000, 5), item(sup(), 42000, 5)
    link(p, a, 10), link(p, b, 20), link(p, c, 30)
    d = get(adm, p)
    ps = {s["item"]: s["ps"] for s in d["sources"]}
    adm.put(f"/api/admin/products/{p}", json={"sources": [{"ps_id": ps[c], "priority": 10, "enabled": 1}, {"ps_id": ps[a], "priority": 20, "enabled": 1}, {"ps_id": ps[b], "priority": 30, "enabled": 0}]})
    d = get(adm, p)
    assert [s["item"] for s in d["sources"]] == [c, a, b] and used(d) == [c]
    assert adm.post("/api/admin/cat/detach", json={"product_id": p, "item_id": c}).json()["ok"]
    assert used(get(adm, p)) == [a]
    assert adm.post("/api/admin/cat/detach", json={"product_id": p, "item_id": c}).status_code == 404


def test_route_setting_via_put(adm):
    p = prod()
    a, b = item(sup(), 49000, 5), item(sup(), 45000, 5)
    link(p, a, 10), link(p, b, 20)
    assert used(get(adm, p)) == [a]
    adm.put(f"/api/admin/products/{p}", json={"route": "cheap"})
    assert used(get(adm, p)) == [b] and get(adm, p)["route"] == "cheap"


def test_etag_304(adm):
    r = adm.get("/api/admin/cat/products")
    assert r.status_code == 200 and r.headers["etag"]
    r2 = adm.get("/api/admin/cat/products", headers={"If-None-Match": r.headers["etag"]})
    assert r2.status_code == 304


def test_requires_admin():
    c = TestClient(server.app)
    assert c.get("/api/admin/cat/products").status_code in (401, 403)


def test_mua_that_theo_uu_tien_cua_san_pham(adm, monkeypatch):
    """Đơn mua thật phải đi theo ưu tiên đặt riêng cho sản phẩm, không theo thiết lập chung (R: màn hình rẻ nhất, mua theo thứ tự)."""
    from app.services import orders

    seen = []

    async def fake(src, qty, ref, buyer=None):
        seen.append(src["item_id"])
        return {"accounts": [f"u{i}|p" for i in range(qty)], "total": src["cost"] * qty}

    monkeypatch.setattr(orders, "_call_supplier", fake)
    for way, pick in (("cheap", 1), ("order", 0), ("", 0)):
        p = prod(route=way)
        ids = [item(sup(), 49000, 5), item(sup(), 45000, 5)]
        link(p, ids[0], 10), link(p, ids[1], 20)
        db.ex("UPDATE suppliers SET balance=1000000 WHERE balance=0")
        uid = db.one("SELECT id FROM users WHERE role='admin'")["id"]
        n = next(_n)
        oid = db.ex(
            "INSERT INTO orders(code, user_id, product_id, product_name, qty, unit_price, total, status, channel, created_at, updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (f"DHR{n}", uid, p, "T", 1, 79000, 79000, "processing", "retail", db.now(), db.now()),
        )
        seen.clear()
        asyncio.run(orders._fulfill(oid))
        assert seen == [ids[pick]], way


def _parts(iid, ok, fail, war=0, err="loi giao"):
    """Dựng lịch sử mua thật cho một mặt hàng nguồn."""
    sid = db.one("SELECT supplier_id FROM supplier_items WHERE id=?", (iid,))["supplier_id"]
    uid = db.one("SELECT id FROM users WHERE role='admin'")["id"]
    for i in range(ok + fail):
        n = next(_n)
        oid = db.ex(
            "INSERT INTO orders(code, user_id, product_id, product_name, qty, unit_price, total, status, created_at, updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (f"DHG{n}", uid, 1, "T", 1, 1000, 1000, "completed", db.now(), db.now()),
        )
        db.ex(
            "INSERT INTO order_parts(order_id, supplier_id, item_id, ref, qty, unit_cost, status, attempts, error, created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (oid, sid, iid, f"R{n}", 1, 500, "ok" if i < ok else "failed", 1, "" if i < ok else err, db.now()),
        )
        if i < war:
            db.ex("INSERT INTO warranty_claims(order_id, user_id, kind, qty, reason, status, created_at) VALUES(?,?,?,?,?,?,?)", (oid, uid, "replace", 1, "loi", "done", db.now()))
    guard.reset()


def _risk(**kw):
    db.put_section("risk", {**db.get_section("risk"), "src_act": "warn", "src_jump": 30, "src_fail": 15, "src_min": 20, "sup_rate": 10, **kw})
    guard.reset()


def test_uy_tin_chon_nguon_tot_nhat(adm):
    _risk()
    p = prod(route="trust")
    a, b, new = item(sup(), 40000, 5), item(sup(), 45000, 5), item(sup(), 30000, 5)
    link(p, new, 5), link(p, a, 10), link(p, b, 20)
    _parts(a, 22, 3, 1), _parts(b, 25, 0), _parts(new, 3, 0)
    d = get(adm, p)
    assert used(d) == [b]
    tr = {s["item"]: s["tr"] for s in d["sources"]}
    assert tr[b] == 100 and tr[a] < 90 and tr[new] is None  # ít đơn thì chưa xếp hạng


def test_nguon_xau_chi_bao_hoac_tu_chan(adm):
    p = prod()
    a, b = item(sup(), 40000, 5), item(sup(), 45000, 5)
    link(p, a, 10), link(p, b, 20)
    _parts(a, 20, 10), _parts(b, 25, 0)
    _risk()
    d = get(adm, p)
    assert used(d) == [a] and row(adm, p)["risk"] == 1
    _risk(src_act="skip")
    d = get(adm, p)
    assert used(d) == [b] and next(s for s in d["sources"] if s["item"] == a)["why"] == "fail"
    _risk()


def test_loi_het_tien_khong_tinh_cho_nguon(adm):
    _risk()
    p = prod()
    a = item(sup(), 40000, 5)
    link(p, a)
    _parts(a, 25, 10, err="Số dư không đủ")
    assert get(adm, p)["sources"][0]["okr"] == 100.0


def test_gia_nhap_cao_nhat_luon_chan(adm):
    _risk()
    p = prod()
    a, b = item(sup(), 49000, 5), item(sup(), 45000, 5)
    link(p, a, 10), link(p, b, 20)
    adm.put(f"/api/admin/products/{p}", json={"max_cost": 46000})
    guard.reset()
    d = get(adm, p)
    assert used(d) == [b] and d["max_cost"] == 46000 and next(s for s in d["sources"] if s["item"] == a)["why"] == "cap"


def test_gia_vot_so_voi_7_ngay(adm):
    _risk(src_act="skip")
    p = prod()
    a, b = item(sup(), 60000, 5), item(sup(), 65000, 5)
    link(p, a, 10), link(p, b, 20)
    sid = db.one("SELECT supplier_id FROM supplier_items WHERE id=?", (a,))["supplier_id"]
    db.ex("INSERT INTO cost_log(item_id, supplier_id, old_cost, new_cost, at) VALUES(?,?,?,?,?)", (a, sid, 40000, 60000, db.now() - 60))
    guard.reset()
    assert used(get(adm, p)) == [b]
    _risk()


def test_canh_bao_mot_lan_khi_nguon_vua_bi_chan(adm, monkeypatch):
    from app.services import notify as nt

    sent = []
    monkeypatch.setattr(nt, "notify", lambda ev, text, **k: sent.append((ev, text)))
    _risk(src_act="skip")
    p = prod(name="SP Canh Bao")
    a, b = item(sup(), 40000, 5), item(sup(), 45000, 5)
    link(p, a, 10), link(p, b, 20)
    guard.watch()
    assert not [x for x in sent if "SP Canh Bao" in x[1]]
    _parts(a, 20, 10)
    guard._seen.update(block=set(), empty=set())
    guard.watch(), guard.watch()
    m = [x for x in sent if "SP Canh Bao" in x[1]]
    assert len(m) == 1 and m[0][0] == "risk" and "Đang mua từ" in m[0][1]
    _risk()


def test_khach_khong_thay_so_lieu_nguon(adm):
    r = TestClient(server.app).get("/api/products").text
    for k in ("guard", "avail_raw", "sup_name", "trust", "max_cost", "block"):
        assert f'"{k}"' not in r, k


def test_quy_tac_mua_hang_luu_va_doc(adm):
    adm.put("/api/admin/settings", json={"risk": {"src_act": "skip", "src_jump": 999}, "pricing": {"routing": "trusted"}})
    d = adm.get("/api/admin/cat/guard").json()
    assert d["cfg"]["src_act"] == "skip" and d["cfg"]["src_jump"] == 200 and d["route"] == "trust"
    adm.put("/api/admin/settings", json={"pricing": {"routing": "priority"}})
    _risk()


# ---------- Quy tắc giá bán ----------


def _mk(name, cost, cat="AI"):
    s = sup()
    it = db.ex("INSERT INTO supplier_items(supplier_id, code, title, cost, stock, present, first_seen, last_seen, use) VALUES(?,?,?,?,9,1,?,?,1)", (s, f"PR{next(_n)}", name, cost, db.now(), db.now()))
    p = db.ex("INSERT INTO products(sku, name, category, status, enabled, created_at) VALUES(?,?,?,'active',1,?)", (f"PR{next(_n)}", name, cat, db.now()))
    db.ex("INSERT INTO product_sources(product_id, item_id, priority) VALUES(?,?,10)", (p, it))
    return p


def _price(adm, pid):
    return next(x["price"] for x in adm.get("/api/admin/cat/rules").json()["products"] if x["id"] == pid)


def test_rule_kinds():
    r = pricing.clean_rule({"id": "a", "kind": "tier", "tiers": [{"from": 100000, "pct": 20}, {"from": 0, "pct": 60}, {"from": 20000, "pct": 40}, {"from": 5, "pct": ""}]})
    assert [t["from"] for t in r["tiers"]] == [0, 20000, 100000]
    assert pricing.apply_rule(10000, r, "up", 1000) == 16000
    assert pricing.apply_rule(20000, r, "up", 1000) == 28000
    assert pricing.apply_rule(19999, r, "up", 1000) == 32000
    assert pricing.apply_rule(200000, r, "up", 1000) == 240000
    add = pricing.clean_rule({"kind": "add", "add": 5000, "min_profit": 8000})
    assert pricing.apply_rule(10000, add, "up", 1000) == 18000
    assert pricing.apply_rule(10000, {**add, "min_profit": 0}, "nine", 10000) == 19000


def test_rule_priority_and_assign(adm):
    a, b, c = _mk("Rule A", 100000, "Loai X"), _mk("Rule B", 100000, "Loai X"), _mk("Rule C", 100000, "Loai Y")
    base = _price(adm, c)
    r1 = adm.put("/api/admin/cat/rules/new", json={"rule": {"name": "Theo loai", "kind": "pct", "pct": 10, "cats": ["Loai X"]}, "products": []}).json()["id"]
    r2 = adm.put("/api/admin/cat/rules/new", json={"rule": {"name": "Hang chon", "kind": "add", "add": 50000}, "products": [b]}).json()["id"]
    assert (_price(adm, a), _price(adm, b), _price(adm, c)) == (110000, 150000, base)
    # giá riêng của sản phẩm luôn thắng quy tắc
    adm.put(f"/api/admin/products/{b}", json={"retail_mode": "pct", "retail_pct": 5})
    assert _price(adm, b) == 105000
    # gán hàng loạt đưa về theo quy tắc
    adm.post("/api/admin/products/bulk", json={"ids": [b, c], "action": "rule", "value": r2})
    assert (_price(adm, b), _price(adm, c)) == (150000, 150000)
    # danh mục chỉ thuộc một quy tắc
    adm.put(f"/api/admin/cat/rules/{r2}", json={"rule": {"name": "Hang chon", "kind": "add", "add": 50000, "cats": ["Loai X"]}, "products": [b]})
    d = adm.get("/api/admin/cat/rules").json()
    assert [x["cats"] for x in d["rules"] if x["id"] == r1] == [[]]
    assert (_price(adm, a), _price(adm, c)) == (150000, base)
    # xóa quy tắc thì về quy tắc chung
    adm.delete(f"/api/admin/cat/rules/{r2}")
    adm.delete(f"/api/admin/cat/rules/{r1}")
    assert _price(adm, b) == base
    assert db.one("SELECT price_rule FROM products WHERE id=?", (b,))["price_rule"] == ""


def test_rule_validate(adm):
    assert adm.put("/api/admin/cat/rules/new", json={"rule": {"name": "", "kind": "pct"}}).status_code == 400
    assert adm.put("/api/admin/cat/rules/new", json={"rule": {"name": "T", "kind": "tier", "tiers": []}}).status_code == 400
    assert adm.put("/api/admin/cat/rules/khongco", json={"rule": {"name": "T"}}).status_code == 404
    assert adm.post("/api/admin/products/bulk", json={"ids": [1], "action": "rule", "value": "khongco"}).status_code == 400
    old = db.get_section("pricing")
    adm.put("/api/admin/cat/rules/base", json={"rule": {"kind": "tier", "tiers": [{"from": 0, "pct": 50}], "min_profit": 2000}})
    assert _price(adm, _mk("Rule D", 10000, "Loai Z")) == 15000
    db.put_section("pricing", old)
