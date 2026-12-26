"""Phòng chung và báo lỗi: ai bật được, ai điều khiển được, tiếng nói tới đúng người, chỉ gửi ô vừa đổi, sổ lỗi đọc được từ thư mục."""

import base64
import io
import json
import struct
import time
import zipfile

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from starlette.websockets import WebSocketDisconnect
from test_core import client  # noqa: F401

import server
from app.core import config, security
from app.core import database as db
from app.services import bugs
from app.services.room import hands, hub, screen

R, B = "/api/admin/team/room", "/api/admin/team/bugs"
H = {"origin": "http://testserver"}


@pytest.fixture
def room(client, monkeypatch):  # noqa: F811
    security.limiter.hits.clear()
    log = []
    monkeypatch.setattr(hands, "ok", lambda: True)
    monkeypatch.setattr(hands, "cursor", lambda: None)
    monkeypatch.setattr(hands, "ask", lambda *a: True)
    for k in ("move", "button", "wheel", "key", "text"):
        monkeypatch.setattr(hands, k, lambda *a, k=k: log.append((k, *a)))
    monkeypatch.setattr(screen, "grab", lambda: Image.new("RGB", (640, 360), "#336699"))
    monkeypatch.setattr(hub, "_weak", lambda: [])
    hub._st.update(on=False, allow=set(), err="", asking=False)
    assert client.post("/api/auth/login", json={"username": "admin", "password": "admin123"}).status_code == 200
    u = db.one("SELECT id FROM users WHERE username='phongphu'")
    uid = u["id"] if u else client.post("/api/admin/users", json={"username": "phongphu", "password": "matkhau-phong-1", "role": "admin"}).json()["id"]
    b = TestClient(server.app)
    assert b.post("/api/auth/login", json={"username": "phongphu", "password": "matkhau-phong-1"}).status_code == 200
    yield client, b, uid, log, monkeypatch
    client.post(R + "/share", json={"on": False})


def until(ws, f, n=60):
    for _ in range(n):
        m = ws.receive()
        x = m.get("bytes") or m.get("text")
        if f(x):
            return x
    raise AssertionError("không thấy tin cần tìm")


def test_only_owner_shares(room):
    a, b, uid, _, mp = room
    assert b.post(R + "/share", json={"on": True}).status_code == 403
    assert b.post(R + "/allow", json={"id": uid, "on": True}).status_code == 403
    assert TestClient(server.app).get(R + "/state").status_code == 401
    mp.setattr(hub, "_weak", lambda: ["admin"])
    assert a.post(R + "/share", json={"on": True}).status_code == 400, "mật khẩu yếu thì không cho"
    mp.setattr(hub, "_weak", lambda: [])
    mp.setattr(hands, "ask", lambda *x: False)
    assert a.post(R + "/share", json={"on": True}).status_code == 400, "trên máy chủ bấm Không"
    mp.setattr(hands, "ask", lambda *x: True)
    d = a.post(R + "/share", json={"on": True}).json()
    assert d["share"] and not b.get(R + "/state").json()["ctl"]
    assert b.post(R + "/share", json={"on": False}).status_code == 403
    assert '"on": true' in db.one("SELECT v FROM settings WHERE k='room'")["v"]
    assert a.put("/api/admin/settings/room", json={"allow": [uid]}).status_code >= 400, "không tự cấp quyền qua trang Cấu hình"


def test_weak_password_found():
    assert "admin" in hub._weak()


def test_stranger_cannot_join(room):
    a, _, _, _, _ = room
    for c, h in ((TestClient(server.app), H), (a, {"origin": "https://trang-la.vn"}), (a, {})):
        with pytest.raises(WebSocketDisconnect), c.websocket_connect(R, headers=h) as ws:
            ws.receive_text()


def test_view_and_control(room):
    a, b, uid, log, _ = room
    a.post(R + "/share", json={"on": True})
    with b.websocket_connect(R, headers=H) as ws:
        ws.send_json({"t": "view", "ids": [0]})
        x = until(ws, lambda v: isinstance(v, bytes) and v[0] == 2)
        assert int.from_bytes(x[1:3], "little") == 0 and int.from_bytes(x[7:9], "little") == 640
        ws.send_json({"t": "in", "k": "d", "b": 0, "x": 0.5, "y": 0.5})
        ws.send_json({"t": "voice", "on": True, "mic": False})
        until(ws, lambda v: isinstance(v, str) and '"voice": true' in v)
        assert log == [], "chưa cho phép thì không đụng được máy"
        assert a.post(R + "/allow", json={"id": uid, "on": True}).status_code == 200
        ws.send_json({"t": "in", "k": "d", "b": 0, "x": 0.5, "y": 0.5})
        ws.send_json({"t": "in", "k": "kd", "c": "ControlLeft"})
        ws.send_json({"t": "in", "k": "kd", "c": "KhongCo"})
        ws.send_json({"t": "in", "k": "m", "x": 9, "y": 0.5})
        ws.send_json({"t": "voice", "on": False})
        until(ws, lambda v: isinstance(v, str) and '"voice": false' in v and '"ctl": true' in v)
        assert log == [("move", 0.5, 0.5), ("button", 0, True), ("key", "ControlLeft", True)]
    for _ in range(50):
        if ("button", 0, False) in log:
            break
        time.sleep(0.02)
    assert ("button", 0, False) in log and ("key", "ControlLeft", False) in log, "rời phòng thì nhả hết phím"


def test_voice_goes_to_others(room):
    a, b, _, _, _ = room
    with a.websocket_connect(R, headers=H) as x, b.websocket_connect(R, headers=H) as y:
        x.send_json({"t": "voice", "on": True, "mic": True})
        y.send_json({"t": "voice", "on": True, "mic": False})
        until(x, lambda v: isinstance(v, str) and v.count('"voice": true') >= 2)
        x.send_bytes(b"\x01" + bytes(640))
        assert len(until(y, lambda v: isinstance(v, bytes))) == 643
        x.send_bytes(b"\x01" + bytes(9))
        y.send_bytes(b"\x01" + bytes(640))
        y.send_json({"t": "voice", "on": False})
        got = until(x, lambda v: isinstance(v, bytes) or v.count('"voice": true') == 1)
        assert isinstance(got, str), "chưa bật mic thì tiếng không được gửi"


def test_only_changed_tiles():
    f = screen.Frame()
    im = Image.new("RGB", (640, 320), "white")
    assert f.put(im) == 8 and f.put(im.copy()) == 0
    n = f.n
    im.putpixel((200, 10), (0, 0, 0))
    assert f.put(im.copy()) == 1 and f.since(n) == [1]
    assert f.pack([1])[0] == 2 and f.put(Image.new("RGB", (3840, 2160))) and f.size == (1600, 900)


def jpg(c):
    b = io.BytesIO()
    Image.new("RGB", (160, 160), c).save(b, "JPEG")
    return b.getvalue()


def feed(tiles, w=320, h=160):
    return struct.pack("<BHHH", 4, w, h, len(tiles)) + b"".join(struct.pack("<HHI", x, 0, len(j)) + j for x, j in tiles)


def test_anyone_can_share_own_screen(room):
    a, b, _, _, _ = room
    with b.websocket_connect(R, headers=H) as y, a.websocket_connect(R, headers=H) as x:
        y.send_json({"t": "voice", "on": True})
        y.send_json({"t": "cast", "on": True})
        st = json.loads(until(x, lambda v: isinstance(v, str) and '"src": [{' in v))
        i = st["src"][0]["id"]
        assert i and st["src"][0]["uid"] and not st["share"]
        y.send_bytes(feed([(0, jpg("red")), (160, jpg("blue"))]))
        until(y, lambda v: isinstance(v, str) and "fack" in v)
        x.send_json({"t": "view", "ids": [i]})
        p = until(x, lambda v: isinstance(v, bytes))
        assert p[0] == 2 and struct.unpack_from("<H", p, 1)[0] == i and struct.unpack_from("<H", p, 11)[0] == 2, "vào sau vẫn đủ hình"
        assert until(y, lambda v: isinstance(v, str) and '"want"' in v)
        x.send_json({"t": "ack", "i": i})
        y.send_bytes(feed([(160, jpg("green"))]))
        p = until(x, lambda v: isinstance(v, bytes))
        assert struct.unpack_from("<H", p, 11)[0] == 1, "chỉ gửi ô vừa đổi"
        y.send_bytes(feed([(7, jpg("red"))]))
        y.send_bytes(b"\x04" + bytes(30))
        y.send_json({"t": "cast", "on": False})
        assert until(x, lambda v: isinstance(v, bytes) or '"src": []' in v)[0] != 2


def test_locked_out_at_once(room):
    a, b, uid, log, _ = room
    a.post(R + "/share", json={"on": True})
    a.post(R + "/allow", json={"id": uid, "on": True})
    with b.websocket_connect(R, headers=H) as ws:
        ws.send_json({"t": "view", "ids": [0]})
        ws.send_json({"t": "in", "k": "kd", "c": "KeyA"})
        until(ws, lambda v: isinstance(v, bytes))
        assert a.put(f"/api/admin/users/{uid}", json={"blocked": True}).status_code == 200
        assert any(ws.receive()["type"] == "websocket.close" for _ in range(80)), "phải ra khỏi phòng ngay"
    assert ("key", "KeyA", False) in log and uid not in hub._st["allow"], "mở khóa lại cũng không tự có quyền"
    a.put(f"/api/admin/users/{uid}", json={"blocked": False})


def test_logout_leaves_room(room):
    _, b, uid, _, _ = room
    with b.websocket_connect(R, headers=H) as ws:
        until(ws, lambda v: isinstance(v, str))
        b.post("/api/auth/logout")
        assert any(ws.receive()["type"] == "websocket.close" for _ in range(80)), "đăng xuất là ra khỏi phòng"


def test_shared_first_password(client, monkeypatch):  # noqa: F811
    monkeypatch.setattr(config, "ADMIN_PASS", "Mat-khau-chung-2026")
    client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    if not db.one("SELECT 1 FROM users WHERE username='dungchung'"):
        client.post("/api/admin/users", json={"username": "dungchung", "password": "Mat-khau-chung-2026", "role": "admin"})
    assert "dungchung" in hub._weak()


def test_bugs(client):  # noqa: F811
    client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    b = io.BytesIO()
    Image.new("RGB", (9, 9)).save(b, "PNG")
    f = {"name": "../../x.png", "data": base64.b64encode(b.getvalue()).decode()}
    assert client.post(B, json={"text": " "}).status_code == 400
    assert client.post(B, json={"text": "x", "files": [{"name": "a.exe", "data": "YQ=="}]}).status_code == 400
    d = client.post(B, json={"text": "Bấm Lưu không được", "place": "Marketing", "files": [f]}).json()
    i, r = d["id"], d["rows"][0]
    assert r["files"] == ["anh-1.png"] and client.get(f"{B}/{i}/anh-1.png").status_code == 200 and client.get(f"{B}/{i}/mo-ta.md").status_code == 404
    md = (bugs.home() / str(i) / "mo-ta.md").read_text(encoding="utf-8")
    assert "Bấm Lưu không được" in md and "Marketing" in md and "](anh-1.png)" in md
    z = zipfile.ZipFile(io.BytesIO(client.get(B + "/pack").content))
    assert {"DOC_TRUOC.md", f"{i}/mo-ta.md", f"{i}/anh-1.png"} <= set(z.namelist())
    assert client.put(f"{B}/{i}", json={"status": "done"}).json()["rows"][-1]["status"] == "done" and "Đã sửa" in (bugs.home() / str(i) / "mo-ta.md").read_text(encoding="utf-8")
    assert client.get(B + "/pack").status_code == 400
    assert client.delete(f"{B}/{i}").status_code == 200 and (bugs.home() / "da-xoa").is_dir()
    assert TestClient(server.app).get(B).status_code == 401


def test_camera_only_inside_call(room):
    a, b, _, _, _ = room
    im = io.BytesIO()
    Image.new("RGB", (480, 270), "#57a773").save(im, "JPEG")
    j = im.getvalue()
    pk = b"\x05" + struct.pack("<HHH", 480, 270, 1) + struct.pack("<HHI", 0, 0, len(j)) + j
    with a.websocket_connect(R, headers=H) as x, b.websocket_connect(R, headers=H) as y:
        x.send_json({"t": "cam", "on": True})
        x.send_json({"t": "voice", "on": True})
        s = json.loads(until(x, lambda v: isinstance(v, str) and '"voice": true' in v))
        assert all(not p["cam"] for p in s["people"]), "chưa vào họp thì không mở được camera"
        x.send_json({"t": "cam", "on": True})
        s = json.loads(until(y, lambda v: isinstance(v, str) and '"cam": 3' in v))
        cam = next(p["cam"] for p in s["people"] if p["cam"])
        assert cam > hub.CAM and not s["src"], "camera không nằm trong danh sách màn hình"
        y.send_json({"t": "view", "ids": [cam]})
        y.send_json({"t": "voice", "on": True})
        until(y, lambda v: isinstance(v, str) and v.count('"voice": true') >= 2)
        assert not any(cam in p.view for p in hub.PEOPLE.values()), "ngoài cuộc họp không xem được camera"
        y.send_json({"t": "view", "ids": [cam]})
        assert '"cam": true' in until(x, lambda v: isinstance(v, str) and '"want"' in v)
        x.send_bytes(pk)
        g = until(y, lambda v: isinstance(v, bytes) and v[0] == 2)
        assert struct.unpack_from("<H", g, 1)[0] == cam and g.endswith(j)
        x.send_json({"t": "voice", "on": False})
        s = json.loads(until(y, lambda v: isinstance(v, str) and '"t": "state"' in v and v.count('"voice": true') == 1))
        assert all(not p["cam"] for p in s["people"]) and not hub.FEEDS, "rời họp thì tắt camera"


def test_call_card_and_notice(room):
    a, b, _, _, mp = room
    said = []
    mp.setattr(hub, "notify", lambda e, t, **k: said.append(t))
    mp.setattr(hub, "GRACE", 0.3)
    if hub._meet["id"]:
        hub.teamchat.call_save(hub._meet["id"], [], 1)
        hub._meet.update(id=0, at=0, who=[], task=None)
    call = lambda: [m for m in b.get("/api/admin/team/chat").json()["rows"] if m["kind"] == "call"][-1]  # noqa: E731
    with b.websocket_connect(R, headers=H) as y:
        with a.websocket_connect(R, headers=H) as x:
            x.send_json({"t": "voice", "on": True})
            until(y, lambda v: isinstance(v, str) and '"voice": true' in v)
            c = call()
            assert not c["ref"]["end"] and c["ref"]["who"] and c["text"] == "" and len(said) == 1 and "đang họp" in said[0]
            assert b.get(R + "/state").json()["meet"]["id"] == c["id"]
        y.send_json({"t": "voice", "on": False})  # cửa sổ người ngoài nối lại đúng lúc chờ: không được đóng cuộc họp
        time.sleep(0.05)
        assert b.get(R + "/state").json()["meet"]["id"] == c["id"]
        with a.websocket_connect(R, headers=H) as x:  # tải lại trang: cùng một cuộc họp
            x.send_json({"t": "voice", "on": True})
            until(x, lambda v: isinstance(v, str) and '"voice": true' in v)
            time.sleep(0.5)
            assert call()["id"] == c["id"] and not call()["ref"]["end"] and len(said) == 1
            y.send_json({"t": "voice", "on": True})
            until(x, lambda v: isinstance(v, str) and v.count('"voice": true') >= 2)
            x.send_json({"t": "voice", "on": False})
            until(y, lambda v: isinstance(v, str) and v.count('"voice": true') == 1)
            assert not call()["ref"]["end"] and len(call()["ref"]["who"]) == 2
            y.send_json({"t": "voice", "on": False})
            for _ in range(100):
                if not b.get(R + "/state").json()["meet"]:
                    break
                time.sleep(0.02)
            assert call()["ref"]["end"], "người cuối rời là xong ngay"


def test_peek_before_joining(room):
    """Xem trước: chỉ quản trị, người đang họp biết có người xem, hết xem thì thôi gửi hình."""
    a, b, _, _, mp = room
    mp.setattr(hub, "PEEK", 0.4)
    im = io.BytesIO()
    Image.new("RGB", (480, 270), "#57a773").save(im, "JPEG")
    j = im.getvalue()
    with a.websocket_connect(R, headers=H) as x:
        x.send_json({"t": "voice", "on": True})
        x.send_json({"t": "cam", "on": True})
        s = json.loads(until(x, lambda v: isinstance(v, str) and '"cam": 3' in v))
        i = next(p["cam"] for p in s["people"] if p["cam"])
        assert TestClient(server.app).get(f"{R}/peek/{i}").status_code == 401 and b.get(R + "/peek/9").status_code == 404
        b.get(f"{R}/peek/{i}")
        assert any(p["look"] for p in a.get(R + "/state").json()["people"])
        x.send_bytes(b"\x05" + struct.pack("<HHH", 480, 270, 1) + struct.pack("<HHI", 0, 0, len(j)) + j)
        until(x, lambda v: isinstance(v, str) and "fack" in v)
        r = b.get(f"{R}/peek/{i}")
        assert r.headers["content-type"] == "image/jpeg" and r.content == j
        time.sleep(0.6)
        assert not any(p["look"] for p in a.get(R + "/state").json()["people"])


def test_direct_link_only_inside_call(room):
    """Nối thẳng (D-290): lời mời chỉ chuyển giữa hai người đang họp, đã nối thẳng thì máy chủ thôi chuyển tiếng."""
    a, b, _, _, _ = room
    with a.websocket_connect(R + "?tab=aa", headers=H) as x, b.websocket_connect(R + "?tab=bb", headers=H) as y:
        x.send_json({"t": "voice", "on": True, "mic": True})
        s = json.loads(until(x, lambda v: isinstance(v, str) and '"aa"' in v))
        me = s["seat"]
        to = next(i for i, p in hub.PEOPLE.items() if p.tab == "bb")
        assert list(s["call"].values()) == ["aa"]
        x.send_json({"t": "sig", "to": to, "d": {"som": 1}})  # y chưa vào họp
        y.send_json({"t": "voice", "on": True})
        until(x, lambda v: isinstance(v, str) and '"bb"' in v)
        x.send_json({"t": "sig", "to": to, "d": {"s": "m" * 12000}})
        g = json.loads(until(y, lambda v: isinstance(v, str) and '"t": "sig"' in v))
        assert g["from"] == me and g["tab"] == "aa" and len(g["d"]["s"]) == 12000, "lời mời lúc chưa họp phải bị bỏ"
        pk = b"\x01" + bytes([7]) * hub.VOICE
        x.send_bytes(pk)
        until(y, lambda v: isinstance(v, bytes) and v[0] == 1)
        y.send_json({"t": "near", "ids": [me]})
        y.send_json({"t": "ping"})
        until(y, lambda v: isinstance(v, str) and "pong" in v)
        x.send_bytes(pk)
        x.send_json({"t": "sig", "to": to, "d": {"het": 1}})
        assert '"het"' in until(y, lambda v: isinstance(v, bytes) or '"t": "sig"' in v), "đã nối thẳng thì không nhận tiếng qua máy chủ nữa"


def test_video_through_server_never_piles_up(room):
    """Đường dự phòng (D-291): video nén chuyển nguyên vẹn, người xem chậm thì bỏ khung và xin khung gốc; tiếng hệ thống chỉ khi đang chia sẻ."""
    a, b, _, _, _ = room
    vid = lambda key: b"\x07\x00" + (b"\x01" if key else b"\x00") + struct.pack("<HH", 640, 360) + b"khung" * 9  # noqa: E731
    snd = b"\x06" + bytes([9]) * hub.VOICE
    with a.websocket_connect(R, headers=H) as x, b.websocket_connect(R, headers=H) as y:
        for w in (x, y):
            w.send_json({"t": "voice", "on": True})
        x.send_bytes(snd)  # chưa chia sẻ thì bỏ
        x.send_json({"t": "cast", "on": True})
        s = json.loads(until(y, lambda v: isinstance(v, bytes) or '"src": [{' in v))
        i = s["src"][0]["id"]
        y.send_json({"t": "view", "ids": [i], "vc": True})
        assert '"vc": true' in until(x, lambda v: isinstance(v, str) and '"want"' in v)
        x.send_bytes(vid(False))
        x.send_bytes(vid(True))
        g = until(y, lambda v: isinstance(v, bytes))
        assert g[0] == 7 and struct.unpack_from("<H", g, 1)[0] == i and g[3] == 1 and g.endswith(b"khung" * 9), "khung đầu phải là khung gốc"
        for _ in range(hub.LAG + 5):
            x.send_bytes(vid(False))
        until(x, lambda v: isinstance(v, str) and '"slow": true' in v)
        x.send_bytes(snd)
        m = until(y, lambda v: isinstance(v, bytes) and v[0] == 1)  # tiếng luôn được đi trước hình
        assert struct.unpack_from("<H", m, 1)[0] == i + hub.CAM
        for _ in range(hub.LAG):
            y.send_json({"t": "ack", "i": i})
        until(x, lambda v: isinstance(v, str) and '"key"' in v and '"slow": false' in v)
        x.send_bytes(vid(True))
        until(y, lambda v: isinstance(v, bytes) and v[0] == 7 and v[3] == 1)
        y.send_json({"t": "view", "ids": [i], "vc": False})
        assert '"vc": false' in until(x, lambda v: isinstance(v, str) and '"want"' in v), "máy không giải mã được thì về ảnh"
