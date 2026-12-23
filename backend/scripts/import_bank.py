import json
import sqlite3
import sys
from pathlib import Path

import _bootstrap  # noqa: F401

from app.core import database as db

src = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else Path(__file__).resolve().parent.parent / "pro-upgrade-web" / "data" / "motnghin.db"
)
if not src.exists():
    sys.exit(f"Không thấy {src}")
with sqlite3.connect(f"file:{src}?mode=ro", uri=True) as conn:
    ref = {k: json.loads(v) for k, v in conn.execute("SELECT key, value FROM settings")}
db.init()
b = db.get_section("bank")
b.update(
    {
        "bank": "Vietcombank",
        "account": ref.get("bank_account", b["account"]),
        "owner": ref.get("bank_owner", b["owner"]),
        "vcb_login": ref.get("bank_login", ""),
        "vcb_pass": ref.get("bank_password", ""),
        "vcb_device": ref.get("bank_device_id", ""),
        "webhook_token": ref.get("payment_webhook_token", b.get("webhook_token", "")),
        "omo_key": ref.get("omo_api_key", ""),
        "expire_sec": int(ref.get("payment_timeout") or 300),
    }
)
db.put_section("bank", b)
print(
    "Đã nhập:",
    b["bank"],
    b["account"],
    b["owner"],
    "đăng nhập",
    b["vcb_login"],
    "Browser ID",
    b["vcb_device"][:8] + "...",
)
