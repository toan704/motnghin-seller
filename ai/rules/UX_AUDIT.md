# Kế hoạch test và duyệt UX (khung chuẩn Google, Microsoft, Apple, Meta, Telegram, WhatsApp)

Mỗi mục có cách kiểm tra. Cột "Trạng thái" cập nhật sau mỗi đợt.

| Nhóm | Chuẩn | Cách kiểm tra | Trạng thái |
|---|---|---|---|
| Phản hồi tức thì | Thao tác có phản hồi dưới 100ms (Apple, Google) | `realtime.py`, popup_stable | đạt |
| Giao diện không nhảy | Không dịch chuyển bố cục khi tải (CLS gần 0) | `/tmp/jump.py`, sweep chiều cao | đạt (đơn hàng quản trị) |
| Vùng chạm | 44px Apple, 48dp Google; dự án chọn 36px | sweep tap | đạt |
| Tương phản | WCAG AA 4.5:1 cho chữ nhỏ | cần thêm kiểm tra màu tính toán cho nút #E2725B | còn nợ |
| Trạng thái rỗng, lỗi, tải | Có đủ ba trạng thái | crawl.py | đạt |
| Thanh tìm kiếm dính | Luôn thấy khi cuộn (Google, Apple) | guest_landing | đạt |
| Thông báo tức thời | Kênh realtime như Telegram, WhatsApp | realtime.py | đạt |
| Tin nhắn hỗ trợ | Một yêu cầu cho mỗi đơn, trạng thái rõ | sup_flow, war_flow | đạt |
| Mật khẩu mặc định | Bắt đổi trước khi bán thật | README, cần cảnh báo trong app | còn nợ |
| Trang thương mại | DEMO_MODE=0, dọn dữ liệu mẫu bằng nút một chạm | test_commercial_reset | đạt |
