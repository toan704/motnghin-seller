"""Đường biến động nhỏ cạnh từng sản phẩm, khách, nguồn và biểu đồ ở trang chi tiết Kinh doanh (D-167)."""
from typing import Any, Dict, List, Tuple

from app.core import database as db

DONE = "o.status NOT IN ('processing','failed')"
#  loại: (cột khóa, bảng và điều kiện, cột thời gian, giá trị vẽ đường nhỏ)
SRC = {
    "prod": ("o.product_id", f"FROM orders o JOIN users u ON u.id=o.user_id WHERE u.role<>'admin' AND {DONE}", "o.created_at", "o.total-o.refund-o.cost_total"),
    "user": ("o.user_id", f"FROM orders o JOIN users u ON u.id=o.user_id WHERE u.role<>'admin' AND {DONE}", "o.created_at", "o.total-o.refund"),
    "sup": ("op.supplier_id", "FROM order_parts op JOIN orders o ON o.id=op.order_id WHERE op.status='ok'", "op.created_at", "op.qty*op.unit_cost"),
}


def _span(a: int, b: int) -> Tuple[int, int]:
    first = (db.one("SELECT MIN(created_at) m FROM orders") or {}).get("m") or db.now()
    lo = a if a > 0 else first
    return lo, max(lo + 3600, min(b, db.now() + 1))


def sparks(a: int, b: int, n: int = 16) -> Dict[str, Dict[int, Dict[str, Any]]]:
    """n điểm đều nhau trong kỳ cho mọi mục (p), kèm tổng kỳ liền trước (b). Mỗi loại một câu truy vấn gộp sẵn."""
    lo, hi = _span(a, b)
    w = max(1, (hi - lo + n) // n)
    out: Dict[str, Dict[int, Dict[str, Any]]] = {}
    for kind, (key, src, at, val) in SRC.items():
        m: Dict[int, Dict[str, Any]] = {}
        for r in db.q(f"SELECT {key} k, ({at}-?)/? i, SUM({val}) v {src} AND {at} BETWEEN ? AND ? GROUP BY k, i", (lo, w, lo, hi)):
            m.setdefault(r["k"], {"p": [0] * n, "b": 0})["p"][max(0, min(n - 1, int(r["i"])))] += int(r["v"] or 0)
        if a > 0:
            for r in db.q(f"SELECT {key} k, SUM({val}) v {src} AND {at} BETWEEN ? AND ? GROUP BY k", (max(0, a - (b - a)), a - 1)):
                if r["k"] in m:
                    m[r["k"]]["b"] = int(r["v"] or 0)
        out[kind] = m
    return out


def detail(kind: str, i: int, a: int, b: int) -> Dict[str, Any]:
    """Chuỗi thời gian của một mục: doanh thu, lợi nhuận, số bán theo từng mốc."""
    lo, hi = _span(a, b)
    days = max(1.0, (hi - lo) / 86400.0)
    unit, name = (3600, "hour") if days <= 2 else (86400, "day") if days <= 62 else (7 * 86400, "week") if days <= 400 else (30 * 86400, "month")
    n = int((hi - lo - 1) // unit) + 1
    rows: List[Dict[str, Any]] = [{"t": hi - (n - 1 - k) * unit, "rev": 0, "profit": 0, "qty": 0} for k in range(n)]
    key, src, at, _ = SRC[kind]
    rev, cost, qty = ("op.qty*1.0*(o.total-o.refund)/MAX(1,(SELECT SUM(x.qty) FROM order_parts x WHERE x.order_id=o.id AND x.status='ok'))", "op.qty*op.unit_cost", "op.qty") if kind == "sup" else ("o.total-o.refund", "o.cost_total", "o.delivered")
    for r in db.q(f"SELECT (?-{at})/? i, SUM({rev}) rev, SUM({cost}) cost, SUM({qty}) qty {src} AND {key}=? AND {at} BETWEEN ? AND ? GROUP BY i", (hi, unit, i, lo, hi)):
        x = rows[max(0, min(n - 1, n - 1 - int(r["i"])))]
        x["rev"] += int(r["rev"] or 0)
        x["profit"] += int((r["rev"] or 0) - (r["cost"] or 0))
        x["qty"] += int(r["qty"] or 0)
    return {"unit": name, "rows": rows}
