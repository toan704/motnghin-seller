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
        g.evaluate("document.querySelector('#mbN [data-f=all]').click()")
        g.wait_for_timeout(900)
        page = "document.scrollingElement.scrollHeight-innerHeight<=1&&document.scrollingElement.scrollWidth<=innerWidth"
        ck(g.evaluate(page), f"{w} cả trang không cuộn")
        ck(g.evaluate("[...document.querySelectorAll('.mb-i')].every(e=>e.offsetHeight<=60&&e.scrollWidth<=e.clientWidth+1)"), f"{w} mỗi thư hai dòng, không tràn")
        # đổi mục không nháy khung chờ
        g.evaluate("window._sk=0;new MutationObserver(()=>{if(document.querySelector('#mbL .cp-sk,#mbL [class*=skel]'))_sk++}).observe(document.getElementById('mbL'),{childList:true,subtree:true});document.querySelector('#mbN [data-f=sent]').click()")
        g.wait_for_timeout(700)
        g.evaluate("document.querySelector('#mbN [data-f=all]').click()")
        g.wait_for_timeout(700)
        ck(g.evaluate("_sk") == 0, f"{w} đổi mục không hiện khung chờ")
        nm = g.evaluate("document.querySelector('.mb-w span').textContent")
        g.fill("#mbQ", nm[:6])
        g.wait_for_timeout(900)
        ck(g.evaluate("n=>document.querySelectorAll('.mb-i').length>0&&[...document.querySelectorAll('.mb-w span')].some(e=>e.textContent===n)", nm), f"{w} tìm ra thư theo tên")
        g.click("#mbQx")
        g.wait_for_timeout(700)
        g.evaluate("[...document.querySelectorAll('.mb-o')][0].click()")
        g.wait_for_timeout(1000)
        ck(g.evaluate("document.querySelectorAll('.mb-g').length>0"), f"{w} mở được thư")
        if g.query_selector('#mbR [data-k="reply"]'):
            g.click('#mbR [data-k="reply"]')
            g.wait_for_timeout(300)
            g.click("#mbX [contenteditable]")
            g.keyboard.type("Dang go do")
            g.evaluate("(()=>{window._e=document.querySelector('#mbX [contenteditable]')})()")
            for _ in range(3):
                g.evaluate("mailLive({what:'list'});mailLive({what:'new',thread:1,name:'x',text:'y'});mailLive({what:'state'});window.dispatchEvent(new Event('focus'))")
                g.wait_for_timeout(500)
            g.keyboard.type(" tiep")
            ck(g.evaluate("document.querySelector('#mbX [contenteditable]')===_e&&_e.innerText.includes('Dang go do tiep')"), f"{w} thư mới về không làm mất chữ đang gõ")
            g.wait_for_timeout(500)
            g.reload()
            with contextlib.suppress(Exception):
                g.wait_for_selector("#mbX [contenteditable]", timeout=9000)
            ck(g.evaluate("(document.querySelector('#mbX [contenteditable]')||{innerText:''}).innerText.includes('Dang go do tiep')"), f"{w} tải lại trang còn bản nháp phản hồi")
            g.evaluate("document.querySelector('#mbR [data-k=drop]')?.click()")
            g.wait_for_timeout(300)
            g.evaluate("document.querySelector('#modalMsg.open .btn-danger')?.click()")
            g.wait_for_timeout(300)
        g.goto(B + "/#admin/marketing/gmail")
        g.reload()
        g.wait_for_timeout(2600)
        ck(g.evaluate(page), f"{w} bảng Gmail không cuộn cả trang")
        ck(g.evaluate("document.querySelectorAll('.mk-xp').length>0"), f"{w} có cột Thư vào")
        if w > 1360:
            ck(g.evaluate("[...document.querySelectorAll('.mk-xs .mk-st')].filter(e=>e.textContent.length<12).every(e=>e.offsetHeight<24&&e.getBoundingClientRect().right<=e.closest('td').getBoundingClientRect().right+1)"), f"{w} trạng thái nằm gọn một dòng")
        g.click('#sdL [data-c="label"] >> nth=0')
        g.keyboard.type("ghi do")
        g.evaluate("window._e=document.activeElement;MK.senders();mailLive({what:'state'});mailLive({what:'spam',email:'thu@gmail.com'});window.dispatchEvent(new Event('focus'))")
        g.wait_for_timeout(1300)
        ck(g.evaluate("document.activeElement===_e&&_e.value.includes('ghi do')"), f"{w} đang gõ trong bảng Gmail không bị vẽ lại", g.evaluate("[_e.isConnected,_e.outerHTML.slice(0,90),_e.value,document.activeElement.outerHTML.slice(0,160)]"))
        g.keyboard.press("Escape")
        c.close()
    c = br.new_context(viewport={"width": 1440, "height": 860}, storage_state=me)
    g = c.new_page()
    g.goto(B + "/#admin/marketing/thu")
    g.wait_for_timeout(2600)
    g.click('#mkTools [data-k="new"]')
    g.fill("#mcT", "khach@w.vn")
    g.fill("#mcS", "Chao ban")
    g.wait_for_timeout(500)
    g.reload()
    g.wait_for_timeout(3200)
    ck(g.evaluate("document.querySelector('#mcS')?.value") == "Chao ban", "đang soạn thư mà tải lại thì mở lại đúng bản đang soạn")
    br.close()
print(f"mailbox_check: {ok[0]} đạt, {len(bad)} lỗi")
sys.exit(bool(bad))
