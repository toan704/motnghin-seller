"""Ghi nhật ký đăng nhập: IP, thiết bị, hệ điều hành, trình duyệt, vị trí."""

import ipaddress
import re
import threading
from typing import Any, Dict, Tuple

import httpx

from app.core import database as db

_CACHE: Dict[str, Tuple[str, str, str]] = {}


def parse_ua(ua: str) -> Dict[str, str]:
    u = ua or ""
    if re.search(r"iPad|Tablet", u) or (re.search(r"Android", u) and not re.search(r"Mobile", u)):
        dev = "Máy tính bảng"
    elif re.search(r"Mobile|iPhone|Android", u):
        dev = "Điện thoại"
    elif u:
        dev = "Máy tính"
    else:
        dev = "Không rõ"
    os_ = next(
        (n for p, n in (
            (r"iPhone|iPad|iOS", "iOS"), (r"Android", "Android"), (r"Windows", "Windows"),
            (r"Mac OS X|Macintosh", "macOS"), (r"CrOS", "ChromeOS"), (r"Linux", "Linux"),
        ) if re.search(p, u)),
        "Khác",
    )
    br = next(
        (n for p, n in (
            (r"Edg/", "Edge"), (r"OPR/|Opera", "Opera"), (r"SamsungBrowser", "Samsung"), (r"Firefox|FxiOS", "Firefox"),
            (r"Chrome|CriOS", "Chrome"), (r"Safari", "Safari"),
        ) if re.search(p, u)),
        "Khác",
    )
    return {"device": dev, "os": os_, "browser": br}


def _private(ip: str) -> bool:
    try:
        a = ipaddress.ip_address(ip)
        return a.is_private or a.is_loopback or a.is_link_local
    except ValueError:
        return True


def _lookup(ip: str) -> Tuple[str, str, str]:
    if not ip or _private(ip):
        return ("", "Mạng nội bộ", "")
    if ip in _CACHE:
        return _CACHE[ip]
    try:
        d = httpx.get(
            f"http://ip-api.com/json/{ip}?fields=status,country,regionName,city&lang=vi", timeout=3.0
        ).json()
        res = (d.get("country", ""), d.get("regionName", ""), d.get("city", "")) if d.get("status") == "success" else ("", "", "")
    except Exception:
        res = ("", "", "")
    if any(res):
        _CACHE[ip] = res
    return res


def _fill(row_id: int, ip: str) -> None:
    c, rg, ci = _lookup(ip)
    if c or rg or ci:
        db.ex("UPDATE login_log SET country=?, region=?, city=? WHERE id=?", (c, rg, ci, row_id))


def record_login(uid: int, ip: str, ua: str, hdr: Any = None) -> None:
    p = parse_ua(ua)
    country = ""
    if hdr is not None:
        country = (hdr.get("cf-ipcountry") or "").upper()
        country = "" if country in ("XX", "T1") else country
    region = "Mạng nội bộ" if (not ip or _private(ip)) else ""
    rid = db.ex(
        "INSERT INTO login_log(user_id, at, ip, ua, device, os, browser, country, region, city) VALUES(?,?,?,?,?,?,?,?,?,?)",
        (uid, db.now(), ip, (ua or "")[:300], p["device"], p["os"], p["browser"], country, region, ""),
    )
    if not region:
        threading.Thread(target=_fill, args=(rid, ip), daemon=True).start()
