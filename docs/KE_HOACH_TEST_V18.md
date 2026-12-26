# Kế hoạch và ca kiểm cho Marketing, Làm việc nhóm, Tài khoản, Sản phẩm (26/12)

Khổ màn: 1440, 820, 390, 320. Thứ tự: luồng, UX, UI, CSS, tốc độ. "Máy" là có kiểm tự động, "Mắt" là đã xem ảnh chụp.
Chạy lại: `python3 -m pytest -q backend`, rồi `BASE=http://127.0.0.1:8090 python3 ai/kit/<tên>_check.py`.

## 1. Luồng
| Mã | Người dùng làm gì | Phải thấy | Kiểm |
|---|---|---|---|
| L01 | Dán 5 email, bấm Gửi | Gửi ngay, đợt mới đứng đầu bảng, số chạy không cần F5 | test_marketing |
| L02 | Dán lại đúng 5 email đó | Hỏi trước khi gửi lại, chọn được chỉ người mới hoặc cả hai | test_marketing |
| L03 | Xóa email khỏi kho rồi nhập lại | Vẫn nhớ là đã nhận | test_marketing |
| L04 | Một Gmail sai mật khẩu ứng dụng | Cả dòng chữ đỏ, Gmail khác gửi tiếp | test_marketing, Mắt |
| L05 | Bấm kiểm tra một Gmail đã hết lỗi | Hết đỏ ở bảng, hết cảnh báo ở Hộp thư cùng lúc | test_mailbox |
| L06 | Khách phản hồi | Thư tự hiện, tăng số ở Cần phản hồi | test_mailbox |
| L07 | Phản hồi thư khách | Thư hiện ở Đã gửi, số Cần phản hồi giảm | test_mailbox |
| L08 | Nhắn trong nhóm | Người khác thấy số chưa đọc, mở ra thì hết | test_teamchat |
| L09 | Ghi góp, chi trong khung chat | Vào đúng sổ, tổng đổi ngay, có ảnh minh chứng | test_teamchat |
| L10 | Giao việc nhiều dòng | Giữ xuống dòng; có email thì nhận thư báo | test_teamchat |
| L11 | Tạo tài khoản quản trị | Đăng nhập được bằng mật khẩu vừa đặt, có trong danh sách | test_teamchat, Mắt |
| L12 | Xóa giao dịch ngân hàng chưa khớp | Có hộp xác nhận, số tiền vào giảm đúng, không quay lại khi đồng bộ | pytest |
| L13 | Xóa giao dịch đã cộng tiền khách | Không cho xóa | pytest |
| L14 | Bật một sản phẩm chưa có hàng | Khách thấy ngay với chữ Sắp có | pytest |
| L15 | Chỉ giữ một nguồn | Hộp xác nhận ghi số món sẽ bỏ, có bản lưu | Máy trên bản sao |

## 2. UX
| Mã | Người dùng làm gì | Phải thấy | Kiểm |
|---|---|---|---|
| X01 | Vuốt dải tab, dải lọc ở 320 đến 768 | Tới được mục cuối | strip_check |
| X02 | Kéo dải tab bằng chuột | Cuộn theo tay, không bấm nhầm tab | strip_check |
| X03 | Đang ở trang nhóm, có tin nhóm mới | Không bật khung che nội dung | Mắt |
| X04 | Ctrl V ảnh vào khung chat, vào thư | Ảnh vào đúng chỗ | Máy |
| X05 | Nhấn giữ một tin trên điện thoại | Mở menu sao chép, trích dẫn, giao việc | Mắt |
| X06 | Đóng thư đang soạn dở | Hỏi trước khi bỏ | popup_stable |
| X07 | Đọc một bảng | Tiêu đề cột một hai chữ, không câu dặn dò | Mắt |

## 3. UI và CSS
| Mã | Kiểm gì | Đạt khi | Kiểm |
|---|---|---|---|
| U01 | Ô đang chọn | Viền xám giữ nguyên, chỉ đổi nền nhạt và màu chữ | Mắt, state_check |
| U02 | Ô chỉ số | Màu có sẵn, bấm không đổi nền | Mắt |
| U03 | Tiêu đề bảng khi cuộn | Nền đặc, không lộ chữ phía sau | opaque_check, scroll_check |
| U04 | Chữ trạng thái và cụm nút | Không đè nhau, không dấu ba chấm | align_check, Mắt |
| U05 | Tên người ở bảng hẹp | Không gãy giữa chữ | Mắt 820 |
| U06 | Mép trái của tab, bảng, tiêu đề | Lệch tối đa 1,5px | align_check |
| U07 | Ảnh người gửi, người nhận | Có ở Hộp thư, trong thư, đợt gửi, bảng Gmail | Mắt |
| U08 | Nút icon, ô nhập | Có nhãn, chữ từ 11px | uipro_audit --strict |
| U09 | Tiếng Anh, tiếng Thái | Không sót chữ giao diện tiếng Việt | lang_check |

## 4. Tốc độ
| Mã | Kiểm gì | Đạt khi | Kiểm |
|---|---|---|---|
| T01 | Mở popup, đổi tab | Dưới 300ms | speed_check |
| T02 | Tin nhóm, thư mới | Tự hiện, không F5 | test_mailbox, realtime |

Chưa kiểm được: Gmail thật (cần mật khẩu ứng dụng do chủ dự án tự nhập).
