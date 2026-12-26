# REGRESSIONS: so loi da gap

Moi loi da sua phai co mot dong: LOP LOI (khong chi cho vua sua), cach quet toan du an, va test giu no khong quay lai.

| Ngay | Loi chu du an gap | Lop loi | Lenh quet toan du an | Test giu |
|---|---|---|---|---|
| 2026-12-07 | Popup chi tiết khách trên mobile bị cắt nhãn bên trái | Lưới 2 cột bị cột giá trị dài đẩy tràn | `sweep.py` bước clip, mọi `.kv` | sweep: clip(tran/cat chu) |
| 2026-12-07 | Popup hoàn tiền: ô nhập lệch trái, nút Hoàn đỏ đậm khác nút chính | confirmBox đổi màu bằng style inline | grep `style.background` | sweep: states; D-025 |
| 2026-12-07 | Nội dung chuyển khoản thiếu tên khách | Mã nạp chỉ ngẫu nhiên | grep `"NAP" +` | D-023 |
| 2026-12-07 | Lưu cấu hình giá ghi đè min_profit/mode về mặc định | Cầu nối cứng giá trị khi gửi | grep `min_profit: 0` | D-027 |
| 2026-12-07 | /api/products chậm (đọc settings từng sản phẩm) | Mở kết nối SQLite cho mỗi lần đọc | đo API | cache settings, 26ms |
| 2026-12-07 | Tablet dọc (721–900px): popup đăng nhập, chi tiết khách, hoàn tiền nằm dưới đáy | Luật căn giữa popup gắn ở ≤720 còn layout sheet của mockup gắn ở ≤900: khoảng trống 721–900; sweep trước đó chỉ đo pc + mobile | grep `max-width: 900px` quanh `.modal-bg` | D-031, D-032 |

## R-polish-1 Cụm công cụ rớt nút lẻ xuống dòng / đè chèn / lệch trục
Lớp lỗi: một control (Xuất, Đồng bộ, bộ chọn ngày) xuống dòng riêng, hai con trong thanh công cụ đè nhau, hoặc lệch trục dọc. Nguyên nhân gốc: `.adm-tools { flex-wrap: wrap }` ở hai nơi, ô tìm cố định 170px. Sửa: máy tính một hàng nowrap, ô tìm co giãn, không đủ thì cả cụm xuống hàng riêng; máy tính bảng/điện thoại dùng flex-grow nên hàng cuối luôn tràn đủ. Kiểm tra tự động: sweep `toolbar-layout` (JS_LAYOUT) ở mọi trang và mọi cỡ màn hình.
## R-polish-2 Bảng lịch sử dạng thẻ chỉ áp dụng dưới 760px
Ở 761–900px (tablet dọc) thead còn hiện, hàng thẻ chỉ rộng nửa bảng. Sửa: khối bảng/thead ẩn áp dụng đủ ≤900px.
## R-polish-3 Chỉ báo gạch chân trượt trên chip danh mục
`.cat-rail` nằm trong GROUPS của slide.js nên chip nhận gạch chân. Sửa: ẩn `.kit-ind` trong `.shop-top .cat-rail`.

## Lớp lỗi: thanh công cụ rớt dòng / chip lệch
Triệu chứng: nút lẻ xuống hàng thứ hai (Xuất), tab chèn nhau. Chặn: sweep kiểm tra mồ côi sau rớt dòng và đè phần tử anh em (sweep.py dòng 38-46), CSS POLISH ở extra.css.

## R-audit-1 Bảng admin cuộn ngang trên mobile/tablet dọc
Lớp lỗi: bảng admin (Tổng quan, Đơn hàng, Sản phẩm, Khách hàng, Giao dịch, Nhật ký) chỉ hiện 3 cột đầu, phải cuộn ngang mới thấy Số dư/Lãi; mỗi bảng một luật CSS theo id nên bảng mới quên luật. Sửa gốc: một cơ chế, `kit.js` gắn `data-l` (nhãn cột), `data-t` (tiêu đề), `data-a`/`data-k` (thao tác), `data-f` (hàng phụ) cho mọi `#view-admin .tbl-wrap`; CSS "AUDIT-ADMIN" trong extra.css biến hàng thành thẻ ở ≤900px. Bảng Kinh doanh dùng chung (gỡ luật riêng `#adm-biz`). Chặn: sweep `admin-bang-thanh-the` (bảng admin phải là thẻ, không cuộn ngang).

## R-audit-2 Vùng chạm công tắc/hộp chọn nhỏ (14-18px)
Công tắc 34x18 và hộp chọn 14x14 khó chạm. Sửa: ô/hàng bao ([data-tap-ok]) là vùng chạm, bộ chuyển tiếp trong kit.js bật tắt khi chạm ngoài chính nó; không đổi kích thước nhìn thấy. Nút trả lời trong chat >=32px khi cảm ứng. Ngưỡng `tap_min` 32 trong sweep.json.

## R-audit-3 deadjs.js xóa hàm mà file strict còn gán trần / app.js còn dùng lúc nạp
Triệu chứng: trang trắng, `pmark is not defined`, `panePrice is not defined`, `bulkOpen is not defined`, `baseRender is not a function`. Nguyên nhân: bước `deadjs.js` cắt khai báo hàm trong app.js khi file viết tay "ghi đè" bằng phép gán trần (`x = function`, lỗi ReferenceError trong file 'use strict' vì không còn khai báo), khi app.js dùng tên đó như giá trị lúc nạp (`PANES = { price: panePrice }`), hoặc khi `window.X` bị đọc làm giá trị gốc (`baseRender = window.ddRender`). Sửa: không cắt các tên đó (asg, valRef, cap có window.X). Phát hiện bằng lỗi trang khi nạp (pageerror), không phải bằng sweep tĩnh: luôn chạy `python3 /tmp/dbg2.py`-kiểu kiểm tra pageerror sau khi build.

## R-audit-4 Cấu hình lưu thẳng không chuẩn hóa
PUT /api/admin/settings chỉ chuẩn hóa shop/risk/ops/mail/telegram; ví (bậc thưởng âm, thưởng 9999%), giá (chế độ lạ, bước 0), đại lý, khuyến mãi, ngân hàng lưu nguyên. Sửa: `_clean_section` (khoảng giá trị, enum, độ dài, kiểu) trong server.py. Kiểm tra: `ai/kit/support_security.py`.

## R-kh-1 Quy tắc chung đè `display` của phần tử đang ẩn
Triệu chứng: sau khi thêm `min-height/display:inline-flex` cho `.g-brand` (cảm ứng), nút logo của khách đang đăng nhập hiện khổng lồ 571x516 trên mobile. Nguyên nhân: `.g-brand{display:none}` là cách ẩn; luật chung ghi `display` làm nó hiện. Sửa: luật vùng chạm chỉ đặt `min-height`, không đặt `display` cho phần tử ẩn theo breakpoint. Chặn lặp lại: sweep `no-giant-button-or-image` (nút/ảnh cao >50% màn hình hoặc rộng >105%; trừ popup, trình xem ảnh, ảnh hướng dẫn #gFaq).

## R-kh-2 Vùng chạm dưới 32px trên máy tính bảng ngang
Triệu chứng: ở 1024px cảm ứng, nút `.btn`, `.icon-btn`, liên kết chân trang chỉ cao 28px. Nguyên nhân: token cao hơn chỉ bật khi `max-width: 900px`. Sửa: `@media (pointer: coarse) and (min-width: 901px)` dùng cùng token với mobile; liên kết chân trang `min-height:36px`. Chặn lặp lại: sweep `tap>=32px` cho viewport cảm ứng (bỏ qua phần tử ngoài màn hình, ô nhập tính theo khung bao).

## R-kh-3 Cùng một đơn, mỗi nơi một con số
Triệu chứng: đơn đã hoàn một phần: bảng lịch sử khách ghi 11.500đ (đã trừ hoàn), chi tiết đơn ghi Tổng 13.000đ, dòng Bảo hành và Hỗ trợ cùng hiện "Hoàn một phần". Sửa: tiêu đề cột đổi thành "Thực trả"; chi tiết đơn thêm dòng Thực trả; `war_info` trả thêm `term` (còn n ngày / hết hạn / không bảo hành) để dòng Bảo hành luôn là thời hạn, dòng Hỗ trợ là kết quả phiếu.

## R-kh-4 Chuỗi mới không có bản English
Triệu chứng: bật English, trang Hỗ trợ, bảng ví, FAQ và chính sách vẫn tiếng Việt. Sửa: bổ sung từ điển + mẫu trong i18n.js. Chặn lặp lại: kịch bản quét chuỗi (đặt lang=en, duyệt trang khách, liệt kê chữ có dấu còn sót) ghi trong D-049.

## R-kh-5 Ảnh hướng dẫn lệch giao diện
Triệu chứng: FAQ "Gửi yêu cầu hỗ trợ" dùng ảnh nút Bảo hành và popup cũ. Sửa: `ai/kit/guide_shots.py` chụp lại g-history, g-warbtn, g-warform từ giao diện hiện tại. Chạy lại mỗi khi đổi giao diện Hỗ trợ.

## R-kh-6 Danh sách chọn đơn cắt giữa hàng
Triệu chứng: `.sp-os` cao 220px làm hàng thứ 4 bị cắt, phía dưới trống. Sửa: `max-height:min(340px,42vh)`.

## 2026-12-12 Chuyển máy
| Ngày | Triệu chứng | Nguyên nhân | Cách quét | Cách chặn |
|---|---|---|---|---|
| 2026-12-12 | Sau build: "toast is not a function", không gửi được phiếu hỗ trợ | deadjs.js tính cả core.js (không được index.html nạp) là bản ghi đè nên xóa toast, confirmBox khỏi app.js | chỉ xét file index.html nạp | pytest test_build_keeps_shared_js_functions |
| 2026-12-12 | Tạo mã nạp lỗi 500 khi đã cấu hình tài khoản ngân hàng | services.py gọi payment_client.build_qr_data_uri không tồn tại | quét mọi tham chiếu module.hàm | pytest test_payment_client_calls_exist |
| 2026-12-16 | Mã QR phụ thuộc img.vietqr.io, trái D-040 | build_vietqr_url gọi dịch vụ ngoài | dựng EMV payload + SVG cục bộ | pytest test_qr_payload_is_valid_vietqr |

| 2026-12-18 | Chữ "Chờ shop", "xác minh với nhà cung cấp", "gửi lại sau ít phút" với khách | Câu chữ lộ nguồn hàng, sai chính sách một đơn một yêu cầu | grep toàn root + lint wording-customer | D-082 |
| 2026-12-18 | Chọn hàng làm nội dung dịch 2px (padding .on khác) | Hai rule padding khác độ ưu tiên | ui_matrix state-shift | padding cố định mọi trạng thái |

| 2026-12-18 | Nhãn thống kê Kinh doanh bị cắt ở 340px; bảng Giao dịch tràn 6px ở 600px | Chỉ đo 390/768/1280, thiếu khung biên | sweep thêm 340/600/901 | D-084 |
| 2026-12-18 | Menu mobile không tô mục đang xem | Luật `.has-ind` đặt nền trong suốt đè luật mobile | đo màu tính toán của `#rail .rl.on` | D-084 |
| 2026-12-18 | Hover nền/viền đỏ ở 8 chỗ, còn `.title=` ở admin.js | Luật hover chỉ kiểm màu đen | lint no-red-hover, no-title-attr-js | D-085 |
| 2026-12-18 | Nút ngày 40px, nút khác 36px trên mobile; biểu đồ tổng quan lệch 24h, đường lãi xuống dưới trục | `#drpTrigger` dùng `--h-ctrl-lg`; trục y bỏ qua giá trị âm | ui_matrix ctrl-height | D-089 |
| 2026-12-18 | Popup khách nhảy vị trí khi dữ liệu về; thông tin xuống dòng | Popup co theo nội dung, rộng 760px | min-height khung xương, rộng tối đa 1000px | D-090 |
| 2026-12-18 | Nút icon thiếu nhãn, ô nhập thiếu nhãn | Chưa có kiểm tra a11y | uipro_audit --strict | D-091 |

| 2026-12-18 | Tab Cần xử lý/Bán chạy bị cắt, bảng Kinh doanh tràn 53px, ô soạn tin cao, nhập nạp dính nhau | Font nút không kế thừa, padding bảng, hint hiện trực tiếp | sweep clip + uipro_audit | D-092 |
| 2026-12-18 | Popup nhảy cỡ khi dữ liệu tải muộn; cuộn mobile bị kẹt; email ba chấm; thông báo đè popup (hai nút X) | Dựng hàng sau await; thẻ chiều cao cố định lồng nhau; ellipsis; z-index toast 1300 | popup_stable + crawl | D-093..D-096 |
| 2026-12-18 | Bản phẳng hóa bị chê, ui_matrix báo chồng nút do nội dung bị cắt | Bỏ khung hàng loạt; kiểm tra không loại phần tử ẩn | ui_matrix (vis), sweep | D-098 |
| 2026-12-18 | Báo cáo Kinh doanh 23s, Rủi ro 1,9s, trang quản trị 27.000 node khi có 5.000 khách | Vòng lặp lồng O(khách x đơn), combobox khách dựng 5.000 mục, nạp toàn bộ phần tử | stress.py | D-102 |
| 2026-12-19 | Email/mật khẩu giao khách ngắt giữa chữ, mật khẩu thành cột dọc 28px; email dài đè cột "Đợi 10h"; popup Tạo yêu cầu ép tên đơn 1 ký tự; QR cấu hình thanh toán cắt mép; nhật ký admin đầy lỗi ResizeObserver giả | Luật `word-break:break-all` và cột 50% không layer; `overflow-wrap:anywhere` đặt cho cả cột; lưới 2 cột có style inline; bộ quét dò sai tên 5 trang Cấu hình | `ai/kit/shoot.py --strict` + sửa tên trang trong crawl.py | D-103, D-104 |
| 2026-12-19 | Nút lọc chữ đen thô, header Đơn hàng lệch chip, tab sản phẩm trong suốt khi cuộn, popup bán hàng sản phẩm rối và phải bấm thêm nút, popup nạp xong chỉ có toast | CSS lẻ dùng chữ gần đen; chip nằm trong khối công cụ; mask làm mờ cả nền tab; thiếu popup thành công | đo màu tính toán, shoot.py | D-105 đến D-108 |
| 2026-12-19 | Danh sách đơn nhảy loạn khi cuộn tải thêm (video) | Mỗi lần tải thêm chỉ lấy một trang rồi thay cả bảng | quan sát số yêu cầu `page=` và số dòng sau tải | D-109 |

| Logo cũ vẫn hiện do cache cùng URL | thêm ?v=47 vào mọi tham chiếu logo |
| Tab nhún/rung khi đổi tab | không đổi font-weight/transform khi chọn tab |
| Popup không rộng dù đã có CSS | style nội tuyến max-width thắng; sửa tại nguồn |
| 2026-12-21 | Nút Xóa sản phẩm hiện trống (icon thùng rác không có trong bộ icon) | ic('trash') dùng nhưng bộ icon không có tên đó, ic() trả svg rỗng | lint luật icon-exists: mọi tên icon (kể cả trong biểu thức ?:) phải có trong app.js P hoặc core/icons.js | D-121 |
| 2026-12-21 | Các luật lint thêm sau dòng gọi main() không bao giờ chạy (popup-breakpoint-gap nằm im) | `if __name__` đặt giữa file | luật mới phải đứng trước dòng gọi main; luật cũ đã sửa chữ ký; icon-exists được thử bằng file giả có icon sai | D-121 |
| 2026-12-21 | Ô trống bảng nằm lệch góc trên trái trên PC | luật mobile `td:has(>.empty){display:block}` áp cả PC | JS đặt colspan = số cột; CSS khối chỉ ở max-width 720; kho_flow đo độ lệch tâm < 10px | D-121 |
| 2026-12-21 | Số liệu Kho hàng bị đè, rớt hai dòng (tên nguồn, 65ms bị icon chồng) | hàng thông tin dùng nhiều icon + khung hẹp | tab nguồn ở trên, hàng thông tin chữ ngắn flex-wrap; kho_flow + quét tràn ngang | D-121 |
| 21/12 | Thêm tab Kho hàng ngoài Nhà cung cấp; icon chung thay logo; tên lặp 2 lần trong bảng giá; tên khách bị cắt giữa từ | kho_flow.py + đo cột; D-122 |
| 21/12 | Admin dày, bo lớn, chữ đậm, bảng sản phẩm cao nhiều dòng, phân trang | token mảnh D-123; ảnh chụp; không phân trang |
| 21/12 | Tab dạng viên và gạch chân bị chê; tab 3 tầng chồng chéo | D-125/D-127: TabControl phẳng, Cấu hình thành cây thanh trái; sweep đo chiều cao tab |
| 21/12 | `th` dính trong suốt khi cuộn | nền đặc `var(--surface)` cho mọi th sticky |
| 21/12 | Tự lưu cấu hình tải lại toàn bộ, MutationObserver toàn trang gây giật | cfgSave cập nhật cục bộ; slide.js chỉ quan sát class tab |
| 21/12 | Đường kẻ ngang dày, đếm "N mã" gây rối | D-126 mẫu bảng chung |
| 21/12 | Lỗi nặng sau v60-v61: chồng hàng Kho khi dữ liệu thật, đường kẻ đứt ở cột biểu đồ, nút Xóa rớt dòng, màu xanh lệch tông | D-136: gỡ 900 dòng CSS ghi đè, một tông cam, header Kho dựng bằng DOM thường |
| 21/12 | Cuộn bảng Kho bị về đầu và giật | `bridge.js` tải lại cả trang admin mỗi lần máy chủ báo, `refresh()` vẽ lại cả khi không đổi, cuộn thêm dựng lại cả bảng | Cuộn thêm chỉ nối dòng; vẽ lại chỉ khi chữ ký dữ liệu đổi; sự kiện admin ở tab Nguồn chỉ gọi `khLive` | kho_flow.py: giữ vị trí cuộn |
| 22/12 | Sản phẩm đặt "rẻ nhất" nhưng đơn thật vẫn mua theo thiết lập chung | `_fulfill` chỉ đọc `pricing.routing` | D-141, pytest test_mua_that_theo_uu_tien_cua_san_pham |
| 22/12 | Popup sửa ở màn ≤900px: hai cột đè nhau | lưới một cột co hàng vì `min-height: 0` | đổi sang `display: block`; catalog_flow đo hai cột đè nhau ở 340/390/768 |
| 22/12 | Tab Sản phẩm nháy, hụt bấm khi có dữ liệu mới | `vl.set` dựng lại mọi hàng rồi còn thay hàng đổi và chớp nền | `CP.vlist` theo khóa; catalog_flow kiểm hàng khác và menu đang mở còn nguyên |
| 22/12 | Popover Lọc nháy sau mỗi lần chọn | đóng rồi mở lại popover | `CP.filterPop` chỉ đổi lớp `on`; catalog_flow kiểm cùng một phần tử |
| 22/12 | Nút đặc mất chữ khi menu của nó đang mở | luật `[aria-expanded]` ghi đè nền nút chính | luật chỉ áp cho `.btn-ghost` |
| 22/12 | Kiểu cũ cứ đè ngược lên kiểu mới; chữ, bảng, ô chọn mỗi nơi một kiểu | 400 KB CSS cũ, một nửa nằm ngoài `@layer`, thắng nhau bằng độ ưu tiên | D-145: gói CSS cũ vào `@layer old`; core_check đo trên mọi trang |
| 22/12 | CSS cũ thừa một dấu `}` làm hở lớp | trình duyệt bỏ qua nên không thấy | build_css.py tự bỏ và báo |
| 22/12 | Menu của hàng nguồn tự bật khi mở popup sửa, treo sang trang khác | `automore.js` tự bấm mọi phần tử có `data-more` | chỉ nhắm `.am-s[data-more]`; đổi trang thì đóng menu; catalog_flow "khong menu nao tu bat" |
| 22/12 | Vừa lưu cấu hình mà có lúc máy chủ vẫn dùng bản cũ tới 30 giây (test webhook 401 lúc có lúc không) | đệm bị xóa trước khi ghi, luồng đọc xen giữa nạp lại bản cũ | ghi xong mới xóa đệm, thêm số thế hệ; pytest chạy 6 lượt liền đều đạt |
| 22/12 | Checkbox nằm đè lên logo ở điện thoại | hàng mới rơi vào luật lưới chung của `.ed-tbl` | loại `.prt, .rlp` khỏi luật chung; catalog_flow đo 4 khung |
| 22/12 | Lỗi `innerHTML` khi rời Nhật ký lúc đang tải | ghi vào phần tử đã bị gỡ | kiểm tra còn phần tử; core_check bắt lỗi js |
| 22/12 | Hai lựa chọn "Chờ duyệt", "Giữ giá cũ" khi giá nhập đổi không có tác dụng | máy chủ chưa từng xử lý hai giá trị này | bỏ khỏi màn hình, chỉ còn Vẫn bán và Tự ẩn |
| 22/12 | Trang Cấu hình nháy, mất chữ đang gõ khi có dữ liệu mới | mỗi tin từ máy chủ gọi `admShow('cfg')`, vẽ lại 3 lần | Cấu hình không vẽ lại theo tin máy chủ, chỉ vẽ khi thiết lập thật sự đổi; core_check "du lieu moi khong ve lai Cau hinh" |
| 22/12 | Ví nguồn ghi ~19 ngày ở Tổng quan, ~21 ngày ở Kinh doanh | hai công thức riêng | một hàm `analytics.wallet_days`; pytest test_wallet_days_dash_equals_biz |
| 22/12 | Nguồn Canboso kéo về rất ít hàng | bộ đọc bỏ mọi hàng không phải loại "account" và hàng cần email mà không báo | D-154; pytest test_canboso_slot_order_waits_then_completes (5 mặt hàng vào đủ 5) |
| 22/12 | Hàng tồn vô hạn hiện thành hết hàng | API trả null, đổi thành 0 | null hoặc số âm ở hàng slot tính là 999 |
| 22/12 | Bị nguồn giới hạn 429 vẫn gọi tiếp, hình phạt tăng cấp | coi 429 như lỗi mạng rồi thử lại | nghỉ đúng Retry-After; pytest test_supplier_rate_limit_backoff |
| 22/12 | Điện thoại không vuốt được trang Cấu hình, Nhật ký | khung không tự cuộn nhưng có `overscroll-behavior: contain` nên chặn cuộn trang | bỏ ở màn hẹp; core_check "chan cuon trang" quét mọi trang |
| 22/12 | Nhật ký hiện dãy mã số tràn khung, dòng Đổi hạn lưu lặp lại | ghi mã thay vì tên; lưu lại cùng giá trị vẫn ghi | audit_view.py; bỏ qua khi không đổi |
| 22/12 | Nút trong thư mở về localhost | địa chỉ cố định trong thiết lập máy chủ | core/site.py tự nhận tên miền khi chủ shop mở quản trị; pytest test_site_address_and_audit_view |
| 22/12 | Lỗi textContent khi rời mục Sao lưu lúc đang tải | ghi vào phần tử đã gỡ | kiểm tra còn phần tử; core_check bắt lỗi js |
| 22/12 | Kiểu xem danh sách của khách: giá và nút Mua dính sát tên, các hàng lệch nhau | lớp `.g-row` dùng cho hai thành phần, `flex` của ô Google đè `grid` của hàng | lớp riêng `.sl-row`; lint `class-collision`; core_check "lech cot"; state_check |
| 22/12 | Nút hỗ trợ nổi đè lên nút Mua | nút cố định góc phải, hàng chạy sát mép | D-156; core_check "nut noi de len noi dung" |
| 22/12 | Chữ và ô chỉ số khó đọc ở nền tối, chữ trắng trên cam chỉ đạt 3,1 đến 4,0 | màu gõ cứng cho nền sáng | dùng token; state_check đo tương phản cả nền tối |
| 22/12 | Quản trị để yên vẫn gọi máy chủ mỗi 3 đến 9 giây | mỗi lần đồng bộ nguồn đều báo dù không đổi | chỉ báo khi hàng, ví hoặc trạng thái đổi; `API.req` gộp yêu cầu trùng |
| 22/12 | Popup gửi yêu cầu liệt kê cả dãy đơn không hỗ trợ được, danh sách hẹp hơn popup | không lọc; `max-width:640px` cũ | lọc đơn; bỏ giới hạn rộng |
| 22/12 | Nhật ký lặp nhiều dòng giống hệt | ghi từng lần | gộp các dòng liền kề kèm số lần |
| 22/12 | Chữ phụ trong quản trị mờ, khó đọc (tương phản 3,1) | support.css đặt lại `--muted` riêng cho quản trị | bỏ, dùng chung #667085 (tương phản 5,0) |
| 22/12 | Không đủ tiền vẫn hiện Mua ngay, bấm thì popup đóng | không so ví với tổng tiền | nút đổi thành "Nạp thêm X", mở Nạp tiền điền sẵn số; mua lỗi giữ popup |
| 22/12 | Đối soát: cột đơn hàng và cột ví bị đảo, dấu chênh lệch ngược | API trả a là ví, b là đơn | đổi lại đúng thứ tự cột |
| 22/12 | Đơn "Mới nhất" không theo giờ | xếp theo mã số nội bộ | xếp theo thời gian tạo |
| 22/12 | Dòng đang chọn, đang rê ở điện thoại và máy tính bảng vỡ thành mảng màu rời | tô nền từng ô | tô nền cả hàng, ô trong suốt |
| 22/12 | Máy tính bảng: mỗi đơn cao 144px | lưới 3 cột của điện thoại | lưới 6 cột từ 600px, còn 74px |
| 22/12 | Dải số ở Kinh doanh đè ô bên cạnh | cột cố định 150px | tự giãn theo chữ |
| 22/12 | Sản phẩm đang lãi vẫn gắn nhãn Bán lỗ | tính lỗ khi bất kỳ nguồn phụ nào đắt hơn giá bán | chỉ báo khi không còn nguồn nào mua được vì lỗ; nguồn phụ lỗ ghi "1 nguồn lỗ" màu vàng; pytest test_l04_loss_source_skipped |
| 22/12 | Điện thoại: hàng sát mép 12px, mỗi trang một lề | lề gõ riêng từng màn | `--px`; state_check |

| 22/12 | Chữ trong danh sách chọn bị đẩy ra giữa | cả icon và chữ cùng `flex: 1 1 auto` | icon `flex: none`; align_check |
| 22/12 | Nút Gửi yêu cầu thấp hơn ô tìm 8px | luật cao 40px nằm trong lớp cũ bị bộ lõi đè | cùng `--h-ctrl`; align_check "cao khac nhau" |
| 22/12 | Chữ thẻ đầu lệch 11px ở máy tính bảng | mỗi thanh thẻ một lề | align_check "the dau lech mep" |
| 22/12 | Thông báo và nút liên hệ đè nhau | cùng góc phải dưới | kênh liên hệ thu vào khi có thông báo |
| 22/12 | Đơn đang xử lý, đơn hoàn tiền hiện "Không hỗ trợ" | cột chỉ xét bảo hành | cột Tình trạng xét trạng thái đơn trước |
| 22/12 | Xóa dữ liệu mẫu có thể xóa khách thật tên mau...@gmail.com | `LIKE 'mau_%'`, dấu _ là ký tự bất kỳ | ESCAPE và loại tên có @; pytest test_trial |
| 22/12 | Lớp CSS trùng tên làm chữ hướng dẫn xếp dọc | tiền tố `gd-` đã dùng | tiền tố `gv-`; lint class-collision |
| 22/12 | Lãi ròng so với lãi gộp kỳ trước | API thiếu số kỳ trước | `trend.prev.after` |
| 23/12 | Tự ý căn giữa mọi trang | đổi bố cục không được yêu cầu | GU.md điều 1; align_check |
| 23/12 | Icon mục đang chọn cam mà chữ không cam | hai file dùng chung tên lớp `rl-t` | đổi `rul-t`; align_check |
| 23/12 | Trang API không cuộn lên được | vùng xem `overflow: hidden` chỉ cuộn bằng lệnh | align_check SCROLL |
| 23/12 | Bấm yêu cầu hỗ trợ không thấy đang chọn | nhiều luật nền cũ đè nhau, lệch màu 0 | user_view SEL |
| 23/12 | Chữ chạm đáy dòng trong danh sách chọn đơn | chiều cao cố định 52px | user_view CLIP |
| 23/12 | Lọc xong trang nhảy lên đầu | danh sách ngắn lại làm trình duyệt kéo thanh cuộn | `shell/keep.js`; user_view JUMP |
| 23/12 | Doanh thu trang chi tiết lớn hơn bảng | chi tiết không trừ tiền đã hoàn | tính theo tiền thực thu; pytest test_biz_lines |
| 23/12 | Dữ liệu thử có đơn giao một phần, câu lỗi "nhận được 0/1" | nguồn thật không làm vậy | trial_data.tidy(); pytest test_trial |
| 23/12 | Dấu phẩy trong câu thành dấu chấm ("qua API. trừ ví") | đổi dấu ngăn nghìn cho cả câu | chỉ đổi trong số tiền |
| 23/12 | Bấm tab bị khựng | chờ hết mạng mới vẽ, đo bố cục đồng bộ, `body:has` tính lại kiểu cả trang | D-170; đo bằng khung hình đầu |
| 23/12 | Ảnh khách nằm sau phản hồi tự động | ảnh gửi bằng tin riêng sau khi tạo yêu cầu | pytest test_supwallet; user_view CHAT |
| 23/12 | Hướng dẫn từng bước chỉ vào danh sách rỗng, khung đè bộ lọc | lấy cả danh sách làm đích khi chưa có dòng nào | chỉ lấy đích có thật; user_view TOUR |
| 23/12 | Ảnh ở Câu hỏi thường gặp là giao diện cũ | ảnh chụp tay, không ai chụp lại | guide_shots.py |
| 23/12 | Thêm cột làm vỡ thẻ trên điện thoại | CSS chọn cột theo thứ tự nth-child | `xlFit` gỡ cột phụ khỏi bảng |
| 23/12 | Ô nhập số tiền còn 40px khi nút dài | hàng không xuống dòng | `.tp-row` xuống dòng; user_view |
| 23/12 | Nút Mua lại ở Lịch sử bấm không ăn khi cột liên hệ hiện | nhãn kênh liên hệ trong suốt vẫn nhận bấm | nhãn tách khỏi khung icon; user_view CHE |
| 23/12 | Thẻ gợi ý nguồn dính vào bảng | lề âm -18px của bố cục cũ còn sót | bỏ lề âm; scroll_check DINH |
| 23/12 | Đơn hàng tự tải mãi dù không cuộn | nút tải thêm nằm ngoài vùng cuộn nên luôn trong tầm nhìn | automore xem vùng cuộn của bảng |
| 23/12 | Doanh thu, khách mua ở Đơn hàng lệch Tổng quan | tính cả đơn đang xử lý | loại đơn đang xử lý, đơn lỗi |
| 23/12 | 299 tin giá nhập trong một ngày | thời gian nghỉ chỉ nhớ trong bộ nhớ, khởi động lại là mất | so với tin đã lưu trong 6 giờ |
| 23/12 | Thông báo nổi che nút Từ chối, Đóng yêu cầu | đặt ở góc dưới phải | góc trên phải; eye_check DOCK |
| 23/12 | Tab Kinh doanh có viền bo góc, các tab khác thì không | thẻ mới không nằm trong danh sách làm phẳng | `#adm-biz > .card.bz` |
| 23/12 | Chữ "1 sản phẩm" dính vào tên danh mục | hai chữ nằm chung hàng không khoảng cách | bỏ vì lặp |
| 23/12 | Dữ liệu lớn không vào máy chủ dự án | chỉ nạp khi có DEV_RELOAD=1, web được mở bằng cách khác thì bỏ qua trong im lặng | nhận biết máy cá nhân, thêm nút nạp tay; test_dev_box |
| 23/12 | Tài khoản khách ở thẻ đơn bị cắt "thu52066@mail...." | cột hẹp và ép một dòng | thẻ rộng hơn, cho xuống dòng; owner_check |
| 23/12 | Biểu đồ popup nguồn hẹp 280px | tên lớp CSS trùng lớp cũ `.pv-m` | đổi sang `.ngp-*`; owner_check đo bề rộng biểu đồ |
| 23/12 | Ví nguồn đủ 1 cái nhưng gửi mua cả 10 nên bị từ chối hết | không so số cần mua với ví trước khi gửi | gửi đúng số ví mua được; test_hold |
| 23/12 | Lỗi có chữ "tài khoản" bị hiểu là hết kho | dò chữ "kho" nằm trong "khoản" | dò theo từ; test_canboso_ip_penalty_and_errors |
| 23/12 | Tài khoản nguồn tặng thêm bị bỏ mất | cắt danh sách theo số đặt mua | ghi vào tiến trình đơn |
| 23/12 | Đổi bảo hành hết hàng vẫn báo khách đã đổi | không xem kết quả đơn đổi | đơn đổi hỏng thì giữ yêu cầu mở; đổi lại được nhiều lần |
| 23/12 | Đơn nguồn không trả lời không đóng được | chỉ hoàn được đơn đã xong | quản trị đóng và hoàn, có nhắc hỏi nguồn trước; test_hold |
| 23/12 | Tắt máy giữa lúc mua thì mua lần hai | dấu vết 'pending' không được coi là đang mua | hỏi lại cùng mã; test_restart_while_buying_never_buys_twice |
| 23/12 | Hai lượt cùng mua một đơn | gỡ khóa đơn khi còn lượt đang chờ, vòng hỏi lại không khóa | giữ khóa, một lượt hỏi lại; test_parallel_runs_buy_once |
| 23/12 | Nguồn chớp lỗi một nhịp là hoàn tiền đơn đang chờ | thấy hết nguồn là đóng đơn | còn giờ hẹn thì chờ tiếp; test_source_blip_keeps_waiting |
| 23/12 | Đơn mới giành tiền vừa nạp cho đơn cũ | không để dành tiền ví | test_topup_reserved_for_waiting_order |
| 23/12 | Giao tài khoản rỗng cho khách | nguồn trả dòng trống vẫn tính là hàng | test_blank_accounts_not_delivered |
| 23/12 | Khách tự hủy lại nhận thư "vừa hết hàng" | dùng chung kết quả đơn hỏng | test_cancel_reads_as_cancel |
| 23/12 | Chưa đăng nhập, ít hàng: tiêu đề "Tất cả" trôi vào giữa | JS đặt cứng bề rộng rồi CSS căn giữa | JS chỉ đặt padding; owner_check "thẳng mép trái" với 1 danh mục, ít hàng, không có hàng |
| 23/12 | Chủ cửa hàng thấy 16 món, khách thấy 4 | hàng thử lẫn vào Cửa hàng của quản trị | test_admin_storefront_same_as_guest |
| 23/12 | Nút ghi "Hủy" nhưng bấm là xóa thành viên | confirmBox đổi nhãn nút đầu tiên, trúng nút phụ | owner_check "giữ đúng nhãn" |
| 23/12 | Khung Kênh liên hệ lọt sang tab khác | display:flex đè thuộc tính hidden | owner_check "không lọt sang tab khác" |
| 23/12 | Đơn đến lúc đang mở popup không hiện ra | bỏ qua cập nhật khi mở popup mà không tải bù | bridge.js tải bù khi đóng popup |
| 23/12 | Kinh doanh và Tổng quan lệch doanh thu từng giờ | chia mốc theo phút hiện tại | test_biz_hours_match_overview |
| 23/12 | Ngoài Cửa hàng mất chuông, ngôn ngữ, tài khoản | thanh công cụ chỉ nằm trong một trang | owner_check "đủ chuông, ngôn ngữ, tài khoản" |
| 23/12 | Nhật ký tắt bán vẫn ghi Bật bán | chỉ lưu tên trường, không lưu giá trị | test_audit_on_off |
| 24/12 | Chữ lọt qua khe trên tiêu đề bảng khi cuộn | viền bảng gộp hở 1px với tiêu đề dính; mức phóng Windows lẻ điểm ảnh | gap_check.py ở 100, 110, 125, 150% |
| 24/12 | Nhật ký hai dòng chữ đè nhau | cột flex ép dòng về chiều cao tối thiểu | eye_check, .au-r flex none |
| 24/12 | Tab Cửa hàng, Thông báo trong Cấu hình trống khi xem tiếng Anh, Thái | so chữ đang hiện với nhãn tiếng Việt; phải so bằng viText() | lang_check.py báo TAB TRONG |
| 24/12 | Banner khách lạ hiện "Chỉ từ" không có giá khi chưa có hàng | bỏ dòng có {gia} khi không có giá | guest.js |
| 24/12 | Nút mũi tên xuống bị tin nhắn đè, Hỗ trợ cuộn cả trang trên điện thoại | .sp-bub có z-index 1 còn nút không có; khung danh sách không có chiều cao | sup_scroll.py |
| 24/12 | Chữ lọt qua tiêu đề bảng trong popup khi bật gương mờ | biến nền nhạt bị đổi thành trong suốt cho cả popup, tiêu đề dính dùng chung biến đó | opaque_check.py (sáng, tối, bật tắt gương) |
| 24/12 | Popup xám đục, tiêu đề mục thành vệt trắng khi bật gương mờ | nền popup trong 78% trên lớp phủ tối | popup có bảng 98%, popup thường 95% |
| 24/12 | Cụm sáng tối, chuông, ngôn ngữ, tài khoản bị dời xuống thanh bên | AI tự gom khi soát lỗi | owner_check đo vị trí; D-206 cấm tự dời |
| 24/12 | Ví và Hỗ trợ của khách nhiều đơn chậm nửa giây, cả máy chủ phải đợi | vẽ 50 mã QR đã xong; mở 861 kết nối cho một lần gọi | test_fast.py |
| 24/12 | "Hết nguồn mua được" báo đi báo lại | bộ nhớ chống lặp mất khi khởi động lại | test_same_notice_once_in_six_hours |
| 24/12 | Gửi tin thì thẻ đơn mất rồi hiện lại | máy chủ trả yêu cầu thiếu phần ngày mua, tài khoản, lãi, lại vẽ lại cả khung | ops_check "gửi tin" đếm số phần tử bị gỡ phải bằng 0 |
| 24/12 | Giao dịch cuộn không tự tải | nút tải không nằm trong danh sách tự bấm | ops_check "cuộn tới đâu"; mọi chỗ dùng kit.more |
| 24/12 | Điện thoại: menu mở ra bị khung chat hỗ trợ che, bấm không được | menu và khung chat cùng z-index 30, cái vẽ sau thắng | `layer_check.py` soi 45 điểm trên mỗi lớp ở mọi trang; lint `tang-lop` |
| 24/12 | Máy tính: bảng ngôn ngữ ở thanh bên bị cắt mất chữ | bảng rộng hơn chỗ còn lại, thanh bên ẩn phần tràn | `layer_check.py` mục ngôn ngữ |
| 24/12 | Cửa hàng chưa có hàng vẫn hiện Danh mục trống và ô tìm | vẽ khung không xét số món | khối 77 trong `polish.css` |
| 24/12 | Marketing: hai màn hiện chồng nhau, dải cam trống giữa bảng | phần tử có `hidden` nhưng CSS đặt `display: flex` nên vẫn hiện | bỏ hẳn hai màn; sweep bốn trang admin-marketing |
| 24/12 | Marketing: nút cam kéo dài hết ngang | `.btn-primary` gốc rộng 100%, chỗ dùng không đặt lại | sweep mục no-giant-button-or-image |
| 24/12 | Hộp hỏi "Bỏ thay đổi?" nằm dưới popup, bấm không được (mọi popup có soạn thảo) | hộp hỏi và popup cùng z-index 1000, popup vẽ sau thắng | `#modalMsg` 1010 trong `catalog.css` |
| 24/12 | Test Marketing báo qua ở máy dựng nhưng hỏng trong dự án | chạy với bản giả lập của `test_core`, gọi thẳng fixture `_calm` | `test_marketing.py` chạy trên app thật |
| 24/12 | Đơn đổi mới ghi lãi "+-6.500" màu xanh | ghép dấu cộng cho mọi số khác 0 | `kit.lai` dùng chung; `ops_check.py` "lãi âm" |
| 24/12 | Dòng nguồn chữ đè nhau khi có hai nhãn hoặc tên dài | hàng cao cố định, nhãn không co, tên bị bóp từng chữ | mỗi dòng một nhãn, cao 60/96px; `spec_check.py` cuộn hết danh sách soi đè chữ |
| 24/12 | Trang sửa sản phẩm ở 1440 tên nguồn bị bóp mỗi chữ một dòng | cột 30 ngày chiếm chỗ, tên hàng lặp tên sản phẩm | bỏ cột ở dưới 1600, ghi tên nguồn trước; `spec_check.py` cột tên từ 120px |
| 24/12 | Popup Quy tắc giá chữ bị bóp thành cột dọc | luật cột của bảng nguồn viết rộng, trúng cả bảng khác | luật chỉ gắn vào `#edWy`; `spec_check.py` soi khối chữ bị bóp trong mọi popup |
| 2026-12-24 | Điện thoại vuốt hàng tab sang trái phải bị giật về chỗ cũ | `boot.js` canh tab đang chọn vào giữa mỗi khi trang có thay đổi bất kỳ (số nhảy, thông báo), kể cả lúc đang vuốt | tìm mọi chỗ gán `scrollLeft` hay `scrollIntoView` trong MutationObserver | chỉ canh khi đổi tab hoặc đổi bề rộng; `swipe_check.py` |
| 24/12 | Zalo trên điện thoại: nút thao tác tin nhắn thấy nhưng chạm không ăn | mở lại nút bị ẩn mà quên `pointer-events` | mở nút ẩn thì đặt cả `opacity` và `pointer-events`; bấm thử thật ở 390px, không chỉ nhìn ảnh |
| 24/12 | Đếm số dòng đã đổi luôn ra 0 hoặc sai | `db.ex` trả `lastrowid`, không phải số dòng | cần số dòng thì dùng `db.tx()` và `rowcount` (`lots.run`); `test_lots` kiểm con số |
| 24/12 | Nhật ký hiện mã nội bộ như `warranty.approve` thay vì tên việc | thêm việc mới ở máy chủ mà quên tên trong bảng `AUDIT_T` hoặc `X` của `audit.js` | mọi mã `db.audit` phải có tên tiếng Việt; `test_audit_actions_have_names` dò toàn bộ mã nguồn |
| 25/12 | Thư đến lệch 7 tiếng, xếp sai thứ tự | ngày thư đuôi `-0000` được Python trả về không kèm múi giờ nên bị hiểu là giờ máy | không có múi giờ thì coi là UTC; `test_date` trong `test_mailbox.py` |
| 25/12 | Tên có dấu trong phần trích thư hiện `=?utf-8?b?...` | dùng `formataddr` cho chữ hiển thị, hàm này chỉ dành cho đầu thư | chữ hiển thị tự ghép tên và địa chỉ; `test_reply_threads_and_phone` kiểm tên có dấu |
| 25/12 | Xem phản hồi của một đợt mất 25 giây khi có 60.000 cuộc thư | chỉ mục một phần (`WHERE contact_id<>0`) không được dùng khi nối `b.contact_id=c.id`; câu truy vấn con chạy cho mọi dòng trước khi cắt 60 dòng | chỉ mục đầy đủ, chọn mã dòng trước rồi mới tính cột phụ; `test_lookup_uses_index` |
| 25/12 | Zalo: thả một cảm xúc mà hiện số 2, không bỏ được | cảm xúc của mình ghi hai khóa, một theo mã tài khoản, một theo tên trong tin dội về | luôn ghi theo mã người thả, bỏ qua tin dội về của chính web, dữ liệu cũ tự dọn; `test_fail_retry_undo_react` |
| 25/12 | Số điện thoại trong Zalo hiện khung nút mặc định của trình duyệt | dùng lớp `mk-c1` của Marketing, ngoài màn đó không có kiểu | nút trong màn nào thì dùng lớp của màn đó hoặc của kit; `pop_check.py` dò nút còn viền mặc định |
| 25/12 | Danh sách chọn hẹp hơn ô bấm, mép lệch | bề rộng cố định 236px | rộng tối thiểu bằng ô bấm; `pop_check.py` |
| 25/12 | Khung tải của Zalo còn sót dưới danh sách | chèn khung chờ mà không đánh dấu để dọn | đặt `_e` cùng lúc với khung chờ |
| 25/12 | Danh sách chọn lệch mép ô, chữ phía sau lộ qua nền | bề rộng cứng 236px, nền trong 78%, lề trong mỗi nơi một số | `CP.pop` lấy rộng theo ô bấm, nền đặc; sweep `popover-khop-o-bam` |
| 25/12 | Bấm Bỏ chọn mà ô tick vẫn sáng | bảng vá theo HTML, thuộc tính `checked` do người bấm không đổi theo | vẽ xong đặt lại `checked` từ dữ liệu |
| 25/12 | Thanh công cụ soạn mẫu đè lên chữ trong thư | thanh nổi đặt theo vị trí khối | gắn cố định phía trên thư |

| 2026-12-25 | Danh sách chọn dài đè lên ô bấm ở màn hình thấp | popup không giới hạn theo khoảng trống hai phía | `ai/kit/pop_check.py` đo khoảng cách ở mọi ô chọn 390 và 1440 | `CP.pop` giới hạn chiều cao danh sách theo phía rộng hơn |
| 2026-12-25 | Bấm vào hàng lô hoặc mép ô tích mà ô không tích | `data-tap-ok` trên `<label>`: mã chung bấm hộ một lần, nhãn tự bấm lần nữa nên hủy nhau | `grep -rn 'label[^>]*data-tap-ok' frontend/static/js`; `ai/kit/ops_check.py` bấm thử cả label lẫn div | `kit.js` bỏ qua khi `label.control` chính là ô đó |
| 2026-12-25 | Đổi mật khẩu admin xong mở lại web là về mặc định | `seed_admin` so với `ADMIN_PASS` mỗi lần mở | `grep -n pass_hash backend/app/jobs/seed.py` | `test_admin_pass_not_reset` |
| 2026-12-25 | Nhiều khách đăng nhập cùng lúc bị báo thử quá nhiều | Sau Cloudflare mọi khách chung địa chỉ 127.0.0.1 nên chung hạn mức | `grep -rn 'client.host' backend/app` | `test_ip_behind_tunnel` |
| 2026-12-25 | Dọn dữ liệu làm tài khoản đã giao quay lại kho bán, tạo lại sản phẩm giá cũ | `commercial.run` đặt `sold_ref=NULL` và gọi `ensure_catalog` | `grep -n sold_ref backend/app/services/commercial.py` | `test_wipe` so nguyên `local_stock` |
| 2026-12-25 | Sản phẩm "Link Join Canva" nằm ở danh mục Link | Lấy từ đầu tiên của tên | `guess_category` | `test_brand_category_and_tidy` |
| 2026-12-26 | Dải tab trên điện thoại không vuốt tới mục cuối | dải dài hơn màn nhưng lề âm và căn giữa giữ chỗ, chuột không kéo được | `ai/kit/strip_check.py` vuốt, kéo, lăn thật ở 320 đến 768 | bộ xử lý chung cuối `core/motion.js`, `touch-action: pan-x pan-y` |
| 2026-12-26 | Chữ trạng thái Gmail đè lên cụm nút | câu lỗi dài trong cột hẹp không xuống dòng | xem ảnh 1440, 820 | lỗi rút còn vài chữ, cột cho xuống dòng |
| 2026-12-26 | Tên người gãy từng chữ ở tablet | `overflow-wrap: anywhere` cho cột co về rất hẹp | `grep -n "overflow-wrap: anywhere" frontend/pipeline/*.css` ở ô tên | `break-word`, bớt cột ở 768 đến 1280 |
| 2026-12-26 | Nút sao chép email nằm dưới ô chọn trên điện thoại | luật chừa lề bị luật khác cùng độ ưu tiên đè | đo `padding` ô đầu ở 390 | luật gắn `tr[data-id]` |
| 2026-12-26 | Gmail bị Google giữ thì cứ 8 giây lại đăng nhập | `rest()` không dời `next_probe_at` | `test_busy_waits` | dời cùng `rest_until` |
| 2026-12-26 | Mẫu thư đã sửa giá bị xóa khi nâng cấp | chỉ so tiêu đề và đoạn đầu | `test_edited_template_kept` | so cả nội dung, lưu bảng `email_templates_v17` |
| 2026-12-26 | Cấu hình lưu bằng `put_section` mà đọc lại thấy rỗng | `get_settings` chỉ trả các mục có trong `DEFAULT_SETTINGS` | `test_only_owner_shares` | đọc thẳng bảng `settings` cho mục riêng |
| 2026-12-26 | Số 0 hiện thành "−0đ" | ghép dấu trừ vào trước số mà không xét bằng 0 | `grep -rn "'−' + fmt(" frontend/static/js` | dùng hàm có xét dấu `sg()` |
| 2026-12-26 | Ảnh Google trong bảng Gmail đẩy chữ xuống dòng | CSS chỉ viết cho hình vẽ `.sp-gav`, quên ảnh thật `.sp-pav` | `grep -n "sp-gav" frontend/pipeline/*.css` phải có `sp-pav` đi cùng | viết `:is(.sp-gav, .sp-pav)` |
| 2026-12-26 | Phòng chung bị dựng lại khi có đơn mới, mất chế độ điều khiển | `show()` ghi đè `innerHTML` mỗi lần `admShow` | `room_check.py` | đang ở phòng thì chỉ cập nhật |
| 2026-12-26 | Mic vẫn thu sau khi đăng xuất | chỉ đóng đường nối, không tắt luồng mic | `room_check.py`, `test_logout_leaves_room` | `roomQuit()` khi đăng xuất và khi bị ngắt |
| 2026-12-26 | Màn hình chia sẻ sót ô hình cũ | hàng đợi đầy thì bỏ cả gói hình, giải mã song song vẽ sai thứ tự | `test_room.py` | hình không bao giờ bị bỏ, giải mã nối tiếp |
| 2026-12-26 | Menu chọn lật lên che mất chính nút bấm ở điện thoại | lệch 1px khi tính chỗ trống nên lật sang phía hẹp hơn | `pop_check.py` | chỉ lật khi phía trên rộng hơn phía dưới, chừa thêm 2px |
| 2026-12-26 | Bảng nguồn hàng cuộn cả trang | thêm khung `#suT` bọc bảng, luật `.bz-m > .bz-tw` không còn khớp | `nest_check.py` | luật cuộn đặt trên khung bọc và bảng bên trong |
| 2026-12-26 | Đăng nhập gần nhất sai khi người đó vẫn đang mở web | `aUser` bỏ mất `last_seen`, online tính theo lần gọi `/api/me` | `test_online_follows_open_page` | online lấy theo đường nối đang mở |
| 2026-12-26 | Nút giỏ hàng che số Đã bán trên thẻ ở điện thoại | hai cụm chung một dòng, chữ không được rút | mắt, ảnh 390 | giá và nút một dòng, tồn kho và đã bán dòng dưới |
| 2026-12-26 | Cột nút thao tác lệch giữa các dòng | số nút mỗi dòng khác nhau mà cột căn trái | `row_check.py` | căn phải |
| 2026-12-26 | Báo Expecting value khi đọc Vietcombank | đọc JSON từ trang trống hoặc trang bảo trì, lỗi là báo ngay và gọi tiếp mỗi 5 giây | `test_vcb.py` | `_send` phân loại lỗi, chờ tăng dần, báo sau 5 phút |
| 2026-12-26 | Ô soạn tin cao vọt khi vừa mở trang | đo chiều cao chữ lúc khung chưa có bề rộng | mắt, `room_check.py` ảnh 1 | chưa có chữ thì để chiều cao tự nhiên |
| 2026-12-26 | Nút trong khối họp nhảy lên góc trang | trùng tên lớp `.rc-x` của hộp khác | mắt | tên lớp mới phải tìm trong CSS trước khi đặt |
| 2026-12-26 | Có thể sót tiền khách khi giờ cao điểm hoặc web tắt vài ngày | trang giao dịch sau hỏng mà vẫn tính là đọc xong; vừa mở web chỉ đọc từ hôm qua | `test_vcb.py` | hỏng một trang thì bỏ cả lượt, ghi từ cũ đến mới, vừa mở web đọc lùi 3 ngày |
| 2026-12-26 | Tải lại trang làm cuộc họp đóng rồi mở lại | cửa sổ mới gửi "chưa vào họp" bị hiểu là người cuối rời | `test_call_card_and_notice` | chỉ đóng ngay khi ghế đó đang họp mà bấm rời |
| 2026-12-26 | Bấm rời khi còn hỏi quyền mic, bấm Cho phép lại bị kéo vào họp | không nhớ lượt bấm trước khi chờ | rà mã | so số lượt sau mỗi lần chờ quyền |
| 2026-12-26 | Biểu tượng nằm trên chữ ở bảng ví khách | hai nơi cùng đặt tên lớp `.wk` | mắt | lớp mới đặt tên riêng, tìm trong CSS trước |

## Phòng họp ngắt luồng (26/12)
- Video camera bị gỡ khỏi trang khi đổi tab con thì tự dừng, người khác thấy hình đứng: `face()` phải bật lại. Hủy hẹn nối lại khi vẫn còn cần thì kẹt "Đang nối lại": `drop()` chỉ chạy khi không cần. Chuỗi HTML chứa giờ hoặc `?t=` làm thanh bên dựng lại liên tục: điền giờ bằng `roomFill`. Kiểm: `room_check.py` (rớt mạng, tải lại, đổi trang).

## Mất chữ đang gõ và thư gửi không hiện (26/12)
- Ô phản hồi bị thay bằng câu "chưa có mật khẩu ứng dụng" khi Gmail mất kết nối thoáng qua: `foot()` không thay khi đang có ô soạn. Bảng Gmail vẽ lại mỗi 30 giây vì mã 2FA: `draw()` chờ gõ xong. Trang tự tải lại lúc chép mã mới: `devreload.js` xét cả ô soạn định dạng, hộp đang mở, đang họp.
- Gửi thử không ghi vào Hộp thư; thư soạn thẳng trong Gmail tới người lạ bị bỏ; lỗi ở một thư làm hỏng cả lượt đọc. Kiểm: `mailbox_check.py`, `test_mailbox.py`.
- Máy kiểm đăng nhập nhiều lần bị giới hạn 429 rồi báo lỗi giả: đăng nhập một lần, dùng `storage_state`.
- Quay lại cửa sổ trình duyệt hoặc có đơn mới thì `admRun` gọi `admShow`, trang Marketing dựng lại từ đầu: đang đứng đúng trang thì chỉ gọi `soft()`. Trang quản trị mới nào cũng phải tự nhận ra lượt gọi lại này. Kiểm: `mailbox_check.py` (bắn sự kiện focus trong lúc gõ).

## R-295 (26/12) Popup hỗ trợ vỡ vì trùng tên lớp
- Nguyên nhân: `room.css` đặt luật trần `.rc` cho hàng đang họp, trùng phiếu `.rc` của popup hỗ trợ, nạp tiền, giao hàng.
- Chặn: đổi thành `.rdk`; `clash_check.py` so tên lớp giữa các màn.

## R-296 (26/12) Hộp thư: việc làm nhầm người, thư mới bị bỏ qua lúc đang gửi
- Đang chọn nhiều mà bấm xóa ở đầu khung thì xóa các dòng đã chọn: nay nút đầu khung chỉ áp cho người đang mở.
- Thư tới trong lúc đang gửi: gửi xong tải lại cuộc đang mở. Gửi lỗi sau khi sang người khác: chữ về nháp của đúng người.
- Phản hồi bằng Gmail hay điện thoại thì người đó hết "chưa đọc".
- Danh sách thư trên điện thoại che hàng tab Marketing: `mailbox_check.py` đo tab còn bấm được.

