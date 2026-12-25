# Marketing: danh sách ca kiểm

Luồng: thêm Gmail, nhập email, chọn số lượng và mẫu, bắt đầu gửi, xem kết quả. Máy: có test tự động (`backend/tests/test_marketing.py`). Mắt: đã xem ảnh chụp ở 1500, 1280, 1024, 768, 390, 340 và nền tối.

| # | Người dùng làm gì | Phải thấy gì | Kiểm |
|---|---|---|---|
| 1 | Mở lần đầu, chưa có gì | Nút gửi mờ, câu nhắc dẫn đúng chỗ cần làm: Thêm Gmail, Nhập email | Mắt |
| 2 | Thêm nhiều Gmail một lần | Đăng nhập thử ngay; dòng sai ở lại ô nhập kèm lý do | Máy, Mắt |
| 3 | Dán mật khẩu có dấu cách | Nhận đúng 16 chữ; mật khẩu Gmail thường thì báo rõ | Máy |
| 4 | Dán danh sách, CSV, Excel | Báo đã thêm, trùng, sai; danh sách cập nhật ngay | Máy, Mắt |
| 5 | Sửa, xóa, chọn hết theo bộ lọc rồi xóa | Email đang chờ gửi và người đã hủy nhận được giữ lại | Máy, Mắt |
| 6 | Gõ số lượng | Ước tính giờ đổi ngay khi gõ, vượt kho hay vượt hạn mức thì nói rõ | Máy, Mắt |
| 7 | Bắt đầu gửi | Hỏi lại một lần; số đã gửi, còn lại, lỗi tự chạy, không cần tải lại trang | Máy, Mắt |
| 8 | Tạm dừng, gửi tiếp, dừng hẳn | Email chưa gửi về kho ngay | Máy, Mắt |
| 9 | Gửi lượt nữa | Không ai nhận hai lần | Máy |
| 10 | Một Gmail hỏng hoặc hết hạn mức | Gmail khác làm tiếp; hết cả thì chờ rồi tự chạy hôm sau | Máy |
| 11 | Xem chi tiết lượt gửi | Từng email: đã gửi, lỗi gì, Gmail nào gửi | Máy, Mắt |
| 12 | Soạn mẫu bằng chữ thường, gửi thử | Xem trước đổi theo khi gõ; bỏ đi khi chưa lưu thì hỏi | Máy, Mắt |
| 13 | Người nhận bấm hủy nhận | Phải xác nhận mới hủy; nhập lại cũng không gửi nữa | Máy |
| 14 | Cập nhật từ bản cũ | Giữ kho email, mẫu đã sửa; mẫu chưa sửa đổi sang bản mới | Đã thử |
| 15 | Gõ thẳng lên thư, thêm ảnh, đổi avatar, icon, kênh liên hệ | Thấy ngay trên thư, lưu xong gửi đúng bản đó | Máy, Mắt |
| 16 | Chọn sản phẩm vào bảng giá | Tự có ảnh hoặc logo, giá theo web lúc gửi; bấm vào thư mở đúng sản phẩm | Máy, Mắt |
| 17 | Gửi lại cho người đã nhận 1 lần | Bỏ người mới nhận trong 7 ngày và người đã nhận mẫu này, nói rõ số bị bỏ | Máy, Mắt |
| 18 | Hẹn giờ, đặt khung giờ | Chưa tới giờ thì không gửi, hiện giờ tự gửi | Máy, Mắt |
| 19 | Danh sách nhiều hộp thư hỏng | Tự tạm dừng, nói lý do | Máy |
| 20 | Dán, chọn file, tải kho Gmail | Tải ra rồi nhập lại khớp từng ô | Máy, Mắt |
| 21 | Sửa một ô Gmail sai | Viền đỏ, giữ chữ vừa gõ, báo lý do | Mắt |

Chưa kiểm: gửi qua Gmail thật, đọc hộp thư Gmail thật và Đăng nhập Google thật (cần tài khoản của chủ shop).

## Luồng mới 25/12: dán rồi gửi
1. Ba admin cùng dán ba danh sách khác nhau và bấm Gửi: mỗi người một đợt, Gmail tự chia, email trùng giữa hai danh sách chỉ nhận một thư.
2. Dán danh sách có dòng trùng, dòng sai, người vừa nhận thư: số bỏ qua phải đúng trước khi gửi.
3. Đổi Cài đặt chung khi có đợt đang chạy: đợt đó theo ngay giờ và tốc độ mới.
4. Bấm Gửi lúc 20h với giờ hành chính: đợt được tạo, 8h sáng hôm sau tự gửi.
