from typing import Any, Dict, List

from app.core import database as db

from .base import Supplier, SupplierError


class Local(Supplier):
    """Kho tự nhập: mỗi dòng là một tài khoản. Không gọi mạng, không có ví, giá nhập do chủ shop tự đặt."""

    kind = "local"
    label = "Kho tự nhập"
    needs_key = False

    def _sid(self) -> int:
        return int(self.row.get("id") or 0)

    async def list_products(self) -> List[Dict[str, Any]]:
        sid = self._sid()
        out = []
        for it in db.q("SELECT code, title, cost FROM local_items WHERE supplier_id=?", (sid,)):
            n = db.one(
                "SELECT COUNT(*) n FROM local_stock WHERE supplier_id=? AND code=? AND sold_ref IS NULL", (sid, it["code"])
            )["n"]
            out.append({"code": it["code"], "ext_id": it["code"], "title": it["title"], "cost": it["cost"], "stock": n})
        return out

    async def balance(self) -> int:
        return 10**12

    async def create_order(self, code: str, ext_id: str, qty: int, ref: str) -> Dict[str, Any]:
        sid = self._sid()
        done = db.q("SELECT line, cost FROM local_stock WHERE supplier_id=? AND sold_ref=?", (sid, ref))
        it = db.one("SELECT cost FROM local_items WHERE supplier_id=? AND code=?", (sid, code))
        if not it:
            raise SupplierError("notfound", "Sai mã sản phẩm")
        if done:
            return {"ext_code": ref, "accounts": [d["line"] for d in done], "total": sum(d["cost"] or it["cost"] for d in done),
                    "balance_after": None, "duplicated": True}
        with db.tx() as c:
            rows = c.execute(
                "SELECT id, line, cost FROM local_stock WHERE supplier_id=? AND code=? AND sold_ref IS NULL ORDER BY id LIMIT ?",
                (sid, code, qty),
            ).fetchall()
            if len(rows) < qty:
                raise SupplierError("stock", "Insufficient stock")
            c.executemany("UPDATE local_stock SET sold_ref=? WHERE id=?", [(ref, r[0]) for r in rows])
        return {"ext_code": ref, "accounts": [r[1] for r in rows], "total": sum(r[2] or it["cost"] for r in rows),
                "balance_after": None, "duplicated": False}

    async def get_order(self, ext_code: str) -> Dict[str, Any]:
        return {}
