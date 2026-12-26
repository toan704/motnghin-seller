"""Soi đồng bộ mọi màn ở PC, tablet, điện thoại (gương mờ bật): hai gạch chân tab, chữ bị cắt ba chấm, bôi đậm quá 560, sai phông, chữ ngoài 11 tới 24px, nút thấp dưới 30px,
chữ lặp trong một màn, một nhãn mà nhiều icon. Ảnh ở /tmp/shot. Sai: cắt chữ, đậm, phông, cỡ. BASE=<url> python3 ai/kit/tidy_check.py"""
import os,sys,json,re,collections
from playwright.sync_api import sync_playwright
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'opaque_check.py')).read(); ns={}; exec(src[src.index('U = '):src.index('JS = ')],ns); A,C=ns['A'],ns['C']
A+= [('Kinh doanh tiền',"go('admin','biz')","bizView('cash')"),('Chia lợi nhuận',"go('admin','biz')","bizView('share')"),('Quy tắc cảnh báo',"go('admin','biz')","bizRules()"),('Sửa sản phẩm',"go('admin','products')","document.querySelector('#cpV-p .cp-r button.t').click()"),('Kết nối nguồn',"go('admin','products')","CP.setView('sources');setTimeout(()=>document.querySelector('[data-conn]').click(),400);await new Promise(r=>setTimeout(r,900))"),('Thêm khách',"go('admin','users')","document.querySelector('#adm-users .card-hdr .btn-primary').click()"),('Thông báo',"go('admin','dash')","document.querySelector('.rail .nf-bell, .rl-mbell').click()")]
C+=[('Tạo yêu cầu',"go('support')","supNew()"),('Thông báo',"go('shop')","document.querySelector('#tbar .nf-bell')?.click()||document.querySelector('.rl-mbell')?.click()"),('Lịch sử ví',"go('history')","document.querySelectorAll('#histSeg button')[1]?.click()")]
B=os.environ.get('BASE','http://127.0.0.1:8090')
JS=r"""()=>{const over=[...document.querySelectorAll('.drawer-bg.open>.drawer,.modal-bg.open>.modal')].pop(),root=over||document.querySelector('#app')||document.body;const V=e=>{const r=e.getBoundingClientRect();return r.width>1&&r.height>1&&e.checkVisibility({opacityProperty:true,visibilityProperty:true})};const o={bar:[],el:[],wt:[],ff:[],fs:[],ic:[],sm:[],h:[],dup:[]};
const nm=e=>{let s='';for(let x=e,i=0;x&&i<3;x=x.parentElement,i++)s=(x.id?'#'+x.id:x.tagName.toLowerCase()+(x.className&&typeof x.className=='string'?'.'+x.className.trim().split(/\s+/).slice(0,2).join('.'):''))+(s?'>'+s:'');return s};
const own=e=>[...e.childNodes].filter(n=>n.nodeType==3).map(n=>n.textContent.trim()).join(' ').trim();
for(const e of root.querySelectorAll('.kit-ind-tab,.kit-ind-line')){const a=e.parentElement.querySelector(':scope>.on,:scope>.active');if(!a||!V(e))continue;const x=getComputedStyle(a).boxShadow,d=Math.abs(a.getBoundingClientRect().bottom-e.getBoundingClientRect().bottom);if(/inset/.test(x)||d>2)o.bar.push([nm(a),x.slice(0,30),d])}const seen={};
for(const e of root.querySelectorAll('*')){if(!V(e))continue;const c=getComputedStyle(e),t=own(e);
 if(!e.matches('.pc-desc')&&/ellipsis/.test(c.textOverflow)&&e.scrollWidth>e.clientWidth+1||(!e.matches('.pc-desc')&&c.webkitLineClamp!='none'&&e.scrollHeight>e.clientHeight+2))o.el.push([nm(e),(e.innerText||'').slice(0,50)]);
 if(t){const w=+c.fontWeight,s=parseFloat(c.fontSize);if(w>560)o.wt.push([nm(e),w,t.slice(0,24)]);if(!/Inter|mono/i.test(c.fontFamily.split(',')[0]+c.fontFamily))o.ff.push([nm(e),c.fontFamily.slice(0,30),t.slice(0,20)]);if(s>24||s<11)o.fs.push([nm(e),s,t.slice(0,24)]);
  if(t.length>9&&!e.closest('tbody,.sp-l,.pcard,.ed-tbl,.cp-t,[class*=toast],.g-tile')&&/[a-zà-ỹ]/i.test(t))(seen[t]=seen[t]||[]).push(nm(e))}
 if(e.matches('button,a.btn,.btn')&&e.querySelector('svg')){const s=e.querySelector('svg'),l=(e.getAttribute('aria-label')||e.innerText||'').trim().replace(/\s+/g,' ').slice(0,26),r=s.getBoundingClientRect();o.ic.push([l,s.innerHTML.replace(/\s/g,'').slice(0,60),Math.round(r.width),getComputedStyle(s).strokeWidth,getComputedStyle(e).color,getComputedStyle(e).backgroundColor])}
 if(e.matches('button,select,input:not([type=checkbox]):not([type=range]),a.btn')&&innerWidth<1000){const r=e.getBoundingClientRect();if(r.height<30&&r.width<200)o.sm.push([nm(e),Math.round(r.width)+'x'+Math.round(r.height)])}}
for(const [k,v] of Object.entries(seen))if(v.length>1)o.dup.push([k.slice(0,50),v.length,v.slice(0,2)]);
return o}"""
D=collections.defaultdict(dict); IC=collections.defaultdict(lambda:collections.defaultdict(set)); fail=[]
with sync_playwright() as p:
    br=p.chromium.launch(); st={}
    for r,u,q in(('a','admin','admin123'),('c',os.environ.get('CUS','thu_tatca'),'Test1234!')):
        x=p.request.new_context(base_url=B); x.post('/api/auth/login',data={'username':u,'password':q}); st[r]=x.storage_state()
    os.makedirs('/tmp/shot',exist_ok=True)
    for w,h in((1440,860),(820,1180),(390,844)):
        for r,L in(('a',A),('c',C)):
            g=br.new_context(storage_state=st[r],viewport={'width':w,'height':h},device_scale_factor=1).new_page(); er=[]; g.on('pageerror',lambda e:er.append(str(e)[:100])); g.goto(B); g.wait_for_timeout(2300); g.evaluate("GLASS.set(true,60)")
            for i,(nm,js,ac) in enumerate(L):
                g.evaluate("closeDrawer();document.querySelectorAll('.modal-bg.open').forEach(m=>closeModal(m.id));document.querySelector('.nf-pop.open')?.classList.remove('open')"); g.evaluate(js); g.wait_for_timeout(700)
                try:
                    if ac: g.evaluate('async()=>{'+ac+'}'); g.wait_for_timeout(900)
                except Exception as e: fail.append((w,nm,str(e)[:140])); continue
                g.screenshot(path=f'/tmp/shot/{r}{i:02d}-{nm.replace(" ","_")}-{w}.png')
                o=g.evaluate(JS)
                for k in('bar','el','wt','ff','fs','sm','dup'):
                    for x in o[k]:
                        D[k].setdefault(json.dumps(x[0] if k!='dup' else x[0],ensure_ascii=False)+' '+str(x[1:])[:110],[]).append(f'{w}:{nm}')
                for l,s,sz,sw,col,bg in o['ic']: IC[re.sub(r'\d+','#',l)][s].add((sz,sw,col,bg,nm))
            if er: fail.append((w,'JS',er[:3]))
print('KHONG MO',fail)
for k in D:
    print('\n##',k,len(D[k]))
    for a,b in sorted(D[k].items(),key=lambda x:-len(x[1]))[:45]: print(len(b),a[:210],b[:2])
print('\n## nhãn có nhiều icon')
for l,d in IC.items():
    if len(d)>1 and l: print(l,{k[:28]:sorted({x[4] for x in v})[:3] for k,v in d.items()})
n=sum(len(D[k]) for k in('bar','el','wt','ff','fs')); print(f'tidy_check: {n} loi, {len(fail)} man khong mo'); sys.exit(bool(n))
