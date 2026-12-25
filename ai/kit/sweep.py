#!/usr/bin/env python3
"""AI Pro Design sweep: do bang trinh duyet that (Playwright). Khong dung AI de phan xet, chi do va so sanh.
Dung: python3 sweep.py [--config ai/kit/sweep.json] [--only ten_kiem_tra] [--json]
Cau hinh (ai/kit/sweep.json):
{
  "base_url": "http://localhost:8090",
  "viewports": {"pc": [1280, 800], "mobile": [390, 844]},
  "setup": [ {"eval": "..."}, {"click": "#btn"}, {"fill": ["#u", "admin"]}, {"wait": 500} ],
  "pages": [ {"name": "shop", "steps": [{"eval": "go('shop')"}, {"wait": 800}]} ],
  "popovers": [ {"name": "dropdown", "before": [{"eval": "go('shop')"}], "trigger": ".c-dd-btn", "selector": ".c-dd-menu.open", "ref": ".btn"} ],
  "timing": [ {"name": "chuyen tab", "click": "#rail .rl:nth-child(2)", "budget_ms": 120} ],
  "modals": [ {"name": "dang nhap", "open": "openAuth('login')", "selector": ".modal"} ],
  "ignore_selectors": [".sr-only"],
  "forbid_state_colors": ["rgb(0, 0, 0)"]
}"""
import json, os, sys, re
from playwright.sync_api import sync_playwright

JS_HEIGHTS = """() => {
  const vis = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 4 && r.height > 4 && c.visibility !== 'hidden' && c.display !== 'none' && e.offsetParent !== null; };
  const sel = 'button, input:not([type=checkbox]):not([type=radio]):not([type=hidden]), select, .btn, .inp:not(textarea), .c-dd-btn, .drp-btn';
  const out = [], seen = new Set();
  document.querySelectorAll('*').forEach(p => {
    let kids = [...p.children].filter(k => k.matches(sel) && vis(k) && !k.closest('[data-aipro-skip]') && !k.matches('.bz-r, .sp-more'));
    if (kids.length < 2) return;
    if (getComputedStyle(p).display === 'grid') { const row = {}; kids.forEach(k => { const y = Math.round(k.getBoundingClientRect().top); (row[y] = row[y] || []).push(k); }); kids = Object.values(row).sort((a, b) => b.length - a.length)[0]; if (kids.length < 2) return; }
    const hs = kids.map(k => Math.round(k.getBoundingClientRect().height * 10) / 10);
    const mx = Math.max(...hs), mn = Math.min(...hs);
    if (mx - mn > 1.01) { const id = p.id ? '#' + p.id : p.className ? '.' + String(p.className).split(' ')[0] : p.tagName; if (!seen.has(id + hs)) { seen.add(id + hs); out.push({ where: id, heights: hs, items: kids.map(k => (k.className || k.tagName).toString().split(' ')[0]) }); } }
  });
  return out;
}"""

JS_LAYOUT = """() => {
  const vis = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 2 && r.height > 2 && c.visibility !== 'hidden' && c.display !== 'none' && c.position !== 'absolute' && c.position !== 'fixed' && e.offsetParent !== null; };
  const out = [], seen = new Set();
  document.querySelectorAll('*').forEach(p => {
    const cs = getComputedStyle(p); if (!/flex|grid/.test(cs.display) || p.offsetParent === null || p.closest('[data-aipro-skip],[data-wrap-ok]')) return;
    const cls = String(p.className || ''); if (!/(tools|hdr|head|bar|tabs|rail|toolbar|filters|-sh\\b|-hd\\b|top)/i.test(cls) && !/^(HEADER)$/.test(p.tagName)) return;
    const kids = [...p.children].filter(vis); if (kids.length < 2) return;
    const R = kids.map(k => k.getBoundingClientRect()), id = (p.id ? '#' + p.id : '.' + cls.split(' ')[0]);
    for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++) { const a = R[i], b = R[j], w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top); if (w > 3 && h > 3) { const k = id + 'overlap'; if (!seen.has(k)) { seen.add(k); out.push(id + ' de/chen ' + (kids[i].className || kids[i].tagName) + ' x ' + (kids[j].className || kids[j].tagName)); } } }
    const rows = {}; R.forEach((r, i) => { const y = Math.round((r.top + r.bottom) / 2 / 8); (rows[y] = rows[y] || []).push(i); });
    const ks = Object.keys(rows).map(Number).sort((a, b) => a - b);
    if (ks.length > 1) { const last = rows[ks[ks.length - 1]], prev = rows[ks[ks.length - 2]]; const pw = p.getBoundingClientRect().width;
      if (last.length === 1 && prev.length >= 2 && R[last[0]].width < pw * 0.6 && cs.flexWrap !== 'nowrap') { const k = id + 'orphan'; if (!seen.has(k)) { seen.add(k); out.push(id + ' nut mo coi xuong dong: ' + (kids[last[0]].className || kids[last[0]].tagName)); } } }
    else { const cy = R.map(r => (r.top + r.bottom) / 2); if (Math.max(...cy) - Math.min(...cy) > 3.5 && !/(start|baseline)/.test(cs.alignItems)) { const k = id + 'align'; if (!seen.has(k)) { seen.add(k); out.push(id + ' lech truc doc ' + Math.round((Math.max(...cy) - Math.min(...cy)) * 10) / 10 + 'px'); } } }
  });
  return out.slice(0, 10); }"""

JS_SCROLL = """() => { const out = [];
  document.querySelectorAll('*').forEach(e => { const c = getComputedStyle(e); if (!/(auto|scroll)/.test(c.overflowY + c.overflowX) || e.offsetParent === null) return;
    const sw = e.offsetWidth - e.clientWidth, sh = e.offsetHeight - e.clientHeight; const w = c.scrollbarWidth; if ((sw > 1 || sh > 1) && w !== 'none') out.push((e.id ? '#' + e.id : '.' + String(e.className).split(' ')[0]) + ' ' + sw + 'x' + sh); });
  return out.slice(0, 20); }"""

JS_CLIP = """() => { const out = [];
  document.querySelectorAll('.row2, .row3, .kv, .modal-body, .sec-b, .card, .seg, table, form').forEach(e => { if (e.offsetParent === null) return; const c = getComputedStyle(e);
    if (/(auto|scroll)/.test(c.overflowX)) return; if (e.scrollWidth > e.clientWidth + 1 && e.tagName !== 'TABLE') out.push((e.id ? '#' + e.id : '.' + String(e.className).split(' ')[0]) + ' ' + e.scrollWidth + '>' + e.clientWidth); });
  document.querySelectorAll('.modal *').forEach(e => { if (e.offsetParent === null) return; const r = e.getBoundingClientRect(); if (r.width > 2 && r.left < -1) out.push('cat-trai ' + (e.className || e.tagName)); });
  return out.slice(0, 12); }"""


JS_OVERLAP = """() => { const out = [], seen = new Set();
  const vis = e => { const r = e.getBoundingClientRect(), c = getComputedStyle(e); return r.width > 3 && r.height > 3 && c.visibility !== 'hidden' && c.display !== 'none' && c.position !== 'absolute' && c.position !== 'fixed' && c.position !== 'sticky' && +c.opacity > 0.05; };
  document.querySelectorAll('body *').forEach(p => { if (p.offsetParent === null || p.closest('[data-aipro-skip],[data-overlap-ok],svg,.toast,#toasts')) return;
    const cs = getComputedStyle(p); if (!/flex|grid/.test(cs.display)) return;
    const kids = [...p.children].filter(vis); if (kids.length < 2 || kids.length > 40) return; const R = kids.map(k => k.getBoundingClientRect());
    for (let i = 0; i < R.length; i++) for (let j = i + 1; j < R.length; j++) { const a = R[i], b = R[j], w = Math.min(a.right, b.right) - Math.max(a.left, b.left), h = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
      if (w > 4 && h > 4) { const id = (p.id ? '#' + p.id : '.' + String(p.className).split(' ')[0] || p.tagName) + '>' + (kids[i].className || kids[i].tagName).toString().split(' ')[0] + '+' + (kids[j].className || kids[j].tagName).toString().split(' ')[0]; if (!seen.has(id)) { seen.add(id); out.push(id + ' ' + Math.round(w) + 'x' + Math.round(h)); } } } });
  return out.slice(0, 8); }"""

JS_TAP = """(min) => { const out = [], seen = new Set(); const iw = innerWidth, ih = innerHeight;
  document.querySelectorAll('button, a[href], [onclick], .btn, .icon-btn, input:not([type=hidden]), select').forEach(e => { if (e.offsetParent === null || e.closest('[data-aipro-skip],[data-tap-ok]')) return; const r = e.getBoundingClientRect(), c = getComputedStyle(e);
    if (r.width < 4 || r.height < 4 || c.visibility === 'hidden' || +c.opacity < 0.05 || r.bottom < 0 || r.top > ih * 3 || r.right <= 1 || r.left >= iw - 1) return;
    let h = r.height; if (e.matches('input,select') && e.parentElement) h = Math.max(h, e.parentElement.getBoundingClientRect().height);
    if (e.matches('[onclick]') && !e.matches('button,a,.btn,.icon-btn,[role=button],[role=link]') && e.querySelector('button,a,.btn')) return;
    const hx = getComputedStyle(e, '::before'), ex = hx.content !== 'none' && hx.position === 'absolute' && parseFloat(hx.top) < 0 ? -2 * parseFloat(hx.top) : 0; // vùng chạm nới bằng ::before
    if (Math.min(r.width, h) + ex < min) { const k = e.tagName + '.' + String(e.className).split(' ').slice(0, 2).join('.') + ' ' + Math.round(r.width) + 'x' + Math.round(h) + ' "' + (e.textContent || e.getAttribute('aria-label') || '').trim().slice(0, 14) + '"'; if (!seen.has(k)) { seen.add(k); out.push(k); } } });
  return out.slice(0, 8); }"""

JS_CARDS = """() => { if (innerWidth > 900) return []; const out = [];
  document.querySelectorAll('#view-admin table').forEach(t => { if (t.offsetParent === null || t.classList.contains('acct')) return; if (t.classList.contains('bz-tb')) { const w = t.closest('.bz-tw'); if (w && w.scrollWidth - w.clientWidth > 1 && !t.closest('.ck')) out.push('bz-tb cuon ngang'); return; } /* bảng gọn: ẩn cột phụ thay vì thành thẻ (D-159) */ const tr = t.querySelector('tbody tr:not(:has(td.empty))'); if (!tr) return; const w = t.closest('.tbl-wrap') || t.parentElement;
    const d = getComputedStyle(tr).display; if (d !== 'grid' && d !== 'block') out.push((t.querySelector('tbody').id || 'bang') + ' chua thanh the'); else if (w.scrollWidth - w.clientWidth > 1) out.push((t.querySelector('tbody').id || 'bang') + ' cuon ngang ' + (w.scrollWidth - w.clientWidth)); });
  return out.slice(0, 6); }"""

JS_BTNCLIP = """() => { const out = []; document.querySelectorAll('.btn, button, .chip, .badge, .pill, th, .tag, .c-dd-btn').forEach(e => { if (e.offsetParent === null) return; const c = getComputedStyle(e); if (c.overflow === 'visible' || c.textOverflow === 'ellipsis') return;
    if (e.scrollWidth > e.clientWidth + 1 && e.clientWidth > 0) out.push((e.className || e.tagName).toString().split(' ')[0] + ' ' + e.scrollWidth + '>' + e.clientWidth + ' "' + (e.textContent || '').trim().slice(0, 18) + '"'); });
  return out.slice(0, 8); }"""

JS_BIGBOX = """() => { const out = []; document.querySelectorAll('button, img, .icon-btn, .btn').forEach(e => { if (e.offsetParent === null || e.closest('.modal,#lightbox,.lb,.sp-lb,#gFaq,[data-big-ok]')) return; const r = e.getBoundingClientRect();
    if ((r.height > innerHeight * 0.5 || r.width > innerWidth * 1.05) && r.width > 8) out.push((e.id ? '#' + e.id : '.' + String(e.className).split(' ')[0] || e.tagName) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)); }); return out.slice(0, 6); }"""

JS_OVERFLOW = "() => ({sw: document.documentElement.scrollWidth, iw: innerWidth})"

JS_CLICKABLES = """() => { const vis = e => { const r = e.getBoundingClientRect(); return r.width > 4 && r.height > 4 && e.offsetParent !== null; };
  const L = [], seen = new Set();
  document.querySelectorAll('button, a[href], [onclick], .btn, .icon-btn, .tb-ic, .seg button').forEach((e, i) => { if (!vis(e)) return;
    const k = e.tagName + '.' + String(e.className).split(' ').slice(0, 2).join('.'); if (seen.has(k)) return; seen.add(k); e.setAttribute('data-aipro-i', i); L.push({ i, k }); });
  return L.slice(0, 60); }"""

JS_STYLE = "(i) => { const e = document.querySelector('[data-aipro-i=\"' + i + '\"]'); if (!e) return null; const c = getComputedStyle(e); return { color: c.color, bg: c.backgroundColor, bd: c.borderTopColor + '|' + c.borderLeftColor, bw: c.borderTopWidth, ol: c.outlineStyle + ' ' + c.outlineWidth + ' ' + c.outlineColor, sh: c.boxShadow, primary: /primary/.test(e.className) }; }"

def run_steps(pg, steps):
    for s in steps or []:
        try: _step(pg, s)
        except Exception as e: print('WARN buoc loi', str(s)[:80], str(e).split(chr(10))[0][:140])

def _step(pg, s):
    if True:
        if 'eval' in s: pg.evaluate(s['eval'])
        elif 'click' in s: pg.click(s['click'])
        elif 'fill' in s: pg.fill(s['fill'][0], s['fill'][1])
        elif 'goto' in s: pg.goto(s['goto'])
        elif 'wait' in s: pg.wait_for_timeout(s['wait'])

def parse_rgb(c):
    if c and c.startswith('color('):
        m = [float(x) for x in re.findall(r'[\d.]+', c)]
        return [x * 255 for x in m[:3]] + [m[3] if len(m) > 3 else 1.0] if len(m) >= 3 else None
    m = re.findall(r'[\d.]+', c or ''); return [float(x) for x in m[:3]] + [float(m[3]) if len(m) > 3 else 1.0] if len(m) >= 3 else None

def is_dark(rgb): return rgb and rgb[3] > 0.5 and max(rgb[:3]) < 40
def is_red(rgb): return rgb and rgb[3] > 0.5 and rgb[0] > 200 and rgb[1] < 110 and rgb[2] < 110

def main():
    a = sys.argv[1:]; conf = a[a.index('--config') + 1] if '--config' in a else 'ai/kit/sweep.json'
    only = a[a.index('--only') + 1] if '--only' in a else None; as_json = '--json' in a
    cfg = json.load(open(conf, encoding='utf-8')); res = []; fails = 0
    def add(vp, page, check, ok, detail=''):
        nonlocal fails; res.append({'viewport': vp, 'page': page, 'check': check, 'ok': ok, 'detail': detail}); fails += (not ok)
    with sync_playwright() as p:
        b = p.chromium.launch(); state = None
        if cfg.get('login'):
            rq = p.request.new_context(base_url=cfg['base_url']); r = rq.post('/api/auth/login', data=cfg['login'])
            if not r.ok: print('WARN dang nhap that bai', r.status); 
            state = rq.storage_state()
        for vp, (w, h) in cfg.get('viewports', {'pc': [1280, 800], 'mobile': [390, 844]}).items():
            ctx = b.new_context(storage_state=state, viewport={'width': w, 'height': h}, has_touch=vp.startswith(('mobile', 'tablet')), is_mobile=vp.startswith(('mobile', 'tablet'))); pg = ctx.new_page()
            errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            pg.goto(cfg['base_url']); pg.wait_for_timeout(cfg.get('boot_wait', 2500))
            cdp = ctx.new_cdp_session(pg)
            for page in list(cfg.get('guest_pages', [])) + [{'name': '__login__', 'steps': cfg.get('setup') or []}] + cfg.get('pages', [{'name': 'home', 'steps': []}]):
                if page['name'] == '__login__':
                    run_steps(pg, page['steps']); continue
                run_steps(pg, page.get('steps')); pg.wait_for_timeout(300); n = page['name']
                if not only or only == 'heights':
                    bad = pg.evaluate(JS_HEIGHTS); add(vp, n, 'heights', not bad, json.dumps(bad[:4], ensure_ascii=False))
                if not only or only == 'layout':
                    bad = pg.evaluate(JS_LAYOUT); add(vp, n, 'toolbar-layout', not bad, '; '.join(bad))
                if not only or only == 'scrollbar':
                    bad = pg.evaluate(JS_SCROLL); add(vp, n, 'scrollbar', not bad, ', '.join(bad))
                if not only or only == 'clip':
                    bad = pg.evaluate(JS_CLIP); add(vp, n, 'clip(tran/cat chu)', not bad, ', '.join(bad))
                if not only or only == 'overflow':
                    o = pg.evaluate(JS_OVERFLOW); add(vp, n, 'overflow-x', o['sw'] <= o['iw'] + 1, f"{o['sw']}>{o['iw']}")
                if not only or only == 'overlap':
                    bad = pg.evaluate(JS_OVERLAP); add(vp, n, 'sibling-overlap', not bad, '; '.join(bad))
                if not only or only == 'bigbox':
                    bad = pg.evaluate(JS_BIGBOX); add(vp, n, 'no-giant-button-or-image', not bad, '; '.join(bad))
                if not only or only == 'btnclip':
                    bad = pg.evaluate(JS_BTNCLIP); add(vp, n, 'btn-text-clip', not bad, '; '.join(bad))
                if (not only or only == 'tap') and vp.startswith(('mobile', 'tablet')):
                    bad = pg.evaluate(JS_TAP, cfg.get('tap_min', 36)); add(vp, n, f"tap>={cfg.get('tap_min', 36)}px", not bad, '; '.join(bad))
                if not only or only == 'cards':
                    bad = pg.evaluate(JS_CARDS); add(vp, n, 'admin-bang-thanh-the', not bad, '; '.join(bad))
                if not only or only == 'states':
                    pg.evaluate("()=>{const s=document.createElement('style');s.id='aipro-nt';s.textContent='*,*::before,*::after{transition:none!important}';document.head.appendChild(s)}")
                    cl = pg.evaluate(JS_CLICKABLES); bad = []; doc = cdp.send('DOM.getDocument', {'depth': 0})
                    for it in cl:
                        for st in ('hover', 'active', 'focus'):
                            try:
                                node = cdp.send('DOM.querySelector', {'nodeId': doc['root']['nodeId'], 'selector': f'[data-aipro-i="{it["i"]}"]'})['nodeId']
                                if not node: continue
                                cdp.send('DOM.enable'); cdp.send('CSS.enable'); cdp.send('CSS.forcePseudoState', {'nodeId': node, 'forcedPseudoClasses': [st]})
                                s = pg.evaluate(JS_STYLE, it['i']); cdp.send('CSS.forcePseudoState', {'nodeId': node, 'forcedPseudoClasses': []})
                            except Exception: continue
                            if not s: continue
                            bd = [parse_rgb(x) for x in s['bd'].split('|')]
                            if any(is_dark(x) or is_red(x) for x in bd if x) and float(s['bw'][:-2] or 0) > 0 and not s['primary']: bad.append(f"{it['k']}:{st} vien den/do {s['bd']}")
                            if st == 'focus' and 'none' not in s['ol'].split()[0] and s['ol'].split()[0] != 'none': bad.append(f"{it['k']}:{st} outline {s['ol']}")
                            if s['primary'] and not (parse_rgb(s['color']) and min(parse_rgb(s['color'])[:3]) > 240): bad.append(f"{it['k']}:{st} nut chinh chu {s['color']}")
                    pg.evaluate("()=>{const s=document.getElementById('aipro-nt');if(s)s.remove()}")
                    add(vp, n, 'states(hover/active/focus)', not bad, '; '.join(sorted(set(bad))[:8]))
            for m in cfg.get('modals', []):
                if only and only != 'modals': continue
                try:
                    pg.evaluate(m['open']); pg.wait_for_timeout(600)
                    r = pg.evaluate("(s)=>{const e=[...document.querySelectorAll(s)].find(x=>x.offsetParent!==null||getComputedStyle(x).position==='fixed');if(!e)return null;const b=e.getBoundingClientRect();return {cx:b.left+b.width/2,cy:b.top+b.height/2,w:b.width,h:b.height,iw:innerWidth,ih:innerHeight,focus:document.activeElement&&document.activeElement.tagName}}", m['selector'])
                    if not r: add(vp, m['name'], 'modal', False, 'khong thay popup'); continue
                    dx = abs(r['cx'] - r['iw'] / 2); dy = abs(r['cy'] - r['ih'] / 2)
                    add(vp, m['name'], 'modal-center', pg.evaluate("!!document.querySelector('.pg.open')") or dx < 4 and dy < r['ih'] * 0.12 + 4, f"lech x={dx:.0f} y={dy:.0f}")
                    add(vp, m['name'], 'modal-fit', r['w'] <= r['iw'] and r['h'] <= r['ih'], f"{r['w']:.0f}x{r['h']:.0f} trong {r['iw']}x{r['ih']}")
                    bad = pg.evaluate(JS_CLIP); add(vp, m['name'], 'clip(tran/cat chu)', not bad, ', '.join(bad))
                    pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
                except Exception as e: add(vp, m['name'], 'modal', False, str(e)[:120])
            for m in cfg.get('popovers', []):
                if only and only != 'popovers': continue
                vis = "(s)=>{const e=document.querySelector(s);if(!e)return false;const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.display!=='none'&&c.visibility!=='hidden'&&+c.opacity>0.05&&r.width>4&&r.height>4}"
                try:
                    run_steps(pg, m.get('before')); pg.evaluate(m['open']) if m.get('open') else pg.click(m['trigger']); pg.wait_for_timeout(450)
                    add(vp, m['name'], 'popover-opens', pg.evaluate(vis, m['selector']))
                    if m.get('ref') and m.get('trigger'):
                        hs = pg.evaluate("([a,b])=>{const f=q=>[...document.querySelectorAll(q)].find(e=>e.offsetParent!==null);return [f(a).getBoundingClientRect().height,f(b).getBoundingClientRect().height]}", [m['trigger'], m['ref']])
                        add(vp, m['name'], 'popover-trigger-height', abs(hs[0] - hs[1]) < 1.01, f'{hs[0]} vs {hs[1]}')
                    if m.get('trigger') and '.cbx' in m['selector']:  # danh sách chọn: thẳng mép trái ô bấm, ô rộng thì rộng bằng ô, nền đặc, lề trong đều hai bên
                        g = pg.evaluate("([t,s])=>{const b=[...document.querySelectorAll(t)].find(e=>e.offsetParent!==null).getBoundingClientRect(),e=document.querySelector(s),r=e.getBoundingClientRect(),i=e.querySelector('.cp-mi').getBoundingClientRect(),a=(getComputedStyle(e).backgroundColor.match(/[\\d.]+/g)||[]);return {l:Math.min(Math.abs(r.left-b.left),Math.abs(r.right-b.right)),w:b.width>=180?Math.abs(r.width-b.width):0,pad:Math.abs((i.left-r.left)-(r.right-i.right)),alpha:a.length>3&&!/color/.test(getComputedStyle(e).backgroundColor)?+a[3]:1}}", [m['trigger'], m['selector']])
                        add(vp, m['name'], 'popover-khop-o-bam', g['l'] < 1.01 and g['w'] < 1.01 and g['pad'] < 1.01 and g['alpha'] == 1, json.dumps(g))
                    pg.mouse.click(3, 3); pg.wait_for_timeout(500)
                    add(vp, m['name'], 'popover-closes-on-outside-click', not pg.evaluate(vis, m['selector']))
                    pg.evaluate(m['open']) if m.get('open') else pg.click(m['trigger']); pg.wait_for_timeout(450); pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
                    add(vp, m['name'], 'popover-closes-on-esc', not pg.evaluate(vis, m['selector']))
                except Exception as e: add(vp, m['name'], 'popover', False, str(e)[:120])
            for t in cfg.get('timing', []):
                if only and only != 'timing': continue
                try:
                    run_steps(pg, t.get('before')); pg.wait_for_timeout(400)
                    ms = pg.evaluate("(s)=>new Promise(r=>{const e=document.querySelector(s);const t=performance.now();e.click();requestAnimationFrame(()=>requestAnimationFrame(()=>r(performance.now()-t)))})", t['click'])
                    add(vp, t['name'], f"timing<={t['budget_ms']}ms", ms <= t['budget_ms'], f'{ms:.0f}ms'); pg.wait_for_timeout(500)
                except Exception as e: add(vp, t['name'], 'timing', False, str(e)[:120])
            add(vp, '*', 'js-errors', not errs, '; '.join(errs[:3])); ctx.close()
        b.close()
    if as_json: print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for r in res: print(('OK   ' if r['ok'] else 'FAIL ') + f"[{r['viewport']}] {r['page']:18} {r['check']:28} {r['detail']}")
        print(f"\n{len(res) - fails}/{len(res)} dat, {fails} loi")
    sys.exit(1 if fails else 0)

if __name__ == '__main__': main()
