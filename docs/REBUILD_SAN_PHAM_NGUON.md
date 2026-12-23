# Xây lại màn Sản phẩm và màn Nguồn

Phiên bản 1.0, 21/12/2026. Dự án motnghin (FastAPI + SQLite, giao diện tĩnh qua `frontend/pipeline/build.py`).

File này là đặc tả để giao cho AI làm. Đọc hết mục 0 trước khi đụng vào code. Mọi số đo trong file là tiêu chí nghiệm thu, không phải gợi ý.

---

## 0. Lệnh khởi động (copy nguyên khối này cho AI)

```
Bạn đang làm dự án motnghin. Nhiệm vụ: XÂY LẠI TỪ ĐẦU màn Sản phẩm và tách ra màn Nguồn
theo đúng file docs/REBUILD_SAN_PHAM_NGUON.md. KHÔNG giữ logic cũ, KHÔNG vá giao diện cũ.

Thứ tự bắt buộc:
1. Đọc CLAUDE.md, ai/rules/HANDOFF.md, rồi file đặc tả này (đọc hết).
2. Tra luật cũ: python ai/kit/aipro_index.py --find "sản phẩm" ; --find "nguồn" ; --find "bảng" ; --find "popup".
   Luật nào mâu thuẫn với đặc tả: DỪNG, liệt kê mâu thuẫn, hỏi chủ dự án. Không tự chọn.
3. Tra UI UX Pro Max trước khi dựng:
   python3 .claude/skills/ui-ux-pro-max/scripts/search.py "data table admin" --domain ux
   python3 .claude/skills/ui-ux-pro-max/scripts/search.py "filter popover" --domain ux
   python3 .claude/skills/ui-ux-pro-max/scripts/search.py "number formatting tabular" --domain typography
   Luật chủ dự án thắng UI UX Pro Max (ví dụ chạm 32px, giao diện sáng san hô).
4. Làm theo các Pha ở mục 10, đúng thứ tự. Mỗi Pha có cổng kiểm; chưa xanh không sang Pha sau.
5. Báo cáo cuối mỗi Pha bằng bảng: agent | việc | phát hiện | đã sửa | chưa sửa, kèm số đo
   (px, ms, màu tính toán). Ghi .aipro/TEAM-LOG.md (hoặc ai/team/TEAM-LOG.md).
6. Ghi các quyết định ở mục 13 vào ai/rules/DECISIONS.md kèm cách kiểm tra tự động.

Không dùng: emoji, chấm trạng thái, dấu chấm giữa (·), thanh tiến trình, avatar chữ cái,
title=, alert/confirm/prompt, picker ngày giờ gốc, nút tăng giảm ô số, !important, tab strip.
```

---

## 1. Chẩn đoán màn hiện tại (vì sao phải đập đi)

Nhìn từ ảnh màn hình và `frontend/static/js/admin/kho.js`:

| # | Vấn đề | Bằng chứng | Hướng xử lý |
|---|---|---|---|
| 1 | Ba tab trộn ba khái niệm khác nhau: sản phẩm của tôi, hàng của nhà cung cấp, kho tay + sổ tài khoản | Tab "Sản phẩm của tôi / Nguồn và so sánh giá / Kho thủ công và sổ tài khoản", bên trong lại có nhóm con "Theo sản phẩm / Theo mã nguồn / Kho thủ công / Sổ tài khoản" | Hai màn riêng, hai mục menu: **Sản phẩm** và **Nguồn**. Kho tay thành một nguồn đặc biệt, nằm trong sản phẩm |
| 2 | Bộ lọc bị dựng thành cột và tính năng | Cột "Nguồn rẻ nhất", "Nhịp đổi giá", "Biên lợi nhuận", "Trạng thái Đã lấy/Chưa lấy", nút "So sánh" | Cột chỉ là thuộc tính của dòng. Rẻ nhất, biến động, lãi cao/thấp là **lọc hoặc sắp xếp**, nằm trong nút lọc |
| 3 | Hai công tắc cùng nghĩa gần nhau | "Lấy về" ở tab nguồn và "Hiện" ở tab sản phẩm, phải có tooltip giải thích sự khác nhau | Một hành động "Gắn vào sản phẩm" ở màn Nguồn, một công tắc "Đang bán" ở màn Sản phẩm |
| 4 | Thanh công cụ quá tải | 44 sản phẩm, tìm, Danh mục, Tồn kho, Mọi lúc, Bán chạy, Thêm sản phẩm, icon, cộng thêm chip "Quy tắc giá" | Tìm + nút Lọc (có số đếm) + nút Sắp xếp + nút chính. Quy tắc giá về Cấu hình |
| 5 | Chữ lặp gây nhiễu | Chữ "Mới" màu đỏ lặp ở gần mọi dòng; số 0 đỏ lặp cả cột; "Đồng bộ 18:49:02" luôn hiện | Bỏ "Mới" khỏi danh sách sản phẩm; tồn 0 hiện chữ "Hết" một lần, màu nhạt; giờ đồng bộ chỉ hiện khi lỗi hoặc trễ |
| 6 | Cột "Nguồn rẻ nhất" không phải nguồn sẽ được dùng | Đơn lấy theo ưu tiên, nhưng bảng chỉ nguồn rẻ nhất, nên lãi hiển thị có thể sai | Hiện **nguồn đang dùng** (nguồn mà đơn kế tiếp sẽ lấy) và lãi theo nguồn đó |
| 7 | Tự gộp theo tên + trạng thái "Chờ duyệt" | `catalog.merge_key`, `_auto_map`, `products.status='review'` | Không tự tạo sản phẩm. Hàng nguồn mới chỉ nằm ở màn Nguồn, có gợi ý gắn |
| 8 | Làm mới bằng cách tải lại toàn bảng mỗi 7 giây | `live.js` gọi `/api/admin/live` rồi `loadProducts()` vẽ lại | Đẩy thay đổi theo dòng (SSE), vá đúng ô thay đổi |
| 9 | File JS 43KB một khối | `kho.js` | Tách module dưới 15KB |

---

## 2. Mô hình mới

### 2.1 Hai màn, hai mục menu

```
Thanh bên trái
  Tổng quan
  Kinh doanh
  Giao dịch
  Khách hàng
  Đơn hàng
  Hỗ trợ
  Sản phẩm      <- thứ khách nhìn thấy và mua. Mình đặt tên, giá, bật bán.
  Nguồn         <- mọi hàng của mọi nhà cung cấp. Mình tìm, so, gắn vào sản phẩm.
  Cấu hình
```

Không có tab trong hai màn này. Không có nhóm con.

### 2.2 Luồng chính (một câu)

**Kết nối nguồn → tìm hàng ở màn Nguồn → chọn nhiều → Gắn vào sản phẩm (có sẵn hoặc tạo mới) → ở màn Sản phẩm đặt giá, xem lãi theo từng nguồn, bật Đang bán.**

Hàng tự mua về để test rồi bán lại (kho tay) đi đường riêng: mở sản phẩm → Nhập tài khoản.

### 2.3 Từ điển thuật ngữ (bắt buộc, lint kiểm)

| Dùng | Nghĩa | Cấm dùng |
|---|---|---|
| Sản phẩm | Mặt hàng của shop, khách thấy | Sản phẩm của tôi, nhóm sản phẩm |
| Nguồn | Một nhà cung cấp (RoboHubVN, 2D Store, Nas Nabi…) hoặc Kho riêng | Nhà cung cấp (chỉ dùng trong Cấu hình kỹ thuật), mã nguồn, API |
| Hàng nguồn | Một mã hàng do nguồn bán | Mã nguồn, item, mặt hàng nguồn |
| Kho riêng | Tài khoản mình tự nhập tay | Kho thủ công, sổ tài khoản, local |
| Giá nhập | Giá nguồn bán cho mình | Giá vốn, vốn, cost |
| Giá bán | Giá khách lẻ trả | Giá lẻ |
| Giá đại lý | Giá cho nhóm đại lý | |
| Lãi | Giá bán trừ giá nhập, tính bằng đồng | Biên lợi nhuận, margin, lời |
| Nguồn đang dùng | Nguồn mà đơn kế tiếp sẽ lấy | Nguồn rẻ nhất, nguồn chính |
| Đang bán | Công tắc cho khách thấy sản phẩm | Hiện, bật, công khai |
| Gắn / Gỡ | Đưa hàng nguồn vào / ra khỏi sản phẩm | Lấy về, bỏ, map, merge, gộp |
| Kết nối | Thêm, sửa khóa, bật tắt một nguồn API | Cấu hình nguồn |
| Đồng bộ | Kéo lại danh sách hàng từ nguồn | Làm mới, sync |
| Hết | Tồn bằng 0 | 0 màu đỏ |

Động từ trên nút luôn là một từ hoặc hai từ: Thêm, Gắn, Gỡ, Lưu, Hủy, Đồng bộ, Kết nối, Nhập tài khoản, Xóa.

---

## 3. Dữ liệu và logic nghiệp vụ

### 3.1 Bảng (giữ phần lớn, đổi ít)

| Bảng | Giữ | Đổi |
|---|---|---|
| `suppliers` | Toàn bộ | Thêm một dòng hệ thống `kind='local'`, tên "Kho riêng", không xóa được, không hiện trong Kết nối |
| `supplier_items` | Toàn bộ | Thêm chỉ mục `ix_items_title` trên cột `norm_title` (tiêu đề bỏ dấu, chữ thường) để tìm nhanh; thêm cột `norm_title TEXT` |
| `products` | id, sku, name, category, description, enabled, retail_*, agent_*, warranty_days, max_qty, sort, sold, created_at | Bỏ ý nghĩa `status='review'` (migrate: `review` → `enabled=0`, `status='active'`). Thêm `route TEXT NOT NULL DEFAULT 'order'` (`order` theo thứ tự, `cheap` rẻ nhất có hàng) |
| `product_sources` | Toàn bộ (`item_id UNIQUE`: một hàng nguồn chỉ thuộc một sản phẩm) | `priority` là thứ tự kéo thả, bước 10 |
| `local_stock` | Toàn bộ | Thêm `cost INTEGER NOT NULL DEFAULT 0`, `note TEXT DEFAULT ''` (mua từ đâu). Mỗi dòng một tài khoản |
| `local_items` | Giữ | Mỗi sản phẩm có tối đa một hàng nguồn Kho riêng, `code = 'P' || product_id`. `cost` = giá nhập của dòng chưa bán cũ nhất (FIFO) |

Migration viết trong `app/core/database.py` theo kiểu hiện có (ALTER có kiểm tra cột), chạy được nhiều lần không hỏng. Có pytest cho migration trên bản sao dữ liệu demo.

### 3.2 Công thức (một chỗ duy nhất: `app/services/catalog.py`)

```
nguồn_dùng_được(s) = s.enabled
                     AND supplier(s).enabled
                     AND supplier(s).status không phải 'down'
                     AND item(s).present
                     AND item(s).stock > 0
                     AND item(s).cost < giá_bán   (bán lỗ thì bỏ qua, giữ như hiện tại)

thứ_tự_nguồn = route == 'order' ? theo priority tăng dần : theo cost tăng dần (bằng nhau thì priority)
nguồn_đang_dùng = phần tử đầu tiên của thứ_tự_nguồn lọc nguồn_dùng_được, hoặc null

giá_bán = retail_mode == 'fixed' ? retail_fixed
        : pricing.price_for(product, cost của nguồn_đang_dùng, quy tắc, 'retail')
  (Lưu ý vòng lặp: điều kiện cost < giá_bán dùng giá tính từ chính nguồn đó khi mode tự động.
   Tự động: mỗi nguồn có giá_bán_ứng_viên riêng; nguồn_đang_dùng là nguồn đầu tiên có lãi >= min_profit.)

lãi(nguồn) = giá_bán - item.cost         (đồng, có thể âm)
lãi_hiển_thị_ở_danh_sách = lãi(nguồn_đang_dùng)
tồn = tổng item.stock của các nguồn dùng được (Kho riêng: số dòng chưa bán)

tình_trạng (suy ra, KHÔNG lưu):
  'off'      enabled = 0
  'nosrc'    chưa gắn nguồn nào
  'out'      có nguồn nhưng không nguồn nào dùng được
  'selling'  enabled = 1 và có nguồn_đang_dùng
Khách chỉ thấy sản phẩm ở 'selling'. Sản phẩm 'out' khách thấy "Hết hàng" + nút báo khi có (giữ waitlist hiện có).
```

Tất cả các nơi khác (shop, đơn, báo cáo, API đại lý) gọi hàm này; xóa mọi phép tính lãi rải rác trong JS.

### 3.3 Gắn hàng nguồn

- Gắn vào sản phẩm có sẵn: thêm dòng `product_sources` với `priority = max + 10`.
- Hàng nguồn đã thuộc sản phẩm khác: chuyển sang (cập nhật `product_id`), ghi nhật ký, hộp gắn phải báo trước "1 hàng đang ở CapCut Pro 7 ngày, sẽ chuyển sang".
- Tạo sản phẩm mới khi gắn: tên lấy `pretty_title` của hàng nguồn đầu tiên (sửa được), danh mục đoán bằng `guess_category`, `enabled = 0` trừ khi người dùng bật "Bán ngay".
- Gỡ nguồn cuối cùng: sản phẩm thành 'nosrc', không tự xóa. Xóa sản phẩm là thao tác riêng; sản phẩm đã có đơn thì lưu trữ thay vì xóa.
- Không còn tự gộp theo tên khi đồng bộ (`_auto_map` tắt mặc định). Thay vào đó API trả `suggest_product_id` cho hàng chưa gắn có `norm_title` trùng một sản phẩm.

### 3.4 Kho riêng

- Nhập: dán nhiều dòng (mỗi dòng một tài khoản), một giá nhập cho cả lô, ghi chú mua từ đâu. Bỏ dòng trống, bỏ dòng trùng (trùng trong lô và trùng với dòng chưa bán), báo số dòng bỏ.
- Bán: lấy dòng chưa bán cũ nhất (FIFO), ghi `sold_ref` = mã đơn.
- Xóa dòng chưa bán được; dòng đã bán chỉ xem.
- Sổ tài khoản cũ bỏ hẳn. Tài khoản đã giao xem ở Đơn hàng (đã có).

### 3.5 API mới (thay toàn bộ endpoint của kho.js)

Tiền tố `/api/admin`. Trả JSON gọn, không trả trường không dùng.

| Phương thức | Đường dẫn | Mục đích | Ghi chú hiệu năng |
|---|---|---|---|
| GET | `/products` | Danh sách sản phẩm đã tính sẵn: id, name, category, logo, price, agent_price, profit, stock, state, src_count, active_src `{sid,name,cost}` | Một truy vấn gộp, không N+1. ETag. p95 < 80ms với 500 sản phẩm |
| GET | `/products/{id}` | Chi tiết + mảng sources `{item_id, sid, sup_name, title, code, cost, cost_delta_24h, stock, enabled, priority, profit, usable, reason}` + local `{left, lines?}` | p95 < 40ms |
| POST | `/products` | Tạo | |
| PATCH | `/products/{id}` | Sửa một phần (tên, danh mục, giá, route, enabled…) | Trả lại bản ghi đã tính |
| DELETE | `/products/{id}` | Xóa hoặc lưu trữ | |
| PUT | `/products/{id}/sources` | Đặt lại thứ tự và bật tắt: `[{item_id, enabled}]` theo đúng thứ tự | Một lệnh cho cả kéo thả |
| DELETE | `/products/{id}/sources/{item_id}` | Gỡ | |
| POST | `/products/{id}/local` | Nhập tài khoản `{lines, cost, note}` | Trả `{added, skipped_dup, skipped_empty}` |
| GET | `/products/{id}/local` | Danh sách dòng Kho riêng (phân trang 100) | Chỉ tải khi mở phần đó |
| DELETE | `/products/{id}/local/{line_id}` | Xóa dòng chưa bán | |
| GET | `/source-items` | Mọi hàng nguồn: id, sid, sup_name, title, code, cost, cost_delta_24h, stock, product_id, product_name, suggest_product_id, fresh | Trả toàn bộ một lần (nén gzip) nếu <= 10.000 dòng; lọc và tìm làm ở máy khách |
| POST | `/source-items/attach` | `{item_ids:[], product_id}` hoặc `{item_ids:[], new:{name, category, sell_now}}` | Một giao dịch SQLite |
| GET/POST/PUT/DELETE | `/suppliers…` | Giữ như hiện có | |
| POST | `/suppliers/{id}/sync` | Giữ | |
| GET | `/stream` | SSE cho admin (xem mục 9) | |

Xóa sau khi màn mới chạy: `/items/{iid}/map`, `/items/{iid}/use`, `/suppliers/{sid}/items/use`, `/ledger`, `/changes`, `/products/{pid}/merge`, `/products/{pid}/split`, `/products/{pid}/approve`, `/live`. Trước khi xóa grep toàn dự án (kể cả shop, báo cáo, test).

---

## 4. Màn Sản phẩm

### 4.1 Khung PC (>= 1024px)

```
┌───────────────────────────────────────────────────────────────────────────────────────────┐
│ Sản phẩm 44                         [ Tìm tên hoặc mã          ] [Lọc 2] [Sắp xếp] [+ Thêm] │
│ ( Đang bán  x ) ( Danh mục: AI  x )   Xóa lọc            <- chỉ hiện khi có lọc            │
├───┬──────────────────────────────────┬─────────────────┬───────────┬───────────┬──────┬────┬──┤
│ ☐ │ Sản phẩm                         │ Nguồn đang dùng │  Giá bán  │    Lãi    │  Tồn │Bán │  │
├───┼──────────────────────────────────┼─────────────────┼───────────┼───────────┼──────┼────┼──┤
│ ☐ │ [logo] CapCut Pro 1 tháng (fw)   │ 2D Store        │  79.000đ  │ +30.000đ  │  142 │ ●━ │ ⋮│
│   │        2DSTOREC78      3 nguồn   │ 49.000đ         │           │           │      │    │  │
│ ☐ │ [logo] CapCut Pro 7 ngày         │ Nas Nabi        │  14.000đ  │  +5.500đ  │  Hết │ ━○ │ ⋮│
│   │        CAPCUT7D        1 nguồn   │ 8.500đ  ↑1.500  │           │           │      │    │  │
│ ☐ │ [logo] ChatGPT Plus GGPay 30 ngày│ Chưa có nguồn   │      —    │     —     │   —  │ ━○ │ ⋮│
└───┴──────────────────────────────────┴─────────────────┴───────────┴───────────┴──────┴────┴──┘
```

Cột (bảng `table-layout: fixed`, khai báo `<colgroup>`):

| Cột | Rộng | Nội dung | Căn |
|---|---|---|---|
| Chọn | 40px | Ô chọn 16px | giữa |
| Sản phẩm | còn lại, min 260px | Logo 28px bo 6px; dòng 1 tên (14px, 500, một dòng, dấu ba chấm + `data-tip`); dòng 2 mã SKU (12px, muted) và "3 nguồn" (12px, muted) cách nhau 12px | trái |
| Nguồn đang dùng | 180px | Dòng 1 tên nguồn (13px); dòng 2 giá nhập (12px, muted) + biến động 24h nếu có (↑ đỏ, ↓ xanh). Không có: chữ "Chưa có nguồn" hoặc "Hết ở mọi nguồn" màu cảnh báo | trái |
| Giá bán | 120px | 14px, 500, số đều. Tự đặt: thêm icon `pencil` 12px muted sau số, tip "Giá tự đặt" | phải |
| Lãi | 110px | +30.000đ xanh, -2.000đ đỏ, 0đ muted. 13px, 500 | phải |
| Tồn | 72px | Số; 1–4 màu cảnh báo; 0 thành chữ "Hết" màu đỏ nhạt (`--c-loss-soft`), không nền | phải |
| Bán | 64px | Công tắc 36×20 | giữa |
| Thao tác | 40px | Nút icon `ellipsis-vertical` 28px: Sửa, Nhân bản, Xem trên cửa hàng, Xóa | giữa |

Hành vi:
- Bấm dòng (trừ ô chọn, công tắc, nút ⋮) mở **hộp Sản phẩm** (4.3). Hover dòng: nền `--row-hover` (xám rất nhạt), không đổi viền, không đổi màu chữ.
- Công tắc Bán: đổi ngay (lạc quan), gọi PATCH, lỗi thì trả lại + toast đỏ. Bật một sản phẩm 'nosrc' hoặc 'out': vẫn cho bật, toast vàng "Đã bật, nhưng chưa có nguồn còn hàng nên khách thấy Hết hàng".
- Chọn nhiều: thanh hành động dính đáy bảng (nền đặc, viền trên 1px, không trong suốt): "Đã chọn 3   [Bật bán] [Tắt bán] [Đổi danh mục] [Xóa]   [Bỏ chọn]".
- Tiêu đề cột bấm để sắp xếp (Sản phẩm, Giá bán, Lãi, Tồn). Mũi tên `arrow-up`/`arrow-down` 12px chỉ hiện ở cột đang sắp.
- Cuộn trong bảng, đầu bảng dính, nền đặc `--bg-surface`, có `box-shadow: 0 1px 0 var(--line)` khi đã cuộn.
- Danh sách trống: một khối giữa bảng "Chưa có sản phẩm. Vào Nguồn để tìm hàng và gắn." + nút "Mở Nguồn". Lọc ra trống: "Không có sản phẩm khớp lọc" + nút "Xóa lọc".

### 4.2 Lọc và sắp xếp (popover, không phải cột)

Nút **Lọc** (icon `list-filter` 16px + chữ "Lọc" + số lọc đang bật trong viên nền nhạt). Mở popover 320px dưới nút:

| Nhóm | Kiểu | Giá trị |
|---|---|---|
| Tình trạng | chip chọn nhiều | Đang bán, Đã tắt, Hết hàng, Chưa có nguồn |
| Danh mục | combobox chọn nhiều của kit | từ dữ liệu |
| Nguồn | combobox chọn nhiều | các nguồn đã kết nối + Kho riêng |
| Lãi | chip chọn một | Lỗ, Dưới 5.000đ, Mọi mức |
| Giá nhập đổi | chip chọn một | Tăng trong 24 giờ, Giảm trong 24 giờ, Trong 7 ngày |
| Khác | chip | Có Kho riêng, Giá tự đặt |

Chân popover: "Xóa lọc" (nút chữ) bên trái, số kết quả "18 sản phẩm" bên phải, áp dụng ngay khi chọn (không có nút Áp dụng). Lọc lưu vào `localStorage` theo màn.

Nút **Sắp xếp** (icon `arrow-up-down`): menu một chọn: Mới sửa, Tên A–Z, Giá bán, Lãi cao, Lãi thấp, Tồn ít, Bán chạy 30 ngày. Trên PC có thể bấm tiêu đề cột thay thế; hai cách đồng bộ một trạng thái.

Bỏ hẳn: bộ chọn "Mọi lúc", bộ chọn "Tồn kho", chip "Quy tắc giá" (chuyển về Cấu hình > Giá), chữ "Đồng bộ hh:mm:ss".

### 4.3 Hộp Sản phẩm (sửa và xem nguồn)

Popup lớn căn giữa, kích thước cố định PC 1040×min(720px, 90vh); tablet 92vw×88vh; mobile 100vw−16px × 100dvh−16px. Đầu và chân cố định, thân cuộn trong (`overflow-y:auto; overflow-x:hidden`). Mở tức thì bằng dữ liệu dòng đã có, phần nguồn hiện khung xương cùng chiều cao rồi thay khi `/products/{id}` về; không chèn hàng muộn làm nhảy bố cục.

```
┌──────────────────────────────────────────────────────────────────────────────────────┐
│ [logo] CapCut Pro 1 tháng (fw)                         Đang bán ●━          [x]     │
├────────────────────────────────┬─────────────────────────────────────────────────────┤
│ Thông tin                      │ Nguồn  3                     Lấy theo [Thứ tự|Rẻ nhất]│
│ Tên        [CapCut Pro 1 tháng]│ ┌───────────────────────────────────────────────────┐│
│ Danh mục   [Thiết kế        v] │ │⋮⋮ 2D Store       49.000đ  Tồn 142  +30.000đ  ●━ ⋯ ││
│ Bảo hành   [30] ngày           │ │   2DSTOREC78                  Đang dùng            ││
│ Mô tả      [               ]   │ │⋮⋮ RoboHubVN      52.000đ  Tồn 12   +27.000đ  ●━ ⋯ ││
│ Ảnh        [đổi ảnh]           │ │   776111        ↓3.000                             ││
│                                │ │⋮⋮ Nas Nabi       81.000đ  Tồn 4     -2.000đ  ●━ ⋯ ││
│ Giá                            │ │   CAPCUT1M        Lỗ, đơn sẽ bỏ qua               ││
│ Giá bán  [Tự động | Tự đặt]    │ │   Kho riêng      40.000đ  Còn 3    +39.000đ  ●━ ⋯ ││
│          79.000đ               │ │   Nhập lần cuối 20/12          [Nhập tài khoản]   ││
│          +60%, làm tròn 1.000  │ └───────────────────────────────────────────────────┘│
│ Giá đại lý [Tự động | Tự đặt]  │ [+ Gắn hàng nguồn]                                   │
│          72.000đ               │                                                      │
├────────────────────────────────┴─────────────────────────────────────────────────────┤
│ Đã bán 1.284                                                     [Hủy]   [Lưu]      │
└──────────────────────────────────────────────────────────────────────────────────────┘
```

Cột trái 360px cố định; cột phải phần còn lại. Dưới 900px: một cột, thứ tự Giá → Nguồn → Thông tin (giá và nguồn là việc làm nhiều nhất).

Khối Giá:
- Điều khiển phân đoạn `Tự động | Tự đặt` (component segmented của kit, chỉ báo trượt dùng chung).
- Tự động: số lớn 20px, 600 là giá tính theo nguồn đang dùng; dòng dưới 12px muted mô tả quy tắc; liên kết "Đổi quy tắc" mở Cấu hình > Giá ở tab mới của app (không rời hộp khi có thay đổi chưa lưu: hỏi bằng hộp xác nhận của kit).
- Tự đặt: ô số (không nút tăng giảm, tự thêm dấu chấm nghìn khi gõ, `inputmode="numeric"`).
- Khi gõ giá, cột Lãi của từng nguồn bên phải **cập nhật trực tiếp** (không đợi Lưu), đổi màu xanh/đỏ ngay.

Khối Nguồn (mỗi dòng 56px, hai tầng chữ):
- Tay kéo `grip-vertical` 16px muted (chỉ hiện khi Lấy theo = Thứ tự). Kéo thả bằng chuột và chạm; bàn phím: focus dòng, Alt+↑/↓.
- Tên nguồn 13px 500; dưới là mã hàng nguồn 12px muted (dấu ba chấm + tip).
- Giá nhập 13px số đều; dưới là biến động 24h nếu có.
- Tồn: "Tồn 142" / "Hết" / Kho riêng "Còn 3".
- Lãi theo giá bán hiện tại (kể cả đang gõ chưa lưu).
- Công tắc dùng nguồn này.
- Menu ⋯: Xem lịch sử giá (mở lớp phụ trong hộp, không mở popup thứ hai), Đồng bộ nguồn này, Gỡ khỏi sản phẩm.
- Nhãn trạng thái (12px, chữ màu, không nền, không chấm): "Đang dùng" xanh dương; "Lỗ, đơn sẽ bỏ qua" đỏ; "Nguồn đang lỗi" cam; "Hết hàng" muted. Một dòng chỉ một nhãn, ưu tiên theo thứ tự đó.
- Kho riêng luôn ở cuối nhóm nếu có; nút "Nhập tài khoản" mở khung nhập ngay trong cột phải (thay danh sách, có nút quay lại `chevron-left`), không mở popup chồng.

"+ Gắn hàng nguồn": thay cột phải bằng bộ chọn: ô tìm (tự điền tên sản phẩm, bôi đen sẵn để gõ đè), danh sách hàng nguồn chưa gắn trước, đã gắn chỗ khác sau (có chữ "đang ở X"), ô chọn nhiều, chân "Gắn 2" + "Quay lại". Không tự focus ô tìm trên mobile (tránh bật bàn phím che nửa màn).

Lưu: chỉ một nút Lưu cho cả hộp (thông tin, giá, thứ tự nguồn, bật tắt nguồn). Ngoại lệ: Gắn, Gỡ, Nhập tài khoản và công tắc Đang bán ở đầu hộp lưu ngay vì là hành động rõ ràng. Đóng hộp khi có thay đổi chưa lưu: hộp xác nhận của kit "Bỏ thay đổi?" [Ở lại] [Bỏ].

### 4.4 Tablet (768–1023px)

Ẩn cột Chọn (chọn nhiều bằng nhấn giữ dòng 400ms). Gộp "Nguồn đang dùng" vào dòng 2 của cột Sản phẩm ("2D Store 49.000đ"). Cột còn: Sản phẩm, Giá bán, Lãi, Tồn, Bán, ⋮.

### 4.5 Mobile (<= 767px, đo ở 340 và 390)

Danh sách thẻ, một cột, không cuộn ngang:

```
┌──────────────────────────────────────┐
│[logo] CapCut Pro 1 tháng (fw)    ●━  │  tên tối đa 2 dòng (line-clamp 2), công tắc canh trên
│       2D Store  49.000đ              │  13px muted
│ 79.000đ      Lãi +30.000đ    Tồn 142 │  hàng số: 3 cụm dàn đều, không dấu chấm giữa
└──────────────────────────────────────┘
```

Thanh trên: ô tìm chiếm hết chiều ngang; dòng dưới: [Lọc 2] [Sắp xếp] ……… [+ Thêm]. Mỗi nút cao 36px. Chạm vào thẻ mở hộp Sản phẩm.

---

## 5. Màn Nguồn

### 5.1 Khung PC

```
┌───────────────────────────────────────────────────────────────────────────────────────────┐
│ Nguồn  1.284 hàng       [ Tìm hàng ở mọi nguồn, ví dụ capcut ] [Lọc] [Sắp xếp] [Kết nối 5] │
│ Nas Nabi đang lỗi từ 18:40. Xem             <- chỉ hiện khi có nguồn lỗi, một dòng, màu cam │
├───┬──────────────────────────────────┬──────────────┬───────────┬───────┬──────────────────────┤
│ ☐ │ Hàng nguồn                       │ Nguồn        │  Giá nhập │   Tồn │ Sản phẩm             │
├───┼──────────────────────────────────┼──────────────┼───────────┼───────┼──────────────────────┤
│ ☐ │ CapCut Pro 1 tháng fw            │ 2D Store     │  49.000đ  │   142 │ CapCut Pro 1 tháng   │
│   │ 2DSTOREC78                       │              │           │       │                      │
│ ☐ │ Capcut pro 1m bh full            │ RoboHubVN    │  52.000đ  │    12 │ CapCut Pro 1 tháng   │
│   │ 776111                           │              │  ↓3.000   │       │                      │
│ ☐ │ CAPCUT PRO 30D                   │ KHO DỊCH VỤ  │  45.000đ  │    80 │ [Gắn]  Gợi ý: CapCut…│
│   │ CC30  Mới                        │              │           │       │                      │
└───┴──────────────────────────────────┴──────────────┴───────────┴───────┴──────────────────────┘
                     ┌──────────────────────────────────────────────────────────┐
  thanh dính đáy →   │ Đã chọn 3    [Gắn vào sản phẩm]    [Bỏ chọn]              │
                     └──────────────────────────────────────────────────────────┘
```

Cột:

| Cột | Rộng | Nội dung |
|---|---|---|
| Chọn | 40px | Ô chọn |
| Hàng nguồn | còn lại, min 280px | Tên gốc của nguồn (13px), dưới là mã (12px muted). Nhãn "Mới" (12px, chữ xanh dương, không nền) chỉ khi `first_seen` < 48 giờ **và** chưa gắn |
| Nguồn | 150px | Tên nguồn, dấu ba chấm |
| Giá nhập | 110px | Số đều, dưới là biến động 24h |
| Tồn | 72px | Số / "Hết" |
| Sản phẩm | 240px | Đã gắn: tên sản phẩm (liên kết, bấm mở hộp Sản phẩm). Chưa gắn: nút nhỏ "Gắn" 28px + chữ muted "Gợi ý: …" nếu có gợi ý (bấm gợi ý = gắn thẳng vào sản phẩm đó, toast có Hoàn tác 5 giây) |

Tìm:
- Gõ là lọc ngay trên máy (không gọi API), so khớp không dấu, không phân biệt hoa thường, nhiều từ (mọi từ phải có). Ví dụ "capcut 1 thang" khớp "CapCut Pro 1 tháng fw".
- Kết quả sắp mặc định: theo tên chuẩn hóa rồi giá nhập tăng dần, để cùng một mặt hàng của nhiều nguồn nằm liền nhau. Đây là cách "so sánh giá" thay cho nút So sánh.
- Chữ khớp được tô (nền `--hl` vàng rất nhạt, không đậm hơn).

Lọc (popover như 4.2): Nguồn (chọn nhiều), Tình trạng (Chưa gắn, Đã gắn), Còn hàng, Mới về 48 giờ, Giá nhập đổi (Tăng/Giảm 24 giờ, 7 ngày). Sắp xếp: Tên, Giá nhập thấp, Giá nhập cao, Tồn nhiều, Mới về.

### 5.2 Hộp Gắn vào sản phẩm

Popup cỡ vừa 640×min(560, 90vh), căn giữa.

```
┌────────────────────────────────────────────────────────┐
│ Gắn 3 hàng nguồn                                  [x]  │
├────────────────────────────────────────────────────────┤
│ ( Sản phẩm có sẵn | Tạo sản phẩm mới )                 │
│                                                        │
│ Sản phẩm  [ CapCut Pro 1 tháng (fw)             v ]    │  combobox có tìm, gợi ý sẵn
│                                                        │
│ Hàng nguồn          Giá nhập    Lãi với giá 79.000đ    │
│ 2D Store CC1M        49.000đ        +30.000đ           │
│ RoboHubVN 776111     52.000đ        +27.000đ           │
│ KHO DỊCH VỤ CC30     45.000đ        +34.000đ           │
│ 1 hàng đang ở "CapCut 30 ngày Cá nhân", sẽ chuyển sang │  cảnh báo màu cam, chỉ khi có
├────────────────────────────────────────────────────────┤
│                                     [Hủy]   [Gắn]      │
└────────────────────────────────────────────────────────┘
```

Tạo sản phẩm mới: Tên (điền sẵn, sửa được), Danh mục, công tắc "Bán ngay" (mặc định tắt), xem trước giá bán tự động và lãi từng hàng. Sau khi gắn: đóng hộp, các dòng cập nhật cột Sản phẩm tại chỗ, toast "Đã gắn 3 nguồn vào CapCut Pro 1 tháng" + nút "Mở".

### 5.3 Hộp Kết nối (quản lý nguồn API)

Nút "Kết nối" + số nguồn. Popup lớn, danh sách nguồn một cột trái 280px, chi tiết bên phải:

- Trái: mỗi nguồn một dòng: tên, dưới là trạng thái bằng chữ màu ("Hoạt động" xanh, "Lỗi" đỏ, "Tắt" muted) + số dư. Cuối danh sách "+ Thêm nguồn".
- Phải: Tên, Loại (combobox `KINDS`), Địa chỉ, Khóa API (ô thường, có nút Dán; không nút hiện/ẩn), Chu kỳ đồng bộ, Cảnh báo số dư dưới, công tắc Bật. Thông tin chỉ đọc: số hàng, lần đồng bộ cuối, độ trễ, lỗi cuối (chữ cam, xuống dòng được). Nút: [Đồng bộ ngay] [Xóa nguồn] … [Hủy] [Lưu].
- Kho riêng không có trong danh sách này.

### 5.4 Mobile màn Nguồn

Thẻ: dòng 1 tên hàng (2 dòng tối đa) + ô chọn bên phải; dòng 2 "2D Store   49.000đ   Tồn 142"; dòng 3 sản phẩm đã gắn hoặc nút "Gắn". Thanh chọn nhiều dính đáy màn, tránh vùng an toàn (`padding-bottom: env(safe-area-inset-bottom)`).

---

## 6. Hệ thiết kế

### 6.1 Token (thêm vào `tokens.css` của kit, không gõ cứng nơi khác)

```css
:root{
  /* khoảng cách */  --s1:4px; --s2:8px; --s3:12px; --s4:16px; --s5:24px; --s6:32px;
  /* control */      --h-ctrl:32px; --h-ctrl-sm:28px; --h-row:56px; --h-row-1:44px; --h-head:40px;
  /* bo */           --r-sm:6px; --r-md:8px; --r-lg:12px; --r-card:10px;
  /* chữ */          --fs-12:12px; --fs-13:13px; --fs-14:14px; --fs-15:15px; --fs-17:17px; --fs-20:20px;
                     --fw-regular:400; --fw-medium:500; --fw-semibold:600;  /* cấm 700 trở lên */
  /* nền */          --bg-app:#f7f7f8; --bg-surface:#ffffff; --row-hover:#fafafa; --row-selected:#fff5f2;
  /* nét */          --line:#ececee; --line-strong:#e0e0e3;
  /* chữ */          --t-1:#18181b; --t-2:#52525b; --t-muted:#8a8a93;
  /* thương hiệu */  --accent:#ef5a3c; --accent-hover:#e04a2c; --accent-soft:#fff1ec;
  /* ngữ nghĩa */    --c-profit:#15803d;  --c-profit-soft:#f0fdf4;
                     --c-loss:#dc2626;    --c-loss-soft:#ef8a8a;  --c-loss-bg:#fef2f2;
                     --c-warn:#b45309;    --c-warn-bg:#fffbeb;
                     --c-info:#2563eb;    --c-info-bg:#eff6ff;
                     --hl:#fff6cc;
  /* lớp */          --z-sticky:10; --z-bulkbar:20; --z-popover:40; --z-modal:50; --z-toast:60; --z-tip:70;
  /* chuyển động */  --dur-fast:120ms; --dur:160ms; --dur-slow:200ms; --ease-apple:cubic-bezier(.25,.1,.25,1);
  /* icon */         --ic-sm:14px; --ic:16px; --ic-stroke:1.75;
}
@media (max-width:767px){ :root{ --h-ctrl:36px; --h-ctrl-sm:32px; --h-row:64px; } }
```

Màu tối (dark mode đã có): khai báo lại cùng tên token trong `[data-theme=dark]`, đo tương phản >= 4.5:1 cho chữ thường, >= 3:1 cho số lớn.

### 6.2 Quy tắc màu theo ý nghĩa

| Ý nghĩa | Chữ | Nền | Icon | Dùng ở |
|---|---|---|---|---|
| Lãi dương | `--c-profit` | không | không | cột Lãi |
| Lỗ | `--c-loss` | không | không | cột Lãi, nhãn "Lỗ, đơn sẽ bỏ qua" |
| Giá nhập tăng (bất lợi cho mình) | `--c-loss` | không | `arrow-up` 12px | dưới giá nhập |
| Giá nhập giảm (có lợi) | `--c-profit` | không | `arrow-down` 12px | dưới giá nhập |
| Tồn thấp 1–4 | `--c-warn` | không | không | cột Tồn |
| Hết | `--c-loss-soft` | không | không | cột Tồn |
| Đang dùng | `--c-info` | không | không | nhãn nguồn |
| Cảnh báo cần làm | `--c-warn` | `--c-warn-bg` | `circle-alert` | dải báo nguồn lỗi, cảnh báo chuyển hàng |
| Số lọc đang bật | `--accent` | `--accent-soft` | không | viên số trên nút Lọc |
| Chưa có dữ liệu | `--t-muted` | không | không | "—" |

Nền màu chỉ dùng cho viên số đếm và dải cảnh báo. Không tô nền ô bảng theo trạng thái.

### 6.3 Icon (Lucide, nét 1.75, một khái niệm một icon)

| Khái niệm | Icon | Ghi chú |
|---|---|---|
| Menu Sản phẩm | `package` | |
| Menu Nguồn | `store` | |
| Kết nối | `plug` | |
| Tìm | `search` | |
| Lọc | `list-filter` | **thêm vào icons.js** |
| Sắp xếp | `arrow-up-down` | |
| Thêm | `plus` | |
| Gắn | `link` | |
| Gỡ | `unlink` | **thêm vào icons.js** |
| Đồng bộ | `refresh-cw` | xoay 1 vòng 600ms khi chạy, không xoay liên tục |
| Nhập tài khoản | `upload` | |
| Sửa | `pencil` | |
| Xóa | `trash-2` | |
| Thêm thao tác | `ellipsis-vertical` | **thêm vào icons.js** |
| Kéo thứ tự | `grip-vertical` | |
| Sao chép | `copy` | **thêm vào icons.js** |
| Đóng | `x` | qua `kit.close()` |
| Cảnh báo | `circle-alert` | |
| Tăng / giảm | `arrow-up` / `arrow-down` | 12px |
| Quay lại | `chevron-left` | |

Kích thước: 16px trong nút, 14px trong chữ, 12px cạnh số. Màu icon = màu chữ cạnh nó (`currentColor`). Xóa khỏi hai màn này: `layers`, `truck`, `book-open`, `trending-up`, `tags`, mọi sparkline.

### 6.4 Chữ

- Một họ chữ của dự án, tải đủ tệp 400/500/600; `font-synthesis: none` để trình duyệt không tự đậm giả (gây "bôi đậm, thô dày").
- Số tiền, tồn, lãi: `font-variant-numeric: tabular-nums`, căn phải, `white-space: nowrap`, không bao giờ dấu ba chấm.
- Định dạng tiền một hàm `fmtVnd()`: `79.000đ`, không khoảng trắng trước đ; lãi có dấu `+`/`−` (dùng dấu trừ thật U+2212 hoặc `-` thống nhất một loại).
- `-webkit-font-smoothing: antialiased` trên nền sáng để tránh chữ dày trên macOS.
- Không chữ in hoa toàn bộ do CSS; tên nguồn hiển thị đúng như dữ liệu.

### 6.5 Luật CSS chống lỗi (mỗi luật có kiểm tra tự động)

| Lớp lỗi | Luật | Kiểm tra |
|---|---|---|
| Lệch cột | `table-layout:fixed` + `<colgroup>`; tiêu đề và ô cùng `text-align` và cùng padding | sweep: so `left/right` của chữ tiêu đề và chữ ô đầu mỗi cột, lệch <= 1px |
| Đè chèn | Ô chữ có `min-width:0`; flex con có `min-width:0`; không `position:absolute` trong ô bảng trừ tip | sweep: không cặp phần tử hiển thị nào trong dòng giao nhau > 0px |
| Che khuất | Mọi lớp nổi qua `layers.js`, z-index chỉ từ token | lint: cấm `z-index:` số trần |
| Thiếu chữ không dấu ba chấm | Ô chữ một dòng: `overflow:hidden; text-overflow:ellipsis; white-space:nowrap` + `data-tip` đủ chữ | sweep: phần tử có `scrollWidth > clientWidth` mà không có `text-overflow:ellipsis` là lỗi |
| Trong suốt khi cuộn | Đầu bảng dính, thanh chọn nhiều, đầu và chân popup: nền đặc từ token | lint: `position:sticky` phải có `background` không trong suốt; sweep: cuộn 300px, chụp màu nền đầu bảng, alpha = 1 |
| Lệch kích thước | Chiều cao control chỉ từ `--h-ctrl*`; công tắc 36×20; ô chọn 16×16; logo 28×28 | sweep: đo mọi nút/ô nhập trong thanh công cụ cùng chiều cao ±0px |
| Bôi đậm, lệch font | `font-weight` chỉ 400/500/600 qua token; một `font-family` | lint: cấm `font-weight:700|800|900|bold`, cấm `font-family` ngoài token |
| To thô dày | Icon nét 1.75, cỡ 12/14/16; chữ tối đa 20px trong hai màn | lint: cấm `stroke-width` khác token; sweep: không chữ > 20px trong `#pProducts, #pSources` |
| Rớt hai dòng | Nút, chip, tiêu đề cột `white-space:nowrap` | sweep: chiều cao nút = `--h-ctrl` ở 340px |
| Cuộn ngang | Vùng cuộn `overflow-x:hidden`; mobile một cột | sweep: `document.scrollingElement.scrollWidth <= innerWidth` ở 340/390 |
| Nhảy bố cục | Khung xương cùng chiều cao nội dung thật; ảnh logo có kích thước cố định | sweep: CLS < 0.02 khi mở màn và mở hộp |
| Hover đen/đỏ | Hover chỉ đổi nền sang `--row-hover` hoặc `--accent-hover`; nút chính chữ trắng mọi trạng thái | lint luật hiện có + sweep màu tính toán khi hover |
| Thanh cuộn hiện | Ẩn thanh cuộn theo luật dự án | lint luật hiện có |

---

## 7. Lặp chữ và hiển thị thừa cần dọn

1. Bỏ "Mới" ở màn Sản phẩm. Ở màn Nguồn chỉ cho hàng < 48 giờ và chưa gắn.
2. Tồn 0: chữ "Hết", một màu nhạt. Không lặp số 0 đỏ.
3. Giá bán trống: "—" muted, kèm tình trạng ở cột Nguồn đang dùng ("Chưa có nguồn"), không lặp ở cột Lãi và Tồn (hai cột đó cũng "—" muted).
4. Số đếm chỉ ở một chỗ: cạnh tiêu đề màn ("Sản phẩm 44"). Bỏ "44 sản phẩm" trong thanh công cụ, bỏ số trong tiêu đề cột.
5. "Đồng bộ hh:mm:ss": bỏ. Chỉ hiện dải cảnh báo khi nguồn lỗi hoặc dữ liệu cũ hơn 3 chu kỳ.
6. Huy hiệu số 39 ở menu Sản phẩm: chỉ đếm việc cần làm thật (sản phẩm đang bán mà hết ở mọi nguồn, hoặc đang lỗ). Ghi rõ trong `data-tip`. Menu Nguồn có huy hiệu khi có nguồn lỗi.
7. Tên nguồn bị cắt "KHO DỊCH V...": cột Nguồn 150px đủ cho 18 ký tự; dài hơn dùng dấu ba chấm + tip. Cho phép đặt tên hiển thị ngắn cho nguồn trong Kết nối.
8. Tooltip giải thích nghĩa của công tắc (kiểu "Bật: đưa mã vào tab…") là dấu hiệu thiết kế sai; màn mới không cần tooltip giải thích nghĩa nút.

---

## 8. Trạng thái tương tác

| Thành phần | Mặc định | Hover (chỉ `@media (hover:hover)`) | Nhấn | Focus bàn phím | Tắt |
|---|---|---|---|---|---|
| Nút chính | nền `--accent`, chữ trắng | `--accent-hover`, chữ trắng | scale .98 120ms | vòng 2px `--accent-soft` | 50% độ mờ, không đổi màu |
| Nút phụ | nền trắng, viền `--line-strong` | nền `--row-hover` | nền `--line` | vòng nhạt | 50% |
| Nút icon | trong suốt, icon `--t-2` | nền `--row-hover` | nền `--line` | vòng nhạt | 50% |
| Dòng bảng | nền trắng | `--row-hover` | | vòng trong 2px nhạt | |
| Dòng đã chọn | `--row-selected` | giữ | | | |
| Công tắc | xám `#d4d4d8` / bật `--accent` | không đổi | | vòng nhạt | 50% |
| Ô nhập | nền `#f4f4f5`, không viền | không đổi | | không viền, không bóng (luật 22) | 50% |

Chuyển động: popover và popup hiện 120ms mờ dần + dịch 4px, không trượt từ đáy, không nảy. Dòng được vá dữ liệu realtime: nền `--hl` mờ dần trong 600ms (một lần).

---

## 9. Realtime và hiệu năng

### 9.1 Kho dữ liệu máy khách

`frontend/static/js/admin/catalog/store.js`: một bộ nhớ chuẩn hóa `products: Map`, `items: Map`, `suppliers: Map`. Hai màn chỉ đọc từ đây. Lưu bản chụp vào `localStorage` (gọn: các trường hiển thị) để lần mở sau vẽ ngay rồi tải mới ở nền.

### 9.2 SSE

Dùng `app/core/events.py` có sẵn. Kênh `admin`:

| Sự kiện | Dữ liệu | Khi nào |
|---|---|---|
| `item` | `{id, cost, stock, present, cost_delta_24h}` | Đồng bộ thấy thay đổi (chỉ phát dòng đổi) |
| `product` | bản ghi đã tính của `/products` | Sửa sản phẩm, đổi nguồn, hoặc `item` làm đổi giá/lãi/tồn/nguồn đang dùng |
| `supplier` | `{id, status, balance, last_sync, last_error}` | Đổi trạng thái |
| `ver` | `{ver}` | Nhịp 25 giây giữ kết nối |

Máy khách: nhận sự kiện → cập nhật Map → vá đúng ô theo `data-id` (không vẽ lại bảng, giữ cuộn, giữ chọn, giữ focus). Dòng đang mở trong hộp Sản phẩm: cập nhật phần nguồn nhưng không ghi đè ô người dùng đang sửa. Mất kết nối: tự nối lại sau 1s, 2s, 5s, 10s; mất quá 30 giây thì gọi `/products?since=<ver>` lấy phần chênh. Tab ẩn: đóng SSE, mở lại khi hiện.

Xóa `live.js` vòng 7 giây sau khi SSE chạy ổn.

### 9.3 Ngân sách đo được

| Việc | Ngưỡng |
|---|---|
| Vào màn (có bản chụp) đến khi thấy dòng | <= 100ms |
| Vào màn lần đầu (không bản chụp) | <= 600ms trên mạng nội bộ |
| Mở popover Lọc, menu ⋮ | <= 50ms |
| Mở hộp Sản phẩm đến khi thấy khung | <= 50ms; phần nguồn đầy đủ <= 300ms |
| Gõ tìm ở màn Nguồn, 10.000 dòng | mỗi phím <= 16ms (chỉ mục bỏ dấu dựng sẵn khi tải) |
| Cuộn bảng 10.000 dòng | 60 khung/giây; danh sách ảo, chỉ vẽ dòng nhìn thấy + 10 dòng đệm |
| Bật tắt công tắc | phản hồi giao diện <= 16ms (lạc quan) |
| Sự kiện SSE đến khi ô đổi | <= 1 giây |
| API `/products` 500 sản phẩm | p95 <= 80ms |
| API `/source-items` 10.000 dòng | p95 <= 250ms, gzip <= 400KB |
| CLS màn và hộp | < 0.02 |
| Mỗi file JS mới | < 15KB |

Tách file:
```
frontend/static/js/admin/catalog/store.js      kho dữ liệu, SSE, bản chụp
frontend/static/js/admin/catalog/format.js     fmtVnd, delta, bỏ dấu, khớp tìm
frontend/static/js/admin/catalog/filters.js    popover Lọc + Sắp xếp dùng chung hai màn
frontend/static/js/admin/products/list.js      màn Sản phẩm
frontend/static/js/admin/products/editor.js    hộp Sản phẩm
frontend/static/js/admin/products/local.js     Kho riêng trong hộp
frontend/static/js/admin/sources/list.js       màn Nguồn (danh sách ảo)
frontend/static/js/admin/sources/attach.js     hộp Gắn
frontend/static/js/admin/sources/connect.js    hộp Kết nối
backend/app/api/admin_catalog.py               API mục 3.5
backend/app/services/catalog.py                công thức mục 3.2 (viết lại)
```

---

## 10. Kế hoạch làm theo Pha, đội agent và skill

Chính sách dự án: mặc định không gọi agent, script trước. Việc này là "đổi lớn" nên được dùng agent theo bảng dưới, tối đa 2 agent chạy cùng lúc, agent đọc/đo dùng mô hình nhỏ (haiku), agent quyết định thiết kế và sửa logic dùng sonnet. Agent không chạy ngầm, chỉ chạy khi Pha gọi. Mỗi agent nhận `.aipro/BRIEF.md` (dưới 2KB) + đúng một nhiệm vụ, không fork cả cuộc trò chuyện.

### Pha 0. Khóa phạm vi (không viết code)
- Agent: `planner` (sonnet), `decision-keeper` (haiku).
- Skill: `ai-pro-design`, `ui-ux-pro-max` (tra cứu).
- Việc: đọc file này, tra DECISIONS/REGRESSIONS, liệt kê mâu thuẫn; ghi 13 quyết định ở mục 13; tạo `ai/rules/MAP.md` cho các file ở 9.3.
- Cổng: danh sách mâu thuẫn = rỗng hoặc đã được chủ dự án trả lời.

Prompt:
```
[planner] Đọc docs/REBUILD_SAN_PHAM_NGUON.md và chạy aipro_index --find cho: sản phẩm, nguồn,
bảng, popup, tab, lọc, màu, icon. Trả về: (1) luật cũ mâu thuẫn với đặc tả, trích số hiệu luật;
(2) danh sách file sẽ tạo/sửa/xóa; (3) rủi ro dữ liệu. Không sửa code.
```

### Pha 1. Dữ liệu và API
- Agent: `architect` (sonnet) duyệt thiết kế, `tdd-guide` (sonnet) viết test trước.
- Việc: migration 3.1; viết lại `catalog.py` theo 3.2; tạo `admin_catalog.py` theo 3.5; SSE 9.2 phía server.
- Cổng: `cd backend && pytest -q` xanh, gồm các test ở mục 11.2 nhóm L. Đo p95 API bằng script nhỏ trên dữ liệu demo nhân 10.

Prompt:
```
[tdd-guide] Viết pytest cho các luật trong mục 3.2 và 3.3 của docs/REBUILD_SAN_PHAM_NGUON.md
TRƯỚC khi sửa code: nguồn đang dùng theo 'order' và 'cheap', bỏ qua nguồn lỗ, nguồn tắt, nguồn
hết, nhà cung cấp down; giá tự động theo nguồn đang dùng; tình trạng off/nosrc/out/selling; gắn
chuyển hàng từ sản phẩm khác; Kho riêng FIFO và chống trùng; migration chạy hai lần không hỏng.
Dùng DATA_DIR=/tmp/... không đụng data/.
```

### Pha 2. Kit và token
- Agent: `design-guardian` (sonnet).
- Việc: thêm token 6.1, icon thiếu 6.3, component dùng chung: `kit.filterPop`, `kit.sortMenu`, `kit.bulkBar`, `kit.segmented` (nếu chưa có), `kit.money`, `kit.delta`, `kit.vlist` (danh sách ảo), `kit.drag` (kéo thả có bàn phím). Thêm luật lint mục 6.5.
- Cổng: `python3 ai/kit/lint.py .` = 0 lỗi; trang mẫu kit render đủ trạng thái mục 8.

### Pha 3. Màn Sản phẩm + hộp Sản phẩm
- Agent: chính phiên làm; `code-reviewer` (sonnet) duyệt cuối Pha.
- Skill: `frontend-design` (chỉ để giữ hướng sạch, không thêm hiệu ứng), `ai-pro-design`.
- Cổng: `sweep.py --only products` xanh ở 340, 390, 768, 1024, 1280, 1920; `popup_stable.py` cho hộp Sản phẩm; `crawl.py` bấm hết nút.

### Pha 4. Màn Nguồn + hộp Gắn + hộp Kết nối
- Như Pha 3, `--only sources`.

### Pha 5. Realtime và hiệu năng
- Agent: `performance-optimizer` (sonnet), `silent-failure-hunter` (haiku) tìm chỗ nuốt lỗi.
- Cổng: mọi ngưỡng ở 9.3 đạt, có số đo ghi vào TEAM-LOG.

### Pha 6. Kiểm thử người dùng và quét lớp lỗi
- Agent: `e2e-runner` (haiku) chạy kịch bản mục 11.1; `ui-measure-auditor` (haiku) đo; `a11y-architect` (haiku); `bug-class-sweeper` (haiku) quét cả dự án cho mỗi lớp lỗi tìm ra.
- Cổng: `lint` 0, `sweep` đầy đủ xanh, `BASE=http://localhost:8090 python3 ai/kit/uipro_audit.py --strict` 0 lỗi, toàn bộ 11.x đạt. Duyệt **ảnh chụp** hai màn và ba hộp ở 340, 390, 768, 1280, 1920 (không chỉ nhìn số).

### Pha 7. Dọn code cũ
- Agent: `refactor-cleaner` (haiku).
- Việc: xóa theo mục 12, grep chắc không còn tham chiếu; chạy lại toàn bộ cổng.

Bảng báo cáo cuối mỗi Pha (bắt buộc):

| agent | việc | phát hiện | đã sửa | chưa sửa |
|---|---|---|---|---|

---

## 11. Kiểm thử

Chạy server riêng cho test: `DATA_DIR=/tmp/rb DEMO_MODE=1 python -m uvicorn server:app --app-dir backend --port 8096`. Không đụng `data/`.

Dữ liệu demo phải có đủ ca: sản phẩm 1, 2, 3, 5 nguồn; nguồn lỗ; nguồn hết; nhà cung cấp down; Kho riêng có và không; tên rất dài (80 ký tự, có dấu và ký tự `|`); tên nguồn dài; giá 7 chữ số (1.789.000đ); 10.000 hàng nguồn cho đo hiệu năng.

### 11.1 Hành trình người dùng (đánh giá bằng góc nhìn người bán, không phải code)

Mỗi hành trình ghi: số lần bấm, thời gian hoàn thành, chỗ nào phải dừng lại suy nghĩ. Ngưỡng nêu là tối đa.

| # | Tình huống | Các bước mong đợi | Ngưỡng |
|---|---|---|---|
| U1 | Nguồn mới bán CapCut, tôi muốn bán | Nguồn → gõ "capcut" → tích 2 dòng → Gắn vào sản phẩm → chọn "CapCut Pro 1 tháng" → Gắn | 6 lần bấm, không đọc tooltip nào |
| U2 | Tạo sản phẩm Canva mới từ 2 nguồn | Nguồn → "canva" → tích 2 → Gắn → Tạo mới → bật Bán ngay → Gắn | 7 lần bấm; giá bán và lãi thấy được trước khi bấm Gắn |
| U3 | Xem bán CapCut lãi bao nhiêu ở từng nguồn | Sản phẩm → bấm dòng → nhìn cột phải | 1 lần bấm |
| U4 | Đổi giá bán thử xem lãi | Trong hộp, chọn Tự đặt, gõ giá | Lãi từng nguồn đổi ngay khi gõ, không cần Lưu |
| U5 | Ưu tiên nguồn rẻ hơn | Trong hộp, kéo nguồn lên đầu, hoặc chọn "Rẻ nhất" | Nhãn "Đang dùng" chuyển ngay; Lưu |
| U6 | Mua tài khoản về test, bán lại | Sản phẩm → mở → Nhập tài khoản → dán 5 dòng, giá 40.000 → Nhập | Toast "Đã nhập 5"; Tồn và Lãi dòng Kho riêng hiện ngay |
| U7 | Tìm sản phẩm đang lỗ | Lọc → Lãi: Lỗ | 2 lần bấm |
| U8 | Biết nguồn nào vừa tăng giá | Nguồn → Lọc → Giá nhập đổi: Tăng 24 giờ | 3 lần bấm |
| U9 | Một nguồn chết giữa ngày | Không làm gì | Dải cảnh báo hiện ở màn Nguồn trong <= 1 giây; sản phẩm tự chuyển nguồn đang dùng; sản phẩm hết mọi nguồn hiện "Hết ở mọi nguồn" |
| U10 | Thêm nguồn API mới | Nguồn → Kết nối → Thêm nguồn → điền → Lưu → Đồng bộ ngay | Hàng mới xuất hiện ở danh sách không cần F5 |
| U11 | Tắt bán hàng loạt | Sản phẩm → tích 5 → Tắt bán | 3 lần bấm |
| U12 | Gỡ một nguồn bán chậm | Mở sản phẩm → ⋯ ở dòng nguồn → Gỡ | Dòng biến mất; ở màn Nguồn hàng đó về "Chưa gắn" |
| U13 | Người mới vào lần đầu, chưa nguồn nào | Mở Sản phẩm | Thấy hướng dẫn một câu + nút Mở Nguồn; ở Nguồn thấy nút Kết nối nổi bật |
| U14 | Làm trên điện thoại 390px | U1, U3, U6 | Không cuộn ngang, không phóng to, không nút bị bàn phím che |

### 11.2 Ca kiểm thử logic (pytest, nhóm L)

| Mã | Đầu vào | Kết quả |
|---|---|---|
| L01 | route=order, nguồn A(pri 10, cost 49k, tồn 5), B(pri 20, cost 45k) | Đang dùng A |
| L02 | như L01, route=cheap | Đang dùng B |
| L03 | A tồn 0 | Đang dùng B |
| L04 | A cost >= giá bán | A bị bỏ, nhãn "Lỗ, đơn sẽ bỏ qua" |
| L05 | Nhà cung cấp của A status down | A bỏ qua |
| L06 | Mọi nguồn hết | state = out, khách thấy Hết hàng |
| L07 | Không nguồn | state = nosrc |
| L08 | enabled=0 | state = off, khách không thấy |
| L09 | Giá tự động, cost nguồn đang dùng đổi | Giá bán đổi theo quy tắc, phát sự kiện `product` |
| L10 | Giá tự đặt, cost đổi | Giá bán giữ, lãi đổi |
| L11 | Gắn hàng đang thuộc sản phẩm X vào Y | Chuyển sang Y, X còn lại đúng, nhật ký có dòng |
| L12 | Gắn với new.name trùng tên sản phẩm đã có | Báo lỗi rõ "Đã có sản phẩm tên này", không tạo trùng |
| L13 | Nhập Kho riêng 6 dòng, 1 trống, 1 trùng | added 4, skipped_empty 1, skipped_dup 1 |
| L14 | Bán 2 từ Kho riêng có 2 lô giá 40k và 45k | Lấy 2 dòng cũ nhất, cost_total đúng theo từng dòng |
| L15 | Migration chạy 2 lần trên dữ liệu demo | Không lỗi, số sản phẩm và nguồn giữ nguyên, review → enabled=0 |
| L16 | Đồng bộ thấy hàng mới tên trùng sản phẩm | Không tự gắn; `suggest_product_id` đúng |
| L17 | Xóa sản phẩm có đơn | Lưu trữ, không xóa |
| L18 | PUT sources đổi thứ tự 3 nguồn | priority 10, 20, 30 đúng thứ tự gửi |
| L19 | Giá đại lý tự động > giá bán | Bị chặn bằng giá bán (giữ luật cũ) |
| L20 | Đơn đang tạo khi nguồn đổi giá | Đơn dùng giá lúc tạo, không đổi giữa chừng |

### 11.3 Ca kiểm thử giao diện (sweep / e2e)

| Mã | Kiểm | Cách đo | Đạt |
|---|---|---|---|
| UI01 | Thanh công cụ một hàng ở >= 1024px | top của mọi control bằng nhau | lệch 0px |
| UI02 | Chiều cao control | đo `getBoundingClientRect().height` | = `--h-ctrl` |
| UI03 | Tiêu đề cột thẳng chữ ô | so `left` (trái) / `right` (phải) | <= 1px |
| UI04 | Tên dài 80 ký tự | `scrollWidth > clientWidth` → có ellipsis + data-tip | 100% ô |
| UI05 | Tiền 1.789.000đ không cắt | `scrollWidth <= clientWidth` | 100% |
| UI06 | Đầu bảng không trong suốt khi cuộn | cuộn 300px, màu nền tính toán | alpha 1 |
| UI07 | Thanh chọn nhiều không che dòng cuối | cuộn hết, dòng cuối nằm trên thanh | khoảng cách >= 8px |
| UI08 | Popover Lọc không tràn màn | ở 340px | nằm trong viewport, cách mép >= 8px |
| UI09 | Popover đóng khi bấm ngoài, Esc | e2e | đóng |
| UI10 | Một lớp phủ một nút đóng | mở hộp Sản phẩm rồi Gắn hàng nguồn | không popup thứ hai, toast ẩn khi popup mở |
| UI11 | Hộp không nhảy khi dữ liệu về | CLS trong 1 giây đầu | < 0.02 |
| UI12 | Gõ giá cập nhật lãi | e2e gõ 85000 | lãi đổi trong <= 1 khung hình, màu đúng dấu |
| UI13 | Kéo thả nguồn bằng bàn phím | Alt+↑ | thứ tự đổi, nhãn Đang dùng đúng |
| UI14 | Không chữ đậm > 600 | quét `getComputedStyle().fontWeight` | 0 vi phạm |
| UI15 | Một font | quét `fontFamily` | 1 giá trị |
| UI16 | Icon đúng bảng 6.3 | quét `data-ic` trong hai màn | 0 icon ngoài danh sách |
| UI17 | Không cuộn ngang | 340/390/768 | `scrollWidth <= innerWidth` |
| UI18 | Nút không rớt dòng | 340px | chiều cao nút = token |
| UI19 | Dark mode tương phản | đo màu tính toán | >= 4.5:1 chữ, >= 3:1 số lớn |
| UI20 | Không `title=` | lint | 0 |
| UI21 | Thanh chọn nhiều tránh vùng an toàn iOS | mô phỏng `safe-area-inset-bottom: 34px` | nút không bị che |
| UI22 | Bàn phím mobile không che nút Gắn | mô phỏng visualViewport cao 60% | chân hộp nằm trên bàn phím |
| UI23 | Hover chỉ có trên thiết bị có chuột | lint: `:hover` ngoài `@media (hover:hover)` | 0 |
| UI24 | Trạng thái nút chính khi chạm mobile | màu chữ khi `:active` | trắng |

### 11.4 Realtime

| Mã | Kịch bản | Đạt |
|---|---|---|
| R01 | Đổi cost một hàng ở server | Ô Giá nhập (Nguồn) và Lãi (Sản phẩm) đổi <= 1s, chỉ dòng đó nháy |
| R02 | Đang cuộn giữa bảng khi có sự kiện | scrollTop không đổi |
| R03 | Đang gõ trong ô tìm | focus và con trỏ giữ nguyên |
| R04 | Đang chọn 3 dòng | vẫn chọn 3 dòng |
| R05 | Đang sửa giá trong hộp, cost đổi | ô giá không bị ghi đè; lãi tính lại theo cost mới |
| R06 | Tắt mạng 40 giây rồi bật | tự nối lại, lấy phần chênh, dữ liệu khớp server |
| R07 | Hai tab admin, tab 1 bật bán | tab 2 công tắc đổi <= 1s |
| R08 | Tab ẩn 5 phút | không có kết nối SSE mở; hiện lại thì đồng bộ |

### 11.5 Thiết bị

Chạy toàn bộ 11.3 ở: 340×740, 390×844, 768×1024, 1024×768, 1280×800, 1440×900, 1920×1080. Chụp ảnh: màn Sản phẩm, màn Nguồn, hộp Sản phẩm, hộp Gắn, hộp Kết nối, popover Lọc mở; mỗi ảnh xem bằng mắt (agent mô tả lại điều thấy) trước khi báo xong.

### 11.6 Tiêu chí xong toàn bộ

- `python3 ai/kit/lint.py .` = 0.
- `python3 ai/kit/sweep.py` toàn bộ xanh; `crawl.py`, `popup_stable.py` xanh.
- `BASE=http://localhost:8090 python3 ai/kit/uipro_audit.py --strict` = 0 lỗi.
- `pytest -q` xanh.
- Mọi ngưỡng 9.3 có số đo thật trong TEAM-LOG.
- U1–U14 đạt ngưỡng; ghi số lần bấm thực tế.
- Không còn chuỗi cấm ở mục 2.3 trong hai màn (lint quét chuỗi hiển thị).

---

## 12. Xóa khỏi dự án sau khi màn mới chạy

- `frontend/static/js/admin/kho.js` (toàn bộ), `frontend/static/js/admin/stock.js` nếu chỉ phục vụ kho cũ, phần vẽ bảng sản phẩm cũ trong `admin.js` (`drawProducts`, `P_TAB`, `updateSupChips`), `live.js`.
- CSS lớp `kh-*` trong `pipeline/extra.css` và `pipeline/support.css`; chạy `dedupe.py` và kiểm tra `app.css` giảm dung lượng.
- Endpoint cũ liệt kê ở cuối 3.5.
- `catalog.merge_key` dùng để tự gộp, `_auto_map` (giữ hàm chuẩn hóa tên cho gợi ý).
- Chuỗi i18n không còn dùng.
- Trước khi xóa: grep tên hàm và đường dẫn trong toàn dự án, kể cả `ai/kit` và `backend/tests`.

---

## 13. Quyết định cần ghi vào `ai/rules/DECISIONS.md`

| Mã | Quyết định | Kiểm tra tự động |
|---|---|---|
| D-P01 | Sản phẩm và Nguồn là hai mục menu, không tab bên trong | sweep: không phần tử `[role=tablist]` trong hai màn |
| D-P02 | Không tự tạo sản phẩm khi đồng bộ; chỉ gợi ý | pytest L16 |
| D-P03 | Lãi hiển thị theo nguồn đang dùng, không theo nguồn rẻ nhất | pytest L01, L02 |
| D-P04 | Thuộc tính là cột; rẻ nhất, biến động, lãi cao thấp là lọc hoặc sắp xếp | lint chuỗi: không tiêu đề cột "Nguồn rẻ nhất", "Biên", "Nhịp" |
| D-P05 | Từ điển mục 2.3 | lint chuỗi hiển thị |
| D-P06 | Kho riêng là một nguồn trong sản phẩm, không có màn riêng | sweep |
| D-P07 | Tồn 0 hiện "Hết", không số 0 đỏ | sweep |
| D-P08 | "Mới" chỉ ở màn Nguồn, hàng < 48 giờ chưa gắn | sweep |
| D-P09 | Một nút Lưu cho hộp Sản phẩm; Gắn, Gỡ, Nhập, Đang bán lưu ngay | e2e |
| D-P10 | Realtime bằng SSE, vá theo ô, không vẽ lại bảng | e2e R02–R04 |
| D-P11 | Màu ngữ nghĩa mục 6.2; giá nhập tăng màu đỏ, giảm màu xanh | sweep màu tính toán |
| D-P12 | Icon mục 6.3, một khái niệm một icon | sweep UI16 |
| D-P13 | Không chữ đậm quá 600, `font-synthesis:none` | lint + sweep UI14 |
