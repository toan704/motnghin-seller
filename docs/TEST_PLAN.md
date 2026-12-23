# Kế hoạch kiểm thử giao diện, logic, dữ liệu lớn (motnghin)

Luật chủ dự án (`ai/rules/DECISIONS.md`) thắng mọi gợi ý. Mọi lệnh chạy bằng `ai/kit/run_all.sh`; kết quả ghi bằng số đo.

## Tầng 1. Tĩnh (mỗi lần sửa)
| Case | Công cụ | Ngưỡng |
|---|---|---|
| Quy tắc kit, wording, `!important`, hover đỏ/đen, `title=` | `lint.py .` | 0 vi phạm |
| Python | `ruff check backend`, `pytest` | sạch, 22 đạt |
| Token, chiều cao control, chữ nhỏ, a11y, tương phản | `ui_matrix.py`, `uipro_audit.py --strict` | 0 lỗi nhóm A |

## Tầng 2. Giao diện thật (PC 1280, tablet 768/1024, mobile 390/340)
| Case | Công cụ | Ngưỡng |
|---|---|---|
| Tràn ngang, chồng nút, cắt chữ, vùng chạm 32px, popup ngoài màn | `sweep.py` (guest 197, khách 595, admin 1772 phép đo) | 0 lỗi |
| Bấm thật từng nút/tab/popup: WRAP, ELLIP-KEY, HEIGHT, STACK, SCROLL, TABCUT, JSERR | `crawl.py --strict` mọi vai trò | 0 lỗi nặng |
| Popup đổi cỡ khi dữ liệu tải muộn (mạng 200ms) | `popup_stable.py --strict` | 0 lần nhảy |
| Một lớp phủ một nút đóng, thông báo không đè popup | `crawl.py` STACK | 0 |

## Tầng 3. Luồng nghiệp vụ (chạy server thử, DB tạm)
`sup_flow` (hỗ trợ), `war_flow` (bảo hành, hoàn tiền), `notif_flow`, `guest_fold`, `guest_landing`, `reply_hover`, `realtime`: mỗi luồng `FAILS []`. Ca đặc biệt: một đơn chỉ một yêu cầu hỗ trợ, hoàn tiền chỉ qua phiếu, nhà cung cấp ẩn với khách.

## Tầng 4. Dữ liệu lớn và tải (`stress.py`)
Dữ liệu: 5.000 khách, 30.000 đơn, 60.000 giao dịch ví, 15.000 đăng nhập, 30.000 nhật ký, 20.000 thông báo, 10.000 giao dịch ngân hàng, 4.000 phiếu hỗ trợ, 20.000 tin nhắn.
| Case | Ngưỡng |
|---|---|
| 11 API quản trị, mỗi API 7 lần: p95 | dưới 400ms (báo cáo Kinh doanh toàn thời gian dưới 2s) |
| Dung lượng phản hồi | dưới 1,5MB |
| Chuyển 8 trang admin trên PC và mobile (CPU chậm 4 lần): thời gian dựng, DOM tăng mỗi trang, DOM tổng, long-task | dưới 1,5s (mobile 3s), dưới 4.500 node, dưới 12.000 node, dưới 300ms (mobile 900ms) |
| Cuộn danh sách khách dài 1 giây | từ 45 khung/giây (mobile 25) |
| 300 khách cùng tải `/api/products` + 150 kết nối SSE mở sẵn + 100 lượt đọc admin | không lỗi, p95 dưới 1,5s |
| Lỗi JS trang | 0 |

## Tầng 5. Còn nợ (nêu thẳng)
Máy iPhone thật; mạng 3G thật; hơn 150 SSE kéo dài nhiều giờ; ghi đồng thời nhiều khách (cần Postgres nếu vượt khoảng 50 ghi mỗi giây); danh sách khách phân trang phía máy chủ (hiện tải đủ 5.000 dòng, 1,4MB nén gzip).

## Tầng 6. Chụp ảnh toàn bộ (`ai/kit/shoot.py`)
Chụp mọi trang, tab và 19 popup chính ở 340, 390, 768, 1280 với dữ liệu cố ý dài (email 70 ký tự, tên 60 ký tự, tên sản phẩm dài, tài khoản và mật khẩu dài). Đo trên từng ảnh: ba chấm, tràn ngang, chồng nhau, nút rớt dòng, ngắt giữa từ, cột bị ép. `--strict` thoát lỗi nếu còn ngắt giữa từ, cột bị ép hoặc trang cuộn ngang. Ảnh ghi ra `--out` để xem bằng mắt; luôn xem ảnh sau khi chạy, số đo không thay được việc nhìn.

### Bài học về công cụ kiểm tra (2026-12-19)
- `sweep.py --only` lọc theo tên KIỂM TRA (heights, layout, clip...), không theo tên trang. Muốn thử nhanh một nhóm: `--only heights`. Đừng dùng tên trang, nó chạy rỗng và báo đạt giả.
- Luật CSS không nằm trong `@layer` luôn thắng luật trong `@layer imp`. Sửa sai thì tìm luật nguồn bằng DevTools Protocol (`CSS.getMatchedStylesForNode`) rồi sửa tận gốc.
- Bước build đổi một số px cố định của chiều cao control thành biến; dùng thẳng `var(--h-ctrl-xl)` cho nhóm cần bằng nhau.
