"""Chuyển sang bán thật: sao lưu, xóa khách, đơn, nạp tiền và hàng thử. Giữ quản trị, cấu hình, nguồn, sản phẩm, kho riêng, Zalo, Gmail (D-254)."""
import asyncio
import contextlib
import json
import shutil
import sqlite3
import time
from typing import Any, Dict, Iterable, List, Set

from app.core import config
from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.jobs import sample_data, trial_data

SAMPLE_BANK_TX = ("CHUYEN TIEN", "NGUYEN VAN B CK", "NAP SHOPVY")
THU = "username LIKE 'thu\\_%' ESCAPE '\\' AND username NOT LIKE '%@%'"
MAU = "username LIKE 'mau\\_%' ESCAPE '\\' AND username NOT LIKE '%@%'"
NOT_REAL = ("trial", "demo")


def live_at() -> int:
    """Lúc đã dọn để bán thật. Có rồi thì khóa hẳn việc xóa hàng loạt, tránh bấm nhầm mất khách thật."""
    r = db.one("SELECT v FROM settings WHERE k='live_at'")
    return int(r["v"]) if r else 0


def preview() -> Dict[str, Any]:
    """Đếm những gì sẽ xóa. `others` là khách không thuộc bộ thử: chủ cửa hàng tự chọn ai được giữ."""
    n = lambda sql: (db.one(sql) or {"n": 0})["n"]  # noqa: E731
    return {
        "users": n("SELECT COUNT(*) n FROM users WHERE role!='admin'"),
        "orders": n("SELECT COUNT(*) n FROM orders"),
        "topups": n("SELECT COUNT(*) n FROM topups"),
        "claims": n("SELECT COUNT(*) n FROM warranty_claims"),
        "products": n("SELECT COUNT(*) n FROM products WHERE sku LIKE 'THU-%'"),
        "suppliers": n("SELECT COUNT(*) n FROM suppliers WHERE kind IN ('trial','demo')"),
        "live": live_at(),
        "admins": [r["username"] for r in db.q("SELECT username FROM users WHERE role='admin' ORDER BY id")],
        "others": db.q(
            "SELECT u.id, u.username, u.full_name, u.picture, u.balance, u.created_at, (SELECT COUNT(*) FROM orders o WHERE o.user_id=u.id) orders, "
            f"(SELECT COALESCE(SUM(t.credited),0) FROM topups t WHERE t.user_id=u.id AND t.status='paid') paid FROM users u WHERE u.role!='admin' AND NOT ({THU}) AND NOT ({MAU}) ORDER BY u.id DESC LIMIT 300"
        ),
        "loose": n("SELECT COUNT(*) n FROM bank_tx WHERE status='unmatched' AND tx_id NOT LIKE 'THU%'"),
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
    made += _shops()
    return made


# Nguồn chủ shop đã chọn, tạo sẵn kèm món chuyên để chỉ còn dán khóa. Mỗi bot trên canboso là một người bán, một khóa, một danh sách hàng.
SHOPS = (
    ("cb_mita98", "canboso", "MITA SHOP 98", "https://t.me/mitashop98_bot", []),
    ("cb_bigdata", "canboso", "Tài khoản Số", "https://t.me/Bigdata_scan_bot", []),
    ("cb_tongkhogmail", "canboso", "Tổng kho Gmail", "https://t.me/tongkhogmail_bot", ["canva"]),
    ("roboticvn", "roboticvn", "ROBOTICVN SHOP", "https://t.me/hiroboticvn_bot", ["capcut"]),
)


def _shops() -> int:
    from app.integrations import suppliers
    from app.services import srcspec

    made = 0
    for k, kind, name, contact, tags in SHOPS:
        mark = "preset_" + k
        if db.one("SELECT 1 FROM settings WHERE k=?", (mark,)):
            continue
        if not db.one("SELECT 1 FROM suppliers WHERE kind=? AND name=?", (kind, name)):
            pr = (db.one("SELECT COALESCE(MAX(priority),0) m FROM suppliers") or {"m": 0})["m"] + 1
            db.ex(
                "INSERT INTO suppliers(name, kind, base_url, enabled, priority, poll_sec, warn_balance, created_at, contact, tags) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (name, kind, suppliers.KINDS[kind].default_url, 0, pr, 30, 200000, db.now(), contact, json.dumps(srcspec.merge([], tags), ensure_ascii=False)),
            )
            made += 1
        db.ex("INSERT INTO settings(k, v) VALUES(?, '1')", (mark,))
    return made


def _snapshot() -> str:
    """Bản lưu riêng trước khi dọn: cơ sở dữ liệu kèm ảnh hỗ trợ và tệp hướng dẫn. Nằm ngoài vòng xoay 7 bản nên không tự mất."""
    d = db.backup_dir() / time.strftime("truoc-khi-don-%Y%m%d-%H%M%S")
    d.mkdir(parents=True, exist_ok=True)
    src, out = db.connect(), sqlite3.connect(str(d / "motnghin.db"))
    try:
        src.backup(out)
        if out.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise BizError(500, "Bản sao lưu bị lỗi nên chưa xóa gì")
    finally:
        out.close()
        src.close()
    for sub in ("support", "guides"):
        if (config.DATA_DIR / sub).is_dir():
            shutil.copytree(config.DATA_DIR / sub, d / sub, dirs_exist_ok=True)
    return d.name


def _busy() -> int:
    """Đơn thật đang mua dở ở nguồn thật: xóa lúc này là mất tiền nguồn mà không ai nhận hàng."""
    return db.one("SELECT COUNT(DISTINCT o.id) n FROM orders o LEFT JOIN order_parts p ON p.order_id=o.id LEFT JOIN suppliers s ON s.id=p.supplier_id JOIN products x ON x.id=o.product_id "
                  "WHERE o.status='processing' AND x.sku NOT LIKE 'THU-%' AND (s.kind IS NULL OR s.kind NOT IN ('trial','demo'))")["n"]


def _wipe(keep: Set[int]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    files: List[str] = []
    with db.tx() as c:
        c.execute("CREATE TEMP TABLE IF NOT EXISTS w_u(id INTEGER PRIMARY KEY)")
        c.execute("CREATE TEMP TABLE IF NOT EXISTS w_o(id INTEGER PRIMARY KEY)")
        c.execute("DELETE FROM w_u")
        c.execute("DELETE FROM w_o")
        c.executemany("INSERT OR IGNORE INTO w_u VALUES(?)", [(r[0],) for r in c.execute("SELECT id FROM users").fetchall() if r[0] not in keep])
        c.execute("INSERT INTO w_o SELECT id FROM orders WHERE user_id IN (SELECT id FROM w_u) OR user_id NOT IN (SELECT id FROM users)")
        claims = "claim_id IN (SELECT id FROM warranty_claims WHERE order_id IN (SELECT id FROM w_o))"
        files = [r[0] for r in c.execute(f"SELECT stored FROM claim_files WHERE {claims}").fetchall()]
        for t in ("claim_files", "claim_msgs"):
            c.execute(f"DELETE FROM {t} WHERE {claims}")
        for t in ("warranty_claims", "warranties", "order_events", "order_parts"):
            out[t] = c.execute(f"DELETE FROM {t} WHERE order_id IN (SELECT id FROM w_o)").rowcount
        out["orders"] = c.execute("DELETE FROM orders WHERE id IN (SELECT id FROM w_o)").rowcount
        # Nhớ mã giao dịch đã đọc: ngân hàng trả lại lịch sử cũ thì không báo tiền vào thêm lần nữa
        gone = "tx_id LIKE 'THU%' OR (status!='unmatched' AND COALESCE(ref,'') NOT IN (SELECT code FROM topups WHERE user_id NOT IN (SELECT id FROM w_u)))"
        c.execute(f"INSERT OR IGNORE INTO bank_seen(tx_id) SELECT tx_id FROM bank_tx WHERE ({gone}) AND tx_id NOT LIKE 'THU%'")
        out["bank_tx"] = c.execute(f"DELETE FROM bank_tx WHERE {gone}").rowcount
        for t in ("topups", "wallet_tx", "login_log", "restock_waits", "notifs"):
            out[t] = c.execute(f"DELETE FROM {t} WHERE user_id IN (SELECT id FROM w_u) OR user_id NOT IN (SELECT id FROM users)").rowcount
        for t in ("sessions", "api_keys"):
            c.execute(f"DELETE FROM {t} WHERE user_id IN (SELECT id FROM w_u) AND user_id NOT IN (SELECT id FROM users WHERE role='admin') OR user_id NOT IN (SELECT id FROM users)")
        out["users"] = c.execute("DELETE FROM users WHERE id IN (SELECT id FROM w_u) AND role!='admin'").rowcount
        c.execute("UPDATE users SET balance=0 WHERE role='admin'")
        c.execute("DELETE FROM sup_ledger")  # sổ ví nguồn mở lại từ số dư thật ở lần đồng bộ sau
        c.execute("DELETE FROM audit")
        c.execute("UPDATE products SET sold=(SELECT COALESCE(SUM(o.delivered),0) FROM orders o WHERE o.product_id=products.id AND o.status IN ('completed','partial')), sold_mode='real', sold_base=0")
        c.execute("DELETE FROM settings WHERE k IN ('trial_once','trial_big')")
        c.execute("INSERT INTO settings(k, v) VALUES('live_at', ?)", (str(db.now()),))
    for f in files:
        (config.DATA_DIR / "support" / f).unlink(missing_ok=True)
    return out


def _clean(actor: str, keep: Set[int]) -> Dict[str, Any]:
    if live_at():
        raise BizError(409, "Web đã chuyển sang bán thật, không xóa hàng loạt được nữa")
    if _busy():
        raise BizError(409, "Còn đơn thật đang xử lý ở nguồn. Đợi đơn xong rồi dọn.")
    keep = {r["id"] for r in db.q(f"SELECT id FROM users WHERE role!='admin' AND NOT ({THU}) AND NOT ({MAU})")} & keep
    backup = _snapshot()
    trial_data.remove()
    sample_data.remove()
    _remove_demo_suppliers()
    out = _wipe(keep)
    ph = ",".join("?" * len(SAMPLE_BANK_TX))
    db.ex(f"DELETE FROM bank_tx WHERE status='unmatched' AND content IN ({ph})", SAMPLE_BANK_TX)
    b = db.get_section("bank")
    if b.get("account") == "0988100001":
        b.update({"account": "", "owner": ""})
        db.put_section("bank", b)
    from app.services import supwallet

    supwallet.backfill()
    db.audit(actor, "commercial.reset", "", f"{out['users']} khách, {out['orders']} đơn, giữ {len(keep)} khách, bản lưu {backup}")
    with contextlib.suppress(sqlite3.Error):  # đang có người đọc thì bỏ qua, chỉ là thu gọn tệp
        c = db.connect()
        try:
            c.execute("VACUUM")
        finally:
            c.close()
    return {"backup": backup, "wiped": out}


_run_lock = asyncio.Lock()


async def run(actor: str = "system", keep: Iterable[int] = ()) -> Dict[str, Any]:
    async with _run_lock:
        res = await asyncio.to_thread(_clean, actor, {int(x) for x in keep})
    bus.publish("catalog")
    bus.publish("admin", {"what": "order"}, admin_only=True)
    return res
