"""Bo quet loi giao dien kieu nguoi dung that: di qua moi trang va tu bam thu cac nut de mo popup,
roi do 8 lop loi nguoi dung hay gap. Chay tren ban sao du lieu (BASE=http://127.0.0.1:8097).
  python3 ai/kit/crawl.py [--role adm|cust|guest] [--vp 340,390,1280] [--clicks 12] [--strict]
Lop loi: WRAP chu rot 2 dong trong nut/the; ELLIP thong tin quan trong bi ... ; HEIGHT control cung hang khac cao;
STACK nhieu lop phu / nhieu nut dong / thanh tren de len lop phu; SCROLL khong cuon duoc hoac khoa cuon sot;
TABCUT tab bi cat; CLIP chu bi cat; OVERLAP hai khoi chong nhau. Ghi docs/CRAWL_REPORT.md."""
import os, sys, json, re, collections, pathlib
from playwright.sync_api import sync_playwright

BASE = os.environ.get('BASE', 'http://127.0.0.1:8097')
ROOT = pathlib.Path(__file__).resolve().parents[2]
ARGS = sys.argv[1:]
def opt(k, d): return ARGS[ARGS.index(k) + 1] if k in ARGS else d
ROLES = opt('--role', 'guest,cust,adm').split(',')
VPS = [int(x) for x in opt('--vp', '340,390,1280').split(',')]
CLICKS = int(opt('--clicks', '12'))
STRICT = '--strict' in ARGS

CRED = {'guest': None, 'cust': ('mau_thuhang', 'test1234'), 'adm': ('admin', 'admin123')}
STATES = {
    'guest': ['go("shop")'],
    'cust': ['go("shop")', 'go("history")', 'go("support")', 'go("topup")', 'go("account")'],
    'adm': [f'go("admin","{k}")' for k in ('dash', 'biz', 'tx', 'users', 'orders', 'sup', 'products')]
           + [f'go("admin","biz");setTimeout(()=>bizView("{v}"),700)' for v in ('prod', 'user', 'sup', 'cash')]
           + [f'go("admin","cfg");setTimeout(()=>cfgGo("{t}"),700)' for t in ('bank', 'wallet', 'shop', 'ops', 'tg', 'audit')],
}
SKIP = re.compile(r'đăng xuất|dang xuat|logout|xóa|xoá|reset|khôi phục|sao lưu|đăng nhập|đăng ký|nạp ngay|thanh toán|mua ngay|backup|đóng phiên|từ chối|hoàn tiền', re.I)

JS = r"""(opts) => {
 const out = [];
 const vis = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 3 && r.height > 3 && c.visibility !== 'hidden' && c.display !== 'none' && +c.opacity > 0.05; };
 const ov = [...document.querySelectorAll('.modal-bg.open,.drawer-bg.open,.pal-bg.open')].filter(vis);
 const root = ov.length ? ov[ov.length - 1] : document.body;
 const nm = e => ((e.getAttribute('aria-label') || e.textContent || e.className || e.tagName) + '').trim().replace(/\s+/g, ' ').slice(0, 26);
 const add = (k, e, x) => out.push([k, nm(e) + (x ? ' ' + x : '')]);
 const q = s => [...root.querySelectorAll(s)].filter(vis);
 // WRAP: mot doan chu bi rot xuong 2 dong trong nut, the, tab, o chon
 q('button:not(.ct-sb),.btn,.c-dd-btn,.drp-btn,.chip,.badge,.fchip,.u-tl,.utabs button,.cfg-nav button,.biz-sub button').forEach(e => {
   if (e.closest('.u-nm,.cell-link,.faq,[class*=faq],summary') ) return;
   if ([...e.children].filter(c => getComputedStyle(c).display !== 'inline' && !/^(svg|i|b|span|small)$/i.test(c.tagName)).length >= 1 && e.getBoundingClientRect().height > 56) return;
   if (e.getBoundingClientRect().height > 90) return;
   if (e.closest('textarea,.todo,.sp-i,.ptile,.rank,.sp-oc,.pc,.u-tile:not(.u-static) b') && !e.matches('.u-tl')) return;
   if (e.matches('.todo,.sp-i,.ptile,.rank,.pc,[data-nowrapcheck]')) return;
   const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let n, bad = 0;
   while ((n = w.nextNode())) { if (n.nodeValue.trim().length < 3) continue; const r = document.createRange(); r.selectNodeContents(n); const ys = [...r.getClientRects()].filter(x => x.width > 1).map(x => Math.round(x.top)); if (ys.length && Math.max(...ys) - Math.min(...ys) > 6) bad++; }
   if (bad) add('WRAP', e, Math.round(e.getBoundingClientRect().height) + 'px');
 });
 // ELLIP: thong tin quan trong bi ba cham
 root.querySelectorAll('*').forEach(e => {
   if (!vis(e) || e.children.length > 2) return; const c = getComputedStyle(e);
   if (c.textOverflow === 'ellipsis' && e.scrollWidth > e.clientWidth + 1) {
     const t = e.textContent || ''; const key = /@|\d{1,3}(\.\d{3})+|MN\d{6,}|đ$/.test(t);
     add(key ? 'ELLIP-KEY' : 'ELLIP', e, e.clientWidth + '<' + e.scrollWidth);
   }
 });
 // HEIGHT: control cung hang khac cao
 const sel = 'button,input:not([type=checkbox]):not([type=radio]):not([type=hidden]),select,.btn,.c-dd-btn,.drp-btn';
 const seen = new Set();
 root.querySelectorAll('*').forEach(p => {
   const kids = [...p.children].filter(k => k.matches(sel) && vis(k)); if (kids.length < 2) return;
   const rows = {}; kids.forEach(k => { const r = k.getBoundingClientRect(); (rows[Math.round((r.top + r.height / 2) / 12)] = rows[Math.round((r.top + r.height / 2) / 12)] || []).push(k); });
   Object.values(rows).forEach(g => { if (g.length < 2) return; const hs = g.map(k => k.getBoundingClientRect().height); if (Math.max(...hs) - Math.min(...hs) > 1.01) { const id = nm(p) + hs.map(Math.round); if (!seen.has(id)) { seen.add(id); add('HEIGHT', p, hs.map(h => Math.round(h * 10) / 10).join('/')); } } });
 });
 // STACK: nhieu lop phu, nhieu nut dong, thanh tren de len lop phu
 if (ov.length > 1) add('STACK', ov[0], ov.length + ' lop phu cung mo');
 if (ov.length) {
   const closers = [...document.querySelectorAll('[aria-label*="Đóng"],[aria-label*="Close"],.modal-x,.drawer-x,.mdx,.pg-x,.nf-x')].filter(e => vis(e) && !e.closest('.nf-toast'));
   const top = closers.filter(e => { const r = e.getBoundingClientRect(), el = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return el && (el === e || e.contains(el)); });
   if (top.length > 1) add('STACK', top[0], top.length + ' nut dong cung hien');
   document.querySelectorAll('header,.topbar,.tb,.m-top,#topbar,.rail-m,.site-hdr').forEach(h => { if (!vis(h)) return; const r = h.getBoundingClientRect(); const cs = getComputedStyle(h); if (!/fixed|sticky/.test(cs.position)) return; const el = document.elementFromPoint(Math.min(innerWidth - 4, r.left + r.width / 2), r.top + Math.min(r.height / 2, 20)); if (el && h.contains(el) && !ov.some(o => o.contains(el))) add('STACK', h, 'thanh tren nam tren lop phu'); });
 }
 // TABCUT: tab/chip hang bi cat o mep phai ma khong cuon duoc
 root.querySelectorAll('.utabs,.cfg-nav,[role=tablist],.biz-sub,.tfilter,.adm-tools').forEach(c => {
   if (!vis(c)) return; const cs = getComputedStyle(c); const r = c.getBoundingClientRect(); const scr = /auto|scroll/.test(cs.overflowX);
   [...c.children].forEach(k => { if (!vis(k)) return; const kr = k.getBoundingClientRect(); if (kr.right > r.right + 1.5 && !scr && kr.left < r.right) add('TABCUT', k, Math.round(kr.right - r.right) + 'px'); });
 });
 // CLIP: khoi overflow hidden cat chu/noi dung con
 root.querySelectorAll('*').forEach(e => {
   if (!vis(e)) return; const c = getComputedStyle(e);
   if (/hidden|clip/.test(c.overflowX) && c.textOverflow !== 'ellipsis' && e.scrollWidth > e.clientWidth + 2 && e.clientWidth > 20 && !e.matches('body,html,.card-img,.pc-img,.mini-bar,.drawer,.modal')) {
     const kid = [...e.children].some(k => k.getBoundingClientRect().right > e.getBoundingClientRect().right + 2 && vis(k)); if (kid) add('CLIP', e, e.clientWidth + '<' + e.scrollWidth);
   }
 });
 // KHOA CUON SOT
 if (!ov.length) { const b = getComputedStyle(document.body), h = getComputedStyle(document.documentElement); if (/fixed/.test(b.position) || (b.overflow === 'hidden' && document.body.className.match(/modal|lock|no-scroll/)) ) add('SCROLL', document.body, 'khoa cuon sot sau khi dong lop phu'); }
 return out;
}"""

JS_SCROLL = r"""() => {
 const ovs = [...document.querySelectorAll('.modal-bg.open,.drawer-bg.open,.pal-bg.open')]; const R = ovs.length ? ovs[ovs.length - 1] : document;
 const cand = [...(ovs.length ? [] : [document.scrollingElement]), ...[...R.querySelectorAll('*')].filter(e => { const c = getComputedStyle(e); if (c.visibility === 'hidden' || c.display === 'none' || +c.opacity < 0.05 || e.closest('.c-dd:not(.open)')) return false; const ov = e.closest('.modal-bg,.drawer-bg,.pal-bg'); if (ov && !ov.classList.contains('open')) return false; if (e.closest('[hidden],[aria-hidden=true]')) return false; return /auto|scroll/.test(c.overflowY) && e.scrollHeight > e.clientHeight + 24 && e.clientHeight > 80 && e.getBoundingClientRect().width > 100 && e.offsetParent !== null; })];
 return cand.map(e => [e === document.scrollingElement ? 'doc' : (e.id || e.className.toString().slice(0, 24) || e.tagName), e.scrollHeight, e.clientHeight]);
}"""

def scan(pg, label, agg, ctx):
    try:
        res = pg.evaluate(JS, {})
    except Exception as e:
        return
    for k, ex in res:
        a = agg.setdefault((k, ex.split(' ')[0][:14] if k in ('ELLIP',) else ex[:40]), [0, set()])
        a[0] += 1; a[1].add(f'{ctx} {label}')

def scroll_test(pg, label, agg, ctx):
    try:
        s = pg.evaluate(JS_SCROLL)
        has = [x for x in s if x[1] > x[2] + 24]
        if not has: return
        pg.mouse.move(pg.viewport_size['width'] // 2, pg.viewport_size['height'] // 2)
        before = pg.evaluate("[document.scrollingElement.scrollTop, ...[...document.querySelectorAll('*')].filter(e=>e.scrollTop>=0&&e.scrollHeight>e.clientHeight).map(e=>e.scrollTop)].join()")
        pg.mouse.wheel(0, 300); pg.wait_for_timeout(250)
        after = pg.evaluate("[document.scrollingElement.scrollTop, ...[...document.querySelectorAll('*')].filter(e=>e.scrollTop>=0&&e.scrollHeight>e.clientHeight).map(e=>e.scrollTop)].join()")
        if before == after:
            a = agg.setdefault(('SCROLL', 'noi dung dai nhung khong cuon duoc'), [0, set()]); a[0] += 1; a[1].add(f'{ctx} {label} {has[:2]}')
    except Exception:
        pass

def close_all(pg):
    pg.keyboard.press('Escape'); pg.wait_for_timeout(180)
    n = pg.evaluate("document.querySelectorAll('.modal-bg.open,.drawer-bg.open,.pal-bg.open').length")
    if n:
        pg.evaluate("document.querySelectorAll('.modal-bg.open,.drawer-bg.open,.pal-bg.open').forEach(x=>{const b=x.querySelector('[aria-label*=\"Đóng\"],.modal-x,.drawer-x,.mdx'); if(b) b.click();})"); pg.wait_for_timeout(250)
        n = pg.evaluate("document.querySelectorAll('.modal-bg.open,.drawer-bg.open,.pal-bg.open').length")
        if n: pg.evaluate("document.querySelectorAll('.modal-bg.open,.drawer-bg.open,.pal-bg.open').forEach(x=>x.classList.remove('open'))"); pg.wait_for_timeout(200)

JS_CAND = r"""(skip) => {
 const re = new RegExp(skip, 'i'); const out = []; const seen = new Set(); let i = 0;
 document.querySelectorAll('button,[onclick],tr.clickable,.sp-i,.ptile,.u-tile,.pc,a[onclick]').forEach(e => {
   const r = e.getBoundingClientRect(); const c = getComputedStyle(e);
   if (r.width < 8 || r.height < 8 || c.visibility === 'hidden' || c.display === 'none' || e.closest('.modal-bg,.drawer-bg')) return;
   const t = ((e.getAttribute('aria-label') || e.textContent || '') + ' ' + (e.getAttribute('onclick') || '')).trim().slice(0, 120);
   if (re.test(t) || /logout|signout/i.test(t)) return;
   const key = (e.getAttribute('onclick') || '') + '|' + (e.textContent || '').trim().slice(0, 18); if (seen.has(key)) return; seen.add(key);
   const sc = /open|info|modal|drawer|edit|new\b|add|view|detail|sup|bulk|Open|User|Prod/i.test(t) ? 0 : 1; e.setAttribute('data-crawl', String(i)); out.push([sc, i++]);
 });
 return out.sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(x => x[1]).slice(0, 80);
}"""

def main():
    agg = collections.OrderedDict(); shots = 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        for role in ROLES:
            for w in VPS:
                mob = w < 700
                ctx = b.new_context(viewport={'width': w, 'height': 820 if mob else 900}, has_touch=mob, is_mobile=mob)
                if CRED[role]:
                    r = ctx.request.post(BASE + '/api/auth/login', data={'username': CRED[role][0], 'password': CRED[role][1]})
                    if not r.ok: print('WARN login', role, r.status)
                pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
                pg.goto(BASE + '/'); pg.wait_for_timeout(2200)
                pg.evaluate("document.querySelectorAll('.nf-toasts,.nf-toast').forEach(x=>x.remove())")
                for js in STATES[role]:
                    c = f'{role}@{w}'; lab = re.sub(r'setTimeout\(\(\)=>|,700\)|go\(|\)|"', '', js)[:34]
                    try: pg.evaluate(js); pg.wait_for_timeout(1300)
                    except Exception: continue
                    shots += 1; scan(pg, lab, agg, c); scroll_test(pg, lab, agg, c)
                    cand = pg.evaluate(JS_CAND, SKIP.pattern)
                    for i in cand[:CLICKS]:
                        try:
                            pg.evaluate(f"document.querySelector('[data-crawl=\"{i}\"]').click()"); pg.wait_for_timeout(750)
                        except Exception: continue
                        opened = pg.evaluate("document.querySelectorAll('.modal-bg.open,.drawer-bg.open,.pal-bg.open').length")
                        if opened:
                            shots += 1; scan(pg, lab + ' > popup', agg, c); scroll_test(pg, lab + ' > popup', agg, c)
                            close_all(pg); scan(pg, lab + ' > sau dong', agg, c)
                        else:
                            pg.keyboard.press('Escape')
                    pg.evaluate("document.querySelectorAll('.nf-toasts,.nf-toast').forEach(x=>x.remove())")
                errs = [x for x in errs if 'writeText' not in x]
                if errs: agg.setdefault(('JSERR', errs[0][:60]), [0, set()])[0] += len(errs)
                ctx.close()
        b.close()
    L = ['# Bao cao crawl giao dien', '', f'{shots} trang thai (trang va popup) o {len(ROLES)} vai tro x {len(VPS)} khung.', '', '| Lop loi | Chi tiet | So lan | Vi du |', '|---|---|---|---|']
    tot = 0; hard = 0
    for (k, d), (n, ex) in sorted(agg.items(), key=lambda x: (x[0][0], -x[1][0])):
        tot += n; hard += n if k in ('WRAP', 'ELLIP-KEY', 'HEIGHT', 'STACK', 'SCROLL', 'TABCUT', 'CLIP', 'JSERR') else 0
        L.append(f'| {k} | {d.replace("|", "/")} | {n} | ' + '; '.join(sorted(ex)[:3]).replace('|', '/') + ' |')
    if not agg: L.append('| - | khong co | 0 | - |')
    (ROOT / 'docs').mkdir(exist_ok=True); (ROOT / 'docs' / 'CRAWL_REPORT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
    by = collections.Counter(); [by.update({k[0]: v[0]}) for k, v in agg.items()]
    print(f'CRAWL {shots} trang thai, {tot} loi, nang {hard}:', dict(by))
    if STRICT and hard: sys.exit(1)

main()
