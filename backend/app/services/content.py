"""Nội dung chủ shop tự soạn: hướng dẫn kèm sản phẩm (văn bản, ảnh, video, tệp, liên kết) và kênh liên hệ ở góc phải."""

import re
import secrets
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core import config
from app.core import database as db
from app.core.errors import BizError

GUIDE_DIR = config.DATA_DIR / "guides"  # nằm ngoài thư mục công khai: mọi lượt tải đều qua kiểm tra quyền
MAX_MB = 100
KINDS = ("text", "image", "video", "file", "link")
MIME = {
    "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "gif": "image/gif",
    "mp4": "video/mp4", "webm": "video/webm", "mov": "video/quicktime",
    "pdf": "application/pdf", "txt": "text/plain; charset=utf-8", "csv": "text/csv; charset=utf-8", "zip": "application/zip",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}
MAGIC = {
    "png": (b"\x89PNG",), "jpg": (b"\xff\xd8\xff",), "jpeg": (b"\xff\xd8\xff",), "gif": (b"GIF8",), "webp": (b"RIFF",),
    "webm": (b"\x1aE\xdf\xa3",), "pdf": (b"%PDF",), "zip": (b"PK",), "docx": (b"PK",), "xlsx": (b"PK",), "pptx": (b"PK",),
}


def ext_of(name: str) -> str:
    x = Path(name).suffix.lower().lstrip(".")
    if x not in MIME:
        raise BizError(400, "Chỉ nhận ảnh, video MP4, PDF, Word, Excel, PowerPoint, TXT, CSV, ZIP")
    return x


def kind_of(ext: str) -> str:
    m = MIME[ext]
    return "image" if m.startswith("image/") else "video" if m.startswith("video/") else "file"


def looks_right(ext: str, head: bytes) -> bool:
    if ext in ("mp4", "mov"):
        return head[4:8] in (b"ftyp", b"moov", b"wide", b"free", b"mdat")
    if ext in ("txt", "csv"):
        return b"\x00" not in head
    return any(head.startswith(m) for m in MAGIC[ext])


def clean_url(u: Any) -> str:
    u = str(u or "").strip()[:500]
    if u and not re.match(r"https?://[^\s<>\"']+$", u, re.I):
        raise BizError(400, "Liên kết phải bắt đầu bằng https://")
    return u


def guide(gid: int) -> Dict[str, Any]:
    g = db.one("SELECT * FROM product_guides WHERE id=?", (gid,))
    if not g:
        raise BizError(404, "Không tìm thấy hướng dẫn")
    return g


def guides(pid: int) -> List[Dict[str, Any]]:
    return db.q("SELECT * FROM product_guides WHERE product_id=? ORDER BY sort, id", (pid,))


def guide_marks() -> Dict[int, List[str]]:
    """Mỗi sản phẩm có những loại hướng dẫn nào, để cửa hàng vẽ icon mà không phải tải nội dung."""
    out: Dict[int, List[str]] = {}
    for r in db.q("SELECT product_id, kind FROM product_guides ORDER BY sort, id"):
        k = out.setdefault(r["product_id"], [])
        if r["kind"] not in k:
            k.append(r["kind"])
    return out


def bought(uid: int, pid: int) -> bool:
    return bool(db.one("SELECT 1 x FROM orders WHERE user_id=? AND product_id=? AND delivered>0 LIMIT 1", (uid, pid)))


def can_open(g: Dict[str, Any], u: Optional[Dict[str, Any]]) -> bool:
    return not g["buyers"] or bool(u and (u["role"] == "admin" or bought(u["id"], g["product_id"])))


def view(g: Dict[str, Any], full: bool = True) -> Dict[str, Any]:
    o = {"id": g["id"], "kind": g["kind"], "title": g["title"], "buyers": int(g["buyers"]), "lock": 0 if full else 1}
    if full:
        o.update({"body": g["body"], "url": g["url"], "name": g["name"], "size": g["size"], "file": 1 if g["path"] else 0})
    return o


def drop_file(g: Dict[str, Any]) -> None:
    if g.get("path"):
        (GUIDE_DIR / Path(g["path"]).name).unlink(missing_ok=True)


def new_path(ext: str) -> Path:
    GUIDE_DIR.mkdir(parents=True, exist_ok=True)
    return GUIDE_DIR / f"{secrets.token_hex(12)}.{ext}"


# Kênh liên hệ
CONTACT_KINDS = {
    "zalo": "Zalo", "zalo_group": "Nhóm Zalo", "telegram": "Telegram", "facebook": "Facebook", "messenger": "Messenger",
    "instagram": "Instagram", "tiktok": "TikTok", "youtube": "YouTube", "discord": "Discord", "phone": "Gọi điện", "email": "Email", "link": "Liên kết",
}
HOSTS = {"facebook": "facebook.com", "instagram": "instagram.com", "tiktok": "tiktok.com/@", "youtube": "youtube.com/@"}


def contact_href(kind: str, v: str) -> str:
    v = (v or "").strip()
    if not v:
        return ""
    if kind == "phone":
        n = re.sub(r"[^\d+]", "", v)
        return f"tel:{n}" if len(n) >= 6 else ""
    if kind == "email":
        return f"mailto:{v}" if re.match(r"[^@\s<>\"']+@[^@\s<>\"']+\.[a-zA-Z]{2,}$", v) else ""
    if re.match(r"https?://", v, re.I):
        return v if re.match(r"https?://[^\s<>\"']+$", v, re.I) else ""
    if re.match(r"(www\.|zalo\.me/|t\.me/|m\.me/|fb\.com/|facebook\.com/|discord\.gg/|instagram\.com/|tiktok\.com/|youtube\.com/)", v, re.I):
        return "https://" + v if re.match(r"[^\s<>\"']+$", v) else ""
    if kind == "zalo":
        n = re.sub(r"\D", "", v)
        return f"https://zalo.me/{n}" if len(n) >= 8 else ""
    h = v.lstrip("@")
    if not re.match(r"[\w.\-]{2,80}$", h):
        return ""
    if kind == "telegram":
        return f"https://t.me/{h}"
    if kind == "messenger":
        return f"https://m.me/{h}"
    return f"https://{HOSTS[kind].split('/@')[0]}/{'@' if '@' in HOSTS[kind] else ''}{h}" if kind in HOSTS else ""


def contacts() -> List[Dict[str, Any]]:
    """Danh sách kênh. Chưa từng cấu hình thì lấy từ số Zalo, Telegram, điện thoại đã nhập trước đây."""
    s = db.get_section("shop")
    if isinstance(s.get("contacts"), list):
        return s["contacts"]
    return [{"kind": k, "label": "", "value": str(s.get(k)), "on": True} for k in ("zalo", "telegram", "phone") if s.get(k)]


def public_contacts() -> List[Dict[str, str]]:
    out = []
    for c in contacts():
        h = contact_href(c["kind"], c["value"]) if c.get("on") else ""
        if h:
            out.append({"kind": c["kind"], "label": c.get("label") or CONTACT_KINDS[c["kind"]], "href": h})
    return out


def help_conf() -> Dict[str, Any]:
    h = db.get_section("shop").get("help") or {}
    return {"on": bool(h.get("on", True)), "text": str(h.get("text") or "")}


def save_help(d: Any) -> Dict[str, Any]:
    s = db.get_section("shop")
    s["help"] = {"on": bool(d.get("on", True)), "text": " ".join(str(d.get("text") or "").split())[:120]}
    db.put_section("shop", s)
    return help_conf()


def save_contacts(items: Any) -> List[Dict[str, Any]]:
    out = []
    for x in (items if isinstance(items, list) else [])[:12]:
        if not isinstance(x, dict) or x.get("kind") not in CONTACT_KINDS:
            continue
        v = str(x.get("value") or "").strip()[:300]
        if v and not contact_href(x["kind"], v):
            raise BizError(400, f"{CONTACT_KINDS[x['kind']]}: địa chỉ chưa đúng")
        out.append({"kind": x["kind"], "label": str(x.get("label") or "").strip()[:40], "value": v, "on": bool(x.get("on", True))})
    s = db.get_section("shop")
    s["contacts"] = out
    db.put_section("shop", s)
    return out
