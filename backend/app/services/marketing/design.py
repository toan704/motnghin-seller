"""Thư quảng cáo dạng phiếu báo giá, ghép từ các khối: đầu thư, tựa, chữ, ảnh, bảng giá, nút, ghi chú, vạch, HTML.

Trình soạn sửa thẳng trên thư: `build(edit=True)` trả đúng bản thư đó kèm dấu khối (data-b), dòng (data-r), ô chữ (data-f).
Dựng bằng bảng và kiểu ghi thẳng để hộp thư nào cũng hiện giống nhau. Ảnh tải lên được gửi kèm trong thư (cid).
"""

import html
import re
import time
from typing import Any, Dict, List

from app.core import config, site
from app.core import database as db
from app.core.errors import BizError
from app.core.text import fmt
from app.services import mailtpl
from app.services.content import public_contacts
from app.services.marketing import letter

FONT, INK, SUB, LINE, BRAND = mailtpl.FONT, mailtpl.INK, mailtpl.SUB, "#d5dbe3", mailtpl.BRAND
MAX_ROWS, MAX_BLOCKS = 12, 30
RAW = re.compile(r"<(p|div|table|br|a|b|strong|img|h[1-6]|ul|ol|span|html|body)\b", re.I)
PAGE = re.compile(r"<(html|body)\b", re.I)
_URL = re.compile(r"(https?://[^\s<]+[^\s<.,;:!?)]|\{\{\s*web\s*\}\})")
_IMG = re.compile(r"(/(?:uploads|static/img/mail)/[\w.-]+|https://[^\s\"'<>]+)")
ICONS = ("tag", "package", "zap", "shield-check", "clock", "gift", "star", "check", "phone", "message-circle", "mail", "credit-card", "book-open", "graduation-cap", "monitor", "palette", "code", "music", "video", "users", "heart", "key-round", "percent", "sparkles")  # fmt: skip
# Từng loại khối có những ô nào và dài tối đa bao nhiêu
FIELDS: Dict[str, Dict[str, int]] = {
    "head": {"avatar": 500, "name": 60, "sub": 60},
    "title": {"text": 120, "logo": 500},
    "text": {"text": 5000},
    "image": {"src": 500, "url": 300},
    "items": {},
    "button": {"text": 40, "url": 300},
    "note": {"text": 400},
    "social": {"text": 80},
    "line": {},
    "html": {"code": 100_000},
}
CTA, HELP = "Xem chi tiết và tham khảo thêm tại", "Cần hỗ trợ thêm, liên hệ qua"
OLD_CTA = ("Mua ngay", "Xem giá từng gói", "Vào cửa hàng")  # chữ mặc định của bản cũ, nghe như ép mua nên đổi sang lời mời xem
ALIGN, COLOR = ("left", "center"), re.compile(r"#[0-9a-f]{6}")


def _one(s: Any, n: int) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip()[:n]


def shop_name() -> str:
    return db.get_section("shop").get("name") or "motnghin"


def _flat(d: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Dạng gọn (tựa, lời nhắn, bảng giá, nút) thành các khối. Dán hẳn một trang HTML thì giữ nguyên trang đó."""
    b = str(d.get("body") or "").strip()
    if RAW.search(b):
        return [{"t": "html", "code": b}]
    out: List[Dict[str, Any]] = [{"t": "title", "text": d.get("title"), "logo": d.get("logo")}] if d.get("title") else []
    out += [{"t": "text", "text": b}] if b else []
    out += [{"t": "items", "rows": d["items"]}] if d.get("items") else []
    out += [{"t": "button", "text": d["btn"], "url": d.get("url")}] if d.get("btn") else []
    out += [{"t": "note", "text": d["note"]}] if d.get("note") else []
    out += [{"t": "social"}] if out and d.get("social") else []
    return [{"t": "head"}, *out] if out else []


def _link(u: str) -> str:
    if u and not re.match(r"(https?://|tel:|mailto:|\{\{\s*web\s*\}\})", u, re.I):
        raise BizError(400, "Liên kết phải bắt đầu bằng https://")
    return u


def _pic(u: Any) -> str:
    u = str(u or "").strip()[:500]
    return u if u == "none" or _IMG.fullmatch(u) else ""


def _rows(rows: Any) -> List[Dict[str, Any]]:
    out = []
    for x in rows if isinstance(rows, list) else []:
        if not isinstance(x, dict):
            continue
        pid = int(x["pid"]) if str(x.get("pid") or "").isdigit() else 0
        r = {"pid": pid, "icon": x.get("icon") if x.get("icon") in ICONS else "", "pic": _pic(x.get("pic")), **{k: _one(x.get(k), n) for k, n in (("name", 120), ("price", 60), ("old", 30))}}
        if pid or r["name"] or r["price"]:
            out.append(r)
    return out[:MAX_ROWS]


def clean(d: Any) -> Dict[str, Any]:
    if letter.is_letter(d):
        return letter.clean(d)
    d = d if isinstance(d, dict) else {}
    out: Dict[str, Any] = {"color": str(d.get("color") or "").lower() if COLOR.fullmatch(str(d.get("color") or "").lower()) else BRAND, "blocks": []}
    for b in (d["blocks"] if isinstance(d.get("blocks"), list) else _flat(d))[:MAX_BLOCKS]:
        t = b.get("t") if isinstance(b, dict) else ""
        if t not in FIELDS:
            continue
        r: Dict[str, Any] = {"t": t}
        for k, n in FIELDS[t].items():
            v = str(b.get(k) or "").replace("\r\n", "\n").replace("\xa0", " ").strip()[:n] if (t, k) in (("text", "text"), ("html", "code")) else _one(b.get(k), n)
            r[k] = _link(v) if k == "url" else v
        if t in ("title", "text", "image", "note", "button") and b.get("align") in ALIGN:
            r["align"] = b["align"]
        if t == "title":
            r["logo"] = _pic(r["logo"])
        if t == "button":
            r["kind"] = "btn" if b.get("kind") == "btn" else "link"
            if "kind" not in b and r["text"] in OLD_CTA:
                r["text"] = CTA
        if t == "head":
            r["name"] = "" if r["name"] == shop_name() else r["name"]
            r["sub"] = "" if re.fullmatch(r"Báo giá \d\d/\d\d/\d{4}", r["sub"]) else r["sub"]  # ngày tự đổi theo hôm gửi
            r["avatar"] = _pic(r["avatar"])
        if t == "image" and r["src"] and not _IMG.fullmatch(r["src"]):
            raise BizError(400, "Ảnh phải tải lên hoặc là liên kết https://")
        if t == "social":
            r["off"] = [_one(x, 300) for x in b.get("off") or [] if isinstance(x, str)][:30]
        if t == "items":
            r["rows"] = _rows(b.get("rows"))
        out["blocks"].append(r)
    return out


def empty(d: Dict[str, Any]) -> bool:
    if letter.is_letter(d):
        return letter.empty(d)
    return not any(b.get("text") or b.get("src") or b.get("rows") or b.get("code") for b in d["blocks"])


def products() -> List[Dict[str, Any]]:
    """Sản phẩm khách đang mua được, giá đúng như trên web."""
    from app.services.catalog import can_see, catalog, public_product, sellable

    out = []
    for p in catalog():
        if sellable(p) and can_see(p, None):
            q = public_product(p)
            out.append({"id": q["id"], "name": q["name"], "price": fmt(q["price"]), "old": fmt(q["orig"]) if q["orig"] > q["price"] else "", "image": _pic(q["image"]), **{k: q.get(k) or "" for k in ("category", "icon", "accent")}})
    return out


def _live(blocks: List[Dict[str, Any]], edit: bool) -> List[Dict[str, Any]]:
    """Dòng gắn với sản phẩm lấy giá đang bán lúc gửi; sản phẩm đã ẩn thì bỏ dòng đó, không báo giá sai."""
    if not any(x["pid"] for b in blocks for x in b.get("rows", [])):
        return blocks
    live = {p["id"]: p for p in products()}
    for p in live.values():
        p.setdefault("image", "")
    gone = {"image": "", "name": "Sản phẩm này đang ẩn, thư gửi đi sẽ bỏ dòng này", "price": "", "old": ""}
    fix = lambda x: {**x, **({k: live[x["pid"]][k] for k in ("name", "price", "old", "image")} if x["pid"] in live else gone)} if x["pid"] else x  # noqa: E731
    return [{**b, "rows": [fix(x) for x in b["rows"] if edit or not x["pid"] or x["pid"] in live]} if b["t"] == "items" else b for b in blocks]


def _host(u: str) -> str:
    """Tên miền ngắn hiện trong thư thay cho cả đường dẫn dài. Web còn chạy trên máy thì ghi tên shop."""
    h = re.sub(r"^www\.", "", re.sub(r"^https?://", "", u, flags=re.I).split("/")[0]) if re.match(r"https?://", u, re.I) else re.sub(r"^https?://", "", site.base()).split("/")[0]
    return h if site.is_public(h) else shop_name()


def build(d: Dict[str, Any], subject: str, edit: bool = False) -> Dict[str, str]:
    """Trả {html, text} còn chừa {{web}} và {{unsubscribe_url}} để điền theo từng người nhận."""
    if letter.is_letter(d):
        return letter.build(d)
    blocks = _live(d["blocks"], edit)
    if len(blocks) == 1 and blocks[0]["t"] == "html" and (PAGE.search(blocks[0]["code"]) or not edit):
        return {"html": blocks[0]["code"], "text": ""}
    e = lambda s: html.escape(s, quote=False)  # noqa: E731
    q = lambda s: html.escape(s, quote=True)  # noqa: E731
    name, color, dash = shop_name(), d["color"], f"border-top:1px dashed {LINE}"
    pids = [x["pid"] for b in blocks for x in b.get("rows", []) if x["pid"]]
    home = "{{web}}/#shop" + (f"/{pids[0]}" if len(pids) == 1 else "")
    f = lambda k, ph: f' data-f="{k}" data-ph="{q(ph)}" contenteditable="plaintext-only"' if edit else ""  # noqa: E731
    al = lambda b: f"text-align:{b.get('align', 'left')};"  # noqa: E731
    T = '<table role="presentation" width="100%" cellpadding="0" cellspacing="0"'
    out, txt = [], []

    def linked(s: str) -> str:
        s = e(s)
        return (s if edit else _URL.sub(f'<a href="\\1" target="_blank" style="color:{color}">\\1</a>', s)).replace("\n", "<br>")

    for i, b in enumerate(blocks):
        t, h, top = b["t"], "", 14 if i else 0
        if t == "head":
            av = b["avatar"] or "/static/img/mail/logo.png"
            pic = "" if av == "none" else f'<td width="46" style="width:46px"><img src="{q(av)}" width="36" height="36" alt="" data-pic style="display:block;border:0;width:36px;height:36px;border-radius:10px;object-fit:cover"></td>'
            sub = b["sub"] or f"Báo giá {time.strftime('%d/%m/%Y')}"
            h = f'{T}><tr>{pic}<td style="font-size:14px;line-height:18px;font-weight:600;color:{INK}"><div{f("name", "Tên shop")}>{e(b["name"] or name)}</div><div{f("sub", "Dòng phụ")} style="font-size:12px;line-height:17px;font-weight:400;color:{SUB}">{e(sub)}</div></td></tr></table>'
        elif t == "title":
            h = f'<h1{f("text", "Tựa thư")} style="margin:0;font-size:18px;line-height:25px;font-weight:600;{al(b)}color:{INK}">{e(b["text"])}</h1>'
            if b["logo"] and b["logo"] != "none":
                lg = f'<img src="{q(b["logo"])}" width="48" height="48" alt="" data-logo style="display:block;border:0;width:48px;height:48px;border-radius:12px;object-fit:contain">'
                h = f'<div style="width:48px;margin:0 auto 10px">{lg}</div>{h}' if b.get("align") == "center" else f'{T}><tr><td width="60" style="width:60px;vertical-align:middle">{lg}</td><td style="vertical-align:middle">{h}</td></tr></table>'
            txt.append(b["text"])
        elif t == "text":
            top = 8 if i and blocks[i - 1]["t"] in ("title", "text") else 14
            ps = [b["text"]] if edit else [p.strip() for p in re.split(r"\n\s*\n", b["text"]) if p.strip()]
            h = "".join(f'<{"div" if edit else "p"}{f("text", "Viết lời nhắn")} style="margin:{8 if k else 0}px 0 0;font-size:13px;line-height:20px;{al(b)}color:#344054">{linked(p)}</{"div" if edit else "p"}>' for k, p in enumerate(ps))
            txt.append(b["text"])
        elif t == "image":
            if b["src"]:
                h = f'<img src="{q(b["src"])}" width="398" alt="" style="display:block;border:0;width:100%;max-width:100%;height:auto;border-radius:10px">'
                h = f'<a href="{q(b["url"] or home)}" target="_blank" style="display:block">{h}</a>'
            elif edit:
                h = f'<div style="padding:34px 12px;border:1px dashed {LINE};border-radius:10px;font-size:13px;line-height:18px;text-align:center;color:{SUB}">Bấm để chọn ảnh</div>'
        elif t == "items":
            pics = ["" if x["pic"] == "none" else x["pic"] or ("" if x["icon"] else x.get("image", "")) for x in b["rows"]]
            wide = 48 if any(pics) else 28
            for k, x in enumerate(b["rows"]):
                c = f"padding:9px 0;{dash};font-size:13px;line-height:20px;vertical-align:top"
                fr = f if not x["pid"] else (lambda k, ph: "")
                src, z, rd = (q(pics[k]), 36, "border-radius:8px;object-fit:cover") if pics[k] else (f"/static/img/mail/i-{x['icon']}.png", 18, "margin-top:1px")
                ic = f'<td width="{wide}" data-ic style="{c};width:{wide}px"><img src="{src}" width="{z}" height="{z}" alt="" style="display:block;border:0;width:{z}px;height:{z}px;{rd}"></td>' if pics[k] or x["icon"] else ""
                c = c.replace("align:top", "align:middle") if pics[k] else c
                n = f'<a href="{{{{web}}}}/#shop/{x["pid"]}" target="_blank" style="color:{INK};text-decoration:none">{e(x["name"])}</a>' if x["pid"] and not edit else e(x["name"])
                old = f'<span{fr("old", "Giá cũ")} style="color:{SUB};font-weight:400;text-decoration:line-through">{e(x["old"])}</span> ' if x["old"] or (edit and not x["pid"]) else ""
                num = 600 if re.search(r"\d", x["price"]) else 400
                h += f'<tr{f" data-r={chr(34)}{k}{chr(34)}" if edit else ""}>{ic}<td{"" if ic else " colspan=2"} style="{c};color:{INK};padding-right:14px"><div{fr("name", "Nội dung")}>{n}</div></td><td align="right" style="{c};color:{INK};font-weight:{num}">{old}<span{fr("price", "Giá")}>{e(x["price"])}</span></td></tr>'
            h = f'{T}>{h}<tr><td colspan="3" style="{dash};font-size:0;line-height:0">&nbsp;</td></tr></table>' if h else (f'<div style="font-size:13px;color:{SUB}">Bảng giá trống</div>' if edit else "")
            txt.append("\n".join(f"{x['name']}: {x['price']}".rstrip(": ") for x in b["rows"]))
        elif t == "button" and (b["text"] or edit):
            u, mid = b["url"] or home, b.get("align") == "center"
            if b["kind"] == "link":
                go = f'<span style="color:{color};font-weight:600;text-decoration:underline;white-space:nowrap">{e(_host(b["url"]))}</span>'
                say = f'<span{f("text", CTA)}>{e(b["text"])}</span> {go}'
                a = ("<div", "</div>") if edit else (f'<a href="{q(u)}" target="_blank"', "</a>")
                h = f'{T}><tr><td bgcolor="#f6f8fa" style="background:#f6f8fa;border-radius:9px">{a[0]} style="display:block;padding:11px 14px;font-size:13px;line-height:20px;{al(b)}color:{INK};text-decoration:none">{say}{a[1]}</td></tr></table>'
                out.append(f'<tr><td{f" data-b={chr(34)}{i}{chr(34)}" if edit else ""} style="padding:{top}px 0 0">{h}</td></tr>')
                txt.append(f"{b['text']}: {u}")
                continue
            tag = f'<div{f("text", "Chữ trên nút")}' if edit else f'<a href="{q(u)}" target="_blank"'
            h = f'<table role="presentation" {"align=center" if mid else "width=100%"} cellpadding="0" cellspacing="0"><tr><td align="center" bgcolor="{color}" style="background:{color};border-radius:9px">{tag} style="display:block;padding:11px 24px;font-size:14px;line-height:20px;font-weight:600;color:#ffffff;text-decoration:none">{e(b["text"])}</{"div" if edit else "a"}></td></tr></table>'
            txt.append(f"{b['text']}: {u}")
        elif t == "note":
            top = 12
            h = f'<div{f("text", "Ghi chú nhỏ")} style="font-size:12px;line-height:18px;{al(b)}color:{SUB}">{linked(b["text"])}</div>'
            txt.append(b["text"])
        elif t == "social":
            top, ch = 16, [c for c in public_contacts() if c["href"] not in b["off"]]
            say = f'<div{f("text", HELP)} style="font-size:12px;line-height:18px;text-align:center;color:{SUB}">{e(b["text"] or HELP)}</div>'
            h = " ".join(
                f'<a href="{q(c["href"])}" target="_blank" style="display:inline-block;margin:8px 5px 0;font-size:13px;line-height:22px;color:{INK};text-decoration:none;white-space:nowrap"><img src="/static/img/mail/s-{c["kind"]}.png" width="22" height="22" alt="" style="display:inline-block;border:0;width:22px;height:22px;vertical-align:middle"><span style="padding-left:5px;vertical-align:middle">{e(c["label"])}</span></a>'
                for c in ch
            )
            h = f'{say}<div style="text-align:center">{h}</div>' if h else (f'<div style="font-size:13px;line-height:20px;text-align:center;color:{SUB}">Chưa bật kênh liên hệ nào</div>' if edit else "")
            if ch:
                txt.append(b["text"] or HELP)
            txt.append("\n".join(f"{c['label']}: {c['href']}" for c in ch))
        elif t == "line":
            h = f'<div style="{dash};font-size:0;line-height:0">&nbsp;</div>'
        elif t == "html":
            h = b["code"]
            txt.append(re.sub(r"<[^>]+>", " ", h))
        if h:
            out.append(f'<tr><td{f" data-b={chr(34)}{i}{chr(34)}" if edit else ""} style="padding:{top}px 0 0">{h}</td></tr>')

    foot = f'<p style="margin:14px 0 0;font-size:12px;line-height:18px;color:{SUB};text-align:center"><a href="{{{{unsubscribe_url}}}}" target="_blank" style="color:{SUB};text-decoration:underline">Hủy nhận thư</a></p>'
    pre = re.sub(r"\s+", " ", re.sub(r"\{\{.*?\}\}", "", " ".join(b["text"] for b in blocks if b["t"] == "text")))[:110]
    page = (
        f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><title>{e(subject)}</title></head>'
        f'<body style="margin:0;padding:0;background:#f3f5f8;font-family:{FONT}">{"" if edit else f"<div style={chr(34)}display:none;max-height:0;overflow:hidden{chr(34)}>{e(pre)}</div>"}'
        f'{T} bgcolor="#f3f5f8"><tr><td align="center" style="padding:20px 12px 24px">'
        f'{T} style="max-width:440px;text-align:left"><tr><td bgcolor="#ffffff" style="background:#ffffff;border:1px solid #e6eaf0;border-radius:12px;padding:18px 20px 20px">{T}>{"".join(out)}</table></td></tr><tr><td>{foot}</td></tr></table>'
        "</td></tr></table></body></html>"
    )
    text = "\n\n".join(x for x in (*txt, f"{name}\nHủy nhận thư: {{{{unsubscribe_url}}}}") if x and x.strip())
    return {"html": page, "text": text}


def attach(h: str) -> Any:
    """Ảnh của web trong thư đổi sang ảnh gửi kèm, người nhận thấy ngay cả khi web chưa mở ra ngoài. Trả (html, {tên: file})."""
    files: Dict[str, Any] = {}

    def sub(m: "re.Match[str]") -> str:
        base = config.UPLOAD_DIR if m.group(1) == "/uploads/" else mailtpl.IMG
        p = base / m.group(2)
        if not p.is_file():
            return m.group(0)
        files[p.stem] = p
        return f'src="cid:{p.stem}"'

    return re.sub(r'src="(/uploads/|/static/img/mail/)([\w.-]+)"', sub, h), files


def review(subject: str, d: Dict[str, Any]) -> List[str]:
    """Những điểm dễ bị xếp vào thư rác hoặc hiện lỗi, để người gửi sửa trước. Dựa trên hướng dẫn gửi thư của Gmail."""
    if letter.is_letter(d):
        return letter.review(subject, d)
    b = build(d, subject)
    words = " ".join(str(x.get(k) or "") for x in d["blocks"] for k in ("text", "code")) + " ".join(r["name"] + " " + r["price"] for x in d["blocks"] for r in x.get("rows", []))
    out, al = [], [c for c in subject if c.isalpha()]
    if len(subject) > 60:
        out.append("Tiêu đề dài hơn 60 chữ, điện thoại sẽ cắt bớt")
    if len(al) > 8 and sum(c.isupper() for c in al) > len(al) / 2:
        out.append("Tiêu đề viết hoa nhiều, dễ bị xếp vào thư rác")
    if subject.count("!") > 1 or re.search(r"[$!]{2,}", words):
        out.append("Nhiều dấu chấm than, dễ bị xếp vào thư rác")
    if re.search(r"trúng thưởng|nhận tiền|100% miễn phí|click ngay|bấm ngay kẻo|khẩn cấp|cam kết 100%|kiếm tiền", (subject + " " + words).lower()):
        out.append("Có câu kiểu thư rác (trúng thưởng, khẩn cấp, cam kết 100%), nên viết lại")
    if any(x["t"] == "image" and x["src"] for x in d["blocks"]) and len(re.sub(r"<[^>]+>|\s", "", words)) < 60:
        out.append("Thư gần như chỉ có ảnh, thêm vài câu chữ")
    if re.search(r"https?://(bit\.ly|tinyurl\.com|t\.co|goo\.gl|cutt\.ly|shorturl\.at)/", b["html"], re.I):
        out.append("Có liên kết rút gọn, hộp thư hay chặn loại này")
    if re.search(r'href="http://', b["html"], re.I):
        out.append("Có liên kết http, nên đổi sang https")
    if len(b["html"].encode()) > 100_000:
        out.append("Thư nặng hơn 100 KB, Gmail sẽ cắt phần cuối")
    return out
