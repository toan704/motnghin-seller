import asyncio
import random
import secrets
from typing import Any, Dict, List

from .base import Supplier, SupplierError

_CATALOG = {
    "A": [
        ("capcut7d", "CAPCUT PRO/TEAM 7D", 3000, 51),
        ("capcut30d", "CAPCUT PRO 30D", 6500, 24),
        ("canvapro1m", "CANVA PRO 1 THANG", 4500, 112),
        ("adobecc1m", "ADOBE CC ALL APPS 1M", 55000, 12),
        ("chatgptplus1m", "CHATGPT PLUS 1M", 85000, 9),
        ("geminiadv1m", "GEMINI ADVANCED 1M", 62000, 0),
        ("netflix1m", "NETFLIX PREMIUM 1M", 38000, 33),
        ("spotify1m", "SPOTIFY PREMIUM 1M", 22000, 67),
        ("youtube1m", "YOUTUBE PREMIUM 1M", 18000, 41),
        ("o365-1y", "MICROSOFT 365 1Y", 120000, 15),
        ("grammarly1m", "GRAMMARLY PREMIUM 1M", 14000, 5),
        ("duolingo1m", "DUOLINGO SUPER 1M", 9500, 28),
    ],
    "B": [
        ("cc30", "CapCut Pro 30 ngay", 6800, 40),
        ("gpt-plus", "ChatGPT Plus 1 thang", 83000, 6),
        ("claude-pro", "Claude Pro 1 thang", 78000, 17),
        ("nf-prem", "Netflix Premium 1 thang", 39000, 20),
        ("quizlet", "Quizlet Plus 1 thang", 12000, 21),
    ],
}
_STATE: Dict[int, Dict[str, Any]] = {}


class Demo(Supplier):
    kind = "demo"
    label = "Mẫu (chạy thử)"
    needs_key = False

    def _st(self) -> Dict[str, Any]:
        sid = int(self.row.get("id") or 0)
        if sid not in _STATE:
            cat = _CATALOG["A" if sid % 2 == 1 else "B"]
            _STATE[sid] = {
                "balance": 12480000 if sid % 2 == 1 else 3150000,
                "items": {c: {"title": t, "cost": p, "stock": s} for c, t, p, s in cat},
                "orders": {},
            }
        return _STATE[sid]

    async def list_products(self) -> List[Dict[str, Any]]:
        await asyncio.sleep(random.uniform(0.05, 0.2))
        st = self._st()
        for it in st["items"].values():
            if random.random() < 0.15:
                it["stock"] = max(0, it["stock"] + random.choice([-2, -1, 3, 6]))
            if random.random() < 0.02:
                it["cost"] = max(1000, it["cost"] + random.choice([-500, 500]))
        return [
            {"code": c, "ext_id": c, "title": v["title"], "cost": v["cost"], "stock": v["stock"]}
            for c, v in st["items"].items()
        ]

    async def balance(self) -> int:
        return int(self._st()["balance"])

    async def create_order(self, code: str, ext_id: str, qty: int, ref: str) -> Dict[str, Any]:
        await asyncio.sleep(random.uniform(0.2, 0.5))
        st = self._st()
        if ref in st["orders"]:
            return {**st["orders"][ref], "duplicated": True}
        it = st["items"].get(code)
        if not it:
            raise SupplierError("notfound", "Sai mã sản phẩm")
        if it["stock"] < qty:
            raise SupplierError("stock", "Insufficient stock")
        total = it["cost"] * qty
        if st["balance"] < total:
            raise SupplierError("balance", "Insufficient balance")
        it["stock"] -= qty
        st["balance"] -= total
        accs = [
            f"{code[:6]}{secrets.randbelow(9000) + 1000}@mail.example|{secrets.token_urlsafe(6)}" for _ in range(qty)
        ]
        res = {
            "ext_code": "PT" + str(secrets.randbelow(10**15)).zfill(15),
            "accounts": accs,
            "total": total,
            "balance_after": st["balance"],
            "duplicated": False,
        }
        st["orders"][ref] = res
        return res

    async def get_order(self, ext_code: str) -> Dict[str, Any]:
        return {}
