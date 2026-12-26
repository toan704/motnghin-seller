import asyncio
import time
from typing import Any, Dict, List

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
            if cur[pid]["paused"]:  # tự tay tạm dừng nguồn thì không báo hết hàng
                continue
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


_down: Dict[str, Any] = {"at": 0, "told": False}
BANK_WAIT = 300  # ngân hàng chập chờn dưới 5 phút thì tự nối lại, không làm phiền


def _bank_health(v: Any, bad: List[str]) -> None:
    """Chập chờn ngắn thì im lặng tự thử lại. Gián đoạn quá 5 phút mới báo một lần, nối lại được thì báo xong."""
    now = db.now()
    hard = [m for m in bad if v.stop_for or "20231" in m or m.startswith("Chưa ghi được")]
    if hard:  # phải có người xử lý thì báo ngay
        BANK_ERR["msg"] = hard[-1]
        _down["at"], _down["told"] = _down["at"] or now, True
        notify("bank", f"<b>Cần xem lại kết nối Vietcombank</b>\n{hard[-1][:200]}", cooldown=1800)
    elif not v.last_error:
        if _down["told"]:
            notify("bank", "<b>Vietcombank đã đọc lại được</b>\nTiền khách chuyển trong lúc gián đoạn đã được đọc bù")
        BANK_ERR["msg"], _down["at"], _down["told"] = "", 0, False
    elif not v.stop_for and not BANK_ERR["msg"]:
        _down["at"] = _down["at"] or now
        if now - _down["at"] >= BANK_WAIT:
            BANK_ERR["msg"] = v.last_error
            if not _down["told"]:
                _down["told"] = True
                notify("bank", f"<b>Vietcombank đang gián đoạn</b>\n{v.last_error}. Web tự nối lại, tiền khách chuyển sẽ được đọc bù")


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
                    v = vcb_client._vcb_singleton
                    bad: List[str] = []

                    def _err(m: str) -> None:
                        bad.append(m)

                    async with _poll_lock:
                        await vcb_client.poll_vcb_once(
                            b["vcb_login"],
                            b["vcb_pass"],
                            b["account"],
                            b.get("omo_key", ""),
                            on_payment,
                            device_id=b.get("vcb_device", ""),
                            on_bank_error=_err,
                            seen=lambda x: bool(db.one("SELECT 1 FROM bank_tx WHERE tx_id=? UNION SELECT 1 FROM bank_seen WHERE tx_id=?", (x, x))),
                        )
                    _bank_health(v, bad)
            else:
                BANK_ERR["msg"], _down["at"], _down["told"] = "", 0, False  # đã tắt hoặc đổi ngân hàng thì bỏ báo lỗi cũ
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
