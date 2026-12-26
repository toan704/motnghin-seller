import asyncio
import re
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import (
    account,
    admin_bank,
    admin_catalog,
    admin_content,
    admin_help,
    admin_domain,
    admin_mail,
    admin_mailbox,
    admin_marketing,
    admin_orders,
    admin_products,
    admin_reports,
    admin_settings,
    admin_room,
    admin_team,
    admin_suppliers,
    admin_system,
    admin_users,
    admin_zalo,
    notifs,
    orders,
    pages,
    partner,
    public,
    wallet,
    warranty,
    webhooks,
)
from app.core import config
from app.core import database as db
from app.core.errors import BizError
from app.jobs import scheduler, seed


@asynccontextmanager
async def _lifespan(_app):
    await _startup()
    yield
    from app.services.zalo.bridge import bridge

    bridge.stop()


app = FastAPI(title="motnghin", docs_url=None, redoc_url=None, openapi_url=None, lifespan=_lifespan)
app.add_middleware(GZipMiddleware, minimum_size=800)


@app.middleware("http")
async def _static_revalidate(request, call_next):
    resp = await call_next(request)
    if request.url.path.startswith("/static/") and request.url.path.endswith((".js", ".css", ".html")):
        resp.headers["Cache-Control"] = (
            "public, max-age=31536000, immutable" if "v=" in (request.url.query or "") else "no-cache"
        )
    return resp


_ver: dict = {"at": 0, "v": ""}


@app.get("/api/ver")
async def _web_ver():
    """Phiên bản giao diện đang chạy. Trang mở lâu trên điện thoại so với bản của mình, khác thì tự tải lại lúc rảnh tay."""
    p = config.STATIC_DIR / "index.html"
    m = p.stat().st_mtime_ns
    if m != _ver["at"]:
        x = re.search(r"devreload\.js\?v=(\w+)", p.read_text(encoding="utf-8"))
        _ver.update(at=m, v=x.group(1) if x else "")
    return JSONResponse({"ok": True, "v": _ver["v"]}, headers={"Cache-Control": "no-store"})


app.mount("/static", StaticFiles(directory=str(config.STATIC_DIR)), name="static")
app.mount("/uploads", StaticFiles(directory=str(config.UPLOAD_DIR)), name="uploads")


@app.exception_handler(BizError)
async def _biz(_: Request, e: BizError):
    return JSONResponse({"ok": False, "error": e.message, "code": e.code}, status_code=e.status)


async def _startup() -> None:
    db.init()
    seed.seed_admin()
    if config.DEMO_MODE:
        await seed.seed_demo()
    from app.services import commercial

    commercial.ensure_local()
    commercial.ensure_presets()
    from app.services.orders import adopt_wait

    adopt_wait()
    db.ex("UPDATE order_parts SET status='unknown' WHERE status='pending'")  # tắt máy giữa lúc mua: hỏi lại cùng mã, không mua mới
    from app.services.catalog import tidy_products

    tidy_products()
    from app.services import starter

    starter.ensure()
    from app.services import team

    team.adopt_admins()
    from app.services import supwallet

    supwallet.backfill()
    scheduler.start()
    from app.services.marketing import mailbox

    app.state.mailbox = asyncio.create_task(mailbox.loop())
    from app.services.zalo import hub

    hub.boot()
    from app.services.room import hub as room

    room.boot()


for module in (
    pages,
    public,
    account,
    orders,
    notifs,
    wallet,
    webhooks,
    warranty,
    admin_reports,
    admin_room,
    admin_team,
    admin_system,
    admin_domain,
    admin_mail,
    admin_mailbox,
    admin_marketing,
    admin_orders,
    admin_products,
    admin_catalog,
    admin_content,
    admin_help,
    admin_suppliers,
    admin_users,
    admin_zalo,
    admin_bank,
    admin_settings,
    partner,
):
    app.include_router(module.router)
