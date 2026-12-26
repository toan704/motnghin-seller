"""Chấm uy tín từng mặt hàng nguồn và giới hạn an toàn khi mua. Số liệu lấy từ đơn thật 30 ngày.

Uy tín = tỉ lệ giao đủ trừ tỉ lệ bảo hành. Mặt hàng chưa đủ đơn thì dùng số của cả nguồn; nguồn cũng chưa đủ thì chưa xếp hạng.
Cờ: cap (vượt giá nhập cao nhất chủ shop đặt, luôn chặn), jump (giá nhập vọt so với 7 ngày), fail (giao lỗi nhiều), war (bảo hành nhiều).
jump, fail, war chỉ chặn mua khi risk.src_act = "skip"; để "warn" thì chỉ báo."""
import time
from typing import Any, Dict, List, Optional, Set, Tuple

from app.core import database as db
from app.core.text import fmt, strip_accents

DAY = 86400
TTL = 20.0
SOFT = ("jump", "fail", "war")
WHY = {"cap": "vượt giá nhập cao nhất", "jump": "giá nhập tăng vọt", "fail": "giao lỗi nhiều", "war": "bảo hành nhiều"}
_cache: Dict[str, Any] = {"at": 0.0, "data": None}
_seen: Dict[str, Optional[Set[Tuple[int, int, str]]]] = {"block": None, "empty": None}


def reset() -> None:
    _cache.update(at=0.0, data=None)
    _seen.update(block=None, empty=None)


def cfg() -> Dict[str, Any]:
    d, r = db.DEFAULT_SETTINGS["risk"], db.get_section("risk")
    return {k: r.get(k, d[k]) for k in ("src_act", "src_jump", "src_fail", "sup_rate", "src_min", "cost_fast_n", "cost_fast_hours")}


def _wallet_error(msg: str) -> bool:
    m = strip_accents(msg or "").lower()
    return any(k in m for k in ("so du", "het tien", "khong du tien", "balance"))


def _prices(cost_rows: List[Dict[str, Any]], now: int) -> Dict[int, Dict[str, Any]]:
    by: Dict[int, List[Dict[str, Any]]] = {}
    for r in cost_rows:
        by.setdefault(r["item_id"], []).append(r)
    out = {}
    for iid, rows in by.items():
        at, area = now - 7 * DAY, 0.0
        for r in rows:
            if r["at"] > at:
                area += (r["at"] - at) * r["old_cost"]
                at = r["at"]
        area += (now - at) * rows[-1]["new_cost"]
        vals = [rows[0]["old_cost"]] + [r["new_cost"] for r in rows]
        out[iid] = {"avg7": area / (7 * DAY), "lo": min(vals), "hi": max(vals), "h": vals[-12:], "ats": [r["at"] for r in rows]}
    return out


def _load() -> Dict[str, Any]:
    now = db.now()
    since = now - 30 * DAY
    items: Dict[int, List[float]] = {}
    sups: Dict[int, List[float]] = {}

    def add(iid: int, sid: int, k: int, v: float) -> None:
        for box, key in ((items, iid), (sups, sid)):
            box.setdefault(key, [0, 0, 0, 0])[k] += v

    for r in db.q("SELECT item_id, supplier_id, status, qty, error FROM order_parts WHERE created_at>=? AND status IN ('ok','failed')", (since,)):
        if r["status"] == "ok":
            add(r["item_id"], r["supplier_id"], 0, 1)
            add(r["item_id"], r["supplier_id"], 2, r["qty"])
        elif not _wallet_error(r["error"]):
            add(r["item_id"], r["supplier_id"], 1, 1)
    for r in db.q(
        "SELECT op.item_id, op.supplier_id, w.qty*1.0*op.qty/(SELECT SUM(q.qty) FROM order_parts q WHERE q.order_id=op.order_id AND q.status='ok') u "
        "FROM warranty_claims w JOIN order_parts op ON op.order_id=w.order_id AND op.status='ok' "
        "WHERE w.created_at>=? AND w.status NOT IN ('rejected','cancelled')",
        (since,),
    ):
        add(r["item_id"], r["supplier_id"], 3, r["u"] or 0)
    costs = _prices(db.q("SELECT item_id, old_cost, new_cost, at FROM cost_log WHERE at>=? ORDER BY id", (since,)), now)
    return {"items": items, "sups": sups, "costs": costs}


def stats() -> Dict[str, Any]:
    if _cache["data"] is None or time.time() - _cache["at"] > TTL:
        _cache.update(at=time.time(), data=_load())
    return _cache["data"]


def info(iid: int, sid: int, cost: int, c: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Số liệu để hiển thị và chọn nguồn của một mặt hàng."""
    c, d = c or cfg(), stats()
    it, sp = d["items"].get(iid, [0, 0, 0, 0]), d["sups"].get(sid, [0, 0, 0, 0])
    need = int(c["src_min"])
    own = it[0] + it[1] >= need
    b = it if own else sp
    n = int(b[0] + b[1])
    ok = round(100.0 * b[0] / n, 1) if n else None
    war = round(min(100.0, 100.0 * b[3] / b[2]), 1) if b[2] else None
    ranked = n >= need
    pr = d["costs"].get(iid)
    fast = sum(1 for a in pr["ats"] if a >= db.now() - int(c["cost_fast_hours"]) * 3600) if pr else 0
    fl = []
    if pr and pr["avg7"] > 0 and cost > pr["avg7"] * (1 + float(c["src_jump"]) / 100):
        fl.append("jump")
    if ranked and ok is not None and 100 - ok >= float(c["src_fail"]):
        fl.append("fail")
    if ranked and war is not None and war >= float(c["sup_rate"]):
        fl.append("war")
    return {
        "n": n, "own": int(own), "ok": ok, "war": war, "trust": int(round(max(0.0, ok - (war or 0)))) if ranked and ok is not None else None,
        "lo": min(pr["lo"], cost) if pr else cost, "hi": max(pr["hi"], cost) if pr else cost, "h": pr["h"] if pr else [],
        "fast": fast if fast >= int(c["cost_fast_n"]) else 0, "fl": fl,
    }


def apply(rows: List[Dict[str, Any]]) -> None:
    """Gắn uy tín và lý do chặn vào các dòng nguồn (dùng chung cho màn hình và lúc mua thật)."""
    c = cfg()
    for r in rows:
        g = info(r["item_id"], r["supplier_id"], r["cost"], c)
        cap = int(r.get("max_cost") or 0)
        hard = ["cap"] if cap and r["cost"] > cap else []
        g["fl"] = hard + g["fl"]
        r["guard"], r["trust"] = g, g["trust"]
        r["block"] = hard[0] if hard else (g["fl"][0] if g["fl"] and c["src_act"] == "skip" else "")


def trust_key(s: Dict[str, Any]):
    t = s.get("trust")
    return (s["sup_status"] == "err", t is None, -(t or 0), s["priority"], s["sup_priority"], s["cost"])


def watch() -> int:
    """Báo khi một nguồn vừa bị chặn, hoặc sản phẩm đang bán vừa hết nguồn mua được. Lần chạy đầu chỉ ghi nhớ, không báo."""
    from app.services.catalog import catalog
    from app.services.notify import notify

    _cache["data"] = None
    block, empty, msgs = set(), set(), []
    skip = cfg()["src_act"] == "skip"
    for p in catalog():
        if not p["enabled"] or not p["sources"]:
            continue
        price = p["retail_price"]
        good = [s for s in p["avail_raw_items"] if s["stock"] > 0 and s["sup_status"] != "err" and (price is None or s["cost"] < price)]
        for s in p["sources"]:
            for f in s["guard"]["fl"]:
                if not s["enabled"] or not s["sup_enabled"]:
                    continue
                k = (p["id"], s["item_id"], f)
                block.add(k)
                if _seen["block"] is not None and k not in _seen["block"]:
                    if s["block"]:
                        nxt = f"Đang mua từ {good[0]['sup_name']}, giá nhập {fmt(good[0]['cost'])}." if good else "Không còn nguồn nào mua được."
                    elif skip or f == "jump":
                        continue
                    else:
                        nxt = "Hệ thống chỉ báo, vẫn mua từ nguồn này."
                    msgs.append(("risk", f"<b>{'Đã chặn nguồn' if s['block'] else 'Nguồn rủi ro'}</b>\n{p['name']}: {s['sup_name']} {WHY[f]}\n{nxt}", f"gb{k}"))
        if not good:
            k = (p["id"], 0, "empty")
            empty.add(k)
            if _seen["empty"] is not None and k not in _seen["empty"] and not p["paused"]:
                msgs.append(("short", f"<b>Hết nguồn mua được</b>\n{p['name']} đang bán nhưng không nguồn nào còn hàng và có lãi.", f"ge{p['id']}"))
    _seen.update(block=block, empty=empty)
    for ev, text, key in msgs[:8]:
        notify(ev, text, cooldown=3600, key=key)
    return len(msgs)
