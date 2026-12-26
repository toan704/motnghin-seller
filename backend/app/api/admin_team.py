from fastapi import APIRouter, Request, Response
from fastapi.responses import FileResponse

from app.api.deps import body, limit, need_admin, to_int
from app.core import database as db
from app.core.events import bus
from app.core.errors import BizError
from app.integrations import mailer
from app.integrations.payments import payment_client
from app.services import book, mailtpl, share, team, teamchat

router = APIRouter()


def _tell(what: str, by: int = 0) -> None:
    bus.publish("team", {"what": what, "by": by}, admin_only=True)


@router.get("/api/admin/team")
async def team_get(r: Request):
    need_admin(r)
    q = r.query_params
    return {"ok": True, **team.view(q.get("d1", ""), q.get("d2", ""))}


@router.post("/api/admin/team/mark")
async def team_mark(r: Request):
    need_admin(r)
    d = await body(r)
    team.mark(to_int(d.get("who"), 0), d.get("day"), str(d.get("kind") or ""), str(d.get("note") or ""))
    _tell("event")
    return {"ok": True}


@router.post("/api/admin/team/meet")
async def team_meet(r: Request):
    a = need_admin(r)
    d = await body(r)
    teamchat.card(a["id"], "meet", team.meet(d))
    db.audit(a["username"], "team.event", str(d.get("note") or ""), str(d.get("day") or ""))
    _tell("event")
    return {"ok": True}


@router.delete("/api/admin/team/meet/{eid}")
async def team_meet_del(eid: int, r: Request):
    a = need_admin(r)
    team.meet_del(eid)
    db.audit(a["username"], "team.event_del", str(eid), "")
    _tell("event")
    return {"ok": True}


@router.get("/api/admin/team/tasks")
async def team_tasks(r: Request):
    need_admin(r)
    return {"ok": True, "tasks": team.tasks()}


@router.post("/api/admin/team/tasks")
async def team_task_put(r: Request):
    a = need_admin(r)
    d = await body(r)
    tid = team.task_save(d, a["username"])
    if not d.get("id"):
        teamchat.card(a["id"], "task", tid)
    db.audit(a["username"], "team.task", str(d.get("title") or "")[:80], "")
    _tell("task")
    return {"ok": True, "tasks": team.tasks()}


@router.post("/api/admin/team/tasks/{tid}/done")
async def team_task_done(tid: int, r: Request):
    a = need_admin(r)
    team.task_done(tid, bool((await body(r)).get("on")), a["username"])
    _tell("task")
    return {"ok": True, "tasks": team.tasks()}


@router.delete("/api/admin/team/tasks/{tid}")
async def team_task_del(tid: int, r: Request):
    need_admin(r)
    team.task_del(tid)
    _tell("task")
    return {"ok": True, "tasks": team.tasks()}


# ---------- trao đổi (D-261) ----------

C = "/api/admin/team/chat"


@router.get(C)
async def chat_get(r: Request):
    a = need_admin(r)
    q = r.query_params
    return {"ok": True, **teamchat.rows(a["id"], to_int(q.get("before"), 0), q.get("q", ""))}


@router.get(C + "/brief")
async def chat_brief(r: Request):
    return {"ok": True, **teamchat.brief(need_admin(r)["id"])}


@router.get(C + "/unread")
async def chat_unread(r: Request):
    return {"ok": True, "n": teamchat.unread(need_admin(r)["id"])}


@router.post(C)
async def chat_say(r: Request):
    a = need_admin(r)
    limit(r, "team_chat", 60, 60)
    teamchat.say(a["id"], await body(r))
    _tell("chat", a["id"])
    return {"ok": True, **teamchat.rows(a["id"])}


@router.post(C + "/money")
async def chat_money(r: Request):
    a = need_admin(r)
    d = await body(r)
    teamchat.money(a["id"], {**d, "who": to_int(d.get("who"), 0), "amount": to_int(d.get("amount"), 0)})
    db.audit(a["username"], "book." + str(d.get("kind")), str(d.get("note") or "")[:80], str(to_int(d.get("amount"), 0)))
    _tell("chat", a["id"])
    _tell("book")
    return {"ok": True, **teamchat.rows(a["id"])}


@router.post(C + "/read")
async def chat_read(r: Request):
    a = need_admin(r)
    teamchat.read(a["id"])
    _tell("seen", a["id"])
    return {"ok": True}


@router.delete(C + "/{i}")
async def chat_undo(i: int, r: Request):
    a = need_admin(r)
    teamchat.undo(a["id"], i)
    _tell("chat", a["id"])
    _tell("book")
    return {"ok": True}


@router.get(C + "/{i}/{k}")
async def chat_file(i: int, k: str, r: Request):
    need_admin(r)
    p, f = teamchat.file(i, k)
    show = f["type"] in teamchat.SHOW and r.query_params.get("dl") != "1"
    return FileResponse(p, media_type=f["type"] if show else "application/octet-stream", filename=f["name"], content_disposition_type="inline" if show else "attachment", headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=604800"})


@router.post("/api/admin/team/ping")
async def team_ping(r: Request):
    """Gửi thử tới email và Telegram riêng của một người."""
    need_admin(r)
    mid = to_int((await body(r)).get("id"), 0)
    m = next((x for x in share.people() if x["id"] == mid), None)
    if not m or not (m["email"] or m["tg"]):
        raise BizError(400, "Người này chưa có email hay Telegram")
    out, tg = [], db.get_section("telegram")
    if m["tg"]:
        res = await payment_client.send_telegram_message(tg.get("token") or "", m["tg"], f"Chào {m['name']}, đây là tin thử từ lịch nhóm.") if tg.get("on") else {"error": "chưa bật Telegram"}
        out.append(("Telegram", bool(res.get("ok")), str(res.get("description") or res.get("error") or "")))
    if m["email"]:
        if mailer.ready():
            t = mailtpl.note("meet", "Tin thử từ lịch nhóm", [f"Chào {m['name']}, từ nay lịch họp sẽ gửi tới đây."])
            ok, err = await mailer.send(m["email"], "Tin thử từ lịch nhóm", t["html"], t["text"], images=t["images"])
            out.append(("Email", ok, err))
        else:
            out.append(("Email", False, "chưa nối Gmail"))
    return {"ok": True, "sent": [{"to": a, "ok": b, "err": c[:120]} for a, b, c in out]}


@router.get("/api/admin/team/accounts")
async def team_accounts(r: Request):
    need_admin(r)
    return {"ok": True, "rows": share.accounts(r.query_params.get("q") or "")}


@router.post("/api/admin/team/member")
async def team_member(r: Request):
    """Có `user` là thêm hoặc gắn một tài khoản hệ thống; không có là sửa cách chia và nơi nhận tin."""
    a = need_admin(r)
    d = await body(r)
    if d.get("user") is not None:
        mid = share.member_add(to_int(d["user"], 0), to_int(d.get("id"), 0))
        db.audit(a["username"], "team.join", db.one("SELECT name FROM share_members WHERE id=?", (mid,))["name"], "")
        _tell("event")
        return {"ok": True, "id": mid}
    try:
        part = float(str(d["part"]).replace(",", ".")) if d.get("part") not in (None, "") else None
    except ValueError:
        part = 0
    share.member_set(to_int(d.get("id"), 0), part, None if d.get("email") is None else str(d["email"]), None if d.get("tg") is None else str(d["tg"]))
    _tell("event")
    return {"ok": True}


@router.delete("/api/admin/team/member/{mid}")
async def team_member_del(mid: int, r: Request):
    need_admin(r)
    share.member_off(mid)
    _tell("event")
    return {"ok": True}


@router.get("/api/admin/team/book")
async def book_get(r: Request):
    need_admin(r)
    return {"ok": True, **book.view(to_int(r.query_params.get("no"), 0))}


@router.post("/api/admin/team/book")
async def book_add(r: Request):
    a = need_admin(r)
    d = await body(r)
    kind, amount = str(d.get("kind") or ""), to_int(d.get("amount"), 0)
    bid = book.add(kind, to_int(d.get("who"), 0), amount, str(d.get("note") or ""))
    teamchat.card(a["id"], "book", bid)
    db.audit(a["username"], "book." + kind, str(d.get("note") or "")[:80], str(amount))
    _tell("book")
    return {"ok": True, "id": bid, **book.view()}


@router.post("/api/admin/team/book/{i}/pic")
async def book_pic_add(i: int, r: Request):
    a = need_admin(r)
    if to_int(r.headers.get("content-length"), 0) > book.PIC_MAX + 1024:
        raise BizError(413, "Ảnh quá lớn, tối đa 5 MB")
    book.pic_add(i, await r.body())
    db.audit(a["username"], "book.pic", str(i), "")
    _tell("book")
    return {"ok": True, **book.view()}


@router.get("/api/admin/team/pic/{i}")
def book_pic(i: int, r: Request):
    need_admin(r)
    x = book.pic_get(i)
    return Response(x["raw"], media_type=x["mime"], headers={"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"})


@router.delete("/api/admin/team/pic/{i}")
async def book_pic_del(i: int, r: Request):
    a = need_admin(r)
    book.pic_del(i)
    db.audit(a["username"], "book.pic_del", str(i), "")
    _tell("book")
    return {"ok": True, **book.view()}


@router.delete("/api/admin/team/book/{i}")
async def book_del(i: int, r: Request):
    a = need_admin(r)
    x = book.drop(i)
    if x:
        db.audit(a["username"], "book.del", x["note"][:80], str(x["amount"]))
    _tell("book")
    return {"ok": True, **book.view()}


@router.post("/api/admin/team/start")
async def book_start(r: Request):
    a = need_admin(r)
    share.start_at(to_int((await body(r)).get("at"), 0))
    db.audit(a["username"], "share.start", "", "")
    _tell("book")
    return {"ok": True, **book.view()}


@router.post("/api/admin/team/close")
async def book_close(r: Request):
    a = need_admin(r)
    t = (await body(r)).get("total")
    v = book.close(a["username"], int(t) if t is not None else None)
    _tell("book")
    return {"ok": True, **v}


@router.post("/api/admin/team/reopen")
async def book_reopen(r: Request):
    a = need_admin(r)
    v = book.reopen(a["username"], to_int((await body(r)).get("no"), 0))
    _tell("book")
    return {"ok": True, **v}
