import math
from typing import Any, Dict, Optional


def round_step(value: float, mode: str, step: int) -> int:
    step = max(1, int(step or 1))
    q = value / step
    if mode == "down":
        r = math.floor(q + 1e-09)
    elif mode == "nearest":
        r = math.floor(q + 0.5)
    elif mode == "nine":
        tail = step // 10
        return int(math.ceil((value + tail) / step - 1e-09) * step - tail)
    else:
        r = math.ceil(q - 1e-09)
    return int(r * step)


def calc(cost: int, pct: float, mode: str, step: int, min_profit: int) -> Dict[str, Any]:
    raw = cost * (1 + float(pct) / 100.0)
    price = round_step(raw, mode, step)
    floored = False
    if price - cost < min_profit:
        price = round_step(cost + min_profit, "up" if mode != "nine" else "nine", step)
        floored = True
    return {"raw": round(raw), "price": int(price), "floored": floored}


KINDS = ("pct", "tier", "add")


def _f(v: Any, lo: float, hi: float, d: float = 0) -> float:
    try:
        x = float(v)
        if x != x:
            raise ValueError
    except (TypeError, ValueError):
        x = d
    return max(lo, min(hi, x))


def clean_rule(r: Dict[str, Any], rid: str = "") -> Dict[str, Any]:
    """Một quy tắc giá: lãi theo %, theo khoảng giá nhập hoặc cộng tiền; kèm lãi tối thiểu và danh mục áp dụng."""
    seen: Dict[int, float] = {}
    for t in (r.get("tiers") if isinstance(r.get("tiers"), list) else [])[:12]:
        if isinstance(t, dict) and t.get("pct") not in (None, ""):
            seen.setdefault(int(_f(t.get("from"), 0, 10**9)), round(_f(t.get("pct"), 0, 1000), 2))
    cats = r.get("cats") if isinstance(r.get("cats"), list) else []
    return {
        "id": rid or str(r.get("id") or "")[:16],
        "name": str(r.get("name") or "").strip()[:60],
        "kind": r.get("kind") if r.get("kind") in KINDS else "pct",
        "pct": round(_f(r.get("pct"), 0, 1000, 40), 2),
        "tiers": [{"from": k, "pct": seen[k]} for k in sorted(seen)],
        "add": int(_f(r.get("add"), 0, 10**9)),
        "min_profit": int(_f(r.get("min_profit"), 0, 10**9)),
        "cats": list(dict.fromkeys(str(c)[:60] for c in cats if c))[:40],
    }


def base_rule(p: Dict[str, Any]) -> Dict[str, Any]:
    return clean_rule({"kind": p.get("base_kind"), "pct": p.get("retail_pct", 40), "tiers": p.get("base_tiers"), "add": p.get("base_add"), "min_profit": p.get("min_profit", 0), "name": "Quy tắc chung"})


def rule_for(product: Dict[str, Any], p: Dict[str, Any]) -> Dict[str, Any]:
    """Cụ thể nhất thắng: quy tắc gán cho sản phẩm, rồi quy tắc của danh mục, rồi quy tắc chung."""
    rules = p.get("rules") or []
    rid, cat = product.get("price_rule") or "", product.get("category") or ""
    hit = next((r for r in rules if rid and r["id"] == rid), None) or next((r for r in rules if cat and cat in r.get("cats", [])), None)
    if hit:
        return hit
    base = base_rule(p)
    v = (p.get("cats") or {}).get(cat)
    return {**base, "kind": "pct", "pct": float(v)} if v not in (None, "") else base


def apply_rule(cost: int, rule: Dict[str, Any], mode: str, step: int) -> int:
    pct = rule["pct"]
    if rule["kind"] == "add":
        price = round_step(int(cost) + int(rule["add"]), mode, step)
        if price - cost < rule["min_profit"]:
            return round_step(cost + rule["min_profit"], "up" if mode != "nine" else "nine", step)
        return price
    if rule["kind"] == "tier" and rule["tiers"]:
        pct = next((t["pct"] for t in reversed(rule["tiers"]) if cost >= t["from"]), rule["tiers"][0]["pct"])
    return calc(cost, pct, mode, step, rule["min_profit"])["price"]


def rule_pct(product: Dict[str, Any], p: Dict[str, Any], who: str) -> float:
    if who == "agent":
        return float(p.get("agent_pct", 20))
    cats = p.get("cats") or {}
    v = cats.get(product.get("category") or "")
    if v not in (None, ""):
        return float(v)
    return float(p.get("retail_pct", 40))


def price_for(product: Dict[str, Any], cost: Optional[int], p: Dict[str, Any], who: str) -> Optional[int]:
    mode = product.get(f"{who}_mode") or "rule"
    if mode == "fixed" and product.get(f"{who}_fixed"):
        return int(product[f"{who}_fixed"])
    if cost is None or int(cost) <= 0:
        return None
    if who == "retail" and not (mode == "pct" and product.get("retail_pct") is not None):
        return apply_rule(int(cost), rule_for(product, p), p.get("mode", "up"), int(p.get("step", 1000)))
    pct = (
        float(product.get(f"{who}_pct"))
        if mode == "pct" and product.get(f"{who}_pct") is not None
        else rule_pct(product, p, who)
    )
    minp = int(p.get("agent_min_profit" if who == "agent" else "min_profit", 0))
    price = calc(int(cost), pct, p.get("mode", "up"), int(p.get("step", 1000)), minp)["price"]
    if who == "agent":
        retail = price_for(product, cost, p, "retail")
        if retail is not None and price > retail:
            price = retail
    return price
