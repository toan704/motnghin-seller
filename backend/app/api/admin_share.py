from fastapi import APIRouter, Request

from app.api.deps import body, need_admin, to_int
from app.core import database as db
from app.services import share

router = APIRouter()


@router.get("/api/admin/share")
async def share_get(r: Request):
    need_admin(r)
    return {"ok": True, **share.view(to_int(r.query_params.get("no"), 0))}


@router.post("/api/admin/share/cost")
async def share_cost(r: Request):
    a = need_admin(r)
    d = await body(r)
    if d.get("copy"):
        return {"ok": True, "copied": share.cost_copy(), **share.view()}
    share.cost_add(str(d.get("kind") or ""), str(d.get("name") or ""), to_int(d.get("amount"), 0), to_int(d.get("at"), 0))
    db.audit(a["username"], "share.cost", str(d.get("name") or d.get("kind")), str(to_int(d.get("amount"), 0)))
    return {"ok": True, **share.view()}


@router.delete("/api/admin/share/cost/{cid}")
async def share_cost_del(cid: int, r: Request):
    a = need_admin(r)
    db.audit(a["username"], "share.cost_del", share.cost_del(cid), "")
    return {"ok": True, **share.view()}


@router.post("/api/admin/share/member")
async def share_member(r: Request):
    need_admin(r)
    d = await body(r)
    try:
        part = float(str(d.get("part") or 1).replace(",", "."))
    except ValueError:
        part = 0
    share.member_save(to_int(d.get("id"), 0), str(d.get("name") or ""), part)
    return {"ok": True, **share.view()}


@router.delete("/api/admin/share/member/{mid}")
async def share_member_del(mid: int, r: Request):
    need_admin(r)
    share.member_off(mid)
    return {"ok": True, **share.view()}


@router.post("/api/admin/share/start")
async def share_start(r: Request):
    need_admin(r)
    share.start_at(to_int((await body(r)).get("at"), 0))
    return {"ok": True, **share.view()}


@router.post("/api/admin/share/close")
async def share_close(r: Request):
    a = need_admin(r)
    d = await body(r)
    return {"ok": True, **share.close(a["username"], int(d["pot"]) if d.get("pot") is not None else None, str(d.get("note") or ""))}


@router.post("/api/admin/share/reopen")
async def share_reopen(r: Request):
    a = need_admin(r)
    return {"ok": True, **share.reopen(a["username"], to_int((await body(r)).get("no"), 0))}
