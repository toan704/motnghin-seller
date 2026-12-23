"""Chụp lại ảnh hướng dẫn ở Câu hỏi thường gặp từ chính giao diện đang chạy: cắt đúng vùng cần xem, khoanh nút cần bấm.
Chạy sau mỗi lần đổi giao diện: BASE=http://127.0.0.1:8090 CUST_U=thu_tatca CUST_P=Test1234! python3 ai/kit/guide_shots.py"""
import io
import os
import pathlib

from PIL import Image
from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
U, PW, NAME = os.environ.get("CUST_U", "thu_tatca"), os.environ.get("CUST_P", "Test1234!"), os.environ.get("SHOP", "Một nghìn")
OUT = pathlib.Path(__file__).resolve().parents[2] / "frontend/static/img/guide"
CSS = "html{--x:1} *,*::before,*::after{animation:none;transition:none} .nf-toasts,.ct-dock,.social-dock,#socialDock,.tour,.tour-r{display:none} .gs-r{position:fixed;z-index:9999;border-radius:12px;box-shadow:0 0 0 2.5px #d14706,0 0 0 8px rgba(209,71,6,.16);pointer-events:none}"
RING = """([s, n]) => { document.querySelectorAll('.gs-r').forEach(e => e.remove()); if (!s) return; const e = [...document.querySelectorAll(s)].filter(x => x.checkVisibility())[n || 0], r = e.getBoundingClientRect(), i = document.createElement('i'); i.className = 'gs-r'; i.style.cssText = `left:${r.left - 4}px;top:${r.top - 4}px;width:${r.width + 8}px;height:${r.height + 8}px`; document.body.append(i); }"""
BRAND = """n => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT), l = []; while (w.nextNode()) l.push(w.currentNode); l.forEach(x => { const s = x.data.trim(); if (s === 'motnghin') x.data = n; else if (/^(Giao đủ ngay|Nguồn |Sắp hết hàng)/.test(s)) x.data = 'Tài khoản giao ngay sau khi thanh toán.'; }); }"""
# Ảnh hướng dẫn không được chứa mã QR và số tài khoản quét được
HIDE = """() => { const m = document.querySelector('#modalQr'); m.querySelectorAll('canvas, img, .tp-qrimg svg').forEach(e => { if (e.getBoundingClientRect().width > 90) e.style.filter = 'blur(7px)'; }); const w = document.createTreeWalker(m, NodeFilter.SHOW_TEXT), l = []; while (w.nextNode()) l.push(w.currentNode); l.forEach(x => { if (/^\\d{8,}$/.test(x.data.trim())) x.data = '0123 456 789'; }); }"""


def shot(pg, name, ring=None, box=None, clip=None, n=0):
    """box: chụp quanh phần tử này; clip: vùng cố định."""
    pg.add_style_tag(content=CSS)
    pg.evaluate(BRAND, NAME)
    pg.evaluate(RING, [ring, n])
    if box:
        r = pg.evaluate("s => { const r = [...document.querySelectorAll(s)].filter(x => x.checkVisibility())[0].getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; }", box)
        clip = (max(0, r[0]), max(0, r[1]), r[2], r[3])
    vw, vh = pg.viewport_size["width"], pg.viewport_size["height"]
    x, y, w, h = clip
    raw = pg.screenshot(clip={"x": x, "y": y, "width": min(w, vw - x), "height": min(h, vh - y)})
    im = Image.open(io.BytesIO(raw)).convert("RGB")
    im.save(OUT / f"{name}.webp", quality=84, method=6)
    print(name, im.size, (OUT / f"{name}.webp").stat().st_size // 1024, "KB")


OUT.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    br = p.chromium.launch()
    rq = p.request.new_context(base_url=B)
    rq.post("/api/auth/login", data={"username": U, "password": PW})
    V = {"viewport": {"width": 1000, "height": 760}, "device_scale_factor": 2}
    g = br.new_context(**V).new_page()
    g.goto(B)
    g.wait_for_timeout(2600)
    shot(g, "v2-login", ".btn-signin, #tbar .btn-primary, .shop-top .btn-primary", clip=(440, 0, 560, 250))
    g.evaluate("openAuth('register')")
    g.wait_for_timeout(700)
    g.evaluate("document.activeElement && document.activeElement.blur()")
    shot(g, "v2-register", box="#modalAuth .modal")
    pg = br.new_context(storage_state=rq.storage_state(), **V).new_page()
    pg.goto(B)
    pg.wait_for_timeout(2600)
    pg.evaluate("go('shop')")
    pg.wait_for_timeout(700)
    pg.evaluate("(()=>{let g=document.querySelector('#shopGrid'),s=g;while((s=s.parentElement)&&!(s.scrollHeight>s.clientHeight+5&&/auto|scroll/.test(getComputedStyle(s).overflowY)));(s||document.scrollingElement).scrollTop+=g.getBoundingClientRect().top-150})()")
    pg.wait_for_timeout(500)
    top = pg.evaluate("document.querySelector('#shopGrid .pcard').getBoundingClientRect().top")
    shot(pg, "v2-product", "#shopGrid .pcard", clip=(200, max(0, top - 60), 800, 380))
    pg.evaluate("document.querySelector('#shopGrid .pcard').click()")
    pg.wait_for_timeout(900)
    shot(pg, "v2-buy", "#modalBuy .btn-primary", box="#modalBuy .modal")
    pg.evaluate("closeModal('modalBuy');go('history')")
    pg.wait_for_timeout(900)
    shot(pg, "v2-history", '#rail .rl[aria-label="Lịch sử"]', clip=(0, 0, 1000, 420))
    pg.evaluate("go('topup')")
    pg.wait_for_timeout(700)
    pg.evaluate("document.querySelectorAll('.tp-pre')[3].click()")
    pg.wait_for_timeout(500)
    shot(pg, "v2-topup", "#tpGo", clip=(0, 0, 760, 420))
    pg.click("#tpGo")
    pg.wait_for_timeout(1500)
    pg.evaluate(HIDE)
    shot(pg, "v2-qr", None, box="#modalQr .modal")
    pg.evaluate("closeModal('modalQr');go('support')")
    pg.wait_for_timeout(1000)
    shot(pg, "v2-support", "#spNewBtnU", clip=(0, 0, 760, 380))
    pg.evaluate("supNew()")
    pg.wait_for_timeout(700)
    if pg.locator(".sp-o:not(.dis):not(.on)").count():
        pg.locator(".sp-o:not(.dis):not(.on)").first.click()
        pg.wait_for_timeout(400)
    pg.fill("#spReason", "Tài khoản báo sai mật khẩu")
    shot(pg, "v2-request", ".sp-page .sp-fa .btn-primary", clip=(0, 0, 1000, 560))
    pg.evaluate("supBack()")
    pg.wait_for_timeout(400)
    pg.evaluate("document.querySelector('#spListU .sp-i').click()")
    pg.wait_for_timeout(900)
    shot(pg, "v2-chat", "#spIn", clip=(190, 0, 810, 760))
    br.close()
