# DECISIONS: so quyet dinh cua chu du an

AI doc file nay dau moi phien. Moi quy tac chu du an chot duoc ghi mot dong, kem cach kiem tra tu dong. Khong xoa dong cu; muon doi thi them dong "THAY THE D-xx".

| ID | Quy tac | Ly do / ngay | Kiem tra tu dong |
|---|---|---|---|
| D-001 | Hover/focus/chạm không bao giờ có viền đen hoặc đỏ | chu du an ghet | lint: no-state-border-black-red; sweep: states |
| D-002 | Moi control cung chieu cao (token --h-ctrl) | nut Them lech o nhap | lint: no-hardcoded-control-height; sweep: heights |
| D-003 | Khong dung giao dien mac dinh cua trinh duyet (title, alert, picker) | dong bo phong cach toast | lint: no-native-title/dialog/picker |
| D-004 | Animation luon chay, ke ca khi he dieu hanh tat | chu du an yeu cau | lint: no-reduced-motion-opt-out |
| D-005 | Tab chuyen khong nay (bounce), 180ms | cam giac nang | lint: no-bounce-easing; sweep: timing |
| D-006 | Ve ngay tu du lieu co san, tai moi o nen | tre khi bam | sweep: timing |
| D-007 | Cung loai thanh phan phai dung chung hieu ung va component | sua mot noi, noi khac van sai | lint + kit |
| D-008 | Ẩn nhà cung cấp/API khỏi khách; hỗ trợ nhiều nhà cung cấp, lãi theo % | yêu cầu nền tảng | xem xét khi review |
| D-009 | Mua chỉ bằng ví; nạp tiền bằng chuyển khoản QR | yêu cầu nền tảng | xem xét |
| D-010 | Thương hiệu "motnghin", giọng thương mại, chữ tối thiểu, icon + 1–2 chữ, vi/en | chủ dự án | xem xét |
| D-011 | Không emoji, chấm trạng thái, dấu chấm giữa, thanh tiến trình, nút hiện/ẩn mật khẩu, avatar chữ cái | chủ dự án | lint: no-emoji, no-middot |
| D-012 | Hover của nút Quản trị giống nút dark mode/ngôn ngữ: nền trắng, viền xám; chỉ chữ và icon mang màu tag đỏ hồng | 2026-12-07 | sweep: states |
| D-013 | Trạng thái chọn (ví dụ preset nạp tiền) là nền cam nhạt, không viền đậm | chủ dự án | xem xét |
| D-014 | Bảng lấp đầy chiều cao, cuộn bên trong, không thanh cuộn hiển thị; khách chưa đăng nhập không có sidebar | chủ dự án | sweep: scrollbar |
| D-015 | Popup lớn, căn giữa kể cả mobile, không tự focus ô số lượng | chủ dự án | sweep: modals |
| D-016 | Một bộ chọn khoảng ngày kiểu admin dùng chung toàn nơi | chủ dự án | lint: no-native-picker |
| D-017 | Chỉ báo trượt dùng chung cho mọi nhóm tab (slide.js GROUPS); trượt 180ms, không nảy; có hiệu ứng ở sidebar | chủ dự án 2026-12-07 | sweep: timing |
| D-018 | Splash đúng số giây đã đặt (thập phân), đã gồm phần mờ dần; tuỳ chọn khi tải lại, đăng nhập, vào admin | chủ dự án | đo thủ công (t104–t106) |
| D-019 | Vẽ ngay từ dữ liệu có sẵn rồi tải mới ở nền (ux.js khối SWR) | 2026-12-07 | sweep: timing |
| D-020 | Lịch sử đơn có icon "Xem đơn" cạnh "Mua lại" | 2026-12-07 | xem xét |
| D-021 | Mọi công cụ dùng kiểu toast/giao diện của app, không giao diện mặc định trình duyệt (ĐÃ XONG 2026-12-07: data-tip, bộ chọn ngày giờ kit.dtp, ô số ẩn nút tăng giảm) | 2026-12-07 | lint: no-native-title, no-native-picker |
| D-022 | File static/js/app.js, index.html, app.css do build sinh ra (`python3 frontend/pipeline/build.py`); sửa nguồn rồi build | kỹ thuật | quy trình |
| D-023 | Nội dung chuyển khoản có tên khách: NAP + tên (tối đa 12 ký tự, chỉ chữ số) + 6 ký tự ngẫu nhiên, ≤ 21 ký tự; khớp bằng chuỗi chứa mã | 2026-12-07 | thử webhook: NAPADMINxxxxxx khớp, thành paid |
| D-024 | Webhook nhận SePay/Casso (id, transferAmount, description, transferType=out bị bỏ); payload không đọc được trả 400 và ghi audit, không bỏ im lặng | audit logic | thử webhook (4 ca) |
| D-025 | Khớp giao dịch và hoàn tiền phải nguyên tử (claim bằng UPDATE có điều kiện, kiểm rowcount); không hoàn đơn đang xử lý | audit logic | thử đồng thời |
| D-026 | Khách không bao giờ thấy chữ "nhà cung cấp" trong lỗi đơn | D-008 | grep app/services |
| D-027 | Cài đặt lưu từ giao diện phải giữ nguyên mọi trường server (mode, min_profit, on_cost_up) | audit logic | test vòng cfgFromServer/cfgToServer |
| D-028 | Mọi bảng admin lớn: vẽ tối đa 100 dòng + "Xem thêm", gõ tìm có debounce | audit hiệu năng | đo tab Khách |
| D-029 | Tab/chip cuộn ngang: mờ mép, tự cuộn mục đang chọn vào giữa; lưới 2 cột về 1 cột dưới 480px; vùng chạm ≥ 32px trên mobile | audit UI | sweep: clip |
| D-030 | Bảng thông tin (.kv) không cắt nhãn; giá trị dài tự xuống dòng | 2026-12-07 | sweep: clip |
| D-031 | Popup/drawer canh giữa ở MỌI độ rộng ≤900px (điện thoại và tablet dọc); tablet không bao giờ là bottom sheet | tablet báo lỗi 2026-12-07 | sweep: modal-center ở 768x1024 |
| D-032 | Sweep bắt buộc đo 5 khung: pc 1280, tablet dọc 768, tablet ngang 1024, mobile 390 (thêm biên 600/601, 900/901 khi sửa breakpoint) | tablet bị sót | ai/kit/sweep.json viewports |

## D-033 Kịch bản bán (ops) và rủi ro bảo hành (risk)
- Khách không bao giờ thấy chữ nhà cung cấp, API, ví nhập hàng. Mọi chặn/hoàn dùng câu chung có thể sửa ở Cấu hình, Kịch bản bán.
- Số hiển thị mặc định theo ví: min(tồn, số ví từng nhà cung cấp mua nổi, bỏ nguồn lỗi và nguồn vốn không có lãi). Mua vượt thì chặn trước khi trừ ví khách (mã busy), hoặc giao phần có thể và hoàn phần còn lại.
- Không bao giờ bán lỗ: nguồn vốn >= giá bán bị bỏ qua cả khi hiển thị lẫn khi giao.
- Báo chủ shop (Telegram, email) có chống lặp; khách chờ hàng nhận đúng một email khi mua đủ số lượng.
- Tab Rủi ro: tỷ lệ bảo hành theo sản phẩm, nguồn, khách trong kỳ; hành động ẩn sản phẩm, tạm dừng nguồn, khoá bảo hành khách, khoá tài khoản; tự động chỉ khi bật.
Kiểm tra: sweep trang admin-risk, admin-ops; test API chặn mua vượt ví (409 busy, ví khách không đổi).

## D-034 Bảo hành: trạng thái trên bảng, trò chuyện trong phiên, bảo hành theo sản phẩm
- Bảng Lịch sử mua có cột Bảo hành (Còn N ngày, Đang chờ shop, Shop đã phản hồi, Bị từ chối, Đã đổi mới, Đã hoàn ví, Hết hạn, Không bảo hành). Server tính ở /api/orders (war_info).
- Form bảo hành: Đổi sản phẩm mới đứng trước và là mặc định, Hoàn tiền vào ví đứng sau. Nút bảo hành dùng icon shield, không dùng icon xoay vòng.
- Mỗi sản phẩm có thời hạn bảo hành riêng (Không bảo hành, 3 ngày đến 1 năm) trong khung sản phẩm. Không bảo hành thì không có nút.
- Mỗi yêu cầu là một phiên trò chuyện (claim_msgs). Khách và admin nhắn qua lại khi phiên còn mở; duyệt hoặc từ chối thì đóng. Từ chối bắt buộc có lý do.
## D-035 Tab Kinh doanh thay Dòng tiền và Rủi ro
- Một tab, sáu mục: Tổng quan (đề xuất), Sản phẩm, Nguồn, Khách, Dòng tiền, Quy tắc. Chỉ số dạng bảng.
- Lãi sau thưởng = lãi bán trừ b/(1+b), b là thưởng nạp trung bình thực tế. Hoà vốn thưởng 20% là lãi 16,7%.
- Nút một chạm: Áp giá đủ lãi, Ẩn, Tạm dừng nguồn, Khoá bảo hành.
Kiểm tra: sweep 368/368 gồm admin-biz và 5 mục; test API chat, từ chối thiếu lý do, phiên đóng.

## D-036 Thông báo gộp một chỗ
Cấu hình thông báo nằm ở tab "Thông báo": Telegram, Google/Gmail, sự kiện (telegram.events, mail.owner_events, mail.events). Không còn ops.own_tg/own_mail/own_to/wait_mail. Kiểm tra: sweep admin-notify.

## D-037 Kinh doanh theo cùng phong cách các trang admin
KPI row + dropdown chế độ xem (bizView) + bộ chọn khoảng ngày chung ("Mọi lúc" điều khiển mọi số). Quy tắc rủi ro là popup (bizRules, #modalBizRule), không phải tab. Số liệu lấy từ sv.order_stats như Tổng quan/Sản phẩm/Khách hàng. Kiểm tra: sweep admin-biz-*, modal biz-rules; /tmp/bc2.py.

## D-038 Popup bảo hành chung
Một popup (warHub/warOpen/warAdm) cho khách và admin, chọn đơn bên trong, chat, đóng phiên thì tắt nút. Chưa xem: đếm trên huy hiệu, tiêu đề tab, âm báo mỗi lần đăng nhập/tải lại. Kiểm tra: modal bao-hanh-khach, bao-hanh-admin; ai/kit/war_flow.py.

## D-039 Lịch sử nạp tiền có số dư trước/sau
Tab ví (wallet.js) hiển thị số dư trước và sau từ wallet_tx.balance_after. Dữ liệu demo phải khớp: Nạp+Thưởng±Điều chỉnh = Doanh thu + Dư ví (/tmp/data_check.py).

## D-040 Kinh doanh: chỉ số mở rộng, một nguồn số liệu
Kinh doanh có 8 góc nhìn trong một dropdown (Xu hướng, Sản phẩm, Nguồn, Khách, Thưởng nạp, Sự cố, Mô phỏng giá, Dòng tiền), 6 KPI có so kỳ trước, dải tóm tắt trên bảng, biểu đồ xu hướng (cột doanh thu, đường lợi nhuận, rê chuột xem kỳ). Mọi số lấy từ order_stats/part_rows/wallet_tx nên khớp Tổng quan, Sản phẩm, Khách hàng, Dòng tiền. Không tab, không thanh tiến trình. Mobile: bảng thành thẻ nhờ data-l trên td. Kiểm tra: `ai/kit/biz_consistency.py` (đổi cổng B), sweep admin-biz-*.

## D-040 Không dùng nhãn VietQR, QR vẽ cục bộ
Không còn chữ/logo VietQR ở chân trang, thẻ nạp tiền, hướng dẫn. Mã QR chuyển khoản tự dựng (app/integrations/payments/payment_client.build_qr_payload chuẩn EMVCo/NAPAS 247 có CRC16, qr_data_uri dùng thư viện qrcode xuất SVG nền trắng, không logo, không gọi dịch vụ ngoài; qrcode nằm trong requirements.txt). Xem trước QR ở Cấu hình lấy từ /api/admin/bank-qr. Kiểm tra: grep -ri vietqr static → 0; pytest test_qr_payload_is_valid_vietqr.
## D-041 Loại giao dịch ví nhận ra ngay
Mọi bảng biến động ví dùng walKind (biểu tượng + nhãn màu theo loại), walAmt (có dấu, đậm, nạp màu xanh), số dư trước (mờ) và sau (đậm). Trang Nạp tiền cũng có số dư trước/sau. Admin drawer khách dùng chung bộ này.
## D-042 Chip danh mục cửa hàng: chip đang chọn màu mực, không gạch chân, viền focus trung tính.
## D-043 Hỗ trợ là một trang, mọi hoàn tiền/đổi mới chỉ đi qua phiếu
Popup bảo hành (warHub/warAdm) thay bằng trang "Hỗ trợ" (khách: nav; admin: sidebar), danh sách trái + chat phải, dưới 900px là danh sách rồi cuộc trò chuyện. Khách chọn đơn ngay trong trang, đơn không đủ điều kiện hiện lý do. Chat có ảnh/tệp (<=5MB, whitelist đuôi và magic byte, tên lưu ngẫu nhiên, chỉ chủ phiếu và admin tải), dán Ctrl+V, kéo thả, trả lời trích dẫn, giờ và đã đọc. Khách hủy phiếu đang chờ (cooldown 5 phút). Chuông cạnh nút tối/sáng, âm báo luôn bật (không có công tắc), phát khi vào trang nếu còn tin chưa đọc và phát lại ở lần chạm đầu nếu trình duyệt chặn autoplay.
Hành động của admin: Đổi mới, Hoàn toàn bộ, Hoàn một phần, Xong, Từ chối (có lý do). Hoàn một phần: nhập gói (ngày), ngày khách đã dùng, % hoặc số tiền, liên động nhau; hoàn = giá bán x ngày thiếu / tổng ngày, sửa tay được, có dòng xem trước. Dùng admin_refund nên ghi wallet_tx kind refund, orders.refund tăng, đơn vẫn Đã giao, doanh thu = tổng - hoàn nên Kinh doanh, dòng tiền khớp.
Đã gỡ endpoint POST /api/admin/orders/{code}/refund, nút Hoàn tiền ở drawer và menu đơn. Đơn chỉ còn trạng thái hỗ trợ và liên kết "Mở hỗ trợ"; đơn chưa có phiếu có "Tạo phiếu hỗ trợ" (POST /api/admin/warranty), admin xử lý trong trang Hỗ trợ.

## D-044 Trau chuốt ví, chip, FAQ
Bảng ví: loại giao dịch là chip có icon và màu riêng, số tiền có dấu, số dư trước mờ và số dư sau đậm; trang Nạp tiền cũng có số dư trước/sau. Chip danh mục: chip đang chọn màu mực, không gạch chân. Ô số tiền nạp căn giữa dọc. FAQ hướng dẫn gửi yêu cầu qua trang Hỗ trợ. Không còn chữ VietQR trong mã nguồn. Kiểm tra: sweep (đã có kiểm tra rớt dòng và đè nhau), grep -ri vietqr.

## D-045 Dọn mã dùng chung và token chiều cao
- Chiều cao control cứng (px) được build đổi sang thang token: `--h-ctrl-xs` 18, `--h-ctrl-sm` 28, `--h-ctrl` 32, `--h-ctrl-lg` 36, `--h-ctrl-xl` 40 (mobile: lg 40, xl 44). Bước hậu xử lý: `/home/claude/build/tokens_pass.py` (chạy trong build.py). Lint về 0 cảnh báo; lint bỏ qua `input[type=range]` và nhận override 16px mobile cho ô nhập.
- Easing `--ease-spring` (nảy) bỏ, dùng `--ease-apple`.
- `app.js` (sinh từ mockup) bị cắt các hàm đã được file viết tay định nghĩa lại: `deadjs.js` dùng acorn, giữ hàm được tham chiếu/lấy giá trị lúc nạp, thay hàm bị gán trần bằng `var tên;`. app.js 109 KB giảm còn 70 KB.
- `kit.empty(icon, text, cls, style)` là trạng thái rỗng dùng chung (shop, hỗ trợ); `warranty.js` dùng `pad` toàn cục.
Kiểm tra: lint sạch, sweep không lỗi ngoài kiểm tra vùng chạm tablet/mobile mới thêm (tap>=36px) do nhóm khác phụ trách.

## D-045 Một cơ chế bảng thành thẻ cho admin
Mọi bảng admin tự thành thẻ ở ≤900px nhờ `kit.js` (data-l/t/a/k/f) + CSS AUDIT-ADMIN. Bảng mới chỉ cần nằm trong `#view-admin .tbl-wrap` với `<thead>`; không viết luật theo id. Mã/tiêu đề chính là cột có nhãn bắt đầu "Mã " (nếu có), ngược lại cột đầu có nhãn. Kiểm tra: sweep `admin-bang-thanh-the`.

## D-046 Vùng chạm tối thiểu 32px (tap_min 32)
Điều khiển cảm ứng >=32px; công tắc và hộp chọn dùng cả ô bao làm vùng chạm ([data-tap-ok]). Kiểm tra: sweep `tap>=32px`.

## D-047 Mật khẩu xem lại được (cho admin): mã hóa có xác thực
`auth.seal` dùng nonce riêng + luồng khóa HMAC-SHA256 + thẻ xác thực (tiền tố v2.); bản cũ XOR vẫn đọc được, đổi mật khẩu là chuyển sang bản mới. Vẫn là lưu mật khẩu đảo ngược được: khuyến nghị chủ shop cân nhắc bỏ tính năng "xem mật khẩu" khi vận hành thật (khách thường dùng lại mật khẩu).

## D-048 Đối soát chéo trang
`ai/kit/page_consistency.py`: Tổng quan, Kinh doanh, Đơn hàng, Khách hàng, Dòng tiền khớp sau khi mua và hoàn một phần (mọi lúc, 30 ngày, 1 ngày). `ai/kit/support_security.py`: quyền, rò rỉ nguồn, tệp hỗ trợ, cấu hình rác.

## D-049 Kiểm tra phía khách
`ai/kit/sweep_customer.json` (đăng nhập bằng API một lần, dùng lại cookie cho 4 khung nhìn), `sweep_guest.json` (khách vãng lai + popup đăng nhập/đăng ký), `sup_flow.py` (Hỗ trợ: tạo, đính kèm, dán ảnh, xem ảnh, trả lời, quay lại mobile, chuông + âm báo khi tải lại, hủy), `mkcustomer.py` (đặt mật khẩu test cho khách demo), `guide_shots.py`, `run_all.sh`. Kiểm tra mới trong sweep.py: `sibling-overlap`, `btn-text-clip`, `tap>=32px`, `no-giant-button-or-image`. Vùng chạm tối thiểu 32px (ngưỡng `tap_min` trong cấu hình), cảm ứng dùng token cao hơn kể cả máy tính bảng ngang.
Quy tắc số liệu: bảng lịch sử khách hiện "Thực trả" (tổng trừ hoàn); chi tiết đơn có Tổng, Đã hoàn, Thực trả. Dòng Bảo hành trong chi tiết đơn là thời hạn; dòng Hỗ trợ là trạng thái phiếu.

## D-050 Cấu trúc thư mục
Backend trong `backend/app/` (api, services, core, integrations, jobs), giao diện trong `frontend/`, mọi thứ cho AI trong `ai/`. Điểm chạy là `start_web.bat` (gọi `backend/server.py`). Không viết chú thích trong mã; lý do nằm ở `ai/rules/DECISIONS.md`.

## D-051 Gốc dự án gọn
Thư mục gốc chỉ có `ai/`, `backend/`, `frontend/`, `docs/`, `data/` và file bắt buộc: README.md, CLAUDE.md, .env, .env.example, .gitignore, start_web.bat (cùng `.claude/`, `.git/`). Tài liệu, luật, công cụ và thư viện cho AI vào `ai/`; mockup mới vào `frontend/mockup/`. Kiểm tra: pytest test_root_layout.

## D-052 Không dấu chấm giữa, kể cả trong mockup và sơ đồ bố cục
Chủ dự án "rất ghét" dấu chấm giữa (nhắc lại D-011). Không dùng `·`, `∙`, `⋅` và dấu `•` đơn lẻ ở bất kỳ chữ nào của giao diện. Tên và giá tách bằng xuống dòng; nhiều mục cạnh nhau tách bằng khoảng cách hoặc dấu phẩy. Dãy `•••` che số điện thoại được phép. Kiểm tra: lint `no-middot` (mức error, quét mọi ký tự trên) và pytest `test_no_middot_in_built_ui` (quét `frontend/static`). Mockup viết tay cũng phải sạch trước khi build.

## D-053 Trang khách trên máy tính: câu hỏi thường gặp và chân trang nằm dưới nếp gấp
Khi khách chưa đăng nhập mở trang ở màn hình máy tính (rộng trên 900px), phần Câu hỏi thường gặp và chân trang không được lộ ra; khách cuộn xuống mới thấy. Cách làm: `fold()` trong `frontend/static/js/shop/guest.js` đặt `min-height` cho `#shopGrid` bằng chiều cao khung cuộn trừ phần phía trên lưới (chạy lại khi render, đổi cỡ cửa sổ và đổi cỡ khung). Điện thoại và máy tính bảng để trang cuộn cả khối. Trước khi sửa: 1920x913 lộ 203px, 1920x1080 lộ 370px, 2560x1440 lộ 737px. Kiểm tra: `ai/kit/guest_fold.py` (6 cỡ màn hình, phần lộ phải bằng 0px), nằm trong `run_all.sh`.

## D-054 Trang chủ khách: danh mục là nền tảng, khung giữa rộng tối đa 1240px
Khách chưa đăng nhập thấy lưới ô nền tảng (Gemini, ChatGPT, Claude, CapCut, Canva, Adobe CC, Spotify, Netflix, YouTube, Microsoft 365, Grammarly, Quizlet, Duolingo) thay cho hàng nút Tất cả, AI, Thiết kế và Video. Không có thanh trái cho khách. Bấm ô để lọc các gói, bấm lại để bỏ chọn; mặc định hiện mọi gói. Nền tảng suy ra từ tên sản phẩm (`frontend/static/js/shop/platform.js`, logo thật từ simple-icons); tên chưa biết lấy chữ đầu của tên và dùng ảnh sản phẩm hoặc icon túi. Nội dung nằm trong khung giữa rộng tối đa 1240px, cách mép tối thiểu 24px (14px trên điện thoại); header, banner và danh sách cùng khung. Ứng dụng đã đăng nhập giữ nguyên. Kiểm tra: `ai/kit/guest_landing.py`.

## D-055 Sản phẩm khách xem được dạng thẻ hoặc danh sách, chủ shop chọn mặc định
Hai kiểu cùng tồn tại. Cài đặt `shop.view` (`card` hoặc `list`, mặc định `card`) trong Cài đặt, mục Trang chủ khách. Khách tự đổi bằng nút ở thanh tìm kiếm, lựa chọn nhớ trong trình duyệt (`rs_view`) và thắng mặc định của shop. Danh sách dùng cùng token với thẻ: nền `--surface`, viền `--border`, nút Mua màu thương hiệu.

## D-056 Không có khối bán chạy và vừa bán gần đây trên trang khách
Chủ dự án đã bỏ hai khối này. Không thêm lại khi chưa được hỏi. Nếu sau này làm, chỉ dùng đơn thật, không dùng số bán giả lập (`sold_mode = sim`), không hiện danh tính người mua. Kiểm tra: `guest_landing.py` báo lỗi nếu trang khách có khối tên Bán chạy hoặc Vừa bán.

## D-057 Giao diện ô nền tảng: tối đa 2 hàng trên điện thoại, bấm là vào trang nền tảng, thanh tìm kiếm dính đặc
Cửa hàng (cả khách lẫn người đã đăng nhập) dùng cùng giao diện ô nền tảng, hàng nút danh mục cũ bị ẩn. Ô trắng viền mảnh, cách nhau 10px, không cắt viền. Máy tính 7 cột và xuống dòng; điện thoại và máy tính bảng tối đa 2 hàng, nhiều hơn thì vuốt ngang (cột thứ năm ló ra để biết còn nữa). Bấm ô là vào trang riêng của nền tảng: ẩn danh mục, hiện nút Quay lại, logo, tên nền tảng và "N sản phẩm"; nút Back của trình duyệt cũng quay về danh mục (`history.pushState`). Ô danh mục không có trạng thái đang chọn, không khung cam, không hiệu ứng focus (chỉ vòng xám trung tính khi dùng bàn phím); hover chỉ đổi nền và viền xám (không đỏ, không đen). Không có chữ hướng dẫn dưới tiêu đề Danh mục. Tiêu đề khu sản phẩm là "Tất cả sản phẩm" kèm "N sản phẩm" căn phải, không dùng chữ "gói". Thanh tìm kiếm dính có nền đặc, `.shop-main` không có khoảng đệm phía trên nên nội dung cuộn không lộ qua khe trong suốt, và bỏ lớp mờ `::after`. Thẻ sản phẩm ghi chữ "Còn N" thay cho icon hộp. Kiểm tra: `ai/kit/guest_landing.py` và `sweep` (trạng thái hover).

## D-058 Cửa hàng: tone trắng xám (không dùng màu thương hiệu làm nền), căn trái khi đã đăng nhập, biểu tượng sửa được, hiệu ứng mượt, cài đặt gọn
Chủ dự án không thích khung danh mục tô màu cam nhạt và chưa chọn phương án xám nào (ba phương án xám và hai phương án logo xám đều bị từ chối); giữ ô danh mục trắng viền mảnh, không có ô đang chọn, hover xám trung tính. Không tự đổi màu danh mục nếu chưa được chủ dự án chốt. Người đã đăng nhập: nội dung căn trái sát thanh bên (cách 24px), rộng tối đa 1500px; khách vẫn căn giữa 1240px. Không có hiệu ứng thẻ sản phẩm hiện lần lượt (chủ dự án thấy spam); vào trang nền tảng thì cuộn về đầu trang. Biểu tượng sửa được: tên và biểu tượng từng nền tảng ở Cấu hình, Cửa hàng, Danh mục nền tảng (`shop.platforms`, kiểm tra phía máy chủ); biểu tượng riêng từng sản phẩm ở mục sửa sản phẩm (`icon`). Thứ tự ưu tiên của thẻ: biểu tượng sản phẩm, rồi biểu tượng hoặc logo nền tảng, rồi ảnh sản phẩm (chỉ khi nền tảng không có logo), rồi icon túi. Trang Cấu hình, Cửa hàng: các mục dài (Màn hình chào, Danh mục nền tảng, Thông tin doanh nghiệp, Chính sách, Hỏi đáp trang chủ, Dữ liệu mẫu) mặc định thu gọn, một dòng tóm tắt bên phải, bấm để mở (`FOLDS` trong settings.js). Kiểm tra: `ai/kit/guest_landing.py` và pytest `test_shop_platforms_setting`.

## D-059 Không dùng thành phần nền đen trong cửa hàng; chân trang chia hai vùng; chân trang và hỏi đáp cũng hiện khi đã đăng nhập
Chủ dự án ghét tông đen trong giao diện cửa hàng: nút chuyển thẻ/danh sách đang chọn dùng nền xanh nhạt thương hiệu (`--brand-soft`, chữ `--brand`), nhãn "Hết hàng" dùng nền trắng viền mảnh chữ xám; không phần tử nào của cửa hàng có nền tối hơn độ sáng 0.3. Chân trang chia hai vùng: vùng cam (gradient thương hiệu) chứa Cửa hàng, Chính sách, Hướng dẫn; vùng trắng bên dưới chứa logo, tên, mô tả và dòng bản quyền, không để logo cam trên nền cam. Câu hỏi thường gặp và chân trang nằm cuối trang cửa hàng cho cả khách lẫn người đã đăng nhập. Kiểm tra: `ai/kit/guest_landing.py` (nền đen, hai vùng chân trang, đăng nhập có hỏi đáp và chân trang).

## D-060 Đăng ký bằng Gmail, nhãn đăng nhập "Tài khoản", nút "Tiếp tục với Gmail", thanh công cụ gộp, menu điện thoại không tô nền
Đăng ký bắt buộc nhập Gmail (email hợp lệ, kiểm tra cả trình duyệt lẫn máy chủ) và tên đăng nhập chính là Gmail đó; trường nhãn "Gmail", ô điện thoại vẫn không bắt buộc. Đăng nhập chỉ ghi nhãn "Tài khoản" (không ghi "Gmail hoặc tài khoản"), tài khoản cũ dạng tên thường vẫn đăng nhập được. Nút đăng nhập nhanh ghi "Tiếp tục với Gmail", không ghi chữ Google. Thanh công cụ cửa hàng: ô sắp xếp và nút chuyển thẻ/danh sách gộp một khối (một viền, vạch ngăn dọc nhạt), cùng chiều cao `--h-ctrl`, nằm sát nhau bên phải ô tìm kiếm. Menu thả xuống trên điện thoại: mục đang mở không tô nền hay đổi màu, giống các mục khác. Kiểm tra: pytest `_user` (email), `ai/kit/guest_landing.py`.

## D-061 Thông báo trong ứng dụng: chuông có bảng nhỏ, pop-up và âm thanh, trang riêng chỉ mở khi bấm "Xem tất cả", cấu hình theo từng tài khoản
Chủ dự án chốt: mọi sự kiện liên quan đơn hàng, ví, bảo hành, hỗ trợ, khách mới đều tạo thông báo cho đúng người (admin và khách), có pop-up và âm thanh khi đang mở trang web, lọc theo nhóm, và người dùng tự cấu hình trong Cài đặt (bật tắt chung, pop-up, âm thanh, âm lượng, từng nhóm). Chuông ở thanh trên và menu điện thoại là chuông thông báo (không còn trỏ thẳng sang Hỗ trợ). Bấm chuông mở bảng nhỏ, không chuyển trang; chỉ "Xem tất cả" mới sang trang Thông báo. Khi vào trang lần đầu trong phiên, thông báo chưa đọc hiện một pop-up tóm tắt. Mọi thông báo phát sinh qua `services/inbox.py` (`notify()` cho admin, `mailer.fire()` cho khách) nên không sự kiện nào bị bỏ sót. Kiểm tra tự động: `python3 ai/kit/notif_flow.py` (pop-up, âm báo, chuông, lọc nhóm, bấm điều hướng, lưu cài đặt, bảng nằm trọn màn hình 390px) và `test_notifs_flow` trong pytest.

## D-062 Hỗ trợ và Lịch sử mua: tạo yêu cầu bằng cửa sổ pop-up, có các bước xử lý, hiện rõ sản phẩm, bảo hành còn lại, hết hạn thì mất nút hỗ trợ
Tạo yêu cầu hỗ trợ (khách) và tạo phiếu (admin) mở cửa sổ pop-up, không mở trong khung chat. Sau khi gửi, cửa sổ chuyển sang màn hình xác nhận kèm 3 bước (Đã gửi, Shop xử lý, Hoàn tất hoặc Bị từ chối hoặc Đã hủy); cùng thanh bước này nằm đầu mỗi cuộc trò chuyện. Danh sách yêu cầu và danh sách chọn đơn đều ghi tên sản phẩm ở dòng đầu, mã đơn ở dòng thứ hai (không dùng dấu chấm giữa). Bảng "Đơn mua" dùng cột: Thời gian, Mã đơn, Sản phẩm, Thực trả, Tình trạng đơn, Bảo hành còn lại (Còn N ngày kèm ngày hết hạn, Hết hạn, Không bảo hành), Thao tác. Nút hỗ trợ trong cột Thao tác chỉ hiện khi máy chủ cho phép (`claim_gate` rỗng) và bảo hành còn hạn; đang có phiếu mở thì nút sáng màu và mở lại cuộc trò chuyện. Hết hạn bảo hành thì không có nút và không có đơn đó trong danh sách chọn. Id các ô trong biểu mẫu hỗ trợ dùng tiền tố `wk` (`wkKind`, `wkErr`) vì `spKind`, `spErr` đã thuộc cửa sổ nhà cung cấp. Kiểm tra: `sup_flow.py`, `war_flow.py`.

## D-063 Nút chuyển kiểu xem chỉ đổi màu biểu tượng; thông báo do admin đặt chung; Hỗ trợ gọn, nút thao tác sát ô nhập
Bảng Đơn mua: cột tiền đổi tên "Thanh toán", bỏ cột "Tình trạng đơn". Trang Hỗ trợ của khách không có tiêu đề riêng, bảng sát mép, nút "+" cạnh ô tìm kiếm; thẻ đơn dùng biểu tượng túi hàng, tông màu theo loại yêu cầu. Chủ dự án chốt: (1) Nút chuyển thẻ/danh sách: mục đang chọn chỉ có biểu tượng màu cam, không nền cam, có gạch cam trượt mượt; bấm danh mục rồi quay lại cũng có chuyển động mượt. (2) Khách không có cài đặt thông báo, không chip nhóm, không nút đánh dấu đã đọc (tự ghi nhận khi xem). Admin đặt pop-up, âm thanh, âm lượng trong Cấu hình, áp dụng cho mọi tài khoản; chỉ admin có chip nhóm. Chip luôn tự xuống dòng, không cuộn ngang. (3) Hỗ trợ: giao diện gọn, ít chữ; danh sách là bộ lọc dạng danh sách thả và nhóm sản phẩm khi nhiều phiếu, mỗi dòng gồm sản phẩm, tin cuối, tình trạng bằng chữ màu (không viền trái, không nền chip); thanh bước chỉ có nhãn; thẻ đơn riêng với bong bóng tin nhắn; nút thao tác (admin: Đổi mới, Hoàn tiền, Hoàn một phần, Xong, Từ chối; khách: Hủy yêu cầu) nằm ngay trên ô nhập tin. Kiểm tra: `notif_flow.py`, `sup_flow.py`, `war_flow.py`, `guest_landing.py`.


## D-064 Hỗ trợ, thông báo, tài khoản Google (bổ sung D-063)
- Khách chỉ nhận thông báo hỗ trợ. Admin nhận hỗ trợ, đơn, ví (nạp, ngân hàng, hết hạn), khách mới, đổi giá vốn. Không có chip lọc, không có nút Đánh dấu đã đọc; xem là tự đọc.
- Cấu hình, Thông báo: ma trận sự kiện có thêm cột Chuông web và Pop-up (`ops.web_events`, `ops.pop_events`); công tắc âm thanh nằm dưới bảng. Âm báo là tiếng chuông.
- Nút hành động của admin trong phiên hỗ trợ: nền trắng, góc vuông 6px, icon thương mại, xác nhận bằng cửa sổ (modal). Không dùng nhiều màu.
- Khách: nút "Tạo yêu cầu" cạnh ô tìm; không có nút "Yêu cầu mới" trong hàng nút hay khung đã đóng. Form tạo yêu cầu dùng combobox cho Hình thức (không dùng thanh trượt), ô mô tả lớn. Tạo yêu cầu xong, hệ thống tự gửi tin chờ phản hồi (vài giờ đến 1 ngày, xác minh 2 đến 3 ngày).
- ID khách hiển thị là Gmail (trống thì tên đăng nhập); đăng nhập Google lưu tên và ảnh hồ sơ (`users.full_name`, `users.picture`); không có ảnh thì dùng biểu tượng thư.
- Admin có nút mẫu tin nhắn nhanh cạnh nút Gửi (`support/templates.js`, hơn 100 mẫu, 10 nhóm; biến {ten} {ma} {sp}).
- Câu hỏi thường gặp và chân trang không lộ ở màn hình đầu, mọi cỡ màn hình, cả khách và người đã đăng nhập. Kiểm tra: `ai/kit/guest_fold.py` (18 trường hợp).
- Tiêu đề lưới cửa hàng là "Tất cả".
- Máy cục bộ: `start_web.bat` đặt `DEV_RELOAD=1`, sửa mã là server và trang tự tải lại.

## D-065 Phân vai tab admin, khung Cửa hàng, phiên đã đóng
- Mọi số tiền, lãi lỗ, biên, theo nhà cung cấp, sản phẩm, khách, ngày chỉ tính và hiển thị ở tab Kinh doanh. Giao dịch chỉ là sổ dòng tiền vào ra. Khách hàng, Sản phẩm, Cấu hình chỉ quản lý; cần số liệu thì dùng mục "Xem kinh doanh" (`bizFor`) hoặc nút "Lãi lỗ". Thẻ nhà cung cấp ở Cấu hình không có doanh thu, giá vốn, lãi.
- Gọi là "Nhà cung cấp", không dùng "Nguồn" trong giao diện admin. Không có thẻ Đề xuất.
- Cấu hình, Cửa hàng: các khối dài (Danh mục, Hiển thị, Banner, Thông báo trang chủ) là thẻ gập kèm tóm tắt, chỉ Thương hiệu mở sẵn.
- Phiên hỗ trợ đã đóng: không có dòng "Phiên đã đóng"; thay bằng kết quả tô màu (xanh đã đổi, hoàn, đóng; đỏ từ chối; xám khách hủy), ví dụ "Đã đổi sản phẩm mới, đơn MN..., 12/12/2026".

## D-066 Tổng quan, Giao dịch, Khách, Sản phẩm không lặp số liệu kinh doanh
- Bảng Khách hàng không có cột Lỗi, Chi tiêu; bảng Sản phẩm không có cột Bán, Lãi theo từng nhà cung cấp (chỉ Vốn). Muốn xem thì mở "Xem kinh doanh".
- (Đã bãi bỏ ở D-068: Tổng quan không có thẻ so sánh hôm nay.) Ba thẻ KPI doanh thu, lãi gộp, ví nhà cung cấp mở thẳng tab Kinh doanh.
- Giao dịch là sổ ngân hàng; đối soát sổ sách nằm ở Kinh doanh, mục "Đối soát", và có nút dẫn qua.
- Kiểm tra: `ai/kit/sweep.py` (admin) không còn cột tiền ở Khách và Sản phẩm; Tổng quan không có `#dashDay`.

## D-067 Từ vựng đơn hàng, bảo hành, nạp tiền
- Đơn hàng là mua, không có "giao hàng": trạng thái dùng Hoàn tất, Đang xử lý, Một phần, Lỗi, Đã hoàn. Không dùng "Đã giao", "Đang giao", "Giao hàng", "Giao thiếu", "Chưa giao" trong giao diện.
- Sản phẩm không có bảo hành ghi "Không hỗ trợ", không ghi "Không bảo hành".
- Mã nạp còn hạn trong Lịch sử nạp bấm vào là mở lại QR và đồng hồ đếm ngược.
- Trạng thái đọc ngân hàng ở tab Giao dịch phải nói thật (đang đọc, lỗi và lý do, chưa bật); không để chữ "trực tuyến" cố định.
- Kiểm tra: lint và `ai/kit/sup_flow.py`; `grep -rn "Đã giao\|Không bảo hành" frontend/static/js` phải trống.

## D-068 Popup, Cấu hình, Kinh doanh, Khách hàng
- Mọi popup: nút hành động (Hủy, Lưu, Tạo) luôn nằm góc dưới bên phải của popup, dính đáy kể cả khi nội dung ngắn; nội dung dài thì cuộn bên trong, nút không cuộn. Cơ chế: `.modal` flex cột, `.modal-body` flex 1, footer `margin-top:auto`.
- Không đặt tên class trùng nhau giữa tính năng (đã dính: `.sp-lb` của lightbox đè lên nhãn form). Tên class mới phải tìm trước bằng grep.
- Tổng quan không có thẻ so sánh hôm nay/hôm qua; so sánh kỳ nằm ở thẻ KPI (mũi tên phần trăm) và tab Kinh doanh. Kinh doanh không có "Mô phỏng giá".
- Biểu đồ Kinh doanh là cột nhóm doanh thu và lợi nhuận bằng HTML, không dùng SVG kéo giãn (gây ô chữ nhật méo khi ít kỳ).
- Khách hàng đăng nhập Gmail: bảng Khách chỉ có Tài khoản (avatar, tên, email), Nhóm giá, Số dư, Đăng nhập gần nhất, Trạng thái. Không SĐT, không số đơn, không IP.
- Cấu hình: ô nhập có độ rộng tối đa (220px cho số, 420px cho chữ), thẻ tối đa 880px; không để ô kéo hết màn hình.
- Popup sản phẩm: đặc điểm là chip bật tắt; Lượt đã bán dùng ô chọn, không dùng thanh trượt hai nút; không có dòng chú thích thừa.
- Biểu tượng nhận ảnh tải lên (đường dẫn `/uploads/`), có khung cắt: kéo, thu phóng, xoay, lật, bo tròn, nền.
- Kiểm tra: `ai/kit/sweep.py` (admin) và `grep -rn "Giao thiếu\|Mô phỏng giá\|dashDay" frontend/static/js` phải trống.

## D-069 Thư viện bắt buộc không được chú thích trong requirements
- Mọi thư viện mà một tính năng đã bật cần (Auto Bank Vietcombank: cryptography, pillow, ddddocr) phải nằm trong `backend/requirements.txt` không bị chú thích; `start_web.bat` cài mỗi lần chạy và báo cảnh báo khi cài lỗi.
- Lỗi thiếu thư viện hay đăng nhập ngân hàng phải hiện ở chip tab Giao dịch và báo Telegram, không được nuốt im lặng.
- Cấu hình, tab Cửa hàng gom theo chức năng: Nhận diện, Trang chủ, Nội dung, Hệ thống (thanh chọn nhóm `.cfg-sub`), mỗi nhóm vừa một màn hình.
- Kiểm tra: `grep -n "^# " backend/requirements.txt` không có dòng tên thư viện bị chú thích.
- Nút Trả lời phải bấm được: vùng rê chuột (`.sp-mg::after`) nối bong bóng với nút, nút z-index cao hơn. Dòng danh sách hỗ trợ `flex:0 0 auto`, luôn cao 92px, không bị co. Thẻ đơn admin hiển thị thêm cột ngữ cảnh (ngày mua, số lượng, tài khoản, đã hoàn, số lần yêu cầu).
- Kiểm tra: `python3 ai/kit/reply_hover.py http://localhost:PORT` (nằm trong runall).

## D-070 Không viền đen; mã nạp ngắn ngẫu nhiên
- Mọi viền, outline, trạng thái focus và hover chỉ dùng `var(--border)` hoặc `var(--border-strong)` hoặc màu thương hiệu mờ. Cấm `var(--text)`, `var(--text-2)`, `#000`, `#111`, `#1e293b` cho border/outline. Kiểm tra: lint luật `no-dark-border`.
- Thay D-023: nội dung chuyển khoản là 10 ký tự ngẫu nhiên (A-Z, 2-9, không O/I/0/1), không có chữ NAP và không có tên khách, để mọi ngân hàng không cắt. Giao dịch khớp theo mã đúng; không còn tự khớp theo tên.

## D-071 Không phân trang, bỏ tính năng thừa
- Mọi danh sách (đơn hàng, sản phẩm, khách, thông báo, hỗ trợ) cuộn tới đâu nạp tới đó (`shell/automore.js`, phần tử `[data-more]` hoặc nút "Xem thêm" tự kích hoạt khi lọt khung nhìn). Chân bảng luôn hiện "Hiển thị N / Tổng". Cấm chọn số dòng, nút trang trước/sau.
- Bỏ ô "Cách tính giá: Theo quy tắc" trong popup sản phẩm. Tính năng không có lý do thương mại rõ ràng thì không đưa vào.
- Ảnh sản phẩm trong popup hiển thị trọn ảnh (object-fit contain), nút xoá nằm trong khung ảnh. Thanh trượt một kiểu mảnh duy nhất.

## D-072 Bỏ nhóm giá, bỏ tab Sự cố, kinh doanh đơn giản
- Không còn nhóm giá (khách lẻ, sỉ, đại lý, CTV) ở giao diện lẫn API. Chỉ một giá bán cho mọi khách.
- Kinh doanh chỉ có: Xu hướng, Sản phẩm, Nhà cung cấp, Khách, Khuyến mại nạp, Đối soát. Không có tab Sự cố, không có chỉ số thời gian giao, chờ, hoàn theo nhà cung cấp (API nhà cung cấp chỉ có mua hàng và lấy thông tin).
- Dùng chữ "khuyến mại" thay cho "thưởng". Lợi nhuận là một con số: doanh thu trừ vốn trừ chi phí khuyến mại; lãi gộp chỉ là chú thích.
- Mọi cột chỉ số kinh tế có dấu "?" giải thích; bảng không dữ liệu dùng một ô trải đủ cột; mọi bảng chờ tải dùng `kit.skel` (mỗi ô một thanh, quét sáng nhẹ).

## D-073 Một yêu cầu cho mỗi đơn, trạng thái dùng chung, chuyển động macOS
- Mỗi đơn chỉ được một yêu cầu hỗ trợ trong cả vòng đời. Yêu cầu đã đóng, hủy, từ chối hay hoàn tất thì không gửi lại được (`claim_gate`). Thẻ đơn trong chat không còn dòng "đã có phiếu trước".
- Mỗi trạng thái một icon, một màu, một chữ ở mọi danh sách chọn (`ST_IC` trong `shell/ui.js`): Hoàn tất circle-check xanh, Đang xử lý timer cam, Lỗi circle-alert đỏ, Một phần layers cam, Đã hoàn rotate-ccw xám, Từ chối ban đỏ, Đã đóng lock xám.
- Giải thích chỉ số bằng một nút "?" mở bong bóng nhỏ khi bấm (`.bz-q`), không viết đoạn chữ dài trong bảng.
- Danh sách chọn luôn dùng `c-dd` của dự án, không dùng `<select>` gốc của trình duyệt.
- Chuyển động: chỉ mờ dần và phóng nhẹ 0.985, mở 220ms, đóng 120ms, đường cong macOS, không trượt dọc, không nhún.
- Cấu hình: thẻ có bảng hoặc danh sách dài thì tràn hết khung, thẻ ít trường thì gọn bên trái.

## D-074 Đồng bộ thời gian thực, không phân trang, tách số liệu quyết định
- Mọi thay đổi dữ liệu phải thấy ngay không cần F5: backend phải `bus.publish` ở mọi chỗ ghi (kể cả tạo mã nạp), frontend tự làm mới màn đang mở khi nhận sự kiện, và khi cửa sổ lấy lại tiêu điểm. Kiểm tra tự động: `ai/kit/realtime.py`.
- Không hiện chữ phân trang "Hiển thị N / M" khi đã tải hết; danh sách tự tải thêm khi cuộn.
- Tab Sản phẩm và Đơn hàng chỉ giữ thông tin tra cứu (giá bán, vốn, tồn). Chỉ số ra quyết định (lãi, biên, tỷ trọng, lịch sử đổi giá vốn từng nguồn) nằm ở tab Kinh doanh: các góc nhìn "Giá vốn nguồn" và "Lịch sử giá vốn" (bảng `cost_log`).
- Một từ trạng thái cho cả hệ thống: Hoàn tất, Đang xử lý, Một phần, Lỗi, Đã hoàn, Từ chối, Đã đóng.
- Ô "Không có dữ liệu" trong bảng luôn là ô bảng trải hết cột (`td.empty`).

## D-075 Sự cố nhà cung cấp và icon trạng thái
- Sự cố nhà cung cấp được ghi tự động (`sup_incidents`): mở ở lần gọi lỗi đầu, cộng số lần lỗi khi còn lỗi, đóng khi gọi lại thành công. Xem ở Kinh doanh, góc nhìn "Sự cố API", có "?" giải thích Kéo dài và Số lần lỗi.
- Mọi nhãn trạng thái trong bảng đi qua `stTxt` (`shell/ui.js`): mỗi từ một icon cố định (Hoàn tất circle-check, Đang xử lý timer, Một phần layers, Lỗi circle-alert, Đã hoàn rotate-ccw, Từ chối ban, Đã đóng lock, Chờ thanh toán hourglass). Không tự vẽ nhãn trạng thái riêng.

## D-076 Bấm khách mở thông tin, nhật ký đăng nhập, tồn kho theo nguồn, chuyển cảnh popup
- Bấm tên khách ở bất kỳ đâu chỉ mở popup thông tin, không lọc ô tìm kiếm.
- Popup khách: hạng (lớn, khá, nhỏ, chưa mua), số dư, đã mua, đã nạp, thiết bị, IP, vị trí, lịch sử đăng nhập (bảng login_log).
- Kinh doanh có view "Thiết bị và khu vực": thiết bị, hệ điều hành, trình duyệt, tỉnh thành, tỷ lệ chuyển đổi.
- Số Tồn của sản phẩm mở cửa sổ: khách đang thấy, API báo tổng, từng nguồn, đơn đã bán.
- Popup mở bằng mờ dần và phóng 98,5% quanh tâm, không trượt theo điểm bấm; dữ liệu tải trước khi mở để nội dung không đổi kích thước sau khi hiện.
- Cấu hình cửa hàng chỉ giữ Danh mục, Nền tảng, Thông báo, Bảo trì, Google.
- Kiểm tra: sweep (tap >= 32px, js-errors), đo chiều cao nội dung popup từ khung hình đầu.

## D-077 Một quy tắc cho điều khiển chọn, chiều cao popup theo nội dung, tạo phiếu có hai hình thức
- Chủ dự án ghét thanh phân đoạn (.seg, thanh trượt chọn): cấm dùng. Mọi lựa chọn dùng danh sách xổ (`c-dd`). `core/segdd.js` tự thay mọi `.seg` còn sót bằng danh sách xổ cùng kiểu (bấm mục sẽ bấm nút gốc), nên mã mới nên viết thẳng `c-dd`.
- Popup và ngăn kéo không đặt chiều cao tối thiểu hoặc cố định để chừa khoảng trống; chiều cao theo nội dung, tối đa theo màn hình. Ngoại lệ: popup cấu hình sản phẩm có chiều cao cố định vì có ba tab.
- Giải thích dài đặt trong biểu tượng dấu hỏi ở tiêu đề mục, không để thành đoạn chữ dưới ô chọn.
- Tạo phiếu hỗ trợ (cả phía quản trị lẫn khách) luôn có hai hình thức: Đổi sản phẩm mới, Hoàn tiền vào ví. Máy chủ từ chối đổi mới với đơn không đổi được.
- Kiểm tra: sweep clip, tap, js-errors; quét khoảng trống `.dw-body/.modal-body` bằng /tmp/gaps.py (clientHeight trừ scrollHeight bằng 0).

## D-078 (2026-12-18) Sửa theo bản rà soát
- Khóa tồn: đơn đang xử lý được tính là hàng giữ chỗ khi kiểm tồn; trừ tồn nguồn theo số tài khoản thực nhận; đơn đối soát lại cập nhật giá vốn, số lượng và tồn.
- Giữ nguyên D trước: không có nút hoàn tiền trực tiếp ở đơn; hoàn tiền chỉ qua phiếu hỗ trợ (kiểm bằng war_flow 'drawer không còn Hoàn tiền').
- Cấu hình, Nhật ký có Sao lưu ngay và danh sách bản sao lưu; Giao dịch ngân hàng chưa khớp có Ghép và Bỏ qua; Browser ID tạo cục bộ, không tải thư viện từ CDN.

## D-079 (2026-12-18) Thành phần mới, Kho tự nhập, Kinh doanh bấm xem chi tiết
- Kit có thêm Checkpoint (`ckp`, vạch kẻ có nhãn, dùng làm dấu ngày trong chat hỗ trợ), Trace (`trc`, dòng lỗi bấm mở, khung hệ thống gập lại, dùng ở "Lỗi xử lý" của đơn và Sự cố nhà cung cấp), Kbd, Item. Mẫu lấy từ shadcn AI Elements nhưng dựng bằng token dự án, không dùng màu hoặc font ngoài.
- Thanh bên admin gom 5 nhóm: Tổng quan, Bán hàng, Danh mục, Tiền, Hệ thống. Đường dẫn trang giữ nguyên.
- Bảng admin trên máy tính dày hơn (dòng 41px, chữ tiêu đề 11,5px). Kiểm bằng sweep.
- Nhà cung cấp loại "Kho tự nhập" (`local`): mỗi dòng là một tài khoản, không ví, không độ trễ; bán qua cùng đường đặt hàng và có tính idempotent theo mã tham chiếu.
- Bảng Kinh doanh: tên sản phẩm, nhà cung cấp, khách bấm vào mở chi tiết (`/api/admin/biz/drill`), trong chi tiết bấm tiếp sang mục liên quan.
- Bản rà soát nói `api_key` nhà cung cấp và `pass_plain` lưu thô là sai: cả hai đã được mã hóa (`security.seal`, tiền tố v2.) và API không trả khóa về, chỉ trả cờ `key_set`.

## D-080 (2026-12-18) CSS lớp, popup tức thì, hover cảm ứng, nhóm nút
- CSS nguồn không `!important`: `@layer main, imp` (build.py). Không width/height inline trên icon-btn, td (dùng w38/w40/w150).
- `:hover` chỉ trong `@media (hover:hover)`. Popup/drawer mở tức thì, fade+scale .97, không trượt từ đáy; chờ dữ liệu = skeleton `dsk` (nhấp opacity, không shimmer trượt).
- Nhóm 2+ nút trong ô bảng dùng `.btn-row`. Vùng cuộn dọc `overflow-x:hidden`. Toolbar/popup mobile một cột, không nút mồ côi (sweep toolbar-layout).
- Tài khoản/mật khẩu dạng bảng 2 cột (`accTbl`). Kiểm tra: sweep admin 1029/1029, lint 0.

## D-081 (2026-12-18) Icon một khái niệm, phân vùng bằng đường kẻ, ma trận tương tác
- Bảng khái niệm→icon duy nhất ở `static/js/core/iconmap.js` (hỗ trợ = headset, đồng bộ/thử lại = refresh-cw, hoàn/hoàn tác = rotate-ccw, cửa hàng = store, mua hàng = receipt, điều chỉnh = pen-line, kho = package). Đổi icon thì sửa ở bảng, không gọi tên rải rác.
- Không viền vòng quanh avatar; cấu hình (`#adm-cfg`) phân vùng bằng đường kẻ ngang/dọc, không hộp lồng hộp.
- Chạm: nút xóa trong chip có vùng chạm 32px bằng `::after`.
- Kiểm tra: `python3 ai/kit/ui_matrix.py` (3 vai trò x 3 khung x mọi trang: tràn ngang, nút chồng, vùng chạm, lỗi console) phải 0 lỗi. Bản đồ chuyển ES modules: `docs/ES_MODULES_MAP.md`.

## D-082 (2026-12-18) Câu chữ với khách
- Không dùng "shop" hay "cửa hàng" làm chủ thể nói; dùng "chúng tôi", bộ phận gửi tin ghi "Hỗ trợ" (không "Shop", không "Admin"). Không nhắc nhà cung cấp, nguồn hàng, đại lý, xác minh với bên thứ ba trong chữ khách thấy: dùng "hệ thống đang xử lý".
- Trạng thái phiếu hỗ trợ phía khách: "Chờ xử lý" (đã gửi), "Đã phản hồi". Mỗi đơn chỉ gửi một yêu cầu hỗ trợ, hủy rồi cũng không gửi lại: mọi câu hủy phải nói rõ điều này, không được nói "gửi lại sau ít phút".
- Phiếu mới phải hiện ngay ở khung phải (màn hình lớn tự chọn phiếu đầu), không cần F5.
- Tài khoản/mật khẩu dùng cùng phông chữ với bảng (không monospace); liên kết hiện dạng rút gọn kèm nút mở.
- Kiểm tra: lint `wording-customer` (support, shop, notifs, ux).

## D-083 (2026-12-18) Cấu hình, popup sản phẩm, thẻ mobile
- Cấu hình là danh sách nhóm có dòng tóm tắt trạng thái (PC: cột trái cố định; mobile: danh sách rồi vào từng nhóm, có nút quay lại). Không quay lại thanh tab ngang.
- Popup sản phẩm một màn hình, không tab: form bên trái, xem trước thẻ khách thấy và số liệu bên phải (mobile: số liệu xuống dưới form).
- Định dạng tài khoản giao cho khách cấu hình ở Cấu hình > Bán hàng (ký tự tách, tên cột, liên kết), có xem trước dùng đúng hàm accTbl.
- Bảng admin trên mobile: thẻ nhóm theo vùng (tên, số liệu, thao tác), không mỗi ô một dòng nhãn.
- Kiểm tra: ui_matrix (chữ đè, chữ cắt, nút chồng) ở 340/390/1280 gồm ngăn kéo đơn và sản phẩm.

## D-084 (2026-12-18) Khung đo và menu mobile
- Sweep đo thêm ba khung 340, 600 và 901 (biên breakpoint) cho khách vãng lai, khách hàng và quản trị. Cấu hình ở `ai/kit/sweep_*.json`.
- Menu mobile: mục đang xem phải được tô (nền nhạt, chữ màu thương hiệu), chạm có phản hồi `:active`.
- Nhóm nút trong ô bảng (`btn-row`) được xuống dòng, không đẩy bảng tràn ngang ở 600px.

## D-085 (2026-12-18) Hover không đỏ, không tooltip trình duyệt
- Mọi hover dùng `--surface-tint` (nền) và `--border-strong` (viền), kể cả nút Hủy, đăng xuất, nút nguy hiểm. Màu chữ đỏ của nút nguy hiểm được giữ ở trạng thái thường.
- Không gán `.title =` trong JS, dùng `dataset.tip`.
- Kiểm tra tự động: lint `no-red-hover`, `no-title-attr-js`.

## D-086 (2026-12-18) Thứ tự menu quản trị
- Tổng quan, Kinh doanh, Giao dịch, Khách hàng, Đơn hàng, Hỗ trợ, Sản phẩm, Cấu hình (sắp trong `shell/boot.js`).
- Kiểm tra: ui_matrix đọc thứ tự menu.

## D-087 (2026-12-18) Kinh doanh gộp 5 tab
- Xu hướng, Sản phẩm, Nhà cung cấp, Khách, Đối soát; góc nhìn phụ nằm ở hàng con (Thiết bị và khu vực nằm trong Khách).
- Không thêm tab thứ 6 khi chưa gộp được.

## D-088 (2026-12-18) Tab ngang dùng một kit `.utabs`
- Cấu hình, Kinh doanh, Cần xử lý/Bán chạy cùng một kiểu tab gạch chân, không viên thuốc bo cong, không cột trái.

## D-089 (2026-12-18) Mọi control trong thanh công cụ cùng một chiều cao
- `.adm-tools` và `.tfilter`: nút, combobox, ô ngày, ô tìm cùng `--h-ctrl` (36px). Kiểm tra: ui_matrix `ctrl-height` (chênh lệch tối đa 0,5px).

## D-090 (2026-12-18) Danh sách hỗ trợ phẳng
- Hàng cách nhau bằng đường kẻ, chọn thì vạch trái màu thương hiệu, trạng thái là chữ màu; ô soạn tin kiểu prompt-input, nút Hủy yêu cầu nằm cuối thẻ đơn; mở luồng thì cuộn tới tin mới nhất, cuộn lên thì hiện mũi tên xuống.

## D-091 (2026-12-18) Tích hợp UI UX Pro Max
- Kho là tham khảo; luật chủ dự án thắng. Kiểm tra tự động: `ai/kit/uipro_audit.py --strict` (có trong run_all.sh).
- Phân hạng khách theo ngưỡng cấu hình (Cấu hình > Ví và thưởng); biểu đồ doanh thu đúng 24 giờ; cột Trình duyệt luôn kèm biểu tượng trình duyệt (`brIcon`).

## D-092 (2026-12-18) Gọn, tile màu, bỏ thanh tiến trình
- Không thanh tiến trình, không thanh đo ngang trong danh sách (Bán chạy, bước xử lý hỗ trợ).
- Thống kê khách là tile nhạt kèm icon, bấm để lọc; ô soạn tin một dòng, gợi ý phím nằm trong tooltip nút gửi; nút Hủy yêu cầu nằm bên phải thẻ đơn, chữ đỏ; chip đặc điểm cao 26px; Cấu hình không viền ngoài; bảng Kinh doanh vừa khít thẻ ở 1280.
- Kiểm tra: sweep (clip), ui_matrix, uipro_audit (chữ nhỏ hơn 11px).

## D-093 (2026-12-18) Popup có kích thước cuối ngay khung hình đầu
- Mọi popup/drawer: tải xong dữ liệu rồi mới dựng hàng/chân trang, hoặc giữ chiều cao cố định (`dw-wide`, `ui-wide`). Không chèn hàng muộn làm popup nhảy.
- Kiểm tra: `ai/kit/popup_stable.py --strict` (đo offsetHeight từng khung hình, mạng chậm 200ms).

## D-094 (2026-12-18) Mobile cuộn cả trang, tab cuộn ngang ẩn thanh
- Dưới 900px: không bẫy cuộn dọc lồng nhau (`.tbl-wrap`, thẻ trang quản trị). Tab `.utabs/.biz-sub/.cfg-nav` cuộn ngang không hiện thanh và tự đưa tab đang chọn vào khung.
- Kiểm tra: `ai/kit/crawl.py` (SCROLL, TABCUT).

## D-095 (2026-12-18) Thông tin chính không bị cắt ba chấm
- Email, số tiền, mã đơn, tên: được xuống dòng (`overflow-wrap:anywhere`), không `text-overflow:ellipsis`. Nút, chip, tab, tiêu đề cột: `nowrap`, không rớt hai dòng. Các nút cùng hàng cùng chiều cao.
- Kiểm tra: `crawl.py` (WRAP, ELLIP-KEY, HEIGHT).

## D-096 (2026-12-18) Một lớp phủ, một nút đóng
- Thông báo nổi (`.nf-toasts`) ẩn khi có popup/drawer/palette mở; topbar luôn dưới lớp phủ.
- Kiểm tra: `crawl.py` (STACK) + đo ảnh chụp 390px.

## D-097 (2026-12-18) Popup sản phẩm chia tab
- Popup sản phẩm: tab Thông tin, Đặc điểm, Lượt bán, Nhà cung cấp; không cuộn dọc; ô Lượt bán chia lưới tự co, không đè.
- Kiểm tra: `popup_stable.py`, sweep admin (clip).

## D-098 (2026-12-18) Giữ khung nhẹ, không phẳng hóa toàn bộ
- Chủ dự án đã thử bản "bỏ hết khung bo" và không thích. Giữ thẻ có viền nhạt, bo 10px; không dùng quá nhiều khung lồng nhau. Ô chỉ số (tile) nền nhạt cùng tông, icon rõ nghĩa: Khách `users`, Trực tuyến `user-check`, Khách lớn `gem`, Khách khá `medal`, Khách nhỏ `user`, Tiềm năng `user-plus`, Tổng ví `wallet`.
- Bốn chỉ số Doanh thu, Lợi nhuận, Khách mua, Ví nhà cung cấp nằm trong khung Kinh doanh (theo bộ lọc thời gian). Tóm tắt đơn hàng là 3 ô nhỏ (Đơn, Doanh thu, Lãi).
- Phối màu chữ chỉ số: xanh dương doanh thu, xanh lá lợi nhuận/ví, tím khách, cam ví nhà cung cấp. Dùng `--tn-*`.

## D-099 (2026-12-18) Không viền cam khi nhập hoặc chọn
- Ô soạn tin không viền/bóng cam khi focus, nút gửi căn giữa theo chiều dọc. Danh sách tin không thanh cam bên trái khi chọn. Thẻ đơn trong chat không viền cam.
- Tab phụ (Mua hàng, Thiết bị và khu vực, Khuyến mại nạp) là chữ ngăn bằng vạch, cao tối thiểu 32px.
- Sao lưu dữ liệu gọn một hàng, danh sách mở trong popup (không tải sẵn).

## D-101 (2026-12-18) Danh sách trò chuyện kiểu WhatsApp
- Avatar tròn 44px, tên đậm và giờ, dòng xem trước kèm dấu tích đôi xanh khi mình gửi cuối, ô chưa đọc dạng viên, dòng cuối có khách và trạng thái màu. Ô tìm kiếm nền xám bo 12px không viền; hai combobox giữ nguyên nhưng dạng chip 32px.

## D-102 (2026-12-18) Dữ liệu lớn
- Danh sách chỉ dựng phần nhìn thấy: khách 40 dòng (thêm 60), giao dịch ngân hàng 60 (thêm 100), `content-visibility:auto` cho dòng bảng. Combobox quá 120 mục chỉ dựng 100 mục đầu cộng mục đang chọn.
- Không viết vòng lặp lồng người dùng x đơn trong báo cáo; gom theo khóa một lần. Truy vấn thống kê khách dùng GROUP BY, không truy vấn con theo từng dòng.
- `/api/products` gộp tính trong 1 giây để khách cùng tải lại khi catalog đổi không dồn tải.
- Kiểm tra: `ai/kit/stress.py --strict` (xem `docs/TEST_PLAN.md`).

## D-103 (2026-12-19) Chữ dài không bao giờ ngắt giữa từ, đè hoặc ép cột bên cạnh
- Email, tên, mã, tài khoản dài: dòng danh sách thì một dòng và ba chấm (hỗ trợ, bảng khách PC), nơi chi tiết thì xuống dòng nguyên khối, không cắt (popup khách, popup đơn). Cột chứa chữ dài phải `flex:1 1 0;min-width:0`, phần phụ (giờ chờ, hạng, trạng thái) `flex:none` hoặc `max-width` rồi xuống dòng.
- Bảng Tài khoản/Mật khẩu giao cho khách: giá trị dài (tài khoản hơn 30 ký tự hoặc mật khẩu hơn 22) và mọi màn hình dưới 640px xếp dọc từng thẻ có nhãn, không dùng `word-break:break-all`, không dùng cột 50%.
- Thanh tab cuộn ngang mờ dần hai đầu, không cắt chữ giữa chừng. Popup trên màn hình cảm ứng không tự focus ô nhập.
- Kiểm tra: `ai/kit/shoot.py --strict` (WORD-BREAK, SQUEEZE, PAGE-HSCROLL = lỗi cứng).

## D-104 (2026-12-19) Quy tắc CSS: luật không nằm trong layer thắng luật trong layer
- Luật cũ không bọc `@layer` luôn thắng `@layer imp`. Khi đè không được, sửa thẳng luật nguồn hoặc viết luật mới cũng không layer đặt cuối file. Không thêm `!important`.

## D-105 (2026-12-19) Cấu hình tự áp dụng, không có nút Lưu/Hủy
- Mọi thay đổi trong Cấu hình lưu sau 0,7 giây (ô chữ đang gõ thì lưu khi rời ô). Thanh Lưu/Hủy không bao giờ hiện. Công tắc, ô chọn, nút mở popup đều áp dụng ngay.
- Kiểm tra: đổi một công tắc ở Cấu hình, đo có đúng 1 lệnh PUT `/api/admin/settings` trong 2,5 giây và `#saveBar` không có class `show`.

## D-106 (2026-12-19) Nút điều khiển dùng bảng màu mềm, không chữ đen
- Nút lọc, dropdown, nút ghost: chữ xanh xám (`--ctl-fg`), icon xanh nhạt (`--ctl-ic`), hover và mở = nền xanh rất nhạt, viền xanh nhạt, chữ xanh (`--ctl-hv-*`). Không đen, không đỏ, không vòng cam.
- Màu chữ có chủ đích: thu vào xanh lá, chi ra đỏ hồng, số tiền đơn xanh dương. Mỗi màn hình tối đa 3 màu nhấn.
- Kiểm tra: màu tính toán của `.c-dd-btn` và `.btn-ghost` khác `rgb(15,23,42)`; lint không đổi.

## D-107 (2026-12-19) Nạp tiền: chỉ kiểm tra khi có mã QR, đẩy tức thì
- Chưa tạo QR thì không gọi `/api/topups/<mã>` lần nào. Có QR: nhận sự kiện `me/topup` qua `/api/stream` (tức thì), dự phòng hỏi lại mỗi 4 đến 6 giây, dừng khi đóng QR hoặc hết hạn. Không còn vòng lặp 15 giây ở trang Nạp tiền.
- Nạp xong hiện popup "Nạp tiền thành công" kèm 3 bước mua hàng và nút "Mua hàng ngay".
- Kiểm tra: vào trang Nạp tiền 5 giây không có yêu cầu `topups/`; tạo QR rồi cộng tiền từ nơi khác, popup `#modalTpOk` mở trong 6 giây.

## D-108 (2026-12-19) Bảo hành: sticker tự động, không dấu tích đã đọc
- Phiếu có sticker "Đã tiếp nhận" (xanh dương) khi mở, sticker kết quả khi đóng: Bảo hành thành công, Đã hoàn tiền, Hoàn một phần, Đã đổi sản phẩm mới (xanh lá/cam), Không thể hỗ trợ (đỏ), Đã hủy (xám), có nhãn "Tự động".
- Danh sách tin nhắn không còn dấu tích đã gửi. Thanh kết quả chỉ ghi kết quả ngắn, không thêm "Đơn này đã có yêu cầu hỗ trợ".
- Kiểm tra: phiếu đã đóng có `.sp-stk[data-k]` ở cuối chat; `.sp-tk` không còn trong danh sách.

## D-109 (2026-12-19) Thương hiệu, sticker, bán thật, giám sát giá vốn
- Logo: bàn tay và nét xoắn màu cam đất vẽ theo mẫu chủ dự án (`static/logo.svg`, `logo.png`, favicon, apple-touch). Màu thương hiệu `--brand` là `#E2725B`, hover `#c95a43`, tối `#ee8a74`. Không dùng lại màu san hô cũ.
- Sticker bảo hành là hình nhân vật có chữ bên dưới, không khung, chữ và hình đổi được ở Cấu hình > Cửa hàng. Không quay lại dạng thẻ có khung.
- Danh sách đơn quản trị tải thêm bằng cách lấy lại từ trang 1 đến trang hiện tại, chỉ dài thêm, không thay cả bảng (lỗi dữ liệu nhảy trong video).
- Bán thật: `DEMO_MODE=0`; nút Chuyển sang bán thật luôn sao lưu trước, giữ khách thật và đơn thật.
- Giá vốn nguồn đổi mạnh, giảm sâu hoặc đổi dồn dập thì báo quản trị (ngưỡng ở Cấu hình > Bán hàng). Có test `test_price_watch_alerts`.
- Kiểm tra: pytest (24 test), `crawl` và sweep không đổi, icon CapCut và Canva dùng `/static/img/*-pro.png`.

## D-110 (2026-12-19) Thanh tìm kiếm dính, logo, hết hàng
- Thanh tìm kiếm của cửa hàng dính trên nền trắng của trang (không dùng khối màu riêng), có bóng mờ phía dưới để thẻ cuộn qua không bị cắt cứng. Lớp xanh nhạt chỉ bắt đầu bên dưới thanh này.
- Logo hệ mới: ô vuông bo góc nền cam (#ff9a7e đến #dc5a42), bàn tay vòng tay màu trắng thay chữ m (`static/logo.svg`).
- Thẻ hết hàng: lớp phủ trắng mờ và nhãn trung tính, không phủ xám đậm, không viền đỏ.
- Kiểm tra: `guest_landing.py` (thanh dính có nền đặc, không có khoảng hở phía trên), ảnh chụp 1905 và 390 sau khi cuộn.

## D-111 (2026-12-19) Tab, popup, khách, gửi yêu cầu
- Tab không đổi độ đậm chữ khi chọn và không nhún khi bấm: đổi độ đậm làm bề rộng tab dao động nên thanh gạch chân lệch. Tab dựng một lần, chỉ bật tắt class.
- Kinh doanh: hàng tab chính, hàng phụ riêng bên dưới cao cố định 44px (nhóm không có mục phụ thì hiện một dòng mô tả). Không để mục phụ cùng hàng với tab chính.
- Bấm tên khách ở bất kỳ đâu trong quản trị mở popup thông tin khách ngay tại chỗ, không chuyển tab Khách.
- Popup thông tin khách trên PC rộng 1280px, cao 90vh, không cuộn tổng; chỉ bảng lịch sử đăng nhập cuộn.
- Gửi yêu cầu hỗ trợ: hiện kết quả ngay khi máy chủ trả về, tải lại danh sách ở nền; lỗi nhập liệu tự ẩn khi đã nhập đủ.
- Kiểm tra: tab không đổi vị trí khi chuyển (đo left và width của từng tab), `/tmp/f7.py` đo thời gian bấm Gửi đến lúc hiện kết quả.

## D-112 Popup rộng trên PC (min-width:901px)
- Style nội tuyến `max-width` trên `.modal` thắng CSS, nên mọi popup cần rộng phải sửa ngay ở nguồn (settings.js, ui.js, modals.html, mockup). Popup nhỏ kiểu xác nhận giữ ≤440px; popup thông tin 640-960px; popup khách 1280px; ngăn kéo 1180px. Không cuộn tổng, chỉ bảng bên trong cuộn.
- Kiểm tra: `/tmp/f10.py`-style đo width từng modal + `popup_stable.py` (22 popup, 0 nhảy).
- Trang chủ: Danh mục ở trên, tìm kiếm + lọc ở dưới, nền gốc; logo sản phẩm chiếm ~72% vùng ảnh. (Thay mục "sticky bar" của D-110.)

## D-113 Danh mục = tên ứng dụng; Kho riêng ngầm; mục phụ Kinh doanh
- Danh mục sản phẩm là tên ứng dụng (CapCut, Gemini, Canva...), tự lấy từ từ đầu của tên sản phẩm; không còn danh sách danh mục cấu hình tay, không còn ô chọn danh mục ở popup sản phẩm.
- Kho riêng luôn tồn tại và luôn bật, không hiện trong Cấu hình > Nhà cung cấp, API từ chối tắt hoặc xóa. Nhập kho nằm ở nút "Nhập kho" cạnh "Đồng bộ" trong tab Sản phẩm.
- Khi khởi động: tự đưa danh mục về tên ứng dụng và xóa sản phẩm rác (tắt, không còn nguồn, chưa bán).
- Mục phụ Kinh doanh: chữ trần, ngăn bằng gạch dọc lửng, không khung. Trạng thái trống (.empty) trong bảng luôn căn giữa trên điện thoại.
- Kiểm tra: pytest test_brand_category_and_tidy; sweep.

## D-114 Một kho chung, nhập tay là một cách nạp hàng
- Không thống kê "Kho riêng" riêng. Hàng nhập tay (tài khoản dư, hàng tự có) gắn thẳng vào từng sản phẩm qua "Nhập kho thủ công" hoặc "Thêm sản phẩm", chạy chung một kho với hàng nhà cung cấp, ưu tiên theo cài đặt nguồn. Nguồn này hiện tên "Nhập tay".
- Danh sách sản phẩm có Thêm, Sửa, Gộp (chọn nhiều), Xóa (một hoặc nhiều). Xóa: có đơn hoặc có nguồn API thì lưu trữ (ẩn hẳn, không bị đồng bộ tạo lại); chỉ hàng nhập tay chưa bán thì xóa thật.
- Bấm vào thẻ nhà cung cấp mở đầy đủ mã hàng, công tắc "Hiện" bật tắt từng mã trong danh sách sản phẩm, nút gắn sang sản phẩm khác.
- Kiểm tra: test_product_manual_stock_delete.

## D-115 Trang khách: banner đầu trang, danh mục trắng, thẻ nền màu thương hiệu
- Banner kiểu Facebook/Google nằm TRÊN Danh mục: nhãn nhỏ, tiêu đề, mô tả, 3 điểm mạnh (giao ngay, bảo hành, giá thấp nhất), nút Xem sản phẩm và Liên hệ hỗ trợ (chỉ hiện khi có Zalo/Telegram), minh họa bên phải bằng logo sản phẩm thật. Không nêu khuyến mãi hay con số không có thật. Lời văn dùng "chúng tôi/hệ thống", không nhắc nhà cung cấp.
- Danh mục: ô trắng sạch, logo trái, tên và "Từ giá thấp nhất", luôn sáng kể cả hết hàng.
- Thẻ sản phẩm: vùng ảnh nền màu thương hiệu (gradient nhẹ, thương hiệu đen/xám dùng xanh nhạt). Hết hàng: chữ "Hết hàng" đỏ, không làm mờ thẻ.
- Nhà cung cấp mới: RoboHubVN (Bearer), Bot Đức Thắng (X-API-Key), 2D Store (X-API-Key, Idempotency-Key). Mỗi nguồn có ô "Liên hệ" (2D Store có sẵn Telegram), để trống thì hiện "Nhập".

## D-116 Banner đầu trang: không cam, không nhãn, cấu hình được
- Chủ dự án: bỏ nhãn "Tài khoản bản quyền", bỏ tông cam nhòe; banner dùng nền trắng kẻ ô đường mảnh và điểm nhấn xanh chàm. Trang khách không còn nền gradient cam.
- Mỗi ý nổi bật nằm một dòng riêng. Mọi chữ trong banner (tiêu đề, mô tả, các ý, chữ hai nút, bật/tắt) chỉnh ở Cấu hình > Cửa hàng > Banner đầu trang, lưu trong settings shop.hero_*. Gõ {gia} để tự điền giá thấp nhất.
- Kiểm tra: pytest test_hero_config (lưu, cắt tối đa 5 ý, public config trả về); lint wording-customer.

## D-117 Nhà cung cấp dựng sẵn, hỗ trợ từ banner, bỏ cảnh báo dọn dữ liệu
- Lần khởi động đầu tạo sẵn Nas Nabi, RoboHubVN, Bot Đức Thắng, 2D Store (địa chỉ API và liên hệ điền sẵn, đang tắt). Chỉ cần nhập key: lưu key lần đầu tự bật nhà cung cấp và tự kiểm tra kết nối. Xóa đi không tự tạo lại.
- Bỏ hộp "Chuyển sang bán thật / Xóa sạch dữ liệu" khỏi giao diện, bỏ cảnh báo mật khẩu admin mặc định (giao diện, nhật ký, báo cáo). Chủ dự án tự ra lệnh khi cần dọn dữ liệu.
- Nút hỗ trợ ở banner mở popup 3 bước (cấu hình ở Banner đầu trang) kèm biểu tượng Gọi, Zalo, Telegram, Nhóm (link nhóm ở Thương hiệu, trống thì ẩn). Khách đã đăng nhập được chuyển sang tab Hỗ trợ.
- Cột Khách trong đơn hàng hiện tên bên cạnh email khi có tên.
- Số "N sản phẩm" bám mép phải của thẻ cuối hàng (guest.js cntAlign), không bám mép khung. Mobile lề trang 12px để banner rộng hơn.
- Kiểm tra: guest_landing đo mép phải số sản phẩm bằng mép phải thẻ cuối và lề banner mobile.

## D-118 Nguồn Canboso
- Thêm Canboso (API người mua Telegram v2: key gửi qua header x-buyer-key và tham số key, mua bằng POST /purchase kèm Idempotency-Key). Chỉ lấy sản phẩm loại tài khoản giao ngay; sản phẩm slot hoặc cần email khách bị bỏ qua vì hệ thống không có ô nhập email cho khách. Ví phải tính bằng VND.
- Tạo sẵn theo từng loại, mỗi loại một lần (khóa settings preset_<loại>), xóa đi không tự tạo lại.

## D-119 Hai nút bật tắt khác nghĩa
- Ở nhà cung cấp (bấm vào thẻ nhà cung cấp, cột "Lấy về"): quan hệ giữa chủ shop và nhà cung cấp. Tắt = mã hàng không được đưa vào tab Sản phẩm (cột supplier_items.use=0). Sản phẩm mất nguồn cuối cùng và chưa có đơn thì bị xóa, đã có đơn thì lưu trữ. Có nút bật/tắt hàng loạt theo bộ lọc.
- Ở tab Sản phẩm, cột "Hiện": quan hệ giữa chủ shop và khách, chỉ quyết định khách có thấy sản phẩm hay không. Hai nút không ảnh hưởng nhau.
- Kiểm tra: pytest test_item_use_toggle.

## D-120 Thêm, nhập kho, xóa nằm ngay trong cửa sổ sản phẩm
- Chân cửa sổ sửa sản phẩm có "Xóa sản phẩm" và "Nhập kho thủ công" (bên trái), Hủy và Lưu bên phải. Nhập kho thủ công dùng cho tài khoản mua dư bán trực tiếp, không qua API; vẫn có ở menu ba chấm từng dòng và nút "Thêm sản phẩm" trên thanh công cụ.

## D-121 Trang Kho hàng, giá theo lượt kéo, tự đồng bộ khi đang xem
- Mục "Kho hàng" (sau Sản phẩm) có 4 tab nằm trên đầu: Nguồn, Bảng giá, Kho thủ công, Sổ tài khoản. Không tab dọc bên trái, không popup, không phân trang: danh sách hiện tổng số và nạp thêm khi cuộn tới gần cuối.
- Ít chữ, không icon khó hiểu: trạng thái là chữ ngắn (Lỗi, Tắt, Còn, Đã bán), mũi tên giá ↑ ↓ có chú giải khi rê chuột, danh mục sản phẩm là ô icon nhỏ màu theo danh mục. Giải thích dài đặt ở data-tip, không viết ra màn hình.
- Giá và tồn thay đổi theo từng lượt kéo (cột cost_pull, stock_pull, bảng cost_log.pull), không thống kê theo 7 ngày. Mũi tên chỉ hiện trong 3 lượt kéo gần nhất.
- Không còn nút Đồng bộ. Khi admin xem Sản phẩm hoặc Kho hàng (hoặc thẻ nguồn ở Cấu hình), giao diện gửi nhịp tim /api/admin/live mỗi 7 giây; máy chủ kéo nguồn mỗi 6 giây trong 25 giây sau nhịp cuối; giao diện chỉ vẽ lại khi phiên bản dữ liệu đổi và không có ô nhập hay popup đang mở. Rời tab hoặc ẩn trình duyệt thì dừng.
- Bật/tắt "Lấy về" đổi ngay trên màn rồi gửi nền; lỗi thì trả lại. Không tải lại cả trang.
- Thứ tự nguồn của sản phẩm thể hiện bằng vị trí (nút lên xuống), không còn số "ưu tiên".
- Kho thủ công nằm trong Kho hàng, có chọn "Mua từ", xem trước số hợp lệ và trùng. Sổ tài khoản liệt kê mọi tài khoản (nhập tay và qua API) kèm nguồn, danh mục, vốn, khách, đơn, giờ bán; hiện đủ chữ tài khoản, bấm để sao chép.
- Ô trống trong bảng phủ hết các cột (JS đặt colspan), căn giữa; chỉ điện thoại mới chuyển khối.
- Kiểm tra: ai/kit/kho_flow.py (4 tab không tràn ngang, trống căn giữa, bật tắt dưới 200ms, cuộn nạp thêm, tự đồng bộ chạy khi xem và dừng khi rời); lint: icon-exists; pytest test_pull_history_and_live, test_ledger_and_manual_upload.

## D-122 (21/12) Kho hàng nằm trong Cấu hình > Nhà cung cấp
- Không có mục Kho hàng riêng ở menu trái. Cấu hình > Nhà cung cấp chính là Kho hàng: 4 tab (Nguồn, Bảng giá, Kho thủ công, Sổ tài khoản), kiểu viên thuốc nhạt, dùng chung `.utabs`.
- Ảnh sản phẩm luôn là logo thương hiệu (pfOf/pfLogo), không biểu tượng chung; nền tảng lạ dùng ô chữ cái màu. Mọi bảng là hàng "logo - tên".
- Bảng giá không lặp tên: tiêu đề nhóm một lần, hàng chỉ có nguồn. Số phụ (ví, độ trễ, liên hệ) nằm trong tooltip.
- Sổ tài khoản tách "Bán qua API" và "Nhập tay"; khách và đơn là liên kết; tài khoản cùng font giao diện, nét thường, mật khẩu nhạt.
- Công tắc bật/tắt đổi ngay, vẽ từ cache rồi làm mới ngầm. Công tắc "Chứng khoán" đổi bảng giá sang dạng bảng giá chạy.
- Kiểm tra: ai/kit/kho_flow.py.

## D-123 (21/12) Admin mảnh và nhẹ (tham khảo Silva)
- Viền 1px màu nhạt (#ebe9e7), bo 6px cho control và 8px cho thẻ, không đổ bóng, chữ 400-500 (không 600+), tiêu đề cột 11.5px màu nhạt không nền, công tắc 30x16, nhãn trạng thái bo 5px cỡ 11px.
- Không dùng nút/ô dày, không bo cong kiểu Postman. Token đặt trong `#view-admin` và `.rail`, không CSS lẻ từng trang.
- Tab Sản phẩm: bảng gọn (logo thương hiệu, tên một dòng, nguồn rẻ nhất, giá, tồn, Hiện), không phân trang (cuộn tải thêm 60 dòng), chi tiết mở thành panel phải 416px, không phủ mờ, rộng dưới 1100px thì về ngăn kéo cũ.
- Cấu hình: Cửa hàng, Bán hàng, Thông báo chia hai cột cân bằng trên 1100px; chỉ cột có dữ liệu dài mới tự cuộn.
- Kinh doanh bỏ tab Xu hướng (mặc định mở Sản phẩm). Công tắc Hiện ở Sản phẩm đổi ngay, lỗi thì hoàn lại.
- Kiểm tra: lint, kho_flow.py, ảnh 1280/768/390.

## D-124..D-127 (21/12, chủ dự án)
- Bảng màu admin: xanh chàm `--accent` cho tab, icon, liên kết; cam chỉ cho nút chính. Thanh trái phẳng, không nhãn nhóm, không hiệu ứng nhún khi bấm.
- Chi tiết sản phẩm là popup giữa màn hình, không panel trượt/dock. Tiêu đề bảng (`th`) luôn nền đặc, không trong suốt khi cuộn.
- Tab: kiểu TabControl WinForms mảnh (tab phẳng, tab chọn nối liền khung, viền xám 1px, KHÔNG viền/vạch xanh, mọi tab cùng chiều cao). Cấm tab dạng viên thuốc, cấm gạch chân.
- Cấu hình hiển thị dạng cây trong thanh trái (Nhà cung cấp › Nguồn, Bảng giá, Kho thủ công, Sổ tài khoản; Thanh toán…; Nhật ký). Desktop ẩn thanh tab Cấu hình và tab Kho; còn tối đa một tầng tab (chip nguồn). Mobile giữ danh sách.
- Một mẫu bảng chung như Đơn hàng: đầu bảng một đường mảnh, hàng cao 44px một đường rất nhạt, không khung lồng, không dòng đậm/nhạt xen kẽ. Không hiển thị "Tất cả nguồn, N mã": số tổng nằm mờ cạnh tiêu đề cột đầu.
- Nút Xóa chữ đỏ kèm icon, nút Nhập chữ màu accent kèm icon.
- Lưu cấu hình/bật tắt chạy ngầm: không tải lại toàn trang, không vẽ lại cả Cấu hình.
- Kiểm tra: lint, kho_flow.py, sweep admin (chiều cao tab đồng đều).
- D-130 (chủ dự án nhắc nhiều lần): chữ mảnh, không đậm quá 500; màu chữ dịu `--ink`, nền khối `--surface-soft`; không vòng focus bo; tab phẳng không viền, không gạch; biên độ giá bấm mở popup lớn (bảng lịch sử bên trái, biểu đồ chi tiết bên phải); số đổi khi đồng bộ nháy màu 5 giây. Kiểm tra: lint, sweep, ảnh.
- D-131: icon thông báo không nền tile, một tông màu chung (muted, chưa đọc dùng accent).

## D-136 (21/12 chiều, chủ dự án chốt lại)
- Admin trở về kiểu bảng và thanh trái cũ (đường kẻ hàng liền mạch, thanh trái nền cam nhạt khi chọn), KHÔNG dùng lớp "mảnh Silva", không bảng màu xanh chàm. Một tông duy nhất: cam thương hiệu (`--brand`); `--accent` chỉ là bí danh của `--brand`.
- Tab: nền trượt cam nhạt, chữ cam, không viền, không gạch chân, không viên thuốc bo lớn.
- Cấm CSS sinh tự động ghi đè hàng loạt (đã gỡ khối D-130 700 dòng), cấm `display:contents` ghép lưới cho bố cục chính (gây chồng hàng khi dữ liệu thật nhiều).
- Ô trong bảng luôn là `table-cell`; nội dung flex đặt trong thẻ bọc bên trong để đường kẻ hàng không đứt.
- Kiểm tra: lint, sweep, kho_flow, ảnh dữ liệu lớn.

## D-137 (21/12 chiều, chủ dự án chốt phương án B)
- Nhà cung cấp gộp vào tab Sản phẩm. Trang Sản phẩm có 3 tab: "Sản phẩm của tôi", "Nguồn và so sánh giá", "Kho thủ công và sổ tài khoản". Nút nhà cung cấp (icon building-2) ở góc phải thanh công cụ thay nút tải lại, bấm để vào/ra tab so sánh.
- Bỏ hẳn mục Nhà cung cấp khỏi Cấu hình (không giữ giai đoạn chuyển). Sidebar trái phẳng như ban đầu: không cây con ở Cấu hình và Lịch sử.
- Biên lợi nhuận tính theo giá bán sau quy tắc giá (`calcPrice`), không theo giá bán hiện tại.
- Thứ tự nguồn của từng sản phẩm đổi bằng kéo thả (tay cầm 6 chấm) trong ngăn So sánh; lưu qua `PUT /api/admin/products/{id}` với `sources[].priority`. Nguồn trên cùng chạy trước.
- Ngăn So sánh: thẻ từng nguồn (tồn, nhịp đổi giá, giá vốn, giá bán dự kiến, biên lợi nhuận, Đổi nguồn chính hoặc Tích hợp vào web).
- Bảng lớn: cuộn thêm 80 dòng ở cuối, không dựng lại cả bảng; làm mới nền chỉ vẽ lại khi dữ liệu đổi; sự kiện máy chủ `admin` không tải lại cả trang khi đang ở tab Nguồn.
- Kiểm tra: lint, kho_flow.py (giữ vị trí cuộn), sweep trang admin-products-cmp và admin-products-led (PC, tablet, mobile).
- D-132..D-135 (so sánh nhiều nguồn, popup lịch sử, sắp xếp cột, popup nhà cung cấp) được thay thế bởi D-137 ở phần nhà cung cấp.

## D-138 Mockup popup sửa sản phẩm là chuẩn style cho cả tab Sản phẩm
- Chủ dự án chốt: các màn khác học theo mockup mới, không làm ngược lại. Một ô ảnh (bấm, kéo thả, dán, chỉnh xoay/tỉ lệ/cắt), bảng Nguồn hàng, bước Thêm nguồn nhúng trong popup, menu ⋯ có vạch ngăn và mục xóa đỏ.
- Chuẩn dùng chung: hàng 64px, ô icon 32px (`ed-ic`; nguồn API icon server, Kho riêng icon key nền san hô nhạt), tên 14/500, dòng phụ 12px xám, tag `CP.tag`, chip đếm `ed-cnt` ở tiêu đề, đầu cột chữ thuần (không mũi tên mờ, không nút lọc từng cột), nút Thêm nền san hô nhạt.
- Icon lọc là phễu (`funnel`, `ic('filter')`); lọc theo cột (Nguồn, Giá nhập, Tồn) nằm trong popover Lọc; menu hàng dùng `CP.menuPop`.
- Kiểm tra: lint.py sạch; mọi `ic('sliders-horizontal')` và `list-filter` trong catalog phải bằng 0 (grep).

## D-139 Danh sách Sản phẩm và Nguồn dùng một bộ thông số, không thẻ số, không dải chip
- Chủ dự án chốt lại: màn danh sách học theo mockup, không giữ style cũ (nút to, menu rộng, thẻ KPI, nhãn viên lặp lại công tắc).
- Hàng 52px (mobile 104px, hai tầng), đầu bảng 32px, tên 13/500, dòng phụ 12px là tên nguồn. Bảng Nguồn không có cột nguồn riêng. Cảnh báo (Bán lỗ, Hết hàng, Giá nhập đổi, Chưa gắn) là chữ và số ở tiêu đề, bằng 0 thì ẩn, bấm để lọc.
- Một popover lọc chung `CP.filterPop`, một đầu bảng `CP.head`, một menu `CP.menuPop` (236px). Chọn bộ lọc không đóng rồi mở lại popover.
- `CP.vlist` giữ nguyên hàng đang có, chỉ thay ô đổi nội dung. Không chớp nền khi có dữ liệu mới.
- Kiểm tra: `BASE=... python3 ai/kit/catalog_flow.py` (4 khung, có đo đè/tràn/số bị cắt).

## D-140 Nút trần (đang áp ở tab Sản phẩm, các tab khác chờ duyệt mockup)
- Chủ dự án ghét nút đóng hộp bo góc và khối nền chữ nhật khi rê chuột (kiểu shadcn, Postman). Nút thường: không hộp, không viền, không nền; icon 16px nét 1.5 và chữ 13/400; rê chuột chỉ đổi màu chữ sang san hô đậm trong 140ms. Đang chọn: chữ san hô đậm 500.
- Nút đặc san hô chỉ cho hành động chốt (Lưu, Gắn, Thêm tài khoản), mỗi màn một nút. Trạng thái là chữ màu, không phải viên. Ô tìm kiếm chỉ có một đường kẻ dưới.
- Kiểm tra: `.cp-card .btn-ghost` có `background-color` trong suốt và `border-width` 0 (catalog_flow.py).

## D-141 Mua hàng đi đúng "Ưu tiên" của từng sản phẩm
- `orders._fulfill` dùng `products.route` trước, để trống mới dùng thiết lập chung `pricing.routing`. Màn hình và lúc mua thật luôn cùng một nguồn. Kiểm tra: pytest `test_mua_that_theo_uu_tien_cua_san_pham`.

## D-142 (22/12) Gu của chủ dự án cho style admin mới (mockup "Style admin mới", chờ duyệt rồi mới áp)
- Thích: màu chữ và cách phối màu của mockup; bộ icon cũ (bánh răng `settings` cho Cấu hình, `headset` cho Hỗ trợ); ô chỉ số nền nhạt có icon; các mẫu combobox, danh sách thêm xóa dòng, mục gập mở, diễn biến từng bước, nhắc bằng @, danh sách mờ ở mép, đường dẫn.
- Ghét: thanh ngang màu xanh kèm % (đã cấm ở D-011, D-092), màn quá nhiều chữ giải thích, nút đóng hộp và khối nền chữ nhật khi rê chuột.
- Kiểm tra: lint và duyệt ảnh 340, 390, 768, 1280 trước khi báo xong.

## D-143 (22/12) Chọn nguồn và phòng rủi ro khi mua
- Uy tín của một mặt hàng nguồn = tỉ lệ giao đủ trừ tỉ lệ bảo hành trong 30 ngày, lấy từ đơn thật. Dưới `risk.src_min` (20) lần mua thì dùng số của cả nguồn; nguồn cũng chưa đủ thì chưa xếp hạng. Lỗi do ví hết tiền không tính cho nguồn. Mã: `backend/app/services/guard.py`.
- Ba cách mua cho từng sản phẩm hoặc đặt chung: Theo thứ tự, Rẻ nhất, Uy tín nhất. Mỗi thẻ cho thấy ngay sẽ mua từ đâu, giá nhập, lãi.
- Giới hạn: giá nhập vọt so với trung bình 7 ngày (`src_jump` 30%), giao lỗi (`src_fail` 15%), bảo hành (`sup_rate` 10%). `src_act`: `warn` chỉ báo (mặc định), `skip` tự bỏ qua nguồn. Giá nhập tối đa đặt riêng từng sản phẩm (`products.max_cost`) luôn chặn.
- Màn hình và lúc mua thật dùng chung `route()` và `guard.apply()`. Nhật ký đơn ghi rõ nguồn nào bị bỏ qua và vì sao. Cảnh báo gửi một lần khi nguồn vừa vượt giới hạn hoặc sản phẩm vừa hết nguồn mua được.
- Một chỗ đặt duy nhất: popup Quy tắc mua hàng (`CP.guard`), mở từ Sản phẩm, Nguồn, popup sửa và Cấu hình > Bán hàng. Tự lưu.
- Khách không bao giờ thấy số liệu nguồn. Kiểm tra: pytest test_catalog (uy tín, chặn, giá tối đa, giá vọt, cảnh báo, không lộ), catalog_flow.py.

## D-144 (22/12) Popup hay trang, thanh công cụ, cặp nút
- Không sổ thẻ trong bảng, không bảng trượt bên phải. Sửa nhanh một thứ thì dùng popup (sửa sản phẩm, quy tắc, kết nối). Việc cần tìm kiếm hoặc đọc dài thì nhúng trong trang hoặc chiếm trọn popup, có nút quay lại (Thêm nguồn, Kho riêng, chi tiết đơn, chi tiết khách).
- Bước Thêm nguồn ẩn ảnh, bảo hành, giá bán; chỉ còn tìm nguồn.
- Tìm kiếm và ô chọn lọc nằm bên trái, ngay sau tiêu đề. Bên phải chỉ có hành động. Không hiện dòng đếm "Đang lấy 1, Giao thiếu 1" ở tiêu đề; số đếm nằm trong ô chọn trạng thái.
- Hủy và nút chính cùng cao, cùng bo, đều có nền (Hủy nền xám nhạt). Không dùng danh sách thêm xóa dòng cho nguồn.
- Nhãn rủi ro nằm ở dòng phụ để tên không bị cắt.

## D-145 (22/12) Một bộ lõi giao diện cho cả quản trị và trang khách (thay D-079 phần thanh bên, D-098, D-126 phần bảng)
- `frontend/pipeline/kit.css` là nơi duy nhất đặt kiểu cho nút, ô nhập, ô chọn, checkbox, công tắc, bảng, ô chỉ số, thanh bên, khung trang, popup. CSS cũ (base, extra, support) bị gói vào `@layer old` nên không đè được bộ lõi; muốn đổi kiểu thì sửa kit.css, không thêm CSS lẻ, không cần `!important`.
- `build_css.py` là nơi duy nhất sinh app.css (build.py gọi nó ở bước cuối); tự cân dấu ngoặc và chặn chữ đậm hơn 500 trong CSS cũ.
- Chữ: 400 mặc định, 500 cho tên trang, tên mục, con số chính. Chữ trong bảng cùng một độ đậm.
- Ô nhập, ô chọn, ô ngày: nền nhạt, không viền, cùng `--h-ctrl`; quá 7 mục có ô tìm; mũi tên hai chiều; bàn phím lên xuống và Enter. Checkbox tự vẽ, không dùng của trình duyệt.
- Bảng: đầu bảng nền nhạt đục dính trên, vạch rất nhẹ. Màn từ 900px trở xuống mỗi hàng thành thẻ: tên ở trên, số xếp ba cột có nhãn nhỏ.
- Thanh bên: một danh sách phẳng, không nhóm, không thẻ quảng cáo; số chờ là chữ. Trang quản trị tràn khung, đầu trang 56px, tìm và lọc bên trái.
- Nguồn hàng luôn là icon `truck`, kho riêng là `key`. Kiểm tra: `ai/kit/core_check.py`, lint `supplier-icon`.

## D-146 (22/12) Quy tắc giá bán
- Cụ thể nhất thắng: giá riêng của sản phẩm, rồi quy tắc gán cho sản phẩm (`products.price_rule`), rồi quy tắc của danh mục, rồi quy tắc chung. Một danh mục chỉ thuộc một quy tắc.
- Ba cách tính: theo phần trăm, theo khoảng giá nhập (tối đa 4 khoảng), cộng tiền. Cách nào cũng có lãi tối thiểu. Làm tròn dùng chung.
- Màn sửa quy tắc cho xem giá mới của từng sản phẩm trước khi lưu. Bản tính phía màn hình (`CP.applyRule`) phải khớp `pricing.apply_rule`. Kiểm tra: pytest test_rule_*, catalog_flow "gia quy tac xem truoc = gia luu".

## D-147 (22/12) Cấu hình là cây mục, thông báo ở một chỗ
- `cfglay.js` giữ cây mục và ô Tìm cài đặt; `settings.js` giữ dữ liệu và tự lưu (D-105). Mỗi mục nhỏ chỉ hiện phần của nó.
- Mọi thứ về nhận tin nằm ở Cấu hình, Thông báo: Kênh gửi, Sự kiện, Mẫu thư, Giá nhập. Popup quy tắc không có phần nhận thông báo.
- Giá nhập đổi dưới ngưỡng thì không báo. Mỗi mặt hàng tối đa một tin một lượt; "đổi dồn dập" một lần trong cả khoảng giờ đã đặt. Pop-up giá nhập cách nhau tối thiểu 10 phút, nằm góc dưới. Không hiện pop-up "Bạn có N thông báo chưa đọc".

## D-148 (22/12) Mẫu thư gửi khách
- `backend/app/services/mailtpl.py`: 11 mẫu, chung một khung (logo, tựa, lời nhắn, bảng chi tiết, một nút chính, nút liên hệ, chân thư). Chủ shop sửa chữ ở Cấu hình, Thông báo, Mẫu thư hoặc bấm vào sự kiện. Chỉ lưu phần khác mẫu gốc.
- Nút chính mở đúng trang (`/#history`, `/#support`...). Ảnh gửi kèm trong thư (cid), dạng PNG vì Outlook không đọc webp. Luôn kèm bản chữ thường.
- Thư không bao giờ chứa mật khẩu hay chuyện nhập hàng. Kiểm tra: pytest test_mail_templates, test_mail_message_has_inline_images.

## D-149 (22/12) Logo con lười
- Mặt con lười trên nền cam san hô, dùng cho favicon.ico, favicon-32, icon-192, apple-touch-icon, logo.png và `img/mail/logo.png`. Không dùng lại logo.svg cũ. Đổi logo thì tăng `?v=` ở index.html, build.py, extra.css, modals.html, rail.js, splash.js, info.js.

## D-150 (22/12) Nền trắng, cam sáng, chữ và nét dày hơn một nấc, bấm không nhún (thay D-145 phần chữ và màu, D-124 phần xanh chàm)
- Nền trang trắng `#ffffff`, nền phụ xám trung tính lạnh, không dùng xám ngả vàng. Nền nút chính `--brand` #e04e08, chữ cam `--brand-hover` #c2410c (tương phản 5,2).
- Chữ: `--fw` 450 cho nội dung, `--fw-m` 550 cho nhãn, `--fw-b` 600 cho nút và tên trang. Không đậm hơn 600, không mỏng hơn 450. Phông Inter biến thiên tự lưu ở `static/fonts`, không tải từ Google. Nét icon 2.
- Bấm vào bất cứ thứ gì cũng không co, không nhún, không phóng to; chỉ đổi màu. Chuyển trang: trồi 8px trong 220ms; trang con trượt từ phải 280ms; quay lại trượt từ trái 240ms, `cubic-bezier(.32,.72,0,1)`.
- Kiểu theo màn nằm ở `frontend/pipeline/screens.css`. Kiểm tra: `core_check.py`, `ux_flow.py` "bam khong nhun".

## D-151 (22/12) Việc sửa dài thì nhúng thay bảng, không popup
- `CP.page(host, cls, html, hash)`: thay hẳn bảng bằng trang chi tiết, có nút quay lại, địa chỉ riêng (`#admin/products/12`), nút lui của trình duyệt về bảng, giữ vị trí cuộn, rời trang khi chưa lưu thì hỏi. Đang dùng: sửa sản phẩm, mẫu thư.
- Không ghi "Không mua được" ba lần; nói đúng một lý do (Hết hàng, Nguồn đang tắt...), chữ xám.

## D-152 (22/12) Cấu hình dùng tab ngang (thay D-147 phần cây mục, D-127); trang khách không khung bo
- Hàng tab chính có gạch chân trượt, mục con là hàng nút chữ ngay dưới. Máy tính, máy tính bảng thấy đủ 7 tab; điện thoại xếp lưới 4 cột, không vuốt ngang.
- Nhật ký: danh sách theo ngày, đổi mã số thành tên (`services/audit_view.py`), có tìm và lọc, tự cuộn. Sao lưu là mục con riêng.
- Đơn mua, Ví, Nạp tiền tràn khung, không viền bo quanh bảng. Kênh liên hệ nổi không hiện ở trang có bảng.

## D-153 (22/12) Mã QR, âm thanh, biên nhận
- Popup QR rộng 940px: mã 320px trên nền cam nhạt bên trái, đồng hồ lớn, giá trị thẳng một mép phải; nút sao chép đứng trước giá trị để không đẩy lệch hàng. Âm thanh ở `shell/sfx.js`: tạo mã, tích tắc mỗi giây, gấp ở 30 giây cuối, nạp xong, mua xong, hết hạn. Khách có nút tắt tiếng; âm lượng theo Cấu hình, Thông báo.
- Nạp thành công và mua thành công dùng chung một mẫu biên nhận (`shop/okpop.js`), không liệt kê các bước.
- Thư gửi khách: không lặp logo và tên ở đầu thư, sticker con lười theo từng loại thư, số tiền lớn, một nút, Gửi yêu cầu hỗ trợ trên web đứng trước. Zalo, Telegram, Gọi mặc định không hiện trong thư. Địa chỉ web lấy theo `core/site.py`.

## D-154 (22/12) Nguồn không được bỏ hàng trong im lặng (thay D-118)
- Bộ đọc nguồn phải trả về đủ mọi mặt hàng. Hàng cần thông tin của khách thì kèm `need`, màn Nguồn gắn nhãn "Cần email khách", cửa hàng hỏi email trước khi mua, mỗi đơn một email.
- Nguồn nhận tiền nhưng xử lý tay (trạng thái paid) thì phần đơn là `waiting`, hỏi lại theo mã đơn nguồn mỗi 60 giây, không mua lại. Nguồn hủy thì tự hoàn tiền.
- Bị 429 thì nghỉ đúng Retry-After. Mỗi bot Telegram trên canboso là một khóa, một nguồn riêng. Kiểm tra: pytest test_canboso_*, test_supplier_rate_limit_backoff.

## D-155 (22/12) Một kênh hỗ trợ, một bộ từ
- Kênh duy nhất là mục **Hỗ trợ** trên web, luôn icon `headset`. Nút nổi, banner, câu hỏi thường gặp, thư đều dẫn về đó. Zalo, Telegram, Hotline chỉ là thông tin ở chân trang; ngoại lệ là tài khoản bị khóa gửi yêu cầu.
- Từ dùng: vật là **yêu cầu hỗ trợ**; khách **gửi yêu cầu**; hai bên **phản hồi**; kết thúc là **đóng yêu cầu**. Không dùng: phiếu, ticket, phiên, cuộc trò chuyện, trao đổi, nhắn, trả lời, khiếu nại.
- Trạng thái theo thứ tự: Đã tiếp nhận (quản trị thấy Chờ phản hồi), Đã phản hồi, Đang xử lý (nhóm lọc của khách), Đã xử lý. Khách và quản trị thấy cùng một chữ, cùng một icon.
- Kiểm tra: lint `support-words`.

## D-156 (22/12) Mảnh, nhỏ gọn, rõ vùng (thay phần độ đậm và cỡ của D-150)
- Độ đậm chữ: `--fw` 400, `--fw-m` 500, `--fw-b` 550. Nét icon 1,75. Nút và ô chọn cao 32px trên máy tính, bo 8px.
- Ô nhập, ô chọn, nút phụ có viền mảnh `--line` trên nền trắng để thấy rõ ranh giới; không dùng khối nền xám mờ thay viền. Thanh bên có nền riêng rất nhạt `--side`. Chữ phụ `--muted` #667085, không nhạt hơn cho chữ cần đọc.
- Nút khóa: nền xám nhạt, chữ xám, không làm mờ cả nút bằng opacity.
- Cam nền `--brand` #d14706 (chữ trắng đạt 4,55); chữ cam luôn là `--brand-hover`, bước build tự đổi.
- Nút hỗ trợ nổi chỉ hiện với khách chưa đăng nhập ở màn từ 1400px. Nơi khác đã có mục Hỗ trợ.
- Kiểm tra: core_check (độ đậm, viền đồng nhất, lệch cột, nút nổi), state_check (tương phản).

## D-157 (22/12) Hiện ra chỉ mờ dần, không viền cam, điện thoại nhỏ gọn (thay D-150 phần chuyển trang)
- Trang, popup, thông báo hiện ra bằng mờ dần 120 đến 140ms. Không trồi từ dưới lên, không trượt ngang, không phóng.
- Mục đang chọn: nền `--brand-soft` và chữ cam, không viền cam, không bóng cam.
- Điện thoại dưới 768px: lề hai bên một số đo `--px` 20px (16px khi máy từ 360px trở xuống) cho mọi trang; nút và ô chọn 32px; tiêu đề 14px; hàng sản phẩm 88px.
- Kiểm tra: state_check "o dang chon khong vien cam", "hien ra chi mo dan", "le trai tu 16px".


## D-158 (22/12) Phong cách đã được chủ dự án duyệt (thay D-124, D-150, D-151, D-152, D-156, D-157 ở chỗ mâu thuẫn)
- Bố cục có khung, không kéo hết màn hình: trang khách 1120px, nạp tiền 1040px, tài khoản 560px, quản trị 1480px, Cấu hình xếp thẻ 1080px.
- Hiệu ứng học Apple, nhanh và một lần: menu bung từ nút 330ms lò xo không nảy, đóng 110ms; danh mục mở phóng từ thẻ vừa bấm; kéo thả nhấc thẻ rồi các thẻ khác dạt ra; bấm nút không nhún. Mọi hiệu ứng ở `core/motion.js` (`MOTION`), không viết keyframes lẻ.
- Icon trần, không ô nền màu. Icon trạng thái chờ có chuyển động nhẹ.
- Thẻ chuyển trang: chỉ có chữ, gạch chân bằng 95% bề rộng chữ, chữ thẻ đầu thẳng mép nội dung bên dưới.
- Ô chọn: chữ trong danh sách canh trái, sát icon.
- Banner: nền trắng, phía phải ngả cam rất nhạt một tông, lưới mờ. Không nhiều màu, không sticker.
- Popup mua: ngang 760px, cao tối thiểu 580px. Còn, đã bán cùng một hàng; bảo hành là dải riêng tông xanh dương ngay dưới; mô tả và hướng dẫn cuộn trong thân; giá và nút mua luôn ở đáy.
- Kiểm tra: align_check, core_check, state_check.

## D-159 (22/12) Kinh doanh trả lời năm câu hỏi (thay 8 góc nhìn cũ)
- Năm thẻ: Tổng quan, Sản phẩm, Khách hàng, Nguồn hàng, Dòng tiền. Mỗi con số chỉ xuất hiện ở một nơi. Bỏ thiết bị, trình duyệt và các dải số trùng.
- Khách lớn, khá, nhỏ tính theo tổng đã mua, cùng ngưỡng với trang Khách hàng. Tăng từ 300% trở lên ghi "gấp N lần".
- Mã: `admin/biz.js`, `pipeline/biz.css` (lớp `bz-`).

## D-160 (22/12) API đại lý
- `/api/v1`: balance, products, orders, topups, wallet. Khóa `mn_...` chỉ lưu dạng băm, hiện đủ đúng một lần, có quyền chỉ xem, giới hạn IP, tối đa 5 khóa. Đặt đơn bắt buộc `ref`, gửi lại cùng ref không trừ tiền hai lần. Khóa của bản API rất cũ không được chấp nhận.
- Đại lý không bao giờ thấy nguồn hàng, giá nhập. Tài liệu ở trang `#api`, mẫu mã sinh từ một bảng trong `shop/apidoc.js`. Quản trị: Cấu hình, Bán hàng, API đại lý.
- Kiểm tra: pytest test_partner.

## D-161 (22/12) Dữ liệu thử tách khỏi dữ liệu thật
- Khách `thu_...`, hàng `THU-...`, nguồn loại `trial`, giao dịch `THU...`. Khách thật không thấy hàng thử; tài khoản thử không mua được hàng thật. Xóa ở Cấu hình, Nhật ký, Dữ liệu thử; sao lưu trước khi xóa. Tự tạo đúng một lần ở lần khởi động đầu sau bản này.
- Nhận diện dữ liệu thử luôn kèm điều kiện tên không chứa "@". Kiểm tra: pytest test_trial.

## D-162 (22/12) Liên hệ và thông báo không che nhau
- Kênh liên hệ xếp dọc góc phải, bật kênh nào hiện kênh đó, logo thật của hãng, không gom một nút. Nhóm Zalo có thêm nhãn ba người. Chân trang không có Zalo, Telegram.
- Nút cuối là hỗ trợ đơn hàng, tự hiện một lời nhắn kèm con lười một lần mỗi phiên rồi thu lại. Lời nhắn hoặc thông báo hiện thì các kênh khác thu vào, hết thì bung lại.
- Điện thoại: trang có số tiền sát mép phải chỉ giữ nút hỗ trợ.
- Nút và ô tìm trong cùng một hàng luôn cao bằng nhau. Kiểm tra: align_check.

## D-163 (22/12) Thư
- Tiêu đề có nhãn loại: [Nạp tiền], [Đơn hàng], [Hoàn tiền], [Bảo hành], [Hỗ trợ], [Có hàng], [Tài khoản]. Chủ shop sửa tiêu đề thì nhãn vẫn tự thêm. Không đính kèm ảnh không dùng. Kiểm tra: pytest test_contacts_and_mail.

## D-164 (23/12) Căn mép trái, thanh bên trắng, popup mua kiểu cũ (thay chỗ trái trong D-158)
Mọi trang bắt đầu ở mép trái, không căn giữa. Thanh bên trắng, số dư ví ở đáy, icon và chữ mục đang chọn cùng màu. Popup mua ngang 760px, nhãn bảo hành nằm trong, không có dải bảo hành, không ghi "không kèm bảo hành". Kiểm: align_check.

## D-165 (23/12) Hỗ trợ dẫn về yêu cầu
Lời nhắn con lười có âm báo, bấm vào là vào Hỗ trợ kèm hướng dẫn ba bước. Mạng xã hội cho hợp tác. Popup hướng dẫn kiểu biên nhận.

## D-166 (23/12) Chi tiết là trang nhúng, không phải popup
Đơn, khách, sản phẩm, nguồn, tồn kho, tạo yêu cầu mở thành trang trong vùng làm việc, có nút quay lại nhớ từng bước (`admin/page.js`). Popup nhập liệu rộng 560px (`.modal.fm`). Kiểm: user_view BACK, SMALL, CLIP, SEL.

## D-167 (23/12) Không thanh ngang, dùng đường biến động
Bỏ mọi thanh ngang so sánh. Mỗi sản phẩm, khách, nguồn có đường nhỏ kiểu bảng giá (`kit.line`, dữ liệu `services/lines.py`), so kỳ trước. Trang chi tiết có biểu đồ, bấm ô số để đổi đường.

## D-168 (23/12) Điện thoại một lề, lọc không nhảy trang
Đường kẻ thụt đúng lề nội dung. Lọc, tìm giữ nguyên vị trí (`shell/keep.js`). Đơn và giao dịch là thẻ ba dòng. Kiểm: user_view EDGE, JUMP.

## D-169 (23/12) Màu theo nghĩa, tiến trình mảnh, dữ liệu đúng thực tế
Ô chỉ số nền trắng, mỗi loại số một màu trên mọi trang; cam chỉ cho nút và mục đang chọn. Tiến trình đơn là dòng thời gian 13px. Nguồn chỉ giao đủ hoặc thất bại. Kiểm: user_view TONE, FONT; pytest test_trial.

## D-170 (23/12) Đổi tab phản hồi ngay
Bấm mục nào ô cam trượt sang ngay (`kitSide`, chỉ transform), trang dựng ở khung hình sau. Quản trị vẽ từ dữ liệu đang có rồi tải nền. Cấm `:has()` ở gốc trang (`body:has`, `.m-shop:has`), dùng cờ `lay-on`, `nf-on` do `shell/slide.js` đặt. Kiểm: user_view MENU.

## D-171 (23/12) Quản trị lấp đầy bề ngang, trang chủ khách vãng lai căn giữa
Năm ô chỉ số; cột phụ `xl` chỉ có khi rộng từ 1500px và bị gỡ hẳn khỏi bảng khi hẹp hơn (`xlFit`). Bảng cuộn trong khung. Kiểm: user_view GAP, ROLL.

## D-172 (23/12) Thứ tự tin nhắn hỗ trợ
Ảnh gửi lúc tạo yêu cầu nằm chung lời nhắn đầu (`say` với `first`), phản hồi tự động và sticker đứng sau, ở phía hỗ trợ. Nút Hủy chữ đỏ (lớp `no`). Kiểm: pytest test_supwallet, user_view CHAT.

## D-173 (23/12) Tài liệu API kiểu GitBook
Mỗi lệnh một trang, Request và Response. Mã `shop/apidoc.js`, `api.css` lớp `ad-`.

## D-174 (23/12) Sổ ví từng nguồn
Bảng `sup_ledger`, `services/supwallet.py`. Số dư tăng ngoài đơn là lần nạp, giảm ngoài đơn là trừ khác; đã nạp + trả lại - đã mua - trừ khác = còn lại. Tiền nạp trước khi theo dõi được suy ra, chủ shop ghi lại từng lần nếu muốn. Kiểm: pytest test_supwallet.

## D-175 (23/12) Logo riêng cho từng nguồn, một cách gọi
`kit.src(id, cỡ)` ở `admin/srclogo.js`: 40 hình, 12 màu, tự gán theo mã nguồn, đổi được hoặc dùng chữ cái đầu. Trên giao diện gọi là nguồn hàng, không gọi nhà cung cấp hay NCC.

## D-176 (23/12) Ảnh hướng dẫn chụp từ web đang chạy
`ai/kit/guide_shots.py` chụp và khoanh nút cần bấm, làm mờ mã QR và số tài khoản. Kiểm: user_view TOUR cho hướng dẫn từng bước.

## D-177 (23/12) Dữ liệu lớn để thử
`jobs/trial_big.py`: 19 nguồn, 48 sản phẩm, 160 khách, hơn 3.400 đơn. Tự nạp một lần trên máy chạy `start_web.bat` (DEV_RELOAD=1); máy chủ thật không bao giờ tự có. Xóa chung nút với dữ liệu thử.

## D-178 (23/12) Chi tiết là popup, chỉ bảng cuộn
Thay trang nhúng của D-151, D-165 ở quản trị. Khung `PP` trong `admin/page.js`. Kiểm: `scroll_check.py`, user_view SMALL, ROLL.

## D-179 (23/12) Logo nguồn dịu
Khung bo, nền pha 13% màu, hình cùng tông trầm (`--sl0..11` cùng độ sáng, độ rực thấp). Thay màu rực của D-175.

## D-180 (23/12) Tài liệu API năm mục
Thay D-173.

## D-181 (23/12) Máy soi lỗi hiển thị
`eye_check.py`: chữ đè, chữ cắt, tiêu đề trong suốt, đậm quá 600, lạc phông, lặp số, nút nổi che nút bấm, ở bốn khổ màn hình.

## D-182 (23/12) Bớt khung bo, bớt trùng
Tài khoản một cột chia bằng đường kẻ; Thông báo sát trái, bỏ chuông lặp; Kinh doanh phẳng như tab khác; đầu trang danh mục không đếm sản phẩm.

## D-183 (23/12) Thông báo giá nhập không làm phiền
Một mặt hàng một loại tin trong 6 giờ, chỉ vào chuông. Thông báo nổi phía quản trị ở góc trên phải.

## D-184 (23/12) Danh sách dài tải theo cuộn
Chỉ tải khi bảng cuộn gần đáy, mỗi lần đúng một trang mới, không tải lại từ đầu (`shell/automore.js`, `loadOrders`).

## D-185 (23/12) Tạo khóa API một chạm, tài liệu kiểu GitBook
Bấm Tạo khóa là ra khóa ngay tại chỗ, không hỏi tên, quyền hay địa chỉ IP; khóa vừa tạo tự điền vào mã mẫu. Danh mục và tiêu đề có icon, hai cột chữ và mã, hộp gợi ý, thẻ trang trước sau. Kiểm: `owner_check.py`, test_key_one_tap.

## D-186 (23/12) Hết hàng phủ đen mờ
Lớp đen trong suốt phủ kín ảnh sản phẩm, nhãn Hết hàng nằm trên. Kiểm: `owner_check.py`.

## D-187 (23/12) Thẻ đơn trong Hỗ trợ hiện đủ tài khoản
Rộng tới 820px, chữ dài thì xuống dòng, không dấu ba chấm. Kiểm: `owner_check.py` với email 69 ký tự.

## D-188 (23/12) Bảng nguồn tối đa bảy cột
Một dòng mỗi nguồn, không dòng chữ phụ. Chữ tình trạng chỉ hiện khi có vấn đề; số ngày đủ mua đổi màu khi sắp cạn. Đã nạp, đã mua, lỗi giao, bảo hành xem trong popup. Kiểm: `owner_check.py`.

## D-189 (23/12) Popup nguồn: hình trước, chữ sau
Thay phần nguồn của D-178. Trái là vòng tròn ví (còn, đã mua, đã nạp), phải là bốn ô số và biểu đồ, dưới là tab và bảng ít cột. Phần trên dưới 40 chữ, mỗi con số một lần, không câu giải thích. Lớp CSS `.ngp-*`. Kiểm: `owner_check.py`.

## D-190 (23/12) Dữ liệu lớn chắc chắn vào được máy cá nhân
Tự nạp khi mở bằng start_web.bat, hoặc khi chạy trên Windows với `PUBLIC_URL` là localhost. Có thêm nút Nạp dữ liệu lớn ở Cấu hình, Dữ liệu thử. Máy chủ thật vẫn không tự nạp. Kiểm: test_dev_box.

## D-191 (23/12) Giao đủ một lần hoặc hoàn đủ tiền, không giao lẻ
Lập kế hoạch đủ số lượng rồi mới mua. Một nguồn lo được cả đơn thì dùng một nguồn, không thì gộp nhiều nguồn. Ví nguồn thiếu: chưa mua gì, khách thấy Đang chuẩn bị hàng kèm giờ hẹn, quản trị nhận chuông, email, Telegram ghi rõ nạp bao nhiêu vào nguồn nào và nơi thay thế. Nạp xong hoặc nhập tay tài khoản là giao đủ. Quá giờ (mặc định 120 phút) hoặc khách hủy thì hoàn đủ. Nguồn từ chối số lượng nào thì bỏ nguồn đó, không thử giảm số; hết nguồn thì hoàn ngay. Tài khoản lỡ mua cất vào Kho riêng bán lại. Khách không thấy chữ nguồn, API, ví nhập. Kiểm: `test_hold.py`.

## D-192 (23/12) Mỗi bot canboso là một nguồn riêng
Cùng tên miền nhưng khóa quyết định người bán, nên danh sách hàng khác nhau. Có sẵn nguồn MITA SHOP 98, chỉ cần dán khóa. Dán trùng khóa thì báo tên nguồn đang dùng. Giới hạn theo IP dùng chung cho mọi khóa: chia đều lượt gọi, bị phạt theo IP thì tất cả cùng nghỉ. Kiểm: `test_canboso_two_shops_two_keys`, `test_canboso_ip_penalty_and_errors`.

## D-193 (23/12) Hỗ trợ không thiệt cho hai bên
Thẻ đơn có số đơn, số lần yêu cầu của khách và lãi của đơn. Hoàn một phần tự tính theo ngày đã dùng, tự viết câu nhắn, báo đơn còn lãi hay lỗ. Mẫu Thiếu ngày, Chờ hàng, Cần kiểm tra kỹ; nhóm Nhắn nguồn chỉ sao chép, không chèn vào chat của khách.

## D-194 (23/12) Phân chia lợi nhuận trong Kinh doanh (không dùng chữ "ăn chia")
Một kỳ đang chạy, bấm Tất toán là chụp lại toàn bộ số liệu rồi sang kỳ mới từ 0, không xóa gì; kỳ cũ xem được mãi, lọc theo năm. Tiền chia = doanh thu đã trừ hoàn, trừ tiền nhập (gồm hàng đổi bảo hành), trừ thưởng nạp, trừ chi phí tự kê. Chia theo số phần, khớp từng đồng. Đơn cũ hoàn sau khi chốt thì bù trừ vào kỳ đang chạy. Kỳ lỗ chuyển sang kỳ sau. Bấm nhầm thì mở lại được kỳ vừa chốt. Kiểm: `test_share.py`, `owner_check.py`.

## D-195 (23/12) Tạm dừng bảo hành từng khách
Khách trục lợi thì tạm dừng quyền gửi yêu cầu, vẫn mua bình thường. Bấm ở menu khách hoặc popup thông tin khách, mở lại cũng ở đó. Máy tự khóa theo ngưỡng thì quản trị luôn có chỗ mở lại. Kiểm: test_war_off_toggle.

## D-196 (23/12) Ba ngôn ngữ: Việt, Anh, Thái
Chữ gốc là tiếng Việt, bản dịch ở `frontend/pipeline/lang.tsv`, dựng bằng `lang.py`, trình duyệt chỉ tải gói khi chọn tiếng đó. Thêm chữ mới thì thêm dòng vào lang.tsv. Thư, Telegram và chữ khách tự gõ giữ nguyên tiếng gốc. Kiểm: `lang_check.py`.

## D-197 (23/12) Chủ cửa hàng thấy đúng như khách
Trang Cửa hàng khi quản trị đăng nhập giống hệt khi chưa đăng nhập, không lẫn hàng thử. Hàng thử chỉ hiện với tài khoản thu_. Kiểm: test_admin_storefront_same_as_guest.

## D-198 (23/12, sửa 24/12) Chỗ của nút sáng tối, chuông, ngôn ngữ, tài khoản
Trang khách trên PC: bốn nút nằm góc phải trên trang Cửa hàng, có thêm nút Quản trị với chủ cửa hàng; KHÔNG đưa xuống thanh bên. Trang quản trị: sáng tối, chuông, ngôn ngữ ở đáy thanh bên. Ngày 23/12 AI tự gom xuống thanh bên khi soát lỗi, chủ dự án không yêu cầu và bắt trả lại. Mép phải các trang thẳng nhau, chừa chỗ cho nút liên hệ. Kiểm: `owner_check.py`.

## D-199 Tài liệu API gọn, tiêu đề bảng dính không hở (thay phần thẻ và hộp màu của D-185)
- (Đã thay bằng D-205) Trang API chỉ còn: khóa của bạn, gọi thử, bốn lệnh gọi. Không thẻ lặp lại danh mục, không hộp cảnh báo màu, không nút trang trước/sau, không vòng số bước, không khung viền quanh mã. Điều cần nhớ là một dòng chữ xám. Điện thoại: năm tab vừa một hàng, không cuộn ngang.
- Tiêu đề bảng dính không được để lọt chữ phía trên ở mọi mức phóng: bảng có tiêu đề dính dùng border-collapse separate. Kiểm: `ai/kit/gap_check.py`.

## D-200 Hỗ trợ trên điện thoại chỉ cuộn danh sách
- Ô tìm, bộ lọc và đầu trang đứng yên; chỉ các dòng yêu cầu cuộn. Không kẻ dọc mép phải. Nút xuống tin mới nhất luôn nằm trên tin nhắn. Kiểm: `ai/kit/sup_scroll.py`.

## D-201 Gương mờ bật tắt được
- Cấu hình, Cửa hàng, Giao diện: một công tắc, một thanh kéo Trong đến Mờ, có khung xem trước. Mặc định tắt. Lưu ở `shop.glass_on`, `shop.glass` (0 đến 100), áp cho cả khách và quản trị.
- Chỉ đổi nền của lớp nổi (popup, menu, thông báo, thanh chọn hàng loạt, đầu trang điện thoại). Không đổi bố cục, bo góc, màu, chữ. Nền đặc tối thiểu 54% để chữ luôn đọc được. Máy bật giảm trong suốt thì dùng nền đặc.
- Lớp nổi mới phải thêm vào danh sách ở khối 63 của `polish.css`. Kiểm: `ai/kit/glass_check.py`.

## D-202 Khách không hủy được đơn đang chuẩn bị (thay phần khách tự hủy của D-191)
- Đơn chờ nạp ví nguồn: không có nút Hủy ở popup, Lịch sử; đường API khách tự hủy đã gỡ. Quản trị vẫn Hoàn tiền được. Quá giờ hẹn vẫn tự hoàn đủ.
- Kiểm: test_hold.py (khách gọi trả 404), core_check không thấy chữ Hủy đơn ở trang khách.


## D-203 Bấm tiêu đề màn quản trị là mở video hướng dẫn
- Kinh doanh, Đơn hàng, Giao dịch, Khách hàng, Sản phẩm, Nguồn, Cấu hình: bấm tiêu đề. Tổng quan và Hỗ trợ không có tiêu đề riêng: bấm lại mục đang chọn ở thanh bên. Đang ở tab con nào thì video mở đúng đoạn đó.
- Tiêu đề giữ nguyên hình dáng: không con trỏ khác, không gạch chân, không icon, không chú thích. Chủ dự án tự nhớ.
- Popup có nút toàn màn hình và danh sách đoạn để nhảy; đóng là dừng. Video ở `backend/app/help`, chỉ quản trị xem được. Đổi màn nào thì quay lại video màn đó.
- Giọng nam vui, câu ngắn, khoanh vùng nhỏ kèm thẻ ghi con số nên đặt.
- Kiểm: `ai/kit/help_check.py`, `backend/tests/test_help.py`.

## D-204 Tài liệu API là cho mọi người, không câu dặn dò thừa
- Tên hiển thị là "Tài liệu API" (khách) và "API" (quản trị, cột Mua qua). Không gọi là "API đại lý": ai cũng có thể nối.
- Giao diện không viết câu răn dạy kiểu "Giữ khóa ở máy chủ, đừng đặt trong trang web". Chỉ ghi điều người dùng cần để làm xong việc.
- Kiểm: lint `noi-dung-thua`.

## D-205 (24/12) Tài liệu API dùng Swagger UI chính thức (thay phần trang API của D-180, D-185, D-199)
- Nhúng Swagger UI bản gốc ở `frontend/static/vendor/swagger` (Apache-2.0, giữ tệp LICENSE), trong shadow DOM. Chỉ chỉnh phông, lề, chỗ chạm; không vẽ lại màu và bố cục.
- Đầu trang một hàng: tên trang bên trái, nút Tạo khóa API bên phải. Không ô Servers, không Authorize, không nhãn phiên bản. Mỗi tài khoản một khóa; có rồi thì nút thành Đổi khóa (khóa cũ ngừng ngay). Rời trang thì quên khóa.
- Mở lệnh nào là gọi thử được ngay, chưa có khóa trong tay thì dùng phiên đăng nhập (`KHOA_CUA_BAN` là chữ giữ chỗ). Mua hàng phải hỏi lại vì trừ tiền thật.
- Thêm hoặc đổi đường `/api/v1` thì sửa `spec()` trong `apidoc.js` và `lang.tsv`. Kiểm: `test_apidoc.py`, `owner_check.py`.

## D-206 (24/12) Không tự dời chỗ thành phần
- Khi soát lỗi hoặc trau chuốt, không chuyển nút, menu, thanh công cụ sang chỗ khác nếu chủ dự án không yêu cầu. Thấy nên dời thì hỏi trước. Kiểm: `owner_check.py` đo vị trí cụm công cụ.

## D-207 (24/12) Màu icon theo việc của nút
- Nút phụ và mục menu: icon thêm, xác nhận, đổi mới xanh lá; xem, sửa, sao chép, gửi, tải, kết nối, hỗ trợ xanh dương; tiền (ví, hoàn tiền, quy tắc %) vàng đậm; xóa, từ chối, đăng xuất đỏ. Chữ giữ màu thường, nền không tô. Nút chính vẫn cam chữ trắng. Khối 66 của `polish.css`, dựa trên lớp `i-<tên icon>`.
- Tăng xanh lá, giảm đỏ. Chưa có số liệu trong kỳ thì không ghi "giảm 100%".

## D-208 (24/12) Dữ liệu phải về dưới 100ms
- Đọc cơ sở dữ liệu dùng một kết nối giữ sẵn mỗi luồng (`database._reader`). Không vẽ mã QR cho lần nạp đã xong. Khách được tải sẵn Lịch sử lúc rảnh. Kiểm: `test_fast.py`, `speed_check.py`.

## D-209 (24/12) Chữ hiện đủ, không lặp, không trong suốt
- Tên, email, nội dung thông báo xuống dòng chứ không cắt "...". Riêng mô tả ở thẻ sản phẩm tối đa ba dòng vì popup mua hiện đủ. Kiểm: `tidy_check.py`.
- Phần dính (tiêu đề bảng, thanh nút) luôn nền đặc, kể cả khi bật gương mờ; popup có bảng gần như đặc (98%), popup thường 95%. Kiểm: `opaque_check.py`.
- Cùng một thông báo trong 6 giờ chỉ báo một lần. Nhật ký không lặp tên người và tên việc. Mặt hàng trùng tên sản phẩm thì ghi "Đã gắn". Khách ngoại tuyến thì để trống.
- Điện thoại, tablet: kênh liên hệ hiện ở đầu trang Cửa hàng, cuộn xuống xem hàng thì thu vào để không che giá và nút mua.

## D-210 (24/12) Nạp tiền gọn
- Ô nhập số tiền 200px, cạnh đó là Thực nhận dạng chữ, nút chuyển khoản bên phải; không kéo ô và thanh ra hết bề ngang. Thẻ chọn tiền và thẻ ưu đãi luôn cao bằng nhau. Kiểm: `owner_check.py`.
- Tab chỉ có một gạch chân. Kiểm: `tidy_check.py` mục bar.

## D-211 (24/12) Logo nguồn mới (thay D-176)
- 29 hình khối đặc hai sắc trắng tự vẽ (`srclogo.js` MK) trên 12 màu tươi `--sl0..11`. Hình cũ đã lưu tự đổi sang hình mới, màu giữ nguyên. Kho riêng dùng hình nhà kho màu xám.
## D-212 (24/12) Hạng khách và avatar
- Kim cương (gem), Vàng (crown), Bạc (medal), Chưa mua (user-plus); định nghĩa một chỗ ở `kit.RK`. Ngưỡng Vàng, Kim cương ở Cấu hình > Ví và thưởng.
- Avatar: ảnh Google nếu có; không có thì hình người vẽ theo tên đăng nhập (10 nền, 6 kiểu tóc, 4 màu da), cùng một khách luôn ra cùng một hình.
## D-213 (24/12) Ô chung trong bảng
- `core/cells.js`: logo sản phẩm, avatar, Mua qua (Web, API, Đổi mới có icon và dấu hỏi), mã đơn đậm bốn số cuối. Không viết lại kiểu riêng ở từng bảng.
## D-214 (24/12) Mỗi cài đặt một nơi
- Bỏ mục Giá và nguồn khỏi Cấu hình: quy tắc giá bán, quy tắc mua hàng mở ở Sản phẩm > Quy tắc. Tìm ở Cấu hình vẫn ra và dẫn tới đó.
- Số lượng hiển thị, mua từ nguồn nào: đặt trong trang sửa từng sản phẩm; chọn nhiều sản phẩm thì đặt cùng lúc ở nút Thiết lập.
- Ngưỡng bảo hành của nguồn chỉ còn ở Quy tắc mua hàng, bỏ bản lặp ở Quy tắc lãi và bảo hành (Kinh doanh).
## D-215 (24/12) Làm việc nhóm
- Tab cuối của Kinh doanh, hai mục: Lịch và trao đổi, Phân chia lợi nhuận. Một danh sách người dùng chung. Năm loại lịch: Họp, Việc, Nghỉ, Bệnh, Rảnh. Tin ghim là ghi chú chung.
- Chọn một ngày dùng `kit.day`, cùng bảng với bộ lọc thời gian. Không bắt gõ ngày.
## D-216 (24/12) Vẽ lại đúng phần đổi
- `kit.patch` so từng dòng, chỉ thay dòng khác. Chat, danh sách yêu cầu, bảng đơn, khách, giao dịch đều dùng. Cấm gán lại innerHTML cả khung khi chỉ thêm một dòng.
- Kiểm cả nhóm D-211 đến D-216: `ops_check.py`, `test_team.py`.
## D-217 (24/12) Thông báo khớp với tính năng
- Danh sách sự kiện và kênh mặc định nằm một chỗ: `database.EVENTS`. Sự kiện nào cũng tới chuông (trước đây đơn lỗi, nguồn lỗi, rủi ro, bảo mật, hết hàng chỉ gửi Telegram).
- Bảng chia bốn nhóm: Cần xử lý ngay; Bán hàng; Kho, giá, an toàn; Làm việc nhóm. Kênh chưa nối thì công tắc nhạt và có lối bấm sang nối. Giá nhập đổi không có pop-up.
- Nhóm: giao việc, đổi lịch, sắp tới giờ, quá hạn, có người nghỉ, lịch buổi sáng, quỹ, tin nhắn. Ai khai email hoặc Chat ID Telegram thì nhận thẳng phần của mình. Mỗi lời nhắc gửi đúng một lần (`team_sent`).
## D-218 (24/12) Quỹ thử nguồn
- Góp, rút, mua thử (quỹ trả hoặc một người ứng), kết quả Đang thử, Ngon, Kém, Lừa. Lỗ chia theo số phần của những người cùng chịu tại lúc ghi. Tổng phần còn lại của mọi người luôn bằng tiền trong quỹ.
- Bù lỗ từ lợi nhuận tạo chi phí Thử nguồn ở kỳ đang chạy. Xóa chi phí đó thì khoản lỗ quay lại quỹ.
- Kiểm: `test_team.py`, `ops_check.py`.
## D-219 (24/12) Tầng chồng lớp dùng biến
- `--z-page` 30 (khung nội dung) < `--z-dock` 42 (nút liên hệ) < `--z-rail` 90 (thanh menu) < `--z-full` 95 (trang phủ kín, chat khi đang gõ) < `--z-drawer` 100 (popup) < 1200 trở lên (bảng thả, chuông, tin nổi). Không gõ số cứng cho phần tử `position: fixed` dưới 100.
- Kiểm: `layer_check.py`, lint `tang-lop`.
## D-220 (24/12) Video
- Giọng nam có sẵn, xưng "sếp", ý chính tô cam và đọc chậm hơn, khoanh vùng kèm thẻ thông số. Một video tổng thể có mục lục, và một video cho mỗi mục, bấm tiêu đề trang là mở đúng phần đang xem.
- Kiểm: `help_check.py`.
## D-221 (24/12) Marketing đơn giản
- Một màn, bốn tab: Gửi thư, Kho email, Mẫu thư, Tài khoản Gmail. Gửi là chọn số lượng, chọn mẫu, bấm Bắt đầu gửi. Không chiến dịch, không từng bước, không trường, khoa, khóa hay nhật ký nguồn.
- Mặc định chỉ gửi cho người chưa nhận (D-226 thêm gửi lại theo nhóm). Lỗi tạm thì về kho để lượt sau gửi lại, hộp thư hỏng và người hủy nhận thì không gửi nữa. Mỗi lúc một lượt, mọi Gmail đang nối cùng gửi, mỗi Gmail 60 thư mỗi giờ.
- Chỉ dùng Gmail. Sai mật khẩu ứng dụng thì báo ngay lúc thêm và không tự đăng nhập lại (thử sai nhiều lần Google khóa).
- Khung, tab, bảng, thẻ dùng của Kinh doanh (`biz.css`); `marketing.css` chỉ có phần riêng. Điện thoại gom nút trên dòng vào nút ba chấm.
- Kiểm: `test_marketing.py`, `sweep.py` bốn trang admin-marketing.
## D-224 (24/12) Nguồn chuyên món gì
- Sửa nguồn chỉ có một ô chữ Chuyên: `capcut, canva`. Không chip, không logo, không chấm điểm ở đây. Gõ tên `Kho A_capcut,canva` cũng tự tách. Mua thử thấy ngon trong Quỹ thử nguồn thì tự điền.
- Trang Nguồn và Thêm nguồn mặc định sắp Đề xuất: còn hàng, chuyên món đó và đã thử ngon lên đầu, thử kém hoặc lừa xuống cuối. Cạnh tên nguồn hiện chữ nhạt các món chuyên.
- Bảng nguồn trong trang sửa sản phẩm ghi tên nguồn trước, tên hàng chỉ hiện khi khác tên sản phẩm.
- Kiểm: `spec_check.py`, `test_srcspec.py`.
## D-222 (24/12) Nạp tiền
- Ô nhập trọn hàng, giới hạn nạp ghi cùng dòng nhãn, chân thẻ là số thực nhận cạnh nút chuyển khoản; điện thoại nút trọn hàng.

## D-230 (24/12) Tên miền đặt một chỗ
- Cấu hình > Cửa hàng > Tên miền là nơi duy nhất. Mọi liên kết trong thư, Telegram, Marketing (`{{web}}`), mẫu trả lời (`{web}`), API, webhook, ảnh chia sẻ và liên kết sản phẩm (`#shop/<mã>`) dựng từ `site.base()` ở máy chủ và `SITE()` ở trình duyệt. Không viết cứng tên miền, không ghép từ `location.origin`.
- Đổi tên miền thì chữ gõ tay có tên miền cũ (thông báo, chính sách, mẫu thư, mô tả, hướng dẫn) tự sửa theo. Không đụng email, tên miền con khác, địa chỉ nguồn hàng, khóa và thư đã gửi.
- Ba nơi bên ngoài phải tự dán lại: dịch vụ báo biến động số dư, hai mục trong Google Cloud. Trang này liệt kê sẵn kèm nút sao chép.
- Kiểm: `test_domain_change_everywhere`, `test_no_hardcoded_domain`.
## D-231 (24/12) Làm việc nhóm tối giản (thay D-215, D-218 và phần chia của D-194)
- Hai mục: Lịch và Tiền chung. Lịch chỉ có Rảnh, Bận, Họp; bấm một ngày rồi chọn cho từng người, lưu ngay. Không giao việc, không tin nhắn, không ghi chú ghim, không quỹ thử riêng, không bảng loại chi phí.
- Tiền chung: ghi Góp hoặc Chi, máy tự chia. Mỗi người nhận = tiền đã góp + phần của mình trong (lãi bán hàng - khoản chi). Trả trước bằng tiền túi thì tính là đã góp. Chia xong lưu lại rồi bắt đầu từ 0.
- Dữ liệu cũ (chi phí, quỹ thử, lịch nghỉ, việc) tự chuyển sang, bảng cũ giữ nguyên. Lịch nghỉ, bệnh, việc hiện là Bận.
- Chỉ báo ba loại: lịch họp đổi, sắp họp, góp chi chia.
- Kiểm: `test_team.py`, `test_share.py`, `ops_check.py`, `owner_check.py`.
## D-225 (24/12) Mẫu thư sửa ngay trên thư
- Thư là các khối (đầu thư, tựa, chữ, ảnh, bảng giá, nút, ghi chú, liên hệ, vạch, mã HTML), dựng ở `design.py`; trình soạn dùng đúng bản dựng đó (`edit=True`) nên thấy sao gửi vậy. Dáng phiếu báo giá, ghi "Báo giá", không giả hóa đơn đã thanh toán.
- Dòng gắn sản phẩm lấy tên, giá, ảnh đang bán lúc gửi. Ảnh, icon, logo gửi kèm trong thư (cid), không phụ thuộc web. Icon thư là PNG ở `static/img/mail` (`i-*` icon, `s-*` mạng xã hội). Kênh liên hệ bật tắt riêng từng mẫu.
- Kiểm: `test_marketing.py` (blocks, attach, social, live price).
## D-226 (24/12) Lượt gửi, trạng thái, số lần gửi
- Mỗi email ở đúng một trạng thái: Chưa gửi, Đang chờ gửi, Đã gửi, Không gửi được. Số lần gửi là cột số riêng, không trộn vào trạng thái. Bấm email xem mọi lần gửi.
- Lập lượt: nhóm theo số lần đã gửi, số lượng, mẫu, giờ bắt đầu, khung giờ, tốc độ; mặc định bỏ người mới nhận trong 7 ngày và người đã nhận đúng mẫu đó. Khung Kiểm tra trước khi gửi nói rõ lọc còn bao nhiêu, bao giờ xong, thư có gì dễ vào thư rác.
- Trần 500 thư mỗi 24 giờ cho Gmail thường (Google), tăng dần 50, 80, 120, 180, 260, 350, 450; Google chặn thì nghỉ 24 giờ. Từ 30 thư mà hỏng từ 8% thì tự tạm dừng. Đọc thư báo lỗi và thư xin hủy trong hộp Gmail gửi (IMAP, chỉ đọc) để loại địa chỉ.
## D-227 (24/12) Kho Gmail như một bảng tài liệu
- Mọi ô hiện thẳng, kể cả mật khẩu; sửa tại chỗ, rời ô là lưu; không giấu sau nút ba chấm. Chỉ quản trị thấy, trong cơ sở dữ liệu vẫn mã hóa. Tải CSV, Excel đúng thứ tự cột lúc nhập nên nhập ngược lại được ngay; mỗi lần tải ghi Nhật ký.
- Dưới 1200px mỗi Gmail là một thẻ, đủ mọi ô.
## D-228 (24/12) Lô email
- Lúc nhập email ghi được Tên lô (ví dụ "Khoá K22 DTU"), không bắt buộc. Trùng tên (không phân biệt hoa thường) là cùng một lô. Email đã có sẵn trong kho chỉ được đánh dấu thêm, không nhân đôi; một email có thể ở nhiều lô.
- Kho: tên lô hiện dưới địa chỉ email, lọc theo lô, các con số tình trạng tính theo lô đang lọc; đánh dấu lô cho email có sẵn bằng ô chọn. Xóa lô chỉ bỏ dấu, email vẫn còn.
- Gửi thư: ô Lô email chọn một hoặc nhiều lô, chỉ hiện khi kho có lô. Kết quả từng lượt ghi tên lô, lô xóa rồi vẫn còn tên. Kiểm bằng `test_marketing.py::test_lots`.
## D-229 (24/12) Hộp thư Zalo của đội
- Quản trị nối nhiều tài khoản Zalo bằng mã QR; hộp thư gộp mọi tài khoản hoặc xem riêng từng tài khoản. Mọi tin lưu trong cơ sở dữ liệu của web, ảnh và tệp chép về `data/zalo`.
- Ai được cho phép thì đăng nhập web bằng tài khoản của họ, chỉ thấy mục Zalo. Người phản hồi đầu tiên tự nhận hội thoại; đang có người gõ thì người khác thấy tên.
- Tin gửi lỗi giữ nguyên trong khung kèm nút Gửi lại, không mất. Web tắt giữa lúc gửi thì báo lỗi chứ không tự gửi lại, tránh khách nhận hai lần.
- Không gửi hàng loạt. Mỗi tài khoản tối đa 30 lần tìm số mỗi giờ, 20 lời mời kết bạn mỗi ngày.
- Thư viện zca-js là bản không chính thức, ghim đúng phiên bản trong `backend/zalo/package-lock.json`. Khung, bong bóng, ô soạn dùng chung lớp `sp-*` với Hỗ trợ. Cảm xúc vẽ bằng icon của kit, không dùng emoji. Kiểm bằng `test_zalo.py` với bản giả `zca_fake.mjs`.
## D-232 (24/12) Ảnh minh chứng cho khoản Chi
- Cạnh ô Chi cho việc gì có nút ảnh: chọn nhiều ảnh, chụp từ điện thoại hoặc dán từ bộ nhớ tạm. Không bắt buộc. Khoản đã ghi thì thêm ảnh sau ngay trên dòng, bấm ảnh nhỏ để xem lớn.
- Tối đa 6 ảnh mỗi khoản, máy tự thu nhỏ còn 1600px. Ảnh nằm ngoài `/uploads`, chỉ quản trị xem được, chia tiền xong vẫn xem lại được.
- Kiểm: `test_proof_photos`.
## D-233 (24/12) Video hướng dẫn kể một câu chuyện
- Cả video chỉ có ba nguồn, đặt tên theo món: Canva Hà Nội, Canva Sài Gòn, CapCut Đà Nẵng; ba khách Lan, Nam, Hoa. Mỗi ví dụ dùng lại đúng các tên này, số tiền tròn dễ nhẩm. Không quay trên bộ dữ liệu lớn.
## D-234 (24/12) Marketing: đợt gửi và kho email, làm trong trang
- Tab đầu là danh sách Đợt gửi: tên, tình trạng, đã gửi trên tổng, lỗi, bắt đầu, kết thúc (đang chạy thì ghi Dự kiến). Tạm dừng và gửi tiếp ngay ở dòng. Không ghi ai tạo.
- Nhiều đợt chạy cùng lúc. Nhịp gửi tính theo từng Gmail nên các đợt chia lượt nhau, không làm Gmail gửi nhanh hơn. Email đã vào đợt này thì đợt khác không lấy. Giờ dự kiến xong tính cả phần chia Gmail. Kiểm bằng `test_runs_in_parallel`, `test_forecast`.
- Bấm một đợt là mở trang riêng (không popup): kết quả, từng email, và cài đặt của đợt đó (tên, giờ gửi, tốc độ, Gmail dùng). Đổi là lưu và áp dụng ngay. Mẫu thư, giờ hẹn chỉ đổi khi chưa gửi thư nào. Kiểm bằng `test_run_settings`.
- Tạo đợt: chỉ hỏi lô, số lượng, nhóm, mẫu, lúc bắt đầu; phần còn lại nằm trong Tùy chọn thêm. Chọn lô thì số lượng tự điền.
- Nhập email nằm sẵn bên trái Kho email, không popup; tên lô bỏ trống cũng được. Dưới đó là danh sách lô, bấm để lọc. Thay phần popup nhập và ô lọc Số lần gửi của D-226, D-228.
## D-235 (25/12) Marketing: một ô gửi, Gmail tự chia, không lọc bằng dãy thẻ
- Không trình bày kiểu dãy thẻ Tất cả, Đang gửi, Hẹn giờ, Tạm dừng, Đã xong. Trang Đợt gửi gồm: ô gửi (lô, mẫu, số lượng, nút Gửi), thẻ các đợt đang chạy, bảng đã xong, cột Gmail bên phải cho thấy từng Gmail đang làm gì. Lọc ở Kho email và Tài khoản Gmail dùng một ô chọn Tình trạng.
- Một Gmail tại một lúc chỉ chạy một đợt. Gmail rảnh tự được giao; có đợt mới thì đợt giữ nhiều tự nhường cho đều; Gmail lỗi hay hết lượt tự được thay; không còn Gmail thì đợt chờ rồi tự chạy. Đợt chọn riêng Gmail thì được ưu tiên và không phải nhường. Kiểm bằng `test_runs_share_gmail`, `test_more_runs_than_gmail`.
- Mỗi email nhận chỉ nằm trong một đợt đang chạy và chỉ một Gmail gửi tới. Lô vừa gửi xong hoặc đang chạy thì ô gửi báo rõ.
- Thay phần chia lượt chung Gmail và trang Tạo đợt riêng của quyết định trước.
## D-236 (25/12) Thư mời xem trang, không nút Mua ngay
- Thư mời bằng một dòng chữ: "Xem chi tiết và tham khảo thêm tại motnghin.vn", cả dòng bấm được. Không mặc định nút Mua ngay; ai cần nút thì tự đổi trong thanh công cụ của khối đó. Mẫu cũ còn chữ mặc định thì tự đổi, chữ người soạn tự viết thì giữ.
- Tựa thư có logo sản phẩm (lấy từ sản phẩm hoặc tải lên). Khối Liên hệ luôn có câu "Cần hỗ trợ thêm, liên hệ qua" và tên cạnh từng icon. Kiểm bằng `test_letter_invites`.
## D-237 (25/12) Hộp thư là một thẻ của Marketing, nối thẳng với đợt gửi và kho email
- Thẻ thứ hai trong Marketing, không có mục riêng ở thanh bên; số chưa đọc nằm ở Marketing và ở thẻ. Bố cục quen như Gmail: mục thư bên trái, danh sách, mở thư ngay trong trang, ô phản hồi luôn ở đáy. Dưới 1150px mục thư thu vào ô chọn. Mỗi cuộc thư có địa chỉ riêng (`#admin/marketing/thu/<id>`): F5 vẫn mở, nút quay lại về đúng nơi đã bấm.
- Phản hồi hiện ở mọi nơi có email đó và bấm là mở để phản hồi: thẻ đợt gửi, bảng Đã xong, số Phản hồi trong trang đợt, tình trạng Có phản hồi trong Kho email, lịch sử của một email. Trong thư bấm ngược lại được đợt gửi và lô.
- Mục Cần phản hồi là khách viết sau cùng. Phản hồi xong tự rời mục, gửi lỗi thì vẫn còn.
- Chỉ lấy thư của khách: thư nối với thư hệ thống đã gửi (`campaign_logs.msgid`) hoặc từ người đã nhận thư. Thư riêng khác không tải nội dung, không lưu. Gmail mở chỉ đọc; đã đọc, gắn sao, lưu trữ, xóa chỉ nằm ở web.
- Phản hồi đi đúng từ Gmail đã nhận, đúng luồng, tính vào hạn mức ngày. Thư lỗi giữ lại kèm Gửi lại, web không tự gửi lại. Câu mẫu dùng chung với Zalo.
- Lượng lớn: lọc theo đợt, lô, Gmail; tìm không dấu qua FTS5; chọn cả danh sách đang lọc; đọc 8 Gmail một lúc, Gmail có gửi hoặc có khách trong 3 ngày đọc mỗi phút, còn lại 15 phút; nhiều thư tới cùng lúc gộp một thông báo.
- HTML của khách chạy trong khung sandbox không script. Kiểm bằng `test_mailbox.py` và sweep `admin-mail`, `admin-mail-open`.
## D-238 (25/12) Marketing: dán email rồi bấm Gửi, cài đặt chung một lần
- Ô gửi chỉ có người nhận, mẫu thư và nút Gửi. Người nhận: dán hoặc chọn file, tick lô trong kho, tick dòng ở Kho email, hoặc danh sách của một đợt cũ. Tên lô và số lượng không bắt buộc. Không còn tên đợt, giờ bắt đầu, chọn Gmail, nhóm nhận ở từng đợt.
- Giờ gửi, tốc độ, khoảng nghỉ, không gửi trùng mẫu, tăng dần: đặt ở Cài đặt chung (`marketing_settings`), dùng cho mọi admin và áp ngay cho đợt đang chạy. Mặc định giờ hành chính 8h đến 17h mọi ngày.
- Danh sách dán vào tự thành một lô mang tên admin đã nhập (`email_lots.owner`); đợt chỉ gửi đúng người vừa dán, kể cả khi trùng tên lô cũ. Xem trước không ghi gì vào kho.
- Đợt gửi, Kho email, Mẫu thư, Gmail cùng một kiểu: ô tìm và nút ở đầu trang, hàng lọc 56px, bảng với nút icon ở cuối dòng. Nhập email mở ngay trên bảng, không popup. Soạn mẫu là trang riêng, thanh công cụ cố định phía trên thư, không nổi đè lên chữ.
- Danh sách chọn (combo): nền đặc, thẳng mép với ô bấm, ô rộng từ 180px thì danh sách rộng bằng ô. Kiểm bằng sweep `popover-khop-o-bam`.
## D-239 (25/12) Nguồn hàng trong Kinh doanh là một bảng quản trị
- Không rải thẻ đề xuất (Nên ưu tiên, Nên nạp thêm...) vì nguồn càng nhiều càng rối. Một bảng, ba góc nhìn: Nguồn (mỗi nguồn một dòng, cột Vấn đề nằm ngay cạnh tên), Vấn đề (mỗi việc một dòng, có chi tiết, kéo dài bao lâu, nút xử lý), Giá nhập đổi. Tìm và lọc theo tình trạng dùng chung một thanh.
- Máy chủ trả đủ mọi vấn đề (`sup_issues`), gấp xếp trước, không cắt bớt. Thay phần gợi ý ở D-174.
## D-240 (25/12) Làm việc nhóm: góp rồi tất toán từng đợt
- Mở ra là Góp và chia: tiêu đề Đợt kèm ngày bắt đầu, ba khối Lợi nhuận, Mỗi người nhận (đã góp, phần lãi, nhận về), Góp và chi (kèm ảnh minh chứng), dưới cùng là bảng Các đợt. Lịch họp là thẻ thứ hai. Thay cách trình bày ở D-231, cách tính giữ nguyên.
## D-241 (25/12) Zalo cho nhiều quản trị
- Không có người phụ trách, không có nút Xong. Ai gửi thì tên người đó nằm dưới tin và ở dòng xem trước. Chờ phản hồi tự hết khi đã gửi tin, thả cảm xúc hoặc quá một ngày.
- Cá nhân và Nhóm tách hai thẻ, số chưa đọc riêng; nhóm không tính vào số cần phản hồi ở thanh bên.
- Mỗi tài khoản một cảm xúc trên một tin: bấm cái khác là đổi, bấm lại hoặc bấm dấu x là bỏ. Kiểm bằng `test_fail_retry_undo_react`.
- Khách trên web: một dòng tên, ví, số đơn; đổi khách bằng ô tìm có kết quả ngay. Không chữ dặn dò, không cảnh báo dài trong Zalo.
- Quản trị thêm khai ở `ADMIN_MORE` (mặc định cauadmin, diemadmin), tạo một lần cùng mật khẩu với quản trị chính, mỗi người tự đổi. Kiểm bằng `test_more_admins`.
## D-242 (25/12) Thông báo nổi và danh sách chọn
- Thông báo nổi luôn nằm trên cùng bên phải, ngay dưới hàng chuông, ngôn ngữ, Quản trị, ở cả trang khách và quản trị. Không đặt ở đáy.
- Danh sách chọn rộng tối thiểu bằng ô bấm, mép thẳng nhau, cách 4px, viền mảnh bo 10px. Kiểm bằng `ai/kit/pop_check.py`.
## D-243 (25/12) Người trong nhóm là tài khoản có sẵn
- Làm việc nhóm không có ô gõ tên: tìm trong tài khoản của hệ thống (tên, tên đăng nhập, email, số điện thoại) rồi bấm Thêm. Chưa gõ gì thì gợi ý các quản trị chưa vào nhóm. Tài khoản bị khóa không hiện.
- Tên, ảnh, email lấy theo tài khoản và đổi theo. Trong nhóm chỉ sửa số phần khi chia và nơi nhận tin. Rời nhóm rồi thêm lại thì về đúng dòng cũ, còn nguyên tiền đã góp.
- Người nhập tên tay từ bản trước vẫn giữ, có nút Gắn tài khoản. Kiểm bằng `test_members_are_system_accounts`.
## D-244 (25/12) Hỗ trợ ghi rõ quản trị nào đã nhắn
- Dưới tin và ở dòng xem trước hiện ảnh, tên tài khoản quản trị đã gửi (`claim_msgs.actor`), tin cũ tìm lại trong Nhật ký. Khách không thấy tên, chỉ thấy "Hỗ trợ" (`for_guest`).
## D-245 (25/12) Bộ sản phẩm gốc và hàng thử
- `services/starter.py` tạo một lần 6 sản phẩm (CapCut 7 ngày, 14 ngày, 1 tháng, 1 năm; Canva 1 tháng, 1 năm) có sẵn mô tả, bảo hành. Chưa gắn nguồn thì khách không thấy. Thêm một lần 8 mẫu thư, dòng giá gắn với sản phẩm.
- Bảng Sản phẩm ẩn hàng thử khi đã có hàng thật, có dòng "N hàng thử đang ẩn" để mở. Bộ lọc có Khách đang thấy, Bật mà khách chưa thấy. Dữ liệu thử chỉ gồm CapCut và Canva.
## D-246 (25/12) Số đã bán là số thật
- Trang khách và màn sửa sản phẩm chỉ đếm đơn đã giao, không cộng số giả lập (nối D-056). Thẻ sản phẩm hiện "Đã bán N" từ 10 trở lên. Kiểm bằng `test_starter_products`.
## D-247 (25/12) Trang Tài khoản có lại ví và đơn hàng
- Mọi tài khoản, kể cả quản trị: Đã nạp, Đã dùng, Còn lại và 5 đơn gần nhất.
## D-248 (25/12) Chú giải khi rê chuột dùng chung một khung
- Từ điển ở `core/hint.js` (tên cột, tên ô), nút thì ghi `data-tip`. Khung `.tipbox` nền sáng, viền mảnh, bo 9px. Không dùng `title=` của trình duyệt.
## D-249 (25/12) Gmail: cất tài khoản và nối là một việc
- Một popup: thông tin tài khoản ở trên, cách nối ở dưới (Mật khẩu ứng dụng, Đăng nhập Google, Chỉ lưu). Mật khẩu ứng dụng đứng đầu vì không có hạn; đăng nhập Google để Testing thì 7 ngày phải làm lại. Có cả hai thì dùng mật khẩu trước, hỏng mới tới Google.
## D-250 (25/12) Marketing phủ hết màn hình
- Đợt gửi: chưa có đợt nào thì ô dán chiếm trọn, có rồi thì bảng cuộn bên dưới. Kho email mỗi người một hàng: tên, lô, tình trạng, đã gửi, phản hồi, mẫu, Gmail gửi, lần cuối. Tên lấy từ danh sách dán, cột Tên của file, hoặc từ thư khách phản hồi.
## D-251 (25/12) Nhiều tài khoản Zalo
- Dải ảnh tài khoản ở đầu danh sách: Tất cả hoặc từng tài khoản, có số chưa đọc. Xem gộp thì ảnh nhỏ ở góc cho biết tin tới tài khoản nào; đầu hội thoại và ô soạn ghi tài khoản đang dùng.
## D-252 (25/12) Làm việc nhóm có Giao việc (thay phần "không giao việc" của D-231)
- Gõ việc, bấm chọn người trong nhóm, chọn hạn. Người làm nhận thông báo. Các tài khoản quản trị tự vào nhóm một lần khi nhóm còn trống.
## D-253 (25/12) Video theo giao diện mới
- 28 đoạn, thêm Zalo, Nối Gmail, Kho email và gửi thư, Giao việc. Bấm tiêu đề tab hoặc mục đang mở ở thanh bên là mở đúng đoạn. Kiểm: `help_check.py`.
## D-254 (25/12) Dọn dữ liệu để bán thật (thay D-177, D-190 phần tự nạp)
- Cấu hình, Nhật ký, Sẵn sàng bán: xóa khách, đơn, nạp tiền, hỗ trợ, nhật ký, hàng và nguồn thử. Giữ quản trị, cấu hình, Gmail, Zalo, nguồn, sản phẩm, kho riêng, tiền vào thật chưa khớp. Lưu bản riêng ở `data/backup/truoc-khi-don-...` trước. Dùng một lần rồi khóa (`live_at`). Kiểm: `test_zready.py`.
- Web không bao giờ tự nạp dữ liệu thử.
## D-255 (25/12) Mật khẩu quản trị
- Mở lại web không đặt lại mật khẩu; chỉ đặt khi `ADMIN_PASS` trong .env vừa đổi.
## D-256 (25/12) Rà trước khi bán
- `services/ready.py` chỉ đọc: mật khẩu mặc định, bán lỗ do thưởng nạp, giá theo nguồn rẻ bất thường, ví nguồn thiếu, chưa bảo hành, chưa mô tả, tên viết tắt, ngân hàng, kênh báo, https.
## D-257 (25/12) Sau Cloudflare
- Lấy địa chỉ thật của khách khi yêu cầu tới từ cloudflared trên cùng máy; cookie tự bật Secure khi khách vào bằng https.
## D-258 (26/12) Marketing: thư viết tay, một lần mỗi người
- Mẫu thư là thư thường, văn phong thân mật; không khung quảng cáo, không mạo nhận quen biết hay cùng trường, giá lấy từ sản phẩm đang bán. Trình soạn có định dạng, liên kết, ảnh, tệp.
- Mỗi email chỉ nhận một lần; danh sách toàn người đã nhận thì hỏi trước khi gửi lại (409 `again`). Xóa rồi nhập lại vẫn nhớ. Kiểm: `test_marketing.py`.
- Mỗi Gmail mặc định 100 thư mỗi ngày, giữ một kết nối cho nhiều thư, bị Google tạm giữ thì nghỉ 15 phút. Gmail lỗi thì cả dòng chữ đỏ; "Kiểm tra" thử cả gửi lẫn đọc.
- Hộp thư chỉ có Tất cả, Hộp thư đến, Cần phản hồi, Đã gửi. Không gắn sao, lưu trữ, thùng rác. Kiểm: `test_mailbox.py`.
- Gmail bỏ Đăng nhập Google và Chỉ lưu (thay phần đó của D-249).
- Bảng: tiêu đề cột một hai chữ (Đợt, Trạng thái, Đã gửi, Phản hồi, Lỗi, Xong); hôm nay chỉ ghi giờ; lỗi vài chữ. Người gửi, người nhận có ảnh: lấy ảnh tài khoản trên web, không có thì dùng hình vẽ.
## D-259 (26/12) Tài khoản
- Danh sách có cả quản trị. Tạo được user hoặc quản trị kèm mật khẩu; mật khẩu quản trị từ 8 ký tự và không lưu bản đọc được. Không tự khóa chính mình. Giao dịch ngân hàng chưa khớp xóa được sau khi xác nhận và không tính vào số nào; đã cộng tiền khách thì không xóa.
## D-260 (26/12) Bật là hiện
- Sản phẩm bật thì trang chủ thấy ngay, chưa có nguồn hay hết hàng thì ghi "Sắp có". Nguồn hàng có nút "Chỉ giữ nguồn này", có xác nhận và bản lưu.
## D-261 (26/12) Làm việc nhóm là một thẻ riêng
- Tab Trao đổi, Giao việc, Góp và chia, Lịch họp. Ghi thu chi ngay trong khung chat và vào đúng sổ. Báo việc về email từng người. Đang đứng ở trang nhóm thì không bật khung thông báo nhóm. Kiểm: `test_teamchat.py`.
## D-262 (26/12) Ô chọn không viền cam
- Ô chọn giữ khung chữ nhật viền xám; khi chọn chỉ đổi nền nhạt và màu chữ, viền không đổi. Ô chỉ số có màu ngay từ đầu, bấm không đổi nền.
## D-263 (26/12) Dải ngang phải tới được mục cuối
- Dải tab, dải lọc dài hơn màn: tay vuốt, chuột kéo và lăn chuột đều cuộn; kéo không tính là bấm. Một bộ xử lý chung ở `core/motion.js`. Kiểm: `strip_check.py` (320, 360, 390, 768).
## D-264 (26/12) Khách đến từ đâu, bấm đâu trong thư cũng mở web
- Trang Khách hàng có cột và bộ lọc "Đến từ": Gmail (rê chuột thấy đợt nào) hoặc Tự đến. Ghi một lần lúc tạo tài khoản, không đổi về sau.
- Lúc gửi, mọi chỗ trong thư thành liên kết tới `/g/<số đợt>`; đường dẫn không mang email người nhận. Giữ nguyên dòng Hủy nhận thư và liên kết chủ tự gắn tới Zalo, Facebook. Mã ở `services/origin.py`, `marketing/wholelink.py`. Kiểm: `test_v18.py`.
## D-265 (26/12) Phòng chung: một màn cho cả nhóm
- HĐQT (trước là Làm việc nhóm) có 3 tab: Phòng chung (màn hình máy chủ, nói chuyện, ai có mặt, trao đổi), Công việc (Giao việc, Báo lỗi, Lịch họp), Góp và chia. Thay cách chia tab của D-261.
- Màn hình máy chủ do chính web chụp, chỉ gửi ô vừa đổi; không ai xem thì không chụp. Tiếng đi qua máy chủ, không cần cài gì.
- An toàn: chỉ tài khoản chủ web bật chia sẻ và cho phép điều khiển. Bật từ xa phải có người bấm Có ở hộp hỏi trên máy chủ. Mật khẩu quản trị dễ đoán thì không bật được. Quyền điều khiển không nằm trong bộ cấu hình chung. Mọi lần bật, tắt, cho phép đều ghi Nhật ký.
- Kiểm: `test_room.py`, `ai/kit/room_check.py` (màn hình giả, không đụng chuột phím thật).
## D-266 (26/12) Báo lỗi
- Mô tả, chỗ bị lỗi, ảnh; web tự ghi khổ màn, trình duyệt và lỗi mã gần nhất. Mỗi lỗi là một thư mục trong `data/bao-loi/<số>` có `mo-ta.md` và ảnh. Người sửa đọc thẳng thư mục đó hoặc bấm Tải về lấy tệp nén. Sửa xong thì đổi trạng thái, xóa thì chuyển sang `da-xoa`.
## D-267 (26/12) Nói thành chữ
- Mọi ô soạn tin (Hỗ trợ hai phía, Zalo, nhóm, báo lỗi) có nút mic, dùng bộ nhận giọng nói của trình duyệt theo ngôn ngữ đang chọn. Khung soạn mới có lớp `.sp-pt` là tự có nút, không viết lại. Trình duyệt không hỗ trợ thì ẩn nút.
## D-268 (26/12) HĐQT đứng đầu, Góp và chia gọn
- Làm việc nhóm đổi tên thành HĐQT, icon bắt tay (khác icon Khách hàng), đứng đầu thanh bên, trước Tổng quan.
- Góp và chia chỉ để xem số từng đợt và tất toán: một dải số, bảng thành viên, các khoản, đợt đã tất toán. Ghi thu chi ở Phòng chung. Đợt đang chạy chỉ hiện ở đây, không nhắc lại ở khung bên của Phòng chung hay trong bảng đợt cũ.
- Khung bên của Phòng chung: việc cần làm và các quản trị khác vừa làm gì.
## D-269 (26/12) Ô soạn tin hai tầng, xem trước tệp
- Hỗ trợ, Zalo, HĐQT dùng chung `.sp-pi`: chữ ở trên cao từ 58px, hàng dưới là nút cộng (gom công cụ), mic, nút gửi. Khung mới chỉ cần đặt nút vào `.sp-pt`, `core/preview.js` tự gom.
- Tệp chờ gửi gắn `${pv(f)}` là bấm xem được: ảnh, video, âm thanh, PDF, chữ; phím mũi tên để chuyển.
## D-270 (26/12) Không có ảnh thì dùng hình mặc định của Google
- Chữ cái đầu của địa chỉ trên nền màu, một địa chỉ một màu ở mọi nơi. Bỏ hình người vẽ sẵn, thay cho luật "không avatar chữ cái". Luôn truyền email làm hạt giống cho `gav()`, không truyền tên.
## D-271 (26/12) Mẫu thư có hình, danh sách kiểu hội thoại
- `marketing/pictures.py`: 8 mẫu có ảnh sản phẩm, biểu tượng, giá, nút; thêm một lần. Mẫu viết tay giữ nguyên.
- Danh sách mẫu: ảnh, tên, tiêu đề, dải lọc theo nhóm; thư xem trong khung trắng giữa màn.
- Gmail có nút Gửi thử tới địa chỉ tự điền; vừa nối xong thì mở sẵn ô này.
## D-272 (26/12) Thanh cuộn dọc
- Mọi bảng và danh sách dài trên máy tính có thanh cuộn dọc mảnh, thấy được. Thay luật "không hiện thanh cuộn" với bảng. Kiểm: `vscroll_check.py`.
## D-273 (26/12) Nhiều người chia sẻ màn hình
- Ai trong HĐQT cũng chia sẻ được màn hình của mình từ trình duyệt máy tính; xem lưới tất cả hoặc phóng to một màn. Chỉ màn hình máy chủ điều khiển được. Khóa, đặt lại mật khẩu, đăng xuất là ra khỏi phòng ngay và mất quyền điều khiển.
## D-274 (26/12) Thẻ sản phẩm một dòng mô tả; màn có bảng dài thì chỉ bảng cuộn
- Mô tả trên thẻ đúng một dòng ở mọi khổ. Hàng chưa có giá thì không hiện 0đ.
- Máy tính: khung ngoài đứng yên, chỉ bảng cuộn, đầu bảng luôn thấy. Thêm một lớp bọc quanh bảng thì phải truyền chiều cao xuống. Kiểm: `nest_check.py`.
- Chữ kiểu in đậm lạ trong tên hàng của nguồn tự về chữ thường khi hiển thị (`plainT` trong `app.js`).
## D-275 (26/12) Cuộc họp trong Phòng chung giống Google Meet
- Vào họp có mic ngay, camera tắt sẵn. Mỗi người một ô, đang nói thì viền xanh. Bốn nút tròn ở dưới: mic, camera, chia sẻ màn hình, rời họp. Có người chia sẻ thì màn hình lớn ở trên, ô người thành dải dưới.
- Chỉ người đang họp xem được camera. Rời họp là tắt camera. Camera 480px, khoảng 12 hình mỗi giây, không ai xem thì không gửi.
- Thanh trên chỉ hiện người chưa vào họp, không lặp người đã có ô.
## D-276 (26/12) Cột Online gần nhất, bảng thẳng hàng
- Khách hàng: cột Online gần nhất lấy lúc rời web, đang mở web thì hiện Đang online và tự đổi không cần tải lại. Cột Trạng thái chỉ còn Hoạt động hoặc Đã khóa.
- Tên và dòng phụ giống nhau thì chỉ hiện một. Cột nút dồn mép phải, nhãn có biểu tượng cùng tâm với chữ. Kiểm: `row_check.py`.
- Quản trị đăng nhập thay thì không tính khách đó online.
## D-277 (26/12) Tài khoản của khách không lặp đơn hàng
- Bỏ Đơn hàng gần đây, thêm nút Lịch sử cạnh Nạp tiền.
## D-278 (26/12) Đọc giao dịch Vietcombank
- Trang trống, trang bảo trì, chặn gọi dồn, mất mạng là chập chờn: tự thử lại, chờ 10, 20, 40, 80, tối đa 120 giây. Dưới 5 phút không báo. Quá 5 phút báo một lần, nối lại được báo một lần.
- Phiên hết hạn thì đăng nhập lại ngay trong lượt. Ngân hàng từ chối mật khẩu thì ngừng hẳn đến khi sửa, tránh khóa tài khoản.
- Còn giao dịch mới thì đọc tiếp trang sau; gián đoạn lâu thì đọc lùi tối đa 3 ngày. Một giao dịch lỗi không chặn giao dịch sau.
## D-279 (26/12) Họp mở từ khung chat, tải lại không mất
- Nút máy quay ở ô soạn mở họp; dấu cộng có Chia sẻ màn hình (chia sẻ là vào họp luôn). Mỗi cuộc họp để lại một thẻ trong khung chat, họp xong thẻ ghi thời lượng và người tham gia.
- Mở họp: báo trên web cho mọi quản trị, gửi thư cho người không mở web, 10 phút chỉ báo một lần.
- Đổi trang vẫn họp: chân thanh bên hiện LIVE, thời gian, ai đang nói, nút mic và nút rời; điện thoại là nút nhỏ trên đầu. Tải lại trang tự vào lại đúng mic, camera. Chia sẻ màn hình từ trình duyệt thì phải bấm lại, trình duyệt bắt buộc vậy. Rớt mạng chờ 40 giây mới coi là họp xong.
- Chưa vào họp vẫn xem trước được màn hình và camera (ảnh nhỏ mỗi 1,5 giây). Người đang họp thấy ai đang xem trước. Thay ý "chỉ người đang họp xem được camera" của D-275.
## D-280 (26/12) Thư báo nội bộ một khung chung
- Đầu thư: ảnh đại diện 40px sát mép trái, thẳng với tựa, bảng và nút; tên và giờ gửi ngay bên cạnh; hình động nhỏ riêng từng loại bên phải (`img/mail/n-*.gif`, vẽ bằng script). Tựa 17px là câu tin đầy đủ kèm giờ hoặc số tiền, bảng không nhắc lại. Lịch họp để giờ lên đầu. Nút nền nhạt chữ cùng màu loại thư, không khối đặc. Không chân thư.
## D-281 (26/12) Ảnh quản trị theo tên ở mọi nơi
- `kit.adm(tên)` ra ảnh kèm tên; `gav()` tự nhận ra quản trị nên ở đâu cũng một ảnh, một màu. Đã dùng ở Nhật ký, đợt gửi, việc đã xong, Hỗ trợ, Zalo, HĐQT.
- Ô soạn tin: phần chữ 44px, hàng nút bên dưới; chưa gõ gì thì không tự giãn.
## D-282 (26/12) Từ ngữ theo tinh thần đội
- Không viết "giao việc", "giao cho", "người làm". Viết "công việc mới", "phụ trách", "người tạo". Thư: "Đội ngũ có công việc mới".
## D-283 (26/12) Mọi việc của đội làm ngay trong ô chat
- Dưới ô nhập chỉ còn tệp, họp ngay, chia sẻ màn hình, mic. Trên ô nhập là bốn nút có chữ giống hàng Hoàn tiền ở Hỗ trợ: Góp chi, Công việc, Báo lỗi, Lịch họp. Bấm một cái là đổi ô nhập sang việc đó, Enter là xong, để lại thẻ trong chat.
- Tab Công việc không còn thẻ con: Cần làm, Sắp họp, Lỗi cần sửa. Mỗi mục đúng một dòng: tên, ảnh người phụ trách, nhãn. Chi tiết, sửa, xóa nằm trong popup khi bấm vào. Việc đã xong, lỗi đã sửa thu lại sau một dòng. Lịch tháng mở bằng nút lịch.
- Đánh dấu xong thì gạch ngang rồi mờ đi.
- Thêm loại việc mới thì thêm vào `MODE` trong `teamchat.js`.

## D-284 Mục mới đổi màu chữ, thẻ của mọi quản trị một kiểu (26/12 15:02, 15:20)
- Không gắn nhãn chữ Mới. Việc hoặc lỗi mới trong 24 giờ thì tên đổi màu thương hiệu, mở ra xem là về màu thường (`kit.isNew`, `kit.saw`, nhớ theo từng máy). Trạng thái chỉ là chữ màu, không ô nền: Quá hạn đỏ, Đang sửa vàng, Đã sửa xanh.
- Thẻ trong ô chat dùng chung một khung trắng rộng 300px dù ai gửi: icon và loại màu, giá trị bên phải, nội dung, dòng cuối là ảnh kèm tên (`kit.adms`).
- Bốn nút trên ô nhập luôn có icon màu: Góp chi vàng, Công việc xanh dương, Báo lỗi đỏ, Lịch họp tím, kể cả khổ 320.
- Kiểm: `room_check.py`, `align_check.py`.

## D-285 Họp: một nút Vào họp, giờ và LIVE ở đầu khung (26/12 15:25, 15:30, 15:36)
- (Thay bằng D-290) Khung xem trước ở thanh bên, nút Vào họp riêng và nút chiếu màn hình ở ô soạn đã bỏ.
- Giữ luồng: đồng hồ dò trong worker, quá 12 giây không nghe máy chủ thì nối lại; mỗi tab một mã nên nối lại không sinh ghế thừa; tải lại trang tự vào lại; đang chia sẻ màn hình thì trình duyệt hỏi trước khi rời trang.
- Hiệu ứng đang diễn ra: `kit.wave` (ba vạch sóng), vòng lan quanh ảnh người đang họp. Kiểm: `room_check.py`.

## D-286 HĐQT gọn, ít chữ (26/12 15:43)
- Trên ô nhập chỉ có bốn nút; không thanh việc, không cột phụ bên phải. Số việc, số lỗi còn lại nằm cạnh icon ở đầu trang.
- Chọn người phụ trách chỉ bằng ảnh.
- Tên mục "Lịch", không "Lịch họp".
- Ngày cùng năm thì bỏ năm. Thẻ chat không lặp tên người gửi.

## D-288 HĐQT ba tab: Phòng chung, Lịch, Góp và chia (26/12 16:11, 16:12)
- Không còn tab Công việc. Đầu trang HĐQT chỉ một nút có số (26/12 16:55), bấm là hiện popup `workOpen`: Công việc, Báo lỗi, Đã xong, Thành viên; mỗi dòng ô đánh dấu, tên, ảnh người, ngày. Mỗi lúc chỉ một loại.
- Lịch là lịch tháng đầy màn (`#tmBox`), bấm ngày để xem, thêm họp, đánh dấu rảnh bận.
- Góp và chia: đợt và khoảng ngày gộp trong một nút kiểu ô chọn ngày; ba thẻ Lợi nhuận, Mỗi người nhận, Góp và chi. Dòng số kiểu icon xám, tên, số có màu ở mép phải (`.bk-li`), chủ dự án khen kiểu này.
- Tạo việc, báo lỗi, đặt lịch, ghi tiền làm ở Phòng chung.
- Không dùng thanh trượt `.tm-seg` để đổi mục trong HĐQT; dùng tab gạch chân `.utabs.bz-t` như mọi nơi (26/12 16:19).

## D-289 Thư nội bộ căn trái, không ảnh; chia sẻ màn hình một nút (26/12 16:46, 16:48)
- Thư nội bộ là HTML thuần: không logo, không ảnh động, không tệp đính kèm, không chữ đậm, tất cả căn trái, rộng tối đa 560px. Tên web, tựa, một câu, bảng hai cột, một nút. Tiêu đề thư nói thẳng việc, không có nhãn trong ngoặc vuông. Kiểm: `test_note_mails_are_small_and_typed`.
- Bấm Chia sẻ màn hình là chia sẻ luôn màn hình của người bấm, không hỏi máy chủ hay của tôi, không hiện cảnh báo mật khẩu.

## D-290 Họp nhúng trong Phòng chung, nối thẳng giữa các máy (26/12 17:01, 17:19)
- Ô soạn chỉ có một icon họp. Bấm là vào họp, cuộc họp nằm ngay trong khung Phòng chung thay chỗ khung chat; không popup, không xếp chồng với chat. Chia sẻ màn hình chỉ nằm trong cuộc họp.
- Chat trong họp ẩn sau icon, bấm mới mở, bấm lại thì ẩn. Có tin mới thì hiện một dòng 5 giây và số trên icon. Dùng lại nguyên khung chat của Phòng chung (`chatInto`, `chatHome`), không viết khung thứ hai.
- Thu nhỏ, sang tab hay trang khác: vẫn trong cuộc họp, chân thanh bên còn một hàng gồm người đang nói, mic, rời. Rời hẳn: icon họp báo LIVE khi còn người.
- Tiếng, camera, màn hình đi thẳng giữa các trình duyệt (WebRTC, `roomrtc.js`), máy chủ chỉ chuyển lời mời. Mạng chặn nối thẳng thì tự về đường qua máy chủ. Màn hình máy chủ luôn đi qua máy chủ.
- Thu nhỏ hoặc ẩn trang thì người kia thôi gửi hình.
- Kiểm: `room_check.py`, `test_direct_link_only_inside_call`.

## D-291 Trình chiếu kèm âm thanh hệ thống, đường dự phòng là video nén (26/12 17:44)
- Bấm Chia sẻ màn hình thì hộp chọn của trình duyệt mở sẵn mục toàn màn hình và có ô bật âm thanh hệ thống. Có âm thanh thì báo một dòng "Đang chia sẻ kèm âm thanh". Tiếng của chính trang họp được lọc ra để không vọng.
- Nối thẳng: màn hình tới Full HD 30 hình/giây, âm thanh stereo 160 kbps, tiếng và hình khớp nhau; càng đông người thì mỗi đường càng nhẹ (`RATE`).
- Mạng chặn nối thẳng: video VP8 qua máy chủ (`roomvc.js`, gói loại 7), tiếng hệ thống gói loại 6. Người xem chậm thì bỏ khung và xin khung gốc, không dồn trễ; mạng yếu thì hình nhỏ và thưa hơn. Máy không giải mã được VP8 thì về ảnh JPEG như cũ.
- Kiểm: `room_check.py`, `test_video_through_server_never_piles_up`.

## D-292 Hộp thư đủ mọi thư, hai dòng một thư, Gmail vào Spam thì tự ngừng (26/12 17:53)
- Mọi thư đã gửi đều hiện ở Hộp thư: thư đợt gửi, Gửi thử, soạn trong web, soạn thẳng trong Gmail hay điện thoại. Thư do người viết tới là lấy, kể cả người chưa có trong kho; thư máy gửi (noreply, bản tin, mã đăng nhập) thì không tải nội dung. Thay phần "chỉ lấy thư của khách" của D-237.
- Mỗi Gmail hai đường nghe, hộp đến và Đã gửi. Một thư hỏng định dạng không được chặn các thư sau. Đã đọc trên điện thoại thì ở đây cũng là đã đọc.
- PC hai khung: danh sách, nội dung (D-296). Mỗi thư hai dòng: khách nói sau cùng thì hiện lời khách, mình gửi sau cùng thì hiện icon gửi và tiêu đề. Chia theo ngày. Ô tìm nằm đầu danh sách. Chỉ danh sách cuộn; Đợt gửi và Gmail cũng chỉ cuộn bảng.
- Đang gõ thì dữ liệu mới không được vẽ đè: ô phản hồi, ô trong bảng Gmail, hộp soạn thư. Thư đang soạn được nhớ, tải lại trang thì mở lại. `devreload.js` chờ rảnh tay mới tải lại trang.
- Spam: thấy thư của một Gmail trong kho nằm ở mục Spam của Gmail khác trong kho, hoặc Google trả lại, từ chối vì nghi thư rác, thì Gmail đó ngừng gửi và đợt đang dùng nó tạm dừng, không đẩy phần còn lại sang Gmail khác. Cột Thư vào trong tab Gmail: Hộp chính, Spam, Chưa rõ. Không xem được hộp Spam của khách.
- Kiểm: `mailbox_check.py`, `test_spam_stops_that_gmail`, `test_new_person_seen_on_phone_and_broken_mail`, `test_try_mail_shows_in_box`.

## D-293 (26/12) Menu điện thoại hai lớp, tự lên bản mới, thư báo của web không vào Hộp thư
- Menu iPhone một cột như cũ. Bấm Quản trị thì menu ở nguyên và đổi sang danh sách quản trị; bấm logo về danh sách thường; đang trong quản trị mở menu là ra thẳng danh sách quản trị. Dài hơn màn thì cuộn bên trong.
- Mọi máy đang mở web tự lên bản mới qua `/api/ver`; đang gõ, đang đính tệp, đang mở hộp hoặc đang họp thì chờ.
- Thư web tự gửi (báo đơn, báo họp) không gom vào Hộp thư.
- Kiểm tra: `mailbox_check.py`, `test_mailbox.py`.

## D-294 (26/12) Âm thanh họp: Opus 48 kHz, chống hú
- Tiếng đi bằng Opus từng gói 20 ms, nối liền nhau; không dùng mulaw khi trình duyệt có WebCodecs.
- Chia sẻ âm thanh hệ thống: loại tiếng của chính trang họp; trình duyệt không loại được thì hạ tiếng hệ thống khi có người khác đang nói.
- Kiểm tra: `test_room.py`, `room_check.py`.

## D-295 (26/12) Một tên lớp CSS chỉ thuộc một màn; chat HĐQT gọn
- Không đặt luật trần cho tên lớp đã có ở màn khác. Thêm lớp mới thì chạy `python3 ai/kit/clash_check.py`, phải ra 0.
- Trong chat HĐQT các cuộc họp liền nhau trong ngày gộp làm một; cách trình bày thay bằng D-301.
- Trang một đợt gửi: thông tin là hàng ô nhãn trên, giá trị dưới, có đường kẻ tách khỏi tiêu đề.

## D-296 (26/12) Hộp thư cùng khuôn với Zalo và Hỗ trợ, thư hiện đủ, soạn thư khác nhắn tin
- Danh sách, đầu khung, bong bóng dùng lớp `.sp`, `.zl`; không vẽ khuôn riêng. Mỗi người một dòng, mở ra thấy mọi thư với người đó.
- Thư có trình bày hiện nguyên cả thư trong hộp trắng, không rút gọn, không cuộn lồng. Thư chữ ngắn là bong bóng.
- Dưới khung là Phản hồi và Chuyển tiếp; bấm Phản hồi mở khung soạn thư có thanh định dạng, dòng Đến và Từ, nút Hủy và Gửi. Không dùng ô nhắn tin cho thư.
- Chữ cái trong ảnh đại diện lấy từ tên đang hiện, như Zalo.
- Kiểm tra: `mailbox_check.py`.

## D-297 (26/12) Nút quay lại: một kiểu
- Mọi màn dùng lớp `.bkb` với mũi tên trần `arrow-left`, không viền, không nền. Riêng trang danh mục ở cửa hàng là "‹ Danh mục".

## D-298 (26/12) Cài đặt gửi: nói rõ là của mỗi Gmail, mở được ngay chỗ thấy số
- Hai nhóm: Mỗi Gmail (tối đa mỗi ngày, mỗi giờ, Gmail mới tăng dần) và Lịch gửi (giờ gửi, số Gmail gửi cùng lúc). Số thư gõ thẳng, không chỉ chọn mức có sẵn.
- Dòng Gmail mới tăng dần ghi rõ số từng ngày, vì số trong bảng (ví dụ 0 / 50) là số của hôm nay sau khi tăng dần, nhỏ hơn số đặt.
- Mở từ Đợt gửi, thẻ Gmail, hoặc bấm vào số thư của một Gmail. Kiểm tra: `mailbox_check.py`.

## D-299 (26/12) Tạm dừng nguồn hàng
- Công tắc nằm ngay ở dòng nguồn trong popup Nguồn hàng. Tạm dừng thì: không gọi API lấy hàng, không báo hết ví, mất kết nối hay hết hàng; mặt hàng của nguồn không hiện ở trang Nguồn; sản phẩm mà mọi nguồn đều tạm dừng thì ẩn với khách và ẩn khỏi danh sách Sản phẩm, xem lại bằng bộ lọc Nguồn tạm dừng. Sản phẩm còn nguồn khác hoặc Kho riêng thì vẫn bán.
- Công tắc Bán của từng sản phẩm giữ nguyên; bật lại nguồn là mọi thứ hiện lại như cũ và lấy hàng ngay.
- Đơn đã đặt với nguồn vẫn được hỏi kết quả để không mất hàng đã trả tiền. Có đơn đang chờ nạp ví nguồn đó thì hỏi trước khi dừng.
- Kiểm tra: `test_pause.py`.

## D-300 (26/12) Hai nguồn mới: ROBOTICVN SHOP (CapCut) và Tổng kho Gmail (Canva)
- Tổng kho Gmail là một bot trên Canboso, dùng lại bộ kết nối `canboso`. Roboticvn có bộ kết nối riêng `roboticvn.py`. Cả hai tạo sẵn ở `commercial.SHOPS`, chủ dự án tự dán khóa ở popup Nguồn hàng; khóa không nằm trong mã.
- API Roboticvn không nhận mã chống trùng khi mua. Trước khi mua ghi lại các đơn đang có vào `sup_tries`; mất mạng giữa chừng thì tìm đơn mới đúng gói, đúng số lượng để nhận lại; chỉ mua lần nữa khi quá 90 giây mà bên đó không có đơn. Nguồn mới nào không có mã chống trùng cũng phải làm như vậy.
- Nguồn chưa có khóa thì dòng ghi "Chưa có khóa API" kèm nút Dán khóa, không hiện công tắc.
- Kiểm tra: `test_roboticvn.py`.

## D-301 (26/12) Thẻ sự việc trong chat HĐQT theo khuôn thẻ đơn của khung hỗ trợ
- Công việc, việc đã xong, cuộc họp, báo lỗi, góp chi, lịch đều dùng một hàm `box()`: ô biểu tượng, tên, loại có màu, từng dòng thông tin có icon nhỏ, nút ở chân thẻ dưới đường kẻ. Không dùng dòng chữ trôi giữa khung, không dùng dãy ảnh kèm tên.
- Các cuộc họp liền nhau gộp một thẻ, bấm Xem từng cuộc mới mở popup.
- Người dùng gõ nhiều dòng ở ghi chú góp chi, công việc, lịch, báo lỗi thì hiện đúng nhiều dòng ở thẻ, ở sổ Góp và chia, ở lịch; không dồn một dòng, không cắt ở 120 ký tự. Trên điện thoại phím Enter là xuống dòng, bấm nút mũi tên mới gửi. Tiêu đề thư báo chỉ lấy dòng đầu.
