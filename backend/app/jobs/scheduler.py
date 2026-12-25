import asyncio
import time
from typing import Dict

from app.core import database as db
from app.integrations import suppliers
from app.services.catalog import catalog
from app.services.notify import notify
from app.services.orders import reconcile_pending
from app.services.supplier_sync import live_on, sync_supplier
from app.services.wallet import expire_topups, on_payment

_out: set = set()
_out_t = 0.0
_out_ready = False


def _stock_watch() -> None:
    global _out, _out_t, _out_ready
    if time.time() - _out_t < 30:
        return
    _out_t = time.time()
    cur = {p["id"]: p for p in catalog() if int(p.get("stock") or 0) <= 0}
    if _out_ready:
        for pid in set(cur) - _out:
            notify("stock", f"<b>Hết hàng</b>\n{cur[pid].get('name', pid)}", cooldown=3600)
    _out, _out_ready = (set(cur), True)


async def sync_loop() -> None:
    running: Dict[int, asyncio.Task] = {}
    while True:
        try:
            _stock_watch()
            rows = db.q("SELECT id, kind, poll_sec, last_sync, enabled, fail_count FROM suppliers WHERE enabled=1")
            for s in rows:
                fails = 1 + min(5, int(s["fail_count"] or 0))
                wait = (6 if live_on() else int(s["poll_sec"])) * fails
                rpm = getattr(suppliers.KINDS.get(s["kind"]), "host_rpm", 0)
                if rpm:  # nhiều khóa chung một tên miền thì chia đều lượt gọi, mỗi lượt hai lệnh, chừa một phần ba cho mua hàng
                    wait = max(wait, -(-2 * 60 * sum(1 for x in rows if x["kind"] == s["kind"]) * 3 // (2 * rpm)))
                t = running.get(s["id"])
                if (t is None or t.done()) and db.now() - int(s["last_sync"] or 0) >= wait:
                    running[s["id"]] = asyncio.create_task(sync_supplier(s["id"]))
        except Exception:
            pass
        await asyncio.sleep(3)


async def jobs_loop() -> None:
    while True:
        try:
            expire_topups()
            await reconcile_pending()
        except Exception:
            pass
        await asyncio.sleep(15)


BANK_ERR: Dict[str, str] = {"msg": ""}
_poll_lock = asyncio.Lock()


async def bank_poll_loop() -> None:
    while True:
        try:
            b = db.get_section("bank")
            bn = str(b.get("bank") or "").lower()
            if b.get("vcb_login") and b.get("vcb_pass") and b.get("account") and ("vietcombank" in bn or bn == "vcb"):
                try:
                    from app.integrations.payments import vcb_client
                except Exception as e:
                    BANK_ERR["msg"] = f"Thiếu thư viện cho Auto Bank VCB: {e}. Cài: pip install cryptography pillow ddddocr"
                    notify("bank", f"<b>Auto Bank VCB không chạy</b>\n{BANK_ERR['msg'][:200]}", cooldown=1800)
                else:
                    BANK_ERR["msg"] = ""

                    def _err(m: str) -> None:
                        BANK_ERR["msg"] = m
                        notify("bank", f"<b>Lỗi kết nối Auto Bank VCB</b>\n{m[:200]}", cooldown=1800)

                    async with _poll_lock:
                        await vcb_client.poll_vcb_once(
                            b["vcb_login"],
                            b["vcb_pass"],
                            b["account"],
                            b.get("omo_key", ""),
                            on_payment,
                            device_id=b.get("vcb_device", ""),
                            on_bank_error=_err,
                        )
        except Exception as e:
            notify("bank", f"<b>Lỗi đọc giao dịch ngân hàng</b>\n{str(e)[:120]}", cooldown=1800)
        pending = db.one("SELECT 1 FROM topups WHERE status='pending'")
        await asyncio.sleep(5 if pending else 15)


async def team_loop() -> None:
    from app.services import team

    await asyncio.sleep(10)
    while True:
        try:
            team.tick()
        except Exception:
            pass
        await asyncio.sleep(30)


async def backup_loop() -> None:
    await asyncio.sleep(60)
    while True:
        try:
            last = db.backup_list()
            if not last or db.now() - last[0]["at"] > 86400:
                await asyncio.to_thread(db.backup_now)
            await asyncio.to_thread(db.audit_purge)
        except Exception:
            pass
        await asyncio.sleep(3600)


async def marketing_loop() -> None:
    from app.services.marketing import queue

    await queue.loop()


def start() -> None:
    for fn in (backup_loop, sync_loop, jobs_loop, bank_poll_loop, team_loop, marketing_loop):
        asyncio.create_task(fn())
