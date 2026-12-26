"""Rà cấu hình và sản phẩm trước khi bán thật (D-256). Chỉ đọc, không tự sửa gì. Mỗi mục: mức, tiêu đề, chi tiết, nơi bấm vào sửa."""

import re
from typing import Any, Dict, List

from app.core import config, security
from app.core import database as db
from app.core.text import fmt
from app.core import site
from app.services.catalog import TRIAL_SKU, _affordable, catalog, sellable

SHORT = re.compile(r"(?<![a-z])(bhf|kbh|fw|nw|bh|reg|pre-?ord)(?![a-z])", re.I)  # chữ viết tắt của nguồn, khách đọc không hiểu


def _names(rows: List[Dict[str, Any]], n: int = 3) -> str:
    a = [r["name"] for r in rows]
    return ", ".join(a[:n]) + (f" và {len(a) - n} món khác" if len(a) > n else "")


def _accounts(add) -> None:
    weak = [r["username"] for r in db.q("SELECT username, pass_hash FROM users WHERE role='admin' AND blocked=0") if any(security.check_password(p, r["pass_hash"]) for p in {"admin123", config.ADMIN_PASS})]
    if weak:
        add("bad", "Mật khẩu quản trị còn mặc định", ", ".join(weak) + ". Đăng nhập từng tài khoản rồi đổi trong trang Tài khoản.", "acc")


def _goods(add) -> List[Dict[str, Any]]:
    rows = [p for p in catalog() if p["enabled"] and p["status"] == "active" and not p["paused"] and not str(p["sku"]).startswith(TRIAL_SKU)]
    live = [p for p in rows if sellable(p)]
    pid = lambda l: f"p:{l[0]['id']}"  # noqa: E731
    if not live:
        add("bad", "Chưa có sản phẩm nào khách mua được", "Gắn nguồn cho sản phẩm rồi bật bán.", "products")
    bare = [p for p in rows if not p["sources"]]
    if bare:
        add("warn", f"{len(bare)} sản phẩm chưa gắn nguồn", _names(bare) + ". Khách đang thấy chữ Sắp có, chưa mua được.", pid(bare))
    w = db.get_section("wallet")
    bonus = max([float(w.get("bonus_default") or 0)] + [float(t.get("pct") or 0) for t in w.get("tiers") or []])
    lose = [p for p in live if p["cost"] and p["retail_price"] / (1 + bonus / 100) <= p["cost"]]
    if lose:
        add("bad", f"{len(lose)} sản phẩm bán lỗ khi khách nạp có thưởng", f"{_names(lose)}. Thưởng nạp cao nhất {bonus:g}%, lớn hơn phần lãi.", pid(lose))
    odd = []
    for p in live:
        cs = [s["cost"] for s in p["sources"] if s["usable"]]
        if cs and max(cs) >= p["retail_price"]:
            odd.append({**p, "name": f"{p['name']} bán {fmt(p['retail_price'])}, nguồn khác nhập {fmt(max(cs))}"})
    if odd:
        add("bad", f"{len(odd)} sản phẩm có giá bán theo nguồn rẻ bất thường", _names(odd, 2) + ". Kiểm tra lại giá nhập của nguồn rẻ, nhất là Kho riêng.", pid(odd))
    names = [p for p in live if SHORT.search(p["name"])]
    if names:
        add("warn", f"{len(names)} tên sản phẩm còn chữ viết tắt của nguồn", _names(names) + ". Đặt lại tên cho khách dễ hiểu.", pid(names))
    war = [p for p in live if not p["warranty_days"]]
    if war:
        add("warn", f"{len(war)} sản phẩm đang ghi không bảo hành", _names(war) + ". Khách sẽ không gửi được yêu cầu đổi hàng.", pid(war))
    desc = [p for p in live if not str(p["description"] or "").strip()]
    if desc:
        add("warn", f"{len(desc)} sản phẩm chưa có mô tả", _names(desc) + ".", pid(desc))
    dry = [p for p in live if p["stock"] > 0 and _affordable([s for s in p["sources"] if s["usable"]], p["retail_price"]) <= 0]
    if dry:
        wait = db.get_section("ops").get("short") == "wait"
        add("bad", "Ví nguồn không đủ tiền mua hàng", _names(dry) + (". Khách trả tiền xong sẽ phải chờ tới khi bạn nạp ví nguồn." if wait else ". Khách bấm mua sẽ bị từ chối."), "sup")
    return live


def checks() -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    add = lambda lv, t, d, go: out.append({"lv": lv, "t": t, "d": d, "go": go})  # noqa: E731
    _accounts(add)
    _goods(add)
    b = db.get_section("bank")
    if not b.get("account") or not b.get("owner"):
        add("bad", "Chưa có tài khoản nhận tiền", "Khách chưa nạp được tiền.", "bank")
    elif not ((b.get("vcb_login") and b.get("vcb_pass")) or b.get("webhook_token")):
        add("bad", "Chưa nối đọc giao dịch ngân hàng", "Khách chuyển tiền rồi nhưng ví không tự cộng.", "bank")
    else:
        from app.jobs.scheduler import BANK_ERR

        if BANK_ERR["msg"]:
            add("bad", "Không đọc được giao dịch ngân hàng", BANK_ERR["msg"][:160], "bank")
    sup = db.q("SELECT name, last_error FROM suppliers WHERE enabled=1 AND status='err' AND kind NOT IN ('trial','demo')")
    if sup:
        add("warn", f"{len(sup)} nguồn đang lỗi", ", ".join(x["name"] for x in sup[:4]) + ". " + str(sup[0]["last_error"] or "")[:90], "sup")
    tg, m = db.get_section("telegram"), db.get_section("mail")
    if not (tg.get("on") and tg.get("token") and tg.get("chat_id")) and not (m.get("on") and m.get("owner")):
        add("warn", "Chưa có kênh báo cho bạn khi vắng mặt", "Nối Telegram hoặc Gmail để biết khi có đơn lỗi, tiền chưa khớp.", "tg")
    if not (m.get("on") and m.get("user") and m.get("pass")):
        add("warn", "Chưa nối Gmail gửi thư cho khách", "Khách quên mật khẩu sẽ không nhận được thư.", "tg")
    s = db.get_section("shop")
    if s.get("maintenance"):
        add("bad", "Web đang bật bảo trì", "Khách chưa mua được hàng.", "open")
    if not (s.get("zalo") or s.get("telegram") or s.get("contacts")):
        add("warn", "Chưa có kênh liên hệ cho khách", "Thêm Zalo hoặc Telegram.", "contact")
    if not site.base().startswith("https://"):
        add("bad", "Địa chỉ web chưa phải https", "Nối tên miền để khách đăng nhập và nạp tiền an toàn.", "dom")
    return sorted(out, key=lambda x: x["lv"] != "bad")
