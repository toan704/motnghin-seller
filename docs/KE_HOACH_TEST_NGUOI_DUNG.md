# Kế hoạch test theo góc nhìn người dùng (23/12)

Khổ máy: 1920, 1366, 820, 393. Ngôn ngữ: Việt, Anh, Thái. Sáng và tối. Cửa hàng ít hàng (4 món) và nhiều hàng (75 món).
Cách chạy: `BASE=http://127.0.0.1:8090`, rồi các tệp trong `ai/kit/`.

| Nhóm | Người dùng làm gì | Phải thấy | Máy kiểm |
|---|---|---|---|
| Khách lạ | Mở trang, bấm một danh mục, tìm có hàng, tìm không ra | Tiêu đề, ô tìm, lưới thẳng một mép; ít hàng không trôi vào giữa | owner_check |
| Khách lạ rồi đăng nhập | So hai màn | Cùng danh sách hàng, cùng giá, cùng số lượng | test_admin_storefront_same_as_guest, user_view |
| Khách mua | Chọn món, chỉnh số, mua | Popup kết quả ngay, ví trừ đúng, Lịch sử có đơn | core_check, test_hold |
| Khách mua nhiều | Mua 10 khi ví nguồn đủ 1 | Đang chuẩn bị hàng, giờ hẹn; quá giờ hoàn đủ | test_hold |
| Khách đổi trang | Cửa hàng, Lịch sử, Nạp tiền, Hỗ trợ, API, Tài khoản | Chuông, ngôn ngữ, tài khoản luôn có; mép phải không nhảy | owner_check |
| Khách cần giúp | Gửi yêu cầu, kèm ảnh, xem phản hồi | Trạng thái cùng một tên ở mọi nơi; phản hồi hiện không cần F5 | user_view, realtime |
| Khách Thái, Anh | Đổi ngôn ngữ, đi hết các trang | Không sót tiếng Việt, không tràn, không đè | lang_check |
| Quản trị buổi sáng | Tổng quan, Kinh doanh | Số từng giờ khớp nhau, số giống nhau cùng nghĩa | test_biz_hours_match_overview |
| Quản trị xử lý đơn | Mở một đơn, có đơn mới đến, đóng popup | Danh sách tự có đơn mới | bridge.js, realtime |
| Quản trị chia lợi nhuận | Thêm người, chi phí, tất toán, mở lại | Hộp xác nhận ghi đúng việc của từng nút, kỳ cũ còn nguyên | test_share, owner_check |
| Quản trị gặp khách trục lợi | Tạm dừng bảo hành, mở lại | Khách vẫn mua được, không gửi được yêu cầu | test_war_off_toggle |
| Quản trị cấu hình | Đi từng tab, từng mục con | Không khung nào lọt sang tab khác, bật tắt phản hồi dưới 150ms | owner_check, speed_check |
| Cuộn và phóng | Cuộn mọi bảng, mở mọi popup | Tiêu đề bảng không trong suốt, popup không nhảy cỡ, chữ không cụt | scroll_check, popup_stable, eye_check |
