"""Sổ báo lỗi của nhóm (D-266). Mỗi lỗi là một thư mục trong data/bao-loi gồm mô tả dạng chữ và ảnh, để người sửa đọc thẳng từ máy."""

import base64
import io
import json
import re
import secrets
import shutil
import time
import zipfile
from pathlib import Path
from typing import Any, Dict, List

from app.core import config
from app.core import database as db
from app.core.errors import BizError
from app.services import share

ST = {"new": "Mới", "doing": "Đang sửa", "done": "Đã sửa"}
MAX, MANY = 25 * 1048576, 10
_SHOW = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
_OK = _SHOW | {".txt", ".log", ".pdf", ".mp4", ".webm", ".mov"}


def home() -> Path:
    return Path(config.DB_PATH).parent / "bao-loi"


def _init() -> None:
    db.ex("CREATE TABLE IF NOT EXISTS team_bugs(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, text TEXT NOT NULL, place TEXT NOT NULL DEFAULT '', env TEXT NOT NULL DEFAULT '', files TEXT NOT NULL DEFAULT '[]', status TEXT NOT NULL DEFAULT 'new', at INTEGER NOT NULL, done_at INTEGER, note TEXT NOT NULL DEFAULT '')")


def _one(i: int) -> Dict[str, Any]:
    _init()
    r = db.one("SELECT b.*, COALESCE((SELECT " + share.NAME + " FROM users u WHERE u.id=b.user_id),'Đã xóa') name FROM team_bugs b WHERE b.id=?", (i,))
    if not r:
        raise BizError(404, "Lỗi này đã xóa")
    return r


def _write(i: int) -> None:
    """Ghi lại tệp mô tả, để đọc thư mục là đủ, không cần mở web."""
    r = _one(i)
    f = json.loads(r["files"])
    t = lambda x: time.strftime("%H:%M %d/%m/%Y", time.localtime(x))  # noqa: E731
    ln = [f"# Lỗi {i}", "", f"- Trạng thái: {ST[r['status']]}", f"- Người báo: {r['name']}, {t(r['at'])}", f"- Ở đâu: {r['place'] or 'Không ghi'}", f"- Máy: {r['env'] or 'Không ghi'}", "", "## Mô tả", "", r["text"] or "Xem ảnh"]
    if f:
        ln += ["", "## Ảnh và tệp", "", *(f"![{x}]({x})" if Path(x).suffix.lower() in _SHOW else f"[{x}]({x})" for x in f)]
    if r["note"]:
        ln += ["", "## Ghi chú khi sửa", "", r["note"]]
    d = home() / str(i)
    d.mkdir(parents=True, exist_ok=True)
    (d / "mo-ta.md").write_text("\n".join(ln) + "\n", encoding="utf-8")


def add(uid: int, d: Dict[str, Any]) -> int:
    _init()
    text = str(d.get("text") or "").strip()[:8000]
    fs = d.get("files") if isinstance(d.get("files"), list) else []
    if not text and not fs:
        raise BizError(400, "Viết vài chữ hoặc thêm ảnh")
    raw = []
    for n, x in enumerate(fs[:MANY], 1):
        try:
            b = base64.b64decode(str(x.get("data") or ""), validate=True)
        except (ValueError, AttributeError) as e:
            raise BizError(400, "Không đọc được tệp này") from e
        ext = Path(str(x.get("name") or "")).suffix.lower()
        if ext not in _OK:
            raise BizError(400, "Chỉ nhận ảnh, video, PDF và tệp chữ")
        if not 0 < len(b) <= MAX:
            raise BizError(400, "Mỗi tệp tối đa 25 MB")
        raw.append((f"{'anh' if ext in _SHOW else 'tep'}-{n}{ext}", b))
    i = db.ex("INSERT INTO team_bugs(user_id, text, place, env, files, at) VALUES(?,?,?,?,?,?)", (uid, text, str(d.get("place") or "").strip()[:80], str(d.get("env") or "").strip()[:1500], json.dumps([n for n, _ in raw]), db.now()))
    p = home() / str(i)
    p.mkdir(parents=True, exist_ok=True)
    for n, b in raw:
        (p / n).write_bytes(b)
    _write(i)
    return i


def rows() -> List[Dict[str, Any]]:
    _init()
    r = db.q("SELECT b.id, b.text, b.place, b.env, b.files, b.status, b.at, b.done_at, b.note, COALESCE(" + share.NAME + ",'Đã xóa') name, u.picture pic FROM team_bugs b LEFT JOIN users u ON u.id=b.user_id ORDER BY b.status='done', b.id DESC LIMIT 500")
    return [{**x, "files": json.loads(x["files"])} for x in r]


def put(i: int, d: Dict[str, Any]) -> None:
    _one(i)
    s = str(d.get("status") or "")
    if s:
        if s not in ST:
            raise BizError(400, "Trạng thái không đúng")
        db.ex("UPDATE team_bugs SET status=?, done_at=? WHERE id=?", (s, db.now() if s == "done" else None, i))
    if "note" in d:
        db.ex("UPDATE team_bugs SET note=? WHERE id=?", (str(d["note"]).strip()[:4000], i))
    _write(i)


def cut(i: int) -> None:
    _one(i)
    db.ex("DELETE FROM team_bugs WHERE id=?", (i,))
    p = home() / str(i)
    if p.is_dir():  # chuyển ra chỗ riêng, không xóa hẳn ảnh người khác đã gửi
        t = home() / "da-xoa"
        t.mkdir(parents=True, exist_ok=True)
        shutil.move(str(p), str(t / f"{i}-{secrets.token_hex(3)}"))


def file(i: int, n: str) -> Path:
    r = _one(i)
    p = home() / str(i) / n
    if n not in json.loads(r["files"]) or not p.is_file():
        raise BizError(404, "Tệp không còn")
    return p


def pack() -> bytes:
    """Mọi lỗi chưa sửa thành một tệp nén: gửi đi là người sửa có đủ mô tả và ảnh."""
    L = [r for r in rows() if r["status"] != "done"]
    if not L:
        raise BizError(400, "Không còn lỗi nào chưa sửa")
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        head = [f"# {len(L)} lỗi chưa sửa", ""]
        for r in L:
            say = re.sub(r"\s+", " ", r["text"])[:120]
            head.append(f"- [Lỗi {r['id']}]({r['id']}/mo-ta.md), {ST[r['status']]}, {r['place'] or 'không ghi chỗ'}: {say}")
            for f in sorted((home() / str(r["id"])).glob("*")):
                z.write(f, f"{r['id']}/{f.name}")
        z.writestr("DOC_TRUOC.md", "\n".join(head) + "\n")
    return b.getvalue()
