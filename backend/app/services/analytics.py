from typing import Any, Dict, List, Optional, Tuple

from app.core import database as db
from app.core.events import bus
from app.core.text import fmt
from app.services import guard, pricing, supwallet
from app.services.catalog import catalog
from app.services.notify import alert


def _p(x: float) -> str:
    """0.166 -> 16,6% (kiểu Việt Nam, bỏ ,0 thừa)."""
    return f"{round(x * 100, 1):g}%".replace(".", ",")


def _rng(a: int, b: Optional[int]) -> Tuple[int, int]:
    return (int(a) if a and a > 0 else 0, int(b) if b else db.now() + 1)


def order_stats(a: int = 0, b: Optional[int] = None) -> Dict[str, int]:
    a, b = _rng(a, b)
    r = db.one(
        "SELECT COUNT(*) n, COALESCE(SUM(o.total-o.refund),0) rev, COALESCE(SUM(o.cost_total),0) cost,\n        COALESCE(SUM(o.delivered),0) sold, SUM(CASE WHEN o.status='failed' THEN 1 ELSE 0 END) fail\n        FROM orders o JOIN users u ON u.id=o.user_id WHERE u.role<>'admin' AND o.status<>'processing' AND o.created_at BETWEEN ? AND ?",
        (a, b),
    )
    return {
        "orders": r["n"] - (r["fail"] or 0),
        "fail": r["fail"] or 0,
        "revenue": r["rev"],
        "cost": r["cost"],
        "profit": r["rev"] - r["cost"],
        "sold": r["sold"],
    }


def product_stats(a: int = 0, b: Optional[int] = None) -> Dict[int, Dict[str, int]]:
    a, b = _rng(a, b)
    rows = db.q(
        "SELECT o.product_id pid, COALESCE(SUM(o.delivered),0) sold, COALESCE(SUM(o.total-o.refund),0) rev, COALESCE(SUM(o.cost_total),0) cost, COUNT(*) n\n        FROM orders o JOIN users u ON u.id=o.user_id WHERE u.role<>'admin' AND o.status<>'processing' AND o.created_at BETWEEN ? AND ? GROUP BY o.product_id",
        (a, b),
    )
    return {
        r["pid"]: {
            "sold": r["sold"],
            "rev": r["rev"],
            "cost": r["cost"],
            "profit": r["rev"] - r["cost"],
            "orders": r["n"],
        }
        for r in rows
    }


def wallet_days(balance: int) -> Optional[float]:
    """Tiền ví nguồn đủ mua mấy ngày, theo mức mua thật 7 ngày qua. Tổng quan và Kinh doanh cùng gọi hàm này nên luôn khớp."""
    wk = sum(int(r["cost"] or 0) for r in part_rows(db.now() - 7 * 86400, None)) / 7.0
    return round(balance / wk, 1) if wk > 0 else None


def part_rows(a: int = 0, b: Optional[int] = None) -> List[Dict[str, Any]]:
    a, b = _rng(a, b)
    out = db.q(
        "SELECT op.order_id, op.supplier_id, op.item_id, op.qty, op.qty*o.unit_price - ROUND(o.refund*1.0*op.qty/(SELECT SUM(q.qty) FROM order_parts q WHERE q.order_id=o.id AND q.status='ok')) rev, op.qty*op.unit_cost cost, o.created_at, o.user_id\n        FROM order_parts op JOIN orders o ON o.id=op.order_id JOIN users u ON u.id=o.user_id\n        WHERE op.status='ok' AND u.role<>'admin' AND o.created_at BETWEEN ? AND ?",
        (a, b),
    )
    legacy = db.q(
        "SELECT o.id order_id, o.product_id, o.delivered qty, o.total-o.refund rev, o.cost_total cost, o.created_at, o.user_id\n        FROM orders o JOIN users u ON u.id=o.user_id\n        WHERE u.role<>'admin' AND o.status<>'processing' AND o.delivered>0 AND o.created_at BETWEEN ? AND ?\n        AND NOT EXISTS (SELECT 1 FROM order_parts p WHERE p.order_id=o.id AND p.status='ok')",
        (a, b),
    )
    if legacy:
        first: Dict[int, Dict[str, Any]] = {}
        for r in db.q(
            "SELECT ps.product_id, si.id item_id, si.supplier_id FROM product_sources ps JOIN supplier_items si ON si.id=ps.item_id\n                         ORDER BY ps.priority DESC, ps.id DESC"
        ):
            first[r["product_id"]] = r
        for o in legacy:
            f = first.get(o["product_id"])
            if f:
                out.append(
                    {
                        "order_id": o["order_id"],
                        "supplier_id": f["supplier_id"],
                        "item_id": f["item_id"],
                        "qty": o["qty"],
                        "rev": o["rev"],
                        "cost": o["cost"],
                        "created_at": o["created_at"],
                        "user_id": o["user_id"],
                    }
                )
    return out


def _pct(a: int, b: int) -> float:
    return round(100.0 * a / b, 1) if b else 0.0


def risk_report(a: int = 0, b: Optional[int] = None) -> Dict[str, Any]:
    cf = db.get_section("risk")
    a, b = _rng(a, b)
    ps = product_stats(a, b)
    claims = db.q(
        "SELECT w.id, w.order_id, w.user_id, w.qty, w.status, w.resolution, w.amount, o.product_id\n        FROM warranty_claims w JOIN orders o ON o.id=w.order_id WHERE w.created_at BETWEEN ? AND ? AND w.status NOT IN ('rejected','cancelled')",
        (a, b),
    )
    rejected = {
        r["user_id"]: r["n"]
        for r in db.q(
            "SELECT user_id, COUNT(*) n FROM warranty_claims WHERE created_at BETWEEN ? AND ? AND status='rejected' GROUP BY user_id",
            (a, b),
        )
    }

    def refunded(c):
        return c["amount"] if c["status"] == "done" and c["resolution"] in ("refund", "partial") else 0

    share: Dict[int, Dict[int, float]] = {}
    ids = {c["order_id"] for c in claims}
    prows: List[Dict[str, Any]] = []
    idl = list(ids)
    for i in range(0, len(idl), 500):
        ch = idl[i : i + 500]
        prows += [
            dict(r)
            for r in db.q(
                f"SELECT order_id, supplier_id, qty FROM order_parts WHERE status='ok' AND order_id IN ({','.join('?' * len(ch))})",
                tuple(ch),
            )
        ]
    tot: Dict[int, int] = {}
    for r in prows:
        tot[r["order_id"]] = tot.get(r["order_id"], 0) + r["qty"]
    for r in prows:
        share.setdefault(r["order_id"], {})
        share[r["order_id"]][r["supplier_id"]] = share[r["order_id"]].get(r["supplier_id"], 0) + r["qty"] / max(
            1, tot[r["order_id"]]
        )
    by_prod: Dict[int, list] = {}
    by_user: Dict[int, list] = {}
    for c in claims:
        by_prod.setdefault(c["product_id"], []).append(c)
        by_user.setdefault(c["user_id"], []).append(c)
    prods = []
    for p in db.q("SELECT id, name, enabled, category FROM products"):
        st = ps.get(p["id"], {})
        cl = by_prod.get(p["id"], [])
        r = {
            **p,
            "sold": st.get("sold", 0),
            "claims": len(cl),
            "units": sum(c["qty"] for c in cl),
            "loss": sum(refunded(c) for c in cl),
            "users": len({c["user_id"] for c in cl}),
        }
        r["rate"] = _pct(r["units"], r["sold"])
        r["flag"] = bool(r["claims"] >= cf["prod_min"] and r["rate"] >= cf["prod_rate"])
        if r["sold"] or r["claims"]:
            prods.append(r)
    sold_by_sup: Dict[int, int] = {}
    for r in part_rows(a, b):
        sold_by_sup[r["supplier_id"]] = sold_by_sup.get(r["supplier_id"], 0) + r["qty"]
    fails = {
        r["supplier_id"]: (r["f"] or 0, r["n"])
        for r in db.q(
            "SELECT op.supplier_id, SUM(CASE WHEN op.status='failed' THEN 1 ELSE 0 END) f, COUNT(*) n\n        FROM order_parts op WHERE op.created_at BETWEEN ? AND ? GROUP BY op.supplier_id",
            (a, b),
        )
    }
    sups = []
    for s_ in db.q("SELECT id, name, enabled, status FROM suppliers"):
        sh = {c["id"]: share.get(c["order_id"], {}).get(s_["id"], 0.0) for c in claims}
        units = sum(c["qty"] * sh[c["id"]] for c in claims)
        n = sum(1 for v in sh.values() if v > 0)
        f, np_ = fails.get(s_["id"], (0, 0))
        r = {
            **s_,
            "sold": sold_by_sup.get(s_["id"], 0),
            "units": round(units, 1),
            "claims": n,
            "failed": f,
            "parts": np_,
        }
        r["rate"] = _pct(units, r["sold"])
        r["fail_rate"] = _pct(f, np_)
        r["flag"] = bool(n >= cf["sup_min"] and r["rate"] >= cf["sup_rate"])
        sups.append(r)
    bought = {
        r["user_id"]: r["s"]
        for r in db.q(
            "SELECT o.user_id, SUM(o.delivered) s FROM orders o WHERE o.status IN ('completed','partial') AND o.created_at BETWEEN ? AND ? GROUP BY o.user_id",
            (a, b),
        )
    }
    out_u = []
    for u in db.q("SELECT id, username, blocked, war_off FROM users WHERE role<>'admin' AND id IN (SELECT DISTINCT user_id FROM warranty_claims)"):
        cl = by_user.get(u["id"], [])
        if not cl:
            continue
        r = {
            **u,
            "bought": bought.get(u["id"], 0),
            "claims": len(cl),
            "units": sum(c["qty"] for c in cl),
            "refunded": sum(refunded(c) for c in cl),
            "rejected": rejected.get(u["id"], 0),
        }
        r["rate"] = _pct(r["units"], r["bought"])
        r["flag"] = bool(r["claims"] >= cf["user_claims"] and r["rate"] >= cf["user_rate"])
        out_u.append(r)

    def key(r):
        return (not r["flag"], -r["rate"])

    return {
        "cfg": cf,
        "products": sorted(prods, key=key),
        "suppliers": sorted(sups, key=key),
        "users": sorted(out_u, key=lambda r: (not r["flag"], -r["claims"])),
        "sum": {
            "claims": sum(r["claims"] for r in prods),
            "units": sum(r["units"] for r in prods),
            "sold": sum(r["sold"] for r in prods),
            "loss": sum(r["loss"] for r in prods),
            "flags": sum(1 for r in prods if r["flag"])
            + sum(1 for r in sups if r["flag"])
            + sum(1 for r in out_u if r["flag"]),
        },
    }


def risk_scan(product_id: int, user_id: int) -> None:
    cf = db.get_section("risk")
    rep = risk_report(db.now() - int(cf["days"]) * 86400, db.now() + 1)
    p = next((x for x in rep["products"] if x["id"] == product_id), None)
    if p and p["flag"]:
        alert(
            f"<b>Tỷ lệ bảo hành cao</b>\n{p['name']}: {p['rate']}% ({p['claims']} yêu cầu trong {cf['days']} ngày). Xem tab Rủi ro.",
            f"Tỷ lệ bảo hành cao: {p['name']}",
            cooldown=21600,
            key=f"rp{product_id}",
        )
        who = db.one(
            "SELECT COUNT(DISTINCT w.user_id) n FROM warranty_claims w JOIN orders o ON o.id=w.order_id WHERE o.product_id=? AND w.created_at>=? AND w.status NOT IN ('rejected','cancelled')",
            (product_id, db.now() - int(cf["days"]) * 86400),
        )["n"]
        if cf.get("auto_hide") and p["enabled"] and (who >= 3):
            alert(
                f"<b>Đã tự ẩn sản phẩm</b>\n{p['name']} vì tỷ lệ bảo hành {p['rate']}%. Bật lại ở tab Rủi ro.",
                f"Đã tự ẩn: {p['name']}",
                cooldown=0,
                key=f"rh{product_id}",
            )
            db.ex("UPDATE products SET enabled=0 WHERE id=?", (product_id,))
            db.audit("system", "risk.hide", str(product_id), f"{p['rate']}%")
            bus.publish("catalog")
    u = next((x for x in rep["users"] if x["id"] == user_id), None)
    if u and u["flag"]:
        alert(
            f"<b>Khách yêu cầu bảo hành nhiều</b>\n{u['username']}: {u['claims']} yêu cầu trong {cf['days']} ngày, đã hoàn {fmt(u['refunded'])}.",
            f"Khách bảo hành nhiều: {u['username']}",
            cooldown=21600,
            key=f"ru{user_id}",
        )
        if cf.get("auto_user") and (not u["war_off"]):
            db.ex("UPDATE users SET war_off=1 WHERE id=?", (user_id,))
            db.audit("system", "risk.war_off", str(user_id), f"{u['claims']} yêu cầu")


def biz_report(a: int = 0, b: Optional[int] = None, up: float = 5.0) -> Dict[str, Any]:
    a, b = _rng(a, b)
    rk = risk_report(a, b)
    cf = rk["cfg"]
    pr = db.get_section("pricing")
    wl = db.get_section("wallet")
    step = int(pr.get("step", 1000) or 1000)
    stt = order_stats(a, b)
    pstat = product_stats(a, b)
    led = {
        r["kind"]: int(r["s"] or 0)
        for r in db.q(
            "SELECT kind, SUM(amount) s FROM wallet_tx w JOIN users u ON u.id=w.user_id WHERE u.role<>'admin' AND w.kind IN ('topup','bonus') AND w.created_at BETWEEN ? AND ? GROUP BY kind",
            (a, b),
        )
    }
    top, bon = (led.get("topup", 0), led.get("bonus", 0))
    if top <= 0:
        al = {
            r["kind"]: int(r["s"] or 0)
            for r in db.q(
                "SELECT kind, SUM(amount) s FROM wallet_tx w JOIN users u ON u.id=w.user_id WHERE u.role<>'admin' AND w.kind IN ('topup','bonus') GROUP BY kind"
            )
        }
        t2, b2 = (al.get("topup", 0), al.get("bonus", 0))
    else:
        t2, b2 = (top, bon)
    tiers = [float(t.get("pct") or 0) for t in wl.get("tiers") or []] + [float(wl.get("bonus_default") or 0)]
    b_max = max(tiers or [0]) / 100.0
    b_avg = b2 / t2 if t2 > 0 else b_max

    def be(x):
        return x / (1 + x)

    mm = float(cf.get("min_margin", 8)) / 100.0
    risk_by = {r["id"]: r for r in rk["products"]}
    prods, tips = ([], [])
    for c in catalog():
        price, cost = (c["retail_price"], c["cost"])
        if price is None or cost is None or c["status"] != "active":
            continue
        margin = (price - cost) / price if price else 0
        real = margin - be(b_avg)
        st = "loss" if real < 0 else "thin" if real < mm else "ok"
        need = be(b_avg) + mm
        fix = pricing.round_step(cost / (1 - need), "up", step) if need < 0.95 else 0
        rr, ps_ = (risk_by.get(c["id"], {}), pstat.get(c["id"], {}))
        row = {
            "id": c["id"],
            "name": c["name"],
            "cat": c["category"],
            "enabled": c["enabled"],
            "price": price,
            "cost": cost,
            "margin": round(margin * 100, 1),
            "real": round(real * 100, 1),
            "st": st,
            "fix": fix if st != "ok" else 0,
            "sold": ps_.get("sold", 0),
            "rev": ps_.get("rev", 0),
            "claims": rr.get("claims", 0),
            "rate": rr.get("rate", 0),
            "flag": rr.get("flag", False),
            "profit": int(ps_.get("profit", 0)),
            "avail": c["avail"],
            "stock": c["stock"],
        }
        prods.append(row)
        if st == "loss":
            tips.append(
                {
                    "lv": "bad",
                    "view": "prod",
                    "f": "loss",
                    "t": "Lỗ sau thưởng",
                    "s": f"{c['name']}, lãi {row['margin']}%" + (f", nâng giá lên {fmt(fix)}" if fix else ""),
                }
            )
        elif st == "thin":
            tips.append(
                {
                    "lv": "warn",
                    "view": "prod",
                    "f": "thin",
                    "t": "Lãi mỏng",
                    "s": f"{c['name']}, lãi thực {row['real']}%" + (f", nâng giá lên {fmt(fix)}" if fix else ""),
                }
            )
        if row["flag"]:
            tips.append(
                {
                    "lv": "bad",
                    "view": "prod",
                    "f": "claim",
                    "t": "Bảo hành cao",
                    "s": f"{c['name']}, tỷ lệ {row['rate']}%",
                }
            )
    prods.sort(key=lambda r: ({"loss": 0, "thin": 1, "ok": 2}[r["st"]], -r["sold"]))
    spend7: Dict[int, int] = {}
    for r in part_rows(db.now() - 7 * 86400, None):
        spend7[r["supplier_id"]] = spend7.get(r["supplier_id"], 0) + int(r["cost"] or 0)
    sups = []
    for r in rk["suppliers"]:
        row = db.one("SELECT balance, last_error FROM suppliers WHERE id=?", (r["id"],)) or {}
        daily = spend7.get(r["id"], 0) / 7.0
        days = round(int(row.get("balance") or 0) / daily, 1) if daily > 0 else None
        sups.append({**r, "balance": int(row.get("balance") or 0), "days": days, "err": row.get("last_error") or ""})
        if r["enabled"] and r["status"] == "err":
            tips.append(
                {
                    "lv": "bad",
                    "view": "sup",
                    "f": "err",
                    "t": "Nguồn không phản hồi",
                    "s": f"{r['name']}, hàng nguồn này đang ẩn với khách",
                }
            )
        elif r["enabled"] and days is not None and (days < 2):
            tips.append(
                {
                    "lv": "warn",
                    "view": "sup",
                    "f": "low",
                    "t": "Ví nguồn sắp hết",
                    "s": f"{r['name']}, đủ bán khoảng {days} ngày",
                }
            )
        if r["flag"]:
            tips.append(
                {"lv": "bad", "view": "sup", "f": "claim", "t": "Bảo hành cao", "s": f"{r['name']}, tỷ lệ {r['rate']}%"}
            )
    led_u = {
        r["uid"]: r
        for r in db.q(
            "SELECT u.id uid, u.username, u.full_name, u.picture, u.balance bal, u.blocked, u.war_off,\n        COALESCE(SUM(CASE WHEN w.kind='topup' THEN w.amount END),0) dep, COALESCE(SUM(CASE WHEN w.kind='bonus' THEN w.amount END),0) bonus\n        FROM users u LEFT JOIN wallet_tx w ON w.user_id=u.id AND w.created_at BETWEEN ? AND ? WHERE u.role<>'admin' GROUP BY u.id",
            (a, b),
        )
    }
    ord_u = {
        r["user_id"]: r
        for r in db.q(
            "SELECT user_id, COUNT(*) n, COALESCE(SUM(total-refund),0) rev, COALESCE(SUM(total-refund-cost_total),0) pro FROM orders\n        WHERE status<>'processing' AND created_at BETWEEN ? AND ? GROUP BY user_id",
            (a, b),
        )
    }
    rk_u = {r["id"]: r for r in rk["users"]}
    life = {
        r["user_id"]: r
        for r in db.q(
            "SELECT user_id, COUNT(*) n, COALESCE(SUM(total-refund),0) rev, MIN(created_at) f, MAX(created_at) l FROM orders WHERE status NOT IN ('processing','failed') GROUP BY user_id"
        )
    }
    users = []
    for uid, u in led_u.items():
        o, k = (ord_u.get(uid, {}), rk_u.get(uid))
        users.append(
            {
                "id": uid,
                "username": u["username"],
                "picture": u["picture"] or "",
                "name": u["full_name"] or "",
                "dep": u["dep"],
                "bonus": u["bonus"],
                "orders": o.get("n", 0),
                "rev": o.get("rev", 0),
                "profit": o.get("pro", 0),
                "life": life.get(uid, {}).get("rev", 0),
                "life_n": life.get(uid, {}).get("n", 0),
                "last": life.get(uid, {}).get("l", 0),
                "bal": u["bal"],
                "claims": k["claims"] if k else 0,
                "rate": k["rate"] if k else 0,
                "flag": bool(k and k["flag"]),
                "war_off": u["war_off"],
                "blocked": u["blocked"],
            }
        )
        if k and k["flag"]:
            tips.append(
                {
                    "lv": "warn",
                    "view": "user",
                    "f": "claim",
                    "t": "Bảo hành nhiều",
                    "s": f"{u['username']}, {k['claims']} yêu cầu, tỷ lệ {k['rate']}%",
                }
            )
    users.sort(key=lambda r: (not r["flag"], -r["rev"]))
    nloss = sum(1 for r in prods if r["st"] == "loss")
    over = [r["name"] for r in prods if r["margin"] / 100.0 < be(b_max) and r["st"] != "loss"]
    if b_max > 0 and nloss:
        tips.insert(
            0,
            {
                "lv": "bad",
                "view": "prod",
                "f": "loss",
                "t": "Thưởng nạp ăn mất lãi",
                "s": f"Thưởng {_p(b_max)} cần lãi từ {_p(be(b_max))}, đang lỗ {nloss} sản phẩm",
            },
        )
    elif b_max > b_avg and over:
        tips.append(
            {
                "lv": "warn",
                "view": "prod",
                "f": "thin",
                "t": "Lỗ nếu nạp thưởng cao nhất",
                "s": f"{len(over)} sản phẩm: " + ", ".join(over[:2]) + ("..." if len(over) > 2 else ""),
            }
        )
    tips.sort(key=lambda t: 0 if t["lv"] == "bad" else 1)
    sup_all = [s_ for s_ in sups if s_["enabled"]]
    sup_bal = sum(s_["balance"] for s_ in sup_all)
    after = stt["profit"] - int(round(stt["revenue"] * be(b_avg)))
    return {
        "cfg": cf,
        "range": {"from": a, "to": b},
        "kpi": {
            "revenue": stt["revenue"],
            "profit": stt["profit"],
            "margin": round(100.0 * stt["profit"] / stt["revenue"], 1) if stt["revenue"] else 0.0,
            "after": after,
            "after_margin": round(100.0 * after / stt["revenue"], 1) if stt["revenue"] else 0.0,
            "claims": rk["sum"]["claims"],
            "claim_rate": _pct(rk["sum"]["units"], rk["sum"]["sold"]),
            "claim_loss": rk["sum"]["loss"],
            "sup_balance": sup_bal,
            "sup_days": wallet_days(sup_bal),
            "sup_n": len(sup_all),
        },
        "bonus": {
            "avg": round(b_avg * 100, 1),
            "max": round(b_max * 100, 1),
            "be_avg": round(be(b_avg) * 100, 1),
            "be_max": round(be(b_max) * 100, 1),
            "topup": top,
            "bonus": bon,
        },
        "products": prods,
        "suppliers": sups,
        "users": users,
        "tips": tips[:20],
        "profit": stt["profit"],
        **_biz_extra(a, b, stt, prods, sups, b_avg, b_max, mm, step, top, bon, up, tips),
    }


def _sup_advice(sups: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Gợi ý cho từng nguồn, chỉ nói điều cần làm. Uy tín = tỷ lệ giao đủ trừ tỷ lệ bảo hành (cùng cách tính với màn Sản phẩm)."""
    pc = lambda v: (f"{v:g}".replace(".", ",")) + "%"  # noqa: E731
    out: List[Dict[str, Any]] = []
    live = [s for s in sups if s["enabled"]]
    good = [s for s in live if s["status"] != "err" and s["orders"] >= 3 and (s["trust"] or 0) >= 85 and s["profit"] > 0 and not s["flag"]]
    if good:
        s = max(good, key=lambda x: (x["trust"] + min(40.0, x["margin"]) / 2, x["profit"]))
        out.append({"id": s["id"], "k": "best", "t": "Nên ưu tiên", "s": f"Uy tín {s['trust']}, giữ lại {pc(s['margin'])} doanh thu, {s['orders']} đơn trong kỳ"})
    for s in live:
        if s["kind"] == "local":
            continue
        if s["status"] == "err":
            out.append({"id": s["id"], "k": "err", "t": "Mất kết nối", "s": s["err"] or "Hàng của nguồn này đang ẩn với khách"})
        elif s["days"] is not None and s["days"] < 7:
            need = -(-int(s["balance"] / s["days"] * 14 - s["balance"]) // 50000) * 50000 if s["days"] > 0 else 0
            out.append({"id": s["id"], "k": "low", "t": "Nên nạp thêm", "s": f"Còn {fmt(s['balance'])}, đủ {pc(s['days'])[:-1]} ngày" + (f". Nạp {fmt(need)} để đủ 14 ngày" if need > 0 else "")})
    for s in live:
        if s["parts"] < 3:
            continue
        if s["fail_rate"] >= 15:
            out.append({"id": s["id"], "k": "bad", "t": "Hay lỗi giao", "s": f"{s['failed']} trên {s['parts']} lần mua không thành công ({pc(s['fail_rate'])})"})
        elif s["flag"]:
            out.append({"id": s["id"], "k": "bad", "t": "Bảo hành nhiều", "s": f"{s['claims']} yêu cầu, {pc(s['rate'])} số hàng đã bán"})
    # tối đa bốn thẻ để vừa một hàng: một nguồn nên ưu tiên, rồi việc gấp nhất
    rank = {"best": 0, "err": 1, "low": 2, "bad": 3}
    pick = sorted(out, key=lambda x: (rank[x["k"]], next((s["days"] or 99 for s in live if s["id"] == x["id"]), 99)))
    seen: List[Dict[str, Any]] = []
    for k in ("best", "low", "bad", "err", "low", "bad", "err"):
        x = next((p for p in pick if p["k"] == k and p not in seen and p["id"] not in {q["id"] for q in seen}), None)
        if x and len(seen) < 4:
            seen.append(x)
    return seen


def _real_orders(a: int, b: int, extra: str = "", args: tuple = ()) -> List[Dict[str, Any]]:
    return db.q(
        f"SELECT o.id, o.code, o.user_id, o.product_id, o.product_name, o.qty, o.delivered, o.total, o.refund, o.cost_total, o.status, o.channel, o.error, o.created_at, o.updated_at, u.username\n        FROM orders o JOIN users u ON u.id=o.user_id WHERE u.role<>'admin' AND o.created_at BETWEEN ? AND ? {extra}",
        (a, b) + args,
    )


def _biz_extra(a, b, stt, prods, sups, b_avg, b_max, mm, step, top, bon, up, tips) -> Dict[str, Any]:
    now = db.now()

    def be(x):
        return x / (1 + x)

    first = (
        db.one(
            "SELECT MIN(t) m FROM (SELECT MIN(created_at) t FROM orders UNION ALL SELECT MIN(w.created_at) FROM wallet_tx w JOIN users u ON u.id=w.user_id WHERE u.role<>'admin')"
        )
        or {}
    ).get("m") or now
    lo = a if a > 0 else first
    hi = min(b, now + 1)
    span = max(86400, hi - lo)
    days = span / 86400.0
    unit = 3600 if days <= 2 else 86400 if days <= 62 else 7 * 86400 if days <= 400 else 30 * 86400
    ulab = {3600: "hour", 86400: "day", 7 * 86400: "week"}.get(unit, "month")
    orders = _real_orders(lo, hi)

    def buckets(lo_: int, hi_: int, ords: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Chia kỳ thành các mốc đều nhau: đơn, doanh thu, giá nhập, lãi, khách, tiền nạp. Kỳ trước dùng cùng hàm nên so được từng mốc."""
        even = unit <= 86400  # giờ và ngày chia theo đầu giờ, đầu ngày Việt Nam để khớp mọi màn
        end = -(-(hi_ + 25200) // unit) * unit - 25200 if even else hi_
        n_ = max(1, -(-(end - lo_) // unit)) if even else int(max(3600, hi_ - lo_ - 1) // unit) + 1
        out = [{"i": i, "t": end - (n_ - i) * unit if even else hi_ - (n_ - 1 - i) * unit, "orders": 0, "rev": 0, "cost": 0, "profit": 0, "fail": 0, "topup": 0, "bonus": 0, "refund": 0, "u": set()} for i in range(n_)]

        def at(t_):
            return out[max(0, min(n_ - 1, n_ - 1 - int((end - 1 - t_ if even else hi_ - t_) // unit)))]

        for o in ords:
            if o["status"] == "processing":
                continue
            x = at(o["created_at"])
            if o["status"] == "failed":
                x["fail"] += 1
                continue
            x["orders"] += 1
            x["rev"] += o["total"] - o["refund"]
            x["cost"] += o["cost_total"]
            x["profit"] += o["total"] - o["refund"] - o["cost_total"]
            x["refund"] += o["refund"]
            x["u"].add(o["user_id"])
        for w in db.q(
            "SELECT w.kind, w.amount, w.created_at FROM wallet_tx w JOIN users u ON u.id=w.user_id WHERE u.role<>'admin' AND w.kind IN ('topup','bonus') AND w.created_at BETWEEN ? AND ?",
            (lo_, hi_),
        ):
            at(w["created_at"])["topup" if w["kind"] == "topup" else "bonus"] += int(w["amount"])
        for x in out:
            x["buyers"] = len(x.pop("u"))
            x["after"] = x["profit"] - int(round(x["rev"] * be(b_avg)))
            x["bonus_pct"] = round(100.0 * x["bonus"] / x["topup"], 1) if x["topup"] else None
        return out

    bk = buckets(lo, hi, orders)
    prev_rows: List[Dict[str, Any]] = []
    prev = None
    if a > 0:
        pa, pb = (max(0, a - (b - a)), a - 1)
        ps_ = order_stats(pa, pb)
        prev_rows = buckets(pa, pa + (hi - lo), _real_orders(pa, pa + (hi - lo)))
        pt = db.one(
            "SELECT COUNT(DISTINCT o.user_id) k FROM orders o JOIN users u ON u.id=o.user_id WHERE u.role<>'admin' AND o.status<>'processing' AND o.status<>'failed' AND o.created_at BETWEEN ? AND ?",
            (pa, pb),
        )["k"]
        prev = {
            "revenue": ps_["revenue"],
            "profit": ps_["profit"],
            "after": ps_["profit"] - int(round(ps_["revenue"] * be(b_avg))),
            "orders": ps_["orders"],
            "buyers": pt,
            "margin": round(100.0 * ps_["profit"] / ps_["revenue"], 1) if ps_["revenue"] else 0.0,
        }
    ok_o = [o for o in orders if o["status"] not in ("processing", "failed")]
    buyers = {o["user_id"] for o in ok_o}
    before = (
        {
            r["user_id"]
            for r in db.q(
                "SELECT DISTINCT user_id FROM orders WHERE status NOT IN ('processing','failed') AND created_at<?",
                (lo,),
            )
        }
        if a > 0
        else set()
    )
    ret = {u for u in buyers if u in before}
    per_u: Dict[Any, list] = {}
    for o in ok_o:
        per_u.setdefault(o["user_id"], []).append(o)
    multi = {u for u, lst in per_u.items() if len(lst) >= 2}
    newu = db.one("SELECT COUNT(*) n FROM users WHERE role<>'admin' AND created_at BETWEEN ? AND ?", (lo, hi))["n"]
    allu = db.one(
        "SELECT COUNT(*) n, COALESCE(SUM(balance),0) s, SUM(CASE WHEN balance>0 THEN 1 ELSE 0 END) h, SUM(CASE WHEN blocked=1 THEN 1 ELSE 0 END) bl FROM users WHERE role<>'admin'"
    )
    rev = stt["revenue"]
    names = {o["user_id"]: o["username"] for o in ok_o}
    top_u = sorted(
        (
            {
                "username": names[uid],
                "rev": sum(o["total"] - o["refund"] for o in lst),
                "orders": len(lst),
            }
            for uid, lst in per_u.items()
        ),
        key=lambda r: -r["rev"],
    )[:5]
    cust = {
        "total": allu["n"],
        "buyers": len(buyers),
        "new": newu,
        "returning": len(ret),
        "repeat": len(multi),
        "repeat_rate": _pct(len(multi), len(buyers)),
        "arpu": int(rev / len(buyers)) if buyers else 0,
        "aov": int(rev / len(ok_o)) if ok_o else 0,
        "liability": int(allu["s"] or 0),
        "holders": int(allu["h"] or 0),
        "blocked": int(allu["bl"] or 0),
        "top": top_u,
        "top_share": _pct(sum(r["rev"] for r in top_u), rev),
    }
    cnt = {
        k: sum(1 for o in orders if o["status"] == k)
        for k in ("completed", "partial", "failed", "refunded", "processing")
    }
    stuck = [o for o in orders if o["status"] == "processing" and now - o["created_at"] > 1800]
    cl = db.q(
        "SELECT w.status, w.resolution, w.amount, w.kind FROM warranty_claims w WHERE w.created_at BETWEEN ? AND ?",
        (a if a > 0 else 0, b),
    )
    refund_amt = sum(int(o["refund"]) for o in orders if o["status"] != "processing")
    repl = [o for o in orders if o["channel"] == "warranty"]
    repl_cost = sum(int(o["cost_total"]) for o in repl)
    sup_cost = refund_amt + repl_cost
    prob = [o for o in orders if o["status"] in ("failed", "partial", "refunded") or o in stuck or o["refund"] > 0]
    prob.sort(key=lambda o: -o["created_at"])
    issues = {
        "counts": cnt,
        "stuck": len(stuck),
        "total": len(list(orders)),
        "ok_rate": _pct(cnt["completed"], len(orders) - cnt["processing"]),
        "fail_rate": _pct(cnt["failed"], len(orders) - cnt["processing"]),
        "refund": refund_amt,
        "refund_orders": sum(1 for o in orders if o["refund"] > 0),
        "claims": {k: sum(1 for c in cl if c["status"] == k) for k in ("pending", "working", "done", "rejected")},
        "repl_orders": len(repl),
        "repl_cost": repl_cost,
        "support_cost": sup_cost,
        "support_pct": _pct(sup_cost, rev + refund_amt) if rev + refund_amt else 0.0,
        "list": [
            {
                "code": o["code"],
                "user": o["username"],
                "product": o["product_name"],
                "status": "stuck" if o in stuck else o["status"],
                "amount": int(o["total"]),
                "refund": int(o["refund"]),
                "err": (o["error"] or "")[:80],
                "at": o["created_at"],
            }
            for o in prob[:40]
        ],
    }
    pr = part_rows(a, b)
    by: Dict[int, Dict[str, Any]] = {}
    for r in pr:
        x = by.setdefault(r["supplier_id"], {"rev": 0, "cost": 0, "orders": set(), "u": set()})
        x["rev"] += int(r["rev"] or 0)
        x["cost"] += int(r["cost"] or 0)
        x["orders"].add(r["order_id"])
        x["u"].add(r["user_id"])
    pend = {
        r["supplier_id"]: r["n"]
        for r in db.q(
            "SELECT op.supplier_id, COUNT(*) n FROM order_parts op WHERE op.status NOT IN ('ok','failed') AND op.created_at BETWEEN ? AND ? GROUP BY op.supplier_id",
            (a, b),
        )
    }
    ful = {
        r["supplier_id"]: r["t"]
        for r in db.q(
            "SELECT op.supplier_id, AVG(o.updated_at-o.created_at) t FROM order_parts op JOIN orders o ON o.id=op.order_id\n        WHERE op.status='ok' AND o.status<>'processing' AND o.created_at BETWEEN ? AND ? GROUP BY op.supplier_id",
            (a, b),
        )
    }
    refs = {}
    for r in db.q(
        "SELECT op.supplier_id, o.id, o.refund FROM order_parts op JOIN orders o ON o.id=op.order_id WHERE o.refund>0 AND o.created_at BETWEEN ? AND ? GROUP BY op.supplier_id, o.id",
        (a, b),
    ):
        refs[r["supplier_id"]] = refs.get(r["supplier_id"], 0) + int(r["refund"])
    tot_rev = sum(x["rev"] for x in by.values()) or 1
    tot_ord = len({r["order_id"] for r in pr}) or 1
    wal = supwallet.totals()
    kd = {r["id"]: r for r in db.q("SELECT id, kind, logo, warn_balance FROM suppliers")}
    for s_ in sups:
        x = by.get(s_["id"], {"rev": 0, "cost": 0, "orders": set(), "u": set()})
        s_.update(
            {
                "orders": len(x["orders"]),
                "rev": x["rev"],
                "cost": x["cost"],
                "profit": x["rev"] - x["cost"],
                "margin": round(100.0 * (x["rev"] - x["cost"]) / x["rev"], 1) if x["rev"] else 0.0,
                "share": round(100.0 * x["rev"] / tot_rev, 1),
                "pending": pend.get(s_["id"], 0),
                "ok_rate": round(100.0 - s_["fail_rate"], 1) if s_["parts"] else 0.0,
                "avg_sec": int(ful[s_["id"]]) if ful.get(s_["id"]) is not None else None,
                "refund": refs.get(s_["id"], 0),
                "buyers": len(x["u"]),
                "oshare": round(100.0 * len(x["orders"]) / tot_ord, 1),
                "kind": kd[s_["id"]]["kind"],
                "logo": kd[s_["id"]]["logo"],
                "wal": wal.get(s_["id"]) or {"nap": 0, "dung": 0, "back": 0, "khac": 0, "n": 0, "open": 0, "top_at": 0},
                "trust": guard.info(0, s_["id"], 0)["trust"],
            }
        )
    advice = _sup_advice(sups)
    tiers = db.get_section("wallet").get("tiers") or []
    weeks = [x for x in bk if x["bonus_pct"] is not None]
    bvals = [x["bonus_pct"] for x in weeks]
    n_below = sum(1 for p in prods if p["margin"] / 100.0 < be(b_avg))
    n_below_max = sum(1 for p in prods if p["margin"] / 100.0 < be(b_max))
    bonus = {
        "topup": top,
        "bonus": bon,
        "avg": round(b_avg * 100, 1),
        "max": round(b_max * 100, 1),
        "be_avg": round(be(b_avg) * 100, 1),
        "be_max": round(be(b_max) * 100, 1),
        "cost_pct": _pct(bon, rev) if rev else 0.0,
        "min": min(bvals) if bvals else None,
        "maxseen": max(bvals) if bvals else None,
        "below_avg": n_below,
        "below_max": n_below_max,
        "n": len(prods),
        "tiers": [{"min": t.get("min"), "pct": t.get("pct")} for t in tiers],
        "topup_n": db.one(
            "SELECT COUNT(*) n FROM wallet_tx w JOIN users u ON u.id=w.user_id WHERE u.role<>'admin' AND w.kind='topup' AND w.created_at BETWEEN ? AND ?",
            (a, b),
        )["n"],
        "after_profit": stt["profit"] - int(round(rev * be(b_avg))),
    }
    f = 1 + max(0.0, min(100.0, float(up))) / 100.0
    sim_tot = 0
    for p in prods:
        np_ = pricing.round_step(p["price"] * f, "up", step) if step else int(p["price"] * f)
        m2 = (np_ - p["cost"]) / np_ if np_ else 0
        p["np"] = np_
        p["nreal"] = round((m2 - be(b_avg)) * 100, 1)
        p["gain"] = int((np_ - p["price"]) * p["sold"])
        p["share"] = round(100.0 * p["profit"] / stt["profit"], 1) if stt["profit"] > 0 else 0.0
        sim_tot += p["gain"]
    price = {
        "up": float(up),
        "gain": sim_tot,
        "after": stt["profit"] + sim_tot,
        "target": round((mm + be(b_avg)) * 100, 1),
        "step": step,
    }
    stockout = [p["name"] for p in prods if p["enabled"] and p.get("avail") is not None and (p["avail"] <= 0)]
    if issues["stuck"]:
        tips.insert(
            0,
            {
                "lv": "bad",
                "view": "issue",
                "f": "stuck",
                "t": "Đơn treo quá 30 phút",
                "s": f"{issues['stuck']} đơn đang xử lý lâu",
            },
        )
    hold = db.one("SELECT COUNT(*) n, COALESCE(SUM(hold_need),0) m FROM orders WHERE status='processing' AND hold_until>0")
    if hold["n"]:
        tips.insert(0, {"lv": "bad", "view": "issue", "f": "stuck", "t": "Khách đang chờ nạp ví nguồn", "s": f"{hold['n']} đơn, cần nạp thêm {fmt(hold['m'])}"})
    if stockout:
        tips.append(
            {
                "lv": "warn",
                "view": "prod",
                "f": "out",
                "t": "Hết hàng",
                "s": ", ".join(stockout[:2]) + ("..." if len(stockout) > 2 else ""),
            }
        )
    if issues["fail_rate"] >= 5:
        tips.append(
            {
                "lv": "warn",
                "view": "issue",
                "f": "failed",
                "t": "Tỷ lệ đơn lỗi cao",
                "s": f"{issues['fail_rate']}% đơn thất bại trong kỳ",
            }
        )
    tips.sort(key=lambda t: 0 if t["lv"] == "bad" else 1)
    del tips[20:]
    return {
        "advice": advice,
        "trend": {"unit": ulab, "rows": bk, "prev": prev, "prev_rows": prev_rows},
        "cust": cust,
        "issues": issues,
        "bonusx": bonus,
        "price": price,
        "stockout": stockout,
        "kpi2": {
            "orders": stt["orders"],
            "fail": stt["fail"],
            "aov": cust["aov"],
            "buyers": len(buyers),
            "refund": refund_amt,
            "support_pct": issues["support_pct"],
        },
    }
