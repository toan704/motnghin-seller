import json
import random
import secrets

from app.core import config, security
from app.core import database as db
from app.integrations.suppliers import demo as demo_supplier
from app.jobs import sample_data
from app.services.demo import seed_demo_catalog
from app.services import supplier_sync
from app.services.supplier_sync import sync_supplier


def seed_admin() -> None:
    u = config.ADMIN_USER.strip().lower()
    row = db.one("SELECT * FROM users WHERE username=?", (u,))
    if not row:
        db.ex(
            "INSERT INTO users(username, pass_hash, role, created_at) VALUES(?,?,?,?)",
            (u, security.hash_password(config.ADMIN_PASS), "admin", db.now()),
        )
    else:
        # Chỉ đặt lại mật khẩu khi ADMIN_PASS trong .env vừa đổi. Trước đây lần mở web nào cũng đặt lại, đổi mật khẩu trong web là mất (D-255).
        if row["role"] != "admin" or row["blocked"]:
            db.ex("UPDATE users SET role='admin', blocked=0 WHERE id=?", (row["id"],))
        old = db.one("SELECT v FROM settings WHERE k='admin_pass_env'")
        if old and not security.check_password(config.ADMIN_PASS, json.loads(old["v"])):
            db.ex("UPDATE users SET pass_hash=? WHERE id=?", (security.hash_password(config.ADMIN_PASS), row["id"]))
            db.ex("DELETE FROM settings WHERE k='admin_pass_env'")
    if not db.one("SELECT 1 FROM settings WHERE k='admin_pass_env'"):
        db.ex("INSERT INTO settings(k, v) VALUES('admin_pass_env', ?)", (json.dumps(security.hash_password(config.ADMIN_PASS)),))
    for m in {x.strip().lower() for x in config.ADMIN_MORE.split(",")} - {"", u}:
        if not db.one("SELECT 1 FROM users WHERE username=?", (m,)):  # đã có thì không đụng, kể cả khi trùng tên khách
            db.ex("INSERT INTO users(username, pass_hash, role, created_at) VALUES(?,?,'admin',?)", (m, security.hash_password(config.ADMIN_PASS), db.now()))
            db.audit("system", "admin.add", m)


async def seed_demo() -> None:
    if db.one("SELECT 1 FROM suppliers"):
        return
    seed_demo_catalog()
    with supplier_sync.auto_map():
        for s in db.q("SELECT id FROM suppliers WHERE enabled=1"):
            await sync_supplier(s["id"])
    db.ex(
        "UPDATE products SET status='active', enabled=1, warranty_days=CASE WHEN category IN ('AI','Giải trí') THEN 30 ELSE 7 END"
    )
    for s in db.q("SELECT id FROM suppliers WHERE kind='demo' AND id%2=0"):
        demo_supplier._STATE.setdefault(s["id"], {}).update({"balance": 240000})
        await sync_supplier(s["id"])
    b = db.get_section("bank")
    b.update({"account": "0988100001", "owner": "NGUYEN VAN A", "webhook_token": secrets.token_hex(12)})
    db.put_section("bank", b)
    sample_data.pricing_setup()
    sample_data.create()
    t0 = db.now()
    rnd = random.Random(7)
    for i, (_bid, amt, txt) in enumerate(
        [(1, 150000, "CHUYEN TIEN"), (2, 50000, "NGUYEN VAN B CK"), (3, 200000, "NAP SHOPVY")]
    ):
        db.ex(
            "INSERT INTO bank_tx(tx_id, gate, amount, content, status, created_at) VALUES(?,?,?,?,?,?)",
            (f"FT26{rnd.randint(10**8, 10**9)}", "SePay", amt, txt, "unmatched", t0 - (i + 1) * 5000),
        )
