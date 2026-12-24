"""Chuyển sang bán thật: sao lưu, xóa dữ liệu mẫu, tạo danh mục sản phẩm thật."""
import asyncio
from typing import Any, Dict, List

from app.core import database as db
from app.core.events import bus
from app.jobs import sample_data, trial_data

KHO = "Kho riêng"
# (mã, tên, giá bán, số ngày bảo hành)
CATALOG: List[tuple] = [
    ("capcut7", "CapCut Pro 7 ngày", 16000, 7),
    ("capcut30", "CapCut Pro 30 ngày", 55000, 30),
    ("canva1m", "Canva Pro 1 tháng", 20000, 30),
    ("canva1y", "Canva Pro 1 năm", 99000, 30),
    ("gptplus1m", "ChatGPT Plus 1 tháng", 199000, 30),
]
SAMPLE_BANK_TX = ("CHUYEN TIEN", "NGUYEN VAN B CK", "NAP SHOPVY")


def preview() -> Dict[str, Any]:
    n = lambda sql, a=(): (db.one(sql, a) or {"n": 0})["n"]  # noqa: E731
    return {
        "all_users": n("SELECT COUNT(*) n FROM users WHERE role!='admin'"),
        "all_orders": n("SELECT COUNT(*) n FROM orders"),
        "all_claims": n("SELECT COUNT(*) n FROM warranty_claims"),
        "all_topups": n("SELECT COUNT(*) n FROM topups"),
        "sample_users": n("SELECT COUNT(*) n FROM users WHERE username LIKE 'mau\\_%' ESCAPE '\\' AND username NOT LIKE '%@%'"),
        "demo_suppliers": n("SELECT COUNT(*) n FROM suppliers WHERE kind='demo'"),
        "demo_products": n(
            "SELECT COUNT(DISTINCT p.id) n FROM products p JOIN product_sources ps ON ps.product_id=p.id "
            "JOIN supplier_items si ON si.id=ps.item_id JOIN suppliers s ON s.id=si.supplier_id WHERE s.kind='demo'"
        ),
        "catalog_missing": sum(1 for c in CATALOG if not db.one("SELECT 1 FROM local_items WHERE code=?", (c[0],))),
    }


def _remove_demo_suppliers() -> int:
    ids = [r["id"] for r in db.q("SELECT id FROM suppliers WHERE kind='demo'")]
    if not ids:
        return 0
    ph = ",".join("?" * len(ids))
    with db.tx() as c:
        items = [r[0] for r in c.execute(f"SELECT id FROM supplier_items WHERE supplier_id IN ({ph})", ids).fetchall()]
        prods = []
        if items:
            ip = ",".join("?" * len(items))
            prods = [r[0] for r in c.execute(f"SELECT DISTINCT product_id FROM product_sources WHERE item_id IN ({ip})", items).fetchall()]
            c.execute(f"DELETE FROM product_sources WHERE item_id IN ({ip})", items)
            c.execute(f"DELETE FROM cost_log WHERE item_id IN ({ip})", items)
        c.execute(f"DELETE FROM supplier_items WHERE supplier_id IN ({ph})", ids)
        c.execute(f"DELETE FROM sup_incidents WHERE supplier_id IN ({ph})", ids)
        c.execute(f"DELETE FROM sup_ledger WHERE supplier_id IN ({ph})", ids)
        for pid in prods:
            left = c.execute("SELECT 1 FROM product_sources WHERE product_id=?", (pid,)).fetchone()
            sold = c.execute("SELECT 1 FROM orders WHERE product_id=?", (pid,)).fetchone()
            if left:
                continue
            if sold:
                c.execute("UPDATE products SET enabled=0 WHERE id=?", (pid,))
            else:
                c.execute("DELETE FROM products WHERE id=?", (pid,))
        c.execute(f"DELETE FROM suppliers WHERE id IN ({ph})", ids)
    return len(ids)


def ensure_local() -> int:
    """Kho riêng luôn có sẵn và luôn bật; không cho cấu hình tắt, bật hay xóa."""
    sup = db.one("SELECT id FROM suppliers WHERE kind='local' ORDER BY id LIMIT 1")
    if not sup:
        sid = db.ex(
            "INSERT INTO suppliers(name, kind, priority, poll_sec, warn_balance, created_at) VALUES(?,?,?,?,?,?)",
            ("Kho riêng", "local", 1, 60, 0, db.now()),
        )
        return sid
    db.ex("UPDATE suppliers SET enabled=1, name='Kho riêng' WHERE id=?", (sup["id"],))
    return sup["id"]


def ensure_presets() -> int:
    """Tạo sẵn các nguồn hàng tích hợp trực tiếp (chỉ thiếu key). Mỗi loại chỉ tạo một lần; xóa đi sẽ không tự tạo lại."""
    from app.integrations import suppliers

    legacy = bool(db.one("SELECT 1 FROM settings WHERE k='presets_done'"))
    made = 0
    for kind in ("nasnabi", "robohub", "ducthang", "twod", "canboso"):
        mark = "preset_" + kind
        if db.one("SELECT 1 FROM settings WHERE k=?", (mark,)):
            continue
        if legacy and kind != "canboso":
            db.ex("INSERT INTO settings(k, v) VALUES(?, '1')", (mark,))
            continue
        cls = suppliers.KINDS[kind]
        if not db.one("SELECT 1 FROM suppliers WHERE kind=?", (kind,)):
            pr = (db.one("SELECT COALESCE(MAX(priority),0) m FROM suppliers") or {"m": 0})["m"] + 1
            db.ex(
                "INSERT INTO suppliers(name, kind, base_url, enabled, priority, poll_sec, warn_balance, created_at, contact) VALUES(?,?,?,?,?,?,?,?,?)",
                (cls.label, kind, cls.default_url, 0, pr, 30, 200000, db.now(), getattr(cls, "default_contact", "")),
            )
            made += 1
        db.ex("INSERT INTO settings(k, v) VALUES(?, '1')", (mark,))
    made += _canboso_shops()
    return made


# Mỗi bot trên canboso là một người bán, một khóa, một danh sách hàng. Tạo sẵn để chủ shop chỉ còn dán khóa.
CANBOSO_SHOPS = (("mita98", "MITA SHOP 98", "https://t.me/mitashop98_bot"), ("bigdata", "Tài khoản Số", "https://t.me/Bigdata_scan_bot"))


def _canboso_shops() -> int:
    from app.integrations import suppliers

    made = 0
    for k, name, contact in CANBOSO_SHOPS:
        mark = "preset_cb_" + k
        if db.one("SELECT 1 FROM settings WHERE k=?", (mark,)):
            continue
        if not db.one("SELECT 1 FROM suppliers WHERE kind='canboso' AND name=?", (name,)):
            pr = (db.one("SELECT COALESCE(MAX(priority),0) m FROM suppliers") or {"m": 0})["m"] + 1
            db.ex(
                "INSERT INTO suppliers(name, kind, base_url, enabled, priority, poll_sec, warn_balance, created_at, contact) VALUES(?,?,?,?,?,?,?,?,?)",
                (name, "canboso", suppliers.KINDS["canboso"].default_url, 0, pr, 30, 200000, db.now(), contact),
            )
            made += 1
        db.ex("INSERT INTO settings(k, v) VALUES(?, '1')", (mark,))
    return made


async def ensure_catalog() -> int:
    from app.services.supplier_sync import sync_supplier

    sid = ensure_local()
    made = 0
    for code, title, _price, _w in CATALOG:
        if not db.one("SELECT 1 FROM local_items WHERE supplier_id=? AND code=?", (sid, code)):
            db.ex("INSERT INTO local_items(supplier_id, code, title, cost) VALUES(?,?,?,0)", (sid, code, title))
            made += 1
    from app.services.supplier_sync import auto_map

    with auto_map():
        await sync_supplier(sid)
    for code, title, price, warranty in CATALOG:
        row = db.one(
            "SELECT p.id FROM products p JOIN product_sources ps ON ps.product_id=p.id JOIN supplier_items si ON si.id=ps.item_id "
            "WHERE si.supplier_id=? AND si.code=?",
            (sid, code),
        )
        if row:
            db.ex(
                "UPDATE products SET status='active', enabled=1, retail_mode='fixed', retail_fixed=?, agent_mode='rule', warranty_days=? WHERE id=?",
                (price, warranty, row["id"]),
            )
    return made


_WIPE = (
    "claim_files", "claim_msgs", "warranty_claims", "warranties", "restock_waits", "order_events",
    "order_parts", "orders", "wallet_tx", "topups", "bank_tx", "notifs", "login_log", "api_keys",
    "cost_log", "sup_incidents", "sup_ledger", "audit",
)


def _wipe_all() -> Dict[str, int]:
    """Xóa MỌI dữ liệu giao dịch và khách. Giữ tài khoản admin, cấu hình, nguồn hàng thật, kho riêng."""
    out: Dict[str, int] = {}
    with db.tx() as c:
        for t in _WIPE:
            out[t] = c.execute(f"DELETE FROM {t}").rowcount
        adm = [r[0] for r in c.execute("SELECT id FROM users WHERE role='admin'").fetchall()]
        ph = ",".join("?" * len(adm)) if adm else "NULL"
        out["sessions"] = c.execute(f"DELETE FROM sessions WHERE user_id NOT IN ({ph})", adm).rowcount
        out["users"] = c.execute(f"DELETE FROM users WHERE role!='admin'").rowcount
        c.execute("UPDATE users SET balance=0")
        c.execute("UPDATE products SET sold=0")
        c.execute("UPDATE local_stock SET sold_ref=NULL WHERE sold_ref IS NOT NULL")
    return out


async def run(actor: str = "system", full: bool = False) -> Dict[str, Any]:
    backup = await asyncio.to_thread(db.backup_now)
    wiped = _wipe_all() if full else {}
    removed_users = trial_data.remove()["removed"] + sample_data.remove().get("removed", 0)
    sups = _remove_demo_suppliers()
    ph = ",".join("?" * len(SAMPLE_BANK_TX))
    db.ex(f"DELETE FROM bank_tx WHERE status='unmatched' AND content IN ({ph})", SAMPLE_BANK_TX)
    b = db.get_section("bank")
    if b.get("account") == "0988100001":
        b.update({"account": "", "owner": ""})
        db.put_section("bank", b)
    made = await ensure_catalog()
    from app.services.catalog import tidy_products

    tidy = tidy_products()
    db.audit(actor, "commercial.reset", "", f"{'xóa sạch; ' if full else ''}{removed_users} khách mẫu, {sups} nguồn mẫu, {made} sản phẩm mới")
    bus.publish("catalog")
    return {"backup": backup, "users": removed_users, "suppliers": sups, "products": made, "wiped": wiped, "tidy": tidy}
