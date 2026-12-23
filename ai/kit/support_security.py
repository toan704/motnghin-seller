"""Bảo mật + chuẩn hóa cấu hình: quyền admin, rò rỉ nguồn cung, tệp hỗ trợ (chủ/khách khác/ẩn danh, giả định dạng, quá cỡ), hủy phiếu, từ chối cần ghi chú, PUT settings rác. Chạy: BASE=http://127.0.0.1:PORT python3 ai/kit/support_security.py (server DEMO_MODE=1, DATA_DIR riêng)."""
import json, urllib.request, http.cookiejar, struct, zlib
import os
B=os.environ.get('BASE','http://127.0.0.1:8099')
class C:
    def __init__(s): s.j=http.cookiejar.CookieJar(); s.o=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(s.j))
    def req(s,m,u,d=None,h=None,raw=None):
        hd={'content-type':'application/json'}; hd.update(h or {})
        data=raw if raw is not None else (json.dumps(d).encode() if d is not None else None)
        r=urllib.request.Request(B+u,data=data,method=m,headers=hd)
        try:
            x=s.o.open(r); b=x.read(); return x.status,b
        except urllib.error.HTTPError as e: return e.code,e.read()
    def js(s,m,u,d=None,**k):
        c,b=s.req(m,u,d,**k)
        try: return c,json.loads(b)
        except Exception: return c,b
bad=[]
def ck(n,ok,i=''):
    print('OK  ' if ok else 'FAIL',n,i)
    if not ok: bad.append(n)
adm=C(); print(adm.js('POST','/api/auth/login',{'username':'admin','password':'admin123'})[0])
a=C(); b=C(); anon=C()
import random; sfx=str(random.randint(1000,9999))
for cl,n in ((a,'sec_a'+sfx+'@gmail.com'),(b,'sec_b'+sfx+'@gmail.com')):
    print(cl.js('POST','/api/auth/register',{'username':n,'password':'test1234','phone':'09%08d'%random.randint(0,99999999)})[0])
    c,us=adm.js('GET','/api/admin/users'); uid=[x['id'] for x in (us.get('users') or us.get('items') or us) if x['username']==n][0]
    print('topup',adm.js('POST','/api/admin/users/%d/wallet'%uid,{'amount':500000,'note':'test'})[0])
    if cl is a:
        c,pr=cl.js('GET','/api/products'); pid=[p for p in pr['products'] if p.get('avail',p.get('stock',0))][0]['id']
        print('buy',cl.js('POST','/api/orders',{'product_id':pid,'qty':1,'client_ref':'t'+sfx})[0])
# nhà cung cấp
c,sup=adm.js('GET','/api/admin/suppliers'); names=[x['name'] for x in (sup.get('suppliers') or sup.get('items') or [])] if isinstance(sup,dict) else []
print('suppliers',names)
# rò rỉ nguồn cho khách
leak=[]
for u in ['/api/config','/api/products','/api/orders','/api/me','/api/wallet','/api/warranty','/api/me/waitlist','/api/orders?limit_=300']:
    c,t=a.req('GET',u); t=t.decode('utf8','ignore')
    for n in names+['"source"','"supplier"','sup_id','"cost"','cost_price','"parts"','order_parts','"profit"','reseller']:
        if n and n in t: leak.append((u,n))
ck('khách không thấy nguồn/vốn/lãi',not leak,leak[:6])
# quyền admin
for u in ['/api/admin/biz','/api/admin/settings','/api/admin/users','/api/admin/suppliers','/api/admin/warranty','/api/admin/audit','/api/admin/cashflow']:
    c,_=a.req('GET',u); c2,_=anon.req('GET',u); ck('chặn '+u,c==403 and c2==401,(c,c2))
# tệp hỗ trợ
c,o=a.js('GET','/api/orders'); orders=o.get('orders') or o.get('items') or o
code=None
for x in orders:
    c,r=a.js('POST','/api/orders/%s/warranty'%x['code'],{'kind':'replace','qty':1,'reason':'test file perm'})
    if c==200: code=x['code'];cid=r['claim']['id'];break
print('claim',code if code else r)
def png():
    def ch(t,d): 
        c=struct.pack('>I',len(d))+t+d; return c+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',1,1,8,2,0,0,0))+ch(b'IDAT',zlib.compress(b'\x00\xff\x00\x00'))+ch(b'IEND',b'')
if code:
    c,f=a.js('POST','/api/warranty/%d/file'%cid,raw=png(),h={'x-filename':'a.png','content-type':'application/octet-stream'}); ck('upload ảnh ok',c==200,(c,f))
    fid=f['file']['id']
    ck('chủ xem được',a.req('GET','/api/support/file/%d'%fid)[0]==200)
    ck('khách khác bị chặn',b.req('GET','/api/support/file/%d'%fid)[0]==404)
    ck('chưa đăng nhập bị chặn',anon.req('GET','/api/support/file/%d'%fid)[0]==401)
    ck('admin xem được',adm.req('GET','/api/support/file/%d'%fid)[0]==200)
    ck('khách khác không upload vào phiếu người khác',b.js('POST','/api/warranty/%d/file'%cid,raw=png(),h={'x-filename':'a.png'})[0]==404)
    ck('giả ảnh (exe .png) bị chặn',a.js('POST','/api/warranty/%d/file'%cid,raw=b'MZ\x90\x00'+b'x'*100,h={'x-filename':'x.png'})[0]==400)
    ck('svg/html bị chặn',a.js('POST','/api/warranty/%d/file'%cid,raw=b'<svg onload=alert(1)>',h={'x-filename':'x.svg'})[0]==400 and a.js('POST','/api/warranty/%d/file'%cid,raw=b'<script>1</script>',h={'x-filename':'x.html'})[0]==400)
    ck('quá 5MB bị chặn',a.js('POST','/api/warranty/%d/file'%cid,raw=b'0'*(5*1024*1024+10),h={'x-filename':'x.txt'})[0] in (400,413))
    ck('đường dẫn trong tên tệp',a.js('POST','/api/warranty/%d/file'%cid,raw=png(),h={'x-filename':'..%2F..%2Fevil.png'})[0]==200)
    ck('gắn tệp của phiếu khác vào tin nhắn bị chặn',b.js('POST','/api/warranty/%d/say'%cid,{'text':'x','atts':[fid]})[0]==404)
    c,r=a.js('POST','/api/warranty/%d/say'%cid,{'text':'<img src=x onerror=1> ok','atts':[fid]}); ck('gửi tin + tệp',c==200,c)
    ck('tệp không truy cập qua /uploads',a.req('GET','/uploads/../support/')[0] in (404,400,403))
    ck('khách không tự xử lý',a.js('POST','/api/admin/warranty/%d/resolve'%cid,{'action':'refund'})[0]==403)
    c,r=adm.js('POST','/api/admin/warranty/%d/resolve'%cid,{'action':'reject','note':''}); ck('từ chối cần ghi chú',c==400,(c,str(r)[:80]))
    c,r=a.js('POST','/api/warranty/%d/cancel'%cid); ck('khách hủy phiếu chờ',c==200,(c,str(r)[:80]))
    ck('sau hủy không chat được',a.js('POST','/api/warranty/%d/say'%cid,{'text':'x'})[0]==400)
# sanitization
bad_cfg={'wallet':{'min_topup':'abc','max_topup':-5,'bonus_default':9999,'tiers':[{'from':'x','pct':500},{'from':500000,'pct':-3},'zzz',{'from':500000,'pct':4}]},
 'pricing':{'retail_pct':-50,'mode':'<b>','step':0,'routing':'zz','on_cost_up':'zz','cats':{'a':'x','b':5}},
 'agent':{'rate_per_min':10**9,'max_qty':-1},'promo':{'pct':500,'tone':'zz','title':'x'*500},'bank':{'expire_sec':3,'account':'1'*500}}
c,_=adm.js('PUT','/api/admin/settings',bad_cfg); ck('PUT settings ok',c==200,c)
c,s=adm.js('GET','/api/admin/settings'); S=s.get('settings',s)
w=S['wallet']; ck('wallet chuẩn hóa',w['min_topup']>=1000 and w['max_topup']>=w['min_topup'] and w['bonus_default']<=100 and all(0<=t['pct']<=100 and t['from']>0 for t in w['tiers']) and len({t['from'] for t in w['tiers']})==len(w['tiers']),w)
p=S['pricing']; ck('pricing chuẩn hóa',p['retail_pct']>=0 and p['mode']=='up' and p['step']>=1 and p['routing']=='priority' and p['on_cost_up']=='auto' and p['cats']=={'b':5},p)
ck('agent chuẩn hóa',S['agent']['rate_per_min']<=6000 and S['agent']['max_qty']>=1,S['agent'])
ck('promo chuẩn hóa',S['promo']['pct']<=100 and S['promo']['tone']=='green' and len(S['promo']['title'])<=80)
ck('bank chuẩn hóa',S['bank']['expire_sec']>=60 and len(S['bank']['account'])<=40)
print('FAILS',bad)
