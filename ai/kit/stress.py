"""Kiem thu du lieu lon: seed DB tam (khong dung data/ that), do API p50/p95 + kich thuoc, do render trang admin/khach bang trinh duyet.
Dung: python3 ai/kit/stress.py [--users 5000] [--orders 30000] [--strict]
Ghi docs/STRESS_REPORT.md. Nguong: API p95 < 400ms, payload < 1.5MB, render trang < 1500ms, DOM < 6000 node, long-task < 300ms (mobile 4x cham)."""
import os, sys, time, random, sqlite3, subprocess, json, statistics, shutil, signal
import requests
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
a = sys.argv
opt = lambda k, d: a[a.index(k) + 1] if k in a else d
NU, NO, STRICT, PORT = int(opt('--users', 5000)), int(opt('--orders', 30000)), '--strict' in a, int(opt('--port', 8095))
D = '/tmp/xbig'; B = f'http://127.0.0.1:{PORT}'
LIM = dict(api_p95=400, kb=1500, render=1500, dom_page=4500, dom_total=12000, longtask=300)
HEAVY = {'/api/admin/biz': 2000}  # bao cao toan thoi gian tren 30k don

def start():
    shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
    env = dict(os.environ, DATA_DIR=D, DEMO_MODE='1')
    p = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'server:app', '--app-dir', ROOT + '/backend', '--port', str(PORT)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(40):
        try:
            if requests.get(B + '/api/health', timeout=1).status_code < 500: break
        except Exception: time.sleep(.5)
    time.sleep(1); return p

def fill(cx, table, over):
    cols = cx.execute(f'PRAGMA table_info({table})').fetchall(); row = {}
    for c in cols:
        n, t, nn, df, pk = c[1], (c[2] or '').upper(), c[3], c[4], c[5]
        if pk: continue
        if n in over: row[n] = over[n]
        elif nn and df is None: row[n] = 0 if 'INT' in t or 'REAL' in t else ''
    return row

def seed():
    cx = sqlite3.connect(D + '/motnghin.db'); cx.execute('PRAGMA journal_mode=WAL'); cx.execute('PRAGMA synchronous=OFF')
    now = int(time.time()); R = random.Random(7)
    prods = [(r[0], r[1]) for r in cx.execute('SELECT id,name FROM products').fetchall()] or [(1, 'SP')]
    def ins(table, rows):
        if not rows: return
        ks = list(rows[0].keys()); cx.executemany(f'INSERT INTO {table} ({",".join(ks)}) VALUES ({",".join("?"*len(ks))})', [[r[k] for k in ks] for r in rows])
    u0 = cx.execute('SELECT COALESCE(MAX(id),0) FROM users').fetchone()[0]
    ins('users', [fill(cx, 'users', dict(username=f'big_{i}' if i % 3 else f'big{i}@gmail.com', pass_hash='x', role='user', balance=R.randint(0, 900000), created_at=now - R.randint(0, 86400 * 90), last_seen=now - R.randint(0, 86400 * 30))) for i in range(NU)])
    uids = list(range(u0 + 1, u0 + NU + 1))
    ins('orders', [fill(cx, 'orders', dict(code=f'BG{i:08d}', user_id=R.choice(uids), product_id=(p := R.choice(prods))[0], product_name=p[1], qty=1, delivered=1, unit_price=20000, total=20000, cost_total=15000, status='completed', channel='web', created_at=now - R.randint(0, 86400 * 60), updated_at=now - R.randint(0, 86400 * 60))) for i in range(NO)])
    ins('wallet_tx', [fill(cx, 'wallet_tx', dict(user_id=R.choice(uids), amount=R.choice([-20000, 50000, 100000]), balance_after=1000, kind=R.choice(['order', 'topup', 'bonus']), created_at=now - R.randint(0, 86400 * 60))) for _ in range(NO * 2)])
    ins('login_log', [fill(cx, 'login_log', dict(user_id=R.choice(uids), at=now - R.randint(0, 86400 * 60), ip='1.2.3.4', ua='x', device='Điện thoại', os='iOS', browser='Safari', country='Vietnam', city='Huế')) for _ in range(NU * 3)])
    ins('audit', [fill(cx, 'audit', dict(actor='admin', action='x', target='t', detail='d' * 40, created_at=now - R.randint(0, 86400 * 60))) for _ in range(30000)])
    ins('notifs', [fill(cx, 'notifs', dict(user_id=R.choice(uids), grp='order', title='Đơn hoàn tất', body='b', created_at=now - R.randint(0, 86400 * 30))) for _ in range(20000)])
    ins('bank_tx', [fill(cx, 'bank_tx', dict(tx_id=f'FT{i}', gate='mb', amount=50000, content='NAP', status='matched', created_at=now - R.randint(0, 86400 * 60))) for i in range(10000)])
    oids = [r[0] for r in cx.execute("SELECT id FROM orders WHERE code LIKE 'BG%' LIMIT 4000")]
    ins('warranty_claims', [fill(cx, 'warranty_claims', dict(order_id=oids[i], user_id=R.choice(uids), kind='replace', qty=1, reason='Tai khoan loi', status=R.choice(['open', 'done', 'open']), created_at=now - R.randint(0, 86400 * 30))) for i in range(len(oids))])
    cids = [r[0] for r in cx.execute('SELECT id FROM warranty_claims')]
    ins('claim_msgs', [fill(cx, 'claim_msgs', dict(claim_id=R.choice(cids), sender=R.choice(['user', 'admin']), text='Xin chao tin nhan so %d' % i, created_at=now - R.randint(0, 86400 * 30))) for i in range(20000)])
    cx.commit(); cx.close()
    return len(uids)

ENDP = ['/api/admin/overview', '/api/admin/users', '/api/admin/orders', '/api/admin/products', '/api/admin/warranty', '/api/admin/biz', '/api/admin/bank', '/api/admin/audit', '/api/admin/cashflow', '/api/admin/risk', '/api/admin/settings']
def api(res):
    s = requests.Session(); r = s.post(B + '/api/auth/login', json={'username': 'admin', 'password': 'admin123'}); r.raise_for_status()
    for ep in ENDP:
        ts = []; kb = 0; code = 0
        for _ in range(7):
            t = time.time(); r = s.get(B + ep); ts.append((time.time() - t) * 1000); kb = len(r.content) / 1024; code = r.status_code
        ts.sort(); res['api'].append(dict(ep=ep, code=code, p50=round(statistics.median(ts)), p95=round(ts[-2]), kb=round(kb)))
    # tim kiem va phan trang
    for ep in ['/api/admin/users?q=big_12', '/api/admin/orders?q=BG0000', '/api/admin/audit?limit=50']:
        t = time.time(); r = s.get(B + ep); res['api'].append(dict(ep=ep, code=r.status_code, p50=round((time.time() - t) * 1000), p95=round((time.time() - t) * 1000), kb=round(len(r.content) / 1024)))

def conc(res):
    # 300 khach cung tai /api/products (khi admin doi catalog, moi client tai lai) + 150 ket noi SSE mo san + 40 luong ghi
    from concurrent.futures import ThreadPoolExecutor
    import threading
    stop = threading.Event(); conns = []
    def sse():
        try:
            r = requests.get(B + '/api/stream', stream=True, timeout=30); conns.append(r)
            for _ in r.iter_lines():
                if stop.is_set(): break
        except Exception: pass
    ths = [threading.Thread(target=sse, daemon=True) for _ in range(150)]
    [t.start() for t in ths]; time.sleep(2)
    def hit(_):
        t = time.time(); r = requests.get(B + '/api/products', timeout=30); return (time.time() - t) * 1000, r.status_code
    t0 = time.time()
    with ThreadPoolExecutor(60) as ex: out = list(ex.map(hit, range(300)))
    ts = sorted(x[0] for x in out); errs = sum(1 for x in out if x[1] != 200)
    s2 = requests.Session(); s2.post(B + '/api/auth/login', json={'username': 'admin', 'password': 'admin123'})
    def rd(_):
        t = time.time(); r = s2.get(B + '/api/admin/overview', timeout=30); return (time.time() - t) * 1000, r.status_code
    with ThreadPoolExecutor(20) as ex: o2 = list(ex.map(rd, range(100)))
    t2 = sorted(x[0] for x in o2); e2 = sum(1 for x in o2 if x[1] != 200)
    res['conc'] = dict(sse=len(conns), prod_p50=round(statistics.median(ts)), prod_p95=round(ts[int(len(ts) * .95)]), prod_err=errs, prod_rps=round(300 / (time.time() - t0)), adm_p95=round(t2[int(len(t2) * .95)]), adm_err=e2)
    stop.set()
    for c in conns:
        try: c.close()
        except Exception: pass

PAGES = ['dash', 'users', 'orders', 'products', 'sup', 'biz', 'tx', 'cfg']
def render(res):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch()
        for vn, (w, h, mob) in dict(pc=(1280, 900, False), mobile=(390, 800, True)).items():
            ctx = br.new_context(viewport={'width': w, 'height': h}, has_touch=mob, is_mobile=mob)
            ctx.request.post(B + '/api/auth/login', data={'username': 'admin', 'password': 'admin123'})
            pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:120]))
            cdp = ctx.new_cdp_session(pg)
            if mob: cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4})
            pg.goto(B + '/'); pg.wait_for_timeout(2500)
            pg.evaluate("document.querySelectorAll('.nf-toasts').forEach(x=>x.remove());window.__lt=[];new PerformanceObserver(l=>l.getEntries().forEach(e=>window.__lt.push(e.duration))).observe({entryTypes:['longtask']})")
            prev = pg.evaluate('document.querySelectorAll("*").length')
            infl = [0]
            pg.on('request', lambda r: infl.__setitem__(0, infl[0] + 1)); pg.on('requestfinished', lambda r: infl.__setitem__(0, infl[0] - 1)); pg.on('requestfailed', lambda r: infl.__setitem__(0, infl[0] - 1))
            for k in PAGES:
                pg.evaluate('window.__lt.length=0')
                t0 = pg.evaluate('performance.now()')
                pg.evaluate("go('admin','%s')" % k)
                # cho den khi khong con skeleton va DOM on dinh 300ms
                last = -1; stable = 0; t = time.time()
                while time.time() - t < 8:
                    n = pg.evaluate('document.querySelectorAll("*").length + document.querySelectorAll(".skel,.skeleton").length*100000')
                    stable = stable + 1 if n == last else 0; last = n
                    if stable >= 4 and infl[0] <= 0: break
                    pg.wait_for_timeout(100)
                ms = round(pg.evaluate('performance.now()') - t0 - 300)
                m = pg.evaluate('({dom:document.querySelectorAll("*").length, lt:Math.max(0,...window.__lt), rows:document.querySelectorAll("tbody tr").length, heap:(performance.memory?performance.memory.usedJSHeapSize/1048576:0)})')
                d0 = prev; prev = m['dom']
                res['render'].append(dict(vp=vn, page=k, delta=m['dom'] - d0, ms=ms, dom=m['dom'], longtask=round(m['lt']), rows=m['rows'], heap=round(m['heap'])))
            # cuon danh sach khach dai
            pg.evaluate("go('admin','users')"); pg.wait_for_timeout(1500)
            fps = pg.evaluate("""new Promise(r=>{let n=0,t0=performance.now();const el=document.scrollingElement;const f=()=>{n++;el.scrollTop+=60;if(performance.now()-t0<1000)requestAnimationFrame(f);else r(n)};f()})""")
            res['scroll'].append(dict(vp=vn, fps=fps))
            res['err'] += errs; ctx.close()
        br.close()

def verdict(res):
    bad = []
    for x in res['api']:
        if x['code'] >= 400: bad.append(f"API {x['ep']} {x['code']}")
        if x['p95'] > HEAVY.get(x['ep'], LIM['api_p95']): bad.append(f"API cham {x['ep']} p95={x['p95']}ms")
        if x['kb'] > LIM['kb']: bad.append(f"API nang {x['ep']} {x['kb']}KB")
    for x in res['render']:
        if x['ms'] > LIM['render'] * (2 if x['vp'] == 'mobile' else 1): bad.append(f"RENDER cham {x['vp']} {x['page']} {x['ms']}ms")
        if x['dom'] > LIM['dom_total']: bad.append(f"DOM tong lon {x['vp']} {x['page']} {x['dom']} node")
        if x.get('delta', 0) > LIM['dom_page']: bad.append(f"DOM trang lon {x['vp']} {x['page']} +{x['delta']} node")
        if x['longtask'] > LIM['longtask'] * (3 if x['vp'] == 'mobile' else 1): bad.append(f"LONGTASK {x['vp']} {x['page']} {x['longtask']}ms")
    for x in res['scroll']:
        if x['fps'] < (25 if x['vp'] == 'mobile' else 45): bad.append(f"CUON giat {x['vp']} {x['fps']}fps")
    c = res.get('conc') or {}
    if c:
        if c['sse'] < 140: bad.append(f"SSE chi mo duoc {c['sse']}/150 ket noi")
        if c['prod_err'] or c['adm_err']: bad.append(f"TAI loi {c['prod_err']} /api/products, {c['adm_err']} admin")
        if c['prod_p95'] > 1500: bad.append(f"TAI cham /api/products p95={c['prod_p95']}ms voi 300 khach")
        if c['adm_p95'] > 1500: bad.append(f"TAI cham admin p95={c['adm_p95']}ms khi 150 SSE")
    bad += ['JSERR ' + e for e in res['err']]
    return bad

if __name__ == '__main__':
    srv = start(); res = dict(api=[], render=[], scroll=[], err=[], conc={})
    try:
        n = seed(); print('seed', n, 'khach', NO, 'don')
        api(res); conc(res); render(res)
    finally:
        try: os.killpg(os.getpgid(srv.pid), signal.SIGTERM)
        except Exception: pass
    bad = verdict(res)
    L = ['# Stress report', '', f'{NU} khach, {NO} don, {NO*2} giao dich vi, 30k audit, 20k tin nhan. Nguong: {LIM}', '', '## API', '| endpoint | code | p50 ms | p95 ms | KB |', '|---|---|---|---|---|'] + [f"| {x['ep']} | {x['code']} | {x['p50']} | {x['p95']} | {x['kb']} |" for x in res['api']]
    L += ['', '## Render', '| khung | trang | ms | DOM (tang) | long-task ms | hang | heap MB |', '|---|---|---|---|---|---|---|'] + [f"| {x['vp']} | {x['page']} | {x['ms']} | {x['dom']} (+{x['delta']}) | {x['longtask']} | {x['rows']} | {x['heap']} |" for x in res['render']]
    L += ['', '## Tai dong thoi', f"- {res['conc']}"]
    L += ['', '## Cuon', *[f"- {x['vp']}: {x['fps']} khung/giay" for x in res['scroll']], '', '## Loi', *(['- ' + b for b in bad] or ['khong co'])]
    open(ROOT + '/docs/STRESS_REPORT.md', 'w').write('\n'.join(L) + '\n')
    print('STRESS', len(bad), 'loi'); [print(' ', b) for b in bad]
    sys.exit(1 if (STRICT and bad) else 0)
