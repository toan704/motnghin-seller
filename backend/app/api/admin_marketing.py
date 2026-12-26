"""Marketing: gửi thư cho kho email bằng Gmail. Bốn việc: gửi, kho email, mẫu thư, tài khoản Gmail."""

import asyncio
import html
import time
from typing import Any, Dict, List

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, Response

from app.api.deps import body, limit, need_admin, to_int
from app.core import database as db
from app.core import site
from app.core.errors import BizError
from app.services.marketing import dedup, design, importer, letter, lots, mailbox, oauth, pool, queue, render, schema, senders

router = APIRouter()
P = "/api/admin/marketing"
TABS = {"all": "1=1", **pool.STATES, "reply": pool.REPLY}
ORDER = {"reply": "(SELECT MAX(b.last_at) FROM box_threads b WHERE b.contact_id=c.id) DESC, c.id DESC", "sent": "c.last_sent_at DESC, c.id DESC", "bad": "c.updated_at DESC, c.id DESC", "all": "COALESCE(c.last_sent_at,0) DESC, c.id DESC"}


# ---------- gửi thư ----------


@router.get(P + "/overview")
async def mk_overview(r: Request):
    need_admin(r)
    return {"ok": True, **await asyncio.to_thread(queue.overview)}


@router.post(P + "/runs")
async def mk_start(r: Request):
    a = need_admin(r)
    return {"ok": True, "run": await asyncio.to_thread(queue.start, _pick(await body(r)), a["username"])}


@router.post(P + "/runs/check")
async def mk_check(r: Request):
    need_admin(r)
    return {"ok": True, **await asyncio.to_thread(queue.precheck, _pick(await body(r)))}


@router.put(P + "/settings")
async def mk_settings(r: Request):
    a = need_admin(r)
    return {"ok": True, "set": queue.save_prefs(await body(r), a["username"])}


@router.get(P + "/runs/{cid}")
async def mk_run(cid: int, r: Request):
    need_admin(r)
    q = r.query_params
    return {"ok": True, "run": queue.detail(cid), "by": queue.by_gmail(cid), **queue.logs(cid, q.get("status", ""), to_int(q.get("before"), 0), to_int(q.get("size"), 60))}


@router.put(P + "/runs/{cid}")
async def mk_run_put(cid: int, r: Request):
    a = need_admin(r)
    return {"ok": True, "run": queue.update(cid, await body(r), a["username"])}


@router.post(P + "/runs/{cid}/{act}")
async def mk_run_act(cid: int, act: str, r: Request):
    a = need_admin(r)
    fn = {"pause": queue.pause, "resume": queue.resume, "cancel": queue.cancel}.get(act)
    if not fn:
        raise BizError(404, "Không có thao tác này")
    return {"ok": True, "run": fn(cid, a["username"])}


# ---------- kho email ----------


def _where(tab: Any, q: Any, times: Any = "", lot: Any = ""):
    w, a = f"({TABS.get(str(tab or ''), '1=1')})", ()
    q = str(q or "").strip().lower()
    if q:
        w, a = w + " AND (c.email LIKE ? ESCAPE '!' OR c.name LIKE ? ESCAPE '!')", ("%" + q.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%",) * 2
    if str(times or "") in ("0", "1", "2", "3"):
        w += " AND " + pool.times_sql([int(times)])
    lw, la = lots.where(lot)
    return w + lw, (*a, *la)


def _pick(d: Dict[str, Any]) -> Dict[str, Any]:
    """Người nhận là các dòng đã tick trong kho, hoặc người nhận của một đợt cũ."""
    k = d.get("pick") if isinstance(d.get("pick"), dict) else None
    d["scope"] = None
    if k and k.get("run"):
        d["scope"] = ("c.id IN (SELECT contact_id FROM campaign_logs WHERE campaign_id=?)", (to_int(k["run"], 0),))
    elif k is not None:
        d["scope"] = _target(k)
    return d


def _target(d: Dict[str, Any]):
    """Các dòng đã chọn, hoặc mọi dòng đang lọc."""
    ids: List[int] = [int(i) for i in d.get("ids") or [] if str(i).isdigit()][:5000]
    if ids:
        return f"c.id IN ({','.join('?' * len(ids))})", tuple(ids)
    if d.get("all"):
        return _where(d.get("tab"), d.get("q"), d.get("times"), d.get("lot"))
    raise BizError(400, "Chưa chọn email nào")


SEE = (
    "SELECT c.id, c.email, COALESCE(NULLIF(c.name,''), (SELECT u.full_name FROM users u WHERE u.email=c.email AND u.email<>'' LIMIT 1), '') name, "
    "(SELECT u.picture FROM users u WHERE u.email=c.email AND u.email<>'' LIMIT 1) pic, (SELECT u.id FROM users u WHERE u.email=c.email AND u.email<>'' LIMIT 1) user, "
    "(SELECT COALESCE(SUM(b.got),0) FROM box_threads b WHERE b.contact_id=c.id) replies, (SELECT MAX(b.last_at) FROM box_threads b WHERE b.contact_id=c.id AND b.got>0) reply_at, "
    "(SELECT l.sender_account_id FROM campaign_logs l WHERE l.contact_id=c.id AND l.status='sent' ORDER BY l.id DESC LIMIT 1) sid, c.status, c.send_count, c.last_sent_at, c.created_at, c.locked_by_campaign_id IS NOT NULL locked, c.suppress_reason reason, "
    "EXISTS(SELECT 1 FROM campaign_logs l WHERE l.contact_id=c.id AND l.campaign_id=c.locked_by_campaign_id AND l.status='pending' AND l.sender_account_id IS NOT NULL AND l.not_before>?) sending, "
    "(SELECT COALESCE(NULLIF(k.tpl_name,''),k.name) FROM campaign_logs l JOIN campaigns k ON k.id=l.campaign_id WHERE l.contact_id=c.id AND l.status='sent' ORDER BY l.id DESC LIMIT 1) template, "
    "(SELECT l.error_message FROM campaign_logs l WHERE l.contact_id=c.id AND l.status='failed' ORDER BY l.id DESC LIMIT 1) error, "
    "(SELECT b.id FROM box_threads b WHERE b.contact_id=c.id AND b.got>0 AND b.trash=0 ORDER BY b.last_at DESC LIMIT 1) mail, "
    "(SELECT GROUP_CONCAT(o.name, ', ') FROM lot_contacts z JOIN email_lots o ON o.id=z.lot_id WHERE z.contact_id=c.id) lots FROM contacts c "
)


def _via(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Gmail đã gửi thư gần nhất cho từng người."""
    who = queue._names()
    for r in rows:
        r["via"] = who.get(r.pop("sid"), "")
    return rows


@router.get(P + "/contacts")
async def mk_contacts(r: Request):
    need_admin(r)
    schema.ensure()
    p = r.query_params
    tab = p.get("tab") if p.get("tab") in TABS else "all"
    w, a = _where(tab, p.get("q"), p.get("times"), p.get("lot"))
    off, size = max(0, to_int(p.get("offset"), 0)), min(400, max(10, to_int(p.get("size"), 80)))

    def load() -> Dict[str, Any]:
        o = ORDER.get(tab, "c.id DESC")
        rows = _via(db.q(f"{SEE} WHERE c.id IN (SELECT c.id FROM contacts c WHERE {w} ORDER BY {o} LIMIT ? OFFSET ?) ORDER BY {o}", (db.now(), *a, size, off)))
        return {"total": db.one(f"SELECT COUNT(*) n FROM contacts c WHERE {w}", a)["n"], "rows": rows, "counts": pool.counts(p.get("lot")), "lots": lots.rows()}

    return {"ok": True, **await asyncio.to_thread(load)}


def _file(raw: bytes, name: str, kind: str) -> Response:
    mt = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if kind == "xlsx" else "text/csv; charset=utf-8"
    return Response(raw, media_type=mt, headers={"Content-Disposition": f'attachment; filename="{name}.{kind}"', "Cache-Control": "no-store"})


STATE_VI = {"never": "Chưa gửi", "wait": "Đang chờ gửi", "sent": "Đã gửi", "bad": "Không gửi được"}


@router.get(P + "/contacts/export")
async def mk_contacts_export(r: Request):
    """Tải đúng danh sách đang lọc."""
    a = need_admin(r)
    p = r.query_params
    w, args = _where(p.get("tab"), p.get("q"), p.get("times"), p.get("lot"))
    kind = "xlsx" if p.get("kind") == "xlsx" else "csv"
    rows = _via(db.q(f"{SEE} WHERE {w} ORDER BY c.id", (db.now(), *args)))
    d = lambda t: time.strftime("%d/%m/%Y %H:%M", time.localtime(t)) if t else ""  # noqa: E731
    st = lambda x: "bad" if x["status"] in pool.SUPPRESSED else "wait" if x["locked"] else "sent" if x["send_count"] else "never"  # noqa: E731
    out = [["Email", "Tên", "Lô", "Tình trạng", "Số lần gửi", "Lần cuối", "Số phản hồi", "Mẫu gần nhất", "Gmail gửi", "Lý do lỗi"], *([x["email"], x["name"], x["lots"] or "", STATE_VI[st(x)], x["send_count"], d(x["last_sent_at"]), x["replies"], x["template"] or "", x["via"], x["reason"] or x["error"] or ""] for x in rows)]
    db.audit(a["username"], "marketing.contacts_export", "", str(len(rows)))
    return _file(await asyncio.to_thread(importer.dump, out, kind), "kho-email", kind)


@router.get(P + "/contacts/{cid}/history")
async def mk_contact_history(cid: int, r: Request):
    need_admin(r)
    u = db.one("SELECT u.id, u.username, u.created_at FROM users u JOIN contacts c ON c.email=u.email WHERE c.id=? AND u.email<>'' LIMIT 1", (cid,))
    if u:
        u |= db.one("SELECT COUNT(*) orders, COALESCE(SUM(total-refund),0) spent, COALESCE(MAX(created_at),0) last FROM orders WHERE user_id=? AND status<>'failed'", (u["id"],))
    return {"ok": True, "rows": queue.history(cid), "mails": queue.mails(cid), "user": u}


@router.post(P + "/contacts/import")
async def mk_import(r: Request):
    a = need_admin(r)
    out = await asyncio.to_thread(importer.run, await body(r), a["username"])
    db.audit(a["username"], "marketing.import", "", f"{out['new']} mới, {out['duplicates']} trùng, {out['invalid']} sai")
    return {"ok": True, **out}


@router.get(P + "/lots")
async def mk_lots(r: Request):
    need_admin(r)
    return {"ok": True, "lots": lots.rows()}


@router.put(P + "/lots/{lid}")
async def mk_lot_put(lid: int, r: Request):
    a = need_admin(r)
    lots.rename(lid, (await body(r)).get("name"))
    db.audit(a["username"], "marketing.lot_rename", str(lid))
    return {"ok": True, "lots": lots.rows()}


@router.delete(P + "/lots/{lid}")
async def mk_lot_del(lid: int, r: Request):
    a = need_admin(r)
    lots.remove(lid)
    db.audit(a["username"], "marketing.lot_del", str(lid))
    return {"ok": True, "lots": lots.rows()}


@router.post(P + "/contacts/lot")
async def mk_contacts_lot(r: Request):
    """Đánh dấu các email đã chọn vào một lô, hoặc gỡ chúng khỏi lô."""
    a = need_admin(r)
    d = await body(r)
    w, args = _target(d)
    off = to_int(d.get("off"), 0)
    lid = off or lots.get_or_make(d.get("name"))
    if not lid:
        raise BizError(400, "Nhập tên lô")
    if off:
        n = lots.run(f"DELETE FROM lot_contacts WHERE lot_id=? AND contact_id IN (SELECT c.id FROM contacts c WHERE {w})", (lid, *args))
    else:
        n = lots.run(f"INSERT OR IGNORE INTO lot_contacts(lot_id, contact_id) SELECT ?, c.id FROM contacts c WHERE {w}", (lid, *args))
    db.audit(a["username"], "marketing.lot_mark", str(lid), f"{'gỡ' if off else 'đánh dấu'} {n}")
    return {"ok": True, "n": n, "lot": lid}


@router.put(P + "/contacts/{cid}")
async def mk_contact_put(cid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    c = db.one("SELECT * FROM contacts WHERE id=?", (cid,))
    if not c:
        raise BizError(404, "Không tìm thấy email")
    if d.get("name") is not None:
        db.ex("UPDATE contacts SET name=?, updated_at=? WHERE id=?", (" ".join(str(d["name"]).split())[:80], db.now(), cid))
    em = dedup.norm(d["email"]) if d.get("email") is not None else c["email"]
    if not dedup.valid(em):
        raise BizError(400, "Địa chỉ email không đúng")
    if em == c["email"]:
        return {"ok": True}
    if c["locked_by_campaign_id"] or c["send_count"] or c["status"] == "unsubscribed":
        raise BizError(400, "Chỉ sửa được email chưa gửi")
    if db.one("SELECT 1 FROM contacts WHERE email=?", (em,)):
        raise BizError(409, "Email này đã có trong kho")
    db.ex("UPDATE contacts SET email=?, status='never_sent', suppress_reason='', updated_at=? WHERE id=?", (em, db.now(), cid))
    db.audit(a["username"], "marketing.contact_edit", em)
    return {"ok": True}


@router.post(P + "/contacts/delete")
async def mk_contacts_del(r: Request):
    """Xóa các dòng đã chọn, hoặc mọi dòng đang lọc. Người đã hủy nhận thì giữ lại, nếu xóa thì lần nhập sau sẽ gửi nhầm cho họ."""
    a = need_admin(r)
    d = await body(r)
    w, args = _target(d)
    n = db.one(f"SELECT COUNT(*) n FROM contacts c WHERE {w}", args)["n"]
    keep = db.one(f"SELECT COUNT(*) n FROM contacts c WHERE {w} AND (c.status='unsubscribed' OR c.locked_by_campaign_id IS NOT NULL)", args)["n"]
    db.ex(f"DELETE FROM contacts WHERE id IN (SELECT c.id FROM contacts c WHERE {w} AND c.status<>'unsubscribed' AND c.locked_by_campaign_id IS NULL)", args)
    db.audit(a["username"], "marketing.contacts_del", "", str(n - keep))
    return {"ok": True, "deleted": n - keep, "kept": keep}


# ---------- mẫu thư ----------


@router.get(P + "/templates")
async def mk_tpls(r: Request):
    need_admin(r)
    return {"ok": True, "items": render.templates(), "prices": letter.prices(), "alias": letter.alias(), "contacts": design.public_contacts(), "web": site.base(), "me": design.shop_name()}


@router.get(P + "/templates/products")
async def mk_tpl_products(r: Request):
    need_admin(r)
    return {"ok": True, "items": design.products()}


@router.get(P + "/templates/files/{fid}")
async def mk_tpl_file_see(fid: str, r: Request):
    """Xem lại tệp đính kèm trước khi gửi."""
    need_admin(r)
    p = letter.file_path(fid)
    return FileResponse(p, media_type="application/octet-stream", headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=3600"})


@router.post(P + "/templates/files")
async def mk_tpl_file(r: Request):
    """Cất một tệp đính kèm của mẫu thư, gửi kèm theo từng thư."""
    need_admin(r)
    limit(r, "mk_file", 60, 600)
    d = await body(r)
    return {"ok": True, "file": await asyncio.to_thread(letter.file_add, d.get("name"), d.get("data"))}


@router.post(P + "/templates")
async def mk_tpl_add(r: Request):
    need_admin(r)
    return {"ok": True, "item": render.save_template(await body(r))}


@router.post(P + "/templates/preview")
async def mk_tpl_prev(r: Request):
    need_admin(r)
    d = await body(r)
    m = render.render(render.compile_(str(d.get("subject") or ""), d.get("data"), bool(d.get("edit"))), render.values(None, "", {}))
    return {"ok": True, "subject": m["subject"], "html": m["html"], "data": design.clean(d.get("data")), "warn": design.review(m["subject"], design.clean(d.get("data")))}


@router.post(P + "/templates/test")
async def mk_tpl_test(r: Request):
    """Gửi thử nội dung đang soạn tới một địa chỉ, chưa cần lưu mẫu."""
    a = need_admin(r)
    limit(r, "mk_test", 20, 600)
    d = await body(r)
    to = dedup.norm(d.get("to"))
    if not dedup.valid(to):
        raise BizError(400, "Địa chỉ nhận thử không đúng")
    acc = to_int(d.get("acc"), 0)
    s = next((x for x in senders.all_rows() if x["id"] == acc and x["status"] != "stored"), None) if acc else next((x for x in senders.live() if senders.usable(x)), None)
    if not s:
        raise BizError(400, "Gmail này chưa có mật khẩu ứng dụng" if acc else "Chưa có tài khoản Gmail nào gửi được")
    if d.get("tid"):
        tpl = render.template(to_int(d.get("tid"), 0))
    else:
        t = render.check(d)
        tpl = render.compile_(t["subject"], t["data"])
    m = render.render(tpl, render.values(None, "", {}, s["from_name"]), 0)
    files = letter.attachments(m["files"])
    try:
        mid = await asyncio.to_thread(senders.smtp_send, s, to, m["subject"], m["html"], m["text"], "", *([files] if files else []))
    except senders.SendError as e:
        if e.kind == "auth":
            senders.mark_error(s["id"], e)
        elif e.kind == "spam":
            senders.spam(s["id"], e.msg)
        raise BizError(400, e.msg) from e
    db.ex("UPDATE sender_accounts SET sent_today=sent_today+1, quota_day=?, last_used_at=? WHERE id=?", (senders.today(), db.now(), s["id"]))
    name = (db.one("SELECT name FROM email_templates WHERE id=?", (to_int(d.get("tid"), 0),)) or {}).get("name", "")
    con = db.one("SELECT id, email, name FROM contacts WHERE email=?", (to,)) or {"id": 0, "email": to}
    try:  # thư đã đi rồi: ghi vào Hộp thư lỗi thì lần đọc mục Đã gửi sẽ bù
        await asyncio.to_thread(mailbox.log_sent, s, con, {"id": 0, "tpl_name": name, "name": "Gửi thử"}, m, mid, files, db.now())
    except Exception as e:
        db.audit("system", "mailbox.log_sent", to, str(e)[:160])
    db.audit(a["username"], "marketing.test", to)
    return {"ok": True}


@router.put(P + "/templates/{tid}")
async def mk_tpl_put(tid: int, r: Request):
    need_admin(r)
    return {"ok": True, "item": render.save_template(await body(r), tid)}


@router.delete(P + "/templates/{tid}")
async def mk_tpl_del(tid: int, r: Request):
    need_admin(r)
    render.delete_template(tid)
    return {"ok": True}


# ---------- tài khoản Gmail ----------


async def _check(ids: List[int]) -> List[Dict[str, Any]]:
    """Đăng nhập thử, tối đa 5 tài khoản một lúc."""
    gate = asyncio.Semaphore(5)

    async def one(i: int) -> Dict[str, Any]:
        async with gate:
            return {"id": i, **await asyncio.to_thread(senders.test, i)}

    return list(await asyncio.gather(*(one(i) for i in ids)))


@router.get(P + "/senders")
async def mk_senders(r: Request):
    need_admin(r)
    return {"ok": True, "items": senders.listing(), "google": oauth.config()["ready"]}


@router.post(P + "/senders/parse")
async def mk_sender_parse(r: Request):
    need_admin(r)
    d = await body(r)
    return {"ok": True, "rows": await asyncio.to_thread(lambda: senders.parse(importer.read_file(d) if d.get("filename") else d.get("text")))}


@router.get(P + "/senders/export")
async def mk_sender_export(r: Request):
    """Cả kho Gmail, có mật khẩu. Ghi Nhật ký ai tải, lúc nào."""
    a = need_admin(r)
    kind = "xlsx" if r.query_params.get("kind") == "xlsx" else "csv"
    raw = await asyncio.to_thread(senders.export, kind)
    db.audit(a["username"], "marketing.sender_export", "", kind)
    return _file(raw, "kho-gmail", kind)


@router.post(P + "/senders")
async def mk_sender_add(r: Request):
    """Cất một hay nhiều Gmail; Gmail nào có mật khẩu ứng dụng thì đăng nhập thử ngay."""
    a = need_admin(r)
    d = await body(r)
    out = await asyncio.to_thread(senders.add_rows, d.get("rows"), d.get("daily_quota"), str(d.get("from_name") or ""))
    db.audit(a["username"], "marketing.sender_add", "", f"{out['created']} mới, {out['updated']} cập nhật")
    out["checks"] = await _check(out.pop("ids"))
    return {"ok": True, **out}


@router.post(P + "/senders/bulk")
async def mk_sender_bulk(r: Request):
    a = need_admin(r)
    d = await body(r)
    act, ids = str(d.get("action") or ""), [int(i) for i in d.get("ids") or [] if str(i).isdigit()][:5000]
    n = await asyncio.to_thread(senders.bulk, ids, act, d)
    db.audit(a["username"], "marketing.sender_bulk", act, str(n))
    return {"ok": True, "changed": n}


@router.post(P + "/senders/check")
async def mk_sender_check(r: Request):
    need_admin(r)
    d = await body(r)
    ids = [int(i) for i in d.get("ids") or [] if str(i).isdigit()] or [x["id"] for x in senders.all_rows() if x["status"] != "stored"]
    return {"ok": True, "checks": await _check(ids[:500])}


@router.put(P + "/senders/{sid}")
async def mk_sender_put(sid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    if d.get("status"):
        v = senders.set_status(sid, str(d["status"]))
        return {"ok": True, "item": v}
    v = senders.save(d, sid)
    db.audit(a["username"], "marketing.sender", str(sid), v["email"])
    chk = (await _check([sid]))[0] if d.get("password") else None
    return {"ok": True, "item": senders.view(senders.get(sid)), "check": chk}


@router.delete(P + "/senders/{sid}")
async def mk_sender_del(sid: int, r: Request):
    a = need_admin(r)
    senders.remove(sid)
    db.audit(a["username"], "marketing.sender_del", str(sid))
    return {"ok": True}


@router.get(P + "/oauth/config")
async def mk_oauth_cfg(r: Request):
    need_admin(r)
    return {"ok": True, **oauth.config()}


@router.put(P + "/oauth/config")
async def mk_oauth_cfg_put(r: Request):
    a = need_admin(r)
    d = await body(r)
    c = oauth.save_config(d.get("client_id"), d.get("client_secret"))
    db.audit(a["username"], "marketing.oauth_cfg", "", c["client_id"][:20])
    return {"ok": True, **c}


@router.post(P + "/senders/oauth/start")
async def mk_oauth_start(r: Request):
    need_admin(r)
    d = await body(r)
    return {"ok": True, **oauth.start(d.get("label"), d.get("daily_quota"), d.get("from_name"), str(d.get("email") or ""))}


@router.get("/api/marketing/oauth/callback")
async def mk_oauth_cb(r: Request):
    """Google chuyển người dùng về đây. Trang kết quả tự đóng và báo cho cửa sổ Admin làm mới danh sách."""
    q = r.query_params
    msg, ok = "", False
    if q.get("error"):
        msg = "Bạn đã hủy hoặc Google từ chối"
    else:
        try:
            v = await asyncio.to_thread(oauth.finish, q.get("code", ""), q.get("state", ""))
            msg, ok = "Đã kết nối " + v["email"], True
        except BizError as e:
            msg = e.message
    esc = msg.replace("&", "&amp;").replace("<", "&lt;")
    html = (
        "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Kết nối Gmail</title>"
        "<body style='font:14px system-ui;display:grid;place-items:center;min-height:100vh;margin:0;color:#222'><div style='text-align:center;padding:24px'>"
        f"<p style='font-size:16px'>{esc}</p><p style='color:#777'>Bạn có thể đóng cửa sổ này.</p></div>"
        f"<script>try{{window.opener&&window.opener.postMessage({{mkOauth:{'true' if ok else 'false'}}},location.origin)}}catch(e){{}}"
        "setTimeout(function(){window.close()},ok?900:4000)</script>"
    ).replace("ok?900:4000", "900" if ok else "4000")
    return HTMLResponse(html)


# ---------- hủy nhận thư (công khai) ----------


_PAGE = (
    '<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Hủy nhận thư</title>'
    '<style>body{font:15px/1.6 -apple-system,Segoe UI,Roboto,Arial,sans-serif;color:#1c1c1e;background:#fff;display:grid;place-items:center;min-height:100vh;margin:0}'
    "main{max-width:420px;padding:24px;text-align:center}h1{font-size:18px;font-weight:500;margin:0 0 8px}p{color:#5f6368;margin:0 0 18px}"
    "button{height:36px;padding:0 18px;border:0;border-radius:10px;background:#f76707;color:#fff;font:inherit;cursor:pointer}</style></head><body><main>{}</main></body></html>"
)


def _page(h: str, code: int = 200) -> HTMLResponse:
    return HTMLResponse(_PAGE.replace("{}", h, 1), status_code=code)


def _contact_by_token(tok: str):
    schema.ensure()
    if len(tok) < 8:
        return None
    return db.one("SELECT id, email, status FROM contacts WHERE unsub_token=?", (tok,))


@router.get("/api/marketing/unsub/{tok}")
async def unsub_page(tok: str, r: Request):
    limit(r, "unsub", 60, 60)
    c = _contact_by_token(tok)
    if not c:
        return _page("<h1>Liên kết không còn hiệu lực</h1><p>Địa chỉ này không có trong danh sách nhận thư của chúng mình.</p>", 404)
    if c["status"] == "unsubscribed":
        return _page("<h1>Bạn đã hủy nhận thư</h1><p>Chúng mình sẽ không gửi thư quảng cáo tới địa chỉ này nữa.</p>")
    return _page(f'<h1>Hủy nhận thư?</h1><p>{html.escape(c["email"])} sẽ không nhận thêm thư quảng cáo từ chúng mình.</p><form method="post"><button type="submit">Xác nhận hủy nhận</button></form>')


@router.post("/api/marketing/unsub/{tok}")
async def unsub_do(tok: str, r: Request):
    limit(r, "unsub", 60, 60)
    c = _contact_by_token(tok)
    if not c:
        return _page("<h1>Liên kết không còn hiệu lực</h1>", 404)
    if c["status"] not in pool.SUPPRESSED:
        queue.suppress(c["id"], "unsubscribed", "Người nhận tự hủy nhận thư")
    return _page("<h1>Đã hủy nhận thư</h1><p>Chúng mình sẽ không gửi thư quảng cáo tới địa chỉ này nữa.</p>")
