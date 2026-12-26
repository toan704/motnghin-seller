"""Khung trao đổi của nhóm quản trị (D-261): nhắn tin, gửi ảnh và tệp, ghi góp chi ngay trong lúc nói chuyện.

Khoản tiền, việc giao và lịch họp không chép lại ở đây: mỗi cái chỉ là một thẻ trỏ về sổ gốc (`ref`), nên sửa hay xóa ở đâu thì thẻ cũng đúng theo.
"""

import base64
import json
import mimetypes
import re
import secrets
from pathlib import Path
from typing import Any, Dict, List, Tuple

from app.core import config
from app.core import database as db
from app.core.errors import BizError
from app.services import book, bugs, share, team

DIR = Path(config.DATA_DIR) / "teamchat"
MAX_FILE, MAX_FILES, MAX_TEXT = 25 * 1024 * 1024, 10, 8000
SHOW = ("image/png", "image/jpeg", "image/gif", "image/webp", "application/pdf")
_done = {"path": ""}


def _init() -> None:
    team.tasks()
    book._init()
    bugs._init()
    if _done["path"] == str(config.DB_PATH):
        return
    db.ex("CREATE TABLE IF NOT EXISTS team_chat (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, kind TEXT NOT NULL DEFAULT 'text', ref INTEGER NOT NULL DEFAULT 0, text TEXT NOT NULL DEFAULT '', files TEXT NOT NULL DEFAULT '[]', reply INTEGER NOT NULL DEFAULT 0, gone INTEGER NOT NULL DEFAULT 0, at INTEGER NOT NULL)")
    db.ex("CREATE TABLE IF NOT EXISTS team_reads (user_id INTEGER PRIMARY KEY, msg_id INTEGER NOT NULL)")
    _done["path"] = str(config.DB_PATH)


def _files(raw: Any) -> List[Dict[str, Any]]:
    out = []
    for f in (raw if isinstance(raw, list) else [])[:MAX_FILES]:
        try:
            b = base64.b64decode(str(f.get("data") or ""), validate=True)
        except (ValueError, AttributeError) as e:
            raise BizError(400, "Có tệp không đọc được") from e
        if not b:
            raise BizError(400, "Có tệp trống")
        if len(b) > MAX_FILE:
            raise BizError(400, "Mỗi tệp tối đa 25 MB")
        n = re.sub(r'[\x00-\x1f/\\:*?"<>|]+', "_", str(f.get("name") or "")).strip(". ")[-120:] or "tep"
        out.append({"name": n, "type": mimetypes.guess_type(n)[0] or "application/octet-stream", "size": len(b), "b": b})
    return out


def _put(uid: int, kind: str, text: str = "", ref: int = 0, files: Any = (), reply: int = 0) -> int:
    fs = []
    for f in files:
        DIR.mkdir(parents=True, exist_ok=True)
        k = secrets.token_hex(12)
        (DIR / k).write_bytes(f["b"])
        fs.append({"k": k, "name": f["name"], "type": f["type"], "size": f["size"]})
    i = db.ex("INSERT INTO team_chat(user_id, kind, ref, text, files, reply, at) VALUES(?,?,?,?,?,?,?)", (uid, kind, ref, text, json.dumps(fs, ensure_ascii=False), reply, db.now()))
    read(uid, i)
    return i


def say(uid: int, d: Dict[str, Any]) -> int:
    _init()
    text, files = str(d.get("text") or "").replace("\r\n", "\n").strip()[:MAX_TEXT], _files(d.get("files"))
    if not text and not files:
        raise BizError(400, "Nhập nội dung")
    rp = d.get("reply") if isinstance(d.get("reply"), int) else 0
    if rp and not db.one("SELECT 1 FROM team_chat WHERE id=? AND gone=0", (rp,)):
        rp = 0
    return _put(uid, "text", text, 0, files, rp)


def money(uid: int, d: Dict[str, Any]) -> int:
    """Góp hoặc chi ngay trong khung trao đổi: ghi vào sổ của đợt đang chạy, ảnh kèm theo thành ảnh minh chứng."""
    _init()
    files = _files(d.get("files"))
    kind = str(d.get("kind") or "")
    if any(not f["type"].startswith("image/") for f in files):
        raise BizError(400, "Khoản tiền chỉ kèm được ảnh")
    if len(files) > book.PICS or any(f["size"] > book.PIC_MAX for f in files):
        raise BizError(400, f"Tối đa {book.PICS} ảnh, mỗi ảnh 5 MB")
    if any(book._sniff(f["b"]) not in ("png", "jpg", "webp", "gif") for f in files):
        raise BizError(400, "Có tệp không phải ảnh")
    bid = book.add(kind, int(d.get("who") or 0), int(d.get("amount") or 0), str(d.get("note") or ""))
    for f in files:
        book.pic_add(bid, f["b"])
    return _put(uid, "book", "", bid)


def card(uid: int, kind: str, ref: int) -> None:
    """Ghi góp chi, giao việc hay xếp lịch ở trang riêng cũng hiện trong khung trao đổi."""
    _init()
    if ref:
        _put(uid, kind, "", ref)


def call_open(uid: int) -> int:
    """Mở cuộc họp thì để lại một thẻ trong khung trao đổi, họp xong thẻ này ghi thời lượng và người tham gia."""
    _init()
    return _put(uid, "call", json.dumps({"end": 0, "who": [uid]}))


def call_save(i: int, who: List[int], end: int = 0) -> None:
    db.ex("UPDATE team_chat SET text=? WHERE id=?", (json.dumps({"end": end, "who": who}), i))


def call_left() -> Any:
    """Cuộc họp còn dang dở khi web khởi động lại."""
    _init()
    m = db.one("SELECT id, user_id, at, text FROM team_chat WHERE kind='call' AND gone=0 ORDER BY id DESC LIMIT 1")
    return {**m, **json.loads(m["text"])} if m and not json.loads(m["text"])["end"] else None


def undo(uid: int, i: int) -> None:
    _init()
    m = db.one("SELECT * FROM team_chat WHERE id=?", (i,))
    if not m or m["user_id"] != uid:
        raise BizError(400, "Chỉ thu hồi được tin của mình")
    if m["kind"] == "book":
        book.drop(m["ref"])
    for f in json.loads(m["files"]):
        (DIR / f["k"]).unlink(missing_ok=True)
    db.ex("UPDATE team_chat SET gone=1, text='', files='[]' WHERE id=?", (i,))


def read(uid: int, i: int = 0) -> None:
    i = i or (db.one("SELECT COALESCE(MAX(id),0) i FROM team_chat") or {"i": 0})["i"]
    db.ex("INSERT INTO team_reads(user_id, msg_id) VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET msg_id=MAX(msg_id, excluded.msg_id)", (uid, i))


def unread(uid: int) -> int:
    _init()
    r = db.one("SELECT msg_id FROM team_reads WHERE user_id=?", (uid,))
    return db.one("SELECT COUNT(*) n FROM team_chat WHERE id>? AND user_id<>? AND gone=0", (r["msg_id"] if r else 0, uid))["n"]


def _refs(rows: List[Dict[str, Any]]) -> Dict[Any, Any]:
    ids = {k: [r["ref"] for r in rows if r["kind"] == k] for k in ("book", "task", "meet", "bug")}
    q = lambda sql, k: db.q(sql.format(",".join("?" * len(ids[k]))), tuple(ids[k])) if ids[k] else []  # noqa: E731
    out: Dict[Any, Any] = {}
    pics: Dict[int, List[int]] = {}
    for p in q("SELECT id, book_id FROM team_pics WHERE book_id IN ({}) ORDER BY id", "book"):
        pics.setdefault(p["book_id"], []).append(p["id"])
    for b in q("SELECT b.id, b.kind, b.amount, b.note, m.name who FROM team_book b LEFT JOIN share_members m ON m.id=b.member_id WHERE b.id IN ({})", "book"):
        out[("book", b["id"])] = {**b, "pics": pics.get(b["id"], [])}
    names = {m["id"]: m["name"] for m in share.people()}
    for t in q("SELECT id, title, who, due, done_at FROM team_tasks WHERE id IN ({})", "task"):
        out[("task", t["id"])] = {**t, "who": [names[i] for i in json.loads(t["who"]) if i in names]}
    for x in q("SELECT id, text, place, status, files FROM team_bugs WHERE id IN ({})", "bug"):
        out[("bug", x["id"])] = {**x, "files": json.loads(x["files"])}
    calls = [r for r in rows if r["kind"] == "call" and not r["gone"]]
    if calls:
        nm = {u["id"]: u["name"] for u in db.q("SELECT u.id, " + share.NAME + " name FROM users u WHERE u.role='admin'")}
        for r in calls:
            c = json.loads(r["text"])
            out[("call", 0, r["id"])] = {"end": c["end"], "who": [nm[i] for i in c["who"] if i in nm]}
    for e in q("SELECT id, d1, at, note FROM team_events WHERE id IN ({})", "meet"):
        out[("meet", e["id"])] = e
    return out


def rows(uid: int, before: int = 0, q: str = "", size: int = 50) -> Dict[str, Any]:
    _init()
    w, a = "1=1", []
    if before:
        w += " AND id<?"
        a.append(before)
    if q.strip():
        w += " AND gone=0 AND kind<>'call' AND text LIKE ? ESCAPE '!'"
        a.append("%" + re.sub(r"([!%_])", r"!\1", q.strip()) + "%")
    r = db.q(f"SELECT * FROM team_chat WHERE {w} ORDER BY id DESC LIMIT ?", (*a, size + 1))
    more, r = len(r) > size, r[:size][::-1]
    ref = _refs(r)
    who = {u["id"]: u for u in db.q("SELECT u.id, " + share.NAME + " name, u.picture pic FROM users u WHERE u.id IN (SELECT DISTINCT user_id FROM team_chat)")}
    old = {m["id"]: m for m in db.q(f"SELECT id, user_id, kind, text, gone FROM team_chat WHERE id IN ({','.join('?' * len(r))})", tuple(m["reply"] for m in r))} if r else {}
    out = []
    for m in r:
        u, p = who.get(m["user_id"]) or {"name": "Đã xóa", "pic": ""}, old.get(m["reply"])
        out.append({
            "id": m["id"], "me": m["user_id"] == uid, "uid": m["user_id"], "name": u["name"], "pic": u["pic"], "kind": m["kind"], "text": "" if m["kind"] == "call" else m["text"], "at": m["at"], "gone": m["gone"],
            "files": [{k: f[k] for k in ("k", "name", "type", "size")} for f in json.loads(m["files"])],
            "ref": ref.get(("call", 0, m["id"]) if m["kind"] == "call" else (m["kind"], m["ref"])) if m["kind"] != "text" else None,
            "quote": {"id": p["id"], "name": (who.get(p["user_id"]) or {"name": ""})["name"], "text": "Tin đã thu hồi" if p["gone"] else "Cuộc họp" if p["kind"] == "call" else p["text"][:160] or "Tệp đính kèm"} if p else None,
        })
    seen = db.q("SELECT r.user_id uid, r.msg_id id, " + share.NAME + " name, u.picture pic FROM team_reads r JOIN users u ON u.id=r.user_id WHERE r.user_id<>? AND u.role='admin'", (uid,))
    return {"rows": out, "more": more, "seen": seen, "unread": unread(uid)}


def file(i: int, k: str) -> Tuple[Path, Dict[str, Any]]:
    _init()
    m = db.one("SELECT files FROM team_chat WHERE id=?", (i,))
    f = next((x for x in json.loads(m["files"]) if x["k"] == k), None) if m else None
    if not f or not (DIR / f["k"]).is_file():
        raise BizError(404, "Tệp không còn")
    return DIR / f["k"], f


def brief(uid: int) -> Dict[str, Any]:
    """Số việc và số lỗi còn lại, hiện cạnh icon ở đầu trang."""
    _init()
    team.tasks()
    me = db.one("SELECT id FROM share_members WHERE user_id=? AND active=1", (uid,))
    n = db.one("SELECT COUNT(*) c FROM team_tasks WHERE done_at=0")
    b = sum(1 for x in bugs.rows() if x["status"] != "done")
    return {"n": n["c"] if n else 0, "bugs": b, "me": me["id"] if me else 0}
