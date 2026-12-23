from typing import Any, Dict, List

from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.integrations import mailer
from app.services.catalog import catalog, sellable
from app.services.notify import config_url


def wait_add(user: Dict[str, Any], product_id: int, qty: int) -> None:
    if not db.get_section("ops").get("wait_on"):
        raise BizError(403, "Chưa mở tính năng này", "off")
    if not db.one("SELECT 1 FROM products WHERE id=?", (product_id,)):
        raise BizError(404, "Không tìm thấy sản phẩm", "not_found")
    if (
        db.one(
            "SELECT COUNT(*) n FROM restock_waits WHERE user_id=? AND notified_at=0 AND product_id<>?",
            (user["id"], product_id),
        )["n"]
        >= 20
    ):
        raise BizError(400, "Bạn đã đăng ký tối đa 20 sản phẩm chờ hàng")
    db.ex(
        "INSERT INTO restock_waits(user_id, product_id, qty, created_at) VALUES(?,?,?,?) ON CONFLICT(user_id, product_id) DO UPDATE SET qty=excluded.qty, created_at=excluded.created_at, notified_at=0",
        (user["id"], product_id, max(1, min(1000, qty)), db.now()),
    )


def my_waits(user_id: int) -> List[int]:
    return [
        r["product_id"]
        for r in db.q("SELECT product_id FROM restock_waits WHERE user_id=? AND notified_at=0", (user_id,))
    ]


def check_waits() -> int:
    db.get_section("ops")
    rows = db.q("SELECT * FROM restock_waits WHERE notified_at=0")
    if not rows:
        return 0
    cat = {r["id"]: r for r in catalog()}
    n = 0
    for w in rows:
        p = cat.get(w["product_id"])
        if not p or not sellable(p) or p["avail"] < w["qty"]:
            continue
        with db.tx() as c:
            if (
                c.execute(
                    "UPDATE restock_waits SET notified_at=? WHERE id=? AND notified_at=0", (db.now(), w["id"])
                ).rowcount
                == 0
            ):
                continue
        n += 1
        u = db.one("SELECT * FROM users WHERE id=?", (w["user_id"],))
        if u:
            mailer.fire(
                u,
                "restock",
                "Sản phẩm đã có hàng",
                [f"{p['name']} hiện có thể mua {min(p['avail'], 999)}."],
                {"sanpham": p["name"], "soluong": min(p["avail"], 999)},
                [("Sản phẩm", p["name"]), ("Còn", str(min(p["avail"], 999)))],
            )
        bus.publish("me", {"what": "restock", "product": p["id"]}, user_id=w["user_id"])
    return n
