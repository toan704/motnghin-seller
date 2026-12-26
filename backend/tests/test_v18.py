"""Các lỗi rà được trước khi đưa bản 26/12 lên máy: giữ mẫu đã sửa, Gmail bị Google giữ, thư cũ trong thùng rác, tài khoản chủ web, đường nghe thư."""

import json
import re
import time

from fastapi.testclient import TestClient
from test_core import client  # noqa: F401
from test_marketing import _gmail, mk  # noqa: F401

import server
from app.core import config
from app.core import database as db
from app.services import onlysrc, origin
from app.services.marketing import design, idle, letters, pool, render, schema, senders, wholelink


def test_edited_template_kept(client):  # noqa: F811
    n, s, x = schema.SAMPLE_TEMPLATES[0]
    d = design.clean(x)
    assert letters._untouched(s, d)
    e = json.loads(json.dumps(d))
    next(b for b in e["blocks"] if b.get("rows"))["rows"][0]["price"] = "4.000đ"
    assert not letters._untouched(s, e), "sửa giá cũng là đã sửa"
    d["blocks"].append({"t": "text", "text": "Thêm một dòng"})
    assert not letters._untouched(s, d)


def test_busy_waits(mk):  # noqa: F811
    _gmail("b")
    i = db.one("SELECT id FROM sender_accounts")["id"]
    db.ex("UPDATE sender_accounts SET status='error', next_probe_at=0")
    senders.mark_error(i, senders.SendError("busy", "Google tạm giữ"))
    r = db.one("SELECT next_probe_at, rest_until FROM sender_accounts WHERE id=?", (i,))
    assert r["next_probe_at"] >= db.now() + 800 and r["rest_until"] >= db.now() + 800


def test_gone_contact_counts_as_again(mk):  # noqa: F811
    db.ex("INSERT OR REPLACE INTO contact_gone(email, n, at) VALUES('cu@x.vn', 1, 1)")
    x = pool.target_count({"emails": ["cu@x.vn", "moi@x.vn"], "times": [0]})
    assert (x["fresh"], x["again"], x["ready"]) == (1, 1, 1)
    db.ex("DELETE FROM contact_gone")


def test_owner_account_protected(client):  # noqa: F811
    a = TestClient(server.app)
    a.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    a.post("/api/admin/users", json={"username": "ban18", "password": "matkhau-dai-18", "role": "admin"})
    b = TestClient(server.app)
    assert b.post("/api/auth/login", json={"username": "ban18", "password": "matkhau-dai-18"}).status_code == 200
    uid = db.one("SELECT id FROM users WHERE username=?", (config.ADMIN_USER,))["id"]
    assert b.post(f"/api/admin/users/{uid}/reset-password", json={}).status_code == 403
    assert b.put(f"/api/admin/users/{uid}", json={"blocked": True}).status_code == 403
    i = db.one("SELECT id FROM users WHERE username='ban18'")["id"]
    assert a.put(f"/api/admin/users/{i}", json={"blocked": True}).status_code == 200


def test_only_source_keeps_other_brands():
    assert not onlysrc._fits("Zoom Pro 1M", "CapCut Pro 7 ngày")
    assert onlysrc._fits("GPT Plus 1M", "ChatGPT Plus 1 tháng"), "tên viết tắt không phải gắn nhầm"


class _Imap:
    def __init__(self, lines):
        self.lines, self.sent = lines, []
        self.sock = type("S", (), {"settimeout": lambda *_: None, "close": lambda *_: None})()

    def _new_tag(self):
        return b"A1"

    def send(self, b):
        self.sent.append(b)

    def readline(self):
        return self.lines.pop(0) if self.lines else b""


def test_idle_done_once():
    e = idle.Ear({"id": 1}, lambda r: None)
    e.m = _Imap([b"+ idling\r\n", b"* 5 EXISTS\r\n", b"* 1 RECENT\r\n", b"* 5 FETCH\r\n", b"A1 OK done\r\n"])
    assert e.wait() is True and e.m.sent.count(b"DONE\r\n") == 1
    e.m = _Imap([])
    e.since = time.time() - idle.RENEW - 1
    e.done()
    e.done()
    assert e.m.sent == [b"DONE\r\n"]


def _outside(h):
    """Chữ nằm ngoài mọi liên kết."""
    h = re.sub(r"(?is)<(head|style|title)\b.*?</\1>", "", h)
    return re.sub(r"<[^>]+>|\s|&nbsp;", "", re.sub(r"(?is)<a\b.*?</a>", "", h))


def test_whole_letter_opens_web(client):  # noqa: F811
    schema.ensure()
    from app.core import site

    b = site.base()
    for t in render.templates():
        m = render.render(render.compile_(t["subject"], t["data"]), render.values({"unsub_token": "t" * 20, "name": "Lan"}, "", {}), 7)
        assert _outside(m["html"]) in ("", "Bạnkhôngmuốnnhậnthưnàynữa?", "Khôngmuốnnhậnthưnữa?"), t["name"]
        assert f'href="{b}/g/7' in m["html"] and f'href="{b}"' not in m["html"] and "/api/marketing/unsub/" + "t" * 20 in m["html"]
        assert not re.search(r"<a\b(?:(?!</a>).)*<a\b", m["html"], re.S), "liên kết lồng nhau"
    h = wholelink.wrap(f'<p>Chào <b>bạn</b></p><p>Nhắn <a href="https://zalo.me/1">Zalo</a> nhé</p><p><a href="{b}/#shop/3">Xem</a></p><p><img src="x.png"></p>', b, 7)
    assert 'href="https://zalo.me/1"' in h and f'href="{b}/g/7#shop/3"' in h and _outside(h) == ""


def test_customer_origin(mk):  # noqa: F811
    reg = lambda c, e: c.post("/api/auth/register", json={"username": e, "password": "matkhau1"})  # noqa: E731
    came = lambda e: tuple(db.one("SELECT came, came_run FROM users WHERE username=?", (e,)).values())  # noqa: E731
    origin.ensure()
    a, b, d = (TestClient(server.app) for _ in range(3))
    r = a.get("/g/12", follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"] == "/" and "tu=12" in r.headers["set-cookie"]
    assert reg(a, "tuthu@gmail.com").status_code == 200 and came("tuthu@gmail.com") == ("gmail", 12)
    assert reg(b, "tuden@gmail.com").status_code == 200 and came("tuden@gmail.com") == ("", 0)
    assert "set-cookie" not in d.get("/g/abc", follow_redirects=False).headers
    u = {x["username"]: x for x in mk[0].get("/api/admin/users").json()["users"]}
    assert u["tuthu@gmail.com"]["came"] == "gmail" and u["tuden@gmail.com"]["came"] == ""


def test_try_from_one_gmail(mk):  # noqa: F811
    c, sent, _ = mk
    _gmail("mot")
    hai = _gmail("hai")
    t = render.templates()[0]["id"]
    r = c.post("/api/admin/marketing/templates/test", json={"acc": hai, "tid": t, "to": "toi@x.vn"})
    assert r.status_code == 200, r.text
    assert sent and "hai" in str(sent[-1]) and "toi@x.vn" in str(sent[-1])
    assert c.post("/api/admin/marketing/templates/test", json={"acc": 99999, "tid": t, "to": "toi@x.vn"}).status_code == 400


def test_online_follows_open_page(client):  # noqa: F811
    from app.core.events import bus

    client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    me = db.one("SELECT id FROM users WHERE username='admin'")["id"]
    f = lambda: next(u for u in client.get("/api/admin/users").json()["users"] if u["id"] == me)["online"]  # noqa: E731
    assert not f()
    s = bus.add(me, True)
    assert f()
    bus.remove(s)
    assert not f()
