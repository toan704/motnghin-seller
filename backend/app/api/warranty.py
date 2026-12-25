import urllib.parse
from typing import Any

from fastapi import APIRouter, Request
from fastapi.responses import Response

from app.api.deps import body, limit, need_admin, need_user, to_int
from app.core.errors import BizError
from app.services.warranty import (
    SUP_MAX,
    cancel_claim,
    claim_file_add,
    claim_file_get,
    claim_gates,
    claim_say,
    claim_seen,
    create_claim,
    eligible_orders,
    for_guest,
    my_claims,
    support_orders,
)

router = APIRouter()


@router.get("/api/warranty")
async def my_warranty(r: Request):
    u = need_user(r)
    cl = my_claims(u["id"])
    return {
        "ok": True,
        "claims": cl,
        "eligible": eligible_orders(u),
        "orders": support_orders(u),
        "unread": sum(1 for c in cl if c["unread_user"] > 0),
        "open": sum(1 for c in cl if c["status"] in ("pending", "working")),
        "blocked": bool(u.get("war_off")),
        "gates": claim_gates(u, cl),
    }


@router.post("/api/warranty")
async def war_create(r: Request):
    u = need_user(r)
    limit(r, "warc", 6, 60)
    d = await body(r)
    c = create_claim(
        u, str(d.get("order", "")), str(d.get("kind", "")), to_int(d.get("qty"), 1), str(d.get("reason", ""))
    )
    return {"ok": True, "claim": for_guest(c)}


@router.post("/api/warranty/{cid}/seen")
async def war_seen(cid: int, r: Request):
    u = need_user(r)
    claim_seen(cid, "user", u["id"])
    return {"ok": True}


@router.post("/api/admin/warranty/{cid}/seen")
async def adm_war_seen(cid: int, r: Request):
    need_admin(r)
    claim_seen(cid, "admin")
    return {"ok": True}


@router.post("/api/orders/{code}/warranty")
async def create_warranty(code: str, r: Request):
    u = need_user(r)
    d = await body(r)
    c = create_claim(u, code, str(d.get("kind", "")), to_int(d.get("qty"), 1), str(d.get("reason", "")))
    return {"ok": True, "claim": for_guest(c)}


@router.post("/api/warranty/{cid}/say")
async def war_say(cid: int, r: Request):
    u = need_user(r)
    limit(r, "say", 10, 60)
    d = await body(r)
    return {
        "ok": True,
        "claim": for_guest(claim_say(
            cid,
            "user",
            str(d.get("text", "")),
            user_id=u["id"],
            atts=_ids(d.get("atts")),
            reply_to=to_int(d.get("reply"), 0),
            first=bool(d.get("first")),
        )),
    }


@router.post("/api/warranty/{cid}/cancel")
async def war_cancel(cid: int, r: Request):
    u = need_user(r)
    limit(r, "warx", 8, 60)
    return {"ok": True, "claim": for_guest(cancel_claim(cid, u))}


def _ids(v: Any) -> list:
    return [to_int(x, 0) for x in v][:6] if isinstance(v, list) else []


async def _raw_upload(r: Request) -> tuple:
    n = to_int(r.headers.get("content-length"), 0)
    if n > SUP_MAX + 1024:
        raise BizError(413, "Tệp quá lớn, tối đa 5 MB")
    raw = await r.body()
    return (urllib.parse.unquote(r.headers.get("x-filename", "tep")), raw)


@router.post("/api/warranty/{cid}/file")
async def war_file(cid: int, r: Request):
    u = need_user(r)
    limit(r, "warf", 20, 60)
    name, raw = await _raw_upload(r)
    return {"ok": True, "file": claim_file_add(cid, "user", u["id"], name, raw)}


@router.post("/api/admin/warranty/{cid}/file")
async def adm_war_file(cid: int, r: Request):
    need_admin(r)
    name, raw = await _raw_upload(r)
    return {"ok": True, "file": claim_file_add(cid, "admin", None, name, raw)}


@router.get("/api/support/file/{fid}")
async def support_file(fid: int, r: Request):
    u = need_user(r)
    f = claim_file_get(fid, u)
    if not f["path"].exists():
        raise BizError(404, "Không tìm thấy tệp")
    img = f["mime"].startswith("image/") and r.query_params.get("dl") != "1"
    cd = ("inline" if img else "attachment") + "; filename*=UTF-8''" + urllib.parse.quote(f["name"])
    return Response(
        f["path"].read_bytes(),
        media_type=f["mime"],
        headers={
            "Content-Disposition": cd,
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=3600",
            "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; sandbox",
        },
    )


@router.post("/api/admin/warranty/{cid}/say")
async def adm_war_say(cid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    return {
        "ok": True,
        "claim": claim_say(
            cid,
            "admin",
            str(d.get("text", "")),
            actor=a["username"],
            atts=_ids(d.get("atts")),
            reply_to=to_int(d.get("reply"), 0),
        ),
    }
