# Kế hoạch kiểm thử UI/UX (góc nhìn người dùng)

Nguyên tắc: mỗi ca đo bằng số (px, ms, màu tính toán), chạy ở PC 1280, tablet 768, mobile 390 và 318. Ca nào chưa có kiểm tra tự động thì ghi "nợ" và làm tiếp.

## A. Luồng người dùng (admin)
| # | Luồng | Kỳ vọng đo được | Kiểm tra |
|---|---|---|---|
| A1 | Cấu hình, chọn mục trong thanh trái | Nội dung đổi dưới 150 ms, không tải lại trang | kho_flow, đo thời gian |
| A2 | Nguồn: Tất cả, từng nguồn, tìm một mã ra nhiều nguồn | Lọc dưới 50 ms với 500 mã, giữ vị trí cuộn | kho_flow |
| A3 | Bật/tắt Lấy về, công tắc, tự lưu cấu hình | Đổi ngay (lạc quan), không vẽ lại cả trang, không nháy "Đang tải" | kho_flow, đếm yêu cầu mạng |
| A4 | Bấm biểu đồ biên độ giá | Popup mở dưới 300 ms, bảng lịch sử trái, biểu đồ phải, giờ phút giây | hist.py (ảnh) |
| A5 | So sánh giá nhiều nguồn | Chỉ hiện khi mã có từ 2 nguồn; màu từng nguồn khớp chú giải | cmp.py (ảnh) |
| A6 | Đồng bộ trực tiếp đổi giá hoặc tồn | Ô đổi nháy màu đúng 5 giây rồi tắt | nợ: đo bằng đồng hồ giả |
| A7 | Sản phẩm: cuộn tải thêm, bật Hiện | Mỗi lần +60 dòng, công tắc đổi ngay, lỗi thì hoàn lại | admin sweep |
| A8 | Khách: Lịch sử, tách Đơn mua và Ví trong thanh trái | Tab trong trang ẩn ở PC, hiện ở mobile | ảnh |

## B. Logic UX
- Không có hai nơi cho cùng một việc (đã bỏ Kho riêng, bỏ hai tầng tab Cấu hình).
- Chỉ số tổng đặt mờ cạnh tiêu đề cột đầu, không chiếm dòng riêng.
- Hành động phá hủy chữ đỏ kèm icon; hành động nhập chữ màu accent kèm icon.
- Số đổi khi đồng bộ có phản hồi thị giác 5 giây; admin ngồi xem không phải F5.

## C. Logic UI/CSS (mỗi lớp lỗi có kiểm tra)
| Lớp lỗi | Kiểm tra |
|---|---|
| Lệch, đè, chèn, che khuất | sweep: overlap, clip |
| Tràn chữ phải có dấu ba chấm | sweep: clip(tran/cat chu) |
| Trong suốt khi cuộn (th dính) | nền đặc `th`; sweep sticky bg |
| Lệch cỡ control | sweep: heights (tab cùng chiều cao) |
| Bôi đậm quá | luật D-130: tối đa 500; lint |
| Lệch font | lint: font-family chỉ qua token |
| To, thô, dày | token mảnh D-123; lint chiều cao |
| Vùng chạm dưới 32px trên cảm ứng | sweep tap>=32px |
| Vòng focus bo | luật D-133; kiểm tra computed outline = 0 |

## D. Hiệu năng
- Mục tiêu 6x CPU: chuyển tab dưới 250 ms, mở popup dưới 300 ms, 500 mã vẽ dưới 60 ms.
- Quan sát DOM chỉ theo lớp tab; ô thanh trái và tab dùng một chỉ báo trượt dùng chung.

## E. Việc còn nợ (đã xin xác nhận hướng)
1. Sắp xếp theo cột và bộ lọc dùng chung cho mọi bảng (một hàm trong core).
2. Gộp Nhà cung cấp vào Sản phẩm: nút "Nhà cung cấp" mở lớp cấu hình nguồn ngay trong trang Sản phẩm, đóng lớp thì quay về bảng.
3. Đồng hồ giả để đo nháy 5 giây tự động.

## F. Tab Sản phẩm (tự động: `BASE=http://127.0.0.1:8090 python3 ai/kit/catalog_flow.py`, khung 1280, 768, 390, 340)
| Nhóm | Việc người dùng làm | Kết quả phải thấy |
|---|---|---|
| Danh sách | Tìm "capcut", tìm từ không có, bấm Bỏ lọc ở màn rỗng | Lọc ngay, màn rỗng có lối ra, bỏ lọc trả đủ hàng |
| Danh sách | Mở Lọc, chọn danh mục | Popover đứng yên, số kết quả đổi, nút Lọc hiện số bộ lọc |
| Danh sách | Sắp giá bán cao nhất | Giá giảm dần |
| Danh sách | Bấm ⋯, bấm Esc | Menu 236px, vạch ngăn, mục Xóa đỏ, Esc đóng |
| Danh sách | Tắt rồi bật bán | Lưu thật trên máy chủ, không tải lại trang |
| Realtime | Tồn đổi khi menu đang mở | Chỉ ô tồn đổi, menu và các hàng khác giữ nguyên |
| Popup sửa | Đổi tên rồi đóng | Hỏi trước khi bỏ; chưa đổi thì nút Lưu khóa |
| Popup sửa | Đặt 40% lãi rồi Lưu | Giá xem trước bằng giá đã lưu |
| Popup sửa | Đổi thứ tự nguồn bằng phím và kéo thả | Thứ tự đổi đúng |
| Thêm nguồn | Tìm, chọn, Gắn | Nguồn mới nằm trong bảng, lãi tính đúng |
| Kho riêng | Dán 3 dòng có 1 trùng | "Hợp lệ 2", "Trùng 1", nhập được, xóa được |
| Ảnh | Bấm ô ảnh, xoay, Dùng ảnh, Bỏ ảnh | Ảnh vào đúng ô, bỏ được |
| Nguồn | Chọn hàng, Gắn vào sản phẩm; lọc giá nhập từ 50.000 | Thanh chọn hiện, danh sách sản phẩm mở, lọc đúng |
| Lịch sử giá | Bấm giá nhập | Popover nằm trọn trong màn hình |
| Bố cục | Mọi màn trên ở 4 khung | Không đè, không tràn, không số nào bị cắt, không cuộn ngang |
| Mua hàng | Sản phẩm đặt rẻ nhất, khách mua | Đơn lấy đúng nguồn rẻ nhất (pytest) |
| Cách mua | Bấm thẻ Rẻ nhất rồi Lưu | Nguồn trên thẻ đúng là nguồn máy chủ sẽ mua |
| Cách mua | Đặt giá nhập tối đa thấp hơn mọi nguồn | Cả ba thẻ báo không mua được, trước khi lưu |
| Thêm nguồn | Mở bước Thêm nguồn | Ảnh, bảo hành, giá bán ẩn; có nút quay lại; thấy giao đủ, bảo hành, uy tín từng mặt hàng |
| Quy tắc | Chọn Tự bỏ qua, đổi giao lỗi thành 33% | Tự lưu, danh sách đang vượt đổi sang Đang chặn |
| Rủi ro | Nguồn giao lỗi 33% (pytest) | Chỉ báo thì vẫn mua; Tự bỏ qua thì sang nguồn kế tiếp |
| Rủi ro | Nguồn mới 3 đơn, giao đủ cả 3 (pytest) | Chưa xếp hạng, không nhảy lên đầu |
| Rủi ro | Ví nguồn hết tiền gây lỗi (pytest) | Không trừ uy tín của nguồn |
| Cảnh báo | Nguồn vừa bị chặn (pytest) | Báo đúng một lần, nói rõ đang mua từ đâu |

## G. Bộ lõi giao diện (tự động: `python3 ai/kit/core_check.py`, 4 khung, mọi trang quản trị và trang khách)
| Nhóm | Điều phải đúng trên mọi trang |
|---|---|
| CSS | Không tràn ngang, không chữ đè chữ, không số tiền bị cắt, không số trong ô nhập bị cắt |
| CSS | Không chữ nào đậm hơn 600 hay mỏng hơn 450; chữ trong bảng cùng một độ đậm; không chữ nhỏ dưới 11px |
| CSS | Đầu bảng dính không trong suốt khi cuộn; ô chọn cùng hàng cùng chiều cao, không viền kiểu cũ |
| UI | Checkbox và nút tròn là của bộ lõi; thanh bên phẳng, không nhóm |
| Tốc độ | Mở ô chọn dưới 100ms; đổi trang lần hai dưới 200ms |
| Logic | Tìm cài đặt "am luong" rồi Enter thì tới đúng mục Sự kiện |
| Logic | Rời trang khi đang tải không sinh lỗi js |

## H. Quy tắc giá, mẫu thư
| Người dùng làm | Phải thấy |
|---|---|
| Tạo quy tắc theo khoảng giá, chọn sản phẩm | Cột Giá mới hiện ngay; dòng "N giá sẽ đổi"; lưu xong giá đúng bằng giá xem trước |
| Xóa quy tắc đang dùng | Sản phẩm về quy tắc chung, có hỏi trước |
| Chọn nhiều sản phẩm, bấm Giá bán | Gán được một quy tắc cho tất cả |
| Bấm sự kiện Đơn mới | Mở mẫu thư, xem trước đúng như khách nhận, có nút Xem đơn hàng |
| Sửa tựa, chèn {sanpham} | Xem trước đổi theo, nút Lưu bật; Về mẫu gốc trả lại chữ cũ |
| Chèn biến không thuộc mẫu | Máy chủ từ chối và nói rõ biến nào |
| Lưu mục cấu hình khác | Mẫu thư đã sửa còn nguyên |

## I. Tương tác, mã QR, hàng cần email (tự động: `python3 ai/kit/ux_flow.py`, 1536, 820, 390)
| Người dùng làm | Phải thấy |
|---|---|
| Bấm giữ hàng, nút, thẻ sản phẩm | Kích thước không đổi |
| Bấm một sản phẩm | Bảng được thay bằng trang sửa, tràn khung, có địa chỉ riêng; nút lui về đúng chỗ đang cuộn |
| Sửa rồi sang trang khác | Hỏi Bỏ thay đổi |
| Mở Nhật ký, lăn chuột | Danh sách cuộn, không còn dãy mã số |
| Tạo mã QR | Mã từ 310px trên máy tính, có tiếng tạo mã và tích tắc; tắt tiếng thì im |
| Nạp xong, mua xong | Có âm thanh và biên nhận |
| Mua hàng cần email, gõ sai | Không gửi đơn; gõ đúng thì email đi kèm đơn |

## H. Kế hoạch dò toàn dự án theo người dùng (22/12, lượt giao diện mảnh nhẹ)
Mỗi luồng chạy ở 1536, 820, 390, 340, cả nền sáng, nền tối và tiếng Anh. Cột "Tự động" là lệnh trong `ai/kit/`.

### H1. Luồng hoạt động
| Mã | Người dùng làm | Phải thấy | Tự động |
|---|---|---|---|
| L1 | Khách vào web lần đầu, lướt hàng, đổi kiểu thẻ và danh sách | Giá, số còn, nút Mua thẳng cột ở mọi hàng, tên dài xuống dòng | state_check danh sach, the |
| L2 | Bấm Mua khi chưa đăng nhập | Nút ghi rõ "Đăng nhập để mua", đăng nhập xong mua tiếp được | state_check popup mua, dang nhap |
| L3 | Mua, xem biên nhận, mở lại đơn | Trừ ví đúng, đơn vào Lịch sử không cần F5 | ux_flow |
| L4 | Tạo mã QR, chờ tiền vào | Đồng hồ chạy, tiền vào thì hiện biên nhận ngay | ux_flow |
| L5 | Gửi yêu cầu hỗ trợ | Chỉ thấy đơn còn hỗ trợ được, không thấy một dãy "không hỗ trợ" | state_check gui yeu cau |
| L6 | Chủ shop sửa giá, thêm nguồn, đổi thứ tự | Lưu thật, khách thấy giá mới không cần F5 | catalog_flow |
| L7 | Chủ shop đổi cấu hình, bật tắt | Tự lưu, đổi ngay, lỗi thì trả lại | ux_flow, core_check |
| L8 | Chủ shop để màn mở cả ngày | Không có gì đổi thì không gọi máy chủ | đo bằng đếm yêu cầu trong 20 giây |

### H2. Logic UX
| Mã | Quy tắc | Tự động |
|---|---|---|
| X1 | Một việc một nơi, một thông tin ghi một lần trên màn | người soát |
| X2 | Hàng không làm được gì thì không liệt kê, không lặp cùng một câu ở mọi hàng | người soát |
| X3 | Nút nổi không đè lên nút của hàng | core_check "nut noi de len noi dung" |
| X4 | Thao tác giống hệt nhau liền kề gộp một dòng kèm số lần | người soát |
| X5 | Mở trang không gọi trùng cùng một địa chỉ | `API.req` gộp yêu cầu đang chạy |

### H3. Logic UI: màu và icon theo hành động
| Loại | Màu chữ và icon | Nền |
|---|---|---|
| Hành động chính | chữ trắng | cam `--brand` |
| Hành động phụ, Hủy, lọc, tìm | xám `--text-2`, icon `--muted` | trắng, viền mảnh `--line` |
| Xóa, từ chối | đỏ | trắng |
| Doanh thu | xanh dương `--t-blue` | `--t-blue-bg` |
| Lãi, tiền vào, tăng tốt | xanh lá `--t-green` | `--t-green-bg` |
| Đơn, khách | tím `--t-violet` | `--t-violet-bg` |
| Ví, cảnh báo | hổ phách `--t-amber` | `--t-amber-bg` |
| Lỗi, giảm xấu, giá nhập tăng | đỏ `--t-red` | `--t-red-bg` |
| Đã hết hạn, đã tắt | xám | không nền |

### H4. Logic CSS (mỗi lớp lỗi một phép đo)
| Lớp lỗi | Phép đo | Lệnh |
|---|---|---|
| Lệch cột giữa các hàng | mép trái, mép phải hoặc tâm của từng cột lệch dưới 1,5px | core_check "lech cot" |
| Icon lệch giữa nút | tâm icon và tâm nút lệch dưới 1,6px | core_check "icon lech giua nut" |
| Đè, chèn, che | khung chữ giao nhau dưới 3x6px | core_check "de chu" |
| Chữ bị cắt | số không bao giờ bị cắt, tên dài có "..." | core_check, sweep |
| Đầu bảng trong suốt khi cuộn | nền có alpha bằng 1 | core_check |
| Quá đậm, quá mảnh | độ đậm từ 400 đến 550, trong bảng 400 | core_check |
| Chữ mờ khó đọc | tương phản từ 4,5 trở lên, cả nền tối | state_check |
| Lệch cỡ, lệch viền ô chọn | cùng chiều cao, cùng màu viền trong một hàng | core_check |
| Hai thành phần trùng tên lớp | một lớp không vừa grid vừa flex | lint `class-collision` |
| Popup tràn màn, cuộn ngang, nút đóng bị che | đo khung popup | state_check, popup_stable |

### H5. Tốc độ
Đổi trang dưới 200ms, mở ô chọn dưới 100ms, mở trang không gọi trùng, để yên 20 giây khi không có gì đổi thì 0 yêu cầu dữ liệu.

## Kịch bản nghiệm thu trước khi bán thật (22/12, dùng dữ liệu thử)

| Góc nhìn | Đăng nhập | Việc làm | Kết quả đúng |
|---|---|---|---|
| Khách mới | thu_moi | Mua ChatGPT Plus khi ví trống | Nút Nạp thêm đúng số thiếu, nạp xong quay lại mua được |
| Khách | thu_tatca | Mua ChatGPT Plus | Giao ngay, ví trừ đúng giá |
| Khách | thu_tatca | Mua 4 Netflix | Giao 2, hoàn đúng tiền 2 |
| Khách | thu_tatca | Mua Spotify | Không giao được, tiền về ví ngay |
| Khách | thu_tatca | Mua YouTube, nhập email | Đang xử lý, khoảng 2 phút sau tự hoàn tất |
| Khách | thu_tatca | Mua Canva 1 năm | Đang xử lý, khoảng 30 giây sau tự giao |
| Khách | thu_tatca | Bấm Báo khi có hàng ở Gemini | Ghi nhận, nút đổi thành đã đăng ký báo |
| Khách | thu_tatca | Mở Lịch sử | Đủ: còn hạn, hết hạn, đang xử lý, giao một phần, hoàn tiền, đổi mới |
| Khách | thu_tatca | Mở Hỗ trợ | Đủ: đã tiếp nhận, đã phản hồi, đã đổi, đã hoàn, hoàn một phần, từ chối, đã hủy |
| Khách bị khóa | thu_bikhoa | Đăng nhập | Bị chặn, có đường gửi yêu cầu |
| Đại lý | thu_daily | Tạo khóa, gọi /balance, /orders | Trả đúng, đơn ghi kênh API |
| Quản trị | admin | Trả lời yêu cầu chờ, hoàn tiền, đổi mới, từ chối | Khách thấy ngay, ví và báo cáo khớp |
| Quản trị | admin | Giao dịch, ghép khoản chưa khớp | Tiền vào đúng ví khách |
| Quản trị | admin | Kinh doanh, Dòng tiền | "Sổ sách khớp" |
| Quản trị | admin | Cấu hình, Dữ liệu thử, Xóa | Mọi thứ thử biến mất, dữ liệu thật giữ nguyên |
| Khách thật | tài khoản thật | Mở cửa hàng | Không thấy hàng thử |
