from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, RedirectResponse

from app.api.deps import https_on
from app.core import config
from app.services import origin

router = APIRouter()


@router.get("/")
async def index():
    return FileResponse(config.STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})


@router.get("/g/{run}")
async def from_mail(run: str, r: Request):
    """Khách bấm trong thư: ghi nhớ đợt thư rồi mở web. Phần #shop/... trên địa chỉ trình duyệt tự giữ."""
    resp = RedirectResponse("/", status_code=302, headers={"Cache-Control": "no-store"})
    if run.isdigit() and len(run) < 10:
        resp.set_cookie(origin.COOKIE, run, max_age=origin.KEEP, httponly=True, samesite="lax", secure=https_on(r))
    return resp


@router.get("/manifest.json")
async def manifest():
    return FileResponse(config.STATIC_DIR / "manifest.json")
