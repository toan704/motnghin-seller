"""Khóa API của đại lý: phát khóa, kiểm khóa, giới hạn lượt gọi. Khóa chỉ lưu dạng băm, hiện đầy đủ đúng một lần."""

import ipaddress
import secrets
from typing import Any, Dict, List

from app.core import database as db
from app.core import security
from app.core.errors import BizError

# Khóa của bản API rất cũ (can_buy = -1) không có quyền rõ ràng nên không bao giờ được chấp nhận
MAX_KEYS = 1  # mỗi tài khoản một khóa; ai đang có nhiều khóa từ trước vẫn dùng được cho tới khi đổi khóa
TRY = "KHOA_CUA_BAN"  # chữ giữ chỗ trong Swagger: gọi thử bằng phiên đăng nhập, chưa cần dán khóa
PREFIX = "mn_"


def conf() -> Dict[str, Any]:
    return db.get_section("agent")


def clean_ips(v: Any) -> str:
    out: List[str] = []
    for x in str(v or "").replace(";", ",").replace("\n", ",").replace(" ", ",").split(","):
        x = x.strip()
        if not x:
            continue
        try:
            out.append(str(ipaddress.ip_network(x, strict=False)) if "/" in x else str(ipaddress.ip_address(x)))
        except ValueError:
            raise BizError(400, f"Địa chỉ IP không đúng: {x[:40]}", "bad_ip")
    if len(out) > 20:
        raise BizError(400, "Tối đa 20 địa chỉ IP", "bad_ip")
    return ",".join(dict.fromkeys(out))


def ip_ok(allow: str, ip: str) -> bool:
    if not allow:
        return True
    try:
        a = ipaddress.ip_address(ip)
        return any(a in ipaddress.ip_network(x, strict=False) for x in allow.split(","))
    except ValueError:
        return False


def view(k: Dict[str, Any]) -> Dict[str, Any]:
    return {x: k[x] for x in ("id", "name", "ips", "created_at", "last_ip")} | {"hint": k["prefix"], "last_at": k["last_used"], "buy": k["can_buy"] == 1}


def keys_of(uid: int) -> List[Dict[str, Any]]:
    return [view(k) for k in db.q("SELECT * FROM api_keys WHERE user_id=? AND revoked=0 AND can_buy>=0 ORDER BY id DESC", (uid,))]


def create(uid: int, name: str, buy: bool, ips: Any, replace: bool = False) -> Dict[str, Any]:
    if not conf().get("api_on"):
        raise BizError(403, "API đang tạm đóng", "api_off")
    allow = clean_ips(ips)
    raw = PREFIX + secrets.token_urlsafe(30)
    with db.tx() as c:
        if replace:
            c.execute("UPDATE api_keys SET revoked=1 WHERE user_id=? AND revoked=0 AND can_buy>=0", (uid,))
        n = c.execute("SELECT COUNT(*) n FROM api_keys WHERE user_id=? AND revoked=0 AND can_buy>=0", (uid,)).fetchone()["n"]
        if n >= MAX_KEYS:
            raise BizError(400, "Tài khoản đã có khóa. Đổi khóa thì khóa cũ ngừng ngay", "too_many_keys")
        c.execute(
            "INSERT INTO api_keys(user_id, name, key_hash, prefix, can_buy, ips, created_at) VALUES(?,?,?,?,?,?,?)",
            (uid, (name or "").strip()[:40] or "Khóa API", security.hash_key(raw), raw[:7] + "..." + raw[-4:], int(bool(buy)), allow, db.now()),
        )
    return {"key": raw, "keys": keys_of(uid)}


def revoke(kid: int, uid: int = 0) -> Dict[str, Any]:
    k = db.one("SELECT k.*, u.username FROM api_keys k JOIN users u ON u.id=k.user_id WHERE k.id=? AND k.revoked=0 AND k.can_buy>=0", (kid,))
    if not k or (uid and k["user_id"] != uid):
        raise BizError(404, "Không tìm thấy khóa", "not_found")
    db.ex("UPDATE api_keys SET revoked=1 WHERE id=?", (kid,))
    return k


def auth(raw: str, ip: str, buy: bool = False) -> Dict[str, Any]:
    cf = conf()
    if not cf.get("api_on"):
        raise BizError(403, "API đang tạm đóng", "api_off")
    bad = f"apibad:{ip}"
    if len([x for x in security.limiter.hits.get(bad, []) if db.now() - x < 60]) >= 20:
        raise BizError(429, "Sai khóa quá nhiều lần, thử lại sau một phút", "rate_limited")
    k = db.one(
        "SELECT k.*, u.blocked FROM api_keys k JOIN users u ON u.id=k.user_id WHERE k.key_hash=? AND k.revoked=0 AND k.can_buy>=0",
        (security.hash_key(raw),),
    ) if raw.startswith(PREFIX) else None
    if not k:
        security.limiter.allow(bad, 20, 60)
        raise BizError(401, "Khóa API không đúng hoặc đã bị xóa", "bad_key")
    if k["blocked"]:
        raise BizError(403, "Tài khoản đã bị khóa", "blocked")
    if not ip_ok(k["ips"], ip):
        raise BizError(403, f"Địa chỉ IP {ip} chưa được phép dùng khóa này", "ip_denied")
    if not security.limiter.allow(f"api:{k['user_id']}", max(10, int(cf.get("rate_per_min") or 120)), 60):
        raise BizError(429, "Gọi quá nhanh, thử lại sau ít giây", "rate_limited")
    if buy and k["can_buy"] != 1:
        raise BizError(403, "Khóa này chỉ được xem, không được mua hoặc nạp tiền", "read_only")
    t = db.now()
    if t - k["last_used"] > 30 or k["last_ip"] != ip:
        db.ex("UPDATE api_keys SET last_used=?, last_ip=? WHERE id=?", (t, ip, k["id"]))
    return db.one("SELECT * FROM users WHERE id=?", (k["user_id"],))


def auth_session(u: Any, viewing: bool) -> Dict[str, Any]:
    """Gọi thử ngay trên trang tài liệu bằng phiên đăng nhập. Tiêu đề Authorization không gửi chéo trang được nên không bị lợi dụng từ web khác."""
    cf = conf()
    if not cf.get("api_on"):
        raise BizError(403, "API đang tạm đóng", "api_off")
    if not u:
        raise BizError(401, "Đăng nhập để gọi thử, hoặc thay KHOA_CUA_BAN bằng khóa của bạn", "no_key")
    if viewing:
        raise BizError(403, "Đang xem hộ khách nên không gọi thử API được", "forbidden")
    if not security.limiter.allow(f"api:{u['id']}", max(10, int(cf.get("rate_per_min") or 120)), 60):
        raise BizError(429, "Gọi quá nhanh, thử lại sau ít giây", "rate_limited")
    return db.one("SELECT * FROM users WHERE id=?", (u["id"],))


def admin_view() -> Dict[str, Any]:
    since = db.now() - 30 * 86400
    ks = db.q("SELECT k.*, u.username FROM api_keys k JOIN users u ON u.id=k.user_id WHERE k.revoked=0 AND k.can_buy>=0 ORDER BY k.last_used DESC, k.id DESC")
    st = {
        r["user_id"]: r
        for r in db.q(
            "SELECT user_id, COUNT(*) n, COALESCE(SUM(total-refund),0) s FROM orders WHERE channel='api' AND created_at>? GROUP BY user_id",
            (since,),
        )
    }
    by: Dict[int, Dict[str, Any]] = {}
    for k in ks:
        u = by.setdefault(k["user_id"], {"uid": k["user_id"], "username": k["username"], "orders": 0, "rev": 0, "keys": []})
        s = st.get(k["user_id"])
        if s:
            u["orders"], u["rev"] = s["n"], s["s"]
        u["keys"].append(view(k))
    cf = conf()
    return {"on": bool(cf.get("api_on")), "rate": int(cf.get("rate_per_min") or 120), "agents": sorted(by.values(), key=lambda x: -x["rev"])}
