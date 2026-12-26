"""Phần dùng chung cho các nguồn hàng gọi API JSON qua HTTP."""
import re
import time
from typing import Any, Dict, List, Optional

import httpx

from .base import Supplier, SupplierError


def pick(d: Any, *keys: str, default: Any = None) -> Any:
    if not isinstance(d, dict):
        return default
    for k in keys:
        if k in d and d[k] is not None:
            return d[k]
    return default


def as_int(v: Any) -> int:
    try:
        return int(float(str(v).replace(",", "").strip()))
    except (TypeError, ValueError):
        return 0


def items_of(d: Any, *keys: str) -> List[Any]:
    """Tìm danh sách trong phản hồi: thân là list, hoặc nằm ở một trong các khóa."""
    if isinstance(d, list):
        return d
    for k in keys + ("data", "products", "items", "result"):
        v = pick(d, k)
        if isinstance(v, list):
            return v
        if isinstance(v, dict):
            r = items_of(v, *keys)
            if r:
                return r
    return []


def accounts_of(o: Any) -> List[str]:
    """Rút danh sách tài khoản giao cho khách từ một đơn."""
    raw = None
    for k in ("accounts", "items", "deliveries", "delivery", "credentials", "data"):
        v = pick(o, k)
        if isinstance(v, (list, str)):
            raw = v
            break
        if isinstance(v, dict):
            raw = accounts_of(v) or None
            if raw:
                break
    if raw is None:
        return []
    if isinstance(raw, str):
        return [x.strip() for x in raw.splitlines() if x.strip()]
    out = []
    for a in raw:
        if isinstance(a, str):
            out.append(a)
        elif isinstance(a, dict):
            v = pick(a, "account", "content", "value", "line", "text", "credential", "data")
            out.append(str(v) if v is not None else "|".join(str(x) for x in a.values()))
        else:
            out.append(str(a))
    return [x for x in out if x]


# Khóa đang bị nguồn giới hạn: khóa -> thời điểm được gọi lại. Gọi tiếp khi bị chặn chỉ làm hình phạt dài thêm.
_COOL: Dict[str, float] = {}


def _retry_after(r: httpx.Response, data: Any) -> int:
    v = as_int(r.headers.get("Retry-After")) or as_int(pick(pick(data, "rateLimit", default={}), "retryAfter", default=0))
    return max(5, min(6 * 3600, v or 30))


class HttpSupplier(Supplier):
    auth_header = "X-API-Key"
    auth_prefix = ""
    host_rpm = 0  # nguồn giới hạn lượt gọi chung theo IP mỗi phút, 0 là không
    ok_key: Optional[str] = "ok"  # khóa báo thành công, None nếu không có

    def headers(self) -> Dict[str, str]:
        return {self.auth_header: self.auth_prefix + self.api_key, "Accept": "application/json"}

    async def req(self, method: str, path: str, extra_headers: Optional[Dict[str, str]] = None, **kw) -> Any:
        if not self.api_key:
            raise SupplierError("auth", "Chưa nhập API key")
        host = "host:" + httpx.URL(self.base_url).host
        left = int(max(_COOL.get(self.api_key, 0), _COOL.get(host, 0)) - time.time()) + 1
        if left > 0:
            raise SupplierError("network", f"Nguồn đang giới hạn lượt gọi, tự thử lại sau {left} giây")
        h = self.headers()
        h.update(extra_headers or {})
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(25.0, connect=8.0)) as c:
                r = await c.request(method, self.base_url + path, headers=h, **kw)
        except httpx.TimeoutException:
            raise SupplierError("network", "Hết thời gian chờ")
        except httpx.HTTPError as e:
            raise SupplierError("network", f"Lỗi mạng: {e.__class__.__name__}")
        try:
            data = r.json()
        except ValueError:
            if r.status_code == 429:
                _COOL[self.api_key] = time.time() + _retry_after(r, {})
            raise SupplierError("network", f"Phản hồi không hợp lệ (HTTP {r.status_code})")
        if r.status_code == 429:
            wait = _retry_after(r, data)
            sc = str(r.headers.get("X-RateLimit-Scope") or pick(pick(data, "rateLimit", default={}), "scope", default="")).lower()
            # phạt theo địa chỉ IP thì mọi khóa cùng tên miền đều phải nghỉ, gọi tiếp bằng khóa khác chỉ làm phạt nặng thêm
            _COOL[host if sc.endswith("ip") else self.api_key] = time.time() + wait
            raise SupplierError("network", f"Nguồn đang giới hạn lượt gọi, tự thử lại sau {wait} giây")
        failed = r.status_code >= 400 or (self.ok_key and isinstance(data, dict) and data.get(self.ok_key) is False)
        if failed:
            er = pick(data, "error", "message", "detail", default=f"HTTP {r.status_code}")
            msg = str(pick(er, "message", "code", default=er) if isinstance(er, dict) else er)
            low = (msg + " " + str(pick(er, "code", default=""))).lower()
            if r.status_code in (401, 403):
                kind = "auth"
            elif r.status_code == 402 or "insufficient" in low or "balance" in low or "số dư" in low:
                kind = "balance"
            elif r.status_code == 404 or "not_found" in low:
                kind = "notfound"
            elif re.search(r"in progress|đang xử lý|temporarily", low):
                kind = "network"
            elif re.search(r"stock|unavailable|inventory|hết hàng|không đủ hàng|tồn kho|\bkho\b", low):
                kind = "stock"
            elif r.status_code == 429 or r.status_code >= 500:
                kind = "network"
            else:
                kind = "other"
            raise SupplierError(kind, msg[:200])
        return data

    def shape_error(self, what: str, data: Any) -> SupplierError:
        keys = ",".join(list(data.keys())[:8]) if isinstance(data, dict) else type(data).__name__
        return SupplierError("other", f"Không đọc được {what} (khóa nhận được: {keys})")
