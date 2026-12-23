# Reseller App — Đề xuất 200 case cải thiện UX/UI

Nguồn tham chiếu: `pro-upgrade-web` (static/index.html, server.py, db.py). Thư mục đích: `reseller-app` (đang trống).
Nguyên tắc: giữ nguyên ngôn ngữ thiết kế quản trị hiện có, loại bỏ mọi thứ thuộc nâng cấp tài khoản / máy ảo / OCR, thay bằng nghiệp vụ reseller (sản phẩm, đồng bộ nhà cung cấp, giá và lãi, đơn, ví, bảo hành).

## 1. Giữ lại nguyên bản (style và khung)

| Thành phần | Chi tiết lấy từ pro-upgrade-web |
|---|---|
| Màu và theme | Nền `#f8f7f6`, thẻ trắng, viền `#e7e5e4`, màu nhấn `#f25c54`; dark theme `#0b0f19` / `#131a29`; lưu `localStorage` |
| Chữ | Inter 12.5px, `tabular-nums` cho số, tiền định dạng `vi-VN` |
| Khung | Header 48px cùng màu nền, `.card` / `.card-hdr` bo 10px, bóng rất nhẹ |
| Điều hướng | `.adm-tabs` gạch chân màu nhấn, nav dạng pill, nút `ctrl-btn` bo tròn |
| Thành phần | Dropdown tuỳ biến `.c-dd` có đếm số, ô tìm `.inp-mini`, switch, KPI row, date-range popover, modal spring (bottom-sheet trên mobile), toast, tooltip `data-tip`, trạng thái chấm màu `.st-txt`, banner mất mạng, social dock, PWA manifest |
| Hành vi | Thanh công cụ lọc ngay trong `card-hdr`, tóm tắt "x/y dòng | tổng tiền", nhảy chéo giữa bảng (đơn → khách), xuất CSV có BOM, cập nhật trực tiếp qua WebSocket, hộp xác nhận `showMsgBox` |

## 2. Loại bỏ

| Loại bỏ | Lý do |
|---|---|
| Trang "Nâng tài khoản" (form Gmail, mật khẩu Google, 2FA, nút Bắt đầu nâng cấp) | Không phải nghiệp vụ reseller |
| Stepper Đăng nhập / Kích hoạt Pro / Liên kết MoMo, thanh tiến trình, vòng pulse Google, thẻ mã 2FA, `phone-frame`, danh sách model, màu MoMo | Chỉ phục vụ nâng cấp |
| Tab Máy ảo (bảng VM, màn hình trực tiếp, vm-wall, vm-split), cột Máy ảo, Cổng ADB, tap/clear-data, error_shots | Máy ảo MuMu / ADB |
| Tab Captcha & OCR, cấu hình Worker & OCR (OMOCaptcha, số worker, timeout login / 2FA / QR MoMo) | Không cần |
| Cột Gmail, Bước xử lý, mật khẩu Google; thư mục `bin/`, `local_ocr.py`, `omocaptcha.py`, `android_auto.py`, `worker.py` | Không cần |
| Đăng nhập VCB bằng Browser ID | Thay bằng webhook thanh toán (SePay / Casso) |

## 3. Cấu trúc trang quản trị đề xuất

Tổng quan · Đơn hàng · Sản phẩm · Nhà cung cấp (đồng bộ, ví NCC) · Khách hàng · Ví & Giao dịch · Bảo hành · Báo cáo · Nhật ký · Cấu hình.

## 4. Vấn đề phát hiện trong code hiện tại (nên sửa ngay khi chuyển sang reseller)

- Bảng người dùng hiển thị mật khẩu dạng chữ thường kèm nút copy; ô mật khẩu bank trong cấu hình là `type="text"`.
- Username được nhúng thẳng vào thuộc tính `onclick` bằng template string, có nguy cơ XSS.
- Lịch chọn ngày cố định "Tháng 12, 2026" và chỉ đổi nhãn; không có khoảng từ–đến thực sự.
- Không thấy phân trang hay cuộn ảo: toàn bộ danh sách được render.
- Nút icon cao 28px (nhỏ hơn vùng chạm 40px); chữ phụ `#94a3b8` trên nền sáng có độ tương phản thấp.

Ghi chú: mình đọc kỹ giao diện (index.html), schema (db.py) và danh sách route (server.py); chưa đọc sâu logic `worker.py`, `payment_*` vì thuộc phần sẽ bỏ hoặc thay.

Ưu tiên: **P0** = làm trong bản đầu (an toàn, đúng dữ liệu, nghiệp vụ lõi), **P1** = nên có sớm, **P2** = hoàn thiện sau.

## 5. 200 case


## A. Khung và điều hướng

1. **Sidebar thu gọn thay tab ngang** — Tab ngang đã có 7 mục, thêm Sản phẩm, Khách hàng, Bảo hành sẽ tràn; chuyển sang sidebar 56px / 200px, giữ nền pill active màu nhấn. `P1`
2. **Breadcrumb nhỏ dưới header** — Giữ header 48px cùng màu nền, thêm đường dẫn "Đơn hàng › WEB-1001" để biết vị trí khi mở chi tiết. `P2`
3. **Command palette Ctrl+K** — Nhảy nhanh tới đơn, khách, sản phẩm, trang cấu hình bằng gõ chữ. `P1`
4. **Ghi nhớ trang và bộ lọc trên URL** — F5 hoặc gửi link cho nhân viên vẫn giữ nguyên tab và filter. `P0`
5. **Nhóm menu theo nghiệp vụ** — Bán hàng (Đơn, Khách), Kho (Sản phẩm, Đồng bộ), Tiền (Ví, Giao dịch), Hệ thống. `P1`
6. **Huy hiệu số đếm trên menu** — Đơn cần xử lý, Bảo hành chờ, Cảnh báo; cập nhật realtime. `P1`
7. **Phím tắt điều hướng** — Ví dụ g rồi o mở Đơn hàng; hiển thị trong tooltip. `P2`
8. **Chip trạng thái kết nối NCC trên header** — Xanh / vàng / đỏ kèm độ trễ lần gọi gần nhất; bấm mở trang Đồng bộ. `P0`
9. **Chip số dư ví NCC trên header** — Đặt cạnh pill số dư, đổi màu khi dưới ngưỡng, bấm mở trang Ví NCC. `P0`
10. **Chế độ mật độ bảng** — Chuyển gọn (12.5px hiện tại) và thoải mái (13.5px), lưu theo người dùng. `P2`

## B. Tổng quan

11. **KPI có so sánh kỳ trước** — Mũi tên ▲▼ và % so với hôm qua / tuần trước dưới mỗi số. `P0`
12. **KPI lợi nhuận gộp** — Thay "Tỉ lệ thành công" bằng Doanh thu, Giá vốn, Lãi, Biên %. `P0`
13. **KPI bấm được** — Bấm "Chờ xử lý" mở danh sách đơn đã lọc sẵn. `P1`
14. **Sparkline 7 ngày trong KPI** — Đường nhỏ thể hiện xu hướng, không chiếm thêm chỗ. `P2`
15. **Biểu đồ có tooltip** — Biểu đồ đường hiện chỉ vẽ số đơn; thêm tooltip khi rê chuột và đường doanh thu / giá vốn / lãi. `P0`
16. **Top sản phẩm thay bảng "Phân loại kết quả"** — Xếp theo số lượng và lãi, kèm thanh ngang tỉ lệ. `P1`
17. **Khối "Cần xử lý ngay"** — Gom đơn lỗi, ví NCC cạn, hết hàng bán chạy, bảo hành chờ, xếp theo mức độ. `P0`
18. **Heatmap giờ bán trong tuần** — Dùng để chọn giờ khuyến mãi và chu kỳ đồng bộ. `P2`
19. **Biểu đồ dòng tiền ví NCC** — Nạp vào, trừ ra và số dư theo thời gian. `P1`
20. **Ước tính "ví đủ cho bao nhiêu ngày"** — Dựa trên mức tiêu thụ trung bình 7 ngày. `P1`

## C. Sản phẩm và đồng bộ nhà cung cấp

21. **Bảng sản phẩm hai tầng** — SKU của bạn bên trái, mã NCC được ánh xạ bên phải, tách rõ tên hiển thị với tên gốc. `P0`
22. **Cột tồn kho có thanh mini** — Màu theo mức: đủ, sắp hết, hết. `P0`
23. **Cột giá NCC có mũi tên đổi** — Kèm thời điểm đổi lần cuối. `P0`
24. **Lịch sử giá và tồn trong drawer** — Biểu đồ 30 ngày cho từng sản phẩm. `P1`
25. **Switch bật/tắt hiển thị ngay trên dòng** — Dùng `.switch` sẵn có, hỏi xác nhận khi tắt hàng đang bán. `P0`
26. **Sản phẩm mới phát hiện từ NCC** — Gắn nhãn "Mới", đưa vào hàng chờ duyệt, không tự lên shop. `P0`
27. **Sản phẩm biến mất khỏi NCC** — Gắn cờ "Không còn ở NCC", tự ẩn và cảnh báo. `P0`
28. **Chặn ánh xạ sai do `productId` là chỉ số** — Bắt buộc map theo `code`; cảnh báo nếu tên NCC đổi khác tên đã lưu. `P0`
29. **Đồng bộ thủ công có trạng thái từng bước** — Một nút, hiển thị đang lấy, so sánh, cập nhật, kết quả. `P1`
30. **Danh mục, tag và kéo thả thứ tự** — Sắp xếp sản phẩm theo nhóm hiển thị cho khách. `P2`

## D. Giá và lợi nhuận

31. **Quy tắc giá theo biên** — % hoặc số cố định, ưu tiên sản phẩm > danh mục > mặc định. `P0`
32. **Xem trước giá bán sau quy tắc** — Tô đỏ khi lãi âm hoặc dưới biên tối thiểu. `P0`
33. **Làm tròn giá cấu hình được** — Làm tròn tới 500đ / 1.000đ. `P1`
34. **Bậc giá theo nhóm khách** — Khách lẻ, CTV, Đại lý. `P1`
35. **Giá theo số lượng** — Mua từ N trở lên được giảm. `P2`
36. **Cảnh báo khi giá NCC tăng** — Nếu biên xuống dưới ngưỡng thì tự ẩn hoặc tự tăng giá theo lựa chọn. `P0`
37. **Chỉnh giá hàng loạt** — Chọn nhiều dòng rồi +x% hoặc đặt biên. `P1`
38. **Mô phỏng đổi biên** — "Nếu biên +2% thì lãi tháng trước thay đổi bao nhiêu". `P2`
39. **Lịch giá khuyến mãi** — Từ ngày đến ngày, có đếm ngược, tự khôi phục giá gốc. `P2`
40. **Cột lãi/đơn và biên % cạnh giá bán** — Hiển thị ngay trong bảng sản phẩm. `P0`

## E. Bảng đơn hàng

41. **Đổi cột cho đúng reseller** — Bỏ Gmail, Máy ảo, Bước; thay bằng Sản phẩm, SL, Tổng, Giá vốn, Lãi. `P0`
42. **Trạng thái hai lớp trong một ô** — Thanh toán · Giao hàng dùng chấm màu `.st-txt` hiện có. `P0`
43. **Mã đơn nội bộ có copy một chạm** — Mã `orderCode` của NCC ẩn mặc định, chỉ admin bấm để xem. `P0`
44. **Phân trang phía server** — Hiện render toàn bộ; chuyển sang 50 / 100 / 200 dòng mỗi trang. `P0`
45. **Chọn nhiều dòng** — Checkbox và thanh thao tác nổi: xuất, gắn nhãn, gửi lại. `P1`
46. **Tô nền hàng bất thường** — Đơn lỗi nền đỏ nhạt, đơn treo quá X phút nền vàng. `P1`
47. **Thời gian tương đối** — "3 phút trước" kèm tooltip giờ đầy đủ. `P1`
48. **Ghim cột đầu khi cuộn ngang** — Header đã sticky, thêm cột Mã đơn cố định. `P1`
49. **Chọn cột hiển thị** — Column picker lưu theo người dùng. `P1`
50. **Hàng tổng dính đáy bảng** — Tổng đơn, doanh thu, lãi của bộ lọc đang áp. `P0`

## F. Chi tiết đơn và giao hàng

51. **Drawer bên phải thay modal** — Xem đơn mà vẫn thấy bảng phía sau. `P1`
52. **Timeline sự kiện đơn** — Tạo → thanh toán → gọi NCC → nhận hàng → giao khách, kèm thời lượng từng bước. `P0`
53. **Khối "Tài khoản đã giao" che mặc định** — Bấm để hiện, copy từng dòng hoặc tất cả, ghi audit mỗi lần xem. `P0`
54. **Tách `email|mật khẩu` thành hai phần** — Mỗi phần có nút copy riêng. `P1`
55. **Nút "Gửi lại cho khách"** — Qua trang đơn, email hoặc Telegram, có log. `P1`
56. **Thao tác theo trạng thái** — Chỉ hiện nút hợp lệ: thử lại, hoàn tiền, đối soát. `P0`
57. **Thử lại an toàn** — Dùng lại cùng `shopOrderId`, ghi chú "không trừ tiền lần hai". `P0`
58. **So sánh giá vốn dự kiến và thực tế** — Lấy `balanceAfter` của NCC để đối chiếu. `P1`
59. **Ghi chú nội bộ** — Có tên người viết, giờ và lịch sử. `P2`
60. **Liên kết chéo trong đơn** — Tới khách, sản phẩm, giao dịch ngân hàng, vé bảo hành. `P1`

## G. Bộ lọc và tìm kiếm

61. **Chip bộ lọc đang áp** — Mỗi bộ lọc là một chip có ×, kèm nút "Xoá tất cả". `P0`
62. **Lịch chọn ngày thật** — Thay lịch cố định "Tháng 12, 2026" bằng lịch động chọn khoảng từ–đến. `P0`
63. **Preset ngày mở rộng** — 7 ngày, 30 ngày, năm nay, tuỳ chỉnh; nhớ lựa chọn. `P1`
64. **Bộ lọc nâng cao** — Khoảng tiền, khoảng lãi, số lượng, nhiều sản phẩm. `P1`
65. **Dropdown đa chọn** — Mở rộng `.c-dd` (đã có đếm số) thành chọn nhiều. `P1`
66. **Chế độ xem đã lưu** — "Đơn lỗi hôm nay", "Chờ bảo hành" thành tab lưu sẵn. `P1`
67. **Cú pháp tìm kiếm** — `user:abc status:failed >100000` có gợi ý khi gõ. `P2`
68. **Debounce và tô sáng từ khoá** — Chờ 250ms; từ khớp được làm nổi trong kết quả. `P1`
69. **Trạng thái "Không có kết quả" hữu ích** — Gợi ý nới lỏng filter, nút xoá filter. `P0`
70. **Dán nhiều mã để lọc** — Cho phép dán danh sách mã đơn cách nhau bằng dòng. `P2`

## H. Bảng dùng chung

71. **Sắp xếp bằng tiêu đề cột** — Hiện chỉ có dropdown Sort; thêm mũi tên bấm trực tiếp. `P1`
72. **Skeleton khi tải** — Thay bảng trống bằng khung xương. `P1`
73. **Trạng thái rỗng có hướng dẫn** — Minh hoạ nhỏ và nút hành động. `P1`
74. **Căn phải cột số** — Áp `.tnum` và căn phải cho mọi cột tiền. `P0`
75. **Định dạng tiền nhất quán** — `1.234.000đ`, rút gọn "1,2tr" trong ô hẹp. `P1`
76. **Kéo giãn độ rộng cột** — Lưu theo người dùng. `P2`
77. **Sửa nhanh tại ô** — Giá bán, ghi chú. `P2`
78. **Menu "⋯" gom thao tác** — Bảng người dùng hiện có 1 nút chữ và 5 icon liền nhau. `P0`
79. **Thanh thao tác khi rê hàng** — Trên mobile đổi thành vuốt. `P2`
80. **Tự làm mới có chỉ báo** — "Cập nhật lúc 20:42:10" và nút tạm dừng. `P1`

## I. Khách hàng

81. **Đổi nhãn "Người dùng"** — Thành "Khách hàng / Đại lý" kèm nhóm giá. `P1`
82. **Ẩn hoàn toàn mật khẩu** — Hiện đang hiển thị chữ thường kèm copy; thay bằng "Đặt lại mật khẩu" tạo liên kết. `P0`
83. **Hồ sơ khách dạng drawer** — Đơn, ví, ghi chú, vé bảo hành, IP và thiết bị. `P1`
84. **Phân hạng tự động** — Mới / Thân thiết / VIP theo chi tiêu 30–90 ngày. `P2`
85. **Cột giá trị vòng đời** — Tổng chi, ngày mua gần nhất, tần suất mua. `P1`
86. **Cờ rủi ro** — Nhiều đơn lỗi/hoàn, IP lạ, nạp–rút bất thường. `P1`
87. **Cộng/trừ ví bắt buộc có lý do** — Hiện số dư sau thay đổi trước khi xác nhận. `P0`
88. **Khoá khách có lý do và thời hạn** — Thông báo tuỳ chỉnh cho khách bị khoá. `P1`
89. **Impersonate có banner cố định** — Dải đỏ "Đang xem với tư cách …" và nút thoát; ghi audit. `P0`
90. **Nhập/xuất khách bằng CSV** — Có bước ánh xạ cột. `P2`

## J. Ví và nạp tiền

91. **Tách hai loại ví** — Ví khách (khoản phải trả) và ví NCC (tiền nhập hàng). `P0`
92. **Trang "Ví NCC"** — Số dư, ngưỡng cảnh báo, lịch sử `balanceAfter`. `P0`
93. **Hướng dẫn nạp ví NCC** — Nút nạp kèm thông tin để copy, ghi nhận nạp thủ công. `P1`
94. **Đối chiếu ví khách và ví NCC** — Cảnh báo khi quỹ NCC thấp hơn cam kết với khách. `P1`
95. **Xem trước bậc thưởng nạp** — Bảng "nạp X → nhận Y" ngay trong cấu hình. `P2`
96. **Modal nạp tự chuyển trạng thái** — Khi khớp tiền thì tự đóng và báo thành công; đếm ngược hết hạn. `P1`
97. **Lịch sử nạp có nguồn** — QR, thủ công, admin; kèm người thực hiện. `P1`
98. **Hoàn tiền về ví có duyệt hai bước** — Người đề xuất khác người duyệt. `P2`
99. **Giới hạn nạp hiển thị tại ô nhập** — Tối thiểu, tối đa, hạn mức ngày. `P2`
100. **Sổ cái ví bất biến** — Mọi thay đổi là một dòng, không sửa trực tiếp số dư. `P0`

## K. Giao dịch và đối soát

101. **Trạng thái khớp rõ ràng** — Khớp / Chưa khớp / Khớp nhiều đơn. `P0`
102. **Gợi ý ghép giao dịch** — Dựa trên số tiền và nội dung chuyển khoản. `P1`
103. **Đối soát với NCC** — So đơn nội bộ với `/orders` NCC, đánh dấu lệch. `P0`
104. **Đối soát ngay và theo lịch giờ** — Có báo cáo kết quả. `P1`
105. **Màu nhóm cho giao dịch cùng đơn** — Dễ nhìn các dòng liên quan. `P2`
106. **Ghép tay có xác nhận hai bước** — Nhập lý do, ghi audit. `P1`
107. **Cảnh báo giao dịch trùng hoặc sai cú pháp** — Gắn nhãn để xử lý riêng. `P1`
108. **Huy hiệu trạng thái cổng thanh toán** — Online / Lỗi kèm lỗi gần nhất, như `VCB Online` hiện có. `P1`
109. **Tách trang cổng thanh toán** — Không trộn cấu hình cổng với danh sách giao dịch. `P2`
110. **Biểu đồ tỉ lệ tự khớp theo ngày** — Theo dõi chất lượng đối soát. `P2`

## L. Bảo hành và hỗ trợ

111. **Tab Bảo hành** — Vé từ đơn với trạng thái Mới / Đang xử lý / Đã đổi / Từ chối. `P0`
112. **Tạo vé từ chi tiết đơn** — Một chạm, điền sẵn tài khoản đã giao. `P0`
113. **Hạn bảo hành đếm ngược** — Hiện trong bảng đơn và drawer. `P0`
114. **Đơn đổi liên kết đơn gốc** — Không tính doanh thu hai lần. `P1`
115. **Mẫu trả lời nhanh** — Soạn sẵn theo lỗi thường gặp. `P2`
116. **SLA xử lý vé** — Cột "quá hạn", sắp xếp theo độ gấp. `P2`
117. **Tỉ lệ lỗi theo sản phẩm** — Phát hiện lô hàng xấu để báo NCC. `P0`
118. **Đính kèm ảnh và ghi chú trong vé** — Xem lại khi khiếu nại. `P2`
119. **Xuất báo cáo lô lỗi cho NCC** — Mẫu có mã đơn và thời gian giao. `P2`
120. **Tóm tắt hỗ trợ trong hồ sơ khách** — Số vé, tỉ lệ đổi. `P2`

## M. Thông báo và cảnh báo

121. **Trung tâm thông báo** — Chuông có phân loại, đánh dấu đã đọc. `P1`
122. **Bộ cảnh báo nghiệp vụ** — Ví NCC thấp, hết hàng bán chạy, NCC trả 401. `P0`
123. **Telegram theo mức độ** — Mở rộng checklist sự kiện hiện có, thêm giờ yên lặng. `P2`
124. **Toast có Hoàn tác** — Cho thao tác nhẹ như bật/tắt sản phẩm. `P1`
125. **Toast lỗi giữ lâu hơn** — Có nút copy chi tiết lỗi. `P1`
126. **Banner toàn cục khi NCC gián đoạn** — Cùng kiểu `net-banner`: "Đang tạm ngắt bán tự động". `P0`
127. **Lý do tạm dừng sản phẩm** — Hiển thị đúng lý do: hết hàng, lãi âm, NCC lỗi. `P1`
128. **Xem trước popup trang chủ** — Đúng giao diện khách, có lịch bật/tắt. `P2`
129. **Nhật ký thông báo đã gửi** — Biết ai nhận, lúc nào. `P2`
130. **Âm báo đơn mới tuỳ chọn** — Âm nhẹ hoặc nhấp nháy tiêu đề tab. `P2`

## N. Cấu hình

131. **Cấu hình dạng mục dọc có tìm kiếm** — Thay 5 nút tab ngang khi số mục tăng. `P1`
132. **Mục "Nhà cung cấp"** — URL gốc, khoá API che dạng `…xxxx`, nút Test kết nối, chu kỳ đồng bộ. `P0`
133. **Khoá chỉ ghi (write-only)** — Không bao giờ hiển thị lại, chỉ "đã đặt lúc …". `P0`
134. **Cảnh báo thay đổi chưa lưu** — Thanh Lưu dính đáy khi có thay đổi. `P0`
135. **Kiểm tra từng trường tức thì** — Báo lỗi ngay dưới ô nhập. `P1`
136. **Xem diff trước khi lưu** — Ghi lịch sử cấu hình. `P1`
137. **Ô mật khẩu bank dạng password** — Hiện đang là `type="text"`. `P0`
138. **Bảo trì có lịch và thông điệp** — Mở rộng công tắc bảo trì hiện có. `P1`
139. **Gom ngưỡng cảnh báo một chỗ** — Ví, tồn kho, biên lãi. `P1`
140. **Xuất/nhập cấu hình JSON** — Đã loại bỏ mọi bí mật. `P2`

## O. Bảo mật, phân quyền, nhật ký

141. **Phân vai trò** — Chủ, Quản lý, Hỗ trợ, Kế toán; quyền theo trang và theo nút. `P0`
142. **Nhật ký hoạt động** — Lọc theo người, hành động, đối tượng, thời gian. `P0`
143. **Ẩn dữ liệu nhạy theo vai trò** — Tài khoản đã giao, giá vốn, mã NCC. `P0`
144. **Admin có 2FA và danh sách phiên** — Cho phép đăng xuất từ xa. `P1`
145. **Escape toàn bộ dữ liệu khi render** — Tránh nhúng username vào `onclick` bằng template string. `P0`
146. **Che bí mật trong lỗi và log** — Không in khoá API, tài khoản đã giao ra giao diện hay log. `P0`
147. **Hết phiên không mất dữ liệu** — Hộp đăng nhập lại giữ nguyên form đang nhập. `P1`
148. **Xác nhận bằng cách gõ chữ** — Với xoá, hoàn tiền, đổi khoá API. `P0`
149. **Cảnh báo IP đăng nhập lạ** — Gửi Telegram cho chủ. `P2`
150. **Chống bấm đúp** — Khoá nút khi đang gửi, kèm idempotency ở server. `P0`

## P. Mobile

151. **Bảng thành danh sách thẻ** — Thay cuộn ngang trên màn hẹp. `P0`
152. **Thanh tab dưới** — 4–5 mục chính. `P1`
153. **Bộ lọc dạng bottom sheet** — Có nút Áp dụng. `P1`
154. **Vuốt hàng để thao tác** — Copy mã, xem chi tiết. `P2`
155. **Nút nổi "Tạo đơn tay"** — Cho nhân viên bán trực tiếp. `P2`
156. **Bàn phím đúng loại** — Số, email; giữ font 16px đã có. `P1`
157. **Vùng chạm tối thiểu 40px** — `icon-btn` hiện 28px. `P0`
158. **PWA có chế độ ngoại tuyến** — Hiện dữ liệu đã lưu kèm banner; đã có manifest. `P2`
159. **Thay tooltip trên cảm ứng** — Dùng nhãn chữ hoặc bấm giữ. `P1`
160. **Nút hành động không bị bàn phím che** — Tận dụng `interactive-widget` đã khai báo. `P2`

## Q. Truy cập và đa ngôn ngữ

161. **Tăng tương phản chữ phụ** — `--subtle #94a3b8` trên nền sáng chưa đạt WCAG AA. `P1`
162. **Viền focus rõ cho mọi nút** — Hiện chủ yếu có ở ô nhập. `P0`
163. **ARIA cho tab, dropdown, modal** — Vai trò, `aria-expanded`, bẫy focus. `P0`
164. **Điều khiển bằng bàn phím** — Esc đóng, Tab quay vòng trong modal, trả focus khi đóng. `P1`
165. **Không chỉ dựa vào màu** — Trạng thái kèm icon hoặc chữ. `P1`
166. **Tôn trọng giảm chuyển động** — `prefers-reduced-motion` cho pulse, animation. `P2`
167. **Tuỳ chọn cỡ chữ bảng** — 12.5 / 13.5 / 14.5px. `P2`
168. **Đa ngôn ngữ vi/en** — Tách chuỗi, định dạng số và ngày theo locale. `P1`
169. **Múi giờ hiển thị rõ** — Mặc định Asia/Ho_Chi_Minh, có thể đổi. `P2`
170. **Nhãn cho nút icon** — `aria-label` thay vì chỉ tooltip. `P1`

## R. Hiệu năng và realtime

171. **Chỉ báo LIVE** — Hàng mới có hiệu ứng nổi bật 2 giây. `P1`
172. **Không nhảy bảng khi có dữ liệu mới** — Giữ vị trí cuộn, hiện nút "N đơn mới". `P1`
173. **Trạng thái đồng bộ NCC** — Lần cuối, độ trễ, số lỗi liên tiếp. `P0`
174. **Cảnh báo dữ liệu cũ** — "Dữ liệu cũ 45 giây" khi NCC lỗi. `P0`
175. **Tải lười modal và tab** — Giảm thời gian mở trang. `P2`
176. **Cuộn ảo cho hơn 500 dòng** — Giảm DOM. `P1`
177. **Tách `index.html` 190KB** — Chia module / component, dùng chung CSS tokens. `P1`
178. **Giao diện lạc quan** — Bật/tắt cập nhật ngay, hoàn lại khi lỗi. `P1`
179. **Hiện thời gian phản hồi chậm** — Thao tác trên 2 giây có chỉ báo tiến trình. `P2`
180. **Trang sức khoẻ hệ thống** — DB, NCC, cổng thanh toán, tác vụ nền. `P1`

## S. Báo cáo và xuất dữ liệu

181. **Báo cáo lãi lỗ** — Theo ngày / tuần / tháng, theo sản phẩm, theo khách. `P0`
182. **Xuất CSV theo cột đang hiển thị** — Giữ BOM UTF-8; tên file có khoảng ngày. `P1`
183. **Xuất Excel có định dạng** — Tiêu đề, định dạng tiền, ngày. `P2`
184. **Gửi báo cáo tự động** — Hằng ngày qua Telegram hoặc email. `P2`
185. **Báo cáo công nợ đại lý** — Số dư, hạn mức, đơn chưa thanh toán. `P1`
186. **Báo cáo biến động giá NCC** — Theo sản phẩm, theo thời gian. `P2`
187. **Khách quay lại** — Tỉ lệ mua lần hai theo tuần. `P2`
188. **Đối soát tháng với ví NCC** — Nạp − đã tiêu = số dư. `P0`
189. **In hoặc PDF đơn hàng** — Khi khách yêu cầu chứng từ. `P2`
190. **Hiệu suất nhân viên hỗ trợ** — Số vé, thời gian xử lý. `P2`

## T. Trang bán hàng cho khách

191. **Thẻ sản phẩm tên riêng** — Tên, mô tả, trạng thái Còn / Sắp hết / Hết; không lộ số tồn chính xác. `P0`
192. **Khoá giá lúc bấm mua** — Báo rõ nếu giá đổi trước khi thanh toán. `P0`
193. **Thanh toán một màn** — Chọn số lượng, ví hoặc QR, đếm ngược, trạng thái realtime. `P0`
194. **Trang đơn bằng token dài** — Tài khoản có nút copy và nhắc lưu lại. `P0`
195. **Thông báo lỗi thân thiện** — Không để lộ nhà cung cấp hay chi tiết kỹ thuật. `P0`
196. **Tra cứu đơn** — Bằng mã đơn kèm SĐT hoặc email. `P1`
197. **Nút "Mua lại" ở lịch sử** — Một chạm mua lại cùng sản phẩm. `P2`
198. **Đánh giá và báo lỗi sau mua** — Báo lỗi tạo thẳng vé bảo hành. `P2`
199. **"Báo khi có hàng"** — Cho sản phẩm tạm hết hoặc tạm dừng. `P1`
200. **Social dock không che nút thanh toán** — Giữ Zalo / Telegram / Gọi, ẩn ở bước thanh toán. `P2`

## 6. Tổng kết

Tổng: 200 case. P0: 70, P1: 78, P2: 52.
