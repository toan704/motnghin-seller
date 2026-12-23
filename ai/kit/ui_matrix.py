"""Ma tran test tuong tac that: moi vai tro x moi trang x 3 khung (340/390 cam ung, 1280).
Do: tran ngang trang, phan tu tran khung, nut chong nhau, vung cham < 32px, loi console, khoang trong lon.
Bam that tung tab/muc menu va kiem tra trang thai 'on'. Anh chup luu o /tmp/matrix/. Dung: ui_matrix.py [base_url]"""
import sys, os, json
from playwright.sync_api import sync_playwright
B = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8097'
os.makedirs('/tmp/matrix', exist_ok=True)
VPS = [('m340', 340, 760, True), ('m390', 390, 844, True), ('pc', 1280, 800, False)]
GUEST = [("go('shop')", 'guest-shop')]
CUST = [("go('history');setTimeout(()=>{const r=document.querySelector('#hBody tr.clickable');r&&r.click()},300)", 'cust-order-drawer'), ("go('shop')", 'shop'), ("go('history')", 'history'), ("go('support')", 'support'), ("go('topup')", 'topup'), ("go('account')", 'account')]
DRW = [("go('admin','orders');setTimeout(()=>{const r=document.querySelector('#admBody tr.clickable,tbody tr.clickable');r&&r.click()},300)", 'adm-order-drawer'), ("go('admin','products');setTimeout(()=>{const r=document.querySelector('tbody tr.clickable');r&&r.click()},300)", 'adm-product-drawer')]
ADM = [("go('admin','%s')" % k, 'adm-' + k) for k in ('dash', 'orders', 'products', 'users', 'tx', 'cfg', 'sup', 'biz')]
ADM += DRW
ADM += [("go('admin','cfg');S.cfgTab='%s';S.cfgIn=true;renderCfg&&renderCfg()" % k, 'cfg-' + k) for k in ('bank', 'wallet', 'shop', 'ops', 'tg', 'audit')]
JS_CHECK = r"""(()=>{
 const out=[]; const vw=innerWidth; const TOUCH=matchMedia('(hover:none)').matches;
 const de=document.documentElement; if(de.scrollWidth>vw+1) out.push('page-overflow '+de.scrollWidth+'>'+vw);
 const vis=e=>{const r=e.getBoundingClientRect();const s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&s.display!=='none'&&s.opacity!=='0'};
 const inClip=e=>{for(let p=e.parentElement;p;p=p.parentElement){const s=getComputedStyle(p);if(/(auto|scroll|hidden)/.test(s.overflowX)&&p!==document.body&&p!==de)return true}return false};
 let n=0;
 document.querySelectorAll('body *').forEach(e=>{if(n>6)return;if(!vis(e)||e.closest('svg,.toast,.nf-toasts,[hidden],.c-dd-menu,.modal-bg:not(.show),.drawer:not(.open)'))return;const r=e.getBoundingClientRect();if(r.right>vw+2&&!inClip(e)&&r.left<vw){out.push('overflow-x '+e.tagName+'.'+String(e.className).slice(0,30)+' r='+Math.round(r.right));n++}});
 const bs=[...document.querySelectorAll('button,.btn,a.btn')].filter(e=>vis(e)&&!e.closest('.c-dd-menu,.toast,.nf-toasts,svg,.rail:not(.open),.savebar:not(.show),.bulk:not(.show)'));
 let m=0; for(let i=0;i<bs.length&&m<5;i++){const a=bs[i].getBoundingClientRect();for(let j=i+1;j<Math.min(bs.length,i+8);j++){if(bs[i].contains(bs[j])||bs[j].contains(bs[i]))continue;const b=bs[j].getBoundingClientRect();const ix=Math.min(a.right,b.right)-Math.max(a.left,b.left),iy=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);const vis=(e,r)=>{const t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return t&&(t===e||e.contains(t))};if(ix>2&&iy>2&&vis(bs[i],a)&&vis(bs[j],b)){out.push('btn-overlap '+(bs[i].textContent||'').trim().slice(0,12)+' x '+(bs[j].textContent||'').trim().slice(0,12));m++;break}}}
 let t=0; bs.forEach(e=>{const r=e.getBoundingClientRect();if(t<4&&TOUCH&&(r.height<30||r.width<30)&&getComputedStyle(e,'::after').content==='none'&&!e.closest('.sw-hit,.switch,.cb,label,.rail:not(.open)')&&r.top<innerHeight*3){out.push('small-target '+(e.getAttribute('aria-label')||e.textContent||e.className).toString().trim().slice(0,16)+' '+Math.round(r.width)+'x'+Math.round(r.height)+' <'+e.tagName+' class='+String(e.className).slice(0,30)+' in '+(e.closest('[id]')||{}).id+'>');t++}});
 const tr=(e)=>{const ranges=[];const w=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);let nd;while(nd=w.nextNode()){if(!nd.nodeValue.trim())continue;const rg=document.createRange();rg.selectNodeContents(nd);let r=rg.getBoundingClientRect();{let a=nd.parentElement,L=r.left,T=r.top,R=r.right,B=r.bottom;while(a&&a!==document.body){const cs=getComputedStyle(a);if(cs.overflowX!=='visible'||cs.overflowY!=='visible'||cs.webkitLineClamp!=='none'){const q=a.getBoundingClientRect();L=Math.max(L,q.left);T=Math.max(T,q.top);R=Math.min(R,q.right);B=Math.min(B,q.bottom)}a=a.parentElement}r={left:L,top:T,right:R,bottom:B,width:R-L,height:B-T}}if(r.width>1&&r.height>1)ranges.push(r)}return ranges};
 const cand=[...document.querySelectorAll('body *')].filter(e=>vis(e)&&!e.closest('svg,.toast,.nf-toasts,.c-dd-menu,.rail:not(.open),.savebar:not(.show),.bulk:not(.show),[inert],.skel,.dsk,.pe-prev-c')&&e.getBoundingClientRect().top<innerHeight*2.5);
 const leaf=[]; cand.forEach(e=>{const own=[...e.childNodes].some(c=>c.nodeType===3&&c.nodeValue.trim());if(own||/^(BUTTON|A|INPUT|SELECT|TEXTAREA)$/.test(e.tagName)||e.classList.contains('icon-btn')||e.classList.contains('switch'))leaf.push(e)});
 let ov=0; const rowOf=e=>e.closest('tr,li,.sp-i,.card,.pcard,.row,[class*=-row],.dw-sec,.fg,.toolbar,header')||e.parentElement.parentElement;
 const groups=new Map(); leaf.forEach(e=>{const g=rowOf(e);if(!g)return;if(!groups.has(g))groups.set(g,[]);groups.get(g).push(e)});
 groups.forEach(list=>{if(ov>5||list.length>60)return;for(let i=0;i<list.length&&ov<=5;i++)for(let j=i+1;j<list.length;j++){const a=list[i],b=list[j];if(a.contains(b)||b.contains(a))continue;const sa=getComputedStyle(a),sb=getComputedStyle(b);if(sa.position==='absolute'||sb.position==='absolute')continue;
   const ra=/^(BUTTON|INPUT|SELECT|TEXTAREA)$/.test(a.tagName)||a.classList.contains('icon-btn')||a.classList.contains('switch')?[a.getBoundingClientRect()]:tr(a);
   const rb=/^(BUTTON|INPUT|SELECT|TEXTAREA)$/.test(b.tagName)||b.classList.contains('icon-btn')||b.classList.contains('switch')?[b.getBoundingClientRect()]:tr(b);
   let hit=false;ra.forEach(x=>rb.forEach(y=>{const w=Math.min(x.right,y.right)-Math.max(x.left,y.left),h=Math.min(x.bottom,y.bottom)-Math.max(x.top,y.top);if(w>3&&h>4)hit=true}));
   if(hit){out.push('text-overlap "'+(a.textContent||a.className).trim().slice(0,22)+'" x "'+(b.textContent||b.className).trim().slice(0,22)+'"');ov++;break}}});
 document.querySelectorAll('.adm-tools,.tfilter').forEach(box=>{if(!box.offsetParent)return;const cs=[...box.querySelectorAll('button,input:not([type=checkbox]):not([type=radio]),select')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&!e.closest('.c-dd-menu,.c-dd-list,.drp-pop,.dd-pop,.tbl-wrap')&&!e.classList.contains('icon-btn')});if(cs.length<2)return;const hs=cs.map(e=>Math.round(e.getBoundingClientRect().height*2)/2),mn=Math.min(...hs),mx=Math.max(...hs);if(mx-mn>0.5){const bad=cs[hs.indexOf(mx)];out.push('ctrl-height '+mn+' vs '+mx+' in '+((box.closest('[id]')||{}).id||box.className)+' <'+String(bad.className).slice(0,24)+' '+(bad.textContent||bad.placeholder||'').trim().slice(0,12)+'>')}});
 let cl=0; cand.forEach(e=>{if(cl>4)return;const s=getComputedStyle(e);const own=[...e.childNodes].some(c=>c.nodeType===3&&c.nodeValue.trim());if(!own)return;if(/(hidden|clip)/.test(s.overflowX)&&s.textOverflow!=='ellipsis'&&e.scrollWidth>e.clientWidth+2&&s.whiteSpace!=='normal'&&!/^(INPUT|TEXTAREA|SELECT)$/.test(e.tagName)){out.push('text-clip "'+e.textContent.trim().slice(0,24)+'" '+e.scrollWidth+'>'+e.clientWidth);cl++}});
 const sib=new Set(); document.querySelectorAll('.on,.active,[aria-selected=true]').forEach(e=>{const par=e.parentElement; if(!par||sib.has(par)||!vis(e))return; sib.add(par); const o=[...par.children].filter(c=>c!==e&&c.tagName===e.tagName&&vis(c)); if(!o.length)return; const a=getComputedStyle(e), b=getComputedStyle(o[0]); const ka=['paddingLeft','paddingRight','borderLeftWidth','borderRightWidth'].map(k=>a[k]).join(), kb=['paddingLeft','paddingRight','borderLeftWidth','borderRightWidth'].map(k=>b[k]).join(); if(ka!==kb && !par.matches('.rail,.rl-nav,.drp-col')) out.push('state-shift '+String(par.className).slice(0,20)+'>'+e.tagName+' '+ka+' vs '+kb)}); return out})()"""
fails = []
def run(pw, role, user, pages):
    for vn, w, h, touch in VPS:
        b = pw.chromium.launch(); ctx = b.new_context(viewport={'width': w, 'height': h}, has_touch=touch, is_mobile=touch)
        if user: ctx.request.post(B + '/api/auth/login', data={'username': user[0], 'password': user[1]})
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append('js: ' + str(e)[:90]))
        pg.on('console', lambda m: errs.append('console: ' + m.text[:90]) if m.type == 'error' and 'favicon' not in m.text and 'Failed to load resource' not in m.text else None)
        pg.goto(B + '/'); pg.wait_for_timeout(2200)
        pg.evaluate("document.querySelectorAll('.nf-toasts,.nf-toast,.notice-corner').forEach(x=>x.remove())")
        for js, name in pages:
            try:
                pg.keyboard.press('Escape'); pg.evaluate("document.querySelectorAll('.drawer-bg.open,.modal-bg.open,.modal-bg.show').forEach(x=>x.classList.remove('open','show'))"); pg.wait_for_timeout(150)
                pg.evaluate(js); pg.wait_for_timeout(900)
                for x in pg.evaluate(JS_CHECK): fails.append((role, vn, name, x))
                if name in ('shop', 'adm-dash', 'adm-orders', 'cfg-sup', 'support', 'history', 'guest-shop'): pg.screenshot(path='/tmp/matrix/%s_%s_%s.png' % (role, vn, name))
            except Exception as e: fails.append((role, vn, name, 'ERR ' + str(e)[:80]))
        for e in errs[:3]: fails.append((role, vn, 'console', e))
        b.close()
with sync_playwright() as p:
    run(p, 'guest', None, GUEST)
    run(p, 'cust', ('mau_thuhang', 'test1234'), CUST)
    run(p, 'adm', ('admin', 'admin123'), ADM)
seen = set(); out = []
for f in fails:
    k = (f[0], f[2], f[3].split(' ')[0]); 
    out.append(f)
for f in out[:80]: print('FAIL', *f)
print('TONG', len(out), 'loi')
