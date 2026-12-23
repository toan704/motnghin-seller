# Kế hoạch sửa toàn diện motnghin

Nguồn: 3 báo cáo rà soát chỉ đọc (giao diện, luồng thao tác, logic và bảo mật). Báo cáo đầy đủ nằm ở phiên làm việc, thư mục /tmp/audit (không lưu lại trên máy bạn).

## Giai đoạn 0: an toàn tiền và hàng (làm trước, không đổi giao diện)

| # | Việc | Nơi sửa |
|---|------|---------|
| 0.1 | Mặc định `DEMO_MODE=0`; từ chối khởi động nếu `ADMIN_PASS` còn là admin123 khi không ở chế độ demo | config.py, server.py |
| 0.2 | Ghi tài khoản nhận từ nhà cung cấp vào `order_parts` ngay khi nhận; khi khởi động đánh dấu phần đơn còn pending là unknown | services.py |
| 0.3 | Khóa theo đơn và chỉ chốt đơn khi còn `processing`, tránh hoàn tiền hai lần | services.py, server.py |
| 0.4 | Nhà cung cấp trả pending giữ trạng thái unknown, tra lại bằng get_order trước khi hoàn tiền | suppliers/nasnabi.py, services.py |
| 0.5 | Nhận thiếu tài khoản thì chỉ tính phần đã giao và hoàn phần chênh | services.py |
| 0.6 | Chỉ tin header IP khi có proxy tin cậy; giới hạn đăng nhập theo cả tên tài khoản | server.py, auth.py |
| 0.7 | Chỉ đánh dấu giao dịch matched khi cộng ví thành công | services.py |
| 0.8 | Giá vốn 0 hoặc thiếu thì không bán (ẩn sản phẩm) | pricing.py, services.py |
| 0.9 | Cổng email: chỉ nhận người gửi trong danh sách ngân hàng, thư ghi có, dkim pass | payments/ |
| 0.10 | Escape các trường còn thiếu ở trang admin; escape tin Telegram | app.js, services.py |

## Giai đoạn 1: giao diện (CSS, ít rủi ro)

1. Thanh dưới trên điện thoại: chia đều, không mất mục Bảo hành và Cấu hình.
2. Chiều cao ô điều khiển đồng bộ 32px trên máy tính, 40px trên điện thoại.
3. Bảng trên điện thoại: ẩn cột phụ, giữ tên, giá, trạng thái.
4. Thẻ "Cần xử lý" ở Tổng quan không bị cắt.
5. Gộp chip nhà cung cấp vào thanh trên cùng của quản trị, bỏ khoảng trống khi thanh rỗng.
6. Tiêu đề mọi popup cùng cỡ chữ; nút chính cao bằng ô điều khiển.
7. Ảnh QR lỗi thì vẽ QR nội bộ.
8. Sửa các khoảng cách dính: popup nạp tiền trên điện thoại, popup đăng nhập, popup quy tắc giá.
9. Bỏ viền focus đỏ cố định ở nút đóng popup sản phẩm.

## Giai đoạn 2: giảm thao tác

1. Giao dịch chưa khớp: một nút "Cộng cho khách gợi ý" và "Bỏ qua" (cần bạn quyết, xem dưới).
2. Duyệt hàng mới: nút "Duyệt tất cả" và công tắc tự duyệt.
3. Sửa giá ngay trong bảng Sản phẩm (bấm ô giá, gõ, Enter).
4. Ô lãi chung cố định đầu tab Sản phẩm, lưu khi rời ô; bỏ popup quy tắc giá.
5. Cấu hình tự lưu từng ô, bỏ thanh Lưu và Hủy.
6. Thêm nguồn Nabi chỉ cần dán API key, lưu xong tự đồng bộ.
7. Cấu hình còn 3 tab: Nguồn hàng, Nhận tiền (ngân hàng và thưởng nạp), Cửa hàng (thông tin, thông báo, bảo trì).
8. Khách: bỏ hộp xác nhận khi mua 1 sản phẩm; chọn mức tiền nạp là tạo QR luôn; lịch sử bung tài khoản tại dòng.
9. Bảo hành: gộp bước Nhận vào Hoàn tất; nút cấp tài khoản mới từ kho.
10. Cộng ví thủ công: nút nhanh 50k, 100k, 200k; ghi chú tùy chọn.

## Giai đoạn 3: dọn mã thừa

- app.js: bỏ phần mockup cũ đã bị ghi đè (modalPay, startPay, makeOrder, reconcile, changeKey và các pane cũ).
- Bỏ dữ liệu Đại lý còn sót: GROUPS, agent_pct, settings.agent, README mục API đại lý.
- Bỏ panePrice, cfg_onCost, on_cost_up, kiểu làm tròn Đuôi 9, min_profit không còn giao diện.
- Bỏ các nút trùng ở thanh trên: hdrSup, hdrSupBal, syncChip, btnSync, btnProfile.
- Cân nhắc bỏ bảng lệnh Ctrl+K, tab Top lãi và biểu đồ hai đường.

## Cần bạn quyết

1. Giao dịch chưa khớp: bạn đã yêu cầu bỏ nút Ghép và ✕. Hiện không có cách xử lý trên giao diện. Giữ nguyên hay thêm nút gợi ý một bước?
2. Cấu hình tự lưu từng ô hay giữ thanh Lưu?
3. Giữ hay bỏ huy hiệu, icon và màu nhấn sản phẩm (bạn từng yêu cầu)?
