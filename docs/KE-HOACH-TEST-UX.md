# Kế hoạch nghiệm thu UX (chuẩn doanh nghiệp)

Chạy mỗi khi đổi giao diện. Kiểm tra ở 1280px và 390px.

## A. Tự động (script Playwright)
- Không có lỗi JS, không cuộn ngang.
- Một font cho toàn trang (Inter; chỉ mã giao dịch dùng mono).
- Chiều cao điều khiển: nút 30 hoặc 32px, ô nhập 34px, trong trang cửa hàng 34 đến 40px. Không có nút rộng quá nửa màn hình trên PC.
- Không có nút nhỏ hơn 26px ngoài link trong bảng và icon sao chép.

## B. Bố cục (xem ảnh chụp)
1. Mọi trang canh trái, cùng lề với tiêu đề.
2. Khoảng cách giữa các nhóm: 12px; trong nhóm: 6 đến 8px. Không có hai khối viền dính nhau.
3. Số dư ví chỉ hiện một chỗ (thẻ ở thanh bên).
4. Popup không nhảy kích thước khi đổi tab; không có thanh cuộn hiện.
5. Nút chính chỉ một nút nổi (màu chính) mỗi khối.

## C. Luồng người dùng
1. Nạp tiền: bấm gợi ý số tiền, hoặc gõ số, Tạo mã QR, xem thông tin chuyển khoản, đổi số tiền, hết hạn.
2. Tài khoản: đổi mật khẩu sai và đúng, đăng xuất.
3. Mua hàng: đủ tiền, thiếu tiền (Nạp thêm dẫn sang trang Nạp tiền), hết hàng.
4. Quản trị: Về cửa hàng, đổi sản phẩm (3 tab), quy tắc giá, đồng bộ.

## D. Trạng thái
Trống, đang tải, lỗi mạng, lỗi nhập. Mỗi trạng thái có chữ hướng dẫn một dòng.

## E. Bàn phím và trợ năng
Tab đi đúng thứ tự, có viền focus, nút icon có aria-label, độ tương phản chữ đạt 4.5:1.
