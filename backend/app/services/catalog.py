import asyncio
import json
import re
import zlib
from typing import Any, Dict, List, Optional

from app.core import database as db
from app.core.text import BRANDS, strip_accents
from app.services import guard, pricing


def pretty_title(t: str) -> str:
    out = []
    for w in re.split("\\s+", t.strip()):
        u = strip_accents(w).upper()
        m = re.fullmatch("(\\d+)(D|M|Y|TH|T)", u)
        if m:
            out.append(
                m.group(1) + " " + {"D": "ngày", "M": "tháng", "TH": "tháng", "T": "tháng", "Y": "năm"}[m.group(2)]
            )
        elif u in ("THANG",):
            out.append("tháng")
        elif u in ("NGAY",):
            out.append("ngày")
        elif u in ("NAM",):
            out.append("năm")
        elif "/" in w:
            out.append("/".join(BRANDS.get(strip_accents(x).upper(), x.capitalize()) for x in w.split("/")))
        else:
            out.append(BRANDS.get(u, w if not w.isupper() else w.capitalize()))
    return " ".join(out)


def merge_key(name: str) -> str:
    return re.sub("[^a-z0-9]", "", strip_accents(name).lower())


_LEAD = {"link", "join", "code", "key", "acc", "nick"}  # chữ đứng trước tên ứng dụng: "Link Join Canva Pro" thuộc Canva


def guess_category(name: str) -> str:
    """Danh mục = tên ứng dụng (CapCut, Gemini, Canva...): từ đầu tiên của tên sản phẩm."""
    ws = [w for w in re.split(r"[\s|–-]+", pretty_title(re.sub(r"^\s*\[[^\]]*\]\s*", "", name)).strip()) if w]
    i = next((k for k, w in enumerate(ws) if strip_accents(w).lower() not in _LEAD), 0)
    return (ws[i] if ws else "")[:40] or "Khác"


def brand_list(only_enabled: bool = False) -> List[str]:
    """Danh sách danh mục lấy từ sản phẩm thật, nhiều sản phẩm trước."""
    where = " WHERE enabled=1 AND sku NOT LIKE 'THU-%'" if only_enabled else ""
    rows = db.q(f"SELECT category, COUNT(*) n FROM products{where} GROUP BY category ORDER BY n DESC, category")
    return [r["category"] for r in rows if r["category"]]


def tidy_products() -> Dict[str, int]:
    """Đưa danh mục về tên ứng dụng và xóa sản phẩm rác (tắt, không còn nguồn, chưa từng bán)."""
    fixed = 0
    for p in db.q("SELECT id, name, category FROM products"):
        c = guess_category(p["name"])
        if c != p["category"]:
            db.ex("UPDATE products SET category=? WHERE id=?", (c, p["id"]))
            fixed += 1
    junk = db.q(
        "SELECT id FROM products WHERE enabled=0 AND sold=0 AND id NOT IN (SELECT product_id FROM product_sources) "
        "AND id NOT IN (SELECT product_id FROM orders)"
    )
    for j in junk:
        db.ex("DELETE FROM products WHERE id=?", (j["id"],))
    return {"recategorized": fixed, "removed": len(junk)}


def sources() -> Dict[int, List[Dict[str, Any]]]:
    rows = db.q(
        "SELECT ps.id AS ps_id, ps.product_id, ps.item_id, ps.priority, ps.enabled,\n        si.code, si.ext_id, si.need, si.title, si.cost, si.prev_cost, si.cost_changed_at, si.stock, si.present,\n        si.supplier_id, s.name AS sup_name, s.kind AS sup_kind, s.enabled AS sup_enabled, s.status AS sup_status,\n        s.priority AS sup_priority, s.balance AS sup_balance, p.max_cost AS max_cost\n        FROM product_sources ps LEFT JOIN products p ON p.id=ps.product_id JOIN supplier_items si ON si.id=ps.item_id JOIN suppliers s ON s.id=si.supplier_id"
    )
    guard.apply(rows)
    out: Dict[int, List[Dict[str, Any]]] = {}
    for r in rows:
        r["usable"] = bool(r["enabled"] and r["present"] and r["sup_enabled"] and not r["block"])
        out.setdefault(r["product_id"], []).append(r)
    return out


ROUTES = {"order": "priority", "cheap": "cheapest", "trust": "trusted"}


def route(srcs: List[Dict[str, Any]], routing: str) -> List[Dict[str, Any]]:
    usable = [s for s in srcs if s["usable"]]
    if routing == "trusted":
        return sorted(usable, key=guard.trust_key)
    if routing == "cheapest":

        def key(s):
            return (s["sup_status"] == "err", s["cost"], s["priority"], s["sup_priority"])
    else:

        def key(s):
            return (s["sup_status"] == "err", s["priority"], s["sup_kind"] != "local", s["sup_priority"], s["cost"])  # cùng thứ tự thì dùng hàng đã có sẵn trước

    return sorted(usable, key=key)


def catalog(pid: Optional[int] = None) -> List[Dict[str, Any]]:
    p = db.get_section("pricing")
    srcmap = sources()
    rows = db.q(
        "SELECT * FROM products WHERE status!='archived'" + (" AND id=?" if pid else "") + " ORDER BY sort, name",
        (pid,) if pid else (),
    )
    t = db.now()
    pm = db.get_section("promo")
    pm_on = bool(pm.get("on")) and float(pm.get("pct") or 0) > 0 and (not pm.get("ends_at") or int(pm["ends_at"]) > t)
    out = []
    for r in rows:
        srcs = srcmap.get(r["id"], [])
        order = route(srcs, ROUTES.get(r.get("route") or "", p.get("routing", "priority")))
        stock = sum(max(0, s["stock"]) for s in order)
        r["avail_raw"] = order
        r["need"] = 1 if any(s["need"] for s in order) else 0
        if r["need"]:
            r["max_qty"] = 1  # hàng kích hoạt theo email: mỗi đơn một email
        first = next((s for s in order if s["stock"] > 0), order[0] if order else None)
        cost = first["cost"] if first else None
        r["sources"] = sorted(srcs, key=lambda s: (s["priority"], s["sup_priority"]))
        r["stock"] = stock
        r["cost"] = cost
        r["gone"] = not any(s["present"] for s in srcs)
        r["paused"] = bool(srcs) and not any(s["sup_enabled"] for s in srcs)  # mọi nguồn đều đang tạm dừng: ẩn với khách, ẩn khỏi danh sách (D-299)
        r["cost_delta"] = 0
        if (
            first
            and first["prev_cost"]
            and (first["prev_cost"] != first["cost"])
            and (t - (first["cost_changed_at"] or 0) < 86400)
        ):
            r["cost_delta"] = first["cost"] - first["prev_cost"]
        r["retail_price"] = pricing.price_for(r, cost, p, "retail")
        r["retail_original"] = 0
        if pm_on and r["retail_price"] and (not pm.get("cat") or pm["cat"] == r.get("category")):
            step = int(p.get("step", 1000) or 1000)
            disc = pricing.round_step(r["retail_price"] * (1 - float(pm["pct"]) / 100.0), "nearest", step)
            if cost is not None:
                disc = max(disc, pricing.round_step(cost + 1, "up", step))
            if 0 < disc < r["retail_price"]:
                r["retail_original"] = r["retail_price"]
                r["retail_price"] = disc
        r["avail"] = _affordable(order, r["retail_price"])
        r["reach"] = _affordable(order, r["retail_price"], True)  # số mua được nếu ví nguồn đủ tiền
        r["avail_raw_items"] = r.pop("avail_raw", [])
        r["agent_price"] = r.get("retail_price")
        r["low_margin"] = bool(
            cost is not None
            and r["retail_price"] is not None
            and (r["retail_price"] - cost < pricing.rule_for(r, p)["min_profit"])
        )
        out.append(r)
    return out


def _affordable(order: List[Dict[str, Any]], price: Optional[int], rich: bool = False) -> int:
    left: Dict[int, int] = {}
    total = 0
    for s in order:
        if s["stock"] <= 0 or s["sup_status"] == "err":
            continue
        if price is not None and s["cost"] >= price:
            continue
        sid = s["supplier_id"]
        if sid not in left:
            left[sid] = int(s.get("sup_balance") or 0) if not rich and s["sup_status"] != "new" and s.get("sup_kind") != "local" else 10**12
        k = min(s["stock"], left[sid] // max(1, s["cost"]))
        if k > 0:
            left[sid] -= k * s["cost"]
            total += k
    return total


TRIAL_SKU = "THU-"


def trial_user(u: Optional[Dict[str, Any]]) -> bool:
    """Tài khoản thử: tên đăng nhập thu_..., không phải email. Khách thật đăng ký bằng email nên không bao giờ trùng."""
    return bool(u and str(u["username"]).startswith("thu_") and "@" not in u["username"])


def can_see(p: Dict[str, Any], u: Optional[Dict[str, Any]]) -> bool:
    """Hàng thử chỉ hiện với quản trị và tài khoản thử; khách thật không thấy, không mua được."""
    return not str(p["sku"]).startswith(TRIAL_SKU) or bool(u and (u.get("role") == "admin" or trial_user(u)))


def sellable(r: Dict[str, Any]) -> bool:
    if r["status"] != "active" or not r["enabled"] or r["gone"] or r["paused"] or (r["retail_price"] is None):
        return False
    pr = db.get_section("pricing")
    if r["cost"] is not None and r["retail_price"] <= r["cost"]:
        return False
    return not (pr.get("on_cost_up") == "hide" and r["low_margin"])


def listed(r: Dict[str, Any]) -> bool:
    """Bật là khách thấy, kể cả khi chưa có nguồn hay đang hết hàng (D-260); riêng hàng mà mọi nguồn đều tạm dừng thì ẩn (D-299). Mua được hay không thì hỏi `sellable`."""
    return r["status"] == "active" and bool(r["enabled"]) and not r["paused"]


def badges(raw: Any) -> List[Dict[str, str]]:
    try:
        arr = json.loads(raw) if isinstance(raw, str) else raw or []
    except Exception:
        return []
    out = []
    for b in arr[:14] if isinstance(arr, list) else []:
        if isinstance(b, dict) and str(b.get("t", "")).strip():
            out.append({"t": str(b["t"]).strip()[:40], "i": str(b.get("i", ""))[:30], "c": str(b.get("c", ""))[:9]})
    return out


def show_mode(r: Dict[str, Any]) -> str:
    """Số lượng khách thấy, đặt riêng từng sản phẩm (D-214). Để trống thì theo cách cũ của cả cửa hàng."""
    if r.get("show_mode") in ("wallet", "exact"):
        return r["show_mode"]
    ops = db.get_section("ops")
    return "exact" if ops.get("short") == "wait" or ops.get("show") == "exact" else "wallet"


def _shown(r: Dict[str, Any]) -> int:
    if show_mode(r) == "wallet":
        return min(r["stock"], r["avail"])
    wait = db.get_section("ops").get("short") == "wait"  # đơn chờ nạp ví nguồn thì khách vẫn đặt được đủ số nguồn đang có
    return min(r["stock"], r["reach"]) if wait else r["stock"]


_HOUR_W = [1, 1, 1, 1, 1, 2, 3, 5, 6, 6, 6, 6, 7, 6, 6, 6, 6, 7, 8, 9, 10, 10, 8, 4]
TZ = 7 * 3600


def _rnd(pid: int, day: int, salt: str = "") -> float:
    return zlib.crc32(f"{pid}:{day}:{salt}".encode()) % 10000 / 10000.0


def _daily(r: Dict[str, Any], day: int) -> int:
    lo, hi = (int(r.get("sold_min") or 0), int(r.get("sold_max") or 0))
    if hi < lo:
        lo, hi = (hi, lo)
    v = lo + (hi - lo) * _rnd(r["id"], day)
    rhythm = r.get("sold_rhythm") or "even"
    if rhythm == "weekend":
        v *= 1.35 if (day + 3) % 7 in (5, 6) else 0.9
    elif rhythm == "burst":
        v *= 2.4 if _rnd(r["id"], day, "b") < 0.15 else 0.75
    return max(0, int(round(v)))


def sold_sim(r: Dict[str, Any], now: Optional[int] = None) -> int:
    now = int(now or db.now())
    if (r.get("sold_mode") or "real") != "sim":
        return 0
    start = int(r.get("sold_start") or now)
    d0, d1 = ((start + TZ) // 86400, (now + TZ) // 86400)
    total = int(r.get("sold_base") or 0) + sum(_daily(r, d) for d in range(d0, min(d1, d0 + 3650)))
    if d1 >= d0:
        sec = (now + TZ) % 86400
        h = sec // 3600
        frac = (sum(_HOUR_W[:h]) + _HOUR_W[h] * (sec % 3600 / 3600)) / sum(_HOUR_W)
        total += int(_daily(r, d1) * frac)
    return total


def sold_show(r: Dict[str, Any], now: Optional[int] = None) -> int:
    return int(r.get("sold") or 0) + sold_sim(r, now)


def public_product(r: Dict[str, Any]) -> Dict[str, Any]:
    ok = sellable(r)
    price = r["retail_price"] if ok else None
    return {
        "soon": 0 if ok else 1,  # đang bật nhưng chưa bán được: khách thấy chữ Sắp có, không thấy giá
        "id": r["id"],
        "sku": r["sku"],
        "name": r["name"],
        "category": r["category"],
        "description": r["description"],
        "image": r.get("image") or "",
        "badges": badges(r.get("badges")),
        "accent": r.get("accent") or "",
        "icon": r.get("icon") or "",
        "price": price,
        "orig": (r.get("retail_original") or 0) if ok else 0,
        "retail_price": price,
        "stock": min(_shown(r), 999) if ok else 0,
        "max_qty": r["max_qty"],
        "need": r.get("need") or 0,
        "warranty_days": r["warranty_days"],
        "sold": int(r.get("sold") or 0),  # chỉ đếm đơn thật (D-056, D-246)
    }


sync_locks: Dict[int, asyncio.Lock] = {}
