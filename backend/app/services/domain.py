"""Đổi tên miền ở một chỗ: mọi liên kết dựng từ `site.base()`, còn chữ đã gõ tay có tên miền cũ thì sửa theo."""

import json
import re
import secrets
from typing import Any, Callable, Dict, List

import httpx

from app.core import database as db
from app.core import site
from app.core.errors import BizError

MARK = secrets.token_hex(8)  # để biết địa chỉ vừa kiểm tra có trỏ về đúng máy chủ này không
# Chỉ những nơi chủ web gõ chữ cho khách đọc. Không đụng địa chỉ nguồn hàng, khóa và lịch sử đã gửi.
SECTIONS = ("shop", "promo", "stk", "ops")
MAIL_KEYS = ("tpl", "tpl_common")
COLUMNS = (
    ("email_templates", ("subject", "body_html", "body_text", "data")),
    ("zalo_quick", ("text", "body", "title")),
    ("products", ("description",)),
    ("product_guides", ("title", "body", "url")),
)


def host(url: str) -> str:
    return re.sub(r"^https?://", "", url or "").strip("/").lower()


def swapper(old: str, new_url: str) -> Callable[[str], str]:
    """Địa chỉ có http đổi cả giao thức, tên miền trần chỉ đổi tên. Bỏ qua email và tên miền con khác."""
    o = re.escape(re.sub(r"^www\.", "", old))
    rx = re.compile(rf"(?<![\w.@-])(https?://)?(?:www\.)?{o}(?![\w-]|\.\w|:\d)", re.I)
    return lambda s: rx.sub(lambda m: new_url if m.group(1) else host(new_url), s)


def _walk(v: Any, f: Callable[[str], str]) -> Any:
    if isinstance(v, str):
        return f(v)
    if isinstance(v, list):
        return [_walk(x, f) for x in v]
    if isinstance(v, dict):
        return {k: _walk(x, f) for k, x in v.items()}
    return v


def _text(v: str, f: Callable[[str], str]) -> str:
    """Cột chứa JSON thì sửa trong từng chuỗi, tránh dính ký tự xuống dòng đã mã hóa."""
    if v[:1] in ("{", "["):
        try:
            return json.dumps(_walk(json.loads(v), f), ensure_ascii=False)
        except ValueError:
            pass
    return f(v)


def rewrite(old: str, new_url: str) -> int:
    """Thay tên miền cũ trong mọi nội dung đã lưu, trả về số chỗ đã sửa."""
    if not site.is_public(old) or re.sub(r"^www\.", "", old) == re.sub(r"^www\.", "", host(new_url)) and old == host(new_url):
        return 0
    f, n = swapper(old, new_url), 0
    for sec in (*SECTIONS, "mail"):
        cur = db.get_section(sec)
        new = {**cur, **{k: _walk(cur.get(k), f) for k in MAIL_KEYS if k in cur}} if sec == "mail" else _walk(cur, f)
        if json.dumps(new, sort_keys=True) != json.dumps(cur, sort_keys=True):
            db.put_section(sec, new)
            n += 1
    have = {r["name"] for r in db.q("SELECT name FROM sqlite_master WHERE type='table'")}
    for table, cols in COLUMNS:
        if table not in have:
            continue
        real = {r["name"] for r in db.q(f"PRAGMA table_info({table})")}
        cols = tuple(c for c in cols if c in real)
        for r in db.q(f"SELECT id, {', '.join(cols)} FROM {table}"):  # noqa: S608 - tên bảng, cột cố định ở trên
            new = {c: _text(r[c], f) for c in cols if isinstance(r[c], str)}
            diff = {c: v for c, v in new.items() if v != r[c] and (host(old) in r[c].lower())}
            if diff:
                db.ex(f"UPDATE {table} SET {', '.join(c + '=?' for c in diff)} WHERE id=?", (*diff.values(), r["id"]))  # noqa: S608
                n += 1
    return n


def save(raw: Any) -> Dict[str, Any]:
    raw = str(raw or "").strip()
    url = site.clean(raw)
    if raw and not url:
        raise BizError(400, "Tên miền chưa đúng, ví dụ motnghin.cv")
    was = host(site.base())
    db.put_section("site", {**db.get_section("site"), "url": url})
    now = site.base()
    fixed = rewrite(was, now) if site.is_public(host(now)) and was != host(now) else 0
    return {**view(), "fixed": fixed}


def view() -> Dict[str, Any]:
    b = site.base()
    p = db.one("SELECT id FROM products WHERE enabled=1 ORDER BY sold DESC, id LIMIT 1")
    return {
        "ok": True,
        "site": site.status(),
        "own": [
            {"i": "shopping-bag", "t": "Trang bán hàng", "u": b},
            {"i": "package", "t": "Liên kết sản phẩm", "u": f"{b}/#shop/{p['id'] if p else 1}"},
            {"i": "mail", "t": "Nút trong thư gửi khách", "u": f"{b}/#history"},
            {"i": "megaphone", "t": "Thư Marketing", "u": b},
            {"i": "bell", "t": "Thông báo Telegram, Gmail", "u": f"{b}/#admin/orders"},
            {"i": "code", "t": "API", "u": f"{b}/api/v1"},
        ],
        "ext": [
            {"i": "landmark", "t": "Báo tiền vào", "w": "Dịch vụ báo biến động số dư", "u": f"{b}/api/pay/webhook"},
            {"i": "user", "t": "Đăng nhập Google", "w": "Google Cloud, Authorized JavaScript origins", "u": b},
            {"i": "send", "t": "Gmail của Marketing", "w": "Google Cloud, Authorized redirect URIs", "u": f"{b}/api/marketing/oauth/callback"},
        ],
    }


async def check() -> Dict[str, Any]:
    """Gọi thử địa chỉ đang dùng xem có về đúng web này không."""
    b = site.base()
    if not site.is_public(host(b)):
        return {"ok": True, "good": False, "msg": "Chưa có tên miền thật"}
    try:
        async with httpx.AsyncClient(timeout=8, follow_redirects=False) as c:
            r = await c.get(b + "/api/site/mark")
    except httpx.HTTPError:
        return {"ok": True, "good": False, "msg": "Không mở được. Kiểm tra bản ghi DNS và chứng chỉ HTTPS"}
    if r.status_code == 200 and MARK in r.text[:200]:
        return {"ok": True, "good": True, "msg": "Tên miền đã trỏ đúng về web này"}
    if r.is_redirect:
        return {"ok": True, "good": False, "msg": "Tên miền đang chuyển hướng sang địa chỉ khác"}
    return {"ok": True, "good": False, "msg": "Tên miền đang trỏ sang web khác"}
