"""Đổi dòng nhật ký thô thành chữ đọc được: mã số thành tên sản phẩm, nguồn, khách."""

import json
import re
from typing import Any, Dict, List

from app.core import database as db

SEC = {"contacts": "Kênh liên hệ", "risk": "An toàn mua hàng", "pricing": "Giá bán", "shop": "Cửa hàng", "bank": "Thanh toán", "wallet": "Ví và thưởng", "ops": "Bán hàng", "telegram": "Telegram", "mail": "Email", "splash": "Màn hình chào", "acct": "Giao tài khoản", "stk": "Sticker", "google": "Đăng nhập Google", "agent": "API", "promo": "Khuyến mãi", "site": "Tên miền", "guard": "Quy tắc mua hàng", "audit": "Nhật ký"}
FIELD = {"name": "tên", "description": "mô tả", "warranty_days": "bảo hành", "enabled": "bật bán", "on": "bật bán", "off": "tắt bán", "image": "ảnh", "icon": "biểu tượng", "max_qty": "số tối đa", "max_cost": "giá nhập tối đa", "route": "cách chọn nguồn", "retail_mode": "cách tính giá", "retail_pct": "phần trăm lãi", "retail_fixed": "giá cố định", "price_rule": "quy tắc giá", "sources": "nguồn", "blocked": "khóa", "note": "ghi chú", "phone": "điện thoại", "full_name": "tên", "email": "email", "url": "địa chỉ", "key": "khóa API", "priority": "ưu tiên", "warn_below": "mức báo ví", "contact": "liên hệ", "category": "danh mục", "badges": "nhãn"}


def _names(table: str, col: str, ids: List[int]) -> Dict[int, str]:
    out: Dict[int, str] = {}
    for i in range(0, len(ids), 400):
        part = ids[i : i + 400]
        for r in db.q(f"SELECT id, {col} n FROM {table} WHERE id IN ({','.join('?' * len(part))})", tuple(part)):
            out[r["id"]] = r["n"]
    return out


def _kind(action: str) -> str:
    if action.startswith(("guide.", "product.", "cat.attach", "cat.detach", "risk.")):
        return "p"
    if action.startswith("supplier."):
        return "s"
    if action.startswith("item.use.bulk"):
        return "s"
    if action.startswith("item."):
        return "i"
    if action.startswith(("user.", "wallet.", "api.")):
        return "u"
    return ""


def _fields(d: str) -> str:
    try:
        ks = list(json.loads(d)) if d.startswith("{") else d.split(",")
    except ValueError:
        ks = re.findall(r'"(\w+)":', d)
    seen = list(dict.fromkeys(FIELD.get(k.strip(), "") for k in ks))
    t = ", ".join(x for x in seen if x)
    return t[:1].upper() + t[1:]


def rows(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    need: Dict[str, set] = {"p": set(), "s": set(), "i": set(), "u": set()}
    for a in items:
        k = _kind(a["action"])
        if k:
            need[k].update(int(x) for x in str(a["target"] or "").split(",") if x.strip().isdigit())
    nm = {
        "p": _names("products", "name", list(need["p"])),
        "s": _names("suppliers", "name", list(need["s"])),
        "i": _names("supplier_items", "title", list(need["i"])),
        "u": _names("users", "username", list(need["u"])),
    }
    skus = {r["sku"]: r["name"] for r in db.q("SELECT sku, name FROM products")}
    gone = {"p": "Sản phẩm đã xóa", "s": "Nguồn đã xóa", "i": "Mặt hàng đã gỡ", "u": "Khách đã xóa"}
    out = []
    for a in items:
        act, tg, dt = a["action"], str(a["target"] or ""), str(a["detail"] or "")
        k, names, obj, info = _kind(act), [], tg, dt
        ids = [int(x) for x in tg.split(",") if x.strip().isdigit()]
        if act == "settings.update":
            obj, info = ", ".join(SEC.get(x, x) for x in (tg or dt).split(",") if x), ""
        elif act == "audit.keep":
            obj, info = ("Mãi mãi" if tg == "0" else f"{tg} ngày"), ""
        elif act.startswith("team."):
            obj, info = {"meet": "Họp", "task": "Việc", "off": "Nghỉ", "sick": "Bệnh", "free": "Rảnh"}.get(tg, "Lịch nhóm" if tg.isdigit() or not tg else tg), f"{dt[8:]}/{dt[5:7]}" if len(dt) == 10 else ""
        elif act.startswith("fund.") and act != "fund.del":
            obj, info = {"in": "Góp tiền", "out": "Trả lại tiền", "": "Kỳ đang chạy"}.get(tg, tg), f"{int(dt):,}đ".replace(",", ".") if dt.isdigit() else dt
        elif act == "fund.del":
            obj = "Quỹ thử nguồn"
        elif act.startswith("book.") or act in ("share.close", "share.cost"):
            info = f"{int(dt):,}đ".replace(",", ".") if re.fullmatch(r"-?\d+", dt) else dt
        elif act == "contacts.update":
            obj, info = "Trang khách", dt
        elif act == "js.error":
            obj, info = "Trình duyệt", dt
        elif act == "cat.local_del":
            obj, info = "1 tài khoản", ""
        elif act == "mail.test":
            obj, info = tg, "Đã gửi" if dt == "ok" else dt
        elif act == "mail.tpl":
            from app.services import mailtpl

            obj, info = (mailtpl.KINDS.get(tg) or {}).get("name", "Phần chung"), ""
        elif act == "product.update":
            obj, info = skus.get(tg, tg), _fields(dt)
        elif act in ("user.update", "supplier.update"):
            obj, info = nm[k].get(ids[0], gone[k]) if ids else tg, _fields(dt)
        elif act.startswith("product.bulk.") and re.match(r"\d+\|", dt):
            n, info = dt.split("|", 1)
            obj = f"{n} sản phẩm"
        elif k and ids:
            names = [nm[k][i] for i in ids if i in nm[k]]
            if len(ids) > 1:
                obj = f"Hơn {len(ids) - 1} sản phẩm" if len(tg) >= 200 else f"{len(ids)} sản phẩm"
                info = ", ".join(names) or ""
            else:
                obj = names[0] if names else gone[k]
                if act == "product.delete" and dt and dt not in ("deleted", "archived"):
                    obj, info = dt, ""
                elif act in ("product.delete", "supplier.create", "cat.detach", "product.split", "item.map"):
                    info = ""
                elif act == "product.stock":
                    info = dt.replace("+", "") + " tài khoản"
                elif act == "product.create":
                    obj, info = dt or obj, ""
        out.append({"id": a["id"], "at": a["created_at"], "actor": {"client": "Khách", "webhook": "Ngân hàng", "system": "Hệ thống"}.get(a["actor"], a["actor"]), "action": act, "obj": obj, "info": info})
    return out
