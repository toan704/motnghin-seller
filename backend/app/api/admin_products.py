import base64
import hashlib
import json
import re
import secrets
from typing import Any, Dict

from fastapi import APIRouter, Request

from app.api.deps import body, day_range_opt, need_admin, to_int
from app.core import config
from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.core.text import strip_accents
from app.services import pricing
from app.services.analytics import part_rows, product_stats
from app.services.catalog import badges, brand_list, catalog, guess_category, pretty_title, sold_show

router = APIRouter()


def part_stats(key: str, a: int = 0, b: int = None) -> Dict[int, Dict[str, int]]:
    out: Dict[int, Dict[str, int]] = {}
    for r in part_rows(a, b):
        d = out.setdefault(
            r[key], {"sold": 0, "rev": 0, "cost_sum": 0, "profit": 0, "orders": 0, "sold30": 0, "rev30": 0, "_o": set()}
        )
        d["sold"] += r["qty"]
        d["rev"] += int(r["rev"] or 0)
        d["cost_sum"] += int(r["cost"] or 0)
        d["_o"].add(r["order_id"])
        if r["created_at"] > db.now() - 30 * 86400:
            d["sold30"] += r["qty"]
            d["rev30"] += int(r["rev"] or 0)
    for d in out.values():
        d["profit"] = d["rev"] - d["cost_sum"]
        d["orders"] = len(d.pop("_o"))
    return out


def _adm_product(
    p: Dict[str, Any], stats: Dict[int, Dict[str, int]] = None, pst: Dict[int, Dict[str, int]] = None
) -> Dict[str, Any]:
    p = dict(p)
    stats = stats if stats is not None else part_stats("item_id")
    z = {"sold": 0, "rev": 0, "cost_sum": 0, "profit": 0, "orders": 0, "sold30": 0, "rev30": 0}
    p["sold_show"] = sold_show(p)
    ps = (pst or {}).get(p["id"], {})
    p["sold_real"] = ps.get("sold", 0)
    p["stat"] = {"sold": ps.get("sold", 0), "rev": ps.get("rev", 0), "profit": ps.get("profit", 0)}
    p["sources"] = [
        {
            **{
                k: s[k]
                for k in (
                    "ps_id",
                    "item_id",
                    "priority",
                    "enabled",
                    "code",
                    "title",
                    "cost",
                    "prev_cost",
                    "stock",
                    "present",
                    "supplier_id",
                    "sup_name",
                    "sup_status",
                    "sup_enabled",
                    "usable",
                )
            },
            **stats.get(s["item_id"], z),
        }
        for s in p["sources"]
    ]
    return p


@router.get("/api/admin/products")
async def adm_products(r: Request):
    need_admin(r)
    a, b = day_range_opt(r)
    st = part_stats("item_id", a, b)
    pst = product_stats(a, b)
    return {
        "ok": True,
        "products": [_adm_product(p, st, pst) for p in catalog()],
        "categories": brand_list(),
    }


@router.post("/api/admin/upload")
async def adm_upload(r: Request):
    need_admin(r)
    d = await body(r)
    m = re.match("^data:image/(png|jpeg|webp);base64,(.+)$", str(d.get("data", "")), re.S)
    if not m:
        raise BizError(400, "Chỉ nhận ảnh PNG, JPG, WEBP")
    raw = base64.b64decode(m.group(2))
    if len(raw) > 1500000:
        raise BizError(400, "Ảnh quá lớn, tối đa 1,5 MB")
    name = hashlib.sha1(raw).hexdigest()[:16] + "." + ("jpg" if m.group(1) == "jpeg" else m.group(1))
    (config.UPLOAD_DIR / name).write_bytes(raw)
    return {"ok": True, "url": "/uploads/" + name}


@router.put("/api/admin/products/{pid}")
async def adm_product_put(pid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    p = db.one("SELECT * FROM products WHERE id=?", (pid,))
    if not p:
        raise BizError(404, "Không tìm thấy sản phẩm")
    fields = {
        "name": str,
        "description": str,
        "sku": str,
        "retail_mode": str,
        "warranty_days": int,
        "max_qty": int,
        "sort": int,
        "enabled": int,
        "image": str,
        "accent": str,
        "icon": str,
        "sold_mode": str,
        "sold_base": int,
        "sold_min": int,
        "sold_max": int,
        "sold_rhythm": str,
    }
    sets, args = ([], [])
    for k, fn in fields.items():
        if k in d:
            v = fn(d[k]) if d[k] is not None else None
            if k == "sku":
                v = str(v).strip().upper()
                if not v or db.one("SELECT 1 FROM products WHERE sku=? AND id<>?", (v, pid)):
                    raise BizError(400, "SKU trống hoặc đã dùng")
            if k in ("retail_mode",) and v not in ("rule", "pct", "fixed"):
                continue
            if k == "sold_mode" and v not in ("real", "sim"):
                continue
            if k == "sold_rhythm" and v not in ("even", "weekend", "burst"):
                continue
            if k in ("sold_base", "sold_min", "sold_max"):
                v = max(0, min(10000000, v))
            sets.append(f"{k}=?")
            args.append(v)
    if "name" in d:
        sets.append("category=?")
        args.append(guess_category(str(d["name"])))
    if "icon" in d and (not __import__("re").fullmatch(r"[a-z0-9-]{0,30}|/uploads/[a-f0-9]{16}\.(png|jpg|webp)", str(d["icon"]))):
        raise BizError(400, "Icon không hợp lệ")
    if d.get("sold_mode") == "sim" and (not int(p.get("sold_start") or 0)):
        sets.append("sold_start=?")
        args.append(db.now())
    if "max_cost" in d:
        sets.append("max_cost=?")
        args.append(max(0, min(10**9, to_int(d["max_cost"]))))
    if "price_rule" in d:
        rid = str(d["price_rule"] or "")
        if rid and not any(x["id"] == rid for x in db.get_section("pricing").get("rules") or []):
            raise BizError(400, "Quy tắc giá không còn")
        sets.append("price_rule=?")
        args.append(rid)
    if "route" in d and str(d["route"]) in ("", "order", "cheap", "trust"):
        sets.append("route=?")
        args.append(str(d["route"]))
    if "badges" in d:
        sets.append("badges=?")
        args.append(json.dumps(badges(d["badges"]), ensure_ascii=False))
    for k in ("retail_pct",):
        if k in d:
            sets.append(f"{k}=?")
            args.append(None if d[k] in (None, "") else float(d[k]))
    for k in ("retail_fixed",):
        if k in d:
            sets.append(f"{k}=?")
            args.append(None if d[k] in (None, "", 0) else to_int(d[k]))
    if "enabled" in d and int(d["enabled"]) and (p["status"] == "review"):
        sets.append("status='active'")
    if sets:
        db.ex(f"UPDATE products SET {', '.join(sets)} WHERE id=?", tuple(args + [pid]))
    if isinstance(d.get("sources"), list):
        for s in d["sources"]:
            db.ex(
                "UPDATE product_sources SET priority=?, enabled=? WHERE id=? AND product_id=?",
                (to_int(s.get("priority"), 10), 1 if s.get("enabled") else 0, to_int(s.get("ps_id")), pid),
            )
    db.audit(a["username"], "product.update", p["sku"], ",".join(k for k in d)[:200])
    bus.publish("catalog")
    return {"ok": True, "product": _adm_product(catalog(pid)[0])}


@router.post("/api/admin/products/{pid}/approve")
async def adm_product_approve(pid: int, r: Request):
    a = need_admin(r)
    db.ex("UPDATE products SET status='active', enabled=1 WHERE id=?", (pid,))
    db.audit(a["username"], "product.approve", str(pid))
    bus.publish("catalog")
    return {"ok": True}


@router.post("/api/admin/products/{pid}/merge")
async def adm_product_merge(pid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    into = to_int(d.get("into"))
    if into == pid or not db.one("SELECT 1 FROM products WHERE id=?", (into,)):
        raise BizError(400, "Chọn sản phẩm đích khác")
    with db.tx() as c:
        c.execute("UPDATE product_sources SET product_id=? WHERE product_id=?", (into, pid))
        if c.execute("SELECT 1 FROM orders WHERE product_id=?", (pid,)).fetchone():
            c.execute("UPDATE products SET enabled=0, status='archived' WHERE id=?", (pid,))
        else:
            c.execute("DELETE FROM products WHERE id=?", (pid,))
    db.audit(a["username"], "product.merge", str(pid), f"into {into}")
    bus.publish("catalog")
    return {"ok": True}


@router.post("/api/admin/products/{pid}/split")
async def adm_product_split(pid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    ps = db.one(
        "SELECT ps.*, si.title, si.code FROM product_sources ps JOIN supplier_items si ON si.id=ps.item_id WHERE ps.id=? AND ps.product_id=?",
        (to_int(d.get("ps_id")), pid),
    )
    if not ps:
        raise BizError(404, "Không tìm thấy nguồn")
    if db.one("SELECT COUNT(*) n FROM product_sources WHERE product_id=?", (pid,))["n"] < 2:
        raise BizError(400, "Sản phẩm chỉ có một nguồn")
    name = pretty_title(ps["title"])
    sku = (strip_accents(ps["code"]).upper().replace("-", "")[:10] or "SP") + secrets.token_hex(1).upper()
    nid = db.ex(
        "INSERT INTO products(sku, name, category, status, enabled, created_at) VALUES(?,?,?,?,?,?)",
        (sku, name, guess_category(name), "review", 0, db.now()),
    )
    db.ex("UPDATE product_sources SET product_id=? WHERE id=?", (nid, ps["id"]))
    db.audit(a["username"], "product.split", str(pid), sku)
    bus.publish("catalog")
    return {"ok": True, "id": nid}


def _drop_product(pid: int) -> str:
    """Xóa sản phẩm: có đơn hoặc có nguồn API thì lưu trữ (ẩn hẳn, không bị đồng bộ tạo lại); chỉ nguồn nhập tay thì xóa thật."""
    srcs = db.q(
        "SELECT ps.item_id, si.code, s.kind, s.id sid FROM product_sources ps JOIN supplier_items si ON si.id=ps.item_id "
        "JOIN suppliers s ON s.id=si.supplier_id WHERE ps.product_id=?",
        (pid,),
    )
    sold = db.one("SELECT 1 FROM orders WHERE product_id=?", (pid,))
    api = any(x["kind"] != "local" for x in srcs)
    if sold or api:
        db.ex("UPDATE products SET enabled=0, status='archived' WHERE id=?", (pid,))
        return "archived"
    with db.tx() as c:
        for x in srcs:
            c.execute("DELETE FROM product_sources WHERE item_id=?", (x["item_id"],))
            c.execute("DELETE FROM local_stock WHERE supplier_id=? AND code=? AND sold_ref IS NULL", (x["sid"], x["code"]))
            c.execute("DELETE FROM supplier_items WHERE id=?", (x["item_id"],))
            if not c.execute("SELECT 1 FROM local_stock WHERE supplier_id=? AND code=?", (x["sid"], x["code"])).fetchone():
                c.execute("DELETE FROM local_items WHERE supplier_id=? AND code=?", (x["sid"], x["code"]))
        c.execute("DELETE FROM products WHERE id=?", (pid,))
    return "deleted"


@router.post("/api/admin/products")
async def adm_product_create(r: Request):
    a = need_admin(r)
    d = await body(r)
    name = pretty_title(str(d.get("name") or "").strip())[:120]
    if not name:
        raise BizError(400, "Nhập tên sản phẩm")
    price = max(0, to_int(d.get("price"), 0))
    sku = (strip_accents(name).upper().replace(" ", "")[:10] or "SP") + secrets.token_hex(1).upper()
    pid = db.ex(
        "INSERT INTO products(sku, name, category, status, enabled, retail_mode, retail_fixed, warranty_days, created_at) VALUES(?,?,?,?,?,?,?,?,?)",
        (sku, name, guess_category(name), "active", 1, "fixed" if price else "rule", price or None, max(0, to_int(d.get("warranty_days"), 0)), db.now()),
    )
    db.audit(a["username"], "product.create", str(pid), name)
    bus.publish("catalog")
    return {"ok": True, "id": pid}


@router.delete("/api/admin/products/{pid}")
async def adm_product_delete(pid: int, r: Request):
    a = need_admin(r)
    old = db.one("SELECT name FROM products WHERE id=?", (pid,))
    if not old:
        raise BizError(404, "Không tìm thấy sản phẩm")
    res = _drop_product(pid)
    db.audit(a["username"], "product.delete", str(pid), old["name"])
    bus.publish("catalog")
    return {"ok": True, "result": res}


@router.post("/api/admin/products/{pid}/stock")
async def adm_product_stock(pid: int, r: Request):
    """Nhập tài khoản thủ công cho một sản phẩm (hàng đã mua dư, hàng tự có)."""
    a = need_admin(r)
    d = await body(r)
    p = db.one("SELECT * FROM products WHERE id=?", (pid,))
    if not p:
        raise BizError(404, "Không tìm thấy sản phẩm")
    from app.services import commercial
    from app.services.supplier_sync import sync_supplier

    sid = commercial.ensure_local()
    code = "p%d" % pid
    cost = max(0, to_int(d.get("cost"), 0))
    lines = [x.strip()[:500] for x in str(d.get("lines") or "").splitlines() if x.strip()]
    if not lines:
        raise BizError(400, "Nhập danh sách tài khoản")
    if len(lines) > 5000:
        raise BizError(400, "Tối đa 5000 dòng mỗi lần")
    origin = str(d.get("origin") or "").strip()[:60]
    have = {x["line"] for x in db.q("SELECT line FROM local_stock WHERE supplier_id=?", (sid,))}
    uniq = list(dict.fromkeys(lines))
    new = [x for x in uniq if x not in have]
    if d.get("dry"):
        return {"ok": True, "dry": True, "valid": len(new), "dupe": len(lines) - len(new), "bad": 0}
    with db.tx() as c:
        c.execute(
            "INSERT INTO local_items(supplier_id, code, title, cost) VALUES(?,?,?,?) ON CONFLICT(supplier_id, code) DO UPDATE SET title=excluded.title, cost=excluded.cost",
            (sid, code, p["name"], cost),
        )
        c.executemany("INSERT INTO local_stock(supplier_id, code, line, created_at, origin, cost) VALUES(?,?,?,?,?,?)", [(sid, code, x, db.now(), origin, cost) for x in new])
    await sync_supplier(sid)
    it = db.one("SELECT id FROM supplier_items WHERE supplier_id=? AND code=?", (sid, code))
    if it:
        m = db.one("SELECT product_id FROM product_sources WHERE item_id=?", (it["id"],))
        if m and m["product_id"] != pid:
            other = m["product_id"]
            db.ex("UPDATE product_sources SET product_id=? WHERE item_id=?", (pid, it["id"]))
            if not db.one("SELECT 1 FROM product_sources WHERE product_id=?", (other,)) and not db.one("SELECT 1 FROM orders WHERE product_id=?", (other,)):
                db.ex("DELETE FROM products WHERE id=?", (other,))
        elif not m:
            db.ex("INSERT INTO product_sources(product_id, item_id, priority) VALUES(?,?,1)", (pid, it["id"]))
    db.audit(a["username"], "product.stock", str(pid), f"+{len(new)}")
    bus.publish("catalog")
    return {"ok": True, "added": len(new), "skipped": len(lines) - len(new)}


@router.post("/api/admin/products/bulk")
async def adm_product_bulk(r: Request):
    a = need_admin(r)
    d = await body(r)
    ids = [to_int(x) for x in d.get("ids") or []]
    act = d.get("action")
    val = d.get("value")
    if not ids:
        raise BizError(400, "Chưa chọn sản phẩm")
    rid = str(val or "") if act == "rule" else ""
    if rid and not any(x["id"] == rid for x in db.get_section("pricing").get("rules") or []):
        raise BizError(400, "Quy tắc giá không còn")
    nm = [x["name"] for x in db.q(f"SELECT name FROM products WHERE id IN ({','.join('?' * len(ids[:400]))})", tuple(ids[:400]))]
    for pid in ids:
        if act == "show":
            db.ex(
                "UPDATE products SET enabled=1, status=CASE WHEN status='review' THEN 'active' ELSE status END WHERE id=?",
                (pid,),
            )
        elif act == "hide":
            db.ex("UPDATE products SET enabled=0 WHERE id=?", (pid,))
        elif act == "pct":
            db.ex("UPDATE products SET retail_mode='pct', retail_pct=? WHERE id=?", (float(val), pid))
        elif act == "rule":
            db.ex("UPDATE products SET retail_mode='rule', price_rule=? WHERE id=?", (rid, pid))
        elif act == "delete":
            _drop_product(pid)
    db.audit(a["username"], f"product.bulk.{act}", ",".join(map(str, ids[:30])), f"{len(ids)}|" + ", ".join(nm))
    bus.publish("catalog")
    return {"ok": True}


@router.post("/api/admin/pricing/preview")
async def adm_pricing_preview(r: Request):
    need_admin(r)
    d = await body(r)
    cur = db.get_section("pricing")
    new = {**cur, **(d.get("pricing") or {})}
    out = []
    for p in catalog():
        if p["status"] != "active" or p["cost"] is None:
            continue
        a1, b1 = (pricing.price_for(p, p["cost"], cur, "retail"), pricing.price_for(p, p["cost"], new, "retail"))
        if a1 != b1:
            out.append({"id": p["id"], "name": p["name"], "cost": p["cost"], "retail": [a1, b1]})
    return {"ok": True, "changes": out}
