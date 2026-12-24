from typing import Any, Dict, List, Optional

from .base import SupplierError
from .httpbase import HttpSupplier, as_int, items_of, pick


class Canboso(HttpSupplier):
    """Canboso: API người mua của bot Telegram (v2/telegram-buyer). Mỗi bot cấp một khóa riêng, chỉ thấy hàng của bot đó, nên mỗi bot là một nguồn.

    Lấy đủ mọi loại hàng. Hàng slot, nâng cấp cần email khách thì kèm `need`, cửa hàng sẽ hỏi email trước khi mua.
    """

    kind = "canboso"
    label = "Canboso"
    default_url = "https://canboso.com/api/v2/telegram-buyer"
    default_contact = ""
    auth_header = "x-buyer-key"
    ok_key = "success"
    host_rpm = 120

    def _q(self) -> Dict[str, str]:
        return {"key": self.api_key}

    async def list_products(self) -> List[Dict[str, Any]]:
        d = await self.req("GET", "/products", params=self._q())
        cur = str(pick(d, "walletCurrency", default="VND")).upper()
        if cur != "VND":
            raise SupplierError("other", f"Ví của khóa này tính bằng {cur}, hệ thống chỉ hỗ trợ VND")
        out = []
        for p in items_of(d, "products"):
            pid = pick(p, "productId", "id")
            if pid is None:
                continue
            pr = pick(p, "price", default={}) or {}
            it = {
                "code": str(pid),
                "ext_id": str(pid),
                "title": str(pick(p, "name", default=pid)),
                "cost": as_int(pick(pr, "amount", default=0)),
                "stock": self._stock(p),
            }
            need = self._need(p)
            if need:
                it["need"] = need
            out.append(it)
        return out

    @staticmethod
    def _stock(p: Dict[str, Any]) -> int:
        """Hàng slot trên bot hiện tồn là vô hạn: API trả null, số âm hoặc chữ, khi đó coi như luôn còn."""
        av = pick(p, "availability", default={}) or {}
        v = av.get("available") if isinstance(av, dict) else av
        try:
            n = int(float(v))
        except (TypeError, ValueError):
            n = -1 if (v is not None or Canboso._need(p)) else 0
        return 999 if n < 0 else n

    @staticmethod
    def _need(p: Dict[str, Any]) -> Dict[str, Any]:
        """Hàng kích hoạt theo email khách: slot, nâng cấp tài khoản, ChatGPT Business."""
        rq = pick(p, "purchaseRequirements", default={}) or {}
        kind = str(pick(p, "productType", default="account")).lower()
        need: Dict[str, Any] = {}
        if rq.get("customerAccounts") or kind == "upgrade_account":
            need["acc"] = 1
        if rq.get("customerEmail") or (kind == "slot" and not need):
            need["email"] = 1
        if rq.get("slotMonths"):
            ms = [as_int(m) for m in rq.get("allowedMonths") or [] if as_int(m) > 0]
            need["months"] = min(ms) if ms else 1
        return need

    async def balance(self) -> int:
        d = await self.req("GET", "/balance", params=self._q())
        return as_int(pick(d, "balance", default=0))

    async def create_order(self, code: str, ext_id: str, qty: int, ref: str, buyer: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        js: Dict[str, Any] = {"key": self.api_key, "product_id": ext_id or code, "quantity": int(qty)}
        need = (buyer or {}).get("need") or {}
        mail = str((buyer or {}).get("email") or "")
        if need and not mail:
            raise SupplierError("other", "Đơn thiếu email khách")
        if need.get("email"):
            js["customer_email"] = mail
        if need.get("acc"):
            js["customer_accounts"] = [mail] * int(qty)
        if need.get("months"):
            js["slot_months"] = int(need["months"])
        d = await self.req(
            "POST",
            "/purchase",
            extra_headers={"Idempotency-Key": ref},
            json=js,
        )
        o = pick(d, "order", default={}) or {}
        st = str(pick(o, "status", default="completed")).lower()
        pay = pick(d, "payment", default={}) or {}
        base = {"ext_code": str(pick(o, "orderCode", default=ref)), "total": as_int(pick(pay, "amount", default=0)), "balance_after": pick(pay, "balance"), "duplicated": False}
        if st in ("failed", "cancelled", "canceled", "refunded", "rejected", "expired"):
            raise SupplierError("other", f"Nguồn báo đơn {st}")
        if st != "completed" and not need:
            raise SupplierError("network", f"Đơn chưa hoàn tất ở nguồn hàng: {st}")
        if st != "completed":  # nguồn đã trừ tiền, còn thêm slot hoặc nâng cấp bằng tay
            return {**base, "accounts": [], "pending": True}
        raw = pick(pick(d, "delivery", default={}) or {}, "accounts", default=[]) or []
        acc = []
        for a in raw:
            if isinstance(a, dict):
                main = [str(a[k]) for k in ("user", "password", "verifyEmail") if a.get(k)]
                acc.append("|".join(main or [str(v) for v in a.values() if isinstance(v, (str, int)) and str(v).strip()]))
            elif a:
                acc.append(str(a))
        if not acc and need:
            acc = [f"Đã kích hoạt cho {mail}"] * int(qty)
        if not acc:
            raise self.shape_error("hàng giao", d)
        return {**base, "accounts": acc}

    async def get_order(self, ext_code: str) -> Dict[str, Any]:
        d = await self.req("GET", "/orders", params={"orderCode": ext_code})
        rows = [x for x in items_of(d, "orders") if str(pick(x, "orderCode", default="")).upper() == ext_code.upper()]
        return rows[0] if rows else {}
