#!/usr/bin/env python3
"""Tốc độ người dùng cảm nhận: bấm vào màn hoặc popup tới khi thấy dữ liệu, ms. Lượt hai phải dưới 400.
Dùng: BASE=http://127.0.0.1:8090 python3 ai/kit/speed_check.py"""
from playwright.sync_api import sync_playwright
import os
B=os.environ.get('BASE','http://127.0.0.1:8090')
M="""async([js,sel])=>{const t=performance.now();let lt=0;const po=new PerformanceObserver(l=>l.getEntries().forEach(e=>lt=Math.max(lt,e.duration)));try{po.observe({entryTypes:['longtask']})}catch(e){}
 (0,eval)(js); let f=0; const vis=()=>{const e=document.querySelector(sel);return e&&e.getClientRects().length&&e.innerText.trim().length>3}; await new Promise(r=>requestAnimationFrame(r)); const first=performance.now()-t; while(!vis()&&performance.now()-t<4000) await new Promise(r=>requestAnimationFrame(r)); const d=performance.now()-t; await new Promise(r=>setTimeout(r,500)); po.disconnect(); return [Math.round(first),Math.round(d),Math.round(lt)]}"""
BAD=[]
A=[('Tong quan',"go('admin','dash')",'#adm-dash.active .kpi'),('Kinh doanh',"go('admin','biz')",'#adm-biz.active .bz-m'),('KD nguon',"bizView('sup')",'.bz-m[data-v=sup] .bz-tb tbody td'),('Don hang',"go('admin','orders')",'#adm-orders.active #oBody'),('Giao dich',"go('admin','tx')",'#adm-tx.active #xBody td'),('Khach',"go('admin','users')",'#adm-users.active #uBody td'),('Ho tro',"go('admin','sup')",'#adm-sup.active .sp-i'),('San pham',"go('admin','products')",'#adm-products button.t'),('Cau hinh',"go('admin','cfg')",'#adm-cfg.active .cfg-pane.on')]
P=[('pop nguon',"go('admin','biz');bzDrill('sup',(SUPS.find(s=>s.name=='Kho Sao Mai')||SUPS[1]).id)",'#drawer .pp-m tbody td'),('pop vi',"srcWallets()",'#drawer .pp-m tbody td'),('pop khach',"closeDrawer();userInfo(window.UID)",'.modal.ui-wide .ui-lgn td'),('pop don',"document.querySelectorAll('.modal-bg.open').forEach(m=>closeModal(m.id));openOrder(window.OID,true)",'#drawer .pp-a')]
with sync_playwright() as p:
    x=p.request.new_context(base_url=B); x.post('/api/auth/login',data={'username':'admin','password':'admin123'}); b=p.chromium.launch()
    g=b.new_context(storage_state=x.storage_state(),viewport={'width':1500,'height':860}).new_page(); g.goto(B); g.wait_for_timeout(3000)
    g.evaluate("async()=>{UID=(await API.get('/api/admin/users?from=0')).users.filter(x=>x.username!='admin').sort((a,b)=>(b.orders||0)-(a.orders||0))[0].id;OID=(await API.get('/api/admin/orders?from=0&to=1999999999&size=10')).rows[0].code}")
    for r in (1,2):
        print('luot',r,'[khung dau, co du lieu, tac vu dai nhat] ms')
        for n,js,s in A+P:
            v=g.evaluate(M,[js,s]); print('  %-10s'%n,v)
            if r==2 and v[1]>400: BAD.append(n)
        g.evaluate("closeDrawer();document.querySelectorAll('.modal-bg.open').forEach(m=>closeModal(m.id))")
for n in BAD: print('SAI cham',n)
print(f'{len(A+P)-len(BAD)}/{len(A+P)} dat'); raise SystemExit(bool(BAD))
