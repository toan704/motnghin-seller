"""Phòng chung: ai đang ở đây, tiếng nói, màn hình máy chủ và quyền điều khiển (D-265).

Tiếng và hình đi qua máy chủ nên mạng nào vào được web là dùng được, không cần mở cổng hay máy chủ chuyển tiếp riêng.
An toàn: chỉ tài khoản chủ web bật chia sẻ và cho phép điều khiển. Bật từ xa thì phải có người bấm Có ở hộp hỏi trên chính máy chủ.
Mật khẩu quản trị còn yếu thì không cho bật. Ai được điều khiển đều ghi Nhật ký.
"""

import asyncio
import contextlib
import json
import struct
import time
from collections import deque
from typing import Any, Deque, Dict, List, Optional, Set

from app.core import config, security
from app.core import database as db
from app.core.errors import BizError
from app.core.events import bus
from app.services import share, teamchat
from app.services.notify import notify
from app.services.room import hands, screen

CAM = 30000  # số ghế cộng thêm chừng này là camera của người đó
KEY, FPS, AHEAD = "room", 10, 3  # AHEAD: số hình được gửi trước khi người xem báo đã nhận
VOICE = 640  # một gói tiếng: 40 mili giây, 16 kHz, mã hóa mu-law
WEAK = ("admin123", "admin", "123456", "12345678", "123456789", "password", "matkhau")
PEOPLE: Dict[int, "Seat"] = {}
FEEDS: Dict[int, screen.Feed] = {}  # màn hình (số ghế) và camera (số ghế + CAM) gửi từ trình duyệt
_st: Dict[str, Any] = {"on": False, "allow": set(), "err": "", "asking": False, "task": None}
_meet: Dict[str, Any] = {"id": 0, "at": 0, "uid": 0, "who": [], "task": None}  # cuộc họp đang diễn ra, id là thẻ trong khung trao đổi
_peek: Dict[int, Dict[int, float]] = {}  # ai đang xem trước nguồn nào, tính đến lúc nào
PEEK = 6.0
LAG = 12  # người xem chậm quá chừng này khung (0,4 giây) thì bỏ khung, chờ khung gốc mới, không để trễ dồn lại
GRACE = 40  # tải lại trang hay rớt mạng: chờ chừng này giây rồi mới coi là họp xong
_no = [0]
_tasks: Set[Any] = set()


class Seat:
    """Một cửa sổ đang mở phòng. Một người có thể mở ở hai máy."""

    def __init__(self, ws: Any, u: Dict[str, Any], sid: Optional[str] = None) -> None:
        _no[0] = _no[0] % (CAM - 1) + 1  # 0 dành cho máy chủ
        self.id, self.ws, self.uid, self.user, self.sid = _no[0], ws, u["id"], u["username"], sid
        self.voice = self.mic = self.gone = False
        self.tab = ""
        self.view: Dict[int, List[int]] = {}  # nguồn đang xem: [hình đã gửi tới, số gói đã gửi, số gói đã nhận]
        self.near: Set[int] = set()  # ghế đã nối thẳng với người này, khỏi chuyển tiếng qua máy chủ (D-290)
        self.au = False  # trình duyệt nén và giải mã được Opus
        self.vc = False  # trình duyệt giải mã được video nén
        self.hold: Set[int] = set()  # nguồn đang chờ khung hình gốc: mới xem hoặc mạng không theo kịp
        self.asked: Dict[int, bool] = {}  # nguồn của mình đang có người xem, đã báo cho trình duyệt: gửi video nén hay ảnh
        self.st: Optional[str] = None
        self.cur: Optional[bytes] = None
        self.fr: Deque[bytes] = deque()
        self.vo: Deque[bytes] = deque(maxlen=60)  # tiếng cũ hơn khoảng một giây thì bỏ
        self.wake = asyncio.Event()
        self.down: Set[Any] = set()  # phím và nút đang giữ, rời phòng thì nhả hết

    def put(self, k: str, x: Any) -> None:
        """Mỗi loại một chỗ riêng: trạng thái và con trỏ chỉ giữ bản mới nhất, hình không bao giờ bị bỏ, tiếng thì bỏ gói cũ."""
        if k in ("st", "cur"):
            setattr(self, k, x)
        else:
            getattr(self, k).append(x)
        self.wake.set()

    async def out(self) -> None:
        while True:
            await self.wake.wait()
            self.wake.clear()
            while self.st or self.vo or self.fr or self.cur:
                if self.st:
                    x, self.st = self.st, None
                    await self.ws.send_text(x)
                while self.vo:
                    await self.ws.send_bytes(self.vo.popleft())
                if self.cur:
                    x, self.cur = self.cur, None
                    await self.ws.send_bytes(x)
                if self.fr:
                    y = self.fr.popleft()
                    await (self.ws.send_text(y) if isinstance(y, str) else self.ws.send_bytes(y))


# ---------- trạng thái ----------


def boss(u: Dict[str, Any]) -> bool:
    return u["username"] == config.ADMIN_USER.strip().lower()


def _save() -> None:
    db.put_section(KEY, {"on": _st["on"], "allow": sorted(_st["allow"])})


def boot() -> None:
    """Mở lại web thì tiếp tục chia sẻ nếu trước đó đang bật: chủ web muốn màn hình luôn sẵn cho nhóm."""
    r = db.one("SELECT v FROM settings WHERE k=?", (KEY,))  # cố ý không nằm trong bộ cấu hình chung, để không ai tự cho mình quyền qua trang Cấu hình
    s = json.loads(r["v"]) if r else {}
    _st["allow"] = set(s.get("allow") or [])
    if s.get("on") and hands.ok():
        _run(True)
    m = teamchat.call_left()
    if m:  # web vừa khởi động lại giữa cuộc họp: chờ mọi người tự nối lại
        _meet.update(id=m["id"], at=m["at"], uid=m["user_id"], who=m["who"])
        _call()


def state(u: Dict[str, Any]) -> Dict[str, Any]:
    pic = {r["id"]: r for r in db.q("SELECT u.id, u.username, " + share.NAME + " name, u.picture pic FROM users u WHERE u.role='admin' AND u.blocked=0")}
    web = {s.user_id for s in bus.subs if s.is_admin}
    here: Dict[int, List[Seat]] = {}
    for s in PEOPLE.values():
        here.setdefault(s.uid, []).append(s)
    look = _looking()
    out = []
    for i, p in pic.items():
        ss = here.get(i, [])
        out.append({"id": i, "name": p["name"], "pic": p["pic"], "me": i == u["id"], "web": i in web or bool(ss), "room": bool(ss), "voice": any(s.voice for s in ss), "mic": any(s.voice and s.mic for s in ss), "cast": any(s.id in FEEDS for s in ss), "cam": next((s.id + CAM for s in ss if s.id + CAM in FEEDS), 0), "user": p["username"], "look": not any(s.voice for s in ss) and i in look, "boss": boss(p), "ctl": boss(p) or i in _st["allow"]})
    out.sort(key=lambda x: (not x["voice"], not x["room"], not x["web"], not x["me"], x["name"].lower()))
    src = ([{"id": 0, "uid": 0, "name": ""}] if _st["on"] else []) + [{"id": i, "uid": PEOPLE[i].uid, "name": pic[PEOPLE[i].uid]["name"]} for i in FEEDS if i in PEOPLE and PEOPLE[i].uid in pic]  # camera đi theo từng người, không nằm trong danh sách màn hình
    return {"people": out, "src": src, "meet": {"id": _meet["id"], "at": _meet["at"], "uid": _meet["uid"]} if _meet["id"] else None, "seats": {s.id: s.uid for s in PEOPLE.values()}, "call": {s.id: s.tab for s in PEOPLE.values() if s.voice and not s.gone}, "opus": all(s.au for s in PEOPLE.values() if s.voice and not s.gone), "share": _st["on"], "err": _st["err"], "asking": _st["asking"], "can": hands.ok(), "boss": boss(u), "ctl": _may(u)}


def _may(u: Dict[str, Any]) -> bool:
    return boss(u) or u["id"] in _st["allow"]


def tell() -> None:
    users = {r["id"]: r for r in db.q("SELECT id, username FROM users WHERE role='admin'")}
    for s in PEOPLE.values():
        if s.uid in users:
            s.put("st", json.dumps({"t": "state", "seat": s.id, **state(users[s.uid])}, ensure_ascii=False))
    bus.publish("team", {"what": "room"}, admin_only=True)


# ---------- cuộc họp ----------


def _call(now: bool = False) -> None:
    """Có người vào thì mở, hết người thì đóng. now: người cuối bấm rời nên đóng luôn, không chờ nối lại."""
    here = list(dict.fromkeys(s.uid for s in PEOPLE.values() if s.voice and not s.gone))
    if here:
        t, _meet["task"] = _meet["task"], None
        if t:
            t.cancel()
        new = [i for i in here if i not in _meet["who"]]
        if not _meet["id"]:
            _meet.update(id=teamchat.call_open(here[0]), at=db.now(), uid=here[0], who=here)
            _invite(here[0])
        elif new:
            _meet["who"] = _meet["who"] + new
            teamchat.call_save(_meet["id"], _meet["who"])
        else:
            return
        bus.publish("team", {"what": "chat", "by": here[0]}, admin_only=True)
    elif _meet["id"]:
        if now:
            _close()
        elif not _meet["task"]:
            _meet["task"] = asyncio.get_running_loop().create_task(_later())


async def _later() -> None:
    await asyncio.sleep(GRACE)
    _meet["task"] = None
    _close()


def _close() -> None:
    t = _meet["task"]
    if t:
        t.cancel()
    teamchat.call_save(_meet["id"], _meet["who"], db.now())
    _meet.update(id=0, at=0, uid=0, who=[], task=None)
    bus.publish("team", {"what": "chat", "by": 0}, admin_only=True)
    tell()


def _invite(uid: int) -> None:
    """Báo trên web cho mọi quản trị, gửi thêm thư cho người không mở web. Họp lại trong 10 phút thì không báo nữa."""
    u = db.one("SELECT " + share.NAME + " name FROM users u WHERE u.id=?", (uid,))
    web = {s.user_id for s in bus.subs} | {s.uid for s in PEOPLE.values()}
    notify("team_new", f"<b>{u['name'] if u else 'Nhóm'} đang họp</b>\nVào HĐQT để tham gia", cooldown=600, key="meet", people=[m for m in share.people(True) if m["user"] and m["user"] not in web], card={"event": "call", "title": f"{u['name'] if u else 'Nhóm'} đang họp, mời bạn vào", "lines": ["Phòng đang mở. Vào là nghe và nói được ngay."]})


# ---------- bật, tắt chia sẻ ----------


def _weak() -> List[str]:
    """Tài khoản quản trị còn mật khẩu dễ đoán, hoặc quản trị phụ còn dùng chung mật khẩu ban đầu với chủ web (đăng nhập được vào tài khoản chủ)."""
    out = []
    for r in db.q("SELECT username, pass_hash FROM users WHERE role='admin' AND blocked=0"):
        tries = WEAK if boss(r) or not config.ADMIN_PASS else (*WEAK, config.ADMIN_PASS)
        if any(security.check_password(p, r["pass_hash"]) for p in tries):
            out.append(r["username"])
    return out


async def start(u: Dict[str, Any], near: bool) -> None:
    """near: chủ web đang ngồi ngay tại máy chủ (mở bằng địa chỉ localhost) thì khỏi hỏi lại."""
    if not boss(u):
        raise BizError(403, "Chỉ chủ web bật được chia sẻ màn hình")
    if not hands.ok():
        raise BizError(400, "Web phải chạy trên máy Windows mới chia sẻ được màn hình")
    if _st["on"] or _st["asking"]:
        return
    w = await asyncio.to_thread(_weak)
    if w:
        raise BizError(400, "Đổi mật khẩu của " + ", ".join(w) + " trước, mật khẩu đang dễ đoán hoặc dùng chung")
    if not near:
        _st["asking"] = True
        tell()
        try:
            yes = await asyncio.to_thread(hands.ask, "motnghin", f"Tài khoản {u['username']} muốn chia sẻ màn hình máy này cho nhóm quản trị xem.\n\nCho phép?")
        finally:
            _st["asking"] = False
        if not yes:
            tell()
            raise BizError(400, "Trên máy chủ chưa ai bấm Có")
    _run(True)
    _save()
    db.audit(u["username"], "room.share", "on")
    notify("security", f"<b>Đang chia sẻ màn hình máy chủ</b>\n{u['username']} vừa bật")
    tell()


def stop(u: Dict[str, Any]) -> None:
    if not boss(u):
        raise BizError(403, "Chỉ chủ web tắt được chia sẻ màn hình")
    _run(False)
    _save()
    db.audit(u["username"], "room.share", "off")
    tell()


def allow(u: Dict[str, Any], uid: int, on: bool) -> None:
    if not boss(u):
        raise BizError(403, "Chỉ chủ web cho phép điều khiển")
    r = db.one("SELECT username FROM users WHERE id=? AND role='admin' AND blocked=0", (uid,))
    if not r:
        raise BizError(404, "Không tìm thấy tài khoản")
    (_st["allow"].add if on else _st["allow"].discard)(uid)
    if not on:
        for s in PEOPLE.values():
            if s.uid == uid:
                _release(s)
    _save()
    db.audit(u["username"], "room.control", r["username"], "cho phép" if on else "thôi cho phép")
    tell()


def kick(uid: int, sid: Optional[str] = None, revoke: bool = False) -> None:
    """Khóa tài khoản, đổi mật khẩu hay đăng xuất thì ra khỏi phòng ngay, không chờ. revoke: thu luôn quyền điều khiển."""
    if revoke and uid in _st["allow"]:
        _st["allow"].discard(uid)
        _save()
    for s in list(PEOPLE.values()):
        if s.uid == uid and (sid is None or s.sid == sid):
            s.gone = True
            _release(s)
            _bye(s)
    _call()


def _bye(s: Seat, code: int = 4001) -> None:
    async def go() -> None:
        with contextlib.suppress(Exception):
            await s.ws.close(code)

    with contextlib.suppress(RuntimeError):
        t = asyncio.get_running_loop().create_task(go())
        _tasks.add(t)
        t.add_done_callback(_tasks.discard)


def _run(on: bool) -> None:
    _st["on"], _st["err"] = on, ""
    t = _st["task"]
    if on and (not t or t.done()):
        _st["task"] = asyncio.get_running_loop().create_task(_film())
    if not on:
        if t:
            t.cancel()
        _st["task"] = None
        for s in PEOPLE.values():
            _release(s)


async def _film() -> None:
    """Có người xem mới chụp. Màn hình đứng yên thì chụp thưa dần để máy chủ nhẹ."""
    fr, idle, pos = screen.Frame(), 0, None
    while True:
        see = [s for s in PEOPLE.values() if 0 in s.view]
        if not see:
            await asyncio.sleep(0.4)
            continue
        t = asyncio.get_running_loop().time()
        try:
            ch = await asyncio.to_thread(lambda: fr.put(screen.grab()))
            if _st["err"]:
                _st["err"] = ""
                tell()
        except Exception as e:
            if not _st["err"]:
                _st["err"] = screen.error(e)
                tell()
            await asyncio.sleep(2)
            continue
        idle = 0 if ch else idle + 1
        for s in see:
            v = s.view.get(0)
            if v and v[1] - v[2] < AHEAD:
                ids = fr.since(v[0])
                if ids:
                    try:
                        b = await asyncio.to_thread(fr.pack, ids)
                    except Exception:  # một khung hỏng thì bỏ, không để cả màn hình tắt
                        break
                    v[0], v[1] = fr.n, v[1] + 1
                    s.put("fr", b)
        p = hands.cursor()
        if p and p != pos:
            pos = p
            for s in see:
                s.put("cur", struct.pack("<BHH", 3, int(min(1, max(0, p[0])) * 65535), int(min(1, max(0, p[1])) * 65535)))
            idle = 0
        await asyncio.sleep(max(0.02, (1 / FPS if idle < 10 else 0.4) - (asyncio.get_running_loop().time() - t)))


def _pump(s: Seat, i: int) -> None:
    """Gửi cho một người xem phần còn thiếu của một màn hình chia sẻ từ trình duyệt."""
    f, v = FEEDS.get(i), s.view.get(i)
    if f and v and v[1] - v[2] < AHEAD:
        ids = f.since(v[0])
        if ids:
            v[0], v[1] = f.n, v[1] + 1
            s.put("fr", f.pack(ids))


def _wanted() -> None:
    """Báo người chia sẻ có ai đang xem không, không ai xem thì trình duyệt của họ thôi gửi."""
    for i in FEEDS:
        s = PEOPLE.get(i % CAM)
        see = [o for o in PEOPLE.values() if i in o.view]
        on, vc = bool(see) or bool(_looking(i)), bool(see) and all(o.vc for o in see) and not _looking(i)
        if s and (on != (i in s.asked) or (on and s.asked[i] != vc)):
            if on:
                s.asked[i] = vc
            else:
                s.asked.pop(i, None)
            s.put("fr", json.dumps({"t": "want", "on": on, "vc": vc, "cam": i > CAM}))


def _key(i: int, slow: bool = False) -> None:
    """Xin người gửi một khung hình gốc, hoặc báo giảm tốc độ vì có người xem không theo kịp."""
    s = PEOPLE.get(i % CAM)
    if s and i in s.asked:
        s.put("fr", json.dumps({"t": "key", "slow": slow, "cam": i > CAM}))


def video(s: Seat, b: bytes) -> None:
    """Một khung video nén: chuyển thẳng cho người đang xem, không giữ lại. Gói: loại 7, 1 là camera, 1 là khung gốc, cỡ hình, dữ liệu."""
    i, key = s.id + (CAM if b[1:2] == b"\x01" else 0), b[2:3] == b"\x01"
    f = FEEDS.get(i)
    if s.gone or not f or not 8 < len(b) < 2_000_000:
        return
    f.tile = {}
    out = struct.pack("<BHB", 7, i, key) + b[3:]
    for o in PEOPLE.values():
        v = o.view.get(i)
        if not v or not o.vc:
            continue
        lag = v[1] - v[2]
        if i in o.hold:
            if not key or lag >= LAG // 2:
                continue
            o.hold.discard(i)
        elif lag >= LAG:
            o.hold.add(i)
            _key(i, True)
            continue
        v[1] += 1
        o.put("fr", out)

def _looking(i: Optional[int] = None) -> Set[int]:
    t = time.monotonic()
    return {u for k, d in _peek.items() if i is None or k == i for u, at in d.items() if at > t}


async def peek(u: Dict[str, Any], i: int) -> bytes:
    """Ảnh nhỏ của một màn hình hay camera, cho quản trị xem trước khi vào họp. Người đang họp thấy ai đang xem."""
    f = FEEDS.get(i)
    if not f and not (i == 0 and _st["on"]):
        raise BizError(404, "Không còn chia sẻ")
    was = _looking()
    _peek.setdefault(i, {})[u["id"]] = time.monotonic() + PEEK
    _wanted()

    def over() -> None:
        for k in list(_peek):
            _peek[k] = {a: b for a, b in _peek[k].items() if b > time.monotonic()}
            if not _peek[k]:
                del _peek[k]
        _wanted()
        if u["id"] not in _looking():
            tell()

    asyncio.get_running_loop().call_later(PEEK + 0.1, over)
    if u["id"] not in was:
        tell()
    if not f:
        try:
            return await asyncio.to_thread(lambda: screen.small(screen.grab()))
        except Exception as e:  # máy chủ đang khóa màn hình
            raise BizError(404, screen.error(e)) from e
    if not f.tile:
        raise BizError(404, "Chưa có hình")
    return await asyncio.to_thread(f.thumb, dict(f.tile), f.size)


def _drop(s: Seat, i: int) -> bool:
    s.asked.pop(i, None)
    return bool(FEEDS.pop(i, None))


def frame(s: Seat, b: bytes) -> None:
    i = s.id + (CAM if b[0] == 5 else 0)
    f = FEEDS.get(i)
    if s.gone or not f:
        return
    if f.put(b):
        for o in PEOPLE.values():
            _pump(o, i)
    s.put("fr", json.dumps({"t": "fack", "cam": i > CAM}))


# ---------- một người trong phòng ----------


def _release(s: Seat) -> None:
    for x in list(s.down):
        with contextlib.suppress(Exception):
            hands.button(x, False) if isinstance(x, int) else hands.key(x, False)
    s.down.clear()


def _act(s: Seat, d: Dict[str, Any]) -> None:
    """Một thao tác chuột hoặc phím từ người điều khiển."""
    k = d.get("k")
    if k in ("m", "d", "u"):
        x, y = float(d.get("x") or 0), float(d.get("y") or 0)
        if 0 <= x <= 1 and 0 <= y <= 1:
            hands.move(x, y)
        b = d.get("b")
        if k != "m" and b in (0, 1, 2):
            hands.button(b, k == "d")
            (s.down.add if k == "d" else s.down.discard)(b)
    elif k == "w":
        hands.wheel(max(-1200, min(1200, int(d.get("dy") or 0))), max(-1200, min(1200, int(d.get("dx") or 0))))
    elif k in ("kd", "ku"):
        c = str(d.get("c") or "")
        if c in hands.VK:
            hands.key(c, k == "kd")
            (s.down.add if k == "kd" else s.down.discard)(c)
    elif k == "t":
        hands.text(str(d.get("s") or "")[:2000])
    elif k == "up":
        _release(s)


def got(s: Seat, d: Dict[str, Any]) -> bool:
    """Tin dạng chữ từ trình duyệt. Trả True khi trạng thái phòng đổi."""
    t = d.get("t")
    if s.gone:
        return False
    if t == "ping":  # trình duyệt dò xem đường truyền còn sống không
        s.put("fr", '{"t": "pong"}')
        return False
    if t == "sig":  # chuyển lời mời nối thẳng giữa hai người đang họp, máy chủ không đọc nội dung
        o = PEOPLE.get(d["to"]) if isinstance(d.get("to"), int) else None
        if o and s.voice and o.voice and not o.gone and o.uid != s.uid and len(o.fr) < 200:
            o.put("fr", json.dumps({"t": "sig", "from": s.id, "tab": s.tab, "d": d.get("d")}))
    elif t == "near":
        s.near = {i for i in (d.get("ids") or [])[:24] if isinstance(i, int)}
    elif t == "ack":
        i = d.get("i") if isinstance(d.get("i"), int) else 0
        v = s.view.get(i)
        if v:
            v[2] = min(v[1], v[2] + 1)
            _pump(s, i)
            if i in s.hold and v[1] - v[2] == LAG // 3:
                _key(i)
    elif t == "key":
        i = d.get("i")
        if isinstance(i, int) and i in s.view:
            s.hold.add(i)
            _key(i)
    elif t == "in":
        if _st["on"] and 0 in s.view and _may({"id": s.uid, "username": s.user}):
            _act(s, d)
    elif t == "voice":
        was = s.voice
        s.au = bool(d.get("au"))
        s.voice, s.mic = bool(d.get("on")), bool(d.get("mic")) and bool(d.get("on"))
        if not s.voice:  # rời cuộc họp thì tắt camera và thôi xem camera người khác
            _drop(s, s.id + CAM)
            s.view = {i: v for i, v in s.view.items() if i < CAM}
            _drop(s, s.id)
            _wanted()
        _call(now=was and not s.voice)  # chỉ người đang họp bấm rời mới đóng ngay; cửa sổ vừa mở lại báo "chưa vào" thì không
        return True
    elif t == "view":
        ids = [i for i in (d.get("ids") or [])[:24] if isinstance(i, int) and (i < CAM or s.voice)]  # camera chỉ người đang họp mới xem được
        s.vc = bool(d.get("vc"))
        s.hold = set(ids)
        s.view = {i: [0, 0, 0] for i in ids}  # xem lại từ đầu thì gửi đủ hình, tránh sót ô
        if 0 not in s.view:
            _release(s)
        for i in ids:
            _pump(s, i)
        _wanted()
        for i in ids:
            _key(i)
    elif t == "cast":
        if d.get("on") and s.voice and s.id not in FEEDS:
            _drop(s, s.id)
            FEEDS[s.id] = screen.Feed(s.id)
            db.audit(s.user, "room.cast", "on")
            return True
        if not d.get("on") and _drop(s, s.id):
            return True
    elif t == "cam":
        i = s.id + CAM
        if d.get("on") and s.voice and i not in FEEDS:
            _drop(s, i)
            FEEDS[i] = screen.Feed(i)
            return True
        if not d.get("on") and _drop(s, i):
            return True
    return False


def speak(s: Seat, b: bytes) -> None:
    """Chuyển tiếng nói cho mọi người khác đang nghe."""
    if b[0] == 8:  # Opus: 1 byte nguồn (0 giọng, 1 tiếng hệ thống) rồi dữ liệu
        on = s.id in FEEDS if b[1:2] == b"\x01" else s.mic
        if s.gone or not s.voice or not on or not 3 <= len(b) <= 4000:
            return
        out = struct.pack("<BH", 8, s.id + (CAM if b[1] == 1 else 0)) + b[2:]
        for o in PEOPLE.values():
            if o.voice and o.au and o.uid != s.uid and s.id not in o.near:
                o.put("vo", out)
        return
    sys = b[0] == 6  # tiếng hệ thống của màn hình đang chia sẻ, đi như một giọng riêng
    if s.gone or not s.voice or len(b) != VOICE + 1 or not (s.id in FEEDS if sys else b[0] == 1 and s.mic):
        return
    out = struct.pack("<BH", 1, s.id + (CAM if sys else 0)) + b[1:]
    for o in PEOPLE.values():
        if o.voice and o.uid != s.uid and s.id not in o.near:
            o.put("vo", out)


async def join(ws: Any, u: Dict[str, Any], sid: Optional[str], tab: str = "") -> None:
    s = Seat(ws, u, sid)
    s.tab = tab
    for o in list(PEOPLE.values()):  # cùng một tab nối lại khi đường cũ còn treo: gỡ ghế cũ ngay, khỏi thành người thừa
        if tab and o.tab == tab and o.uid == s.uid:
            o.gone = True
            _release(o)
            PEOPLE.pop(o.id, None)
            FEEDS.pop(o.id, None)
            FEEDS.pop(o.id + CAM, None)
            _bye(o, 1000)
    PEOPLE[s.id] = s

    async def guard() -> None:
        while True:  # phiên hết hạn thì ra khỏi phòng; khóa và đăng xuất đã có kick() làm ngay
            await asyncio.sleep(10)
            w = security.session_user(sid)
            if not w or w["role"] != "admin":
                await ws.close(4001)
                return

    tasks = [asyncio.create_task(s.out()), asyncio.create_task(guard())]
    tell()
    try:
        while True:
            m = await ws.receive()
            if m["type"] == "websocket.disconnect":
                break
            if m.get("bytes"):
                (video if m["bytes"][0] == 7 else frame if m["bytes"][0] in (4, 5) else speak)(s, m["bytes"])
            elif m.get("text"):
                with contextlib.suppress(ValueError, TypeError, OSError):
                    d = json.loads(m["text"][:40000])  # lời mời nối thẳng dài khoảng 12.000 chữ
                    if isinstance(d, dict) and got(s, d):
                        tell()
    finally:
        PEOPLE.pop(s.id, None)
        FEEDS.pop(s.id, None)
        FEEDS.pop(s.id + CAM, None)
        _wanted()
        _release(s)
        for t in tasks:
            t.cancel()
        _call()
        tell()
