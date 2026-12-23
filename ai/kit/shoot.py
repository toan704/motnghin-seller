"""Chup anh MOI trang/tab va 17 popup chinh voi du lieu dai (email, ten, tai khoan, san pham), roi do hinh hoc tren tung anh.
  BASE=http://127.0.0.1:8097 python3 ai/kit/shoot.py [--role adm,cust,guest] [--vp 340,390,768,1280] [--out /tmp/motnghin_shots] [--only ten_trang] [--strict]
Chay tren ban sao du lieu (can tai khoan mau_thuhang/test1234 va admin/admin123; xem docs/TEST_PLAN.md). Du lieu dai nen gan vao ban sao:
  email/ten khach dai, ten san pham dai, tai khoan giao hang dai. Anh ghi ra --out de nguoi xem (ghep lai bang PIL neu can).
Lop loi do tu dong: ELLIP (ba cham), OVERFLOW-X, PAGE-HSCROLL, OVERLAP (hai khoi de nhau), WRAP (chu rot dong trong nut/chip),
WORD-BREAK (ngat giua tu: email, ma, tai khoan dai bi xuong dong giua chung), SQUEEZE (cot bi ep duoi 34px, chu thanh cot doc).
--strict: thoat 1 neu con WORD-BREAK, SQUEEZE, PAGE-HSCROLL (cac lop khong the la chu y)."""
import os, sys, json
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://127.0.0.1:8097')
ARGS = sys.argv[1:]
def opt(k, d): return ARGS[ARGS.index(k) + 1] if k in ARGS else d
ROLES = opt('--role', 'cust,adm,guest').split(','); VPS = [int(x) for x in opt('--vp', '340,390,768,1280').split(',')]
OUT = opt('--out', '/tmp/motnghin_shots'); STRICT = '--strict' in ARGS; ONLY = opt('--only', ''); os.makedirs(OUT, exist_ok=True)
CRED = {'cust': ('mau_thuhang', 'test1234'), 'adm': ('admin', 'admin123'), 'guest': None}
PAGES = {'guest': [('shop', 'go("shop")')],
 'cust': [(n, f'go("{n}")') for n in ('shop', 'history', 'support', 'topup', 'account')],
 'adm': [(k, f'go("admin","{k}")') for k in ('dash', 'biz', 'tx', 'users', 'orders', 'sup', 'products')]
  + [('biz_' + v, f'go("admin","biz");setTimeout(()=>bizView("{v}"),500)') for v in ('prod', 'user', 'sup', 'cash')]
  + [('cfg_' + t, f'go("admin","cfg");setTimeout(()=>cfgGo("{t}"),500)') for t in ('bank', 'wallet', 'shop', 'ops', 'tg', 'audit')]}
POPS = {'adm': [('prod_long', 'go("admin","products");openProduct(11)'), ('prod', 'go("admin","products");openProduct(1)'), ('stock', 'go("admin","products");stockOpen(11)'),
  ('user_long', 'go("admin","users");userOpen("mau_thuhang")'), ('user', 'go("admin","users");userOpen("mau_baolong")'),
  ('order', 'go("admin","orders");openOrder("MN2612052357",true)'), ('topup', 'openTopup()'), ('rules', 'openRules()'), ('profile', 'openProfile()'),
  ('newuser', 'go("admin","users");openUserModal()'), ('bulk', 'go("admin","users");bulkOpen()'), ('ticket', 'go("admin","sup");supSel(8)'),
  ('backup', 'go("admin","cfg");cfgGo("audit");setTimeout(()=>backupOpen(),600)')],
 'cust': [('order', 'go("history");openOrder("MN2612052357")'), ('order2', 'go("history");openOrder("MN2612129831")'), ('supnew', 'go("history");supNew("MN2612052357")'),
  ('topup', 'openTopup()'), ('profile', 'openProfile()'), ('ticket', 'go("support");supSel(8)')]}
DET = r"""()=>{const o=[];const vis=e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return r.width>3&&r.height>3&&c.visibility!='hidden'&&c.display!='none'&&+c.opacity>.05};
const ov=[...document.querySelectorAll('.modal-bg.open,.drawer-bg.open')].filter(vis);const root=ov.length?ov[ov.length-1]:document.body;
const nm=e=>((e.getAttribute('aria-label')||e.textContent||e.className)+'').trim().replace(/\s+/g,' ').slice(0,30);
const inScroll=e=>{let a=e.parentElement;while(a){const x=getComputedStyle(a).overflowX;if(x=='auto'||x=='scroll'||x=='hidden')return true;a=a.parentElement}return false};
root.querySelectorAll('*').forEach(e=>{if(!vis(e))return;const c=getComputedStyle(e);
 if(c.textOverflow=='ellipsis'&&e.scrollWidth>e.clientWidth+1&&e.children.length<3)o.push(['ELLIP',nm(e),e.clientWidth+'<'+e.scrollWidth]);
 const r=e.getBoundingClientRect();if(r.right>innerWidth+1&&c.position!='fixed'&&r.width<innerWidth*3&&!e.closest('svg')&&!inScroll(e))o.push(['OVERFLOW-X',e.tagName+'.'+String(e.className).slice(0,30),Math.round(r.right)+'>'+innerWidth])});
if(document.documentElement.scrollWidth>innerWidth+1)o.push(['PAGE-HSCROLL','',document.documentElement.scrollWidth+'>'+innerWidth]);
const bt=[...root.querySelectorAll('button,.btn,.chip,.badge,a.btn,.u-tile,.kpi,.st-i,input,.c-dd-btn')].filter(vis);
for(let i=0;i<bt.length;i++){const a=bt[i].getBoundingClientRect();for(let j=i+1;j<bt.length;j++){const b=bt[j].getBoundingClientRect();
 if(bt[i].contains(bt[j])||bt[j].contains(bt[i]))continue;const w=Math.min(a.right,b.right)-Math.max(a.left,b.left),h=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);
 if(w>3&&h>3){const x=document.elementFromPoint((Math.max(a.left,b.left)+Math.min(a.right,b.right))/2,(Math.max(a.top,b.top)+Math.min(a.bottom,b.bottom))/2);if(x&&(bt[i].contains(x)||bt[j].contains(x)))o.push(['OVERLAP',nm(bt[i])+' x '+nm(bt[j]),Math.round(w)+'x'+Math.round(h)])}}}
bt.forEach(e=>{const r=e.getBoundingClientRect();if(r.height>56||e.matches('input'))return;const w=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);let n;while((n=w.nextNode())){if(n.nodeValue.trim().length<3)continue;const rg=document.createRange();rg.selectNodeContents(n);const ys=new Set([...rg.getClientRects()].filter(x=>x.width>1).map(x=>Math.round(x.top/4)));if(ys.size>1){o.push(['WRAP',nm(e),Math.round(r.height)+'px']);break}}});
root.querySelectorAll('*').forEach(e=>{if(!vis(e)||e.children.length>0||e.closest('.acct,#pane-audit'))return;const t=(e.textContent||'').trim();if(t.length<4)return;const r=e.getBoundingClientRect();
 if(/\S{12,}/.test(t)&&!/\S{49,}/.test(t)&&getComputedStyle(e).display!='table-cell'){const rg=document.createRange();rg.selectNodeContents(e);const tops=new Set([...rg.getClientRects()].filter(x=>x.width>1).map(x=>Math.round(x.top/3)));if(tops.size>1&&!/\s/.test(t.slice(0,12)))o.push(['WORD-BREAK',nm(e),tops.size+' dong'])}
 if(r.width<34&&t.length>3&&r.height>(parseFloat(getComputedStyle(e).lineHeight)||16)*2.5&&!e.closest('svg'))o.push(['SQUEEZE',nm(e),Math.round(r.width)+'x'+Math.round(r.height)])});
return o}"""
HARD = {'WORD-BREAK', 'SQUEEZE', 'PAGE-HSCROLL'}
rep = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for W in VPS:
        for role in ROLES:
            ctx = b.new_context(viewport={'width': W, 'height': 900 if W > 600 else 800}, has_touch=W < 600, is_mobile=W < 600)
            if CRED[role]: ctx.request.post(BASE + '/api/auth/login', data={'username': CRED[role][0], 'password': CRED[role][1]})
            pg = ctx.new_page(); pg.goto(BASE + '/'); pg.wait_for_timeout(2500)
            pg.evaluate("document.querySelectorAll('.nf-toasts,.nf-toast').forEach(x=>x.remove())")
            for kind, items in (('p', PAGES[role]), ('x', POPS.get(role, []))):
                for name, js in items:
                    if ONLY and ONLY not in name: continue
                    try:
                        pg.evaluate("document.querySelectorAll('.modal-bg.open,.drawer-bg.open').forEach(m=>m.classList.remove('open'))")
                        pg.evaluate(js); pg.wait_for_timeout(2300 if kind == 'p' else 1700)
                        for x in pg.evaluate(DET)[:12]: rep.append((W, role, name) + tuple(x))
                        pg.screenshot(path=f'{OUT}/{role}_{W}_{kind}_{name}.png')
                    except Exception as e: rep.append((W, role, name, 'JS', str(e)[:80], ''))
            ctx.close()
    b.close()
hard = [r for r in rep if r[3] in HARD]
for r in rep:
    if r[3] != 'OVERFLOW-X': print(*r)
print(f'\nSHOOT {len(rep)} muc, {len(hard)} loi cung (WORD-BREAK/SQUEEZE/PAGE-HSCROLL); anh o {OUT}')
sys.exit(1 if (STRICT and hard) else 0)
