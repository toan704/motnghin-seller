"""Kiem tra: re chuot tu bong bong sang nut Tra loi roi bam duoc (ca hai phia), danh sach khong bi co dong."""
import sys
from playwright.sync_api import sync_playwright
B = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8096'
f = []
with sync_playwright() as p:
    b = p.chromium.launch(); a = b.new_context(viewport={'width': 1280, 'height': 820})
    a.request.post(B + '/api/auth/login', data={'username': 'admin', 'password': 'admin123'}); ap = a.new_page()
    ap.goto(B + '/'); ap.wait_for_timeout(2500); ap.evaluate("go('admin','sup')"); ap.wait_for_timeout(1500)
    ap.evaluate("document.querySelectorAll('.nf-toasts,.nf-toast').forEach(x=>x.remove())")
    ap.locator('#spListA .sp-i').nth(1).click(); ap.wait_for_timeout(1000)
    hs = ap.evaluate("[...document.querySelectorAll('#spListA .sp-i')].map(e=>Math.round(e.getBoundingClientRect().height))")
    if len(set(hs)) != 1 or hs[0] != 92: f.append(('row-heights', hs))
    for sel in ('.sp-mg.ot', '.sp-mg.me'):
        bub = ap.locator('#spM ' + sel + ' .sp-bub').first; bb = bub.bounding_box(); r = ap.locator('#spM ' + sel + ' .sp-rb').first
        ap.mouse.move(bb['x'] + 30, bb['y'] + 10); ap.wait_for_timeout(150); rr = r.bounding_box()
        gx = bb['x'] + bb['width'] + 4 if 'ot' in sel else bb['x'] - 4
        ap.mouse.move(gx, rr['y'] + 14, steps=5); ap.mouse.move(rr['x'] + 14, rr['y'] + 14, steps=5); ap.mouse.click(rr['x'] + 14, rr['y'] + 14); ap.wait_for_timeout(300)
        if not ap.evaluate("document.getElementById('spRp').innerText.trim()"): f.append(('reply-click', sel))
        ap.evaluate("supReply(0)")
    b.close()
print('FAILS', f); sys.exit(1 if f else 0)
