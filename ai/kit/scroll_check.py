#!/usr/bin/env python3
"""Bảng dài thì cuộn trong bảng, không cuộn cả trang (D-178). Cần dữ liệu lớn: trial_big.create().
  TRANG  cả trang còn cuộn trên PC          DAU   tiêu đề cột trôi theo khi cuộn bảng
  DE     thanh, nút đè lên dòng cuối bảng    DINH  thẻ dính hoặc đè lên khối ngay dưới (hở dưới 12px)
  HUT   bảng không chạm đáy khung (hở hơn 40px)
Dùng: BASE=http://127.0.0.1:8090 python3 ai/kit/scroll_check.py"""
import os, sys
from playwright.sync_api import sync_playwright
B = os.environ.get('BASE', 'http://127.0.0.1:8090'); Z = "go('admin','biz')"
U = "(await API.get('/api/admin/users?from=0')).users.filter(x=>x.username!='admin').sort((a,b)=>(b.orders||0)-(a.orders||0))[0].id"
A = [('tong quan', "go('admin','dash')", ''), ('don hang', "go('admin','orders')", "pickRange&&pickRange('30d')"), ('giao dich', "go('admin','tx')", "pickRange('30d')"), ('khach hang', "go('admin','users')", ''), ('san pham', "go('admin','products')", ''),
     ('kd san pham', Z, "pickRange('30d');bizView('prod')"), ('kd khach', Z, "bizView('user')"), ('kd nguon', Z, "bizView('sup')"),
     ('popup nguon', Z, "bzDrill('sup',(SUPS.find(s=>s.name=='Kho Sao Mai')||SUPS[1]).id)"), ('popup vi nguon', Z, 'srcWallets()'), ('popup khach', Z, f"bzDrill('user',{U})"), ('popup thong tin khach', "go('admin','users')", f"userInfo({U})"),
     ('popup don', "go('admin','orders')", "openOrder((await API.get('/api/admin/orders?from=0&to=1999999999&size=300')).rows.sort((a,b)=>b.qty-a.qty)[0].code,true)")]
C = [('nap tien', "go('topup')", ''), ('lich su', "go('history')", ''), ('api', "go('api')", "apiTo('order')")]
JS = """async () => { const out = [], over = document.querySelector('.drawer-bg.open > .drawer, .modal-bg.open > .modal'), root = over || document.querySelector('.view.active');
 const vis = e => { const r = e.getBoundingClientRect(); return r.width > 40 && r.height > 40; }, sc = [root, ...root.querySelectorAll('*')].filter(e => vis(e) && /auto|scroll/.test(getComputedStyle(e).overflowY) && e.scrollHeight > e.clientHeight + 4), nm = e => (e.id ? '#' + e.id : '.' + String(e.className).trim().split(/\\s+/).slice(0, 3).join('.')) + ' ' + e.scrollHeight + '/' + e.clientHeight;
 if (innerWidth > 900 && document.scrollingElement.scrollHeight > innerHeight + 4) out.push('TRANG document ' + document.scrollingElement.scrollHeight);
 for (const e of root.querySelectorAll('.kpi-row, .sa, .bz-g, .pg-card, .bz-c, .sa-i')) { const s = e.nextElementSibling; if (!s || !vis(e) || !vis(s) || parseFloat(getComputedStyle(e.matches('.sa, .bz-g, .kpi-row') && e.firstElementChild || e).borderBottomWidth) < 1 || getComputedStyle(s).position === 'absolute') continue; const a = e.getBoundingClientRect(), b = s.getBoundingClientRect(); if (b.top >= a.top + 8 && b.left < a.right && b.right > a.left && b.top - a.bottom < 12 && !e.matches('.sum-row')) out.push('DINH ' + nm(e) + ' cách ' + nm(s) + ' ' + Math.round(b.top - a.bottom) + 'px'); }
 if (innerWidth > 900) for (const e of sc) { const t = e.querySelector('table'), kids = sc.some(x => x !== e && e.contains(x)); if (kids) out.push('TRANG ' + nm(e)); if (!t || e.closest('.pp-x,.pp-a') || kids) continue; const th = t.tHead && t.tHead.offsetHeight ? t.tHead.rows[0].cells[0] : null; if (th) { const y = th.getBoundingClientRect().top - e.getBoundingClientRect().top; e.scrollTop = 160; await new Promise(r => requestAnimationFrame(r)); const y2 = th.getBoundingClientRect().top - e.getBoundingClientRect().top; if (e.scrollTop > 20 && (y2 < -1 || y2 > y + 1)) out.push('DAU ' + nm(e) + ' lệch ' + Math.round(y2)); }
  if (!e.isConnected) continue; e.scrollTop = 1e6; await new Promise(r => setTimeout(r, 350)); if (!e.isConnected) continue; e.scrollTop = 1e6; await new Promise(r => requestAnimationFrame(r)); const l = [...e.querySelectorAll('tbody tr')].filter(x => x.offsetHeight).pop(); if (l) { const r = l.getBoundingClientRect(), q = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); if (q && !l.contains(q) && !q.closest('.nf-toasts,.ct-dock')) out.push('DE ' + nm(e) + ' bởi ' + (q.className || q.tagName)); }
  const b = (over ? root : document.querySelector('.main')).getBoundingClientRect().bottom - e.getBoundingClientRect().bottom; if (!over && b > (innerWidth < 1025 ? 110 : 48) && !e.closest('[data-v="sup"]')) out.push('HUT ' + nm(e) + ' hở ' + Math.round(b)); e.scrollTop = 0; }
 return out; }"""
bad = n = 0
with sync_playwright() as p:
    st = {}
    for r, u, q in (('a', 'admin', 'admin123'), ('c', os.environ.get('CUS','thu_tatca'), 'Test1234!')):
        x = p.request.new_context(base_url=B); x.post('/api/auth/login', data={'username': u, 'password': q}); st[r] = x.storage_state()
    br = p.chromium.launch()
    for w, h in ((1700, 920), (1366, 768), (1024, 768), (393, 852)):
        for r, L in (('a', A), ('c', C)):
            pg = br.new_context(storage_state=st[r], viewport={'width': w, 'height': h}).new_page(); pg.goto(B); pg.wait_for_timeout(2600)
            for nm, js, ac in L:
                pg.evaluate("closeDrawer();document.querySelectorAll('.modal-bg.open').forEach(m=>closeModal(m.id))"); pg.evaluate(js); pg.wait_for_timeout(700)
                if ac: pg.evaluate('async()=>{' + ac + '}'); pg.wait_for_timeout(1300)
                l = pg.evaluate(JS); n += 1; bad += bool(l)
                for x in l: print('SAI', w, nm + ':', x)
print(f'{n - bad}/{n} dat'); sys.exit(bool(bad))
