"""Đổi tin nhắn thô của Zalo thành dạng web hiện được. Loại nào lạ thì vẫn giữ nguyên bản gốc và hiện một dòng chữ."""

import json
import re
from typing import Any, Dict

HOSTS = re.compile(r"^https://([\w-]+\.)*(zdn\.vn|zadn\.vn|zalo\.me|zaloapp\.com|zalo\.vn|dlfl\.vn|dlmd\.me|dlfl\.me)(:\d+)?/", re.I)
LABEL = {"photo": "[Hình ảnh]", "sticker": "[Nhãn dán]", "voice": "[Tin nhắn thoại]", "video": "[Video]", "file": "[Tệp]", "gif": "[Ảnh động]", "link": "[Liên kết]", "card": "[Danh thiếp]", "place": "[Vị trí]", "call": "[Cuộc gọi]", "other": "[Tin nhắn]"}


def _js(v: Any) -> Dict[str, Any]:
    if isinstance(v, dict):
        return v
    try:
        d = json.loads(v or "{}")
        return d if isinstance(d, dict) else {}
    except (TypeError, ValueError):
        return {}


def _n(v: Any) -> int:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def web(u: Any) -> str:
    u = str(u or "").strip()
    return u if re.match(r"https?://[^\s\"'<>]+$", u, re.I) else ""


def message(d: Dict[str, Any], sticker: str = "") -> Dict[str, Any]:
    """{type, text, data} từ `data` của zca-js."""
    t, c = str(d.get("msgType") or ""), d.get("content")
    if isinstance(c, str):
        return {"type": "text", "text": c, "data": {}}
    c = c if isinstance(c, dict) else {}
    p = _js(c.get("params"))
    cap = str(c.get("title") or c.get("description") or "").strip()
    href, thumb = web(c.get("href")), web(c.get("thumb"))
    if t == "chat.photo":
        return {"type": "photo", "text": str(c.get("title") or c.get("description") or ""), "data": {"url": web(p.get("hd")) or href or thumb, "thumb": thumb or href, "w": _n(p.get("width")), "h": _n(p.get("height"))}}
    if t == "chat.gif":
        return {"type": "gif", "text": "", "data": {"url": href or thumb, "thumb": thumb or href, "w": _n(p.get("width")), "h": _n(p.get("height"))}}
    if t == "chat.sticker":
        return {"type": "sticker", "text": "", "data": {"url": web(sticker), "id": c.get("id"), "cateId": c.get("catId") or c.get("cateId"), "stype": c.get("type")}}
    if t == "chat.voice":
        return {"type": "voice", "text": "", "data": {"url": web(p.get("m4a")) or href, "sec": round(_n(p.get("duration")) / 1000)}}
    if t == "chat.video.msg":
        return {"type": "video", "text": cap, "data": {"url": href, "thumb": thumb, "sec": round(_n(p.get("duration")) / 1000), "w": _n(p.get("video_width")), "h": _n(p.get("video_height"))}}
    if t == "share.file":
        return {"type": "file", "text": "", "data": {"url": href, "name": str(c.get("title") or "Tệp")[:200], "size": _n(p.get("fileSize"))}}
    if t.startswith("chat.location"):
        la, lo = p.get("latitude") or c.get("latitude"), p.get("longitude") or c.get("longitude")
        return {"type": "place", "text": str(c.get("desc") or cap or ""), "data": {"url": f"https://www.google.com/maps?q={la},{lo}" if la and lo else href}}
    act = str(c.get("action") or "")
    if act == "recommened.user" or t == "chat.recommended" and not href and p:
        return {"type": "card", "text": str(c.get("title") or ""), "data": {"thumb": thumb, "uid": str(p.get("id") or c.get("params") or "")[:40] if act else "", "phone": str(_js(c.get("description")).get("phone") or "")}}
    if "call" in act or "call" in t:
        return {"type": "call", "text": "Cuộc gọi nhỡ" if "miss" in act else "Cuộc gọi", "data": {"sec": _n(p.get("duration"))}}
    if href or act == "recommened.link":
        return {"type": "link", "text": str(c.get("title") or href), "data": {"url": href, "thumb": thumb, "desc": str(c.get("description") or "")[:300]}}
    return {"type": "other", "text": cap or str(c.get("msg") or ""), "data": {}}


def short(t: str, text: str, data: Dict[str, Any]) -> str:
    """Một dòng cho danh sách hội thoại."""
    if t == "text":
        return re.sub(r"\s+", " ", text)[:160]
    if t == "file":
        return "[Tệp] " + str(data.get("name") or "")
    return (LABEL.get(t, LABEL["other"]) + " " + re.sub(r"\s+", " ", text)).strip()[:160] if t != "call" else text
