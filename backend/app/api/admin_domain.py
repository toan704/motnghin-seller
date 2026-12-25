from fastapi import APIRouter, Request

from app.api.deps import body, need_admin
from app.core import database as db
from app.core import site
from app.core.events import bus
from app.services import domain

router = APIRouter()


@router.get("/api/site/mark")
def site_mark():
    return {"mark": domain.MARK}


@router.get("/api/admin/domain")
def domain_get(r: Request):
    need_admin(r)
    site.learn(r)
    return domain.view()


@router.put("/api/admin/domain")
async def domain_put(r: Request):
    a = need_admin(r)
    v = domain.save((await body(r)).get("url"))
    db.audit(a["username"], "settings.update", "site", v["site"]["now"])
    bus.publish("catalog")
    return v


@router.post("/api/admin/domain/check")
async def domain_check(r: Request):
    need_admin(r)
    return await domain.check()
