"""Nhập tài khoản vào Kho riêng cho một sản phẩm: nhập tay, giao đơn đang chờ, hoặc cất hàng đã mua của đơn phải hoàn tiền."""
from typing import Any, Dict, List

from app.core import database as db


async def add(pid: int, lines: List[str], cost: int, origin: str = "", keep_cost: bool = False) -> Dict[str, Any]:
    from app.services import commercial
    from app.services.supplier_sync import sync_supplier

    p = db.one("SELECT * FROM products WHERE id=?", (pid,)) or {"name": ""}
    sid, code = commercial.ensure_local(), "p%d" % pid
    have = {x["line"] for x in db.q("SELECT line FROM local_stock WHERE supplier_id=?", (sid,))}
    new = [x for x in dict.fromkeys(lines) if x not in have]
    up = "title=excluded.title" + ("" if keep_cost else ", cost=excluded.cost")
    with db.tx() as c:
        c.execute(f"INSERT INTO local_items(supplier_id, code, title, cost) VALUES(?,?,?,?) ON CONFLICT(supplier_id, code) DO UPDATE SET {up}", (sid, code, p["name"], cost))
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
    return {"added": len(new), "skipped": len(lines) - len(new)}
