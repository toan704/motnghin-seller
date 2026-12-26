# motnghin

Web bán tài khoản số: nhiều nguồn hàng, thanh toán bằng ví, có API để tích hợp.

## Chạy

1. Cài Python 3.10 trở lên.
2. Bấm đúp `start_web.bat` (tự tạo `.env` và cài thư viện).
   - Muốn dùng mục Zalo thì cài thêm Node.js bản LTS (nodejs.org). Lần nối Zalo đầu tiên web tự cài phần còn lại trong `backend/zalo`.
3. Mở http://localhost:8090. Quản trị: http://localhost:8090/#/admin

Tài khoản quản trị lấy từ `.env` (mặc định `admin` / `admin123`, cần đổi; đổi trong web là giữ luôn, quên thì đổi `ADMIN_PASS` rồi mở lại web).

## Đưa mã lên GitHub

Bấm đúp `day_len_github.bat`. Lần đầu có cửa sổ đăng nhập GitHub, chọn đăng nhập bằng trình duyệt. File này không gửi `.env`, thư mục `data/` và cơ sở dữ liệu; nếu lỡ có trong danh sách thì tự dừng. Nên để kho ở chế độ riêng tư.

## Dữ liệu thử

Web không tự nạp dữ liệu thử. Cần thì bấm Tạo dữ liệu thử ở Cấu hình > Nhật ký > Sẵn sàng bán.

- Đăng nhập `thu_tatca` để thấy đủ mọi loại đơn, `thu_nhieudon` để thấy tài khoản có vài trăm đơn. Mật khẩu chung `Test1234!`.
- Bấm Xóa ở cùng chỗ là sạch cả hai bộ, dữ liệu thật giữ nguyên.
- Khách thật không thấy hàng thử. Tài khoản thử không mua được hàng thật nên không tốn tiền ví nguồn.
- Kịch bản cần thử: `ai/rules/TESTPLAN.md`.

## Chạy thật

1. Sửa `.env`: `DEMO_MODE=0`, `ADMIN_PASS`, `PUBLIC_URL` bằng tên miền lúc cài (về sau đổi ở Cấu hình > Cửa hàng > Tên miền, không cần sửa tệp này), `COOKIE_SECURE=1` khi có HTTPS.
2. Vào Cấu hình > Nhật ký > Sẵn sàng bán: bấm Xóa để bán thật (dùng một lần, có bản lưu trong `data/backup`), rồi xử lý hết các dòng ở phần Rà trước khi bán.
3. Quản trị, Sản phẩm, Nguồn, Kết nối: bật Nas Nabi, nhập API key mới (đổi key trong bot nếu key cũ từng lộ). Hàng mới về mục Sản phẩm, Chờ duyệt.
4. Cấu hình, Thanh toán: nhập tài khoản ngân hàng, tạo token webhook, bật cổng dùng (SePay, Casso, Auto Bank VCB, email biến động).
5. Cấu hình, Giá và lãi: đặt lãi khách lẻ, lãi đại lý, cách làm tròn.

## Thêm nguồn hàng mới

1. Tạo `app/integrations/suppliers/ten_moi.py`, viết lớp kế thừa `Supplier` (xem `nasnabi.py` cùng thư mục): `list_products`, `balance`, `create_order` (chống trùng theo `ref`).
2. Khai báo trong `app/integrations/suppliers/__init__.py` (`KINDS`).
3. Khởi động lại, vào Quản trị, Sản phẩm, Nguồn, Thêm.

Sản phẩm trùng tên giữa các nguồn tự gộp thành một sản phẩm nhiều nguồn. Đơn lấy nguồn theo ưu tiên hoặc rẻ nhất (chọn ở Sản phẩm, Nguồn), tự bỏ nguồn hết hàng hoặc không có lãi, không gom đủ số lượng thì hoàn đủ tiền.

## Khi ví nguồn thiếu tiền

Khách vẫn đặt được và thấy Đang chuẩn bị hàng kèm giờ hẹn. Quản trị nhận chuông, email, Telegram ghi rõ cần nạp bao nhiêu vào nguồn nào. Nạp xong, hoặc mở đơn bấm Nhập tài khoản, là giao đủ một lần; quá giờ hẹn (mặc định 120 phút) tự hoàn đủ tiền. Không có đơn giao lẻ. Chỉnh ở Cấu hình, Bán hàng.

## Nguồn canboso

Mỗi bot trên canboso là một người bán với một khóa và một danh sách hàng riêng. Thêm mỗi bot thành một nguồn loại Canboso, dán đúng khóa của bot đó.

## API

Khách tạo khóa ở trang Tài liệu API (`#api`), nơi có tài liệu từng lệnh kèm mẫu gửi và nhận. Địa chỉ `PUBLIC_URL/api/v1`, tiêu đề `Authorization: Bearer <khóa>`.

| Phương thức | Đường dẫn | Mục đích |
|---|---|---|
| GET | /balance | Số dư |
| GET | /products, /products/{id} | Sản phẩm, giá, số lượng còn |
| POST | /orders | Mua `{"product_id","qty","ref","email"}`, cùng `ref` không trừ tiền hai lần |
| GET | /orders, /orders/{mã} | Danh sách đơn, một đơn kèm tài khoản |
| POST | /topups | Tạo mã nạp kèm QR |
| GET | /topups/{mã} | Trạng thái mã nạp |
| GET | /wallet | Biến động ví |

Bật, tắt, giới hạn lượt gọi, thu hồi khóa: Cấu hình > Bán hàng > API.

## Theo dõi nguồn hàng

Kinh doanh > Nguồn hàng: đã nạp, đã mua, còn trong ví, đủ mấy ngày, lãi, khách chọn nguồn nào, tỷ lệ lỗi giao, bảo hành, uy tín, gợi ý nên ưu tiên hay nạp thêm. Bấm ô Còn trong ví để xem tiền nằm ở nguồn nào. Bấm một nguồn để xem số dư theo thời gian, từng lần nạp và mua, sản phẩm, khách, sự cố.
Kinh doanh > Làm việc nhóm: Lịch (ai rảnh, ai bận, họp lúc nào) và Tiền chung (góp, chi, máy tự chia lại). Mỗi người nhận = tiền đã góp + phần của mình trong lãi bán hàng trừ khoản chi.

- Sổ ví tự ghi: mỗi đơn mua là một dòng trừ; số dư ở nguồn tăng ngoài đơn là một lần nạp. Tiền nạp trước khi có sổ hiện thành một khoản, bấm "Ghi lần nạp cũ" để tách theo ngày.
- Uy tín = tỷ lệ giao đủ trừ tỷ lệ bảo hành trong 30 ngày, cùng cách tính với màn Sản phẩm.
- Logo mỗi nguồn tự có theo mã nguồn; bấm vào logo để đổi hình, màu hoặc dùng chữ cái đầu.

## Ảnh hướng dẫn cho khách

Đổi giao diện trang khách xong thì chạy `BASE=http://127.0.0.1:8090 python3 ai/kit/guide_shots.py` trên dữ liệu thử để chụp lại ảnh ở Câu hỏi thường gặp.

## Cấu trúc

```
ai/                        Mọi thứ liên quan AI
  rules/                   DECISIONS.md REGRESSIONS.md HANDOFF.md RULES.md INDEX.md
  kit/                     Bộ kiểm tra giao diện và luồng: lint, sweep, các luồng kiểm thử
  team/                    Chính sách agent và nhật ký đội
  ecc/                     Thư viện ECC tra cứu (không đưa lên git)
backend/
  server.py                Điểm chạy (uvicorn), nạp app.main
  app/
    main.py                Khởi tạo FastAPI, middleware, gắn router, khởi động
    api/                   Đường dẫn web, mỗi file một nhóm chức năng
      deps.py              Phiên, quyền, giới hạn tần suất, đọc dữ liệu gửi lên
      account.py orders.py wallet.py warranty.py public.py pages.py webhooks.py
      admin_*.py           Quản trị: báo cáo, đơn, sản phẩm, nhà cung cấp, khách, ngân hàng, thư, cấu hình, hệ thống
    services/              Nghiệp vụ: catalog, supplier_sync, orders, waitlist, wallet, warranty, analytics, notify, pricing, demo
    core/                  config, database (SQLite), security, events (SSE), errors, text
    integrations/          mailer, suppliers/ (nhà cung cấp), payments/ (cổng nhận tiền, mã QR)
    jobs/                  scheduler (tác vụ nền), seed, sample_data
  scripts/                 reset_admin.py, import_bank.py
  tests/                   pytest
frontend/
  mockup/                  Bản thiết kế gốc: bỏ mockup mới vào đây
  pipeline/                Dựng giao diện từ mockup (build.py, deadjs.js, strip_comments.js)
  static/                  Giao diện chạy thật (css, js theo nhóm core/shell/shop/support/admin, img)
docs/                      Kế hoạch và đề xuất cũ
data/                      Dữ liệu chạy thật (cơ sở dữ liệu, tệp tải lên, sao lưu)
start_web.bat              Chạy nhanh trên Windows
```

## Kiểm thử

```
DATA_DIR=/tmp/thu DEMO_MODE=1 python3 -m uvicorn server:app --app-dir backend --port 8090
python3 ai/kit/gate.py          # sau mỗi lần sửa
python3 ai/kit/gate.py --full   # trước khi giao
```

Kết quả chỉ in chỗ sai. Ảnh từng màn ở `/tmp/user_view`. Kế hoạch và danh sách ca kiểm theo góc người dùng ở `ai/rules/CA_KIEM.md`. Luôn dùng `DATA_DIR` riêng, không thử trên `data/`.

## Vận hành
- Sao lưu: tự động mỗi ngày vào `data/backup` (giữ 7 bản); bấm "Sao lưu ngay" ở Cấu hình, tab Nhật ký.
- Lỗi JS của khách được ghi vào Nhật ký với người làm là `client`.

## HĐQT (làm việc nhóm)

Ba tab: **Phòng chung**, **Công việc** (một bảng gồm công việc, lịch, báo lỗi; bấm ô phía trên để lọc), **Góp và chia**.

- Phòng chung có màn hình máy chủ, nói chuyện bằng mic, danh sách ai đang có mặt và khung trao đổi trên một màn. Không cần cài thêm gì; mic cần mở web bằng https.
- Chủ web bấm Chia sẻ màn hình. Đang mở web bằng địa chỉ localhost trên máy chủ thì bật ngay, còn lại phải bấm Có ở hộp hỏi hiện trên máy chủ. Bấm vào tên một người để cho hoặc thôi cho điều khiển.
- Góp chi, công việc, báo lỗi, lịch họp đều bấm biểu tượng ngay dưới ô chat. Tab Công việc chỉ để xem lại.
- Mở họp bằng nút máy quay trong ô chat; đổi trang hay tải lại vẫn còn trong cuộc họp; người chưa vào thấy LIVE kèm hình xem trước.
- Vào họp: mic, camera, chia sẻ màn hình, mỗi người một ô như Google Meet. Mic và camera cần địa chỉ https (hoặc localhost).
- Ai cũng chia sẻ được màn hình của mình từ máy tính; mọi người xem lưới hoặc bấm phóng to từng màn.
- Mã: `backend/app/services/room/`, `admin/room.js`. Chỉ chụp và điều khiển được khi web chạy trên Windows và máy không khóa màn hình. Cửa sổ mở bằng quyền quản trị viên thì chỉ điều khiển được nếu web cũng chạy bằng quyền đó.
- Báo lỗi lưu ở `data/bao-loi/<số>/mo-ta.md` kèm ảnh. Khi nhờ sửa, chỉ cần nói "đọc data/bao-loi".

## Khách đến từ đâu

Liên kết trong thư marketing đi qua `/g/<số đợt>`, web ghi nhớ 90 ngày. Khách tạo tài khoản thì cột Đến từ ở trang Khách hàng ghi Gmail hoặc Tự đến. Bấm chỗ nào trong thư cũng mở web, trừ Hủy nhận thư và liên kết tự gắn tới nơi khác.

## Tiêu chuẩn giao diện mới nhất (26/12)

Rút từ các yêu cầu gần đây, luật đầy đủ ở `ai/rules/DECISIONS.md` D-258 đến D-283.

- Ít tab, ít chữ: gom việc cùng loại vào một màn; tiêu đề cột một hai chữ; không câu dặn dò; lỗi vài chữ, câu đủ để ở chú thích.
- Ô chọn là khung chữ nhật viền xám; khi chọn chỉ đổi nền nhạt và màu chữ, không viền cam. Ô chỉ số có màu sẵn, bấm không đổi nền.
- Màu theo nghĩa: xanh lá là tốt hoặc tiền vào, đỏ là lỗi, xóa, tắt, vàng là cần để ý, xanh dương là thông tin, cam chỉ cho nút chính và mục đang chọn. Có lỗi thì cả dòng chữ đỏ.
- Dải tab, dải lọc phải vuốt, kéo, lăn được tới mục cuối. Chữ không gãy giữa từ, không dấu ba chấm, không đè nút.
- Ô soạn tin hai tầng, tệp chờ gửi bấm xem trước được. Bảng dài có thanh cuộn dọc. Không có ảnh thì dùng hình mặc định của Google.
- Một con số chỉ hiện ở một chỗ. Màn nào để ghi, màn nào để xem thì tách rõ.
- Đổi là thấy ngay, không cần F5. Việc nguy hiểm (gửi lại, xóa, điều khiển máy) luôn hỏi một lần và có bản lưu nếu xóa.
- Trước khi giao: test, lint, máy quét, rồi mở ảnh ở 1440, 820, 390, 320.

## Phong cách giao diện

Bản đầy đủ và duy nhất: `ai/rules/GU.md`. Tóm tắt:

- Nền trắng, chữ mảnh, nội dung bắt đầu ở mép trái. Cam chỉ dành cho nút và mục đang chọn.
- Mỗi loại số một màu trên mọi trang: doanh thu xanh dương, lãi xanh lá, đơn tím, khách xanh ngọc, ví vàng đậm.
- Chi tiết đơn, khách, nguồn mở bằng popup gọn, bảng cuộn bên trong. Trang chia nhóm bằng đường kẻ, ít khung bo.
- So sánh bằng đường biến động, không dùng thanh ngang.
- Điện thoại dùng chung một lề cho nút, chữ và đường kẻ. Lọc xong giữ nguyên chỗ đang xem.

## Quy ước giao diện (để code về sau đồng bộ)

Giao diện tĩnh được sinh bởi `frontend/pipeline/build.py` từ `frontend/mockup` và `extra.css`; các file JS viết tay trong `frontend/static/js/<nhóm>/` không bị ghi đè. Mọi thành phần lặp lại dùng chung một bộ, không tự viết riêng cho từng màn hình.

- **Thang chiều cao điều khiển**: `--h-ctrl` (32px máy tính, 36px điện thoại) cho nút, ô nhập, combobox, bộ chọn ngày; `--h-ctrl-sm` (28px, 32px điện thoại) cho nút nhỏ trong dòng bảng. Không đặt chiều cao cứng ở chỗ khác.
- **Cỡ chữ**: 12, 13, 14, 15, 17. Bước build tự làm tròn các cỡ lẻ.
- **Nút đóng, xóa**: `kit.close(fn)`, `kit.del(fn)` trong `core/kit.js`. Một icon, một màu cho mọi chỗ.
- **Thanh tìm kiếm và lọc của bảng**: `kit.tbar(id)` + `kit.tbarInit(...)`; đọc trạng thái bằng `kit.tstate(id)`, đếm bằng `kit.tcount`.
- **Bộ chọn khoảng ngày**: `kit.drp(id, onChange)`; giá trị `kit.drpVal(id)` trả `{from,to}` hoặc `null` (mọi lúc), lọc bằng `kit.inRange(ts, rg)`. Bảng admin dùng `tmMount/tmFilter`, bên trong cũng là bộ này. Bộ chọn của đầu trang admin (`pickRange`) có cùng các mốc.
- **Combobox**: `ddInit/ddRender`. Danh sách luôn nổi ra ngoài popup (`core/layers.js`), không bị cắt.
- **Popup**: khóa cuộn nền khi mở (`body.has-modal`), kích thước cố định, căn giữa kể cả mobile.
- **Tooltip**: thuộc tính `data-tip`, vẽ bằng lớp nổi trong `core/layers.js`.
- **Hướng dẫn sản phẩm**: bài viết, ảnh, video, tệp, liên kết trong trang sửa sản phẩm (`catalog/editor_guide.js`, `services/content.py`); tệp tối đa 100 MB, để ngoài thư mục công khai, có thể khóa cho người đã mua.
- **Soi giao diện**: `ai/kit/tidy_check.py` (chữ bị cắt, đậm, phông, cỡ, icon), `ai/kit/opaque_check.py` (phần dính trong suốt khi cuộn).
- **Tài liệu API**: Swagger UI bản gốc ở `static/vendor/swagger`, mô tả lệnh trong `shop/apidoc.js` (hàm `spec`), khớp với `api/partner.py` nhờ `test_apidoc.py`.
- **Video hướng dẫn quản trị**: bấm tiêu đề màn là mở video của màn đó (`admin/help.js`, `api/admin_help.py`, tệp ở `backend/app/help`), chỉ quản trị xem được. Tổng quan và Hỗ trợ: bấm lại mục đang chọn ở thanh bên. Kiểm bằng `ai/kit/help_check.py`.
- **Khung focus**: không viền đen mặc định; chỉ bàn phím mới thấy vòng nhạt.
- **Menu mobile**: trạng thái nằm ở `RAIL_OPEN`, đổi qua `railToggle()`; chưa đăng nhập thì giao diện tối và ngôn ngữ nằm ngoài thanh trên.

## Thanh toán và nạp tiền

- Chỉ có Vietcombank tự động (đọc giao dịch) và webhook có token. Tạo mã QR rồi đóng popup **không** hủy giao dịch; mã chỉ hết hạn theo `expire_sec`. Trạng thái nạp: `pending`, `paid`, `expired`.
- Nhập cấu hình ngân hàng từ dự án tham chiếu: `python scripts/import_bank.py`.
- Mã QR tự dựng cục bộ (chuẩn VietQR/NAPAS 247, thư viện `qrcode`), trả về dạng `data:image/svg+xml`, không gọi dịch vụ ngoài.

## Lượt đã bán

Mỗi sản phẩm chọn `real` (theo đơn thật) hoặc `sim` (tăng dần mỗi ngày, có nhịp đều, cuối tuần, bùng nổ; không bao giờ giảm; đơn thật vẫn cộng thêm). Chỉ hiện trong popup sản phẩm.

## Nhật ký và thông báo Telegram

- Nhật ký thao tác giữ theo số ngày đã chọn (Cấu hình, Nhật ký; mặc định 30 ngày, 0 là mãi mãi). Tự xóa mục cũ mỗi giờ.
- Sự kiện bot: `order`, `fail`, `supplier`, `stock`, `cost`, `topup`, `expired` (mã nạp hết hạn), `newuser`, `security` (admin đăng nhập, đăng nhập thay, đặt lại mật khẩu, chỉnh ví), `bank` (lỗi đọc giao dịch). Thêm sự kiện mới: gọi `notify("tên", nội dung)` từ `app/services/notify.py`, thêm khóa vào `DEFAULT_SETTINGS["telegram"]["events"]` trong `app/core/database.py` và vào danh sách `evs` trong `paneTg` (`frontend/static/js/admin/settings.js`).

## Tài khoản khách

Admin xem được mật khẩu do khách đặt (lưu mã hóa bằng khóa riêng `data/.pwkey`, chỉ cho tài khoản tạo hoặc đổi mật khẩu từ phiên bản này). Khách cũ hiện "Chưa lưu, đặt lại để xem". Nhóm giá của khách chỉnh ở Cấu hình, Giá, Theo nhóm khách.
