"""Bấm vào chỗ nào trong thư cũng mở web (D-264). Chạy lúc gửi, bản mẫu lưu trong kho không đổi.

Mỗi đoạn văn thành một liên kết khối nên khoảng trống quanh chữ cũng bấm được; đoạn đã có sẵn liên kết thì chỉ bọc phần chữ còn lại.
Hai thứ giữ nguyên: dòng Hủy nhận thư, và liên kết chủ tự gắn tới nơi khác (Zalo, Facebook).
"""

import html
import re

_STY = "color:inherit;text-decoration:none"
_P = re.compile(r"(<(p|h[1-3]|li)\b([^>]*)>)((?:(?!<\2\b).)*?)(</\2>)", re.S | re.I)
_TOK = re.compile(r"(<[^>]+>)")


def go_url(base: str, run: int) -> str:
    return f"{base}/g/{int(run)}"


def text(s: str, base: str, run: int) -> str:
    """Bản chữ thường của thư: địa chỉ web đổi sang đường có số đợt, đường hủy nhận giữ nguyên."""
    return re.sub(re.escape(base) + r"(?!/api/|/g/|[\w.:-])/?", lambda m: go_url(base, run), s)


def wrap(h: str, base: str, run: int) -> str:
    go = html.escape(go_url(base, run), quote=True)
    b = html.escape(base, quote=True)
    h = re.sub(rf'(<a\b[^>]*?href="){re.escape(b)}(?!/api/|/g/|[\w.:-])/?', lambda m: m.group(1) + go, h, flags=re.I)
    keep = []

    def block(m: "re.Match[str]") -> str:
        head, tag, attr, inner, tail = m.groups()
        if "/api/marketing/unsub/" in inner:
            keep.append(m.group(0))
            return f"<!--k{len(keep) - 1}-->"
        if not re.search(r"<a\b(?![^>]*href=\"" + re.escape(go) + r"\")", inner, re.I):  # chỉ có địa chỉ web của mình: gộp vào liên kết của cả đoạn
            inner = re.sub(r"</a>", "</span>", re.sub(r"<a\b[^>]*>", '<span style="color:#1155cc;text-decoration:underline">', inner, flags=re.I), flags=re.I)
        if re.search(r"<(a|ul|ol|table|div|p)\b", inner, re.I) or not (re.sub(r"<[^>]+>|&nbsp;|\s", "", inner) or "<img" in inner):
            return m.group(0)
        gap = tag.lower() == "p" and "style" not in attr.lower()  # lề của đoạn chuyển vào trong liên kết để không còn khe bấm trượt
        if gap:
            head = f'<p{attr} style="margin:0">'
        return f'{head}<a href="{go}" target="_blank" style="display:block;{"padding:7px 0;" if gap else ""}{_STY}">{inner}</a>{tail}'

    h = _P.sub(block, h)
    out, link, skip = [], 0, 0
    for t in _TOK.split(h):
        if t.startswith("<"):
            n = re.match(r"</?\s*([a-z0-9]+)", t, re.I)
            n = n.group(1).lower() if n else ""
            d = -1 if t.startswith("</") else 1
            if n == "a":
                link = max(0, link + d)
            elif n in ("head", "style", "script", "title"):
                skip = max(0, skip + d)
            elif n == "img" and not link and not skip:
                t = f'<a href="{go}" target="_blank">{t}</a>'
        elif t.replace("&nbsp;", "").strip() and not link and not skip:
            t = f'<a href="{go}" target="_blank" style="{_STY}">{t}</a>'
        out.append(t)
    h = "".join(out)
    return re.sub(r"<!--k(\d+)-->", lambda m: keep[int(m.group(1))], h)
