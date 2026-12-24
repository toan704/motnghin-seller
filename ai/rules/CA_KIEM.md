# Ca kiểm từ góc người dùng

## Kế hoạch mỗi lượt
1. Đọc lời nhắn của chủ dự án, tách từng câu thành một ca có ảnh chứng minh.
2. Nạp dữ liệu lớn: `trial_big.create()` (19 nguồn, 160 khách, hơn 3.400 đơn). Màn đẹp với ba dòng chưa chắc đẹp với ba nghìn dòng.
3. Chạy `gate.py --full` ở 1700, 1366, 1024, 820, 393.
4. Mở ảnh từng màn (`eye_check.py --shots thư_mục`), đóng vai chủ shop lần đầu mở máy.
5. Đổi lớn: gọi `khach-kho-tinh` xem ảnh, sửa điều đúng, chạy lại từ bước 3.

## Bốn lớp phải qua
| Lớp | Hỏi điều gì | Máy đo |
|---|---|---|
| CSS | đè, cắt, dính, trong suốt, lạc phông, đậm quá, lệch cỡ | `eye_check`, `align_check`, `user_view`, `sweep` |
| Giao diện | bố cục đầy màn, bảng cuộn trong khung, một thứ một chỗ | `scroll_check`, `user_view` |
| Trải nghiệm | bấm là phản hồi, quay lại đúng chỗ, không phải F5 | `speed_check`, `popup_stable`, `ux_flow` |
| Nghiệp vụ | số khớp giữa các trang, tiền không lệch, quyền đúng | pytest, `core_check`, `catalog_flow` |

## Luồng chính cần đi hết
- Khách: xem hàng, đăng ký, nạp tiền, mua, sao chép tài khoản, gửi yêu cầu hỗ trợ, nhận phản hồi, đổi mật khẩu.
- Chủ shop: xem việc cần xử lý, xử lý đơn lỗi, trả lời hỗ trợ, cộng ví, tìm nguồn, thêm sản phẩm, đặt giá, nạp ví nguồn, đọc báo cáo.

## Danh sách ca

Máy = `user_view.py` hoặc script ghi trong ngoặc tự đo. Mắt = người hoặc agent `khach-kho-tinh` nhìn ảnh trong thư mục ảnh của `user_view.py`.

| Việc người dùng làm | Phải thấy | Ai kiểm |
|---|---|---|
| Chủ shop bấm một yêu cầu hỗ trợ | dòng đó đổi nền, khung chat đúng yêu cầu | Máy SEL |
| Tạo yêu cầu cho khách | mở thành trang rộng, chữ không chạm mép dòng, chọn đơn thấy dòng được chọn | Máy CLIP, BACK |
| Khách gửi yêu cầu | chọn đơn, "Đổi đơn" cùng hàng, gửi xong có lời báo | Máy CLIP, Mắt |
| Mở một đơn hàng | popup gọn, tiến trình cùng cỡ chữ, giờ cùng kiểu | Máy BACK, FONT |
| Đơn thất bại | một câu lý do, đã hoàn bao nhiêu, không có "giao một phần" | Máy (pytest test_trial) |
| Mở khách, cộng trừ ví, thêm khách | popup từ 520px, nút góc phải dưới | Máy SMALL |
| Bấm lần lượt các mục ở thanh bên | ô cam trượt ngay, trang hiện không khựng | Mắt, đo khung hình đầu |
| Mở menu điện thoại | mục đang chọn chỉ đổi màu chữ và icon | Máy MENU |
| Mở quản trị trên màn 1920 | bảng và ô chỉ số chạm mép phải | Máy GAP |
| Kinh doanh, Khách hàng, cuộn xuống | chỉ dòng trong bảng chạy, tiêu đề đứng yên | Máy ROLL |
| Khách gửi yêu cầu kèm ảnh | đơn, lời nhắn và ảnh, rồi phản hồi tự động và sticker phía hỗ trợ | Máy CHAT, pytest |
| Kinh doanh, Nguồn hàng, bấm một nguồn | đã nạp, đã mua, còn lại cộng trừ khớp; có từng lần nạp, mua | Máy (pytest test_supwallet) |
| Nạp thêm tiền ở nguồn rồi đồng bộ | tự có dòng Nạp tiền | Máy (pytest test_supwallet) |
| Thêm nguồn mới | có logo riêng ngay, giống nhau ở mọi màn | Mắt |
| Khách mới vào Hỗ trợ lần đầu | hướng dẫn không đè chỗ đang chỉ, bỏ qua bước chưa có gì | Máy TOUR |
| Mở Câu hỏi thường gặp | ảnh giống web đang dùng, không quét được mã QR trong ảnh | Mắt |
| Kinh doanh, bấm sản phẩm, bấm nguồn, bấm quay lại | về đúng trang trước | Máy BACK |
| Kinh doanh, bấm ô Lợi nhuận | biểu đồ đổi sang lãi, màu xanh lá | Mắt |
| So doanh thu một sản phẩm ở bảng và ở trang chi tiết | hai số bằng nhau | Máy (pytest test_biz_lines) |
| Nhìn các ô chỉ số ở năm trang | nền trắng, mỗi loại số một màu, không lặp số | Máy TONE, Mắt |
| Điện thoại: xem mọi danh sách | đường kẻ thẳng lề với ô tìm, không kẻ sát mép | Máy EDGE |
| Điện thoại: đang ở cuối trang Nạp tiền, lọc trạng thái | màn hình đứng yên | Máy JUMP |
| Điện thoại: đọc một đơn, một giao dịch | tên và tiền ở dòng đầu, không cắt số tiền | Mắt |
| Khách bấm nút hỗ trợ khi chưa đăng nhập | đăng nhập xong vào thẳng Hỗ trợ, có hướng dẫn | Mắt |
| Trang API: bấm Số dư rồi cuộn lên | cuộn được | Máy (align_check SCROLL) |
| Mua hàng | popup ngang, nhãn bảo hành nằm trong, không có dòng "không kèm" | Mắt |
| Nền tối ở các màn trên | đọc được, không mảng trắng | Mắt |
| Tablet dọc 820px | không tràn, không cột trống | Mắt |
| Đổi số lượng, bật tắt, mở popup | phản hồi dưới 300ms, không nhảy khung | Máy (popup_stable, state_check) |
| Bấm một nguồn, một khách, một đơn | popup giữa màn hình, chỉ bảng bên trong cuộn | Máy SMALL, ROLL |
| Bấm Còn trong ví | thấy từng nguồn còn bao nhiêu, đủ mấy ngày, nguồn nào cần nạp | Máy SMALL, pytest |
| Màn Nguồn hàng | thẻ gợi ý cách bảng 14px, bảng cuộn trong khung, ba thẻ chạm đáy và chỉ hiện dòng trọn | Máy DINH, TRANG |
| Mở lại một cuộc hỗ trợ đã xem | sticker đứng yên | Máy LOOP |
| Mở màn Đơn hàng rồi để yên | không tự tải thêm khi chưa cuộn | Mắt, xem mạng |
| Khách nhắn, mua, được cộng ví | bên kia tự thấy dưới 1 giây, không F5 | Máy (speed_check) |
| Giá nhập đổi nhiều lần trong ngày | mỗi mặt hàng một tin trong 6 giờ, không nổi che nút | Mắt |
| Vào một danh mục ở cửa hàng | logo và tên, không đếm lại sản phẩm | Mắt |
| Trang Tài khoản | một cột, không khung bo | Mắt |
| Đơn hàng và Tổng quan cùng kỳ | doanh thu, lãi, khách mua bằng nhau | Mắt, pytest |
| Máy chủ thật khởi động | không có dữ liệu thử | Máy (main.py chỉ nạp khi DEV_RELOAD=1) |
| Đại lý bấm Tạo khóa | khóa hiện ngay, không form, sao chép được | Máy (owner_check) |
| Xem sản phẩm hết hàng | ảnh tối đi, nhãn Hết hàng đọc rõ | Máy (owner_check) |
| Mở một yêu cầu hỗ trợ có email dài | thấy đủ email ở thẻ đơn | Máy (owner_check) |
| Mở Nguồn hàng rồi bấm một nguồn | bảng 7 cột một dòng; popup có vòng tròn ví, 4 ô số, biểu đồ | Máy (owner_check) |
| Kê khoản chi, thêm người rồi bấm Tất toán | hộp xác nhận ghi số tiền từng người; đợt mới từ 0, đợt cũ còn nguyên | Máy (test_share, owner_check) |
| Hoàn tiền một đơn thuộc đợt đã tất toán | đợt cũ giữ nguyên số, đợt đang chạy bị trừ đúng phần lệch | Máy (test_share) |
