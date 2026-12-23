Đọc `ai/rules/HANDOFF.md` đầu tiên (cách build, quy tắc, trạng thái).

UI UX Pro Max (kho 141 luật UX, cài ở `.claude/skills/ui-ux-pro-max/`, chỉ tham khảo; luật chủ dự án thắng, ví dụ chạm 32px thay vì 44px, giao diện nền trắng, cam sáng (D-150)):
- Trước khi dựng hoặc trau chuốt giao diện mới: `python3 .claude/skills/ui-ux-pro-max/scripts/search.py "<chủ đề>" --domain ux|style|color|typography|chart`.
- Sau khi sửa: `BASE=<url> python3 ai/kit/uipro_audit.py --strict` (nút icon thiếu nhãn, ô nhập thiếu nhãn, ảnh thiếu alt, chữ dưới 11px là lỗi; tương phản chỉ cảnh báo). Kết quả ở `docs/UIUX_PRO_MAX_AUDIT.md`, kế hoạch ở `docs/UIUX_PRO_MAX_PLAN.md`.
- Agent `ui-ux-pro-max-auditor` chỉ chạy khi được gọi tên; không chạy ngầm.

<!-- AI-PRO-DESIGN -->
# Dự án dùng AI Pro Design

Trước mọi thay đổi giao diện, làm theo thứ tự:
1. Tra luật: `python ai/kit/aipro_index.py --find <từ khóa>`. Không đọc nguyên `ai/rules/DECISIONS.md` và `ai/rules/REGRESSIONS.md`; không được vi phạm mục tìm thấy.
2. Chỉ dùng component và token của kit (`tokens.css`, `states.css`, kit). Cần kiểu mới thì mở rộng kit, không viết CSS lẻ. Luật chi tiết: `ai/rules/RULES.md` (đọc khi cần).
3. Sau khi sửa: `python3 ai/kit/lint.py .` rồi `python3 ai/kit/sweep.py`. Chưa xanh thì chưa báo xong.
4. Sửa lỗi xong: quét cả dự án tìm cùng lớp lỗi, thêm kiểm tra, ghi `ai/rules/REGRESSIONS.md`, rồi `python ai/kit/aipro_index.py`.
5. Báo cáo bằng số đo (px, ms, màu tính toán), không bằng lời khẳng định.

Agent: mặc định KHÔNG gọi. Script trước (lint, sweep, pytest). Chỉ dùng agent khi script đỏ, khi đổi lớn, hoặc khi được gọi tên; chỉ haiku/sonnet, tối đa 2 agent cho việc vừa. Chính sách đầy đủ: `ai/team/AGENTS-POLICY.md`.
Chủ dự án chốt quy tắc mới (câu có "từ nay", "luôn luôn", "đừng bao giờ", "tôi ghét"): ghi ngay vào `ai/rules/DECISIONS.md` kèm cách kiểm tra tự động.
Phản hồi "vẫn lỗi": đo bằng `sweep` trước; nếu sweep không bắt được thì thêm kiểm tra rồi mới sửa.

UI UX Pro Max (kho 141 luật UX, cài ở `.claude/skills/ui-ux-pro-max/`, chỉ tham khảo; luật chủ dự án thắng, ví dụ chạm 32px thay vì 44px, giao diện nền trắng, cam sáng (D-150)):
- Trước khi dựng hoặc trau chuốt giao diện mới: `python3 .claude/skills/ui-ux-pro-max/scripts/search.py "<chủ đề>" --domain ux|style|color|typography|chart`.
- Sau khi sửa: `BASE=<url> python3 ai/kit/uipro_audit.py --strict` (nút icon thiếu nhãn, ô nhập thiếu nhãn, ảnh thiếu alt, chữ dưới 11px là lỗi; tương phản chỉ cảnh báo). Kết quả ở `docs/UIUX_PRO_MAX_AUDIT.md`, kế hoạch ở `docs/UIUX_PRO_MAX_PLAN.md`.
- Agent `ui-ux-pro-max-auditor` chỉ chạy khi được gọi tên; không chạy ngầm.

<!-- AI-PRO-DESIGN -->


Skill `motnghin-ui` (`.claude/skills/motnghin-ui`): luật giao diện + máy quét `crawl.py`/`popup_stable.py`; chạy trước khi báo xong.
