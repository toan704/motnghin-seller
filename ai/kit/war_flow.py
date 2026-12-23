"""Luồng Hỗ trợ: tạo phiếu, chat, hủy, hoàn một phần, đối soát ví. Chạy: B=http://127.0.0.1:8099 DB=/tmp/tdata_sec/motnghin.db python3 ai/kit/war_flow.py (server DEMO_MODE=1, DATA_DIR riêng)"""
from playwright.sync_api import sync_playwright
import sqlite3, os
B=os.environ.get('B','http://127.0.0.1:8096'); DB=os.environ.get('DB') or __import__('glob').glob(os.path.join(os.environ.get('DATA_DIR','/tmp/tdata_ac'),'*.db'))[0]
def login(ctx,u,pw):
    pg=ctx.new_page();pg.goto(B+'/');pg.wait_for_timeout(800)
    s=pg.evaluate("async([u,p])=>(await fetch('/api/auth/login',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({username:u,password:p})})).status",[u,pw]);pg.close();assert s==200,(u,s)
def q(sql,a=()):
    c=sqlite3.connect(DB);r=c.execute(sql,a).fetchall();c.close();return r
import requests, random, time
_a = requests.Session(); _a.post(B + '/api/auth/login', json={'username': 'admin', 'password': 'admin123'})
NU = 'wf%d@gmail.com' % random.randint(10000, 99999); _c = requests.Session()  # khách mới có sẵn 2 đơn, không phụ thuộc dữ liệu mẫu
_c.post(B + '/api/auth/register', json={'username': NU, 'password': 'test1234', 'phone': '09%08d' % random.randint(0, 99999999)})
_id = [x['id'] for x in _a.get(B + '/api/admin/users').json()['users'] if x['username'] == NU][0]
_a.post(B + '/api/admin/users/%d/wallet' % _id, json={'amount': 600000, 'note': 'war_flow'})
for _p in [x for x in _c.get(B + '/api/products').json()['products'] if x.get('avail', x.get('stock', 0))][:2]:
    _c.post(B + '/api/orders', json={'product_id': _p['id'], 'qty': 1, 'client_ref': 'wf%d' % _p['id'] + NU})
time.sleep(1.5)
bad=[]
def ck(n,ok,info=''):
    print(('OK  ' if ok else 'FAIL'),n,info)
    if not ok: bad.append(n)
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    errs=[]
    cu=b.new_context(viewport={'width':1440,'height':900}); ca=b.new_context(viewport={'width':1440,'height':900})
    login(cu,NU,'test1234'); login(ca,'admin','admin123')
    u=cu.new_page(); a=ca.new_page()
    for pg in (u,a): pg.on('pageerror',lambda e:errs.append(str(e)))
    u.goto(B+'/');u.wait_for_timeout(1800);a.goto(B+'/');a.wait_for_timeout(1800)
    # đơn hàng không còn nút hoàn tiền / bảo hành ở toolbar
    a.evaluate("go('admin','orders')");a.wait_for_timeout(1500)
    ck('toolbar không còn nút Bảo hành',a.evaluate("!document.getElementById('warAdmBtn')"))
    ck('API hoàn tiền cũ đã gỡ',a.evaluate("fetch('/api/admin/orders/X/refund',{method:'POST'}).then(r=>r.status)")in(404,405))
    # khách tạo phiếu
    u.evaluate("go('support')");u.wait_for_timeout(1000);u.evaluate("supNew()");u.wait_for_timeout(700)
    u.click('#spMdB .sp-o:not(.dis)');u.wait_for_timeout(300)
    u.fill('#spReason','Tai khoan khong dang nhap duoc');u.click('#spMdB .sp-fa .btn-primary');u.wait_for_timeout(1200);u.click('#spMdB .sp-fa .btn-primary');u.wait_for_timeout(1300)
    cid=u.evaluate("warState().SP.sel");ck('tạo phiếu',isinstance(cid,int),cid)
    cl=u.evaluate("warState().WAR.claims.find(c=>c.id==warState().SP.sel)");code=cl['order']
    st=u.evaluate("fetch('/api/warranty',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({order:'%s',kind:'replace',qty:1,reason:'again'})}).then(r=>r.status)"%code)
    ck('chặn spam',st>=400,st)
    # hủy
    # admin chat
    a.evaluate("go('admin','sup')");a.wait_for_timeout(1500)
    a.wait_for_timeout(800);ck('admin thấy badge/title',a.title().startswith('('),a.title())
    a.evaluate('supSel(%d)'%cid);a.wait_for_timeout(600)
    a.fill('#spIn','Shop dang kiem tra giup ban');a.press('#spIn','Enter');a.wait_for_timeout(1000)
    # hoàn một phần: lấy đơn, ví trước
    tot,ref,uid=q("SELECT total,refund,user_id FROM orders WHERE code=?",(code,))[0]
    bal0=q("SELECT balance FROM users WHERE id=?",(uid,))[0][0]
    a.evaluate("supAct('partial')");a.wait_for_timeout(500)
    a.screenshot(path='/tmp/war_partial.png')
    a.evaluate("supPt('used',1)");a.wait_for_timeout(200)
    amt=a.evaluate("document.querySelector('#spAct').innerText")
    a.fill('#spNote','Khach dung thieu ngay');
    a.evaluate("supDo()");a.wait_for_timeout(1800)
    tot,ref2,st=q("SELECT total,refund,status FROM orders WHERE code=?",(code,))[0]
    bal1=q("SELECT balance FROM users WHERE id=?",(uid,))[0][0]
    ck('refund tăng',ref2>ref,(ref,ref2))
    ck('ví khớp số hoàn',bal1-bal0==ref2-ref,(bal0,bal1))
    ck('đơn không thành refunded khi hoàn một phần',st!='refunded' or ref2>=tot,st)
    tx=q("SELECT kind,amount FROM wallet_tx WHERE user_id=? ORDER BY id DESC LIMIT 1",(uid,))[0]
    ck('wallet_tx kind refund',tx[0]=='refund' and tx[1]==ref2-ref,tx)
    ck('resolution partial',q("SELECT resolution FROM warranty_claims WHERE id=?",(cid,))[0][0]=='partial')
    # khách thấy kết quả
    u.goto(B+'/');u.wait_for_timeout(1800);u.evaluate("go('support')");u.wait_for_timeout(1000)
    ck('khách thấy Đã hoàn','Đã hoàn' in u.evaluate("document.body.innerText"))
    # drawer admin: link
    a.evaluate("go('admin','orders')");a.wait_for_timeout(1200)
    a.evaluate("openOrder('%s',true)"%code);a.wait_for_timeout(1500)
    ck('drawer admin có Mở hỗ trợ','Mở hỗ trợ' in a.evaluate("document.getElementById('drawer').innerText"))
    ck('drawer không còn Hoàn tiền','Hoàn tiền' not in a.evaluate("document.querySelector('#drawer .dw-foot').innerText"))
    a.evaluate("closeDrawer()")
    print('errs',errs[:5]); ck('không lỗi JS',not errs)
    b.close()
print('FAILS',bad); raise SystemExit(1 if bad else 0)
