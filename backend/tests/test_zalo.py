"""Hộp thư Zalo: chạy cầu nối Node thật với thư viện Zalo giả (`zca_fake.mjs`)."""

import base64
import json
import shutil
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from test_core import client  # noqa: F401

import server
from app.core import database as db
from app.core import security
from app.services.zalo import bridge as br
from app.services.zalo import hub, parse, store

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="cần Node.js")
B = "/api/zalo"


@pytest.fixture
def za(client, monkeypatch):  # noqa: F811
    monkeypatch.setenv("ZCA_MODULE", (Path(__file__).parent / "zca_fake.mjs").as_uri())
    monkeypatch.setenv("ZALO_GAP", "5")
    monkeypatch.setattr(br.Path, "is_file", lambda s, o=br.Path.is_file: True if s.as_posix().endswith("zca-js/package.json") else o(s))
    monkeypatch.setattr(store, "keep", lambda i: None)
    security.limiter.hits.clear()
    store.ensure()
    for t in ("accounts", "people", "threads", "msgs", "quick"):
        db.ex(f"DELETE FROM zalo_{t}")
    db.ex("UPDATE users SET zalo=0")
    hub._used.clear()
    with TestClient(server.app) as c:
        assert c.post("/api/auth/login", json={"username": "admin", "password": "admin123"}).status_code == 200
        yield c


def _until(fn, sec=8):
    t = time.time()
    while time.time() - t < sec:
        v = fn()
        if v:
            return v
        time.sleep(0.03)
    raise AssertionError("quá lâu")


def _in(c):
    s = c.post(B + "/qr").json()["sess"]
    _until(lambda: c.get(f"{B}/qr/{s}").json().get("step") == "done")
    a = _until(lambda: [x for x in c.get(B + "/state").json()["accounts"] if x["status"] == "on"])[0]
    _until(lambda: c.get(B + "/threads").json()["rows"])
    return a


def _msgs(c, t):
    return c.get(f"{B}/threads/{t}/msgs").json()["rows"]


def test_login_and_chat(za):
    c = za
    a = _in(c)
    assert (a["name"], a["uid"]) == ("Shop Zalo", "900") and '"z"' not in str(db.q("SELECT * FROM zalo_accounts"))  # phiên đăng nhập mã hóa
    t = c.get(B + "/threads").json()["rows"][0]
    assert (t["name"], t["last_text"], t["unread"]) == ("Khách A", "Tin cũ", 0)  # tin cũ lần đầu không báo chưa đọc
    i = t["id"]
    r = c.post(f"{B}/threads/{i}/send", json={"text": "HOI"})
    assert r.status_code == 200 and r.json()["rows"][0]["status"] == "sending"
    m = _until(lambda: (x := _msgs(c, i)) and len(x) == 3 and x)
    assert [(x["self"], x["text"], x["status"]) for x in m] == [(False, "Tin cũ", "sent"), (True, "HOI", "sent"), (False, "Khách đáp", "sent")]
    assert m[1]["staff"] and m[1]["mid"]
    t = c.get(B + "/threads?f=wait").json()
    assert t["rows"][0]["unread"] == 1 and t["rows"][0]["wait_at"] and t["badge"] == 1 and t["new"] == [1, 0]
    # dội về chậm hơn phản hồi: vẫn chỉ một dòng
    c.post(f"{B}/threads/{i}/send", json={"text": "CHAM", "reply": m[2]["id"]})
    time.sleep(0.4)
    x = [y for y in _msgs(c, i) if y["text"] == "CHAM"]
    assert len(x) == 1 and x[0]["status"] == "sent" and x[0]["quote"]["text"] == "Khách đáp"
    assert c.get(B + "/threads?f=wait").json()["rows"] == [] and c.get(B + "/threads?q=khách đáp").json()["rows"]


def test_fail_retry_undo_react(za, monkeypatch):
    c = za
    _in(c)
    i = c.get(B + "/threads").json()["rows"][0]["id"]
    c.post(f"{B}/threads/{i}/send", json={"text": "LOI"})
    m = _until(lambda: [y for y in _msgs(c, i) if y["status"] == "failed"])[0]
    assert "từ chối" in m["error"]
    db.ex("UPDATE zalo_msgs SET text='Được rồi' WHERE id=?", (m["id"],))
    assert c.post(f"{B}/msgs/{m['id']}/retry").status_code == 200
    m = _until(lambda: [y for y in _msgs(c, i) if y["id"] == m["id"] and y["status"] == "sent" and y["mid"]])[0]
    assert c.post(f"{B}/msgs/{m['id']}/react", json={"icon": "/-heart"}).status_code == 200
    assert _msgs(c, i)[-1]["react"] == {"900": "/-heart"}
    for k in ("/-strong", ":>"):  # thả ba lần vẫn chỉ là một cảm xúc, lấy cái sau cùng
        assert c.post(f"{B}/msgs/{m['id']}/react", json={"icon": k}).status_code == 200
        hub.on_event({"ev": "react", "uid": "900", "from": "900", "name": "Shop Zalo", "msg": m["mid"], "cli": "", "icon": k})
    assert _msgs(c, i)[-1]["react"] == {"900": ":>"}
    hub.on_event({"ev": "react", "uid": "900", "from": "77", "name": "Khách A", "msg": m["mid"], "cli": "", "icon": "/-heart"})
    assert len(_msgs(c, i)[-1]["react"]) == 2
    assert c.post(f"{B}/msgs/{m['id']}/react", json={"icon": ""}).status_code == 200  # bỏ cảm xúc của mình, của khách vẫn còn
    assert _msgs(c, i)[-1]["react"] == {"77": "/-heart"}
    assert c.post(f"{B}/msgs/{m['id']}/undo").status_code == 200
    x = _msgs(c, i)[-1]
    assert x["undone"] and x["text"] == "" and c.get(B + "/threads").json()["rows"][0]["last_text"] == "Tin nhắn đã thu hồi"
    assert c.post(f"{B}/msgs/{_msgs(c, i)[0]['id']}/undo").status_code == 400  # tin của khách


def test_files_and_media(za):
    c = za
    _in(c)
    i = c.get(B + "/threads").json()["rows"][0]["id"]
    png = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 40).decode()
    r = c.post(f"{B}/threads/{i}/send", json={"text": "Kèm ảnh", "files": [{"name": "../../a b.png", "data": png}]})
    assert [x["type"] for x in r.json()["rows"]] == ["text", "photo"]
    m = _until(lambda: [y for y in _msgs(c, i) if y["type"] == "photo" and y["status"] == "sent"])
    assert len(m) == 1 and m[0]["data"]["url"] == f"/api/zalo/media/{m[0]['id']}"
    assert c.get(m[0]["data"]["url"]).content.startswith(b"\x89PNG") and "/../" not in store.msg(m[0]["id"])["file"]
    assert c.post(f"{B}/threads/{i}/send", json={"files": [{"name": "a.exe", "data": png}]}).status_code == 400
    assert TestClient(server.app).get(m[0]["data"]["url"]).status_code == 401


def test_staff_rights(za):
    c = za
    _in(c)
    i = c.get(B + "/threads").json()["rows"][0]["id"]
    db.ex("INSERT OR IGNORE INTO users(username, pass_hash, created_at, role) VALUES('nv1','x',1,'user')")
    uid = db.one("SELECT id FROM users WHERE username='nv1'")["id"]
    nv = TestClient(server.app)
    db.ex("INSERT INTO sessions(token, user_id, created_at, expires_at) VALUES('tok-nv1',?,1,4000000000)", (uid,))
    nv.cookies.set("mn_sid", "tok-nv1")
    assert nv.get(B + "/state").status_code == 403
    assert c.get(B + "/staff?q=nv1").json()["found"][0]["id"] == uid
    assert c.put(f"{B}/staff/{uid}", json={"on": True}).status_code == 200
    assert nv.get(B + "/threads").json()["rows"] and nv.get("/api/me").json()["user"]["zalo"] is True
    for u in ("/qr", "/accounts/1/stop"):
        assert nv.post(B + u).status_code == 403
    assert nv.get("/api/admin/marketing/senders").status_code == 403
    assert c.put(f"{B}/threads/{i}", json={"note": "Khách quen", "pin": True}).json()["thread"]["pin"]
    assert nv.get(B + "/threads").json()["rows"][0]["note"] == "Khách quen"
    # nhiều người cùng phản hồi: tin nào của ai ghi đúng tên người đó
    nv.post(f"{B}/threads/{i}/send", json={"text": "nv1 gửi"})
    c.post(f"{B}/threads/{i}/send", json={"text": "admin gửi"})
    who = {x["text"]: x["staff"] for x in _msgs(c, i)}
    assert (who["nv1 gửi"], who["admin gửi"]) == ("nv1", "admin")
    assert c.get(B + "/threads").json()["rows"][0]["last_by"] == "admin"
    c.put(f"{B}/staff/{uid}", json={"on": False})
    assert nv.get(B + "/threads").status_code == 403


def test_people_find_customer(za):
    c = za
    a = _in(c)
    _until(lambda: c.get(B + "/people").json()["friends"])
    db.ex("INSERT OR IGNORE INTO users(username, pass_hash, created_at, phone) VALUES('khach_zl','x',1,'0912 345 678')")
    i = next(t["id"] for t in c.get(B + "/threads").json()["rows"] if t["tid"] == "77")
    d = c.get(f"{B}/threads/{i}").json()
    assert d["user"]["username"] == "khach_zl" and d["auto"] and d["person"]["friend"]  # khớp theo số điện thoại
    k = c.get(B + "/customers?q=khach_z").json()["rows"][0]
    assert k["username"] == "khach_zl" and c.put(f"{B}/threads/{i}", json={"customer": k["id"]}).status_code == 200
    assert c.put(f"{B}/threads/{i}", json={"customer": 1}).status_code == 404  # tài khoản quản trị không phải khách
    assert c.get(B + "/threads?kind=1").json()["rows"] == [] and c.get(B + "/threads?kind=0").json()["rows"]
    assert c.post(B + "/find", json={"acc": a["id"], "phone": "12"}).status_code == 400
    assert c.post(B + "/find", json={"acc": a["id"], "phone": "0999999999"}).status_code == 404
    u = c.post(B + "/find", json={"acc": a["id"], "phone": "0988 777 666"}).json()["user"]
    t = c.post(B + "/open", json={"acc": a["id"], "uid": u["uid"]}).json()["thread"]
    assert t["name"] == "Người Mới"
    for _ in range(20):
        assert c.post(B + "/friend", json={"acc": a["id"], "uid": "88", "act": "add"}).status_code == 200
    assert c.post(B + "/friend", json={"acc": a["id"], "uid": "88", "act": "add"}).status_code == 429
    hub.on_event({"ev": "friend", "uid": "900", "type": 2, "data": {"fromUid": "99", "message": "Chào shop"}})
    assert c.get(B + "/people").json()["asking"][0]["asking"] == "Chào shop"


def test_reconnect_and_offline(za):
    c = za
    a = _in(c)
    i = c.get(B + "/threads").json()["rows"][0]["id"]
    c.post(f"{B}/accounts/{a['id']}/stop")
    assert c.get(B + "/state").json()["accounts"][0]["status"] == "stopped"
    assert "mất kết nối" in c.post(f"{B}/threads/{i}/send", json={"text": "x"}).json()["error"]
    # tin đến lúc web tắt: nối lại là bù về và tính chưa đọc
    db.ex("UPDATE zalo_accounts SET live_at=500")
    late = {"kind": 0, "tid": "77", "self": False, "d": {"msgId": "6", "ts": "9999999999999", "msgType": "webchat", "content": "Lúc web tắt", "uidFrom": "77"}}
    hub.on_event({"ev": "old", "uid": "900", "list": [late, late]})
    t = c.get(B + "/threads").json()["rows"][0]
    assert (t["last_text"], t["unread"]) == ("Lúc web tắt", 1)
    c.post(f"{B}/accounts/{a['id']}/connect")
    _until(lambda: c.get(B + "/state").json()["accounts"][0]["status"] == "on")

    def taken():  # lúc vừa nối lại, tin báo "đã nối" có thể tới muộn hơn nên báo lại tới khi nhận
        hub.on_event({"ev": "status", "uid": "900", "status": "taken"})
        return "Zalo Web" in c.get(B + "/state").json()["accounts"][0]["error"]

    _until(taken)
    assert c.delete(f"{B}/accounts/{a['id']}").status_code == 200
    assert not c.get(B + "/state").json()["accounts"] and db.one("SELECT COUNT(*) n FROM zalo_msgs")["n"] >= 2  # gỡ tài khoản vẫn giữ tin


def test_bridge_restarts(za):
    c = za
    _in(c)
    br.bridge.p.kill()
    _until(lambda: not br.bridge.ready)
    _until(lambda: br.bridge.ready and c.get(B + "/state").json()["accounts"][0]["status"] == "on", 15)


def test_parse():
    m = parse.message
    p = m({"msgType": "chat.photo", "content": {"href": "https://a.zdn.vn/x.jpg", "thumb": "https://a.zdn.vn/t.jpg", "params": json.dumps({"width": 10, "height": 20, "hd": "https://a.zdn.vn/hd.jpg"})}})
    assert (p["type"], p["data"]["url"], p["data"]["w"]) == ("photo", "https://a.zdn.vn/hd.jpg", 10)
    f = m({"msgType": "share.file", "content": {"title": "bao gia.pdf", "href": "https://f.zdn.vn/1", "params": '{"fileSize":"2048"}'}})
    assert parse.short(f["type"], f["text"], f["data"]) == "[Tệp] bao gia.pdf" and f["data"]["size"] == 2048
    assert m({"msgType": "chat.voice", "content": {"href": "javascript:x", "params": "hỏng"}})["data"]["url"] == ""
    assert m({"msgType": "la.lam", "content": {"x": 1}})["type"] == "other" and m({"msgType": "x", "content": None})["type"] == "other"
    assert not parse.HOSTS.match("https://zdn.vn.xau.com/a") and not parse.HOSTS.match("http://127.0.0.1/") and parse.HOSTS.match("https://f21-zfcloud.zdn.vn/a")
