"""Nối phần Node với hộp thư: nhận sự kiện, đăng nhập, gửi tin, giới hạn tìm số và kết bạn để tài khoản không bị Zalo khóa."""

import asyncio
import base64
import json
import re
import secrets
import time
from pathlib import Path
from typing import Any, Dict, List

from app.core import database as db
from app.core.errors import BizError
from app.services.zalo import store
from app.services.zalo.bridge import bridge

QR: Dict[str, Dict[str, Any]] = {}
CAP = {"find": (30, 3600, "Mỗi tài khoản chỉ nên tìm 30 số mỗi giờ, thử lại sau"), "add": (20, 86400, "Mỗi tài khoản chỉ nên gửi 20 lời mời kết bạn mỗi ngày, mai gửi tiếp")}
_used: Dict[tuple, List[float]] = {}
_mine: Dict[str, float] = {}
_tasks: set = set()
IMG = (".jpg", ".jpeg", ".png", ".webp")
BAD_EXT = (".exe", ".bat", ".cmd", ".msi", ".scr", ".ps1", ".vbs", ".js", ".jar")


def _bg(co: Any) -> None:
    t = asyncio.get_running_loop().create_task(co)
    _tasks.add(t)
    t.add_done_callback(_tasks.discard)


def on_event(e: Dict[str, Any]) -> None:
    try:
        _event(e)
    except Exception as x:  # một tin lạ không được làm đứt luồng nhận tin
        db.audit("system", "zalo.event", str(e.get("ev")), str(x)[:200])


def _event(e: Dict[str, Any]) -> None:
    k, uid = e.get("ev"), str(e.get("uid") or "")
    if k == "ready":
        store.live("acc")
        for a in store.accounts():
            if a["cred_enc"] and a["status"] not in ("taken", "expired", "stopped"):
                _bg(_login(a))
    elif k == "bridge":
        store.live("acc")
    elif k == "login":
        store.on_login(e)
    elif k == "status":
        store.set_status(uid, e["status"], str(e.get("error") or ""))
    elif k == "msg":
        store.take(uid, e)
    elif k == "old":
        for m in sorted(e["list"], key=lambda x: str((x.get("d") or {}).get("ts") or "").zfill(16)):
            store.take(uid, m, old=True)
    elif k == "undo":
        store.undo(uid, e["msg"], e["cli"])
    elif k == "react":
        if e["from"] != uid or time.time() - _mine.get(e["msg"], 0) > 10:  # tin dội về của cảm xúc vừa thả từ web thì bỏ qua
            store.react(uid, e["msg"], e["cli"], e["from"], e["icon"])
    elif k == "seen":
        store.seen(uid, e["tid"], e["msg"])
    elif k == "typing":
        a = store.by_uid(uid)
        t = a and db.one("SELECT id FROM zalo_threads WHERE acc_id=? AND kind=? AND tid=?", (a["id"], e["kind"], e["tid"]))
        if t:
            store.live("typing", thread=t["id"])
    elif k == "people":
        store.people(uid, e["list"], bool(e.get("full")))
    elif k == "groups":
        store.groups(uid, e["list"])
    elif k == "friend":
        _friend(uid, e)
    elif k == "qr":
        q = QR.get(e["sess"])
        if q is not None:
            q.update({x: e[x] for x in ("step", "image", "name", "avatar", "error", "uid") if x in e})
            store.live("qr", sess=e["sess"])


def _friend(uid: str, e: Dict[str, Any]) -> None:
    a = store.by_uid(uid)
    if not a:
        return
    t, d = e.get("type"), e.get("data")
    if t == 2 and isinstance(d, dict) and not e.get("self"):  # có người xin kết bạn
        who = str(d.get("fromUid") or "")
        db.ex("INSERT INTO zalo_people(acc_id, uid, asking, asked_at) VALUES(?,?,?,?) ON CONFLICT(acc_id, uid) DO UPDATE SET asking=excluded.asking, asked_at=excluded.asked_at", (a["id"], who, str(d.get("message") or "Muốn kết bạn")[:300], db.now()))
        store.live("list")
    elif t in (0, 1) and isinstance(d, str):
        db.ex("UPDATE zalo_people SET friend=?, asking='' WHERE acc_id=? AND uid=?", (1 if t == 0 else 0, a["id"], d))
        store.live("list")


async def _login(a: Dict[str, Any]) -> None:
    c = store.cred(a)
    if not c:
        return
    try:
        await bridge.call("login", timeout=90, cred=c)
    except BizError as e:
        store.set_status(a["uid"], "expired" if re.search(r"cookie|login|đăng nhập|expired", e.message, re.I) else "error", e.message)


def boot() -> None:
    """Mở web là tự nối lại các tài khoản đã có. Chưa thêm tài khoản nào thì không chạy gì thêm."""
    store.ensure()
    bridge.on_event = on_event
    if store.accounts():
        bridge.start()


def state(me: Dict[str, Any]) -> Dict[str, Any]:
    return {"bridge": bridge.step, "bridge_error": bridge.error, "accounts": [store.acc_view(a) for a in store.accounts()], "badge": store.badge(), "me": me["id"], "me_name": me.get("full_name") or me["username"], "admin": me["role"] == "admin", "quick": quick()}


async def _ready(sec: float = 200) -> None:
    bridge.on_event = on_event
    if not bridge.ready:
        bridge.start()
    t = time.time()
    while not bridge.ready:
        if bridge.step.startswith("err_"):
            raise BizError(400, bridge.error)
        if time.time() - t > sec:
            raise BizError(504, "Phần Zalo khởi động lâu quá, thử lại")
        await asyncio.sleep(0.25)


def qr_start() -> str:
    s = secrets.token_hex(8)
    for k in [k for k, v in QR.items() if v["t"] < time.time() - 900]:
        QR.pop(k)
    QR[s] = {"t": time.time(), "step": "boot"}

    async def run() -> None:
        try:
            await _ready()
            await bridge.call("qr", sess=s)
        except BizError as e:
            QR[s].update(step="error", error=e.message)
            store.live("qr", sess=s)

    _bg(run())
    return s


async def qr_cancel(s: str) -> None:
    if QR.pop(s, None) and bridge.ready:
        await bridge.call("qr_cancel", sess=s)


async def connect(i: int) -> None:
    a = store.account(i)
    if not a["cred_enc"]:
        raise BizError(400, "Quét mã QR để đăng nhập lại")
    await _ready()
    store.set_status(a["uid"], "wait")
    _bg(_login(a))


async def stop(i: int, remove: bool = False) -> None:
    a = store.account(i)
    if bridge.ready:
        await bridge.call("stop", uid=a["uid"])
    db.ex("UPDATE zalo_accounts SET status='stopped', error='', live_at=CASE WHEN status='on' THEN ? ELSE live_at END WHERE id=?", (store.now(), i))
    if remove:  # tin nhắn giữ nguyên, đăng nhập lại cùng tài khoản là hiện đủ
        db.ex("UPDATE zalo_accounts SET enabled=0, cred_enc='' WHERE id=?", (i,))
    store.live("acc")


def _cap(k: str, acc: int) -> None:
    n, win, msg = CAP[k]
    t = time.time()
    l = _used[(k, acc)] = [x for x in _used.get((k, acc), []) if x > t - win]
    if len(l) >= n:
        raise BizError(429, msg)
    l.append(t)


# ---------- gửi ----------


def _online(t: Dict[str, Any]) -> Dict[str, Any]:
    a = store.account(t["acc_id"])
    if a["status"] != "on":
        raise BizError(400, f"Tài khoản {a['label'] or a['name']} đang mất kết nối, chưa gửi được")
    return a


async def _deliver(i: int, a: Dict[str, Any], t: Dict[str, Any]) -> None:
    m = store.msg(i)
    d = json.loads(m["data"])
    base = {"uid": a["uid"], "tid": t["tid"], "kind": t["kind"]}
    try:
        if m["type"] == "sticker":
            r = await bridge.call("sticker", **base, st={"id": d["id"], "cateId": d["cateId"], "type": d["stype"]})
        else:
            q = json.loads(m["quote"]) if m["quote"] else None
            o = q and db.one("SELECT raw FROM zalo_msgs WHERE acc_id=? AND msg_id=?", (a["id"], q["msg"]))
            r = await bridge.call("send", timeout=180, **base, text=m["text"], reply=json.loads(o["raw"]) if o and o["raw"] else None, files=[str(store.DIR / m["file"])] if m["file"] else [])
        store.sent(i, r["ids"])
    except BizError as e:
        store.failed(i, e.message)
    except Exception as e:
        store.failed(i, f"Lỗi: {e}")


async def _chain(ids: List[int], a: Dict[str, Any], t: Dict[str, Any]) -> None:
    for i in ids:  # đúng thứ tự: chữ trước, tệp sau
        await _deliver(i, a, t)


def send(tid: int, me: Dict[str, Any], d: Dict[str, Any]) -> List[int]:
    t = store.get_thread(tid)
    a = _online(t)
    text = str(d.get("text") or "").replace("\r\n", "\n").strip()[:3000]
    files = [f for f in d.get("files") or [] if isinstance(f, dict)][:10]
    st = d.get("sticker")
    rp = store.msg(d["reply"]) if d.get("reply") else None
    if rp and (rp["thread_id"] != t["id"] or not rp["msg_id"]):
        rp = None
    ids: List[int] = []
    if isinstance(st, dict):
        ids.append(store.queue_out(t, me, "sticker", "", {"id": int(st["id"]), "cateId": int(st["cateId"]), "stype": int(st["type"]), "url": store.parse.web(st.get("url"))}))
    ready = []
    for f in files:  # kiểm hết rồi mới ghi, để không gửi nửa chừng
        name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", str(f.get("name") or "tep")).strip(". ")[-120:] or "tep"
        try:
            b = base64.b64decode(str(f.get("data") or ""), validate=True)
        except ValueError as e:
            raise BizError(400, f"Không đọc được {name}") from e
        if not b or len(b) > store.MAX_FILE:
            raise BizError(400, f"{name} trống hoặc lớn hơn 30 MB")
        if Path(name).suffix.lower() in BAD_EXT:
            raise BizError(400, f"Zalo không nhận loại tệp {Path(name).suffix}")
        ready.append((name, b))
    if text:
        ids.append(store.queue_out(t, me, "text", text, {}, rp))
    for name, b in ready:
        p = store.DIR / "out" / secrets.token_hex(8) / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b)
        ext = Path(name).suffix.lower()
        typ = "photo" if ext in IMG else "gif" if ext == ".gif" else "file"
        ids.append(store.queue_out(t, me, typ, "", {"name": name, "size": len(b)}, None, p.relative_to(store.DIR).as_posix()))
    if not ids:
        raise BizError(400, "Nhập nội dung tin nhắn")
    _bg(_chain(ids, a, t))
    return ids


def retry(i: int) -> None:
    m = store.msg(i)
    if m["status"] != "failed":
        raise BizError(400, "Tin này không ở trạng thái lỗi")
    t = store.get_thread(m["thread_id"])
    a = _online(t)
    db.ex("UPDATE zalo_msgs SET status='sending', error='', at=? WHERE id=?", (store.now(), i))
    store._bump(t["id"])
    store.live("msg", thread=t["id"], id=i)
    _bg(_deliver(i, a, t))


async def react(i: int, icon: str) -> None:
    """Mỗi tài khoản một cảm xúc trên một tin: chọn cái khác là đổi, icon rỗng là bỏ. Zalo cộng dồn nên phải gỡ cái cũ trước."""
    m = store.msg(i)
    t = store.get_thread(m["thread_id"])
    a = _online(t)
    had = json.loads(m["react"]).get(a["uid"], "")
    if had == icon:
        return
    for k in [k for k, v in _mine.items() if v < time.time() - 60]:
        _mine.pop(k)
    _mine[m["msg_id"]] = time.time()
    for x in ([""] if had else []) + ([icon] if icon else []):
        await bridge.call("react", uid=a["uid"], tid=t["tid"], kind=t["kind"], msg=m["msg_id"], cli=m["cli_id"], icon=x)
    _mine[m["msg_id"]] = time.time()
    if icon and not m["self"]:
        db.ex("UPDATE zalo_threads SET wait_at=0 WHERE id=?", (t["id"],))  # thả cảm xúc cũng là đã phản hồi
    store.react(a["uid"], m["msg_id"], m["cli_id"], a["uid"], icon)


async def undo(i: int) -> None:
    m = store.msg(i)
    t = store.get_thread(m["thread_id"])
    if not m["self"] or not m["msg_id"]:
        raise BizError(400, "Chỉ thu hồi được tin của mình")
    a = _online(t)
    await bridge.call("undo", uid=a["uid"], tid=t["tid"], kind=t["kind"], msg=m["msg_id"], cli=m["cli_id"])
    store.undo(a["uid"], m["msg_id"], m["cli_id"])


async def read(tid: int) -> None:
    """Đánh dấu đã đọc ở web và báo Đã xem cho khách."""
    t = store.get_thread(tid)
    if not t["unread"]:
        return
    db.ex("UPDATE zalo_threads SET unread=0 WHERE id=?", (tid,))
    store.live("list")
    a = store.account(t["acc_id"])
    rows = db.q("SELECT raw FROM zalo_msgs WHERE thread_id=? AND self=0 AND raw<>'' ORDER BY at DESC LIMIT ?", (tid, min(50, t["unread"])))
    if a["status"] == "on" and rows:
        l = [{k: json.loads(r["raw"]).get(k) for k in ("msgId", "cliMsgId", "uidFrom", "idTo", "msgType", "st", "at", "cmd", "ts")} for r in rows]
        try:
            await bridge.call("seen", uid=a["uid"], kind=t["kind"], list=l)
        except BizError:
            pass


# ---------- tìm người, kết bạn ----------


async def find(acc: int, phone: str) -> Dict[str, Any]:
    a = store.account(acc)
    n = re.sub(r"\D", "", phone)
    if not 9 <= len(n) <= 13:
        raise BizError(400, "Số điện thoại không đúng")
    if n.startswith("0"):
        n = "84" + n[1:]
    _cap("find", acc)
    u = (await bridge.call("find", uid=a["uid"], phone=n))["user"]
    if not u:
        raise BizError(404, "Số này không dùng Zalo hoặc đã chặn tìm kiếm")
    store.people(a["uid"], [{**u, "phone": "0" + n[2:] if n.startswith("84") else n}])
    return u


async def friend(acc: int, who: str, act: str, text: str = "") -> None:
    a = store.account(acc)
    if act == "add":
        _cap("add", acc)
    await bridge.call("friend", uid=a["uid"], who=who, act=act, text=text[:150])
    if act != "add":
        db.ex("UPDATE zalo_people SET asking='', friend=CASE WHEN ?='accept' THEN 1 ELSE friend END WHERE acc_id=? AND uid=?", (act, acc, who))
        store.live("list")


def people(acc: int, q: str) -> Dict[str, Any]:
    store.ensure()
    w, p = "a.enabled=1", {"q": "%" + q.strip() + "%"}
    if acc:
        w += " AND z.acc_id=:acc"
        p["acc"] = acc
    cols = "z.acc_id, z.uid, z.name, z.avatar, z.phone, z.asking, z.friend"
    frm = "FROM zalo_people z JOIN zalo_accounts a ON a.id=z.acc_id WHERE"
    return {
        "asking": db.q(f"SELECT {cols} {frm} {w} AND z.asking<>'' ORDER BY z.asked_at DESC LIMIT 100", p),
        "friends": db.q(f"SELECT {cols} {frm} {w} AND z.friend=1 AND (z.name LIKE :q OR z.real LIKE :q OR z.phone LIKE :q) ORDER BY z.name COLLATE NOCASE LIMIT 200", p),
    }


# ---------- mẫu phản hồi nhanh ----------


def quick() -> List[Dict[str, Any]]:
    return db.q("SELECT id, title, text FROM zalo_quick ORDER BY title COLLATE NOCASE")


def quick_save(d: Dict[str, Any]) -> List[Dict[str, Any]]:
    title, text = str(d.get("title") or "").strip()[:60], str(d.get("text") or "").strip()[:2000]
    if not text:
        raise BizError(400, "Nhập nội dung mẫu")
    title = title or text[:40]
    if d.get("id"):
        db.ex("UPDATE zalo_quick SET title=?, text=? WHERE id=?", (title, text, int(d["id"])))
    else:
        db.ex("INSERT INTO zalo_quick(title, text, created_at) VALUES(?,?,?)", (title, text, db.now()))
    store.live("acc")
    return quick()
