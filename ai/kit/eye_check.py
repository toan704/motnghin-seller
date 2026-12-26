#!/usr/bin/env python3
"""Mắt người dùng (D-181): dò lỗi nhìn thấy được trên mọi màn, PC, tablet, điện thoại.
  CHONG   hai dòng chữ đè lên nhau             CAT     chữ bị cắt mà không có dấu ... hoặc không có chú thích đầy đủ
  TRONG   tiêu đề cột trong suốt khi cuộn      DAM     chữ đậm hơn 600                    FONT  chữ lạc phông
  LAP     cùng một số tiền hiện từ 3 lần trong phần đầu trang      DOCK  nút liên hệ, thông báo che nút bấm
Dùng: BASE=http://127.0.0.1:8090 python3 ai/kit/eye_check.py [--shots thư_mục]"""
import os, sys, pathlib
from playwright.sync_api import sync_playwright
B = os.environ.get('BASE', 'http://127.0.0.1:8090'); Z = "go('admin','biz')"; U = "(await API.get('/api/admin/users?from=0')).users.find(x=>x.username.startsWith('thu_')&&x.balance>0).id"
SH = pathlib.Path(sys.argv[sys.argv.index('--shots') + 1]) if '--shots' in sys.argv else None
if SH: SH.mkdir(parents=True, exist_ok=True)
A = [('dash', "go('admin','dash')", ''), ('bizov', Z, "pickRange('30d');bizView('ov')"), ('bizprod', Z, "bizView('prod')"), ('bizuser', Z, "bizView('user')"), ('bizsup', Z, "bizView('sup')"), ('bizcash', Z, "bizView('cash')"),
     ('orders', "go('admin','orders')", "pickRange('30d')"), ('tx', "go('admin','tx')", ''), ('users', "go('admin','users')", ''), ('sup', "go('admin','sup')", "document.querySelectorAll('#spListA .sp-i')[1]?.click()"), ('products', "go('admin','products')", ''), ('ds-nguon', "go('admin','products')", "document.querySelector('#adm-products .cp-cb').click()"), ('ds-khach', "go('admin','orders')", "document.querySelector('#adm-orders .c-dd-btn').click()"), ('cfg', "go('admin','cfg')", ''), ('notifs', "go('notifs')", ''),
     ('p-src', Z, "bzDrill('sup',(SUPS.find(s=>s.name=='Kho Sao Mai')||SUPS[1]).id)"), ('p-wal', Z, 'srcWallets()'), ('p-user', Z, f"bzDrill('user',{U})"), ('p-info', "go('admin','users')", f"userInfo({U})"),
     ('p-order', "go('admin','orders')", "openOrder((await API.get('/api/admin/orders?from=0&to=1999999999&size=200')).rows.sort((a,b)=>b.qty-a.qty)[0].code,true)")]
C = [('shop', "go('shop')", ''), ('history', "go('history')", ''), ('support', "go('support')", "document.querySelectorAll('.sp-l .sp-i')[0]?.click()"), ('topup', "go('topup')", ''), ('api', "go('api')", "apiTo('order')"), ('account', "go('account')", '')]
JS = r"""() => { const out = []; for (const m of document.querySelectorAll('.cp-pop.open, .c-dd.open .c-dd-menu')) { const M = m.getBoundingClientRect(), q = m.querySelector('input'); if (q && q.offsetWidth && q.parentElement.offsetHeight < 30) out.push('CAT ô tìm trong danh sách chọn bị ép'); for (const s of m.querySelectorAll('.cp-mi, .c-dd-item')) { const r = document.createRange(); r.selectNodeContents(s); if (s.offsetWidth && r.getBoundingClientRect().right > M.right - 4 && ![...s.querySelectorAll('*')].some(x => getComputedStyle(x).textOverflow === 'ellipsis')) { out.push('CAT mục dài ' + s.innerText.slice(0, 30)); break; } } }
 const over = [...document.querySelectorAll('.drawer-bg.open > .drawer, .modal-bg.open > .modal')].pop(), root = over || document.querySelector('.view.active');
 const cut = e => { for (let p = e; p; p = p.parentElement) { const c = getComputedStyle(p); if (/hidden|auto|scroll|clip/.test(c.overflowX + c.overflowY)) { const r = p.getBoundingClientRect(); return r; } } return { left: 0, top: 0, right: innerWidth, bottom: innerHeight }; };
 const T = [], w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); let n; const tx = s => '"' + s.trim().replace(/\s+/g, ' ').slice(0, 32) + '"';
 while (n = w.nextNode()) { if (!n.data.trim()) continue; const e = n.parentElement; if (!e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) || e.closest('svg, option, script, style, .bz-hb, [aria-hidden="true"]')) continue; const g = document.createRange(); g.selectNodeContents(n); const c = cut(e); for (const r of g.getClientRects()) { const q = { l: Math.max(r.left, c.left), t: Math.max(r.top, c.top), r: Math.min(r.right, c.right), b: Math.min(r.bottom, c.bottom) }; if (q.r - q.l > 3 && q.b - q.t > 6 && q.t < innerHeight && q.b > 0) T.push({ ...q, e, s: n.data, full: r }); }
  const s = getComputedStyle(e); if (+s.fontWeight > 600) out.push('DAM ' + s.fontWeight + ' ' + tx(n.data)); if (!/Inter|mono|Menlo|Consolas/i.test(s.fontFamily)) out.push('FONT ' + tx(n.data)); }
 for (let i = 0; i < T.length; i++) for (let j = i + 1; j < T.length; j++) { const a = T[i], b = T[j]; if (a.e === b.e || a.e.contains(b.e) || b.e.contains(a.e)) continue; const x = Math.min(a.r, b.r) - Math.max(a.l, b.l), y = Math.min(a.b, b.b) - Math.max(a.t, b.t); if (x > 4 && y > 5) { const top = q => { const el = document.elementFromPoint((Math.max(a.l, b.l) + Math.min(a.r, b.r)) / 2, (Math.max(a.t, b.t) + Math.min(a.b, b.b)) / 2); return el; }, el = top(); const th = q => q.closest('thead, .bz-tb th, header, .card-hdr, .pg-hd, .sp-dnw, .adm-bar, .cp-hdr, .ad-nav, .am-s, .modal-foot, .dw-foot, tfoot'); if (th(a.e) || th(b.e)) continue; out.push('CHONG ' + tx(a.s) + ' x ' + tx(b.s)); } }
 for (const e of root.querySelectorAll('button, td, th, b, small, span, h1, h2, h3, h4, p')) { if (!e.offsetWidth || !e.checkVisibility() || !e.childNodes.length || ![...e.childNodes].some(x => x.nodeType === 3 && x.data.trim())) continue; const c = getComputedStyle(e); if (/hidden|clip/.test(c.overflowX) && e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 4) { if (c.textOverflow !== 'ellipsis' && c.webkitLineClamp === 'none') out.push('CAT ' + tx(e.textContent)); else if (/^[+−-]?[\d.]+đ$/.test(e.textContent.trim())) out.push('CAT tiền ' + tx(e.textContent)); } }
 for (const e of root.querySelectorAll('thead th')) { const c = getComputedStyle(e); if (!e.offsetWidth || c.position !== 'sticky') continue; const f = x => { const k = getComputedStyle(x).backgroundColor; return k !== 'rgba(0, 0, 0, 0)' && !/, 0?\.\d+\)$/.test(k); }; if (!f(e) && !f(e.parentElement) && !f(e.closest('thead'))) { out.push('TRONG ' + tx(e.textContent)); break; } }
 const M = {}; T.filter(q => q.t < innerHeight * .55 && !q.e.closest('table, .bz-l, dl, .sp-l, .p-card, .pp-c, .nf-list')).forEach(q => { const m = q.s.trim().match(/^[+−-]?\d[\d.]{4,}đ$/); if (m) M[m[0].replace(/^\+/, '')] = (M[m[0].replace(/^\+/, '')] || 0) + 1; }); for (const k in M) if (M[k] > 2) out.push('LAP ' + k + ' x' + M[k]);
 if (!over) for (const d of document.querySelectorAll('.ct-dock a, .ct-dock button, .nf-t')) { if (!d.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue; const r = d.getBoundingClientRect(); if (r.width < 8 || innerWidth < 901) continue; for (const b of root.querySelectorAll('button, a, input')) { const q = b.getBoundingClientRect(); if (q.width && q.left < r.right - 3 && q.right > r.left + 3 && q.top < r.bottom - 3 && q.bottom > r.top + 3 && b.checkVisibility() && document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2) && d.contains(document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2))) { out.push('DOCK che ' + tx(b.innerText || b.getAttribute('aria-label') || '')); break; } } }
 return [...new Set(out)].slice(0, 8); }"""
bad = n = 0
with sync_playwright() as p:
    st = {}
    for r, u, q in (('a', 'admin', 'admin123'), ('c', os.environ.get('CUS','thu_tatca'), 'Test1234!')):
        x = p.request.new_context(base_url=B); x.post('/api/auth/login', data={'username': u, 'password': q}); st[r] = x.storage_state()
    br = p.chromium.launch()
    for w, h in ((1700, 920), (1366, 768), (820, 1180), (393, 852)):
        for r, L in (('a', A), ('c', C)):
            pg = br.new_context(storage_state=st[r], viewport={'width': w, 'height': h}, has_touch=w < 900, is_mobile=w < 900).new_page(); pg.on('pageerror', lambda e: print('SAI JS', w, str(e)[:160])); pg.goto(B); pg.wait_for_timeout(2600)
            for nm, js, ac in L:
                try:
                    pg.evaluate("closeDrawer();document.querySelectorAll('.modal-bg.open').forEach(m=>closeModal(m.id))"); pg.evaluate(js); pg.wait_for_timeout(700)
                    if ac: pg.evaluate('async()=>{' + ac + '}')
                    pg.wait_for_timeout(1300); l = pg.evaluate(JS)
                    if SH: pg.screenshot(path=str(SH / f'{w}_{nm}.png'))
                except Exception as e: l = ['LOI ' + str(e)[:120]]
                n += 1; bad += bool(l)
                for x in l: print('SAI', w, nm + ':', x)
print(f'{n - bad}/{n} dat'); sys.exit(bool(bad))
