"""Mọi bảng, danh sách dài trên máy tính phải có thanh cuộn dọc nhìn thấy được (D-272).
Chạy: BASE=http://127.0.0.1:8090 python3 ai/kit/vscroll_check.py"""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
P=["go('admin','dash')","go('admin','biz')","bizView('prod')","bizView('user')","bizView('sup')","bizView('cash')","go('admin','orders')","go('admin','tx')","go('admin','users')","userInfo(USERS.find(u=>u.role!=='admin').id)","go('admin','marketing')","MK.go('thu')","MK.go('kho')","MK.go('mau')","MK.go('gmail')","go('admin','sup')","go('admin','zalo')","go('admin','products')","document.querySelector('button.t').click()","CP.setView('sources')","openSup(SUPS[1].id)","teamSub('task')","teamSub('money')","go('admin','cfg')","cfgGo('audit')","go('history')","go('notifs')"]
JS="""()=>[...document.querySelectorAll('*')].filter(e=>{const c=getComputedStyle(e);return /auto|scroll/.test(c.overflowY)&&e.scrollHeight>e.clientHeight+4&&e.clientHeight>60&&e.checkVisibility()&&(e.querySelector('table')||e.matches('.cp-gb,.sp-list,.mt-l'))}).map(e=>[(e.id?'#'+e.id:'')+'.'+String(e.className).trim().split(/\\s+/).slice(0,2).join('.'),getComputedStyle(e).scrollbarWidth,e.offsetWidth-e.clientWidth])"""
seen, bad = set(), set()
with sync_playwright() as p:
    b=p.chromium.launch(ignore_default_args=["--hide-scrollbars"]); c=b.new_context(viewport={'width':1440,'height':700}); c.request.post(B+'/api/auth/login',data={'username':'admin','password':'admin123'}); g=c.new_page(); g.goto(B); g.wait_for_timeout(1500)
    for s in P:
        if s.startswith('go(') or 'setView' in s: g.evaluate("document.querySelectorAll('.modal-bg.open').forEach(m=>closeModal(m.id));window.closeDrawer&&closeDrawer()")
        try: g.evaluate("async()=>{"+s+"}")
        except Exception as e: print('X',s,str(e)[:80])
        g.wait_for_timeout(1200); 
        for n, w, z in g.evaluate(JS):
            seen.add(n)
            if w == 'none' or z < 4: bad.add(f'{n} {s[:30]} {w} {z}')
print(f'vscroll_check: {len(seen)} vùng cuộn, {len(bad)} thiếu thanh cuộn', sorted(bad))
sys.exit(bool(bad))
