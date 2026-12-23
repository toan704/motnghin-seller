# Quét lớp lỗi (bug-class-sweeper), chỉ đọc

Phạm vi: frontend/static/js (trừ app.js), frontend/pipeline/*.css, backend/app (56 file .py).

| Lớp lỗi | Số | Ví dụ file:dòng | Luật lint đề xuất |
|---|---|---|---|
| U+00B7, U+2022, emoji | 0 | sạch | `no-glyph`: regex `[\u00B7\u2022\u25CF\u{1F300}-\u{1FAFF}]` trong js/css/py |
| `!important` | 0 | sạch | `no-important` |
| font-weight >600 | 1 | backend/app/integrations/mailer.py:94 (700 trong mail) | `fw-max-600` cả .py |
| Chấm trạng thái (dot) | 6 | base.css:314 `.step-dot`, base.css:498 `.pulse-dot`, base.css:785 `.cn-dot`, extra.css:1387 `.g-dots i`, support.css:726 `.sp-mg::before` | `no-dot`: cấm class `*-dot`, `::before` tròn 50% nhỏ làm trạng thái; `.g-dots` là phân trang carousel, cần ghi ngoại lệ |
| Avatar chữ cái | 0 (chỉ 3 comment) | support.css:425, 680, 1307 | `no-initial-avatar` quét `initial|charAt(0)` |
| Hover/focus nền hoặc viền đen/đỏ | 5 (đỏ nhạt `--red-soft`) | base.css:773, extra.css:327, 366, 521, 788 | `hover-palette`: chỉ cho surface-soft/brand-soft; xác nhận với chủ dự án có cho nền đỏ nhạt ở nút nguy hiểm không |
| Thuộc tính `title=` | 1 thật | admin/admin.js:442 `el.title=` (còn lại là document.title, tiêu đề FastAPI) | `no-title-attr`: `\.title\s*=` trừ `document.title`, `\stitle="` |
| alert/confirm/prompt | 0 trong JS | (backend `alert()` là hàm thông báo Telegram, không phải hộp thoại) | `no-dialog` JS, loại .py |
| Input number/date/time gốc | 5 chỗ JS (+CSS ẩn spinner) | admin/settings.js:11, 82, 105, 106; shell/ui.js:136; admin/admin.js:263 | `no-native-input`: cấm `type:'number'` và `type="number|date|time"`, dùng kit stepper hoặc input text kèm inputmode |
| Animation nảy hoặc trượt từ đáy | 4 | base.css:25 và 550 (`--ease-spring`), base.css:564 (toast từ dưới), base.css:899 (drawer mobile), extra.css:908 `spfx-rise` 18px, extra.css:1759 | `no-spring`: cấm `--ease-spring`, `cubic-bezier` có số >1 hoặc âm; cấm `translateY(>=12px)` trong keyframes |
| Từ cấm trong chuỗi khách thấy | 8 cần xét | shop/info.js:75 ("Cửa hàng" tiêu đề cột), shell/notifs.js:7 ("Cửa hàng" nhóm thông báo), shop/shop.js:176-177 ("Nhà cung cấp"; kiểm tra có bị khách thấy không, vì có `admin &&` nhưng title ở 176 nằm trong mốc thời gian), support/warranty.js:141 (regex `Shop đã nhận`, chỉ khớp tin cũ), backend/app/api/admin_mail.py:24 ("cửa hàng" làm mặc định tiêu đề thư thử), mailer.py:61, 81 (tên shop lấy từ cấu hình, ổn) | `wording-customer` mở rộng: thêm backend/app/integrations/mailer.py, api/admin_mail.py, shell/notifs.js, và info.js; chặn `shop|cửa hàng|nhà cung cấp|nguồn hàng|Admin` trong chuỗi |
| Chuỗi backend chỉ gửi admin (Telegram) | 12 | services/orders.py:102, 225, 303, 350; supplier_sync.py:58, 69 | Không phải lỗi; gắn nhãn `# admin-only` để lint bỏ qua. notify.py:72 đã có bộ lọc chặn chữ nhà cung cấp ra email khách |
| Nút/ô cao cứng px thay vì `var(--h-ctrl*)` | 25 trong .btn/.inp/.seg | base.css:293 `.btn-sm` 30px, base.css:496 (32px), base.css:811 (28px), extra.css:80 (34px), extra.css:132 (42px) | `ctrl-height`: selector `.btn|.inp|.seg|.chip|.tab` cấm `height: Npx`. Toàn bộ `height: Npx`: 66 base, 148 extra, 88 support; chỉ 64 chỗ dùng `--h-ctrl` |
| Font monospace ngoài vùng mã/log | 4 | base.css:764 `.acc-line code`, extra.css:36 `.code-box`, extra.css:765 `.pw-row code`, support.css:990 `.trc-b` | `mono-scope`: chỉ cho trong `.log|.src|pre`; D-082 đã bỏ mono ở bảng tài khoản nhưng base.css:764 và extra.css:765 còn sót |
| Trùng định nghĩa hàm giữa các file | 8 tên | `draw` (biz.js, kit.js, iconcrop.js), `place` (slide.js, kit.js, layers.js), `sync` (vv.js, iconcrop.js), `mount` (warranty.js, info.js), `wrap`, `wrapHist` (ux.js và warranty.js), `start`, `stockLbl` | `dup-fn`: các hàm trong IIFE thường vô hại, chỉ cấm trùng ở `window.*` hoặc scope toàn cục |

Ghi chú: dấu em dash `—` (30 chỗ, biz.js, admin.js) dùng làm giá trị rỗng, không thuộc luật cứng. Còn lại gồm `→` ở admin/biz.js:230. Cần xác nhận với chủ dự án.

Ưu tiên sửa: (1) nút cao cứng px, (2) input number gốc, (3) monospace còn sót, (4) dot, (5) animation spring, (6) hover đỏ nhạt (hỏi lại luật).
