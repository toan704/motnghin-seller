"""Hộp thư Zalo chung cho cả đội. Quản trị thêm tài khoản và chọn ai được phản hồi; người được chọn chỉ dùng phần hội thoại."""

import mimetypes

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

from app.api.deps import body, limit, need_admin, need_zalo, to_int
from app.core import database as db
from app.core.errors import BizError
from app.services.zalo import hub, store

router = APIRouter()
P = "/api/zalo"
SHOW = ("image/png", "image/jpeg", "image/webp", "image/gif", "audio/mp4", "audio/aac", "audio/mpeg", "video/mp4")


@router.get(P + "/state")
async def z_state(r: Request):
    u = need_zalo(r)
    store.ensure()
    return {"ok": True, **hub.state(u)}


# ---------- tài khoản, chỉ quản trị ----------


@router.post(P + "/qr")
async def z_qr(r: Request):
    need_admin(r)
    limit(r, "zalo_qr", 10, 300)
    return {"ok": True, "sess": hub.qr_start()}


@router.get(P + "/qr/{sess}")
async def z_qr_get(sess: str, r: Request):
    need_admin(r)
    q = hub.QR.get(sess)
    if not q:
        raise BizError(404, "Mã đã đóng")
    return {"ok": True, "bridge": hub.bridge.step, **{k: v for k, v in q.items() if k != "t"}}


@router.delete(P + "/qr/{sess}")
async def z_qr_del(sess: str, r: Request):
    need_admin(r)
    await hub.qr_cancel(sess)
    return {"ok": True}


@router.post(P + "/retry")
async def z_retry(r: Request):
    """Bật lại phần Zalo sau khi lỗi (vừa cài Node.js, vừa có mạng)."""
    need_admin(r)
    hub.bridge.on_event = hub.on_event
    hub.bridge.start()
    return {"ok": True}


@router.post(P + "/accounts/{i}/{act}")
async def z_acc(i: int, act: str, r: Request):
    a = need_admin(r)
    if act == "connect":
        await hub.connect(i)
    elif act == "stop":
        await hub.stop(i)
    elif act == "sync":
        await hub.bridge.call("book", timeout=120, uid=store.account(i)["uid"])
    else:
        raise BizError(404, "Không có thao tác này")
    db.audit(a["username"], "zalo." + act, str(i))
    return {"ok": True}


@router.put(P + "/accounts/{i}")
async def z_acc_put(i: int, r: Request):
    need_admin(r)
    store.account(i)
    db.ex("UPDATE zalo_accounts SET label=? WHERE id=?", (str((await body(r)).get("label") or "").strip()[:40], i))
    store.live("acc")
    return {"ok": True}


@router.delete(P + "/accounts/{i}")
async def z_acc_del(i: int, r: Request):
    a = need_admin(r)
    await hub.stop(i, remove=True)
    db.audit(a["username"], "zalo.remove", str(i))
    return {"ok": True}


@router.get(P + "/staff")
async def z_staff(r: Request):
    need_admin(r)
    store.ensure()
    q = "%" + str(r.query_params.get("q") or "").strip() + "%"
    cols = "id, username, full_name, email, role, zalo"
    out = {"rows": db.q(f"SELECT {cols} FROM users WHERE role='admin' OR zalo=1 ORDER BY role, username")}
    if len(q) > 4:
        out["found"] = db.q(f"SELECT {cols} FROM users WHERE role<>'admin' AND zalo=0 AND blocked=0 AND (username LIKE ? OR email LIKE ? OR full_name LIKE ? OR phone LIKE ?) LIMIT 8", (q, q, q, q))
    return {"ok": True, **out}


@router.put(P + "/staff/{uid}")
async def z_staff_put(uid: int, r: Request):
    a = need_admin(r)
    on = 1 if (await body(r)).get("on") else 0
    u = db.one("SELECT username, role FROM users WHERE id=?", (uid,))
    if not u or u["role"] == "admin":
        raise BizError(400, "Quản trị luôn được phản hồi")
    db.ex("UPDATE users SET zalo=? WHERE id=?", (on, uid))
    for s in store.bus.subs:
        if s.user_id == uid:
            s.zalo = bool(on)
    db.audit(a["username"], "zalo.staff", u["username"], "cho phép" if on else "thu quyền")
    store.live("acc")
    return {"ok": True}


# ---------- hội thoại ----------


@router.get(P + "/threads")
async def z_threads(r: Request):
    u = need_zalo(r)
    p = r.query_params
    return {"ok": True, **store.threads(u["id"], to_int(p.get("acc")), p.get("f") or "all", p.get("q") or "", p.get("kind") or "", to_int(p.get("before")), to_int(p.get("size"), 60)), "badge": store.badge()}


@router.get(P + "/threads/{i}")
async def z_thread(i: int, r: Request):
    need_zalo(r)
    t = store.get_thread(i)
    return {"ok": True, "thread": store.one_thread(i), **(store.customer(t) if not t["kind"] else {})}


@router.get(P + "/threads/{i}/msgs")
async def z_msgs(i: int, r: Request):
    need_zalo(r)
    p = r.query_params
    return {"ok": True, "thread": store.one_thread(i), **store.msgs(i, to_int(p.get("before")), to_int(p.get("size"), 50))}


@router.put(P + "/threads/{i}")
async def z_thread_put(i: int, r: Request):
    u = need_zalo(r)
    d = await body(r)
    t = store.get_thread(i)
    if "assignee" in d:
        w = to_int(d["assignee"])
        if w and w not in store.names():
            raise BizError(400, "Người này chưa được phản hồi Zalo")
        db.ex("UPDATE zalo_threads SET assignee=? WHERE id=?", (w, i))
    if "done" in d:
        db.ex("UPDATE zalo_threads SET done=?, unread=CASE WHEN ? THEN 0 ELSE unread END, wait_at=CASE WHEN ? THEN 0 ELSE wait_at END WHERE id=?", (int(bool(d["done"])),) * 3 + (i,))
    if "pin" in d:
        db.ex("UPDATE zalo_threads SET pin=? WHERE id=?", (int(bool(d["pin"])), i))
    if "note" in d:
        db.ex("UPDATE zalo_threads SET note=? WHERE id=?", (str(d["note"] or "").strip()[:1000], i))
    if "customer" in d:
        k = str(d["customer"] or "").strip()
        c = db.one("SELECT id FROM users WHERE username=? OR email=? OR phone=?", (k, k, k)) if k else {"id": 0}
        if not c:
            raise BizError(404, "Không tìm thấy khách này trên web")
        db.ex("UPDATE zalo_threads SET user_id=? WHERE id=?", (c["id"], i))
        db.audit(u["username"], "zalo.link", t["name"], k)
    store.live("list", thread=i)
    return {"ok": True, "thread": store.one_thread(i)}


@router.post(P + "/threads/{i}/read")
async def z_read(i: int, r: Request):
    need_zalo(r)
    await hub.read(i)
    return {"ok": True}


@router.post(P + "/threads/{i}/typing")
async def z_typing(i: int, r: Request):
    """Báo cho đồng đội biết ai đang phản hồi, và cho khách thấy đang nhập."""
    u = need_zalo(r)
    t = store.get_thread(i)
    store.live("staff", thread=i, who=u["id"], name=u.get("full_name") or u["username"])
    a = store.account(t["acc_id"])
    if a["status"] == "on" and hub.bridge.ready:
        try:
            await hub.bridge.call("typing", timeout=8, uid=a["uid"], tid=t["tid"], kind=t["kind"])
        except BizError:
            pass
    return {"ok": True}


@router.post(P + "/threads/{i}/send")
async def z_send(i: int, r: Request):
    u = need_zalo(r)
    limit(r, "zalo_send", 40, 60)
    ids = hub.send(i, u, await body(r))
    who = store.names()
    return {"ok": True, "rows": [store._mv(store.msg(x), who) for x in ids]}


@router.post(P + "/threads/{i}/history")
async def z_history(i: int, r: Request):
    need_zalo(r)
    t = store.get_thread(i)
    a = store.account(t["acc_id"])
    return {"ok": True, **(await hub.bridge.call("history", uid=a["uid"], tid=t["tid"]) if t["kind"] else {"n": 0})}


@router.post(P + "/msgs/{i}/{act}")
async def z_msg_act(i: int, act: str, r: Request):
    u = need_zalo(r)
    if act == "retry":
        hub.retry(i)
    elif act == "undo":
        await hub.undo(i)
        db.audit(u["username"], "zalo.undo", str(i))
    elif act == "react":
        await hub.react(i, str((await body(r)).get("icon") or "")[:20])
    else:
        raise BizError(404, "Không có thao tác này")
    return {"ok": True}


@router.get(P + "/media/{i}")
async def z_media(i: int, r: Request):
    need_zalo(r)
    m = store.msg(i)
    f = (store.DIR / m["file"]).resolve() if m["file"] else None
    if not f or store.DIR.resolve() not in f.parents or not f.is_file():
        raise BizError(404, "Tệp không còn")
    mt = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
    name = store.json.loads(m["data"]).get("name") or f.name
    return FileResponse(f, media_type=mt if mt in SHOW else "application/octet-stream", filename=name, content_disposition_type="inline" if mt in SHOW else "attachment", headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=604800"})


# ---------- tìm người, nhãn dán, mẫu ----------


@router.get(P + "/people")
async def z_people(r: Request):
    need_zalo(r)
    return {"ok": True, **hub.people(to_int(r.query_params.get("acc")), r.query_params.get("q") or "")}


@router.post(P + "/find")
async def z_find(r: Request):
    need_zalo(r)
    d = await body(r)
    return {"ok": True, "user": await hub.find(to_int(d.get("acc")), str(d.get("phone") or ""))}


@router.post(P + "/friend")
async def z_friend(r: Request):
    u = need_zalo(r)
    d = await body(r)
    act = str(d.get("act") or "")
    if act not in ("add", "accept", "reject"):
        raise BizError(404, "Không có thao tác này")
    await hub.friend(to_int(d.get("acc")), str(d.get("uid") or ""), act, str(d.get("text") or ""))
    db.audit(u["username"], "zalo.friend", str(d.get("uid")), act)
    return {"ok": True}


@router.post(P + "/open")
async def z_open(r: Request):
    """Mở hội thoại với một người đã tìm thấy hoặc trong danh bạ."""
    need_zalo(r)
    d = await body(r)
    a = store.account(to_int(d.get("acc")))
    p = db.one("SELECT uid FROM zalo_people WHERE acc_id=? AND uid=?", (a["id"], str(d.get("uid") or "")))
    if not p:
        raise BizError(404, "Không tìm thấy người này")
    return {"ok": True, "thread": store.one_thread(store.thread(a["id"], p["uid"], 0)["id"])}


@router.get(P + "/stickers")
async def z_stickers(r: Request):
    need_zalo(r)
    p = r.query_params
    return {"ok": True, **await hub.bridge.call("stickers", uid=store.account(to_int(p.get("acc")))["uid"], q=(p.get("q") or "")[:40])}


@router.post(P + "/quick")
async def z_quick(r: Request):
    need_zalo(r)
    return {"ok": True, "items": hub.quick_save(await body(r))}


@router.delete(P + "/quick/{i}")
async def z_quick_del(i: int, r: Request):
    need_zalo(r)
    db.ex("DELETE FROM zalo_quick WHERE id=?", (i,))
    store.live("acc")
    return {"ok": True, "items": hub.quick()}
