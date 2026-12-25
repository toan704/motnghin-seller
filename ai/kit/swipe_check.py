"""Hàng tab cuộn ngang trên điện thoại (REG 24/12): vuốt tới đâu phải nằm yên ở đó, chỉ tự đưa vào giữa khi đổi tab."""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
P = [("Kinh doanh", "go('admin','biz');bizView('share')", "#bizTabs"), ("Marketing", "go('admin','marketing')", "#mkTabs"), ("Cấu hình", "go('admin','cfg')", ".cf-s"), ("Hỗ trợ", "go('sup')", ".utabs")]
bad = n = 0
with sync_playwright() as p:
    br = p.chromium.launch(args=["--no-sandbox"])
    for w in (340, 390):
        c = br.new_context(viewport={"width": w, "height": 844}, has_touch=True, is_mobile=True)
        c.request.post(B + "/api/auth/login", data={"username": "admin", "password": os.environ.get("ADMIN_PASS", "admin123")})
        g = c.new_page()
        g.goto(B + "/")
        g.wait_for_timeout(2500)
        for name, js, sel in P:
            g.evaluate(js)
            g.wait_for_timeout(1200)
            for to in (0, 60, 9999):
                r = g.evaluate("""([s,to])=>{const e=[...document.querySelectorAll(s)].find(x=>x.offsetWidth&&x.scrollWidth>x.clientWidth+1);if(!e)return null;e.scrollLeft=to;const a=e.scrollLeft;
                  document.body.classList.toggle('x-swipe');const d=document.createElement('i');document.body.append(d);setTimeout(()=>d.remove(),90);window.__sw=[e,a];return a}""", [sel, to])
                if r is None:
                    break
                g.wait_for_timeout(450)
                now = g.evaluate("__sw[0].scrollLeft")
                n += 1
                if abs(now - r) > 1:
                    bad += 1
                    print("SAI", name, w, f"vuốt tới {r} bị kéo về {now}")
    br.close()
print(f"swipe {n - bad}/{n}")
sys.exit(1 if bad or not n else 0)
