"""Marketing: bảng dữ liệu, giá trị mặc định và dữ liệu mẫu.

`ensure()` chạy được nhiều lần (tạo nếu thiếu), gọi từ `database.init()` và từ mọi service marketing.
"""

import hashlib
import json
import secrets

from app.core import config
from app.core import database as db

DDL = """
CREATE TABLE IF NOT EXISTS marketing_settings (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  cooldown_days INTEGER NOT NULL DEFAULT 30,
  default_priority_mode TEXT NOT NULL DEFAULT 'never_first',
  updated_at INTEGER NOT NULL DEFAULT 0,
  google_client_id TEXT NOT NULL DEFAULT '',
  google_client_secret_enc TEXT NOT NULL DEFAULT '',
  warmup INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS organizations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  code TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  tier INTEGER NOT NULL DEFAULT 1,
  category TEXT NOT NULL DEFAULT '',
  website_url TEXT NOT NULL DEFAULT '',
  academic_calendar TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS contacts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT NOT NULL UNIQUE,
  organization_id INTEGER,
  department TEXT,
  cohort TEXT,
  source_type TEXT NOT NULL DEFAULT 'manual_text',
  source_detail TEXT NOT NULL DEFAULT '',
  tags TEXT NOT NULL DEFAULT '[]',
  status TEXT NOT NULL DEFAULT 'never_sent',
  send_count INTEGER NOT NULL DEFAULT 0,
  last_sent_at INTEGER,
  locked_by_campaign_id INTEGER,
  suppress_reason TEXT NOT NULL DEFAULT '',
  unsub_token TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL DEFAULT 0,
  updated_at INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_ct_status ON contacts(status, last_sent_at);
CREATE INDEX IF NOT EXISTS ix_ct_org ON contacts(organization_id);
CREATE INDEX IF NOT EXISTS ix_ct_lock ON contacts(locked_by_campaign_id);
CREATE INDEX IF NOT EXISTS ix_ct_src ON contacts(source_type);
CREATE INDEX IF NOT EXISTS ix_ct_token ON contacts(unsub_token);
CREATE TABLE IF NOT EXISTS import_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  source_type TEXT NOT NULL,
  source_name TEXT NOT NULL DEFAULT '',
  total_rows INTEGER NOT NULL DEFAULT 0,
  valid_new INTEGER NOT NULL DEFAULT 0,
  metadata_updated INTEGER NOT NULL DEFAULT 0,
  duplicates_skipped INTEGER NOT NULL DEFAULT 0,
  invalid_format INTEGER NOT NULL DEFAULT 0,
  actor TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS email_templates (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  category TEXT NOT NULL DEFAULT '',
  subject TEXT NOT NULL,
  body_html TEXT NOT NULL,
  body_text TEXT NOT NULL DEFAULT '',
  data TEXT NOT NULL DEFAULT '',
  updated_at INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sender_accounts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  label TEXT NOT NULL,
  provider TEXT NOT NULL DEFAULT 'smtp',
  credentials_encrypted TEXT NOT NULL DEFAULT '',
  from_name TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'active',
  daily_quota INTEGER NOT NULL DEFAULT 400,
  sent_today INTEGER NOT NULL DEFAULT 0,
  quota_day TEXT NOT NULL DEFAULT '',
  fail_streak INTEGER NOT NULL DEFAULT 0,
  next_probe_at INTEGER NOT NULL DEFAULT 0,
  last_error TEXT NOT NULL DEFAULT '',
  last_used_at INTEGER NOT NULL DEFAULT 0,
  vault_enc TEXT NOT NULL DEFAULT '',
  rest_until INTEGER NOT NULL DEFAULT 0,
  inbox_at INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS campaigns (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  template_id INTEGER,
  status TEXT NOT NULL DEFAULT 'draft',
  target_count INTEGER NOT NULL DEFAULT 0,
  sender_ids TEXT NOT NULL DEFAULT '[]',
  duration_hours REAL NOT NULL DEFAULT 0,
  rate_per_hour INTEGER NOT NULL DEFAULT 30,
  cooldown_override_days INTEGER,
  include_repeat INTEGER NOT NULL DEFAULT 0,
  filters TEXT NOT NULL DEFAULT '{}',
  vars TEXT NOT NULL DEFAULT '{}',
  stats_sent INTEGER NOT NULL DEFAULT 0,
  stats_failed INTEGER NOT NULL DEFAULT 0,
  stats_pending INTEGER NOT NULL DEFAULT 0,
  stats_skipped INTEGER NOT NULL DEFAULT 0,
  note TEXT NOT NULL DEFAULT '',
  start_at INTEGER NOT NULL DEFAULT 0,
  hour_from INTEGER NOT NULL DEFAULT 0,
  hour_to INTEGER NOT NULL DEFAULT 24,
  guard INTEGER NOT NULL DEFAULT 1,
  created_by TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL DEFAULT 0,
  started_at INTEGER NOT NULL DEFAULT 0,
  finished_at INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS campaign_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  campaign_id INTEGER NOT NULL,
  contact_id INTEGER NOT NULL,
  sender_account_id INTEGER,
  status TEXT NOT NULL DEFAULT 'pending',
  error_message TEXT NOT NULL DEFAULT '',
  attempts INTEGER NOT NULL DEFAULT 0,
  not_before INTEGER NOT NULL DEFAULT 0,
  sent_at INTEGER,
  created_at INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_cl_camp ON campaign_logs(campaign_id, status, id);
CREATE INDEX IF NOT EXISTS ix_cl_contact ON campaign_logs(contact_id);
CREATE INDEX IF NOT EXISTS ix_cl_sent ON campaign_logs(sent_at);
CREATE TABLE IF NOT EXISTS email_lots (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL UNIQUE,
  created_at INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS lot_contacts (
  lot_id INTEGER NOT NULL,
  contact_id INTEGER NOT NULL,
  PRIMARY KEY (lot_id, contact_id)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS ix_lot_ct ON lot_contacts(contact_id);
CREATE TABLE IF NOT EXISTS box_threads (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  acc_id INTEGER NOT NULL,
  contact_id INTEGER NOT NULL DEFAULT 0,
  campaign_id INTEGER NOT NULL DEFAULT 0,
  peer TEXT NOT NULL,
  name TEXT NOT NULL DEFAULT '',
  subject TEXT NOT NULL DEFAULT '',
  about TEXT NOT NULL DEFAULT '',
  last_at INTEGER NOT NULL DEFAULT 0,
  last_text TEXT NOT NULL DEFAULT '',
  last_self INTEGER NOT NULL DEFAULT 0,
  got INTEGER NOT NULL DEFAULT 0,
  sent INTEGER NOT NULL DEFAULT 0,
  files INTEGER NOT NULL DEFAULT 0,
  unread INTEGER NOT NULL DEFAULT 0,
  star INTEGER NOT NULL DEFAULT 0,
  done INTEGER NOT NULL DEFAULT 0,
  trash INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_bt_last ON box_threads(last_at);
CREATE INDEX IF NOT EXISTS ix_bt_peer ON box_threads(peer);
CREATE TABLE IF NOT EXISTS box_msgs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  thread_id INTEGER NOT NULL,
  acc_id INTEGER NOT NULL,
  mid TEXT NOT NULL,
  self INTEGER NOT NULL DEFAULT 0,
  addr TEXT NOT NULL DEFAULT '',
  name TEXT NOT NULL DEFAULT '',
  text TEXT NOT NULL DEFAULT '',
  html TEXT NOT NULL DEFAULT '',
  quote TEXT NOT NULL DEFAULT '',
  refs TEXT NOT NULL DEFAULT '',
  files TEXT NOT NULL DEFAULT '[]',
  status TEXT NOT NULL DEFAULT 'sent',
  error TEXT NOT NULL DEFAULT '',
  at INTEGER NOT NULL DEFAULT 0
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_bm_mid ON box_msgs(acc_id, mid);
CREATE INDEX IF NOT EXISTS ix_bm_th ON box_msgs(thread_id, at);
CREATE TABLE IF NOT EXISTS box_sync (
  acc_id INTEGER PRIMARY KEY,
  in_uid INTEGER NOT NULL DEFAULT 0,
  in_v TEXT NOT NULL DEFAULT '',
  out_uid INTEGER NOT NULL DEFAULT 0,
  out_v TEXT NOT NULL DEFAULT '',
  at INTEGER NOT NULL DEFAULT 0,
  ok_at INTEGER NOT NULL DEFAULT 0,
  error TEXT NOT NULL DEFAULT ''
);
CREATE TRIGGER IF NOT EXISTS tr_box_del AFTER DELETE ON box_threads BEGIN DELETE FROM box_msgs WHERE thread_id=OLD.id; END;
-- Xóa một email khỏi kho rồi nhập lại vẫn nhớ đã gửi mấy lần, để lần gửi đầu không bao giờ trùng người cũ
CREATE TABLE IF NOT EXISTS contact_gone (email TEXT PRIMARY KEY, n INTEGER NOT NULL, at INTEGER);
CREATE TRIGGER IF NOT EXISTS tr_ct_gone AFTER DELETE ON contacts WHEN OLD.send_count>0 BEGIN INSERT OR REPLACE INTO contact_gone(email, n, at) VALUES(OLD.email, OLD.send_count, OLD.last_sent_at); END;
CREATE TRIGGER IF NOT EXISTS tr_ct_back AFTER INSERT ON contacts WHEN EXISTS(SELECT 1 FROM contact_gone WHERE email=NEW.email) BEGIN
  UPDATE contacts SET send_count=(SELECT n FROM contact_gone WHERE email=NEW.email), last_sent_at=(SELECT at FROM contact_gone WHERE email=NEW.email), status=CASE WHEN status='never_sent' THEN 'sent' ELSE status END WHERE id=NEW.id;
  DELETE FROM contact_gone WHERE email=NEW.email; END;
CREATE TRIGGER IF NOT EXISTS tr_ct_lot AFTER DELETE ON contacts BEGIN DELETE FROM lot_contacts WHERE contact_id=OLD.id; END;
CREATE TRIGGER IF NOT EXISTS tr_lot_del AFTER DELETE ON email_lots BEGIN DELETE FROM lot_contacts WHERE lot_id=OLD.id; END;
"""

# Cột thêm sau, tự bổ sung cho máy đang chạy bản cũ
ADDED = [
    ("sender_accounts", "vault_enc", "TEXT NOT NULL DEFAULT ''"),
    ("sender_accounts", "rest_until", "INTEGER NOT NULL DEFAULT 0"),
    ("sender_accounts", "inbox_at", "INTEGER NOT NULL DEFAULT 0"),
    ("campaigns", "start_at", "INTEGER NOT NULL DEFAULT 0"),
    ("campaigns", "hour_from", "INTEGER NOT NULL DEFAULT 0"),
    ("campaigns", "hour_to", "INTEGER NOT NULL DEFAULT 24"),
    ("campaigns", "guard", "INTEGER NOT NULL DEFAULT 1"),
    ("sender_accounts", "run_id", "INTEGER NOT NULL DEFAULT 0"),
    ("campaign_logs", "msgid", "TEXT NOT NULL DEFAULT ''"),
    ("box_threads", "contact_id", "INTEGER NOT NULL DEFAULT 0"),
    ("box_threads", "campaign_id", "INTEGER NOT NULL DEFAULT 0"),
    ("campaigns", "tpl_name", "TEXT NOT NULL DEFAULT ''"),
    ("marketing_settings", "warmup", "INTEGER NOT NULL DEFAULT 1"),
    ("marketing_settings", "hour_from", "INTEGER NOT NULL DEFAULT 8"),
    ("marketing_settings", "hour_to", "INTEGER NOT NULL DEFAULT 17"),
    ("marketing_settings", "rate", "INTEGER NOT NULL DEFAULT 40"),
    ("marketing_settings", "gap_days", "INTEGER NOT NULL DEFAULT 7"),
    ("marketing_settings", "skip_same", "INTEGER NOT NULL DEFAULT 1"),
    ("box_sync", "fails", "INTEGER NOT NULL DEFAULT 0"),
    ("email_lots", "owner", "TEXT NOT NULL DEFAULT ''"),
    ("contacts", "name", "TEXT NOT NULL DEFAULT ''"),
    ("marketing_settings", "starter", "INTEGER NOT NULL DEFAULT 0"),
    ("marketing_settings", "letters", "INTEGER NOT NULL DEFAULT 0"),
    ("marketing_settings", "daily_max", "INTEGER NOT NULL DEFAULT 100"),
    ("marketing_settings", "max_gmails", "INTEGER NOT NULL DEFAULT 0"),
    ("marketing_settings", "box_sent", "INTEGER NOT NULL DEFAULT 0"),
    ("sender_accounts", "spam_at", "INTEGER NOT NULL DEFAULT 0"),  # lúc thấy thư của Gmail này rơi vào Spam, 0 là không
    ("sender_accounts", "spam_why", "TEXT NOT NULL DEFAULT ''"),
    ("sender_accounts", "spam_ok", "INTEGER NOT NULL DEFAULT 0"),  # lúc cho dùng lại: thư cũ hơn mốc này không tính nữa
    ("sender_accounts", "good_at", "INTEGER NOT NULL DEFAULT 0"),  # lần gần nhất thấy thư vào đúng hộp chính
    ("box_sync", "spam_uid", "INTEGER NOT NULL DEFAULT 0"),
    ("box_sync", "spam_v", "TEXT NOT NULL DEFAULT ''"),
]

# Mẫu có sẵn, sửa trong tab Mẫu thư: (tên, tiêu đề thư, các ô của phiếu báo giá)
SAMPLE_TEMPLATES = [
    (
        "Canva Pro 7 ngày",
        "Canva Pro 7 ngày chỉ 5.000đ",
        {
            "title": "Canva Pro 7 ngày",
            "logo": "/static/img/mail/p-canva.png",
            "body": "Đủ tính năng trả phí trong 7 ngày, vừa cho một bộ slide hay poster.",
            "items": [{"icon": "tag", "name": "Canva Pro 7 ngày", "price": "5.000đ"}, {"icon": "zap", "name": "Giao hàng", "price": "Ngay sau khi thanh toán"}, {"icon": "shield-check", "name": "Bảo hành", "price": "Đổi mới khi lỗi"}],
            "social": True,
            "btn": "Xem chi tiết và tham khảo thêm tại",
        },
    ),
    (
        "Tài khoản học lập trình",
        "Tài khoản công cụ lập trình cho đồ án",
        {
            "title": "Công cụ lập trình cho đồ án",
            "body": "Nhiều loại tài khoản có sẵn, giá ghi rõ từng gói trên web.",
            "items": [{"icon": "zap", "name": "Giao hàng", "price": "Ngay sau khi thanh toán"}, {"icon": "shield-check", "name": "Bảo hành", "price": "Theo từng gói"}],
            "social": True,
            "btn": "Xem chi tiết và tham khảo thêm tại",
        },
    ),
    (
        "Giới thiệu shop",
        "Tài khoản phần mềm giá tốt, giao ngay",
        {
            "title": "Tài khoản phần mềm giá tốt",
            "body": "Học tập, thiết kế, giải trí. Thanh toán xong là nhận ngay.",
            "items": [{"icon": "zap", "name": "Giao hàng", "price": "Tự động, mọi giờ"}, {"icon": "shield-check", "name": "Bảo hành", "price": "Đổi mới trong hạn"}],
            "social": True,
            "btn": "Xem chi tiết và tham khảo thêm tại",
        },
    ),
]
# Mẫu cũ còn nguyên bản (chưa ai sửa) thì thay bằng mẫu mới, mẫu đã sửa thì giữ nguyên nội dung
_OLD = ("32431f2df712982b13d8e55be6b9251a", "212dd70e250a615976fbd5a49d096b15", "5659489edc80b536fad9c32b26dac7dd")
_OLD_TEXT = ("580bbb23445defdb25e28dfeb10d7dab", "58ba384e5413b7dedff877676a3f34a6", "e15a3b5c9feb856fe72bf226b989d388")

_done = {"path": ""}


def new_token() -> str:
    return secrets.token_urlsafe(12)


def _templates(c) -> None:
    """Nạp mẫu có sẵn lần đầu; mẫu của bản cũ (chữ thường hoặc HTML) chuyển sang các ô của phiếu báo giá, giữ nội dung đã sửa."""
    from app.services.marketing import design, letters, pictures, render

    have = {r[1] for r in c.execute("PRAGMA table_info(email_templates)")}
    for col in ("body_text", "data"):
        if col not in have:
            c.execute(f"ALTER TABLE email_templates ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
    for i, subj, h, text in c.execute("SELECT id, subject, body_html, body_text FROM email_templates WHERE data=''").fetchall():
        text = text or render.to_text(h)
        kh, kt = hashlib.md5(h.encode()).hexdigest(), hashlib.md5(text.encode()).hexdigest()
        k = _OLD.index(kh) if kh in _OLD else _OLD_TEXT.index(kt) if kt in _OLD_TEXT else -1
        name, subj, d = SAMPLE_TEMPLATES[k] if k >= 0 else ("", subj, {"title": subj[:90], "body": text, "btn": "Xem chi tiết và tham khảo thêm tại"})
        c.execute("UPDATE email_templates SET subject=?, data=?, name=CASE WHEN ?<>'' THEN ? ELSE name END WHERE id=?", (subj, json.dumps(design.clean(d), ensure_ascii=False), name, name, i))
    letters.ensure(c)
    pictures.ensure(c)


def ensure() -> None:
    """Tạo bảng nếu thiếu, nạp dữ liệu mẫu một lần, gỡ khóa mồ côi. An toàn khi gọi lại."""
    p = str(config.DB_PATH)
    if _done["path"] == p:
        return
    c = db.connect()
    try:
        c.executescript(DDL)
        have = {r[1] for r in c.execute("PRAGMA table_info(marketing_settings)")}
        for col in ("google_client_id", "google_client_secret_enc"):
            if col not in have:
                c.execute(f"ALTER TABLE marketing_settings ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
        for tb, col, kind in ADDED:
            if col not in {r[1] for r in c.execute(f"PRAGMA table_info({tb})")}:
                c.execute(f"ALTER TABLE {tb} ADD COLUMN {col} {kind}")
        c.execute("CREATE INDEX IF NOT EXISTS ix_bt_ct ON box_threads(contact_id, last_at)")
        c.execute("CREATE INDEX IF NOT EXISTS ix_bt_run ON box_threads(campaign_id, contact_id)")
        c.execute("CREATE INDEX IF NOT EXISTS ix_bt_open ON box_threads(last_at) WHERE trash=0 AND done=0")
        c.execute("CREATE INDEX IF NOT EXISTS ix_cl_msgid ON campaign_logs(msgid) WHERE msgid<>''")
        c.execute("INSERT OR IGNORE INTO marketing_settings(id, cooldown_days, default_priority_mode, updated_at) VALUES(1, 30, 'never_first', ?)", (db.now(),))
        _templates(c)
        if c.execute("SELECT 1 FROM box_threads WHERE trash=1 LIMIT 1").fetchone():  # không còn thùng rác nên thư cũ trong đó hiện lại ở Tất cả (D-258)
            c.execute("UPDATE box_threads SET trash=0, unread=0 WHERE trash=1")
        # Khóa còn sót của chiến dịch đã dừng (tắt máy giữa chừng) thì nhả
        c.execute(
            "UPDATE contacts SET locked_by_campaign_id=NULL WHERE locked_by_campaign_id IS NOT NULL "
            "AND locked_by_campaign_id NOT IN (SELECT id FROM campaigns WHERE status='running')"
        )
        c.commit()
    finally:
        c.close()
    _done["path"] = p
