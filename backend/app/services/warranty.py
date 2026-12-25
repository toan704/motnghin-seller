import contextlib
import json
import re
import secrets
from typing import Any, Dict, List, Optional

from app.core import config
from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.core.text import fmt
from app.integrations import mailer
from app.services import inbox
from app.services.analytics import risk_scan
from app.services.catalog import catalog
from app.services.notify import notify
from app.services.orders import admin_refund, fulfill, log_order, order_code

SUP_MIME = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "gif": "image/gif",
    "webp": "image/webp",
    "pdf": "application/pdf",
    "txt": "text/plain",
    "csv": "text/csv",
    "zip": "application/zip",
    "doc": "application/msword",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xls": "application/vnd.ms-excel",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "mp4": "video/mp4",
}
SUP_MAX = 5 * 1024 * 1024


def _sniff(raw: bytes) -> str:
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if raw[:3] == b"\xff\xd8\xff":
        return "jpg"
    if raw[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    if raw[:5] == b"%PDF-":
        return "pdf"
    if raw[:2] == b"PK":
        return "zip"
    return ""


def _msg_rows(ids: List[int]) -> Dict[int, List[Dict[str, Any]]]:
    by: Dict[int, List[Dict[str, Any]]] = {}
    if not ids:
        return by
    q = ",".join(str(int(i)) for i in ids)
    files: Dict[int, List[Dict[str, Any]]] = {}
    for f in db.q(
        f"SELECT id, msg_id, name, mime, size FROM claim_files WHERE claim_id IN ({q}) AND msg_id>0 ORDER BY id"
    ):
        files.setdefault(f["msg_id"], []).append(
            {"id": f["id"], "name": f["name"], "size": f["size"], "img": f["mime"].startswith("image/")}
        )
    for m in db.q(
        f"SELECT m.id, m.claim_id, m.sender, m.text, m.created_at, m.reply_to, m.actor by, COALESCE(u.picture,'') by_pic, COALESCE(NULLIF(u.full_name,''), m.actor) by_name FROM claim_msgs m LEFT JOIN users u ON u.username=m.actor AND m.actor<>'' WHERE m.claim_id IN ({q}) ORDER BY m.id"
    ):
        m["atts"] = files.get(m["id"], [])
        by.setdefault(m["claim_id"], []).append(m)
    for l in by.values():
        idx = {m["id"]: m for m in l}
        for m in l:
            r = idx.get(m["reply_to"]) if m["reply_to"] else None
            m["reply"] = (
                {"id": r["id"], "from": r["sender"], "text": (r["text"] or "")[:90], "att": len(r["atts"])}
                if r
                else None
            )
    return by


def _ctx(c: Dict[str, Any]) -> Dict[str, Any]:
    try:
        accs = json.loads(c.get("o_acc") or "[]")
    except Exception:
        accs = []
    first = str(accs[0]).split("|")[0] if accs else ""
    return {
        "bought": c.get("o_at") or 0,
        "qty": c.get("o_qty") or 0,
        "refund": c.get("o_refund") or 0,
        "channel": c.get("o_ch") or "",
        "acc": first[:160],
        "acc_n": len(accs),
    }


def _claim_view(c: Dict[str, Any], msgs: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    if msgs is None:
        msgs = _msg_rows([c["id"]]).get(c["id"], [])
    real = [m for m in msgs if m["sender"] in ("user", "admin")]
    return {
        "id": c["id"],
        "order": c.get("code") or "",
        "product_name": c.get("product_name") or "",
        "kind": c["kind"],
        "qty": c["qty"],
        "reason": c["reason"],
        "status": c["status"],
        "resolution": c["resolution"],
        "amount": c["amount"],
        "new_code": c["new_code"],
        "note": c["admin_note"],
        "created_at": c["created_at"],
        "resolved_at": c["resolved_at"],
        "username": c.get("username") or "",
        "email": c.get("email") or "",
        "name": c.get("full_name") or "",
        "picture": c.get("picture") or "",
        "google": str(c.get("unote") or "").startswith("google:"),
        "msgs": [
            {
                "id": m["id"],
                "from": m["sender"],
                "text": m["text"],
                "at": m["created_at"],
                "atts": m["atts"],
                "reply": m["reply"],
                **({"by": {"id": m["by"], "name": m["by_name"], "pic": m["by_pic"]}} if m["by"] and m["sender"] == "admin" else {}),
            }
            for m in msgs
        ],
        "last": real[-1]["sender"] if real else "user",
        "user_seen": int(c.get("user_seen") or 0),
        "admin_seen": int(c.get("admin_seen") or 0),
        "unread_user": sum(
            1 for m in real if m["sender"] == "admin" and m["created_at"] > int(c.get("user_seen") or 0)
        ),
        "unread_admin": sum(
            1
            for m in real
            if m["sender"] == "user"
            and m["created_at"] > int(c.get("admin_seen") or 0)
            and (len(real) > 1 or not int(c.get("admin_seen") or 0))
        ),
        "order_total": c.get("o_total"),
        "unit_price": c.get("o_unit"),
        "until": c.get("o_until") or 0,
        "ctx": _ctx(c) if "o_acc" in c else None,
    }


def claims_views(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not rows:
        return []
    by = _msg_rows([int(r["id"]) for r in rows])
    return [_claim_view(r, by.get(r["id"], [])) for r in rows]


def claim_file_add(cid: int, who: str, user_id: Optional[int], name: str, raw: bytes) -> Dict[str, Any]:
    w = db.one("SELECT * FROM warranty_claims WHERE id=?", (cid,))
    if not w or (who == "user" and w["user_id"] != user_id):
        raise BizError(404, "Không tìm thấy yêu cầu")
    if w["status"] not in ("pending", "working"):
        raise BizError(400, "Phiên đã đóng", "closed")
    if not raw:
        raise BizError(400, "Tệp trống")
    if len(raw) > SUP_MAX:
        raise BizError(413, "Tệp quá lớn, tối đa 5 MB")
    if db.one("SELECT COUNT(*) n FROM claim_files WHERE claim_id=?", (cid,))["n"] >= 40:
        raise BizError(400, "Phiên đã có quá nhiều tệp")
    name = re.sub('[\\x00-\\x1f<>:\\"/\\\\|?*]', "", (name or "tep").strip())[:80] or "tep"
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    kind = _sniff(raw)
    if ext not in SUP_MIME:
        raise BizError(400, "Định dạng không được hỗ trợ. Nhận ảnh, PDF, văn bản, bảng tính, nén")
    if ext in ("png", "jpg", "jpeg", "gif", "webp"):
        if kind != ("jpg" if ext == "jpeg" else ext):
            raise BizError(400, "Nội dung ảnh không hợp lệ")
    elif ext == "pdf" and kind != "pdf":
        raise BizError(400, "Nội dung PDF không hợp lệ")
    elif ext in ("zip", "docx", "xlsx") and kind != "zip":
        raise BizError(400, "Nội dung tệp không hợp lệ")
    elif ext in ("txt", "csv", "doc", "xls", "mp4") and kind in ("png", "jpg", "gif", "webp", "pdf", "zip"):
        raise BizError(400, "Nội dung tệp không khớp định dạng")
    stored = secrets.token_hex(16) + ".bin"
    d = config.DATA_DIR / "support"
    d.mkdir(parents=True, exist_ok=True)
    (d / stored).write_bytes(raw)
    fid = db.ex(
        "INSERT INTO claim_files(claim_id, who, name, mime, size, stored, created_at) VALUES(?,?,?,?,?,?,?)",
        (cid, who, name, SUP_MIME[ext], len(raw), stored, db.now()),
    )
    return {"id": fid, "name": name, "size": len(raw), "img": SUP_MIME[ext].startswith("image/")}


def claim_file_get(fid: int, user: Dict[str, Any]) -> Dict[str, Any]:
    f = db.one(
        "SELECT f.*, w.user_id FROM claim_files f JOIN warranty_claims w ON w.id=f.claim_id WHERE f.id=?", (fid,)
    )
    if not f or (user["role"] != "admin" and f["user_id"] != user["id"]):
        raise BizError(404, "Không tìm thấy tệp")
    return {"path": config.DATA_DIR / "support" / f["stored"], "name": f["name"], "mime": f["mime"]}


def claim_say(
    cid: int,
    sender: str,
    text: str,
    user_id: Optional[int] = None,
    actor: str = "",
    atts: Optional[List[int]] = None,
    reply_to: int = 0,
    first: bool = False,
) -> Dict[str, Any]:
    w = db.one("SELECT * FROM warranty_claims WHERE id=?", (cid,))
    if not w or (sender == "user" and w["user_id"] != user_id):
        raise BizError(404, "Không tìm thấy yêu cầu")
    if w["status"] not in ("pending", "working"):
        raise BizError(400, "Phiên hỗ trợ đã đóng", "closed")
    text = (text or "").strip()[:500]
    head = db.q("SELECT id, sender, text FROM claim_msgs WHERE claim_id=? AND sender<>'sys' ORDER BY id LIMIT 2", (cid,)) if first else []
    first = first and sender == "user" and not text and len(head) == 1 and head[0]["sender"] == "user"
    ids = [int(x) for x in atts or []][:6]
    files = []
    if ids:
        files = db.q(
            f"SELECT id FROM claim_files WHERE id IN ({','.join('?' * len(ids))}) AND claim_id=? AND who=? AND msg_id=0",
            (*ids, cid, sender),
        )
        if len(files) != len(set(ids)):
            raise BizError(400, "Tệp đính kèm không hợp lệ")
    if len(text) < 1 and (not files):
        raise BizError(400, "Nhập nội dung")
    if db.one("SELECT COUNT(*) n FROM claim_msgs WHERE claim_id=?", (cid,))["n"] >= 80:
        raise BizError(400, "Yêu cầu đã có quá nhiều phản hồi, vui lòng chờ chúng tôi xử lý")
    if first:  # ảnh gửi kèm lúc tạo yêu cầu nằm chung lời nhắn đầu, đứng trước phản hồi tự động (D-172)
        for f in files:
            db.ex("UPDATE claim_files SET msg_id=? WHERE id=?", (head[0]["id"], f["id"]))
        bus.publish("admin", {"what": "warranty", "id": cid}, admin_only=True)
        return one_claim(cid)
    rp = 0
    if reply_to and db.one(
        "SELECT 1 FROM claim_msgs WHERE id=? AND claim_id=? AND sender IN ('user','admin')", (int(reply_to), cid)
    ):
        rp = int(reply_to)
    mid = db.ex(
        "INSERT INTO claim_msgs(claim_id, sender, text, created_at, reply_to, actor) VALUES(?,?,?,?,?,?)",
        (cid, sender, text, db.now(), rp, actor if sender == "admin" else ""),
    )
    for f in files:
        db.ex("UPDATE claim_files SET msg_id=? WHERE id=?", (mid, f["id"]))
    db.ex(
        f"UPDATE warranty_claims SET {('user_seen' if sender == 'user' else 'admin_seen')}=? WHERE id=?",
        (db.now(), cid),
    )
    o = db.one("SELECT code, product_name FROM orders WHERE id=?", (w["order_id"],))
    brief = text[:120] or f"{len(files)} tệp đính kèm"
    if sender == "user":
        notify("warranty", f"<b>Khách phản hồi yêu cầu hỗ trợ</b>\n{o['code']}: {brief}", cooldown=60)
        bus.publish("admin", {"what": "warranty", "id": cid}, admin_only=True)
    else:
        wu = db.one("SELECT * FROM users WHERE id=?", (w["user_id"],))
        mailer.fire(wu, "w_reply", "Chúng tôi đã phản hồi yêu cầu hỗ trợ", [brief[:300]], {"ma": o["code"], "sanpham": o["product_name"], "ghichu": brief[:300]}, [("Mã đơn", o["code"]), ("Sản phẩm", o["product_name"])])
        bus.publish("me", {"what": "warranty"}, user_id=w["user_id"])
        db.audit(actor, "warranty.say", o["code"], f"#{cid}")
    return one_claim(cid)


def cancel_claim(cid: int, user: Dict[str, Any]) -> Dict[str, Any]:
    w = db.one("SELECT * FROM warranty_claims WHERE id=? AND user_id=?", (cid, user["id"]))
    if not w:
        raise BizError(404, "Không tìm thấy yêu cầu")
    if w["status"] != "pending":
        raise BizError(400, "Yêu cầu đang được xử lý hoặc đã đóng, không thể hủy", "closed")
    t = db.now()
    with db.tx() as c:
        if (
            c.execute(
                "UPDATE warranty_claims SET status='cancelled', resolved_at=?, admin_seen=? WHERE id=? AND status='pending'",
                (t, t + 1, cid),
            ).rowcount
            != 1
        ):
            raise BizError(400, "Yêu cầu vừa được xử lý", "closed")
    db.ex(
        "INSERT INTO claim_msgs(claim_id, sender, text, created_at) VALUES(?,?,?,?)",
        (cid, "sys", "Yêu cầu đã được hủy.", t),
    )
    o = db.one("SELECT * FROM orders WHERE id=?", (w["order_id"],))
    log_order(o["id"], f"Khách hủy yêu cầu hỗ trợ #{cid}", "info")
    notify("warranty", f"<b>Khách hủy yêu cầu hỗ trợ</b>\n{o['code']} {o['product_name']}", cooldown=30)
    bus.publish("admin", {"what": "warranty", "id": cid}, admin_only=True)
    return one_claim(cid)


def war_info(o: Dict[str, Any], cls: List[Dict[str, Any]], now: int) -> Dict[str, str]:
    if o["channel"] == "warranty":
        return {"s": "replace", "t": "Đơn đổi mới", "n": "", "r": _root_order(o)["code"]}
    if o["status"] not in ("completed", "partial") or int(o["delivered"] or 0) <= 0:
        return {"s": "", "t": "", "n": ""}
    until = int(o["warranty_until"] or 0)
    left = f"còn {max(1, (until - now + 86399) // 86400)} ngày" if until > now else ""
    cls = [c for c in cls if c["status"] != "cancelled"]
    last = cls[0] if cls else None
    term = "Không hỗ trợ" if not until else "Còn " + left[4:] if left else "Hết hạn"
    if last and last["status"] in ("pending", "working"):
        return {
            "s": "pending",
            "t": "Đã phản hồi" if last.get("last") == "admin" else "Đã tiếp nhận",
            "n": "",
            "term": term,
        }
    if last:
        if last["status"] == "rejected":
            base, s = ("Từ chối", "rejected")
        elif last["resolution"] == "solved":
            base, s = ("Đã xử lý", "done")
        elif last["resolution"] == "partial":
            base, s = ("Hoàn một phần", "done")
        elif last["resolution"] == "refund":
            base, s = ("Đã hoàn", "done")
        else:
            base, s = ("Đã đổi", "done")
        return {"s": s, "t": base, "n": last["admin_note"] or "", "term": term}
    if not until:
        return {"s": "none", "t": "Không hỗ trợ", "n": ""}
    return {"s": "active", "t": "Còn " + left[4:], "n": ""} if left else {"s": "expired", "t": "Hết hạn", "n": ""}


def for_guest(c: Dict[str, Any]) -> Dict[str, Any]:
    """Khách chỉ thấy "Hỗ trợ", không thấy tên tài khoản quản trị nào đã nhắn (D-244)."""
    for m in c["msgs"]:
        m.pop("by", None)
    return c


def my_claims(user_id: int) -> List[Dict[str, Any]]:
    rows = db.q(
        "SELECT w.*, o.code, o.product_name, o.total o_total, o.unit_price o_unit, o.warranty_until o_until FROM warranty_claims w JOIN orders o ON o.id=w.order_id WHERE w.user_id=? ORDER BY w.id DESC LIMIT 200",
        (user_id,),
    )
    return [for_guest(c) for c in claims_views(rows)]


def _root_order(o: Dict[str, Any]) -> Dict[str, Any]:
    for _ in range(5):
        ref = str(o.get("client_ref") or "")
        if o["channel"] != "warranty" or not ref.startswith("WAR"):
            break
        w = db.one("SELECT order_id FROM warranty_claims WHERE id=?", (int(ref[3:].split("-")[0] or 0),))
        root = db.one("SELECT * FROM orders WHERE id=?", (w["order_id"],)) if w else None
        if not root:
            break
        o = root
    return o


def warranty_room(o: Dict[str, Any], kind: str = "replace") -> int:
    rows = db.q(
        "SELECT kind, resolution, qty, status FROM warranty_claims WHERE order_id=? AND status IN ('pending','working','done') AND resolution<>'solved'",
        (o["id"],),
    )
    pend = sum(int(r["qty"]) for r in rows if r["status"] != "done")
    done_refund = sum(int(r["qty"]) for r in rows if r["status"] == "done" and r["resolution"] in ("refund", "partial"))
    done_all = sum(int(r["qty"]) for r in rows if r["status"] == "done")
    used = (done_all if kind == "replace" else done_refund) + pend
    return max(0, int(o["delivered"]) - used)


def claim_gate(user: Dict[str, Any], o: Dict[str, Any], kind: str = "replace") -> str:
    if user.get("war_off"):
        return "Tài khoản này tạm dừng gửi yêu cầu hỗ trợ"
    if o["status"] not in ("completed", "partial") or int(o["delivered"]) <= 0:
        return "Đơn này chưa thể bảo hành"
    if not o["warranty_until"]:
        return "Sản phẩm này không hỗ trợ"
    if o["warranty_until"] < db.now():
        return "Đơn đã hết hạn bảo hành"
    if db.one("SELECT 1 FROM warranty_claims WHERE order_id=? AND status IN ('pending','working')", (o["id"],)):
        return "Đang có yêu cầu chưa xử lý xong"
    if db.one("SELECT 1 FROM warranty_claims WHERE order_id=?", (o["id"],)):
        return "Đơn này đã có yêu cầu hỗ trợ"
    if warranty_room(o, "replace") <= 0 and warranty_room(o, "refund") <= 0:
        return "Đơn đã dùng hết lượt bảo hành"
    return ""


def claim_gates(user: Dict[str, Any], claims: List[Dict[str, Any]]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for code in {c["order"] for c in claims}:
        o = db.one("SELECT * FROM orders WHERE code=?", (code,))
        out[code] = claim_gate(user, o) if o else ""
    return out


def eligible_orders(user: Dict[str, Any]) -> List[Dict[str, Any]]:
    out = []
    for o in db.q(
        "SELECT * FROM orders WHERE user_id=? AND channel<>'warranty' AND status IN ('completed','partial') AND delivered>0 AND warranty_until>? ORDER BY id DESC LIMIT 100",
        (user["id"], db.now()),
    ):
        if claim_gate(user, o):
            continue
        out.append(
            {
                "code": o["code"],
                "product_name": o["product_name"],
                "delivered": o["delivered"],
                "until": o["warranty_until"],
                "unit_price": o["unit_price"],
                "room_replace": warranty_room(o, "replace"),
                "room_refund": warranty_room(o, "refund"),
            }
        )
    return out


def support_orders(user: Dict[str, Any]) -> List[Dict[str, Any]]:
    out = []
    for o in db.q(
        "SELECT * FROM orders WHERE user_id=? AND channel<>'warranty' AND status IN ('completed','partial') AND delivered>0 ORDER BY id DESC LIMIT 80",
        (user["id"],),
    ):
        g = claim_gate(user, o)
        out.append(
            {
                "code": o["code"],
                "product_name": o["product_name"],
                "delivered": o["delivered"],
                "until": o["warranty_until"] or 0,
                "at": o["created_at"],
                "unit_price": o["unit_price"],
                "gate": g,
                "room_replace": 0 if g else warranty_room(o, "replace"),
                "room_refund": 0 if g else warranty_room(o, "refund"),
            }
        )
    return out


def admin_open_claim(code: str, actor: str, reason: str = "", want: str = "") -> Dict[str, Any]:
    o = db.one("SELECT * FROM orders WHERE code=?", (code,))
    if not o:
        raise BizError(404, "Không tìm thấy đơn")
    ex = db.one(
        "SELECT id FROM warranty_claims WHERE order_id=? AND status IN ('pending','working') ORDER BY id DESC",
        (o["id"],),
    )
    if ex:
        return one_claim(ex["id"])
    if o["status"] == "processing":
        raise BizError(400, "Đơn đang xử lý, chờ xong rồi gửi yêu cầu")
    root = _root_order(o)
    can_replace = int(o["delivered"]) > 0 and o["channel"] != "warranty"
    if want not in ("", "refund", "replace"):
        raise BizError(400, "Chọn hoàn tiền hoặc đổi mới")
    if want == "replace" and not can_replace:
        raise BizError(400, "Đơn này không đổi mới được, chỉ hoàn tiền")
    kind = want or ("replace" if can_replace else "refund")
    reason = (reason or "").strip()[:300] or "Chúng tôi mở phiếu hỗ trợ cho đơn này"
    t = db.now()
    cid = db.ex(
        "INSERT INTO warranty_claims(order_id, user_id, kind, qty, reason, status, created_at, user_seen, admin_seen) VALUES(?,?,?,?,?,'pending',?,0,?)",
        (root["id"], o["user_id"], kind, max(1, int(o["delivered"] or o["qty"])), reason, t, t + 1),
    )
    db.ex("INSERT INTO claim_msgs(claim_id, sender, text, created_at, actor) VALUES(?,?,?,?,?)", (cid, "admin", reason, t, actor))
    log_order(o["id"], f"{actor} mở phiếu hỗ trợ #{cid}")
    db.audit(actor, "warranty.open", o["code"], f"#{cid}")
    bus.publish("me", {"what": "warranty"}, user_id=o["user_id"])
    return one_claim(cid)


def create_claim(user: Dict[str, Any], code: str, kind: str, qty: int, reason: str) -> Dict[str, Any]:
    o = db.one("SELECT * FROM orders WHERE code=? AND user_id=?", (code, user["id"]))
    if not o:
        raise BizError(404, "Không tìm thấy đơn")
    if kind not in ("refund", "replace"):
        raise BizError(400, "Chọn hoàn tiền hoặc đổi mới")
    o = _root_order(o)
    gate = claim_gate(user, o, kind)
    if gate:
        raise BizError(403 if "tạm dừng" in gate else 400, gate, "war_gate")
    room = warranty_room(o, kind)
    if room <= 0:
        raise BizError(
            400,
            "Đã hết lượt " + ("đổi mới, chọn hoàn tiền" if kind == "replace" else "bảo hành") + " cho đơn này",
            "war_room",
        )
    qty = max(1, min(int(qty or 1), room))
    reason = (reason or "").strip()[:300]
    if len(reason) < 3:
        raise BizError(400, "Nhập lý do bảo hành")
    t = db.now()
    cid = db.ex(
        "INSERT INTO warranty_claims(order_id, user_id, kind, qty, reason, status, created_at, user_seen) VALUES(?,?,?,?,?,'pending',?,?)",
        (o["id"], user["id"], kind, qty, reason, t, t),
    )
    db.ex("INSERT INTO claim_msgs(claim_id, sender, text, created_at) VALUES(?,?,?,?)", (cid, "user", reason, t))
    db.ex(
        "INSERT INTO claim_msgs(claim_id, sender, text, created_at) VALUES(?,?,?,?)",
        (
            cid,
            "sys",
            "Chúng tôi đã tiếp nhận yêu cầu "
            + ("đổi sản phẩm mới" if kind == "replace" else "hoàn tiền")
            + ". Thường có kết quả trong vài giờ đến 1 ngày làm việc, bạn theo dõi ngay tại đây.",
            t + 1,
        ),
    )
    log_order(
        o["id"],
        f"Khách yêu cầu bảo hành #{cid}: {('hoàn tiền' if kind == 'refund' else 'đổi mới')} {qty} sản phẩm",
        "warn",
    )
    notify(
        "warranty", f"<b>Yêu cầu hỗ trợ mới</b>\n{o['code']} {o['product_name']} x{qty}: {reason[:100]}", cooldown=30
    )
    bus.publish("admin", {"what": "warranty", "id": cid}, admin_only=True)
    with contextlib.suppress(Exception):
        risk_scan(o["product_id"], user["id"])
    return one_claim(cid)


def claim_seen(cid: int, who: str, user_id: Optional[int] = None) -> None:
    w = db.one("SELECT user_id FROM warranty_claims WHERE id=?", (cid,))
    if not w or (who == "user" and w["user_id"] != user_id):
        raise BizError(404, "Không tìm thấy yêu cầu")
    db.ex(
        f"UPDATE warranty_claims SET {('user_seen' if who == 'user' else 'admin_seen')}=? WHERE id=?", (db.now(), cid)
    )


def one_claim(cid: int) -> Dict[str, Any]:
    r = db.one(
        "SELECT w.*, o.code, o.product_name, o.total o_total, o.unit_price o_unit, o.warranty_until o_until, u.username, u.email, u.full_name, u.picture, u.note unote, o.created_at o_at, o.qty o_qty, o.refund o_refund, o.accounts o_acc, o.channel o_ch FROM warranty_claims w JOIN orders o ON o.id=w.order_id JOIN users u ON u.id=w.user_id WHERE w.id=?",
        (cid,),
    )
    return _claim_view(r)


async def resolve_claim(cid: int, action: str, note: str, actor: str, amount: Optional[int] = None) -> Dict[str, Any]:
    w = db.one("SELECT * FROM warranty_claims WHERE id=?", (cid,))
    if not w:
        raise BizError(404, "Không tìm thấy yêu cầu")
    if w["status"] != "pending":
        raise BizError(400, "Yêu cầu đã được xử lý")
    o = db.one("SELECT * FROM orders WHERE id=?", (w["order_id"],))
    note = (note or "").strip()[:300]
    if action == "reject" and len(note) < 3:
        raise BizError(400, "Nhập lý do từ chối để khách biết")
    if action == "partial":
        left = int(o["total"]) - int(o["refund"])
        if o["status"] == "processing":
            raise BizError(400, "Đơn đang xử lý, chờ xong rồi hoàn tiền")
        if not amount or int(amount) <= 0 or int(amount) > left:
            raise BizError(400, f"Số tiền hoàn từ 1đ đến {fmt(left)}")
    t = db.now()
    with db.tx() as c:
        if (
            c.execute(
                "UPDATE warranty_claims SET status='working', actor=? WHERE id=? AND status='pending'", (actor, cid)
            ).rowcount
            != 1
        ):
            raise BizError(400, "Yêu cầu vừa được xử lý")
    inbox.to_user(w["user_id"], "warranty", "Yêu cầu của bạn đang được xử lý", [f"Đơn {o['code']}"])
    try:
        if action == "reject":
            db.ex(
                "UPDATE warranty_claims SET status='rejected', admin_note=?, resolved_at=? WHERE id=?", (note, t, cid)
            )
            log_order(o["id"], f"{actor} từ chối bảo hành #{cid}", "warn")
        elif action == "partial":
            amt = int(amount)
            admin_refund(o["code"], amt, actor, f"Hoàn một phần, hỗ trợ #{cid}")
            db.ex(
                "UPDATE warranty_claims SET status='done', resolution='partial', amount=?, admin_note=?, resolved_at=? WHERE id=?",
                (amt, note, t, cid),
            )
        elif action == "close":
            db.ex(
                "UPDATE warranty_claims SET status='done', resolution='solved', admin_note=?, resolved_at=? WHERE id=?",
                (note, t, cid),
            )
            log_order(o["id"], f"{actor} đóng hỗ trợ #{cid}")
        else:
            res = "refund" if action == "refund" or (action == "approve" and w["kind"] == "refund") else "replace"
            if res == "refund":
                amt = min(int(o["unit_price"]) * int(w["qty"]), int(o["total"]) - int(o["refund"]))
                if amt <= 0:
                    raise BizError(400, "Đơn không còn tiền để hoàn")
                admin_refund(o["code"], amt, actor, f"Bảo hành #{cid}")
                db.ex(
                    "UPDATE warranty_claims SET status='done', resolution='refund', amount=?, admin_note=?, resolved_at=? WHERE id=?",
                    (amt, note, t, cid),
                )
            else:
                new_code = await _replacement_order(o, int(w["qty"]), cid, actor)
                if db.one("SELECT status FROM orders WHERE code=?", (new_code,))["status"] == "failed":
                    raise BizError(400, "Chưa lấy được hàng để đổi. Thử lại sau, nhập tài khoản vào Kho riêng, hoặc chọn hoàn tiền")
                db.ex(
                    "UPDATE warranty_claims SET status='done', resolution='replace', new_code=?, admin_note=?, resolved_at=? WHERE id=?",
                    (new_code, note, t, cid),
                )
    except Exception:
        db.ex("UPDATE warranty_claims SET status='pending', actor='' WHERE id=? AND status='working'", (cid,))
        raise
    if note:
        db.ex(
            "INSERT INTO claim_msgs(claim_id, sender, text, created_at, actor) VALUES(?,?,?,?,?)", (cid, "admin", note, db.now(), actor)
        )
    db.ex("UPDATE warranty_claims SET admin_seen=? WHERE id=?", (db.now() + 1, cid))
    bus.publish("me", {"what": "balance"}, user_id=w["user_id"])
    cl = one_claim(cid)
    wu = db.one("SELECT * FROM users WHERE id=?", (w["user_id"],))
    base = {"ma": o["code"], "sanpham": o["product_name"], "ghichu": cl["note"] or ""}
    rows = [("Mã đơn", o["code"]), ("Sản phẩm", o["product_name"])]
    if cl["resolution"] == "solved":
        mailer.fire(wu, "w_done", "Yêu cầu hỗ trợ đã hoàn tất", [cl["note"] or "Yêu cầu của bạn đã được xử lý xong."], base, rows)
    elif cl["status"] == "rejected":
        mailer.fire(wu, "w_reject", "Yêu cầu bảo hành chưa được duyệt", [cl["note"] or "Yêu cầu không đủ điều kiện bảo hành."], base, rows)
    elif cl["resolution"] in ("refund", "partial"):
        amt = fmt(cl["amount"])
        mailer.fire(wu, "w_refund", "Đã hoàn tiền bảo hành" if cl["resolution"] == "refund" else "Đã hoàn một phần tiền đơn", [f"Đã cộng {amt} vào ví của bạn."], {**base, "tien": amt}, [("Mã đơn", o["code"]), ("Hoàn vào ví", amt)])
    else:
        mailer.fire(wu, "w_replace", "Đã đổi sản phẩm mới", [f"Đơn đổi mới {cl['new_code']} đã được tạo, xem trong mục Lịch sử."], {**base, "madoi": cl["new_code"]}, [("Đơn gốc", o["code"]), ("Đơn mới", cl["new_code"])])
    db.audit(actor, "warranty." + action, o["code"], f"#{cid}")
    return one_claim(cid)


async def _replacement_order(o: Dict[str, Any], qty: int, cid: int, actor: str) -> str:
    rows = catalog(o["product_id"])
    if not rows or rows[0]["stock"] < qty:
        raise BizError(400, "Sản phẩm đang hết hàng, chọn hoàn tiền thay thế")
    t = db.now()
    with db.tx() as c:
        code = order_code(c)
        cur = c.execute(
            "INSERT INTO orders(code, user_id, product_id, product_name, qty, unit_price, total, status, channel, grp, client_ref, warranty_until, buyer, created_at, updated_at) VALUES(?,?,?,?,?,0,0,'processing','warranty',?,?,?,?,?,?)",
            (
                code,
                o["user_id"],
                o["product_id"],
                o["product_name"],
                qty,
                o["grp"],
                f"WAR{cid}-{db.one('SELECT COUNT(*) n FROM orders WHERE client_ref LIKE ?', (f'WAR{cid}-%',))['n'] + 1}",
                o["warranty_until"],
                o.get("buyer") or "",
                t,
                t,
            ),
        )
        oid = cur.lastrowid
    log_order(oid, f"Đơn đổi mới từ {o['code']} (bảo hành #{cid}) do {actor} duyệt")
    bus.publish("me", {"what": "order"}, user_id=o["user_id"])
    await fulfill(oid)
    return code
