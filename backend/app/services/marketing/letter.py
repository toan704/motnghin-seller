"""Mẫu thư kiểu viết tay (D-258): cả thư là một trang chữ soạn như trong Gmail, không khung, không logo, không bảng báo giá.

Nội dung là HTML do quản trị soạn nên luôn lọc lại ở đây: chỉ giữ thẻ, thuộc tính và kiểu chữ mà hộp thư nào cũng hiểu.
Chỗ điền: {{ten}} tên người nhận, {{nguoi_gui}} tên người gửi, {{web}} địa chỉ web, {{gia:MÃ}} giá đang bán của sản phẩm.
"""

import base64
import html
import mimetypes
import re
import secrets
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Dict, List

from app.core import config
from app.core import database as db
from app.core.errors import BizError
from app.core.text import fmt

DIR = Path(config.DATA_DIR) / "mailfiles"
MAX_HTML, MAX_FILES, MAX_ALL = 200_000, 10, 15 * 1024 * 1024
BASE = "font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.6;color:#1f2328"
VOID = {"br", "hr", "img"}
TAGS = {"p", "div", "br", "span", "b", "strong", "i", "em", "u", "s", "strike", "a", "ul", "ol", "li", "h1", "h2", "h3", "blockquote", "img", "table", "tbody", "thead", "tr", "td", "th", "hr", "font", "sub", "sup", "pre", "code"}
DROP = {"script", "style", "iframe", "object", "embed", "form", "svg", "math", "template", "noscript", "head", "title", "select", "textarea", "button"}
STYLE = {"color", "background-color", "font-size", "font-family", "font-weight", "font-style", "text-decoration", "text-decoration-line", "text-align", "line-height", "margin", "margin-left", "margin-top", "margin-bottom", "padding", "padding-left", "width", "max-width", "height", "border", "border-left", "border-radius", "display", "vertical-align", "border-collapse"}
ATTR = {"a": {"href"}, "img": {"src", "alt", "width", "height"}, "font": {"color", "face", "size"}, "td": {"colspan", "rowspan", "width", "align"}, "th": {"colspan", "rowspan", "width", "align"}, "table": {"width", "cellpadding", "cellspacing", "border"}, "p": {"align"}, "div": {"align"}, "ol": {"start"}}
_HREF = re.compile(r"(https?://|mailto:|tel:|\{\{\s*web\s*\}\})", re.I)
_SRC = re.compile(r"/(uploads|static/img/mail)/[\w.-]+|https://[^\s\"'<>]+")
_BAD = re.compile(r"url\s*\(|expression|javascript:|@import|[<>\"]", re.I)
_GIA = re.compile(r"\{\{\s*gia:([\w.-]{1,40})\s*\}\}")
_FID = re.compile(r"[0-9a-f]{24}")


class _Wash(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: List[str] = []
        self.open: List[str] = []
        self.skip = 0

    def handle_starttag(self, tag: str, attrs: Any) -> None:
        if tag in DROP:
            self.skip += 1
            return
        if self.skip or tag not in TAGS:
            return
        a = ""
        for k, v in attrs:
            v = str(v or "").strip()
            if k == "style":
                keep = []
                for x in v.split(";"):
                    n, _, w = x.partition(":")
                    n, w = n.strip().lower(), w.strip().replace('"', "'")
                    if n in STYLE and w and len(w) < 120 and not _BAD.search(w):
                        keep.append(f"{n}:{w}")
                if keep:
                    a += f' style="{html.escape(";".join(keep), quote=True)}"'
            elif k in ATTR.get(tag, ()):
                if (k == "href" and not _HREF.match(v)) or (k == "src" and not _SRC.fullmatch(v)):
                    continue
                a += f' {k}="{html.escape(v[:600], quote=True)}"'
        if tag == "a":
            a += ' target="_blank"'
        if tag == "img" and " src=" not in a:
            return
        self.out.append(f"<{tag}{a}>")
        if tag not in VOID:
            self.open.append(tag)

    def handle_startendtag(self, tag: str, attrs: Any) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in DROP:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip or tag not in self.open:
            return
        while self.open:
            t = self.open.pop()
            self.out.append(f"</{t}>")
            if t == tag:
                break

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.out.append(html.escape(data, quote=False))


def wash(h: Any) -> str:
    w = _Wash()
    w.feed(str(h or "")[:MAX_HTML])
    w.close()
    return ("".join(w.out) + "".join(f"</{t}>" for t in reversed(w.open))).strip()


def plain(h: str) -> str:
    h = re.sub(r'(?is)<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', lambda m: m.group(2) if re.sub(r"^https?://|/$", "", m.group(1)) in m.group(2) else f"{m.group(2)} ({m.group(1)})", h)
    h = re.sub(r"(?i)<li\b[^>]*>", "- ", h)
    h = re.sub(r"(?i)<br\s*/?>|</(li|tr|h[1-3])>", "\n", re.sub(r"(?i)</(p|div|ul|ol|blockquote|table)>", "\n", h))
    return re.sub(r"\n{3,}", "\n\n", html.unescape(re.sub(r"<[^>]+>", "", h)).replace("\xa0", " ")).strip()


def is_letter(d: Any) -> bool:
    return isinstance(d, dict) and d.get("style") == "letter"


def clean(d: Dict[str, Any]) -> Dict[str, Any]:
    files = []
    for f in d.get("files") if isinstance(d.get("files"), list) else []:
        if isinstance(f, dict) and _FID.fullmatch(str(f.get("id") or "")) and (DIR / f["id"]).is_file():
            files.append({"id": f["id"], "name": _name(f.get("name")), "size": (DIR / f["id"]).stat().st_size})
    files = files[:MAX_FILES]
    if sum(f["size"] for f in files) > MAX_ALL:
        raise BizError(400, "Tổng tệp đính kèm tối đa 15 MB")
    return {"style": "letter", "group": re.sub(r"\s+", " ", str(d.get("group") or "")).strip()[:30], "html": wash(d.get("html")), "files": files, "blocks": []}


def empty(d: Dict[str, Any]) -> bool:
    return not plain(d["html"]) and "<img" not in d["html"]


# ---------- giá đang bán ----------


def prices() -> List[Dict[str, Any]]:
    """Sản phẩm chèn được vào thư: mã, tên, giá khách thấy lúc này (rỗng nếu chưa có giá)."""
    from app.services.catalog import TRIAL_SKU, catalog, public_product

    out = []
    for p in catalog():
        if p["enabled"] and p["status"] == "active" and not p["paused"] and not str(p["sku"]).startswith(TRIAL_SKU):
            v = public_product(p)["price"]
            out.append({"sku": p["sku"], "name": p["name"], "price": fmt(v) if v else ""})
    return out


def alias() -> Dict[str, Dict[str, Any]]:
    """Mã sản phẩm gốc trong mẫu có sẵn ứng với sản phẩm cùng tên đang bán, dù chủ đã đặt mã khác."""
    from app.services import starter
    from app.services.catalog import merge_key

    by: Dict[str, Dict[str, Any]] = {}
    for p in sorted(prices(), key=lambda x: bool(x["price"])):  # trùng tên thì lấy cái đang có giá
        n = re.sub(r"\b365 ngày", "1 năm", re.sub(r"\b30 ngày", "1 tháng", p["name"].lower()))
        by[merge_key(re.sub(r"\b(cá nhân|chính chủ)\b", "", n))] = p
    return {s: by[merge_key(n)] for s, n, *_ in starter.PRODUCTS if merge_key(n) in by}


def fill_price(h: str) -> str:
    if not _GIA.search(h):
        return h
    by = alias() | {p["sku"].upper(): p for p in prices()}
    return _GIA.sub(lambda m: (by.get(m.group(1).upper()) or {}).get("price") or "xem trên web", h)


def build(d: Dict[str, Any]) -> Dict[str, str]:
    h = fill_price(d["html"])
    return {"html": f'<div dir="ltr" style="{BASE}">{h}</div>', "text": plain(h) + "\n\nHủy nhận thư: {{unsubscribe_url}}"}


def review(subject: str, d: Dict[str, Any]) -> List[str]:
    out, words, al = [], plain(d["html"]), [c for c in subject if c.isalpha()]
    if len(subject) > 60:
        out.append("Tiêu đề dài hơn 60 chữ, điện thoại sẽ cắt bớt")
    if len(al) > 8 and sum(c.isupper() for c in al) > len(al) / 2:
        out.append("Tiêu đề viết hoa nhiều, dễ bị xếp vào thư rác")
    if (subject + words).count("!") > 3:
        out.append("Nhiều dấu chấm than, dễ bị xếp vào thư rác")
    if re.search(r"trúng thưởng|nhận tiền|100% miễn phí|click ngay|bấm ngay kẻo|khẩn cấp|cam kết 100%|kiếm tiền", (subject + " " + words).lower()):
        out.append("Có câu kiểu thư rác, nên viết lại")
    if "<img" in d["html"] and len(words) < 60:
        out.append("Thư gần như chỉ có ảnh, thêm vài câu chữ")
    if re.search(r"https?://(bit\.ly|tinyurl\.com|t\.co|goo\.gl|cutt\.ly|shorturl\.at)/", d["html"], re.I):
        out.append("Có liên kết rút gọn, hộp thư hay chặn loại này")
    if d["files"]:
        out.append("Thư gửi nhiều người mà có tệp đính kèm dễ bị chặn hơn, nên dùng liên kết")
    return out


# ---------- tệp đính kèm ----------


def _name(s: Any) -> str:
    return re.sub(r'[\x00-\x1f/\\:*?"<>|]+', "_", str(s or "")).strip(". ")[-120:] or "tep"


def file_add(name: Any, data: Any) -> Dict[str, Any]:
    try:
        b = base64.b64decode(str(data or ""), validate=True)
    except ValueError as e:
        raise BizError(400, "Không đọc được tệp này") from e
    n = _name(name)
    if not b:
        raise BizError(400, "Tệp trống")
    if len(b) > MAX_ALL:
        raise BizError(400, "Tệp đính kèm tối đa 15 MB")
    if re.search(r"\.(exe|bat|cmd|com|js|vbs|msi|scr|jar|ps1|apk|iso)$", n, re.I):
        raise BizError(400, "Gmail chặn loại tệp này")
    DIR.mkdir(parents=True, exist_ok=True)
    i = secrets.token_hex(12)
    (DIR / i).write_bytes(b)
    return {"id": i, "name": n, "size": len(b)}


def file_path(fid: str) -> Path:
    if not _FID.fullmatch(fid) or not (DIR / fid).is_file():
        raise BizError(404, "Tệp không còn")
    return DIR / fid


def attachments(files: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    out = []
    for f in files or []:
        p = DIR / f["id"]
        if p.is_file():
            out.append({"name": f["name"], "type": mimetypes.guess_type(f["name"])[0] or "application/octet-stream", "b": p.read_bytes()})
    return out


# ---------- đổi mẫu dạng phiếu báo giá sang thư viết tay ----------


def from_blocks(d: Dict[str, Any]) -> Dict[str, Any]:
    """Giữ chữ, bảng giá thành từng dòng, bỏ đầu thư có logo và ngày báo giá."""
    e = lambda s: html.escape(str(s or ""), quote=False)  # noqa: E731
    sku = {r["id"]: r["sku"] for r in db.q("SELECT id, sku FROM products")}
    p, out = (lambda s: f"<p>{s}</p>"), ["<p>Chào {{ten}},</p>"]
    for b in d.get("blocks") or []:
        t = b.get("t")
        if t == "title" and b.get("text"):
            out.append(p(f"<b>{e(b['text'])}</b>"))
        elif t == "text":
            out += [p(e(x).replace("\n", "<br>")) for x in re.split(r"\n\s*\n", b["text"]) if x.strip()]
        elif t == "image" and b.get("src"):
            out.append(f'<p><img src="{html.escape(b["src"], quote=True)}" alt="" style="max-width:100%"></p>')
        elif t == "items":
            li = []
            for x in b.get("rows") or []:
                if x.get("pid") in sku:
                    nm = db.one("SELECT name FROM products WHERE id=?", (x["pid"],))["name"]
                    li.append(f"<li>{e(nm)}: {{{{gia:{sku[x['pid']]}}}}}</li>")
                elif x.get("name"):
                    li.append(f"<li>{e(x['name'])}{': ' + e(x['price']) if x.get('price') else ''}</li>")
            out.append("<ul>" + "".join(li) + "</ul>" if li else "")
        elif t == "button":
            u = b.get("url") or "{{web}}"
            out.append(p(f'{e(b.get("text") or "Xem thêm tại")} <a href="{html.escape(u, quote=True)}">{"{{web}}" if u == "{{web}}" else e(u)}</a>'))
        elif t == "note" and b.get("text"):
            out.append(p(e(b["text"])))
        elif t == "html":
            out.append(b.get("code") or "")
    out.append("<p>{{nguoi_gui}}</p>")
    return clean({"style": "letter", "html": "".join(out)})
