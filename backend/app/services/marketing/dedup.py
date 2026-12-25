"""DeduplicationService: chuẩn hóa email, tách email từ văn bản, nạp vào kho mà không lưu trùng."""

import re
from typing import Any, Dict, Iterable, List, Optional

from app.core import database as db
from app.integrations.mailer import EMAIL_RE
from app.services.marketing import schema

EMAIL_FIND = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]{1,190}\.[A-Za-z]{2,}")
_OBF = [(re.compile(r"\s*[\[(]\s*at\s*[\])]\s*", re.I), "@"), (re.compile(r"\s*[\[(]\s*dot\s*[\])]\s*", re.I), ".")]
SOURCES = ("agent_importer", "manual_csv", "manual_text", "opt_in")
CHUNK = 400


def norm(email: Any) -> str:
    e = str(email or "").strip().strip("<>\"'`;,. \t\r\n").lower()
    return e


def valid(email: str) -> bool:
    return bool(email) and len(email) <= 254 and bool(EMAIL_RE.match(email))


def deobfuscate(text: str) -> str:
    for rx, rep in _OBF:
        text = rx.sub(rep, text or "")
    return text or ""


def extract_emails(text: str) -> List[str]:
    """Mọi email trong văn bản, theo thứ tự xuất hiện, không lặp. Hiểu dạng `ten [at] truong [dot] edu`."""
    seen, out = set(), []
    for m in EMAIL_FIND.finditer(deobfuscate(text)):
        e = norm(m.group(0))
        if e and e not in seen:
            seen.add(e)
            out.append(e)
    return out


def _clean(v: Any) -> Optional[str]:
    s = re.sub(r"\s+", " ", str(v or "")).strip()
    return s[:120] or None


def prepare(rows: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """Chuẩn hóa từng dòng. Trả về {rows: dòng hợp lệ không lặp trong file, invalid, dup_in_file, total}."""
    idx: Dict[str, Dict[str, Any]] = {}
    out, bad, dup, total = [], 0, 0, 0
    for r in rows:
        total += 1
        e = norm(r.get("email"))
        if not valid(e):
            bad += 1
            continue
        row = {"email": e, "name": (_clean(r.get("name")) or "")[:80], "organization_id": r.get("organization_id") or None, "department": _clean(r.get("department")), "cohort": _clean(r.get("cohort"))}
        if e in idx:  # lặp trong file: giữ một dòng nhưng gom nhãn nguồn từ các dòng lặp
            dup += 1
            for k in ("name", "organization_id", "department", "cohort"):
                idx[e][k] = idx[e][k] or row[k]
            continue
        idx[e] = row
        out.append(row)
    return {"rows": out, "invalid": bad, "dup_in_file": dup, "total": total}


def existing(emails: List[str]) -> Dict[str, Dict[str, Any]]:
    schema.ensure()
    found: Dict[str, Dict[str, Any]] = {}
    for i in range(0, len(emails), CHUNK):
        part = emails[i : i + CHUNK]
        q = ",".join("?" * len(part))
        for r in db.q(f"SELECT id, email, name, organization_id, department, cohort FROM contacts WHERE email IN ({q})", tuple(part)):
            found[r["email"]] = r
    return found


def classify(rows: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """Xem trước, không ghi: bao nhiêu dòng mới, trùng, sai định dạng, và bao nhiêu dòng trùng có thể bổ sung nguồn."""
    p = prepare(rows)
    ex = existing([r["email"] for r in p["rows"]])
    new = [r for r in p["rows"] if r["email"] not in ex]
    enrich = 0
    for r in p["rows"]:
        o = ex.get(r["email"])
        if o and _fills(o, r):
            enrich += 1
    return {
        "total": p["total"],
        "new": len(new),
        "duplicates": p["dup_in_file"] + (len(p["rows"]) - len(new)),
        "invalid": p["invalid"],
        "enrichable": enrich,
    }


def _fills(old: Dict[str, Any], new: Dict[str, Any]) -> Dict[str, Any]:
    """Các trường bản cũ còn trống mà bản mới có."""
    out = {}
    for k in ("organization_id", "department", "cohort"):
        if not old.get(k) and new.get(k):
            out[k] = new[k]
    return out


def import_rows(
    rows: Iterable[Dict[str, Any]],
    *,
    source_type: str,
    source_name: str = "",
    organization_id: Optional[int] = None,
    department: Optional[str] = None,
    cohort: Optional[str] = None,
    enrich: bool = False,
    actor: str = "",
    lot_id: int = 0,
) -> Dict[str, Any]:
    """Nạp vào kho trong một giao dịch. Giá trị mặc định (trường, khoa, khóa) chỉ điền chỗ dòng không tự có."""
    schema.ensure()
    if source_type not in SOURCES:
        source_type = "manual_text"
    base = {"organization_id": organization_id or None, "department": department, "cohort": cohort}
    fixed = [{**r, **{k: r.get(k) or v for k, v in base.items()}} for r in rows]
    p = prepare(fixed)
    ex = existing([r["email"] for r in p["rows"]])
    t = db.now()
    new = [r for r in p["rows"] if r["email"] not in ex]
    upd = []
    if enrich:
        for r in p["rows"]:
            o = ex.get(r["email"])
            f = _fills(o, r) if o else {}
            if f:
                upd.append((o["id"], f))
    with db.tx() as c:
        c.executemany(
            "INSERT OR IGNORE INTO contacts(email, name, organization_id, department, cohort, source_type, source_detail, tags, status, send_count, unsub_token, created_at, updated_at) "
            "VALUES(?,?,?,?,?,?,?,'[]','never_sent',0,?,?,?)",
            [(r["email"], r["name"], r["organization_id"], r["department"], r["cohort"], source_type, source_name[:200], schema.new_token(), t, t) for r in new],
        )
        c.executemany("UPDATE contacts SET name=? WHERE id=? AND name=''", [(r["name"], ex[r["email"]]["id"]) for r in p["rows"] if r["name"] and r["email"] in ex])
        for cid, f in upd:
            sets = ", ".join(f"{k}=?" for k in f)
            c.execute(f"UPDATE contacts SET {sets}, updated_at=? WHERE id=?", (*f.values(), t, cid))
        if lot_id:  # cả email đã có sẵn trong kho cũng thuộc lô này
            every = [r["email"] for r in p["rows"]]
            for i in range(0, len(every), CHUNK):
                part = every[i : i + CHUNK]
                c.execute(f"INSERT OR IGNORE INTO lot_contacts(lot_id, contact_id) SELECT ?, id FROM contacts WHERE email IN ({','.join('?' * len(part))})", (lot_id, *part))
        dup = p["dup_in_file"] + (len(p["rows"]) - len(new))
        lid = c.execute(
            "INSERT INTO import_logs(source_type, source_name, total_rows, valid_new, metadata_updated, duplicates_skipped, invalid_format, actor, created_at) VALUES(?,?,?,?,?,?,?,?,?)",
            (source_type, source_name[:200], p["total"], len(new), len(upd), dup, p["invalid"], actor, t),
        ).lastrowid
    return {"log_id": lid, "total": p["total"], "new": len(new), "metadata_updated": len(upd), "duplicates": dup, "invalid": p["invalid"], "existed": len(p["rows"]) - len(new), "lot": lot_id}
