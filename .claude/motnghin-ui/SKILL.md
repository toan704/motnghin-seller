---
name: motnghin-ui
description: Luật giao diện riêng của dự án motnghin và bộ máy quét lỗi tự động. Dùng trước và sau mọi thay đổi UI/CSS/JS giao diện; khi chủ dự án gửi ảnh lỗi chồng chéo, chữ rớt dòng, ba chấm, popup nhảy, không cuộn được.
---
# motnghin-ui

Luật chủ dự án (`ai/rules/DECISIONS.md`) thắng mọi gợi ý chung (kể cả ui-ux-pro-max). Đọc `DECISIONS.md` và `REGRESSIONS.md` trước.

## Cách viết giao diện
- CSS chỉ thêm cuối `frontend/pipeline/support.css` trong `@layer imp{}`; không `!important`, không px/màu cứng, dùng token. Build: `cd frontend/pipeline && python3 build.py`. Không thêm/bớt dòng trong `frontend/mockup/index.html`.
- Thành phần chuẩn (mẫu Uiverse/Magic UI/HeroUI đã quy về kit): tab gạch chân cuộn ngang ẩn thanh (`.utabs/.biz-sub/.cfg-nav`), tile thống kê nhạt có icon, chip gọn 26px, danh sách phẳng không viền vòng, hàng nút `btn-row`, mọi control cao `--h-ctrl`, popup `dw-wide`/`ui-wide` cỡ cố định.
- Nút/chip/tab/tiêu đề cột: `white-space:nowrap`. Email, số tiền, mã đơn, tên: `overflow-wrap:anywhere`, cấm `text-overflow:ellipsis`.
- Popup: tải dữ liệu xong rồi mới dựng (await trước khi render), hoặc giữ chiều cao cố định. Không chèn hàng/chân trang sau khi đã hiện.
- Một lớp phủ, một nút đóng: toast/topbar luôn dưới popup. Mobile: cuộn cả trang, không thẻ cao cố định lồng nhau.
- Không emoji, chấm giữa, chấm trạng thái, avatar chữ, thanh tiến trình, viền đen/đỏ khi hover, `.seg` trượt, `title=`.

## Lớp lỗi và máy bắt
WRAP, ELLIP-KEY, HEIGHT, STACK, SCROLL, TABCUT, CLIP, JSERR: `python3 ai/kit/crawl.py --role guest,cust,adm --vp 340,390,1280 --clicks 8 --strict` (bấm thật, xem `docs/CRAWL_REPORT.md`).
Popup nhảy cỡ: `python3 ai/kit/popup_stable.py --strict`.
Còn lại: `lint.py .`, `ui_matrix.py`, `uipro_audit.py --strict`, `sweep.py`, `ai/kit/run_all.sh`.

## Quy trình
1. Tái hiện đúng khung + dữ liệu; đặt tên lớp lỗi. 2. Nếu máy chưa bắt: thêm detector vào `crawl.py`/`popup_stable.py` trước. 3. Sửa cả lớp bằng CSS/kit. 4. Chạy máy bắt + lint + sweep. 5. Ghi `DECISIONS.md`/`REGRESSIONS.md`. 6. Báo bằng số đo (px, ms), nêu rõ giới hạn.
