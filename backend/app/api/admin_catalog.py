"""API gọn cho hai màn Sản phẩm và Nguồn.

Sản phẩm là thứ khách thấy; Nguồn là mọi hàng của mọi nguồn hàng. Chủ shop tự gắn hàng nguồn vào sản phẩm.
Công thức nguồn đang dùng, lãi và tình trạng nằm ở đây (một chỗ), giao diện không tự tính lại.
"""
import hashlib
import secrets
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Request, Response

from app.api.deps import body, need_admin, to_int
from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.core.text import strip_accents
from app.integrations.suppliers import KINDS
from app.services import guard, pricing, srcspec
from app.services.catalog import ROUTES, TRIAL_SKU, can_see, catalog, guess_category, listed, merge_key, pretty_title, route, sellable, show_mode
from app.services.supplier_sync import LIVE, sync_supplier

router = APIRouter()
DAY = 86400


_RD = {"cheapest": "cheap", "trusted": "trust"}


def _g(g: Dict[str, Any], h: List[int]) -> Dict[str, Any]:
    """Số liệu nguồn gửi ra màn hình."""
    return {"okr": g["ok"], "war": g["war"], "tr": g["trust"], "cnt": g["n"], "lo": g["lo"], "hi": g["hi"], "fast": g["fast"], "fl": g["fl"], "h": g["h"] or h}


def _delta(s: Dict[str, Any], t: int) -> int:
    """Biến động giá nhập trong 24 giờ (đồng, dương là tăng)."""
    if s.get("prev_cost") and s["prev_cost"] != s["cost"] and t - int(s.get("cost_changed_at") or 0) < DAY:
        return int(s["cost"] - s["prev_cost"])
    return 0


def _reason(s: Dict[str, Any], price: Optional[int]) -> str:
    if not s["present"]:
        return "gone"
    if not s["sup_enabled"]:
        return "supoff"
    if not s["enabled"]:
        return "off"
    if s["sup_status"] == "err":
        return "err"
    if s.get("block"):
        return s["block"]
    if s["stock"] <= 0:
        return "out"
    if price is not None and s["cost"] >= price:
        return "loss"
    return ""


def _routing(r: Dict[str, Any], p: Dict[str, Any]) -> str:
    return ROUTES.get(r.get("route") or "", p.get("routing", "priority"))


def _active(r: Dict[str, Any], p: Dict[str, Any], price: Optional[int]) -> Optional[Dict[str, Any]]:
    for s in route(r["sources"], _routing(r, p)):
        if not _reason(s, price):
            return s
    return None


def _state(r: Dict[str, Any], act: Optional[Dict[str, Any]]) -> str:
    if not r["enabled"]:
        return "off"
    if not r["sources"]:
        return "nosrc"
    return "selling" if act else "out"


def _row(r: Dict[str, Any], p: Dict[str, Any], t: int) -> Dict[str, Any]:
    price = r["retail_price"]
    act = _active(r, p, price)
    st = _state(r, act)
    first = act or next((s for s in r["sources"] if s["sup_enabled"]), r["sources"][0] if r["sources"] else None)
    loc = sum(max(0, s["stock"]) for s in r["sources"] if s["sup_kind"] == "local")
    return {
        "id": r["id"],
        "sku": r["sku"],
        "name": r["name"],
        "cat": r["category"],
        "img": r.get("image") or "",
        "icon": r.get("icon") or "",
        "on": int(r["enabled"]),
        "paused": int(r["paused"]),
        "state": st,
        "price": price,
        "own": 1 if (r.get("retail_mode") or "rule") != "rule" else 0,
        "profit": (price - act["cost"]) if (act and price) else None,
        "stock": int(r["stock"]),
        "n": len(r["sources"]),
        "loc": loc,
        "src": (
            {"item": act["item_id"], "sid": act["supplier_id"], "name": act["sup_name"], "cost": act["cost"], "d": _delta(act, t)}
            if act
            else ({"item": first["item_id"], "sid": first["supplier_id"], "name": first["sup_name"], "cost": first["cost"], "d": 0} if first else None)
        ),
        "sold": int(r.get("sold") or 0),
        "trial": int(str(r["sku"]).startswith(TRIAL_SKU)),
        "seen": int(listed(r) and can_see(r, None)),
        "soon": int(listed(r) and not sellable(r)),
        "risk": sum(1 for s in r["sources"] if s["enabled"] and s["present"] and s["sup_enabled"] and s["guard"]["fl"]),
        "trust": act["trust"] if act else None,
        "loss": 1 if act is None and any(_reason(s, price) == "loss" for s in r["sources"]) else 0,
        "lossn": sum(1 for s in r["sources"] if _reason(s, price) == "loss"),
    }


def _hist(ids: List[int]) -> Dict[int, List[int]]:
    """Vài mức giá nhập gần nhất của từng hàng (cũ đến mới) để vẽ biểu đồ nhỏ."""
    out: Dict[int, List[int]] = {}
    if not ids:
        return out
    for r in db.q(f"SELECT item_id, new_cost FROM cost_log WHERE item_id IN ({','.join('?' * len(ids))}) ORDER BY id", tuple(ids)):
        out.setdefault(r["item_id"], []).append(int(r["new_cost"]))
    return {k: v[-8:] for k, v in out.items() if len(v) >= 2}


def _ver() -> str:
    return f"{bus.version}-{LIVE['ver']}"


def _etag(r: Request, payload_key: str, resp: Response) -> bool:
    tag = '"%s"' % hashlib.md5(payload_key.encode()).hexdigest()[:16]
    resp.headers["ETag"] = tag
    resp.headers["Cache-Control"] = "no-cache"
    return r.headers.get("if-none-match") == tag


@router.get("/api/admin/cat/products")
async def cat_products(r: Request, resp: Response):
    need_admin(r)
    k = _ver() + ":" + str(db.now() // 30)
    if _etag(r, k, resp):
        return Response(status_code=304, headers={"ETag": resp.headers["ETag"]})
    p = db.get_section("pricing")
    t = db.now()
    rows = [_row(x, p, t) for x in catalog()]
    sy = {x["id"]: int(x["last_sync"] or 0) for x in db.q("SELECT id, last_sync FROM suppliers")}
    for x in rows:
        if x.get("src"):
            x["src"]["at"] = sy.get(x["src"]["sid"], 0)
    cats = sorted({x["cat"] for x in rows if x["cat"]})
    return {"ok": True, "ver": _ver(), "products": rows, "cats": cats}


def _rule_info(r: Dict[str, Any], p: Dict[str, Any]) -> Dict[str, Any]:
    """Quy tắc giá cho popup sửa: quy tắc tự nhận theo danh mục và danh sách quy tắc để chọn."""
    auto = pricing.rule_for({**r, "price_rule": ""}, p)
    return {"step": int(p.get("step", 1000) or 1000), "mode": p.get("mode", "up"), "base": pricing.base_rule(p), "auto": auto, "list": p.get("rules") or []}


@router.get("/api/admin/cat/products/{pid}")
async def cat_product(pid: int, r: Request):
    need_admin(r)
    cats = catalog(pid)
    if not cats:
        raise BizError(404, "Không tìm thấy sản phẩm")
    x = cats[0]
    p = db.get_section("pricing")
    t = db.now()
    price = x["retail_price"]
    act = _active(x, p, price)
    hist = _hist([s["item_id"] for s in x["sources"]])
    srcs = []
    for s in sorted(x["sources"], key=lambda s: (s["priority"], s["sup_priority"])):
        srcs.append(
            {
                "ps": s["ps_id"],
                "item": s["item_id"],
                "sid": s["supplier_id"],
                "sup": s["sup_name"],
                "local": 1 if s["sup_kind"] == "local" else 0,
                "title": s["title"],
                "code": s["code"],
                "cost": s["cost"],
                "d": _delta(s, t),
                "stock": s["stock"],
                "need": 1 if s["need"] else 0,
                "on": int(s["enabled"]),
                "pri": s["priority"],
                "use": 1 if (act and act["item_id"] == s["item_id"]) else 0,
                "why": _reason(s, price),
                **_g(s["guard"], hist.get(s["item_id"], [])),
            }
        )
    return {
        "ok": True,
        "product": {
            **_row(x, p, t),
            "desc": x.get("description") or "",
            "warranty": x["warranty_days"],
            "max_qty": x["max_qty"],
            "mode": x.get("retail_mode") or "rule",
            "pct": x.get("retail_pct"),
            "fixed": x.get("retail_fixed"),
            "route": x.get("route") or "",
            "routing_default": _RD.get(p.get("routing"), "order"),
            "max_cost": int(x.get("max_cost") or 0),
            "act": guard.cfg()["src_act"],
            "show": show_mode(x),
            "sold_day": db.one("SELECT COALESCE(SUM(delivered),0) n FROM orders WHERE product_id=? AND channel<>'warranty' AND date(created_at,'unixepoch','localtime')=date('now','localtime')", (pid,))["n"],
            "rule": _rule_info(x, p),
            "price_rule": x.get("price_rule") or "",
            "sources": srcs,
        },
    }


@router.get("/api/admin/cat/rules")
async def cat_rules(r: Request):
    """Quy tắc giá bán: quy tắc chung, các quy tắc riêng và sản phẩm đang theo từng quy tắc."""
    need_admin(r)
    p = db.get_section("pricing")
    rules = p.get("rules") or []
    ids = {x["id"] for x in rules}
    rows = []
    for x in catalog():
        own = (x.get("retail_mode") or "rule") if x.get("retail_mode") in ("pct", "fixed") else ""
        rid = x.get("price_rule") or ""
        rows.append({"id": x["id"], "name": x["name"], "cat": x["category"], "img": x.get("image") or "", "icon": x.get("icon") or "", "cost": x["cost"],
                     "price": pricing.price_for(x, x["cost"], p, "retail"), "own": own, "rid": rid if rid in ids else "", "eff": "" if own else pricing.rule_for(x, p)["id"]})
    return {"ok": True, "mode": p.get("mode", "up"), "step": int(p.get("step", 1000) or 1000), "on_cost_up": p.get("on_cost_up", "auto"), "base": pricing.base_rule(p), "rules": rules, "products": rows, "cats": sorted({x["cat"] for x in rows if x["cat"]})}


@router.put("/api/admin/cat/rules/{rid}")
async def cat_rule_put(rid: str, r: Request):
    """Lưu một quy tắc ("base" là quy tắc chung, "new" là tạo mới) và danh sách sản phẩm gán riêng."""
    a = need_admin(r)
    d = await body(r)
    p = db.get_section("pricing")
    rules = list(p.get("rules") or [])
    new = pricing.clean_rule(d.get("rule") if isinstance(d.get("rule"), dict) else {}, secrets.token_hex(4) if rid == "new" else rid)
    if new["kind"] == "tier" and not new["tiers"]:
        raise BizError(400, "Nhập phần trăm lãi cho ít nhất một khoảng giá")
    if rid == "base":
        p.update({"base_kind": new["kind"], "retail_pct": new["pct"], "base_tiers": new["tiers"], "base_add": new["add"], "min_profit": new["min_profit"]})
        db.put_section("pricing", p)
    else:
        if not new["name"]:
            raise BizError(400, "Nhập tên quy tắc")
        if any(x["name"].lower() == new["name"].lower() and x["id"] != new["id"] for x in rules):
            raise BizError(400, "Đã có quy tắc tên này")
        at = next((i for i, x in enumerate(rules) if x["id"] == rid), None)
        if rid != "new" and at is None:
            raise BizError(404, "Quy tắc không còn")
        if rid == "new" and len(rules) >= 40:
            raise BizError(400, "Tối đa 40 quy tắc")
        for x in rules:  # một danh mục chỉ thuộc một quy tắc
            if x["id"] != new["id"]:
                x["cats"] = [c for c in x.get("cats", []) if c not in new["cats"]]
        if at is None:
            rules.append(new)
        else:
            rules[at] = new
        p["rules"] = rules
        p["cats"] = {k: v for k, v in (p.get("cats") or {}).items() if k not in new["cats"]}
        db.put_section("pricing", p)
        if isinstance(d.get("products"), list):
            ids = list(dict.fromkeys(to_int(x) for x in d["products"]))[:2000]
            with db.tx() as c:
                c.execute("UPDATE products SET price_rule='' WHERE price_rule=?", (new["id"],))
                for pid in ids:
                    c.execute("UPDATE products SET price_rule=?, retail_mode='rule' WHERE id=?", (new["id"], pid))
    db.audit(a["username"], "pricing.rule", new["id"], new["name"])
    bus.publish("catalog")
    return {"ok": True, "id": new["id"]}


@router.delete("/api/admin/cat/rules/{rid}")
async def cat_rule_del(rid: str, r: Request):
    a = need_admin(r)
    p = db.get_section("pricing")
    left = [x for x in p.get("rules") or [] if x["id"] != rid]
    if len(left) == len(p.get("rules") or []):
        raise BizError(404, "Quy tắc không còn")
    p["rules"] = left
    db.put_section("pricing", p)
    db.ex("UPDATE products SET price_rule='' WHERE price_rule=?", (rid,))
    db.audit(a["username"], "pricing.rule_del", rid)
    bus.publish("catalog")
    return {"ok": True}


@router.get("/api/admin/cat/items")
async def cat_items(r: Request, resp: Response):
    need_admin(r)
    k = _ver() + ":" + str(db.now() // 30)
    if _etag(r, k, resp):
        return Response(status_code=304, headers={"ETag": resp.headers["ETag"]})
    t = db.now()
    rows = db.q(
        "SELECT si.id, si.supplier_id sid, si.code, si.title, si.cost, si.prev_cost, si.cost_changed_at, si.stock, si.first_seen, si.need, "
        "ps.product_id pid, p.name pname FROM supplier_items si "
        "JOIN suppliers s ON s.id=si.supplier_id "
        "LEFT JOIN product_sources ps ON ps.item_id=si.id LEFT JOIN products p ON p.id=ps.product_id AND p.status!='archived' "
        "WHERE si.present=1 AND s.enabled=1"
    )
    keys = {}
    for pr in db.q("SELECT id, name FROM products WHERE status!='archived'"):
        keys.setdefault(merge_key(pr["name"]), (pr["id"], pr["name"]))
    hist = _hist([r["item_id"] for r in db.q("SELECT DISTINCT item_id FROM cost_log")])
    gc = guard.cfg()
    out = []
    for i in rows:
        sug = None
        if not i["pname"]:
            m = keys.get(merge_key(pretty_title(i["title"])))
            if m:
                sug = {"id": m[0], "name": m[1]}
        out.append(
            {
                "id": i["id"],
                "sid": i["sid"],
                "t": i["title"],
                "c": i["code"],
                "cost": i["cost"],
                "d": _delta(i, t),
                "stock": i["stock"],
                "need": 1 if i["need"] else 0,
                "pid": i["pid"] if i["pname"] else 0,
                "pn": i["pname"] or "",
                "sug": sug,
                "new": 1 if (not i["pname"] and t - int(i["first_seen"] or 0) < 2 * DAY) else 0,
                "ts": int(i["cost_changed_at"] or 0),
                **_g(guard.info(i["id"], i["sid"], i["cost"], gc), hist.get(i["id"], [])),
            }
        )
    T = srcspec.tests()
    sups = [{**s, "tags": srcspec.view(s["name"], s["tags"], T)} for s in db.q("SELECT id, name, kind, enabled, status, balance, last_sync, last_error, poll_sec, tags, (SELECT COUNT(*) FROM orders o WHERE o.status='processing' AND o.hold_until>0 AND o.hold_sup=suppliers.id) hold, api_key='' nokey FROM suppliers ORDER BY priority, id")]
    for s in sups:
        s["nokey"] = int(bool(s["nokey"]) and getattr(KINDS.get(s["kind"]), "needs_key", False))
    return {"ok": True, "ver": _ver(), "items": out, "suppliers": sups}


@router.get("/api/admin/cat/guard")
async def cat_guard(r: Request):
    """Quy tắc mua hàng: thiết lập hiện tại, bảng uy tín từng nguồn và các mặt hàng đang vượt giới hạn."""
    need_admin(r)
    c = guard.cfg()
    d = guard.stats()["sups"]
    sups = []
    for s in db.q("SELECT id, name, kind, enabled, status, balance, warn_balance FROM suppliers WHERE enabled=1 ORDER BY priority, id"):
        g = guard.info(0, s["id"], 0, c)
        sups.append({"id": s["id"], "name": s["name"], "local": int(s["kind"] == "local"), "err": int(s["status"] == "err"), "balance": s["balance"], "low": int(s["kind"] != "local" and s["balance"] < (s["warn_balance"] or 0)), "okr": g["ok"], "war": g["war"], "tr": g["trust"], "cnt": g["n"], "qty": int(d.get(s["id"], [0, 0, 0, 0])[2])})
    hits = []
    for p in catalog():
        for s in p["sources"]:
            if s["enabled"] and s["present"] and s["sup_enabled"]:
                for f in s["guard"]["fl"]:
                    hits.append({"pid": p["id"], "p": p["name"], "sup": s["sup_name"], "f": f, "block": int(bool(s["block"])), "cost": s["cost"]})
    pr = db.get_section("pricing")
    return {"ok": True, "cfg": {k: c[k] for k in ("src_act", "src_jump", "src_fail", "sup_rate", "src_min")}, "route": _RD.get(pr.get("routing"), "order"), "sups": sups, "hits": hits}


def _new_sku(name: str) -> str:
    base = (strip_accents(name).upper().replace(" ", "")[:8] or "SP")
    while True:
        sku = base + secrets.token_hex(2).upper()
        if not db.one("SELECT 1 FROM products WHERE sku=?", (sku,)):
            return sku


@router.post("/api/admin/cat/attach")
async def cat_attach(r: Request):
    """Gắn hàng nguồn vào sản phẩm có sẵn (product_id) hoặc tạo sản phẩm mới (new). Một giao dịch."""
    a = need_admin(r)
    d = await body(r)
    ids = list(dict.fromkeys(to_int(x) for x in (d.get("item_ids") or [])))[:500]
    if not ids:
        raise BizError(400, "Chưa chọn hàng nguồn")
    items = {i["id"]: i for i in db.q(f"SELECT id, title FROM supplier_items WHERE id IN ({','.join('?' * len(ids))})", tuple(ids))}
    if len(items) != len(ids):
        raise BizError(404, "Có hàng nguồn không còn tồn tại")
    nw = d.get("new")
    with db.tx() as c:
        if nw:
            name = pretty_title(str(nw.get("name") or "").strip())[:120]
            if not name:
                raise BizError(400, "Nhập tên sản phẩm")
            key = merge_key(name)
            for pr in c.execute("SELECT name FROM products WHERE status!='archived'").fetchall():
                if merge_key(pr[0]) == key:
                    raise BizError(400, "Đã có sản phẩm tên này")
            cur = c.execute(
                "INSERT INTO products(sku, name, category, status, enabled, created_at) VALUES(?,?,?,?,?,?)",
                (_new_sku(name), name, guess_category(name), "active", 1 if nw.get("sell_now") else 0, db.now()),
            )
            pid = cur.lastrowid
        else:
            pid = to_int(d.get("product_id"))
            if not c.execute("SELECT 1 FROM products WHERE id=?", (pid,)).fetchone():
                raise BizError(404, "Không tìm thấy sản phẩm")
            c.execute("UPDATE products SET status='active' WHERE id=? AND status='archived'", (pid,))
        top = c.execute("SELECT COALESCE(MAX(priority),0) FROM product_sources WHERE product_id=?", (pid,)).fetchone()[0]
        moved: List[Dict[str, Any]] = []
        for iid in ids:
            old = c.execute("SELECT product_id FROM product_sources WHERE item_id=?", (iid,)).fetchone()
            if old and old[0] == pid:
                continue
            if old:
                moved.append({"item": iid, "from": old[0]})
            top += 10
            c.execute(
                "INSERT INTO product_sources(product_id, item_id, priority, enabled) VALUES(?,?,?,1) "
                "ON CONFLICT(item_id) DO UPDATE SET product_id=excluded.product_id, priority=excluded.priority, enabled=1",
                (pid, iid, top),
            )
            c.execute("UPDATE supplier_items SET use=1 WHERE id=?", (iid,))
    db.audit(a["username"], "cat.attach", str(pid), f"{len(ids)} hàng, chuyển {len(moved)}")
    bus.publish("catalog")
    name = (db.one("SELECT name FROM products WHERE id=?", (pid,)) or {}).get("name", "")
    return {"ok": True, "product_id": pid, "name": name, "attached": len(ids), "moved": moved}


@router.post("/api/admin/cat/detach")
async def cat_detach(r: Request):
    a = need_admin(r)
    d = await body(r)
    pid, iid = to_int(d.get("product_id")), to_int(d.get("item_id"))
    if not db.one("SELECT 1 FROM product_sources WHERE product_id=? AND item_id=?", (pid, iid)):
        raise BizError(404, "Hàng này không nằm trong sản phẩm")
    with db.tx() as c:
        c.execute("DELETE FROM product_sources WHERE product_id=? AND item_id=?", (pid, iid))
        c.execute("UPDATE supplier_items SET use=0 WHERE id=?", (iid,))
    db.audit(a["username"], "cat.detach", str(pid), str(iid))
    bus.publish("catalog")
    return {"ok": True}


@router.get("/api/admin/cat/products/{pid}/local")
async def cat_local_list(pid: int, r: Request, page: int = 1):
    need_admin(r)
    rows = db.q(
        "SELECT ls.id, ls.line, ls.cost, ls.origin, ls.created_at, ls.sold_ref FROM product_sources ps "
        "JOIN supplier_items si ON si.id=ps.item_id JOIN suppliers s ON s.id=si.supplier_id AND s.kind='local' "
        "JOIN local_stock ls ON ls.supplier_id=si.supplier_id AND ls.code=si.code "
        "WHERE ps.product_id=? ORDER BY (ls.sold_ref IS NOT NULL), ls.id LIMIT 200 OFFSET ?",
        (pid, max(0, page - 1) * 200),
    )
    return {"ok": True, "rows": rows}


@router.delete("/api/admin/cat/local/{line_id}")
async def cat_local_del(line_id: int, r: Request):
    a = need_admin(r)
    ln = db.one("SELECT supplier_id FROM local_stock WHERE id=? AND sold_ref IS NULL", (line_id,))
    if not ln:
        raise BizError(404, "Dòng không còn hoặc đã bán")
    db.ex("DELETE FROM local_stock WHERE id=?", (line_id,))
    db.audit(a["username"], "cat.local_del", str(line_id))
    await sync_supplier(ln["supplier_id"])
    return {"ok": True}


@router.get("/api/admin/cat/history/{iid}")
async def cat_history(iid: int, r: Request):
    need_admin(r)
    it = db.one("SELECT si.id, si.title, si.code, si.cost, s.name sup FROM supplier_items si JOIN suppliers s ON s.id=si.supplier_id WHERE si.id=?", (iid,))
    if not it:
        raise BizError(404, "Không tìm thấy hàng nguồn")
    rows = db.q("SELECT old_cost, new_cost, at FROM cost_log WHERE item_id=? ORDER BY id DESC LIMIT 100", (iid,))
    return {"ok": True, "item": it, "changes": rows}
