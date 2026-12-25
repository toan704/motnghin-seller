"""Danh sách chọn thẳng mép với ô bấm, thông báo nổi nằm trên cùng, không nút nào còn viền mặc định của trình duyệt (D-242).
Chạy: BASE=http://127.0.0.1:8090 python3 ai/kit/pop_check.py"""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
ok, bad = 0, []
VIEWS = ["go('shop')", "go('admin','dash')", "go('admin','biz')", "bizView('sup')", "supView('iss')", "bizView('share')", "go('admin','marketing')", "go('admin','products')", "go('admin','orders')", "go('admin','tx')", "go('admin','users')", "go('admin','zalo')", "document.querySelector('#zlL .sp-i')?.click()", "go('admin','cfg')"]
RAW = "()=>[...document.querySelectorAll('button')].filter(e=>e.getClientRects().length&&/outset|inset/.test(getComputedStyle(e).borderStyle)).map(e=>e.className||e.textContent.trim().slice(0,30))"
MEASURE = "()=>{const p=document.querySelector('.cp-pop.open'),b=document.querySelector('.cp-cb[aria-expanded=true]');if(!p||!b)return null;const r=p.getBoundingClientRect(),q=b.getBoundingClientRect();return {w:r.width-q.width,x:Math.min(Math.abs(r.left-q.left),Math.abs(r.right-q.right),Math.abs(r.left-8),Math.abs(r.right-innerWidth+8)),gap:r.top>q.top?r.top-q.bottom:q.top-r.bottom,out:r.left<0||r.right>innerWidth}}"


def ck(c, m):
    global ok
    if c:
        ok += 1
    else:
        bad.append(m)
        print("LOI", m)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    for W, H in ((1440, 900), (390, 844)):
        c = br.new_context(viewport={"width": W, "height": H}, has_touch=W < 1000)
        c.request.post(B + "/api/auth/login", data={"username": "admin", "password": "admin123"})
        p = c.new_page()
        p.on("pageerror", lambda e: ck(False, f"JS {e}"))
        p.goto(B)
        p.wait_for_timeout(1600)
        for v in VIEWS:
            p.evaluate(v)
            p.wait_for_timeout(1300)
            r = p.evaluate(RAW)
            ck(not r, f"{W} {v}: nút còn viền mặc định {r[:4]}")
            t = p.evaluate("()=>{const e=document.querySelector('.nf-toasts');return e&&e.children.length?e.getBoundingClientRect().top:null}")
            ck(t is None or 40 <= t <= 72, f"{W} {v}: thông báo nổi cách đỉnh {t}")
            for i in range(min(4, p.locator(".cp-cb:visible").count())):
                p.locator(".cp-cb:visible").nth(i).evaluate("e=>e.click()")
                p.wait_for_timeout(220)
                m = p.evaluate(MEASURE)
                if m:
                    ck(m["w"] > -1 and m["x"] < 1.5 and 3 <= m["gap"] <= 6 and not m["out"], f"{W} {v} ô {i}: {m}")
                p.evaluate("CP.closePop()")
                p.wait_for_timeout(160)
    br.close()
print(f"pop_check: {ok} đạt, {len(bad)} lỗi")
sys.exit(bool(bad))
