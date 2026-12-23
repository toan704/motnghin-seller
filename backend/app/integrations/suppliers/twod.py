from typing import Any, Dict, List

from .base import SupplierError
from .httpbase import HttpSupplier, accounts_of, as_int, items_of, pick


class TwoD(HttpSupplier):
    kind = "twod"
    label = "2D Store"
    default_url = "http://103.74.102.69/api/v1"
    default_contact = "https://t.me/iamdat_21"

    async def list_products(self) -> List[Dict[str, Any]]:
        d = await self.req("GET", "/products")
        out = []
        for p in items_of(d, "products"):
            pid = pick(p, "product_id", "id", "productId")
            if pid is None or pick(p, "requires_email", "need_email", "customer_email_required", default=False):
                continue
            out.append(
                {
                    "code": str(pid),
                    "ext_id": str(pid),
                    "title": str(pick(p, "name", "title", default=pid)),
                    "cost": as_int(pick(p, "price", "price_vnd", "api_price", "apiPrice", "cost", default=0)),
                    "stock": as_int(pick(p, "stock", "quantity", "available", default=0)),
                }
            )
        return out

    async def balance(self) -> int:
        d = await self.req("GET", "/balance")
        o = pick(d, "data", default=d)
        return as_int(pick(o, "balance_vnd", "balance", "available", "availableBalance", default=0))

    async def create_order(self, code: str, ext_id: str, qty: int, ref: str) -> Dict[str, Any]:
        d = await self.req(
            "POST",
            "/purchase",
            extra_headers={"Idempotency-Key": ref},
            json={"product_id": ext_id or code, "quantity": int(qty)},
        )
        o = pick(d, "order", "data", default=d)
        st = str(pick(o, "status", default="completed")).lower()
        if st in ("pending", "processing", "queued"):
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
            "duplicated": bool(pick(d, "duplicated", "idempotent_replay", default=False)),
        }

    async def get_order(self, ext_code: str) -> Dict[str, Any]:
        d = await self.req("GET", f"/orders?order_code={ext_code}")
        rows = items_of(d, "orders")
        return (rows[0] if rows else pick(d, "data", default=d)) or {}
