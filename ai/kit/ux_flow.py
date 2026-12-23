"""Đo các yêu cầu tương tác D-150 đến D-154: bấm không nhún, trang nhúng, tab Cấu hình, Nhật ký cuộn, mã QR và âm thanh, hàng cần email.

BASE=http://127.0.0.1:8090 python3 ai/kit/ux_flow.py [1536 820 390]   (dùng DATA_DIR riêng)
"""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
VP = [v for v in ((1536, 860), (820, 1100), (390, 844)) if len(sys.argv) < 2 or str(v[0]) in sys.argv[1:]]
bad, tot = [], 0


def ok(name, cond, info=""):
    global tot
    tot += 1
    if not cond:
        bad.append(name)
        print("FAIL", name, info)


PRESS = """s=>{const e=[...document.querySelectorAll(s)].find(x=>x.checkVisibility()&&x.getBoundingClientRect().top>0&&x.getBoundingClientRect().bottom<innerHeight);if(!e)return null;const r=e.getBoundingClientRect();e.dataset.prs=1;return [r.left+r.width/2,r.top+r.height/2,r.width,r.height]}"""

with sync_playwright() as p:
    ad = p.request.new_context(base_url=B)
    ad.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
    un = [u for u in ad.get("/api/admin/users").json()["users"] if u.get("role") != "admin"][-1]
    ad.post(f"/api/admin/users/{un['id']}/reset-password", data={"password": "Test1234!"})
    cu = p.request.new_context(base_url=B)
    cu.post("/api/auth/login", data={"username": un["username"], "password": "Test1234!"})
    br = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
    for w, h in VP:
        mob = w < 900
        o = {"viewport": {"width": w, "height": h}, "is_mobile": mob, "has_touch": mob}
        pg = br.new_context(storage_state=ad.storage_state(), **o).new_page()
        err = []
        pg.on("pageerror", lambda e: err.append(str(e)[:140]))
        J, W = pg.evaluate, pg.wait_for_timeout
        pg.goto(B + "/#admin/products")
        W(3500)

        def press(pgx, sel, name):
            r = pgx.evaluate(PRESS, sel)
            if not r:
                ok(f"{w} co {name}", False, sel)
                return
            pgx.mouse.move(r[0], r[1])
            pgx.mouse.down()
            pgx.wait_for_timeout(90)
            q = pgx.evaluate("(()=>{const e=document.querySelector('[data-prs]');if(!e)return null;const r=e.getBoundingClientRect();delete e.dataset.prs;return [r.width,r.height]})()")
            pgx.mouse.move(2, h - 2)
            pgx.mouse.up()
            pgx.wait_for_timeout(120)
            ok(f"{w} bam khong nhun: {name}", q is None or (abs(q[0] - r[2]) < 0.2 and abs(q[1] - r[3]) < 0.2), (r[2:], q))

        press(pg, "#cpPBody .cp-r", "hang san pham")
        J("CP.edCur&&CP.edCur.m.close(true)")
        # trang nhung
        J("document.querySelector('#cpPBody').scrollTop=120")
        W(200)
        y0 = J("document.querySelector('#cpPBody').scrollTop")
        pid = J("CP.store.p[3].id")
        J(f"CP.editProduct({pid})")
        W(900)
        ok(f"{w} nhung thay bang", J("!!document.querySelector('#adm-products > .cp-pg-v')&&!document.querySelector('#cpV-p').checkVisibility()&&!document.querySelector('.modal-bg.open')"))
        a = J("(()=>{const r=document.querySelector('.cp-pg-v').getBoundingClientRect(),m=document.querySelector('.main').getBoundingClientRect();return [r.width/m.width,r.bottom,innerHeight]})()")
        ok(f"{w} nhung tran khung", a[0] > 0.98 and a[1] >= a[2] - 12, a)
        ok(f"{w} dia chi rieng", pg.url.endswith(f"#admin/products/{pid}"), pg.url)
        pg.go_back()
        W(500)
        ok(f"{w} nut lui trinh duyet ve bang", J("!document.querySelector('.cp-pg-v')&&document.querySelector('#cpV-p').checkVisibility()"))
        ok(f"{w} giu vi tri cuon", abs(J("document.querySelector('#cpPBody').scrollTop") - y0) < 2)
        J(f"CP.editProduct({pid})")
        W(900)
        pg.fill("#edN", "Doi ten thu")
        J("go('admin','orders')")
        W(500)
        ok(f"{w} roi trang khi chua luu thi hoi", J("!!document.querySelector('.cp-pg-v')&&document.body.innerText.includes('Bỏ thay đổi')"))
        J("[...document.querySelectorAll('.modal-bg.open button')].find(b=>b.textContent.trim()==='Bỏ thay đổi').click()")
        W(700)
        ok(f"{w} bo thi sang trang", J("S.adm==='orders'&&!document.querySelector('.cp-pg-v')"))
        pg.goto(B + f"/?r={w}#admin/products/{pid}")
        W(4500)
        ok(f"{w} mo thang bang dia chi", J("!!document.querySelector('.cp-pg-v.ed')"))
        J("CP.pgClose(true)")
        # Cau hinh
        J("go('admin','cfg');cfgGo('audit','log')")
        W(1500)
        t = J("(()=>{const l=[...document.querySelectorAll('.cf-t .adm-tab')],n=document.querySelector('#cfgNav').getBoundingClientRect();return [l.length,l.every(e=>{const r=e.getBoundingClientRect(),s=e.querySelector('span');return r.left>=n.left-1&&r.right<=n.right+1&&s.scrollWidth<=s.clientWidth+1||getComputedStyle(s).display==='inline'&&r.right<=n.right+1})]})()")
        ok(f"{w} thay du 7 tab", t == [7, True], t)
        r = J("(()=>{const e=document.querySelector('#auditBody'),b=e.getBoundingClientRect();return [e.scrollHeight>e.clientHeight+20,b.left+60,b.top+120,b.bottom<=innerHeight+1]})()")
        pg.mouse.move(r[1], r[2])
        pg.mouse.wheel(0, 500)
        W(400)
        ok(f"{w} Nhat ky cuon duoc", J("document.querySelector('#auditBody').scrollTop+document.body.scrollTop+scrollY+document.querySelector('#cfgMain').scrollTop") > 200, r)
        ok(f"{w} Nhat ky khong con ma so tran", J("[...document.querySelectorAll('.au-m .o')].every(e=>!/^\\d+(,\\d+)+$/.test(e.textContent))"))
        J("cfgGo('audit','bak')")
        W(900)
        ok(f"{w} Sao luu tran het ngang", J("document.querySelector('#bkList').getBoundingClientRect().width/document.querySelector('#cfgMain').getBoundingClientRect().width") > 0.98)
        ok(f"{w} quan tri khong loi js", not err, err[:3])
        pg.context.close()
        # khach
        cx = br.new_context(storage_state=cu.storage_state(), **o)
        pg = cx.new_page()
        err2 = []
        pg.on("pageerror", lambda e: "Mất kết nối" in str(e) or err2.append(str(e)[:140]))  # bài đo tự chặn /api/products
        J, W = pg.evaluate, pg.wait_for_timeout
        pg.goto(B + "/")
        W(3500)
        press(pg, ".btn-primary", "nut chinh")
        J("document.querySelector('.pcard:not(.out)').scrollIntoView({block:'center'})")
        W(400)
        press(pg, ".pcard:not(.out)", "the san pham")
        J("document.querySelectorAll('.modal-bg.open').forEach(m=>closeModal(m.id));go('history')")
        W(1200)
        ok(f"{w} Don mua khong khung bo", J("(()=>{const s=getComputedStyle(document.querySelector('#histOrders'));return s.borderTopWidth==='0px'&&s.borderRadius==='0px'})()"))
        J("go('topup')")
        W(900)
        J("window.__sfx=[];tpSet(200000)")
        pg.click("#tpGo")
        W(3200)
        q = J("(()=>{const m=document.querySelector('.qrm').getBoundingClientRect(),i=document.querySelector('#tpQrImg img').getBoundingClientRect();return [m.width,i.width,m.left>=0&&m.right<=innerWidth&&m.top>=0&&m.bottom<=innerHeight+1]})()")
        ok(f"{w} QR lon", q[2] and (q[1] >= 310 if not mob else q[1] >= 220), q)
        s = J("window.__sfx")
        ok(f"{w} am tao ma va dem nguoc", s[0] == "qr" and "tick" in s and "tock" in s, s)
        J("tpMute();window.__sfx=[]")
        W(2200)
        ok(f"{w} tat tieng thi im", J("window.__sfx.length") == 0)
        J("tpMute();closeModal('modalQr');tpSuccess(204000,4000,300000,{code:'NAPTEST'})")
        W(700)
        ok(f"{w} nap xong co am va bien nhan", J("window.__sfx.includes('paid')&&document.querySelector('#modalTpOk .rc-big').textContent.includes('204.000')"))
        J("closeModal('modalTpOk')")
        # hang can email
        sent = []
        pg.route("**/api/orders", lambda rt: (sent.append(rt.request.post_data_json), rt.fulfill(status=200, json={"ok": True, "balance": 1000, "order": {"code": "MNX1", "product_id": 1, "product_name": "Slot Canva", "qty": 1, "delivered": 0, "unit_price": 1, "total": 1, "refund": 0, "status": "completed", "accounts": ["Đã kích hoạt cho a@b.com"], "created_at": 1, "email": "a@b.com"}})) if rt.request.method == "POST" else rt.continue_())
        J("go('shop')")
        W(800)
        pg.route("**/api/products*", lambda rt: rt.abort())
        J("(()=>{const p=SHOP.find(x=>x.stock>0);p.need=1;p.maxq=1;S.mail='sai';openBuy(p.id)})()")
        W(500)
        J("buyNow()")
        W(300)
        ok(f"{w} email sai thi chua mua", not sent and J("!!document.querySelector('#bqMail')"))
        pg.fill("#bqMail", "a@b.com")
        J("window.__sfx=[];buyNow()")
        W(900)
        ok(f"{w} gui email khi mua", sent and sent[0].get("email") == "a@b.com", sent)
        ok(f"{w} mua xong co am va bien nhan", J("window.__sfx.includes('buy')&&document.querySelector('#modalDone.open').textContent.includes('a@b.com')"))
        ok(f"{w} khach khong loi js", not err2, err2[:3])
        cx.close()
print(f"{tot - len(bad)}/{tot} dat")
sys.exit(1 if bad else 0)
