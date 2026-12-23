"""Kiểm tra đồng bộ thời gian thực: không cần F5. Dùng: python3 ai/kit/realtime.py [base_url]"""
import sys
import requests
from playwright.sync_api import sync_playwright

B = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8096'
bad = []
with sync_playwright() as p:
    b = p.chromium.launch(); er = []
    c = b.new_context(viewport={'width': 1280, 'height': 800}); c.request.post(B + '/api/auth/login', data={'username': 'mau_thuhang', 'password': 'test1234'})
    pg = c.new_page(); pg.on('pageerror', lambda x: er.append(str(x)))
    pg.goto(B + '/'); pg.wait_for_timeout(2500); pg.evaluate("go('topup')"); pg.wait_for_timeout(1000)
    top = lambda: pg.evaluate("document.querySelector('#tpBody tr')?.innerText.replace(/\\s+/g,' ')||''")
    u = requests.Session(); u.post(B + '/api/auth/login', json={'username': 'mau_thuhang', 'password': 'test1234'})
    code = u.post(B + '/api/topups', json={'amount': 40000}).json()['topup']['code']
    pg.wait_for_timeout(1500)
    if code not in top(): bad.append('Lich su nap khong tu cap nhat khi tao ma QR (can F5)')
    txt = pg.evaluate("[...document.querySelectorAll('.pager')].map(e=>e.innerText).join('|')")
    if 'Hiển thị' in txt: bad.append('Con chu phan trang: ' + txt)
    if er: bad.append('pageerror ' + str(er))
    b.close()
print('FAILS', bad)
