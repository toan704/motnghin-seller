"""ContactPoolSelector: chọn email cho chiến dịch theo thời gian nghỉ (cooldown), loại trừ vĩnh viễn và khóa chống trùng chéo."""

import json
from typing import Any, Dict, List, Optional, Tuple

from app.core import database as db
from app.core.errors import BizError
from app.services.marketing import lots, schema

SUPPRESSED = ("unsubscribed", "bounced", "invalid")
_SUP = "(" + ",".join(f"'{s}'" for s in SUPPRESSED) + ")"
MODES = ("never_first", "oldest_first")


def settings() -> Dict[str, Any]:
    schema.ensure()
    r = db.one("SELECT cooldown_days, default_priority_mode, updated_at FROM marketing_settings WHERE id=1")
    return r or {"cooldown_days": 30, "default_priority_mode": "never_first", "updated_at": 0}


def save_settings(days: Any, mode: Any) -> Dict[str, Any]:
    try:
        d = int(days)
    except (TypeError, ValueError) as e:
        raise BizError(400, "Số ngày nghỉ phải là số") from e
    if not 0 <= d <= 3650:
        raise BizError(400, "Số ngày nghỉ từ 0 đến 3650")
    m = mode if mode in MODES else "never_first"
    schema.ensure()
    db.ex("UPDATE marketing_settings SET cooldown_days=?, default_priority_mode=?, updated_at=? WHERE id=1", (d, m, db.now()))
    return settings()


def _source(v: str) -> Tuple[str, tuple]:
    if v == "agent":
        return "c.source_type='agent_importer'", ()
    if v == "manual":
        return "c.source_type IN ('manual_csv','manual_text')", ()
    if v in ("agent_importer", "manual_csv", "manual_text", "opt_in"):
        return "c.source_type=?", (v,)
    return "", ()


def filter_sql(f: Optional[Dict[str, Any]]) -> Tuple[str, tuple]:
    """Bộ lọc nguồn gốc: tier, organization_id (hoặc 'unknown'), department, cohort, source."""
    f, w, a = f or {}, [], []
    if f.get("tier") not in (None, "", 0, "0"):
        w.append("c.organization_id IN (SELECT id FROM organizations WHERE tier=?)")
        a.append(int(f["tier"]))
    org = f.get("organization_id")
    if org == "unknown":
        w.append("c.organization_id IS NULL")
    elif org not in (None, "", 0, "0"):
        w.append("c.organization_id=?")
        a.append(int(org))
    for k in ("department", "cohort"):
        v = str(f.get(k) or "").strip()
        if v == "unknown":
            w.append(f"(c.{k} IS NULL OR c.{k}='')")
        elif v:
            w.append(f"c.{k}=?")
            a.append(v)
    s, sa = _source(str(f.get("source") or ""))
    if s:
        w.append(s)
        a.extend(sa)
    q = str(f.get("q") or "").strip().lower()
    if q:
        w.append("(c.email LIKE ? OR LOWER(COALESCE(c.department,'')) LIKE ? OR LOWER(COALESCE(c.cohort,'')) LIKE ?)")
        a.extend([f"%{q}%"] * 3)
    return (" AND " + " AND ".join(w)) if w else "", tuple(a)


NEVER = "c.send_count=0 AND c.last_sent_at IS NULL"


def eligible_sql(include_repeat: bool, cut: int) -> Tuple[str, tuple]:
    """Chưa gửi, hoặc (nếu bật) đã gửi và quá thời gian nghỉ. Luôn loại email đã loại trừ và đang bị khóa."""
    base = f"c.status NOT IN {_SUP} AND c.locked_by_campaign_id IS NULL"
    if include_repeat:
        return f"{base} AND (({NEVER}) OR (c.send_count>=1 AND COALESCE(c.last_sent_at,0)<=?))", (cut,)
    return f"{base} AND ({NEVER})", ()


def cooldown_days(override: Any = None) -> int:
    if override not in (None, ""):
        try:
            return max(0, int(override))
        except (TypeError, ValueError):
            pass
    return int(settings()["cooldown_days"])


def availability(filters: Optional[Dict[str, Any]] = None, include_repeat: bool = False, days: Any = None) -> Dict[str, int]:
    """Số email theo từng lý do. `available` là số thật sự lấy được cho chiến dịch."""
    schema.ensure()
    cd = cooldown_days(days)
    cut = db.now() - cd * 86400
    fs, fa = filter_sql(filters)
    r = db.one(
        f"""SELECT COUNT(*) total,
          SUM(CASE WHEN c.status IN {_SUP} THEN 1 ELSE 0 END) suppressed,
          SUM(CASE WHEN c.status NOT IN {_SUP} AND c.locked_by_campaign_id IS NOT NULL THEN 1 ELSE 0 END) locked,
          SUM(CASE WHEN c.status NOT IN {_SUP} AND c.locked_by_campaign_id IS NULL AND {NEVER} THEN 1 ELSE 0 END) never_ok,
          SUM(CASE WHEN c.status NOT IN {_SUP} AND c.locked_by_campaign_id IS NULL AND c.send_count>=1 AND COALESCE(c.last_sent_at,0)<=? THEN 1 ELSE 0 END) repeat_ok,
          SUM(CASE WHEN c.status NOT IN {_SUP} AND c.send_count>=1 AND COALESCE(c.last_sent_at,0)>? THEN 1 ELSE 0 END) cooling,
          SUM(CASE WHEN c.status NOT IN {_SUP} AND c.send_count>=1 THEN 1 ELSE 0 END) sent
        FROM contacts c WHERE 1=1{fs}""",
        (cut, cut, *fa),
    )
    v = {k: int(r[k] or 0) for k in ("total", "suppressed", "locked", "never_ok", "repeat_ok", "cooling", "sent")}
    v["available"] = v["never_ok"] + (v["repeat_ok"] if include_repeat else 0)
    v["cooldown_days"] = cd
    return v


def global_kpi() -> Dict[str, int]:
    a = availability(None, True)
    return {"never": a["never_ok"], "sent": a["sent"], "repeat": a["repeat_ok"], "ready": a["never_ok"] + a["repeat_ok"], "cooling": a["cooling"], "suppressed": a["suppressed"], "locked": a["locked"], "total": a["total"], "cooldown_days": a["cooldown_days"]}


def pick(c, campaign_id: int, n: int, filters: Optional[Dict[str, Any]], include_repeat: bool, days: Any = None, mode: Optional[str] = None) -> List[int]:
    """Chọn tối đa n email và khóa cho chiến dịch, trong giao dịch của người gọi (BEGIN IMMEDIATE nên hai chiến dịch không bốc trùng).

    Thứ tự: chưa từng gửi trước, rồi tới email nghỉ lâu nhất. Chế độ oldest_first đảo lại: email đã qua nghỉ lâu nhất trước, chưa gửi sau.
    """
    cut = db.now() - cooldown_days(days) * 86400
    es, ea = eligible_sql(include_repeat, cut)
    fs, fa = filter_sql(filters)
    mode = mode if mode in MODES else settings()["default_priority_mode"]
    order = f"CASE WHEN {NEVER} THEN 1 ELSE 0 END, COALESCE(c.last_sent_at,0), c.id" if mode == "oldest_first" else f"CASE WHEN {NEVER} THEN 0 ELSE 1 END, COALESCE(c.last_sent_at,0), c.id"
    ids = [r[0] for r in c.execute(f"SELECT c.id FROM contacts c WHERE {es}{fs} ORDER BY {order} LIMIT ?", (*ea, *fa, int(n))).fetchall()]
    for i in range(0, len(ids), 400):
        part = ids[i : i + 400]
        c.execute(f"UPDATE contacts SET locked_by_campaign_id=? WHERE id IN ({','.join('?' * len(part))}) AND locked_by_campaign_id IS NULL", (campaign_id, *part))
    return ids


def release(campaign_id: int) -> int:
    return db.ex("UPDATE contacts SET locked_by_campaign_id=NULL WHERE locked_by_campaign_id=?", (campaign_id,))


# ---------- trạng thái và số lần gửi ----------
# Mỗi email ở đúng một trạng thái; số lần gửi là con số riêng, không lẫn vào trạng thái.
STATES = {
    "never": f"c.status NOT IN {_SUP} AND c.locked_by_campaign_id IS NULL AND c.send_count=0",
    "wait": f"c.status NOT IN {_SUP} AND c.locked_by_campaign_id IS NOT NULL",
    "sent": f"c.status NOT IN {_SUP} AND c.locked_by_campaign_id IS NULL AND c.send_count>=1",
    "bad": f"c.status IN {_SUP}",
}


# Khách đã phản hồi: nối qua cuộc thư trong Hộp thư, không phải một trạng thái riêng nên không cộng vào tổng
REPLY = "c.id IN (SELECT contact_id FROM box_threads WHERE contact_id<>0 AND got>0 AND trash=0)"


def times_sql(times: List[int]) -> str:
    """0, 1, 2 là đúng số lần; 3 là từ 3 lần trở lên."""
    w = [f"c.send_count{'>=' if n == 3 else '='}{n}" for n in sorted({int(x) for x in times if str(x).isdigit() and 0 <= int(x) <= 3})]
    return "(" + " OR ".join(w or ["0"]) + ")"


def counts(lot: Any = "") -> Dict[str, Any]:
    """Số email theo tình trạng, của cả kho hoặc riêng một lô."""
    schema.ensure()
    lw, la = lots.where(lot)
    cols = ", ".join(f"COALESCE(SUM({w}),0) {k}" for k, w in STATES.items())
    r = db.one(f"SELECT COUNT(*) total, {cols} FROM contacts c WHERE 1=1{lw}", la)
    r["reply"] = db.one(f"SELECT COUNT(*) n FROM contacts c WHERE {REPLY}{lw}", la)["n"]
    free = f"c.status NOT IN {_SUP} AND c.locked_by_campaign_id IS NULL"
    r["times"] = dict.fromkeys(range(4), 0) | {min(x["k"], 3): x["n"] for x in db.q(f"SELECT MIN(c.send_count,3) k, COUNT(*) n FROM contacts c WHERE {free}{lw} GROUP BY 1", la)}
    return r


def scope_sql(o: Dict[str, Any]) -> Tuple[str, tuple]:
    """Người nhận của một đợt: danh sách vừa dán, các dòng đã tick, hoặc các lô đã chọn."""
    if o.get("emails") is not None:
        return " AND c.email IN (SELECT value FROM json_each(?))", (json.dumps(o["emails"]),)
    if o.get("scope"):
        return f" AND ({o['scope'][0]})", tuple(o["scope"][1])
    return lots.where(o.get("lots"))


def target_sql(o: Dict[str, Any]) -> Tuple[str, tuple]:
    """Điều kiện nhận thư của một lượt: đúng nhóm số lần gửi, đủ ngày nghỉ, chưa nhận chính mẫu này."""
    w = f"c.status NOT IN {_SUP} AND c.locked_by_campaign_id IS NULL AND {times_sql(o['times'])}"
    lw, la = scope_sql(o)
    w += lw
    a: List[Any] = [*la]
    if o["gap_days"]:
        w += " AND (c.send_count=0 OR COALESCE(c.last_sent_at,0)<=?)"
        a.append(db.now() - o["gap_days"] * 86400)
    if o["skip_same"]:
        w += " AND NOT (c.send_count>0 AND EXISTS (SELECT 1 FROM campaign_logs l JOIN campaigns k ON k.id=l.campaign_id WHERE l.contact_id=c.id AND l.status='sent' AND k.template_id=?))"
        a.append(o["template_id"])
    return w, tuple(a)


def target_count(o: Dict[str, Any]) -> Dict[str, int]:
    """Từ nhóm đã chọn, còn lại bao nhiêu sau mỗi bước lọc."""
    n = lambda x: db.one("SELECT COUNT(*) n FROM contacts c WHERE " + (q := target_sql(x))[0], q[1])["n"]  # noqa: E731
    grp = n({**o, "gap_days": 0, "skip_same": False})
    rest = n({**o, "skip_same": False}) if o["gap_days"] else grp
    ok = n(o) if o["skip_same"] else rest
    lw, la = scope_sql(o)
    x = db.one(f"SELECT COUNT(*) n, COALESCE(SUM(c.status IN {_SUP}),0) bad, COALESCE(SUM(c.status NOT IN {_SUP} AND c.locked_by_campaign_id IS NOT NULL),0) busy FROM contacts c WHERE 1=1{lw}", la)
    new = len(o["emails"]) - x["n"] if o.get("emails") is not None else 0  # chưa có trong kho thì chắc chắn gửi được
    return {"group": grp + new, "recent": grp - rest, "same": rest - ok, "ready": ok + new, "bad": x["bad"], "busy": x["busy"]}


def pick_for(c, campaign_id: int, o: Dict[str, Any], n: int) -> List[int]:
    """Chọn và khóa email cho lượt gửi trong giao dịch của người gọi. Ít lần gửi trước, rồi tới người lâu chưa nhận nhất."""
    w, a = target_sql(o)
    ids = [r[0] for r in c.execute(f"SELECT c.id FROM contacts c WHERE {w} ORDER BY c.send_count, COALESCE(c.last_sent_at,0), c.id LIMIT ?", (*a, n)).fetchall()]
    c.executemany("UPDATE contacts SET locked_by_campaign_id=? WHERE id=?", [(campaign_id, i) for i in ids])
    return ids
