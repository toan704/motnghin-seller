"""Đọc giao dịch Vietcombank: trang trống, trang bảo trì, phiên hết hạn, mật khẩu sai, nhiều trang giao dịch. Không gọi ngân hàng thật."""

import asyncio

import httpx
import pytest
from test_core import client  # noqa: F401

from app.integrations.payments import vcb_client as vc
from app.jobs import scheduler as sch


def tx(i, cd="+"):
    return {"CD": cd, "Amount": "50,000", "Reference": f"R{i}", "Description": f"NAP {i}", "PostingDate": "26/12", "PostingTime": "10"}


class Bank:
    def __init__(self, mp):
        self.v, self.hits, self.play, self.rows, self.login = vc.BuiltinVcbClient(), [], [], [tx(1), tx(2, "-")], {"code": "00", "sessionId": "s", "userInfo": {}}
        mp.setattr(self.v.crypto, "encrypt_request", lambda b: b)
        mp.setattr(vc, "_vcb_singleton", self.v)

        async def cap(*a, **k):
            return {"ok": True, "text": "12345"}

        mp.setattr(vc, "_solve_captcha_vcb", cap)
        self.v.http = httpx.AsyncClient(transport=httpx.MockTransport(self.serve))
        mp.setattr(self.v, "_client", lambda: self.v.http or self.again())
        self.paid, self.err = [], []

    def again(self):
        self.v.http = httpx.AsyncClient(transport=httpx.MockTransport(self.serve))
        return self.v.http

    def serve(self, r):
        k = "cap" if "captcha" in r.url.path else "login" if "login" in r.url.path else "tx"
        self.hits.append(k)
        if k == "cap":
            return httpx.Response(200, content=b"\x89PNG")
        if k == "login":
            return httpx.Response(200, json=self.login)
        if self.play:
            x = self.play.pop(0)
            if isinstance(x, Exception):
                raise x
            return x
        import json

        i = json.loads(r.content)["pageIndex"]
        return httpx.Response(200, json={"code": "00", "transactions": self.rows[i * vc.PAGE : (i + 1) * vc.PAGE]})

    def poll(self, pw="p", rest=True, seen=None):
        async def pay(p):
            if p["transaction_id"] == "VCB_Rbad":
                raise RuntimeError("hỏng")
            self.paid.append(p["transaction_id"])

        if rest:
            self.v.cooldown_until = 0
        asyncio.run(vc.poll_vcb_once("u", pw, "1", "", pay, on_bank_error=self.err.append, seen=seen))


@pytest.fixture
def bank(monkeypatch):
    return Bank(monkeypatch)


@pytest.mark.parametrize("r", [httpx.Response(200, content=b""), httpx.Response(200, text="<html>bao tri</html>"), httpx.Response(503), httpx.Response(429), httpx.ReadTimeout("x"), httpx.ConnectError("x"), httpx.Response(200, json=[1]), httpx.Response(200, json={"d": "AA", "k": "AA"})])
def test_short_glitch_is_quiet_and_heals(bank, r):
    bank.play = [r]
    bank.poll()
    assert not bank.err and "Expecting value" not in bank.v.last_error and bank.v.last_error, "không báo lỗi khó hiểu"
    n = len(bank.hits)
    bank.poll(rest=False)
    assert len(bank.hits) == n, "đang chờ thì không gọi dồn"
    bank.poll()
    assert bank.paid == ["VCB_R1"] and not bank.v.last_error and not bank.v.fails


def test_wait_grows(bank):
    import time

    bank.play = [httpx.Response(200, content=b"")] * 9
    w = []
    for _ in range(6):
        bank.poll()
        w.append(round(bank.v.cooldown_until - time.time()))
    assert w == [10, 20, 40, 80, 120, 120]


def test_expired_session_relogs_at_once(bank):
    bank.play = [httpx.Response(200, json={"code": "99", "des": "Hết phiên"})]
    bank.poll()
    assert bank.paid == ["VCB_R1"] and bank.hits.count("login") == 2


def test_wrong_password_stops(bank):
    bank.login = {"code": "01", "des": "Tên đăng nhập hoặc mật khẩu không đúng"}
    for _ in range(5):
        bank.poll()
    assert bank.hits.count("login") == 1 and len(bank.err) == 1, "thử mãi mật khẩu sai là ngân hàng khóa tài khoản"
    bank.login = {"code": "00", "sessionId": "s", "userInfo": {}}
    bank.poll(pw="moi")
    assert bank.paid == ["VCB_R1"], "sửa mật khẩu xong thì chạy lại"


def test_second_page_fails_then_nothing_is_lost(bank):
    """Trang hai hỏng: chưa ghi gì, lượt sau đọc lại đủ cả hai trang."""
    bank.rows = [tx(i) for i in range(60)]
    done = lambda x: x in bank.paid  # noqa: E731
    ok = httpx.Response(200, json={"code": "00", "transactions": bank.rows[:40]})
    bank.play = [ok, httpx.Response(200, json={"code": "99"})]
    bank.poll(seen=done)
    assert not bank.paid and bank.v.last_error
    bank.poll(seen=done)
    assert len(set(bank.paid)) == 60 and bank.paid[-1] == "VCB_R0", "ghi từ cũ đến mới"


def test_page_of_outgoing_only_reads_on(bank):
    bank.rows = [tx(i, "-") for i in range(40)] + [tx(99)]
    bank.poll(seen=lambda x: False)
    assert bank.paid == ["VCB_R99"]


def test_captcha_miss_is_not_wrong_password(bank):
    bank.login = {"code": "02", "des": "Mã kiểm tra không chính xác"}
    bank.poll()
    assert bank.v.stop_for is None


def test_reads_every_new_page_and_one_bad_row_does_not_block(bank):
    bank.rows = [tx("bad")] + [tx(i) for i in range(95)]
    bank.poll(seen=lambda x: False)
    assert len(bank.paid) == 95 and len(bank.err) == 1
    bank.hits.clear()
    bank.poll(seen=lambda x: True)
    assert bank.hits == ["tx"], "không có gì mới thì chỉ đọc một trang"


def test_alert_only_after_five_minutes(client, bank, monkeypatch):  # noqa: F811
    said, now = [], [1000]
    monkeypatch.setattr(sch, "notify", lambda e, t, **k: said.append(t))
    monkeypatch.setattr(sch.db, "now", lambda: now[0])
    sch.BANK_ERR["msg"] = ""
    sch._down.update(at=0, told=False)
    bank.v.last_error, bank.v.fails = "Vietcombank trả về trang trống", 1
    sch._bank_health(bank.v, [])
    now[0] += 200
    sch._bank_health(bank.v, [])
    assert not said and not sch.BANK_ERR["msg"]
    now[0] += 200
    sch._bank_health(bank.v, [])
    sch._bank_health(bank.v, [])
    assert len(said) == 1 and sch.BANK_ERR["msg"]
    bank.v.last_error, bank.v.fails = "", 0
    sch._bank_health(bank.v, [])
    sch._bank_health(bank.v, [])
    assert len(said) == 2 and "đọc lại được" in said[1] and not sch.BANK_ERR["msg"]


def test_wrong_password_alerts_now(client, bank, monkeypatch):  # noqa: F811
    said = []
    monkeypatch.setattr(sch, "notify", lambda e, t, **k: said.append(t))
    sch.BANK_ERR["msg"] = ""
    sch._down.update(at=0, told=False)
    bank.v.last_error = "Giải mã captcha VCB thất bại 2 lần liên tiếp"
    sch._bank_health(bank.v, [bank.v.last_error])
    assert not said, "hỏng captcha một lần thì chưa báo"
    bank.v.stop_for = ("u", "p")
    sch._bank_health(bank.v, ["VCB (01): Sai mật khẩu"])
    assert len(said) == 1 and sch.BANK_ERR["msg"]
