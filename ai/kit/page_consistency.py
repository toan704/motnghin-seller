"""Đối soát số liệu giữa các trang admin sau khi mua + hoàn một phần. Chạy: BASE=http://127.0.0.1:8099 python3 ai/kit/page_consistency.py (server DEMO_MODE=1, DATA_DIR riêng)."""
import os, random, time, requests
B = os.environ.get('BASE', 'http://127.0.0.1:8099'); bad = 0
adm = requests.Session(); adm.post(B + '/api/auth/login', json={'username': 'admin', 'password': 'admin123'})
def chk(n, x, y):
    global bad; ok = x == y; bad += not ok; print('OK  ' if ok else 'LECH', n, x, y)
# khách mới: nạp, mua 2 đơn, hoàn một phần 1 đơn qua phiếu hỗ trợ
n = 'pc' + str(random.randint(10000, 99999)) + '@gmail.com'; u = requests.Session()
u.post(B + '/api/auth/register', json={'username': n, 'password': 'test1234', 'phone': '09%08d' % random.randint(0, 99999999)})
uid = [x['id'] for x in adm.get(B + '/api/admin/users').json()['users'] if x['username'] == n][0]
adm.post(B + f'/api/admin/users/{uid}/wallet', json={'amount': 800000, 'note': 'đối soát'})
prods = [p for p in u.get(B + '/api/products').json()['products'] if p.get('avail', p.get('stock', 0))]
codes = []
for p in prods[:2]:
    r = u.post(B + '/api/orders', json={'product_id': p['id'], 'qty': 1, 'client_ref': 'pc%d' % p['id'] + n}).json(); codes.append(r['order']['code'])
time.sleep(1.5)
c = u.post(B + f'/api/orders/{codes[0]}/warranty', json={'kind': 'refund', 'qty': 1, 'reason': 'đối soát hoàn một phần'}).json()
cid = (c.get('claim') or {}).get('id'); print('phiếu', cid, c.get('error', ''))
if cid:
    r = adm.post(B + f'/api/admin/warranty/{cid}/resolve', json={'action': 'partial', 'note': 'hoàn theo số ngày', 'amount': 1234}).json()
    print('hoàn một phần', r.get('ok'), r.get('error', ''))
now = int(time.time())
for rn, (f, t) in {'all': (None, None), '30d': (now - 30 * 86400, now + 5), '1d': (now - 86400, now + 5)}.items():
    q = {} if f is None else {'from': f, 'to': t}; lo, hi = (0, now + 10) if f is None else (f, t)
    bz = adm.get(B + '/api/admin/biz', params=q).json(); cf = adm.get(B + '/api/admin/cashflow', params={'from': lo, 'to': hi}).json()
    ov = adm.get(B + '/api/admin/overview', params={'from': lo, 'to': hi}).json(); od = adm.get(B + '/api/admin/orders', params={'from': lo, 'to': hi, 'limit': 5000}).json()
    k = bz['kpi']
    chk(f'[{rn}] Tổng quan doanh thu = Kinh doanh', ov['cur']['revenue'], k['revenue'])
    chk(f'[{rn}] Tổng quan lãi = Kinh doanh', ov['cur']['profit'], k['profit'])
    chk(f'[{rn}] Đơn hàng doanh thu = Kinh doanh', od['revenue'], k['revenue'])
    chk(f'[{rn}] Đơn hàng lãi = Kinh doanh', od['profit'], k['profit'])
    chk(f'[{rn}] Dòng tiền (ghi theo đơn) = Kinh doanh', cf['range']['revenue'], k['revenue']) if rn == 'all' else None
us = adm.get(B + '/api/admin/users').json()['users']; cf = adm.get(B + '/api/admin/cashflow').json()
cust = [x for x in us if x['role'] != 'admin']
chk('Khách hàng: tổng chi tiêu = doanh thu mọi lúc', sum(x['spent'] for x in cust), adm.get(B + '/api/admin/biz').json()['kpi']['revenue'])
chk('Khách hàng: tổng số dư = nợ ví Dòng tiền', sum(x['balance'] for x in cust), cf['now']['balance'])
chk('Dòng tiền: các phép kiểm cân bằng', cf['balanced'], True)
print('LECH:', bad)
