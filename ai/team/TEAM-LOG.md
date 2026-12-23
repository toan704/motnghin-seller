# TEAM-LOG: nhật ký đội agent

| Ngày | Agent | Việc | Kết quả / đã sửa |
|---|---|---|---|
| 2026-12-07 | kiểm toán UI (agent phụ chỉ-đọc) | Mở mọi trang và popup ở PC và mobile, đo tràn, cắt chữ, chiều cao, vùng chạm | 20 phát hiện. Đã sửa: lưới cấu hình mobile, tab cuộn mờ mép, tên sản phẩm 2 dòng, stepper, vùng chạm. Chưa sửa: chiều cao control hỗn hợp trên PC (46 cảnh báo), thanh công cụ Đơn hàng bị wrap |
| 2026-12-07 | kiểm toán logic dữ liệu (agent phụ chỉ-đọc) | Race, idempotency, quyền, rò rỉ, làm tròn, lệch bridge | 20 phát hiện. Đã sửa: webhook SePay/Casso, khớp và hoàn tiền nguyên tử, ghi đè cấu hình giá, chữ nhà cung cấp, chỉ mục DB. Chờ chủ dự án quyết: mật khẩu khách lưu đọc được, admin mặc định, nguồn rẻ hết hàng |
| 2026-12-07 | kiểm toán hiệu năng (agent phụ chỉ-đọc) | Đo API, truy vấn, render, request | 20 phát hiện. Đã sửa: cache settings (/api/products 26ms), tab Khách 100 dòng + debounce, cache immutable. Chưa sửa: phân trang phía server, gộp request trùng, tách admin.js, self-host font |
| 2026-12-07 | điều phối (Claude) | Bộ chọn ngày giờ không đóng, nút thấp hơn combobox | Sửa CSS (`display:block !important` ghi đè trạng thái ẩn). Thêm lint no-forced-display-on-popup và sweep popovers |
| 2026-12-16 | điều phối (Claude) | sonnet | Tối ưu đội agent ECC: 20 agent xuống 9 (haiku 4, sonnet 5, bỏ opus), bỏ tự gọi, thêm maxTurns; mục lục sổ luật `aipro_index.py`; kiểm kê `agent_audit.py`; chính sách `AGENTS-POLICY.md` | chưa đo trên phiên thật | Mô tả luôn nạp ~1260 xuống ~470 token; thân agent ~25400 xuống ~2550; tra luật ~6100 xuống ~770 mỗi lần. Chờ chủ dự án xóa 11 file agent cũ |
| 2026-12-16 | điều phối (Claude) | sonnet | Tái cấu trúc: backend vào `app/` (api, services, core, integrations, jobs), giao diện vào `web/`, JS chia nhóm, bỏ chú thích và mã chết (payment_core, hàm khóa API không dùng) | pytest 12/12, lint 0, sweep 345 + 114 + 1088 đạt |
| 2026-12-16 | điều phối (Claude) | sonnet | Gom thư mục gốc: `ai/` (rules, kit, team, ecc), `backend/`, `frontend/`; đổi đường dẫn config, test, kit, start_web.bat | pytest, lint, sweep đều xanh; luật D-051 + test_root_layout |

## 22/12, soát giao diện mảnh nhẹ (chủ dự án gọi tên đội agent)
| Agent | Mô hình | Việc | Token | Phát hiện | Đã sửa | Chưa sửa |
|---|---|---|---|---|---|---|
| Soát phía khách | sonnet | đi luồng mua, nạp, hỗ trợ ở 1536, 820, 390 | 144.196 | 12 | 10 | khối tài khoản ở chi tiết đơn chưa dùng chung với biên nhận; thẻ lịch sử đơn điện thoại còn 3 dòng |
| Soát phía quản trị | sonnet | mở mọi trang, bộ lọc, chi tiết | 146.917 | 12 | 9 | Giao dịch mở mặc định Hôm nay dù việc chờ ở ngày trước; popup chi tiết đơn rộng khi ít bước; dữ liệu mẫu tên "x" |

