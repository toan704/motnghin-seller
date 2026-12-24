"""Hỗ trợ: điện thoại chỉ cuộn danh sách, nút xuống tin mới nhất không bị đè. BASE=<url> python3 ai/kit/sup_scroll.py"""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
LIST = """()=>{const e=[...document.querySelectorAll('.sp-list')].find(x=>x.offsetWidth);e.scrollTop=200;
const day=Math.abs(innerHeight-e.getBoundingClientRect().bottom)<2, app=[...document.querySelectorAll('body,.app')].every(x=>x.scrollHeight-x.clientHeight<2);
return day&&app&&(e.scrollTop>0||e.scrollHeight-e.clientHeight<2)}"""
DOWN = """()=>new Promise(r=>{const M=[...document.querySelectorAll('.sp-m')].find(x=>x.offsetWidth),d=M.querySelector('.sp-dn'),bad=[];let y=0;
const go=()=>{M._stuck=false;M.scrollTop=y;setTimeout(()=>{if(!M.classList.contains('away')){return r(bad.length===0)}const b=d.getBoundingClientRect();for(const p of [.15,.5,.85]){const t=document.elementFromPoint(b.x+b.width/2,b.y+b.height*p);if(!d.contains(t))bad.push(y)}
y+=23;y<400?go():r(bad.length===0)},190)};go()})"""
ok = n = 0
with sync_playwright() as p:
    br = p.chromium.launch()
    for u, w, go in (("admin", "admin123", "go('admin','sup')"), ("thu_baohanh", "Test1234!", "go('support')")):
        c = br.new_context()
        assert c.request.post(B + "/api/auth/login", data={"username": u, "password": w}).ok
        st = c.storage_state()
        for size in ((340, 640), (390, 760), (768, 1000), (1280, 760)):
            g = br.new_context(storage_state=st, viewport={"width": size[0], "height": size[1]}).new_page()
            g.goto(B)
            g.wait_for_timeout(2200)
            g.evaluate(go)
            g.wait_for_timeout(1300)
            res = [("danh sach", g.evaluate(LIST))]
            for i in (0, 2):
                if g.locator(".sp-back:visible").count():
                    g.locator(".sp-back:visible").first.click()
                    g.wait_for_timeout(500)
                g.locator(".sp-list:visible .sp-i").nth(i).click()
                g.wait_for_timeout(1000)
                res.append((f"nut xuong {i}", g.evaluate(DOWN)))
            for t, r in res:
                n += 1
                ok += bool(r)
                if not r:
                    print("LOI", u, size, t)
print(f"sup_scroll {ok}/{n}")
sys.exit(ok != n)
