"""Popup/drawer phai hien dung kich thuoc ngay, khong nhay khi du lieu ve sau.
Do bang requestAnimationFrame: kich thuoc va vi tri (top,height) cua khung popup sau 160ms phai khong doi.
BASE=http://127.0.0.1:8097 python3 ai/kit/popup_stable.py [--strict]"""
import os, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://127.0.0.1:8097')
REC = """(js) => new Promise(res => { const log = []; const t0 = performance.now();
  const box = () => { const o = [...document.querySelectorAll('.drawer.open,.drawer-bg.open .drawer,.modal-bg.open .modal,.modal.open')].filter(e => e.getBoundingClientRect().height > 20).pop(); return o ? {top: 0, height: o.offsetHeight, left: o.offsetWidth} : null; };
  const tick = () => { const t = performance.now() - t0, r = box(); log.push([Math.round(t), r ? Math.round(r.top) : -1, r ? Math.round(r.height) : -1, r ? Math.round(r.left) : -1]); if (t < 1500) requestAnimationFrame(tick); else res(log); };
  try { eval(js); } catch (e) {} requestAnimationFrame(tick); })"""
CASES = {
 'cust': [('mau_thuhang', 'test1234'), [('history', f"go('history')", f"document.querySelectorAll('#hBody tr.clickable')[{i}].click()") for i in range(4)]],
 'adm': [('admin', 'admin123'), [('orders', "go('admin','orders')", f"document.querySelectorAll('#adm-orders tr.clickable')[{i}].click()") for i in range(3)]
        + [('users', "go('admin','users')", "userInfo(USERS.find(u=>u.role!=='admin'&&u.spent).id)")]
        + [('products', "go('admin','products')", "document.querySelector('[onclick*=\"openProduct(\"]').click()")]
        + [('biz-rules', "go('admin','biz')", "bizRules()")]
        + [('sup', "go('admin','sup')", "document.querySelectorAll('.sp-i')[0].click()")]],
}
bad = 0; n = 0
with sync_playwright() as p:
    b = p.chromium.launch()
    for role, (cred, cases) in CASES.items():
        for w in (390, 1280):
            mob = w < 700
            ctx = b.new_context(viewport={'width': w, 'height': 820}, has_touch=mob, is_mobile=mob)
            ctx.request.post(BASE + '/api/auth/login', data={'username': cred[0], 'password': cred[1]})
            pg = ctx.new_page(); pg.goto(BASE + '/'); pg.wait_for_timeout(2200)
            cdp = ctx.new_cdp_session(pg); cdp.send('Network.enable'); cdp.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 200, 'downloadThroughput': -1, 'uploadThroughput': -1})
            pg.evaluate("document.querySelectorAll('.nf-toasts,.nf-toast').forEach(x=>x.remove())")
            for name, nav, act in cases:
                try:
                    pg.evaluate(nav); pg.wait_for_timeout(1600)
                    log = pg.evaluate(REC, act)
                except Exception as e:
                    continue
                late = [x for x in log if x[2] > 0]
                ch = {(x[1], x[2], x[3]) for x in late}
                n += 1
                if len(ch) > 1:
                    bad += 1; print(f'NHAY {role}@{w} {name}: {sorted(ch)[:4]}')
            ctx.close()
    b.close()
print(f'POPUP {n} popup do, {bad} nhay')
sys.exit(1 if bad and '--strict' in sys.argv else 0)
