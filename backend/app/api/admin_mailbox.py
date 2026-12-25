"""Hộp thư chung của các Gmail hệ thống: xem thư khách trả lời, trả lời, chuyển tiếp, soạn mới."""

import asyncio

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

from app.api.deps import body, limit, need_admin, to_int
from app.core import database as db
from app.services.marketing import mailbox

router = APIRouter()
P = "/api/admin/mailbox"
SHOW = ("image/png", "image/jpeg", "image/gif", "image/webp", "application/pdf")


@router.get(P + "/state")
async def mb_state(r: Request):
    need_admin(r)
    return {"ok": True, **await asyncio.to_thread(mailbox.state)}


@router.post(P + "/sync")
async def mb_sync(r: Request):
    need_admin(r)
    limit(r, "mailbox_sync", 12, 60)
    return {"ok": True, "n": mailbox.refresh()}


@router.get(P + "/threads")
async def mb_threads(r: Request):
    need_admin(r)
    q = r.query_params
    return {"ok": True, **await asyncio.to_thread(mailbox.threads, dict(q), to_int(q.get("before")), to_int(q.get("size"), 50))}


@router.get(P + "/threads/{i}")
async def mb_thread(i: int, r: Request):
    need_admin(r)
    d = mailbox.detail(i)
    if d["thread"]["unread"] and r.query_params.get("read") != "0":
        mailbox.act([i], "read")
    return {"ok": True, **d}


@router.post(P + "/act")
async def mb_act(r: Request):
    a = need_admin(r)
    d = await body(r)
    act = str(d.get("act") or "")
    n = await asyncio.to_thread(mailbox.act, d.get("ids") or [], act, d if d.get("all") else None)
    if act == "delete":
        db.audit(a["username"], "mailbox.delete", "", str(n))
    return {"ok": True, "n": n}


@router.post(P + "/threads/{i}/send")
async def mb_send(i: int, r: Request):
    a = need_admin(r)
    limit(r, "mailbox_send", 30, 60)
    m = mailbox.reply(i, await body(r))
    db.audit(a["username"], "mailbox.reply", str(i))
    return {"ok": True, "msg": await mailbox.deliver(m["id"])}


@router.post(P + "/compose")
async def mb_compose(r: Request):
    a = need_admin(r)
    limit(r, "mailbox_send", 30, 60)
    t, m = mailbox.compose(await body(r))
    db.audit(a["username"], "mailbox.compose", str(t))
    return {"ok": True, "thread": t, "msg": await mailbox.deliver(m["id"])}


@router.post(P + "/msgs/{i}/retry")
async def mb_retry(i: int, r: Request):
    need_admin(r)
    mailbox.retry(i)
    return {"ok": True, "msg": await mailbox.deliver(i)}


@router.get(P + "/files/{mid}/{n}")
async def mb_file(mid: int, n: int, r: Request):
    need_admin(r)
    p, f = mailbox.file(mid, n)
    ok = f["type"] in SHOW and r.query_params.get("dl") != "1"
    return FileResponse(p, media_type=f["type"] if ok else "application/octet-stream", filename=f["name"], content_disposition_type="inline" if ok else "attachment", headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=604800"})
