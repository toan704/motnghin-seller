import asyncio
import contextlib
from urllib.parse import urlsplit

from fastapi import APIRouter, Request, Response, WebSocket
from fastapi.responses import FileResponse

from app.api.deps import COOKIE, body, limit, need_admin, to_int, via_tunnel
from app.core import database as db
from app.core import security, site
from app.core.events import bus
from app.services import bugs, teamchat
from app.services.room import hub

router = APIRouter()
R, B = "/api/admin/team/room", "/api/admin/team/bugs"


@router.websocket(R)
async def room_ws(ws: WebSocket):
    sid = ws.cookies.get(COOKIE)
    u = security.session_user(sid)
    host = ws.headers.get("x-forwarded-host") or ws.headers.get("host") or ""
    await ws.accept()  # nhận rồi mới đóng thì trình duyệt mới đọc được mã 4001, 4003 để thôi nối lại
    if urlsplit(ws.headers.get("origin") or "").netloc.lower() not in (host.lower(), urlsplit(site.base()).netloc.lower()):  # trang lạ mở lén bằng phiên của quản trị
        await ws.close(4003)
        return
    if not u or u["role"] != "admin":
        await ws.close(4001)
        return
    with contextlib.suppress(RuntimeError):
        await hub.join(ws, u, sid, str(ws.query_params.get("tab") or "")[:16])


@router.get(R + "/state")
async def room_state(r: Request):
    return {"ok": True, **hub.state(need_admin(r))}


@router.get(R + "/peek/{i}")
async def room_peek(i: int, r: Request):
    a = need_admin(r)
    limit(r, "peek", 600, 60)
    return Response(await hub.peek(a, i), media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.post(R + "/share")
async def room_share(r: Request):
    a = need_admin(r)
    limit(r, "room", 12, 60)
    if (await body(r)).get("on"):
        await hub.start(a, bool(r.client and r.client.host in ("127.0.0.1", "::1") and not via_tunnel(r) and r.url.hostname in ("localhost", "127.0.0.1")))
    else:
        hub.stop(a)
    return {"ok": True, **hub.state(a)}


@router.post(R + "/allow")
async def room_allow(r: Request):
    a = need_admin(r)
    d = await body(r)
    hub.allow(a, to_int(d.get("id"), 0), bool(d.get("on")))
    return {"ok": True, **hub.state(a)}


# ---------- báo lỗi (D-266) ----------


def _tell() -> None:
    bus.publish("team", {"what": "bug"}, admin_only=True)


@router.get(B)
async def bug_list(r: Request):
    need_admin(r)
    return {"ok": True, "rows": bugs.rows()}


@router.post(B)
async def bug_add(r: Request):
    a = need_admin(r)
    limit(r, "bug", 20, 60)
    i = await asyncio.to_thread(bugs.add, a["id"], await body(r))
    teamchat.card(a["id"], "bug", i)
    db.audit(a["username"], "bug.add", str(i))
    bus.publish("team", {"what": "chat", "by": a["id"]}, admin_only=True)
    _tell()
    return {"ok": True, "id": i, "rows": bugs.rows()}


@router.get(B + "/pack")
async def bug_pack(r: Request):
    need_admin(r)
    return Response(await asyncio.to_thread(bugs.pack), media_type="application/zip", headers={"Content-Disposition": 'attachment; filename="bao-loi.zip"', "Cache-Control": "no-store"})


@router.put(B + "/{i}")
async def bug_put(i: int, r: Request):
    need_admin(r)
    bugs.put(i, await body(r))
    _tell()
    return {"ok": True, "rows": bugs.rows()}


@router.delete(B + "/{i}")
async def bug_cut(i: int, r: Request):
    a = need_admin(r)
    bugs.cut(i)
    db.audit(a["username"], "bug.del", str(i))
    _tell()
    return {"ok": True, "rows": bugs.rows()}


@router.get(B + "/{i}/{n}")
async def bug_file(i: int, n: str, r: Request):
    need_admin(r)
    p = bugs.file(i, n)
    show = p.suffix.lower() in bugs._SHOW
    return FileResponse(p, filename=p.name, content_disposition_type="inline" if show else "attachment", headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=604800"})
