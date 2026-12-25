import asyncio
import os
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


@app.get("/api/dev/ver")
async def _dev_ver(request: Request):
    """Chỉ dùng khi chạy trên máy cá nhân: số phiên bản của giao diện để trang tự tải lại."""
    if (request.client.host if request.client else "") not in ("127.0.0.1", "::1", "localhost"):
        return {"ok": False}
    m = max(
        (
            f.stat().st_mtime_ns
            for f in config.STATIC_DIR.rglob("*")
            if f.is_file() and f.suffix in (".js", ".css", ".html")
        ),
        default=0,
    )
    return {"ok": True, "v": m}


app.mount("/static", StaticFiles(directory=str(config.STATIC_DIR)), name="static")
app.mount("/uploads", StaticFiles(directory=str(config.UPLOAD_DIR)), name="uploads")


@app.exception_handler(BizError)
async def _biz(_: Request, e: BizError):
    return JSONResponse({"ok": False, "error": e.message, "code": e.code}, status_code=e.status)


async def _trial() -> None:
    """Dữ liệu thử nạp ở luồng riêng sau khi web đã mở; vướng lượt khởi động trước còn giữ cơ sở dữ liệu thì thử lại."""
    from app.jobs import trial_big, trial_data

    for job in (trial_data.once, trial_data.tidy, trial_big.once):
        for k in range(4):
            try:
                await asyncio.to_thread(job)
                break
            except Exception as e:  # dữ liệu thử lỗi không được cản web chạy
                if k == 3:
                    db.audit("system", "trial.fail", "", f"{job.__module__}: {e}"[:200])
                await asyncio.sleep(3)


def _is_dev_box() -> bool:
    """Máy cá nhân: mở bằng start_web.bat, hoặc chạy trên Windows với địa chỉ web còn để localhost. Máy chủ thật không bao giờ tự có dữ liệu thử."""
    if config.DEMO_MODE:
        return False
    return os.environ.get("DEV_RELOAD") == "1" or (os.name == "nt" and "//localhost" in config.PUBLIC_URL)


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
    starter.mails()
    from app.services import team

    team.adopt_admins()
    if _is_dev_box():
        app.state.trial = asyncio.create_task(_trial())  # giữ tham chiếu để tác vụ không bị thu gom giữa chừng
    from app.services import supwallet

    supwallet.backfill()
    scheduler.start()
    from app.services.marketing import mailbox

    app.state.mailbox = asyncio.create_task(mailbox.loop())
    from app.services.zalo import hub

    hub.boot()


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
