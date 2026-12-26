"""Màn có bảng dài thì chỉ bảng cuộn, khung ngoài và cả trang đứng yên (D-274). Dò mọi màn quản trị, trang khách ở nhiều khổ máy tính, kể cả màn thấp.
Chạy: BASE=http://127.0.0.1:8090 python3 ai/kit/nest_check.py"""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
ADM = ["go('admin','dash')", "go('admin','biz')", "bizView('prod')", "bizView('user')", "bizView('sup')", "document.querySelectorAll('.su-b button')[1].click()", "document.querySelectorAll('.su-b button')[2].click()", "bizView('cash')", "go('admin','orders')", "go('admin','tx')", "go('admin','users')", "go('admin','marketing')", "MK.go('thu')", "MK.go('kho')", "MK.go('mau')", "MK.go('gmail')", "go('admin','sup')", "go('admin','zalo')", "go('admin','products')", "CP.setView('sources')", "teamSub('chat')", "teamSub('task')", "teamSub('money')", "go('admin','cfg')", "cfgGo('audit')"]
CUS = ["go('history')", "go('notifs')", "go('topup')", "go('support')"]
JS = """()=>{const S=[...document.querySelectorAll('*')].filter(e=>{if(!e.checkVisibility()||e.clientHeight<60||e.scrollHeight<=e.clientHeight+4)return false;return /auto|scroll/.test(getComputedStyle(e).overflowY)||e===document.scrollingElement});
const n=e=>e===document.scrollingElement?'trang':(e.id?'#'+e.id:'')+'.'+String(e.className).trim().split(/\\s+/).slice(0,2).join('.');const o=[];
S.forEach(a=>S.forEach(b=>{if(a!==b&&a.contains(b)&&!b.matches('textarea'))o.push(n(a)+' '+(a.scrollHeight-a.clientHeight)+'px > '+n(b)+' cao '+b.clientHeight)}));
document.querySelectorAll('table').forEach(t=>{if(!t.checkVisibility()||t.offsetHeight<innerHeight*.6)return;let e=t.parentElement;while(e&&!S.includes(e))e=e.parentElement;if(e&&(e===document.scrollingElement||e.scrollHeight-t.offsetHeight>90&&e.querySelectorAll('table').length===1))o.push('bang cuon theo '+n(e)+' thua '+(e.scrollHeight-t.offsetHeight))});return o}"""
n, bad = 0, []
with sync_playwright() as p:
    b = p.chromium.launch()
    for who, pw, L in (("admin", "admin123", ADM), ("thu_nhieudon", "Test1234!", CUS)):
        for W, H in ((1568, 662), (1366, 640), (1440, 860), (1920, 950)):
            c = b.new_context(viewport={"width": W, "height": H})
            c.request.post(B + "/api/auth/login", data={"username": who, "password": pw})
            g = c.new_page()
            g.goto(B)
            g.wait_for_timeout(1300)
            for s in L:
                try:
                    g.evaluate("async()=>{" + s + "}")
                except Exception as e:
                    bad.append(f"{W} {s} {str(e)[:80]}")
                    continue
                g.wait_for_timeout(800)
                n += 1
                for x in sorted(set(g.evaluate(JS))):
                    bad.append(f"{W}x{H} {s[-34:]}: {x}")
            c.close()
print("\n".join(bad))
print(f"nest_check: {n} màn, {len(bad)} lỗi")
sys.exit(bool(bad))
