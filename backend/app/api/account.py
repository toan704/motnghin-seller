import secrets
from typing import Any, Dict

import httpx
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.api.deps import COOKIE, COOKIE_BACK, body, https_on, ip_of, limit, me, need_admin, need_user, user_view
from app.api.public import google_client_id
from app.core import config, security
from app.core import database as db
from app.core.errors import BizError
from app.integrations import mailer
from app.services import geo, origin
from app.services.notify import notify

router = APIRouter()


@router.get("/api/me")
async def api_me(r: Request):
    u = me(r)
    if u:
        db.ex("UPDATE users SET last_seen=? WHERE id=?", (db.now(), u["id"]))
    v = user_view(u) if u else None
    if v and r.cookies.get(COOKIE_BACK):
        v["imp"] = True
    return {"ok": True, "user": v}


def user_stats(uid: int) -> Dict[str, Any]:
    o = db.one(
        "SELECT COUNT(*) n, COALESCE(SUM(total-refund),0) spent, COALESCE(MAX(created_at),0) last FROM orders WHERE user_id=? AND status NOT IN ('failed')",
        (uid,),
    )
    t = db.one("SELECT COALESCE(SUM(credited-bonus),0) s, COUNT(*) n FROM topups WHERE user_id=? AND status='paid'", (uid,))
    f = {
        r["kind"]: r["s"]
        for r in db.q("SELECT kind, SUM(amount) s FROM wallet_tx WHERE user_id=? GROUP BY kind", (uid,))
    }
    return {
        "orders": o["n"],
        "spent": o["spent"],
        "last_order": o["last"],
        "topup_total": t["s"],
        "topup_count": t["n"],
        "bonus_total": f.get("bonus", 0),
        "adjust_total": f.get("adjust", 0),
        "buy_total": -f.get("order", 0),
        "refund_total": f.get("refund", 0),
    }


@router.get("/api/me/profile")
async def my_profile(r: Request):
    u = need_user(r)
    row = db.one(
        "SELECT username, phone, balance, created_at, last_login, last_seen, login_count, pass_changed FROM users WHERE id=?",
        (u["id"],),
    )
    last = db.q("SELECT code, product_name, qty, total, status, created_at FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 5", (u["id"],))
    return {"ok": True, "profile": {**row, **user_stats(u["id"]), "recent": last}}


@router.post("/api/auth/register")
async def register(r: Request):
    limit(r, "reg", 5, 60)
    d = await body(r)
    name = str(d.get("username", "")).strip().lower()
    pw = str(d.get("password", ""))
    phone = str(d.get("phone", "")).strip()
    if not name:
        raise BizError(400, "Nhập Gmail")
    if not mailer.EMAIL_RE.match(name):
        raise BizError(400, "Gmail không hợp lệ")
    email = name
    if len(pw) < 6:
        raise BizError(400, "Mật khẩu ít nhất 6 ký tự")
    if db.one("SELECT 1 FROM users WHERE username=? OR (email<>'' AND email=?)", (name, email or name)):
        raise BizError(409, "Tài khoản đã tồn tại")
    uid = db.ex(
        "INSERT INTO users(username, pass_hash, pass_plain, phone, email, created_at) VALUES(?,?,?,?,?,?)",
        (name, security.hash_password(pw), security.seal(pw), phone[:20], email, db.now()),
    )
    origin.mark(r, uid, email)
    nu = db.one("SELECT * FROM users WHERE id=?", (uid,))
    mailer.fire(nu, "welcome", "Tạo tài khoản thành công", [f"Tài khoản của bạn: {name}"], rows=[("Tài khoản", name)])
    notify("newuser", f"<b>Khách mới</b>\n{name}" + (f", {phone}" if phone else ""))
    resp = JSONResponse({"ok": True, "user": user_view(db.one("SELECT * FROM users WHERE id=?", (uid,)))})
    resp.set_cookie(
        COOKIE,
        security.new_session(uid, ip_of(r)),
        max_age=config.SESSION_DAYS * 86400,
        httponly=True,
        samesite="lax",
        secure=https_on(r),
    )
    return resp


@router.post("/api/auth/login")
async def login(r: Request):
    limit(r, "login", 8, 60)
    d = await body(r)
    if not security.limiter.allow("loginu:" + str(d.get("username", "")).strip().lower()[:40], 10, 300):
        raise BizError(429, "Thử đăng nhập quá nhiều lần, đợi vài phút", "rate_limited")
    u = db.one("SELECT * FROM users WHERE username=?", (str(d.get("username", "")).strip().lower(),))
    if not u or not security.check_password(str(d.get("password", "")), u["pass_hash"]):
        raise BizError(401, "Sai tài khoản hoặc mật khẩu")
    if u["blocked"]:
        raise BizError(403, "Tài khoản đã bị khoá")
    db.ex(
        "UPDATE users SET last_login=?, last_ip=?, login_count=login_count+1, last_seen=? WHERE id=?",
        (db.now(), ip_of(r), db.now(), u["id"]),
    )
    geo.record_login(u["id"], ip_of(r), r.headers.get("user-agent", ""), r.headers)
    if u["role"] == "admin":
        notify("security", f"<b>Admin đăng nhập</b>\n{u['username']} từ {ip_of(r)}", cooldown=600)
    resp = JSONResponse({"ok": True, "user": user_view(u)})
    resp.set_cookie(
        COOKIE,
        security.new_session(u["id"], ip_of(r)),
        max_age=config.SESSION_DAYS * 86400,
        httponly=True,
        samesite="lax",
        secure=https_on(r),
    )
    return resp


@router.post("/api/auth/google")
async def login_google(r: Request):
    limit(r, "ggl", 10, 60)
    gid = google_client_id()
    if not gid:
        raise BizError(404, "Chưa bật đăng nhập Google")
    d = await body(r)
    tok = str(d.get("credential", ""))[:4000]
    try:
        async with httpx.AsyncClient(timeout=8) as c:
            g = await c.get("https://oauth2.googleapis.com/tokeninfo", params={"id_token": tok})
        info = g.json() if g.status_code == 200 else {}
    except Exception:
        raise BizError(502, "Không kết nối được Google, thử lại")
    if info.get("aud") != gid or str(info.get("email_verified")).lower() != "true" or (not info.get("email")):
        raise BizError(401, "Đăng nhập Google không hợp lệ")
    email = info["email"].lower()
    gname = str(info.get("name") or "")[:80]
    gpic = str(info.get("picture") or "")[:300]
    if not gpic.startswith("https://"):
        gpic = ""
    u = db.one(
        "SELECT * FROM users WHERE email=? OR username=? OR (note=? AND username LIKE 'g.%')",
        (email, email, "google:" + email),
    )
    if u and u["role"] == "admin":
        raise BizError(403, "Tài khoản quản trị không đăng nhập bằng Google")
    if u and (not u["email_verified"]) and (not (u["note"] or "").startswith("google:")):
        db.ex(
            "UPDATE users SET pass_hash=?, pass_plain='' WHERE id=?",
            (security.hash_password(secrets.token_urlsafe(24)), u["id"]),
        )
        db.ex("DELETE FROM sessions WHERE user_id=?", (u["id"],))
    if not u:
        name = email
        uid = db.ex(
            "INSERT INTO users(username, pass_hash, note, email, email_verified, created_at, full_name, picture) VALUES(?,?,?,?,1,?,?,?)",
            (name, security.hash_password(secrets.token_urlsafe(24)), "google:" + email, email, db.now(), gname, gpic),
        )
        origin.mark(r, uid, email)
        u = db.one("SELECT * FROM users WHERE id=?", (uid,))
        notify("newuser", f"<b>Khách mới (Google)</b>\n{email}")
        mailer.fire(u, "welcome", "Tạo tài khoản thành công", [f"Bạn đã đăng nhập bằng Google: {email}"], rows=[("Tài khoản", email)])
    else:
        db.ex(
            "UPDATE users SET email=?, email_verified=1, full_name=?, picture=? WHERE id=?",
            (email, gname or u["full_name"], gpic or u["picture"], u["id"]),
        )
        u = db.one("SELECT * FROM users WHERE id=?", (u["id"],))
    if u["blocked"]:
        raise BizError(403, "Tài khoản đã bị khoá")
    db.ex(
        "UPDATE users SET last_login=?, last_ip=?, login_count=login_count+1, last_seen=? WHERE id=?",
        (db.now(), ip_of(r), db.now(), u["id"]),
    )
    geo.record_login(u["id"], ip_of(r), r.headers.get("user-agent", ""), r.headers)
    resp = JSONResponse({"ok": True, "user": user_view(u)})
    resp.set_cookie(
        COOKIE,
        security.new_session(u["id"], ip_of(r)),
        max_age=config.SESSION_DAYS * 86400,
        httponly=True,
        samesite="lax",
        secure=https_on(r),
    )
    return resp


@router.post("/api/auth/logout")
async def logout(r: Request):
    tok = r.cookies.get(COOKIE)
    if tok:
        db.ex("DELETE FROM sessions WHERE token=?", (tok,))
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(COOKIE)
    resp.delete_cookie(COOKIE_BACK)
    return resp


@router.post("/api/admin/users/{uid}/impersonate")
async def adm_impersonate(uid: int, r: Request):
    a = need_admin(r)
    u = db.one("SELECT * FROM users WHERE id=? AND role<>'admin'", (uid,))
    if not u or u["blocked"]:
        raise BizError(400, "Không đăng nhập thay được tài khoản này")
    age = 2 * 3600
    tok = security.new_session(uid, ip_of(r))
    db.ex("UPDATE sessions SET expires_at=? WHERE token=?", (db.now() + age, tok))
    db.audit(a["username"], "user.impersonate", str(uid), u["username"])
    notify("security", f"<b>Đăng nhập thay</b>\n{a['username']} vào tài khoản {u['username']}")
    resp = JSONResponse({"ok": True})
    resp.set_cookie(
        COOKIE_BACK,
        r.cookies.get(COOKIE) or "",
        max_age=age,
        httponly=True,
        samesite="lax",
        secure=https_on(r),
    )
    resp.set_cookie(COOKIE, tok, max_age=age, httponly=True, samesite="lax", secure=https_on(r))
    return resp


@router.post("/api/impersonate/exit")
async def impersonate_exit(r: Request):
    back = r.cookies.get(COOKIE_BACK)
    adm = security.session_user(back)
    if not adm or adm["role"] != "admin":
        raise BizError(403, "Không có phiên admin để quay lại")
    cur = r.cookies.get(COOKIE)
    if cur:
        db.ex("DELETE FROM sessions WHERE token=?", (cur,))
    resp = JSONResponse({"ok": True})
    resp.set_cookie(
        COOKIE, back, max_age=config.SESSION_DAYS * 86400, httponly=True, samesite="lax", secure=https_on(r)
    )
    resp.delete_cookie(COOKIE_BACK)
    return resp


@router.post("/api/me/password")
async def change_password(r: Request):
    u = need_user(r)
    d = await body(r)
    if not security.check_password(str(d.get("old", "")), u["pass_hash"]):
        raise BizError(400, "Mật khẩu hiện tại không đúng")
    if len(str(d.get("new", ""))) < 6:
        raise BizError(400, "Mật khẩu mới ít nhất 6 ký tự")
    db.ex(
        "UPDATE users SET pass_hash=?, pass_plain=?, pass_changed=? WHERE id=?",
        (security.hash_password(str(d["new"])), security.seal(str(d["new"])), db.now(), u["id"]),
    )
    db.ex("DELETE FROM sessions WHERE user_id=? AND token<>?", (u["id"], r.cookies.get(COOKIE)))
    return {"ok": True}


@router.put("/api/me/email")
async def my_email(r: Request):
    u = need_user(r)
    d = await body(r)
    e = str(d.get("email", "")).strip().lower()
    if e and (not mailer.EMAIL_RE.match(e)):
        raise BizError(400, "Gmail không hợp lệ")
    if e and db.one("SELECT 1 FROM users WHERE (email=? OR username=?) AND id<>?", (e, e, u["id"])):
        raise BizError(409, "Gmail đã dùng cho tài khoản khác")
    db.ex("UPDATE users SET email=?, email_verified=0 WHERE id=?", (e, u["id"]))
    return {"ok": True, "email": e}
