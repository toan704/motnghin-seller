"""Bảng thẳng hàng (D-276): trong một dòng mọi ô một dòng chữ cùng tâm dọc, cột nút thao tác thẳng mép phải giữa các dòng, đầu cột cùng phía với số liệu bên dưới, chữ không dính cột bên cạnh.
Chạy: BASE=http://127.0.0.1:8090 python3 ai/kit/row_check.py"""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
L = ["go('admin','dash')", "go('admin','biz')", "bizView('prod')", "bizView('user')", "bizView('sup')", "document.querySelectorAll('.su-b button')[1].click()", "document.querySelectorAll('.su-b button')[2].click()", "go('admin','orders')", "go('admin','tx')", "go('admin','users')", "go('admin','marketing')", "MK.go('kho')", "MK.go('gmail')", "teamSub('money')", "go('admin','cfg');cfgGo('audit')", "go('history')", "go('topup')"]
JS = """()=>{const o=[],box=c=>{const r=document.createRange();r.selectNodeContents(c);const R=[...r.getClientRects()].filter(x=>x.width>0&&x.height>0);if(!R.length)return null;return {t:Math.min(...R.map(x=>x.top)),b:Math.max(...R.map(x=>x.bottom)),l:Math.min(...R.map(x=>x.left)),r:Math.max(...R.map(x=>x.right))}};
document.querySelectorAll('table').forEach(t=>{if(!t.checkVisibility()||!t.tHead||!t.tBodies[0])return;const id=t.tBodies[0].id||t.className;const H=[...t.tHead.rows[0].cells];
const R=[...t.tBodies[0].rows].filter(r=>r.cells.length===H.length&&r.offsetHeight&&getComputedStyle(r).display==='table-row').slice(0,30);const act=[];
R.forEach((r,i)=>{const m=r.getBoundingClientRect(),y=(m.top+m.bottom)/2;let pr=null;[...r.cells].forEach((c,j)=>{if(!c.offsetWidth)return;const b=box(c);if(!b){return}
if(b.b-b.t<34&&Math.abs((b.t+b.b)/2-y)>1.6)o.push(`${id} cot "${H[j].textContent.trim()}" lech doc ${(((b.t+b.b)/2)-y).toFixed(1)}`);
if(pr!=null&&b.l-pr<7)o.push(`${id} cot "${H[j].textContent.trim()}" dinh cot truoc ${(b.l-pr).toFixed(0)}`);pr=b.r;
const B=[...c.querySelectorAll('button.icon-btn,button.cp-act,button.mk-mo')].filter(x=>x.offsetWidth);if(B.length&&j===r.cells.length-1&&getComputedStyle(c).display!=='none')act.push(B[B.length-1].getBoundingClientRect().right)});});
if(act.length>1&&Math.max(...act)-Math.min(...act)>1)o.push(`${id} nut thao tac lech ngang ${(Math.max(...act)-Math.min(...act)).toFixed(0)}`);
H.forEach((h,j)=>{if(!h.offsetWidth||!h.textContent.trim())return;const C=R.map(r=>r.cells[j]).filter(c=>c&&c.offsetWidth),a=getComputedStyle(h).textAlign,n=C.filter(c=>getComputedStyle(c).textAlign!==a&&!(['start','left'].includes(a)&&['start','left'].includes(getComputedStyle(c).textAlign))&&!(['end','right'].includes(a)&&['end','right'].includes(getComputedStyle(c).textAlign))).length;if(n)o.push(`${id} cot "${h.textContent.trim()}" dau cot khac phia so lieu`)})});return [...new Set(o)]}"""
bad = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    for W, H in ((1714, 900), (1366, 720), (1100, 760)):
        c = b.new_context(viewport={"width": W, "height": H})
        c.request.post(B + "/api/auth/login", data={"username": "admin", "password": "admin123"})
        g = c.new_page()
        g.goto(B)
        g.wait_for_timeout(1500)
        for s in L:
            try:
                g.evaluate("async()=>{" + s + "}")
            except Exception as e:
                print("X", s, str(e)[:80])
            g.wait_for_timeout(900)
            for x in g.evaluate(JS):
                bad.setdefault(x, f"{W} {s[-30:]}")
for k, v in bad.items():
    print(v, "|", k)
print(f"row_check: {len(bad)} lỗi")
sys.exit(bool(bad))
