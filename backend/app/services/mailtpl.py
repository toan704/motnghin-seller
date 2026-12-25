"""Mẫu thư gửi khách: nội dung mặc định, phần chủ shop sửa được, và khung trình bày dùng chung.

Mỗi mẫu gồm tiêu đề thư, tựa, lời nhắn, chữ trên nút, dòng lưu ý. Bảng chi tiết (mã đơn, số tiền...) do hệ thống điền.
Thư dựng bằng bảng và kiểu ghi thẳng để Gmail, Outlook, điện thoại hiện giống nhau; ảnh gửi kèm (cid) nên không cần tải từ web.
"""

import html
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.core import config, site
from app.core import database as db

IMG = Path(config.STATIC_DIR) / "img" / "mail"
BRAND, INK, SUB, LINE, SOFT = "#e04e08", "#101828", "#5d6b82", "#e9edf2", "#f7f9fb"
GREEN, FONT = "#0b7a3b", "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"

# kind: (sự kiện bật tắt, nhóm hiện trong Cấu hình, tên mẫu, hình con lười, trang mở khi bấm nút, biến dùng được)
KINDS: Dict[str, Dict[str, Any]] = {
    "welcome": {"ev": "welcome", "name": "Tạo tài khoản", "ic": "i-user", "img": "lv", "go": "shop", "vars": ["ten", "shop", "web", "taikhoan"],
                "d": {"subject": "[Tài khoản] Tạo thành công", "title": "Tạo tài khoản thành công", "body": "Bạn nạp ví một lần, sau đó mua là nhận hàng ngay.", "btn": "Vào cửa hàng", "note": ""}},
    "order": {"ev": "order", "name": "Đơn đã giao", "ic": "i-ok", "img": "ok", "go": "history", "vars": ["ten", "shop", "web", "ma", "sanpham", "soluong", "tien"],
              "d": {"subject": "[Đơn hàng] {ma} đã giao", "title": "Đơn hàng đã giao", "body": "Thông tin đăng nhập nằm trong đơn hàng.", "btn": "Xem đơn hàng", "note": "Để an toàn, thư này không kèm mật khẩu."}},
    "order_fail": {"ev": "order", "name": "Đơn không giao được", "ic": "i-back", "img": "sry", "go": "shop", "vars": ["ten", "shop", "web", "ma", "sanpham", "soluong", "tien"],
                   "d": {"subject": "[Hoàn tiền] {tien} vào ví, đơn {ma}", "title": "Đã hoàn tiền vào ví", "body": "Đơn {sanpham} chưa giao được. Tiền đã hoàn đủ vào ví của bạn.", "btn": "Chọn sản phẩm khác", "note": ""}},
    "topup": {"ev": "topup", "name": "Nạp tiền", "ic": "i-wallet", "img": "thx", "go": "shop", "vars": ["ten", "shop", "web", "tien", "thuong", "sodu", "ma"],
              "d": {"subject": "[Nạp tiền] +{tien} vào ví", "title": "Nạp tiền thành công", "body": "", "btn": "Mua hàng", "note": "Không phải bạn nạp? Hãy gửi yêu cầu hỗ trợ."}},
    "restock": {"ev": "restock", "name": "Có hàng lại", "ic": "i-box", "img": "wow", "go": "shop", "vars": ["ten", "shop", "web", "sanpham", "soluong"],
                "d": {"subject": "[Có hàng] {sanpham}", "title": "Đã có hàng trở lại", "body": "{sanpham} vừa có hàng, số lượng có hạn.", "btn": "Mua ngay", "note": ""}},
    "w_reply": {"ev": "warranty", "name": "Phản hồi hỗ trợ", "ic": "i-msg", "img": "open", "go": "support", "vars": ["ten", "shop", "web", "ma", "sanpham", "ghichu"],
                "d": {"subject": "[Hỗ trợ] Phản hồi mới, đơn {ma}", "title": "Yêu cầu hỗ trợ có phản hồi mới", "body": "", "btn": "Xem phản hồi", "note": ""}},
    "w_done": {"ev": "warranty", "name": "Hỗ trợ xong", "ic": "i-done", "img": "ok", "go": "support", "vars": ["ten", "shop", "web", "ma", "sanpham", "ghichu"],
               "d": {"subject": "[Hỗ trợ] Đã xử lý, đơn {ma}", "title": "Yêu cầu hỗ trợ đã xử lý", "body": "Nếu vẫn gặp lỗi, bạn phản hồi trong yêu cầu này.", "btn": "Xem yêu cầu", "note": ""}},
    "w_replace": {"ev": "warranty", "name": "Đổi sản phẩm mới", "ic": "i-swap", "img": "rp", "go": "history", "vars": ["ten", "shop", "web", "ma", "sanpham", "madoi", "ghichu"],
                  "d": {"subject": "[Bảo hành] Đã đổi mới, đơn {ma}", "title": "Đã đổi sản phẩm mới", "body": "{sanpham} mới nằm trong đơn {madoi}.", "btn": "Xem sản phẩm mới", "note": ""}},
    "w_refund": {"ev": "warranty", "name": "Hoàn tiền bảo hành", "ic": "i-wallet", "img": "rf", "go": "topup", "vars": ["ten", "shop", "web", "ma", "sanpham", "tien", "ghichu"],
                 "d": {"subject": "[Hoàn tiền] {tien} vào ví, đơn {ma}", "title": "Đã hoàn tiền vào ví", "body": "Hoàn theo chính sách bảo hành.", "btn": "Xem ví", "note": ""}},
    "w_reject": {"ev": "warranty", "name": "Chưa duyệt bảo hành", "ic": "i-no", "img": "rej", "go": "support", "vars": ["ten", "shop", "web", "ma", "sanpham", "ghichu"],
                 "d": {"subject": "[Bảo hành] Chưa đủ điều kiện, đơn {ma}", "title": "Chưa đủ điều kiện bảo hành", "body": "Chúng tôi đã kiểm tra, yêu cầu này chưa thuộc phạm vi bảo hành.", "btn": "Phản hồi yêu cầu", "note": ""}},
    "bulk": {"ev": "", "name": "Thư gửi hàng loạt", "ic": "i-news", "img": "lol", "go": "shop", "vars": ["ten", "shop", "web"],
             "d": {"subject": "[Tin mới] {shop}", "title": "Tin mới từ {shop}", "body": "", "btn": "Vào cửa hàng", "note": "Không muốn nhận tin nữa, bạn trả lời thư này."}},
}
# Dòng hiện thành số lớn ở đầu thư, không lặp lại trong bảng
HOT = {"topup": "Số tiền nạp", "order_fail": "Hoàn vào ví", "w_refund": "Hoàn vào ví"}
KINDS_ALL: Dict[str, Dict[str, Any]] = dict(KINDS)
# Thư báo cho chủ shop: cùng khung, không sửa trong Cấu hình
OWNER = {"ev": "", "name": "Báo cho bạn", "ic": "i-bell", "img": "", "go": "admin", "vars": [], "d": {"subject": "", "title": "", "body": "", "btn": "Mở trang quản trị", "note": ""}}
KINDS_ALL["owner"] = OWNER
# Nhãn đầu tiêu đề: nhìn hộp thư là biết loại thư, kể cả khi chủ shop tự sửa tiêu đề
TAG = {"welcome": "Tài khoản", "order": "Đơn hàng", "order_fail": "Hoàn tiền", "topup": "Nạp tiền", "restock": "Có hàng", "w_reply": "Hỗ trợ", "w_done": "Hỗ trợ", "w_replace": "Bảo hành", "w_refund": "Hoàn tiền", "w_reject": "Bảo hành"}
OWNER_TAG = {"order": "Đơn hàng", "topup": "Nạp tiền", "expired": "Nạp tiền", "bank": "Ngân hàng", "stock": "Kho hàng", "cost": "Giá nhập", "supplier": "Nguồn hàng", "warranty": "Hỗ trợ", "risk": "Rủi ro", "newuser": "Khách hàng", "security": "Bảo mật", "unmatched": "Tiền chưa khớp", "fail": "Đơn hàng", "short": "Đơn hàng", **dict.fromkeys(("team_new", "team_soon", "team_fund"), "Nhóm")}
FIELDS = {"subject": 120, "title": 90, "body": 1200, "btn": 30, "note": 300}
COMMON = {"hello": "Chào {ten}.", "about": "", "contact": False, "sticker": True}
SAMPLE = {"ten": "Minh Anh", "ma": "MN2612221030", "sanpham": "CapCut Pro 30 ngày", "soluong": "1", "tien": "200.000đ", "thuong": "4.000đ", "sodu": "254.000đ", "taikhoan": "minhanh@gmail.com", "madoi": "MN2612221045", "ghichu": "Bạn thử đăng xuất rồi đăng nhập lại giúp chúng tôi nhé."}


def sample_rows(kind: str) -> List[Tuple[str, str]]:
    s = SAMPLE
    r = {
        "welcome": [("Tài khoản", s["taikhoan"])],
        "order": [("Mã đơn", s["ma"]), ("Sản phẩm", s["sanpham"]), ("Số lượng", s["soluong"]), ("Bảo hành", "30 ngày"), ("Tổng tiền", s["tien"])],
        "order_fail": [("Mã đơn", s["ma"]), ("Sản phẩm", s["sanpham"]), ("Hoàn vào ví", s["tien"])],
        "topup": [("Số tiền nạp", s["tien"]), ("Thưởng", s["thuong"]), ("Mã giao dịch", "NAP80A048C8"), ("Số dư ví", s["sodu"])],
        "restock": [("Sản phẩm", s["sanpham"]), ("Còn", "25")],
        "w_replace": [("Đơn gốc", s["ma"]), ("Đơn mới", s["madoi"])],
        "w_refund": [("Mã đơn", s["ma"]), ("Hoàn vào ví", s["tien"])],
    }
    return r.get(kind, [("Mã đơn", s["ma"]), ("Sản phẩm", s["sanpham"])] if kind.startswith("w_") else [])


def clean(d: Any) -> Dict[str, str]:
    d = d if isinstance(d, dict) else {}
    return {k: str(d[k] or "").replace("\r", "").strip()[:n] for k, n in FIELDS.items() if k in d}


def clean_common(d: Any) -> Dict[str, Any]:
    d = d if isinstance(d, dict) else {}
    out: Dict[str, Any] = {k: str(d[k] or "").strip()[:200] for k in ("hello", "about") if k in d}
    out.update({k: bool(d[k]) for k in ("contact", "sticker") if k in d})
    return out


def get(kind: str) -> Dict[str, str]:
    saved = (db.get_section("mail").get("tpl") or {}).get(kind) or {}
    base = dict(KINDS_ALL[kind]["d"])
    base.update({k: v for k, v in clean(saved).items() if v or k in ("note", "btn")})
    return base


def common() -> Dict[str, Any]:
    return {**COMMON, **clean_common(db.get_section("mail").get("tpl_common") or {})}


def owner(subject: str, lines: List[str]) -> Dict[str, Any]:
    safe = [re.sub(r"[{}]", "", x) for x in lines if x.strip()]
    return render("owner", {}, None, {"subject": subject, "title": safe[0] if safe else subject, "body": "\n".join(safe[1:])}, {"hello": "", "about": "", "contact": False, "sticker": False})


def fill(t: str, v: Dict[str, Any]) -> str:
    return re.sub(r"\{([a-z]+)\}", lambda m: str(v[m.group(1)]) if v.get(m.group(1)) not in (None, "") else "", t or "").strip()


def contacts() -> List[Tuple[str, str, str]]:
    """Kênh phụ ngoài khung Hỗ trợ trên web: (tên, liên kết, tên hình)."""
    s = db.get_section("shop")
    out = []
    z, t, p = (str(s.get(k) or "").strip() for k in ("zalo", "telegram", "phone"))
    if z:
        u = z if re.match(r"https?:", z) else ("https://zalo.me/" + re.sub(r"\D", "", z) if re.sub(r"\D", "", z) else "")
        if u:
            out.append(("Zalo", u, "c-zalo"))
    if t:
        out.append(("Telegram", t if re.match(r"https?:", t) else "https://t.me/" + t.lstrip("@"), "c-tele"))
    if p:
        out.append(("Gọi", "tel:" + re.sub(r"[^\d+]", "", p), "c-call"))
    return out


def render(kind: str, data: Optional[Dict[str, Any]] = None, rows: Optional[List[Tuple[str, str]]] = None, over: Optional[Dict[str, Any]] = None, over_common: Optional[Dict[str, Any]] = None, preview: bool = False) -> Dict[str, Any]:
    """Trả về {subject, html, text, images}. preview=True thì ảnh trỏ thẳng về web để xem trong trình duyệt.

    Không lặp logo và tên cửa hàng ở đầu thư: hộp thư đã hiện sẵn ảnh đại diện và tên người gửi.
    """
    k = KINDS_ALL[kind]
    shop = db.get_section("shop")
    name = shop.get("name") or "motnghin"
    t = {**get(kind), **clean(over or {})}
    c = {**common(), **clean_common(over_common or {})}
    v = {"shop": name, "ten": "bạn", "web": site.base(), **(data or {})}
    e = html.escape
    q = lambda u: html.escape(u, quote=True)  # noqa: E731
    imgs: Dict[str, Path] = {}

    def src(n: str) -> str:
        p = IMG / f"{n}.png"
        if not n or not p.exists():
            return ""
        if preview:
            return f"/static/img/mail/{n}.png"
        imgs[n] = p
        return f"cid:{n}"

    subject = re.sub(r"\s+", " ", fill(t["subject"], v)) or name
    if TAG.get(kind) and not subject.startswith("["):
        subject = f"[{TAG[kind]}] {subject}"
    title, note, btn = fill(t["title"], v), fill(t["note"], v), t["btn"].strip()
    base = site.base()
    url = f"{base}/#{k['go']}"
    ps = [x for x in (fill(x, v) for x in re.split(r"\n+", t["body"])) if x]
    hello = fill(c["hello"], v).rstrip(" ,.!")
    if hello and ps:
        ps[0] = f"{hello}. {ps[0]}"
    quote = str(v.get("ghichu") or "").strip() if kind.startswith("w_") else ""
    rs = [(a, str(b)) for a, b in (rows or []) if b not in (None, "")]
    big = next((b for a, b in rs if a == HOT.get(kind)), "")
    if big:
        rs = [(a, b) for a, b in rs if a != HOT[kind]]

    pic = src(k["img"]) if c["sticker"] and k["img"] else ""
    icon = "" if pic else src(k["ic"])  # chỉ đính kèm ảnh có dùng trong thư, nếu không hộp thư sẽ hiện ảnh thừa ở cuối
    top = f'<img src="{pic}" width="112" alt="" style="display:block;border:0;width:112px;height:auto">' if pic else f'<img src="{icon}" width="52" height="52" alt="" style="display:block;border:0;width:52px;height:52px">' if icon else ""
    B = f'<div style="padding:0 0 18px">{top}</div>' if top else ""
    B += f'<h1 style="margin:0;font-size:24px;line-height:32px;font-weight:700;letter-spacing:-.01em;color:{INK}">{e(title)}</h1>'
    if big:
        B += f'<div style="padding:8px 0 0;font-size:36px;line-height:44px;font-weight:700;letter-spacing:-.02em;color:{GREEN}">+{e(big)}</div>'
    B += "".join(f'<p style="margin:10px 0 0;font-size:16px;line-height:25px;color:#344054">{e(x)}</p>' for x in ps)
    if quote:
        B += f'<div style="margin:16px 0 0;padding:14px 16px;background:{SOFT};border-radius:12px;font-size:16px;line-height:25px;color:{INK}">{e(quote[:600])}</div>'
    if rs:
        cell = f"padding:12px 0;border-bottom:1px solid {LINE};font-size:15px;line-height:22px"
        B += f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:20px 0 0;border-top:1px solid {LINE}">' + "".join(
            f'<tr><td style="{cell};color:{SUB};white-space:nowrap;padding-right:16px">{e(a)}</td><td align="right" style="{cell};color:{INK};font-weight:600">{e(b)}</td></tr>' for a, b in rs
        ) + "</table>"
    if btn:
        B += f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:26px 0 0"><tr><td align="center" bgcolor="{BRAND}" style="background:{BRAND};border-radius:12px"><a href="{q(url)}" target="_blank" style="display:block;padding:14px 20px;font-size:16px;line-height:22px;font-weight:700;color:#ffffff;text-decoration:none">{e(btn)}</a></td></tr></table>'
    if note:
        B += f'<p style="margin:14px 0 0;font-size:14px;line-height:21px;color:{SUB}">{e(note)}</p>'

    ct = contacts() if c["contact"] else []
    help_ = ""
    own = k["go"] == "support"  # nút chính đã mở khung Hỗ trợ thì không nhắc lại
    if kind != "owner" and (ct or not own):
        ics = "".join(f'<td style="padding-left:10px"><a href="{q(u)}" target="_blank" title="{e(a)}"><img src="{src(i)}" width="36" height="36" alt="{e(a)}" style="display:block;border:0;width:36px;height:36px"></a></td>' for a, u, i in ct)
        ask = "Kênh liên hệ khác" if own else f'Cần hỗ trợ? <a href="{q(base)}/#support" target="_blank" style="color:#c2410c;font-weight:600;text-decoration:none">Gửi yêu cầu hỗ trợ</a>'
        help_ = f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:28px 0 0;border-top:1px solid {LINE}"><tr><td style="padding:18px 0 0;font-size:15px;line-height:22px;color:{SUB}">{ask}</td><td align="right" style="padding:18px 0 0"><table role="presentation" cellpadding="0" cellspacing="0"><tr>{ics}</tr></table></td></tr></table>'
    host = re.sub(r"^https?://", "", base)
    ft = " &nbsp; ".join(x for x in [*([f'<a href="{q(base)}" target="_blank" style="color:{SUB};text-decoration:none">{e(host)}</a>'] if site.is_public(host) else []), *(e(str(shop.get(x))) for x in ("company", "address") if shop.get(x))])
    about = fill(c["about"], v)
    foot = f'<p style="margin:22px 0 0;font-size:13px;line-height:20px;color:{SUB}">{e(about) + "<br>" if about else ""}{ft}</p>'
    pre = (big and f"+{big}. ") + (ps[0] if ps else quote or title)
    page = f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light"><title>{e(subject)}</title></head><body style="margin:0;padding:0;background:#ffffff;font-family:{FONT}"><div style="display:none;max-height:0;overflow:hidden;opacity:0">{e(pre[:120])}</div><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#ffffff"><tr><td align="center" style="padding:32px 20px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:500px;text-align:left"><tr><td style="font-family:{FONT}">{B}{help_}{foot}</td></tr></table></td></tr></table></body></html>'
    text = "\n\n".join([title] + ([f"+{big}"] if big else []) + ps + ([quote] if quote else []) + (["\n".join(f"{a}: {b}" for a, b in rs)] if rs else []) + ([f"{btn}: {url}"] if btn else []) + ([note] if note else []) + ["\n".join([f"Hỗ trợ: {base}/#support"] + [f"{a}: {u}" for a, u, _ in ct] + [name, base])])
    return {"subject": subject, "html": page, "text": text, "images": imgs}
