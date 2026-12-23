from typing import Any, Dict, List

from app.core import security


class SupplierError(Exception):
    def __init__(self, kind: str, message: str):
        super().__init__(message)
        self.kind = kind
        self.message = message


class Supplier:
    kind = "base"
    label = "Base"
    needs_key = True
    default_url = ""

    def __init__(self, row: Dict[str, Any]):
        self.row = row
        self.base_url = (row.get("base_url") or self.default_url).rstrip("/")
        k = row.get("api_key") or ""
        self.api_key = security.unseal(k) if k.startswith("v2.") else k

    async def list_products(self) -> List[Dict[str, Any]]:
        raise NotImplementedError

    async def balance(self) -> int:
        raise NotImplementedError

    async def create_order(self, code: str, ext_id: str, qty: int, ref: str) -> Dict[str, Any]:
        raise NotImplementedError

    async def get_order(self, ext_code: str) -> Dict[str, Any]:
        raise NotImplementedError
