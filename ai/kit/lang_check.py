"""Soát tiếng Anh, tiếng Thái: đi hết các màn, liệt kê chữ còn sót tiếng Việt. BASE=... python3 ai/kit/lang_check.py [--all]"""
import collections
import os
import re
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
VI = re.compile("[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.I)
# Tên riêng, dữ liệu do người dùng nhập và phần soạn thư gửi khách thì giữ nguyên
KEEP = "script,style,textarea,.lang-pop,.acc,[data-noi18n],.sp-bub,.mt-pv,.bz-n,.cell-av,.u-nm"
GET = """(keep)=>{const o=[];const vis=e=>e&&e.getClientRects().length;const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;while(n=w.nextNode()){const p=n.parentElement;if(!p||p.closest(keep)||!vis(p))continue;const t=n.nodeValue.replace(/\\s+/g,' ').trim();if(t)o.push(t)}
document.querySelectorAll('[placeholder],[aria-label],[data-tip],[data-help]').forEach(e=>{if(!vis(e)||e.closest(keep))return;for(const a of ['placeholder','aria-label','data-tip','data-help']){const v=e.getAttribute(a);if(v)o.push(v)}});return o}"""
CUS = ["go('shop')", "document.querySelector('.pcard').click()", "go('history')", "document.querySelector('[aria-label=\"View order\"],[aria-label=\"ดูคำสั่งซื้อ\"]').click()", "go('support')", "supNew()", "go('topup')", "go('api')", "go('account')"]
ADM = ["go('admin','dash')", "go('admin','biz')", "bizView('prod')", "bizView('user')", "bizView('sup')", "bizView('cash')", "teamSub('chat')", "document.querySelector('#tcP [data-a=money]')?.click()", "teamSub('task')", "teamSub('cal')", "document.querySelector('.tm-d.now').click()", "teamWho()", "closeModal('modalTeam');teamSub('money')", "bookKind('out')", "bookClose()", "closeModal('modalMsg');teamSub('cal')", "go('admin','biz')", "bzDrill('sup',SUPS[1].id)", "bzDrill('user',(USERS[3]||{id:3}).id)", "bizRules()",
       "go('admin','orders')", "document.querySelector('#oBody tr').click()", "go('admin','tx')", "go('admin','users')", "document.querySelector('#adm-users .card-hdr .btn.primary, #adm-users .cp-hdr .btn.primary, #adm-users .cp-b.p')?.click()", "userInfo((USERS[3]||{id:3}).id)", "go('admin','marketing')", "document.querySelector('#adm-marketing [data-k=prefs],#adm-marketing [data-a=prefs]')?.click()", "MK.go('thu')", "MK.go('kho')", "MK.go('mau')", "document.querySelector('#adm-marketing .cp-b.p,#adm-marketing .btn.primary')?.click()", "MK.go('gmail')", "go('admin','sup')", "document.querySelector('.sp-l .sp-i').click()", "document.getElementById('spTplB').click()",
       "go('admin','products')", "document.querySelector('[data-guard]').click()", "document.querySelector('[data-a=buy]').click()", "document.querySelector('button.t').click()", "CP.setView('sources')", "openSup(SUPS[1].id)"]
CFG = """[...document.querySelectorAll('#adm-cfg button.adm-tab')].length"""
out = {}
with sync_playwright() as p:
    br = p.chromium.launch()
    st = {}
    for u, q in (("admin", "admin123"), ("thu_tatca", "Test1234!")):
        x = p.request.new_context(base_url=B)
        x.post("/api/auth/login", data={"username": u, "password": q})
        st[u] = x.storage_state()
    for lang in ("en", "th"):
        left = collections.OrderedDict()
        for who, steps in ((None, ["1"]), ("thu_tatca", CUS), ("admin", ADM)):
            c = br.new_context(viewport={"width": 1500, "height": 950}, **({"storage_state": st[who]} if who else {}))
            c.add_init_script(f"localStorage.setItem('lang','{lang}')")
            g = c.new_page()
            g.on("pageerror", lambda e: left.setdefault("JS " + str(e)[:120], "js"))
            g.goto(B)
            g.wait_for_timeout(3000)

            def grab(tag):
                for t in g.evaluate(GET, KEEP):
                    if VI.search(re.sub("đ", "", re.sub(r"(?<=\d)đ|₫", "", t))):
                        left.setdefault(t, tag)

            for s in steps:
                if s.startswith("go(") or s.startswith("CP.set") or s.startswith("openSup"):
                    g.evaluate("document.querySelectorAll('.modal-bg.open').forEach(m=>closeModal(m.id));window.closeDrawer&&closeDrawer()")
                    g.keyboard.press("Escape")
                try:
                    g.evaluate("async()=>{" + s + "}")
                except Exception as e:
                    print("BUOC", s, str(e).split("\n")[0][:110])
                g.wait_for_timeout(1100)
                grab(s)
            if who == "admin":
                g.evaluate("closeModal('modalSup');go('admin','cfg')")
                g.wait_for_timeout(1200)
                for i in range(g.evaluate(CFG)):
                    g.evaluate(f"document.querySelectorAll('#adm-cfg button.adm-tab')[{i}].click()")
                    g.wait_for_timeout(900)
                    grab(f"cfg{i}")
                    if g.evaluate("(document.querySelector('#adm-cfg .cfg-pane.on')||{innerText:''}).innerText.trim().length") < 40:
                        left[f"TAB TRONG cfg{i} ở {lang}"] = f"cfg{i}"
            c.close()
        out[lang] = left
    br.close()
for lang, left in out.items():
    print(f"== {lang}: con {len(left)} chu tieng Viet")
    for t, s in list(left.items())[: 999 if "--all" in sys.argv else 15]:
        print("  ", t[:150], "|", s[:40])
