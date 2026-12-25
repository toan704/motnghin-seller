"""Nguồn chuyên món gì (D-224), đi như người quản trị ở ba khổ: gõ Tên_capcut,canva, chấm kết quả, tìm theo món, đề xuất lên đầu, thêm nguồn cho sản phẩm.
Tạo một nguồn tạm rồi xóa. BASE=<url> python3 ai/kit/spec_check.py"""
import os
import sys

from playwright.sync_api import sync_playwright

B = os.environ.get("BASE", "http://127.0.0.1:8090")
n, bad = 0, []
OV = "q=>[...document.querySelectorAll(q)].filter(e=>e.offsetWidth&&(e.scrollWidth>e.clientWidth+1||e.getBoundingClientRect().right>innerWidth+1)).map(e=>(e.className||e.id)+' '+e.innerText.slice(0,30)).slice(0,4)"
# Cuộn hết danh sách, dòng nào có chữ tràn khỏi dòng hoặc khối tên đè lên số liệu thì báo
DE = """async()=>{const b=document.querySelector('%s'),s=b.querySelector('.cp-gs')||b,o=new Set();for(let y=0;y<s.scrollHeight;y+=s.clientHeight*.8){s.scrollTop=y;await new Promise(r=>setTimeout(r,60));for(const r of b.querySelectorAll('.cp-r')){const R=r.getBoundingClientRect(),m=r.querySelector('.ed-tx'),M=m.getBoundingClientRect(),t=[...m.querySelectorAll('.t,.t2')].map(e=>e.getBoundingClientRect());if(M.top<R.top-1||M.bottom>R.bottom+1)o.add('tran '+m.innerText.slice(0,40));for(const c of r.querySelectorAll('[data-l]')){const C=c.getBoundingClientRect();if(C.width&&t.some(a=>a.bottom>C.top+2&&a.top<C.bottom-2&&a.right>C.left+1&&a.left<C.right-1))o.add('de '+m.innerText.slice(0,40))}}}s.scrollTop=0;return [...o].slice(0,4)}"""
# Chữ bị bóp thành cột dọc: khối hẹp dưới 34px mà cao từ ba dòng
NARROW = "()=>[...document.querySelectorAll('.cp-m *,.modal-bg.open *')].filter(e=>e.offsetWidth&&!e.children.length&&e.textContent.trim().length>5&&e.getBoundingClientRect().width<34&&e.getBoundingClientRect().height>48).map(e=>e.textContent.trim().slice(0,30)).slice(0,4)"
with sync_playwright() as p:
    x = p.request.new_context(base_url=B)
    assert x.post("/api/auth/login", data={"username": "admin", "password": "admin123"}).ok
    br = p.chromium.launch()

    def ck(t, ok, got=""):
        global n
        n += 1
        if not ok:
            bad.append(f"FAIL {t}: {got}")

    for W, H in ((1440, 860), (820, 1100), (390, 800)):
        g = br.new_context(storage_state=x.storage_state(), viewport={"width": W, "height": H}, is_mobile=W < 900, has_touch=W < 900).new_page()
        er = []
        g.on("pageerror", lambda e: er.append(str(e)[:160]))
        g.goto(B)
        g.wait_for_timeout(2300)
        J = lambda js, t=0: (g.evaluate(js), g.wait_for_timeout(t))[0]
        sups = {s["name"]: s for s in x.get("/api/admin/suppliers").json()["suppliers"]}
        sid = next(s["id"] for k, s in sups.items() if s["kind"] != "local" and s["enabled"] and s["status"] != "err" and s["live"] > 5)
        old = next(s for s in sups.values() if s["id"] == sid)
        J("go('admin','products')", 1400)
        J("CP.setView('sources')", 1200)
        J(f"loadSuppliers().then(()=>openSup({sid}));null", 1100)
        J("SPEC.form({id:0,tags:[]})")
        g.fill("#spName", old["name"] + "_capcut,Canva")
        g.press("#spName", "Tab")
        d = J("()=>[document.querySelector('#spName').value,document.querySelector('#spSpec').value.toLowerCase().replace(/ /g,'')]")
        ck(f"{W} gõ Tên_capcut,canva tự tách", d == [old["name"], "capcut,canva"], d)
        g.fill("#spSpec", "capcut, Canva, zoom, canva")
        ck(f"{W} form chỉ một ô Chuyên, không tràn", J("document.querySelectorAll('#modalSup .fg input').length") <= 7 and not g.evaluate(OV, "#modalSup .modal-body"))
        J("supSave()", 1500)
        s = next(q for q in x.get("/api/admin/suppliers").json()["suppliers"] if q["id"] == sid)
        ck(f"{W} lưu đúng", s["name"] == old["name"] and [t["p"] for t in s["tags"]] == ["capcut", "canva", "zoom"], s["tags"])
        x.put(f"/api/admin/suppliers/{sid}", data={"tags": [{"p": "canva", "r": "good"}, {"p": "capcut"}]})
        J("CP.loadItems(true)", 900)
        J("CP.sf.sort='rec';CP.sf.pf='canva';CP.sf.at='';CP.paintSources()", 500)
        d = J("()=>[...document.querySelectorAll('#cpSBody .cp-r')].sort((a,b)=>a.offsetTop-b.offsetTop).slice(0,1).map(r=>r.innerText).concat([...document.querySelectorAll('#cpSBody .cp-r .t')].filter(t=>!/canva/i.test(t.innerText)).length)")
        ck(f"{W} lọc món Canva chỉ ra Canva, nguồn đã thử ngon lên đầu", "Đã thử, ngon" in str(d[0]) and d[-1] == 0, d)
        v = g.evaluate(OV, "#adm-products .cp-cbs .cp-cb,#cpSBody .cp-r .t2")
        ck(f"{W} trang Nguồn không cắt chữ", not v, v)
        J("CP.sf.pf='';CP.paintSources()", 400)
        for q in ("#cpSBody", "#cpPBody"):
            if q == "#cpPBody":
                J("CP.setView('products')", 600)
            v = J(DE % q)
            ck(f"{W} {q} mọi dòng: chữ nằm gọn trong dòng, không đè nhau", not v, v)
        J("CP.setView('sources')", 400)
        J("CP.connect();null", 700)
        g.fill("#cpCq", "canva")
        g.wait_for_timeout(200)
        d = J("()=>[...document.querySelectorAll('#cpCb .ed-row')].map(r=>[r.querySelector('.t').innerText,r.querySelectorAll('.sx-l').length])")
        ck(f"{W} tìm nguồn bằng tên món", old["name"] in [a[0] for a in d] and all(a[1] > 0 for a in d), d)
        J("document.querySelector('.cp-mf [data-x]').click()", 400)
        J("CP.setView('products')", 500)
        J("CP.editProduct(CP.store.p.find(q=>/canva/i.test(q.name)).id);null", 1300)
        v = g.evaluate(OV, "#edSl .ed-tx .t,#edSl .ed-row")
        ck(f"{W} bảng nguồn trong trang sửa đủ chữ", not v and J("Math.min(...[...document.querySelectorAll('#edSl .ed-nm')].map(e=>e.offsetWidth))") >= 120, v)
        J("document.querySelector('.ed-bk').click()", 500)
        for nm, js in (("quy tắc giá", "CP.rules();null"), ("quy tắc mua hàng", "CP.guard();null"), ("nối nguồn", "CP.connect();null"), ("sửa nguồn", f"openSup({sid})")):
            J(js, 1100)
            v = J(NARROW)
            ck(f"{W} popup {nm}: không cột nào bị bóp dọc chữ", not v, v)
            J("closeModal('modalSup');document.querySelectorAll('.cp-m [data-x]').forEach(b=>b.click())", 400)
        J("CP.editProduct(CP.store.p.find(q=>/canva/i.test(q.name)).id);null", 1300)
        J("document.querySelector('#edAdd').click()", 300)
        J("[...document.querySelectorAll('.cp-mi')].find(b=>/Nguồn hàng/.test(b.innerText)).click()", 1100)
        J("document.querySelector('#edPf [data-cb=free]').click()", 250)
        J("[...document.querySelectorAll('.cp-mi')].find(b=>/đã gắn/.test(b.innerText)).click()", 400)
        J("document.querySelector('#edPf [data-cb=spec]').click()", 250)
        J("[...document.querySelectorAll('.cp-mi')].find(b=>/Đã thử/.test(b.innerText)).click()", 500)
        d = J("()=>[...document.querySelectorAll('#edPl .ed-row')].map(r=>/Đã thử, ngon/.test(r.innerText))")
        ck(f"{W} thêm nguồn lọc Đã thử, ngon", d and all(d), d)
        J("document.querySelector('.ed-bk')&&document.querySelector('.ed-bk').click()", 400)
        ck(f"{W} không lỗi mã", not er, er)
        x.put(f"/api/admin/suppliers/{sid}", data={"tags": [{k: t.get(k, "") for k in ("p", "r", "note")} for t in old["tags"]]})
        g.close()
    br.close()
print("\n".join(bad))
print(f"spec_check {n - len(bad)}/{n}")
sys.exit(bool(bad))
