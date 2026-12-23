from typing import Any, Dict, List

from .base import SupplierError
from .httpbase import HttpSupplier, accounts_of, as_int, items_of, pick


class DucThang(HttpSupplier):
    kind = "ducthang"
    label = "Bot Đức Thắng"
    default_url = "https://botducthang-production.up.railway.app/api/v1"

    async def list_products(self) -> List[Dict[str, Any]]:
        d = await self.req("GET", "/products")
        out = []
        for p in items_of(d, "products"):
            pid = pick(p, "id", "product_id", "productId", "code")
            if pid is None:
                continue
            out.append(
                {
                    "code": str(pid),
                    "ext_id": str(pid),
                    "title": str(pick(p, "name", "title", default=pid)),
                    "cost": as_int(pick(p, "price", "api_price", "apiPrice", "cost", default=0)),
                    "stock": as_int(pick(p, "stock", "quantity", "available", "in_stock", default=0)),
                }
            )
        return out

    async def balance(self) -> int:
        d = await self.req("GET", "/wallet")
        return as_int(pick(pick(d, "data", default=d), "balance", "availableBalance", "wallet", default=0))

    async def create_order(self, code: str, ext_id: str, qty: int, ref: str) -> Dict[str, Any]:
        d = await self.req(
            "POST", "/orders", json={"customer_ref": ref, "product_id": ext_id or code, "quantity": int(qty)}
        )
        o = pick(d, "order", "data", default=d)
        st = str(pick(o, "status", default="completed")).lower()
        if st in ("pending", "processing", "queued", "created"):
            raise SupplierError("network", f"Đơn đang xử lý ở nguồn hàng: {st}")
        if st not in ("completed", "success", "done", "delivered", "paid"):
            raise SupplierError("other", f"Trạng thái đơn: {st}")
        acc = accounts_of(o) or accounts_of(d)
        if not acc:
            raise self.shape_error("hàng giao", o)
        return {
            "ext_code": str(pick(o, "order_code", "orderCode", "code", "id", default=ref)),
            "accounts": acc,
            "total": as_int(pick(o, "total", "amount", "total_price", default=0)),
            "balance_after": pick(o, "balance_after", "balanceAfter"),
            "duplicated": bool(pick(d, "duplicated", "duplicate", default=False)),
        }

    async def get_order(self, ext_code: str) -> Dict[str, Any]:
        d = await self.req("GET", f"/orders/{ext_code}")
        return pick(d, "order", "data", default=d) or {}
