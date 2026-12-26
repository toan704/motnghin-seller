"""Chỉ giữ một nguồn hàng (D-260): xem trước, sao lưu, rồi xóa các nguồn khác cùng món và liên kết của chúng.

Sản phẩm chỉ sống nhờ nguồn bị xóa thì xóa hẳn, sản phẩm đã có đơn thì lưu trữ để khách vẫn xem được đơn cũ. Món gắn nhầm thương hiệu được gỡ ra
(gắn nhầm là khách nhận sai hàng). Hàng nhập tay trong Kho riêng giữ nguyên, chỉ thôi gắn vào sản phẩm.
"""

import json
import re
from typing import Any, Dict, List, Optional, Tuple

from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.services import srcspec, starter
from app.services.catalog import guess_category, merge_key

_DAYS = ((r"(\d+)\s*(?:-\s*(\d+)\s*)?(?:d|ngày|ngay|days?)\b", 1), (r"(\d+)\s*(?:m|tháng|thang|months?)\b", 30), (r"(\d+)\s*(?:y|năm|nam|years?)\b", 365))


def parse(name: str) -> Optional[Tuple[str, int]]:
    """'Capcut Pro 30D' thành ('capcutpro', 30). Tên còn chữ khác (Team, Standard, Offer) là món khác nên không nhận."""
    s = " " + str(name or "").lower() + " "
    s = re.sub(r"\b(link|join|cá nhân|chính chủ)\b", " ", s)
    for rx, k in _DAYS:
        m = re.search(rx, s)
        if m:
            d = int(m.group(m.lastindex or 1)) * k
            left = merge_key(s[: m.start()] + s[m.end() :])
            return (left, 365 if d in (360, 365) else d) if re.fullmatch(r"(capcut|canva)pro", left) else None
    return None


def _fits(title: str, product: str) -> bool:
    """Chỉ dám nói gắn nhầm khi sản phẩm là CapCut hoặc Canva; tên viết tắt của món khác thì để yên."""
    b = merge_key(guess_category(product))
    return b not in ("capcut", "canva") or b in merge_key(title)


def plan(sid: int) -> Dict[str, Any]:
    keep = db.one("SELECT id, name, kind FROM suppliers WHERE id=?", (sid,))
    if not keep or keep["kind"] == "local":
        raise BizError(404, "Không tìm thấy nguồn này")
    other = db.q("SELECT s.id, s.name, s.balance, (SELECT COUNT(*) FROM supplier_items i WHERE i.supplier_id=s.id) items, EXISTS(SELECT 1 FROM order_parts p WHERE p.supplier_id=s.id) used FROM suppliers s WHERE s.id<>? AND s.kind<>'local' ORDER BY s.name", (sid,))
    links = db.q("SELECT ps.id, ps.product_id pid, ps.item_id iid, i.title, i.supplier_id sid, s.kind FROM product_sources ps JOIN supplier_items i ON i.id=ps.item_id JOIN suppliers s ON s.id=i.supplier_id")
    items = db.q("SELECT id, title FROM supplier_items WHERE supplier_id=? AND present=1", (sid,))
    prods = {p["id"]: p for p in db.q("SELECT p.id, p.sku, p.name, p.status, EXISTS(SELECT 1 FROM orders o WHERE o.product_id=p.id) sold FROM products p WHERE p.sku NOT LIKE 'THU-%'")}
    wrong = [x for x in links if x["sid"] == sid and x["pid"] in prods and not _fits(x["title"], prods[x["pid"]]["name"])]
    bad = {x["id"] for x in wrong}
    good = [x for x in links if x["sid"] == sid and x["id"] not in bad and x["pid"] in prods and prods[x["pid"]]["status"] != "archived"]
    have = {x["pid"] for x in good}
    base = {merge_key(s[1]) for s in starter.PRODUCTS}
    rename: Dict[int, str] = {}
    drop = set()
    by_key: Dict[Tuple[str, int], int] = {}
    for x in good:
        k = parse(prods[x["pid"]]["name"]) or parse(x["title"])
        if k:
            by_key.setdefault(k, x["pid"])
    names = {parse(s[1]): s[1] for s in starter.PRODUCTS}
    for pid, p in prods.items():
        if pid in have:
            continue
        k = parse(p["name"])
        if p["status"] != "archived" and merge_key(p["name"]) in base:
            if k in by_key:  # trùng gói với sản phẩm đang có nguồn: gộp vào làm một, lấy tên gọn
                rename[by_key[k]] = p["name"]
                drop.add(pid)
            else:
                by_key.setdefault(k, pid)  # gói gốc chưa có nguồn thì giữ, hiện Sắp có
        else:
            drop.add(pid)
    linked = {x["iid"] for x in good}
    join, make = [], []
    for i in items:
        k = parse(i["title"])
        if i["id"] in linked or not k:
            continue
        if k in by_key:
            join.append({"iid": i["id"], "title": i["title"], "pid": by_key[k], "name": rename.get(by_key[k], prods[by_key[k]]["name"])})
        elif k in names:
            make.append({"iid": i["id"], "title": i["title"], "name": names[k]})
    brands = [b for b in ("capcut", "canva") if any(b in merge_key(i["title"]) for i in items)]
    return {
        "keep": keep,
        "suppliers": other,
        "money": sum(int(s["balance"] or 0) for s in other),
        "local": sorted({prods[x["pid"]]["name"] for x in links if x["kind"] == "local" and x["pid"] in prods and x["pid"] in have}),
        "wrong": [{"id": x["id"], "title": x["title"], "name": prods[x["pid"]]["name"]} for x in wrong],
        "drop": [{"id": i, "name": prods[i]["name"], "sold": prods[i]["sold"], "hid": prods[i]["status"] == "archived"} for i in sorted(drop) if not (prods[i]["status"] == "archived" and prods[i]["sold"])],
        "rename": [{"id": i, "old": prods[i]["name"], "name": n} for i, n in rename.items() if prods[i]["name"] != n],
        "join": join,
        "make": make,
        "tags": brands,
    }


def run(sid: int, actor: str) -> Dict[str, Any]:
    from app.services import commercial

    if commercial._busy():
        raise BizError(400, "Còn đơn đang mua ở nguồn, chờ xong rồi làm")
    p = plan(sid)
    backup = commercial._snapshot()
    t = db.now()
    with db.tx() as c:
        gone = [s["id"] for s in p["suppliers"] if not s["used"]]
        for i in [s["id"] for s in p["suppliers"]]:
            c.execute("DELETE FROM product_sources WHERE item_id IN (SELECT id FROM supplier_items WHERE supplier_id=?)", (i,))
            if i in gone:
                c.execute("DELETE FROM supplier_items WHERE supplier_id=?", (i,))
                c.execute("DELETE FROM suppliers WHERE id=?", (i,))
            else:
                c.execute("UPDATE suppliers SET enabled=0 WHERE id=?", (i,))
        c.execute("DELETE FROM product_sources WHERE item_id IN (SELECT i.id FROM supplier_items i JOIN suppliers s ON s.id=i.supplier_id WHERE s.kind='local')")
        c.executemany("DELETE FROM product_sources WHERE id=?", [(x["id"],) for x in p["wrong"]])
        for x in p["drop"]:
            c.execute("DELETE FROM product_sources WHERE product_id=?", (x["id"],))
            if x["sold"]:
                c.execute("UPDATE products SET enabled=0, status='archived' WHERE id=?", (x["id"],))
            else:
                c.execute("DELETE FROM products WHERE id=?", (x["id"],))
        c.executemany("UPDATE products SET name=? WHERE id=?", [(x["name"], x["id"]) for x in p["rename"]])
        for x in p["make"]:
            s = next(s for s in starter.PRODUCTS if s[1] == x["name"])
            sku = s[0] if not c.execute("SELECT 1 FROM products WHERE sku=?", (s[0],)).fetchone() else f"{s[0]}-{x['iid']}"
            pid = c.execute(
                "INSERT INTO products(sku, name, category, description, status, enabled, retail_mode, warranty_days, max_qty, created_at) VALUES(?,?,?,?,'active',1,'rule',?,20,?)",
                (sku, s[1], guess_category(s[1]), f"{s[2]}\n{s[3]}{starter._HOW}", s[4], t),
            ).lastrowid
            p["join"].append({"iid": x["iid"], "pid": pid})
        for x in p["join"]:
            c.execute("INSERT OR IGNORE INTO product_sources(product_id, item_id, priority, enabled) VALUES(?,?,10,1)", (x["pid"], x["iid"]))
        tags = json.loads(c.execute("SELECT tags FROM suppliers WHERE id=?", (sid,)).fetchone()[0] or "[]")
        c.execute("UPDATE suppliers SET tags=?, enabled=1 WHERE id=?", (json.dumps(srcspec.merge(tags, p["tags"]), ensure_ascii=False), sid))
    db.audit(actor, "supplier.only", p["keep"]["name"], f"bỏ {len(p['suppliers'])} nguồn, {len(p['drop'])} sản phẩm, bản lưu {backup}")
    bus.publish("catalog")
    return {"backup": backup, **{k: len(p[k]) for k in ("suppliers", "drop", "wrong", "join", "make")}}
