"""Lô email: một cái tên do người nhập đặt (ví dụ "Khoá K22 DTU") để biết email vào kho từ đợt nào.

Một email có thể thuộc nhiều lô: nhập lô mới trùng email cũ thì email đó chỉ được đánh dấu thêm, không nhân đôi.
"""

from typing import Any, Dict, List, Tuple

from app.core import database as db
from app.core.errors import BizError
from app.services.marketing import schema

NONE = "none"  # email chưa thuộc lô nào


def clean(name: Any) -> str:
    return " ".join(str(name or "").split())[:60]


def rows() -> List[Dict[str, Any]]:
    schema.ensure()
    return db.q("SELECT o.id, o.name, o.owner, o.created_at, COUNT(z.contact_id) total, COALESCE(SUM(c.send_count>0),0) sent FROM email_lots o LEFT JOIN lot_contacts z ON z.lot_id=o.id LEFT JOIN contacts c ON c.id=z.contact_id GROUP BY o.id ORDER BY o.id DESC")


def _find(name: str) -> int:
    k = name.casefold()
    return next((r["id"] for r in db.q("SELECT id, name FROM email_lots") if r["name"].casefold() == k), 0)


def get_or_make(name: Any, owner: str = "") -> int:
    """Tên đã có thì dùng lại lô đó (không phân biệt hoa thường), chưa có thì tạo và ghi admin đã nhập."""
    schema.ensure()
    n = clean(name)
    if not n:
        return 0
    i = _find(n)
    if not i:
        db.ex("INSERT OR IGNORE INTO email_lots(name, owner, created_at) VALUES(?,?,?)", (n, owner, db.now()))
        i = _find(n)
    return i


def run(sql: str, args: tuple) -> int:
    """Chạy một lệnh ghi, trả số dòng đã đổi."""
    with db.tx() as c:
        return c.execute(sql, args).rowcount


def rename(lot: int, name: Any) -> None:
    n = clean(name)
    if not n:
        raise BizError(400, "Nhập tên lô")
    if _find(n) not in (0, lot):
        raise BizError(409, "Đã có lô tên này")
    if not run("UPDATE email_lots SET name=? WHERE id=?", (n, lot)):
        raise BizError(404, "Không tìm thấy lô")


def remove(lot: int) -> None:
    """Chỉ bỏ dấu, email vẫn ở trong kho."""
    if not run("DELETE FROM email_lots WHERE id=?", (lot,)):
        raise BizError(404, "Không tìm thấy lô")


def where(v: Any) -> Tuple[str, tuple]:
    """Điều kiện lọc cho một lô, nhiều lô, hoặc chưa có lô. Rỗng là mọi email."""
    if v == NONE:
        return " AND NOT EXISTS (SELECT 1 FROM lot_contacts z WHERE z.contact_id=c.id)", ()
    if isinstance(v, str) and v.startswith("u:"):  # mọi lô do một admin nhập
        return " AND c.id IN (SELECT z.contact_id FROM lot_contacts z JOIN email_lots o ON o.id=z.lot_id WHERE o.owner=?)", (v[2:],)
    ids = tuple(sorted({int(x) for x in (v if isinstance(v, (list, tuple)) else [v]) if str(x).isdigit() and int(x)}))
    if not ids:
        return "", ()
    return f" AND c.id IN (SELECT z.contact_id FROM lot_contacts z WHERE z.lot_id IN ({','.join('?' * len(ids))}))", ids


def names(ids: List[int]) -> Dict[int, str]:
    return {r["id"]: r["name"] for r in db.q(f"SELECT id, name FROM email_lots WHERE id IN ({','.join('?' * len(ids))})", tuple(ids))} if ids else {}
