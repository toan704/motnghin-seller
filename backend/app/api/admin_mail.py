import asyncio
import re
import secrets

from fastapi import APIRouter, Request

from app.api.deps import body, need_admin
from app.core import database as db
from app.core import site
from app.core.errors import BizError
from app.integrations import mailer
from app.services import mailtpl

router = APIRouter()


@router.post("/api/admin/mail/test")
async def adm_mail_test(r: Request):
    a = need_admin(r)
    d = await body(r)
    c = mailer.cfg()
    user = str(d.get("user") or c.get("user") or "").strip()
    pw = str(d.get("pass") or "")
    to = str(d.get("to") or user).strip()
    kind = str(d.get("kind") or "welcome")
    if kind not in mailtpl.KINDS:
        raise BizError(404, "Không có mẫu này")
    m = mailtpl.render(kind, mailtpl.SAMPLE, mailtpl.sample_rows(kind), d.get("tpl"), d.get("common"))
    ok, err = await mailer.send(to, m["subject"], m["html"], m["text"], user=user, pw=pw, from_name=str(d.get("from_name") or ""), images=m["images"])
    db.audit(a["username"], "mail.test", to, "ok" if ok else err)
    return {"ok": ok, "error": err, "to": to}


@router.get("/api/admin/mail/audience")
async def adm_mail_audience(r: Request):
    need_admin(r)
    kind = r.query_params.get("kind", "all")
    return {"ok": True, "count": len(mailer.audience_rows(kind)), "ready": mailer.ready()}


@router.post("/api/admin/mail/bulk")
async def adm_mail_bulk(r: Request):
    a = need_admin(r)
    d = await body(r)
    if not mailer.ready():
        raise BizError(400, "Chưa bật gửi thư. Nhập Gmail và mật khẩu ứng dụng trước")
    subject, text, kind = (
        str(d.get("subject", "")).strip()[:150],
        str(d.get("body", "")).strip()[:5000],
        str(d.get("kind", "all")),
    )
    if len(subject) < 3 or len(text) < 5:
        raise BizError(400, "Nhập tiêu đề và nội dung")
    if any(j["state"] == "running" for j in mailer.JOBS.values()):
        raise BizError(400, "Đang có đợt gửi chạy, chờ xong rồi gửi tiếp")
    jid = secrets.token_hex(4)
    mailer.JOBS[jid] = {"state": "queued", "total": 0, "sent": 0, "failed": 0, "err": ""}
    asyncio.get_running_loop().create_task(mailer.bulk(jid, kind, subject, text, a["username"]))
    return {"ok": True, "job": jid}


@router.get("/api/admin/mail/job/{jid}")
async def adm_mail_job(jid: str, r: Request):
    need_admin(r)
    j = mailer.JOBS.get(jid)
    if not j:
        raise BizError(404, "Không tìm thấy đợt gửi")
    return {"ok": True, **j}


@router.get("/api/admin/mail/tpl")
async def adm_mail_tpl(r: Request):
    """Danh sách mẫu thư, nội dung đang dùng và nội dung gốc."""
    need_admin(r)
    site.learn(r)
    c = mailer.cfg()
    ev = c.get("events") or {}
    saved = c.get("tpl") or {}
    return {
        "ok": True,
        "ready": mailer.ready(),
        "owner": c.get("owner") or c.get("user") or "",
        "common": mailtpl.common(),
        "common_d": mailtpl.COMMON,
        "contacts": len(mailtpl.contacts()),
        "site": site.status(),
        "shop": db.get_section("shop").get("name") or "",
        "items": [{"kind": k, "ev": v["ev"], "name": v["name"], "img": v["img"], "go": v["go"], "vars": v["vars"], "on": bool(ev.get(v["ev"])) if v["ev"] else True, "edited": bool(saved.get(k)), "t": mailtpl.get(k), "d": v["d"]} for k, v in mailtpl.KINDS.items()],
    }


@router.post("/api/admin/mail/tpl/preview")
async def adm_mail_tpl_preview(r: Request):
    need_admin(r)
    d = await body(r)
    kind = str(d.get("kind") or "")
    if kind not in mailtpl.KINDS:
        raise BizError(404, "Không có mẫu này")
    m = mailtpl.render(kind, mailtpl.SAMPLE, mailtpl.sample_rows(kind), d.get("tpl"), d.get("common"), preview=True)
    return {"ok": True, "subject": m["subject"], "html": m["html"]}


@router.put("/api/admin/mail/tpl")
async def adm_mail_tpl_put(r: Request):
    """Lưu một mẫu (tpl=null là về mặc định) hoặc phần dùng chung."""
    a = need_admin(r)
    d = await body(r)
    c = mailer.cfg()
    if "site" in d:
        raw = str(d["site"] or "").strip()
        url = site.clean(raw)
        if raw and not url:
            raise BizError(400, "Địa chỉ web chưa đúng, ví dụ https://tencuahang.vn")
        db.put_section("site", {**db.get_section("site"), "url": url})
        db.audit(a["username"], "settings.update", "site")
        return {"ok": True, "site": site.status()}
    if "common" in d:
        c["tpl_common"] = {**(c.get("tpl_common") or {}), **mailtpl.clean_common(d["common"])}
    kind = str(d.get("kind") or "")
    if kind:
        if kind not in mailtpl.KINDS:
            raise BizError(404, "Không có mẫu này")
        tpl = dict(c.get("tpl") or {})
        new = mailtpl.clean(d.get("tpl"))
        base = mailtpl.KINDS[kind]["d"]
        if d.get("tpl") is not None:
            if not new.get("subject", base["subject"]) or not new.get("title", base["title"]):
                raise BizError(400, "Nhập tiêu đề thư và tựa")
            bad = sorted({x for v in new.values() for x in re.findall(r"\{([a-z]+)\}", v)} - set(mailtpl.KINDS[kind]["vars"]))
            if bad:
                raise BizError(400, "Mẫu này không có biến {" + "}, {".join(bad) + "}")
        diff = {k: v for k, v in new.items() if v != base[k]}
        if diff:
            tpl[kind] = diff
        else:
            tpl.pop(kind, None)
        c["tpl"] = tpl
    db.put_section("mail", c)
    db.audit(a["username"], "mail.tpl", kind or "common")
    return {"ok": True}
