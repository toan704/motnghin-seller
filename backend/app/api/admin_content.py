import urllib.parse

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

from app.api.deps import body, limit, me, need_admin, to_int
from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.services import content as ct
from app.services.catalog import catalog, sellable

router = APIRouter()


def _done(a, act: str, pid, info: str = "") -> None:
    db.audit(a["username"], act, str(pid), info)
    bus.publish("catalog")


@router.get("/api/products/{pid}/guides")
async def product_guides(pid: int, r: Request):
    u = me(r)
    p = next(iter(catalog(pid)), None)
    if not p or not (sellable(p) or (u and (u["role"] == "admin" or ct.bought(u["id"], pid)))):
        raise BizError(404, "Không tìm thấy sản phẩm")
    return {"ok": True, "guides": [ct.view(g, ct.can_open(g, u)) for g in ct.guides(pid)]}


@router.get("/api/guides/{gid}/file")
async def guide_file(gid: int, r: Request):
    g = ct.guide(gid)
    if not ct.can_open(g, me(r)):
        raise BizError(403, "Mua sản phẩm này để xem hướng dẫn", "need_buy")
    f = ct.GUIDE_DIR / (g["path"] or "-")
    if not g["path"] or not f.exists():
        raise BizError(404, "Tệp không còn")
    show = g["kind"] in ("image", "video") or g["mime"] == "application/pdf"
    cd = ("inline" if show and r.query_params.get("dl") != "1" else "attachment") + "; filename*=UTF-8''" + urllib.parse.quote(g["name"])
    h = {"Content-Disposition": cd, "X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=3600"}
    if g["mime"] != "application/pdf":
        h["Content-Security-Policy"] = "default-src 'none'; media-src 'self'; img-src 'self'; style-src 'unsafe-inline'; sandbox"
    return FileResponse(f, media_type=g["mime"], headers=h)


@router.get("/api/admin/products/{pid}/guides")
async def adm_guides(pid: int, r: Request):
    need_admin(r)
    return {"ok": True, "guides": [ct.view(g) for g in ct.guides(pid)], "max_mb": ct.MAX_MB}


def _add(pid: int, kind: str, title: str, **k) -> int:
    n = db.one("SELECT COUNT(*) n, COALESCE(MAX(sort),0) m FROM product_guides WHERE product_id=?", (pid,))
    if n["n"] >= 20:
        raise BizError(400, "Mỗi sản phẩm tối đa 20 hướng dẫn")
    return db.ex(
        "INSERT INTO product_guides(product_id, kind, title, body, url, name, path, mime, size, buyers, sort, created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (pid, kind, title, k.get("body", ""), k.get("url", ""), k.get("name", ""), k.get("path", ""), k.get("mime", ""), k.get("size", 0), int(k.get("buyers", 0)), n["m"] + 10, db.now()),
    )


def _need_product(pid: int) -> None:
    if not db.one("SELECT 1 x FROM products WHERE id=?", (pid,)):
        raise BizError(404, "Không tìm thấy sản phẩm")


@router.post("/api/admin/products/{pid}/guides")
async def adm_guide_add(pid: int, r: Request):
    """Thêm văn bản hoặc liên kết (video YouTube, trang tài liệu)."""
    a = need_admin(r)
    _need_product(pid)
    d = await body(r)
    url, txt = ct.clean_url(d.get("url")), str(d.get("body") or "").strip()[:20000]
    if not url and not txt:
        raise BizError(400, "Nhập nội dung hoặc liên kết")
    vid = any(h in url.lower() for h in ("youtube.com/", "youtu.be/", "vimeo.com/", "tiktok.com/"))
    kind = ("video" if vid else "link") if url else "text"
    gid = _add(pid, kind, str(d.get("title") or "").strip()[:120] or {"video": "Video hướng dẫn", "link": "Tài liệu", "text": "Hướng dẫn"}[kind], body=txt, url=url, buyers=bool(d.get("buyers")))
    _done(a, "guide.add", pid)
    return {"ok": True, "guide": ct.view(ct.guide(gid))}


@router.post("/api/admin/products/{pid}/guides/file")
async def adm_guide_file(pid: int, r: Request):
    a = need_admin(r)
    limit(r, "guidef", 40, 60)
    _need_product(pid)
    name = urllib.parse.unquote(r.headers.get("x-filename", "tep"))[:150].replace("/", "_").replace("\\", "_")
    ext = ct.ext_of(name)
    cap = ct.MAX_MB * 1024 * 1024
    if to_int(r.headers.get("content-length")) > cap:
        raise BizError(413, f"Tệp tối đa {ct.MAX_MB} MB")
    p, n, head = ct.new_path(ext), 0, b""
    try:
        with p.open("wb") as f:  # ghi dần ra đĩa, không giữ cả video trong bộ nhớ
            async for ch in r.stream():
                n += len(ch)
                if n > cap:
                    raise BizError(413, f"Tệp tối đa {ct.MAX_MB} MB")
                if len(head) < 512:
                    head += ch[: 512 - len(head)]
                f.write(ch)
        if n < 1 or not ct.looks_right(ext, head):
            raise BizError(400, "Tệp hỏng hoặc sai định dạng")
        gid = _add(pid, ct.kind_of(ext), name.rsplit(".", 1)[0][:120], name=name, path=p.name, mime=ct.MIME[ext], size=n)
    except BaseException:
        p.unlink(missing_ok=True)
        raise
    _done(a, "guide.add", pid, name)
    return {"ok": True, "guide": ct.view(ct.guide(gid))}


@router.put("/api/admin/products/{pid}/guides/order")
async def adm_guide_order(pid: int, r: Request):
    need_admin(r)
    ids = (await body(r)).get("ids")
    with db.tx() as c:
        for i, g in enumerate(ids if isinstance(ids, list) else []):
            c.execute("UPDATE product_guides SET sort=? WHERE id=? AND product_id=?", ((i + 1) * 10, to_int(g), pid))
    bus.publish("catalog")
    return {"ok": True}


@router.put("/api/admin/guides/{gid}")
async def adm_guide_put(gid: int, r: Request):
    a = need_admin(r)
    g, d = ct.guide(gid), await body(r)
    title = str(d.get("title", g["title"])).strip()[:120] or g["title"]
    txt = str(d.get("body", g["body"]) or "").strip()[:20000]
    url = ct.clean_url(d["url"]) if d.get("url") else g["url"]
    db.ex("UPDATE product_guides SET title=?, body=?, url=?, buyers=? WHERE id=?", (title, txt, url, int(bool(d.get("buyers", g["buyers"]))), gid))
    _done(a, "guide.edit", g["product_id"], title)
    return {"ok": True, "guide": ct.view(ct.guide(gid))}


@router.delete("/api/admin/guides/{gid}")
async def adm_guide_del(gid: int, r: Request):
    a = need_admin(r)
    g = ct.guide(gid)
    db.ex("DELETE FROM product_guides WHERE id=?", (gid,))
    ct.drop_file(g)
    _done(a, "guide.del", g["product_id"], g["title"])
    return {"ok": True}


@router.get("/api/admin/contacts")
async def adm_contacts(r: Request):
    need_admin(r)
    return {"ok": True, "items": ct.contacts(), "kinds": ct.CONTACT_KINDS, "help": ct.help_conf()}


@router.put("/api/admin/contacts")
async def adm_contacts_put(r: Request):
    a = need_admin(r)
    d = await body(r)
    if isinstance(d.get("help"), dict):
        ct.save_help(d["help"])
    out = ct.save_contacts(d["items"]) if "items" in d else ct.contacts()
    _done(a, "contacts.update", "shop", f"{len(out)} kênh")
    return {"ok": True, "items": out, "pub": ct.public_contacts(), "help": ct.help_conf()}


