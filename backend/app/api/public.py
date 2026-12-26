import asyncio
import time
from typing import Any, Dict

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.api.deps import COOKIE_BACK, body, limit, me, to_int
from app.core import config, site
from app.core import database as db
from app.core.events import bus
from app.services.catalog import can_see, catalog, listed, public_product
from app.services.content import guide_marks, help_conf, public_contacts

router = APIRouter()


def google_client_id() -> str:
    return (db.get_section("google").get("client_id") or config.GOOGLE_CLIENT_ID or "").strip()


def _promo_public(s):
    pm = s.get("promo") or {}
    if not pm.get("on") or (pm.get("ends_at") and int(pm["ends_at"]) <= db.now()):
        return {"on": False}
    return {
        "on": True,
        "title": str(pm.get("title", ""))[:80],
        "text": str(pm.get("text", ""))[:200],
        "badge": str(pm.get("badge", ""))[:20],
        "pct": float(pm.get("pct") or 0),
        "cat": str(pm.get("cat", "")),
        "ends_at": int(pm.get("ends_at") or 0),
        "tone": str(pm.get("tone", "green")),
    }


def _acct_public(s):
    a = s.get("acct") or {}
    return {
        "sep": a.get("sep") if a.get("sep") in ("auto", "|", ":", "-", "space") else "auto",
        "c1": str(a.get("c1") or "Tài khoản")[:30],
        "c2": str(a.get("c2") or "Mật khẩu")[:30],
        "link": bool(a.get("link", True)),
    }


def _splash_public(s):
    p = s.get("splash") or {}
    fx = p.get("effect") if p.get("effect") in ("pop", "fade", "rise", "zoom", "pulse", "spin") else "pop"
    return {
        "on": bool(p.get("on", True)),
        "ms": max(300, min(8000, int(p.get("ms") or 2000))),
        "effect": fx,
        "boot": bool(p.get("boot", True)),
        "login": bool(p.get("login", False)),
        "admin": bool(p.get("admin", False)),
    }


@router.get("/api/public/config")
async def public_config():
    s = db.get_settings()
    w = s["wallet"]
    from app.services.catalog import brand_list

    s["shop"]["categories"] = brand_list(True)
    return {
        "shop": {
            k: s["shop"][k]
            for k in (
                "name",
                "slogan",
                "notice_on",
                "notice_title",
                "notice_body",
                "maintenance",
                "categories",
                "faq",
                "about",
                "company",
                "tax_id",
                "email",
                "address",
                "hours",
                "view",
                "group",
                "help_steps",
                "glass_on",
                "glass",
                "hero_on",
                "hero_title",
                "hero_sub",
                "hero_perks",
                "hero_btn",
                "hero_help",
                "platforms",
                "policy",
            )
        },
        "contacts": public_contacts(),
        "help": help_conf(),
        "api": bool(s["agent"].get("api_on")),
        "wallet": {
            "expire_sec": int(s["bank"].get("expire_sec") or 900),
            "min_topup": w["min_topup"],
            "max_topup": w["max_topup"],
            "tiers": w["tiers"],
            "bonus_default": w["bonus_default"],
        },
        "splash": _splash_public(s),
        "stk": s.get("stk") or {},
        "acct": _acct_public(s),
        "promo": _promo_public(s),
        "public_url": site.base(),
        "demo": config.DEMO_MODE,
        "google": google_client_id(),
        "ops": {
            "wait": bool(s["ops"].get("wait_on")),
            "notif": {
                "popup": bool(s["ops"].get("notif_popup", True)),
                "sound": bool(s["ops"].get("notif_sound", True)),
                "volume": to_int(s["ops"].get("notif_volume"), 60),
                "pop": {k: bool(v) for k, v in (s["ops"].get("pop_events") or {}).items()},
            },
        },
        "v": bus.version,
    }


_PROD_CACHE: Dict[str, Any] = {"t": 0.0, "v": -1, "items": []}


@router.get("/api/products")
async def products(r: Request):
    # Nhieu khach cung tai lai khi catalog doi: gop vao mot lan tinh trong 1 giay (tranh thundering herd)
    now = time.monotonic()
    if _PROD_CACHE["v"] != bus.version or now - _PROD_CACHE["t"] > 1.0:
        gm = guide_marks()
        _PROD_CACHE.update(t=now, v=bus.version, items=[{**public_product(p), "guides": gm.get(p["id"], [])} for p in catalog() if listed(p)])
    u = me(r)
    return {"ok": True, "products": [p for p in _PROD_CACHE["items"] if can_see(p, None if u and u.get("role") == "admin" else u)], "v": bus.version}


@router.get("/api/stream")
async def stream(r: Request):
    u = me(r)
    who = u["id"] if u and not r.cookies.get(COOKIE_BACK) else 0  # quản trị đang đăng nhập thay thì không tính là khách online

    def seen(on: bool) -> None:
        if who and (on or not any(s.user_id == who for s in bus.subs)):
            db.ex("UPDATE users SET last_seen=? WHERE id=?", (db.now(), who))
            bus.publish("seen", {"id": who, "on": on}, admin_only=True)

    async def gen():
        sub = bus.add(u["id"] if u else None, bool(u and u["role"] == "admin"), bool(u and u.get("zalo")))
        try:
            seen(True)
            yield "retry: 3000\n\n"
            while True:
                if await r.is_disconnected():
                    break
                try:
                    msg = await asyncio.wait_for(sub.q.get(), timeout=20)
                    yield f"data: {msg}\n\n"
                except TimeoutError:
                    yield ": ping\n\n"
        finally:
            bus.remove(sub)
            seen(False)

    return StreamingResponse(
        gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


@router.post("/api/client-error")
async def client_error(r: Request):
    limit(r, "cerr", 10, 60)
    d = await body(r)
    msg = str(d.get("msg", ""))[:200]
    if msg:
        db.audit("client", "js.error", str(d.get("where", ""))[:80], msg)
    return {"ok": True}
