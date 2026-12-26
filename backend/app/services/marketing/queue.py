"""CampaignQueueWorker: mỗi đợt gửi chọn và khóa email, rồi gửi dần bằng các tài khoản Gmail được giao.

Nhiều đợt chạy cùng lúc được, không bao giờ giẫm nhau ở cả hai đầu: mỗi Gmail tại một lúc chỉ phục vụ một đợt
(xem `share`), và mỗi email nhận chỉ nằm trong một đợt đang chạy, do đúng một Gmail gửi.

Mỗi email của lượt gửi là một dòng `campaign_logs` ở trạng thái pending. Tài khoản gửi được gán lúc gửi,
nên tài khoản nào lỗi hoặc hết hạn mức thì các tài khoản còn lại tự nhận phần việc, không dòng nào bị kẹt.
"""

import asyncio
import json
import random
import re
import time
from typing import Any, Dict, List, Optional

from app.core import database as db
from app.core import site
from app.core.errors import BizError
from app.services.marketing import dedup, design, importer, letter, lots, pool, render, schema, senders

MAX_ATTEMPTS = 3  # lần đầu + tối đa 2 lần thử lại cho lỗi tạm thời
RATES = (10, 20, 40, 60)  # thư mỗi giờ mỗi Gmail
RATE = 40
BAD_MIN, BAD_PCT = 30, 8  # gửi từ 30 thư mà hỏng từ 8% thì tự dừng để giữ uy tín cho Gmail
MAX_TARGET = 100_000
CLAIM_SEC = 180
_next: Dict[int, float] = {}  # Gmail nào được gửi tiếp lúc nào
_made: Dict[int, tuple] = {}


# ---------- bắt đầu một lượt gửi ----------


PREFS = ("hour_from", "hour_to", "rate", "daily_max", "max_gmails")


def prefs() -> Dict[str, int]:
    """Cài đặt dùng chung cho mọi đợt, đặt một lần."""
    schema.ensure()
    return {**db.one(f"SELECT {', '.join(PREFS)}, warmup FROM marketing_settings WHERE id=1"), "ramp": list(senders.RAMP), "top": senders.LIMIT_GMAIL}


def save_prefs(d: Dict[str, Any], actor: str) -> Dict[str, int]:
    """Lưu cài đặt chung và áp ngay cho các đợt chưa xong."""
    o = options({k: d[k] for k in PREFS if k in d})
    db.ex("UPDATE marketing_settings SET hour_from=?, hour_to=?, rate=?, daily_max=?, max_gmails=?, updated_at=? WHERE id=1", (*(int(o[k]) for k in PREFS), db.now()))
    db.ex("UPDATE campaigns SET hour_from=?, hour_to=?, rate_per_hour=? WHERE status IN ('running','paused')", (o["hour_from"], o["hour_to"], o["rate"]))
    if "warmup" in d:
        senders.set_warmup(d["warmup"])
    db.audit(actor, "marketing.settings", "", f"{o['hour_from']}h đến {o['hour_to']}h, {o['rate']} thư mỗi giờ, {o['daily_max']} thư mỗi ngày, {o['max_gmails'] or 'mọi'} Gmail")
    return prefs()


def options(d: Dict[str, Any]) -> Dict[str, Any]:
    """Cấu hình một lượt. Ô nào không gửi lên thì lấy theo cài đặt chung."""
    p = prefs()

    def num(k: str, dv: int, lo: int, hi: int) -> int:
        try:
            v = int(d[k]) if d.get(k) not in (None, "") else dv
        except (TypeError, ValueError):
            v = dv
        return min(hi, max(lo, v))

    h0, h1 = num("hour_from", p["hour_from"], 0, 23), num("hour_to", p["hour_to"], 1, 24)
    if h1 <= h0:
        raise BizError(400, "Giờ ngừng gửi phải sau giờ bắt đầu")
    rate = num("rate", p["rate"], 1, 60)
    # Mặc định chỉ gửi người chưa nhận thư nào. Người đã nhận chỉ được gửi lại khi quản trị tự chọn ở hộp hỏi (D-258)
    times = d["times"] if isinstance(d.get("times"), list) else [0, 1, 2, 3] if d.get("resend") else [0]
    start_at = num("start_at", 0, 0, 4_000_000_000)
    if start_at > db.now() + 60 * 86400:
        raise BizError(400, "Chỉ hẹn trước tối đa 60 ngày")
    ids = lambda k: sorted({int(x) for x in d.get(k) or [] if str(x).isdigit()})[:2000] if isinstance(d.get(k), list) else []  # noqa: E731
    return {
        "name": " ".join(str(d.get("name") or "").split())[:80],
        "senders": ids("senders"),
        "template_id": num("template_id", 0, 0, 2**31),
        "times": [int(x) for x in times if str(x) in ("0", "1", "2", "3")],
        "lots": ids("lots"),
        "start_at": start_at if start_at > db.now() + 30 else 0,
        "hour_from": h0,
        "hour_to": h1,
        "rate": rate,
        "daily_max": num("daily_max", p["daily_max"], 5, senders.LIMIT_GMAIL),
        "max_gmails": num("max_gmails", p["max_gmails"], 0, 2000),
    }


def _count(d: Dict[str, Any]) -> int:
    """Không ghi số lượng nghĩa là gửi hết."""
    if d.get("count") in (None, ""):
        return MAX_TARGET
    try:
        return int(d["count"])
    except (TypeError, ValueError):
        return 0


def _pasted(d: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Danh sách dán vào hoặc file, đã bỏ trùng và địa chỉ sai."""
    if not d.get("filename") and not str(d.get("text") or "").strip():
        return None
    p = dedup.prepare(importer.people(d))
    return {"emails": [r["email"] for r in p["rows"]], "dup": p["dup_in_file"], "invalid": p["invalid"]}


def precheck(d: Dict[str, Any]) -> Dict[str, Any]:
    """Xem trước một lượt: lọc còn bao nhiêu, bao giờ xong, mẫu thư có điểm nào dễ vào thư rác."""
    schema.ensure()
    o, n, got = options(d), _count(d), _pasted(d)
    o |= {"emails": got["emails"] if got else None, "scope": d.get("scope")}
    k = pool.target_count(o)
    tpl = db.one("SELECT subject, data FROM email_templates WHERE id=?", (o["template_id"],))
    rows = senders.live()
    mine = _mine(o["senders"], rows)
    take = min(n, k["ready"])
    others = _running()
    return {
        **k,
        "take": take,
        "dup": got["dup"] if got else 0,
        "invalid": got["invalid"] if got else 0,
        "opens": _gate(o),
        "warn": design.review(tpl["subject"], design.clean(json.loads(tpl["data"]))) if tpl else [],
        "ts": forecast([*others, {"id": 0, "n": take, "rate": o["rate"], "h0": o["hour_from"], "h1": o["hour_to"], "at": o["start_at"], "sids": o["senders"]}], rows).get(0, 0),
        "today": sum(senders.left(r) for r in mine),
        "gmails": sum(1 for r in mine if senders.usable(r)),
        "idle": sum(1 for r in mine if senders.usable(r) and not r["run_id"]),
        "accounts": sum(1 for r in mine if r["status"] != "stored"),
        "others": sum(1 for x in others if not x["sids"] or not o["senders"] or set(x["sids"]) & set(o["senders"])),
        "counts": pool.counts(),
    }


def _gate(o: Dict[str, Any]) -> int:
    """Đang ngoài giờ gửi thì trả giờ mở gần nhất, đang trong giờ thì 0."""
    return _opens({"hour_from": o["hour_from"], "hour_to": o["hour_to"], "start_at": 0, "status": "running"})


def start(d: Dict[str, Any], actor: str) -> Dict[str, Any]:
    """Một lượt gửi: lấy N email theo nhóm đã chọn, dùng một mẫu, chia đều cho mọi tài khoản Gmail đang nối."""
    schema.ensure()
    o, want, got = options(d), _count(d), _pasted(d)
    tpl = render.template(o["template_id"])
    if not 1 <= want <= MAX_TARGET:
        raise BizError(400, "Nhập số lượng từ 1 đến 100.000")
    if got and not got["emails"]:
        raise BizError(400, "Không thấy địa chỉ email nào đúng")
    o["lot_names"] = lots.names(o["lots"])
    if len(o["lot_names"]) < len(o["lots"]):
        raise BizError(400, "Lô đã chọn không còn, tải lại trang rồi chọn lại")
    if not o["times"]:
        raise BizError(400, "Chọn ít nhất một nhóm nhận thư")
    if re.search(r"\{\{\s*(product_name|price)\s*\}\}", tpl["subject"] + tpl["body_html"]):
        raise BizError(400, "Mẫu thư còn chỗ trống tên sản phẩm hoặc giá. Mở Mẫu thư và gõ thẳng vào")
    rows = _mine(o["senders"], senders.live())
    if not rows:
        raise BizError(400, "Chưa có tài khoản Gmail nào")
    if not any(r["status"] == "active" for r in rows) or not (o["start_at"] or any(senders.usable(r) for r in rows)):
        raise BizError(400, "Không có tài khoản Gmail nào gửi được lúc này: đang lỗi, tạm dừng hoặc hết hạn mức hôm nay")
    seek = o | {"emails": got["emails"] if got else None, "scope": d.get("scope")}
    k = pool.target_count(seek)
    if not k["ready"]:
        if k["again"]:
            raise BizError(409, f"Cả {k['again']} người này đều đã nhận thư. Chọn gửi lại nếu muốn tiếp tục", "again")
        raise BizError(400, "Không còn email nào gửi được: đang nằm trong đợt khác, đã hủy nhận hoặc địa chỉ hỏng")
    if got:  # cất vào kho thành một lô mang tên admin rồi gửi đúng danh sách vừa dán
        name = lots.clean(d.get("lot")) or time.strftime("Danh sách %H:%M %d/%m", time.localtime())
        lid = importer.run({**d, "lot": name}, actor)["lot"]
        o["lots"], o["lot_names"] = [lid], lots.names([lid])
    _made.pop(tpl["id"], None)
    t = db.now()
    with db.tx() as c:
        cid = c.execute(
            "INSERT INTO campaigns(name, tpl_name, template_id, status, sender_ids, rate_per_hour, filters, start_at, hour_from, hour_to, created_by, created_at, started_at) VALUES(?,?,?, 'running', ?,?,?,?,?,?,?,?,?)",
            (o["name"] or ", ".join(o["lot_names"].values())[:80] or tpl["name"], tpl["name"], tpl["id"], json.dumps(o["senders"]), o["rate"], json.dumps(o), o["start_at"], o["hour_from"], o["hour_to"], actor, t, o["start_at"] or t),
        ).lastrowid
        ids = pool.pick_for(c, cid, seek, want)
        if not ids:
            raise BizError(400, "Kho không còn email nào hợp với nhóm đã chọn")
        c.executemany("INSERT INTO campaign_logs(campaign_id, contact_id, status, created_at) VALUES(?,?, 'pending', ?)", [(cid, i, t) for i in ids])
        c.execute("UPDATE campaigns SET target_count=?, stats_pending=? WHERE id=?", (len(ids), len(ids), cid))
    share(_open_runs(), senders.live())
    db.audit(actor, "marketing.run", str(cid), f"{tpl['name']}: {len(ids)} email")
    return detail(cid)


def _midnight(ts: float) -> float:
    x = time.localtime(ts)
    return time.mktime((x.tm_year, x.tm_mon, x.tm_mday, 0, 0, 0, 0, 0, -1))


def eta(n: int, rows: List[Dict[str, Any]], rate: int = RATE, h0: int = 0, h1: int = 24, start_at: int = 0) -> Dict[str, Any]:
    """Tính thử từng ngày xem lúc nào xong n thư: mỗi Gmail gửi theo nhịp, trong khung giờ, tới hạn mức ngày thì nghỉ."""
    act = [r for r in rows if r["status"] == "active"]
    if n <= 0 or not act:
        return {"ts": 0, "days": 0}
    now = max(time.time(), start_at)
    base, today0 = _midnight(now), _midnight(time.time())
    for d in range(366):
        day = _midnight(base + d * 86400 + 43200)
        a, b = max(now, day + h0 * 3600), day + h1 * 3600
        hours = max(0.0, (b - a) / 3600)
        # hôm nay chỉ còn phần chưa dùng; ngày sau tính đủ hạn mức
        caps = [senders.left(r) if day == today0 else senders.per_day(r) for r in act]
        can = lambda h: sum(min(x, rate * h) for x in caps)  # noqa: B023, E731
        if can(hours) >= n:
            lo, hi = 0.0, hours
            for _ in range(30):
                m = (lo + hi) / 2
                lo, hi = (m, hi) if can(m) < n else (lo, m)
            return {"ts": int(a + hi * 3600), "days": round((day - today0) / 86400)}
        n -= int(can(hours))
    return {"ts": 0, "days": 366}


def _mine(ids: Any, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Các Gmail đợt này được dùng. Không chọn riêng thì là mọi Gmail."""
    ids = set(json.loads(ids or "[]") if isinstance(ids, str) else ids or [])
    return [r for r in rows if r["id"] in ids] if ids else rows


def _running() -> List[Dict[str, Any]]:
    return [
        {"id": r["id"], "n": r["n"], "rate": r["rate_per_hour"], "h0": r["hour_from"], "h1": r["hour_to"], "at": r["start_at"], "sids": json.loads(r["sender_ids"] or "[]")}
        for r in db.q("SELECT c.*, (SELECT COUNT(*) FROM campaign_logs l WHERE l.campaign_id=c.id AND l.status='pending') n FROM campaigns c WHERE c.status='running'")
    ]


def forecast(runs: List[Dict[str, Any]], rows: List[Dict[str, Any]]) -> Dict[int, int]:
    """Giờ dự kiến xong của từng đợt khi các đợt chia nhau Gmail. Một đợt thì tính đúng tới phút, nhiều đợt thì chạy thử từng nửa giờ."""
    runs = [r for r in runs if r["n"] > 0]
    if len(runs) == 1:
        r = runs[0]
        return {r["id"]: eta(r["n"], _mine(r["sids"], rows), r["rate"], r["h0"], r["h1"], r["at"])["ts"]}
    grp: Dict[tuple, List[float]] = {}  # nhóm Gmail theo những đợt được dùng: [số Gmail, còn hôm nay, mỗi ngày sau]
    for g in rows:
        if g["status"] != "active":
            continue
        k = tuple(i for i, r in enumerate(runs) if not r["sids"] or g["id"] in r["sids"])
        x = grp.setdefault(k, [0, 0.0, 0.0])
        x[0] += 1
        x[1] += senders.left(g)
        x[2] += senders.per_day(g)
    left, out, now, step = [float(r["n"]) for r in runs], {}, time.time(), 1800
    day, room = _midnight(now), {k: x[1] for k, x in grp.items()}
    for i in range(60 * 48):
        t = now + i * step
        if _midnight(t) != day:
            day, room = _midnight(t), {k: x[2] for k, x in grp.items()}
        on = {j for j, r in enumerate(runs) if left[j] > 0 and t + step > r["at"] and day + r["h0"] * 3600 <= t < day + r["h1"] * 3600}
        got = dict.fromkeys(on, 0.0)
        for k, x in grp.items():
            who = [j for j in k if j in on][: int(x[0])]  # Gmail ít hơn đợt thì đợt sau chờ tới lượt
            if who:
                can = min(room[k], x[0] * sum(runs[j]["rate"] for j in who) / len(who) * step / 3600)
                room[k] -= can
                for j in who:
                    got[j] += can / len(who)
        for j, v in got.items():
            if v >= left[j] > 0:
                out[runs[j]["id"]] = int(max(t, runs[j]["at"]) + step * left[j] / v)
            left[j] -= v
        if all(x <= 0 for x in left):
            break
    return out


def get(cid: int) -> Dict[str, Any]:
    schema.ensure()
    r = db.one("SELECT * FROM campaigns WHERE id=?", (int(cid),))
    if not r:
        raise BizError(404, "Không tìm thấy đợt gửi")
    return r


SENDING = "l.status='pending' AND l.sender_account_id IS NOT NULL AND l.not_before>?"  # đang nằm trong tay một Gmail


def _opens(r: Dict[str, Any]) -> int:
    """0 nếu đang trong giờ gửi, ngược lại là lúc mở lại."""
    t = time.time()
    if r["start_at"] > t:
        return r["start_at"]
    day = _midnight(t)
    if day + r["hour_from"] * 3600 <= t < day + r["hour_to"] * 3600:
        return 0
    return int(day + r["hour_from"] * 3600) if t < day + r["hour_from"] * 3600 else int(_midnight(day + 86400 + 43200) + r["hour_from"] * 3600)


def _lots(f: Dict[str, Any]) -> List[str]:
    """Tên lô của lượt gửi: tên hiện tại, lô đã xóa thì dùng tên lúc gửi."""
    now = lots.names(f.get("lots") or [])
    return [now.get(i) or (f.get("lot_names") or {}).get(str(i), "") for i in f.get("lots") or []]


def _view(r: Dict[str, Any], rows: List[Dict[str, Any]], fc: Dict[int, int]) -> Dict[str, Any]:
    held = [g for g in rows if g["run_id"] == r["id"]]
    run, o, sids = r["status"] == "running", json.loads(r["filters"] or "{}"), json.loads(r["sender_ids"] or "[]")
    at = _opens(r) if run else 0
    phase = r["status"] if not run else "scheduled" if r["start_at"] > db.now() else "waiting" if at or r["note"] else "running"
    return {
        "id": r["id"],
        "name": r["name"],
        "status": r["status"],
        "phase": phase,
        "opens_at": at,
        "next_in": max(0, round(min((_next.get(g["id"], 0) for g in held if senders.usable(g)), default=0) - time.time())) if phase == "running" else 0,
        "sending": [x["email"] for x in db.q("SELECT c.email FROM campaign_logs l JOIN contacts c ON c.id=l.contact_id WHERE l.campaign_id=? AND " + SENDING + " LIMIT 3", (r["id"], db.now()))] if phase == "running" else [],
        "gmails": len(held),
        "rate": r["rate_per_hour"],
        "hours": [r["hour_from"], r["hour_to"]],
        "template": r["tpl_name"] or r["name"],
        "times": o.get("times", [0]),
        "resend": bool(set(o.get("times", [0])) - {0}),
        "lots": _lots(o),
        "by": r["created_by"],
        "set": {"template_id": r["template_id"], "times": o.get("times", [0]), "lots": o.get("lots", []), "senders": sids},
        "target": r["target_count"],
        "sent": r["stats_sent"],
        "failed": r["stats_failed"],
        "pending": r["stats_pending"],
        "skipped": r["stats_skipped"],
        "replied": db.one("SELECT COUNT(DISTINCT contact_id) n FROM box_threads WHERE campaign_id=? AND got>0 AND trash=0", (r["id"],))["n"],
        "note": r["note"],
        "started_at": r["started_at"],
        "finished_at": r["finished_at"],
        "eta_ts": fc.get(r["id"], 0) if run else 0,
    }


def detail(cid: int) -> Dict[str, Any]:
    refresh_stats(cid)
    rows = senders.live()
    return _view(get(cid), rows, forecast(_running(), rows))


def logs(cid: int, status: str = "", before: int = 0, size: int = 60) -> Dict[str, Any]:
    get(cid)
    w, a = "l.campaign_id=?", [cid]
    if status in ("pending", "sent", "failed", "skipped"):
        w += " AND l.status=?"
        a.append(status)
    if status == "replied":
        w += " AND l.contact_id IN (SELECT contact_id FROM box_threads WHERE campaign_id=? AND got>0 AND trash=0)"
        a.append(cid)
    tot = db.one(f"SELECT COUNT(*) n FROM campaign_logs l WHERE {w}", tuple(a))["n"]
    if before:
        w += " AND l.id<?"
        a.append(before)
    rows = db.q(
        f"SELECT l.id, l.status, l.error_message, l.attempts, l.sent_at, l.not_before, l.sender_account_id sid, COALESCE(c.email,'(đã xóa khỏi kho)') email, COALESCE(c.send_count,0) times, COALESCE(c.name,'') name, (SELECT u.picture FROM users u WHERE u.email=c.email AND u.email<>'' LIMIT 1) pic, "
        "(SELECT b.id FROM box_threads b WHERE b.contact_id=l.contact_id AND +b.campaign_id=l.campaign_id AND b.got>0 AND b.trash=0 ORDER BY b.last_at DESC LIMIT 1) mail FROM campaign_logs l "
        f"LEFT JOIN contacts c ON c.id=l.contact_id WHERE l.id IN (SELECT l.id FROM campaign_logs l WHERE {w} ORDER BY l.id DESC LIMIT ?) ORDER BY l.id DESC",
        (*a, min(200, max(10, size))),
    )
    who = _names()
    for x in rows:
        sid, nb = x.pop("sid"), x.pop("not_before")
        x["sender"] = who.get(sid, "")
        x["said"] = db.one("SELECT last_text, last_self, unread FROM box_threads WHERE id=?", (x["mail"],)) if x["mail"] else None
        if x["status"] == "pending" and nb > db.now():
            x["status"] = "sending" if sid else "retry"
    return {"total": tot, "rows": rows}


def _names() -> Dict[int, str]:
    return {r["id"]: senders.email(r) for r in senders.all_rows()}


def by_gmail(cid: int) -> List[Dict[str, Any]]:
    """Mỗi Gmail đã gửi bao nhiêu thư trong đợt này, Gmail đang gửi đứng trước."""
    n = {r["i"]: r for r in db.q("SELECT sender_account_id i, SUM(status='sent') sent, SUM(status='failed') failed FROM campaign_logs WHERE campaign_id=? AND sender_account_id IS NOT NULL GROUP BY 1", (cid,))}
    out = [{"id": g["id"], "email": senders.email(g), "on": g["run_id"] == cid, "sent": (n.get(g["id"]) or {}).get("sent", 0), "failed": (n.get(g["id"]) or {}).get("failed", 0)} for g in senders.all_rows() if g["run_id"] == cid or g["id"] in n]
    return sorted(out, key=lambda x: (not x["on"], -x["sent"]))[:200]


def history(contact_id: int) -> List[Dict[str, Any]]:
    """Mọi lần đã gửi hoặc định gửi cho một email, mới nhất trước."""
    who = _names()
    rows = db.q(
        "SELECT l.status, l.error_message, l.sent_at, l.created_at, l.sender_account_id sid, COALESCE(NULLIF(k.tpl_name,''),k.name) name FROM campaign_logs l JOIN campaigns k ON k.id=l.campaign_id WHERE l.contact_id=? ORDER BY l.id DESC LIMIT 100",
        (contact_id,),
    )
    return [{**{k: v for k, v in x.items() if k != "sid"}, "sender": who.get(x["sid"], "")} for x in rows]


def mails(contact_id: int) -> List[Dict[str, Any]]:
    """Các cuộc thư của một khách trong Hộp thư."""
    return db.q("SELECT id, subject, last_text, last_self, last_at, unread FROM box_threads WHERE contact_id=? AND got>0 AND trash=0 ORDER BY last_at DESC LIMIT 20", (contact_id,))


def refresh_stats(cid: int) -> None:
    r = db.one(
        "SELECT COALESCE(SUM(status='sent'),0) s, COALESCE(SUM(status='failed'),0) f, COALESCE(SUM(status='pending'),0) p, COALESCE(SUM(status='skipped'),0) k FROM campaign_logs WHERE campaign_id=?",
        (cid,),
    )
    db.ex("UPDATE campaigns SET stats_sent=?, stats_failed=?, stats_pending=?, stats_skipped=? WHERE id=?", (r["s"], r["f"], r["p"], r["k"], cid))


# ---------- tạm dừng, tiếp tục, hủy ----------


def _finish(cid: int, status: str) -> None:
    pool.release(cid)
    _free(cid)
    db.ex("UPDATE campaigns SET status=?, finished_at=?, note='' WHERE id=?", (status, db.now(), cid))
    refresh_stats(cid)


def pause(cid: int, actor: str) -> Dict[str, Any]:
    c = get(cid)
    if c["status"] != "running":
        raise BizError(400, "Đợt này không còn chạy")
    db.ex("UPDATE campaigns SET status='paused', note='' WHERE id=?", (cid,))
    _free(cid)
    pool.release(cid)  # nhả khóa ngay để chiến dịch khác dùng được các email chưa gửi
    db.audit(actor, "marketing.pause", str(cid))
    return detail(cid)


def resume(cid: int, actor: str) -> Dict[str, Any]:
    c = get(cid)
    if c["status"] != "paused":
        raise BizError(400, "Đợt này không tạm dừng")
    with db.tx() as x:
        for lid, ct in [r[0:2] for r in x.execute("SELECT id, contact_id FROM campaign_logs WHERE campaign_id=? AND status='pending'", (cid,)).fetchall()]:
            if not x.execute(f"UPDATE contacts SET locked_by_campaign_id=? WHERE id=? AND locked_by_campaign_id IS NULL AND status NOT IN {pool._SUP}", (cid, ct)).rowcount:
                x.execute("UPDATE campaign_logs SET status='skipped', error_message='Email không còn trong kho hoặc đã hủy nhận' WHERE id=?", (lid,))
        x.execute("UPDATE campaigns SET status='running', note='', guard=0 WHERE id=?", (cid,))  # người đã xem và cho chạy tiếp thì không tự dừng lần nữa
        x.execute("UPDATE campaign_logs SET not_before=0 WHERE campaign_id=? AND status='pending'", (cid,))
    refresh_stats(cid)
    if not get(cid)["stats_pending"]:
        _finish(cid, "completed")
    db.audit(actor, "marketing.resume", str(cid))
    return detail(cid)


def update(cid: int, d: Dict[str, Any], actor: str) -> Dict[str, Any]:
    """Đổi cài đặt của một đợt, kể cả lúc đang chạy: tên, giờ gửi, tốc độ, Gmail dùng. Mẫu thư và giờ hẹn chỉ đổi khi chưa gửi thư nào."""
    c = get(cid)
    live = c["status"] in ("running", "paused")
    if not live and set(d) - {"name"}:
        raise BizError(400, "Đợt này đã xong, chỉ đổi được tên")
    o = options({"rate": c["rate_per_hour"], "hour_from": c["hour_from"], "hour_to": c["hour_to"], "senders": json.loads(c["sender_ids"] or "[]"), "template_id": c["template_id"], "start_at": c["start_at"], "name": c["name"], **d})
    if not o["name"]:
        raise BizError(400, "Nhập tên đợt gửi")
    if o["senders"] and len(_mine(o["senders"], senders.all_rows())) < len(o["senders"]):
        raise BizError(400, "Có Gmail đã chọn không còn, chọn lại")
    begun = db.one("SELECT 1 FROM campaign_logs WHERE campaign_id=? AND (status IN ('sent','failed') OR attempts>0) LIMIT 1", (cid,))
    tpl = {"id": c["template_id"], "name": c["tpl_name"]}
    if o["template_id"] != c["template_id"]:
        if begun:
            raise BizError(400, "Đợt này đã gửi một phần nên không đổi được mẫu thư")
        tpl = render.template(o["template_id"])
    at, first = c["start_at"], c["started_at"]
    if "start_at" in d:
        if begun:
            raise BizError(400, "Đợt này đã bắt đầu gửi")
        at, first = o["start_at"], o["start_at"] or db.now()
    db.ex(
        "UPDATE campaigns SET name=?, template_id=?, tpl_name=?, sender_ids=?, rate_per_hour=?, hour_from=?, hour_to=?, start_at=?, started_at=? WHERE id=?",
        (o["name"], tpl["id"], tpl["name"], json.dumps(o["senders"]), o["rate"], o["hour_from"], o["hour_to"], at, first, cid),
    )
    db.audit(actor, "marketing.run_edit", str(cid), ", ".join(sorted(d)))
    return detail(cid)


def cancel(cid: int, actor: str) -> Dict[str, Any]:
    c = get(cid)
    if c["status"] not in ("running", "paused", "draft"):
        raise BizError(400, "Đợt này đã xong")
    db.ex("UPDATE campaign_logs SET status='skipped', error_message='Đã dừng trước khi gửi' WHERE campaign_id=? AND status='pending'", (cid,))
    _finish(cid, "cancelled")
    db.audit(actor, "marketing.cancel", str(cid))
    return detail(cid)


def suppress(contact_id: int, status: str, reason: str) -> None:
    """Đưa email vào diện loại trừ vĩnh viễn và rút khỏi mọi chiến dịch đang chờ."""
    db.ex(
        "UPDATE contacts SET status=?, suppress_reason=?, locked_by_campaign_id=NULL, updated_at=? WHERE id=?",
        (status, reason[:160], db.now(), contact_id),
    )
    db.ex("UPDATE campaign_logs SET status='skipped', error_message=? WHERE contact_id=? AND status='pending'", (reason[:160], contact_id))


def bounced(contact_id: int, msg: str) -> None:
    """Thư đã đi nhưng bị trả lại: đổi kết quả lần gửi gần nhất thành lỗi và loại email khỏi các lượt sau."""
    lg = db.one("SELECT id, campaign_id FROM campaign_logs WHERE contact_id=? AND status='sent' ORDER BY id DESC LIMIT 1", (contact_id,))
    if lg:
        db.ex("UPDATE campaign_logs SET status='failed', error_message=? WHERE id=?", (msg, lg["id"]))
        refresh_stats(lg["campaign_id"])
    suppress(contact_id, "bounced", msg)


def _guard(cid: int) -> bool:
    """Quá nhiều hộp thư hỏng thì tự tạm dừng: gửi tiếp vào danh sách kém làm Gmail bị đánh dấu thư rác."""
    r = db.one("SELECT COALESCE(SUM(l.status IN ('sent','failed')),0) n, COALESCE(SUM(l.status='failed' AND c.status='bounced'),0) b FROM campaign_logs l LEFT JOIN contacts c ON c.id=l.contact_id WHERE l.campaign_id=?", (cid,))
    if r["n"] < BAD_MIN or r["b"] * 100 < r["n"] * BAD_PCT:
        return False
    _free(cid)
    pool.release(cid)
    db.ex("UPDATE campaigns SET status='paused', note=? WHERE id=?", (f"Tự tạm dừng vì {r['b']} trên {r['n']} hộp thư bị hỏng. Nên lọc lại danh sách trước khi gửi tiếp.", cid))
    db.audit("system", "marketing.guard", str(cid), f"{r['b']}/{r['n']}")
    return True


# ---------- vòng gửi ----------


def _claim(cid: int, sid: int) -> Optional[Dict[str, Any]]:
    t = db.now()
    with db.tx() as c:
        r = c.execute(
            "SELECT id, contact_id, attempts FROM campaign_logs WHERE campaign_id=? AND status='pending' AND not_before<=? ORDER BY attempts, id LIMIT 1",
            (cid, t),
        ).fetchone()
        if not r:
            return None
        c.execute("UPDATE campaign_logs SET not_before=?, sender_account_id=? WHERE id=?", (t + CLAIM_SEC, sid, r["id"]))
    return {"id": r["id"], "contact_id": r["contact_id"], "attempts": r["attempts"]}


def _tpl(tid: int) -> Dict[str, Any]:
    """Dựng thư một lần rồi dùng lại trong một phút, để giá trong thư theo kịp giá trên web."""
    hit = _made.get(tid)
    if not hit or hit[0] < time.time():
        hit = _made[tid] = (time.time() + 60, render.template(tid))
    return hit[1]


def _release_log(lid: int) -> None:
    db.ex("UPDATE campaign_logs SET not_before=0, sender_account_id=NULL WHERE id=?", (lid,))


def _unlock(ct: int, cid: int) -> None:
    db.ex("UPDATE contacts SET locked_by_campaign_id=NULL WHERE id=? AND locked_by_campaign_id=?", (ct, cid))


def _done(lid: int, ct: int, cid: int, status: str, msg: str) -> None:
    db.ex("UPDATE campaign_logs SET status=?, error_message=? WHERE id=?", (status, msg[:200], lid))
    _unlock(ct, cid)


async def _send_one(camp: Dict[str, Any], tpl: Dict[str, Any], s: Dict[str, Any], lg: Dict[str, Any]) -> bool:
    cid, lid, ct = camp["id"], lg["id"], lg["contact_id"]
    c = db.one("SELECT c.*, COALESCE(o.name,'') org_name FROM contacts c LEFT JOIN organizations o ON o.id=c.organization_id WHERE c.id=?", (ct,))
    if not c or c["status"] in pool.SUPPRESSED:
        _done(lid, ct, cid, "skipped", "Email đã hủy nhận hoặc không còn hợp lệ")
        return False
    if not c["unsub_token"]:
        c["unsub_token"] = schema.new_token()
        db.ex("UPDATE contacts SET unsub_token=? WHERE id=?", (c["unsub_token"], ct))
    m = render.render(tpl, render.values(c, c["org_name"], {}, s["from_name"]), cid)
    files = await asyncio.to_thread(letter.attachments, m["files"]) if m["files"] else []
    try:
        mid = await asyncio.to_thread(senders.smtp_send, s, c["email"], m["subject"], m["html"], m["text"], render.unsub_url(c["unsub_token"]), *([files] if files else []))
    except senders.SendError as e:
        _on_fail(s, lg, cid, e)
        return False
    except Exception as e:  # lỗi ngoài dự kiến thì coi như tạm thời, không làm chết cả vòng
        _on_fail(s, lg, cid, senders.SendError("temp", str(e)[:120]))
        return False
    t = db.now()
    with db.tx() as x:
        x.execute("UPDATE campaign_logs SET status='sent', sent_at=?, sender_account_id=?, error_message='', msgid=? WHERE id=?", (t, s["id"], mid or "", lid))
        x.execute("UPDATE contacts SET send_count=send_count+1, last_sent_at=?, status='sent', locked_by_campaign_id=NULL, updated_at=? WHERE id=?", (t, t, ct))
        x.execute(
            "UPDATE sender_accounts SET sent_today=sent_today+1, quota_day=?, last_used_at=?, fail_streak=0, last_error=CASE WHEN status='active' THEN '' ELSE last_error END WHERE id=?",
            (senders.today(), t, s["id"]),
        )
    try:  # thư đã đi rồi: ghi vào Hộp thư lỗi thì bỏ qua, lần đọc mục Đã gửi sẽ bù
        from app.services.marketing import mailbox

        await asyncio.to_thread(mailbox.log_sent, s, c, camp, m, mid, files, t)
    except Exception as e:
        db.audit("system", "mailbox.log_sent", str(lid), str(e)[:160])
    return True


def _on_fail(s: Dict[str, Any], lg: Dict[str, Any], cid: int, e: "senders.SendError") -> None:
    lid, ct, sid = lg["id"], lg["contact_id"], s["id"]
    k = e.kind
    if k == "auth":
        senders.mark_error(sid, e)
        _release_log(lid)  # lỗi của tài khoản gửi, không tính lần thử của email
    elif k == "busy":
        senders.rest(sid, e)
        _release_log(lid)
    elif k == "quota":
        db.ex("UPDATE sender_accounts SET rest_until=?, last_error=? WHERE id=?", (db.now() + 86400, e.msg, sid))  # Google mở lại trong vòng 24 giờ
        _release_log(lid)
    elif k == "spam":
        _release_log(lid)
        senders.spam(sid, e.msg)
    elif k == "recipient":
        suppress(ct, "bounced", e.msg)
        db.ex("UPDATE campaign_logs SET status='failed', error_message=? WHERE id=?", (e.msg, lid))
    elif k == "other_perm":
        _done(lid, ct, cid, "failed", e.msg)
    else:  # temp, conn
        if k == "conn":
            n = int(s["fail_streak"] or 0) + 1
            db.ex("UPDATE sender_accounts SET fail_streak=?, last_error=? WHERE id=?", (n, e.msg, sid))
            if n >= senders.FAIL_LIMIT:
                senders.mark_error(sid, e)
        att = lg["attempts"] + 1
        if att >= MAX_ATTEMPTS:
            db.ex("UPDATE campaign_logs SET attempts=? WHERE id=?", (att, lid))
            _done(lid, ct, cid, "failed", f"{e.msg}, đã thử {att} lần")
        else:
            db.ex("UPDATE campaign_logs SET attempts=?, error_message=?, not_before=?, sender_account_id=NULL WHERE id=?", (att, e.msg, db.now() + 90 * att, lid))


def _free(cid: int) -> None:
    db.ex("UPDATE sender_accounts SET run_id=0 WHERE run_id=?", (cid,))


def _open_runs() -> List[Dict[str, Any]]:
    """Các đợt đang chạy và đang trong giờ gửi."""
    return [c for c in db.q("SELECT * FROM campaigns WHERE status='running' ORDER BY id") if not _opens(c)]


def share(camps: List[Dict[str, Any]], rows: List[Dict[str, Any]]) -> Dict[int, int]:
    """Tự chia Gmail cho các đợt: {Gmail: đợt}. Một Gmail tại một lúc chỉ thuộc một đợt.

    Gmail rảnh thì giao cho đợt đang có ít nhất. Hết Gmail rảnh mà có đợt mới thì đợt đang giữ nhiều nhường bớt cho đều.
    Đợt đã chọn riêng Gmail thì được ưu tiên đúng Gmail đó và không phải nhường. Gmail lỗi hay hết lượt thì tự trả ra.
    """
    want = {c["id"]: db.one("SELECT COUNT(*) n FROM campaign_logs WHERE campaign_id=? AND status='pending'", (c["id"],))["n"] for c in camps}
    pick = {c["id"]: set(json.loads(c["sender_ids"] or "[]")) for c in camps}
    ok = [g for g in rows if senders.usable(g)]
    fits = lambda i, c: not pick[c] or i in pick[c]  # noqa: E731
    own = {g["id"]: g["run_id"] for g in ok if g["run_id"] in want and fits(g["id"], g["run_id"])}
    free = [g["id"] for g in sorted(ok, key=lambda g: -senders.left(g)) if g["id"] not in own]
    have = {c: sum(1 for x in own.values() if x == c) for c in want}
    for _ in range(4 * len(ok) + 1):
        for c in sorted((c for c in want if have[c] < want[c]), key=lambda c: (have[c], not pick[c], c)):
            i = next((i for i in free if fits(i, c)), 0)
            if i:
                free.remove(i)
            else:
                give = [(have[d], i) for i, d in own.items() if d != c and fits(i, c) and ((pick[c] and not pick[d]) or (have[d] >= have[c] + 2 and bool(pick[c]) == bool(pick[d])))]
                if not give:
                    continue
                i = max(give)[1]
                have[own[i]] -= 1
            own[i] = c
            have[c] += 1
            break
        else:
            break
    diff = [(own.get(g["id"], 0), g["id"]) for g in rows if own.get(g["id"], 0) != g["run_id"]]
    if diff:
        with db.tx() as x:
            x.executemany("UPDATE sender_accounts SET run_id=? WHERE id=?", diff)
        for g in rows:
            g["run_id"] = own.get(g["id"], 0)
    return own


async def _round(camps: List[Dict[str, Any]]) -> None:
    """Một nhịp: mỗi Gmail tới lượt thì gửi một thư của đợt đang giữ nó."""
    now, rows, jobs, by = time.time(), senders.live(), [], {c["id"]: c for c in camps}
    own = share(camps, rows)
    for g in rows:
        c = by.get(own.get(g["id"], 0))
        if not c or _next.get(g["id"], 0) > now:
            continue
        lg = _claim(c["id"], g["id"])
        if lg:
            _next[g["id"]] = now + 3600 / max(1, c["rate_per_hour"]) * random.uniform(0.85, 1.15)
            jobs.append((c, g, lg))
    if jobs:
        await asyncio.gather(*(_send_one(c, _tpl(c["template_id"]), g, lg) for c, g, lg in jobs))
    done = {c["id"] for c, _, _ in jobs}
    fresh = senders.live()
    for c in camps:
        _settle(c["id"], c["id"] in done, fresh)


def _settle(cid: int, sent: bool, rows: List[Dict[str, Any]]) -> None:
    """Sau mỗi nhịp: cập nhật số liệu, tự dừng nếu danh sách kém, báo xong hoặc báo đang chờ Gmail."""
    refresh_stats(cid)
    cur = get(cid)
    if cur["status"] != "running" or (cur["guard"] and sent and _guard(cid)):
        return
    if not cur["stats_pending"]:
        _finish(cid, "completed")
        return
    mine = [r for r in _mine(cur["sender_ids"], rows) if senders.usable(r)]
    note = "" if any(r["run_id"] == cid for r in mine) else "Đang chờ Gmail rảnh: các Gmail đang chạy đợt khác, xong việc là tự gửi tiếp." if mine else "Đang chờ Gmail: các tài khoản của đợt này đang lỗi, tạm dừng hoặc hết hạn mức hôm nay. Dùng được là tự gửi tiếp."
    if note != cur["note"]:
        db.ex("UPDATE campaigns SET note=? WHERE id=?", (note, cid))


def _inbox() -> None:
    from app.services.marketing import inbox

    inbox.due()


async def tick() -> None:
    schema.ensure()
    await asyncio.to_thread(senders.probe_due)
    await asyncio.to_thread(_inbox)
    camps = []
    for c in db.q("SELECT * FROM campaigns WHERE status='running' ORDER BY id"):
        try:
            if not _opens(c):
                _tpl(c["template_id"])  # mẫu hỏng thì chỉ đợt này đứng lại, các đợt khác vẫn gửi
                camps.append(c)
        except Exception as e:
            note = "Mẫu thư của đợt này không còn. Chọn mẫu khác hoặc dừng đợt."
            if c["note"] != note:
                db.ex("UPDATE campaigns SET note=? WHERE id=?", (note, c["id"]))
                db.audit("system", "marketing.tick", str(c["id"]), str(e)[:200])
    if camps:
        await _round(camps)
    else:
        db.ex("UPDATE sender_accounts SET run_id=0 WHERE run_id<>0")


async def loop() -> None:
    await asyncio.sleep(8)
    while True:
        try:
            await tick()
        except Exception:
            pass
        await asyncio.sleep(2)


def overview() -> Dict[str, Any]:
    schema.ensure()
    k = pool.counts()
    rows = senders.live()
    runs = db.q("SELECT * FROM campaigns ORDER BY (status IN ('running','paused')) DESC, id DESC LIMIT 200")
    fc = forecast(_running(), rows)
    return {
        **k,
        "accounts": sum(1 for r in rows if r["status"] != "stored"),
        "gmails": sum(1 for r in rows if senders.usable(r)),
        "today": sum(senders.left(r) for r in rows),
        "set": prefs(),
        "public": site.is_public(re.sub(r"^https?://", "", site.base())),
        "sent_today": db.one("SELECT COUNT(*) n FROM campaign_logs WHERE sent_at>=? AND status='sent'", (int(_midnight(time.time())),))["n"],
        "gm": senders.brief(rows),
        "runs": [_view(r, rows, fc) for r in runs],
    }
