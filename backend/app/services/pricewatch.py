"""Giám sát giá nhập: báo quản trị khi nguồn đổi giá mạnh, đổi giá dồn dập hoặc giảm sâu (cơ hội đẩy hàng)."""
from typing import Any, Dict, List, Tuple

from app.core import database as db
from app.core.text import fmt
from app.services.notify import notify

DEFAULTS = {"cost_watch": True, "cost_alert_pct": 10, "cost_fast_n": 3, "cost_fast_hours": 24, "cost_drop_pct": 25}


def cfg() -> Dict[str, Any]:
    r = db.get_section("risk")
    return {k: r.get(k, v) for k, v in DEFAULTS.items()}


def report(sup: Dict[str, Any], moves: List[Tuple[str, int, int, int]]) -> None:
    c = cfg()
    if not c["cost_watch"]:
        return
    now = db.now()
    sent = 0
    for title, old, new, item_id in moves:
        if old <= 0 or sent >= 8:
            continue
        pct = (new - old) * 100.0 / old
        recent = (
            db.one(
                "SELECT COUNT(*) n FROM cost_log WHERE item_id=? AND at>=?",
                (item_id, now - int(c["cost_fast_hours"]) * 3600),
            )
            or {"n": 0}
        )["n"]
        key = f"pw{item_id}"  # mỗi mặt hàng tối đa một tin một lượt: việc nặng nhất được báo
        head = f"{sup['name']}: {title}\n{fmt(old)} sang {fmt(new)} ({pct:+.0f}%)"
        if pct <= -float(c["cost_drop_pct"]):
            notify("cost", f"<b>Giá nhập giảm sâu</b>\n{head}\nNên đẩy hàng này: hạ giá bán, đưa lên khuyến mãi, báo khách chờ hàng.", cooldown=1800, key=key + "d")
            sent += 1
        elif abs(pct) >= float(c["cost_alert_pct"]):
            tip = "Kiểm tra biên lãi, cân nhắc nâng giá bán." if pct > 0 else "Có thể hạ giá bán để cạnh tranh."
            notify("cost", f"<b>Giá nhập {'tăng' if pct > 0 else 'giảm'} mạnh</b>\n{head}\n{tip}", cooldown=1800, key=key + "m")
            sent += 1
        elif recent >= int(c["cost_fast_n"]):
            notify("cost", f"<b>Giá nhập đổi dồn dập</b>\n{sup['name']}: {title}\n{recent} lần trong {int(c['cost_fast_hours'])} giờ. Nguồn chưa ổn định, nên tạm ẩn hoặc chuyển nguồn khác.", cooldown=int(c["cost_fast_hours"]) * 3600, key=key + "f")
            sent += 1
