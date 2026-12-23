# Kế hoạch kiểm thử (theo ai-pro-design)

Logic: đơn hàng, nạp tiền, ví, bảo hành một yêu cầu mỗi đơn, giá vốn và `cost_log`: `backend/tests` (pytest) và `ai/kit/war_flow.py`.
UX: luồng hỗ trợ và thông báo hai phía (`sup_flow`, `notif_flow`), đồng bộ thời gian thực không F5 (`realtime`), di chuột nút Trả lời (`reply_hover`).
UI: quét token, viền, căn lề, icon, từ trạng thái (`lint.py`), quét toàn bộ màn khách, khách vãng lai, quản trị (`sweep.py` ba cấu hình).
Quy tắc báo cáo: số đo (px, ms), không lời khẳng định. Chạy tất cả: `sh /tmp/runall.sh` hoặc từng tệp ở trên.
Chưa kiểm được trong môi trường này: bàn phím iPhone, vuốt trả lời trên máy thật, ảnh Google thật, đăng nhập ngân hàng thật.

## Đợt 2026-12-18: đồng bộ điều khiển và popup (đội ECC chạy theo vai)
1. design-guardian: kiểm kê điều khiển chọn trong popup, cấu hình (seg hay combobox), màu trạng thái, icon; luật D-077.
2. ui-measure-auditor: đo khoảng trống popup (gaps.py), chiều cao nội dung từ khung hình đầu, tap >= 32px, clip ngang ở mobile.
3. bug-class-sweeper: quét cả dự án min-height và height cố định trong modal, drawer; native select; đoạn chữ giải thích dài.
4. e2e-runner: runall.sh (5 luồng, hover trả lời, realtime, sweep khách, khách đăng nhập, quản trị).
5. decision-keeper: ghi D-076, D-077; REGRESSIONS khi có lỗi.
Danh sách lỗi đã xử lý: khoảng trống dưới ngăn kéo (min-height 380), popup hỗ trợ chiều cao cố định 430, 600, 620, popup ví min-height 438, combobox lẫn thanh phân đoạn, tạo phiếu thiếu lựa chọn hoàn tiền, popup chuyển cảnh trượt theo điểm bấm.

## Ma tran tuong tac that (v33)
`python3 ai/kit/ui_matrix.py`: guest/khach/admin x 340/390/1280 x moi trang va moi tab cau hinh. Do tran ngang trang, phan tu tran khung, nut chong nhau, vung cham < 30px (cam ung), loi console. Phai 0 loi. Anh luu o /tmp/matrix/. Ke hoach chi tiet cac luong tuong tac (mua hang, ho tro, hoan tien qua ticket, dong bo, kho tu nhap...) nam trong 7 flow `sup_flow, war_flow, notif_flow, guest_fold, guest_landing, reply_hover, realtime`.
