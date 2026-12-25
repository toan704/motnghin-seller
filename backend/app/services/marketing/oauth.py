"""Kết nối Gmail bằng Google OAuth: không cần mật khẩu ứng dụng, gửi qua SMTP XOAUTH2. Token làm mới tự động."""

import json
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict

from app.core import database as db
from app.core import security, site
from app.core.errors import BizError
from app.services.marketing import schema

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
INFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
SCOPE = "https://mail.google.com/ openid email"
STATES: Dict[str, Dict[str, Any]] = {}
_TOK: Dict[str, Any] = {}


def _http(url: str, data: Dict[str, str] = None, bearer: str = "") -> Dict[str, Any]:
    req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data is not None else None)
    if bearer:
        req.add_header("Authorization", "Bearer " + bearer)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:  # noqa: S310 - địa chỉ cố định của Google
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            return {"error": json.loads(e.read().decode()).get("error", "http_error")}
        except ValueError:
            return {"error": "http_error"}
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as e:
        raise BizError(502, "Không kết nối được máy chủ Google, thử lại sau") from e


def redirect_uri() -> str:
    return site.base().rstrip("/") + "/api/marketing/oauth/callback"


def config() -> Dict[str, Any]:
    schema.ensure()
    r = db.one("SELECT google_client_id, google_client_secret_enc FROM marketing_settings WHERE id=1") or {}
    cid = (r.get("google_client_id") or "").strip() or str((db.get_section("google") or {}).get("client_id") or "").strip()
    return {"client_id": cid, "has_secret": bool(r.get("google_client_secret_enc")), "redirect_uri": redirect_uri(), "ready": bool(cid and r.get("google_client_secret_enc"))}


def save_config(client_id: Any, secret: Any) -> Dict[str, Any]:
    schema.ensure()
    cid = str(client_id or "").strip()
    if cid and ".apps.googleusercontent.com" not in cid:
        raise BizError(400, "Mã khách hàng Google phải kết thúc bằng .apps.googleusercontent.com")
    db.ex("UPDATE marketing_settings SET google_client_id=? WHERE id=1", (cid,))
    if str(secret or "").strip():
        db.ex("UPDATE marketing_settings SET google_client_secret_enc=? WHERE id=1", (security.seal(str(secret).strip()),))
    elif not cid:
        db.ex("UPDATE marketing_settings SET google_client_secret_enc='' WHERE id=1")
    return config()


def _secret() -> str:
    r = db.one("SELECT google_client_secret_enc FROM marketing_settings WHERE id=1") or {}
    return security.unseal(r.get("google_client_secret_enc") or "") or ""


def start(label: str, quota: Any, from_name: str, hint: str = "") -> Dict[str, Any]:
    c = config()
    if not c["ready"]:
        raise BizError(400, "Chưa cấu hình Google. Nhập mã khách hàng và mã bí mật trước")
    now = time.time()
    for k in [k for k, v in STATES.items() if v["exp"] < now]:
        STATES.pop(k, None)
    st = secrets.token_urlsafe(24)
    STATES[st] = {"exp": now + 600, "label": str(label or "")[:60], "quota": quota, "from_name": str(from_name or "")[:60]}
    q = {"client_id": c["client_id"], "redirect_uri": c["redirect_uri"], "response_type": "code", "scope": SCOPE, "access_type": "offline", "prompt": "consent", "state": st, **({"login_hint": hint} if hint else {})}
    return {"url": AUTH_URL + "?" + urllib.parse.urlencode(q), "redirect_uri": c["redirect_uri"]}


def finish(code: str, state: str) -> Dict[str, Any]:
    """Đổi mã lấy token, đọc email, tạo hoặc cập nhật tài khoản gửi."""
    from app.services.marketing import senders

    st = STATES.pop(state or "", None)
    if not st or st["exp"] < time.time():
        raise BizError(400, "Phiên kết nối đã hết hạn, bấm Đăng nhập Google lại")
    c = config()
    t = _http(TOKEN_URL, {"code": code, "client_id": c["client_id"], "client_secret": _secret(), "redirect_uri": c["redirect_uri"], "grant_type": "authorization_code"})
    if t.get("error") or not t.get("access_token"):
        raise BizError(400, "Google từ chối mã đăng nhập (" + str(t.get("error", "không rõ")) + ")")
    info = _http(INFO_URL, bearer=t["access_token"])
    email = str(info.get("email") or "").lower()
    if not email:
        raise BizError(400, "Không đọc được email từ Google")
    old = next((r for r in senders.all_rows() if senders._creds(r).get("username") == email), None)
    rt = t.get("refresh_token") or (senders._creds(old).get("refresh_token") if old else "")
    if not rt:
        raise BizError(400, "Google không trả mã làm mới. Vào myaccount.google.com/permissions gỡ quyền của ứng dụng rồi kết nối lại")
    cr = {"username": email, "host": "smtp.gmail.com", "port": 587, "security": "starttls", "refresh_token": rt}
    if old and senders._creds(old).get("password"):
        cr["password"] = senders._creds(old)["password"]
    sealed = security.seal(json.dumps(cr))
    try:
        quota = int(st["quota"]) if st["quota"] not in (None, "") else 400
    except (TypeError, ValueError):
        quota = 400
    if old:
        db.ex("UPDATE sender_accounts SET provider='gmail_oauth', credentials_encrypted=?, status='active', last_error='', fail_streak=0 WHERE id=?", (sealed, old["id"]))
        return senders.view(senders.get(old["id"]))
    nid = db.ex(
        "INSERT INTO sender_accounts(label, provider, credentials_encrypted, from_name, status, daily_quota, quota_day, created_at) VALUES(?,?,?,?, 'active', ?, ?, ?)",
        (st["label"] or email, "gmail_oauth", sealed, st["from_name"], max(1, min(quota, 100000)), senders.today(), db.now()),
    )
    return senders.view(senders.get(nid))


def access_token(cr: Dict[str, Any]) -> str:
    """Token truy cập còn hạn, làm mới bằng refresh_token khi cần. Hỏng thì ném SendError loại auth."""
    from app.services.marketing.senders import SendError

    k = cr["refresh_token"]
    hit = _TOK.get(k)
    if hit and hit[1] > time.time() + 60:
        return hit[0]
    c = config()
    try:
        t = _http(TOKEN_URL, {"client_id": c["client_id"], "client_secret": _secret(), "refresh_token": k, "grant_type": "refresh_token"})
    except BizError as e:
        raise SendError("conn", e.message) from e
    if t.get("error") == "invalid_grant":
        raise SendError("auth", "Google đã hết hạn đăng nhập, hãy đăng nhập lại. Nếu tuần nào cũng bị, vào Google Cloud bấm Publish app hoặc dùng mật khẩu ứng dụng")
    if t.get("error") or not t.get("access_token"):
        raise SendError("temp", "Chưa làm mới được token Google, sẽ thử lại")
    _TOK[k] = (t["access_token"], time.time() + int(t.get("expires_in", 3000)))
    return t["access_token"]
