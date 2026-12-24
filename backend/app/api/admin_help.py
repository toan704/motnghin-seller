"""Video hướng dẫn từng màn quản trị. Chỉ quản trị xem được; trình duyệt tua được nhờ FileResponse hỗ trợ Range."""
import json
import pathlib
import re

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

from app.api.deps import need_admin
from app.core.errors import BizError

router = APIRouter()
DIR = pathlib.Path(__file__).resolve().parents[1] / "help"


@router.get("/api/admin/help")
async def help_index(r: Request):
    need_admin(r)
    f = DIR / "index.json"
    return {"ok": True, "tabs": json.loads(f.read_text("utf-8")) if f.exists() else {}}


@router.get("/api/admin/help/{name}.mp4")
async def help_video(name: str, r: Request):
    need_admin(r)
    f = DIR / f"{name}.mp4"
    if not re.fullmatch(r"[a-z]{2,12}", name) or not f.exists():
        raise BizError(404, "Chưa có video cho mục này")
    return FileResponse(f, media_type="video/mp4", headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=86400"})
