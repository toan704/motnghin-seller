"""Mọi dải tab, dải lọc nằm ngang bị tràn trên điện thoại phải vuốt được bằng tay thật và cuộn tới nút cuối (D-263)."""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://localhost:8090")
PAGES = [("Marketing", "go('admin','marketing')", ["send", "thu", "kho", "mau", "gmail"]), ("Kinh doanh", "go('admin','biz')", []), ("Nhóm", "go('admin','team')", []), ("Sản phẩm", "go('admin','products')", []), ("Đơn", "go('admin','orders')", []), ("Khách", "go('admin','users')", []), ("Cấu hình", "go('admin','cfg')", []), ("Zalo", "go('admin','zalo')", []), ("Hỗ trợ", "go('admin','sup')", []), ("Lịch sử", "go('history')", []), ("Cửa hàng", "go('shop')", []), ("API", "go('api')", [])]
FIND = """()=>[...document.querySelectorAll('*')].filter(e=>{const s=getComputedStyle(e),r=e.getBoundingClientRect();return e.scrollWidth-e.clientWidth>3&&r.width>60&&r.height>20&&r.height<90&&r.top>=0&&r.top<innerHeight-20&&s.visibility!=='hidden'&&e.children.length>1&&[...e.children].some(c=>c.matches('button,a,.c-dd,.cp-cb,.cp-act'))&&!e.closest('[hidden]')}).map((e,i)=>{e.dataset.strip=i;const r=e.getBoundingClientRect();return{i,x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,o:getComputedStyle(e).overflowX,n:(e.id?'#'+e.id:'')+'.'+String(e.className).slice(0,40),over:e.scrollWidth-e.clientWidth}})"""


def main():
    bad = n = 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w in (320, 360, 390, 768):
            c = b.new_context(viewport={"width": w, "height": 800}, has_touch=True, is_mobile=True, device_scale_factor=1)
            c.request.post(B + "/api/auth/login", data={"username": "admin", "password": "admin123"})
            pg = c.new_page()
            pg.goto(B)
            pg.wait_for_timeout(1500)
            cdp = c.new_cdp_session(pg)
            for name, js, subs in PAGES:
                pg.evaluate(js)
                pg.wait_for_timeout(700)
                for sub in subs or [""]:
                    if sub:
                        pg.evaluate(f"MK.go('{sub}')")
                        pg.wait_for_timeout(500)
                    for s in pg.evaluate(FIND):
                        n += 1
                        x0, x1 = s["x"] + s["w"] * 0.38, s["x"] - s["w"] * 0.38
                        for _ in range(4):
                            cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": s["y"]}]})
                            for k in range(1, 9):
                                cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x0 + (x1 - x0) * k / 8, "y": s["y"]}]})
                                pg.wait_for_timeout(12)
                            cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
                            pg.wait_for_timeout(40)
                        left = pg.evaluate(f"(()=>{{const e=document.querySelector('[data-strip=\"{s['i']}\"]');return e?e.scrollWidth-e.clientWidth-e.scrollLeft:0}})()")
                        if left > 3:
                            bad += 1
                            print(f"FAIL {w}px {name} {sub} {s['n']} tràn {s['over']}px, vuốt xong còn kẹt {left:.0f}px, overflow-x {s['o']}")
            c.close()
        b.close()
    print(f"{n} dải tràn, {bad} dải vuốt không tới cuối")
    # kéo bằng chuột và lăn chuột trên cửa sổ hẹp cũng phải cuộn được
    with sync_playwright() as p:
        b = p.chromium.launch()
        c = b.new_context(viewport={"width": 360, "height": 800})
        c.request.post(B + "/api/auth/login", data={"username": "admin", "password": "admin123"})
        pg = c.new_page()
        pg.goto(B)
        pg.wait_for_timeout(1500)
        pg.evaluate("go('admin','biz')")
        pg.wait_for_timeout(700)
        at = lambda: pg.evaluate("document.getElementById('bizTabs').scrollLeft")  # noqa: E731
        y = pg.evaluate("(()=>{const r=document.getElementById('bizTabs').getBoundingClientRect();return r.top+r.height/2})()")
        on = pg.evaluate("document.querySelector('#bizTabs .on').textContent")
        pg.mouse.move(300, y)
        pg.mouse.down()
        pg.mouse.move(120, y, steps=8)
        pg.mouse.up()
        a = at()
        same = pg.evaluate("document.querySelector('#bizTabs .on').textContent") == on
        pg.evaluate("document.getElementById('bizTabs').scrollLeft=0")
        pg.mouse.wheel(0, 200)
        pg.wait_for_timeout(200)
        w = at()
        print(f"kéo chuột cuộn {a:.0f}px, lăn chuột {w:.0f}px, kéo không bấm nhầm tab: {same}")
        bad += not (a > 20 and w > 20 and same)
        b.close()
    sys.exit(bool(bad))


main()
