from typing import Any, Dict, Optional

from fastapi import Request

from app.core import config, security
from app.core import database as db
from app.core.errors import BizError
from app.integrations import mailer
from app.services.analytics import order_stats

COOKIE = "mn_sid"
COOKIE_BACK = "mn_back"


def via_tunnel(r: Request) -> bool:
    """Yêu cầu tới từ chính máy này kèm tiêu đề Cloudflare: đi qua cloudflared. Người ngoài gọi thẳng vào cổng thì peer là địa chỉ của họ nên không giả được."""
    return bool(r.client and r.client.host in ("127.0.0.1", "::1") and r.headers.get("cf-ray"))


def https_on(r: Request) -> bool:
    return config.COOKIE_SECURE or (r.headers.get("x-forwarded-proto") == "https" and (config.TRUST_PROXY or via_tunnel(r)))


def ip_of(r: Request) -> str:
    peer = r.client.host if r.client else ""
    if config.TRUST_PROXY or (via_tunnel(r) and r.headers.get("cf-connecting-ip")):
        return r.headers.get("cf-connecting-ip") or r.headers.get("x-forwarded-for", "").split(",")[0].strip() or peer
    return peer


async def body(r: Request) -> Dict[str, Any]:
    try:
        d = await r.json()
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def me(r: Request) -> Optional[Dict[str, Any]]:
    return security.session_user(r.cookies.get(COOKIE))


def need_user(r: Request) -> Dict[str, Any]:
    u = me(r)
    if not u:
        raise BizError(401, "Vui lòng đăng nhập", "auth")
    return u


def need_admin(r: Request) -> Dict[str, Any]:
    u = need_user(r)
    if u["role"] != "admin":
        raise BizError(403, "Không có quyền", "forbidden")
    return u


def need_zalo(r: Request) -> Dict[str, Any]:
    """Quản trị, hoặc người được quản trị cho trả lời khách trên Zalo. Người này không vào được phần quản trị khác."""
    u = need_user(r)
    if u["role"] != "admin" and not u.get("zalo"):
        raise BizError(403, "Không có quyền", "forbidden")
    return u


def limit(r: Request, scope: str, n: int, win: float) -> None:
    if not security.limiter.allow(f"{scope}:{ip_of(r)}", n, win):
        raise BizError(429, "Thao tác quá nhanh, thử lại sau ít giây", "rate_limited")


def user_view(u: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": u["id"],
        "username": u["username"],
        "phone": u["phone"],
        "role": u["role"],
        "balance": u["balance"],
        "created_at": u["created_at"],
        "email": mailer.email_of(u),
        "name": u.get("full_name") or "",
        "picture": u.get("picture") or "",
        "zalo": bool(u.get("zalo")),
    }


def to_int(v: Any, d: int = 0) -> int:
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def day_range(r: Request):
    t = db.now()
    a = to_int(r.query_params.get("from"), t - 86400)
    b = to_int(r.query_params.get("to"), t)
    return (a, b)


def day_range_opt(r: Request):
    if r.query_params.get("from") is None:
        return (0, db.now() + 1)
    a, b = day_range(r)
    return (a if a > 0 else 0, b)


def sums(a: int, b: int) -> Dict[str, int]:
    st = order_stats(a, b)
    api = db.one(
        "SELECT COALESCE(SUM(o.total-o.refund),0) s FROM orders o JOIN users u ON u.id=o.user_id\n        WHERE u.role<>'admin' AND o.status<>'processing' AND o.channel='api' AND o.created_at BETWEEN ? AND ?",
        (max(0, a), b),
    )["s"]
    return {"orders": st["orders"], "revenue": st["revenue"], "profit": st["profit"], "fail": st["fail"], "api": api}
