# Đội agent (xây lại 23/12/2026)

## Vì sao bỏ đội cũ
Đội cũ có 9 agent đọc mã và đọc sổ luật gần 100 KB, chấm bằng số đo do chính mã đặt ra. Kết quả: chạy lâu, báo "đạt" mà người dùng vẫn thấy lỗi, luật cũ kéo thiết kế cũ quay lại.

## Đội mới: một người làm, hai người kiểm
| Vai | Ai | Khi nào |
|---|---|---|
| Làm và chịu trách nhiệm | phiên chính | luôn luôn, không chia việc sửa giao diện cho agent |
| Soạn ca kiểm | `soan-ca-kiem` (haiku) | lời nhắn có từ năm ý trở lên |
| Khách khó tính | `khach-kho-tinh` (sonnet) | trước khi giao, sau khi gate.py đã đạt |

Hai agent chỉ chạy khi được nêu tên. Không gọi agent để chạy lệnh, đọc log hay tìm mã.

## Vòng làm việc
1. Đọc `ai/rules/GU.md`. Không đọc nguyên DECISIONS.md, cần thì `aipro_index.py --find`.
2. Tách lời nhắn thành ca kiểm trong `ai/rules/CA_KIEM.md`.
3. Sửa. Dò cùng lớp lỗi ở mọi trang.
4. `python3 ai/kit/gate.py`, rồi tự mở ảnh ở `/tmp/user_view` và ảnh tablet.
5. Trước khi giao: `gate.py --full`, `khach-kho-tinh` xem ảnh, sửa điều đúng.
6. Người dùng còn báo lỗi mà gate không bắt được: thêm phép đo vào `user_view.py` trước, sửa sau.

## Cài đặt
Chép hai file trong `ai/team/agents/` vào `.claude/agents/`. Chín agent cũ ở `.claude/agents/` nên xóa để khỏi nạp mô tả vào mỗi phiên.
