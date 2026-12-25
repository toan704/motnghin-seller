"""Đo bộ lõi giao diện (D-145) trên mọi trang quản trị và trang khách, bốn khung màn.

BASE=http://127.0.0.1:8090 python3 ai/kit/core_check.py [1280 768 390 340]   (dùng DATA_DIR riêng)
Bắt các lớp lỗi: chữ đậm hơn 550 hoặc mỏng hơn 400, chữ trong bảng đậm nhạt lẫn lộn, checkbox gốc của trình duyệt, ô chọn lệch chiều cao
hoặc có viền kiểu cũ, đầu bảng trong suốt khi cuộn, số bị cắt, thành phần đè nhau, tràn ngang, sai icon nguồn, mở chậm.
"""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
VP = [v for v in ((1280, 800), (768, 1024), (390, 844), (340, 720)) if len(sys.argv) < 2 or str(v[0]) in sys.argv[1:]]
ADM = [("dash", "go('admin','dash')"), ("biz", "go('admin','biz')"), ("tx", "go('admin','tx')"), ("users", "go('admin','users')"), ("orders", "go('admin','orders')"), ("sup", "go('admin','sup')"), ("products", "go('admin','products');CP.setView('products')"), ("sources", "go('admin','products');CP.setView('sources')")]
ADM += [("cfg-" + k + "-" + s, f"go('admin','cfg');cfgGo('{k}','{s}')") for k, s in (("shop", "home"), ("shop", "plat"), ("shop", "stk"), ("shop", "open"), ("bank", ""), ("wallet", ""), ("ops", "qty"), ("ops", "give"), ("buy", "sell"), ("buy", "guard"), ("tg", "ch"), ("tg", "ev"), ("tg", "mail"), ("tg", "cost"), ("audit", "log"), ("audit", "bak"))]
CUS = [("shop", "go('shop')"), ("history", "go('history')"), ("topup", "go('topup')"), ("support", "go('support')"), ("account", "go('account')")]
JS = r"""() => {
  const out = [], vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && +s.opacity > .05 && e.checkVisibility(); };
  const root = document.querySelector('.view.active') || document.body, nm = e => (e.id ? '#' + e.id : '.' + String(e.className && e.className.baseVal === undefined ? e.className : '').split(' ').slice(0, 2).join('.')) + ' "' + (e.textContent || '').trim().slice(0, 22) + '"', add = (k, e) => out.length < 14 && out.push(k + ' ' + (typeof e === 'string' ? e : nm(e)));
  if (document.documentElement.scrollWidth > innerWidth + 1) add('tran ngang', String(document.documentElement.scrollWidth - innerWidth));
  const all = [...root.querySelectorAll('*'), ...document.querySelectorAll('#rail *')].filter(e => !e.closest('svg') && vis(e));
  const txt = all.filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
  txt.forEach(e => { const w = +getComputedStyle(e).fontWeight; if (w > 550) add('chu dam ' + w, e); else if (w < 400) add('chu mong ' + w, e); else if (w > 400 && e.closest('tbody td, .cp-r, .ed-row') && !e.closest('.btn, .w5, .st-txt, .bdg, .cp-hl')) add('bang chu dam', e); if (parseFloat(getComputedStyle(e).fontSize) < 11) add('chu nho', e); });
  root.querySelectorAll('input[type=checkbox],input[type=radio]').forEach(e => { if (vis(e) && getComputedStyle(e).appearance !== 'none') add('checkbox goc', e); });
  const H = new Set(); root.querySelectorAll('.adm-tools, .cp-cbs, .tfilter').forEach(g => { const cs = [...g.querySelectorAll('.c-dd-btn,.cp-cb,.drp-btn,.inp-mini')].filter(vis); const bc = new Set(cs.filter(e => document.activeElement !== e && !e.matches('.on,.has')).map(e => getComputedStyle(e).borderTopColor)); if (bc.size > 1) add('vien o chon khong dong nhat', [...bc].join(' / ')); const hs = new Set(cs.map(e => Math.round(e.getBoundingClientRect().height))); if (hs.size > 1) add('lech chieu cao', [...hs].join('/')); });
  root.querySelectorAll('.tbl-wrap th, .cp-gh').forEach(e => { if (!vis(e)) return; const c = getComputedStyle(e).backgroundColor, m = c.match(/[\d.]+/g); if (m && m.length > 3 && +m[3] < 1) add('dau bang trong suot', e); });
  txt.forEach(e => { if (/\d/.test(e.textContent) && /[đ%]$/.test(e.textContent.trim()) && e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflowX !== 'visible' && e.clientWidth) add('so bi cat', e); });
  root.querySelectorAll('input:not([type=checkbox]):not([type=radio]):not([type=password]):not([type=range])').forEach(e => { if (vis(e) && /^[\d.]+$/.test(e.value) && e.scrollWidth > e.clientWidth + 1) add('o so bi cat', e.dataset.k || e.id || e.value); });
  const R = txt.filter(e => !e.closest('.nf-toasts, .toast, .hero, .sp-stk2, [class*=hero]')).map(e => { const g = document.createRange(); g.selectNodeContents(e); let r = g.getBoundingClientRect(); if (getComputedStyle(e).overflowX !== 'visible') { const q = e.getBoundingClientRect(); r = new DOMRect(Math.max(r.left, q.left), Math.max(r.top, q.top), Math.min(r.right, q.right) - Math.max(r.left, q.left), Math.min(r.bottom, q.bottom) - Math.max(r.top, q.top)); } return [e, r]; }).filter(x => x[1].width > 2 && x[1].bottom > 0 && x[1].top < innerHeight);
  const clip = e => { let p = e.parentElement; const r = e.getBoundingClientRect(); while (p && p !== document.body) { const s = getComputedStyle(p); if (s.overflowY !== 'visible' || s.overflowX !== 'visible') { const q = p.getBoundingClientRect(); if (r.top >= q.bottom - 1 || r.bottom <= q.top + 1 || r.left >= q.right - 1) return true; } p = p.parentElement; } return false; };
  const V = R.filter(x => !clip(x[0])); let n = 0;
  for (let i = 0; i < V.length && n < 5; i++) for (let j = i + 1; j < Math.min(V.length, i + 60); j++) { const [a, p] = V[i], [b, q] = V[j]; if (a.contains(b) || b.contains(a)) continue; const w = Math.min(p.right, q.right) - Math.max(p.left, q.left), h = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top); if (w > 3 && h > 6) { const x = (Math.max(p.left, q.left) + Math.min(p.right, q.right)) / 2, y = (Math.max(p.top, q.top) + Math.min(p.bottom, q.bottom)) / 2, t = document.elementFromPoint(x, y), sk = e => { while (e && e !== document.body) { const s = getComputedStyle(e).position; if (s === 'sticky' || s === 'fixed') return true; e = e.parentElement; } return false; }; if (sk(a) !== sk(b)) continue; n++; add('de chu', nm(a) + ' / ' + nm(b)); break; } }
  document.querySelectorAll('.sup-fab').forEach(f => { if (!vis(f)) return; const r = f.getBoundingClientRect(); if ([[2, 23], [23, 2], [44, 23], [23, 44]].some(([x, y]) => document.elementsFromPoint(r.left + x, r.top + y).some(e => !f.contains(e) && !e.contains(f) && e.matches('button, a, input, .pcard, .sl-row')))) add('nut noi de len noi dung', f); });
  all.forEach(e => { const s = getComputedStyle(e); if (s.overscrollBehaviorY === 'contain' && /auto|scroll|hidden/.test(s.overflowY) && e.scrollHeight <= e.clientHeight + 1 && e.getBoundingClientRect().height > innerHeight * .5) { let q = e.parentElement; while (q && !(q.scrollHeight > q.clientHeight + 20 && /auto|scroll/.test(getComputedStyle(q).overflowY))) q = q.parentElement; if (q) add('chan cuon trang', e); } });
  document.querySelectorAll('.view.active *, .modal-bg.open *').forEach(b => { const k = [...b.children].filter(vis); if (k.length < 3) return; const c = k[0].classList[0], g = k.filter(e => e.classList[0] === c && e.children.length > 1); if (!c || g.length < 3 || g.length !== k.length) return; const L0 = g[0].getBoundingClientRect().left; if (g.some(e => Math.abs(e.getBoundingClientRect().left - L0) > 1)) return; const n = g[0].children.length; if (g.some(e => e.children.length !== n)) return; for (let i = 0; i < n; i++) { const r = g.map(e => e.children[i]).filter(vis).map(e => e.getBoundingClientRect()); if (r.length < 3) continue; const sp = f => Math.max(...r.map(f)) - Math.min(...r.map(f)); if (sp(x => x.left) > 1.5 && sp(x => x.right) > 1.5 && sp(x => (x.left + x.right) / 2) > 1.5) { add('lech cot ' + i, b); break; } } });
  root.querySelectorAll('button, a.btn, .btn').forEach(e => { if (!vis(e) || !e.textContent.trim()) return; const s = e.querySelector('svg'); if (s && vis(s) && getComputedStyle(e).display.includes('flex') && getComputedStyle(e).flexDirection === 'row' && getComputedStyle(e).flexWrap === 'nowrap') { const a = s.getBoundingClientRect(), r = e.getBoundingClientRect(); if (r.height < 48 && Math.abs(a.top + a.height / 2 - r.top - r.height / 2) > 1.6) add('icon lech giua nut', e); } if (e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).textOverflow !== 'ellipsis' && !e.querySelector('[class*=el],span')) add('chu tran nut', e); });
  return out; }"""
bad, tot = [], 0


def ok(name, cond, info=""):
    global tot
    tot += 1
    if not cond:
        bad.append(name)
        print("FAIL", name, info)


with sync_playwright() as p:
    ad = p.request.new_context(base_url=B)
    ad.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
    cu = p.request.new_context(base_url=B)
    un = [u for u in ad.get("/api/admin/users").json()["users"] if u.get("role") != "admin"][-1]
    ad.post(f"/api/admin/users/{un['id']}/reset-password", data={"password": "Test1234!"})
    r = cu.post("/api/auth/login", data={"username": un["username"], "password": "Test1234!"})
    if not r.ok:
        print("khong dang nhap duoc khach:", r.status)
    br = p.chromium.launch()
    for w, h in VP:
        for who, rq, pages in (("ad", ad, ADM), ("kh", cu, CUS)):
            cx = br.new_context(storage_state=rq.storage_state(), viewport={"width": w, "height": h}, is_mobile=w < 900, has_touch=w < 900)
            pg = cx.new_page()
            err = []
            pg.on("pageerror", lambda e: err.append(str(e)[:120]))
            pg.goto(B + "/")
            pg.wait_for_timeout(3200)
            for name, js in pages:
                pg.evaluate(js)
                pg.wait_for_timeout(1300)
                d = pg.evaluate(JS)
                ok(f"{w} {who} {name}", not d, d)
            if who == "ad":
                pg.evaluate("go('admin','cfg');cfgGo('ops','qty')")
                pg.wait_for_timeout(1500)
                n = pg.evaluate("async()=>{let n=0;const m=document.querySelector('#cfgMain'),o=new MutationObserver(l=>{n+=l.filter(x=>x.target===m).length});o.observe(m,{childList:true});es.onmessage({data:'{\"type\":\"admin\"}'});es.onmessage({data:'{\"type\":\"catalog\"}'});await new Promise(r=>setTimeout(r,2500));o.disconnect();return n}")
                ok(f"{w} du lieu moi khong ve lai Cau hinh", n == 0, n)
                pg.evaluate("go('admin','orders')")
                pg.wait_for_timeout(1200)
                t = pg.evaluate("async()=>{const t=performance.now();document.querySelector('#oSt .c-dd-btn').click();await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));const m=document.querySelector('.c-dd-menu.portal');const o=[performance.now()-t,!!m&&m.getBoundingClientRect().height>40];ddCloseAll();return o}")
                ok(f"{w} mo o chon duoi 100ms", t[0] < 100 and t[1], t)
                t = pg.evaluate("async()=>{const o=[];for(const k of ['biz','users','orders','products','cfg']){const t=performance.now();go('admin',k);await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));o.push(Math.round(performance.now()-t));await new Promise(r=>setTimeout(r,700))}return o}")
                ok(f"{w} doi trang lan hai duoi 200ms", max(t) < 200, t)
                pg.evaluate("go('admin','cfg');cfgGo('tg','ev')")
                pg.wait_for_timeout(900)
                pg.evaluate("[...document.querySelectorAll('.ev-n')].find(e=>/Đơn mới/.test(e.innerText)).click()")
                pg.wait_for_timeout(1500)
                if w < 900:
                    pg.evaluate("document.querySelector('#mlPv').click()")
                    pg.wait_for_timeout(300)
                ok(f"{w} bam su kien mo mau thu", pg.evaluate("!!document.querySelector('.mle')&&document.querySelector('#mlI').contentDocument.body.innerText.includes('Xem đơn hàng')"))
                if w < 900:
                    pg.evaluate("document.querySelector('#mlPv').click()")
                pg.fill("#ml_title", "Tua thu nghiem {sanpham}")
                if w < 900:
                    pg.evaluate("document.querySelector('#mlPv').click()")
                pg.wait_for_timeout(900)
                ok(f"{w} chan popup khong tran", pg.evaluate("(()=>{const f=document.querySelector('.mle .cp-mf'),r=f.getBoundingClientRect();return [...f.children].every(e=>e.getBoundingClientRect().right<=r.right+1)})()"))
                ok(f"{w} sua chu thi xem truoc doi", pg.evaluate("document.querySelector('#mlI').contentDocument.body.innerText.includes('Tua thu nghiem CapCut')&&!document.querySelector('#mlSave').disabled"))
                ok(f"{w} thu khong tran ngang", pg.evaluate("(()=>{const d=document.querySelector('#mlI').contentDocument.documentElement;return d.scrollWidth<=d.clientWidth+1})()"))
                pg.evaluate("document.querySelector('#mlDef').click()")
                ok(f"{w} ve mau goc", pg.evaluate("document.querySelector('#ml_title').value") == "Đơn hàng đã giao")
                pg.evaluate("document.querySelector('.mle [data-x]').click()")
                pg.wait_for_timeout(300)
                if w > 900:
                    ok(f"{w} thanh ben phang", pg.evaluate("!document.querySelector('.rl-promo')&&[...document.querySelectorAll('#rail .rl')].every(e=>+getComputedStyle(e).fontWeight<=500)"))
                    pg.evaluate("cfgGo('ops','qty')")
                    pg.wait_for_timeout(500)
                    pg.fill("#cfgQ", "am luong")
                    pg.wait_for_timeout(300)
                    ok(f"{w} tim cai dat", pg.evaluate("document.querySelectorAll('#cfgRes [data-hit]').length") > 0)
                    pg.press("#cfgQ", "Enter")
                    pg.wait_for_timeout(500)
                    ok(f"{w} tim dan toi dung muc", pg.evaluate("S.cfgTab==='tg'&&document.querySelector('#pane-tg').dataset.sub==='ev'"))
            ok(f"{w} {who} khong loi js", not err, err[:3])
            cx.close()
print(f"{tot - len(bad)}/{tot} dat")
sys.exit(1 if bad else 0)
