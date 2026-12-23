"""Luong Ho tro phia KHACH tren mobile 390 va PC 1280: tao phieu, dinh kem, dan anh, xem anh, tra loi, nut quay lai, huy, chuong/am bao khi tai lai.
Chay: DATA_DIR=/tmp/x server o port 8096; B=http://127.0.0.1:8096 python3 ai/kit/sup_flow.py   (can: DATA_DIR=... python3 ai/kit/mkcustomer.py)"""
import os, io, json, sys
from playwright.sync_api import sync_playwright
from PIL import Image
B = os.environ.get('B', 'http://127.0.0.1:8096'); U = os.environ.get('CUST', 'mau_thuhang'); PW = os.environ.get('CPW', 'test1234')
bad = []
def ck(n, ok, info=''):
    print(('OK  ' if ok else 'FAIL'), n, info)
    if not ok: bad.append(n)
def png():
    b = io.BytesIO(); Image.new('RGB', (64, 48), (240, 100, 90)).save(b, 'PNG'); return b.getvalue()
def run(p, vp, w, h, touch):
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    rq = p.request.new_context(base_url=B); rq.post('/api/auth/login', data={'username': U, 'password': PW}); st = rq.storage_state()
    ra = p.request.new_context(base_url=B); ra.post('/api/auth/login', data={'username': 'admin', 'password': 'admin123'})
    ctx = b.new_context(storage_state=st, viewport={'width': w, 'height': h}, has_touch=touch, is_mobile=touch); pg = ctx.new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:160]))
    pg.goto(B + '/'); pg.wait_for_timeout(2200); pg.evaluate("go('support')"); pg.wait_for_timeout(1200)
    t = lambda n, ok, i='': ck(f'[{vp}] {n}', ok, i)
    # tao phieu (don dau tien du dieu kien)
    pg.evaluate("supNew()"); pg.wait_for_timeout(700)
    opts = pg.evaluate("document.querySelectorAll('#spMdB .sp-o:not(.dis)').length"); t('co don du dieu kien de chon', opts > 0, opts)
    if not opts: b.close(); return
    pg.click('#spMdB .sp-o:not(.dis)'); pg.fill('#spReason', 'Tai khoan khong dang nhap duoc'); pg.click('#spMdB .sp-fa .btn-primary'); pg.wait_for_timeout(1300)
    t('hien cac buoc sau khi gui', pg.evaluate("document.querySelectorAll('#spMdB .sp-st li').length") == 3)
    pg.click('#spMdB .sp-fa .btn-primary'); pg.wait_for_timeout(1500)
    cid = pg.evaluate("warState().SP.sel"); t('tao phieu', isinstance(cid, int), cid)
    t('co tin nhan tu dong cho khach cho', pg.evaluate("[...document.querySelectorAll('.sp-sys,.sp-auto')].some(e=>/hệ thống xử lý/.test(e.textContent))"))
    # dinh kem file qua input
    pg.set_input_files('#spFile', {'name': 'loi.png', 'mimeType': 'image/png', 'buffer': png()}); pg.wait_for_timeout(1200)
    t('khay co 1 tep sau khi chon', pg.evaluate("document.querySelectorAll('#spTray > *').length") == 1)
    # dan anh Ctrl+V
    pg.evaluate("""(()=>{const dt=new DataTransfer();const a=Uint8Array.from(atob('%s'),c=>c.charCodeAt(0));dt.items.add(new File([a],'image.png',{type:'image/png'}));document.getElementById('spIn').focus();document.getElementById('spIn').dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))})()""" % __import__('base64').b64encode(png()).decode()); pg.wait_for_timeout(1200)
    t('dan anh them vao khay (2 tep)', pg.evaluate("document.querySelectorAll('#spTray > *').length") == 2, pg.evaluate("document.querySelectorAll('#spTray > *').length"))
    pg.fill('#spIn', 'Anh chup man hinh'); pg.click('#spSend'); pg.wait_for_timeout(1400)
    imgs = pg.evaluate("document.querySelectorAll('.sp-img').length"); t('tin nhan hien anh', imgs >= 2, imgs)
    pg.click('.sp-img >> nth=0'); pg.wait_for_timeout(500); t('xem anh mo', pg.evaluate("!!document.querySelector('#spLb.open')"))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(500); t('Esc dong xem anh', pg.evaluate("!document.getElementById('spLb')"))
    # tra loi (reply)
    mid = pg.evaluate("warState().WAR.claims.find(c=>c.id==warState().SP.sel).msgs.find(m=>m.id).id")
    pg.evaluate("supReply(%d)" % mid); pg.wait_for_timeout(300); t('hien khung tra loi', pg.evaluate("!!document.querySelector('#spRp .sp-rq, #spRp > *')"))
    pg.fill('#spIn', 'Tra loi tin dau'); pg.press('#spIn', 'Enter'); pg.wait_for_timeout(1300)
    t('tin co trich dan', pg.evaluate("!!document.querySelector('.sp-q')"))
    if touch or w <= 900:
        pg.evaluate("supBack()"); pg.wait_for_timeout(500)
        t('quay lai ve danh sach (mobile)', pg.evaluate("(()=>{const u=document.getElementById('spU');const l=document.querySelector('#spU .sp-l');return u&&!u.classList.contains('r')&&l.getBoundingClientRect().width>40})()"))
        pg.click('.sp-i >> nth=0'); pg.wait_for_timeout(600); t('mo lai phieu tu danh sach', pg.evaluate("document.getElementById('spU').classList.contains('r')"))
    # admin tra loi -> chua doc, chuong, am bao khi tai lai
    r = ra.post('/api/admin/warranty/%d/say' % cid, data={'text': 'Shop dang kiem tra', 'atts': [], 'reply': 0}); t('admin tra loi', r.ok, r.status)
    pg.evaluate("sessionStorage.clear()"); pg.goto(B + '/'); pg.wait_for_timeout(2500)
    t('tieu de tab co so chua xem', pg.title().startswith('('), pg.title())
    t('chuong co so', pg.evaluate("(document.querySelector('.nf-bell .bell-n')||{}).textContent") not in (None, '', '0'))
    t('am bao phat hoac cho cham dau tien', pg.evaluate("(window.__chimes||0)>0||!!window.__chimePending"))
    pg.mouse.click(5, 5); pg.wait_for_timeout(400)
    # huy yeu cau
    pg.evaluate("go('support')"); pg.wait_for_timeout(1500); pg.evaluate("supSel(%d)" % cid); pg.wait_for_timeout(800)
    pg.screenshot(path=f'/tmp/sup_{vp}.png'); print('   dbg', pg.evaluate("[warState().SP.sel, (warState().WAR.claims.find(c=>c.id==warState().SP.sel)||{}).status, document.getElementById('spH').innerText.slice(0,80)]"))
    t('co nut Huy yeu cau', pg.evaluate("!!document.querySelector('[onclick*=supCancel]')"))
    pg.evaluate("supCancel()"); pg.wait_for_timeout(500); pg.evaluate("document.querySelector('#confirmBox .btn-primary, .confirm .btn-primary, .modal-bg.open .btn-danger, .modal-bg.open .btn-primary').click()"); pg.wait_for_timeout(1400)
    st_ = pg.evaluate("warState().WAR.claims.find(c=>c.id==warState().SP.sel).status"); t('huy -> trang thai cancelled', st_ in ('cancelled', 'canceled', 'huy'), st_)
    t('sau huy khong con nut Huy', pg.evaluate("!document.querySelector('[onclick*=supCancel]')"))
    t(f'khong loi JS', not errs, errs[:2]); b.close()
with sync_playwright() as p:
    run(p, 'pc', 1280, 800, False); run(p, 'mobile', 390, 844, True)
print('FAILS', bad); raise SystemExit(1 if bad else 0)
