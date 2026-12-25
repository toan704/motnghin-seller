"""Bộ dữ liệu thử đủ tình huống (D-161). Tách hẳn khỏi dữ liệu thật: khách thu_..., hàng THU-..., nguồn loại trial, giao dịch THU...
Khách thật không thấy hàng thử; tài khoản thử không mua được hàng thật. remove() xóa sạch, kể cả thứ phát sinh lúc thử."""

import json
import random
import secrets
import time
from typing import Any, Dict, List

from app.core import config, security
from app.core import database as db
from app.services import content, supwallet
from app.services.catalog import guess_category
from app.services.wallet import bonus_pct

PASSWORD = "Test1234!"
WHO = "username LIKE 'thu\\_%' ESCAPE '\\' AND username NOT LIKE '%@%'"
H, D = 3600, 86400
# mã, tên, giá bán, bảo hành, bật bán, mô tả, [(nguồn, tình huống, giá nhập, tồn, cần email)]
GOODS = [
    ("01", "ChatGPT Plus 1 tháng", 110000, 30, 1, "Tài khoản giao ngay sau khi thanh toán.", [("A", "OK", 85000, 60, 0), ("B", "OK", 84000, 20, 0)]),
    ("02", "CapCut Pro 30 ngày", 10000, 15, 1, "Giao ngay, có kèm hướng dẫn sử dụng.", [("A", "OK", 6500, 140, 0)]),
    ("03", "Netflix Premium 1 tháng", 54000, 30, 1, "Giao đủ ngay.", [("A", "OK", 38000, 40, 0)]),
    ("04", "Spotify Premium 1 tháng", 33000, 30, 1, "Nghe nhạc không quảng cáo.", [("A", "FAIL", 22000, 50, 0)]),
    ("05", "YouTube Premium 1 tháng", 26000, 30, 1, "Kích hoạt trên email của bạn, thường xong trong vài phút.", [("A", "SLOW", 18000, 35, 1)]),
    ("06", "Canva Pro 1 năm", 99000, 30, 1, "Dùng đủ tính năng Pro trong 1 năm.", [("A", "NET", 60000, 30, 0)]),
    ("07", "Claude Pro 1 tháng", 110000, 30, 1, "Sắp hết hàng, chỉ còn 2.", [("A", "OK", 78000, 2, 0)]),
    ("08", "Gemini Advanced 1 tháng", 85000, 30, 1, "Đang hết hàng, khách bấm Báo khi có hàng.", [("A", "OK", 62000, 0, 0)]),
    ("09", "Microsoft 365 1 năm", 124000, 90, 1, "Dùng trên máy tính và điện thoại.", [("A", "OK", 119500, 25, 0)]),
    ("10", "Adobe CC All Apps 1 tháng", 52000, 14, 1, "Trọn bộ ứng dụng Adobe.", [("A", "OK", 55000, 18, 0)]),
    ("11", "Duolingo Super 1 năm", 140000, 30, 0, "Đang tắt bán.", [("A", "OK", 70000, 15, 0)]),
    ("12", "Grammarly Premium 1 tháng", 21000, 0, 1, "Dùng cho một thiết bị, kiểm tra chính tả và ngữ pháp tiếng Anh, gợi ý viết lại câu, kiểm tra trùng lặp.\n\nLưu ý trước khi mua:\n- Không đổi mật khẩu và email khôi phục\n- Không đăng nhập quá một thiết bị cùng lúc\n- Kiểm tra tài khoản ngay sau khi nhận", [("A", "OK", 14000, 44, 0)]),
    ("13", "Quizlet Plus 1 năm", 60000, 14, 1, "Học thẻ ghi nhớ không giới hạn.", [("C", "OK", 40000, 12, 0)]),
    ("14", "Perplexity Pro 1 tháng", 75000, 30, 1, "Còn hàng nhưng chưa bán được đơn nào.", [("A", "OK", 50000, 22, 0)]),
]
# tên, tên hiện, số ngày trước khi đăng ký, số đơn nền, mức nạp
PEOPLE = [
    ("tatca", "Nguyễn Minh Anh", 74, 0, 500000), ("khachlon", "Trần Quốc Bảo", 72, 46, 2000000), ("khachkha", "Lê Thu Hà", 65, 24, 1000000), ("khachnho", "Phạm Gia Huy", 40, 5, 100000),
    ("moi", "Đỗ Khánh Linh", 1, 0, 0), ("hetvi", "Vũ Hoàng Nam", 30, 4, 0), ("bikhoa", "Trịnh Quốc Khánh", 50, 3, 100000), ("lauroi", "Bùi Thanh Tâm", 74, 6, 200000),
    ("baohanh", "Hoàng Đức Phúc", 45, 14, 500000), ("daily", "Đại lý Kho Số Sài Gòn", 60, 40, 2000000), ("google", "Ngô Bảo Châu", 20, 3, 200000), ("ten_rat_dai_de_thu_giao_dien", "Công Tằng Tôn Nữ Hoàng Thị Phương Anh", 25, 5, 200000),
    ("tuan", "Tuấn Phạm", 55, 15, 300000), ("vy", "Vy Shop", 52, 20, 500000), ("lananh", "Lan Anh", 47, 10, 200000), ("nam", "Hoàng Nam", 38, 12, 300000), ("mai", "Quỳnh Mai", 28, 7, 100000), ("hang", "Thu Hằng", 18, 6, 200000), ("long", "Bảo Long", 10, 5, 200000), ("ngoc", "Ngọc Linh", 6, 3, 100000),
]


def exists() -> bool:
    return bool(db.one(f"SELECT 1 FROM users WHERE {WHO}"))


def summary() -> Dict[str, int]:
    n = lambda sql: db.one(sql)["n"]  # noqa: E731
    w = f"user_id IN (SELECT id FROM users WHERE {WHO})"
    return {
        "users": n(f"SELECT COUNT(*) n FROM users WHERE {WHO}"),
        "products": n("SELECT COUNT(*) n FROM products WHERE sku LIKE 'THU-%'"),
        "orders": n(f"SELECT COUNT(*) n FROM orders WHERE {w}"),
        "claims": n(f"SELECT COUNT(*) n FROM warranty_claims WHERE {w}"),
        "topups": n(f"SELECT COUNT(*) n FROM topups WHERE {w}"),
    }


class _Book:
    """Ghi một khách theo đúng thứ tự thời gian để số dư sau mỗi dòng luôn khớp."""

    def __init__(self, c, uid: int, start: int, step: int, w: Dict[str, Any], rnd: random.Random):
        self.c, self.uid, self.step, self.w, self.rnd, self.bal, self.last, self.ev = c, uid, step, w, rnd, 0, start, []

    def at(self, ts: int, fn) -> None:
        self.ev.append((ts, len(self.ev), fn))

    def run(self) -> None:
        while self.ev:
            self.ev.sort()
            ts, _, fn = self.ev.pop(0)
            self.last = max(self.last, ts)
            fn(ts)
        self.c.execute("UPDATE users SET balance=? WHERE id=?", (self.bal, self.uid))

    def tx(self, amount: int, kind: str, ref: str, note: str, ts: int, actor: str = "") -> None:
        self.bal += amount
        assert self.bal >= 0
        self.c.execute("INSERT INTO wallet_tx(user_id, amount, balance_after, kind, ref, note, actor, created_at) VALUES(?,?,?,?,?,?,?,?)", (self.uid, amount, self.bal, kind, ref, note, actor, ts))

    def topup(self, amount: int, ts: int, status: str = "paid", got: int = 0, bank: str = "matched") -> str:
        code = "".join(self.rnd.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(10))
        paid = status == "paid"
        real = got or amount
        b = int(real * bonus_pct(real, self.w) / 100)
        ref = f"THU{secrets.token_hex(6).upper()}" if paid else ""
        self.c.execute("INSERT INTO topups(code, user_id, amount, bonus, credited, status, tx_ref, created_at, paid_at) VALUES(?,?,?,?,?,?,?,?,?)", (code, self.uid, amount, b, real + b if paid else 0, status, ref, ts, ts + 45 if paid else 0))
        if paid:
            self.c.execute("INSERT INTO bank_tx(tx_id, gate, amount, content, status, ref, created_at) VALUES(?,?,?,?,?,?,?)", (ref, "VCB", real, f"{code} chuyen tien", bank, code, ts + 40))
            self.tx(real, "topup", code, "Nạp tiền", ts + 45, "bank")
            if b:
                self.tx(b, "bonus", code, f"Thưởng nạp {bonus_pct(real, self.w):g}%", ts + 45, "bank")
        return code


def _png() -> bytes:
    return (config.STATIC_DIR / "logo.png").read_bytes()


def _pdf(t: str) -> bytes:
    s = f"BT /F1 18 Tf 60 760 Td ({t}) Tj ET"
    return ("%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj\n"
            f"4 0 obj<</Length {len(s)}>>stream\n{s}\nendstream endobj\n5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF").encode()


def _goods(c, now: int, rnd: random.Random) -> Dict[str, Dict[str, Any]]:
    sup = {}
    top = c.execute("SELECT COALESCE(MAX(priority),0) m FROM suppliers").fetchone()["m"]
    for i, (k, name, bal, url, st, err) in enumerate((("A", "Kho Số Gia Bảo", 15630000, "", "ok", ""), ("B", "MMO Store 365", 240000, "", "ok", ""), ("C", "Tài Nguyên Số Hoàng Long", 900000, "down", "err", "Không kết nối được máy chủ nguồn"))):
        sup[k] = c.execute("INSERT INTO suppliers(name, kind, base_url, enabled, priority, poll_sec, warn_balance, balance, status, last_error, last_sync, latency_ms, created_at) VALUES(?,?,?,1,?,?,0,?,?,?,?,?,?)", (name, "trial", url, top + i + 1, 60, bal, st, err, now, 120 + i * 90, now - 80 * D)).lastrowid
    for k, ago, dur, kind, msg in (("A", 21, 1800, "down", "Không kết nối được máy chủ nguồn"), ("B", 9, 5400, "wallet", "Ví nguồn hết tiền"), ("B", 33, 14400, "auth", "Khóa API bị từ chối"), ("C", 0, 0, "down", "Không kết nối được máy chủ nguồn")):
        t = now - ago * D - 5 * H
        c.execute("INSERT INTO sup_incidents(supplier_id, started_at, ended_at, kind, message, fails) VALUES(?,?,?,?,?,?)", (sup[k], t, t + dur if dur else 0, kind, msg, 12))
    out = {}
    for sku, name, price, wd, on, desc, src in GOODS:
        pid = c.execute("INSERT INTO products(sku, name, category, description, status, enabled, retail_mode, retail_fixed, agent_mode, warranty_days, max_qty, created_at) VALUES(?,?,?,?,'active',?,'fixed',?,'rule',?,20,?)", ("THU-" + sku, name, guess_category(name), desc, on, price, wd, now - 76 * D)).lastrowid
        items = []
        for i, (k, case, cost, stock, need) in enumerate(src):
            iid = c.execute("INSERT INTO supplier_items(supplier_id, code, ext_id, title, cost, prev_cost, stock, present, first_seen, last_seen, need, use) VALUES(?,?,?,?,?,?,?,1,?,?,?,1)", (sup[k], f"{case}-{sku}", f"{case}-{sku}", name, cost, cost, stock, now - 76 * D, now, '["email"]' if need else "")).lastrowid
            c.execute("INSERT INTO product_sources(product_id, item_id, priority) VALUES(?,?,?)", (pid, iid, i + 1))
            cur, t = cost, now
            for _ in range(rnd.randint(1, 4)):
                t -= rnd.randint(2, 11) * D
                old = max(1000, round(cur / (1 + rnd.choice([-0.08, -0.05, 0.04, 0.07, 0.14])) / 500) * 500)
                if old != cur:
                    c.execute("INSERT INTO cost_log(item_id, supplier_id, old_cost, new_cost, at) VALUES(?,?,?,?,?)", (iid, sup[k], old, cur, t))
                    cur = old
            items.append((sup[k], iid, cost))
        out[sku] = {"id": pid, "name": name, "price": price, "wd": wd, "items": items, "need": src[0][4], "sku": sku}
    return out


def _guides(now: int, pid: int) -> None:
    rows = [("text", "Cách đăng nhập", "1. Mở CapCut, chọn Đăng nhập bằng email\n2. Dán tài khoản và mật khẩu trong đơn\n3. Không đổi mật khẩu\n\nNếu báo sai mật khẩu, gửi yêu cầu hỗ trợ kèm ảnh màn hình.", "", None, 0),
            ("video", "Video hướng dẫn", "", "https://www.youtube.com/watch?v=aqz-KE-bpKQ", None, 0), ("image", "Ảnh minh họa", "", "", ("minh-hoa.png", _png()), 0),
            ("file", "Tài liệu PDF", "", "", ("huong-dan.pdf", _pdf("Huong dan su dung CapCut Pro")), 0), ("link", "Trang trợ giúp CapCut", "", "https://www.capcut.com/help", None, 0),
            ("text", "Mẹo dùng cho người đã mua", "Phần này chỉ hiện sau khi khách mua hàng.", "", None, 1)]
    for i, (kind, title, body, url, f, lock) in enumerate(rows):
        name = path = mime = ""
        size = 0
        if f:
            name, raw = f
            ext = content.ext_of(name)
            p = content.new_path(ext)
            p.write_bytes(raw)
            path, mime, size = p.name, content.MIME[ext], len(raw)
        db.ex("INSERT INTO product_guides(product_id, kind, title, body, url, name, path, mime, size, buyers, sort, created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (pid, kind, title, body, url, name, path, mime, size, lock, (i + 1) * 10, now))


def create(seed: int = 26) -> Dict[str, Any]:
    if exists():
        return {"created": False, "reason": "Đã có dữ liệu thử", **summary()}
    rnd, now, w = random.Random(seed), db.now(), db.get_section("wallet")
    pw, seal = security.hash_password(PASSWORD), security.seal(PASSWORD)
    used: set = set()
    files: List[tuple] = []
    with db.tx() as c:
        P = _goods(c, now, rnd)

        def code_at(ts: int) -> str:
            while True:
                k = f"MN{time.strftime('%y%m%d', time.localtime(ts))}{rnd.randint(0, 9999):04d}"
                if k not in used and not c.execute("SELECT 1 FROM orders WHERE code=?", (k,)).fetchone():
                    used.add(k)
                    return k

        def ev(oid: int, ts: float, rows) -> None:
            for i, (lv, m) in enumerate(rows):
                c.execute("INSERT INTO order_events(order_id, at, level, msg) VALUES(?,?,?,?)", (oid, ts + i * 1.4, lv, m))

        def order(b: _Book, ts: int, sku: str, qty: int = 1, kind: str = "ok", ch: str = "web", src: int = 0) -> Dict[str, Any]:
            p = P[sku]
            sid, iid, cost = p["items"][min(src, len(p["items"]) - 1)]
            total = p["price"] * qty
            if b.bal < total:
                amt = max(b.step or 0, 10000)
                while amt < total - b.bal:
                    amt += 100000
                b.topup(amt, ts - 120)
            code = code_at(ts)
            got = qty if kind == "ok" else 0
            st = {"ok": "completed", "fail": "failed"}.get(kind, "processing")
            back = 0 if st == "processing" else (qty - got) * p["price"]
            mail = "khach.kichhoat@example.com" if p["need"] else ""
            acc = [f"Đã kích hoạt cho {mail}"] * got if mail else [f"thu{rnd.randint(10000, 99999)}@mail.example|{secrets.token_urlsafe(6)}" for _ in range(got)]
            vnd = lambda n: f"{n:,}".replace(",", ".") + "đ"  # noqa: E731
            err = f"Đơn không xử lý được, đã hoàn {vnd(back)} vào ví." if back else ""
            oid = c.execute(
                "INSERT INTO orders(code, user_id, product_id, product_name, qty, delivered, unit_price, total, cost_total, refund, status, channel, grp, client_ref, error, accounts, warranty_until, buyer, created_at, updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,'retail',?,?,?,?,?,?,?)",
                (code, b.uid, p["id"], p["name"], qty, got, p["price"], total, cost * got, back, st, ch, f"THU-{secrets.token_hex(4)}" if ch == "api" else None, err, json.dumps(acc, ensure_ascii=False), ts + p["wd"] * D if got and p["wd"] else 0, json.dumps({"email": mail}) if mail else "", ts, ts + 6),
            ).lastrowid
            b.tx(-total, "order", code, p["name"], ts)
            if back:
                b.tx(back, "refund", code, f"Hoàn {qty - got} sản phẩm còn thiếu", ts + 6)
            pst = {"ok": "ok", "fail": "failed"}.get(kind, "waiting")
            c.execute("INSERT INTO order_parts(order_id, supplier_id, item_id, ref, qty, unit_cost, ext_code, status, attempts, error, created_at) VALUES(?,?,?,?,?,?,?,?,1,?,?)", (oid, sid, iid, f"{code}-1", got if pst == "ok" else qty, cost, f"{'GIU' if pst == 'waiting' else 'THU'}-{ts}-{rnd.randint(1000, 9999)}", pst, "Nguồn từ chối đơn" if kind == "fail" else "", ts))
            ev(oid, ts, [("info", f"Tạo đơn {qty} × {vnd(p['price'])} qua {'API' if ch == 'api' else 'web'}, trừ ví {vnd(total)}")] + {"ok": [("ok", f"Nhận {got} tài khoản"), ("ok", "Hoàn tất")], "fail": [("error", "Nguồn từ chối đơn"), ("warn", f"Hoàn {vnd(back)} vào ví khách"), ("error", "Đơn thất bại")]}.get(kind, [("info", "Nguồn đã nhận đơn, đang xử lý")]))
            if got:
                c.execute("UPDATE products SET sold=sold+? WHERE id=?", (got, p["id"]))
            return {"id": oid, "code": code, "p": p, "qty": qty, "ts": ts, "cost": cost, "b": b}

        def claim(o, ts: int, want: str, reason: str, status: str, talk, res: str = "", amount: int = 0, note: str = "", closed: int = 0, seen=(0, 0), new: str = "") -> int:
            cid = c.execute("INSERT INTO warranty_claims(order_id, user_id, kind, qty, reason, status, resolution, amount, new_code, admin_note, actor, created_at, resolved_at, user_seen, admin_seen) VALUES(?,?,?,1,?,?,?,?,?,?,?,?,?,?,?)", (o["id"], o["b"].uid, want, reason, status, res, amount, new, note, "admin" if closed and status != "cancelled" else "", ts, closed, seen[0], seen[1])).lastrowid
            ids: List[int] = []
            for row in talk:
                who, text, t = row[:3]
                x = row[3] if len(row) > 3 else {}
                mid = c.execute("INSERT INTO claim_msgs(claim_id, sender, text, created_at, reply_to) VALUES(?,?,?,?,?)", (cid, who, text, t, ids[x["re"]] if "re" in x else 0)).lastrowid
                ids.append(mid)
                for f in x.get("f", ()):
                    files.append((cid, who, f, mid, t))
            return cid

        def refund(o, ts: int, amt: int, full: bool) -> None:
            c.execute("UPDATE orders SET refund=refund+?, status=CASE WHEN ? THEN 'refunded' ELSE status END, updated_at=? WHERE id=?", (amt, 1 if full else 0, ts, o["id"]))
            o["b"].tx(amt, "refund", o["code"], "Hoàn tiền theo yêu cầu hỗ trợ", ts, "admin")

        def swap(o, ts: int) -> str:
            p, code = o["p"], code_at(ts)
            oid = c.execute("INSERT INTO orders(code, user_id, product_id, product_name, qty, delivered, unit_price, total, cost_total, refund, status, channel, grp, accounts, warranty_until, created_at, updated_at) VALUES(?,?,?,?,1,1,0,0,?,0,'completed','warranty','retail',?,?,?,?)", (code, o["b"].uid, p["id"], p["name"], o["cost"], json.dumps([f"thumoi{rnd.randint(1000, 9999)}@mail.example|{secrets.token_urlsafe(6)}"]), o["ts"] + p["wd"] * D, ts, ts)).lastrowid
            sid, iid, cost = p["items"][0]
            c.execute("INSERT INTO order_parts(order_id, supplier_id, item_id, ref, qty, unit_cost, ext_code, status, attempts, created_at) VALUES(?,?,?,?,1,?,?,'ok',1,?)", (oid, sid, iid, f"{code}-1", cost, f"THU-{ts}-1", ts))
            ev(oid, ts, [("info", f"Đơn đổi mới từ {o['code']}"), ("ok", "Nhận 1 tài khoản"), ("ok", "Hoàn tất")])
            return code

        B: Dict[str, _Book] = {}
        pool, wt = ["01", "02", "03", "06", "07", "09", "12", "04"], [16, 34, 12, 10, 8, 6, 14, 2]
        for i, (k, full, ago, n, step) in enumerate(PEOPLE):
            t0 = now - ago * D
            last = now - rnd.randint(1, 60) * H if k != "lauroi" else now - 41 * D
            uid = c.execute("INSERT INTO users(username, pass_hash, pass_plain, phone, role, balance, blocked, note, created_at, last_seen, last_login, login_count, last_ip, email, email_verified, mail_off, full_name) VALUES(?,?,?,?,'user',0,?,?,?,?,?,?,?,?,1,1,?)", ("thu_" + k, pw, seal, f"09{rnd.randint(10**7, 10**8 - 1)}", 1 if k == "bikhoa" else 0, "google:thu" if k == "google" else "Dữ liệu thử", t0, last, last, rnd.randint(2, 60), "113.161.1.1", f"thu.{k}@example.com", full)).lastrowid
            for dev, os_, br in rnd.sample([("Điện thoại", "iOS", "Safari"), ("Điện thoại", "Android", "Chrome"), ("Máy tính", "Windows", "Chrome"), ("Máy tính", "Windows", "Edge"), ("Máy tính", "macOS", "Safari")], 2):
                c.execute("INSERT INTO login_log(user_id, at, ip, ua, device, os, browser, country, region) VALUES(?,?,?,?,?,?,?,?,?)", (uid, last - rnd.randint(0, 40) * H, f"113.{rnd.randint(160, 190)}.{rnd.randint(1, 250)}.{rnd.randint(1, 250)}", f"{br} {os_}", dev, os_, br, "Vietnam", rnd.choice(["TP. Hồ Chí Minh", "Hà Nội", "Đà Nẵng", "Cần Thơ"])))
            b = B[k] = _Book(c, uid, t0, step, w, rnd)
            end = 41 if k == "lauroi" else 0
            for _ in range(n):
                sku = rnd.choices(pool, wt)[0]
                q = rnd.choice([1, 1, 1, 2, 3]) if k not in ("daily", "khachlon") else rnd.choice([1, 2, 3, 5])
                kd = "fail" if sku == "04" or rnd.random() < 0.03 else "ok"
                ch = "api" if k == "daily" else "web"
                t = now - rnd.randint(end * D + 2 * H, max(end * D + 3 * H, ago * D - 5 * H))
                b.at(t, lambda ts, b=b, sku=sku, q=q, kd=kd, ch=ch, s=rnd.choice([0, 0, 1]): order(b, ts, sku, q, kd, ch, s))

        # Khách có đủ mọi loại đơn và yêu cầu hỗ trợ
        a = B["tatca"]
        a.at(now - 73 * D, lambda ts: a.topup(1000000, ts))
        a.at(now - 70 * D, lambda ts: order(a, ts, "01"))  # hết hạn bảo hành
        a.at(now - 60 * D, lambda ts: order(a, ts, "02", 20))  # đơn nhiều tài khoản
        a.at(now - 12 * D, lambda ts: order(a, ts, "12"))  # không bảo hành
        a.at(now - 6 * D, lambda ts: order(a, ts, "03", 4))
        a.at(now - 5 * D, lambda ts: order(a, ts, "04", 1, "fail"))
        a.at(now - 4 * D, lambda ts: order(a, ts, "05"))  # kích hoạt email
        a.at(now - 3 * H, lambda ts: order(a, ts, "02"))  # vừa mua, chưa có yêu cầu
        a.at(now - 25 * 60, lambda ts: order(a, ts, "05", 1, "wait"))  # đang xử lý
        a.at(now - 8 * D, lambda ts: a.tx(30000, "adjust", "", "Bù đơn giao chậm", ts, "admin"))
        a.at(now - 7 * D, lambda ts: a.tx(-10000, "adjust", "", "Trừ lại khoản cộng nhầm", ts, "admin"))
        a.at(now - 2 * D, lambda ts: a.topup(200000, ts, got=150000))  # chuyển thiếu so với mã nạp
        a.at(now - 30 * H, lambda ts: a.topup(500000, ts, "expired"))
        a.at(now - 60, lambda ts: a.topup(100000, ts, "pending"))

        def case(b, days, sku, fn, q=1):
            b.at(now - int(days * D), lambda ts: fn(order(b, ts, sku, q), ts))

        case(a, 1.2, "01", lambda o, t: claim(o, now - 40 * 60, "replace", "Không đăng nhập được", "pending", [("user", "Tài khoản báo sai mật khẩu, tôi đã thử trên hai thiết bị.", now - 40 * 60, {"f": ["anh"]})]))
        case(a, 2.2, "02", lambda o, t: claim(o, now - 20 * H, "replace", "Bị đăng xuất liên tục", "pending", [("user", "Tài khoản bị đăng xuất liên tục sau vài phút.", now - 20 * H), ("admin", "Bạn thử đăng nhập lại trên một thiết bị duy nhất rồi báo kết quả giúp chúng tôi.", now - 19 * H, {"re": 0}), ("user", "Tôi làm rồi vẫn bị đăng xuất.", now - 5 * H), ("admin", "Cảm ơn bạn, chúng tôi đang kiểm tra lại, sẽ phản hồi trong hôm nay.", now - 2 * H)], seen=(now - 5 * H, now - 2 * H)))

        def done_swap(o, t):
            code = swap(o, t + 26 * H)
            claim(o, t + 20 * H, "replace", "Tài khoản hết hạn sớm", "done", [("user", "Gói hết hạn sau một ngày.", t + 20 * H), ("admin", "Đã đổi tài khoản mới, bạn xem trong Lịch sử.", t + 26 * H), ("sys", "Yêu cầu đã đóng.", t + 26 * H)], "replace", note="Đã đổi tài khoản mới, bạn xem trong Lịch sử.", closed=t + 26 * H, seen=(now, now), new=code)

        def done_refund(o, t):
            def pay(ts, o=o, t=t):
                refund(o, ts, o["p"]["price"], True)
                claim(o, t + 10 * H, "refund", "Không dùng được tính năng Pro", "done", [("user", "Đăng nhập được nhưng không có tính năng Pro, tôi muốn hoàn tiền.", t + 10 * H, {"f": ["anh", "pdf"]}), ("admin", "Đã hoàn tiền vào ví, mong bạn thông cảm.", ts)], "refund", o["p"]["price"], "Đã hoàn tiền vào ví, mong bạn thông cảm.", ts, (now, now))
            o["b"].at(t + 14 * H, pay)

        def done_part(o, t):
            def pay(ts, o=o, t=t):
                refund(o, ts, 5000, False)
                claim(o, t + 5 * H, "refund", "Dùng được nhưng thiếu ngày", "done", [("user", "Gói thiếu 5 ngày so với mô tả.", t + 5 * H), ("admin", "Chúng tôi hoàn lại phần ngày còn thiếu.", ts)], "partial", 5000, "Hoàn phần ngày còn thiếu.", ts, (now, now))
            o["b"].at(t + 8 * H, pay)

        case(a, 10, "07", done_swap)
        case(a, 13, "06", done_refund)
        case(a, 9, "02", done_part)
        case(a, 14, "01", lambda o, t: claim(o, t + 3 * H, "replace", "Không biết cách đăng nhập", "done", [("user", "Tôi không biết đăng nhập ở đâu.", t + 3 * H), ("admin", "Bạn mở phần Hướng dẫn trong đơn, làm theo ba bước là được.", t + 4 * H), ("user", "Tôi vào được rồi, cảm ơn.", t + 5 * H)], "solved", note="Đã hướng dẫn đăng nhập.", closed=t + 5 * H, seen=(now, now)))
        case(a, 11, "09", lambda o, t: claim(o, t + 9 * H, "replace", "Đổi mật khẩu rồi báo lỗi", "rejected", [("user", "Tôi đổi mật khẩu xong thì không vào được nữa.", t + 9 * H), ("admin", "Tài khoản đã bị đổi mật khẩu nên không thuộc phạm vi bảo hành.", t + 12 * H)], note="Tài khoản đã bị đổi mật khẩu nên không thuộc phạm vi bảo hành.", closed=t + 12 * H, seen=(now, now)))
        case(a, 3.4, "02", lambda o, t: claim(o, t + 2 * H, "replace", "Gửi nhầm", "cancelled", [("user", "Tài khoản lỗi.", t + 2 * H), ("sys", "Yêu cầu đã được hủy.", t + 3 * H)], closed=t + 3 * H, seen=(now, now)))

        g = B["baohanh"]
        long = [("user" if i % 2 == 0 else "admin", ["Tài khoản vẫn báo lỗi.", "Bạn gửi giúp ảnh màn hình lỗi.", "Tôi gửi ảnh ở đây.", "Chúng tôi đã nhận, đang kiểm tra.", "Đã có kết quả chưa?", "Tài khoản đang được khôi phục, bạn chờ thêm ít phút.", "Vẫn chưa vào được, máy hiện thông báo dài: phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại bằng mật khẩu mới nhất rồi thử lại sau 24 giờ.", "Chúng tôi sẽ đổi tài khoản mới nếu hôm nay chưa xong."][i % 8], now - (26 - i) * H, {"f": ["anh"]} if i % 8 == 2 else {}) for i in range(24)]
        case(g, 3, "01", lambda o, t: claim(o, long[0][2], "replace", "Lỗi kéo dài nhiều ngày", "pending", long, seen=(now - 3 * H, now - 4 * H)))
        case(g, 2, "03", lambda o, t: claim(o, now - 90 * 60, "refund", "Không xem được phim 4K", "pending", [("user", "Gói không xem được 4K như mô tả, tôi muốn hoàn tiền.", now - 90 * 60)]))
        case(g, 4, "02", done_refund)
        case(g, 5, "02", done_refund)
        case(g, 6, "07", done_swap)
        case(B["vy"], 1.5, "06", lambda o, t: claim(o, now - 26 * H, "replace", "Chờ quá một ngày", "pending", [("user", "Canva báo hết lượt dùng, nhờ kiểm tra giúp.", now - 26 * H)]))
        case(B["khachlon"], 2.5, "01", lambda o, t: claim(o, now - 6 * H, "refund", "Một trong ba tài khoản bị lỗi", "pending", [("user", "Tôi mua 3 tài khoản, 1 tài khoản không vào được.", now - 6 * H), ("admin", "Bạn cho biết tài khoản nào bị lỗi.", now - 5 * H), ("user", "Tài khoản thứ hai.", now - 30 * 60)], seen=(now - 30 * 60, now - 5 * H)), 3)
        B["daily"].at(now - 50 * 60, lambda ts: order(B["daily"], ts, "05", 1, "wait", "api"))
        for b in B.values():
            b.run()
        # Khách dùng hết ví: tiêu đúng bằng số dư còn lại
        z = B["hetvi"]
        if z.bal:
            z.tx(-z.bal, "adjust", "", "Rút số dư theo yêu cầu", now - 2 * H, "admin")
            c.execute("UPDATE users SET balance=0 WHERE id=?", (z.uid,))
        for i, (amt, txt, st, ago) in enumerate(((150000, "CHUYEN TIEN", "unmatched", 2), (50000, "NGUYEN VAN B CK", "unmatched", 7), (200000, "NAP TIEN MA SAI K7M2QX9P4", "unmatched", 20), (35000, "tra tien ca phe", "ignored", 45))):
            c.execute("INSERT INTO bank_tx(tx_id, gate, amount, content, status, created_at) VALUES(?,?,?,?,?,?)", (f"THU{secrets.token_hex(6).upper()}", "VCB", amt, txt, st, now - ago * H))
        for k in ("moi", "khachkha", "lananh"):
            c.execute("INSERT INTO restock_waits(user_id, product_id, qty, created_at) VALUES(?,?,?,?)", (B[k].uid, P["08"]["id"], 1, now - 5 * H))
        for i in range(3):
            raw = "mn_" + secrets.token_urlsafe(30)
            c.execute("INSERT INTO api_keys(user_id, name, prefix, key_hash, can_buy, ips, created_at, last_used, last_ip, revoked) VALUES(?,?,?,?,?,?,?,?,?,?)", (B["daily"].uid, ["Web bán hàng", "Bot Telegram", "Khóa cũ đã xóa"][i], raw[:7] + "..." + raw[-4:], security.hash_key(raw), [1, 0, 1][i], ["113.161.1.0/24", "", ""][i], now - 50 * D, now - 50 * 60 if i == 0 else 0, "113.161.1.1" if i == 0 else "", 1 if i == 2 else 0))
        for grp, title, body, link, ago, read in (("support", "Chúng tôi đã phản hồi yêu cầu hỗ trợ", "Đang kiểm tra lại, sẽ phản hồi trong hôm nay.", "support", 2, 0), ("support", "Yêu cầu đã xử lý", "Đã đổi tài khoản mới, bạn xem trong Lịch sử.", "support", 220, 1)):
            c.execute("INSERT INTO notifs(user_id, grp, title, body, link, ref, created_at, read_at) VALUES(?,?,?,?,?,?,?,?)", (a.uid, grp, title, body, link, "warranty", now - ago * H, now if read else 0))
    d = config.DATA_DIR / "support"
    d.mkdir(parents=True, exist_ok=True)
    for cid, who, f, mid, t in files:
        name, mime, raw = ("anh-man-hinh.png", "image/png", _png()) if f == "anh" else ("chi-tiet.pdf", "application/pdf", _pdf("Chi tiet loi"))
        st = secrets.token_hex(16) + ".bin"
        (d / st).write_bytes(raw)
        db.ex("INSERT INTO claim_files(claim_id, who, name, mime, size, stored, msg_id, created_at) VALUES(?,?,?,?,?,?,?,?)", (cid, who, name, mime, len(raw), st, mid, t))
    _guides(now, P["02"]["id"])
    wallets()
    db.audit("system", "trial.create", "", f"{len(PEOPLE)} khách")
    return {"created": True, **summary()}


def remove() -> Dict[str, Any]:
    """Xóa mọi thứ của bộ thử, kể cả đơn quản trị tự mua hàng thử (hoàn lại số dư đã trừ)."""
    info = summary()
    ids = [r["id"] for r in db.q(f"SELECT id FROM users WHERE {WHO}")]
    pids = [r["id"] for r in db.q("SELECT id FROM products WHERE sku LIKE 'THU-%'")]
    sids = [r["id"] for r in db.q("SELECT id FROM suppliers WHERE kind='trial'")]
    if not (ids or pids or sids):
        return {"removed": 0}
    s = lambda l: ",".join(str(int(x)) for x in l) or "0"  # noqa: E731
    gone = [config.DATA_DIR / "support" / r["stored"] for r in db.q(f"SELECT f.stored FROM claim_files f JOIN warranty_claims w ON w.id=f.claim_id JOIN orders o ON o.id=w.order_id WHERE o.user_id IN ({s(ids)}) OR o.product_id IN ({s(pids)})")]
    gone += [content.GUIDE_DIR / r["path"] for r in db.q(f"SELECT path FROM product_guides WHERE path<>'' AND product_id IN ({s(pids)})")]
    with db.tx() as c:
        os_ = [dict(r) for r in c.execute(f"SELECT id, code, user_id FROM orders WHERE user_id IN ({s(ids)}) OR product_id IN ({s(pids)})").fetchall()]
        for o in os_:
            if o["user_id"] not in ids:
                m = c.execute("SELECT COALESCE(SUM(amount),0) n FROM wallet_tx WHERE user_id=? AND ref=?", (o["user_id"], o["code"])).fetchone()["n"]
                c.execute("DELETE FROM wallet_tx WHERE user_id=? AND ref=?", (o["user_id"], o["code"]))
                c.execute("UPDATE users SET balance=balance-? WHERE id=?", (m, o["user_id"]))
        for i in range(0, len(os_), 400):
            op = s([o["id"] for o in os_[i : i + 400]])
            for t in ("claim_msgs", "claim_files"):
                c.execute(f"DELETE FROM {t} WHERE claim_id IN (SELECT id FROM warranty_claims WHERE order_id IN ({op}))")
            for t in ("order_parts", "order_events", "warranty_claims"):
                c.execute(f"DELETE FROM {t} WHERE order_id IN ({op})")
            c.execute(f"DELETE FROM orders WHERE id IN ({op})")
        c.execute(f"DELETE FROM bank_tx WHERE tx_id LIKE 'THU%' OR ref IN (SELECT code FROM topups WHERE user_id IN ({s(ids)}))")
        for t in ("wallet_tx", "topups", "sessions", "api_keys", "login_log", "restock_waits", "notifs"):
            c.execute(f"DELETE FROM {t} WHERE user_id IN ({s(ids)})")
        c.execute(f"DELETE FROM users WHERE id IN ({s(ids)})")
        for t in ("product_guides", "product_sources", "restock_waits"):
            c.execute(f"DELETE FROM {t} WHERE product_id IN ({s(pids)})")
        c.execute(f"DELETE FROM products WHERE id IN ({s(pids)})")
        for t in ("cost_log", "sup_incidents", "sup_ledger", "supplier_items"):
            c.execute(f"DELETE FROM {t} WHERE supplier_id IN ({s(sids)})")
        c.execute(f"DELETE FROM suppliers WHERE id IN ({s(sids)})")
    for f in gone:
        f.unlink(missing_ok=True)
    from app.jobs import trial_team

    trial_team.remove()
    db.audit("system", "trial.remove", "", f"{len(ids)} khách")
    return {"removed": len(ids), "info": info}


WAIT_SKU = "THU-CHOVI"


def wait_demo() -> None:
    """Hàng thử cho đơn chờ nạp ví (D-191): nguồn D còn tiền mua đúng một cái, khách mua từ hai cái thì chờ nạp ví."""
    if not exists() or db.one("SELECT 1 FROM products WHERE sku=?", (WAIT_SKU,)):
        return
    now = db.now()
    with db.tx() as c:
        top = c.execute("SELECT COALESCE(MAX(priority),0) m FROM suppliers").fetchone()["m"]
        sid = c.execute("INSERT INTO suppliers(name, kind, base_url, enabled, priority, poll_sec, warn_balance, balance, status, last_sync, latency_ms, created_at) VALUES('AI Key Việt','trial','',1,?,60,0,120000,'ok',?,140,?)", (top + 1, now, now - 20 * D)).lastrowid
        name = "Midjourney 1 tháng"
        pid = c.execute("INSERT INTO products(sku, name, category, description, status, enabled, retail_mode, retail_fixed, agent_mode, warranty_days, max_qty, created_at) VALUES(?,?,?,?,'active',1,'fixed',130000,'rule',30,20,?)", (WAIT_SKU, name, guess_category(name), "Tạo ảnh bằng AI, giao sau khi thanh toán.", now - 20 * D)).lastrowid
        iid = c.execute("INSERT INTO supplier_items(supplier_id, code, ext_id, title, cost, prev_cost, stock, present, first_seen, last_seen, need, use) VALUES(?,'OK-CHOVI','OK-CHOVI',?,95000,95000,40,1,?,?,'',1)", (sid, name, now, now)).lastrowid
        c.execute("INSERT INTO product_sources(product_id, item_id, priority) VALUES(?,?,1)", (pid, iid))


def wait_topup() -> int:
    """Nạp thử ví nguồn D để xem hệ thống tự giao nốt đơn đang chờ."""
    r = db.one("SELECT s.id FROM suppliers s JOIN supplier_items i ON i.supplier_id=s.id WHERE i.code='OK-CHOVI' AND s.kind='trial'")
    if not r:
        return 0
    db.ex("UPDATE suppliers SET balance=balance+1000000 WHERE id=?", (r["id"],))
    supwallet.seen(r["id"], int(db.one("SELECT balance FROM suppliers WHERE id=?", (r["id"],))["balance"]), int(db.one("SELECT balance FROM suppliers WHERE id=?", (r["id"],))["balance"]) - 1000000, db.now())
    return 1000000


def wallets() -> None:
    """Sổ ví nguồn của bộ thử: chia khoản nạp ban đầu thành nhiều lần nạp như thật, để xem đủ màn Nguồn hàng (D-174)."""
    for s in db.q("SELECT id FROM suppliers WHERE kind='trial'"):
        supwallet.ensure(s["id"])
        led = db.q("SELECT * FROM sup_ledger WHERE supplier_id=? ORDER BY at, id", (s["id"],))
        if not led or led[0]["kind"] != "open" or any(x["kind"] == "topup" for x in led):
            continue
        total = led[0]["amount"]
        step = max(200000, round(total / max(7, min(45, len(led) // 9)) / 100000) * 100000)
        left, run, tops = total, 0, []
        for x in led[1:]:
            while left > 0 and run + x["amount"] < step * 0.12:
                add = min(step, left)
                tops.append((x["at"] - 5 * H if tops else led[0]["at"], add))
                run, left = run + add, left - add
            run += x["amount"]
        if left > 0:
            tops.append((max([x["at"] for x in led[1:]] or [led[0]["at"]]) - 2 * D, left) if tops else (led[0]["at"], left))
        with db.tx() as c:
            c.execute("DELETE FROM sup_ledger WHERE id=?", (led[0]["id"],))
            for at, amt in tops:
                c.execute("INSERT INTO sup_ledger(supplier_id, kind, amount, at) VALUES(?,'topup',?,?)", (s["id"], amt, at))
            supwallet._rerun(c, s["id"])


OLD_TEXT = [('Mua từ 2 để thử: ví nguồn chỉ đủ một, phần còn lại chờ nạp ví.', 'Tạo ảnh bằng AI, giao sau khi thanh toán.'), ('Giao đủ ngay. Hai nguồn, nguồn A hết thì tự lấy nguồn B.', 'Tài khoản giao ngay sau khi thanh toán.'), ('Giao đủ ngay, có đủ năm loại hướng dẫn: bài viết, ảnh, video, tệp và liên kết.', 'Giao ngay, có kèm hướng dẫn sử dụng.'), ('Nguồn từ chối đơn, tiền tự hoàn về ví ngay.', 'Nghe nhạc không quảng cáo.'), ('Kích hoạt trên email của khách. Đơn ở trạng thái đang xử lý khoảng 2 phút rồi hoàn tất.', 'Kích hoạt trên email của bạn, thường xong trong vài phút.'), ('Nguồn không phản hồi lần đầu, hệ thống tự thử lại và giao sau khoảng 30 giây.', 'Dùng đủ tính năng Pro trong 1 năm.'), ('Lãi mỏng, màn Kinh doanh sẽ nhắc nâng giá.', 'Dùng trên máy tính và điện thoại.'), ('Giá nhập cao hơn giá bán nên hệ thống tự ẩn với khách.', 'Trọn bộ ứng dụng Adobe.'), ('Nguồn đang mất kết nối.', 'Học thẻ ghi nhớ không giới hạn.'), ('Mua từ 2 để thử đơn chờ nạp ví nguồn.', 'Tạo ảnh bằng AI, giao sau khi thanh toán.')]


RENAME = {"Nguồn thử A": "Kho Số Gia Bảo", "Nguồn thử B ví sắp hết": "MMO Store 365", "Nguồn thử C mất kết nối": "Tài Nguyên Số Hoàng Long", "Nguồn thử D ví còn ít": "AI Key Việt"}


def tidy() -> int:
    """Sửa bộ thử đã tạo trước đây: nguồn thật chỉ giao đủ hoặc thất bại, nên đơn thử kiểu "giao một phần" thành thất bại và hoàn đủ tiền."""
    wait_demo()
    wallets()
    for a, b in RENAME.items():
        db.ex("UPDATE suppliers SET name=? WHERE name=? AND kind='trial'", (b, a))
    for a, b in (("Tài khoản bị khóa", "Trịnh Quốc Khánh"), ("Khách Nhiều Đơn", "Võ Thành Đạt")):
        db.ex(f"UPDATE users SET full_name=? WHERE full_name=? AND {WHO}", (b, a))
    n = 0
    for a, b in OLD_TEXT:  # mô tả hàng thử hiện với khách nên không nói chuyện nguồn hàng
        db.ex("UPDATE products SET description=REPLACE(description, ?, ?) WHERE sku LIKE 'THU-%'", (a, b))
    with db.tx() as c:
        c.execute("UPDATE supplier_items SET code=REPLACE(code,'HALF','OK') WHERE code LIKE '%HALF%' AND supplier_id IN (SELECT id FROM suppliers WHERE kind='trial') AND NOT EXISTS (SELECT 1 FROM supplier_items x WHERE x.supplier_id=supplier_items.supplier_id AND x.code=REPLACE(supplier_items.code,'HALF','OK'))")
        c.execute("UPDATE products SET description='Giao đủ ngay.' WHERE sku='THU-03' AND description LIKE '%giao một nửa%'")
        c.execute("UPDATE products SET description=REPLACE(description,'Không kèm bảo hành.'||char(10)||char(10),'') WHERE sku='THU-12'")
        rows = c.execute(f"SELECT o.* FROM orders o JOIN users u ON u.id=o.user_id WHERE o.status='partial' AND u.{WHO.replace('AND username', 'AND u.username')} AND o.product_id IN (SELECT id FROM products WHERE sku LIKE 'THU-%') AND NOT EXISTS (SELECT 1 FROM warranty_claims w WHERE w.order_id=o.id)").fetchall()
        for o in rows:
            more = o["total"] - o["refund"]
            w = c.execute("SELECT id FROM wallet_tx WHERE user_id=? AND ref=? AND kind='refund' ORDER BY id LIMIT 1", (o["user_id"], o["code"])).fetchone()
            if not w:
                continue
            money = f"{o['total']:,}".replace(",", ".") + "đ"
            c.execute("UPDATE wallet_tx SET amount=amount+?, note='Đơn không xử lý được' WHERE id=?", (more, w["id"]))
            c.execute("UPDATE wallet_tx SET balance_after=balance_after+? WHERE user_id=? AND id>=?", (more, o["user_id"], w["id"]))
            c.execute("UPDATE users SET balance=balance+? WHERE id=?", (more, o["user_id"]))
            c.execute("UPDATE products SET sold=MAX(0,sold-?) WHERE id=?", (o["delivered"], o["product_id"]))
            c.execute("UPDATE orders SET status='failed', delivered=0, cost_total=0, refund=total, accounts='[]', warranty_until=0, error=? WHERE id=?", (f"Đơn không xử lý được, đã hoàn {money} vào ví.", o["id"]))
            c.execute("UPDATE order_parts SET status='failed', qty=?, error='Nguồn từ chối đơn' WHERE order_id=?", (o["qty"], o["id"]))
            last = c.execute("SELECT id FROM order_events WHERE order_id=? ORDER BY id", (o["id"],)).fetchall()
            for e, (lv, m) in zip(last[1:4], (("error", "Nguồn từ chối đơn"), ("warn", f"Hoàn {money} vào ví khách"), ("error", "Đơn thất bại"))):
                c.execute("UPDATE order_events SET level=?, msg=? WHERE id=?", (lv, m, e["id"]))
            n += 1
        sel = f"SELECT o.id FROM orders o JOIN users u ON u.id=o.user_id WHERE u.{WHO.replace('AND username', 'AND u.username')}"
        c.execute(f"UPDATE order_events SET msg=REPLACE(REPLACE(msg,'. trừ ví',', trừ ví'),' x ',' × ') WHERE msg LIKE '%. trừ ví%' AND order_id IN ({sel})")
        c.execute(f"UPDATE orders SET error='Đơn không xử lý được, đã hoàn '||REPLACE(SUBSTR(error, INSTR(error,'hoàn ')+5),' vào ví.','')||' vào ví.' WHERE status='failed' AND error LIKE '%nhận được 0/%' AND id IN ({sel})")
    return n


def once() -> None:
    """Chủ shop yêu cầu có sẵn dữ liệu thử: lần khởi động đầu sau khi cập nhật thì sao lưu rồi tạo, đúng một lần duy nhất."""
    if db.one("SELECT 1 FROM settings WHERE k='trial_once'"):
        return
    db.ex("INSERT OR IGNORE INTO settings(k, v) VALUES('trial_once', '1')")
    db.backup_now()
    create()
