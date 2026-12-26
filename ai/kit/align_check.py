"""Đo độ thẳng hàng (D-162) trên mọi trang khách và quản trị, ba khung màn.

BASE=http://127.0.0.1:8090 python3 ai/kit/align_check.py [1440 768 390]
Bắt: ô tìm, ô chọn, nút trong cùng một hàng cao thấp khác nhau hoặc lệch tâm; chữ thẻ đầu không thẳng mép nội dung bên dưới;
gạch chân dài hơn chữ; chữ tràn khỏi ô; chữ trong danh sách chọn không canh trái; nút nổi che số tiền.
"""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
VP = [v for v in ((1440, 900), (768, 1024), (390, 844)) if len(sys.argv) < 2 or str(v[0]) in sys.argv[1:]]
CFG = (("shop", "home"), ("shop", "contact"), ("shop", "plat"), ("shop", "stk"), ("shop", "open"), ("bank", ""), ("wallet", ""), ("ops", "qty"), ("ops", "give"), ("ops", "api"), ("buy", "sell"), ("buy", "guard"), ("tg", "ch"), ("tg", "ev"), ("tg", "mail"), ("tg", "cost"), ("audit", "log"), ("audit", "bak"), ("audit", "trial"))
ADM = [(k, f"go('admin','{k}')") for k in ("dash", "tx", "users", "orders", "sup", "products")] + [("nguon", "go('admin','products');CP.setView('sources')")]
ADM += [("biz-" + v, f"go('admin','biz');bizView('{v}')") for v in ("ov", "prod", "user", "sup", "cash")] + [(f"cfg-{k}-{s}", f"go('admin','cfg');cfgGo('{k}','{s}')") for k, s in CFG]
CUS = [(k, f"go('{k}')") for k in ("shop", "history", "topup", "support", "account", "api")] + [("vi", "go('history');histTab('topups',document.querySelectorAll('#histSeg button')[1])")]
JS = r"""() => {
  const out = [], vis = e => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && r.bottom > 0 && r.top < innerHeight; };
  const nm = e => (e.id ? '#' + e.id : '.' + String(e.className.baseVal === undefined ? e.className : '').split(' ').slice(0, 2).join('.')) + ' "' + (e.textContent || e.placeholder || '').trim().slice(0, 18) + '"', root = document.querySelector('.view.active');
  const add = (k, e) => out.length < 8 && out.push(k + ': ' + (typeof e === 'string' ? e : nm(e)));
  const C = [...root.querySelectorAll('input.inp, input.inp-mini, .cp-search, .c-dd-btn, .drp-btn, .cp-cb, .btn, .sp-ib, .ed-in')].filter(e => vis(e) && !e.closest('table, .modal, .ct-dock, .cp-r, .bz-l, .ptile, .g-hero, .tp-presets, .rl-bal') && !e.parentElement.closest('.btn, .c-dd-btn, .cp-search'));
  C.forEach((a, i) => { const p = a.getBoundingClientRect(); if (p.height > 60) return; for (let j = i + 1; j < C.length; j++) { const b = C[j], q = b.getBoundingClientRect(); if (q.height > 60 || a.contains(b) || b.contains(a)) continue; const gap = Math.max(q.left - p.right, p.left - q.right), ov = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top); if (gap > 28 || gap < -2 || ov < 8) continue; if (Math.abs(p.height - q.height) > 1) add(`cao khac nhau ${p.height.toFixed(0)}/${q.height.toFixed(0)}`, nm(a) + ' | ' + nm(b)); else if (Math.abs(p.top - q.top) > 1) add('lech tam ' + (p.top - q.top).toFixed(1), nm(a) + ' | ' + nm(b)); } });
  const left = e => { const g = document.createRange(); g.selectNodeContents(e); return g.getBoundingClientRect(); };
  root.querySelectorAll('.utabs, #histSeg, .cf-t').forEach(t => { if (!vis(t) || getComputedStyle(t).display === 'grid') return; const b = [...t.querySelectorAll('button')].filter(vis)[0]; if (!b) return; const x = left(b).left + t.scrollLeft, sec = t.closest('.adm-sub, .view'), ref = [...sec.querySelectorAll('.card-hdr h2, .cp-search, .inp-mini, .bz-c, .cfg-pane.on .sec, .cf-s button, .bz-tb th:first-child')].filter(e => vis(e) && !t.contains(e))[0]; if (!ref) return; const y = ref.matches('th') || ref.matches('h2') ? left(ref).left : ref.getBoundingClientRect().left; if (Math.abs(x - y) > 1.5) add('the dau lech mep ' + (x - y).toFixed(1), nm(b) + ' | ' + nm(ref)); });
  root.querySelectorAll('td, th, .bz-ms b, dd').forEach(e => { if (!vis(e) || !e.textContent.trim()) return; const r = e.getBoundingClientRect(), q = left(e), s = getComputedStyle(e); if (s.overflowX === 'visible' && s.position !== 'sticky' && (q.right > r.right + 1.5 || (e.matches('td') && r.right > innerWidth + 1 && !e.closest('.tbl-wrap, .bz-tw')))) add('chu tran o', e); });
  document.querySelectorAll('.ct-dock .ct-ic, .ct-dock .ct-hb').forEach(d => { if (!vis(d) || innerWidth > 767) return; const r = d.getBoundingClientRect(); const hit = [...root.querySelectorAll('#hBody td, #acBody b')].filter(e => vis(e) && /\d.*đ$/.test(e.textContent.trim())).find(e => { const q = left(e); return Math.min(r.right, q.right) - Math.max(r.left, q.left) > 4 && Math.min(r.bottom, q.bottom) - Math.max(r.top, q.top) > 4; }); if (hit && !d.matches('.ct-hb')) add('nut noi che so tien', hit); });
  const on = document.querySelector('#rail .rl.on'); if (on && vis(on)) { const c = e => getComputedStyle(e).color, s = on.querySelector('svg'), l = on.querySelector('.rl-t'); if (s && l && c(s) !== c(l)) add('icon va chu muc dang chon khac mau', c(s) + ' ' + c(l)); }
  if (innerWidth > 900 && !document.body.classList.contains('m-admin')) { const m = document.querySelector('.main').getBoundingClientRect().left, e = [...root.querySelectorAll('h1, .g-hero, .adm-tabs button, .sp-lh')].filter(vis)[0]; if (e) { const x = (e.matches('button, h1') ? left(e).left : e.getBoundingClientRect().left) - m; if (x > 60 && !e.closest('.g-hero, h1, .sp-l') || (e.matches('.g-hero') && Math.abs(x - 28) > 2)) add('trang khong can mep trai ' + x.toFixed(0), e); } }
  return out; }"""
SCROLL = r"""() => { const v = document.querySelector('.view.active'); if (!v) return []; const bad = [];
  [v, ...v.querySelectorAll('*')].forEach(e => { const s = getComputedStyle(e); if (e.scrollHeight - e.clientHeight > 40 && e.clientHeight > 200 && s.overflowY === 'hidden' && ![...e.querySelectorAll('*')].some(c => /auto|scroll/.test(getComputedStyle(c).overflowY) && c.clientHeight > 150)) bad.push('khong cuon duoc: ' + (e.id || e.className) + ' ' + e.scrollHeight + '>' + e.clientHeight); }); return bad; }"""
bad = tot = 0
with sync_playwright() as p:
    ad = p.request.new_context(base_url=B)
    ad.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
    ad.post("/api/admin/sample")
    cu = p.request.new_context(base_url=B)
    cu.post("/api/auth/login", data={"username": "thu_tatca", "password": "Test1234!"})
    br = p.chromium.launch()
    for w, h in VP:
        for who, rq, pages in (("kh", cu, CUS), ("ad", ad, ADM)):
            pg = br.new_context(storage_state=rq.storage_state(), viewport={"width": w, "height": h}, is_mobile=w < 900, has_touch=w < 900).new_page()
            pg.goto(B)
            pg.wait_for_timeout(3000)
            pg.evaluate("window.RANGE&&(RANGE={key:'30d',label:'30 ngày',from:Date.now()-29*864e5,to:Date.now()})")
            for name, js in pages:
                pg.evaluate(js)
                pg.wait_for_timeout(1000)
                d = pg.evaluate(JS) + pg.evaluate(SCROLL)
                tot += 1
                if d:
                    bad += 1
                    print("FAIL", w, who, name, d)
    br.close()
print(f"{tot - bad}/{tot} dat")
sys.exit(1 if bad else 0)
