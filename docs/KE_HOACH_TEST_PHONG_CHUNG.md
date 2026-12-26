# Kế hoạch và ca kiểm: Phòng chung, Báo lỗi, Nói thành chữ (26/12)

Góc nhìn: chủ web ngồi tại máy chủ, chủ web dùng điện thoại, quản trị phụ ở nhà, người ngoài. Khổ màn 1440, 820, 390, 320.
Chạy: `python3 -m pytest -q backend/tests/test_room.py`, `python3 ai/kit/room_check.py /tmp/anh`.

## Luồng
| Mã | Ai làm gì | Phải thấy | Kiểm |
|---|---|---|---|
| P01 | Chủ web bấm Chia sẻ màn hình từ xa | Hộp hỏi trên máy chủ, bấm Có mới chạy; bấm Không hoặc để một phút thì thôi | test_room, thử tay trên Windows |
| P02 | Quản trị phụ mở Phòng chung | Thấy màn hình ngay, không có nút Điều khiển | room_check |
| P03 | Chủ web bấm tên người phụ, cho điều khiển | Người đó có nút Điều khiển ngay, không F5 | room_check |
| P04 | Người phụ bấm, gõ chữ có dấu, Ctrl A, cuộn | Tới đúng chỗ trên máy chủ | room_check, thử tay |
| P05 | Chủ web thôi cho phép giữa lúc đang giữ phím | Mất quyền ngay, phím được nhả | test_room |
| P06 | Hai người bấm Nói chuyện | Nghe thấy nhau, ai nói thì viền xanh | room_check |
| P07 | Đang nói mà sang trang Đơn hàng | Vẫn nghe nói được, có nút mic cạnh chuông | room_check |
| P08 | Mở lại web | Nếu đang chia sẻ thì chia sẻ tiếp, người xem tự nối lại | thử tay |
| P09 | Máy chủ khóa màn hình | Báo Máy chủ đang khóa màn hình, mở khóa thì tự hiện lại | thử tay |
| P10 | Báo lỗi kèm ảnh, từ ô riêng hoặc từ một tin trong khung chat | Có trong danh sách và trong `data/bao-loi` | test_room, room_check |
| P11 | Nói vào ô Hỗ trợ, Zalo, nhóm | Chữ hiện theo lời nói, sửa được trước khi gửi | thử tay |

| P12 | Hai người cùng chia sẻ màn hình | Lưới hai màn, bấm phóng to một màn, tắt là mất ngay | room_check |
| P13 | Đang điều khiển mà có đơn mới | Phòng không dựng lại, vẫn điều khiển được | room_check |
| P14 | Bấm tệp chờ gửi ở Hỗ trợ, Zalo, HĐQT, Báo lỗi, thư | Mở xem trước, mũi tên chuyển tệp, Esc đóng | Mắt, thử bằng trình duyệt |
| P15 | Gửi thử từ một Gmail tới địa chỉ tự điền | Thư đi đúng từ Gmail đó | test_marketing, cần thử với Gmail thật |
| P16 | Vào họp rồi bật camera | Thấy mình ngay, người khác thấy trong một giây, đo trên 5 hình mỗi giây | room_check |
| P17 | Chưa vào họp mà mở phòng | Không xem được camera của ai | test_camera_only_inside_call |
| P18 | Rời họp, đóng web, đăng xuất khi camera đang bật | Đèn camera tắt, ô của mình biến mất | room_check, cần xem đèn trên máy thật |
| P19 | Họp trên điện thoại 390 | Ô người, bốn nút và ô nhắn tin cùng nằm trong màn | room_check |

## Lạm quyền
| Mã | Người xấu làm gì | Phải thấy | Kiểm |
|---|---|---|---|
| Q01 | Quản trị phụ tự bật chia sẻ, tự cấp quyền | Bị từ chối 403 | test_room |
| Q02 | Tự cấp quyền qua trang Cấu hình | Không ghi được | test_room |
| Q03 | Trang lạ mở đường nối bằng phiên của quản trị | Bị ngắt | test_room |
| Q04 | Mật khẩu quản trị còn dễ đoán | Không cho bật chia sẻ | test_room |
| Q05 | Tài khoản bị khóa khi đang trong phòng | Bị đưa ra ngay, mở khóa lại cũng không tự có quyền điều khiển | test_room |
| Q06 | Gửi tệp .exe hoặc tên tệp vượt thư mục vào Báo lỗi | Bị từ chối, tên được đặt lại | test_room |

## UX, UI, CSS
| Mã | Kiểm gì | Đạt khi | Kiểm |
|---|---|---|---|
| R01 | Bốn khổ màn, năm mục | Không cuộn ngang, không thanh nào tràn | room_check |
| R02 | Điện thoại đang xem màn hình | Ô nhắn tin vẫn nằm trong màn, còn chỗ đọc tin | room_check |
| R03 | Hình máy chủ | Đúng tỉ lệ, không méo, con trỏ thấy rõ | room_check, Mắt |
| R04 | Nút | Tắt, rời là đỏ; đang bật mic, đang điều khiển là xanh lá | Mắt |
| R05 | Người vắng mặt | Ảnh mờ, tên xám; có mặt thì đậm màu | Mắt |
| R07 | Bảng dài trên máy tính | Có thanh cuộn dọc nhìn thấy được | vscroll_check |
| R06 | Tốc độ | Tiếng trễ dưới nửa giây, gõ một chữ chỉ gửi một hai ô | test_room |

## Đợt 26/12 chiều: góc nhìn người dùng

| Mã | Người dùng làm gì | Phải thấy | Kiểm bằng |
|---|---|---|---|
| U01 | Khách lướt trang chủ | Mô tả một dòng, thẻ cùng hàng cao bằng nhau, không có giá 0đ | Mắt |
| U02 | Khách xem thẻ trên điện thoại | Giá, tồn kho, đã bán, nút giỏ không che nhau | Mắt, 390 |
| U03 | Khách vào Tài khoản | Không lặp đơn hàng, nút Lịch sử cạnh Nạp tiền | Mắt |
| U04 | Chủ web cuộn bảng Giá nhập đổi ở màn thấp | Chỉ bảng cuộn, đầu bảng đứng yên | nest_check |
| U05 | Chủ web xem cột Online gần nhất khi khách vừa mở web | Tự đổi thành Đang online, không cần tải lại | test_online_follows_open_page |
| U06 | Chủ web đăng nhập thay một khách | Khách đó không bị tính là online | Đọc mã |
| U07 | Chủ web bấm nút ba chấm từ dòng này sang dòng khác | Nút thẳng một cột | row_check |
| B01 | Ngân hàng trả trang trống trong một phút | Không có thông báo lỗi, tiền vẫn được cộng sau đó | test_vcb |
| B02 | Ngân hàng gián đoạn quá 5 phút | Một thông báo dễ hiểu, nối lại được thì có một tin báo | test_vcb |
| B03 | Đổi mật khẩu ngân hàng mà quên sửa trên web | Web thử đúng một lần rồi ngừng | test_vcb |
| M01 | Bấm máy quay trong ô chat | Vào họp ngay, khung chat có thẻ LIVE | room_check, test_call_card_and_notice |
| M02 | Đang họp thì sang Đơn hàng | Chân thanh bên thấy ai đang nói, tắt mic được | room_check |
| M03 | Đang họp bấm F5 | Tự vào lại, mic và camera như cũ, không sinh thẻ họp mới | room_check |
| M04 | Quản trị khác chưa vào | Thấy LIVE và hình xem trước ở mọi trang, bấm Vào là họp | room_check |
| M05 | Quản trị không mở web | Nhận thư "đang họp", bấm nút mở thẳng HĐQT | Cần thử với Gmail thật |
| M06 | Nhận thư giao việc, góp, chi, lịch họp trên điện thoại | Cùng một khung, đọc được trong một màn | Mắt |
