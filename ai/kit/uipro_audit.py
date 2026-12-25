"""Kiem khat khe theo 10 nhom uu tien cua UI UX Pro Max. Do tren DOM that, 3 vai tro x 2 khung.
Chay: BASE=http://127.0.0.1:8097 python3 ai/kit/uipro_audit.py [--strict]
Ghi docs/UIUX_PRO_MAX_AUDIT.md. Co --strict: thoat 1 neu nut icon thieu nhan, o nhap thieu nhan, anh thieu alt, chu < 11px. Tuong phan chi canh bao (nut chinh san ho trang chu 3.3 la quyet dinh cua chu du an)."""
import os, sys, json, collections, pathlib
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://127.0.0.1:8097')
ROOT = pathlib.Path(__file__).resolve().parents[2]
JS = r"""(()=>{const out=[];const vis=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'&&+s.opacity>0.05&&!e.closest('[hidden],.modal-bg:not(.open),.drawer-bg:not(.open)')};
const lum=c=>{const a=c.match(/[\d.]+/g).map(Number);const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(a[0])+.7152*f(a[1])+.0722*f(a[2])};
const bg=e=>{let x=e;while(x&&x.nodeType===1){const c=getComputedStyle(x).backgroundColor;const m=c.match(/[\d.]+/g);if(m&&(m.length<4||+m[3]>.9))return c;x=x.parentElement}return 'rgb(255,255,255)'};
const nm=e=>(e.getAttribute('aria-label')||e.getAttribute('data-tip')||e.textContent||e.className||e.tagName).toString().trim().slice(0,22);
const add=(g,rule,e,x)=>out.push([g,rule,nm(e)+(x?' '+x:'')]);
document.querySelectorAll('button,[role=button],a[href]').forEach(e=>{if(!vis(e))return;const t=(e.textContent||'').trim();if(!t&&!e.getAttribute('aria-label')&&!e.getAttribute('data-tip')&&!e.getAttribute('title'))add('A1 Truy cap','Nut icon thieu nhan',e)});
document.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]),textarea,select').forEach(e=>{if(!vis(e))return;const id=e.id,l=id&&document.querySelector('label[for="'+id+'"]');if(!l&&!e.getAttribute('aria-label')&&!e.getAttribute('placeholder')&&!e.closest('label'))add('A1 Truy cap','O nhap thieu nhan',e)});
document.querySelectorAll('img').forEach(e=>{if(vis(e)&&e.getAttribute('alt')===null)add('A1 Truy cap','Anh thieu alt',e)});
let c=0;const seen=new Set();document.querySelectorAll('body *').forEach(e=>{if(c>400)return;if(!vis(e))return;const own=[...e.childNodes].some(n=>n.nodeType===3&&n.nodeValue.trim());if(!own)return;const s=getComputedStyle(e);if(/^(SCRIPT|STYLE)$/.test(e.tagName))return;const f=parseFloat(s.fontSize);const key=s.color+'|'+bg(e)+'|'+f;if(seen.has(key))return;seen.add(key);c++;
 const fg=lum(s.color),b=lum(bg(e)),r=(Math.max(fg,b)+.05)/(Math.min(fg,b)+.05);const big=f>=18||(f>=14&&+s.fontWeight>=700);if(r<(big?3:4.5)&&!e.disabled&&!e.closest('[disabled],.idle,.off'))add('A1 Truy cap','Tuong phan '+r.toFixed(1)+' < 4.5',e,s.color.replace(/ /g,'')+' tren '+bg(e).replace(/ /g,''));
 if(f<11)add('A6 Chu','Co chu '+f+'px < 11',e)});
document.querySelectorAll('button,[role=button],a[href],input,select,textarea,.c-dd-btn').forEach(e=>{if(!vis(e)||e.closest('.tbl-wrap,.c-dd-menu'))return;const r=e.getBoundingClientRect();if(!e.closest('label,.sw-hit,.switch,.cb')&&(r.height<28||r.width<28)&&!/^(checkbox|radio)$/.test(e.type||''))add('B2 Cham','Vung cham '+Math.round(r.width)+'x'+Math.round(r.height)+' < 28',e)});
const sc=document.scrollingElement;if(sc.scrollWidth>innerWidth+1)out.push(['B5 Bo cuc','Cuon ngang trang',document.body,sc.scrollWidth+'>'+innerWidth]);
document.querySelectorAll('body *').forEach(e=>{const s=getComputedStyle(e);const d=parseFloat(s.transitionDuration)||0;if(d>0.35&&vis(e)&&c<2000){c++;add('B7 Chuyen dong','Chuyen dong '+d+'s > 0.35s',e)}});
return out})()"""
PAGES = {
 'guest': (None, ['go("shop")']),
 'cust': (('mau_thuhang', 'test1234'), ['go("shop")', 'go("history")', 'go("support")', 'go("topup")']),
 'adm': (('admin', 'admin123'), [f'go("admin","{k}")' for k in ('dash', 'biz', 'tx', 'users', 'marketing', 'orders', 'mail', 'sup', 'zalo', 'products', 'cfg')]),
}
def main():
    strict = '--strict' in sys.argv; agg = collections.OrderedDict(); n = 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        for role, (cred, pages) in PAGES.items():
            for w, h, mob in ((390, 800, True), (1280, 900, False)):
                ctx = b.new_context(viewport={'width': w, 'height': h}, has_touch=mob, is_mobile=mob)
                if cred: ctx.request.post(BASE + '/api/auth/login', data={'username': cred[0], 'password': cred[1]})
                pg = ctx.new_page(); pg.goto(BASE + '/'); pg.wait_for_timeout(2200)
                pg.evaluate("document.querySelectorAll('.nf-toasts,.nf-toast').forEach(x=>x.remove())")
                for js in pages:
                    try: pg.evaluate(js); pg.wait_for_timeout(1100)
                    except Exception: continue
                    n += 1
                    for g, rule, ex in pg.evaluate(JS):
                        a = agg.setdefault((g, rule.split(' ')[0] + ' ' + rule.split(' ')[1] if rule.startswith(('Tuong', 'Co chu', 'Vung', 'Chuyen')) else rule), [0, set()])
                        a[0] += 1
                        if len(a[1]) < 4: a[1].add(f'{role}@{w} {js[3:-1][:22]}: {ex}')
                ctx.close()
        b.close()
    L = ['# Kiem khat khe theo UI UX Pro Max', '', f'Do tren {n} man hinh (3 vai tro, 390 va 1280). Luat chu du an trong DECISIONS.md thang goi y cua kho (vi du cham toi thieu 28 den 32px).', '', '| Nhom | Luat | So vi pham | Vi du |', '|---|---|---|---|']
    A = 0
    for (g, rule), (cnt, ex) in sorted(agg.items()):
        if rule.startswith(('Nut','O nhap','Anh','Co chu')): A += cnt
        L.append(f'| {g} | {rule} | {cnt} | ' + '; '.join(sorted(ex)).replace('|', '/') + ' |')
    if not agg: L.append('| - | Khong co vi pham | 0 | - |')
    (ROOT / 'docs').mkdir(exist_ok=True); (ROOT / 'docs' / 'UIUX_PRO_MAX_AUDIT.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
    print(f'UIPRO {n} man hinh, nhom A: {A} loi, tong {sum(v[0] for v in agg.values())} muc')
    if strict and A: sys.exit(1)
main()
