#!/usr/bin/env python3
"""Đi thử như người dùng, khoảng 2 phút: bấm thật vào từng luồng chính trên PC, tablet, điện thoại, đo các lỗi mắt thấy ngay.
  CLIP   chữ chạm hoặc tràn mép dòng, thẻ, nút       SMALL  popup nhập liệu hẹp hơn 520px trên PC
  SEL    bấm vào dòng mà không thấy đang chọn         BACK   trang chi tiết không có nút quay lại hoặc quay lại sai
  WIDE   tràn ngang                                   LEFT   nội dung không bắt đầu ở mép trái
  EDGE   điện thoại: đường kẻ chạy sát mép màn hình   JUMP   lọc xong trang nhảy khỏi chỗ đang xem
  CHE    icon liên hệ che nút trong bảng              HUT    khung hỗ trợ không chạm đáy màn hình
  GAP    quản trị trống bên phải   ROLL bảng không cuộn riêng   TOUR hộp hướng dẫn đè   MENU ô nền ở menu   CHAT sai thứ tự tin
  TONE   chỉ số dùng màu cam của nút bấm              FONT   trong một trang chi tiết, dòng tiến trình to hơn chữ thường
Ảnh từng bước nằm ở thư mục OUT (mặc định /tmp/user_view) để người duyệt nhìn lại.
Dùng: BASE=http://127.0.0.1:8090 python3 ai/kit/user_view.py [--only tên]"""
import os, sys, pathlib
from playwright.sync_api import sync_playwright
B = os.environ.get('BASE', 'http://127.0.0.1:8090'); OUT = pathlib.Path(os.environ.get('OUT', '/tmp/user_view')); OUT.mkdir(parents=True, exist_ok=True)
only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else ''
AU, AP, CU, CP = (os.environ.get(k, d) for k, d in (('ADMIN_U', 'admin'), ('ADMIN_P', 'admin123'), ('CUST_U', 'thu_tatca'), ('CUST_P', 'Test1234!')))
# tên, vai, mở màn hình, thao tác, kiểu kiểm thêm
S = [
 ('hotro-chon', 'adm', "go('admin','sup')", "document.querySelectorAll('#spListA .sp-i')[2]?.click()", 'sel:#spListA .sp-i'),
 ('hotro-tao', 'adm', "go('admin','sup')", "supANew()", 'page'),
 ('don-chitiet', 'adm', "go('admin','orders')", "document.querySelector('#adm-orders .empty button')?.click();setTimeout(()=>document.querySelector('#oBody tr td:nth-child(3)')?.click(),900)", 'dlg'),
 ('khach', 'adm', "go('admin','users')", "", ''),
 ('khach-chitiet', 'adm', "go('admin','users')", "userInfo(USERS.find(u=>u.orders>0||u.spent>0)?.id||USERS[0].id)", 'pop'),
 ('kinhdoanh-nguonhang', 'adm', "go('admin','biz')", "bizView('sup')", 'full'), ('nguon-logo', 'adm', "go('admin','biz')", "srcPick(1)", 'pop'),
 ('kinhdoanh-khach', 'adm', "go('admin','biz')", "bizView('user')", 'roll'),
 ('huongdan-hotro', 'cus', "go('support')", "goSupport(true)", 'tour'), ('menu', 'cus', "go('shop')", "innerWidth<901&&railToggle(true)", 'menu'), ('tinnhan', 'cus', "go('support')", "document.querySelector('#spListU .sp-i')?.click()", 'chat'),
 ('khach-them', 'adm', "go('admin','users')", "openUserModal()", 'pop'),
 ('khach-vi', 'adm', "go('admin','users')", "openCredit(USERS[0].id)", 'pop'),
 ('kinhdoanh', 'adm', "go('admin','biz')", "", ''),
 ('kinhdoanh-nguon', 'adm', "go('admin','biz')", "bzDrill('sup',1)", 'dlg'), ('kinhdoanh-vinguon', 'adm', "go('admin','biz')", "srcWallets()", 'dlg'), ('kinhdoanh-motkhach', 'adm', "go('admin','biz')", "API.get('/api/admin/users?from=0').then(r=>bzDrill('user',r.users.find(u=>u.username.startsWith('thu_')).id));setTimeout(()=>0,1)", 'dlg'),
 ('kinhdoanh-lui', 'adm', "go('admin','biz')", "window.bizQs=()=>'from=0&to=1900000000';bzDrill('sup',1).then(()=>{const r=document.querySelector('#drawer tbody tr:nth-child(2)');window.__h=document.querySelector('#drawer h3').textContent.trim();r&&r.click();r&&setTimeout(()=>pgBack(),700)})", 'lui'),
 ('sticker', 'cus', "go('support')", "document.querySelector('#spListU .sp-i')?.click();setTimeout(()=>{const f=[];new MutationObserver(m=>m.forEach(x=>x.addedNodes.forEach(n=>n.querySelectorAll&&f.push(...[...n.querySelectorAll('.sp-sk1.pop')])))).observe(document.querySelector('#view-support'),{childList:true,subtree:true});window.__pop=f;document.querySelectorAll('#spListU .sp-i')[1]?.click();setTimeout(()=>{f.length=0;document.querySelector('#spListU .sp-i')?.click()},500)},900)", 'stk'),
 ('api', 'cus', "go('api')", "apiTo('order')", 'api'), ('sanpham', 'adm', "go('admin','products')", "", ''), ('cauhinh', 'adm', "go('admin','cfg')", "", ''),
 ('shop', 'cus', "go('shop')", "", ''), ('lichsu', 'cus', "go('history')", "", ''), ('naptien', 'cus', "go('topup')", "", ''), ('taikhoan', 'cus', "go('account')", "", ''),
 ('loc-lichsunap', 'cus', "go('topup')", "jump('tpFSt')", 'jump'),
 ('dongtien', 'adm', "go('admin','tx')", "document.querySelector('.adm-sub.active .empty button')?.click()", ''), ('hotro-gui', 'cus', "go('support')", "supNew()", 'page'), ('hotro-huongdan', 'cus', "go('shop')", "gHelp()", ''),
]
JS = r"""(kind) => {
 const out = [], vis = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 3 && r.height > 3 && r.top < innerHeight && r.bottom > 0 && r.left < innerWidth && c.visibility !== 'hidden' && +c.opacity > .05; };
 const over = [...document.querySelectorAll('.modal-bg.open, .drawer-bg.open, .sp-page')].filter(vis).pop(), root = over || document.querySelector('.view.active') || document.body;
 const nm = e => (e.id ? '#' + e.id : e.className && e.className.baseVal === undefined ? '.' + String(e.className).trim().split(/\s+/).slice(0, 2).join('.') : e.tagName) + ' "' + (e.innerText || '').trim().replace(/\s+/g, ' ').slice(0, 34) + '"';
 for (const e of root.querySelectorAll('button, a.btn, .kpi, .u-tile, .pg-k > *, .ac-stats > *, .bz-ms button, .sp-o, .sp-sel, .p-card, .c-dd-btn')) {
  if (!vis(e)) continue; const r = e.getBoundingClientRect(), c = getComputedStyle(e), box = parseFloat(c.borderTopWidth) > 0 || c.backgroundColor !== 'rgba(0, 0, 0, 0)'; if (r.height < 28 || !(box || e.matches('.pg-k > *, .ac-stats > *, .bz-ms button'))) continue;
  const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let n, bad = 0; while (n = w.nextNode()) { if (!n.data.trim() || /clip|hidden/.test(getComputedStyle(n.parentElement).overflowY) || n.parentElement.closest('.nf-bell, .rl')) continue; const g = document.createRange(); g.selectNodeContents(n); for (const q of g.getClientRects()) { if (q.width < 2) continue; if (q.bottom > r.bottom - 1 || q.top < r.top + 1 || (q.right > r.right + 1 && c.overflowX !== 'hidden' && getComputedStyle(n.parentElement).overflowX !== 'hidden')) bad = 1; } }
  if (bad) out.push('CLIP ' + nm(e));
 }
 if (document.documentElement.scrollWidth > innerWidth + 1 || root.scrollWidth > root.clientWidth + 2) out.push('WIDE ' + root.scrollWidth + '>' + root.clientWidth);
 if (over && innerWidth > 900) { const R = over.getBoundingClientRect(); if (R.right > innerWidth + 1 || R.bottom > innerHeight + 1) out.push('WIDE lớp phủ rộng hơn màn hình ' + Math.round(R.right)); }
 if (kind === 'pop') { const m = over && over.querySelector('.modal'); if (!m) out.push('SMALL không mở được popup'); else if (innerWidth > 900 && m.offsetWidth < 520) out.push('SMALL popup rộng ' + m.offsetWidth); }
 if (kind === 'page') { if (!over || over.offsetWidth < Math.min(700, innerWidth - 1)) out.push('BACK không mở thành trang'); else if (!over.querySelector('[aria-label="Quay lại"]')) out.push('BACK thiếu nút quay lại'); }
 if (kind === 'dlg') { const d = document.querySelector('#drawerBg.pp.open > .drawer'); if (!d) out.push('SMALL không mở thành popup'); else { const r = d.getBoundingClientRect(); if (innerWidth > 900 && (r.width > Math.min(1240, innerWidth - 40) || r.height > innerHeight - 30 || Math.abs(r.left + r.width / 2 - innerWidth / 2) > 2)) out.push('SMALL popup lệch hoặc choán hết màn ' + Math.round(r.width) + 'x' + Math.round(r.height)); if (!d.querySelector('[aria-label="Đóng"]')) out.push('BACK thiếu nút đóng'); if (innerWidth > 900 && d.querySelector('.dw-body').scrollHeight > d.querySelector('.dw-body').clientHeight + 4) out.push('ROLL cả popup còn cuộn'); } }
 if (kind === 'stk') { if (window.__pop.length) out.push('LOOP sticker chạy lại hiệu ứng khi mở lại'); if ([...root.querySelectorAll('.sp-sk1')].some(e => e.innerText.trim() && !e.querySelector('time') && /Đã tiếp nhận/i.test(e.innerText))) out.push('DUP chữ lặp dưới sticker'); }
 if (kind === 'api') { const n = root.querySelectorAll('.ad-n button, .ad-nav button, .ad-n a').length; if (n > 6) out.push('API quá nhiều mục ' + n); }
 if (kind === 'lui') { const h = document.querySelector('#drawerBg.open h3'); if (!h || h.textContent.trim() !== window.__h) out.push('BACK quay lại sai trang: ' + (h ? h.innerText : 'đã đóng') + ', cần ' + window.__h); }
 if (kind.startsWith('sel:') && innerWidth > 900) { const l = [...document.querySelectorAll(kind.slice(4))], on = l.find(x => x.classList.contains('on')), no = l.find(x => !x.classList.contains('on')), rgb = e => { let c = getComputedStyle(e).backgroundColor.match(/[\d.]+/g).map(Number); return c.length > 3 && c[3] === 0 ? [255, 255, 255] : c; }; if (!on) out.push('SEL không có dòng đang chọn'); else { const a = rgb(on), b = rgb(no), d = Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) + Math.abs(a[2] - b[2]); if (d < 24) out.push('SEL nền dòng đang chọn quá nhạt, lệch ' + d); } }
 if (innerWidth > 900 && !over) { const v = root.getBoundingClientRect(), k = [...root.querySelectorAll('h1,h2,.adm-tit,.sh-h,.sec-t')].filter(e => vis(e) && !e.closest('[class*=hero], [class*=banner], .g-hero, #gHero'))[0]; if (k && !k.closest('#adMain') && k.getBoundingClientRect().left - v.left > 60) out.push('LEFT ' + Math.round(k.getBoundingClientRect().left - v.left) + 'px ' + nm(k)); }
 if (innerWidth < 901 && !over) for (const e of root.querySelectorAll('*')) { const r = e.getBoundingClientRect(), c = getComputedStyle(e); if (r.width > innerWidth - 4 && r.height > 0 && ((parseFloat(c.borderBottomWidth) > 0 && !/, 0\)$/.test(c.borderBottomColor)) || (parseFloat(c.borderTopWidth) > 0 && !/, 0\)$/.test(c.borderTopColor))) && !e.matches('.utabs, .ad-nav, #cpPHead, thead *')) { out.push('EDGE ' + nm(e)); break; } }
 const px = document.createElement('i'); px.style.color = 'var(--brand)'; document.body.append(px); const br = getComputedStyle(px).color; px.remove(); for (const e of root.querySelectorAll('.kpi-v, .pg-k b')) if (vis(e) && getComputedStyle(e).color === br) { out.push('TONE ' + nm(e)); break; }
 for (const e of root.querySelectorAll('.tl span')) if (parseFloat(getComputedStyle(e).fontSize) > 13.5) { out.push('FONT ' + nm(e)); break; }
 const dk = [...document.querySelectorAll('.ct-dock a, .ct-dock button')].filter(e => vis(e) && e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && !e.closest('.ct-say')).map(e => e.getBoundingClientRect()); if (!over && innerWidth > 1024) for (const e of root.querySelectorAll('td button, td a, .btn')) if (vis(e)) { const r = e.getBoundingClientRect(); if (r.top > 60 && dk.some(d => d.left < r.right - 2 && d.right > r.left + 2 && d.top < r.bottom - 2 && d.bottom > r.top + 2)) { out.push('CHE icon liên hệ che ' + nm(e) + (e.getAttribute('aria-label') || '')); break; } }
 const ch = root.querySelector('.sp'); if (!over && ch && vis(ch) && innerHeight - ch.getBoundingClientRect().bottom > 90) out.push('HUT khung hỗ trợ hụt đáy ' + Math.round(innerHeight - ch.getBoundingClientRect().bottom) + 'px');
 if (kind === 'full' && innerWidth > 1300) { const m = document.querySelector('.main').getBoundingClientRect(), r = Math.max(...[...root.querySelectorAll('table, .bz-g, .kpi-row')].filter(vis).map(e => e.getBoundingClientRect().right)); if (m.right - r > 60) out.push('GAP trống ' + Math.round(m.right - r) + 'px bên phải'); }
 if (kind === 'roll' && innerWidth > 900) { const w = document.querySelector('#bzT .bz-tw'), m = document.getElementById('bizMain'), th = w.querySelector('th'), y = th.getBoundingClientRect().top; w.scrollTop = 200; if (m.scrollHeight > m.clientHeight + 2) out.push('ROLL cả trang còn cuộn'); if (w.scrollTop < 50 || Math.abs(th.getBoundingClientRect().top - y) > 1) out.push('ROLL tiêu đề cột trôi hoặc bảng không cuộn'); }
 if (kind === 'tour') { const t = document.querySelector('.tour.on'), g = document.querySelector('.tour-r'); if (!t) out.push('TOUR không mở'); else { const a = t.getBoundingClientRect(), b = g.getBoundingClientRect(); if (a.left < b.right - 2 && a.right > b.left + 2 && a.top < b.bottom - 2 && a.bottom > b.top + 2) out.push('TOUR hộp đè lên chỗ đang chỉ'); if (b.right > innerWidth || b.left < 0) out.push('TOUR khung tràn màn hình'); } }
 if (kind === 'menu' && innerWidth < 901) for (const e of document.querySelectorAll('.rail .rl-nav .rl.on, .rl-nav .kit-ind')) if (vis(e) && (getComputedStyle(e).backgroundColor !== 'rgba(0, 0, 0, 0)' || getComputedStyle(e).boxShadow !== 'none')) out.push('MENU mục đang chọn còn ô nền');
 if (kind === 'chat') { const l = [...document.querySelectorAll('#spM > .sp-oc, #spM > .sp-mg, #spM > .sp-sk1')].map(e => e.className); if (!/sp-oc/.test(l[0]) || !/ me/.test(l[1]) || l.findIndex(c => /sp-sk1/.test(c)) < 2 || !/sp-sk1 ot/.test(l.find(c => /sp-sk1/.test(c)))) out.push('CHAT sai thứ tự: ' + l.slice(0, 4).join(' > ')); }
 if (kind === 'jump' && Math.abs(window.__jump) > 2) out.push('JUMP lệch ' + Math.round(window.__jump) + 'px');
 return out; }"""
JUMP = """window.jump = id => { const g = () => document.getElementById(id).getBoundingClientRect().top, L = document.getElementById(id); let s = L.parentElement; while (s && !(/auto|scroll/.test(getComputedStyle(s).overflowY) && s.scrollHeight > s.clientHeight + 1)) s = s.parentElement; s = s || document.scrollingElement; s.scrollTop += g() - innerHeight / 2; const a = g(); ddPick(id, 'expired', new Event('x')); setTimeout(() => { window.__jump = g() - a; }, 700); }; 0"""
bad = n = 0
with sync_playwright() as p:
    st = {}
    for r, u, pw in (('adm', AU, AP), ('cus', CU, CP)):
        q = p.request.new_context(base_url=B); q.post('/api/auth/login', data={'username': u, 'password': pw}); st[r] = q.storage_state()
    br = p.chromium.launch()
    for w, h in ((1500, 860), (820, 1180), (390, 844)):
        for r in ('adm', 'cus'):
            cx = br.new_context(storage_state=st[r], viewport={'width': w, 'height': h}, is_mobile=w < 900, has_touch=w < 900); cx.add_init_script("try{localStorage.setItem('rs_splash','{\"on\":false}')}catch(e){}"); pg = cx.new_page(); er = []; pg.on('pageerror', lambda e: er.append(str(e)[:120]))
            fresh = True
            for name, role, nav, act, kind in S:
                if role != r or (only and only not in name): continue
                n += 1; er.clear()
                if fresh: pg.goto(B); pg.wait_for_function("window.S && S.me && window.PUB && !document.body.classList.contains('booting')"); pg.wait_for_timeout(350); pg.evaluate(JUMP)
                fresh = bool(act); pg.evaluate(nav); pg.wait_for_timeout(900)
                f = []
                try:
                    if act: pg.evaluate('()=>{' + act + '}'); pg.wait_for_timeout(2200 if kind == 'lui' or 'setTimeout' in act else 900)
                    f = pg.evaluate(JS, kind)
                except Exception as e: f = ['LOI ' + str(e).split('\n')[0][:120]]
                f += ['JS ' + x for x in er]; pg.screenshot(path=str(OUT / f'{name}-{w}.png'))
                if f: bad += 1; print(f'SAI {name} {w}:', '; '.join(f[:5]))
            cx.close()
print(f'{n - bad}/{n} dat, anh o {OUT}'); sys.exit(bool(bad))
