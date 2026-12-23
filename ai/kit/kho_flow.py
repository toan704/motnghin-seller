"""Kho hang (D-121): 4 tab khong tran ngang, bat tat cap nhat tai cho, tai khoan day du, kho thu cong, trang trong can giua, tu dong dong bo chi chay khi dang xem.
Chay: B=http://127.0.0.1:8096 python3 ai/kit/kho_flow.py (can admin/admin123, du lieu mau)"""
import os, json, time
from playwright.sync_api import sync_playwright
B = os.environ.get('B', 'http://127.0.0.1:8096')
bad = []
def ck(n, ok, info=''):
    print(('OK  ' if ok else 'FAIL'), n, info)
    if not ok: bad.append(n)
with sync_playwright() as p:
    rq = p.request.new_context(base_url=B); rq.post('/api/auth/login', data={'username': 'admin', 'password': 'admin123'}); st = rq.storage_state()
    br = p.chromium.launch()
    for vp, w, h in (('PC', 1280, 800), ('M390', 390, 780)):
        ctx = br.new_context(storage_state=st, viewport={'width': w, 'height': h}); pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)[:120]))
        pg.goto(B + '/'); pg.wait_for_timeout(3500); pg.evaluate("go('admin','products');pTab('cmp')"); pg.wait_for_timeout(1500)
        for t in ('nguon', 'gia', 'so', 'tay'):
            pg.evaluate(f"khTab('{t}')"); pg.wait_for_timeout(1000)
            m = pg.evaluate("()=>({hs:document.documentElement.scrollWidth>innerWidth, n:document.querySelectorAll('#khBody *').length})")
            ck(f'[{vp}] tab {t} khong tran ngang, co noi dung', (not m['hs']) and m['n'] > 5, m)
        # D-137: lam moi nen khong duoc dua vi tri cuon ve 0
        pg.evaluate("khTab('gia')"); pg.wait_for_timeout(900)
        pg.evaluate("(()=>{const w=document.querySelector('.kh-tw');w.scrollTop=140;window.__sc0=w.scrollTop})()")
        pg.evaluate("khLive()"); pg.wait_for_timeout(900); pg.evaluate("khLive()"); pg.wait_for_timeout(900)
        sc = pg.evaluate("({a:window.__sc0,b:document.querySelector('.kh-tw').scrollTop})")
        ck(f'[{vp}] lam moi nen giu vi tri cuon', sc['a'] == 0 or abs(sc['a'] - sc['b']) <= 2, sc)
        # trang trong can giua + colspan
        pg.evaluate("khTab('so')"); pg.wait_for_timeout(600); pg.evaluate("khSearch('zzzzqqqq')"); pg.wait_for_timeout(900)
        e = pg.evaluate("""()=>{const x=document.querySelector('#khBody td>.empty');if(!x)return null;const td=x.parentElement,t=td.closest('table'),tr=t.getBoundingClientRect(),r=x.getBoundingClientRect();return {cols:t.tHead.rows[0].cells.length,span:td.colSpan,dx:Math.abs((r.left+r.right)/2-(tr.left+tr.right)/2)}}""")
        ck(f'[{vp}] trang trong phu het cot va can giua', bool(e) and (e['span'] == e['cols'] or vp != 'PC') and e['dx'] < 10, e)
        if vp == 'PC':
            pg.evaluate("khTab('so')"); pg.wait_for_timeout(900)
            tr = pg.evaluate("[...document.querySelectorAll('.kh-acct')].filter(s=>s.scrollWidth>s.clientWidth+1).length")
            ck('so tai khoan: khong cat chu tai khoan', tr == 0, tr)
            pg.evaluate("khTab('so')"); pg.wait_for_timeout(900)
            tot = pg.evaluate("KHO.ledger.total"); n0 = pg.evaluate("document.querySelectorAll('.kh-tl tbody tr').length")
            if tot > 40:
                pg.evaluate("(()=>{const w=document.querySelector('.kh-tw');w.scrollTop=w.scrollHeight})()"); pg.wait_for_timeout(1200)
                n1 = pg.evaluate("document.querySelectorAll('.kh-tl tbody tr').length"); ck('so tai khoan: cuon toi dau hien toi day (khong phan trang)', n1 > n0 and not pg.query_selector('.kh-pg button'), [n0, n1, tot])
            # bat tat lac quan
            pg.evaluate("khTab('nguon')"); pg.wait_for_timeout(1200)
            sw = pg.query_selector('.kh-t tbody tr .switch')
            if sw:
                iid = pg.evaluate("document.querySelector('.kh-t tbody tr').dataset.id"); was = 'on' in (sw.get_attribute('class') or '')
                t0 = time.time(); sw.click(force=True); pg.wait_for_function(f"document.querySelector('.kh-t tbody tr .switch').classList.contains('on')!=={str(was).lower()}", timeout=1500); dt = (time.time() - t0) * 1000
                ck('bat tat doi ngay tren man (<200ms), khong tai lai', dt < 200, f'{dt:.0f}ms')
                pg.wait_for_timeout(900)
                it = [x for x in rq.get('/api/admin/items').json()['items'] if str(x['id']) == iid][0]
                ck('may chu da nhan trang thai moi', bool(it['use']) != was, it['use'])
                pg.query_selector('.kh-t tbody tr .switch').click(force=True); pg.wait_for_timeout(900)
            # kho thu cong
            pg.evaluate("khTab('tay')"); pg.wait_for_timeout(1000)
            pg.fill('#upLines', 'kf_a1@x.com|p1\nkf_a2@x.com|p2\nkf_a1@x.com|p1'); pg.wait_for_timeout(900)
            cnt = pg.inner_text('#upCnt'); ck('xem truoc: hop le va trung', 'Hợp lệ 2' in cnt and 'Trùng 1' in cnt, cnt)
            pg.click('#upGo', force=True); pg.wait_for_timeout(1500)
            L = rq.get('/api/admin/ledger?q=kf_a').json(); ck('so tai khoan co 2 dong moi nhap', L['total'] == 2, L['total'])
            # tu dong dong bo
            pg.evaluate("go('admin','products')"); pg.wait_for_timeout(500); b0 = pg.evaluate("LIVE_STATE.beats"); pg.wait_for_timeout(9500); b1 = pg.evaluate("LIVE_STATE.beats")
            ck('dang xem San pham: tu dong dong bo (>=1 nhip / 9.5s)', b1 > b0, [b0, b1])
            pg.evaluate("go('admin','dash')"); pg.wait_for_timeout(2000); b2 = pg.evaluate("LIVE_STATE.beats"); pg.wait_for_timeout(9500); b3 = pg.evaluate("LIVE_STATE.beats")
            ck('roi khoi tab: dung dong bo', b3 == b2, [b2, b3])
        ck(f'[{vp}] khong loi JS', not errs, errs[:2])
        ctx.close()
    br.close()
print('FAILS', bad)
