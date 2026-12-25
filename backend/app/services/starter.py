"""Bộ sản phẩm gốc CapCut và Canva (D-245): có sẵn tên, mô tả, bảo hành. Gắn nguồn vào là khách thấy và mua được, chưa gắn thì khách không thấy.
Tạo đúng một lần; sản phẩm thật đã có cùng tên thì bỏ qua, đã xóa thì không tạo lại."""

from app.core import database as db
from app.services.catalog import guess_category, merge_key

_CAPCUT = "Dùng đủ tính năng Pro của CapCut trên điện thoại và máy tính: hiệu ứng, bộ lọc, mẫu Pro, xuất video 4K không dính logo."
_CANVA = "Dùng đủ tính năng Pro của Canva: kho ảnh, phông chữ và mẫu Pro, xóa nền ảnh, đổi cỡ thiết kế một chạm, bộ thương hiệu."
_HOW = "\n\nCách nhận: tài khoản hiện ngay trong đơn sau khi thanh toán.\nLưu ý: không đổi mật khẩu, không thêm người khác vào tài khoản."
# mã, tên, câu đầu mô tả, số ngày bảo hành
PRODUCTS = [
    ("CAPCUT-7D", "CapCut Pro 7 ngày", "Gói ngắn để dựng vài video hoặc dùng thử bản Pro.", _CAPCUT, 7),
    ("CAPCUT-14D", "CapCut Pro 14 ngày", "Hai tuần dùng Pro, vừa cho một đợt làm nội dung.", _CAPCUT, 14),
    ("CAPCUT-1M", "CapCut Pro 1 tháng", "Gói một tháng cho người dựng video thường xuyên.", _CAPCUT, 30),
    ("CAPCUT-1Y", "CapCut Pro 1 năm", "Dùng cả năm, không phải gia hạn từng tháng.", _CAPCUT, 30),
    ("CANVA-1M", "Canva Pro 1 tháng", "Gói một tháng cho slide, poster, bài đăng mạng xã hội.", _CANVA, 30),
    ("CANVA-1Y", "Canva Pro 1 năm", "Dùng cả năm học hoặc cả năm làm việc.", _CANVA, 30),
]


def ensure() -> int:
    if db.one("SELECT 1 FROM settings WHERE k='starter_products'"):
        return 0
    have = {merge_key(r["name"]) for r in db.q("SELECT name FROM products WHERE sku NOT LIKE 'THU-%'")}
    n = 0
    for sku, name, lead, body, days in PRODUCTS:
        if merge_key(name) in have or db.one("SELECT 1 FROM products WHERE sku=?", (sku,)):
            continue
        db.ex(
            "INSERT INTO products(sku, name, category, description, status, enabled, retail_mode, warranty_days, max_qty, created_at) VALUES(?,?,?,?,'active',1,'rule',?,20,?)",
            (sku, name, guess_category(name), f"{lead}\n{body}{_HOW}", days, db.now()),
        )
        n += 1
    db.ex("INSERT OR IGNORE INTO settings(k, v) VALUES('starter_products', '1')")
    return n


_ALSO = {"capcut": "Có hiệu ứng, bộ lọc, mẫu Pro và xuất video 4K không dính logo.", "canva": "Có kho ảnh, phông chữ, mẫu Pro, xóa nền ảnh và đổi cỡ thiết kế một chạm."}
# tên mẫu, tiêu đề thư, lời mở đầu
MAILS = [
    ("Canva Pro 14 ngày", "Canva Pro 14 ngày cho đợt làm slide tới", "Hai tuần dùng đủ bản Pro, vừa cho một đợt thuyết trình hoặc chạy sự kiện."),
    ("Canva Pro 1 tháng", "Canva Pro 1 tháng, nhận ngay sau khi thanh toán", "Một tháng thoải mái làm slide, poster và bài đăng."),
    ("Canva Pro 1 năm", "Canva Pro 1 năm, dùng trọn năm học", "Mua một lần dùng cả năm, không phải nhớ gia hạn."),
    ("CapCut Pro 7 ngày", "CapCut Pro 7 ngày để dựng xong video tuần này", "Cần bản Pro cho vài video thì gói 7 ngày là đủ."),
    ("CapCut Pro 14 ngày", "CapCut Pro 14 ngày cho một đợt làm video", "Hai tuần dùng đủ hiệu ứng Pro cho đồ án hoặc kênh của bạn."),
    ("CapCut Pro 1 tháng", "CapCut Pro 1 tháng, nhận ngay sau khi thanh toán", "Dựng video đều mỗi tuần thì gói một tháng hợp nhất."),
    ("CapCut Pro 6 tháng", "CapCut Pro 6 tháng, dùng trọn một kỳ học", "Sáu tháng liền không phải gia hạn."),
    ("CapCut Pro 1 năm", "CapCut Pro 1 năm, dựng video cả năm", "Mua một lần dùng cả năm, đăng video đều không lo gián đoạn."),
]


def mails() -> int:
    """Tám mẫu thư CapCut và Canva, thêm đúng một lần. Dòng giá gắn với sản phẩm nên lúc gửi luôn đúng giá đang bán."""
    import json

    from app.services.marketing import design, schema

    schema.ensure()
    if db.one("SELECT starter FROM marketing_settings WHERE id=1")["starter"]:
        return 0
    prod = {merge_key(r["name"]): r["id"] for r in db.q("SELECT id, name FROM products WHERE sku NOT LIKE 'THU-%' AND status<>'archived' ORDER BY id DESC")}
    have = {merge_key(r["name"]) for r in db.q("SELECT name FROM email_templates")}
    n = 0
    for name, subj, lead in MAILS:
        k = merge_key(name)
        if k in have:
            continue
        app = "capcut" if k.startswith("capcut") else "canva"
        pid = prod.get(k, 0)
        items = [{"pid": pid, "icon": "tag", "name": "" if pid else name, "price": "" if pid else "Xem trên web"}, {"icon": "zap", "name": "Giao hàng", "price": "Ngay sau khi thanh toán"}, {"icon": "shield-check", "name": "Bảo hành", "price": "Đổi mới khi lỗi"}]
        d = {"title": name, "logo": f"/static/img/mail/p-{app}.png", "body": f"{lead} {_ALSO[app]}", "items": items, "social": True, "btn": design.CTA}
        db.ex("INSERT INTO email_templates(name, subject, body_html, data, updated_at) VALUES(?,?,'',?,?)", (name, subj, json.dumps(design.clean(d), ensure_ascii=False), db.now()))
        n += 1
    db.ex("UPDATE marketing_settings SET starter=1 WHERE id=1")
    return n
