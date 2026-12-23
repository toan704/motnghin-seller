import requests,sqlite3,glob,time
B='http://127.0.0.1:8094'
a=requests.Session(); a.post(B+'/api/auth/login',json={'username':'admin','password':'admin123'})
now=int(time.time()); bad=0
def chk(n,x,y):
    global bad; ok=x==y; bad+=not ok; print('OK  ' if ok else 'LECH',n,x,y)
for rn,(f,t) in {'all':(None,None),'30d':(now-30*86400,now),'7d':(now-7*86400,now),'1d':(now-86400,now)}.items():
    q={} if f is None else {'from':f,'to':t}; lo,hi=(0,now+1) if f is None else (f,t)
    d=a.get(B+'/api/admin/biz',params=q).json(); cf=a.get(B+'/api/admin/cashflow',params={'from':lo,'to':hi}).json()
    k=d['kpi']
    chk(f'[{rn}] xu hướng: tổng doanh thu = kpi',sum(x['rev'] for x in d['trend']['rows']),k['revenue'])
    chk(f'[{rn}] xu hướng: tổng lãi = kpi',sum(x['profit'] for x in d['trend']['rows']),k['profit'])
    chk(f'[{rn}] xu hướng: tổng đơn = kpi2',sum(x['orders'] for x in d['trend']['rows']),d['kpi2']['orders'])
    chk(f'[{rn}] nguồn: tổng doanh thu = kpi',sum(s['rev'] for s in d['suppliers']),k['revenue'])
    chk(f'[{rn}] nguồn: tổng lãi = kpi',sum(s['profit'] for s in d['suppliers']),k['profit'])
    chk(f'[{rn}] sản phẩm: tổng doanh thu = kpi',sum(p['rev'] for p in d['products']),k['revenue'])
    chk(f'[{rn}] thưởng: nạp = dòng tiền',d['bonusx']['topup'],cf['range']['topup'])
    chk(f'[{rn}] thưởng: thưởng = dòng tiền',d['bonusx']['bonus'],cf['range']['bonus'])
    chk(f'[{rn}] xu hướng: nạp = dòng tiền',sum(x['topup'] for x in d['trend']['rows']),cf['range']['topup'])
    chk(f'[{rn}] xu hướng: thưởng = dòng tiền',sum(x['bonus'] for x in d['trend']['rows']),cf['range']['bonus'])
    chk(f'[{rn}] nợ ví khách = dòng tiền',d['cust']['liability'],cf['now']['balance'])
    I=d['issues']; chk(f'[{rn}] sự cố: tổng trạng thái = tổng đơn',sum(I['counts'].values()),I['total'])
    chk(f'[{rn}] khách: tổng doanh thu khách = kpi',sum(u['rev'] for u in d['users']),k['revenue'])
    chk(f'[{rn}] giá: lợi nhuận sau = lợi nhuận + tăng thêm',d['price']['after'],k['profit']+d['price']['gain'])
    chk(f'[{rn}] giá: tăng thêm = tổng từng sản phẩm',d['price']['gain'],sum(p['gain'] for p in d['products']))
print('lech',bad)
