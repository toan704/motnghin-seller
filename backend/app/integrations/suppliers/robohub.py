from typing import Any, Dict, List

from .base import SupplierError
from .httpbase import HttpSupplier, accounts_of, as_int, items_of, pick


class RoboHub(HttpSupplier):
    kind = "robohub"
    label = "RoboHubVN"
    default_url = "https://api.gocotp.pro/api/v1"
    auth_header = "Authorization"
    auth_prefix = "Bearer "

    async def list_products(self) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for page in range(1, 11):
            d = await self.req("GET", f"/products?page={page}&limit=100")
            rows = items_of(d, "data")
            if not rows and page == 1 and not isinstance(d, (dict, list)):
                raise self.shape_error("danh sách sản phẩm", d)
            for p in rows:
                pid = pick(p, "id", "productId")
                if pid is None or pick(p, "requiresEmail", default=False):
                    continue  # mã cần email khách thì không bán tự động được
                stock = pick(p, "stock", "available", "inStock", "quantity", default=0)
                out.append(
                    {
                        "code": str(pid),
                        "ext_id": str(pid),
                        "title": str(pick(p, "name", "title", default=pid)),
                        "cost": as_int(pick(p, "apiPrice", "price", default=0)),
                        "stock": as_int(stock) if not isinstance(stock, bool) else (999 if stock else 0),
                    }
                )
            if len(rows) < 100:
                break
        return out

    async def balance(self) -> int:
        d = await self.req("GET", "/balance")
        return as_int(pick(pick(d, "data", default=d), "availableBalance", "balance", default=0))

    async def create_order(self, code: str, ext_id: str, qty: int, ref: str) -> Dict[str, Any]:
        d = await self.req(
            "POST", "/orders", json={"productId": as_int(ext_id or code), "quantity": int(qty), "requestId": ref}
        )
        o = pick(d, "data", default=d)
        st = str(pick(o, "status", default="completed")).lower()
        if st in ("pending", "processing", "manual_review", "queued"):
            raise SupplierError("network", f"Đơn đang xử lý ở nguồn hàng: {st}")
        if st not in ("completed", "success", "done"):
            raise SupplierError("other", f"Trạng thái đơn: {st}")
        acc = accounts_of(o)
        if not acc:
            raise self.shape_error("hàng giao", o)
        return {
            "ext_code": str(pick(o, "orderId", "id", "orderCode", default=ref)),
            "accounts": acc,
            "total": as_int(pick(o, "total", "amount", "totalAmount", default=0)),
            "balance_after": pick(o, "balanceAfter"),
            "duplicated": False,
        }

    async def get_order(self, ext_code: str) -> Dict[str, Any]:
        d = await self.req("GET", f"/orders/{ext_code}")
        return pick(d, "data", default=d) or {}
