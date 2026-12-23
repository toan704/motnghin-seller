# Đối chiếu 30 yêu cầu với chuẩn /ai-pro-design (design-guardian, chỉ đọc)

Phương pháp: đọc `ai/rules/DECISIONS.md` (D-001 đến D-083), `REGRESSIONS.md`, `ai/kit/lint.py` (17 luật), `sweep.py` + 4 file `sweep*.json`, `ui_matrix.py`, các `*_flow.py`; grep `frontend/static/js` (trừ `app.js` sinh ra) và `frontend/pipeline/*.css`. Không chạy trình duyệt, không sửa mã. Mức "Đạt" nghĩa là có luật ghi sổ và có kiểm tra tự động bắt được lỗi quay lại; chưa đo lại bằng số trong phiên này.

Kết quả lint hiện tại: 0 vi phạm. `!important` trong CSS nguồn: 0. Dấu chấm giữa: 0. `alert/confirm/prompt`: 0. `<select>` gốc trong JS: 0.

## Bảng đối chiếu

| # | Yêu cầu | Đã ghi sổ | Kiểm tra tự động | Còn vi phạm / lỗ hổng (file:dòng) | Mức |
|---|---|---|---|---|---|
| 1 | Chat card, viền tròn | D-081 (không viền vòng avatar), D-058 | Không có luật bắt viền vòng | `support.css:45,46,191,404,713,976` chip/nút tròn `border:1px + radius 999/50%`; `extra.css:151` | Một phần |
| 2 | Popup sản phẩm rối | D-068, D-083 (một màn hình, xem trước) | ui_matrix có `adm-product-drawer`; không có đo bố cục form/xem trước | `extra.css:553-653` luật `.pe-fixed` + `.pe-tabs` còn trong CSS dù D-083 bỏ tab (mã chết) | Một phần |
| 3 | Tab khách hàng | D-068, D-076 | sweep `admin-users`, `khach-chi-tiet` | Không thấy vi phạm | Đạt |
| 4 | Đối soát / Kinh doanh | D-035, D-040, D-048, D-072 | `page_consistency.py`, `biz_consistency.py`, sweep `admin-biz-*` | Hai file này không nằm trong `run_all.sh` | Một phần |
| 5 | Cấu hình lan man | D-083 (danh sách nhóm + tóm tắt), D-065, D-069 | ui_matrix `cfg-*` (7 nhóm) | `extra.css:261-264` và `1773-1800` còn luật `.cfg-nav` kiểu thanh tab ngang (D-083 cấm quay lại), chỉ nhờ `support.css:1416-1436` đè; `settings.js:3` vẫn tên `CFG_TABS` | Một phần |
| 6 | Chuyển động popup mượt, không trượt đáy | D-073 (0,985, 220/120ms), D-076, D-080 (.97) | lint `no-slide-popup` chỉ bắt `translateY(100%)`; sweep `timing` | Ba số khác nhau: `extra.css:863,866` `scale(.96) translateY(8px)`; `extra.css:870` `.97`; `extra.css:1760` `translateY(12px)`. `base.css:899` drawer mobile `translateY(24px)`. Trái D-073 "không trượt dọc" | Một phần |
| 7 | Tồn kho theo nguồn | D-076, D-078, D-079 | `test_inflight_orders_hold_stock`, `test_local_supplier_stock...` | Không có kiểm tra giao diện cửa sổ tồn (tổng = tổng các nguồn) | Một phần |
| 8 | Thông tin khách, địa lý đăng nhập | D-076, D-068 | Không (không test `login_log`, không sweep popup khách có lịch sử) | Chỉ có sweep popup `khach-chi-tiet` (clip/tap), không kiểm nội dung | Một phần |
| 9 | Loại phiếu hỗ trợ | D-077, D-043 | `war_flow.py`, `sup_flow.py` | Không thấy vi phạm | Đạt |
| 10 | Khoảng trống thừa | D-077 (chiều cao theo nội dung) | `/tmp/gaps.py` nằm ngoài repo, mất khi dọn máy; ui_matrix không đo | Cần chuyển vào `ai/kit` | Một phần |
| 11 | Đồng bộ popup/combobox đệ quy | D-007, D-077, D-073 | sweep `popovers` chỉ 1 mục (`chon-ngay-gio`), `sweep_admin.json` 0 mục | Không có ca combobox trong popup trong popup, đóng bằng Esc/bấm ngoài | Một phần |
| 12 | Cấm thanh trượt `.seg` | D-077 | Không có luật lint (chỉ `segdd.js` thay lúc chạy) | `warranty.js:370,429,455` còn tạo `.seg`; `slide.js:6` còn GROUPS `.seg`; CSS `.seg` 38 luật (`base.css` 6, `extra.css` 22, `support.css` 10) | Một phần |
| 13 | Audit đính kèm | D-049 (file hỗ trợ), `support_security.py` | `support_security.py` (không trong `run_all.sh`) | Không rõ audit log ghi đính kèm xem/xoá; chưa có test | Một phần |
| 14 | CSS không `!important` | D-080 (`@layer main, imp`) | lint `no-important-source` | Còn `style="` inline: `settings.js` 64, `admin.js` 46, `shop.js` 40, `ui.js` 25; không có luật cho width/height inline (D-080) | Một phần |
| 15 | ES modules | D-081, `docs/ES_MODULES_MAP.md` | Không | `index.html:379-412` 34 thẻ `<script>` cổ điển; 100 hàm bị gán đè; 357 `onclick` chuỗi | Chưa |
| 16 | FAQ khoảng trống | D-053, D-064 | `guest_fold.py` (18 ca) | Chỉ đo nếp gấp, không đo khoảng trống giữa FAQ và chân trang | Một phần |
| 17 | Popup tức thì + skeleton | D-072, D-076, D-080 (`dsk`, `kit.skel`) | sweep `timing`; không đo "từ khung hình đầu" | Chưa có test đo chiều cao popup khung 1 và khung cuối bằng nhau (D-076 ghi "đo", không có công cụ) | Một phần |
| 18 | Mobile 340/390 một cột | D-029, D-080, D-083 | ui_matrix 340/390/1280; `sweep*.json` chỉ 390, thiếu 340 | D-032 yêu cầu 5 khung (có 600/601, 900/901); sweep chỉ 4 khung, không biên | Một phần |
| 19 | Hiển thị tài khoản/mật khẩu | D-082, D-083, D-080 | Không (không có kiểm tra phông) | monospace còn: `base.css:764`, `extra.css:36,765`, `support.css:1208` (có đè ở `1364`), `stock.js:25` | Một phần |
| 20 | Bộ icon thống nhất | D-081 (`iconmap.js`), D-075 | Không có luật chặn tên icon rải rác | Không lint gọi `ic('tên')` ngoài iconmap | Một phần |
| 21 | Chân ngăn kéo đơn căn đều | D-068 (nút góc dưới phải), D-083 | ui_matrix `adm-order-drawer` chỉ đo chồng/tràn | Không đo nút nằm dính đáy và cùng hàng | Một phần |
| 22 | Mobile bấm sidebar giữ thành phần | D-079 (5 nhóm) | Không | ui_matrix chỉ `go()` trực tiếp, không bấm thật menu rồi so thành phần | Chưa |
| 23 | Nút tìm quá dài | D-063, D-080 | sweep `toolbar-layout`, `heights`, `btn-text-clip` | Không đo nút tìm rộng tối đa so với ô nhập | Một phần |
| 24 | Danh sách tin nhắn rung khi bấm | D-069 (92px), REGRESSIONS 2026-12-18 | `ui_matrix` bước state-shift, `reply_hover.py` | `reply_hover.py` không có trong `run_all.sh` (D-069 ghi sai là có) | Một phần |
| 25 | Viền vòng tròn lộn xộn, dùng tab/đường kẻ | D-081 | Không có luật | Như dòng 1; cần luật `no-ring-border` | Một phần |
| 26 | Nút dài, đè, dính (Ghép/Bỏ qua) | D-078, D-080 (`btn-row`), R-polish-1 | sweep `toolbar-layout` (orphan), `sibling-overlap` | `admin.js:369-379` Ghép/Bỏ qua: sweep không có trang `admin-tx` có dòng chưa khớp ở mobile | Một phần |
| 27 | Chữ không đồng bộ, đè lệch (Lịch sử/Bảo hành) | D-082, REGRESSIONS 12-18 | ui_matrix `text-overlap` (có, 340/390/1280) | Không có dữ liệu đơn đủ mọi trạng thái bảo hành để ép đè | Một phần |
| 28 | Chữ với khách: không shop/nhà cung cấp, một đơn một yêu cầu | D-082, D-073, D-026, D-008 | lint `wording-customer` | Lint không bắt "cửa hàng" làm chủ thể và không quét `core/i18n.js`. Còn: `info.js:29,31` "Liên hệ cửa hàng"; `i18n.js:6` "Waiting for shop", "Shop replied", "Trao đổi với cửa hàng"; `warranty.js:141` regex còn nhận "Shop đã nhận" | Một phần |
| 29 | Khung phải hỗ trợ realtime, không F5 | D-074, D-082 | `realtime.py`, `sup_flow.py` | `realtime.py` không có trong `run_all.sh`; chỉ có 1 ca (lịch sử nạp), không có ca "phiếu mới hiện khung phải" | Một phần |
| 30 | Định dạng tài khoản cấu hình được + xem trước | D-083 (`acctPrev`, `accTbl`) | Không | `settings.js:292` có xem trước; không có test lưu cấu hình rồi khách thấy đúng định dạng | Một phần |

Tổng: Đạt 2, Một phần 26, Chưa 2.

## Điểm yếu chung của công cụ

1. `run_all.sh` chỉ chạy 7 công cụ; thiếu `ui_matrix`, `realtime`, `reply_hover`, `page_consistency`, `biz_consistency`, `support_security`, `agent_audit`. D-069 và D-081 ghi "nằm trong runall" nhưng không đúng.
2. `sweep*.json` thiếu khung 340 và các biên 600/601, 900/901 (D-032).
3. Lint chưa có luật cho: viền vòng (`radius 999/50%` kèm `border`), `.seg` mới, monospace ngoài vùng mã, `:hover` ngoài `@media (hover:hover)`, `style="width|height"` inline, `translateY` bất kỳ trong `.modal/.drawer`, tên icon ngoài `iconmap.js`, "cửa hàng" làm chủ thể và `i18n.js`.
4. Mã chết CSS cũ chồng với luật mới (cfg-nav, pe-tabs, drawer mobile): sửa một nơi thì nơi khác vẫn đè.

## Kế hoạch sửa theo thứ tự ưu tiên

1. Gộp chuyển động popup về một bộ giá trị (`scale(.97)`, không `translateY`) tại một khối CSS; bỏ `extra.css:863,866,1760` và `base.css:899`; thêm luật lint `no-popup-translate`. (yêu cầu 6, 17)
2. Chữ khách: sửa `info.js:29,31` ("liên hệ chúng tôi"), `i18n.js` (bản English "Support", "Replied"), bỏ nhánh `Shop` trong `warranty.js:141`; mở rộng lint `wording-customer` thêm "cửa hàng" và quét `core/i18n.js`. (28)
3. Thêm luật lint `no-ring-border`, `mono-scope`, `no-inline-size`, `hover-media`; bỏ monospace ở `base.css:764`, `extra.css:36,765`, `stock.js:25` hoặc giới hạn vào vùng mã/log. (1, 19, 25, 14)
4. Thay `.seg` trong `warranty.js:370,429,455` bằng `c-dd` trực tiếp; bỏ GROUPS `.seg` khỏi `slide.js`; dọn CSS `.seg` sau đó; lint `no-seg-new`. (12)
5. Dọn CSS chết `.cfg-nav` kiểu tab ngang và `.pe-tabs`; đổi tên `CFG_TABS` thành `CFG_GROUPS`. (2, 5)
6. Đưa mọi flow vào `run_all.sh`; thêm khung 340 và biên vào sweep. (18, 24, 29)
7. ES modules: làm theo giai đoạn, bắt đầu từ `core/` (không bị gán đè), chuyển `onclick` chuỗi sang `data-act` + ủy quyền. Đây là việc lớn, không nên gộp với đợt sửa giao diện. (15)

## Ca kiểm thử còn thiếu (tối đa 15)

| # | Tên ca | Các bước | Số đo kỳ vọng | Thêm vào |
|---|---|---|---|---|
| 1 | Chuyển động popup đồng nhất | Mở 6 popup + 3 ngăn kéo, đọc `transform` ở khung 1 và khung cuối ở 340/1280 | Khung 1: `matrix` scale .97, ty = 0; không có thành phần Y; mở 220ms, đóng 120ms | `sweep.py` (mục `motion`) |
| 2 | Popup không đổi kích thước | Mở popup sản phẩm, khách, tồn kho; đo `getBoundingClientRect` ở 16ms và 600ms | Chênh chiều cao và rộng 0px; skeleton cùng chiều cao nội dung ±2px | `sweep.py` |
| 3 | Khung phải hỗ trợ realtime | Admin mở Hỗ trợ; khách tạo phiếu bằng API; không F5 | Trong 2000ms danh sách có thêm 1 dòng, khung phải có nội dung (`textContent` > 0) ở 1280 | `realtime.py` |
| 4 | Một đơn một yêu cầu | Tạo phiếu, hủy, thử tạo lại bằng API và giao diện | API 409; nút Hỗ trợ ẩn; chữ hủy chứa "mỗi đơn chỉ gửi một yêu cầu"; không có "gửi lại sau" | `war_flow.py` |
| 5 | Quét chữ cấm toàn giao diện | Duyệt mọi trang khách ở vi/en, lấy `innerText` | 0 lần khớp `shop|cửa hàng|nhà cung cấp|nguồn hàng|Waiting for shop` | `sweep_customer.json` + `lint.py` |
| 6 | Ba khung biên | Chạy sweep ở 340, 600, 601, 900, 901 | 0 tràn ngang, 0 nút chồng, cùng số lỗi như khung 390 | `sweep.json` viewports |
| 7 | Không viền vòng | Quét phần tử có `border-width>0` và `border-radius>=50%` hoặc `>=999px` ngoài danh sách cho phép (chip trạng thái) | 0 phần tử ngoài danh sách; avatar không viền | `ui_matrix.py` |
| 8 | Phông tài khoản/mật khẩu | Mở chi tiết đơn khách và admin, đọc `font-family` ô tài khoản | Giống phông bảng (không chứa `mono`); link rút gọn ≤ 32 ký tự + nút mở | `sup_flow.py` |
| 9 | Cấu hình định dạng tài khoản | Đổi ký tự tách và tên cột trong Cấu hình, lưu, mua một đơn | Xem trước bằng đúng `accTbl`; chi tiết đơn khách có đúng tên cột đã đặt | `war_flow.py` (hoặc `cfg_flow.py` mới) |
| 10 | Bấm sidebar mobile giữ thành phần | 340px: bấm thật từng mục menu và nút quay lại; so thành phần trước và sau | Header, nút quay lại, tiêu đề còn đủ; không trùng mã đơn dưới tiêu đề; 0 lỗi console | `ui_matrix.py` |
| 11 | Dòng danh sách không rung | Với 3 vị trí (thường, hover, chọn): đo `top`, `height`, `padding-left` của dòng | Chênh 0px giữa các trạng thái; chiều cao dòng cố định 92px | `ui_matrix.py` (đã có state-shift, mở rộng sang danh sách hỗ trợ và thông báo) |
| 12 | Combobox trong popup | Mở combobox trong popup, bấm ngoài, Esc, bấm combobox khác, đóng popup | Chỉ một menu mở; sau đóng popup: 0 menu `.open`; menu nằm trong khung nhìn | `sweep.json` popovers |
| 13 | Nút Ghép/Bỏ qua mobile | Dữ liệu giao dịch chưa khớp, 340px, chạm từng nút | Chiều cao ≥ 32px, cùng hàng hoặc cùng cột, không chồng; chữ không cắt | `sweep_admin.json` (trang `admin-tx`) |
| 14 | Nút tìm không quá dài | Đo `width` nút tìm ở 340/390/1280 trong thanh công cụ | ≤ 40px (icon) hoặc ≤ 25% chiều rộng thanh; thẳng hàng ô nhập ±1px | `sweep.py` |
| 15 | Audit đính kèm | Tải, xem, xoá file ở phiếu bằng khách và admin; đọc nhật ký | Mỗi hành động có 1 dòng audit (người, thời gian, tên file); khách khác 403 | `support_security.py` |

Ghi chú chưa kiểm chứng: không chạy được test vì máy chủ cổng 8097 đang chạy bộ kiểm thử khác; mọi kết luận ở trên dựa trên đọc mã và grep.
