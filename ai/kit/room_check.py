"""Thử Phòng chung bằng trình duyệt thật với màn hình giả (không đụng chuột phím của máy đang chạy). Tự mở máy chủ riêng ở cổng 8096 và thư mục dữ liệu tạm.
Đo: ba khổ màn không tràn, hình hiện, người được phép mới điều khiển được, rút quyền là mất ngay, hai người nói chuyện nghe thấy nhau, ra trang khác vẫn còn nút mic, báo lỗi kèm ảnh.
Chạy: python3 ai/kit/room_check.py [thư mục ảnh]"""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT, PORT = Path(__file__).resolve().parents[2], 8096
B = f"http://localhost:{PORT}"

if "--serve" in sys.argv:
    sys.path.insert(0, str(ROOT / "backend"))
    from PIL import Image, ImageDraw

    from app.services.room import hands, hub, screen

    pos, log = [0.5, 0.5], open(os.environ["DATA_DIR"] + "/tay.log", "a", buffering=1)

    def _move(x, y):
        pos[:] = [x, y]
        log.write("move\n")

    hands.ok, hands.cursor, hands.ask, hands.move = (lambda: True), (lambda: tuple(pos)), (lambda *a: True), _move
    for _k in ("button", "wheel", "key", "text"):
        setattr(hands, _k, lambda *a, k=_k: log.write(f"{k} {a}\n"))

    def _grab():
        im = Image.new("RGB", (1920, 1080), "#2b5f8a")
        d = ImageDraw.Draw(im)
        d.rectangle((260, 120, 1500, 860), fill="#fff")
        d.rectangle((1700, 1000, 1700 + int(time.time()) % 200, 1040), fill="#f2b84b")
        return im

    screen.grab, hub._weak = _grab, (lambda: [])
    import uvicorn

    from app.main import app

    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")
    sys.exit()

from playwright.sync_api import sync_playwright  # noqa: E402

shots = next((a for a in sys.argv[1:] if not a.startswith("-")), "")
ok, bad = [0], []


def ck(c, m, x=""):
    if c:
        ok[0] += 1
    else:
        bad.append(m)
        print("LOI", m, x)


tmp = tempfile.mkdtemp(prefix="phong-")
srv = subprocess.Popen([sys.executable, __file__, "--serve"], env={**os.environ, "DATA_DIR": tmp, "ADMIN_USER": "admin", "ADMIN_PASS": "admin123"})
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(B, timeout=1)
            break
        except OSError:
            time.sleep(0.5)
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--autoplay-policy=no-user-gesture-required", "--auto-select-desktop-capture-source=Entire screen", "--auto-accept-this-tab-capture"])

        def user(n, pw, w=1440, h=860):
            c = br.new_context(viewport={"width": w, "height": h}, permissions=["microphone", "camera"], has_touch=w < 1000)
            c.request.post(B + "/api/auth/login", data={"username": n, "password": pw})
            g = c.new_page()
            g.on("pageerror", lambda e: ck(False, f"{n} {w} lỗi mã", str(e)[:160]))
            g.goto(B)
            g.wait_for_timeout(1500)
            g.evaluate("teamSub('chat')")
            g.wait_for_timeout(1800)
            return g

        def snap(g, n):
            if shots:
                g.screenshot(path=f"{shots}/{n}.png")

        a = user("admin", "admin123")
        uid = a.evaluate("API.post('/api/admin/users',{username:'phu1',password:'matkhau-phu-1',role:'admin'}).then(x=>x.id)")
        snap(a, "1-chua-chia-se")
        a.evaluate("roomShare(true)")
        a.wait_for_timeout(2000)
        f = user("phu1", "matkhau-phu-1")
        ck(f.evaluate("!!document.querySelector('.rm-q.ok canvas')"), "người thứ hai thấy hình")
        ck(not f.query_selector(".rm-c"), "chưa cho phép thì không có nút Điều khiển")
        a.evaluate(f"API.post('/api/admin/team/room/allow',{{id:{uid},on:true}})")
        f.wait_for_timeout(500)
        f.click(".rm-c")
        r = f.evaluate("(()=>{const r=document.querySelector('#rmG [data-s=\"0\"] canvas').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
        ck(abs(r[2] / r[3] - 16 / 9) < 0.02, "hình đúng tỉ lệ", r)
        f.mouse.click(r[0] + r[2] / 4, r[1] + r[3] / 2)
        f.keyboard.type("abc")
        f.keyboard.press("Control+A")
        f.mouse.wheel(0, 200)
        f.wait_for_timeout(500)
        lg = (Path(tmp) / "tay.log").read_text()
        ck(all(x in lg for x in ("move", "button (0, True)", "button (0, False)", "text ('b',)", "key ('KeyA', True)", "wheel (-200, 0)")), "chuột, phím, chữ, cuộn tới máy chủ", lg[-200:])
        a.evaluate("roomVoice(true)")
        f.evaluate("roomVoice(true)")
        a.wait_for_timeout(2500)
        ck(a.evaluate(f"document.querySelector('.rm-u[data-u=\"{uid}\"]').classList.contains('talk')"), "nghe được người kia, viền xanh khi đang nói")
        snap(a, "2-dang-noi")
        f.click(".rm-nb >> nth=1")
        a.click(".rm-nb >> nth=1")
        a.wait_for_timeout(2500)
        cam = "[...document.querySelectorAll('.rm-u.ok')].map(e=>{const c=e.querySelector('canvas');return c?[c.width,c.getContext('2d').getImageData(c.width/2,c.height/2,1,1).data[1]]:'toi'})"
        x = a.evaluate(cam)
        ck(len(x) == 2 and "toi" in x and any(i != "toi" and i[0] > 100 for i in x), "hai camera, thấy mình và người kia", x)
        ck(a.evaluate("(()=>{const m=document.querySelector('.rm-nv').getBoundingClientRect(),t=[...document.querySelectorAll('.rm-u')].map(e=>e.getBoundingClientRect());return m.bottom<=innerHeight+1&&t.every(r=>r.bottom<=m.top+1&&r.width>100)})()"), "ô người và thanh nút không đè nhau")
        fr = "(()=>{const c=document.querySelector('.rm-u canvas'),g=c.getContext('2d');window._n=0;let o='';const t=setInterval(()=>{const k=g.getImageData(0,0,c.width,c.height).data.reduce((a,b,i)=>i%97?a:(a*31+b)|0,7);if(k!==o){o=k;_n++}},25);return new Promise(r=>setTimeout(()=>{clearInterval(t);r(_n)},3000))})()"
        n = a.evaluate(fr)
        ck(n >= 15, "camera mượt, từ 5 hình mỗi giây", n)
        print("camera", round(n / 3, 1), "hình mỗi giây")
        snap(a, "5-hop-camera")
        m = user("admin", "admin123", 390, 800)
        m.evaluate("roomVoice(true)")
        m.wait_for_timeout(1800)
        ck(m.evaluate("(()=>{const t=document.getElementById('tcT').getBoundingClientRect(),q=document.getElementById('tcM');return t.bottom<=innerHeight+1&&q.clientHeight>60&&document.scrollingElement.scrollWidth<=innerWidth})()"), "390 đang họp vẫn nhắn tin được")
        snap(m, "6-hop-390")
        m.context.close()
        a.evaluate("roomShare(false)")
        a.evaluate("document.querySelector('#modalMsg.open .btn-danger, #modalMsg.open .btn-primary')?.click()")
        a.wait_for_timeout(1200)
        snap(a, "7-hop-khong-man-hinh")
        a.evaluate("roomShare(true)")
        a.wait_for_timeout(800)
        f.click(".rm-nb >> nth=1")
        a.wait_for_timeout(700)
        ck(a.evaluate("document.querySelectorAll('.rm-u canvas').length") == 0, "tắt camera là mất ngay")
        a.evaluate("go('admin','orders')")
        a.wait_for_timeout(1000)
        ck(a.evaluate("!!document.querySelector('.rc.in .rc-m.on')"), "ra trang khác vẫn thấy đang họp, còn nút mic")
        ck('nói' in a.inner_text('.rcS') or 'người' in a.inner_text('.rcS'), 'biết ai đang nói', a.inner_text('.rcS'))
        snap(a, '8-trang-khac')
        ck(a.evaluate("(()=>{const e=document.querySelector('.rc.in .rc-v');return e&&e.offsetWidth>150})()"), 'đang họp ở trang khác vẫn có khung xem')
        a.evaluate("window.dispatchEvent(new Event('online'))")
        a.context.set_offline(True)
        a.wait_for_timeout(600)
        a.context.set_offline(False)
        a.wait_for_timeout(3500)
        ck(a.evaluate("roomIn()") and 'nối lại' not in a.inner_text('.rcS'), 'rớt mạng rồi có lại thì vẫn trong cuộc họp')
        a.reload()
        a.wait_for_timeout(4500)
        ck(a.evaluate("!!document.querySelector('.rc.in .rc-m.on')"), 'tải lại trang vẫn trong cuộc họp, mic như cũ')
        a.evaluate("teamSub('chat')")
        a.wait_for_timeout(1500)
        ck(a.evaluate("[...document.querySelectorAll('.tc-c header span')].filter(e=>/họp/i.test(e.textContent)).length") == 1, 'tải lại không sinh thẻ họp thứ hai')
        ck(a.evaluate("document.querySelectorAll('.rm-u.ok').length") >= 1, 'camera tự bật lại')
        g2 = user('admin', 'admin123')
        g2.evaluate("go('admin','orders')")
        g2.wait_for_timeout(900)
        ck(g2.evaluate("!!document.querySelector('.rc:not(.in) .btn')"), 'người chưa vào thấy đang họp và nút Vào ở mọi trang')
        snap(g2, '9-nguoi-ngoai')
        g2.wait_for_timeout(2500)
        ck(g2.evaluate("!!document.querySelector('.rc-v .rm-sh.ok')?.naturalWidth"), 'xem trước hình ngay ở thanh bên')
        snap(g2, '9-nguoi-ngoai')
        g2.evaluate("teamSub('chat')")
        g2.wait_for_timeout(2500)
        ck(g2.evaluate("!!document.querySelector('.rm-t .rm-go')&&[...document.querySelectorAll('button')].filter(e=>e.offsetWidth&&/^Vào( họp)?$/.test(e.textContent.trim())).length===1&&[...document.querySelectorAll('.rm-u .rm-sh.ok')].length>0"), 'vào phòng thấy trước camera và nút Vào họp')
        snap(g2, '10-truoc-khi-vao')
        g2.context.close()
        g3 = user('admin', 'admin123', 390, 800)
        g3.evaluate("go('admin','orders')")
        g3.wait_for_timeout(2800)
        ck(g3.evaluate("(()=>{const r=document.querySelector('.rail > .rc').getBoundingClientRect(),i=document.querySelector('.rail > .rc .rm-sh.ok'),m=document.querySelector('#adm-orders').getBoundingClientRect(),b=document.querySelector('.rail > .rc .btn').getBoundingClientRect();return !!i&&r.right<=innerWidth&&b.right<=innerWidth&&m.top>=r.bottom-1})()"), 'điện thoại có dải xem trước dưới thanh trên, không đè nội dung')
        snap(g3, '11-dien-thoai-xem-truoc')
        g3.context.close()

        a.evaluate("teamSub('chat');roomVoice(false)")
        a.wait_for_timeout(800)
        ck(not a.evaluate("roomIn()"), "rời là ra khỏi cuộc họp")
        a.evaluate(f"API.post('/api/admin/team/room/allow',{{id:{uid},on:false}})")
        f.wait_for_timeout(500)
        ck(f.evaluate("!document.querySelector('.rm-c')&&!document.querySelector('.rm-s.ctl')"), "rút quyền là mất ngay")
        # người phụ chia sẻ màn hình của mình: giả một luồng hình vì trình duyệt thử không có màn hình thật
        f.evaluate("""()=>{const c=document.createElement('canvas');c.width=1280;c.height=720;const g=c.getContext('2d');let n=0;setInterval(()=>{g.fillStyle='#57a773';g.fillRect(0,0,1280,720);g.fillStyle='#fff';g.font='80px Arial';g.fillText('Man hinh phu '+(n++),200,300)},300);navigator.mediaDevices.getDisplayMedia=async()=>c.captureStream(8);window._g=c}""")
        f.evaluate("roomCast({})")
        a.wait_for_timeout(2500)
        ck(a.evaluate("document.querySelectorAll('.rm-q.ok').length") == 2, "xem hai màn hình cùng lúc", a.evaluate("document.getElementById('rmG').innerHTML.length"))
        px = "(()=>{const c=[...document.querySelectorAll('#rmG [data-s]')].find(e=>e.dataset.s!=='0').querySelector('canvas');return [...c.getContext('2d').getImageData(20,20,1,1).data].slice(0,3)})()"
        ck(abs(a.evaluate(px)[1] - 167) < 12, "đúng hình của người phụ", a.evaluate(px))
        snap(a, "4-hai-man-hinh")
        a.click(".rm-z >> nth=1")
        a.wait_for_timeout(700)
        ck(a.evaluate("document.querySelectorAll('.rm-q').length") == 1, "bấm vào là phóng to một màn hình")
        a.evaluate("roomOne(null)")
        f.evaluate("roomCast({})")
        a.wait_for_timeout(800)
        ck(a.evaluate("document.querySelectorAll('.rm-q').length") == 1, "tắt là mất ngay")
        # dữ liệu mới về không dựng lại phòng
        a.evaluate("document.getElementById('rmA').dataset.x='1';admShow('team')")
        a.wait_for_timeout(900)
        ck(a.evaluate("document.getElementById('rmA').dataset.x") == "1", "dữ liệu mới về không dựng lại phòng")
        for w, h in ((1440, 860), (820, 1100), (390, 800), (320, 640)):
            g = user("admin", "admin123", w, h)
            for k in ("chat", "cal", "money"):
                g.evaluate(f"teamSub('{k}')")
                g.wait_for_timeout(700)
                d = g.evaluate("[document.scrollingElement.scrollWidth-innerWidth,[...document.querySelectorAll('.rm-hd,.rm-t,.tw,.tk-p')].filter(e=>e.offsetWidth&&e.scrollWidth>e.clientWidth+1).map(e=>e.className)]")
                ck(d[0] <= 1 and not d[1], f"{w} {k} không tràn", d)
                snap(g, f"{w}-{k}")
            if w < 1000:
                g.evaluate("teamSub('chat')")
                g.wait_for_timeout(500)
                ck(g.evaluate("(()=>{const t=document.getElementById('tcT').getBoundingClientRect(),m=document.getElementById('tcM');return t.bottom<=innerHeight+1&&m.clientHeight>60})()"), f"{w} ô nhắn tin nằm trong màn, còn chỗ đọc tin")
                ck(g.evaluate("[...document.querySelectorAll('.tc-q .btn')].every(b=>b.querySelector('svg').getBoundingClientRect().width>9&&b.getBoundingClientRect().right<=innerWidth)&&document.querySelectorAll('.tc-q .btn').length===4||!document.querySelector('.tc-q').offsetHeight&&!!document.querySelector('.rm.call')"), f"{w} bốn nút đủ icon, không bị cắt")
            g.context.close()
        f.evaluate("teamSub('chat')")
        f.wait_for_timeout(700)
        f.click('[data-k="md:bug"]')
        f.fill("#tcT", "Bấm Lưu không có gì xảy ra")
        f.set_input_files("#tcI", {"name": "a.png", "mimeType": "image/png", "buffer": f.screenshot()})
        f.wait_for_timeout(300)
        f.click("#tcS")
        f.wait_for_timeout(1200)
        ck(f.evaluate("document.querySelectorAll('.tc-c.rd .tc-p img').length") == 1 and any(Path(tmp).glob("bao-loi/1/mo-ta.md")), "báo lỗi ngay trong ô chat, có thẻ kèm ảnh và tệp mô tả")
        f.click('[data-k="md:task"]')
        f.click(".tc-w .tk-c >> nth=0")
        f.fill("#tcT", "Đăng bài mới")
        f.click("#tcS")
        f.wait_for_timeout(1000)
        f.click('[data-k="md:meet"]')
        f.type("#tcAt", "2030")
        f.fill("#tcT", "Chốt giá")
        f.click("#tcS")
        f.wait_for_timeout(1000)
        ck(f.evaluate("[document.querySelectorAll('.tc-c.bl').length,document.querySelectorAll('.tc-c.vi').length,!!V0()]".replace(",!!V0()", "")) == [1, 1], "thêm công việc, đặt lịch họp ngay trong ô chat")
        ck(f.evaluate("!document.querySelector('.nb,.tc-s')&&document.querySelector('#hdT b').textContent==='1'"), "không thanh thừa, số việc nằm cạnh icon")
        f.click(".tc-do[data-tk]")
        f.wait_for_timeout(900)
        ck(f.evaluate("document.querySelectorAll('.tc-do[data-tk]').length") == 0, "bấm Xong ngay trên thẻ")
        f.click("#hdB")
        f.wait_for_timeout(900)
        ck(f.evaluate("document.querySelectorAll('.wk-pop .wk-r').length===1&&document.querySelectorAll('.wk-pop .utabs button').length===3"), "bấm icon lỗi là hiện popup đúng loại")
        f.evaluate("workPick('done')")
        f.wait_for_timeout(300)
        ck(f.evaluate("document.querySelectorAll('.wk-pop .wk-r.done').length") == 1, "xem lại việc đã xong trong popup")
        f.keyboard.press("Escape")
        f.wait_for_timeout(400)
        snap(f, "3-bao-loi")
        br.close()
finally:
    srv.terminate()
print(f"room_check: {ok[0]} đạt, {len(bad)} lỗi")
sys.exit(bool(bad))
