"""Hộp thư Zalo: tài khoản, hội thoại, tin nhắn, phân việc. Mọi tin nằm trong cơ sở dữ liệu của web, không phụ thuộc Zalo giữ hay xóa."""

import json
import re
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core import config, security
from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.services.zalo import parse

DIR = Path(config.DATA_DIR) / "zalo"
MAX_FILE = 30 * 1024 * 1024
DDL = """
CREATE TABLE IF NOT EXISTS zalo_accounts (
  id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL UNIQUE, name TEXT NOT NULL DEFAULT '', avatar TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT '',
  label TEXT NOT NULL DEFAULT '', cred_enc TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'off', error TEXT NOT NULL DEFAULT '', enabled INTEGER NOT NULL DEFAULT 1,
  live_at INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS zalo_people (
  acc_id INTEGER NOT NULL, uid TEXT NOT NULL, name TEXT NOT NULL DEFAULT '', real TEXT NOT NULL DEFAULT '', avatar TEXT NOT NULL DEFAULT '', phone TEXT NOT NULL DEFAULT '',
  friend INTEGER NOT NULL DEFAULT 0, asking TEXT NOT NULL DEFAULT '', asked_at INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(acc_id, uid)
);
CREATE TABLE IF NOT EXISTS zalo_threads (
  id INTEGER PRIMARY KEY AUTOINCREMENT, acc_id INTEGER NOT NULL, tid TEXT NOT NULL, kind INTEGER NOT NULL DEFAULT 0, name TEXT NOT NULL DEFAULT '', avatar TEXT NOT NULL DEFAULT '',
  total INTEGER NOT NULL DEFAULT 0, last_text TEXT NOT NULL DEFAULT '', last_at INTEGER NOT NULL DEFAULT 0, last_self INTEGER NOT NULL DEFAULT 0, last_by TEXT NOT NULL DEFAULT '',
  unread INTEGER NOT NULL DEFAULT 0, wait_at INTEGER NOT NULL DEFAULT 0, seen_at INTEGER NOT NULL DEFAULT 0, assignee INTEGER NOT NULL DEFAULT 0, done INTEGER NOT NULL DEFAULT 0,
  pin INTEGER NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '', user_id INTEGER NOT NULL DEFAULT 0, UNIQUE(acc_id, kind, tid)
);
CREATE INDEX IF NOT EXISTS ix_zt_last ON zalo_threads(last_at);
CREATE TABLE IF NOT EXISTS zalo_msgs (
  id INTEGER PRIMARY KEY AUTOINCREMENT, thread_id INTEGER NOT NULL, acc_id INTEGER NOT NULL, msg_id TEXT, cli_id TEXT NOT NULL DEFAULT '', self INTEGER NOT NULL DEFAULT 0,
  from_uid TEXT NOT NULL DEFAULT '', from_name TEXT NOT NULL DEFAULT '', type TEXT NOT NULL DEFAULT 'text', text TEXT NOT NULL DEFAULT '', data TEXT NOT NULL DEFAULT '{}',
  raw TEXT NOT NULL DEFAULT '', quote TEXT NOT NULL DEFAULT '', react TEXT NOT NULL DEFAULT '{}', status TEXT NOT NULL DEFAULT 'sent', error TEXT NOT NULL DEFAULT '',
  staff INTEGER NOT NULL DEFAULT 0, undone INTEGER NOT NULL DEFAULT 0, file TEXT NOT NULL DEFAULT '', at INTEGER NOT NULL, UNIQUE(acc_id, msg_id)
);
CREATE INDEX IF NOT EXISTS ix_zm_thread ON zalo_msgs(thread_id, at, id);
CREATE TABLE IF NOT EXISTS zalo_quick (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, text TEXT NOT NULL, created_at INTEGER NOT NULL);
"""
_ok = {"path": ""}
STATUS = {"on": "", "wait": "Mất kết nối, đang tự nối lại", "taken": "Zalo Web đang mở ở nơi khác nên phiên này bị đóng. Đóng Zalo Web đó rồi bấm Kết nối", "expired": "Phiên đăng nhập hết hạn, quét lại mã QR"}


def ensure() -> None:
    p = str(config.DB_PATH)
    if _ok["path"] == p:
        return
    c = db.connect()
    try:
        c.executescript(DDL)
        if "zalo" not in {r[1] for r in c.execute("PRAGMA table_info(users)")}:
            c.execute("ALTER TABLE users ADD COLUMN zalo INTEGER NOT NULL DEFAULT 0")
        c.execute("UPDATE zalo_accounts SET status='off' WHERE status IN ('on','wait')")
        c.execute("UPDATE zalo_msgs SET status='failed', error='Web tắt giữa lúc gửi, xem trên Zalo trước khi gửi lại' WHERE status='sending'")
        _clean_react(c)
        c.commit()
    finally:
        c.close()
    DIR.mkdir(parents=True, exist_ok=True)
    _ok["path"] = p


def _clean_react(c: Any) -> None:
    """Bản cũ ghi cảm xúc của chính mình hai lần, một theo mã tài khoản, một theo tên, nên bấm một lần hiện số 2."""
    for m in c.execute("SELECT m.id, m.react, a.uid, a.name FROM zalo_msgs m JOIN zalo_accounts a ON a.id=m.acc_id WHERE m.react<>'{}'").fetchall():
        r = json.loads(m["react"])
        if m["name"] in r:
            v = r.pop(m["name"])
            r.setdefault(m["uid"], v)
            c.execute("UPDATE zalo_msgs SET react=? WHERE id=?", (json.dumps(r, ensure_ascii=False), m["id"]))


def now() -> int:
    return int(time.time() * 1000)


def live(what: str, **d: Any) -> None:
    bus.publish("zalo", {"what": what, **d})


# ---------- tài khoản ----------


def acc_view(a: Dict[str, Any]) -> Dict[str, Any]:
    return {"id": a["id"], "uid": a["uid"], "name": a["label"] or a["name"] or "Zalo", "zname": a["name"], "avatar": a["avatar"], "phone": a["phone"], "status": a["status"], "error": a["error"] or STATUS.get(a["status"], ""), "enabled": bool(a["enabled"]), "has_cred": bool(a["cred_enc"])}


def accounts() -> List[Dict[str, Any]]:
    ensure()
    return db.q("SELECT * FROM zalo_accounts WHERE enabled=1 ORDER BY id")


def account(i: Any) -> Dict[str, Any]:
    ensure()
    a = db.one("SELECT * FROM zalo_accounts WHERE id=? AND enabled=1", (int(i or 0),))
    if not a:
        raise BizError(404, "Không tìm thấy tài khoản Zalo")
    return a


def by_uid(uid: str) -> Optional[Dict[str, Any]]:
    return db.one("SELECT * FROM zalo_accounts WHERE uid=?", (str(uid),))


def cred(a: Dict[str, Any]) -> Dict[str, Any]:
    try:
        return json.loads(security.unseal(a["cred_enc"] or "") or "{}")
    except ValueError:
        return {}


def on_login(e: Dict[str, Any]) -> int:
    ensure()
    c = security.seal(json.dumps(e["cred"], ensure_ascii=False))
    a = by_uid(e["uid"])
    if a:
        db.ex("UPDATE zalo_accounts SET name=CASE WHEN ?<>'' THEN ? ELSE name END, avatar=CASE WHEN ?<>'' THEN ? ELSE avatar END, phone=CASE WHEN ?<>'' THEN ? ELSE phone END, cred_enc=?, status='on', error='', enabled=1 WHERE id=?", (e["name"], e["name"], e["avatar"], e["avatar"], e["phone"], e["phone"], c, a["id"]))
        i = a["id"]
    else:
        i = db.ex("INSERT INTO zalo_accounts(uid, name, avatar, phone, cred_enc, status, created_at) VALUES(?,?,?,?,?,'on',?)", (str(e["uid"]), e["name"], e["avatar"], e["phone"], c, db.now()))
    live("acc")
    return i


def set_status(uid: str, st: str, error: str = "") -> None:
    a = by_uid(uid)
    if a:
        if st != "on" and a["status"] == "on":
            db.ex("UPDATE zalo_accounts SET live_at=? WHERE id=?", (now(), a["id"]))
        db.ex("UPDATE zalo_accounts SET status=?, error=? WHERE id=?", (st, error[:200] if st not in STATUS else "", a["id"]))
        live("acc")


# ---------- người và nhóm ----------


def people(uid: str, rows: List[Dict[str, Any]], full: bool = False) -> None:
    a = by_uid(uid)
    if not a:
        return
    with db.tx() as c:
        if full:
            c.execute("UPDATE zalo_people SET friend=0 WHERE acc_id=?", (a["id"],))
        for p in rows:
            u = str(p.get("uid") or "")
            if not u or u == "0":
                continue
            fr = p.get("friend")
            c.execute(
                "INSERT INTO zalo_people(acc_id, uid, name, real, avatar, phone, friend) VALUES(?,?,?,?,?,?,?) ON CONFLICT(acc_id, uid) DO UPDATE SET "
                "name=CASE WHEN excluded.name<>'' THEN excluded.name ELSE name END, real=CASE WHEN excluded.real<>'' THEN excluded.real ELSE real END, avatar=CASE WHEN excluded.avatar<>'' THEN excluded.avatar ELSE avatar END, "
                "phone=CASE WHEN excluded.phone<>'' THEN excluded.phone ELSE phone END, friend=CASE WHEN ? THEN friend ELSE excluded.friend END, asking=CASE WHEN excluded.friend=1 THEN '' ELSE asking END",
                (a["id"], u, str(p.get("name") or "")[:120], str(p.get("real") or "")[:120], str(p.get("avatar") or "")[:600], re.sub(r"[^\d+]", "", str(p.get("phone") or "")), int(fr or 0), 1 if fr is None else 0),
            )
            c.execute("UPDATE zalo_threads SET name=CASE WHEN ?<>'' THEN ? ELSE name END, avatar=CASE WHEN ?<>'' THEN ? ELSE avatar END WHERE acc_id=? AND kind=0 AND tid=?", (p.get("name") or "", str(p.get("name") or "")[:120], p.get("avatar") or "", str(p.get("avatar") or "")[:600], a["id"], u))
    live("list")


def groups(uid: str, rows: List[Dict[str, Any]]) -> None:
    a = by_uid(uid)
    if not a:
        return
    for g in rows:
        t = thread(a["id"], str(g["tid"]), 1)
        db.ex("UPDATE zalo_threads SET name=?, avatar=?, total=? WHERE id=?", (str(g.get("name") or "Nhóm Zalo")[:160], str(g.get("avatar") or "")[:600], int(g.get("total") or 0), t["id"]))
    live("list")


def thread(acc: int, tid: str, kind: int, name: str = "") -> Dict[str, Any]:
    r = db.one("SELECT * FROM zalo_threads WHERE acc_id=? AND kind=? AND tid=?", (acc, kind, tid))
    if r:
        return r
    p = db.one("SELECT name, avatar FROM zalo_people WHERE acc_id=? AND uid=?", (acc, tid)) if not kind else None
    db.ex("INSERT OR IGNORE INTO zalo_threads(acc_id, tid, kind, name, avatar) VALUES(?,?,?,?,?)", (acc, tid, kind, (p or {}).get("name") or name or ("Nhóm Zalo" if kind else "Khách Zalo"), (p or {}).get("avatar") or ""))
    return db.one("SELECT * FROM zalo_threads WHERE acc_id=? AND kind=? AND tid=?", (acc, kind, tid))


def get_thread(i: Any) -> Dict[str, Any]:
    ensure()
    r = db.one("SELECT * FROM zalo_threads WHERE id=?", (int(i),))
    if not r:
        raise BizError(404, "Không tìm thấy hội thoại")
    return r


# ---------- tin nhắn đến ----------


def _quote(q: Any) -> str:
    if not isinstance(q, dict) or not (q.get("msg") or q.get("attach")):
        return ""
    at = parse._js(q.get("attach"))
    return json.dumps({"msg": str(q.get("globalMsgId") or ""), "name": str(q.get("fromD") or ""), "text": str(q.get("msg") or at.get("title") or "[Tin nhắn]")[:300], "thumb": parse.web(at.get("thumb"))}, ensure_ascii=False)


def take(uid: str, m: Dict[str, Any], old: bool = False) -> Optional[int]:
    """Cất một tin từ Zalo. Tin đã có thì bỏ qua, nên nhận lại bao nhiêu lần cũng không trùng."""
    a = by_uid(uid)
    d = m.get("d") or {}
    mid = str(d.get("msgId") or "")
    if not a or not mid or mid == "0":
        return None
    if db.one("SELECT 1 FROM zalo_msgs WHERE acc_id=? AND msg_id=?", (a["id"], mid)):
        return None
    me, kind = bool(m.get("self")), int(m.get("kind") or 0)
    t = thread(a["id"], str(m["tid"]), kind, "" if me or kind else str(d.get("dName") or ""))
    x = parse.message(d, str(m.get("sticker") or ""))
    at = parse._n(d.get("ts")) or now()
    raw = json.dumps({k: d.get(k) for k in ("content", "msgType", "propertyExt", "uidFrom", "msgId", "cliMsgId", "ts", "ttl", "idTo", "st", "at", "cmd")}, ensure_ascii=False)
    if me:  # tin do web vừa gửi dội về: nhận vào đúng dòng đang chờ, giữ tên người phản hồi
        p = db.one("SELECT id FROM zalo_msgs WHERE thread_id=? AND status='sending' AND msg_id IS NULL AND type=? AND (type<>'text' OR text=?) ORDER BY id LIMIT 1", (t["id"], x["type"], x["text"]))
        if p:
            db.ex("UPDATE zalo_msgs SET msg_id=?, cli_id=?, raw=?, data=CASE WHEN file='' THEN ? ELSE data END, status='sent', at=? WHERE id=?", (mid, str(d.get("cliMsgId") or ""), raw, json.dumps(x["data"], ensure_ascii=False), at, p["id"]))
            _bump(t["id"])
            live("msg", thread=t["id"], id=p["id"])
            return p["id"]
    try:
        i = db.ex(
            "INSERT INTO zalo_msgs(thread_id, acc_id, msg_id, cli_id, self, from_uid, from_name, type, text, data, raw, quote, at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (t["id"], a["id"], mid, str(d.get("cliMsgId") or ""), int(me), str(d.get("uidFrom") or ""), str(d.get("dName") or "")[:120], x["type"], x["text"], json.dumps(x["data"], ensure_ascii=False), raw, _quote(d.get("quote")), at),
        )
    except Exception:  # hai luồng cùng cất một tin
        return None
    fresh = not old or (a["live_at"] and at > a["live_at"])
    if at >= t["last_at"]:
        _bump(t["id"])
    if me:
        db.ex("UPDATE zalo_threads SET unread=0, wait_at=0 WHERE id=? AND last_at<=?", (t["id"], at))  # phản hồi bằng điện thoại cũng tính là đã phản hồi
    elif fresh:
        db.ex("UPDATE zalo_threads SET unread=unread+1, wait_at=CASE WHEN wait_at=0 THEN ? ELSE wait_at END WHERE id=?", (at, t["id"]))
    if x["type"] in ("photo", "gif", "file", "voice", "video") and (fresh or not old):
        threading.Thread(target=keep, args=(i,), daemon=True).start()
    live("msg", thread=t["id"], id=i, inn=int(not me and fresh and not old), name=t["name"], text=parse.short(x["type"], x["text"], x["data"]) if not me else "", kind=kind)
    return i


def _bump(tid: int) -> None:
    """Dòng cuối của hội thoại luôn tính lại từ tin mới nhất."""
    m = db.one("SELECT * FROM zalo_msgs WHERE thread_id=? ORDER BY at DESC, id DESC LIMIT 1", (tid,))
    if m:
        s = "Tin nhắn đã thu hồi" if m["undone"] else parse.short(m["type"], m["text"], json.loads(m["data"]))
        by = names().get(m["staff"], "") if m["self"] else m["from_name"]
        db.ex("UPDATE zalo_threads SET last_text=?, last_at=?, last_self=?, last_by=? WHERE id=?", (s, m["at"], m["self"], by, tid))


def keep(i: int) -> None:
    """Chép ảnh, tệp về máy chủ vì liên kết của Zalo có hạn. Chỉ tải từ tên miền của Zalo."""
    m = db.one("SELECT * FROM zalo_msgs WHERE id=?", (i,))
    if not m or m["file"]:
        return
    d = json.loads(m["data"])
    u = d.get("url") or ""
    if not parse.HOSTS.match(u):
        return
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
            if not parse.HOSTS.match(r.geturl()) or int(r.headers.get("content-length") or 0) > MAX_FILE:
                return
            b = r.read(MAX_FILE + 1)
            ct = r.headers.get_content_type()
    except Exception:
        return
    if len(b) > MAX_FILE or not b:
        return
    ext = Path(str(d.get("name") or "")).suffix.lower()[:8] or {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif", "audio/mp4": ".m4a", "audio/aac": ".aac", "audio/mpeg": ".mp3", "video/mp4": ".mp4"}.get(ct, ".bin")
    f = DIR / str(m["acc_id"]) / f"{i}{re.sub(r'[^.a-z0-9]', '', ext)}"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(b)
    db.ex("UPDATE zalo_msgs SET file=? WHERE id=?", (f.relative_to(DIR).as_posix(), i))


def undo(uid: str, mid: str, cli: str) -> None:
    a = by_uid(uid)
    m = a and db.one("SELECT id, thread_id FROM zalo_msgs WHERE acc_id=? AND (msg_id=? OR (cli_id<>'' AND cli_id=?))", (a["id"], mid, cli))
    if m:
        db.ex("UPDATE zalo_msgs SET undone=1 WHERE id=?", (m["id"],))
        _bump(m["thread_id"])
        live("msg", thread=m["thread_id"], id=m["id"])


def react(uid: str, mid: str, cli: str, who: str, icon: str) -> None:
    a = by_uid(uid)
    m = a and db.one("SELECT id, thread_id, react FROM zalo_msgs WHERE acc_id=? AND (msg_id=? OR (cli_id<>'' AND cli_id=?))", (a["id"], mid, cli))
    if m:
        r = json.loads(m["react"])
        if icon:
            r[who] = icon
        else:
            r.pop(who, None)
        db.ex("UPDATE zalo_msgs SET react=? WHERE id=?", (json.dumps(r, ensure_ascii=False), m["id"]))
        live("msg", thread=m["thread_id"], id=m["id"])


def seen(uid: str, tid: str, mid: str) -> None:
    a = by_uid(uid)
    t = a and db.one("SELECT id FROM zalo_threads WHERE acc_id=? AND kind=0 AND tid=?", (a["id"], tid))
    if t:
        m = db.one("SELECT at FROM zalo_msgs WHERE acc_id=? AND msg_id=?", (a["id"], mid))
        db.ex("UPDATE zalo_threads SET seen_at=MAX(seen_at, ?) WHERE id=?", (m["at"] if m else now(), t["id"]))
        live("seen", thread=t["id"])


# ---------- danh sách và nội dung ----------


WAIT = 24 * 3600 * 1000  # quá một ngày thì thôi nhắc chờ phản hồi
FILTER = {"all": "1=1", "unread": "t.unread>0", "wait": "t.kind=0 AND t.wait_at>:late"}


def threads(acc: int = 0, f: str = "all", q: str = "", kind: str = "", before: int = 0, size: int = 60) -> Dict[str, Any]:
    ensure()
    base = "a.enabled=1 AND t.last_at>0"
    p: Dict[str, Any] = {"late": now() - WAIT}
    if acc:
        base += " AND t.acc_id=:acc"
        p["acc"] = acc
    new = {r["kind"]: r["n"] for r in db.q(f"SELECT t.kind, COUNT(*) n FROM zalo_threads t JOIN zalo_accounts a ON a.id=t.acc_id WHERE {base} AND t.unread>0 GROUP BY t.kind", {k: v for k, v in p.items() if k == "acc"})}
    per = {r["i"]: r["n"] for r in db.q("SELECT t.acc_id i, COUNT(*) n FROM zalo_threads t JOIN zalo_accounts a ON a.id=t.acc_id WHERE a.enabled=1 AND t.last_at>0 AND t.unread>0 AND t.kind=? GROUP BY 1", (int(kind) if kind in ("0", "1") else 0,))}
    if kind in ("0", "1"):
        base += f" AND t.kind={kind}"
    counts = db.one(f"SELECT {', '.join(f'COALESCE(SUM({w}),0) "{k}"' for k, w in FILTER.items())} FROM zalo_threads t JOIN zalo_accounts a ON a.id=t.acc_id WHERE {base}", p)
    w = f"{base} AND {FILTER.get(f, '1=1')}"
    q = q.strip()
    if q:
        p["q"] = "%" + re.sub(r"([!%_])", r"!\1", q) + "%"
        w += " AND (t.name LIKE :q ESCAPE '!' OR t.note LIKE :q ESCAPE '!' OR EXISTS(SELECT 1 FROM zalo_people z WHERE z.acc_id=t.acc_id AND z.uid=t.tid AND (z.phone LIKE :q ESCAPE '!' OR z.real LIKE :q ESCAPE '!')) OR EXISTS(SELECT 1 FROM zalo_msgs m WHERE m.thread_id=t.id AND m.undone=0 AND m.text LIKE :q ESCAPE '!'))"
    if before:
        w += " AND t.last_at<:b AND t.pin=0"
        p["b"] = before
    p["n"] = min(200, max(10, size))
    rows = db.q(f"SELECT t.* FROM zalo_threads t JOIN zalo_accounts a ON a.id=t.acc_id WHERE {w} ORDER BY t.pin DESC, t.last_at DESC LIMIT :n", p)
    return {"rows": [_tv(r) for r in rows], "counts": counts, "new": [new.get(0, 0), new.get(1, 0)], "new_acc": per, "more": len(rows) == p["n"]}


def _tv(r: Dict[str, Any]) -> Dict[str, Any]:
    x = {k: r[k] for k in ("id", "acc_id", "tid", "kind", "name", "avatar", "total", "last_text", "last_at", "last_self", "last_by", "unread", "seen_at", "note", "user_id")}
    return {**x, "pin": bool(r["pin"]), "wait_at": r["wait_at"] if not r["kind"] and r["wait_at"] > now() - WAIT else 0}


def one_thread(i: Any) -> Dict[str, Any]:
    return _tv(get_thread(i))


def _mv(m: Dict[str, Any], who: Dict[int, str]) -> Dict[str, Any]:
    d = json.loads(m["data"])
    if m["file"]:
        d["url"] = f"/api/zalo/media/{m['id']}"
        if m["type"] in ("photo", "gif"):
            d["thumb"] = d["url"]
    q = json.loads(m["quote"]) if m["quote"] else None
    if m["undone"]:
        d, q = {}, None
    return {"id": m["id"], "self": bool(m["self"]), "from": m["from_name"], "uid": m["from_uid"], "type": m["type"], "text": "" if m["undone"] else m["text"], "data": d, "quote": q, "react": json.loads(m["react"]), "status": m["status"], "error": m["error"], "staff": who.get(m["staff"], ""), "undone": bool(m["undone"]), "at": m["at"], "mid": m["msg_id"] or ""}


def names() -> Dict[int, str]:
    return {u["id"]: u["full_name"] or u["username"] for u in db.q("SELECT id, full_name, username FROM users WHERE role='admin' OR zalo=1")}


def msgs(i: int, before: int = 0, size: int = 50) -> Dict[str, Any]:
    get_thread(i)
    w, a = "thread_id=?", [i]
    if before:
        b = db.one("SELECT at, id FROM zalo_msgs WHERE id=?", (before,))
        if b:
            w += " AND (at<? OR (at=? AND id<?))"
            a += [b["at"], b["at"], b["id"]]
    n = min(100, max(10, size))
    rows = db.q(f"SELECT * FROM zalo_msgs WHERE {w} ORDER BY at DESC, id DESC LIMIT ?", (*a, n))
    who = names()
    return {"rows": [_mv(m, who) for m in reversed(rows)], "more": len(rows) == n}


def msg(i: Any) -> Dict[str, Any]:
    ensure()
    m = db.one("SELECT * FROM zalo_msgs WHERE id=?", (int(i),))
    if not m:
        raise BizError(404, "Không tìm thấy tin nhắn")
    return m


def queue_out(t: Dict[str, Any], me: Dict[str, Any], typ: str, text: str, data: Dict[str, Any], reply: Optional[Dict[str, Any]] = None, file: str = "") -> int:
    """Ghi tin gửi đi trước khi gọi Zalo, lỗi thì vẫn còn nguyên để gửi lại."""
    q = ""
    if reply:
        q = json.dumps({"msg": reply["msg_id"], "name": "Bạn" if reply["self"] else reply["from_name"], "text": parse.short(reply["type"], reply["text"], json.loads(reply["data"]))[:300], "thumb": ""}, ensure_ascii=False)
    i = db.ex("INSERT INTO zalo_msgs(thread_id, acc_id, self, type, text, data, quote, status, staff, file, at) VALUES(?,?,1,?,?,?,?,'sending',?,?,?)", (t["id"], t["acc_id"], typ, text, json.dumps(data, ensure_ascii=False), q, me["id"], file, now()))
    db.ex("UPDATE zalo_threads SET unread=0, wait_at=0 WHERE id=?", (t["id"],))
    _bump(t["id"])
    live("msg", thread=t["id"], id=i)
    return i


def sent(i: int, ids: List[str]) -> None:
    m = msg(i)
    mid = ids[0] if ids else ""
    if mid and not m["msg_id"]:
        dup = db.one("SELECT id, raw, cli_id, data FROM zalo_msgs WHERE acc_id=? AND msg_id=?", (m["acc_id"], mid))
        if dup:  # bản dội về đã vào trước: gộp vào dòng của người gửi
            db.ex("DELETE FROM zalo_msgs WHERE id=?", (dup["id"],))
            db.ex("UPDATE zalo_msgs SET raw=?, cli_id=? WHERE id=?", (dup["raw"], dup["cli_id"], i))
        db.ex("UPDATE zalo_msgs SET msg_id=? WHERE id=?", (mid, i))
    db.ex("UPDATE zalo_msgs SET status='sent', error='' WHERE id=?", (i,))
    live("msg", thread=m["thread_id"], id=i)


def failed(i: int, why: str) -> None:
    m = msg(i)
    if m["status"] == "sending":
        db.ex("UPDATE zalo_msgs SET status='failed', error=? WHERE id=?", (why[:200], i))
        live("msg", thread=m["thread_id"], id=i)


def badge() -> int:
    ensure()
    return db.one("SELECT COUNT(*) n FROM zalo_threads t JOIN zalo_accounts a ON a.id=t.acc_id WHERE a.enabled=1 AND t.kind=0 AND t.wait_at>?", (now() - WAIT,))["n"]


def find_customers(q: str) -> List[Dict[str, Any]]:
    """Tìm khách của web để gắn vào hội thoại."""
    k = "%" + re.sub(r"([!%_])", r"!\1", q.strip()) + "%"
    return db.q("SELECT id, username, full_name, email, phone, picture, balance FROM users WHERE role<>'admin' AND (username LIKE ? ESCAPE '!' OR full_name LIKE ? ESCAPE '!' OR email LIKE ? ESCAPE '!' OR phone LIKE ? ESCAPE '!') ORDER BY last_seen DESC LIMIT 8", (k,) * 4)


def customer(t: Dict[str, Any]) -> Dict[str, Any]:
    """Khách của web ứng với người này: gắn tay, hoặc khớp số điện thoại Zalo."""
    p = db.one("SELECT * FROM zalo_people WHERE acc_id=? AND uid=?", (t["acc_id"], t["tid"])) or {}
    u, auto = None, False
    cols = "id, username, full_name, email, phone, picture, balance, created_at"
    if t["user_id"]:
        u = db.one(f"SELECT {cols} FROM users WHERE id=?", (t["user_id"],))
    elif p.get("phone"):
        k = re.sub(r"\D", "", p["phone"])[-9:]
        if len(k) == 9:
            u, auto = db.one(f"SELECT {cols} FROM users WHERE role<>'admin' AND REPLACE(REPLACE(REPLACE(phone,' ',''),'.',''),'-','') LIKE ? LIMIT 1", ("%" + k,)), True
    orders = db.q("SELECT code, product_name, qty, total, status, created_at FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 3", (u["id"],)) if u else []
    return {"person": {k: p.get(k) or "" for k in ("name", "real", "phone", "asking")} | {"friend": bool(p.get("friend"))}, "user": u, "auto": auto and bool(u), "orders": orders, "bought": db.one("SELECT COUNT(*) n FROM orders WHERE user_id=?", (u["id"],))["n"] if u else 0}
