"""Soi khe hở phía trên tiêu đề bảng dính khi cuộn, ở các mức phóng của Windows. BASE=... python3 ai/kit/gap_check.py"""
import io
import os
import sys

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
FIND = """()=>{const o=[];document.querySelectorAll('thead th, .cp-th, .cp-t > .h, .au-d').forEach(th=>{if(!th.offsetWidth)return;const st=getComputedStyle(th).position==='sticky'?th:getComputedStyle(th.parentElement).position==='sticky'?th.parentElement:th.closest('thead')&&getComputedStyle(th.closest('thead')).position==='sticky'?th.closest('thead'):null;if(!st)return;let s=st.parentElement;while(s&&!(s.scrollHeight>s.clientHeight+40&&/auto|scroll/.test(getComputedStyle(s).overflowY)))s=s.parentElement;if(!s||o.includes(s))return;o.push(s)});window.__s=o;return o.length}"""
bad, n = [], 0
with sync_playwright() as p:
    b = p.chromium.launch()
    x = p.request.new_context(base_url=B)
    x.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
    for Z in (1, 1.1, 1.25, 1.5):
        g = b.new_context(storage_state=x.storage_state(), viewport={"width": int(1920 / Z), "height": int(900 / Z)}, device_scale_factor=Z).new_page()
        g.goto(B)
        g.wait_for_timeout(2300)
        for s in ("go('admin','biz');bizView('prod')", "bizView('user')", "bizView('sup')", "go('admin','orders')", "go('admin','tx')", "go('admin','users')", "go('admin','products')", "CP.setView('sources')", "go('admin','cfg');setTimeout(()=>[...document.querySelectorAll('#adm-cfg button.adm-tab')].find(b=>/Nhật ký/.test(b.textContent)).click(),500)"):
            g.evaluate("()=>{" + s + "}")
            g.wait_for_timeout(1300)
            for i in range(g.evaluate(FIND)):
                hit = 0
                for y in (61, 87.4, 113.3, 139.7, 158):
                    if g.evaluate(FIND) <= i:
                        break
                    r = g.evaluate("([i,y])=>{const s=__s[i];s.scrollTop=y;const r=s.getBoundingClientRect(),c=parseFloat(getComputedStyle(s).borderTopWidth);return [r.left+2,r.top+c,r.width-20]}", [i, y])
                    if r[2] < 100:
                        break
                    g.wait_for_timeout(60)
                    im = np.asarray(Image.open(io.BytesIO(g.screenshot(clip={"x": r[0], "y": r[1], "width": r[2], "height": 6}))).convert("L")).astype(int)
                    hit = max(hit, int((im[: max(2, int(4 * Z))].max() - im[: max(2, int(4 * Z))].min(axis=1)).max()))
                n += 1
                if hit > 40:
                    bad.append(f"FAIL phong {Z} {s[:34]} khung {i}: lot chu, do tuong phan {hit}")
    b.close()
print("\n".join(bad))
print(f"gap_check {n - len(bad)}/{n}")
sys.exit(bool(bad))
