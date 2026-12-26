"""Phần dính (tiêu đề bảng, thanh nút, ô tìm) phải có nền đặc khi cuộn, cả lúc tắt và bật gương mờ, sáng và tối.
Cách đo: cuộn từng khung, chỗ nào phần dính đang có nội dung trôi phía sau mà nền trong suốt thì báo lỗi. BASE=<url> python3 ai/kit/opaque_check.py"""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
U = "(await API.get('/api/admin/users?from=0')).users.filter(x=>x.username!='admin').sort((a,b)=>(b.orders||0)-(a.orders||0))[0].id"
A = [("Tổng quan", "go('admin','dash')", ""), ("Kinh doanh", "go('admin','biz')", "pickRange('30d');bizView('tq')"), ("KD Sản phẩm", "go('admin','biz')", "bizView('prod')"), ("KD Khách", "go('admin','biz')", "bizView('user')"), ("KD Nguồn", "go('admin','biz')", "bizView('sup')"),
     ("Popup ví nguồn", "go('admin','biz')", "bzDrill('sup',(SUPS.find(s=>s.name=='Kho Sao Mai')||SUPS[1]).id)"), ("Popup khách", "go('admin','biz')", f"bzDrill('user',{U})"), ("Ví các nguồn", "go('admin','biz')", "srcWallets()"),
     ("Đơn hàng", "go('admin','orders')", "pickRange('30d')"), ("Popup đơn", "go('admin','orders')", "document.querySelector('#adm-orders tr.clickable').click()"), ("Giao dịch", "go('admin','tx')", "pickRange('30d')"), ("Khách hàng", "go('admin','users')", ""), ("Thông tin khách", "go('admin','users')", f"userInfo({U})"),
     ("Hỗ trợ", "go('admin','sup')", "document.querySelector('.sp-l .sp-i').click()"), ("Sản phẩm", "go('admin','products')", ""), ("Nguồn", "go('admin','products')", "CP.setView('sources')")] + [(f"Cấu hình {k}", "go('admin','cfg')", f"cfgGo('{k}')") for k in ("shop", "bank", "wallet", "ops", "buy", "tg", "audit")]
C = [("Cửa hàng", "go('shop')", ""), ("Mua", "go('shop')", "document.querySelector('.pcard').click()"), ("Lịch sử", "go('history')", ""), ("Chi tiết đơn", "go('history')", "document.querySelector('#hBody tr.clickable').click()"), ("Hỗ trợ", "go('support')", "document.querySelector('.sp-l .sp-i').click()"), ("Nạp tiền", "go('topup')", ""), ("API", "go('api')", ""), ("Tài khoản", "go('account')", "")]
JS = r"""async()=>{const out=new Set(),over=[...document.querySelectorAll('.drawer-bg.open>.drawer,.modal-bg.open>.modal')].pop(),root=over||document.querySelector('.view.active');if(!root)return ['khong thay man'];
 const al=e=>{const c=getComputedStyle(e),m=c.backgroundColor.match(/[\d.]+/g)||[];if(c.backgroundImage!=='none')return 1;const s=c.backgroundColor;return s==='transparent'?0:/\/|rgba/.test(s)?+m[m.length-1]:1};
 const L=[root,...root.querySelectorAll('*')].filter(e=>e.offsetWidth>80&&/auto|scroll/.test(getComputedStyle(e).overflowY)&&e.scrollHeight>e.clientHeight+30);
 for(const s of L){for(const y of [s.scrollHeight,90]){s.scrollTop=y;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));const S=s.getBoundingClientRect();
  for(const e of s.querySelectorAll('*')){const c=getComputedStyle(e);if(c.position!=='sticky'||c.pointerEvents==='none'||!e.offsetWidth)continue;const r=e.getBoundingClientRect();if(r.height<14||r.height>S.height*.6||r.bottom<S.top+4||r.top>S.bottom-4)continue;
   for(const f of [.12,.5,.88]){const x=r.left+r.width*f,yy=Math.min(Math.max(r.top+r.height/2,S.top+3),S.bottom-3),st=document.elementsFromPoint(x,yy),i=st.findIndex(q=>q===e||e.contains(q));if(i<0)continue;let k=i,a=0,o=1;for(;k<st.length&&(st[k]===e||e.contains(st[k])||st[k].contains(e)&&st[k].closest('thead,tr')&&s.contains(st[k])&&st[k]!==s&&st[k].tagName!=='TABLE'&&st[k].tagName!=='DIV');k++)a=1-(1-a)*(1-al(st[k]));
    const b=st[k];if(b&&s.contains(b)&&b!==s&&!b.contains(e)&&a<.97)out.add((e.id?'#'+e.id:e.tagName+'.'+String(e.className).slice(0,40))+' nen '+a.toFixed(2)+' lo '+(b.tagName+'.'+String(b.className).slice(0,24)))}}}s.scrollTop=0}
 return [...out].slice(0,4)}"""
n, bad = 0, []
with sync_playwright() as p:
    br = p.chromium.launch()
    st = {}
    for r, u, q in (("a", "admin", "admin123"), ("c", os.environ.get('CUS','thu_tatca'), "Test1234!")):
        x = p.request.new_context(base_url=B)
        assert x.post("/api/auth/login", data={"username": u, "password": q}).ok
        st[r] = x.storage_state()
    for w, h in ((1440, 820), (820, 1100), (390, 780)):
        for r, L in (("a", A), ("c", C)):
            g = br.new_context(storage_state=st[r], viewport={"width": w, "height": h}).new_page()
            g.goto(B)
            g.wait_for_timeout(2300)
            for nm, js, ac in L:
                g.evaluate("closeDrawer();document.querySelectorAll('.modal-bg.open').forEach(m=>closeModal(m.id))")
                g.evaluate(js)
                g.wait_for_timeout(800)
                try:
                    if ac:
                        g.evaluate("async()=>{" + ac + "}")
                        g.wait_for_timeout(900)
                except Exception as e:
                    bad.append(f"FAIL {w} {nm}: không mở được {str(e)[:80]}")
                    continue
                for gl, th in ((0, "light"), (1, "light"), (1, "dark")):
                    g.evaluate(f"GLASS.set({'true' if gl else 'false'},0);document.documentElement.setAttribute('data-theme','{th}')")
                    g.wait_for_timeout(250)
                    n += 1
                    v = g.evaluate(JS)
                    if v:
                        bad.append(f"FAIL {w} {nm} {'gương' if gl else 'thường'} {th}: {v}")
                g.evaluate("GLASS.set(false,60);document.documentElement.setAttribute('data-theme','light')")
print("\n".join(bad))
print(f"opaque_check {n - len(bad)}/{n}")
sys.exit(bool(bad))
