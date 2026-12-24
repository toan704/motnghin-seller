import json
import secrets

from fastapi import APIRouter, Request

from app.api.account import user_stats
from app.api.deps import body, day_range_opt, need_admin, to_int
from app.core import database as db
from app.core import security
from app.core.errors import BizError
from app.core.events import bus
from app.services.notify import notify
from app.services.wallet import bonus_pct

router = APIRouter()


@router.get("/api/admin/users")
async def adm_users(r: Request):
    need_admin(r)
    a, b = day_range_opt(r)
    rows = db.q(
        "WITH o AS (SELECT user_id,\n"
        "  SUM(CASE WHEN delivered>0 AND created_at BETWEEN ? AND ? THEN 1 ELSE 0 END) orders,\n"
        "  SUM(CASE WHEN status='failed' AND created_at BETWEEN ? AND ? THEN 1 ELSE 0 END) fails,\n"
        "  SUM(CASE WHEN status<>'processing' AND created_at BETWEEN ? AND ? THEN total-refund ELSE 0 END) spent,\n"
        "  MAX(created_at) last_order FROM orders GROUP BY user_id),\n"
        "w AS (SELECT user_id,\n"
        "  SUM(CASE WHEN kind='topup' AND created_at BETWEEN ? AND ? THEN amount ELSE 0 END) dep,\n"
        "  SUM(CASE WHEN kind='bonus' AND created_at BETWEEN ? AND ? THEN amount ELSE 0 END) bonus\n"
        "  FROM wallet_tx WHERE kind IN ('topup','bonus') GROUP BY user_id)\n"
        "SELECT u.id, u.username, u.email, u.full_name, u.picture, u.phone, u.role, u.balance, u.blocked, u.war_off, u.note, u.created_at, u.last_seen, u.last_login,\n"
        "  COALESCE(o.orders,0) orders, COALESCE(o.fails,0) fails, COALESCE(o.spent,0) spent, COALESCE(w.dep,0) dep, COALESCE(w.bonus,0) bonus, o.last_order last_order\n"
        "FROM users u LEFT JOIN o ON o.user_id=u.id LEFT JOIN w ON w.user_id=u.id ORDER BY u.id DESC",
        (a, b) * 5,
    )
    return {"ok": True, "users": rows}


@router.get("/api/admin/users/{uid}")
async def adm_user(uid: int, r: Request):
    need_admin(r)
    u = db.one(
        "SELECT id, username, email, full_name, picture, phone, role, balance, blocked, war_off, note, created_at, last_seen, last_login, last_ip, login_count, pass_changed, pass_plain FROM users WHERE id=?",
        (uid,),
    )
    if not u:
        raise BizError(404, "Không tìm thấy khách")
    u["password"] = security.unseal(u.pop("pass_plain", "") or "") if u["role"] != "admin" else ""
    ledger = db.q(
        "SELECT amount, balance_after, kind, ref, note, actor, created_at FROM wallet_tx WHERE user_id=? ORDER BY id DESC LIMIT 50",
        (uid,),
    )
    keys = db.q(
        "SELECT id, name, prefix, created_at, last_used, calls FROM api_keys WHERE user_id=? AND revoked=0", (uid,)
    )
    logins = db.q(
        "SELECT at, ip, device, os, browser, country, region, city FROM login_log WHERE user_id=? ORDER BY id DESC LIMIT 15",
        (uid,),
    )
    return {"ok": True, "user": {**u, **user_stats(uid)}, "ledger": ledger, "keys": keys, "logins": logins}


@router.post("/api/admin/users")
async def adm_user_create(r: Request):
    a = need_admin(r)
    d = await body(r)
    name = str(d.get("username", "")).strip().lower()
    if len(name) < 3 or db.one("SELECT 1 FROM users WHERE username=?", (name,)):
        raise BizError(400, "Tài khoản trống hoặc đã tồn tại")
    pw = str(d.get("password") or secrets.token_urlsafe(8))
    uid = db.ex(
        "INSERT INTO users(username, pass_hash, pass_plain, phone, created_at) VALUES(?,?,?,?,?)",
        (name, security.hash_password(pw), security.seal(pw), str(d.get("phone", ""))[:20], db.now()),
    )
    db.audit(a["username"], "user.create", name)
    return {"ok": True, "id": uid, "password": pw}


@router.put("/api/admin/users/{uid}")
async def adm_user_put(uid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    sets, args = ([], [])
    for k in ("phone", "note"):
        if k in d:
            sets.append(f"{k}=?")
            args.append(str(d[k])[:200])
    if "war_off" in d:
        sets.append("war_off=?")
        args.append(1 if d["war_off"] else 0)
    if "blocked" in d:
        sets.append("blocked=?")
        args.append(1 if d["blocked"] else 0)
        if d["blocked"]:
            db.ex("DELETE FROM sessions WHERE user_id=?", (uid,))
    if sets:
        db.ex(f"UPDATE users SET {', '.join(sets)} WHERE id=? AND role<>'admin'", tuple(args + [uid]))
    db.audit(a["username"], "user.update", str(uid), json.dumps(dict(d.items()), ensure_ascii=False)[:200])
    bus.publish("me", {"what": "profile"}, user_id=uid)
    return {"ok": True}


@router.post("/api/admin/users/{uid}/wallet")
async def adm_user_wallet(uid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    amt = to_int(d.get("amount"))
    note = str(d.get("note", "")).strip()
    if not amt or not note:
        raise BizError(400, "Nhập số tiền và lý do")
    with db.tx() as c:
        try:
            after = db.wallet_change(c, uid, amt, "adjust", "", note, a["username"])
            if amt > 0 and d.get("bonus"):
                b = int(amt * bonus_pct(amt, db.get_section("wallet")) / 100)
                if b:
                    after = db.wallet_change(c, uid, b, "bonus", "", "Thưởng nạp", a["username"])
        except ValueError as e:
            raise BizError(400, str(e))
    db.audit(a["username"], "wallet.adjust", str(uid), f"{amt} {note}")
    notify("security", f"<b>Chỉnh ví</b>\n{a['username']}: khách #{uid} {amt:+,}đ {note[:40]}")
    bus.publish("me", {"what": "balance"}, user_id=uid)
    return {"ok": True, "balance": after}


@router.post("/api/admin/users/{uid}/reset-password")
async def adm_user_reset(uid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    pw = str(d.get("password") or "").strip()
    if pw and (not 6 <= len(pw) <= 64):
        raise BizError(400, "Mật khẩu từ 6 đến 64 ký tự")
    pw = pw or secrets.token_urlsafe(7)
    db.ex(
        "UPDATE users SET pass_hash=?, pass_plain=?, pass_changed=? WHERE id=? AND role<>'admin'",
        (security.hash_password(pw), security.seal(pw), db.now(), uid),
    )
    db.ex("DELETE FROM sessions WHERE user_id=?", (uid,))
    db.audit(a["username"], "user.reset_password", str(uid))
    notify("security", f"<b>Đặt lại mật khẩu</b>\n{a['username']} đặt lại cho khách #{uid}")
    return {"ok": True, "password": pw}
