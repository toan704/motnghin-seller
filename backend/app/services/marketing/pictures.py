"""Mẫu thư có hình (D-271): ảnh sản phẩm, biểu tượng, giá, nút. Dựng bằng bảng và kiểu viết thẳng nên Gmail, Outlook, điện thoại đều hiện đúng.

Vẫn là thư dạng `letter` nên sửa trong trình soạn như mọi mẫu khác. Giá lấy từ sản phẩm đang bán lúc gửi. Không đếm ngược, không số lượng giả,
không nói giảm giá khi không có thật.
"""

import json
from typing import List, Tuple

I = "/static/img/mail/"
INK, SUB, LINE, BRAND = "#1f2328", "#667085", "#e6e9ee", "#d9480f"
APP = {"canva": ("p-canva.png", "Canva Pro", "#eef6ff"), "capcut": ("p-capcut.png", "CapCut Pro", "#f4f5f7")}


def _t(rows: str, style: str = "") -> str:
    return f'<table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:separate;width:100%;{style}"><tbody>{rows}</tbody></table>'


def _wrap(*x: str) -> str:
    return '<div style="max-width:480px;margin:0 auto">' + "".join(x) + "</div>"


def _p(s: str, style: str = "") -> str:
    return f'<p style="margin:0 0 12px;font-size:14px;line-height:22px;color:{INK};{style}">{s}</p>'


def _hero(app: str, title: str, say: str) -> str:
    pic, name, bg = APP[app]
    return _t(f'<tr><td align="center" style="background-color:{bg};border-radius:14px;padding:26px 22px"><img src="{I}{pic}" alt="{name}" width="72" height="72" style="border-radius:16px"><div style="margin-top:14px;font-size:20px;line-height:27px;font-weight:600;color:{INK}">{title}</div><div style="margin-top:6px;font-size:14px;line-height:21px;color:{SUB}">{say}</div></td></tr>')


def _icons(*rows: Tuple[str, str, str]) -> str:
    return _t("".join(f'<tr><td width="38" style="width:38px;padding:11px 0;vertical-align:top"><img src="{I}i-{i}.png" alt="" width="22" height="22"></td><td style="padding:10px 0;font-size:14px;line-height:20px;color:{INK}"><b style="font-weight:600">{a}</b><br><span style="color:{SUB};font-size:13px">{b}</span></td></tr>' for i, a, b in rows), "margin:10px 0 14px")


def _price(*rows: Tuple[str, str, str]) -> str:
    return _t("".join(f'<tr><td width="46" style="width:46px;padding:10px 0 10px 14px;"><img src="{I}{APP[a][0]}" alt="{APP[a][1]}" width="32" height="32" style="border-radius:8px"></td><td style="padding:12px 0;font-size:14px;line-height:20px;color:{INK};">{s}</td><td align="right" style="padding:12px 16px 12px 8px;font-size:15px;line-height:20px;font-weight:600;color:{INK}">{{{{gia:{g}}}}}</td></tr>' for a, s, g in rows), f"border:1px solid {LINE};border-radius:12px;margin:14px 0")


def _btn(s: str) -> str:
    return _t(f'<tr><td align="center" style="background-color:{BRAND};border-radius:10px;padding:0"><a href="{{{{web}}}}" style="display:block;padding:12px 20px;font-size:15px;line-height:20px;font-weight:600;color:#ffffff;text-decoration:none">{s}</a></td></tr>', "margin:6px 0 16px")


def _end(s: str = "Cần hỏi gì cứ trả lời thư này, mình đọc hết.") -> str:
    return _p(s, f"color:{SUB};font-size:13px") + _p("{{nguoi_gui}}", "margin:0;font-size:13px")


HI = _p("Chào {{ten}},")
SAFE = (("zap", "Nhận ngay", "Thanh toán xong là có tài khoản trên web"), ("shield-check", "Có bảo hành", "Lỗi trong thời hạn thì đổi tài khoản khác"))

PICTURES: List[Tuple[str, str, str, str]] = [
    ("Có hình", "Giới thiệu Canva Pro", "Canva Pro 1 tháng, giá {{gia:CANVA-1M}}", _wrap(HI, _hero("canva", "Canva Pro 1 tháng", "Slide, poster, bài đăng đều gọn trong một chỗ"), _icons(("star", "Đủ kho Pro", "Ảnh, phông chữ và mẫu thiết kế trả phí"), ("check", "Xóa nền một chạm", "Không cần biết chỉnh ảnh"), *SAFE), _price(("canva", "Gói 1 tháng", "CANVA-1M"), ("canva", "Gói 14 ngày", "CANVA-14D")), _btn("Xem gói Canva Pro"), _end())),
    ("Có hình", "Giới thiệu CapCut Pro", "CapCut Pro cho video không dính logo", _wrap(HI, _hero("capcut", "CapCut Pro", "Xuất 4K, không logo, đủ hiệu ứng Pro"), _icons(("star", "Đủ hiệu ứng và mẫu", "Dùng trên cả điện thoại và máy tính"), ("clock", "Phụ đề tự động", "Đỡ phải gõ từng câu"), *SAFE), _price(("capcut", "Gói 7 ngày", "CAPCUT-7D"), ("capcut", "Gói 1 tháng", "CAPCUT-1M")), _btn("Xem gói CapCut Pro"), _end())),
    ("Có hình", "Hai món hay dùng", "CapCut và Canva, chọn món bạn cần", _wrap(HI, _p("Làm video thì CapCut, làm slide và poster thì Canva. Bên mình có sẵn cả hai:"), _t(f'<tr><td width="49%" align="center" style="width:49%;padding:22px 10px;border:1px solid {LINE};border-radius:12px"><img src="{I}p-capcut.png" alt="CapCut Pro" width="56" height="56" style="border-radius:13px"><div style="margin-top:10px;font-size:15px;font-weight:600;color:{INK}">CapCut Pro</div><div style="font-size:13px;color:{SUB}">1 tháng, {{{{gia:CAPCUT-1M}}}}</div></td><td width="2%" style="width:2%"></td><td width="49%" align="center" style="width:49%;padding:22px 10px;border:1px solid {LINE};border-radius:12px"><img src="{I}p-canva.png" alt="Canva Pro" width="56" height="56" style="border-radius:13px"><div style="margin-top:10px;font-size:15px;font-weight:600;color:{INK}">Canva Pro</div><div style="font-size:13px;color:{SUB}">1 tháng, {{{{gia:CANVA-1M}}}}</div></td></tr>', "margin:4px 0 14px"), _btn("Chọn trên web"), _end())),
    ("Có hình", "Bảng giá có ảnh", "Bảng giá CapCut và Canva hôm nay", _wrap(HI, _p("Giá đang bán bên mình:"), _price(("capcut", "CapCut Pro 7 ngày", "CAPCUT-7D"), ("capcut", "CapCut Pro 1 tháng", "CAPCUT-1M"), ("canva", "Canva Pro 14 ngày", "CANVA-14D"), ("canva", "Canva Pro 1 tháng", "CANVA-1M")), _btn("Mở bảng giá trên web"), _end("Giá trong thư là giá lúc gửi, trên web luôn là giá mới nhất."))),
    ("Có hình", "Bộ đồ nghề sinh viên", "Hai món đỡ mệt cho mùa bài tập", _wrap(HI, _p("Bài thuyết trình cần slide đẹp, bài nhóm cần dựng video. Hai món này lo được cả hai, mua theo tuần hoặc theo tháng tùy đợt bài."), _icons(("book-open", "Slide và poster", "Canva Pro 14 ngày, {{gia:CANVA-14D}}"), ("news", "Video bài nhóm", "CapCut Pro 7 ngày, {{gia:CAPCUT-7D}}"), *SAFE), _btn("Xem các gói"), _end("Chúc bạn qua môn nhẹ nhàng."))),
    ("Có hình", "Ba bước nhận tài khoản", "Mua xong là dùng ngay, ba bước", _wrap(HI, _p("Nếu bạn chưa mua tài khoản kiểu này bao giờ thì đây là cách làm:"), _icons(("user", "1. Đăng nhập web", "Bằng Google, không cần điền gì thêm"), ("wallet", "2. Nạp tiền", "Quét mã, tiền vào ví sau ít giây"), ("done", "3. Chọn món và nhận", "Tài khoản hiện ngay trong đơn hàng")), _btn("Làm thử trên web"), _end("Kẹt ở bước nào cứ trả lời thư này, mình chỉ tiếp."))),
    ("Có hình", "Hàng vừa về", "Canva Pro vừa có hàng lại", _wrap(HI, _hero("canva", "Canva Pro có hàng lại", "Gói 1 tháng, {{gia:CANVA-1M}}"), _p("Bạn cần thì lấy trên web, thanh toán xong nhận tài khoản ngay.", "margin-top:16px"), _btn("Lấy trên web"), _end())),
    ("Có hình", "Cảm ơn bạn", "Cảm ơn bạn đã mua bên mình", _wrap(_t(f'<tr><td align="center" style="padding:4px 0 12px"><img src="{I}thx.png" alt="Cảm ơn" width="120" height="120"></td></tr>'), HI, _p("Cảm ơn bạn đã mua bên mình. Dùng có ổn không, chỗ nào cần làm tốt hơn thì trả lời thư này giúp mình nhé."), _p("Khi nào cần tiếp thì đây là giá hiện tại:"), _price(("capcut", "CapCut Pro 1 tháng", "CAPCUT-1M"), ("canva", "Canva Pro 1 tháng", "CANVA-1M")), _btn("Mua lại"), _end("Cảm ơn bạn."))),
]


def ensure(c) -> None:
    """Thêm một lần cho cả máy mới lẫn máy đang chạy. Xóa rồi thì không tự thêm lại."""
    from app.core import database as db
    from app.services.marketing import letter

    if c.execute("SELECT letters FROM marketing_settings WHERE id=1").fetchone()[0] >= 2:
        return
    for g, name, subj, body in PICTURES:
        c.execute("INSERT INTO email_templates(name, subject, body_html, data, updated_at) VALUES(?,?,'',?,?)", (name, subj, json.dumps(letter.clean({"group": g, "html": body}), ensure_ascii=False), db.now()))
    c.execute("UPDATE marketing_settings SET letters=2 WHERE id=1")
