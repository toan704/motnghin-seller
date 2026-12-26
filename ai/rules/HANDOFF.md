# Bàn giao phiên (đọc đầu tiên khi mở phiên mới)

Dự án motnghin: web bán hàng đại lý (FastAPI + SQLite). Chạy: bấm `start_web.bat`, hoặc `python backend/server.py`.

## Mới nhất (26/12/2026)
- Marketing viết tay (`marketing/letter.py`, `letters.py`, `wholelink.py`, `idle.py`), khách đến từ đâu (`services/origin.py`), Phòng chung (`services/room/`, `admin/room.js`), Báo lỗi (`services/bugs.py`, `admin/bugs.js`, dữ liệu ở `data/bao-loi`), nói thành chữ (`core/dictate.js`).
- Chủ dự án nhờ sửa lỗi nhóm báo: đọc `data/bao-loi/*/mo-ta.md` và ảnh trong đó, sửa, thêm kiểm tra, rồi báo lại số lỗi. Không tự đổi trạng thái trong dữ liệu.
- Ca kiểm: `docs/KE_HOACH_TEST_V18.md`, `docs/KE_HOACH_TEST_PHONG_CHUNG.md`. Máy quét mới: `strip_check.py`, `room_check.py`.

## Mới nhất (23/12/2026)
- Việc giao diện: chỉ cần đọc `ai/rules/GU.md`, rồi `ai/rules/CA_KIEM.md`. Luật cũ trái thì bỏ.
- Kiểm: `python3 ai/kit/gate.py` (nhanh), `--full` trước khi giao. Mở ảnh ở `/tmp/user_view` trước khi báo xong.
- Đội agent mới ở `ai/team/AGENTS-POLICY.md` (hai agent, chỉ chạy khi được nêu tên).
- CSS: sửa `frontend/pipeline/polish.css` (sau cùng), `biz.css`, `api.css`, rồi `python3 frontend/pipeline/build_css.py`.
- Mã mới: `admin/page.js` (popup chi tiết, bộ khung `PP`), `ai/kit/eye_check.py`, `scroll_check.py`, `speed_check.py`, `shell/keep.js` (giữ vị trí khi lọc), `shell/tour.js` (hướng dẫn từng bước), `kit.line` và `kit.tile` trong `core/kit.js`, `services/lines.py` (đường biến động).
- Nguồn hàng: `services/supwallet.py` (sổ ví), `admin/srclogo.js` (logo, `kit.src`), `admin/srcpage.js` (popup một nguồn), `admin/drill.js` (popup sản phẩm, khách, ví các nguồn), tab Nguồn hàng trong `admin/biz.js`.
- Tài liệu API: `shop/apidoc.js`. Ảnh hướng dẫn: `ai/kit/guide_shots.py`.

## Cách build giao diện
Giao diện tĩnh (`frontend/static/index.html`, `frontend/static/js/app.js`, `frontend/static/css/app.css`) được SINH từ `frontend/mockup/index.html` + `frontend/pipeline/extra.css` + `frontend/pipeline/support.css` + `frontend/pipeline/modals.html`.
- Lần đầu: `cd frontend/pipeline && npm install` (cần Node, chỉ để chạy `deadjs.js`).
- Build: `python frontend/pipeline/build.py` (đặt `MOCKUP=đường_dẫn` nếu mockup ở nơi khác).
- KHÔNG sửa tay `app.js`, `index.html`, `app.css`; sửa qua `frontend/pipeline/*`. JS viết tay trong `frontend/static/js/{core,shell,shop,support,admin}/` được giữ nguyên.

## Quy tắc chủ dự án (đầy đủ ở DECISIONS.md, REGRESSIONS.md)
Ẩn nhà cung cấp/API khỏi khách; đa nguồn; có % lợi nhuận; chỉ mua bằng ví; nạp VietQR bỏ logo VietQR; giọng thương mại, ít chữ; không emoji, chấm trạng thái, dấu chấm giữa, thanh tiến trình, nút hiện/ẩn mật khẩu, avatar chữ cái; trắng gọn kiểu CRM; mọi control cùng chiều cao (`--h-ctrl`); Hủy/Lưu một component; bảng lấp đầy chiều cao, cuộn bên trong; popup lớn căn giữa trên mobile và tablet (≤900px); vi/en;  không viền hover/focus đen/đỏ, không UI mặc định của trình duyệt; animation 120–200ms; dữ liệu demo phải logic, các trang khớp số; không xóa dữ liệu dự án (test dùng `DATA_DIR=/tmp/...`).

## Trạng thái (12/2026)
Đã có: trang Hỗ trợ (khách + admin, chat đính kèm/dán ảnh, hủy, hoàn một phần theo ngày), chuông + âm báo cạnh dark mode, Kinh doanh 8 góc nhìn, Thông báo gộp (Telegram/Google/sự kiện), bảng ví có số dư trước/sau, rủi ro và danh sách chờ.
Còn mở: tab Cấu hình trên mobile cuộn ngang; ~35 chuỗi chưa dịch English (admin); chưa thử Gmail/Google login thật và thiết bị thật; mật khẩu khách "xem lại được" nên bỏ khi chạy thật.

## Kiểm tra
`python ai/kit/lint.py .` rồi chạy server riêng (`DATA_DIR=/tmp/x DEMO_MODE=1 python -m uvicorn server:app --app-dir backend --port 8096`) và `bash ai/kit/run_all.sh` (xem hướng dẫn đầu file). Admin: `python ai/kit/sweep.py` (port 8090). Lần cuối: lint 0, khách 345/345, vãng lai 114/114, admin 1088/1088.


## Cấu trúc thư mục (12/2026)
`ai/` (luật, bộ kiểm tra, đội agent, thư viện ECC), `backend/` (app, tests, scripts, server.py), `frontend/` (mockup, pipeline, static), `docs/`, `data/` (dữ liệu chạy thật, không đụng). Gốc chỉ có thêm README.md, CLAUDE.md, .env, .env.example, .gitignore, start_web.bat. Luật D-051 có pytest canh. Đổi cấu trúc phải chạy lại pytest, lint, sweep.

## Thêm giao diện mới từ mockup
Bỏ bản thiết kế mới vào `frontend/mockup/` (hoặc `MOCKUP=đường_dẫn`), chạy `python frontend/pipeline/build.py`, rồi lint và sweep. Mockup làm theo skill ai-pro-design (token, kit) thì khớp thẳng vào bước build.

## Tab Sản phẩm (22/12/2026)
- Mã: `frontend/static/js/admin/catalog/` (ui.js khung chung, products.js, sources.js, editor.js popup sửa, editor_pick.js Thêm nguồn và Kho riêng, crop.js chỉnh ảnh, guard.js Quy tắc mua hàng). Máy chủ chấm uy tín và chặn nguồn: `backend/app/services/guard.py` (D-143). CSS: `frontend/pipeline/catalog.css`.
- Build CSS khi không có mockup: `python3 frontend/pipeline/build_css.py`.
- Style: D-139, D-140, D-145. Bộ lõi `frontend/pipeline/kit.css` áp cho mọi trang quản trị và trang khách.
- Kiểm tra: `BASE=http://127.0.0.1:8090 python3 ai/kit/catalog_flow.py` với `DATA_DIR` riêng (có ghi dữ liệu).

## Bộ lõi, quy tắc giá, mẫu thư (22/12/2026)
- Sửa kiểu chung: `frontend/pipeline/kit.css`, rồi `python3 frontend/pipeline/build_css.py`. Ô chọn cũ `ddInit` vẽ ở `core/layers.js`, ô chọn mới `CP.combo` ở `catalog/ui.js`, cùng một CSS.
- Quy tắc giá: `backend/app/services/pricing.py`, `/api/admin/cat/rules`, màn `catalog/rules.js`.
- Mẫu thư: `backend/app/services/mailtpl.py`, `/api/admin/mail/tpl`, màn `admin/mailtpl.js`.
- Kiểm tra đủ: pytest, lint, `core_check.py`, `catalog_flow.py`, `sweep.py`, `uipro_audit.py --strict`.
- Kiểu theo màn: `frontend/pipeline/screens.css`. Trang nhúng: `CP.page` ở `catalog/ui.js` (D-151). Kiểm tra tương tác: `ai/kit/ux_flow.py`.
