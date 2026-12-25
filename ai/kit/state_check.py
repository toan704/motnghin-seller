"""Đo các trạng thái mà core_check không đi qua: khách vãng lai, kiểu xem danh sách, tên dài, hết hàng, popup mua, đăng nhập, chi tiết đơn,
gửi yêu cầu, thông báo, nền tối, tiếng Anh; popup không cuộn ngang, nút đóng không bị che, chữ chính đủ tương phản.

BASE=http://127.0.0.1:8090 python3 ai/kit/state_check.py [1536 820 390 340] [--shots thư_mục]   (dùng DATA_DIR riêng)
"""
import os
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
AR = sys.argv[1:]
SH = pathlib.Path(AR[AR.index("--shots") + 1]) if "--shots" in AR else None
VP = [v for v in ((1536, 860), (820, 1100), (390, 844), (340, 720)) if not [a for a in AR if a.isdigit()] or str(v[0]) in AR]
JS = re.search(r'JS = r"""(.*?)"""', (pathlib.Path(__file__).parent / "core_check.py").read_text(), re.S).group(1)
POP = r"""() => { const o = [], m = [...document.querySelectorAll('.modal-bg.open .modal, .cp-m, .cp-pop, .sp-page, .drawer-bg.pg.open')].filter(e => e.checkVisibility()).pop(); if (!m) return ['khong mo popup'];
 const r = m.getBoundingClientRect(); if (r.left < -1 || r.right > innerWidth + 1 || r.top < -1 || r.bottom > innerHeight + 1) o.push('popup tran man ' + [r.left, r.top, r.right, r.bottom].map(Math.round));
 m.querySelectorAll('*').forEach(e => { if (e.checkVisibility() && /auto|scroll/.test(getComputedStyle(e).overflowX) && e.scrollWidth > e.clientWidth + 2 && !/pre|textarea/i.test(e.tagName)) o.push('cuon ngang ' + (e.className || e.id)); });
 const x = m.querySelector('.modal-x, [data-x], [onclick*="closeModal"], [onclick*="mdClose"]'); if (x) { const q = x.getBoundingClientRect(), t = document.elementFromPoint(q.left + q.width / 2, q.top + q.height / 2); if (t && !x.contains(t) && !t.contains(x)) o.push('nut dong bi che boi ' + (t.className || t.tagName)); }
 return o; }"""
CON = r"""() => { const P = c => { const v = (c.match(/[\d.]+/g) || []).map(Number); return /^color\(/.test(c) ? v.map((x, i) => i < 3 ? x * 255 : x) : v; }, L = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); }, o = {};
 document.querySelectorAll('.view.active *, #rail *, .modal-bg.open *').forEach(e => { if (e.closest('svg, :disabled, .hero, [class*=hero], .out, .off') || !e.checkVisibility() || ![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return; let b = e, bg = null; while (b) { const s = getComputedStyle(b); if (s.backgroundImage !== 'none') return; const c = P(s.backgroundColor); if (c.length && (c[3] === undefined || c[3] > .95)) { bg = c; break; } if (c[3] > 0) return; b = b.parentElement; } if (!bg) return; const a = L(P(getComputedStyle(e).color)), z = L(bg), k = (Math.max(a, z) + .05) / (Math.min(a, z) + .05); if (k < 4.5) { const n = '.' + String(e.className).split(' ')[0] + ' ' + k.toFixed(1); o[n] = (e.textContent || '').trim().slice(0, 18); } }); return Object.entries(o).slice(0, 8).map(x => x.join(' ')); }"""
bad, tot = [], 0


def ok(name, cond, info=""):
    global tot
    tot += 1
    if not cond:
        bad.append(name)
        print("FAIL", name, info)


def main():
    with sync_playwright() as p:
        ad = p.request.new_context(base_url=B)
        ad.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
        un = [u for u in ad.get("/api/admin/users").json()["users"] if u.get("role") != "admin"][-1]
        ad.post(f"/api/admin/users/{un['id']}/reset-password", data={"password": "Test1234!"})
        cu = p.request.new_context(base_url=B)
        cu.post("/api/auth/login", data={"username": un["username"], "password": "Test1234!"})
        br = p.chromium.launch()

        def longer(route):
            r = route.fetch()
            d = r.json()
            if not d.get("products"):
                d["products"] = cu.get("/api/products").json()["products"]  # khách vãng lai không thấy hàng thử
            for i, x in enumerate(d.get("products", [])):
                if i % 3 == 0:
                    x["name"] += " gói gia đình dùng chung sáu người bảo hành trọn thời hạn"
                if i % 4 == 1:
                    x["stock"] = 0
                if i == 2:
                    x["price"] = 12500000
            route.fulfill(response=r, json=d)

        for w, h in VP:
            for who, st in (("vang lai", None), ("khach", cu.storage_state())):
                for mode in ("sang", "toi", "en"):
                    if w == 340 and mode != "sang":
                        continue
                    cx = br.new_context(storage_state=st, viewport={"width": w, "height": h}, is_mobile=w < 900, has_touch=w < 900)
                    pg = cx.new_page()
                    err = []
                    pg.on("pageerror", lambda e, err=err: err.append(str(e)[:120]))
                    pg.route("**/api/products*", longer)
                    pg.goto(B + "/")
                    pg.wait_for_timeout(2600)
                    if mode == "toi":
                        pg.evaluate("applyTheme('dark')")
                    if mode == "en":
                        pg.evaluate("setLang('en')")
                        pg.wait_for_timeout(1800)

                    def look(name, js, pop=False, wait=700):
                        try:
                            pg.evaluate(js)
                        except Exception as e:
                            ok(f"{w} {who} {mode} {name}", False, str(e)[:160])
                            return
                        pg.wait_for_timeout(wait)
                        d = (pg.evaluate(POP) if pop else pg.evaluate(JS)) + pg.evaluate(CON)
                        ok(f"{w} {who} {mode} {name}", not d, d)
                        if SH:
                            SH.mkdir(parents=True, exist_ok=True)
                            pg.screenshot(path=str(SH / f"{w}_{'kh' if st else 'vl'}_{mode}_{name.replace(' ', '')}.png"))

                    look("danh sach", "go('shop');gView('list');document.querySelector('.sl-row').scrollIntoView({block:'center'})")
                    look("the", "gView('card')")
                    look("popup mua", "openBuy(+document.querySelector('.pcard:not(.out)').dataset.id)", True)
                    pg.evaluate("closeModal('modalBuy')")
                    if not st:
                        look("dang nhap", "openAuth('login')", True)
                        look("dang ky", "openAuth('register')", True)
                    else:
                        look("don mua", "go('history')")
                        look("nap tien", "go('topup')")
                        look("ho tro", "go('support')")
                        look("gui yeu cau", "supNew()", True)
                        pg.evaluate("document.querySelector('#spMd [onclick*=mdClose], #spMd .icon-btn, .sp-md .icon-btn')?.click()")
                        look("thong bao", "go('notifs')")
                        look("tai khoan", "go('account')")
                    if st and mode == "sang":
                        pg.evaluate("go('topup')")
                        pg.wait_for_timeout(900)
                        pg.evaluate("document.querySelector('.tp-pre').click()")
                        pg.wait_for_timeout(300)
                        c = pg.evaluate("(()=>{const s=getComputedStyle(document.querySelector('.tp-pre.on'));return [s.borderTopColor,s.outlineStyle,s.boxShadow]})()")
                        ok(f"{w} o dang chon khong vien cam", c[0] == "rgba(0, 0, 0, 0)" and c[1] == "none" and c[2] == "none", c)
                        k = pg.evaluate("(()=>{const o=[];const w=l=>{for(const r of l){if(r.cssRules)w(r.cssRules);if(r.type===7&&/^(k-|viewIn|spIn|rc-pop)/.test(r.name))for(const f of r.cssRules)if(/translate|scale/.test(f.style.transform))o.push(r.name)}};for(const s of document.styleSheets)w(s.cssRules);return o})()")
                        ok(f"{w} hien ra chi mo dan", not k, k)
                        if w < 768:
                            for tab in ("shop", "history", "topup", "support", "account"):
                                pg.evaluate(f"go('{tab}')")
                                pg.wait_for_timeout(700)
                                m = pg.evaluate("(()=>{let m=99;document.querySelectorAll('.view.active *').forEach(e=>{if(e.closest('svg')||!e.checkVisibility()||![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))return;const g=document.createRange();g.selectNodeContents(e);const r=g.getBoundingClientRect();if(r.width>3&&r.left>=0&&r.right<=innerWidth)m=Math.min(m,r.left)});return m})()")
                                ok(f"{w} {tab} le trai tu 16px", m >= 15.5, m)
                    ok(f"{w} {who} {mode} khong loi js", not err, err)
                    cx.close()
        br.close()
    print(f"{tot - len(bad)}/{tot} dat")
    sys.exit(1 if bad else 0)


main()
