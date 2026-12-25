"""Bấm tiêu đề màn quản trị phải mở đúng video hướng dẫn (D-203).
Đo: tiêu đề không đổi con trỏ, màu, gạch chân khi rê; popup hiện, video chạy, đúng đoạn của tab; đóng là dừng hẳn; không tràn khung ở PC, tablet, điện thoại.
Chạy: BASE=http://127.0.0.1:8090 python3 ai/kit/help_check.py"""
import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
OK, BAD = [0], []


def ck(c, m):
    if c:
        OK[0] += 1
    else:
        BAD.append(m)
        print("LOI", m)


IX = json.loads((Path(__file__).resolve().parents[2] / "backend/app/help/index.json").read_text(encoding="utf-8"))


def at(tab, k):
    """Thứ tự đoạn của một tab con, đọc từ mục lục video nên dựng lại video không phải sửa ở đây."""
    return next((i for i, x in enumerate(IX[tab]["parts"]) if x["k"] == k), 0)


CASES = [("biz", "#adm-biz .card-hdr h2", "", "biz", 0), ("biz", "#adm-biz .card-hdr h2", "bizView('sup')", "biz", at("biz", "sup")), ("orders", "#adm-orders h2", "", "orders", 0), ("tx", "#adm-tx h2", "", "tx", 0),
         ("users", "#adm-users h2", "", "users", 0), ("marketing", "#adm-marketing :is(.card-hdr, .cp-hdr) h2", "MK.go('kho')", "marketing", at("marketing", "kho")), ("biz", "#adm-biz .card-hdr h2", "bizView('share');teamSub('task')", "biz", at("biz", "task")), ("products", "#cpV-p .cp-hdr h2", "", "products", 0), ("cfg", "#adm-cfg > .card > .card-hdr h2", "cfgGo('bank')", "cfg", at("cfg", "bank")), ("dash", "RAIL", "", "dash", 0), ("sup", "RAIL", "", "sup", 0)]
STY = "e=>{const c=getComputedStyle(e);return [c.cursor,c.color,c.textDecorationLine,c.backgroundColor].join('|')}"

with sync_playwright() as pw:
    # Chromium thử không có bộ giải mã H.264: khi đó chỉ kiểm popup và đường dẫn, bỏ phần phát
    br = pw.chromium.launch()
    for W, H in ((1440, 900), (820, 1180), (390, 844)):
        c = br.new_context(viewport={"width": W, "height": H}, has_touch=W < 1000)
        c.request.post(B + "/api/auth/login", data={"username": "admin", "password": "admin123"})
        p = c.new_page()
        p.goto(B)
        p.wait_for_timeout(1500)
        for sub, sel, js, tab, n in CASES:
            nm = f"{W} {sub} {js}"
            p.evaluate(f"go('admin','{sub}')")
            p.wait_for_timeout(1300)
            if js:
                p.evaluate(js)
                p.wait_for_timeout(700)
            if sel == "RAIL":
                e = p.locator("#rail .rl.on").first
                if not e.count() or not e.is_visible():
                    continue
            else:
                e = p.locator(sel).first
                if not e.is_visible():
                    continue
                a = e.evaluate(STY)
                e.hover()
                ck(a == e.evaluate(STY), nm + ": tiêu đề đổi giao diện khi rê")
            e.click()
            try:
                p.wait_for_selector("#modalGuide .hp-m video", timeout=4000)
            except Exception:
                ck(False, nm + ": không mở popup")
                continue
            p.wait_for_timeout(700)
            v = p.evaluate("()=>{const v=document.querySelector('#modalGuide video'),m=document.querySelector('.hp-m').getBoundingClientRect(),b=[...document.querySelectorAll('.hp-l button')];return {src:v.src,t:v.currentTime,rs:v.readyState,err:v.error&&v.error.code,fit:m.left>=0&&m.right<=innerWidth+.5&&m.top>=0&&m.bottom<=innerHeight+.5,on:b.findIndex(x=>x.classList.contains('on')),n:b.length,s:b.map(x=>+x.dataset.s),small:b.filter(x=>x.offsetHeight<32).length,fs:!!(v.requestFullscreen||v.webkitEnterFullscreen)}}")
            ck(f"/{tab}.mp4" in v["src"], nm + ": sai video " + v["src"])
            ck(v["fit"] and not v["small"] and v["fs"], f"{nm}: khung {v}")
            if v["rs"] and v["n"]:
                ck(v["on"] == n and abs(v["t"] - v["s"][n]) < 3, f"{nm}: sai đoạn {v}")
            p.evaluate("window._v=document.querySelector('#modalGuide video')")
            p.keyboard.press("Escape")
            p.wait_for_timeout(500)
            ck(p.evaluate("!document.querySelector('#modalGuide.open') && (_v.paused)"), nm + ": đóng rồi mà video còn chạy")
        c.close()
    br.close()
print(f"help_check: {OK[0]} đạt, {len(BAD)} lỗi")
sys.exit(1 if BAD else 0)
