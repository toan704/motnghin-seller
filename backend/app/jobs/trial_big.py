"""Bộ dữ liệu thử số lượng lớn (D-177): nhiều nguồn, sản phẩm, khách, đơn, nạp tiền, yêu cầu hỗ trợ để xem bảng dài có lệch, có cuộn đúng chỗ.
Dùng chung dấu hiệu với bộ thử nhỏ (khách thu_..., hàng THU-..., nguồn loại trial) nên trial_data.remove() xóa sạch cả hai."""

import json
import random
import secrets
import time
from typing import Any, Dict, List

from app.core import database as db
from app.core import security
from app.core.text import strip_accents
from app.jobs import trial_data as td
from app.services import supwallet
from app.services.catalog import guess_category

H, D = 3600, 86400
MANY = "thu_nhieudon"
# tên nguồn, số dư (nguồn đang dùng được tính lại theo sức mua), tình trạng, tỷ lệ lỗi giao, tỷ lệ bảo hành, lượng mua (0 là chưa dùng)
_T = lambda p, r="", n="": {"p": p, "r": r, "note": n}
SPECS = {
    "Kho Sao Mai": [_T("capcut", "good", "Gói 30 ngày, giao trong 5 giây, đổi mới nhanh"), _T("canva", "good", "Pro 1 tháng, dùng chung 5 người")],
    "Tổng Kho Hà Thành": [_T("canva", "good", "Pro 3 tháng ổn, gói 7 ngày hay hết"), _T("netflix")],
    "An Phát Digital": [_T("capcut", "wait", "Đang dùng thử gói 7 ngày"), _T("chatgpt", "good", "Plus 1 tháng, chính chủ")],
    "Key Nhanh 247": [_T("youtube", "good", "Gia đình 1 năm"), _T("spotify", "good")],
    "Fast Sub": [_T("canva", "weak", "Rớt gói sau 9 ngày, đổi chậm")],
    "Đại Lý Số Miền Nam": [_T("chatgpt"), _T("claude")],
}
SUPS = [
    ("Kho Sao Mai", 48250000, "ok", 0.01, 0.01, 10), ("Tổng Kho Hà Thành", 12700000, "ok", 0.03, 0.03, 9), ("An Phát Digital", 6340000, "ok", 0.02, 0.02, 8), ("Key Nhanh 247", 940000, "ok", 0.05, 0.04, 8),
    ("Bình Minh Account", 21500000, "ok", 0.02, 0.05, 7), ("Đại Lý Số Miền Nam", 3180000, "ok", 0.22, 0.06, 6), ("Premium House", 8800000, "ok", 0.04, 0.16, 6), ("Mây Xanh Store", 150000, "ok", 0.03, 0.02, 5),
    ("Thành Công Media", 5250000, "err", 0.08, 0.05, 4), ("Shop Tài Khoản Giá Gốc Uy Tín Toàn Quốc", 17400000, "ok", 0.01, 0.03, 4), ("VN Key Center", 2600000, "ok", 0.06, 0.02, 4), ("Hoàng Gia Software", 9950000, "ok", 0.02, 0.01, 3),
    ("Lotus Digital", 4410000, "ok", 0.03, 0.04, 3), ("Phố Phần Mềm", 730000, "ok", 0.09, 0.08, 3), ("Sen Vàng", 1890000, "ok", 0.0, 0.0, 2), ("Trạm Bản Quyền", 6020000, "ok", 0.05, 0.03, 2),
    ("Fast Sub", 260000, "err", 0.15, 0.1, 1), ("Nguồn Mới Kết Nối", 0, "ok", 0, 0, 0), ("Kho Dự Phòng", 2000000, "ok", 0, 0, 0),
]
APPS = ["ChatGPT Plus", "Claude Pro", "Gemini Advanced", "Canva Pro", "CapCut Pro", "Netflix Premium", "Spotify Premium", "YouTube Premium", "Microsoft 365", "Adobe CC", "Duolingo Super", "Grammarly Premium", "Quizlet Plus", "Perplexity Pro", "Notion Plus", "Figma Pro"]
TERMS = [("7 ngày", 0.35, 5), ("3 tháng", 2.7, 60), ("6 tháng", 5.0, 120)]
HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Vũ", "Đặng", "Bùi", "Đỗ", "Ngô", "Dương", "Lý"]
DEM = ["Văn", "Thị", "Minh", "Thu", "Quốc", "Ngọc", "Gia", "Thanh", "Đức", "Hải"]
HOT = [16, 9, 6, 10, 15, 12, 5, 9, 7, 3, 3, 2, 2, 2, 2, 2]  # sức mua theo thứ tự APPS
HOUR = [2, 1, 1, 1, 1, 1, 2, 4, 6, 8, 8, 8, 7, 6, 6, 7, 7, 7, 8, 11, 14, 15, 11, 6]  # khách mua đông buổi tối
NOTES = ["", "", "", "", "Khách quen, hay mua buổi tối", "Khách giới thiệu từ nhóm Zalo", "Thích gói năm, nhớ báo trước khi hết hạn", "Mua cho công ty, cần giao nhanh", "Từng xin hoàn tiền hai lần, kiểm tra kỹ"]
TALK = [
    ("replace", "Tài khoản báo sai mật khẩu.", ["Shop ơi mình nhập đúng rồi mà vẫn báo sai mật khẩu ạ.", "Bạn thử chép lại từ mục Lịch sử, tránh dính dấu cách ở cuối giúp chúng tôi nhé.", "Mình chép lại vẫn không được.", "Chúng tôi đã kiểm tra và đổi tài khoản mới, bạn vào Lịch sử để lấy."]),
    ("replace", "Bị đăng xuất sau vài phút.", ["Mình đang xem thì bị văng ra, vào lại được 5 phút lại văng.", "Bạn đang dùng trên mấy thiết bị?", "Mình dùng 1 cái laptop thôi.", "Tài khoản đã được làm mới, bạn đăng nhập lại giúp."]),
    ("refund", "Đăng nhập được nhưng không có gói Pro.", ["Vào được nhưng vẫn là bản miễn phí, mình cần gấp nên xin hoàn tiền.", "Chúng tôi xin lỗi vì bất tiện, đang kiểm tra với bộ phận kho.", "Dạ nhanh giúp mình với."]),
    ("replace", "Gói hết hạn sớm hơn mô tả.", ["Mình mua gói 3 tháng mà mới 5 tuần đã báo hết hạn.", "Bạn gửi giúp ảnh màn hình phần gói đăng ký nhé.", "Mình gửi rồi đó ạ."]),
    ("replace", "Máy báo vượt quá số thiết bị.", ["Netflix báo quá số thiết bị, mình chưa xem được.", "Bạn chọn đúng hồ sơ có tên trong đơn, mỗi khách một hồ sơ riêng.", "À được rồi, cảm ơn shop."]),
    ("replace", "Tôi không thấy mã kích hoạt.", ["Mã kích hoạt nằm ở đâu vậy ạ?", "Bạn mở đơn, bấm Hướng dẫn, mã nằm ở dòng thứ hai."]),
]
TEN = ["An", "Bình", "Chi", "Dũng", "Giang", "Hà", "Hương", "Khánh", "Lan", "Linh", "Long", "Mai", "Nam", "Nga", "Phong", "Quân", "Sơn", "Thảo", "Trang", "Tú", "Vy", "Yến"]


def exists() -> bool:
    return bool(db.one("SELECT 1 FROM users WHERE username=?", (MANY,)))


def when(rnd: random.Random, now: int, ago: int) -> int:
    """Giờ mua giống thật: càng gần đây càng đông, cuối tuần nhỉnh hơn, tối đông hơn sáng."""
    while True:
        back = ago * (1 - rnd.random() ** 0.62)
        t = time.localtime(now - int(back * D))
        if t.tm_wday not in (4, 5, 6) and rnd.random() < 0.18:
            continue
        ts = int(time.mktime((t.tm_year, t.tm_mon, t.tm_mday, rnd.choices(range(24), HOUR)[0], rnd.randint(0, 59), rnd.randint(0, 59), 0, 0, -1)))
        if now - ago * D + 5 * H < ts < now - 420:
            return ts


def _login(full: str, i: int, rnd: random.Random) -> str:
    w = strip_accents(full).lower().split()
    return "thu_" + rnd.choice([w[-1] + w[0], w[1] + w[-1], w[-1] + "." + w[0], w[0] + w[1] + w[-1]]) + str(rnd.choice([i, 1990 + i % 17, f"{i:03d}"]))


def _goods(c, now: int, rnd: random.Random):
    top = c.execute("SELECT COALESCE(MAX(priority),0) m FROM suppliers").fetchone()["m"]
    sup: List[Dict[str, Any]] = []
    for i, (name, bal, st, fail, war, w) in enumerate(SUPS):
        sid = c.execute(
            "INSERT INTO suppliers(name, kind, base_url, enabled, priority, poll_sec, warn_balance, balance, status, last_error, last_sync, latency_ms, created_at, tags) VALUES(?,'trial',?,1,?,300,500000,?,?,?,?,?,?,?)",
            (name, "down" if st == "err" else "", top + i + 1, bal, st, "Không kết nối được máy chủ nguồn" if st == "err" else "", now, rnd.randint(80, 900), now - rnd.randint(85, 110) * D, json.dumps(SPECS.get(name, []), ensure_ascii=False)),
        ).lastrowid
        sup.append({"id": sid, "fail": fail, "war": war, "w": w})
        for _ in range(rnd.randint(0, 9) if w else 0):
            t = now - rnd.randint(1, 80) * D - rnd.randint(0, 20) * H
            k = rnd.choice([("down", "Không kết nối được máy chủ nguồn"), ("down", "Hết thời gian chờ"), ("wallet", "Ví nguồn hết tiền"), ("auth", "Khóa API bị từ chối")])
            c.execute("INSERT INTO sup_incidents(supplier_id, started_at, ended_at, kind, message, fails) VALUES(?,?,?,?,?,?)", (sid, t, t + rnd.randint(300, 6 * H), k[0], k[1], rnd.randint(1, 20)))
        if st == "err":
            c.execute("INSERT INTO sup_incidents(supplier_id, started_at, ended_at, kind, message, fails) VALUES(?,?,0,'down','Không kết nối được máy chủ nguồn',9)", (sid, now - 3 * H))
    goods, n = [], 20
    for a, app in enumerate(APPS):
        base = [110000, 105000, 85000, 9000, 10000, 54000, 33000, 26000, 30000, 52000, 14000, 21000, 12000, 75000, 45000, 60000][a]
        for term, k, wd in TERMS:
            n += 1
            price = max(4000, round(base * k / 1000) * 1000)
            pid = c.execute(
                "INSERT INTO products(sku, name, category, description, status, enabled, retail_mode, retail_fixed, agent_mode, warranty_days, max_qty, created_at) VALUES(?,?,?,?,'active',1,'fixed',?,'rule',?,20,?)",
                (f"THU-{n}", f"{app} {term}", guess_category(app), "Tài khoản giao ngay sau khi thanh toán.", price, wd, now - 88 * D),
            ).lastrowid
            items = []
            for i, s in enumerate(rnd.sample([x for x in sup if x["w"]], rnd.randint(2, 6))):
                cost = max(2000, round(price * rnd.uniform(0.62, 0.86) / 500) * 500)
                old = max(1500, round(cost * rnd.uniform(0.9, 1.12) / 500) * 500)
                iid = c.execute(
                    "INSERT INTO supplier_items(supplier_id, code, ext_id, title, cost, prev_cost, stock, present, first_seen, last_seen, need, use) VALUES(?,?,?,?,?,?,?,1,?,?,'',1)",
                    (s["id"], f"OK-{n}", f"OK-{n}", f"{app} {term}", cost, old, rnd.choice([0, 3, 12, 40, 85, 160]), now - 88 * D, now),
                ).lastrowid
                c.execute("INSERT INTO product_sources(product_id, item_id, priority) VALUES(?,?,?)", (pid, iid, i + 1))
                if old != cost:
                    c.execute("INSERT INTO cost_log(item_id, supplier_id, old_cost, new_cost, at) VALUES(?,?,?,?,?)", (iid, s["id"], old, cost, now - rnd.randint(1, 25 * 24) * H))
                items.append((s, iid, cost))
            goods.append({"id": pid, "name": f"{app} {term}", "price": price, "wd": wd, "items": items})
    return goods


def create(users: int = 160, seed: int = 77) -> Dict[str, Any]:
    if exists():
        return {"created": False}
    if not td.exists():
        td.create()
    rnd, now, w = random.Random(seed), db.now(), db.get_section("wallet")
    pw, seal = security.hash_password(td.PASSWORD), security.seal(td.PASSWORD)
    with db.tx() as c:
        goods = _goods(c, now, rnd)
    used = {r["code"] for r in db.q("SELECT code FROM orders")}
    vnd = lambda n: f"{n:,}".replace(",", ".") + "đ"  # noqa: E731

    def code_at(ts: int) -> str:
        while True:
            k = f"MN{time.strftime('%y%m%d', time.localtime(ts))}{rnd.randint(0, 9999):04d}"
            if k not in used:
                used.add(k)
                return k

    def order(c, b, ts: int, g: Dict[str, Any], qty: int, ch: str) -> None:
        s, iid, cost = rnd.choices(g["items"], [x[0]["w"] for x in g["items"]])[0]
        b.last_buy = max(getattr(b, "last_buy", 0), ts)
        total = g["price"] * qty
        if b.bal < total:
            amt = max(b.step, 20000)
            while amt < total - b.bal:
                amt += 100000
            b.topup(amt, ts - rnd.randint(100, 900))
        ok, code = rnd.random() >= s["fail"], code_at(ts)
        got = qty if ok else 0
        acc = [f"tk{rnd.randint(10000, 99999)}@mail.example|{secrets.token_urlsafe(6)}" for _ in range(got)]
        oid = c.execute(
            "INSERT INTO orders(code, user_id, product_id, product_name, qty, delivered, unit_price, total, cost_total, refund, status, channel, grp, error, accounts, warranty_until, buyer, created_at, updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,'retail',?,?,?,'',?,?)",
            (code, b.uid, g["id"], g["name"], qty, got, g["price"], total, cost * got, 0 if ok else total, "completed" if ok else "failed", ch, "" if ok else f"Đơn không xử lý được, đã hoàn {vnd(total)} vào ví.", json.dumps(acc), ts + g["wd"] * D if ok else 0, ts, ts + 6),
        ).lastrowid
        b.tx(-total, "order", code, g["name"], ts)
        if not ok:
            b.tx(total, "refund", code, "Đơn không xử lý được", ts + 6)
        c.execute("INSERT INTO order_parts(order_id, supplier_id, item_id, ref, qty, unit_cost, ext_code, status, attempts, error, created_at) VALUES(?,?,?,?,?,?,?,?,1,?,?)", (oid, s["id"], iid, f"{code}-1", qty, cost, f"THU-{ts}-{rnd.randint(1000, 9999)}", "ok" if ok else "failed", "" if ok else rnd.choice(["Nguồn từ chối đơn", "Hết hàng ở nguồn", "Hết thời gian chờ"]), ts))
        if ok and len(g["items"]) > 1 and rnd.random() < 0.05:  # nguồn đầu lỗi, tự chuyển nguồn khác vẫn giao đủ
            x = next(z for z in g["items"] if z[1] != iid)
            c.execute("INSERT INTO order_parts(order_id, supplier_id, item_id, ref, qty, unit_cost, ext_code, status, attempts, error, created_at) VALUES(?,?,?,?,?,?,'','failed',2,?,?)", (oid, x[0]["id"], x[1], f"{code}-0", qty, x[2], rnd.choice(["Hết hàng ở nguồn", "Hết thời gian chờ"]), ts))
        if ch == "api":
            c.execute("UPDATE orders SET client_ref=? WHERE id=?", (f"DH{10000 + oid}", oid))
        steps = [("info", f"Tạo đơn {qty} × {vnd(g['price'])} qua {'API' if ch == 'api' else 'web'}, trừ ví {vnd(total)}")] + ([("ok", f"Nhận {got} tài khoản"), ("ok", "Hoàn tất")] if ok else [("error", "Nguồn từ chối đơn"), ("warn", f"Hoàn {vnd(total)} vào ví khách"), ("error", "Đơn thất bại")])
        c.executemany("INSERT INTO order_events(order_id, at, level, msg) VALUES(?,?,?,?)", [(oid, ts + i * 1.4, lv, m) for i, (lv, m) in enumerate(steps)])
        if ok:
            c.execute("UPDATE products SET sold=sold+? WHERE id=?", (got, g["id"]))
        if ok and rnd.random() < s["war"] * (3 if b.many else 1):
            at = ts + rnd.randint(1, 70) * H
            if at > now - 1200:
                return
            st = "pending" if now - at < 3 * D else rnd.choice(["done", "done", "done", "rejected", "cancelled"])
            want, ask, chat = rnd.choice(TALK)
            end = min(now - 60, at + rnd.randint(1, 20) * H)
            note = {"done": "Đã hướng dẫn, tài khoản hoạt động bình thường.", "rejected": "Thông tin tài khoản đã bị thay đổi sau khi giao nên không thuộc diện bảo hành."}.get(st, "")
            cut = rnd.randint(1, len(chat)) if st == "pending" else 1 if st == "cancelled" else len(chat)
            say, t = [("user", chat[0], at), ("sys", "Chúng tôi đã tiếp nhận yêu cầu. Thường có kết quả trong vài giờ đến 1 ngày làm việc, bạn theo dõi ngay tại đây.", at + 1)], at
            for k, m in enumerate(chat[1:cut], 1):
                t = min(now - 90, t + rnd.randint(4, 95) * 60)
                say.append(("admin" if k % 2 else "user", m, t))
            end = max(end, t + 60)
            say += [("admin", note, end)] if st == "rejected" else [("sys", "Yêu cầu đã được hủy.", end)] if st == "cancelled" else []
            seen = 0 if st == "pending" and say[-1][0] != "admin" else now
            cid = c.execute("INSERT INTO warranty_claims(order_id, user_id, kind, qty, reason, status, resolution, admin_note, actor, created_at, resolved_at, user_seen, admin_seen) VALUES(?,?,?,1,?,?,?,?,?,?,?,?,?)", (oid, b.uid, want, ask, st, "solved" if st == "done" else "", note, "admin" if note else "", at, 0 if st == "pending" else end, now, seen)).lastrowid
            c.executemany("INSERT INTO claim_msgs(claim_id, sender, text, created_at) VALUES(?,?,?,?)", [(cid, *x) for x in say])

    orders0 = db.one("SELECT COUNT(*) n FROM orders")["n"]
    for i in range(users + 1):
        many = i == 0
        full = "Võ Thành Đạt" if many else f"{rnd.choice(HO)} {rnd.choice(DEM)} {rnd.choice(TEN)}"
        name = MANY if many else _login(full, i, rnd)
        shop = many or rnd.random() < 0.1  # khách mua để bán lại: số lượng lớn, phần nhiều gọi qua API
        ago = 88 if many else rnd.choice([3, 8, 15, 30, 45, 60, 75, 85])
        n = 420 if many else rnd.choice([0, 1, 2, 3, 5, 8, 12, 20, 35, 60, 90])
        last = now - rnd.randint(1, 50) * H
        # mỗi khách một lượt ghi ngắn, web vẫn dùng bình thường trong lúc nạp dữ liệu
        with db.tx() as c:
            uid = c.execute(
                "INSERT INTO users(username, pass_hash, pass_plain, phone, role, balance, blocked, note, created_at, last_seen, last_login, login_count, last_ip, email, email_verified, mail_off, full_name) VALUES(?,?,?,?,'user',0,0,?,?,?,?,?,?,?,1,1,?)",
                (name, pw, seal, f"0{rnd.choice([3, 7, 8, 9])}{rnd.randint(10**7, 10**8 - 1)}", "Nhập hàng bán lại, ưu tiên giữ hàng" if shop else rnd.choice(NOTES), now - ago * D, last, last, rnd.randint(1, 90), "113.161.8.8", f"{name.replace('thu_', 'thu.')}@example.com", full),
            ).lastrowid
            for j in range(40 if many else rnd.randint(1, 4)):
                dev, os_, br = rnd.choice([("Điện thoại", "iOS", "Safari"), ("Điện thoại", "Android", "Chrome"), ("Máy tính", "Windows", "Chrome"), ("Máy tính", "macOS", "Safari")])
                c.execute("INSERT INTO login_log(user_id, at, ip, ua, device, os, browser, country, region) VALUES(?,?,?,?,?,?,?,'Vietnam',?)", (uid, last - j * rnd.randint(5, 40) * H, f"113.{rnd.randint(160, 190)}.{rnd.randint(1, 250)}.{rnd.randint(1, 250)}", f"{br} {os_}", dev, os_, br, rnd.choice(["TP. Hồ Chí Minh", "Hà Nội", "Đà Nẵng", "Cần Thơ"])))
            b = td._Book(c, uid, now - ago * D, rnd.choice([20000, 50000, 100000, 200000, 500000]) if not many else 200000, w, rnd)
            b.many = many
            taste = rnd.choices(goods, [HOT[i // 3] for i in range(len(goods))], k=3)  # khách hay mua lại đúng món quen
            for _ in range(n):
                t = when(rnd, now, ago)
                g = rnd.choice(taste) if rnd.random() < 0.62 else rnd.choices(goods, [HOT[i // 3] for i in range(len(goods))])[0]
                b.at(t, lambda ts, g=g, q=rnd.choice([1, 2, 3, 5, 5, 10]) if shop else rnd.choices([1, 2, 3], [86, 10, 4])[0], ch="api" if shop and rnd.random() < 0.7 else "web": order(c, b, ts, g, q, ch))
            for _ in range(12 if many else rnd.choice([0, 0, 1])):
                b.at(now - rnd.randint(1, ago * 24 - 1) * H, lambda ts: b.topup(rnd.choice([50000, 100000, 200000]), ts, "expired"))
            b.run()
            if getattr(b, "last_buy", 0):
                seen = min(now - 60, max(last, b.last_buy + rnd.randint(1, 30) * 60))
                c.execute("UPDATE users SET last_seen=?, last_login=? WHERE id=?", (seen, b.last_buy - rnd.randint(1, 12) * 60, uid))
    # số dư ví nguồn theo sức mua thật của tuần qua: đa số đủ một đến năm tuần, vài nguồn sắp hết
    for i, (name, bal, *_x) in enumerate(SUPS):
        s = db.one("SELECT id FROM suppliers WHERE kind='trial' AND name=?", (name,))
        week = db.one("SELECT COALESCE(SUM(qty*unit_cost),0) c FROM order_parts WHERE supplier_id=? AND status='ok' AND created_at>?", (s["id"], now - 7 * D))["c"]
        if week:
            days = [21, 26, 14, 1.6, 33, 9, 18, 3.2, 12, 40, 11, 24, 30, 5, 16, 28, 2.4][i]
            db.ex("UPDATE suppliers SET balance=? WHERE id=?", (round(week / 7 * days / 10000) * 10000, s["id"]))
    td.wallets()
    from app.jobs import trial_team

    trial_team.create()
    n = db.one("SELECT COUNT(*) n FROM orders")["n"] - orders0
    db.audit("system", "trial.big", "", f"{users + 1} khách, {n} đơn, {len(SUPS)} nguồn")
    return {"created": True, "orders": n}


def once() -> None:
    """Chủ shop yêu cầu nạp sẵn dữ liệu lớn để kiểm giao diện: sao lưu rồi nạp đúng một lần."""
    if db.one("SELECT 1 FROM settings WHERE k='trial_big'"):
        return
    db.backup_now()
    create()
    db.ex("INSERT OR IGNORE INTO settings(k, v) VALUES('trial_big', '1')")
