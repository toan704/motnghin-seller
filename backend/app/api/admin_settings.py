import re
from typing import Any, Dict

from fastapi import APIRouter, Request

from app.api.deps import body, need_admin, to_int
from app.core import site
from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.integrations import mailer
from app.integrations.payments import payment_client
from app.services import pricing
from app.services.orders import BANK_BINS

router = APIRouter()


@router.get("/api/admin/bank-qr")
def bank_qr_sample(r: Request, bin: str = "970422", stk: str = "", amount: int = 100000, info: str = "K7M2QX9P4T"):
    need_admin(r)
    return {"ok": True, "qr": payment_client.build_qr(bin, stk or "0", amount, info) if stk else ""}


@router.get("/api/admin/settings")
async def adm_settings(r: Request):
    need_admin(r)
    site.learn(r)
    s = db.get_settings()
    from app.services.catalog import brand_list

    s["shop"]["categories"] = brand_list()
    for sec, keys in db.SECRET_FIELDS.items():
        for k in keys:
            s[sec][k + "_set"] = bool(s[sec].get(k))
            if not (sec == "bank" and k in ("vcb_pass", "webhook_token")):
                s[sec][k] = ""
    return {"ok": True, "settings": s, "public_url": site.base(), "banks": list(BANK_BINS.keys())}


def _num(v: Any, lo: float, hi: float, dflt: float, integer: bool = True) -> Any:
    try:
        x = float(v)
        if x != x or x in (float("inf"), float("-inf")):
            raise ValueError
    except (TypeError, ValueError):
        x = float(dflt)
    x = max(lo, min(hi, x))
    return int(round(x)) if integer else round(x, 2)


def _clean_section(sec: str, new: Dict[str, Any]) -> None:
    D = db.DEFAULT_SETTINGS.get(sec, {})

    def st(k, n):
        return new.__setitem__(k, str(new.get(k) or "").strip()[:n])

    if sec == "wallet":
        new["min_topup"] = _num(new.get("min_topup"), 1000, 1000000000, D["min_topup"])
        new["max_topup"] = max(new["min_topup"], _num(new.get("max_topup"), 1000, 10000000000, D["max_topup"]))
        new["bonus_default"] = _num(new.get("bonus_default"), 0, 100, 0, False)
        new["cust_mid"] = _num(new.get("cust_mid"), 0, 10000000000, D["cust_mid"])
        new["cust_big"] = max(new["cust_mid"], _num(new.get("cust_big"), 0, 10000000000, D["cust_big"]))
        tiers, seen = ([], set())
        for t in (new.get("tiers") if isinstance(new.get("tiers"), list) else [])[:12]:
            if not isinstance(t, dict):
                continue
            fr = _num(t.get("from"), 0, 10000000000, 0)
            if fr and fr not in seen:
                seen.add(fr)
                tiers.append({"from": fr, "pct": _num(t.get("pct"), 0, 100, 0, False)})
        new["tiers"] = sorted(tiers, key=lambda t: t["from"])
    elif sec == "pricing":
        new["retail_pct"] = _num(new.get("retail_pct"), 0, 1000, D["retail_pct"], False)
        new["agent_pct"] = _num(new.get("agent_pct"), 0, 1000, D["agent_pct"], False)
        new["mode"] = new.get("mode") if new.get("mode") in ("up", "down", "nearest", "nine") else "up"
        new["step"] = _num(new.get("step"), 1, 10000000, D["step"])
        for k_ in ("min_profit", "agent_min_profit"):
            new[k_] = _num(new.get(k_), 0, 1000000000, D[k_])
        new["routing"] = new.get("routing") if new.get("routing") in ("priority", "cheapest", "trusted") else "priority"
        new["on_cost_up"] = (
            new.get("on_cost_up") if new.get("on_cost_up") in ("auto", "review", "keep", "hide") else "auto"
        )
        base = pricing.base_rule(new)
        new["base_kind"], new["base_tiers"], new["base_add"] = base["kind"], base["tiers"], base["add"]
        new["rules"] = [pricing.clean_rule(x) for x in (new.get("rules") if isinstance(new.get("rules"), list) else [])[:40] if isinstance(x, dict) and x.get("id")]
        cats = new.get("cats") if isinstance(new.get("cats"), dict) else {}
        new["cats"] = {
            str(k)[:60]: _num(v, 0, 1000, 0, False)
            for k, v in list(cats.items())[:40]
            if isinstance(v, (int, float)) and (not isinstance(v, bool))
        }
    elif sec == "agent":
        new["api_on"] = bool(new.get("api_on"))
        new["auto_approve"] = bool(new.get("auto_approve"))
        for k_, hi in (("rate_per_min", 6000), ("order_per_min", 600), ("max_qty", 10000)):
            new[k_] = _num(new.get(k_), 1, hi, D[k_])
    elif sec == "promo":
        new["on"] = bool(new.get("on"))
        for k_, n_ in (("title", 80), ("text", 200), ("badge", 20), ("cat", 60)):
            st(k_, n_)
        new["pct"] = _num(new.get("pct"), 0, 100, 0, False)
        new["ends_at"] = _num(new.get("ends_at"), 0, 4102444800, 0)
        new["tone"] = new.get("tone") if new.get("tone") in ("green", "coral", "blue", "violet") else "green"
    elif sec == "acct":
        new["sep"] = new.get("sep") if new.get("sep") in ("auto", "|", ":", "-", "space") else "auto"
        for k_ in ("c1", "c2"):
            new[k_] = (str(new.get(k_) or "").strip()[:30]) or D[k_]
        new["link"] = bool(new.get("link"))
    elif sec == "splash":
        for k_ in ("on", "boot", "login", "admin"):
            new[k_] = bool(new.get(k_))
        new["ms"] = _num(new.get("ms"), 300, 10000, D["ms"])
        new["effect"] = str(new.get("effect") or "pop")[:20]
    elif sec == "bank":
        for k_, n_ in (
            ("bank", 60),
            ("account", 40),
            ("owner", 80),
            ("webhook_token", 120),
            ("vcb_login", 80),
            ("vcb_pass", 120),
            ("vcb_device", 80),
            ("omo_key", 200),
        ):
            st(k_, n_)
        new["expire_sec"] = _num(new.get("expire_sec"), 60, 86400, D["expire_sec"])
    elif sec == "google":
        st("client_id", 200)
    elif sec == "shop":
        for k_, n_ in (
            ("name", 40),
            ("slogan", 120),
            ("zalo", 120),
            ("telegram", 120),
            ("phone", 30),
            ("notice_title", 80),
            ("notice_body", 400),
        ):
            if k_ in new:
                st(k_, n_)
        new["view"] = "list" if new.get("view") == "list" else "card"
        pl = new.get("platforms") if isinstance(new.get("platforms"), dict) else {}
        out = {}
        for k_, v_ in list(pl.items())[:60]:
            k_ = str(k_)[:40]
            if not re.fullmatch(r"[a-z0-9-]+", k_) or not isinstance(v_, dict):
                continue
            n_ = str(v_.get("n") or "").strip()[:30]
            i_ = str(v_.get("icon") or "").strip()[:40]
            i_ = i_ if re.fullmatch(r"[a-z0-9-]*|/uploads/[a-f0-9]{16}\.(png|jpg|webp)", i_) else ""
            if n_ or i_:
                out[k_] = {"n": n_, "icon": i_}
        new["platforms"] = out
        for k_ in ("notice_on", "maintenance"):
            new[k_] = bool(new.get(k_))
        cats = new.get("categories")
        if isinstance(cats, list):
            new["categories"] = [c for c in dict.fromkeys(str(x).strip()[:40] for x in cats[:30]) if c]


@router.put("/api/admin/settings")
async def adm_settings_put(r: Request):
    a = need_admin(r)
    d = await body(r)
    cur = db.get_settings()
    changed = []
    for sec, val in d.items():
        if sec not in db.DEFAULT_SETTINGS or not isinstance(val, dict):
            continue
        new = {**cur[sec], **{k: v for k, v in val.items() if not k.endswith("_set")}}
        if sec == "site":
            domain.save(val.get("url"))
            changed.append(sec)
            continue
        if sec == "shop":
            for k_, n_ in (
                ("about", 600),
                ("company", 120),
                ("tax_id", 30),
                ("email", 120),
                ("address", 240),
                ("hours", 80),
            ):
                if k_ in new:
                    new[k_] = str(new[k_] or "").strip()[:n_]
            new["group"] = str(new.get("group") or "").strip()[:300]
            hs = new.get("help_steps")
            new["help_steps"] = [str(x).strip()[:200] for x in (hs if isinstance(hs, list) else [])[:5] if str(x).strip()]
            new["hero_on"] = bool(new.get("hero_on", True))
            new["glass_on"] = bool(new.get("glass_on", False))
            try:
                new["glass"] = max(0, min(100, int(new.get("glass", 60))))
            except (TypeError, ValueError):
                new["glass"] = 60
            for k_, n_ in (("hero_title", 80), ("hero_sub", 240), ("hero_btn", 30), ("hero_help", 30)):
                if k_ in new:
                    new[k_] = str(new[k_] or "").strip()[:n_]
            hp = new.get("hero_perks")
            new["hero_perks"] = [str(x).strip()[:60] for x in (hp if isinstance(hp, list) else [])[:5] if str(x).strip()]
            po = new.get("policy") if isinstance(new.get("policy"), dict) else {}
            new["policy"] = {
                k_: str(po.get(k_, "") or "").strip()[:4000] for k_ in ("warranty", "refund", "terms", "privacy")
            }
            fq = new.get("faq")
            new["faq"] = [
                {"q": str(x.get("q", "")).strip()[:120], "a": str(x.get("a", "")).strip()[:400]}
                for x in (fq if isinstance(fq, list) else [])[:12]
                if isinstance(x, dict) and str(x.get("q", "")).strip()
            ]
        if sec == "stk":
            import re as _re

            new = {
                k_: {
                    "text": str(v_.get("text") or "").strip()[:28],
                    "img": str(v_.get("img") or "") if _re.fullmatch(r"/uploads/[a-f0-9]{16}\.(png|jpg|webp)", str(v_.get("img") or "")) else "",
                }
                for k_, v_ in val.items()
                if k_ in ("open", "ok", "rp", "rf", "pt", "rej", "off", "lv", "wow", "lol", "thx", "wt", "sry", "cry") and isinstance(v_, dict)
            }
        _clean_section(sec, new)
        if sec == "risk":
            lim = {
                "min_margin": (1, 90),
                "days": (7, 365),
                "prod_rate": (1, 100),
                "prod_min": (1, 100),
                "sup_rate": (1, 100),
                "sup_min": (1, 100),
                "user_claims": (1, 50),
                "user_rate": (1, 100),
                "cost_alert_pct": (1, 90),
                "cost_fast_n": (2, 20),
                "cost_fast_hours": (1, 168),
                "cost_drop_pct": (5, 90),
                "src_jump": (5, 200),
                "src_fail": (1, 100),
                "src_min": (5, 200),
            }
            for k_, (lo, hi) in lim.items():
                new[k_] = max(lo, min(hi, to_int(new.get(k_), db.DEFAULT_SETTINGS["risk"][k_])))
            new["auto_hide"] = bool(new.get("auto_hide"))
            new["auto_user"] = bool(new.get("auto_user"))
            new["cost_watch"] = bool(new.get("cost_watch", True))
            new["src_act"] = new.get("src_act") if new.get("src_act") in ("warn", "skip") else "warn"
        if sec == "ops":
            new["show"] = new.get("show") if new.get("show") in ("wallet", "exact") else "wallet"
            new["short"] = new.get("short") if new.get("short") in ("wait", "reject") else "wait"
            new["hold_min"] = max(15, min(1440, to_int(new.get("hold_min"), 120)))
            for k_ in ("short_msg", "refund_msg"):
                new[k_] = str(new.get(k_) or "").strip()[:200] or db.DEFAULT_SETTINGS["ops"][k_]
            new["wait_on"] = bool(new.get("wait_on"))
            new["notif_popup"] = bool(new.get("notif_popup", True))
            for k_ in ("web_events", "pop_events"):
                src = new.get(k_) if isinstance(new.get(k_), dict) else {}
                new[k_] = {e: bool(src.get(e, db.DEFAULT_SETTINGS["ops"][k_][e])) for e in db.WEB_EVENTS}
            new["notif_sound"] = bool(new.get("notif_sound", True))
            new["team_before"] = max(5, min(1440, to_int(new.get("team_before"), 30)))
            new["notif_volume"] = max(0, min(100, to_int(new.get("notif_volume"), 60)))
            for k_ in ("own_tg", "own_mail", "own_to", "wait_mail"):
                new.pop(k_, None)
        if sec == "mail":
            new["tpl"], new["tpl_common"] = cur[sec].get("tpl") or {}, cur[sec].get("tpl_common") or {}  # mẫu thư lưu riêng ở /mail/tpl
            ow = str(new.get("owner") or "").strip()[:120]
            new["owner"] = ow if not ow or mailer.EMAIL_RE.match(ow) else cur[sec].get("owner", "")
            for k_ in ("events", "owner_events"):
                base = db.DEFAULT_SETTINGS["mail"][k_]
                src = new.get(k_) if isinstance(new.get(k_), dict) else {}
                new[k_] = {e: bool(src.get(e, base[e])) for e in base}
        if sec == "telegram":
            base = db.DEFAULT_SETTINGS["telegram"]["events"]
            src = new.get("events") if isinstance(new.get("events"), dict) else {}
            new["events"] = {e: bool(src.get(e, base[e])) for e in base}
        for k in db.SECRET_FIELDS.get(sec, []):
            if not val.get(k):
                new[k] = cur[sec].get(k, "")
        db.put_section(sec, new)
        changed.append(sec)
    db.audit(a["username"], "settings.update", ",".join(changed))
    bus.publish("catalog")
    return {"ok": True}


@router.post("/api/admin/test/{what}")
async def adm_test(what: str, r: Request):
    need_admin(r)
    s = db.get_settings()
    if what == "telegram":
        tg = s["telegram"]
        res = await payment_client.send_telegram_message(
            tg["token"], tg["chat_id"], f"<b>{s['shop']['name']}</b>\nKết nối Telegram thành công"
        )
        return {"ok": bool(res.get("ok")), "error": res.get("description") or res.get("error", "")}
    if what == "vcb":
        try:
            from app.integrations.payments import vcb_client
        except Exception as e:
            return {"ok": False, "error": f"Thiếu thư viện cho Auto Bank VCB: {e}"}
        b = s["bank"]
        from app.jobs.scheduler import _poll_lock

        async with _poll_lock:  # không đăng nhập chen ngang lượt đang đọc giao dịch
            return await vcb_client.test_vcb_login(b["vcb_login"], b["vcb_pass"], b["account"], b["omo_key"], device_id=b["vcb_device"])
    raise BizError(404, "Không hỗ trợ")
