"""Nguồn thử: không gọi mạng, không tốn tiền. Mỗi mã hàng diễn đúng một tình huống khi bấm mua thật (D-161)."""

import secrets
import time
from typing import Any, Dict, List

from app.core import database as db

from .base import Supplier, SupplierError


class Trial(Supplier):
    kind = "trial"
    label = "Nguồn thử"
    needs_key = False

    def _down(self) -> None:
        if (self.row.get("base_url") or "") == "down":
            raise SupplierError("network", "Không kết nối được máy chủ nguồn")

    async def list_products(self) -> List[Dict[str, Any]]:
        self._down()
        return [
            {"code": r["code"], "ext_id": r["ext_id"], "title": r["title"], "cost": r["cost"], "stock": r["stock"], "need": ["email"] if r["need"] else None}
            for r in db.q("SELECT * FROM supplier_items WHERE supplier_id=? AND present=1", (self.row["id"],))
        ]

    async def balance(self) -> int:
        self._down()
        return int((db.one("SELECT balance FROM suppliers WHERE id=?", (self.row["id"],)) or {"balance": 0})["balance"] or 0)

    async def create_order(self, code: str, ext_id: str, qty: int, ref: str, buyer: Dict[str, Any] = None) -> Dict[str, Any]:
        self._down()
        it = db.one("SELECT * FROM supplier_items WHERE supplier_id=? AND code=?", (self.row["id"], code)) or {}
        case = code.split("-")[0]
        if case == "FAIL":
            raise SupplierError("other", "Nguồn từ chối đơn")
        if case == "NET":
            p = db.one("SELECT created_at, attempts FROM order_parts WHERE ref=?", (ref,))
            if not p or db.now() - p["created_at"] < 25:
                raise SupplierError("network", "Nguồn không phản hồi")
        n = max(1, qty // 2) if case == "HALF" and qty > 1 else qty
        total = int(it.get("cost") or 0) * n
        bal = await self.balance()
        if bal < total:
            raise SupplierError("balance", "Ví nguồn không đủ tiền")
        res = {"ext_code": f"THU-{int(time.time())}-{secrets.randbelow(9000) + 1000}", "total": total, "balance_after": bal - total}
        if case == "SLOW":
            return {**res, "pending": True, "accounts": []}
        return {**res, "accounts": [f"thu{secrets.randbelow(90000) + 10000}@mail.example|{secrets.token_urlsafe(6)}" for _ in range(n)]}

    async def get_order(self, ext_code: str) -> Dict[str, Any]:
        """THU-<giờ đặt>: xong sau 2 phút. GIU-<giờ đặt>: giữ trạng thái đang xử lý 20 giờ để xem kỹ."""
        k, at = (ext_code.split("-") + ["0"])[:2]
        wait = 72000 if k == "GIU" else 120
        return {"status": "completed" if time.time() - int(at if at.isdigit() else 0) >= wait else "processing"}
