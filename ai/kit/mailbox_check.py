"""Hộp thư và bảng Gmail (D-292): danh sách cuộn trong khung, mỗi thư hai dòng, tìm được, đang gõ thì dữ liệu mới về không làm mất chữ, tải lại trang còn bản nháp.
Chạy: BASE=http://localhost:8090 python3 ai/kit/mailbox_check.py (cần ít nhất một thư và một Gmail)."""
import contextlib
import os
import sys

from playwright.sync_api import sync_playwright

B, ok, bad = os.environ.get("BASE", "http://localhost:8000"), [0], []


def ck(c, m, x=""):
    if c:
        ok[0] += 1
    else:
        bad.append(m)
        print("LOI", m, x)


with sync_playwright() as p:
    br = p.chromium.launch()
    one = br.new_context()  # đăng nhập một lần, dùng chung: đăng nhập dồn dập sẽ bị web chặn
    ck(one.request.post(B + "/api/auth/login", data={"username": "admin", "password": "admin123"}).ok, "đăng nhập")
    me = one.storage_state()
    for w, h in ((1440, 860), (1180, 760), (820, 1000), (390, 800), (320, 640)):
        c = br.new_context(viewport={"width": w, "height": h}, has_touch=w < 1000, storage_state=me)
        g = c.new_page()
        g.on("pageerror", lambda e: ck(False, f"{w} lỗi mã", str(e)[:200]))
        g.goto(B + "/#admin/marketing/thu")
        g.wait_for_timeout(2600)
        pick = "t=>{document.querySelector('#mbB [data-cb=f]').click();return new Promise(r=>setTimeout(()=>{[...document.querySelectorAll('.cp-pop button, .cp-cbp button, [role=option]')].find(e=>e.offsetWidth&&e.textContent.trim().startsWith(t)).click();r()},150))}"
        if w > 900:
            ck(g.evaluate("document.querySelectorAll('#mbM .sp-mg').length>0"), f"{w} PC mở sẵn một người ở khung phải")
        g.evaluate(pick, "Tất cả")
        g.wait_for_timeout(900)
        page = "document.scrollingElement.scrollHeight-innerHeight<=1&&document.scrollingElement.scrollWidth<=innerWidth"
        ck(g.evaluate(page), f"{w} cả trang không cuộn")
        ck(g.evaluate("(()=>{const t=document.getElementById('mkTabs').getBoundingClientRect();return !!t.height&&document.getElementById('mkTabs').contains(document.elementFromPoint(t.x+40,t.y+t.height/2))})()"), f"{w} thấy hàng tab Marketing trên danh sách thư")
        ck(g.evaluate("[...document.querySelectorAll('#mbL .sp-i')].every(e=>e.offsetHeight<=80&&e.scrollWidth<=e.clientWidth+1)"), f"{w} mỗi người hai dòng, không tràn")
        g.evaluate("window._sk=0;new MutationObserver(()=>{if(document.querySelector('#mbL .cp-sk,#mbL [class*=skel]'))_sk++}).observe(document.getElementById('mbL'),{childList:true,subtree:true})")
        g.evaluate(pick, "Đã gửi")
        g.wait_for_timeout(700)
        g.evaluate(pick, "Tất cả")
        g.wait_for_timeout(700)
        ck(g.evaluate("_sk") == 0, f"{w} đổi mục không hiện khung chờ")
        nm = g.evaluate("document.querySelector('#mbL .sp-i1 b').textContent")
        g.fill("#mbQ", nm[:6])
        g.wait_for_timeout(900)
        ck(g.evaluate("n=>[...document.querySelectorAll('#mbL .sp-i1 b')].some(e=>e.textContent===n)", nm), f"{w} tìm ra theo tên")
        g.fill("#mbQ", "")
        g.wait_for_timeout(900)
        ck(g.evaluate("(()=>{const P=[...document.querySelectorAll('#mbL .sp-i')].map(e=>e.dataset.p);return P.length>1&&new Set(P).size===P.length})()"), f"{w} mỗi người một dòng")
        ck(g.evaluate("[...document.querySelectorAll('#mbL .sp-i')].every(n=>{const a=n.querySelector('.zl-fc').getBoundingClientRect(),t=n.querySelector('.sp-tm').getBoundingClientRect(),m=n.querySelector('.sp-i1 b').getBoundingClientRect();return a.right<=m.left&&m.right<=t.left+1&&t.right<=n.getBoundingClientRect().right})"), f"{w} ảnh, tên, giờ không đè nhau")
        st = g.evaluate("(()=>{const o=[];document.querySelectorAll('.mbx *').forEach(e=>{if(!e.offsetWidth||![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))return;const c=getComputedStyle(e),z=parseFloat(c.fontSize);if(z<11||z>16||+c.fontWeight>600||(!/Inter/.test(c.fontFamily)&&!e.closest('svg')))if(!e.closest('svg'))o.push([e.className||e.tagName,z,c.fontWeight])});return o.slice(0,6)})()")
        ck(not st, f"{w} chữ không quá to, quá đậm, quá nhỏ", st)
        if w > 1000:
            g.hover("#mbL .sp-i >> nth=2")
            g.wait_for_timeout(250)
            q = "(()=>{const n=document.querySelectorAll('#mbL .sp-i')[2],r=n.querySelector('.zl-fc').getBoundingClientRect(),k=n.querySelector('.sp-tm').getBoundingClientRect();return [n.querySelector('.zl-fc').contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)),n.querySelector('.sp-tm').contains(document.elementFromPoint(k.x+k.width/2,k.y+k.height/2))]})()"
            ck(g.evaluate(q) == [True, True], f"{w} rê chuột không che ảnh và giờ", g.evaluate(q))
            t0 = g.evaluate("(async()=>{const n=document.querySelectorAll('#mbL .sp-i')[2],p=n.dataset.p,t=performance.now();n.click();while(!(MB.d&&MB.d.thread.peer===p&&document.querySelector('#mbM .sp-mg'))){await new Promise(requestAnimationFrame);if(performance.now()-t>4000)break}return Math.round(performance.now()-t)})()")
            ck(t0 < 150, f"{w} bấm là hiện, dưới 150 ms", t0)
            print(w, "mở thư", t0, "ms")
        g.click('#mbB [data-k="pick"]')
        g.wait_for_timeout(200)
        ck(g.evaluate("[...document.querySelectorAll('#mbL .sp-i')].slice(0,6).every(n=>n.querySelector('.cb').getBoundingClientRect().right<=n.querySelector('.zl-fc').getBoundingClientRect().left+1)"), f"{w} ô chọn có cột riêng, không che ảnh")
        g.click("#mbL .sp-i >> nth=1")
        ck(g.evaluate("document.querySelectorAll('#mbL .sp-i.on').length===1&&/1/.test(document.querySelector('#mbB .tnum').textContent)"), f"{w} chọn được bằng cách bấm dòng")
        ck(g.evaluate("(()=>{const b=document.getElementById('mbB');return b.scrollWidth<=b.clientWidth+1})()"), f"{w} thanh chọn nhiều không tràn")
        g.click('#mbB [data-k="pick"]')
        g.evaluate("document.querySelector('#mbL .sp-i').click()")
        g.wait_for_timeout(1000)
        ck(g.evaluate("document.querySelectorAll('#mbM .sp-mg').length>0"), f"{w} mở được thư")
        ck(g.evaluate("(()=>{const b=document.querySelector('#mbM').getBoundingClientRect();return [...document.querySelectorAll('#mbM .sp-bub')].every(e=>{const r=e.getBoundingClientRect();return r.left>=b.left&&r.right<=b.right+1})})()"), f"{w} bong bóng không tràn khung")
        ck(g.evaluate("(()=>{const L=[...document.querySelectorAll('#mbH button')].filter(e=>e.offsetWidth).map(e=>e.getBoundingClientRect());return L.length>2&&L.every(r=>r.height>=32&&r.width>=32&&Math.abs(r.top+r.height/2-L[0].top-L[0].height/2)<1.5)})()"), f"{w} nút trên khung đọc thẳng hàng, từ 32px")
        ck(g.evaluate("Math.abs(innerHeight-document.getElementById('mbC').getBoundingClientRect().bottom)<=2"), f"{w} ô phản hồi sát đáy màn")
        if w <= 900:
            ck(g.evaluate("getComputedStyle(document.querySelector('#mbH .bkb')).borderTopWidth") == "0px", f"{w} nút quay lại không viền")
        ck(g.evaluate("[...document.querySelectorAll('#mbM iframe')].every(f=>f.contentDocument&&f.offsetHeight>=f.contentDocument.body.scrollHeight)"), f"{w} thư hiện đủ trong hộp, không cuộn lồng")
        if g.query_selector('#mbC [data-k="reply"]'):
            g.click('#mbC [data-k="reply"]')
            g.wait_for_timeout(300)
            ck(g.evaluate("!!document.querySelector('#mbX .rt-b')&&document.getElementById('mbC').getBoundingClientRect().bottom<=innerHeight+1"), f"{w} khung soạn thư có thanh định dạng, không tràn màn")
            g.click("#mbX [contenteditable]")
            g.keyboard.type("Dang go do")
            g.evaluate("window._e=document.querySelector('#mbX [contenteditable]')")
            for _ in range(3):
                g.evaluate("mailLive({what:'list'});mailLive({what:'new',thread:1,name:'x',text:'y'});mailLive({what:'state'});window.dispatchEvent(new Event('focus'))")
                g.wait_for_timeout(500)
            g.keyboard.type(" tiep")
            ck(g.evaluate("document.querySelector('#mbX [contenteditable]')===_e&&_e.innerText.includes('Dang go do tiep')"), f"{w} thư mới về không làm mất chữ đang gõ")
            # sang người khác rồi quay lại: chữ ở đúng người
            g.wait_for_timeout(400)
            if w > 900:
                g.evaluate("document.querySelectorAll('#mbL .sp-i')[1].click()")
                g.wait_for_timeout(500)
                ck(g.evaluate("!(document.querySelector('#mbX [contenteditable]')||{innerText:''}).innerText.includes('Dang go')"), f"{w} chữ đang gõ không lọt sang người khác")
                g.evaluate("document.querySelectorAll('#mbL .sp-i')[0].click()")
                g.wait_for_timeout(500)
            g.reload()
            with contextlib.suppress(Exception):
                g.wait_for_selector("#mbX [contenteditable]", timeout=9000)
            ck(g.evaluate("(document.querySelector('#mbX [contenteditable]')||{innerText:''}).innerText.includes('Dang go do tiep')"), f"{w} tải lại trang còn bản nháp phản hồi")
            g.evaluate("document.querySelector('#mbC [data-k=drop]')?.click()")
            g.wait_for_timeout(300)
            g.evaluate("document.querySelector('.modal-bg.open .is-danger')?.click()")
            g.wait_for_timeout(400)
            ck(g.evaluate("!document.getElementById('mbX')&&!!document.querySelector('#mbC [data-k=reply]')"), f"{w} Hủy thì khung soạn đóng lại")
        g.goto(B + "/#admin/marketing/gmail")
        g.reload()
        g.wait_for_timeout(2600)
        ck(g.evaluate(page), f"{w} bảng Gmail không cuộn cả trang")
        ck(g.evaluate("document.querySelectorAll('.mk-xp').length>0"), f"{w} có cột Thư vào")
        if w > 1360:
            ck(g.evaluate("[...document.querySelectorAll('.mk-xs .mk-st')].filter(e=>e.textContent.length<12).every(e=>e.offsetHeight<24&&e.getBoundingClientRect().right<=e.closest('td').getBoundingClientRect().right+1)"), f"{w} trạng thái nằm gọn một dòng")
        g.click("#sdL .mk-qt >> nth=0")
        g.wait_for_timeout(500)
        g.fill("#ps_daily_max", "900")
        ck(g.evaluate("document.getElementById('psO').disabled&&document.getElementById('ps_daily_max_n').textContent.includes('500')"), f"{w} số thư quá mức thì báo ngay, không lưu được")
        g.fill("#ps_daily_max", "150")
        ck(g.evaluate("(()=>{const b=document.querySelector('.mk-ps').getBoundingClientRect();return !document.getElementById('psO').disabled&&b.left>=0&&b.right<=innerWidth&&b.bottom<=innerHeight})()"), f"{w} cài đặt gửi mở từ số thư của Gmail, vừa màn")
        g.click(".mk-ps [data-x]")
        g.wait_for_timeout(300)
        g.evaluate("document.querySelector('.modal-bg.open .is-danger')?.click()")
        g.wait_for_timeout(300)
        g.click('#sdL [data-c="label"] >> nth=0')
        g.keyboard.type("ghi do")
        g.evaluate("window._e=document.activeElement;MK.senders();mailLive({what:'state'});mailLive({what:'spam',email:'thu@gmail.com'});window.dispatchEvent(new Event('focus'))")
        g.wait_for_timeout(1300)
        ck(g.evaluate("document.activeElement===_e&&_e.value.includes('ghi do')"), f"{w} đang gõ trong bảng Gmail không bị vẽ lại", g.evaluate("[_e.isConnected,_e.outerHTML.slice(0,90),_e.value,document.activeElement.outerHTML.slice(0,160)]"))
        g.keyboard.press("Escape")
        if w <= 900:
            names, op = "[...document.querySelectorAll('.rl-nav .rl')].map(e=>e.getAttribute('aria-label'))", "document.getElementById('rail').classList.contains('open')"
            g.click(".rl-burger")
            g.wait_for_timeout(250)
            ck("Marketing" in g.evaluate(names), f"{w} trong quản trị mở menu ra danh sách quản trị")
            ck(g.evaluate("(()=>{const p=document.querySelector('.rl-panel');return p.getBoundingClientRect().bottom<=innerHeight+1&&document.scrollingElement.scrollHeight<=innerHeight+1})()"), f"{w} menu cuộn bên trong, không tràn màn")
            g.click(".rl-brand")
            g.wait_for_timeout(250)
            ck("Cửa hàng" in g.evaluate(names) and "Marketing" not in g.evaluate(names) and g.evaluate(op), f"{w} bấm logo về danh sách thường, menu còn mở")
            g.click(".rl-adm")
            g.wait_for_timeout(250)
            ck("Marketing" in g.evaluate(names) and "Cửa hàng" not in g.evaluate(names) and g.evaluate(op), f"{w} bấm Quản trị ra danh sách quản trị, menu còn mở")
        c.close()
    c = br.new_context(viewport={"width": 1440, "height": 860}, storage_state=me)
    g = c.new_page()
    g.goto(B + "/#admin/marketing/thu")
    g.wait_for_timeout(2600)
    g.click('#mbA [data-k="new"]')
    g.fill("#mcT", "khach@w.vn")
    g.fill("#mcS", "Chao ban")
    g.wait_for_timeout(500)
    g.reload()
    g.wait_for_timeout(3200)
    ck(g.evaluate("document.querySelector('#mcS')?.value") == "Chao ban", "đang soạn thư mà tải lại thì mở lại đúng bản đang soạn")
    br.close()
print(f"mailbox_check: {ok[0]} đạt, {len(bad)} lỗi")
sys.exit(bool(bad))
