# 200 đề xuất khắc phục và áp dụng

Mỗi mục đã áp dụng trong bản dựng lại bám sát mockup. Phần cuối ghi việc còn chờ.


## Tỉ lệ và khung (so với mockup)

1. Dùng nguyên CSS mockup, không viết lại bố cục
2. Giữ chiều cao header 52px, nav admin 44px
3. Giữ lưới shop 4 cột, thẻ sản phẩm cao cố định
4. Cột Đơn mua rộng 300px, dính khi cuộn
5. Giữ bán kính bo 8px cho nút, 10px cho thẻ
6. Giữ khoảng cách 14px giữa các khối
7. Cỡ chữ 13px thân, 11px nhãn, không dùng cỡ lạ
8. Bảng dùng hàng cao 41px như mockup
9. Cột số căn phải, số dùng tabular
10. Màn hình 1440 là chuẩn đối chiếu, chụp so từng trang

## Phong cách, bỏ dấu hiệu AI

11. Bỏ gradient nền và bóng đổ nặng
12. Bỏ icon trang trí không mang nghĩa
13. Bỏ emoji trong toàn bộ giao diện
14. Bỏ câu chữ dài dòng, chỉ động từ và 1 đến 2 từ
15. Một màu nhấn duy nhất (đỏ thương hiệu)
16. Màu trạng thái chỉ xanh, vàng, đỏ, xám
17. Bỏ chấm tròn trạng thái, dùng nhãn chữ
18. Bỏ dấu chấm giữa, thay bằng dấu phẩy
19. Bỏ thanh tiến trình ngang ngoài trang admin
20. Bỏ nút ẩn hiện mắt trên tài khoản đã mua

## Trang chủ và cửa hàng

21. Thẻ sản phẩm hiển thị tên, nhóm, giá, tồn
22. Nhãn Hết hàng thay cho chấm
23. Lọc danh mục và sắp xếp bằng dropdown của mockup
24. Ô tìm nhanh, phím / để focus
25. Giá và tồn cập nhật realtime qua SSE
26. Khách chưa đăng nhập vẫn xem được giá
27. Nút mua của khách chuyển thành Đăng nhập để mua
28. Sản phẩm hết hàng làm mờ, không cho chọn
29. Chọn sản phẩm giữ lại sau khi tải lại
30. Banner bảo trì khi tạm ngừng nhận đơn

## Đơn mua

31. Chỉ thanh toán bằng ví
32. Số lượng có nút trừ cộng và giới hạn tối đa
33. Hiện số dư và tổng, thiếu tiền hiện Nạp thêm
34. Khóa nút khi đang gửi, chống bấm đúp
35. Mã client_ref để mua không bị nhân đôi
36. Báo lỗi ngay dưới nút, không bật hộp thoại
37. Sau khi mua hiện tài khoản đầy đủ
38. Nút Sao chép hết và Tải .txt
39. Đơn giao thiếu hiện phần đã nhận và phần hoàn
40. Đơn đang giao tự cập nhật bằng truy vấn nhẹ

## Nạp ví

41. Mã VietQR thật theo ngân hàng cấu hình
42. Chỉ nạp ví, không dùng QR để mua
43. Nút số tiền nhanh 20k đến 1tr, hiện % thưởng
44. Hiện số thực nhận trước khi tạo mã
45. Đếm ngược hết hạn mã
46. Tự kiểm tra trạng thái mỗi 3 giây
47. Nội dung chuyển khoản sao chép một chạm
48. Hết hạn thì tạo lại, không sửa mã cũ
49. Nạp tối thiểu và tối đa theo cấu hình
50. Cộng ví đúng một lần khi webhook lặp

## Đăng nhập và tài khoản

51. Modal đăng nhập và đăng ký dùng chung
52. Đăng ký đại lý có ô số điện thoại
53. Lỗi hiện theo ô, không xóa dữ liệu nhập
54. Enter để gửi, Esc để đóng
55. Chỉ hai nhóm: Khách lẻ và Đại lý
56. Đại lý chờ duyệt thấy trạng thái rõ
57. Đăng xuất xóa trạng thái phiên và dữ liệu admin
58. Ẩn mục Quản trị với người không phải admin
59. Chặn vào #admin bằng liên kết khi không có quyền
60. Đổi mật khẩu mặc định admin ngay lần đầu

## Lịch sử mua

61. Ba tab: Đơn, Nạp, API
62. Lọc theo trạng thái và tìm theo mã
63. Cột Kênh Web hoặc API thay cho Thanh toán
64. Chi tiết đơn hiện tài khoản và mã bảo hành
65. Mua lại một chạm
66. Gửi yêu cầu bảo hành từ chi tiết đơn
67. Bảo hành hiện hạn còn lại theo ngày
68. Tải lại danh sách khi có sự kiện me
69. Trạng thái rỗng ngắn gọn
70. Phân trang cố định 20 dòng

## Trang đại lý và API

71. Hiện khóa API bằng ô code, sao chép một chạm
72. Tạo khóa mới, xóa khóa có xác nhận
73. Giá đại lý không bao giờ cao hơn giá lẻ
74. Giới hạn lượt gọi hiện rõ
75. Ví dụ gọi API ngắn, có sao chép
76. Yêu cầu làm đại lý có duyệt tay hoặc tự động
77. Khóa chỉ hiện đủ một lần khi tạo
78. Lỗi API trả mã ổn định
79. Lịch sử gọi API tách tab
80. Ẩn hoàn toàn thông tin nhà cung cấp

## Ẩn nguồn cung cấp

81. Khách không thấy tên NCC ở bất kỳ phản hồi nào
82. Mã hàng nội bộ không lộ ra shop API
83. Lỗi từ NCC được dịch thành thông báo chung
84. Giá vốn không có trong dữ liệu công khai
85. Nhật ký chỉ admin đọc được
86. Khóa API NCC được che, chỉ ghi mới
87. Chuỗi nguồn chỉ hiện trong admin
88. Nguồn dự phòng chuyển tự động, khách không biết
89. Tên hiển thị sản phẩm do admin đặt
90. Tệp tĩnh không chứa địa chỉ NCC

## Tổng quan admin

91. Bốn thẻ: Doanh thu, Lãi gộp, Đơn, Ví NCC
92. Biểu đồ doanh thu và lãi theo khoảng chọn
93. Danh sách Cần xử lý có điều hướng thẳng
94. Bảng Đơn gần đây lọc theo trạng thái
95. Bộ chọn khoảng ngày có mốc nhanh
96. Số liệu lấy từ máy chủ, không tính ở trình duyệt
97. Ví NCC hiện số ngày còn đủ dùng
98. Huy hiệu số trên tab chỉ khi có việc
99. Làm mới tự động khi có sự kiện admin
100. Tải riêng từng tab khi mở lần đầu

## Đơn hàng admin

101. Lọc và phân trang phía máy chủ
102. Lọc theo khách, kênh, giao hàng, sắp xếp
103. Chọn nhiều dòng, thanh thao tác hàng loạt
104. Xuất CSV theo bộ lọc
105. Chi tiết đơn có các phần nguồn và dòng thời gian
106. Thử lại đơn lỗi một chạm
107. Hoàn tiền có xác nhận
108. Cột Lãi có màu theo dấu
109. Chip lọc đang áp dụng, bỏ từng chip
110. Tổng tiền cuối bảng

## Sản phẩm nhiều nguồn

111. Bảng nguồn theo ưu tiên, bật tắt từng nguồn
112. Gộp và tách nguồn từ ngăn kéo
113. Đồng bộ từng nhà cung cấp riêng
114. Sản phẩm mới chờ duyệt trước khi hiện
115. Ẩn hiện hàng loạt
116. Hết nguồn hiện nhãn riêng
117. Giá vốn đổi hiện mũi tên và mức chênh
118. Sửa tên, danh mục, bảo hành, tối đa mỗi đơn
119. Lưu cả quy tắc giá riêng của sản phẩm
120. Biên lợi nhuận hiện cạnh giá

## Giá và lợi nhuận

121. Lãi lẻ và lãi đại lý tách riêng
122. Làm tròn: gần nhất, lên, xuống, đuôi 9
123. Bước làm tròn 100 đến 10.000
124. Lãi tối thiểu luôn được đảm bảo
125. Lãi theo danh mục ghi đè lãi chung
126. Giá sản phẩm cố định hoặc lãi riêng
127. Ô thử giá hiện từng bước tính
128. So sánh bốn kiểu làm tròn cùng lúc
129. Xem trước tác động trước khi lưu
130. Công thức phía trình duyệt khớp pricing.py

## Nhà cung cấp

131. Thẻ NCC: ví, độ trễ, mã hàng, đồng bộ
132. Thêm, sửa, tắt, xóa có xác nhận
133. Xóa NCC có đơn thì chỉ tắt
134. Chọn nguồn: theo ưu tiên hoặc rẻ nhất
135. Cảnh báo ví thấp theo ngưỡng riêng
136. Màn Mã hàng gắn thủ công vào sản phẩm
137. Loại NCC lấy từ danh sách máy chủ
138. API key chỉ ghi, để trống giữ nguyên
139. Trạng thái NCC bằng nhãn chữ
140. Dễ thêm loại NCC mới, không đổi giao diện

## Thanh toán và ngân hàng

141. Giữ SePay, Casso, VCB, IMAP, dịch vụ ngoài
142. Webhook hiện sẵn, sao chép một chạm
143. Token và mật khẩu chỉ ghi
144. Xem trước QR theo ngân hàng đang nhập
145. Nút Kiểm tra từng cổng thật
146. Bắt lưu trước khi kiểm tra
147. Hết hạn mã nạp chỉnh theo giây
148. Bật tắt cổng mở đúng nhóm trường
149. Danh sách ngân hàng lấy từ máy chủ
150. Không lộ bí mật khi tải cấu hình

## Khách hàng và giao dịch

151. Bảng khách: nhóm, số dư, đơn, chi tiêu
152. Duyệt đại lý, đổi nhóm, đặt lại mật khẩu, khóa
153. Cộng hoặc trừ ví kèm thưởng, xem trước số sau
154. Hiện mật khẩu mới một lần
155. Giao dịch lọc theo cổng và khớp
156. Khớp tay giao dịch chưa khớp
157. Bỏ qua giao dịch rác
158. Làm mới ngân hàng thủ công
159. Trạng thái trực tuyến theo hoạt động gần nhất
160. Mọi thao tác ghi vào nhật ký

## Bảo hành

161. Hàng chờ vé theo trạng thái
162. Nhận, đổi, từ chối một chạm
163. Hạn xử lý hiện số ngày
164. Liên kết sang đơn gốc
165. Lý do khách ghi hiện đủ
166. Đổi tài khoản lấy từ kho còn hàng
167. Thông báo cho khách khi xong
168. Huy hiệu số vé mới
169. Lọc theo trạng thái
170. Bảo hành hết hạn không nhận vé

## Cấu hình và lưu

171. Thanh lưu hiện khi có thay đổi
172. Đếm mục chưa lưu, dấu sửa ở tab
173. Hủy khôi phục toàn bộ
174. Chỉ gửi phần đã đổi
175. Tải lại sản phẩm và shop sau khi lưu
176. Thông báo số sản phẩm đổi giá
177. Danh mục thêm xóa có kiểm tra còn hàng
178. Thông báo trang chủ có xem trước
179. Chỉ hiện một lần cho mỗi nội dung
180. Nhật ký thao tác trong tab riêng

## Kỹ thuật và ổn định

181. Mọi lỗi mạng có thông báo, không treo
182. Biểu ngữ mất kết nối
183. SSE tự nối lại
184. Đóng modal bằng Esc theo lớp
185. Không có biến toàn cục rò rỉ ở chế độ nghiêm ngặt
186. Phân trang và lọc nặng ở máy chủ
187. Chống bấm đúp ở mọi nút gửi
188. Tải dữ liệu theo tab, không tải thừa
189. Mã tách 6 tệp rõ vai trò
190. Kiểm tra không lỗi console sau mỗi bản dựng

## Di động, trợ năng, kiểm thử

191. Bố cục shop một cột dưới 900px
192. Bảng admin cuộn ngang, giữ cột đầu
193. Vùng chạm tối thiểu 36px
194. Nút icon có aria-label
195. Tương phản chữ đạt chuẩn ở cả hai giao diện
196. Giao diện tối giữ cùng tỉ lệ
197. Phím tắt Ctrl K mở tìm nhanh
198. Chụp ảnh so với mockup mỗi trang
199. Kiểm tra không còn dấu chấm giữa, chấm trạng thái, thanh ngang
200. Thử đủ luồng khách, khách lẻ, đại lý, admin

## Còn chờ

- Thử khóa Nas Nabi thật (chưa có khóa trong môi trường thử)
- Đổi mật khẩu admin mặc định
- Bật HTTPS và đặt token webhook trước khi chạy thật
