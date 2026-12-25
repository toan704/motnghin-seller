"""Đợt 24/12 chiều (D-211 đến D-216): chat không dựng lại, cuộn tự tải, logo, avatar, hạng khách, cấu hình một nơi, làm việc nhóm.
Chạy: BASE=http://127.0.0.1:8090 python3 ai/kit/ops_check.py (cần bộ dữ liệu thử lớn)."""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
bad = n = 0


def ck(t, ok, d=""):
    global bad, n
    n += 1
    bad += not ok
    print("OK  " if ok else "FAIL", t, "" if ok else d)


SAY = """async()=>{const M=document.getElementById('spM'),card=M.querySelector('.sp-oc'),keep=[...M.querySelectorAll('.sp-mg,img')],ta=document.getElementById('spIn'),n=M.querySelectorAll('.sp-mg').length;let rm=0;
const o=new MutationObserver(l=>l.forEach(x=>rm+=x.removedNodes.length));o.observe(M,{childList:true});ta.value='Kiem tra '+Date.now();supType(ta);const p=supSay(),now=M.querySelectorAll('.sp-mg').length-n;await p;await new Promise(r=>setTimeout(r,1500));
return {rm,now,card:card===M.querySelector('.sp-oc'),keep:keep.every(b=>b.isConnected),ta:ta===document.getElementById('spIn')&&!ta.value,add:M.querySelectorAll('.sp-mg').length-n}}"""
SCROLL = """async([b,box])=>{const e=document.querySelector(box),a=[];for(let i=0;i<5;i++){a.push(document.getElementById(b).rows.length);e.scrollTop=e.scrollHeight;const s=e.closest('.adm-sub').querySelector('.am-s');if(s)s.scrollIntoView({block:'end'});await new Promise(r=>setTimeout(r,500))}return a}"""
with sync_playwright() as p:
    br = p.chromium.launch(args=["--no-sandbox"])
    st = {}
    for u, q in (("admin", "admin123"), ("thu_baohanh", "Test1234!")):
        x = p.request.new_context(base_url=B)
        x.post("/api/auth/login", data={"username": u, "password": q})
        st[u] = x.storage_state()
    for W, H in ((1536, 864), (820, 1180), (390, 844)):
        k = {"viewport": {"width": W, "height": H}, "is_mobile": W < 700, "has_touch": W < 700}
        g = br.new_context(storage_state=st["admin"], **k).new_page()
        er = []
        g.on("pageerror", lambda e: er.append(str(e)[:160]))
        g.goto(B)
        g.wait_for_timeout(2500)
        J = lambda s, t=0: (g.evaluate(s), g.wait_for_timeout(t))[0]  # noqa: E731
        J("go('admin','sup')", 1500)
        J("supSel(warState().ADMW.claims.find(c=>c.status==='pending').id)", 900)
        d = J(SAY)
        ck(f"{W} gửi tin: hiện ngay, thẻ đơn và tin cũ giữ nguyên", d["rm"] == 0 and d["now"] == 1 and d["card"] and d["keep"] and d["ta"] and d["add"] == 1, d)
        for tab, body, box in (("orders", "oBody", "#adm-orders .tbl-wrap"), ("users", "uBody", "#adm-users .tbl-wrap")):
            J(f"go('admin','{tab}');window.pickRange&&S.adm==='orders'&&pickRange('30d')", 1500)
            a = g.evaluate(SCROLL, [body, box])
            ck(f"{W} {tab} cuộn tới đâu tải tới đó", a[-1] >= a[0] * 3 or not J("!!document.querySelector('#" + f"adm-{tab}" + " .am-s')"), a)
            t = J(f"document.querySelector('#adm-{tab}').innerText")
            ck(f"{W} {tab} không còn chữ Xem thêm, Đã hiện", "Xem thêm" not in t and "Đã hiện" not in t)
        J("go('admin','orders')", 1200)
        d = J("()=>{const r=[...oBody.rows].slice(0,20);return [r.length,r.filter(x=>!x.querySelector('.pd-l :is(svg,img)')).length,r.filter(x=>!x.querySelector('.us-c :is(.av-d svg,img)')).length,new Set(r.map(x=>x.querySelector('.av-d')&&x.querySelector('.av-d').innerHTML)).size,r.filter(x=>[...x.querySelectorAll('.pd-n,.us-n')].some(e=>e.getBoundingClientRect().right>e.closest('td').getBoundingClientRect().right+1)).length]}")
        ck(f"{W} đơn nào cũng có logo sản phẩm, avatar có màu, chữ không tràn ô", d[1] == 0 and d[2] == 0 and d[3] > 3 and d[4] == 0, d)
        if W > 1280:
            d = J("()=>[[...oBody.rows].slice(0,30).filter(x=>!x.querySelector('.via svg')).length,!!document.querySelector('#adm-orders th .bz-q'),[...oBody.querySelectorAll('.src-lg svg')].length]")
            ck(f"{W} cột Mua qua có icon và dấu hỏi giải thích", d[0] == 0 and d[1] and d[2] > 0, d)
        J("go('admin','orders')", 900)
        ck(f"{W} lãi âm ghi dấu trừ màu đỏ, không có +-", J("!/\\+\\s*[-−]/.test(document.querySelector('#adm-orders').innerText)"))
        J("go('admin','users')", 1200)
        t = J("document.querySelector('#adm-users').innerText")
        ck(f"{W} hạng Kim cương, Vàng, Bạc", all(x in t for x in ("Kim cương", "Vàng", "Bạc")) and "Khách lớn" not in t and "Khách khá" not in t)
        J("go('admin','cfg');cfgGo('ops','qty')", 900)
        ck(f"{W} Cấu hình không còn Giá và nguồn, Số lượng hiển thị", J("!document.querySelector('#cfgNav [data-k=buy]')&&!document.querySelector('#adm-cfg').innerText.includes('Số lượng hiển thị')&&!!document.querySelector('#ddShort .c-dd-btn')"))
        J("go('admin','products')", 1100)
        d = J("()=>{const b=document.createElement('div');b.innerHTML='<label data-tap-ok><input type=checkbox class=cb><b>x</b></label><div data-tap-ok><input type=checkbox class=cb><b>x</b></div>';document.body.append(b);const r=[...b.querySelectorAll('b')].map(x=>{x.click();return x.previousElementSibling.checked});b.remove();return r}")
        ck(f"{W} bấm chữ hay mép cạnh ô tích thì ô được tích đúng một lần", d == [True, True], d)
        J("CP.editProduct(+document.querySelector('.cp-r[data-id]').dataset.id)", 1300)
        ck(f"{W} trang sửa sản phẩm có Số lượng hiển thị", J("!!document.querySelector('[data-sq]')"))
        J("document.querySelector('.ed-bk').click()", 400)
        J("go('admin','biz');bizView('share');teamSub('cal')", 1700)
        d = J("()=>{const m=document.getElementById('bizMain');return [document.querySelectorAll('.tm-d').length%7,document.querySelectorAll('.tm-e').length,m.scrollWidth-m.clientWidth]}")
        ck(f"{W} lịch nhóm đủ tuần, có rảnh bận, không tràn", d[0] == 0 and d[1] > 0 and d[2] <= 0, d)
        J("document.querySelector('.tm-d.now').click()", 500)
        d = J("()=>{const m=document.querySelector('#modalTeam .modal').getBoundingClientRect(),b=[...document.querySelectorAll('.tm-pk')].map(e=>e.getBoundingClientRect().right);return [m.left>=0&&m.right<=innerWidth,document.querySelectorAll('.tm-pk button').length,Math.max(...b)-Math.min(...b),!!document.querySelector('#tmA')]}")
        ck(f"{W} bấm một ngày: mỗi người hai nút Rảnh Bận thẳng cột, có chỗ thêm họp", d[0] and d[1] >= 2 and d[2] <= 1 and d[3], d)
        J("closeModal('modalTeam');teamSub('money')", 1200)
        d = J("()=>{const m=document.getElementById('bizMain');return [document.querySelectorAll('.bk-t tbody tr').length,m.scrollWidth-m.clientWidth,[...document.querySelectorAll('.bk b,.bk-i span,.bk-t td span')].filter(e=>e.scrollWidth>e.clientWidth+1&&!e.classList.contains('sp-gav')).length,document.querySelectorAll('.bk-f input').length]}")
        ck(f"{W} tiền chung: đủ người, không tràn, không cắt chữ, chỉ hai ô nhập", d[0] > 0 and d[1] <= 0 and d[2] == 0 and d[3] == 2, d)
        J("go('admin','cfg');cfgGo('tg','ev')", 1000)
        d = J("()=>[document.querySelectorAll('.ev-g').length,document.querySelectorAll('.ev-r:not(.ev-h)').length,[...document.querySelectorAll('.ev-r')].filter(r=>r.children.length!==6||r.scrollWidth>r.clientWidth+1).length,!!document.querySelector('#ddTmB .c-dd-btn')]")
        ck(f"{W} bảng thông báo đủ 4 nhóm, 18 sự kiện, thẳng cột", d[0] == 4 and d[1] == 18 and d[2] == 0 and d[3], d)
        J("go('admin','biz');bizView('share');teamSub('cal')", 300)
        ck(f"{W} không lỗi mã", not er, er)
        g = br.new_context(storage_state=st["thu_baohanh"], **k).new_page()
        g.goto(B)
        g.wait_for_timeout(2300)
        J("go('support')", 1300)
        J("supSel(warState().WAR.claims.find(c=>c.status==='pending').id)", 900)
        d = J(SAY)
        ck(f"{W} khách gửi tin: thẻ đơn giữ nguyên", d["rm"] == 0 and d["now"] == 1 and d["card"] and d["keep"] and d["add"] == 1, d)
    br.close()
print(f"ops_check: {n - bad}/{n}")
sys.exit(1 if bad else 0)
