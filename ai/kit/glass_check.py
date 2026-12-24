"""Gương mờ (D-201): bật tắt chỉ đổi nền, không xê dịch bố cục; lớp nổi có làm mờ. BASE=<url> python3 ai/kit/glass_check.py"""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
POP = "[...document.querySelectorAll('.modal,.drawer')].filter(e=>e.offsetWidth&&getComputedStyle(e.parentElement).visibility!='hidden').pop()"
BOX = "()=>{const P=" + POP + ";return P?[P,...P.querySelectorAll('*')].map(e=>{const r=e.getBoundingClientRect();return [r.x,r.y,r.width,r.height].map(Math.round).join()}).join('|'):''}"
SEE = "()=>{const P=" + POP + ",s=getComputedStyle(P);return s.backdropFilter.includes('blur')&&/\\/ 0\\.\\d+\\)|, 0\\.\\d+\\)/.test(s.backgroundColor)}"
ok = n = 0
with sync_playwright() as p:
    br = p.chromium.launch()
    for u, w, steps in (("admin", "admin123", ["go('admin','biz');bizView('sup')|#bizMain tbody tr"]), ("thu_baohanh", "Test1234!", ["go('shop')|.pcard"])):
        c = br.new_context()
        assert c.request.post(B + "/api/auth/login", data={"username": u, "password": w}).ok
        for size in ((390, 800), (820, 1100), (1280, 800)):
            g = br.new_context(storage_state=c.storage_state(), viewport={"width": size[0], "height": size[1]}).new_page()
            g.goto(B)
            g.wait_for_timeout(2200)
            for s in steps:
                js, sel = s.split("|")
                g.evaluate(js)
                g.wait_for_timeout(1200)
                g.locator(sel + ":visible").first.click()
                g.wait_for_timeout(1100)
                g.evaluate("GLASS.set(false,60)")
                a = g.evaluate(BOX)
                for lv in (0, 100):
                    g.evaluate(f"GLASS.set(true,{lv})")
                    for t, r in (("bo cuc", g.evaluate(BOX) == a and a), ("lam mo", g.evaluate(SEE))):
                        n += 1
                        ok += bool(r)
                        if not r:
                            print("LOI", u, size, lv, t)
print(f"glass_check {ok}/{n}")
sys.exit(ok != n)
