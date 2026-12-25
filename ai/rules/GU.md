# Gu của chủ dự án (đọc file này trước, chỉ file này là đủ cho việc giao diện)

Cập nhật 23/12/2026. Trái với luật cũ ở DECISIONS.md thì theo file này. Có yêu cầu mới thì sửa thẳng vào đây, không chép thêm một bản khác.

## Bốn điều không được phạm
1. Không tự đổi bố cục, căn lề, vị trí thứ gì đang có khi chưa được yêu cầu. Thiết kế mới hẳn: gửi ảnh trước, đồng ý mới chép vào máy.
2. Mỗi câu trong lời nhắn là một ca kiểm. Chưa nhìn thấy ảnh đúng ở PC, tablet, điện thoại thì chưa báo xong.
3. Một lỗi là một lớp lỗi: sửa xong phải dò cùng lỗi ở mọi trang, rồi thêm vào `user_view.py`.
4. Không trùng thông tin: một con số chỉ hiện một lần trên một màn. Tiêu đề trang đã có tên thì không thêm icon hay câu lặp lại; đang nhìn thấy đủ sản phẩm thì không đếm lại số sản phẩm.

## Bố cục
- Nội dung bắt đầu ở mép trái, PC cách 28px, điện thoại 20px. Riêng trang chủ khi chưa đăng nhập thì căn giữa.
- Quản trị lấp đầy bề ngang: năm ô chỉ số, màn từ 1500px thêm cột phụ (lớp `xl`). Không để khoảng trống lớn bên phải.
- Bảng dài: chỉ các dòng trong bảng cuộn, tiêu đề cột đứng yên, không hiện thanh cuộn.
- Điện thoại: nút, ô tìm, chữ và cả đường kẻ dòng dùng chung một lề. Không kẻ sát mép màn hình.
- Chi tiết đơn, khách, sản phẩm, nguồn, ví các nguồn mở bằng popup gọn giữa màn hình: trái là số tóm tắt, phải là biểu đồ, tab và bảng cuộn bên trong. Không cuộn cả trang. Mũi tên quay lại chỉ có khi mở chồng lớp hai. Tablet vẫn hai cột, điện thoại mới một cột. Riêng popup nguồn: hình trước chữ sau, vòng tròn ví, bốn ô số, biểu đồ rồi mới tới bảng; không câu giải thích.
- Bảng tối đa bảy cột, một dòng mỗi hàng. Chữ tình trạng chỉ hiện khi có vấn đề. Email, tài khoản luôn hiện đủ. Hết hàng thì phủ đen mờ lên ảnh.
- Popup nhập ngắn rộng 560px, Hủy (chữ đỏ) và nút chính ở góc phải dưới.
- Bớt khung bo: nhóm trong một trang chia bằng đường kẻ mảnh hoặc khoảng trắng, chỉ đóng khung ô chỉ số và biểu đồ. Không khung trong khung, một cỡ bo 12px. Tab nào của quản trị cũng phẳng sát mép như nhau.
- Trang Tài khoản một cột, trang Thông báo sát mép trái. Nạp tiền rộng 1040px, lịch sử nạp kéo tới đáy màn hình và cuộn bên trong.
- Thẻ hay ô nằm trên bảng phải cách bảng từ 12px.
- Số lượng sản phẩm thẳng mép phải thẻ ngoài cùng. Số dư ví ở đáy thanh bên.

## Màu
- Nền trắng. Cam chỉ cho nút chính, liên kết, mục đang chọn. Không dùng cam cho con số.
- Mỗi loại số một màu trên mọi trang: doanh thu xanh dương, lãi và tiền vào xanh lá, đơn và số lượng tím, khách xanh ngọc, ví vàng đậm, lỗi đỏ, còn lại màu chữ thường.
- Thanh bên trắng, icon và chữ của mục đang chọn cùng màu. PC có ô cam nhạt trượt sang mục mới; điện thoại chỉ đổi màu chữ và icon, không ô nền.
- Rê chuột: nền xám rất nhạt (`--hov-rl`), dưới 120ms. Ô bấm để sao chép thì không có hiệu ứng rê chuột.
- Mỗi nguồn hàng một logo riêng (`kit.src`): ô bo góc màu tươi, hình khối đặc hai sắc trắng, nhìn một cái là phân biệt được. Dùng giống nhau ở mọi màn, không dùng lại kiểu nền nhạt tông trầm (chê mờ nhạt 24/12).
- Bảng nào có tên sản phẩm thì có logo sản phẩm, có tên khách thì có avatar (ảnh Google, không có thì hình người có màu, cố định theo từng khách). Dùng `kit.prod`, `kit.user`, `kit.via`, `kit.code`, `kit.rank`.
- Hạng khách: Kim cương, Vàng, Bạc, Chưa mua.
- Bảng dài: cuộn tới đâu tải tới đó. Không nút Xem thêm, không đếm "đã hiện".
- Gửi tin nhắn mượt như Telegram: tin hiện ngay lúc bấm, phần cũ đứng yên.
- Mỗi cài đặt chỉ ở một nơi. Thứ thuộc từng sản phẩm thì nằm trong trang sửa sản phẩm.

## Tài liệu API
- Dùng đúng Swagger UI bản gốc (D-205), khóa của khách nằm trên cùng, tên trang bên trái, nút Tạo khóa API bên phải, mỗi tài khoản một khóa, gọi thử ngay tại chỗ.
- Thao tác tạo (khóa API) chỉ một nút, bấm là xong. Không hỏi tên, quyền, địa chỉ IP hay thứ gì đoán được.

- Icon trong nút phụ có màu theo việc: thêm xanh lá, xem sửa gửi xanh dương, tiền vàng đậm, xóa từ chối đỏ; chữ màu thường.

## Chữ và số
- Mảnh, nhỏ, đều: thân 13 đến 14px, tiêu đề mục 13 đến 14px độ đậm 500, số lớn 20 đến 22px. Không khối nào to đậm hơn hẳn phần còn lại.
- Chỉ số không đứng trơ: con số, một câu ngữ cảnh, đường biến động nếu là số theo thời gian.
- Không thanh ngang tiến trình, không thanh phần trăm. So sánh bằng đường kiểu bảng giá, kèm cao nhất, thấp nhất, trung bình.
- Tiền, ngày, mã đơn không bị cắt. Tên dài mới được rút gọn.

## Chuyển động và cảm giác bấm
- Sticker hỗ trợ to (168px, điện thoại 144px), hiệu ứng chỉ chạy lần đầu, không lặp lại chữ đã có trong hình.
- Tin nhắn mới trồi nhẹ 10px trong 0,24 giây từ phía người gửi. Mở cuộc trò chuyện thì hiện dịu, không chạy từng dòng.
- Thông báo nổi ở góc trên phải phía quản trị, không che nút. Giá nhập đổi chỉ vào chuông, không nổi lên.
- Đổi tab: vẽ ngay từ dữ liệu đang có, tải mới ở nền. Mức tiền nạp đổi bằng ô cam trượt, không đổi cỡ ô.
- Bấm vào dòng nào phải thấy dòng đó đang chọn. Mở trang, popup dưới 300ms, không nhún, không trồi từ dưới lên.
- Lọc, tìm, sắp xếp: giữ nguyên chỗ đang xem. Dữ liệu mới tự cập nhật, không bắt tải lại trang.

## Hỗ trợ
- Nút hỗ trợ và lời nhắn con lười luôn dẫn về yêu cầu hỗ trợ (âm báo, hướng dẫn ba bước). Mạng xã hội chỉ cho hợp tác.
- Thứ tự trong khung chat: đơn và lời nhắn kèm ảnh của khách, rồi phản hồi tự động và sticker ở phía hỗ trợ.
- Tin nhắn mẫu: ngắn, đúng cách hệ thống làm, sáu nhóm.
- Lời báo đã xong dùng kiểu biên nhận: con lười, tiêu đề, các dòng hiện lần lượt.

## Đúng thực tế
- Từ ngữ: nguồn hàng (không gọi nhà cung cấp, NCC), giá nhập, tiền nhập, lãi, uy tín, giao đủ. Kinh doanh và Sản phẩm gọi giống nhau.
- Nguồn hàng phải trả lời được: đã nạp bao nhiêu, đã mua bao nhiêu, còn bao nhiêu, đủ mấy ngày, từng lần nạp và mua, nên ưu tiên hay hạn chế.
- Đổi giao diện khách thì chạy lại `ai/kit/guide_shots.py` để ảnh ở Câu hỏi thường gặp đúng với web.
- Nguồn hàng chỉ giao đủ hoặc thất bại. Thất bại thì hoàn đủ tiền vào ví khách. Khách không bao giờ thấy tên nguồn.
- Cùng một con số ở hai trang phải bằng nhau (doanh thu luôn trừ tiền đã hoàn).
