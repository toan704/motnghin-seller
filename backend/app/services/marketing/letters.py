"""Các mẫu thư có sẵn (D-258): giọng gần gũi như nhắn cho bạn, nhiều cách mở lời khác nhau, nói thật mình là ai.

Không mẫu nào tự nhận là bạn cùng trường hay người quen của người nhận, và không bịa lý do bán: người nhận biết bị nói dối là báo thư rác,
Gmail gửi sẽ bị khóa. Thêm mẫu mới thì giữ đúng nguyên tắc này.
"""

import json
from typing import List, Tuple

W = '<a href="{{web}}">{{web}}</a>'


def _p(*x: str) -> str:
    return "".join(f"<p>{i}</p>" if not i.startswith("<") else i for i in x)


SIGN = "{{nguoi_gui}}<br>" + W

# nhóm, tên mẫu, tiêu đề, nội dung
LETTERS: List[Tuple[str, str, str, str]] = [
    ("Thân mật", "Nhắn như bạn bè", "Bạn có đang dùng Canva không?", _p("Chào {{ten}},", "Bạn có hay làm slide hay poster bằng Canva không? Bên mình đang có Canva Pro 1 tháng giá {{gia:CANVA-1M}}, mở được hết kho ảnh, phông chữ và xóa nền một chạm.", "Cần thì bạn trả lời lại thư này, mình hướng dẫn từng bước. Không dùng tới thì cứ bỏ qua giúp mình nhé.", SIGN)),
    ("Thân mật", "Chia lại giá mềm", "Chia lại CapCut Pro giá mềm", _p("Chào {{ten}},", "Nhóm mình lấy tài khoản CapCut Pro theo số lượng nên chia lại được giá mềm hơn mua lẻ. Gói 1 tháng giá {{gia:CAPCUT-1M}}.", "Lỗi trong thời gian bảo hành thì mình đổi cái khác, không hỏi lý do.", "Cần thì trả lời thư này, mình chỉ cách dùng luôn.", SIGN)),
    ("Thân mật", "Hỏi thăm rồi giới thiệu", "Dạo này bạn có làm video không?", _p("Chào {{ten}},", "Bạn có hay dựng video ngắn không? Dựng bằng điện thoại hay máy tính, và chỗ nào thấy mất thời gian nhất?", "Mình hỏi vì bên mình có CapCut Pro, xuất được 4K và không dính logo cuối video. Bạn muốn thử thì có gói 7 ngày giá {{gia:CAPCUT-7D}}.", "Rảnh thì trả lời mình một câu nhé, mình đọc hết.", SIGN)),
    ("Sinh viên", "Mùa thuyết trình", "Slide cuối kỳ đỡ mất một buổi tối", _p("Chào {{ten}},", "Cuối kỳ thường dồn mấy bài thuyết trình một lúc. Canva Pro có sẵn mẫu slide đẹp, chọn mẫu rồi thay chữ là xong phần nhìn, thời gian còn lại để tập nói.", "<ul><li>Gói 14 ngày: {{gia:CANVA-14D}}, vừa cho một đợt làm bài</li><li>Gói 1 tháng: {{gia:CANVA-1M}}</li></ul>", "Thanh toán xong là nhận tài khoản ngay trên web.", "Chúc bạn qua môn nhẹ nhàng.", SIGN)),
    ("Sinh viên", "Làm bài nhóm", "Nhóm bạn đang cần dựng video?", _p("Chào {{ten}},", "Bài nhóm có video thì hay kẹt ở khâu dựng: một bạn làm, cả nhóm chờ. CapCut Pro có mẫu sẵn và phụ đề tự động nên làm nhanh hơn nhiều.", "Gói 7 ngày giá {{gia:CAPCUT-7D}}, chia cho cả nhóm thì mỗi người chỉ vài nghìn.", "Nhóm bạn làm đề tài gì? Trả lời mình, mình gợi ý mẫu hợp.", SIGN)),
    ("Sinh viên", "Câu lạc bộ, sự kiện", "Poster cho sự kiện của câu lạc bộ", _p("Chào {{ten}},", "Nếu câu lạc bộ hoặc lớp bạn sắp có sự kiện, Canva Pro giúp làm trọn bộ poster, banner, bài đăng cùng một tông mà không cần biết thiết kế.", "Bên mình có gói 1 tháng giá {{gia:CANVA-1M}}. Lấy từ ba tài khoản trở lên thì trả lời thư này, mình báo giá riêng.", SIGN)),
    ("Ngắn gọn", "Hai câu", "Canva Pro 1 tháng, {{gia:CANVA-1M}}", _p("Chào {{ten}}, bên mình có Canva Pro 1 tháng giá {{gia:CANVA-1M}}, nhận ngay sau khi thanh toán, lỗi thì đổi.", "Bạn cần thì mua trên web hoặc trả lời thư này.", SIGN)),
    ("Ngắn gọn", "Chỉ hỏi một câu", "Bạn có đang cần CapCut Pro không?", _p("Chào {{ten}},", "Bạn có đang cần CapCut Pro không? Bên mình có gói 1 tháng, giá {{gia:CAPCUT-1M}}.", SIGN)),
    ("Ngắn gọn", "Bảng giá gọn", "Giá CapCut và Canva hôm nay", _p("Chào {{ten}}, giá đang bán bên mình:", "<ul><li>CapCut Pro 7 ngày: {{gia:CAPCUT-7D}}</li><li>CapCut Pro 1 tháng: {{gia:CAPCUT-1M}}</li><li>Canva Pro 14 ngày: {{gia:CANVA-14D}}</li><li>Canva Pro 1 tháng: {{gia:CANVA-1M}}</li></ul>", "Thanh toán xong là nhận tài khoản ngay trên web.", SIGN)),
    ("Có ích trước", "Mẹo Canva", "Ba mẹo Canva giúp slide gọn hơn", _p("Chào {{ten}},", "Ba mẹo nhỏ mình hay dùng, bản miễn phí cũng làm được:", "<ol><li>Mỗi slide một ý, chữ to từ 28 trở lên</li><li>Chỉ dùng hai phông và ba màu cho cả bài</li><li>Căn mọi thứ theo cùng một lề trái</li></ol>", "Còn xóa nền ảnh và đổi cỡ thiết kế một chạm thì cần bản Pro. Bên mình có gói 14 ngày giá {{gia:CANVA-14D}} để bạn thử.", SIGN)),
    ("Có ích trước", "Mẹo CapCut", "Cắt video nhanh gấp đôi bằng phụ đề tự động", _p("Chào {{ten}},", "Nếu bạn hay cắt video có lời nói, thử làm ngược lại: tạo phụ đề tự động trước, rồi xóa những câu thừa ngay trên phụ đề. Nhanh hơn kéo từng đoạn rất nhiều.", "Muốn xuất 4K và bỏ logo cuối video thì cần CapCut Pro, bên mình có gói 7 ngày giá {{gia:CAPCUT-7D}}.", SIGN)),
    ("Có ích trước", "Kể chuyện", "Xuất video xong mới thấy dính logo", _p("Chào {{ten}},", "Dựng xong video lúc hai giờ sáng, xuất ra mới thấy logo dính ở cuối, còn hiệu ứng ưng nhất thì đòi trả tiền. Ai hay dựng video chắc cũng gặp một lần.", "Bên mình có CapCut Pro theo tuần và theo tháng, cần lúc nào mua lúc đó: 7 ngày {{gia:CAPCUT-7D}}, 1 tháng {{gia:CAPCUT-1M}}.", "Bạn cần gói nào cứ trả lời thư này nhé.", SIGN)),
    ("Khách cũ", "Cảm ơn khách cũ", "Cảm ơn bạn đã ủng hộ bên mình", _p("Chào {{ten}},", "Cảm ơn bạn đã từng mua tài khoản bên mình. Bạn dùng có ổn không, có chỗ nào mình cần làm tốt hơn?", "Khi nào cần tiếp thì giá hiện tại: CapCut Pro 1 tháng {{gia:CAPCUT-1M}}, Canva Pro 1 tháng {{gia:CANVA-1M}}.", "Bạn trả lời thư này là gặp mình ngay.", SIGN)),
    ("Khách cũ", "Nhắc gia hạn", "Tài khoản của bạn sắp tới hạn", _p("Chào {{ten}},", "Nếu bạn mua gói 1 tháng bên mình thì khoảng này là sắp hết hạn. Gia hạn sớm thì công việc không bị ngắt giữa chừng.", "Giá hiện tại: CapCut Pro 1 tháng {{gia:CAPCUT-1M}}, Canva Pro 1 tháng {{gia:CANVA-1M}}.", "Gia hạn trên web, hoặc trả lời thư này mình làm giúp.", SIGN)),
    ("Khách cũ", "Có hàng trở lại", "Canva Pro có hàng lại rồi", _p("Chào {{ten}},", "Canva Pro bên mình vừa có hàng lại. Gói 1 tháng giá {{gia:CANVA-1M}}.", "Bạn lấy trên web nhé.", SIGN)),
]


def ensure(c) -> None:
    """Một lần duy nhất: thêm bộ mẫu mới, đổi mẫu phiếu báo giá đã sửa sang thư viết tay, bỏ mẫu gốc còn nguyên mà chưa gửi lần nào."""
    from app.core import database as db
    from app.services.marketing import letter

    if c.execute("SELECT letters FROM marketing_settings WHERE id=1").fetchone()[0]:
        return
    t = db.now()
    c.execute("CREATE TABLE IF NOT EXISTS email_templates_v17 AS SELECT * FROM email_templates")  # bản gốc trước khi đổi, không mất chữ nào
    used = {r[0] for r in c.execute("SELECT DISTINCT template_id FROM campaigns").fetchall()}
    for i, subj, data in c.execute("SELECT id, subject, data FROM email_templates").fetchall():
        d = json.loads(data or "{}")
        if letter.is_letter(d):
            continue
        if i not in used and _untouched(subj, d):
            c.execute("DELETE FROM email_templates WHERE id=?", (i,))
        else:
            c.execute("UPDATE email_templates SET data=?, updated_at=? WHERE id=?", (json.dumps({**letter.from_blocks(d), "group": "Mẫu cũ"}, ensure_ascii=False), t, i))
    for g, name, subj, body in LETTERS:
        c.execute("INSERT INTO email_templates(name, subject, body_html, data, updated_at) VALUES(?,?,'',?,?)", (name, subj, json.dumps(letter.clean({"group": g, "html": body}), ensure_ascii=False), t))
    c.execute("UPDATE sender_accounts SET daily_quota=500 WHERE daily_quota=400")  # số thư mỗi ngày giờ đặt một chỗ ở Cài đặt gửi
    c.execute("UPDATE marketing_settings SET letters=1 WHERE id=1")


def _untouched(subject: str, d: dict) -> bool:
    """Mẫu do hệ thống nạp sẵn và chưa ai sửa chữ nào."""
    from app.services import starter
    from app.services.marketing import design, schema

    def flat(x: dict) -> str:
        bs = [{**b, "rows": [{"icon": r.get("icon"), "name": "", "price": ""} if r.get("pid") or r.get("icon") == "tag" and r.get("price") == "Xem trên web" else r for r in b["rows"]]} if b.get("rows") else b for b in x.get("blocks") or []]
        return json.dumps([[{k: v for k, v in r.items() if v and k != "pid"} for r in b["rows"]] if b.get("rows") else {k: v for k, v in b.items() if v} for b in bs], ensure_ascii=False, sort_keys=True)

    for name, s, lead in starter.MAILS:
        app = "capcut" if name.startswith("CapCut") else "canva"
        items = [{"pid": 1, "icon": "tag"}, {"icon": "zap", "name": "Giao hàng", "price": "Ngay sau khi thanh toán"}, {"icon": "shield-check", "name": "Bảo hành", "price": "Đổi mới khi lỗi"}]
        x = {"title": name, "logo": f"/static/img/mail/p-{app}.png", "body": f"{lead} {starter._ALSO[app]}", "items": items, "social": True, "btn": design.CTA}
        if s == subject and flat(design.clean(x)) == flat(design.clean(d)):
            return True
    return any(s == subject and flat(design.clean(x)) == flat(design.clean(d)) for _, s, x in schema.SAMPLE_TEMPLATES)
