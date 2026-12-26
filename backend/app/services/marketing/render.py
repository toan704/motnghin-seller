"""Mẫu thư: ghép phiếu báo giá (design.py) với tiêu đề, điền {{web}} và đường hủy nhận cho từng người."""

import html
import json
import re
from typing import Any, Dict, List, Optional

from app.core import database as db
from app.core import site
from app.core.errors import BizError
from app.services.marketing import design, letter, schema, wholelink

VARS = ("ten", "nguoi_gui", "web", "organization_name", "department", "cohort", "product_name", "price", "unsubscribe_url")
_RX = re.compile(r"\{\{\s*([a-z_]+)\s*\}\}")
# Thiếu thông tin thì dùng câu trung tính để thư vẫn đọc tự nhiên
FALLBACK = {"organization_name": "trường của bạn", "department": "ngành của bạn", "cohort": "khóa của bạn"}
MIN_FOOT = '<p style="margin-top:28px;color:#868e96;font-size:12px">Bạn không muốn nhận thư này nữa? <a href="{{unsubscribe_url}}" style="color:#868e96">Hủy nhận thư</a></p>'
FOOT = '<p style="color:#868e96;font-size:12px">Không muốn nhận thư nữa? <a href="{{unsubscribe_url}}">Hủy nhận thư</a></p>'


def to_text(h: str) -> str:
    """HTML đơn giản của mẫu cũ thành chữ thường. Dòng hủy nhận bỏ đi vì máy chủ tự gắn; mẫu phức tạp (bảng, ảnh) giữ nguyên HTML."""
    if re.search(r"<(table|img|style|div)\b", h or "", re.I):
        return h
    h = re.sub(r"<p[^>]*>(?:(?!</p>).)*\{\{\s*unsubscribe_url\s*\}\}.*?</p>", "", h or "", flags=re.S)
    h = re.sub(r"<br\s*/?>", "\n", re.sub(r"</p>\s*", "\n\n", h))
    return html.unescape(re.sub(r"<[^>]+>", "", h)).strip()


def unsub_url(token: str) -> str:
    return f"{site.base()}/api/marketing/unsub/{token}"


def _fill(s: str, v: Dict[str, str], esc: bool) -> str:
    return _RX.sub(lambda m: (html.escape(v.get(m.group(1), "")) if esc else v.get(m.group(1), "")), s)


def values(contact: Optional[Dict[str, Any]], org_name: str, camp_vars: Dict[str, Any], sender: str = "") -> Dict[str, str]:
    c = contact or {}
    v = {
        "ten": _first(c.get("name")) or "bạn",
        "nguoi_gui": sender.strip() or design.shop_name(),
        "web": site.base(),
        "organization_name": org_name or FALLBACK["organization_name"],
        "department": c.get("department") or FALLBACK["department"],
        "cohort": c.get("cohort") or FALLBACK["cohort"],
        "product_name": str(camp_vars.get("product_name") or "").strip(),
        "price": str(camp_vars.get("price") or "").strip(),
        "unsubscribe_url": unsub_url(c.get("unsub_token") or "preview") if c else unsub_url("preview"),
    }
    return v


def _first(name: Any) -> str:
    """Tên gọi trong lời chào: người Việt gọi bằng chữ cuối của họ tên."""
    ws = re.sub(r"[^\w\s]", " ", str(name or "")).split()
    return ws[-1][:20].capitalize() if ws and not re.search(r"\d", ws[-1]) and len(ws[-1]) > 1 else ""


def compile_(subject: str, data: Dict[str, Any], edit: bool = False) -> Dict[str, Any]:
    d = design.clean(data)
    b = design.build(d, subject, edit)
    return {"subject": letter.fill_price(subject) if letter.is_letter(d) else subject, "body_html": b["html"], "text": b["text"], "files": d.get("files") or [], "letter": letter.is_letter(d)}


def render(tpl: Dict[str, Any], v: Dict[str, str], run: Optional[int] = None) -> Dict[str, str]:
    """run là số đợt: có thì bấm đâu trong thư cũng mở web và biết khách đến từ đợt nào."""
    body = tpl["body_html"]
    if not re.search(r"\{\{\s*unsubscribe_url\s*\}\}", body):
        body = re.sub(r"</body>|$", lambda m: (MIN_FOOT if tpl.get("letter") else FOOT) + m.group(0), body, count=1, flags=re.I)  # thư nào cũng có đường hủy nhận
    subject = re.sub(r"\s+", " ", _fill(tpl["subject"], v, False)).strip()[:200]
    h = _fill(body, v, True)
    text = _fill(tpl.get("text") or "", v, False)
    if not text:
        text = re.sub(r"<(style|head|script)\b.*?</\1>", "", h, flags=re.S | re.I)
        text = re.sub(r"<a [^>]*href=\"([^\"]+)\"[^>]*>(.*?)</a>", r"\2 (\1)", text, flags=re.S)
        text = re.sub(r"\n{3,}", "\n\n", html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</p>|</div>|</tr>|<br\s*/?>", "\n", text)))).strip()
    if not re.search(r"<body\b", h, re.I):
        h = f'<div style="font:14px/1.6 {design.FONT};color:#1c1c1e;max-width:560px">{h}</div>'
    if run is not None:
        h, text = wholelink.wrap(h, site.base(), run), wholelink.text(text, site.base(), run)
    return {"subject": subject, "html": h, "text": text, "files": tpl.get("files") or []}


# ---- quản lý mẫu ----

def templates() -> List[Dict[str, Any]]:
    schema.ensure()
    v = values(None, "", {})
    n = {r["t"]: r for r in db.q("SELECT k.template_id t, COALESCE(SUM(k.stats_sent),0) sent, MAX(k.created_at) at FROM campaigns k GROUP BY 1")}
    say = {r["t"]: r["n"] for r in db.q("SELECT k.template_id t, COUNT(DISTINCT b.contact_id) n FROM box_threads b JOIN campaigns k ON k.id=b.campaign_id WHERE b.got>0 AND b.trash=0 GROUP BY 1")}
    return [{**_view(r, v), "sent": (n.get(r["id"]) or {}).get("sent", 0), "used_at": (n.get(r["id"]) or {}).get("at") or 0, "replied": say.get(r["id"], 0)} for r in db.q("SELECT id, name, subject, data FROM email_templates ORDER BY data LIKE '%\"group\": \"Mẫu cũ\"%', id")]


def _view(r: Dict[str, Any], v: Dict[str, str]) -> Dict[str, Any]:
    d = design.clean(json.loads(r["data"]))
    m = render(compile_(r["subject"], d), v)
    return {"id": r["id"], "name": r["name"], "subject": r["subject"], "data": d, "group": d.get("group") or "Của bạn", "html": m["html"], "show": m["subject"]}


def template(i: int) -> Dict[str, Any]:
    """Mẫu sẵn sàng để gửi."""
    schema.ensure()
    r = db.one("SELECT * FROM email_templates WHERE id=?", (int(i),))
    if not r:
        raise BizError(404, "Không tìm thấy mẫu thư")
    return {"id": r["id"], "name": r["name"], **compile_(r["subject"], json.loads(r["data"]))}


def check(d: Dict[str, Any]) -> Dict[str, Any]:
    subject, data = re.sub(r"\s+", " ", str(d.get("subject") or "")).strip()[:200], design.clean(d.get("data"))
    if not subject:
        raise BizError(400, "Nhập tiêu đề thư")
    if design.empty(data):
        raise BizError(400, "Nhập nội dung thư")
    bad = sorted({x for x in _RX.findall(subject + json.dumps(data, ensure_ascii=False))} - set(VARS))
    if bad:
        raise BizError(400, "Không có mục {{" + "}}, {{".join(bad) + "}}. Dùng nút Chèn trên thanh soạn thư")
    return {"subject": subject, "data": data}


def save_template(d: Dict[str, Any], tid: int = 0) -> Dict[str, Any]:
    schema.ensure()
    t = check(d)
    name, data = str(d.get("name") or "").strip()[:80] or t["subject"][:80], json.dumps(t["data"], ensure_ascii=False)
    if tid:
        template(tid)
        db.ex("UPDATE email_templates SET name=?, subject=?, data=?, updated_at=? WHERE id=?", (name, t["subject"], data, db.now(), tid))
    else:
        tid = db.ex("INSERT INTO email_templates(name, subject, body_html, data, updated_at) VALUES(?,?,'',?,?)", (name, t["subject"], data, db.now()))
    return _view(db.one("SELECT id, name, subject, data FROM email_templates WHERE id=?", (tid,)), values(None, "", {}))


def delete_template(tid: int) -> None:
    template(tid)
    if db.one("SELECT 1 FROM campaigns WHERE template_id=? AND status IN ('running','paused')", (tid,)):
        raise BizError(400, "Lượt gửi đang chạy dùng mẫu này, xong rồi mới xóa được")
    db.ex("DELETE FROM email_templates WHERE id=?", (tid,))
