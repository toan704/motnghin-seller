"""Kiem tra san sang ES modules: nap moi file JS voi 'use strict' o 3 vai tro, 0 loi trang la dat. BASE=url."""
import sys
from playwright.sync_api import sync_playwright
import os
B=os.environ.get('BASE','http://127.0.0.1:8097')
bad=0
with sync_playwright() as p:
    b=p.chromium.launch()
    for who,pw in [('guest',None),('cust',('mau_thuhang','test1234')),('adm',('admin','admin123'))]:
        ctx=b.new_context(viewport={'width':1280,'height':800}); pg=ctx.new_page()
        errs=[]
        pg.on('pageerror',lambda e:errs.append(str(e)[:160]))
        def h(route):
            r=route.fetch(); route.fulfill(response=r,body="'use strict';\n"+r.text())
        pg.route('**/static/js/**/*.js*',h)
        pg.goto(B+'/'); pg.wait_for_timeout(800)
        if pw:
            pg.evaluate("fetch('/api/auth/login',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({username:'%s',password:'%s'})})"%pw); pg.wait_for_timeout(700); pg.goto(B+'/')
        pg.wait_for_timeout(3000)
        print(who,len(errs),errs[:6]); bad+=len(errs)
    b.close()
print('STRICT', 'xanh' if bad==0 else 'LOI %d'%bad)
sys.exit(1 if bad else 0)
