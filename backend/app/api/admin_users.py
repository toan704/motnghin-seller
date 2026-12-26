import json
import secrets
from typing import Any, Dict

from fastapi import APIRouter, Request

from app.api.account import user_stats
from app.api.deps import body, day_range_opt, need_admin, to_int
from app.core import config, security
from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.services import origin, share
from app.services.notify import notify
from app.services.room import hub as room
from app.services.wallet import bonus_pct

router = APIRouter()


@router.get("/api/admin/users")
async def adm_users(r: Request):
    need_admin(r)
    origin.ensure()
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
        "SELECT u.id, u.username, u.email, u.full_name, u.picture, u.phone, u.role, u.balance, u.blocked, u.war_off, u.note, u.created_at, u.last_seen, u.last_login, u.came, k.name came_name,\n"
        "  COALESCE(o.orders,0) orders, COALESCE(o.fails,0) fails, COALESCE(o.spent,0) spent, COALESCE(w.dep,0) dep, COALESCE(w.bonus,0) bonus, o.last_order last_order\n"
        "FROM users u LEFT JOIN o ON o.user_id=u.id LEFT JOIN w ON w.user_id=u.id LEFT JOIN campaigns k ON k.id=u.came_run ORDER BY u.id DESC",
        (a, b) * 5,
    )
    here = {s.user_id for s in bus.subs}
    for x in rows:
        x["online"] = x["id"] in here
    return {"ok": True, "users": rows}


@router.get("/api/admin/users/{uid}")
async def adm_user(uid: int, r: Request):
    need_admin(r)
    origin.ensure()
    u = db.one(
        "SELECT id, username, email, full_name, picture, phone, role, balance, blocked, war_off, note, created_at, last_seen, last_login, last_ip, login_count, pass_changed, pass_plain, came, (SELECT name FROM campaigns WHERE id=came_run) came_name FROM users WHERE id=?",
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
    boss = d.get("role") == "admin"
    pw = str(d.get("password") or "").strip() or secrets.token_urlsafe(8)
    least = 8 if boss else 6
    if not least <= len(pw) <= 64:
        raise BizError(400, f"Mật khẩu {'quản trị ' if boss else ''}từ {least} đến 64 ký tự")
    uid = db.ex(
        "INSERT INTO users(username, pass_hash, pass_plain, phone, role, created_at) VALUES(?,?,?,?,?,?)",
        (name, security.hash_password(pw), "" if boss else security.seal(pw), str(d.get("phone", ""))[:20], "admin" if boss else "user", db.now()),
    )
    if boss:
        if d.get("team"):
            share.member_add(uid)
        notify("security", f"<b>Thêm quản trị</b>\n{a['username']} tạo tài khoản quản trị {name}")
    db.audit(a["username"], "admin.add" if boss else "user.create", name)
    bus.publish("admin", {"what": "users"}, admin_only=True)
    return {"ok": True, "id": uid, "password": pw}


def _admin_guard(a: Dict[str, Any], uid: int) -> Dict[str, Any]:
    """Tài khoản cần sửa. Quản trị không tự khóa hay tự đặt lại mật khẩu của chính mình ở đây, tránh mất đường vào."""
    u = db.one("SELECT id, username, role FROM users WHERE id=?", (uid,))
    if not u:
        raise BizError(404, "Không tìm thấy tài khoản")
    if u["role"] == "admin" and u["id"] == a["id"]:
        raise BizError(400, "Đây là tài khoản bạn đang dùng, đổi mật khẩu ở mục Tài khoản")
    if u["username"] == config.ADMIN_USER.strip().lower():
        raise BizError(403, "Tài khoản chủ web chỉ chủ tự đổi được")
    return u


@router.put("/api/admin/users/{uid}")
async def adm_user_put(uid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    u = _admin_guard(a, uid) if "blocked" in d else db.one("SELECT role FROM users WHERE id=?", (uid,)) or {}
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
            room.kick(uid, revoke=True)
    if sets:
        db.ex(f"UPDATE users SET {', '.join(sets)} WHERE id=?", tuple(args + [uid]))
    if u.get("role") == "admin" and "blocked" in d:
        notify("security", f"<b>{'Khóa' if d['blocked'] else 'Mở khóa'} quản trị</b>\n{a['username']} với tài khoản {u['username']}")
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
    u = _admin_guard(a, uid)
    boss, least = u["role"] == "admin", 8 if u["role"] == "admin" else 6
    pw = str(d.get("password") or "").strip()
    if pw and (not least <= len(pw) <= 64):
        raise BizError(400, f"Mật khẩu từ {least} đến 64 ký tự")
    pw = pw or secrets.token_urlsafe(7)
    db.ex(
        "UPDATE users SET pass_hash=?, pass_plain=?, pass_changed=? WHERE id=?",
        (security.hash_password(pw), "" if boss else security.seal(pw), db.now(), uid),
    )
    db.ex("DELETE FROM sessions WHERE user_id=?", (uid,))
    room.kick(uid, revoke=True)
    db.audit(a["username"], "user.reset_password", str(uid))
    notify("security", f"<b>Đặt lại mật khẩu</b>\n{a['username']} đặt lại cho {u['username']}")
    return {"ok": True, "password": pw}
