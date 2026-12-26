import asyncio
import json
import re
import time
from typing import Any, Dict

from fastapi import APIRouter, Request

from app.api.admin_products import part_stats
from app.api.deps import body, need_admin, to_int
from app.core import database as db
from app.core import security
from app.core.errors import BizError
from app.core.events import bus
from app.integrations import suppliers
from app.services import onlysrc, srcspec, supwallet
from app.services.analytics import part_rows, wallet_days
from app.services.catalog import catalog
from app.services.supplier_sync import LIVE, sync_supplier

router = APIRouter()


def _sup_view(s: Dict[str, Any], ps: Any = None, T: Any = None) -> Dict[str, Any]:
    s = dict(s)
    s["tags"] = srcspec.view(s["name"], s.get("tags"), srcspec.tests() if T is None else T)
    s["key_set"] = bool(s.pop("api_key", ""))
    c = db.one(
        "SELECT COUNT(*) n, SUM(present) live, SUM(CASE WHEN present=1 AND stock>0 THEN 1 ELSE 0 END) instock FROM supplier_items WHERE supplier_id=?",
        (s["id"],),
    )
    m = db.one(
        "SELECT COUNT(*) n FROM product_sources ps JOIN supplier_items si ON si.id=ps.item_id JOIN products p ON p.id=ps.product_id WHERE si.supplier_id=? AND p.status='active'",
        (s["id"],),
    )
    o = db.one(
        "SELECT COUNT(*) n, COALESCE(SUM(qty*unit_cost),0) spend FROM order_parts WHERE supplier_id=? AND status='ok' AND created_at>?",
        (s["id"], db.now() - 86400),
    )
    st = (part_stats("supplier_id") if ps is None else ps).get(s["id"], {})
    s.update(
        {
            "items": c["n"] or 0,
            "live": c["live"] or 0,
            "in_stock": c["instock"] or 0,
            "mapped": m["n"],
            "orders_24h": o["n"],
            "spend_24h": o["spend"],
            "sold": st.get("sold", 0),
            "rev": st.get("rev", 0),
            "cost_sum": st.get("cost_sum", 0),
            "profit": st.get("profit", 0),
            "sold30": st.get("sold30", 0),
            "rev30": st.get("rev30", 0),
        }
    )
    return s


def _key_free(kind: str, key: str, sid: int = 0) -> None:
    """Một khóa chỉ thuộc một nguồn: dán nhầm khóa của bot khác thì hai nguồn ra y hệt hàng nhau."""
    if not key:
        return
    for s in db.q("SELECT * FROM suppliers WHERE kind=? AND id<>? AND api_key<>''", (kind, sid)):
        if suppliers.make(s).api_key == key:
            raise BizError(400, f"Khóa này đang dùng cho nguồn {s['name']}. Mỗi bot có một khóa riêng, lấy khóa ở đúng bot cần thêm.")


@router.get("/api/admin/suppliers")
async def adm_suppliers(r: Request):
    need_admin(r)
    ps, T = part_stats("supplier_id"), srcspec.tests()
    return {
        "ok": True,
        "suppliers": [_sup_view(s, ps, T) for s in db.q("SELECT * FROM suppliers ORDER BY priority, id")],
        "kinds": suppliers.kinds(),
    }


@router.post("/api/admin/suppliers")
async def adm_supplier_create(r: Request):
    a = need_admin(r)
    d = await body(r)
    if d.get("kind") not in suppliers.KINDS:
        raise BizError(400, "Chọn loại nguồn hàng")
    _key_free(d["kind"], str(d.get("api_key") or "").strip())
    nm, more = srcspec.split(d.get("name") or suppliers.KINDS[d["kind"]].label)
    sid = db.ex(
        "INSERT INTO suppliers(name, kind, base_url, api_key, enabled, priority, poll_sec, warn_balance, key_set_at, created_at, contact, tags) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            nm[:40],
            d["kind"],
            str(d.get("base_url") or suppliers.KINDS[d["kind"]].default_url),
            security.seal(str(d.get("api_key") or "").strip()) if d.get("api_key") else "",
            1,
            to_int(d.get("priority"), 10),
            max(10, to_int(d.get("poll_sec"), 30)),
            to_int(d.get("warn_balance"), 1000000),
            db.now() if d.get("api_key") else 0,
            db.now(),
            str(d.get("contact") or getattr(suppliers.KINDS[d["kind"]], "default_contact", ""))[:200],
            json.dumps(srcspec.merge(d.get("tags"), more), ensure_ascii=False),
        ),
    )
    db.audit(a["username"], "supplier.create", str(sid), d["kind"])
    asyncio.create_task(sync_supplier(sid))
    return {"ok": True, "id": sid}


@router.put("/api/admin/suppliers/{sid}")
async def adm_supplier_put(sid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    was = (db.one("SELECT enabled FROM suppliers WHERE id=?", (sid,)) or {}).get("enabled")
    if (db.one("SELECT kind FROM suppliers WHERE id=?", (sid,)) or {}).get("kind") == "local" and set(d) != {"logo"}:
        raise BizError(400, "Kho riêng luôn bật, không cấu hình")
    if "name" in d:
        d["name"], more = srcspec.split(d["name"])
        d["name"] = d["name"][:40]
        if more:
            cur = json.loads((db.one("SELECT tags FROM suppliers WHERE id=?", (sid,)) or {}).get("tags") or "[]")
            d["tags"] = srcspec.merge(d["tags"] if "tags" in d else cur, more)
    sets, args = ([], [])
    for k, fn in {
        "name": str,
        "base_url": str,
        "enabled": int,
        "priority": int,
        "poll_sec": int,
        "warn_balance": int,
        "contact": lambda x: str(x).strip()[:200],
        "tags": lambda x: json.dumps(srcspec.clean(x), ensure_ascii=False),
        "logo": lambda x: str(x) if re.fullmatch(r"[a-z0-9-]{0,24}(:\d{1,2})?", str(x)) else "",
    }.items():
        if k in d:
            sets.append(f"{k}=?")
            args.append(fn(d[k]) if k != "poll_sec" else max(10, int(d[k])))
    if d.get("api_key"):
        _key_free((db.one("SELECT kind FROM suppliers WHERE id=?", (sid,)) or {}).get("kind") or "", str(d["api_key"]).strip(), sid)
        if not (db.one("SELECT api_key FROM suppliers WHERE id=?", (sid,)) or {}).get("api_key") and "enabled" not in d:
            sets.append("enabled=1")
        sets += ["api_key=?", "key_set_at=?", "status='new'", "last_error=''", "fail_count=0"]
        args += [security.seal(str(d["api_key"]).strip()), db.now()]
    if sets:
        db.ex(f"UPDATE suppliers SET {', '.join(sets)} WHERE id=?", tuple(args + [sid]))
    db.audit(
        a["username"],
        "supplier.update",
        str(sid),
        ",".join(("resume" if d[k] else "pause") if k == "enabled" else k for k in d if k != "api_key") + (",api_key" if d.get("api_key") else ""),
    )
    n = 0
    if "enabled" in d and int(d["enabled"]) != was:
        db.ex("UPDATE sup_incidents SET ended_at=? WHERE supplier_id=? AND ended_at=0", (db.now(), sid))
        if int(d["enabled"]):  # bật lại thì lấy hàng ngay, không chờ nhịp sau
            db.ex("UPDATE suppliers SET fail_count=0 WHERE id=?", (sid,))
            asyncio.create_task(sync_supplier(sid))
        n = sum(1 for p in catalog() if p["enabled"] and any(s["supplier_id"] == sid for s in p["sources"]) and (p["paused"] if not int(d["enabled"]) else sum(1 for s in p["sources"] if s["sup_enabled"] and s["supplier_id"] != sid) == 0))
    bus.publish("catalog")
    return {"ok": True, "n": n}


@router.get("/api/admin/suppliers/wallets")
async def adm_sup_wallets(r: Request):
    """Tiền đang nằm ở từng nguồn, nhiều nhất trước."""
    need_admin(r)
    week: Dict[int, int] = {}
    for x in part_rows(db.now() - 7 * 86400, None):
        week[x["supplier_id"]] = week.get(x["supplier_id"], 0) + int(x["cost"] or 0)
    wal, zero = supwallet.totals(), {"nap": 0, "dung": 0, "back": 0, "khac": 0, "n": 0, "open": 0, "top_at": 0}
    rows = db.q("SELECT id, name, kind, logo, enabled, status, balance FROM suppliers WHERE kind<>'local' ORDER BY enabled DESC, balance DESC, id")
    for s in rows:
        s["wal"] = wal.get(s["id"]) or zero
        s["days"] = round(s["balance"] * 7 / week[s["id"]], 1) if week.get(s["id"]) else None
    tot = sum(s["balance"] for s in rows if s["enabled"])
    return {"ok": True, "rows": rows, "days": wallet_days(tot)}


@router.get("/api/admin/suppliers/{sid}/wallet")
async def adm_sup_wallet(sid: int, r: Request):
    need_admin(r)
    q = r.query_params
    return {"ok": True, **supwallet.rows(sid, q.get("kind", ""), to_int(q.get("page"), 1))}


@router.post("/api/admin/suppliers/{sid}/wallet")
async def adm_sup_wallet_add(sid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    amt = to_int(d.get("amount"), 0)
    supwallet.note_topup(sid, amt, to_int(d.get("at"), 0), str(d.get("note") or ""))
    db.audit(a["username"], "supplier.topup", str(sid), str(amt))
    return {"ok": True}


@router.delete("/api/admin/suppliers/{sid}/wallet/{lid}")
async def adm_sup_wallet_del(sid: int, lid: int, r: Request):
    a = need_admin(r)
    supwallet.undo_topup(sid, lid)
    db.audit(a["username"], "supplier.topup_del", str(sid), str(lid))
    return {"ok": True}


@router.delete("/api/admin/suppliers/{sid}")
async def adm_supplier_del(sid: int, r: Request):
    a = need_admin(r)
    if (db.one("SELECT kind FROM suppliers WHERE id=?", (sid,)) or {}).get("kind") == "local":
        raise BizError(400, "Không xóa được Kho riêng")
    if db.one("SELECT 1 FROM order_parts WHERE supplier_id=?", (sid,)):
        db.ex("UPDATE suppliers SET enabled=0 WHERE id=?", (sid,))
        return {"ok": True, "archived": True}
    db.ex("DELETE FROM product_sources WHERE item_id IN (SELECT id FROM supplier_items WHERE supplier_id=?)", (sid,))
    db.ex("DELETE FROM supplier_items WHERE supplier_id=?", (sid,))
    db.ex("DELETE FROM suppliers WHERE id=?", (sid,))
    db.audit(a["username"], "supplier.delete", str(sid))
    bus.publish("catalog")
    return {"ok": True}


@router.get("/api/admin/suppliers/{sid}/only")
async def adm_supplier_only(sid: int, r: Request):
    need_admin(r)
    return {"ok": True, **onlysrc.plan(sid)}


@router.post("/api/admin/suppliers/{sid}/only")
async def adm_supplier_only_do(sid: int, r: Request):
    a = need_admin(r)
    return {"ok": True, **onlysrc.run(sid, a["username"])}


@router.post("/api/admin/live")
async def adm_live(r: Request):
    """Nhịp tim khi admin đang xem Sản phẩm/Nguồn: bật kéo nhanh (6 giây một lượt), trả phiên bản dữ liệu để giao diện chỉ tải lại khi có đổi."""
    need_admin(r)
    LIVE["until"] = time.time() + 25
    return {"ok": True, "ver": LIVE["ver"]}


@router.post("/api/admin/suppliers/{sid}/sync")
async def adm_supplier_sync(sid: int, r: Request):
    need_admin(r)
    return await sync_supplier(sid)


@router.get("/api/admin/suppliers/{sid}/items")
async def adm_supplier_items(sid: int, r: Request):
    need_admin(r)
    rows = db.q(
        "SELECT si.*, p.id AS product_id, p.name AS product_name, p.category AS cat, p.status AS product_status, p.enabled AS product_on FROM supplier_items si\n        LEFT JOIN product_sources ps ON ps.item_id=si.id LEFT JOIN products p ON p.id=ps.product_id WHERE si.supplier_id=? ORDER BY si.present DESC, si.title",
        (sid,),
    )
    return {"ok": True, "items": rows}


@router.get("/api/admin/items")
async def adm_items_all(r: Request):
    """Mọi mã hàng của mọi nguồn trong một danh sách (bảng giá đa nguồn, tra cứu)."""
    need_admin(r)
    rows = db.q(
        "SELECT si.id, si.supplier_id, si.code, si.title, si.cost, si.prev_cost, si.cost_pull, si.stock, si.prev_stock, si.stock_pull, si.present, si.use,\n"
        "p.id AS product_id, p.name AS product_name, p.category AS cat, p.enabled AS product_on, s.name AS sup_name, s.priority AS sup_pri, s.pull_seq AS pull_seq\n"
        "FROM supplier_items si JOIN suppliers s ON s.id=si.supplier_id\n"
        "LEFT JOIN product_sources ps ON ps.item_id=si.id LEFT JOIN products p ON p.id=ps.product_id WHERE si.present=1 ORDER BY si.title"
    )
    hist: dict = {}
    for r2 in db.q("SELECT item_id, old_cost, new_cost FROM cost_log ORDER BY id DESC LIMIT 6000"):
        h = hist.setdefault(r2["item_id"], [])
        if len(h) < 11:
            h.append((r2["old_cost"], r2["new_cost"]))
    for it in rows:
        h = hist.get(it["id"])
        it["spark"] = ([h[-1][0]] + [x[1] for x in reversed(h)]) if h else []
    return {"ok": True, "items": rows, "ver": LIVE["ver"]}


@router.get("/api/admin/ledger")
async def adm_ledger(r: Request, q: str = "", state: str = "", kind: str = "", page: int = 1, size: int = 40):
    """Sổ tài khoản: mọi tài khoản (nhập tay và lấy qua API) kèm nguồn, danh mục, vốn, người mua."""
    need_admin(r)
    rows: list = []
    for x in db.q(
        "SELECT ls.id, ls.line, ls.created_at, ls.origin, ls.cost AS lcost, ls.sold_ref, li.title, li.cost AS icost, p.name AS pname, p.category,\n"
        "o.code AS ocode, o.created_at AS sold_at, u.username AS cust\n"
        "FROM local_stock ls LEFT JOIN local_items li ON li.supplier_id=ls.supplier_id AND li.code=ls.code\n"
        "LEFT JOIN supplier_items si ON si.supplier_id=ls.supplier_id AND si.code=ls.code\n"
        "LEFT JOIN product_sources ps ON ps.item_id=si.id LEFT JOIN products p ON p.id=ps.product_id\n"
        "LEFT JOIN order_parts op ON op.ref=ls.sold_ref LEFT JOIN orders o ON o.id=op.order_id LEFT JOIN users u ON u.id=o.user_id\n"
        "ORDER BY ls.id DESC LIMIT 3000"
    ):
        rows.append(
            {
                "kind": "manual",
                "id": "m%d" % x["id"],
                "acct": x["line"],
                "product": x["pname"] or x["title"] or "",
                "cat": x["category"] or "",
                "src": x["origin"] or "Nhập tay",
                "cost": x["lcost"] or x["icost"] or 0,
                "in_at": x["created_at"],
                "sold": bool(x["sold_ref"]),
                "sold_at": x["sold_at"] or 0,
                "order": x["ocode"] or "",
                "cust": x["cust"] or "",
            }
        )
    for o in db.q(
        "SELECT o.id, o.code, o.product_name, o.accounts, o.created_at, u.username AS cust, p.category,\n"
        "(SELECT s.name FROM order_parts op JOIN suppliers s ON s.id=op.supplier_id WHERE op.order_id=o.id AND s.kind!='local' LIMIT 1) AS sup,\n"
        "(SELECT op.unit_cost FROM order_parts op JOIN suppliers s ON s.id=op.supplier_id WHERE op.order_id=o.id AND s.kind!='local' LIMIT 1) AS ucost\n"
        "FROM orders o JOIN users u ON u.id=o.user_id LEFT JOIN products p ON p.id=o.product_id WHERE o.accounts!='[]' ORDER BY o.id DESC LIMIT 600"
    ):
        if not o["sup"]:
            continue
        try:
            acc = json.loads(o["accounts"] or "[]")
        except ValueError:
            acc = []
        for i, line in enumerate(acc):
            rows.append(
                {
                    "kind": "api",
                    "id": "a%d_%d" % (o["id"], i),
                    "acct": str(line),
                    "product": o["product_name"],
                    "cat": o["category"] or "",
                    "src": o["sup"],
                    "cost": o["ucost"] or 0,
                    "in_at": o["created_at"],
                    "sold": True,
                    "sold_at": o["created_at"],
                    "order": o["code"],
                    "cust": o["cust"],
                }
            )
    n_api = sum(1 for x in rows if x["kind"] == "api")
    n_man = len(rows) - n_api
    if kind in ("api", "manual"):
        rows = [x for x in rows if x["kind"] == kind]
    n_all = len(rows)
    n_stock = sum(1 for x in rows if not x["sold"])
    if state == "stock":
        rows = [x for x in rows if not x["sold"]]
    elif state == "sold":
        rows = [x for x in rows if x["sold"]]
    k = q.strip().lower()
    if k:
        rows = [x for x in rows if k in " ".join((x["acct"], x["product"], x["src"], x["cust"], x["order"], x["cat"])).lower()]
    rows.sort(key=lambda x: (x["sold_at"] or x["in_at"]), reverse=True)
    size = max(10, min(200, size))
    page = max(1, page)
    return {"ok": True, "total": len(rows), "all": n_all, "stock": n_stock, "n_api": n_api, "n_manual": n_man, "rows": rows[(page - 1) * size : page * size]}


@router.get("/api/admin/changes")
async def adm_changes(r: Request, limit: int = 40):
    """Biến động giá nhập theo từng lượt kéo (mới nhất trước)."""
    need_admin(r)
    rows = db.q(
        "SELECT cl.id, cl.item_id, cl.supplier_id, cl.old_cost, cl.new_cost, cl.at, cl.pull, si.title, s.name AS sup_name\n"
        "FROM cost_log cl JOIN supplier_items si ON si.id=cl.item_id JOIN suppliers s ON s.id=cl.supplier_id ORDER BY cl.id DESC LIMIT ?",
        (max(1, min(200, limit)),),
    )
    return {"ok": True, "changes": rows}


@router.get("/api/admin/items/{iid}/history")
async def adm_item_history(iid: int, r: Request, limit: int = 100):
    """Lịch sử đổi giá nhập của một mã hàng ở một nguồn (mới nhất trước)."""
    need_admin(r)
    it = db.one("SELECT si.id, si.title, si.code, si.cost, s.name AS sup_name FROM supplier_items si JOIN suppliers s ON s.id=si.supplier_id WHERE si.id=?", (iid,))
    if not it:
        raise BizError(404, "Không tìm thấy mã hàng")
    rows = db.q(
        "SELECT id, old_cost, new_cost, at, pull FROM cost_log WHERE item_id=? ORDER BY id DESC LIMIT ?",
        (iid, max(1, min(300, limit))),
    )
    return {"ok": True, "item": it, "changes": rows}


@router.post("/api/admin/items/{iid}/map")
async def adm_item_map(iid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    pid = to_int(d.get("product_id"))
    if not db.one("SELECT 1 FROM products WHERE id=?", (pid,)):
        raise BizError(404, "Không tìm thấy sản phẩm")
    db.ex(
        "INSERT INTO product_sources(product_id, item_id) VALUES(?,?) ON CONFLICT(item_id) DO UPDATE SET product_id=excluded.product_id",
        (pid, iid),
    )
    db.ex("UPDATE supplier_items SET use=1 WHERE id=?", (iid,))
    db.audit(a["username"], "item.map", str(iid), str(pid))
    bus.publish("catalog")
    return {"ok": True}


def _item_use(iid: int, on: bool) -> None:
    """Lấy hoặc bỏ một mã hàng của nguồn hàng khỏi tab Sản phẩm. Không liên quan tới nút Hiện với khách."""
    it = db.one("SELECT si.*, s.priority sp, s.kind FROM supplier_items si JOIN suppliers s ON s.id=si.supplier_id WHERE si.id=?", (iid,))
    if not it:
        raise BizError(404, "Không tìm thấy mã hàng")
    if on:
        db.ex("UPDATE supplier_items SET use=1 WHERE id=?", (iid,))
        if not db.one("SELECT 1 FROM product_sources WHERE item_id=?", (iid,)):
            from app.services.supplier_sync import _auto_map

            with db.tx() as c:
                _auto_map(c, iid, {"priority": it["sp"]}, {"title": it["title"], "code": it["code"]})
        ps = db.one("SELECT p.id, p.status FROM product_sources ps JOIN products p ON p.id=ps.product_id WHERE ps.item_id=?", (iid,))
        if ps and ps["status"] == "archived":
            db.ex("UPDATE products SET status='review', enabled=0 WHERE id=?", (ps["id"],))
        return
    if it["kind"] == "local":
        raise BizError(400, "Kho riêng luôn được lấy")
    db.ex("UPDATE supplier_items SET use=0 WHERE id=?", (iid,))
    ps = db.one("SELECT product_id FROM product_sources WHERE item_id=?", (iid,))
    if not ps:
        return
    db.ex("DELETE FROM product_sources WHERE item_id=?", (iid,))
    pid = ps["product_id"]
    if db.one("SELECT 1 FROM product_sources WHERE product_id=?", (pid,)):
        return
    if db.one("SELECT 1 FROM orders WHERE product_id=?", (pid,)):
        db.ex("UPDATE products SET enabled=0, status='archived' WHERE id=?", (pid,))
    else:
        db.ex("DELETE FROM products WHERE id=?", (pid,))


@router.post("/api/admin/items/{iid}/use")
async def adm_item_use(iid: int, r: Request):
    a = need_admin(r)
    d = await body(r)
    _item_use(iid, bool(d.get("on")))
    db.audit(a["username"], "item.use", str(iid), "on" if d.get("on") else "off")
    bus.publish("catalog")
    return {"ok": True}


@router.post("/api/admin/suppliers/{sid}/items/use")
async def adm_items_use(sid: int, r: Request):
    """Bật hoặc tắt hàng loạt các mã hàng (ids) của một nguồn hàng."""
    a = need_admin(r)
    d = await body(r)
    ids = [to_int(x) for x in (d.get("ids") or [])][:2000]
    n = 0
    for iid in ids:
        if db.one("SELECT 1 FROM supplier_items WHERE id=? AND supplier_id=?", (iid, sid)):
            try:
                _item_use(iid, bool(d.get("on")))
                n += 1
            except BizError:
                pass
    db.audit(a["username"], "item.use.bulk", str(sid), f"{'on' if d.get('on') else 'off'} {n}")
    bus.publish("catalog")
    return {"ok": True, "n": n}


def _local_sup(sid: int) -> Dict[str, Any]:
    s = db.one("SELECT id, kind FROM suppliers WHERE id=?", (sid,))
    if not s or s["kind"] != "local":
        raise BizError(404, "Chỉ dùng cho nguồn hàng loại Kho tự nhập")
    return s


@router.get("/api/admin/suppliers/{sid}/local")
async def adm_local_list(sid: int, r: Request):
    need_admin(r)
    _local_sup(sid)
    rows = db.q(
        "SELECT i.code, i.title, i.cost, "
        "(SELECT COUNT(*) FROM local_stock s WHERE s.supplier_id=i.supplier_id AND s.code=i.code AND s.sold_ref IS NULL) remain, "
        "(SELECT COUNT(*) FROM local_stock s WHERE s.supplier_id=i.supplier_id AND s.code=i.code AND s.sold_ref IS NOT NULL) sold "
        "FROM local_items i WHERE i.supplier_id=? ORDER BY i.title",
        (sid,),
    )
    return {"ok": True, "items": rows}


@router.post("/api/admin/suppliers/{sid}/local")
async def adm_local_add(sid: int, r: Request):
    a = need_admin(r)
    _local_sup(sid)
    d = await body(r)
    title = str(d.get("title") or "").strip()[:120]
    code = "".join(ch for ch in str(d.get("code") or "").strip().lower() if ch.isalnum() or ch in "-_")[:40]
    cost = to_int(d.get("cost"), 0)
    if not title and not code:
        raise BizError(400, "Nhập tên sản phẩm")
    code = code or "l" + str(int(db.now()))[-8:]
    title = title or code
    if cost < 0:
        raise BizError(400, "Giá nhập không hợp lệ")
    lines = [x.strip() for x in str(d.get("lines") or "").splitlines() if x.strip()]
    if len(lines) > 5000:
        raise BizError(400, "Tối đa 5000 dòng mỗi lần")
    have = {x["line"] for x in db.q("SELECT line FROM local_stock WHERE supplier_id=? AND code=?", (sid, code))}
    new = [x[:500] for x in dict.fromkeys(lines) if x not in have]
    with db.tx() as c:
        c.execute(
            "INSERT INTO local_items(supplier_id, code, title, cost) VALUES(?,?,?,?) "
            "ON CONFLICT(supplier_id, code) DO UPDATE SET title=excluded.title, cost=excluded.cost",
            (sid, code, title, cost),
        )
        c.executemany(
            "INSERT INTO local_stock(supplier_id, code, line, created_at) VALUES(?,?,?,?)",
            [(sid, code, x, db.now()) for x in new],
        )
    db.audit(a["username"], "supplier.local_add", str(sid), f"{code}: +{len(new)}")
    await sync_supplier(sid)
    return {"ok": True, "code": code, "added": len(new), "skipped": len(lines) - len(new)}


@router.delete("/api/admin/suppliers/{sid}/local/{code}")
async def adm_local_del(sid: int, code: str, r: Request):
    a = need_admin(r)
    _local_sup(sid)
    db.ex("DELETE FROM local_stock WHERE supplier_id=? AND code=? AND sold_ref IS NULL", (sid, code))
    if not db.one("SELECT 1 FROM local_stock WHERE supplier_id=? AND code=?", (sid, code)):
        db.ex("DELETE FROM local_items WHERE supplier_id=? AND code=?", (sid, code))
    db.audit(a["username"], "supplier.local_del", str(sid), code)
    await sync_supplier(sid)
    return {"ok": True}
