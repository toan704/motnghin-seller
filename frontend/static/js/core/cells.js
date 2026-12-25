'use strict';
(function () {
  const hash = s => { let h = 7; for (const c of String(s || '')) h = (h * 31 + c.codePointAt(0)) >>> 0; h ^= h >>> 13; h = Math.imul(h, 0x5bd1e995) >>> 0; return (h ^ (h >>> 15)) >>> 0; };
  const BG = ['#ffd9a8', '#b9dcff', '#c9f0cf', '#e2d2ff', '#ffc9d6', '#b8ecea', '#ffe58f', '#d3dcff', '#ffcdb5', '#d8efa6'], TOP = ['#e8590c', '#1c7ed6', '#2b8a3e', '#7048e8', '#d6336c', '#0c8599', '#e67700', '#4263eb', '#c2410c', '#5c940d'];
  const SKIN = ['#ffdfc4', '#f3c6a1', '#e0a878', '#b97a50'], HAIR = ['#2b2118', '#4a2f1d', '#7a4a21', '#1f2937', '#a8642a'];
  const FR = 'M9.6 12.6c-.5-5.1 2.6-7.9 6.4-7.9s6.9 2.8 6.4 7.9c-1.1-2.7-3-4-6.4-4s-5.3 1.3-6.4 4z', memo = new Map();
  function face(seed) {
    let v = memo.get(seed); if (v) return v; const h = hash(seed), i = h % 10, k = (h >>> 5) % 6, s = SKIN[(h >>> 9) % 4], r = HAIR[(h >>> 12) % 5], t = TOP[(i + 3 + (h >>> 16) % 5) % 10];
    const back = k === 1 ? `<path fill="${r}" d="M8.4 23V12.6c0-5 3.3-8.1 7.6-8.1s7.6 3.1 7.6 8.1V23z"/>` : k === 4 ? `<path fill="${r}" d="M8.6 17.6v-5c0-5 3.2-8 7.4-8s7.4 3 7.4 8v5c-2 1.3-12.8 1.3-14.8 0z"/>` : k === 2 ? `<circle cx="16" cy="4.4" r="2.7" fill="${r}"/>` : '';
    const hair = k === 5 ? `<path fill="${t}" d="M9.3 11.3c0-4.4 2.9-6.8 6.7-6.8s6.7 2.4 6.7 6.8z"/><rect x="9" y="10.5" width="16" height="1.7" rx=".85" fill="${t}"/>` : `<path fill="${r}" d="${k === 3 ? 'M9.7 12.9c-1-5.5 2.9-8.4 7-8.2 3.7.2 6.3 2.9 5.7 7.8-2.3-.3-4.7-1.4-6.1-3.3-1.4 2.1-3.9 3.3-6.6 3.7z' : FR}"/>`;
    v = `<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" fill="${BG[i]}"/>${back}<path fill="${t}" d="M3.6 33c0-7.4 5.2-11.4 12.4-11.4S28.4 25.6 28.4 33z"/><rect x="13.6" y="17" width="4.8" height="6.2" rx="2.4" fill="${s}"/><circle cx="16" cy="13.2" r="6.2" fill="${s}"/>${hair}</svg>`;
    if (memo.size > 3000) memo.clear(); memo.set(seed, v); return v;
  }
  window.gav = (pic, z, seed) => { z = z || 16; const st = `style="width:var(--av,${z}px);height:var(--av,${z}px)"`; return pic ? `<img class="sp-pav" src="${esc(pic)}" alt="" ${st} data-s="${esc(seed || pic)}" referrerpolicy="no-referrer" loading="lazy" onerror="gavFb(this,${z})">` : `<span class="sp-gav av-d" ${st}>${face(seed || 'khach')}</span>`; };
  window.gavFb = (el, z) => { el.outerHTML = gav('', z, el.dataset.s); };

  let PM = null, src = null;
  const find = id => { const L = typeof PRODUCTS !== 'undefined' && PRODUCTS.length ? PRODUCTS : typeof SHOP !== 'undefined' ? SHOP : []; if (src !== L) { src = L; PM = new Map(L.map(p => [p.id, p])); } return PM.get(id); };
  kit.plogo = (id, name, z) => {
    z = z || 20; const p = id ? find(id) : null, u = p && (p.img || (/^\/uploads\//.test(p.icon || '') ? p.icon : ''));
    let h = u ? `<img src="${esc(u)}" alt="" width="${z}" height="${z}" loading="lazy">` : ''; if (!h) { const f = window.pfOf ? window.pfOf({ name }) : {}; h = f.icon || f.src || f.d ? window.pfLogo(f, z) : `<span class="pd-0" style="--h:${hash(f.k || name) % 12 * 30}">${ic('package', Math.round(z * .66))}</span>`; }
    return `<span class="pd-l" style="--z:${z}px">${h}</span>`;
  };
  kit.prod = (id, name, qty) => `<span class="pd-c">${kit.plogo(id, name, 20)}<span class="pd-n">${esc(name)}${qty > 1 ? ` <span class="muted tnum xs">×${qty}</span>` : ''}</span></span>`;
  kit.user = (pic, name, full) => `<span class="us-c">${gav(pic, 28, name)}<span class="us-n">${esc(full || name)}${full ? `<small>${esc(name)}</small>` : ''}</span></span>`;
  const VIA = { web: ['globe', 'Web', 'blue'], api: ['plug', 'API', 'violet'], warranty: ['refresh-cw', 'Đổi mới', 'teal'] };
  kit.via = c => { const v = VIA[c] || VIA.web; return `<span class="via k-${v[2]}">${ic(v[0], 14)}<span>${v[1]}</span></span>`; };
  kit.lai = v => `<td class="num tnum" style="color:var(${v < 0 ? '--t-red' : v ? '--t-green' : '--muted'})">${v ? (v < 0 ? '−' : '+') + fmtN(Math.abs(v)) : '—'}</td>`;
  kit.code = c => { const s = String(c || ''), n = s.length > 8 ? 4 : 0; return `<span class="od-c tnum">${n ? `<i>${esc(s.slice(0, -n))}</i>${esc(s.slice(-n))}` : esc(s)}</span>`; };
  const RK = kit.RK = { big: ['gem', 'Kim cương', 'dia'], mid: ['crown', 'Vàng', 'gold'], small: ['medal', 'Bạc', 'silver'], new: ['user-plus', 'Chưa mua', 'grey'] };
  kit.rank = k => { const r = RK[k] || RK.new; return `<span class="rk k-${r[2]}">${ic(r[0], 14)}<span>${r[1]}</span></span>`; };

  kit.patch = (el, html, soft) => {
    if (!el) return []; const t = document.createElement('template'); t.innerHTML = html; const next = [...t.content.children], old = el._kp && el._kp.every(x => x.n.parentNode === el) && el._kp.length === el.childElementCount ? el._kp : null, added = [];
    if (!old) { el.replaceChildren(...next.map(n => { n._s = n.outerHTML; return n; })); el._kp = next.map(n => ({ s: n._s, n })); return next; }
    const by = new Map(), ids = new Map(); old.forEach(x => { by.has(x.s) ? by.get(x.s).push(x) : by.set(x.s, [x]); if (x.n.id) ids.set(x.n.id, x); }); const used = new Set(), out = [];
    const plan = next.map(n => { const s = n.outerHTML, l = by.get(s), x = l && l.shift(); if (x) used.add(x); return { s, n, x }; });
    plan.forEach(p => { if (p.x || !soft || !p.n.id) return; const x = ids.get(p.n.id); if (x && !used.has(x) && soft(x, p.n, p.s)) { used.add(x); x.s = p.s; p.x = x; } });
    old.forEach(x => { if (!used.has(x)) x.n.remove(); });
    let at = el.firstElementChild; plan.forEach(p => { const n = p.x ? p.x.n : p.n; if (n === at) at = at.nextElementSibling; else el.insertBefore(n, at); if (!p.x) added.push(n); out.push({ s: p.s, n }); });
    el._kp = out; return added;
  };
  kit.put = (el, html) => { if (el && el._kh !== html) { el._kh = html; el.innerHTML = html; return true; } return false; };
  kit.more = js => `<span class="am-s" data-more onclick="${js}"></span>`;

  const DY = {}, sod = t => new Date(t).setHours(0, 0, 0, 0), p2 = n => String(n).padStart(2, '0'), lab = t => { const d = new Date(t); return `${p2(d.getDate())}/${p2(d.getMonth() + 1)}/${d.getFullYear()}`; };
  const pop = () => { let p = document.getElementById('dayPop'); if (!p) { p = document.createElement('div'); p.id = 'dayPop'; p.className = 'drp-pop kd-pop'; document.body.appendChild(p); p.addEventListener('click', pick); } return p; };
  let cur = null;
  kit.day = (id, t, o) => { DY[id] = { ...(o || {}), v: sod(t) }; return `<div class="drp-wrap kd" id="${id}"><button type="button" class="drp-btn" onclick="kit.dayT('${id}',event)" aria-haspopup="dialog">${ic('calendar', 14)}<span class="kd-l tnum">${(o && o.pre) || ''}${lab(t)}</span>${ic('chevD', 13)}</button></div>`; };
  kit.dayVal = id => DY[id] && DY[id].v;
  kit.daySet = (id, t, quiet) => { const d = DY[id]; if (!d) return; d.v = sod(t); const l = document.querySelector('#' + id + ' .kd-l'); if (l) l.textContent = (d.pre || '') + lab(d.v); if (!quiet && d.cb) d.cb(d.v); };
  function draw() {
    const d = DY[cur.id], n = new Date(), first = new Date(cur.y, cur.m, 1), off = (first.getDay() + 6) % 7, nd = new Date(cur.y, cur.m + 1, 0).getDate(), now = sod(Date.now()), dis = t => (d.max && t > d.max) || (d.min && t < d.min);
    const Q = d.quick || [['Hôm nay', now], ['Ngày mai', new Date(n.getFullYear(), n.getMonth(), n.getDate() + 1).getTime()], ['Đầu tuần sau', new Date(n.getFullYear(), n.getMonth(), n.getDate() + 8 - (n.getDay() || 7)).getTime()], ['Đầu tháng sau', new Date(n.getFullYear(), n.getMonth() + 1, 1).getTime()]];
    let days = '<div></div>'.repeat(off); for (let k = 1; k <= nd; k++) { const t = new Date(cur.y, cur.m, k).getTime(); days += `<div class="cal-day ${dis(t) ? 'off' : ''} ${t === now ? 'today' : ''} ${t === d.v ? 'sel' : ''}" data-t="${t}">${k}</div>`; }
    pop().innerHTML = `<div class="drp-presets"><div>${Q.map(([l, t]) => `<button type="button" class="${d.v === t ? 'active' : ''}" data-t="${t}" ${dis(t) ? 'disabled' : ''}>${l}</button>`).join('')}</div></div>
      <div class="drp-cal"><div class="cal-head"><button type="button" class="icon-btn" data-n="-1" aria-label="Tháng trước">${ic('chevL', 14)}</button><strong style="font-size:13px">Tháng ${cur.m + 1}, ${cur.y}</strong><button type="button" class="icon-btn" data-n="1" aria-label="Tháng sau">${ic('chevR', 14)}</button></div>
      <div class="cal-grid" style="color:var(--muted);font-weight:500"><span>T2</span><span>T3</span><span>T4</span><span>T5</span><span>T6</span><span>T7</span><span>CN</span></div><div class="cal-grid tnum">${days}</div></div>`;
  }
  function pick(e) {
    e.stopPropagation(); const n = e.target.closest('[data-n]'), t = e.target.closest('[data-t]');
    if (n) { const d = new Date(cur.y, cur.m + +n.dataset.n, 1); cur.y = d.getFullYear(); cur.m = d.getMonth(); draw(); }
    else if (t && !t.disabled && !t.classList.contains('off')) { pop().classList.remove('open'); kit.daySet(cur.id, +t.dataset.t); }
  }
  kit.dayT = (id, e) => {
    e.stopPropagation(); const p = pop(), was = p.classList.contains('open') && cur && cur.id === id; document.querySelectorAll('.kd-pop.open').forEach(x => x.classList.remove('open')); if (was) return; if (window.ddCloseAll) ddCloseAll();
    const v = new Date(DY[id].v); cur = { id, y: v.getFullYear(), m: v.getMonth() }; draw(); p.classList.add('open');
    const b = document.querySelector('#' + id + ' .drp-btn').getBoundingClientRect(), w = p.offsetWidth, h = p.offsetHeight, up = b.bottom + 6 + h > innerHeight - 8 && b.top - 6 - h > 8;
    p.style.left = Math.max(8, Math.min(b.left, innerWidth - w - 8)) + 'px'; p.style.top = (up ? b.top - 6 - h : Math.max(8, Math.min(b.bottom + 6, innerHeight - h - 8))) + 'px';
  };
})();
