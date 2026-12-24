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


# Danh sách ca kiểm chi tiết (24/12)

# Ca kiểm mới từ góc người dùng

Khổ màn: PC 1920 và 1366, tablet dọc 820, điện thoại 393. Ca "Mắt" phải nhìn ảnh chụp ở các khổ này. Ca "Máy" ghi tên script hoặc mã kiểm cần chạy.

## A. Luồng khách

| Mã | Người dùng làm gì | Phải thấy | Khổ màn | Cách kiểm |
|---|---|---|---|---|
| A01 | Mở trang chủ chưa đăng nhập | Nội dung căn giữa, nút đăng nhập và đăng ký thấy ngay, không cuộn mới thấy | 1920, 393 | Mắt, owner_check |
| A02 | Bấm một danh mục ở cửa hàng | Lưới hàng bắt đầu từ mép trái, tiêu đề danh mục không đè lên hàng đầu | 1366, 820 | Máy user_view |
| A03 | Gõ tên món có trong kho | Kết quả hiện ngay khi gõ, dòng gõ dở không bị xóa, ô tìm giữ nguyên chỗ | 1920, 393 | Máy speed_check |
| A04 | Gõ tên không có trong kho | Một câu "không thấy" nằm giữa vùng lưới, không để lưới trống trơn | 1366 | Mắt |
| A05 | Chọn một món rồi chỉnh số lượng bằng nút tăng giảm | Số hiện đúng, nút giảm không xuống dưới 1, tổng tiền đổi theo ngay | 1920, 393 | Máy state_check |
| A06 | Mua một món, xong trong popup kết quả | Popup mở dưới 300ms, ví trừ đúng số, đơn có trong Lịch sử | 1366, 393 | Máy core_check, popup_stable |
| A07 | Vào Lịch sử đơn sau khi mua | Đơn mới nằm đầu danh sách, mã đơn và tiền không bị cắt | 1920, 820 | Máy user_view |
| A08 | Mở một đơn trong Lịch sử | Popup gọn giữa màn, chi tiết giao hàng nằm trong khung cuộn, không cuộn cả trang | 820, 393 | Máy SMALL, Mắt |
| A09 | Mở trang Nạp tiền rồi kéo mức tiền | Ô cam trượt theo ngón, số tiền đổi, cỡ ô không đổi | 1920, 393 | Máy state_check, Mắt |
| A10 | Mở Nạp tiền, xem lịch sử nạp | Lịch sử kéo tới đáy màn và cuộn bên trong, không đẩy nút xuống ngoài màn | 1366, 393 | Máy JUMP, Mắt |
| A11 | Gửi yêu cầu hỗ trợ có ảnh | Đơn, lời nhắn và ảnh hiện theo thứ tự; phản hồi tự động và sticker nằm phía hỗ trợ | 1920, 393 | Máy CHAT, pytest test_chat |
| A12 | Nhận phản hồi khi đang mở Hỗ trợ | Tin mới hiện dưới 1 giây, không cần F5, không kéo lại khung chat | 1366, 393 | Máy realtime, speed_check |
| A13 | Mở API, bấm Số dư rồi cuộn lên | Cuộn được, danh mục trái đứng yên, tiêu đề mục không bị đè | 1920, 820 | Máy align_check SCROLL |
| A14 | Mở Tài khoản và đổi mật khẩu | Một cột, không khung bo, ô nhập đủ nhãn, thông báo lỗi nằm dưới ô sai | 393, 1920 | Mắt, user_view |

## B. Luồng quản trị

| Mã | Người dùng làm gì | Phải thấy | Khổ màn | Cách kiểm |
|---|---|---|---|---|
| B01 | Chủ shop mở máy buổi sáng, vào Tổng quan | Năm ô chỉ số chạm mép phải, số không lặp ở mục khác trên cùng màn | 1920, 1366 | Máy GAP, Mắt |
| B02 | Có đơn mới trong lúc đang đứng ở Tổng quan | Chuông và danh sách tự cập nhật, không F5, không đẩy vị trí đang xem | 1366, 820 | Máy realtime, bridge.js |
| B03 | Mở một đơn lỗi, xem lý do và bấm xử lý | Một câu lý do, đã hoàn bao nhiêu, không có chữ "giao một phần" | 1920, 393 | pytest test_trial, Mắt |
| B04 | Bấm một yêu cầu hỗ trợ trong danh sách | Dòng đó đổi nền đậm nhẹ, khung chat hiện đúng yêu cầu vừa bấm | 1920, 820 | Máy SEL |
| B05 | Trả lời hỗ trợ rồi bấm quay lại | Về đúng dòng và đúng trang trước, không về đầu danh sách | 1366, 393 | Máy BACK |
| B06 | Mở một khách, cộng trừ ví | Popup từ 520px, nút Hủy chữ đỏ và nút chính góc phải dưới, số dư cập nhật ngay | 1920, 820 | Máy SMALL |
| B07 | Thêm khách mới rồi đóng popup | Danh sách có khách mới ngay, không tải lại trang, ô vừa nhập không bị giữ lại | 1366, 393 | Máy popup_stable |
| B08 | Mở Sản phẩm, thêm một món mới | Món mới có logo nguồn ngay, đặt giá và tồn kho hiện trong cùng dòng | 1920, 820 | Mắt, owner_check |
| B09 | Đặt giá nhập đổi nhiều lần trong ngày | Mỗi mặt hàng chỉ một tin trong 6 giờ, tin nổi không che nút chuông | 1920, 393 | Mắt, pytest test_price_notice |
| B10 | Mở Nguồn hàng, bấm một nguồn | Popup có vòng tròn ví, bốn ô số, biểu đồ rồi mới tới bảng; bảng 7 cột một dòng | 1366, 820 | Máy owner_check, Mắt |
| B11 | Nạp thêm tiền vào ví nguồn rồi đồng bộ | Tự có dòng Nạp tiền trong lịch sử nguồn, số còn lại cộng trừ khớp | 1920, 1366 | pytest test_supwallet |
| B12 | Kinh doanh, bấm ô Lợi nhuận | Biểu đồ đổi sang lãi, màu xanh lá; ô Doanh thu vẫn xanh dương | 1920, 820 | Mắt |
| B13 | Đối chiếu doanh thu một sản phẩm ở Kinh doanh và ở trang chi tiết | Hai số bằng nhau, doanh thu đã trừ tiền hoàn | 1366, 820 | pytest test_biz_lines |
| B14 | Đổi tab cấu hình rồi bật tắt một mục | Không khung nào lọt sang tab khác, phản hồi dưới 150ms | 1920, 393 | Máy owner_check, speed_check |

## C. Tình huống xấu

| Mã | Người dùng làm gì | Phải thấy | Khổ màn | Cách kiểm |
|---|---|---|---|---|
| C01 | Mạng chậm, bấm Mua rồi chờ | Nút đổi trạng thái đang xử lý, không hiện hai đơn, không cho bấm lại | 393, 1366 | Máy speed_check, pytest test_double_click |
| C02 | Bấm Mua hai lần nhanh | Chỉ một đơn được tạo, ví trừ một lần | 1920, 393 | pytest test_double_click |
| C03 | Ví hết tiền rồi bấm Mua | Một câu báo thiếu tiền kèm số còn thiếu, nút Nạp tiền ngay trong popup | 1366, 393 | Mắt, Máy core_check |
| C04 | Món hết hàng khi đang xem | Ảnh tối đi, nhãn Hết hàng đọc rõ, nút mua bị khóa ngay không cần F5 | 1920, 393 | Máy owner_check, realtime |
| C05 | Tên sản phẩm và email rất dài | Tên rút gọn có dấu ba chấm, email đầy đủ hiện được ở thẻ đơn, tiền không cắt | 1366, 393 | Máy owner_check, Mắt |
| C06 | Trang chưa có dữ liệu nào | Một câu hướng dẫn giữa vùng trống, không hiện bảng rỗng có tiêu đề cột | 1920, 820 | Mắt, owner_check |
| C07 | Mở cùng lúc hai tab của chủ shop | Đổi ở tab này hiện ở tab kia không cần F5; tab cũ báo đã có thay đổi khi bấm lưu | 1920, 1366 | Máy realtime |
| C08 | Phiên đăng nhập hết hạn khi đang đọc | Một popup nhắc đăng nhập lại, bấm xong quay về đúng trang đang đọc | 393, 1366 | Máy ux_flow, Mắt |
| C09 | Đang ở cuối trang Nạp tiền rồi lọc trạng thái | Màn hình đứng yên, không nhảy về đầu trang | 393, 820 | Máy JUMP |
| C10 | Máy chủ thật khởi động lần đầu | Không có dữ liệu thử, không có khách giả trong danh sách | 1920 | Máy main.py với DEV_RELOAD |

## D. Logic hiển thị và CSS

| Mã | Người dùng làm gì | Phải thấy | Khổ màn | Cách kiểm |
|---|---|---|---|---|
| D01 | Cuộn một bảng dài trong trang quản trị | Chỉ dòng trong bảng chạy, tiêu đề cột đứng yên, không hiện thanh cuộn | 1920, 1366 | Máy ROLL, scroll_check |
| D02 | Cuộn bảng rồi nhìn tiêu đề | Tiêu đề không trong suốt, chữ không lộ qua khi cuộn | 1366, 393 | Máy scroll_check, Mắt |
| D03 | Nhìn một chữ dài ở ô hẹp | Có dấu ba chấm chỉ khi thật sự cắt, không cắt số tiền hay mã đơn | 393, 820 | Máy user_view |
| D04 | Nhìn ô tìm, nút, chữ và đường kẻ trên điện thoại | Cùng một lề trái; không đường kẻ nào sát mép màn hình | 393 | Máy EDGE |
| D05 | Mở popup nguồn, khách hoặc đơn | Popup không nhảy cỡ khi đổi tab, chữ không cụt, không đè lên thanh bên | 820, 393 | Máy popup_stable, Mắt |
| D06 | Nhìn chữ ở tiêu đề mục và số lớn | Tiêu đề 13 đến 14px đậm 500, số 20 đến 22px, không khối nào to đậm hơn hẳn | 1920, 393 | Máy user_view FONT, Mắt |
| D07 | Nhìn ô chỉ số ở Tổng quan | Không có thanh tiến trình hay thanh phần trăm, chỉ có số và một câu ngữ cảnh | 1920, 1366 | Máy user_view, Mắt |
| D08 | Nhìn cùng một trang ở tablet dọc | Hai cột, không cột trống, không tràn ngang | 820 | Mắt, align_check |
| D09 | Nhìn cùng một trang trên điện thoại | Một cột, nút và thẻ cách đều, không dính mép | 393 | Mắt, align_check |
| D10 | Nhìn thẻ hoặc ô đặt trên bảng | Cách bảng đúng 12px, không chồng lên dòng đầu của bảng | 1366, 820 | Máy GAP |
| D11 | Nhìn màn ở nền tối | Chữ đọc được, không có mảng trắng lạc, thẻ và đường kẻ nhìn thấy | 1920, 393 | Mắt, eye_check |
| D12 | Mở trang trên màn 1920 | Bảng và ô chỉ số chạm mép phải, không có khoảng trống lớn bên phải | 1920 | Máy GAP |

## E. Icon, màu và chữ theo hành động

| Mã | Người dùng làm gì | Phải thấy | Khổ màn | Cách kiểm |
|---|---|---|---|---|
| E01 | Nhìn mục đang chọn ở thanh bên PC | Icon và chữ cùng màu cam, ô cam nhạt trượt sang mục mới | 1920, 1366 | Máy MENU, Mắt |
| E02 | Nhìn mục đang chọn ở menu điện thoại | Chỉ đổi màu chữ và icon, không có ô nền | 393 | Máy MENU |
| E03 | Rê chuột qua một dòng hoặc nút | Nền xám rất nhạt, hiện dưới 120ms; ô bấm để sao chép không có hiệu ứng | 1920 | Máy user_view |
| E04 | Nhìn số của từng loại trên các trang | Doanh thu xanh dương, lãi và tiền vào xanh lá, đơn và số lượng tím, khách xanh ngọc, ví vàng đậm, lỗi đỏ | 1920, 1366 | Máy TONE, Mắt |
| E05 | Nhìn icon động từ tăng và giảm | Tăng dùng xanh lá, giảm dùng đỏ, đều là icon cùng bộ, không dùng icon trần nhiều màu | 1366, 393 | Mắt |
| E06 | Nhìn logo của các nguồn hàng khác nhau | Mỗi nguồn một khung bo nhỏ nền rất nhạt, giống nhau ở mọi màn | 1920, 393 | Mắt, Máy user_view |
| E07 | Nhìn nút chính, Hủy và nút phụ ở popup | Nút chính cam, Hủy chữ đỏ, nút phụ không tô cam | 1920, 820 | Máy owner_check, Mắt |
| E08 | Nhìn chữ không đọc được ở nền trắng | Mọi chữ dưới 11px bị báo lỗi, chữ tương phản đủ | 1920, 393 | Máy uipro_audit --strict |

## F. Trùng lặp thông tin

| Mã | Người dùng làm gì | Phải thấy | Khổ màn | Cách kiểm |
|---|---|---|---|---|
| F01 | Mở trang có tiêu đề đã nêu tên trang | Không có icon hay câu lặp lại tên trang ngay dưới tiêu đề | 1920, 393 | Mắt |
| F02 | Vào một danh mục ở cửa hàng | Logo và tên danh mục, không đếm lại số sản phẩm đang thấy đủ | 1366, 393 | Mắt |
| F03 | Đọc số tổng trên một màn | Một con số chỉ xuất hiện một lần, không lặp ở ô chỉ số và ở bảng | 1920, 1366 | Máy user_view, Mắt |
| F04 | So số đơn ở Đơn hàng và Tổng quan cùng kỳ | Doanh thu, lãi và số khách mua bằng nhau | 1920, 820 | pytest test_biz_lines, Mắt |
| F05 | Đọc thông báo sau một thao tác | Một lời báo, không có hai câu cùng nghĩa cạnh nhau | 393, 1366 | Mắt |
| F06 | Đọc tên một nguồn ở tiêu đề và trong bảng | Tên nguồn viết giống nhau, không một chỗ gọi nhà cung cấp, chỗ khác gọi nguồn hàng | 1920, 820 | Máy user_view |
| F07 | Mở tab cấu hình có nhiều mục con | Không hai mục con cùng tên, không một khung nằm ở hai tab | 1366, 393 | Máy owner_check |
| F08 | Xem danh sách có nhiều dòng cùng nội dung | Dòng trùng được gộp hoặc có nhãn khác nhau để phân biệt | 1920, 393 | Mắt |

## G. Tốc độ và cập nhật tức thì, không F5

| Mã | Người dùng làm gì | Phải thấy | Khổ màn | Cách kiểm |
|---|---|---|---|---|
| G01 | Đổi tab ở quản trị | Khung vẽ ngay từ dữ liệu đang có, dữ liệu mới tải ở nền | 1920, 393 | Máy speed_check |
| G02 | Bấm một mục ở thanh bên liên tiếp | Ô cam trượt ngay ở khung hình đầu, trang không khựng | 1920, 393 | Mắt, speed_check |
| G03 | Bật tắt một mục cấu hình | Phản hồi dưới 150ms, không tải lại cả trang | 1366, 393 | Máy state_check, speed_check |
| G04 | Mở popup từ danh sách lớn | Popup mở dưới 300ms, không nhún, không trồi từ dưới lên | 1920, 393 | Máy popup_stable |
| G05 | Lọc, tìm hoặc sắp xếp danh sách | Vị trí đang xem được giữ nguyên, không nhảy về đầu | 1366, 820 | Máy JUMP |
| G06 | Khách nhắn, mua, được cộng ví | Bên kia tự thấy dưới 1 giây, không cần F5 | 1920, 393 | Máy speed_check, realtime |
| G07 | Mở màn Đơn hàng rồi để yên | Không tự tải thêm khi chưa cuộn; xem mạng không có vòng gọi lặp | 1366, 393 | Mắt, read_network_requests |
| G08 | Mở lại một cuộc hỗ trợ đã xem | Sticker đứng yên, không chạy lại hiệu ứng | 820, 393 | Máy LOOP |
| G09 | Mở Câu hỏi thường gặp | Ảnh giống web đang dùng, tải xong trong một lần, không quét được mã QR trong ảnh | 1920, 393 | Mắt, guide_shots |
