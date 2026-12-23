"""Địa chỉ web công khai, dùng cho nút trong thư và liên kết trong thông báo.

Thứ tự: địa chỉ chủ shop nhập, địa chỉ tự nhận khi chủ shop mở trang quản trị qua tên miền thật, rồi mới tới PUBLIC_URL.
Chỉ học từ yêu cầu của quản trị viên đã đăng nhập, để không ai giả tên miền làm lệch liên kết trong thư.
"""

import ipaddress
import re
from typing import Any

from app.core import config
from app.core import database as db

HOST = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+(:\d{2,5})?$", re.I)


def is_public(host: str) -> bool:
    h = (host or "").strip().lower()
    if not HOST.match(h):
        return False
    name = h.split(":")[0]
    try:
        return ipaddress.ip_address(name).is_global
    except ValueError:
        return not name.endswith((".localhost", ".local", ".lan", ".internal", ".test", ".home"))


def clean(url: Any) -> str:
    """Chuẩn hóa địa chỉ chủ shop nhập; trả chuỗi rỗng nếu không dùng được."""
    u = str(url or "").strip().rstrip("/")
    if not u:
        return ""
    m = re.match(r"^(?:(https?)://)?([^/?#\s]+)", u, re.I)
    return f"{(m.group(1) or 'https').lower()}://{m.group(2).lower()}" if m and is_public(m.group(2)) else ""


def _saved() -> dict:
    return db.get_section("site") or {}


def base() -> str:
    s = _saved()
    env = config.PUBLIC_URL
    if s.get("url"):
        return s["url"]
    if is_public(re.sub(r"^https?://", "", env)):
        return env
    return s.get("auto") or env


def learn(r: Any) -> None:
    host = (r.headers.get("x-forwarded-host") or r.headers.get("host") or "").split(",")[0].strip().lower()
    if not is_public(host):
        return
    proto = (r.headers.get("x-forwarded-proto") or r.url.scheme or "https").split(",")[0].strip().lower()
    url = f"{'http' if proto == 'http' else 'https'}://{host}"
    s = _saved()
    if s.get("auto") != url:
        db.put_section("site", {"url": s.get("url") or "", "auto": url})


def status() -> dict:
    s = _saved()
    b = base()
    return {"url": s.get("url") or "", "now": b, "ok": is_public(re.sub(r"^https?://", "", b))}
