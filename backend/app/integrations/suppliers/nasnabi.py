from typing import Any, Dict, List

import httpx

from .base import Supplier, SupplierError

_ERR = {401: "auth", 402: "balance", 404: "notfound"}


class NasNabi(Supplier):
    kind = "nasnabi"
    label = "Nas Nabi"
    default_url = "https://nasnabisupermarket.com/nasnabi-bot"

    def _h(self) -> Dict[str, str]:
        return {"X-API-Key": self.api_key, "Accept": "application/json"}

    async def _req(self, method: str, path: str, **kw) -> Dict[str, Any]:
        if not self.api_key:
            raise SupplierError("auth", "Chưa nhập API key")
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=8.0)) as c:
                r = await c.request(method, self.base_url + path, headers=self._h(), **kw)
        except httpx.TimeoutException:
            raise SupplierError("network", "Hết thời gian chờ")
        except httpx.HTTPError as e:
            raise SupplierError("network", f"Lỗi mạng: {e.__class__.__name__}")
        try:
            data = r.json()
        except ValueError:
            raise SupplierError("network", f"Phản hồi không hợp lệ (HTTP {r.status_code})")
        if r.status_code >= 400 or not data.get("ok", False):
            msg = str(data.get("error") or f"HTTP {r.status_code}")
            kind = _ERR.get(r.status_code)
            if r.status_code == 400:
                kind = "stock" if "stock" in msg.lower() or "kho" in msg.lower() else "params"
            raise SupplierError(kind or ("network" if r.status_code >= 500 else "other"), msg)
        return data

    async def list_products(self) -> List[Dict[str, Any]]:
        d = await self._req("GET", "/products")
        out = []
        for p in d.get("products") or []:
            code = str(p.get("code") or p.get("productId"))
            out.append(
                {
                    "code": code,
                    "ext_id": str(p.get("productId", "")),
                    "title": str(p.get("title") or code),
                    "cost": int(p.get("price") or 0),
                    "stock": int(p.get("stock") or 0),
                }
            )
        return out

    async def balance(self) -> int:
        d = await self._req("GET", "/balance")
        return int(d.get("balance") or 0)

    async def create_order(self, code: str, ext_id: str, qty: int, ref: str) -> Dict[str, Any]:
        d = await self._req("POST", "/orders", json={"code": code, "qty": int(qty), "shopOrderId": ref})
        o = d.get("order") or {}
        st = str(o.get("status", "completed")).lower()
        if st in ("pending", "processing", "queued", "created"):
            raise SupplierError("network", f"Đơn đang xử lý ở nguồn hàng: {st}")
        if st not in ("completed", "success", "done"):
            raise SupplierError("other", f"Trạng thái đơn: {o.get('status')}")
        return {
            "ext_code": str(o.get("orderCode") or ""),
            "accounts": [str(a) for a in o.get("accounts") or []],
            "total": int(o.get("total") or 0),
            "balance_after": o.get("balanceAfter"),
            "duplicated": bool(d.get("duplicated") or o.get("duplicated")),
        }

    async def get_order(self, ext_code: str) -> Dict[str, Any]:
        return (await self._req("GET", f"/orders/{ext_code}")).get("order") or {}
