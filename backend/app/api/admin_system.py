import asyncio

from fastapi import APIRouter, Request

from app.api.deps import body, need_admin
from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.jobs import sample_data, trial_big, trial_data
from app.services import audit_view, commercial, ready

router = APIRouter()


@router.get("/api/admin/sample")
async def adm_sample_state(r: Request):
    need_admin(r)
    return {"ok": True, "exists": trial_data.exists(), "big": trial_big.exists(), "old": sample_data.exists(), **trial_data.summary(), "password": trial_data.PASSWORD}


@router.post("/api/admin/sample")
async def adm_sample_create(r: Request):
    need_admin(r)
    res = await asyncio.to_thread(trial_data.create)
    await asyncio.to_thread(trial_data.wait_demo)
    bus.publish("catalog")
    return {"ok": True, **res}


@router.post("/api/admin/sample/topup")
async def adm_sample_topup(r: Request):
    need_admin(r)
    n = trial_data.wait_topup()
    if not n:
        raise BizError(400, "Chưa có nguồn thử để nạp")
    from app.services.orders import resume_holds

    await resume_holds()
    bus.publish("admin", {"what": "supplier"}, admin_only=True)
    return {"ok": True, "amount": n}


@router.post("/api/admin/sample/big")
async def adm_sample_big(r: Request):
    need_admin(r)
    if trial_big.exists():
        raise BizError(400, "Đã có dữ liệu lớn")
    await asyncio.to_thread(db.backup_now)
    await asyncio.to_thread(trial_big.create)
    db.ex("INSERT OR IGNORE INTO settings(k, v) VALUES('trial_big', '1')")
    bus.publish("catalog")
    return {"ok": True}


@router.delete("/api/admin/sample")
async def adm_sample_remove(r: Request):
    need_admin(r)
    await asyncio.to_thread(db.backup_now)
    res = await asyncio.to_thread(trial_data.remove)
    res["removed"] += sample_data.remove()["removed"]
    bus.publish("catalog")
    return {"ok": True, **res}


@router.get("/api/admin/commercial")
async def adm_commercial_state(r: Request):
    need_admin(r)
    return {"ok": True, **commercial.preview(), "checks": await asyncio.to_thread(ready.checks)}


@router.post("/api/admin/commercial")
async def adm_commercial_run(r: Request):
    a = need_admin(r)
    d = await body(r)
    if d.get("confirm") is not True:
        raise BizError(400, "Cần xác nhận")
    return {"ok": True, **await commercial.run(a["username"], [x for x in (d.get("keep") if isinstance(d.get("keep"), list) else []) if isinstance(x, int)])}


@router.get("/api/admin/audit")
async def adm_audit(r: Request):
    need_admin(r)
    db.audit_purge()
    return {
        "ok": True,
        "items": audit_view.rows(db.q("SELECT * FROM audit ORDER BY created_at DESC, id DESC LIMIT 500")),
        "keep_days": int(db.get_section("audit").get("keep_days") or 0),
        "total": (db.one("SELECT COUNT(*) n FROM audit") or {"n": 0})["n"],
    }


@router.put("/api/admin/audit/config")
async def adm_audit_cfg(r: Request):
    a = need_admin(r)
    d = await body(r)
    days = int(d.get("keep_days", 30))
    if days not in (0, 7, 10, 30, 90, 180, 365):
        raise BizError(400, "Thời gian lưu không hợp lệ")
    if days == int(db.get_section("audit").get("keep_days") or 0):
        return {"ok": True}
    db.put_section("audit", {"keep_days": days})
    db.audit_purge()
    db.audit(a["username"], "audit.keep", str(days))
    return {"ok": True}


@router.get("/api/admin/backups")
async def adm_backups(r: Request):
    need_admin(r)
    return {"ok": True, "items": db.backup_list()}


@router.post("/api/admin/backups")
async def adm_backup_now(r: Request):
    a = need_admin(r)
    name = await asyncio.to_thread(db.backup_now)
    db.audit(a["username"], "backup.create", name)
    return {"ok": True, "name": name, "items": db.backup_list()}
