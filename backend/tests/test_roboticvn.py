"""Nguồn Roboticvn (D-300): lấy gói hàng, mua, mất mạng giữa chừng không mua trùng."""
import asyncio
import json

import httpx
import pytest
from test_core import _canboso_mock, client  # noqa: F401

from app.core import database as db
from app.integrations import suppliers as S
from app.integrations.suppliers import roboticvn as rv


class Bot:
    def __init__(self):
        self.orders, self.posts, self.mode, self.give, self.calls = [{"id": "o0", "display_id": 1, "v": "v1", "q": 1}], 0, "ok", True, []

    def __call__(self, r):
        p, J = r.url.path.replace("/api/v2", ""), httpx.Response
        self.calls.append(p)
        assert r.headers["x-api-key"] == "krb" and "krb" not in str(r.url)
        if p == "/products":
            return J(200, json={"data": [{"id": "p1", "title": "CapCut Pro"}, {"id": "p2", "title": "Canva"}], "meta": {"count": 2, "limit": 100, "offset": 0}})
        if p == "/products/p1":
            v = lambda i, t, n, **k: {"id": i, "title": t, "manual_upgrade": False, "prices": {"vnd": 25000, "usd": 1}, "in_stock": n > 0, "available_quantity": n, **k}  # noqa: E731
            return J(200, json={"data": {"id": "p1", "variants": [v("v1", "1 tháng", 7), v("v2", "Default variant", 0), v("v3", "Nâng cấp", 0, manual_upgrade=True, in_stock=True), v("v4", "USD", 5, prices={"usd": 1})]}})
        if p == "/products/p2":
            return J(404, json={"error": {"code": "not_found", "message": "Không có"}})
        if p == "/wallet/balance":
            return J(200, json={"data": {"vnd": 500000, "usd": 2}})
        if p == "/orders" and r.method == "GET":
            return J(200, json={"data": [{"id": o["id"], "display_id": o["display_id"]} for o in reversed(self.orders)], "meta": {"count": len(self.orders), "limit": 50, "offset": 0}})
        if p == "/orders":
            self.posts += 1
            it = json.loads(r.content)["items"][0]
            if self.mode == "poor":
                return J(400, json={"error": {"code": "insufficient_balance", "message": "Ví không đủ"}})
            if self.mode == "lost":
                raise httpx.ReadTimeout("x")
            o = {"id": f"o{len(self.orders)}", "display_id": len(self.orders) + 1, "v": it["variant_id"], "q": it["quantity"]}
            self.orders.append(o)
            if self.mode == "cut":  # nguồn đã tạo đơn, trừ tiền, nhưng đường truyền đứt
                raise httpx.ReadTimeout("x")
            return J(201, json={"data": {"order_id": o["id"], "status": "completed", "payment": {"method": "wallet", "amount": 25000 * o["q"], "currency_code": "vnd"}}})
        o = next(x for x in self.orders if x["id"] == p.split("/")[2])
        if p.endswith("/delivery"):
            L = [{"account": f"{o['id']}-{i}@x.vn", "password": "pw", "additional_info": None} for i in range(o["q"])] if self.give else []
            return J(200, json={"deliveredAccount": L, "delivered_accounts": L})
        return J(200, json={"data": {"id": o["id"], "status": "completed", "payment_status": "captured", "upgrade_status": o.get("up"), "items": [{"variant_id": o["v"], "quantity": o["q"]}]}})


@pytest.fixture
def bot(client, monkeypatch):  # noqa: F811
    b = Bot()
    undo = _canboso_mock(b)
    rv._CACHE.clear()
    real = asyncio.sleep
    monkeypatch.setattr(rv.asyncio, "sleep", lambda s: real(0))
    yield b
    undo()
    db.ex("DELETE FROM sup_tries WHERE 1=1") if db.one("SELECT 1 FROM sqlite_master WHERE name='sup_tries'") else None


def _s():
    return S.make({"kind": "roboticvn", "api_key": "krb"})


def _go(s, ref, q=1, code="v1", **k):
    return asyncio.run(s.create_order(code, "p1", q, ref, **k))


def test_list_and_balance(bot):
    L = {x["code"]: x for x in asyncio.run(_s().list_products())}
    assert set(L) == {"v1", "v2", "v3"} and L["v1"] == {"code": "v1", "ext_id": "p1", "title": "CapCut Pro 1 tháng", "cost": 25000, "stock": 7}
    assert L["v2"]["title"] == "CapCut Pro" and L["v2"]["stock"] == 0 and L["v3"]["need"] == {"acc": 1} and L["v3"]["stock"] == 999
    assert asyncio.run(_s().balance()) == 500000


def test_buy(bot):
    r = _go(_s(), "A-1", 2)
    assert r["accounts"] == ["o1-0@x.vn|pw", "o1-1@x.vn|pw"] and r["total"] == 50000 and r["ext_code"] == "o1"
    assert _go(_s(), "A-1", 2)["accounts"] == r["accounts"] and bot.posts == 1, "gọi lại cùng mã không mua lần hai"


def test_cut_connection_never_buys_twice(bot):
    bot.mode = "cut"
    with pytest.raises(S.SupplierError) as e:
        _go(_s(), "B-1")
    assert e.value.kind == "network"
    bot.mode = "ok"
    # đơn khác cùng gói, cùng số lượng mua xen vào vẫn nhận đúng đơn của mình
    assert _go(_s(), "B-2")["ext_code"] == "o2"
    assert _go(_s(), "B-1")["accounts"] == ["o1-0@x.vn|pw"] and bot.posts == 2


def test_request_never_arrived(bot):
    bot.mode = "lost"
    with pytest.raises(S.SupplierError):
        _go(_s(), "C-1")
    bot.mode = "ok"
    with pytest.raises(S.SupplierError) as e:
        _go(_s(), "C-1")
    assert e.value.kind == "network" and bot.posts == 1, "chưa chắc thì chờ, không mua vội"
    db.ex("UPDATE sup_tries SET at=at-100 WHERE ref='C-1'")
    assert _go(_s(), "C-1")["accounts"] and bot.posts == 2


def test_refused_late_and_manual(bot):
    bot.mode = "poor"
    with pytest.raises(S.SupplierError) as e:
        _go(_s(), "D-1")
    assert e.value.kind == "balance" and e.value.message == "Ví không đủ" and not db.one("SELECT 1 FROM sup_tries WHERE ref='D-1'")
    bot.mode, bot.give = "ok", False
    with pytest.raises(S.SupplierError) as e:
        _go(_s(), "D-2")
    assert e.value.kind == "network"
    bot.give = True
    assert _go(_s(), "D-2")["accounts"] and bot.posts == 2
    r = _go(_s(), "D-3", code="v3", buyer={"email": "k@x.vn", "need": {"acc": 1}})
    assert r["pending"] and r["accounts"] == []
    bot.orders[-1]["up"] = "pending"
    assert asyncio.run(_s().get_order(r["ext_code"]))["status"] == "pending"
    bot.orders[-1]["up"] = "done"
    assert asyncio.run(_s().get_order(r["ext_code"]))["status"] == "completed"


def test_presets():
    from app.services import commercial

    commercial.ensure_presets()
    a, b = (db.one("SELECT * FROM suppliers WHERE name=?", (n,)) for n in ("ROBOTICVN SHOP", "Tổng kho Gmail"))
    assert a["kind"] == "roboticvn" and "capcut" in a["tags"] and b["kind"] == "canboso" and "canva" in b["tags"]
    assert not a["enabled"] and not a["api_key"] and commercial.ensure_presets() == 0
