#!/usr/bin/env python3
"""D-053: tren may tinh, khach chua dang nhap khong thay cau hoi thuong gap hay chan trang khi vua mo trang.
Dung: python3 ai/kit/guest_fold.py [base_url]   (can server chay, mac dinh http://localhost:8096)"""
import sys
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8096'
SIZES = [(1920, 913), (1920, 1080), (2560, 1440), (1440, 900), (1280, 720), (1024, 768), (800, 1000), (390, 844), (390, 1400)]
JS = """() => { const g = document.getElementById('shopGrid'), i = document.getElementById('shopInfo'); let sc = document.scrollingElement;
  for (let n = g.parentElement; n && n !== document.body; n = n.parentElement) { const o = getComputedStyle(n).overflowY; if ((o === 'auto' || o === 'scroll') && n.scrollHeight > n.clientHeight + 2) { sc = n; break; } }
  const bottom = sc === document.scrollingElement ? innerHeight : sc.getBoundingClientRect().top + sc.clientHeight;
  return Math.max(0, Math.round(bottom - i.getBoundingClientRect().top)); }"""

def main():
    bad = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for login in (False, True):
          for w, h in SIZES:
            c = b.new_context(viewport={'width': w, 'height': h})
            if login: c.request.post(BASE + '/api/auth/login', data={'username': 'mau_thuhang', 'password': 'test1234'})
            pg = c.new_page()
            pg.goto(BASE + '/'); pg.wait_for_timeout(1500)
            px = pg.evaluate(JS)
            print(f"{'khach da dang nhap' if login else 'khach'} {w}x{h}: phan FAQ lo ra = {px}px")
            if px: bad.append((login, w, h, px))
            c.close()
        b.close()
    print('FAILS', bad)
    sys.exit(1 if bad else 0)

main()
