'use strict';
(function () {
  window.dts = t => { const d = new Date(t), p = n => String(n).padStart(2, "0"); return p(d.getHours()) + ":" + p(d.getMinutes()) + ":" + p(d.getSeconds()) + " " + p(d.getDate()) + "/" + p(d.getMonth() + 1); };
  window.kit = {
    close(fn, cls) { return `<button class="icon-btn kit-close ${cls || ''}" onclick="${fn}" aria-label="Đóng" data-tip="Đóng">${ic('x', 16)}</button>`; },
    actions(cancelFn, saveFn, o) { o = o || {}; return `<button type="button" class="btn btn-ghost btn-sm no" onclick="${cancelFn}">${o.cancel || 'Hủy'}</button><button type="button" class="btn btn-primary btn-sm" style="width:auto" onclick="${saveFn}">${ic('check', 13)}${o.save || 'Lưu'}</button>`; },
    del(fn, label, style) { label = label || 'Xóa'; return `<button type="button" class="btn-txt bt-del" onclick="${fn}" aria-label="${label}"${style ? ` style="${style}"` : ''}>${ic('trash-2', 13)}<span>${label}</span></button>`; }
  };
  const RANGES = [['', 'Mọi lúc'], ['today', 'Hôm nay'], ['7', '7 ngày'], ['30', '30 ngày']];
  kit.ranges = RANGES;
  kit.inRange = (ts, rg) => !rg || ((+ts || 0) >= rg.from && (+ts || 0) <= rg.to);

  const DAY = 864e5, sod = t => { const d = new Date(t); d.setHours(0, 0, 0, 0); return d.getTime(); }, dm = t => { const d = new Date(t); return String(d.getDate()).padStart(2, '0') + '/' + String(d.getMonth() + 1).padStart(2, '0'); };
  const PRE = [['all', 'Mọi lúc'], ['today', 'Hôm nay'], ['yesterday', 'Hôm qua'], ['7d', '7 ngày'], ['30d', '30 ngày'], ['month', 'Tháng này']], ALL = 'Mọi lúc';
  const D = kit._d = {};
  function span(k, a, b) {
    const now = Date.now(), t = sod(now), n = new Date(now);
    return ({ all: null, today: { from: t, to: now }, yesterday: { from: t - DAY, to: t - 1 }, '7d': { from: t - 6 * DAY, to: now }, '30d': { from: t - 29 * DAY, to: now },
      month: { from: new Date(n.getFullYear(), n.getMonth(), 1).getTime(), to: now }, lmonth: { from: new Date(n.getFullYear(), n.getMonth() - 1, 1).getTime(), to: new Date(n.getFullYear(), n.getMonth(), 1).getTime() - 1 },
      custom: { from: a, to: Math.min(b + DAY - 1, now) } })[k];
  }
  kit.drp = (id, cb) => { D[id] = { key: 'all', rg: null, y: new Date().getFullYear(), m: new Date().getMonth(), a: null, cb }; return `<div class="drp-wrap kd" id="${id}"><button type="button" class="drp-btn" onclick="kit.drpT('${id}',event)">${ic('calendar', 14)}<span class="kd-l">Mọi lúc</span>${ic('chevD', 13)}</button></div>`; };
  kit.drpInit = (id, cb) => { if (D[id]) D[id].cb = cb; };
  kit.drpVal = id => (D[id] || {}).rg || null;
  function pop(id) { let p = document.getElementById(id + 'Pop'); if (!p) { p = document.createElement('div'); p.id = id + 'Pop'; p.className = 'drp-pop kd-pop'; document.body.appendChild(p); } return p; }
  function draw(id) {
    const d = D[id], p = pop(id), first = new Date(d.y, d.m, 1), off = (first.getDay() + 6) % 7, nd = new Date(d.y, d.m + 1, 0).getDate(), now = Date.now(), tod = sod(now);
    const sa = d.a != null ? d.a : d.rg ? sod(d.rg.from) : null, sb = d.a != null ? null : d.rg ? sod(d.rg.to) : null; let days = '';
    for (let i = 0; i < off; i++) days += '<div></div>';
    for (let k = 1; k <= nd; k++) { const t = new Date(d.y, d.m, k).getTime(), fut = t > now, sel = t === sa || t === sb, inr = sa != null && sb != null && t > sa && t < sb; days += `<div class="cal-day ${fut ? 'off' : ''} ${t === tod ? 'today' : ''} ${sel ? 'sel' : ''} ${inr ? 'inr' : ''}" onclick="kit.drpDay('${id}',${t})">${k}</div>`; }
    p.innerHTML = `<div class="drp-presets"><div>${PRE.map(([k, l]) => `<button type="button" class="${d.key === k ? 'active' : ''}" onclick="kit.drpSet('${id}','${k}')">${l}</button>`).join('')}</div><button type="button" style="color:var(--red)" onclick="kit.drpSet('${id}','all')">Đặt lại</button></div>
      <div class="drp-cal"><div class="cal-head"><button type="button" class="icon-btn" onclick="kit.drpNav('${id}',-1)" aria-label="Tháng trước">${ic('chevL', 14)}</button><strong style="font-size:13px">Tháng ${d.m + 1}, ${d.y}</strong><button type="button" class="icon-btn" onclick="kit.drpNav('${id}',1)" aria-label="Tháng sau">${ic('chevR', 14)}</button></div>
      <div class="cal-grid" style="color:var(--muted);font-weight:500"><span>T2</span><span>T3</span><span>T4</span><span>T5</span><span>T6</span><span>T7</span><span>CN</span></div><div class="cal-grid tnum">${days}</div></div>`;
  }
  function place(id) {
    const p = pop(id), b = document.querySelector('#' + id + ' .drp-btn'); if (!b) return; const r = b.getBoundingClientRect(), w = p.offsetWidth, h = p.offsetHeight;
    const left = Math.max(8, Math.min(r.right - w, innerWidth - w - 8)), up = r.bottom + 6 + h > innerHeight - 8 && r.top - 6 - h > 8;
    p.style.left = left + 'px'; p.style.top = (up ? r.top - 6 - h : Math.max(8, Math.min(r.bottom + 6, innerHeight - h - 8))) + 'px';
  }
  function close() { document.querySelectorAll('.kd-pop.open').forEach(p => p.classList.remove('open')); }
  kit.drpT = (id, e) => { e.stopPropagation(); const p = pop(id), was = p.classList.contains('open'); close(); if (was) return; if (window.ddCloseAll) ddCloseAll(); draw(id); p.classList.add('open'); place(id); };
  kit.drpNav = (id, n) => { const d = D[id]; d.m += n; if (d.m < 0) { d.m = 11; d.y--; } if (d.m > 11) { d.m = 0; d.y++; } draw(id); place(id); };
  kit.drpSet = (id, k, a, b) => {
    const d = D[id]; d.key = k; d.rg = span(k, a, b); d.a = null; const l = document.querySelector('#' + id + ' .kd-l');
    if (l) l.textContent = k === 'custom' ? (a === b ? dm(a) + '/' + new Date(a).getFullYear() : dm(a) + ' – ' + dm(b)) : (PRE.find(x => x[0] === k) || ['', ALL])[1];
    document.querySelector('#' + id + ' .drp-btn').classList.toggle('on', k !== 'all'); close(); d.cb && d.cb();
  };
  kit.drpDay = (id, t) => { const d = D[id]; if (t > Date.now()) return; if (d.a == null) { d.a = t; draw(id); return; } const a = Math.min(d.a, t), b = Math.max(d.a, t); kit.drpSet(id, 'custom', a, b); };
  document.addEventListener('click', e => { if (!e.target.closest('.kd-pop, .kd')) close(); }, true);
  document.addEventListener('keydown', e => { if (e.key === 'Escape') close(); });
  addEventListener('resize', close);
  kit.line = (p, up, W, H) => {
    if (!p || p.length < 2 || !p.some(Boolean)) return ''; W = W || 88; H = H || 30; const n = p.length, mn = Math.min(0, ...p), mx = Math.max(mn + 1, ...p), X = i => 1 + i * (W - 5) / (n - 1), Y = q => 3 + (H - 7) * (1 - (q - mn) / (mx - mn)), s = p.map((q, i) => X(i).toFixed(1) + ' ' + Y(q).toFixed(1)).join('L');
    return `<span class="bz-sp ${up == null ? '' : up ? 'up' : 'dn'}"><svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true"><path class="f" d="M${s}L${X(n - 1)} ${H - 1}L1 ${H - 1}Z"/><path class="l" d="M${s}"/></svg></span>`;
  };
  kit.tile = (ico, lbl, val, d, sub, clk, tone, line) => `<${clk ? `button type="button" onclick="${clk}"` : 'div'} class="kpi ${clk ? 'click ' : ''}${tone ? 't-' + tone : ''}"><span class="kpi-l">${ic(ico, 16)}${lbl}</span><span class="kpi-v tnum">${val}</span><span class="kpi-sub tnum">${d || ''}${sub ? `<span>${sub}</span>` : ''}</span>${line ? kit.line(line, null, 96, 36) : ''}</${clk ? 'button' : 'div'}>`;
  kit.empty = (icon, text, cls, style) => `<div class="empty${cls ? ' ' + cls : ''}"${style ? ` style="${style}"` : ''}><span class="ei">${ic(icon, 18)}</span>${text}</div>`;
  kit.skel = (cols, rows) => { const W = [[44, 70, 56, 62, 38, 50, 66], [58, 48, 72, 40, 64, 52, 36], [38, 62, 46, 68, 50, 60, 44]]; return Array.from({ length: rows || 5 }, (_, i) => `<tr class="sk-r">${Array.from({ length: cols }, (_, j) => `<td><i class="skl" style="width:${W[i % 3][j % 7]}%"></i></td>`).join('')}</tr>`).join(''); };
  kit.tbar = id => `<div class="tfilter" id="${id}"><div class="tf-s"><span class="tf-i">${ic('search', 14)}</span><input class="inp-mini" type="text" placeholder="Tìm" aria-label="Tìm" oninput="kit._ch('${id}')"></div><div class="c-dd" id="${id}St"></div>${kit.drp(id + 'Rg', () => kit._ch(id))}<span class="tnum muted tf-c"></span></div>`;
  kit.tbarInit = (id, ph, statuses, onChange) => {
    const root = document.getElementById(id); if (!root) return; root.querySelector('input').placeholder = ph; root._cb = onChange;
    ddInit(id + 'St', statuses.map(([value, label]) => ({ value, label })), '', onChange); kit.drpInit(id + 'Rg', onChange);
  };
  kit._ch = id => { const r = document.getElementById(id); r && r._cb && r._cb(); };
  kit.tstate = id => { const r = document.getElementById(id); return r ? { q: r.querySelector('input').value.trim().toLowerCase(), st: ddVal(id + 'St'), rg: kit.drpVal(id + 'Rg') } : { q: '', st: '', rg: '' }; };
  kit.tcount = (id, n, unit) => { const r = document.getElementById(id); if (r) r.querySelector('.tf-c').textContent = n + ' ' + unit; };
})();

(function () {
  const P = n => String(n).padStart(2, '0'); let cur = null;
  const parse = v => { const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(v || ''); return m ? { y: +m[1], mo: +m[2] - 1, d: +m[3], h: +m[4], mi: +m[5] } : null; };
  const lbl = v => { const o = parse(v); return o ? `${P(o.d)}/${P(o.mo + 1)}/${o.y} ${P(o.h)}:${P(o.mi)}` : 'Chọn ngày giờ'; };
  const pop = () => { let p = document.getElementById('dtpPop'); if (!p) { p = document.createElement('div'); p.id = 'dtpPop'; p.className = 'drp-pop kd-pop dtp-pop'; document.body.appendChild(p); p.addEventListener('click', e => e.stopPropagation()); } return p; };
  kit.dtp = (k, v) => `<div class="dtp" data-dtp="${k}"><input type="hidden" data-k="${k}" data-t="s" value="${v || ''}"><button type="button" class="drp-btn" onclick="kit.dtpT(this,event)">${ic('calendar', 14)}<span class="kd-l">${lbl(v)}</span>${ic('chevD', 13)}</button></div>`;
  function draw() {
    const p = pop(), s = cur.s, first = new Date(s.y, s.m, 1), off = (first.getDay() + 6) % 7, nd = new Date(s.y, s.m + 1, 0).getDate(), t = new Date();
    let days = ''; for (let i = 0; i < off; i++) days += '<div></div>';
    for (let d = 1; d <= nd; d++) days += `<div class="cal-day ${s.y === t.getFullYear() && s.m === t.getMonth() && d === t.getDate() ? 'today' : ''} ${cur.v && cur.v.y === s.y && cur.v.mo === s.m && cur.v.d === d ? 'sel' : ''}" onclick="kit.dtpDay(${d})">${d}</div>`;
    const hv = cur.v ? cur.v.h : 0, mv = cur.v ? cur.v.mi : 0;
    const col = (n, step, val, fn) => `<div class="dtp-col">${Array.from({ length: Math.ceil(n / step) }, (_, i) => i * step).map(x => `<button type="button" class="${x === val ? 'on' : ''}" onclick="kit.dtp${fn}(${x})">${P(x)}</button>`).join('')}</div>`;
    p.innerHTML = `<div class="dtp-body"><div class="drp-cal"><div class="cal-head"><button type="button" class="icon-btn" onclick="kit.dtpNav(-1)" aria-label="Tháng trước">${ic('chevL', 14)}</button><strong style="font-size:13px">Tháng ${s.m + 1}, ${s.y}</strong><button type="button" class="icon-btn" onclick="kit.dtpNav(1)" aria-label="Tháng sau">${ic('chevR', 14)}</button></div>
      <div class="cal-grid" style="color:var(--muted);font-weight:500"><span>T2</span><span>T3</span><span>T4</span><span>T5</span><span>T6</span><span>T7</span><span>CN</span></div><div class="cal-grid tnum">${days}</div></div>
      <div class="dtp-time">${col(24, 1, hv, 'H')}${col(60, 5, mv - mv % 5, 'M')}</div></div>
      <div class="dtp-foot"><button type="button" class="btn btn-ghost btn-sm" onclick="kit.dtpClear()">Xóa</button><button type="button" class="btn btn-primary btn-sm" onclick="kit.dtpDone()">Xong</button></div>`;
    const b = cur.btn.getBoundingClientRect(), w = p.offsetWidth, h = p.offsetHeight, up = b.bottom + 6 + h > innerHeight - 8 && b.top - 6 - h > 8;
    p.style.left = Math.max(8, Math.min(b.left, innerWidth - w - 8)) + 'px'; p.style.top = (up ? b.top - 6 - h : Math.max(8, Math.min(b.bottom + 6, innerHeight - h - 8))) + 'px';
    const on = p.querySelectorAll('.dtp-col .on'); on.forEach(e => { const c = e.parentElement; c.scrollTop = e.offsetTop - c.clientHeight / 2 + e.offsetHeight / 2; });
  }
  function commit() {
    const v = cur.v, str = v ? `${v.y}-${P(v.mo + 1)}-${P(v.d)}T${P(v.h)}:${P(v.mi)}` : ''; const inp = cur.box.querySelector('input'); inp.value = str;
    cur.btn.querySelector('.kd-l').textContent = lbl(str); inp.dispatchEvent(new Event('input', { bubbles: true }));
  }
  kit.dtpT = (btn, e) => {
    e.stopPropagation(); const p = pop(), box = btn.closest('.dtp'); if (p.classList.contains('open') && cur && cur.box === box) { p.classList.remove('open'); return; }
    document.querySelectorAll('.kd-pop.open').forEach(x => x.classList.remove('open')); if (window.ddCloseAll) ddCloseAll();
    const v = parse(box.querySelector('input').value), n = new Date(); cur = { box, btn, v, s: { y: v ? v.y : n.getFullYear(), m: v ? v.mo : n.getMonth() } };
    p.classList.add('open'); draw();
  };
  kit.dtpNav = n => { cur.s.m += n; if (cur.s.m < 0) { cur.s.m = 11; cur.s.y--; } if (cur.s.m > 11) { cur.s.m = 0; cur.s.y++; } draw(); };
  kit.dtpDay = d => { const o = cur.v || { h: 23, mi: 59 }; cur.v = { y: cur.s.y, mo: cur.s.m, d, h: o.h, mi: o.mi }; commit(); draw(); };
  kit.dtpH = h => { const o = cur.v || (() => { const n = new Date(); return { y: n.getFullYear(), mo: n.getMonth(), d: n.getDate(), h: 0, mi: 0 }; })(); cur.v = { ...o, h }; commit(); draw(); };
  kit.dtpM = m => { const o = cur.v || (() => { const n = new Date(); return { y: n.getFullYear(), mo: n.getMonth(), d: n.getDate(), h: 0, mi: 0 }; })(); cur.v = { ...o, mi: m }; commit(); draw(); };
  kit.dtpClear = () => { cur.v = null; commit(); pop().classList.remove('open'); };
  kit.dtpDone = () => pop().classList.remove('open');
  document.addEventListener('click', () => { const p = document.getElementById('dtpPop'); if (p) p.classList.remove('open'); });
})();

(function () {
  let q = 0;
  function mark() {
    q = 0;
    document.querySelectorAll('#view-admin .tbl-wrap table').forEach(t => {
      const ths = [...t.querySelectorAll('thead th')]; ths.forEach(h => { if (h.querySelector('.cb')) h.dataset.tapOk = '1'; });
      t.querySelectorAll('tbody tr:not([data-c])').forEach(tr => {
        if (tr.querySelector('td[colspan], td.empty')) return;
        tr.dataset.c = '1'; const kids = [...tr.children], code = kids.findIndex((x, i) => /^Mã /.test(ths[i] ? ths[i].textContent.trim() : '')); let title = false;
        [...tr.children].forEach((td, i) => {
          const th = ths[i], l = td.dataset.l != null ? td.dataset.l : (th ? viText(th).trim() : '');
          if (td.dataset.l == null) td.dataset.l = l;
          if (td.classList.contains('chk') || td.querySelector('.switch, .cb')) td.dataset.tapOk = '1';
          if (td.classList.contains('chk')) return;
          const sub = td.classList.contains('srcs');
          if (sub) { td.dataset.l = ''; td.dataset.f = '1'; }
          else if (!l && td.querySelector('button, a, .switch')) { td.dataset.a = '1'; if (!td.textContent.trim() && td.querySelectorAll('button').length === 1) td.dataset.k = '1'; }
          else if (!title && l && (code < 0 || i === code)) { td.dataset.t = '1'; title = true; }
        });
      });
    });
  }
  function names() { document.querySelectorAll('input:not([aria-label]):not([type=hidden]), textarea:not([aria-label])').forEach(i => { if (i.labels && i.labels.length) return; const g = i.closest('.fg, .ed-f'), l = g && g.querySelector('label'), t = (l && l.textContent.trim()) || i.placeholder; if (t) i.setAttribute('aria-label', t); }); }
  const go = () => { if (!q) q = requestAnimationFrame(mark); };
  let nt = 0; const nameSoon = () => { if (!nt) nt = setTimeout(() => { nt = 0; names(); }, 250); };
  const start = () => { const v = document.getElementById('view-admin'); if (v) new MutationObserver(go).observe(v, { childList: true, subtree: true }); go(); new MutationObserver(nameSoon).observe(document.body, { childList: true, subtree: true }); nameSoon(); };
  if (document.readyState !== 'loading') start(); else document.addEventListener('DOMContentLoaded', start);
})();

document.addEventListener('click', e => {
  const t = e.target && e.target.closest && e.target.closest('[data-tap-ok]'); if (!t) return;
  const c = t.querySelector('.switch, input.cb'); const lb = e.target.closest('label'); if (c && !c.contains(e.target) && e.target !== c && !(lb && lb.control === c)) c.click();
}, true);
