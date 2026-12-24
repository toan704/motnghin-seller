#!/usr/bin/env python3
"""D-061: thong bao trong ung dung. Khach va admin dang mo trang, mot ben gay su kien, ben kia phai thay pop-up, am bao va chuong.
Dung: python3 ai/kit/notif_flow.py [base_url]  (can DATA_DIR rieng, khach mau_thuhang / test1234, admin / admin123)"""
import sys
import requests
from playwright.sync_api import sync_playwright

B = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8096'
bad = []

def chk(ok, msg):
    print(('OK   ' if ok else 'LOI ') + msg)
    if not ok: bad.append(msg)

u = requests.Session(); u.post(B + '/api/auth/login', json={'username': 'mau_thuhang', 'password': 'test1234'})
a = requests.Session(); a.post(B + '/api/auth/login', json={'username': 'admin', 'password': 'admin123'})
orders = [o for o in u.get(B + '/api/orders?limit_=60').json()['orders'] if (o.get('war') or {}).get('s') == 'active']
if not orders:
    print('BO QUA: khong co don con bao hanh'); sys.exit(0)
code = orders[0]['code']
a.post(B + '/api/notifs/read', json={'all': True}); u.post(B + '/api/notifs/read', json={'all': True})

with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    cu = b.new_context(viewport={'width': 1440, 'height': 900}); cu.request.post(B + '/api/auth/login', data={'username': 'mau_thuhang', 'password': 'test1234'})
    ca = b.new_context(viewport={'width': 1440, 'height': 900}); ca.request.post(B + '/api/auth/login', data={'username': 'admin', 'password': 'admin123'})
    pu = cu.new_page(); pa = ca.new_page()
    for pg in (pu, pa): pg.on('pageerror', lambda e: errs.append(str(e)))
    pu.goto(B + '/'); pa.goto(B + '/'); pu.wait_for_timeout(2500); pa.wait_for_timeout(2500)
    chk(pu.locator('.nf-bell').count() >= 1 and pa.locator('.nf-bell').count() >= 1, 'co chuong thong bao o khach va admin')
    # 1. Khach gui yeu cau -> admin thay pop-up. Admin tra loi -> khach thay pop-up + am + chuong
    ex = [c for c in u.get(B + '/api/warranty').json().get('claims', []) if c['status'] in ('pending', 'working')]
    if ex: cl = ex[0]['id']
    else:
        r = u.post(B + f'/api/orders/{code}/warranty', json={'kind': 'replace', 'qty': 1, 'reason': 'kiem tra thong bao'}); chk(r.ok, 'khach tao yeu cau ' + str(r.status_code) + r.text[:80]); cl = r.json()['claim']['id']
        pa.wait_for_timeout(1500)
        chk(pa.evaluate('NF.unread') >= 1 and pa.locator('#nfToasts .nf-t').count() >= 1, 'admin: pop-up khi khach gui yeu cau')
    r = a.post(B + f'/api/admin/warranty/{cl}/say', json={'text': 'shop dang xu ly'}); chk(r.ok, 'admin tra loi ' + str(r.status_code))
    pu.wait_for_timeout(1500)
    chk(pu.locator('#nfToasts .nf-t').count() >= 1, 'khach: pop-up hien khi admin tra loi')
    chk(pu.evaluate('(window.__chimes||0)>0||!!window.__chimePending'), 'khach: co am bao')
    n = pu.evaluate('NF.unread'); chk(n >= 1 and pu.locator('.rl-atools .bell-n').first.is_visible(), f'khach: chuong hien so chua doc ({n})')
    pu.locator('.rl-atools .nf-bell').first.click(); pu.wait_for_timeout(400)
    chk(pu.locator('#nfPanel.open .nf-i.un').count() >= 1, 'khach: bang thong bao co muc chua doc')
    chk(pu.locator('#nfPanel .nf-chips').count() == 0, 'khach: bang thong bao khong co chip nhom')
    pu.locator('#nfPanel .nf-i.un').first.click(); pu.wait_for_timeout(500)
    chk(pu.evaluate("S.tab") == 'support', 'khach: bam thong bao ho tro dua vao trang Ho tro')
    # 2. Khach nhan -> admin thay thong bao
    before = pa.evaluate('NF.unread')
    u.post(B + f'/api/warranty/{cl}/say', json={'text': 'xin chao admin'})
    pa.wait_for_timeout(1500)
    chk(pa.evaluate('NF.unread') > before, 'admin: chuong tang khi khach nhan')
    # 3. Don gian cho khach: khong chip nhom, khong nut danh dau, khong cai dat; tu ghi nhan da doc
    pu.evaluate("go('notifs')"); pu.wait_for_timeout(600)
    chk(pu.locator('#view-notifs.active .nf-full .nf-i').count() >= 1, 'khach: trang Thong bao co danh sach')
    chk(pu.locator('#view-notifs .nf-chips').count() == 0 and pu.locator('#view-notifs .nf-lk').count() == 0 and pu.locator('#view-notifs .nf-sw').count() == 0, 'khach: khong chip nhom, khong nut danh dau, khong cai dat')
    pu.wait_for_timeout(2600)
    chk(pu.evaluate('NF.unread') == 0, 'khach: tu ghi nhan da doc sau khi xem')
    pa.evaluate("go('admin','sup')"); pa.wait_for_timeout(1200)
    chk(pa.evaluate("(()=>{NF.filter='';document.querySelector('.rl-atools .nf-bell').click();return 1})()") == 1, 'admin: mo chuong')
    pa.wait_for_timeout(500)
    chk(pa.locator('#nfPanel .nf-chips').count() == 0 and pa.locator('#nfPanel .nf-lk').count() == 0, 'admin: khong chip nhom, khong nut danh dau da doc')
    chk(pu.evaluate("NF.items.every(n=>n.grp==='support')") and pa.evaluate("NF.items.every(n=>['support','order','wallet','customer','cost'].includes(n.grp))"), 'khach chi nhan thong bao ho tro; admin them don, vi, khach, gia von')
    pa.evaluate("nfClose()")
    # 4. Cau hinh do admin dat: tat pop-up toan he thong -> khach khong thay pop-up
    cfg = a.get(B + '/api/admin/settings').json()
    ops = (cfg.get('settings') or cfg).get('ops')
    if ops:
        a.put(B + '/api/admin/settings', json={'ops': {**ops, 'pop_events': {**(ops.get('pop_events') or {}), 'warranty': False}}})
        pu.reload(); pu.wait_for_timeout(2500)
        a.post(B + f'/api/admin/warranty/{cl}/say', json={'text': 'phan hoi thu 2'}); pu.wait_for_timeout(1300)
        chk(pu.locator('#nfToasts .nf-t').count() == 0 and pu.evaluate('NF.unread') >= 1, 'admin tat pop-up: khach khong thay pop-up nhung van co thong bao')
        a.put(B + '/api/admin/settings', json={'ops': {**ops, 'pop_events': {**(ops.get('pop_events') or {}), 'warranty': True}}})
    # 5. Dien thoai: bang thong bao nam tron trong man hinh
    pm = b.new_context(viewport={'width': 390, 'height': 844}); pm.request.post(B + '/api/auth/login', data={'username': 'mau_thuhang', 'password': 'test1234'})
    m = pm.new_page(); m.goto(B + '/'); m.wait_for_timeout(2500)
    m.click('.rl-burger'); m.wait_for_timeout(300)
    m.locator('.rl-tools .nf-bell').click(); m.wait_for_timeout(400)
    ok = m.evaluate("(()=>{const r=document.getElementById('nfPanel').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.top>=0&&r.bottom<=innerHeight})()")
    chk(ok, 'dien thoai: bang thong bao nam tron trong man hinh')
    chk(not errs, 'khong loi JS ' + str(errs[:2]))
    b.close()
print('FAILS', bad); sys.exit(1 if bad else 0)
