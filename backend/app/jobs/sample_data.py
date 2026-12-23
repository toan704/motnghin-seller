import json
import random
import secrets
import time

from app.core import database as db
from app.core import security
from app.services.catalog import catalog
from app.services.wallet import bonus_pct

PREFIX = "mau_"
PRODUCTS = [
    ("AI", "ChatGPT Plus 1 tháng", 120000, 190000, 30),
    ("AI", "Gemini Advanced 1 tháng", 90000, 150000, 30),
    ("Thiết kế & Video", "Canva Pro 1 năm", 60000, 120000, 30),
    ("Thiết kế & Video", "CapCut Pro 1 tháng", 45000, 85000, 14),
    ("Giải trí", "Netflix Premium 1 tháng", 55000, 99000, 7),
    ("Học tập", "Duolingo Super 1 năm", 70000, 140000, 30),
]


def exists() -> bool:
    return bool(db.one("SELECT 1 FROM users WHERE username LIKE 'mau\\_%' ESCAPE '\\' AND username NOT LIKE '%@%'"))


def _bonus(amount: int, w) -> int:
    return int(amount * bonus_pct(amount, w) / 100)


MARGINS = {
    "CAPCUT7D": (4000, 0),
    "CAPCUT30D": (9000, 15),
    "CANVAPRO1M": (6000, 7),
    "ADOBECC1M": (79000, 14),
    "CHATGPTPLU": (119000, 30),
    "CLAUDEPRO": (110000, 30),
    "GEMINIADV1": (85000, 30),
    "NETFLIX1M": (54000, 30),
    "SPOTIFY1M": (33000, 30),
    "YOUTUBE1M": (26000, 30),
    "DUOLINGO1M": (13000, 30),
    "QUIZLET": (17000, 14),
    "GRAMMARLY1": (15500, 7),
    "O3651Y": (133000, 90),
}
CUSTOMERS = [
    ("minhanh", "0902145873", 44, "s"),
    ("tuanpham", "0918336204", 41, "m"),
    ("shopvy", "0933871290", 39, "l"),
    ("lananh", "0977420156", 36, "s"),
    ("hoangnam", "0866590213", 33, "m"),
    ("designer_k", "0987214430", 30, "l"),
    ("agency_hn", "0903778821", 28, "xl"),
    ("quynhmai", "0912664057", 24, "s"),
    ("vinhphuc", "0889153467", 19, "m"),
    ("thuhang", "0932206781", 14, "s"),
    ("baolong", "0978031542", 9, "m"),
    ("ngoclinh", "0869420375", 5, "s"),
]
TOPUPS = {"s": [50000, 100000, 200000], "m": [200000, 300000, 500000], "l": [500000, 1000000], "xl": [1000000, 2000000]}


def pricing_setup() -> None:
    for sku, (price, wd) in MARGINS.items():
        db.ex(
            "UPDATE products SET retail_mode='fixed', retail_fixed=?, agent_mode='rule', warranty_days=? WHERE sku=?",
            (price, wd, sku),
        )
    w = db.get_section("wallet")
    w["tiers"] = [
        {"from": 200000, "pct": 2},
        {"from": 500000, "pct": 5},
        {"from": 1000000, "pct": 10},
        {"from": 2000000, "pct": 20},
    ]
    db.put_section("wallet", w)


def create(days: int = 45, seed: int = 11) -> dict:
    if exists():
        return {"created": False, "reason": "Đã có dữ liệu mẫu"}
    rnd = random.Random(seed)
    now = db.now()
    w = db.get_section("wallet")
    made = 0
    with db.tx() as c:
        if len([p for p in catalog() if p["status"] == "active" and p["retail_price"]]) < 4:
            for i, (cat, name, _cost, price, wd) in enumerate(PRODUCTS):
                sku = f"MAU-{i + 1:02d}"
                if c.execute("SELECT 1 FROM products WHERE sku=?", (sku,)).fetchone():
                    continue
                c.execute(
                    "INSERT INTO products(sku, name, category, status, enabled, retail_mode, retail_fixed, agent_mode, warranty_days, created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (sku, name, cat, "active", 1, "fixed", price, "rule", wd, now),
                )
                made += 1
    prods = [p for p in catalog() if p["status"] == "active" and p["retail_price"]]
    pool = []
    for p in prods:
        src = next((s for s in p["sources"] if s["usable"]), None)
        cost = int(p.get("cost") or int(p["retail_price"] * 0.7))
        wt = max(1, int(60000 / max(8000, int(p["retail_price"]))))
        pool.append(
            {
                "id": p["id"],
                "name": p["name"],
                "sku": p["sku"],
                "price": int(p["retail_price"]),
                "cost": cost,
                "wd": int(p["warranty_days"] or 0),
                "sup": src["supplier_id"] if src else 0,
                "item": src["item_id"] if src else 0,
                "stock": p["stock"],
                "wt": wt,
            }
        )
    users, used = ([], set())
    with db.tx() as c:
        for n, phone, ago, kind in CUSTOMERS:
            ts = now - ago * 86400 + rnd.randint(0, 40000)
            uid = c.execute(
                "INSERT INTO users(username, pass_hash, phone, balance, created_at) VALUES(?,?,?,0,?)",
                (PREFIX + n, security.hash_password(secrets.token_hex(8)), phone, ts),
            ).lastrowid
            users.append({"id": uid, "name": PREFIX + n, "ts": ts, "bal": 0, "kind": kind})
            if len(users) % 3 != 0:
                hue = (len(users) * 47) % 360
                pic = (
                    "data:image/svg+xml;utf8,"
                    f"%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Cdefs%3E%3ClinearGradient id='g' x1='0' y1='0' x2='1' y2='1'%3E%3Cstop offset='0' stop-color='hsl({hue},70%25,62%25)'/%3E%3Cstop offset='1' stop-color='hsl({(hue + 40) % 360},65%25,48%25)'/%3E%3C/linearGradient%3E%3C/defs%3E%3Crect width='64' height='64' fill='url(%23g)'/%3E%3Ccircle cx='32' cy='25' r='11' fill='white' fill-opacity='.9'/%3E%3Cellipse cx='32' cy='56' rx='19' ry='15' fill='white' fill-opacity='.9'/%3E%3C/svg%3E"
                )
                c.execute(
                    "UPDATE users SET email=?, full_name=?, picture=?, email_verified=1, last_login=?, login_count=? WHERE id=?",
                    (
                        f"{n}@gmail.com",
                        " ".join(w.capitalize() for w in n.replace("_", " ").split()),
                        pic,
                        now - __import__('random').Random(len(users)).randint(1, 300) * 3600,
                        __import__('random').Random(len(users) + 7).randint(2, 40),
                        uid,
                    ),
                )

        DEVS = [
            ("Điện thoại", "Android", "Chrome", "Mozilla/5.0 (Linux; Android 14; SM-S918B) Mobile Chrome/124"),
            ("Điện thoại", "iOS", "Safari", "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4) Mobile Safari/604"),
            ("Máy tính", "Windows", "Chrome", "Mozilla/5.0 (Windows NT 10.0; Win64) Chrome/124 Safari/537"),
            ("Máy tính", "macOS", "Safari", "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4) Safari/605"),
            ("Máy tính", "Windows", "Edge", "Mozilla/5.0 (Windows NT 10.0) Edg/124"),
        ]
        PLACES = ["TP. Hồ Chí Minh", "Hà Nội", "Đà Nẵng", "Cần Thơ", "Hải Phòng", "Bình Dương", "Đồng Nai", "Khánh Hòa"]
        for i, u in enumerate(users):
            rr = __import__("random").Random(i * 31 + 5)
            for _ in range(rr.randint(1, 4)):
                d = DEVS[rr.choice([0, 0, 1, 2, 2, 3, 4])]
                pl = PLACES[rr.choice([0, 0, 0, 1, 1, 2, 3, 4, 5, 6, 7])]
                c.execute(
                    "INSERT INTO login_log(user_id, at, ip, ua, device, os, browser, country, region, city) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (u["id"], now - rr.randint(1, 20 * 24) * 3600, f"113.{rr.randint(160, 190)}.{rr.randint(1, 250)}.{rr.randint(1, 250)}", d[3], d[0], d[1], d[2], "Vietnam", pl, ""),
                )

        def wtx(u, amount, kind, ref, note, ts, actor=""):
            u["bal"] += amount
            c.execute(
                "INSERT INTO wallet_tx(user_id, amount, balance_after, kind, ref, note, actor, created_at) VALUES(?,?,?,?,?,?,?,?)",
                (u["id"], amount, u["bal"], kind, ref, note, actor, ts),
            )

        def topup(u, ts, need=0):
            amt = rnd.choice(TOPUPS[u["kind"]])
            if u["kind"] == "xl" and (not u.get("big")):
                amt, u["big"] = (2000000, True)
            while amt < need:
                amt += 100000
            code = f"NAP{secrets.token_hex(4).upper()}"
            b = _bonus(amt, w)
            c.execute(
                "INSERT INTO topups(code, user_id, amount, bonus, credited, status, created_at, paid_at) VALUES(?,?,?,?,?,?,?,?)",
                (code, u["id"], amt, b, amt + b, "paid", ts, ts + 60),
            )
            wtx(u, amt, "topup", code, "Nạp tiền", ts + 60)
            if b:
                wtx(u, b, "bonus", code, "Thưởng nạp", ts + 61)

        def new_code(ts):
            while True:
                code = f"MN{time.strftime('%y%m%d', time.localtime(ts))}{rnd.randint(0, 9999):04d}"
                if code not in used and (not c.execute("SELECT 1 FROM orders WHERE code=?", (code,)).fetchone()):
                    used.add(code)
                    return code

        def parts(oid, p, qty, ts, code):
            if p["sup"]:
                c.execute(
                    "INSERT INTO order_parts(order_id, supplier_id, item_id, ref, qty, unit_cost, ext_code, status, attempts, created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (
                        oid,
                        p["sup"],
                        p["item"],
                        f"{code}-1",
                        qty,
                        p["cost"],
                        "PT" + str(rnd.randint(10**14, 10**15 - 1)),
                        "ok",
                        1,
                        ts,
                    ),
                )

        def accounts(p, n):
            return json.dumps(
                [
                    f"{p['sku'].lower()[:6]}{rnd.randint(1000, 9999)}@mail.example|{secrets.token_urlsafe(6)}"
                    for _ in range(n)
                ]
            )

        orders = []
        for d in range(days, -1, -1):
            for u in users:
                if u["ts"] > now - d * 86400 + 7200 or rnd.random() > 0.4:
                    continue
                ts = now - d * 86400 - rnd.randint(0, 80000) if d else now - rnd.randint(60, 20000)
                if ts < u["ts"] + 3600:
                    ts = u["ts"] + rnd.randint(3600, 20000)
                if ts > now:
                    continue
                p = rnd.choices(pool, weights=[x["wt"] for x in pool])[0]
                if p["stock"] <= 0:
                    continue
                qty = 1 if rnd.random() < 0.78 else rnd.choice([2, 3])
                total = p["price"] * qty
                if u["bal"] < total:
                    topup(u, max(u["ts"] + 600, ts - 300), total - u["bal"] if u["bal"] > 0 else total)
                    if u["bal"] < total:
                        continue
                code = new_code(ts)
                failed = rnd.random() < 0.04
                delivered = 0 if failed else qty
                oid = c.execute(
                    "INSERT INTO orders(code, user_id, product_id, product_name, qty, delivered, unit_price, total, cost_total, refund, status, channel, grp, client_ref, error, accounts, warranty_until, created_at, updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        code,
                        u["id"],
                        p["id"],
                        p["name"],
                        qty,
                        delivered,
                        p["price"],
                        total,
                        p["cost"] * delivered,
                        0,
                        "failed" if failed else "completed",
                        "web",
                        "retail",
                        None,
                        "Nguồn không giao được" if failed else "",
                        accounts(p, delivered),
                        ts + p["wd"] * 86400 if delivered and p["wd"] else 0,
                        ts,
                        ts + 20,
                    ),
                ).lastrowid
                wtx(u, -total, "order", code, p["name"], ts)
                if failed:
                    c.execute("UPDATE orders SET refund=?, status='failed' WHERE id=?", (total, oid))
                    wtx(u, total, "refund", code, "Hoàn đơn lỗi", ts + 30)
                else:
                    parts(oid, p, qty, ts, code)
                    orders.append({"id": oid, "u": u, "p": p, "qty": qty, "ts": ts, "code": code})
                    c.execute("UPDATE products SET sold=sold+? WHERE id=?", (qty, p["id"]))
        for u, amt, note, off in (
            (users[2], 30000, "Bù đơn giao chậm", 6),
            (users[7], -20000, "Trừ lại khoản nạp nhầm", 3),
        ):
            if amt < 0 and u["bal"] + amt < 0:
                continue
            wtx(u, amt, "adjust", "", note, now - off * 86400, "admin")

        def pick(maxage, minwd=7):
            cand = [
                o
                for o in orders
                if o["ts"] > now - maxage * 86400
                and o["p"]["wd"] >= minwd
                and (o["ts"] + o["p"]["wd"] * 86400 > now)
                and (not o.get("claimed"))
                and (o["ts"] < now - 7200)
            ]
            if not cand:
                cand = [
                    o
                    for o in orders
                    if o["p"]["wd"] >= minwd
                    and o["ts"] + o["p"]["wd"] * 86400 > now
                    and (not o.get("claimed"))
                    and (o["ts"] < now - 7200)
                ]
            o = rnd.choice(cand)
            o["claimed"] = True
            return o

        def claim(o, kind, reason, status, created, **kw):
            cid = c.execute(
                "INSERT INTO warranty_claims(order_id, user_id, kind, qty, reason, status, resolution, amount, new_code, admin_note, actor, created_at, resolved_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    o["id"],
                    o["u"]["id"],
                    kind,
                    1,
                    reason,
                    status,
                    kw.get("res", ""),
                    kw.get("amount", 0),
                    kw.get("new_code", ""),
                    kw.get("note", ""),
                    "admin" if status in ("done", "rejected") else "",
                    created,
                    kw.get("resolved", 0),
                ),
            ).lastrowid
            return cid

        def msgs(cid, rows):
            for who, text, at in rows:
                c.execute(
                    "INSERT INTO claim_msgs(claim_id, sender, text, created_at) VALUES(?,?,?,?)", (cid, who, text, at)
                )

        H = 3600
        o = pick(3)
        t = max(o["ts"] + 2 * H, now - rnd.randint(2, 9) * H)
        msgs(
            claim(o, "replace", "Tài khoản không đăng nhập được", "pending", t),
            [("user", "Tài khoản không đăng nhập được, báo sai mật khẩu.", t)],
        )
        o = pick(5)
        t = max(o["ts"] + 3 * H, now - rnd.randint(10, 20) * H)
        msgs(
            claim(o, "refund", "Không dùng được tính năng Pro", "pending", t),
            [("user", "Đăng nhập được nhưng không có tính năng Pro, mình muốn hoàn tiền.", t)],
        )
        o = pick(8)
        t = max(o["ts"] + 3 * H, now - 2 * 86400)
        cid = claim(o, "replace", "Bị đăng xuất liên tục", "pending", t)
        msgs(
            cid,
            [
                ("user", "Tài khoản bị đăng xuất liên tục sau vài phút.", t),
                ("admin", "Bạn thử đăng nhập lại trên một thiết bị duy nhất và xóa cache giúp mình nhé.", t + 1500),
                ("user", "Mình làm rồi vẫn bị đăng xuất.", t + 3 * H),
                ("admin", "Cảm ơn bạn, bên mình đang kiểm tra lại với nguồn, sẽ báo trong hôm nay.", t + 3 * H + 900),
                ("user", "Ok, mình chờ nhé.", t + 4 * H),
            ],
        )
        o = pick(14)
        t = o["ts"] + 20 * H
        rc = new_code(t + 2 * H)
        p = o["p"]
        rid = c.execute(
            "INSERT INTO orders(code, user_id, product_id, product_name, qty, delivered, unit_price, total, cost_total, refund, status, channel, grp, client_ref, error, accounts, warranty_until, created_at, updated_at) VALUES(?,?,?,?,?,?,0,0,?,0,'completed','warranty','retail',?,'',?,?,?,?)",
            (
                rc,
                o["u"]["id"],
                p["id"],
                p["name"],
                1,
                1,
                p["cost"],
                None,
                accounts(p, 1),
                o["ts"] + p["wd"] * 86400,
                t + 2 * H,
                t + 2 * H,
            ),
        ).lastrowid
        parts(rid, p, 1, t + 2 * H, rc)
        cid = claim(
            o,
            "replace",
            "Tài khoản hết hạn sớm",
            "done",
            t,
            res="replace",
            new_code=rc,
            note="Đã đổi tài khoản mới, bạn xem trong Lịch sử.",
            resolved=t + 2 * H,
        )
        msgs(
            cid,
            [
                ("user", "Tài khoản hết hạn sau 5 ngày, trong khi gói còn hạn dài hơn.", t),
                ("admin", "Bên mình đã kiểm tra, tài khoản này bị nguồn thu hồi.", t + H),
                ("user", "Vậy mình đổi tài khoản khác được không?", t + H + 600),
                ("admin", "Đã đổi tài khoản mới, bạn xem trong Lịch sử.", t + 2 * H),
            ],
        )
        o = pick(14)
        t = o["ts"] + 30 * H
        p = o["p"]
        amt = p["price"]
        c.execute("UPDATE orders SET refund=?, status='refunded', updated_at=? WHERE id=?", (amt, t + 2 * H, o["id"]))
        wtx(o["u"], amt, "refund", o["code"], "Bảo hành hoàn tiền", t + 2 * H, "admin")
        cid = claim(
            o,
            "refund",
            "Gói bị khóa, không khôi phục được",
            "done",
            t,
            res="refund",
            amount=amt,
            note="Đã hoàn tiền vào ví, mong bạn thông cảm.",
            resolved=t + 2 * H,
        )
        msgs(
            cid,
            [
                ("user", "Gói bị khóa, mình không khôi phục được. Cho mình hoàn tiền.", t),
                ("admin", "Đã hoàn tiền vào ví, mong bạn thông cảm.", t + 2 * H),
            ],
        )
        o = pick(20)
        t = o["ts"] + 40 * H
        cid = claim(
            o,
            "replace",
            "Đổi mật khẩu rồi báo lỗi",
            "rejected",
            t,
            note="Tài khoản đã bị đổi mật khẩu, không thuộc phạm vi bảo hành.",
            resolved=t + 3 * H,
        )
        msgs(
            cid,
            [
                ("user", "Mình đổi mật khẩu xong thì không vào được nữa.", t),
                ("admin", "Tài khoản đã bị đổi mật khẩu, không thuộc phạm vi bảo hành.", t + 3 * H),
            ],
        )
        for u in users:
            c.execute("UPDATE users SET balance=? WHERE id=?", (u["bal"], u["id"]))
    with db.tx() as c:
        for it in c.execute("SELECT id, supplier_id, cost FROM supplier_items WHERE cost>0").fetchall():
            cur, ts = it["cost"], now
            for _ in range(rnd.randint(2, 5)):
                ts -= rnd.randint(2, 9) * 86400
                step = rnd.choice([-0.06, -0.03, 0.02, 0.04, 0.08, 0.12])
                old = max(1000, round(cur / (1 + step) / 500) * 500)
                if old == cur:
                    continue
                c.execute(
                    "INSERT INTO cost_log(item_id, supplier_id, old_cost, new_cost, at) VALUES(?,?,?,?,?)",
                    (it["id"], it["supplier_id"], old, cur, ts),
                )
                cur = old
    with db.tx() as c:
        sups = [r["id"] for r in c.execute("SELECT id FROM suppliers").fetchall()]
        kinds = [("down", "Không kết nối được máy chủ nguồn hàng"), ("wallet", "Ví nguồn hàng hết tiền"), ("auth", "Khóa API bị từ chối")]
        for sid in sups:
            ts = now
            for _ in range(rnd.randint(1, 3)):
                ts -= rnd.randint(3, 12) * 86400
                k, m = rnd.choice(kinds)
                dur = rnd.choice([600, 1800, 5400, 14400])
                c.execute(
                    "INSERT INTO sup_incidents(supplier_id, started_at, ended_at, kind, message, fails) VALUES(?,?,?,?,?,?)",
                    (sid, ts, ts + dur, k, m, max(1, dur // 600)),
                )
    db.audit("system", "sample.create", "", f"{len(users)} khách")
    return {"created": True, "users": len(users), "products": made}


def remove() -> dict:
    ids = [r["id"] for r in db.q("SELECT id FROM users WHERE username LIKE 'mau\\_%' ESCAPE '\\' AND username NOT LIKE '%@%'")]
    if not ids:
        return {"removed": 0}
    ph = ",".join("?" * len(ids))
    with db.tx() as c:
        oids = [r["id"] for r in c.execute(f"SELECT id FROM orders WHERE user_id IN ({ph})", ids).fetchall()]
        if oids:
            op = ",".join("?" * len(oids))
            c.execute(
                f"DELETE FROM claim_msgs WHERE claim_id IN (SELECT id FROM warranty_claims WHERE order_id IN ({op}))",
                oids,
            )
            for t in ("order_parts", "order_events", "warranty_claims"):
                c.execute(f"DELETE FROM {t} WHERE order_id IN ({op})", oids)
        for t in ("orders", "wallet_tx", "topups", "warranty_claims", "sessions", "api_keys", "login_log"):
            c.execute(f"DELETE FROM {t} WHERE user_id IN ({ph})", ids)
        c.execute(f"DELETE FROM users WHERE id IN ({ph})", ids)
        c.execute("DELETE FROM cost_log WHERE item_id IN (SELECT ps.item_id FROM product_sources ps JOIN products p ON p.id=ps.product_id WHERE p.sku LIKE 'MAU-%')")
        c.execute("DELETE FROM products WHERE sku LIKE 'MAU-%' AND id NOT IN (SELECT product_id FROM orders)")
    db.audit("system", "sample.remove", "", f"{len(ids)} khách")
    return {"removed": len(ids)}
