import json

from fastapi import APIRouter, Request

from app.api.deps import body, need_user, to_int
from app.core import database as db
from app.services import inbox

router = APIRouter()


def _aud(u):
    return (u["id"], inbox.ADMIN) if u["role"] == "admin" else (u["id"],)


@router.get("/api/notifs")
async def my_notifs(r: Request):
    u = need_user(r)
    aud = _aud(u)
    q = ",".join("?" * len(aud))
    grp = str(r.query_params.get("group") or "")[:12]
    only = r.query_params.get("unread") == "1"
    lim = max(1, min(200, to_int(r.query_params.get("limit"), 50)))
    before = to_int(r.query_params.get("before"), 0)
    sql = f"SELECT * FROM notifs WHERE (grp='support' OR user_id=0) AND user_id IN ({q})"
    args = list(aud)
    if grp:
        sql += " AND grp=?"
        args.append(grp)
    if only:
        sql += " AND read_at=0"
    if before:
        sql += " AND id<?"
        args.append(before)
    rows = db.q(sql + " ORDER BY id DESC LIMIT ?", (*args, lim))
    cnt = db.q(
        f"SELECT grp, COUNT(*) c FROM notifs WHERE (grp='support' OR user_id=0) AND user_id IN ({q}) AND read_at=0 GROUP BY grp",
        tuple(aud),
    )
    by = {c["grp"]: c["c"] for c in cnt}
    return {"ok": True, "items": [inbox.view(x) for x in rows], "unread": sum(by.values()), "by": by}


@router.post("/api/notifs/read")
async def read_notifs(r: Request):
    u = need_user(r)
    d = await body(r)
    aud = _aud(u)
    q = ",".join("?" * len(aud))
    t = db.now()
    ids = [to_int(i) for i in (d.get("ids") or []) if to_int(i)][:200]
    if ids:
        k = ",".join("?" * len(ids))
        db.ex(f"UPDATE notifs SET read_at=? WHERE read_at=0 AND user_id IN ({q}) AND id IN ({k})", (t, *aud, *ids))
    elif d.get("all"):
        grp = str(d.get("group") or "")[:12]
        if grp:
            db.ex(f"UPDATE notifs SET read_at=? WHERE read_at=0 AND grp=? AND user_id IN ({q})", (t, grp, *aud))
        else:
            db.ex(f"UPDATE notifs SET read_at=? WHERE read_at=0 AND user_id IN ({q})", (t, *aud))
    left = db.one(
        f"SELECT COUNT(*) c FROM notifs WHERE (grp='support' OR user_id=0) AND read_at=0 AND user_id IN ({q})",
        tuple(aud),
    )["c"]
    return {"ok": True, "unread": left}


@router.get("/api/me/notif-prefs")
async def get_prefs(r: Request):
    return {"ok": True, "prefs": inbox.prefs_of(need_user(r))}


@router.put("/api/me/notif-prefs")
async def put_prefs(r: Request):
    u = need_user(r)
    p = inbox.clean_prefs(await body(r))
    db.ex("UPDATE users SET notif_prefs=? WHERE id=?", (json.dumps(p, ensure_ascii=False), u["id"]))
    return {"ok": True, "prefs": p}
