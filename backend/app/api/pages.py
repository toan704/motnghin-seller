from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.core import config

router = APIRouter()


@router.get("/")
async def index():
    return FileResponse(config.STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})


@router.get("/manifest.json")
async def manifest():
    return FileResponse(config.STATIC_DIR / "manifest.json")
