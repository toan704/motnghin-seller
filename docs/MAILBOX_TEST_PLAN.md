# Hộp thư, menu điện thoại, tự lên bản mới: kế hoạch test (26/12/2026)

Khổ màn: PC 1440 và 1180, tablet 820, iPhone 390, máy nhỏ 320. Dữ liệu: tên dài, thư dài, 46 cuộc thư, Gmail lỗi, Gmail vào Spam.
Cột Máy: M là máy kiểm `mailbox_check.py`, T là `test_mailbox.py`, A là `align_check.py`, mắt là xem ảnh.

## Luồng sử dụng
1. Mở Hộp thư: thấy ngay ai viết, viết gì, lúc nào. PC mở sẵn người mới nhất ở khung phải nhưng chưa tính là đã đọc.
2. Bấm một người: thấy mọi thư qua lại với người đó, ở mọi Gmail, theo thời gian. Thư có trình bày hiện đủ cả thư trong hộp. Bấm Phản hồi mở khung soạn thư có định dạng.
3. Tìm hoặc lọc: gõ tên không dấu cũng ra; đổi mục bằng một ô chọn; lọc theo đợt gửi, lô, Gmail trong một nút, đang lọc thì có nhãn để bỏ.
4. Nhiều thư: bấm Chọn nhiều, chọn, đánh dấu hoặc xóa, bấm Xong. Chuột phải hoặc giữ tay trên một dòng cũng ra ba việc đó.
5. Thư mới tới, thư gửi bằng điện thoại: tự hiện, không F5, không mất chữ đang gõ.

## Danh sách ca kiểm
| Mã | Người dùng làm | Phải thấy | Máy |
|---|---|---|---|
| L1 | Gửi bốn thư cho cùng một người | Một dòng, thư mới nhất; mở ra thấy đủ bốn thư kèm tiêu đề | T |
| L2 | Web gửi thư báo đơn, báo lịch vào một Gmail trong kho | Không hiện trong Hộp thư | T |
| L3 | Mình vừa viết cho khách ở cuộc thư khác | Khách không còn trong Cần phản hồi | T |
| L4 | Xóa một người | Mất hết thư với người đó, PC mở người kế tiếp | T, mắt |
| L5 | Đọc một người có thư chưa đọc ở hai cuộc thư | Cả hai thành đã đọc | T |
| L6 | Gửi thử, soạn trong Gmail, trả lời bằng điện thoại | Đều hiện ở Đã gửi | T |
| U1 | Rê chuột lên một dòng | Chỉ nền đổi nhạt; ảnh, giờ, chữ giữ nguyên, không nút nào chèn lên | M |
| U2 | Bấm Chọn nhiều | Ô chọn có cột riêng, ảnh không bị che | M |
| U3 | Bấm một người | Khung phải đổi dưới 150 ms, không hiện khung chờ khi đã tải sẵn | M |
| U4 | Đang gõ phản hồi, có thư mới, quay lại cửa sổ | Chữ còn nguyên, con trỏ còn đó | M |
| U5 | Tải lại trang giữa lúc soạn | Bản nháp mở lại | M |
| U6 | Đổi mục, tìm, bỏ lọc | Không nháy khung chờ | M |
| C1 | Mọi khổ màn | Trang không cuộn, chỉ danh sách và nội dung cuộn | M |
| C2 | Tên và thư dài | Rút gọn có ba chấm, giờ và số chưa đọc không bị đẩy | M |
| C3 | Mở thư mẫu dài, có bảng, ảnh | Hiện đủ trong hộp, không cuộn lồng, không tràn khung | M |
| C6 | Vào Hộp thư trên điện thoại | Vẫn thấy hàng tab Marketing để sang tab khác | M |
| S1 | Bấm Phản hồi | Khung soạn có thanh định dạng, Đến, Từ, Hủy, Gửi; không tràn màn | M |
| S2 | Đang gõ cho A, sang B rồi quay lại | Chữ ở đúng A, không lọt sang B | M |
| S3 | Đang chọn nhiều, bấm Xóa ở đầu khung đọc | Chỉ hỏi xóa người đang mở | mắt |
| C4 | So chữ, độ đậm | Chữ 12 đến 14px, độ đậm không quá 550, một phông | M |
| C5 | Hàng nút trên khung đọc | Cao bằng nhau, thẳng tâm, chạm từ 32px | M, A |
| P1 | Menu iPhone ở cửa hàng, bấm Quản trị | Menu ở nguyên, đổi sang danh sách quản trị | M |
| P2 | Bấm logo khi menu đang mở | Về danh sách thường, menu vẫn mở | M |
| P3 | Đang trong quản trị, mở menu | Ra thẳng danh sách quản trị | M |
| P4 | Menu dài hơn màn | Cuộn bên trong menu, không cuộn trang | M |
| V1 | Web lên bản mới khi điện thoại đang mở trang | Rảnh tay thì tự tải lại; đang gõ, đang họp thì chờ | tay |
| R1 | Có cuộc họp, chưa bấm vào | Khung chat đủ chỗ, chỉ icon họp báo LIVE | `room_check.py` |

## Màu và icon theo hành động
Gửi, phản hồi: cam thương hiệu. Xóa, hủy: đỏ. Xong, vào hộp chính: xanh lá. Chờ, tạm nghỉ: vàng. Xem, đồng bộ: xanh dương. Việc phụ: xám. Chưa đọc: số trên nền cam và giờ màu cam, không tô đậm cả dòng.
