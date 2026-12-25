import copy
import json
import sqlite3
import threading
import time
from contextlib import contextmanager, suppress
from typing import Any, Dict, Iterator, List, Optional

from app.core import config

SCHEMA = "\nCREATE TABLE IF NOT EXISTS users (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  username TEXT UNIQUE NOT NULL,\n  pass_hash TEXT NOT NULL,\n  phone TEXT DEFAULT '',\n  role TEXT NOT NULL DEFAULT 'user',\n  grp TEXT NOT NULL DEFAULT 'retail',\n  balance INTEGER NOT NULL DEFAULT 0,\n  blocked INTEGER NOT NULL DEFAULT 0,\n  agent_request INTEGER NOT NULL DEFAULT 0,\n  note TEXT DEFAULT '',\n  created_at INTEGER NOT NULL,\n  last_seen INTEGER DEFAULT 0\n);\nCREATE TABLE IF NOT EXISTS sessions (\n  token TEXT PRIMARY KEY,\n  user_id INTEGER NOT NULL,\n  created_at INTEGER NOT NULL,\n  expires_at INTEGER NOT NULL,\n  ip TEXT DEFAULT ''\n);\nCREATE TABLE IF NOT EXISTS api_keys (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  user_id INTEGER NOT NULL,\n  name TEXT DEFAULT '',\n  prefix TEXT NOT NULL,\n  key_hash TEXT UNIQUE NOT NULL,\n  created_at INTEGER NOT NULL,\n  last_used INTEGER DEFAULT 0,\n  calls INTEGER DEFAULT 0,\n  revoked INTEGER NOT NULL DEFAULT 0\n);\nCREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT NOT NULL);\nCREATE TABLE IF NOT EXISTS product_guides (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  product_id INTEGER NOT NULL,\n  kind TEXT NOT NULL,\n  title TEXT NOT NULL DEFAULT '',\n  body TEXT NOT NULL DEFAULT '',\n  url TEXT NOT NULL DEFAULT '',\n  name TEXT NOT NULL DEFAULT '',\n  path TEXT NOT NULL DEFAULT '',\n  mime TEXT NOT NULL DEFAULT '',\n  size INTEGER NOT NULL DEFAULT 0,\n  buyers INTEGER NOT NULL DEFAULT 0,\n  sort INTEGER NOT NULL DEFAULT 0,\n  created_at INTEGER NOT NULL\n);\nCREATE INDEX IF NOT EXISTS ix_guides_product ON product_guides(product_id, sort);\nCREATE TABLE IF NOT EXISTS suppliers (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  name TEXT NOT NULL,\n  kind TEXT NOT NULL,\n  base_url TEXT DEFAULT '',\n  api_key TEXT DEFAULT '',\n  enabled INTEGER NOT NULL DEFAULT 1,\n  priority INTEGER NOT NULL DEFAULT 10,\n  poll_sec INTEGER NOT NULL DEFAULT 30,\n  warn_balance INTEGER NOT NULL DEFAULT 1000000,\n  balance INTEGER DEFAULT 0,\n  status TEXT DEFAULT 'new',\n  latency_ms INTEGER DEFAULT 0,\n  last_sync INTEGER DEFAULT 0,\n  last_error TEXT DEFAULT '',\n  fail_count INTEGER DEFAULT 0,\n  key_set_at INTEGER DEFAULT 0,\n  created_at INTEGER NOT NULL\n);\nCREATE TABLE IF NOT EXISTS supplier_items (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  supplier_id INTEGER NOT NULL,\n  code TEXT NOT NULL,\n  ext_id TEXT DEFAULT '',\n  title TEXT NOT NULL,\n  cost INTEGER NOT NULL DEFAULT 0,\n  prev_cost INTEGER NOT NULL DEFAULT 0,\n  cost_changed_at INTEGER DEFAULT 0,\n  stock INTEGER NOT NULL DEFAULT 0,\n  present INTEGER NOT NULL DEFAULT 1,\n  first_seen INTEGER NOT NULL,\n  last_seen INTEGER NOT NULL,\n  UNIQUE(supplier_id, code)\n);\nCREATE TABLE IF NOT EXISTS products (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  sku TEXT UNIQUE NOT NULL,\n  name TEXT NOT NULL,\n  category TEXT NOT NULL DEFAULT 'Khác',\n  description TEXT DEFAULT '',\n  status TEXT NOT NULL DEFAULT 'review',\n  enabled INTEGER NOT NULL DEFAULT 0,\n  retail_mode TEXT NOT NULL DEFAULT 'rule',\n  retail_pct REAL,\n  retail_fixed INTEGER,\n  agent_mode TEXT NOT NULL DEFAULT 'rule',\n  agent_pct REAL,\n  agent_fixed INTEGER,\n  warranty_days INTEGER NOT NULL DEFAULT 0,\n  max_qty INTEGER NOT NULL DEFAULT 20,\n  sort INTEGER NOT NULL DEFAULT 0,\n  sold INTEGER NOT NULL DEFAULT 0,\n  created_at INTEGER NOT NULL\n);\nCREATE TABLE IF NOT EXISTS product_sources (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  product_id INTEGER NOT NULL,\n  item_id INTEGER NOT NULL UNIQUE,\n  priority INTEGER NOT NULL DEFAULT 10,\n  enabled INTEGER NOT NULL DEFAULT 1\n);\nCREATE TABLE IF NOT EXISTS orders (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  code TEXT UNIQUE NOT NULL,\n  user_id INTEGER NOT NULL,\n  product_id INTEGER NOT NULL,\n  product_name TEXT NOT NULL,\n  qty INTEGER NOT NULL,\n  delivered INTEGER NOT NULL DEFAULT 0,\n  unit_price INTEGER NOT NULL,\n  total INTEGER NOT NULL,\n  cost_total INTEGER NOT NULL DEFAULT 0,\n  refund INTEGER NOT NULL DEFAULT 0,\n  status TEXT NOT NULL,\n  channel TEXT NOT NULL DEFAULT 'web',\n  grp TEXT NOT NULL DEFAULT 'retail',\n  client_ref TEXT,\n  error TEXT DEFAULT '',\n  accounts TEXT NOT NULL DEFAULT '[]',\n  warranty_until INTEGER DEFAULT 0,\n  created_at INTEGER NOT NULL,\n  updated_at INTEGER NOT NULL,\n  UNIQUE(user_id, client_ref)\n);\nCREATE INDEX IF NOT EXISTS ix_orders_created ON orders(created_at);\nCREATE INDEX IF NOT EXISTS ix_orders_user ON orders(user_id, created_at);\nCREATE TABLE IF NOT EXISTS order_parts (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  order_id INTEGER NOT NULL,\n  supplier_id INTEGER NOT NULL,\n  item_id INTEGER NOT NULL,\n  ref TEXT NOT NULL,\n  qty INTEGER NOT NULL,\n  unit_cost INTEGER NOT NULL,\n  ext_code TEXT DEFAULT '',\n  status TEXT NOT NULL,\n  attempts INTEGER NOT NULL DEFAULT 0,\n  error TEXT DEFAULT '',\n  created_at INTEGER NOT NULL\n);\nCREATE TABLE IF NOT EXISTS order_events (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  order_id INTEGER NOT NULL,\n  at REAL NOT NULL,\n  level TEXT NOT NULL DEFAULT 'info',\n  msg TEXT NOT NULL\n);\nCREATE TABLE IF NOT EXISTS wallet_tx (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  user_id INTEGER NOT NULL,\n  amount INTEGER NOT NULL,\n  balance_after INTEGER NOT NULL,\n  kind TEXT NOT NULL,\n  ref TEXT DEFAULT '',\n  note TEXT DEFAULT '',\n  actor TEXT DEFAULT '',\n  created_at INTEGER NOT NULL\n);\nCREATE INDEX IF NOT EXISTS ix_wallet_user ON wallet_tx(user_id, created_at);\nCREATE TABLE IF NOT EXISTS warranty_claims (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  order_id INTEGER NOT NULL,\n  user_id INTEGER NOT NULL,\n  kind TEXT NOT NULL,\n  qty INTEGER NOT NULL DEFAULT 1,\n  reason TEXT DEFAULT '',\n  status TEXT NOT NULL DEFAULT 'pending',\n  resolution TEXT DEFAULT '',\n  amount INTEGER NOT NULL DEFAULT 0,\n  new_code TEXT DEFAULT '',\n  admin_note TEXT DEFAULT '',\n  actor TEXT DEFAULT '',\n  created_at INTEGER NOT NULL,\n  resolved_at INTEGER DEFAULT 0\n);\nCREATE TABLE IF NOT EXISTS restock_waits (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  user_id INTEGER NOT NULL,\n  product_id INTEGER NOT NULL,\n  qty INTEGER NOT NULL DEFAULT 1,\n  created_at INTEGER NOT NULL,\n  notified_at INTEGER NOT NULL DEFAULT 0,\n  UNIQUE(user_id, product_id)\n);\nCREATE INDEX IF NOT EXISTS ix_waits_prod ON restock_waits(product_id, notified_at);\nCREATE TABLE IF NOT EXISTS claim_msgs (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  claim_id INTEGER NOT NULL,\n  sender TEXT NOT NULL,\n  text TEXT NOT NULL,\n  created_at INTEGER NOT NULL,\n  atts TEXT NOT NULL DEFAULT '[]',\n  reply_to INTEGER NOT NULL DEFAULT 0\n);\nCREATE TABLE IF NOT EXISTS claim_files (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  claim_id INTEGER NOT NULL,\n  who TEXT NOT NULL,\n  name TEXT NOT NULL,\n  mime TEXT NOT NULL,\n  size INTEGER NOT NULL,\n  stored TEXT NOT NULL,\n  msg_id INTEGER NOT NULL DEFAULT 0,\n  created_at INTEGER NOT NULL\n);\nCREATE INDEX IF NOT EXISTS ix_cfile_claim ON claim_files(claim_id);\nCREATE TABLE IF NOT EXISTS notifs (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  user_id INTEGER NOT NULL,\n  grp TEXT NOT NULL DEFAULT '',\n  title TEXT NOT NULL,\n  body TEXT NOT NULL DEFAULT '',\n  link TEXT NOT NULL DEFAULT '',\n  ref TEXT NOT NULL DEFAULT '',\n  created_at INTEGER NOT NULL,\n  read_at INTEGER NOT NULL DEFAULT 0\n);\nCREATE INDEX IF NOT EXISTS ix_notif_user ON notifs(user_id, id);\nCREATE INDEX IF NOT EXISTS ix_cmsg_claim ON claim_msgs(claim_id, id);\nCREATE INDEX IF NOT EXISTS ix_war_order ON warranty_claims(order_id);\nCREATE INDEX IF NOT EXISTS ix_war_status ON warranty_claims(status, created_at);\nCREATE TABLE IF NOT EXISTS topups (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  code TEXT UNIQUE NOT NULL,\n  user_id INTEGER NOT NULL,\n  amount INTEGER NOT NULL,\n  bonus INTEGER NOT NULL DEFAULT 0,\n  credited INTEGER NOT NULL DEFAULT 0,\n  status TEXT NOT NULL DEFAULT 'pending',\n  tx_ref TEXT DEFAULT '',\n  created_at INTEGER NOT NULL,\n  paid_at INTEGER DEFAULT 0\n);\nCREATE TABLE IF NOT EXISTS bank_tx (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  tx_id TEXT UNIQUE NOT NULL,\n  gate TEXT NOT NULL,\n  amount INTEGER NOT NULL,\n  content TEXT DEFAULT '',\n  status TEXT NOT NULL DEFAULT 'unmatched',\n  ref TEXT DEFAULT '',\n  created_at INTEGER NOT NULL\n);\nCREATE TABLE IF NOT EXISTS warranties (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  code TEXT UNIQUE NOT NULL,\n  order_id INTEGER NOT NULL,\n  user_id INTEGER NOT NULL,\n  reason TEXT NOT NULL,\n  detail TEXT DEFAULT '',\n  status TEXT NOT NULL DEFAULT 'new',\n  reply TEXT DEFAULT '',\n  created_at INTEGER NOT NULL,\n  updated_at INTEGER NOT NULL\n);\nCREATE TABLE IF NOT EXISTS audit (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  actor TEXT NOT NULL,\n  action TEXT NOT NULL,\n  target TEXT DEFAULT '',\n  detail TEXT DEFAULT '',\n  created_at INTEGER NOT NULL\n);\nCREATE INDEX IF NOT EXISTS ix_parts_order ON order_parts(order_id);\nCREATE INDEX IF NOT EXISTS ix_parts_status ON order_parts(status);\nCREATE INDEX IF NOT EXISTS ix_events_order ON order_events(order_id);\nCREATE INDEX IF NOT EXISTS ix_topups_status ON topups(status, created_at);\nCREATE INDEX IF NOT EXISTS ix_topups_user ON topups(user_id, id);\nCREATE INDEX IF NOT EXISTS ix_bank_status ON bank_tx(status);\nCREATE INDEX IF NOT EXISTS ix_bank_created ON bank_tx(created_at);\nCREATE INDEX IF NOT EXISTS ix_orders_status ON orders(status, updated_at);\nCREATE INDEX IF NOT EXISTS ix_orders_product ON orders(product_id);\nCREATE INDEX IF NOT EXISTS ix_claims_user ON warranty_claims(user_id, created_at);\nCREATE INDEX IF NOT EXISTS ix_audit_created ON audit(created_at);\nCREATE INDEX IF NOT EXISTS ix_users_created ON users(created_at);\nCREATE INDEX IF NOT EXISTS ix_wallet_kind ON wallet_tx(kind, created_at);\nCREATE INDEX IF NOT EXISTS ix_sessions_user ON sessions(user_id);\nCREATE INDEX IF NOT EXISTS ix_sources_product ON product_sources(product_id);\nCREATE TABLE IF NOT EXISTS login_log (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  user_id INTEGER NOT NULL,\n  at INTEGER NOT NULL,\n  ip TEXT NOT NULL DEFAULT '',\n  ua TEXT NOT NULL DEFAULT '',\n  device TEXT NOT NULL DEFAULT '',\n  os TEXT NOT NULL DEFAULT '',\n  browser TEXT NOT NULL DEFAULT '',\n  country TEXT NOT NULL DEFAULT '',\n  region TEXT NOT NULL DEFAULT '',\n  city TEXT NOT NULL DEFAULT ''\n);\nCREATE INDEX IF NOT EXISTS ix_loginlog_user ON login_log(user_id, at);\nCREATE TABLE IF NOT EXISTS cost_log (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  item_id INTEGER NOT NULL,\n  supplier_id INTEGER NOT NULL,\n  old_cost INTEGER NOT NULL,\n  new_cost INTEGER NOT NULL,\n  at INTEGER NOT NULL\n);\nCREATE INDEX IF NOT EXISTS ix_costlog_at ON cost_log(at);\nCREATE INDEX IF NOT EXISTS ix_costlog_item ON cost_log(item_id);\nCREATE TABLE IF NOT EXISTS sup_incidents (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  supplier_id INTEGER NOT NULL,\n  started_at INTEGER NOT NULL,\n  ended_at INTEGER NOT NULL DEFAULT 0,\n  kind TEXT NOT NULL DEFAULT 'down',\n  message TEXT DEFAULT '',\n  fails INTEGER NOT NULL DEFAULT 1\n);\nCREATE INDEX IF NOT EXISTS ix_inc_sup ON sup_incidents(supplier_id, started_at);\n\nCREATE TABLE IF NOT EXISTS sup_ledger (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  supplier_id INTEGER NOT NULL,\n  kind TEXT NOT NULL,\n  amount INTEGER NOT NULL,\n  balance_after INTEGER NOT NULL DEFAULT 0,\n  at INTEGER NOT NULL,\n  note TEXT NOT NULL DEFAULT '',\n  order_id INTEGER NOT NULL DEFAULT 0,\n  part_id INTEGER NOT NULL DEFAULT 0,\n  auto INTEGER NOT NULL DEFAULT 1\n);\nCREATE INDEX IF NOT EXISTS ix_sl_sup ON sup_ledger(supplier_id, at, id);\nCREATE INDEX IF NOT EXISTS ix_sl_part ON sup_ledger(part_id);\n\nCREATE TABLE IF NOT EXISTS local_items (\n  supplier_id INTEGER NOT NULL,\n  code TEXT NOT NULL,\n  title TEXT NOT NULL,\n  cost INTEGER NOT NULL DEFAULT 0,\n  PRIMARY KEY(supplier_id, code)\n);\nCREATE TABLE IF NOT EXISTS local_stock (\n  id INTEGER PRIMARY KEY AUTOINCREMENT,\n  supplier_id INTEGER NOT NULL,\n  code TEXT NOT NULL,\n  line TEXT NOT NULL,\n  sold_ref TEXT DEFAULT NULL,\n  created_at INTEGER NOT NULL\n);\nCREATE INDEX IF NOT EXISTS ix_local_stock ON local_stock(supplier_id, code, sold_ref);"
# Sự kiện báo cho quản trị: (Telegram, email, chuông, nổi trên màn hình); None là kênh đó không dùng (D-217)
EVENTS: Dict[str, tuple] = {
    "fail": (True, True, True, True),
    "short": (True, True, True, True),
    "unmatched": (True, False, True, True),
    "warranty": (True, False, True, True),
    "supplier": (True, True, True, True),
    "bank": (True, True, True, True),
    "order": (False, False, True, True),
    "topup": (True, False, True, True),
    "newuser": (False, False, True, True),
    "expired": (False, False, True, False),
    "stock": (False, False, True, False),
    "cost": (True, False, True, None),
    "risk": (True, False, True, True),
    "security": (True, False, True, False),
    "team_new": (True, True, True, True),
    "team_soon": (True, True, True, True),
    "team_fund": (True, False, True, False),
}
WEB_EVENTS = tuple(EVENTS)


def _ch(i: int) -> Dict[str, bool]:
    return {k: bool(v[i]) for k, v in EVENTS.items()}


DEFAULT_SETTINGS: Dict[str, Any] = {
    "site": {"url": "", "auto": ""},
    "shop": {
        "name": "motnghin",
        "slogan": "Tài khoản số giao ngay",
        "zalo": "",
        "telegram": "",
        "phone": "",
        "notice_on": False,
        "notice_title": "Thông báo",
        "notice_body": "",
        "maintenance": False,
        "faq": [],
        "about": "",
        "company": "",
        "tax_id": "",
        "email": "",
        "address": "",
        "hours": "",
        "view": "card",
        "group": "",
        "help_steps": [
            "Gửi yêu cầu: vào mục Hỗ trợ, chọn đơn hàng gặp vấn đề và mô tả ngắn gọn.",
            "Chúng tôi tiếp nhận: phản hồi trong ngày, có thể xin thêm hình ảnh hoặc thông tin.",
            "Đồng ý và xử lý: đổi tài khoản hoặc hoàn tiền theo chính sách bảo hành, bạn nhận thông báo khi xong.",
        ],
        "glass_on": False,
        "glass": 60,
        "hero_on": True,
        "hero_title": "Tài khoản cao cấp, giá tốt, giao ngay",
        "hero_sub": "Bảo hành đổi tài khoản khi gặp lỗi, hỗ trợ nhanh mỗi ngày, hàng luôn sẵn.",
        "hero_perks": ["Giao ngay sau khi thanh toán", "Bảo hành theo từng gói", "Chỉ từ {gia}"],
        "hero_btn": "Xem sản phẩm",
        "hero_help": "Gửi yêu cầu hỗ trợ",
        "platforms": {},
        "policy": {"warranty": "", "refund": "", "terms": "", "privacy": ""},
        "categories": ["Thiết kế & Video", "AI", "Giải trí", "Văn phòng", "Học tập", "Khác"],
    },
    "stk": {},
    "promo": {"on": False, "title": "", "text": "", "badge": "", "pct": 0, "cat": "", "ends_at": 0, "tone": "green"},
    "pricing": {
        "retail_pct": 40,
        "agent_pct": 20,
        "mode": "up",
        "step": 1000,
        "min_profit": 1000,
        "agent_min_profit": 500,
        "cats": {},
        "base_kind": "pct",
        "base_tiers": [],
        "base_add": 0,
        "rules": [],
        "routing": "priority",
        "on_cost_up": "auto",
    },
    "bank": {
        "bank": "Vietcombank",
        "account": "",
        "owner": "",
        "expire_sec": 300,
        "webhook_token": "",
        "vcb_login": "",
        "vcb_pass": "",
        "vcb_device": "",
        "omo_key": "",
    },
    "wallet": {
        "min_topup": 10000,
        "max_topup": 50000000,
        "bonus_default": 0,
        "cust_mid": 1000000,
        "cust_big": 5000000,
        "tiers": [{"from": 200000, "pct": 2}, {"from": 500000, "pct": 4}, {"from": 1000000, "pct": 6}],
    },
    "agent": {"api_on": True, "rate_per_min": 120, "order_per_min": 30, "max_qty": 100, "auto_approve": False},
    "audit": {"keep_days": 30},
    "acct": {"sep": "auto", "c1": "Tài khoản", "c2": "Mật khẩu", "link": True},
    "splash": {"on": True, "ms": 2000, "effect": "pop", "boot": True, "login": False, "admin": False},
    "feats": {
        "list": [
            {"t": "Giao tự động", "i": "zap", "c": "#1971c2"},
            {"t": "Bảo hành đủ hạn", "i": "shield", "c": "#2f9e44"},
            {"t": "Chính chủ", "i": "user", "c": "#7048e8"},
            {"t": "Tài khoản riêng", "i": "lock", "c": "#0c8599"},
            {"t": "Dùng chung", "i": "users", "c": "#868e96"},
            {"t": "Gia hạn được", "i": "refresh-cw", "c": "#1971c2"},
            {"t": "Hạn 1 tháng", "i": "clock", "c": "#e8590c"},
            {"t": "Hạn 1 năm", "i": "calendar-check", "c": "#e8590c"},
            {"t": "Mới về", "i": "star", "c": "#d9480f"},
            {"t": "Giá tốt", "i": "percent", "c": "#c2255c"},
        ]
    },
    "google": {"client_id": ""},
    "mail": {
        "on": False,
        "user": "",
        "pass": "",
        "from_name": "",
        "events": {"welcome": True, "order": True, "topup": True, "warranty": True, "restock": True},
        "tpl": {},
        "tpl_common": {},
        "owner": "",
        "owner_events": _ch(1),
    },
    "risk": {
        "min_margin": 8,
        "days": 30,
        "prod_rate": 15,
        "prod_min": 3,
        "sup_rate": 10,
        "sup_min": 5,
        "user_claims": 3,
        "user_rate": 30,
        "auto_hide": False,
        "auto_user": False,
        "cost_watch": True,
        "cost_alert_pct": 10,
        "cost_fast_n": 3,
        "cost_fast_hours": 24,
        "cost_drop_pct": 25,
        "src_act": "warn",
        "src_jump": 30,
        "src_fail": 15,
        "src_min": 20,
    },
    "ops": {
        "show": "wallet",
        "short": "wait",
        "hold_min": 120,
        "short_msg": "Hệ thống đang quá tải, hiện chỉ mua được tối đa {n}.",
        "refund_msg": "Hệ thống đang quá tải, nhận được {k}/{q}, hoàn {amount} vào ví.",
        "wait_on": True,
        "notif_popup": True,
        "notif_sound": True,
        "notif_volume": 60,
        "web_events": _ch(2),
        "pop_events": _ch(3),
        "team_before": 30,
    },
    "telegram": {
        "on": False,
        "token": "",
        "chat_id": "",
        "events": _ch(0),
    },
}
SECRET_FIELDS = {"bank": ["webhook_token", "vcb_pass", "omo_key"], "telegram": ["token"], "mail": ["pass"]}


def now() -> int:
    return int(time.time())


def connect() -> sqlite3.Connection:
    c = sqlite3.connect(str(config.DB_PATH), timeout=15, isolation_level=None, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA busy_timeout=15000")
    return c


def migrate_notice() -> None:
    c = connect()
    try:
        rows = {
            r[0]: json.loads(r[1] or "{}")
            for r in c.execute("SELECT k, v FROM settings WHERE k IN ('ops','telegram','mail')")
        }
        ops = rows.get("ops") or {}
        if not any(k in ops for k in ("own_tg", "own_mail", "own_to", "wait_mail")):
            return
        tg, ml = (rows.get("telegram") or {}, rows.get("mail") or {})
        ev = tg.get("events") or {}
        if ops.get("own_tg", True):
            ev.update({"short": True, "risk": True, "fail": True})
        else:
            ev.update({"short": False, "risk": False})
        tg["events"] = ev
        oe = ml.get("owner_events") or {}
        if ops.get("own_mail"):
            oe.update({"short": True, "risk": True, "fail": True, "supplier": True})
            ml["owner"] = (ops.get("own_to") or ml.get("user") or "").strip()
        ml["owner_events"] = oe
        for k in ("own_tg", "own_mail", "own_to", "wait_mail"):
            ops.pop(k, None)
        for k, v in (("ops", ops), ("telegram", tg), ("mail", ml)):
            c.execute(
                "INSERT INTO settings(k, v) VALUES(?, ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",
                (k, json.dumps(v, ensure_ascii=False)),
            )
        c.commit()
    finally:
        c.close()


def _seal_supplier_keys(c) -> None:
    """Khóa API nhà cung cấp cũ lưu dạng thô: mã hóa tại chỗ một lần."""
    from app.core import security

    for r in c.execute("SELECT id, api_key FROM suppliers WHERE api_key<>'' AND api_key NOT LIKE 'v2.%'").fetchall():
        c.execute("UPDATE suppliers SET api_key=? WHERE id=?", (security.seal(r[1]), r[0]))
    c.commit()


def init() -> None:
    c = connect()
    c.executescript(SCHEMA)
    c.execute("CREATE TABLE IF NOT EXISTS bank_seen(tx_id TEXT PRIMARY KEY)")
    scols = [r[1] for r in c.execute("PRAGMA table_info(suppliers)")]
    if "contact" not in scols:
        c.execute("ALTER TABLE suppliers ADD COLUMN contact TEXT NOT NULL DEFAULT ''")
    cols = [r[1] for r in c.execute("PRAGMA table_info(products)")]
    if "image" not in cols:
        c.execute("ALTER TABLE products ADD COLUMN image TEXT NOT NULL DEFAULT ''")
    if "badges" not in cols:
        c.execute("ALTER TABLE products ADD COLUMN badges TEXT NOT NULL DEFAULT '[]'")
    if "icon" not in cols:
        c.execute("ALTER TABLE products ADD COLUMN icon TEXT NOT NULL DEFAULT ''")
    c.execute("UPDATE topups SET status='expired' WHERE status='cancelled'")
    c.execute("UPDATE claim_msgs SET text='Yêu cầu đã được hủy.' WHERE sender='sys' AND (text LIKE 'Khách đã hủy yêu cầu%' OR text LIKE 'Yêu cầu đã được hủy. %')")
    for kind, lbl in (("hoàn tiền", "hoàn tiền"), ("", "đổi sản phẩm mới")):
        c.execute(
            "UPDATE claim_msgs SET text=? WHERE sender='sys' AND (text LIKE 'Shop đã nhận%' OR text LIKE '%nhà cung cấp%') AND text LIKE ?",
            ("Chúng tôi đã tiếp nhận yêu cầu " + lbl + ". Yêu cầu đang được hệ thống xử lý, thường có phản hồi từ vài giờ đến 1 ngày làm việc. Kết quả sẽ được thông báo ngay tại đây.", "%" + kind + "%"),
        )
    if "use" not in [r[1] for r in c.execute("PRAGMA table_info(supplier_items)")]:
        c.execute("ALTER TABLE supplier_items ADD COLUMN use INTEGER NOT NULL DEFAULT 1")
    for tbl, col, ddl in (
        ("suppliers", "pull_seq", "INTEGER NOT NULL DEFAULT 0"),
        ("suppliers", "logo", "TEXT NOT NULL DEFAULT ''"),
        ("supplier_items", "cost_pull", "INTEGER NOT NULL DEFAULT 0"),
        ("supplier_items", "stock_pull", "INTEGER NOT NULL DEFAULT 0"),
        ("supplier_items", "prev_stock", "INTEGER NOT NULL DEFAULT 0"),
        ("api_keys", "can_buy", "INTEGER NOT NULL DEFAULT -1"),
        ("api_keys", "ips", "TEXT NOT NULL DEFAULT ''"),
        ("api_keys", "last_ip", "TEXT NOT NULL DEFAULT ''"),
        ("supplier_items", "need", "TEXT NOT NULL DEFAULT ''"),
        ("orders", "buyer", "TEXT NOT NULL DEFAULT ''"),
        ("orders", "hold_until", "INTEGER NOT NULL DEFAULT 0"),
        ("orders", "hold_need", "INTEGER NOT NULL DEFAULT 0"),
        ("orders", "hold_sup", "INTEGER NOT NULL DEFAULT 0"),
        ("orders", "hold_plan", "TEXT NOT NULL DEFAULT ''"),
        ("order_parts", "checked_at", "INTEGER NOT NULL DEFAULT 0"),
        ("cost_log", "pull", "INTEGER NOT NULL DEFAULT 0"),
        ("suppliers", "tags", "TEXT NOT NULL DEFAULT '[]'"),
        ("local_stock", "origin", "TEXT NOT NULL DEFAULT ''"),
        ("local_stock", "cost", "INTEGER NOT NULL DEFAULT 0"),
    ):
        if col not in [r[1] for r in c.execute(f"PRAGMA table_info({tbl})")]:
            c.execute(f"ALTER TABLE {tbl} ADD COLUMN {col} {ddl}")
    ucols = [r[1] for r in c.execute("PRAGMA table_info(users)")]
    for col, ddl in (
        ("last_login", "INTEGER NOT NULL DEFAULT 0"),
        ("last_ip", "TEXT NOT NULL DEFAULT ''"),
        ("login_count", "INTEGER NOT NULL DEFAULT 0"),
        ("pass_changed", "INTEGER NOT NULL DEFAULT 0"),
        ("pass_plain", "TEXT NOT NULL DEFAULT ''"),
        ("email", "TEXT NOT NULL DEFAULT ''"),
        ("email_verified", "INTEGER NOT NULL DEFAULT 0"),
        ("mail_off", "INTEGER NOT NULL DEFAULT 0"),
        ("war_off", "INTEGER NOT NULL DEFAULT 0"),
        ("notif_prefs", "TEXT NOT NULL DEFAULT ''"),
        ("full_name", "TEXT NOT NULL DEFAULT ''"),
        ("picture", "TEXT NOT NULL DEFAULT ''"),
    ):
        if col not in ucols:
            c.execute(f"ALTER TABLE users ADD COLUMN {col} {ddl}")
    for r in c.execute(
        "SELECT id, email FROM users WHERE note LIKE 'google:%' AND username LIKE 'g.%' AND email LIKE '%@%' AND role!='admin'"
    ).fetchall():
        if not c.execute("SELECT 1 FROM users WHERE username=? AND id!=?", (r[1].lower(), r[0])).fetchone():
            c.execute("UPDATE users SET username=? WHERE id=?", (r[1].lower(), r[0]))
    for col, ddl in (
        ("sold_mode", "TEXT NOT NULL DEFAULT 'real'"),
        ("sold_base", "INTEGER NOT NULL DEFAULT 0"),
        ("sold_min", "INTEGER NOT NULL DEFAULT 0"),
        ("sold_max", "INTEGER NOT NULL DEFAULT 0"),
        ("sold_rhythm", "TEXT NOT NULL DEFAULT 'even'"),
        ("sold_start", "INTEGER NOT NULL DEFAULT 0"),
    ):
        if col not in cols:
            c.execute(f"ALTER TABLE products ADD COLUMN {col} {ddl}")
    wcols = [r[1] for r in c.execute("PRAGMA table_info(warranty_claims)")]
    for col in ("admin_seen", "user_seen"):
        if wcols and col not in wcols:
            c.execute(f"ALTER TABLE warranty_claims ADD COLUMN {col} INTEGER NOT NULL DEFAULT 0")
    mcols = [r[1] for r in c.execute("PRAGMA table_info(claim_msgs)")]
    for col, ddl in (("atts", "TEXT NOT NULL DEFAULT '[]'"), ("reply_to", "INTEGER NOT NULL DEFAULT 0")):
        if mcols and col not in mcols:
            c.execute(f"ALTER TABLE claim_msgs ADD COLUMN {col} {ddl}")
    if mcols and "actor" not in mcols:  # ai trong nhóm quản trị đã nhắn (D-244); tin cũ tìm lại trong Nhật ký
        c.execute("ALTER TABLE claim_msgs ADD COLUMN actor TEXT NOT NULL DEFAULT ''")
        c.execute("UPDATE claim_msgs SET actor=COALESCE((SELECT a.actor FROM audit a WHERE a.action IN ('warranty.say','warranty.open') AND a.detail='#'||claim_msgs.claim_id AND a.created_at BETWEEN claim_msgs.created_at-1 AND claim_msgs.created_at+3 LIMIT 1),'') WHERE sender='admin'")
    if "accent" not in cols:
        c.execute("ALTER TABLE products ADD COLUMN accent TEXT NOT NULL DEFAULT ''")
    if "price_rule" not in cols:
        c.execute("ALTER TABLE products ADD COLUMN price_rule TEXT NOT NULL DEFAULT ''")
    if "show_mode" not in cols:
        c.execute("ALTER TABLE products ADD COLUMN show_mode TEXT NOT NULL DEFAULT ''")
    if "max_cost" not in cols:
        c.execute("ALTER TABLE products ADD COLUMN max_cost INTEGER NOT NULL DEFAULT 0")
    if "route" not in cols:
        c.execute("ALTER TABLE products ADD COLUMN route TEXT NOT NULL DEFAULT ''")
    c.execute("UPDATE settings SET v=REPLACE(v, '\"hero_help\": \"Liên hệ hỗ trợ\"', '\"hero_help\": \"Gửi yêu cầu hỗ trợ\"') WHERE k='shop'")
    c.execute("UPDATE products SET status='active' WHERE status='review'")
    c.execute("UPDATE suppliers SET name='Kho riêng' WHERE kind='local' AND name='Nhập tay'")
    c.execute("CREATE INDEX IF NOT EXISTS ix_items_first ON supplier_items(first_seen)")
    _seal_supplier_keys(c)
    c.commit()
    c.close()
    migrate_notice()
    from app.services.marketing import schema as _mk

    _mk.ensure()


def _d(r: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    return dict(r) if r is not None else None


_tls = threading.local()


def _reader() -> sqlite3.Connection:
    """Mỗi luồng giữ sẵn một kết nối để đọc: mở kết nối mới tốn gần nửa mili giây, một màn có thể đọc hàng trăm lần."""
    p = str(config.DB_PATH)
    if getattr(_tls, "path", None) != p:
        _drop()
        _tls.conn, _tls.path = connect(), p
    return _tls.conn


def _drop() -> None:
    c = getattr(_tls, "conn", None)
    _tls.conn = _tls.path = None
    if c is not None:
        c.close()


def _read(sql: str, args: tuple, many: bool) -> Any:
    try:
        cur = _reader().execute(sql, args)
        try:
            return cur.fetchall() if many else cur.fetchone()
        finally:
            cur.close()  # trả khóa đọc ngay, không giữ bản cũ của dữ liệu
    except sqlite3.Error:
        _drop()
        raise


def q(sql: str, args: tuple = ()) -> List[Dict[str, Any]]:
    return [dict(r) for r in _read(sql, args, True)]


def one(sql: str, args: tuple = ()) -> Optional[Dict[str, Any]]:
    return _d(_read(sql, args, False))


def ex(sql: str, args: tuple = ()) -> int:
    c = connect()
    try:
        cur = c.execute(sql, args)
        return cur.lastrowid
    finally:
        c.close()


@contextmanager
def tx() -> Iterator[sqlite3.Connection]:
    c = connect()
    try:
        c.execute("BEGIN IMMEDIATE")
        yield c
        c.execute("COMMIT")
    except Exception:
        c.execute("ROLLBACK")
        raise
    finally:
        c.close()


def _merge(base: Dict[str, Any], over: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(base.get(k), dict) and (k not in ("cats", "tpl")):
            out[k] = _merge(base[k], v)
        else:
            out[k] = v
    return out


_SET_CACHE: Dict[str, Any] = {}
_SET_GEN = [0]


def get_settings() -> Dict[str, Any]:
    c = _SET_CACHE
    if c.get("v") is not None and time.time() - c.get("t", 0) < 30:
        return copy.deepcopy(c["v"])
    gen = _SET_GEN[0]
    rows = {r["k"]: json.loads(r["v"]) for r in q("SELECT k, v FROM settings")}
    v = {k: _merge(v, rows.get(k, {})) for k, v in DEFAULT_SETTINGS.items()}
    if gen == _SET_GEN[0]:  # có người vừa lưu trong lúc đọc thì không giữ bản cũ
        c["v"], c["t"] = (v, time.time())
    return copy.deepcopy(v)


def get_section(name: str) -> Dict[str, Any]:
    return get_settings()[name]


def put_section(name: str, value: Dict[str, Any]) -> None:
    ex(
        "INSERT INTO settings(k, v) VALUES(?, ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v",
        (name, json.dumps(value, ensure_ascii=False)),
    )
    _SET_GEN[0] += 1  # xóa đệm SAU khi ghi, nếu không luồng đọc xen giữa sẽ nạp lại bản cũ
    _SET_CACHE.clear()


def audit(actor: str, action: str, target: str = "", detail: str = "") -> None:
    ex(
        "INSERT INTO audit(actor, action, target, detail, created_at) VALUES(?,?,?,?,?)",
        (actor, action, target, detail[:500], now()),
    )


def audit_purge() -> int:
    days = int(get_section("audit").get("keep_days") or 0)
    if days <= 0:
        return 0
    return ex("DELETE FROM audit WHERE created_at < ?", (now() - days * 86400,))


def wallet_change(
    c: sqlite3.Connection, user_id: int, amount: int, kind: str, ref: str = "", note: str = "", actor: str = ""
) -> int:
    row = c.execute("SELECT balance FROM users WHERE id=?", (user_id,)).fetchone()
    if row is None:
        raise ValueError("Không tìm thấy tài khoản")
    after = int(row["balance"]) + int(amount)
    if after < 0:
        raise ValueError("Số dư không đủ")
    c.execute("UPDATE users SET balance=? WHERE id=?", (after, user_id))
    c.execute(
        "INSERT INTO wallet_tx(user_id, amount, balance_after, kind, ref, note, actor, created_at) VALUES(?,?,?,?,?,?,?,?)",
        (user_id, amount, after, kind, ref, note, actor, now()),
    )
    return after


def backup_dir():
    d = config.DATA_DIR / "backup"
    d.mkdir(parents=True, exist_ok=True)
    return d


def backup_now(keep: int = 7) -> str:
    name = "motnghin-" + time.strftime("%Y%m%d-%H%M%S") + ".db"
    dst = backup_dir() / name
    src = connect()
    out = sqlite3.connect(str(dst))
    try:
        src.backup(out)
    finally:
        out.close()
        src.close()
    files = sorted(backup_dir().glob("motnghin-*.db"))
    for f in files[:-keep]:
        with suppress(OSError):
            f.unlink()
    return name


def backup_list():
    return [
        {"name": f.name, "size": f.stat().st_size, "at": int(f.stat().st_mtime)}
        for f in sorted(backup_dir().glob("motnghin-*.db"), reverse=True)
    ]
