"""Thứ tự lớp: mọi thứ nổi lên (menu, chuông, ngôn ngữ, popup, danh sách thả, ngày, tin nổi) phải nằm trên cùng, bấm trúng được, ở mọi trang và mọi khổ.
Cách đo: mở từng lớp trên từng trang, soi 45 điểm trong khung của nó, điểm nào bị thành phần khác đè thì báo lỗi. BASE=<url> python3 ai/kit/layer_check.py"""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
A = [("Tổng quan", "go('admin','dash')", ""), ("Kinh doanh", "go('admin','biz')", "bizView('tq')"), ("Làm việc nhóm", "go('admin','biz')", "bizView('share')"), ("Tiền chung", "go('admin','biz')", "bizView('share');teamSub('money')"), ("Đơn hàng", "go('admin','orders')", ""), ("Đơn, đang chọn", "go('admin','orders')", "document.querySelector('#adm-orders tbody input[type=checkbox]').click()"), ("Giao dịch", "go('admin','tx')", ""), ("Khách hàng", "go('admin','users')", ""),
     ("Hỗ trợ, danh sách", "go('admin','sup')", "window.supBack&&innerWidth<=900&&document.querySelector('.sp.r')&&supBack()"), ("Hỗ trợ, đang đọc", "go('admin','sup')", "document.querySelector('.sp-l .sp-i').click()"), ("Hỗ trợ, đang gõ", "go('admin','sup')", "document.querySelector('.sp-l .sp-i').click();document.documentElement.classList.add('kb')"),
     ("Sản phẩm", "go('admin','products')", "CP.setView('products')"), ("Sửa sản phẩm", "go('admin','products')", "CP.setView('products');CP.editProduct(+document.querySelector('#adm-products .cp-r').dataset.id)"), ("Nguồn", "go('admin','products')", "CP.setView('sources')"), ("Cấu hình", "go('admin','cfg')", "cfgGo('shop')"), ("Nhật ký", "go('admin','cfg')", "cfgGo('audit')")]
C = [("Cửa hàng", "go('shop')", ""), ("Lịch sử", "go('history')", ""), ("Hỗ trợ, danh sách", "go('support')", ""), ("Hỗ trợ, đang đọc", "go('support')", "document.querySelector('.sp-l .sp-i').click()"), ("Hỗ trợ, đang gõ", "go('support')", "document.querySelector('.sp-l .sp-i').click();document.documentElement.classList.add('kb')"), ("Nạp tiền", "go('topup')", ""), ("API", "go('api')", ""), ("Tài khoản", "go('account')", "")]
CLR = "()=>{document.documentElement.classList.remove('kb');railToggle(false);window.nfClose&&nfClose();document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));document.querySelectorAll('.modal-bg.open').forEach(m=>closeModal(m.id));closeDrawer();document.body.click()}"
SEE = """q=>{const L=[...document.querySelectorAll(q)].filter(e=>e.offsetWidth&&getComputedStyle(e).visibility!=='hidden'&&getComputedStyle(e).opacity>.5),e=L.pop();if(!e)return 'khong mo';const r=e.getBoundingClientRect(),o={},l=Math.max(0,r.left)+3,t=Math.max(0,r.top)+3,R=Math.min(innerWidth,r.right)-3,b=Math.min(innerHeight,r.bottom)-3;if(R-l<20||b-t<10)return 'ngoai man '+[r.left,r.top,r.right,r.bottom].map(Math.round);
 for(let i=0;i<5;i++)for(let j=0;j<9;j++){const h=document.elementFromPoint(l+(R-l)*i/4*.98+(R-l)*.01,t+(b-t)*j/8*.98+(b-t)*.01);if(!h||h===e||e.contains(h)||h.closest('.nf-toasts,.tipbox'))continue;const k=h.closest('[id],[class]'),n=k.id?'#'+k.id:'.'+String(k.className.baseVal||k.className).slice(0,30);if(h.contains(e))continue;o[n]=(o[n]||0)+1}const s=Object.keys(o);return s.length?s.map(k=>k+' đè '+o[k]+'/45').join(', '):''}"""
O = [("menu", "railToggle(true)", "#rail .rl-panel", 900), ("chuông", "(()=>{const b=[...document.querySelectorAll('.nf-bell')].find(e=>e.offsetWidth);if(!b)return 'bo';b.click()})()", "#nfPanel", 9999), ("ngôn ngữ", "(()=>{innerWidth<=900&&railToggle(true);const b=[...document.querySelectorAll('.lang-btn')].find(e=>e.offsetWidth);if(!b)return 'bo';b.click()})()", ".lang-pop", 9999),
     ("hộp hỏi", "confirmBox({title:'Thử lớp',body:'Nội dung'})", "#modalMsg .modal", 9999), ("popup", "openDrawer('<div class=\"modal-hdr\"><span>Thử</span></div><div class=\"dw-sec\">Nội dung thử lớp</div>')", "#drawer", 9999), ("hộp hỏi trên popup", "openDrawer('<div class=\"dw-sec\">Nội dung thử</div>');confirmBox({title:'Thử lớp',body:'Nội dung'})", "#modalMsg .modal", 9999),
     ("danh sách thả", "(()=>{const b=[...document.querySelectorAll('.view.active .c-dd-btn')].find(e=>{const r=e.getBoundingClientRect();return e.offsetWidth&&r.top>0&&r.bottom<innerHeight&&r.left>=0&&r.right<=innerWidth&&e.contains(document.elementFromPoint(r.left+8,r.top+8))});if(!b)return 'bo';b.click()})()", ".c-dd-menu.portal,.c-dd.open .c-dd-menu", 9999), ("chọn ngày", "(()=>{const b=[...document.querySelectorAll('.view.active .drp-btn')].find(e=>{const r=e.getBoundingClientRect();return e.offsetWidth&&r.top>0&&r.bottom<innerHeight&&r.left>=0&&r.right<=innerWidth});if(!b)return 'bo';b.click()})()", ".drp-pop,#dayPop,.drp-wrap.open .drp", 9999)]
n, bad = 0, []
with sync_playwright() as p:
    br = p.chromium.launch()
    st = {}
    for r, u, q in (("a", "admin", "admin123"), ("c", "thu_baohanh", "Test1234!")):
        x = p.request.new_context(base_url=B)
        assert x.post("/api/auth/login", data={"username": u, "password": q}).ok
        st[r] = x.storage_state()
    for w, h in ((390, 780), (820, 1100), (1440, 820)):
        for r, L in (("a", A), ("c", C)):
            g = br.new_context(storage_state=st[r], viewport={"width": w, "height": h}, is_mobile=w < 900, has_touch=w < 900).new_page()
            g.goto(B)
            g.wait_for_timeout(2300)
            for nm, js, ac in L:
                for on, oj, q, mx in O:
                    if w > mx or ("đang gõ" in nm and (w > 900 or on in ("menu", "chuông", "ngôn ngữ"))):
                        continue
                    try:
                        g.evaluate(CLR)
                        g.evaluate(js)
                        g.wait_for_timeout(320)
                        if ac:
                            g.evaluate("()=>{" + ac + "}")
                            g.wait_for_timeout(380)
                        if g.evaluate(oj) == "bo":
                            continue
                        g.wait_for_timeout(420)
                        n += 1
                        v = g.evaluate(SEE, q)
                    except Exception as e:
                        n += 1
                        v = "lỗi " + str(e)[:110].replace("\n", " ")
                    if v:
                        bad.append(f"FAIL {w} {'QT' if r == 'a' else 'KH'} {nm}, {on}: {v}")
            g.close()
    br.close()
print("\n".join(bad))
print(f"layer_check {n - len(bad)}/{n}")
sys.exit(bool(bad))
