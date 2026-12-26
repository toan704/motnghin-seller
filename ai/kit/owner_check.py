"""Các điều chủ dự án đã chốt ở D-185 đến D-190, đo trên trang thật ở bốn khổ. Chạy: BASE=http://127.0.0.1:8090 python3 ai/kit/owner_check.py"""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
bad, n = [], 0


def ck(name, ok, got=""):
    global n
    n += 1
    if not ok:
        bad.append(f"FAIL {name}: {got}")


with sync_playwright() as p:
    st = {}
    for u, q in (("admin", "admin123"), ("thu_tatca", "Test1234!")):
        x = p.request.new_context(base_url=B)
        x.post("/api/auth/login", data={"username": u, "password": q})
        st[u] = x.storage_state()
    br = p.chromium.launch()
    for W, H in ((1700, 950), (1366, 820), (820, 1100), (393, 852)):
        k = dict(viewport={"width": W, "height": H}, is_mobile=W < 900, has_touch=W < 900)
        c = br.new_context(storage_state=st["thu_tatca"], **k).new_page()
        c.on("pageerror", lambda e: bad.append(f"FAIL JS {e}"))
        c.goto(B)
        c.wait_for_timeout(2500)
        c.evaluate("go('shop')")
        c.wait_for_timeout(600)
        o = c.evaluate("()=>[...document.querySelectorAll('.pcard.out .pc-out')].map(e=>{const i=e.parentElement;return [getComputedStyle(e).backgroundColor,Math.abs(e.offsetHeight-i.clientHeight)]})")
        ck(f"{W} hết hàng phủ đen mờ kín ảnh", o and all("0.4" in a and d <= 1 for a, d in o), o[:2])
        c.evaluate("go('api')")
        c.wait_for_timeout(1000)
        c.wait_for_selector("#apSw .opblock", timeout=8000)
        c.evaluate("async()=>{for(const k of (await API.get('/api/me/keys')).keys)await API.del('/api/me/keys/'+k.id);await apiDraw()}")
        c.wait_for_timeout(300)
        c.click("#akGo")
        c.wait_for_timeout(900)
        r = c.evaluate("()=>({m:document.querySelectorAll('.modal-bg.open').length,k:(document.getElementById('akVal')||{}).textContent||'',f:document.querySelectorAll('#view-api input').length})")
        ck(f"{W} tạo khóa một chạm, không form", r["m"] == 0 and r["f"] == 0 and len(r["k"]) > 30, r)
        c.evaluate("apiTo('balance')")
        o = c.locator('[id$="-balance"]').first
        o.locator(".execute").click()
        c.wait_for_timeout(1200)
        t = o.locator(".live-responses-table .response-col_status").last.inner_text()
        ck(f"{W} Swagger gọi thử số dư ra 200", t.strip().startswith("200"), t)
        i = c.evaluate("()=>{const v=document.querySelector('#view-api');return [document.querySelector('#apSw').shadowRoot.querySelectorAll('.opblock').length,document.documentElement.scrollWidth-innerWidth,v.scrollWidth-v.clientWidth]}")
        ck(f"{W} Swagger đủ 9 lệnh, không tràn", i == [9, 0, 0], i)
        i = c.evaluate("()=>{const r=document.querySelector('#apSw').shadowRoot;return [...r.querySelectorAll('.scheme-container,.version-stamp,.version,.try-out')].filter(e=>e.offsetWidth).length}")
        ck(f"{W} API không còn ô Servers, Authorize, nhãn phiên bản", i == 0, i)
        c.evaluate("go('topup')")
        c.wait_for_timeout(700)
        i = c.evaluate("()=>['#tpMain','#tpGuide'].map(q=>{const r=document.querySelector(q).getBoundingClientRect();return [Math.round(r.top),Math.round(r.bottom)]})")
        ck(f"{W} Nạp tiền: hai thẻ cao bằng nhau", W < 901 or i[0] == i[1], i)
        c.evaluate("async()=>{for(const k of (await API.get('/api/me/keys')).keys.slice(0,1))await API.del('/api/me/keys/'+k.id)}")
        if W > 900:
            c.evaluate("go('shop')")
            c.wait_for_timeout(500)
            z = c.evaluate("()=>{const t=document.querySelector('#tbar').getBoundingClientRect();return [t.top<60,innerWidth-t.right<40,document.querySelectorAll('#tbar .tb-ic,#tbar .lang-btn').length,[...document.querySelectorAll('.rail .rl-atools,.rail .rl-tools')].filter(e=>e.offsetWidth).length]}")
            ck(f"{W} công cụ ở góc phải trên Cửa hàng, không ở thanh bên", z[0] and z[1] and z[2] == 4 and z[3] == 0, z)
        g = br.new_context(storage_state=st["admin"], **k).new_page()
        g.on("pageerror", lambda e: bad.append(f"FAIL JS {e}"))
        g.goto(B)
        g.wait_for_timeout(2500)
        g.evaluate("go('admin','sup')")
        g.wait_for_timeout(1500)
        for i in range(3):
            g.evaluate(f"document.querySelectorAll('.sp-l .sp-i')[{i}].click()")
            g.wait_for_timeout(700)
            a = g.evaluate("()=>{const a=document.querySelector('.sp-ocx .acc');if(!a)return null;a.textContent='mot.dia.chi.email.rat.dai.de.thu.giao.dien@tenmienkhachhang.example';return [a.scrollWidth-a.clientWidth,getComputedStyle(a).textOverflow,a.closest('.sp-oc').scrollWidth-a.closest('.sp-oc').clientWidth]}")
            ck(f"{W} thẻ đơn {i} hiện đủ tài khoản", a and a[0] <= 0 and a[1] != "ellipsis" and a[2] <= 0, a)
            g.evaluate("innerWidth<900&&window.supBack&&supBack()")
        g.evaluate("go('admin','biz')")
        g.wait_for_timeout(1500)
        g.evaluate("bizView('sup')")
        g.wait_for_timeout(700)
        t = g.evaluate("()=>[document.querySelectorAll('#bizMain thead th').length,document.querySelectorAll('#bizMain tbody small').length]")
        ck(f"{W} bảng nguồn tối đa 7 cột, không dòng phụ", t[0] <= 7 and t[1] == 0, t)
        for s in ("Kho riêng", "Kho Sao Mai", "Fast Sub"):
            g.evaluate(f"()=>{{const s=SUPS.find(s=>s.name=='{s}');if(s)bzDrill('sup',s.id)}}")
            g.wait_for_timeout(1300)
            d = g.evaluate("()=>{const t=document.querySelector('.ngp'),q=document.querySelector('.ngp-m'),v=document.querySelector('#bzD svg');return t&&[t.innerText.replace(/[\\d.,%đ+−/:]+/g,' ').trim().split(/\\s+/).length,t.scrollWidth-t.clientWidth,v?Math.abs(v.clientWidth-q.clientWidth):0,[...document.querySelectorAll('.ngp-t b,.ngp-l b')].filter(e=>e.scrollWidth>e.clientWidth+1).length]}")
            ck(f"{W} popup {s} dưới 40 chữ, biểu đồ kín khung, số không cắt", d and d[0] <= 40 and d[1] <= 8 and d[2] <= 1 and d[3] == 0, d)
            g.evaluate("closeDrawer()")
        g.evaluate("bizView('share');teamSub('money')")
        g.wait_for_timeout(1400)
        d = g.evaluate("""()=>{const m=document.getElementById('tmMain'),t=[...document.querySelectorAll('#tmTabs button')].map(b=>b.getBoundingClientRect()),n=document.getElementById('bkN');return [document.querySelectorAll('#bkBox .bz-c').length===3,m.scrollWidth-m.clientWidth,Math.min(...t.slice(1).map((r,i)=>r.left-t[i].right)),n?n.clientWidth:200,document.getElementById('drpWrap').offsetWidth]}""")
        ck(f"{W} Tiền chung không tràn, tab cách nhau, ô ghi chú đủ rộng, không lọc ngày thừa", d[0] and d[1] <= 0 and d[2] >= 4 and d[3] >= 90 and d[4] == 0, d)
        d = g.evaluate("(()=>{const a=document.querySelector('.bk-h .drp-btn').getBoundingClientRect(),b=document.querySelector('.bk-h > .btn').getBoundingClientRect();return [a.top-b.top,a.height-b.height]})()")
        ck(f"{W} nút chọn đợt thẳng hàng với nút Tất toán", abs(d[0]) <= 1 and abs(d[1]) <= 1, d)
        u = br.new_context(**k).new_page()
        # Hàng thử chỉ khách thử thấy, nên đưa danh sách của khách thử cho trang chưa đăng nhập
        lst = c.request.get(B + "/api/products").body()
        u.route("**/api/products*", lambda r, *_, b=lst: r.fulfill(body=b, content_type="application/json"))
        u.goto(B)
        u.wait_for_timeout(2300)
        for nm, js in (("một danh mục", "document.querySelector('.g-tile').click()"), ("tìm ít hàng", "gPick('');const q=document.getElementById('shopQ');q.value='canva';q.dispatchEvent(new Event('input'))"), ("tìm không ra", "const q=document.getElementById('shopQ');q.value='zzzz';q.dispatchEvent(new Event('input'))")):
            u.evaluate("()=>{" + js + "}")
            u.wait_for_timeout(700)
            d = u.evaluate("()=>['gHead','shopGrid'].map(i=>document.getElementById(i)).concat(document.querySelector('.shop-bar')).filter(e=>e&&e.offsetWidth).map(e=>Math.round(e.getBoundingClientRect().left+parseFloat(getComputedStyle(e).paddingLeft)))")
            ck(f"{W} chưa đăng nhập, {nm}: tiêu đề, lưới, ô tìm thẳng mép trái", d and max(d) - min(d) <= 1, d)
        # Góc nhìn khách: công cụ chung có ở mọi trang, mép phải không nhảy
        ed = []
        for t, q in (("shop", "#shopGrid"), ("history", "#hBody"), ("topup", "#view-topup .pg"), ("account", "#view-account .pg")):
            c.evaluate(f"closeModal('modalBuy');go('{t}')")
            c.wait_for_timeout(900)
            ed.append(c.evaluate("q=>{const e=[...document.querySelectorAll(q)].find(e=>e.offsetWidth);return [e?Math.round(e.getBoundingClientRect().right):0]}", q))
        ck(f"{W} đổi trang mép phải lệch dưới 40px", W <= 900 or max(e[0] for e in ed) - min(e[0] for e in ed) <= 40, ed)
        # Popup có nút phụ bên trong: nút Hủy không được chiếm nhãn của nút khác
        g.evaluate("()=>{document.getElementById('msgExtra').innerHTML='<button onclick=\"closeModal(1)\">Rời nhóm</button>';confirmBox({title:'x',body:'y',keepExtra:true})}")
        ck(f"{W} nút trong popup giữ đúng nhãn", g.inner_text("#msgExtra button") == "Rời nhóm")
        g.evaluate("closeModal('modalMsg');go('admin','cfg')")
        g.wait_for_timeout(900)
        d = g.evaluate("()=>[...document.querySelectorAll('#adm-cfg .cfg-live[hidden]')].filter(e=>e.offsetWidth).length")
        ck(f"{W} khung cấu hình đã ẩn thì không lọt sang tab khác", d == 0, d)
    br.close()
print("\n".join(bad))
print(f"owner_check {n - len(bad)}/{n}")
sys.exit(bool(bad))
