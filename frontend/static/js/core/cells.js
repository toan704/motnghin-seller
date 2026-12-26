'use strict';
(function () {
  const hash = s => { let h = 7; for (const c of String(s || '')) h = (h * 31 + c.codePointAt(0)) >>> 0; h ^= h >>> 13; h = Math.imul(h, 0x5bd1e995) >>> 0; return (h ^ (h >>> 15)) >>> 0; };
  const BG = ['#ef6c00', '#5c6bc0', '#00897b', '#8e24aa', '#c2185b', '#0277bd', '#558b2f', '#546e7a', '#6d4c41', '#d32f2f', '#00838f', '#7b1fa2', '#ad1457', '#2e7d32'], memo = new Map();
  function face(seed) {
    const k = String(seed).trim().toLowerCase(); let v = memo.get(k); if (v) return v; const c = (/[\p{L}\p{N}]/u.exec(k) || ['?'])[0].toUpperCase();
    v = `<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" fill="${BG[hash(k) % BG.length]}"/><text x="16" y="16.6" fill="#fff" font-family="Roboto,Arial,sans-serif" font-size="16.5" text-anchor="middle" dominant-baseline="central">${esc(c)}</text></svg>`;
    if (memo.size > 3000) memo.clear(); memo.set(k, v); return v;
  }
  let A = new Map(); const put = l => { A = new Map(); l.forEach(a => { [a.user, a.name].forEach(k => k && A.set(String(k).toLowerCase(), a)); }); }; try { put(JSON.parse(localStorage.getItem('rs_adms') || '[]')); } catch (e) { }
  window.admSet = l => { const x = l.map(p => ({ user: p.user, name: p.name, pic: p.pic || '' })); put(x); try { localStorage.setItem('rs_adms', JSON.stringify(x)); } catch (e) { } };
  window.gav = (pic, z, seed) => { z = z || 16; const ad = A.get(String(seed || '').toLowerCase()); if (ad) { pic = pic || ad.pic; seed = ad.user; } const st = `style="width:var(--av,${z}px);height:var(--av,${z}px)"`; return pic ? `<img class="sp-pav" src="${esc(pic)}" alt="" ${st} data-s="${esc(seed || pic)}" referrerpolicy="no-referrer" loading="lazy" onerror="gavFb(this,${z})">` : `<span class="sp-gav av-d" ${st}>${face(seed || 'khach')}</span>`; };
  window.gavFb = (el, z) => { el.outerHTML = gav('', z, el.dataset.s); };

  let PM = null, src = null;
  const find = id => { const L = typeof PRODUCTS !== 'undefined' && PRODUCTS.length ? PRODUCTS : typeof SHOP !== 'undefined' ? SHOP : []; if (src !== L) { src = L; PM = new Map(L.map(p => [p.id, p])); } return PM.get(id); };
  kit.plogo = (id, name, z) => {
    z = z || 20; const p = id ? find(id) : null, u = p && (p.img || (/^\/uploads\//.test(p.icon || '') ? p.icon : ''));
    let h = u ? `<img src="${esc(u)}" alt="" width="${z}" height="${z}" loading="lazy">` : ''; if (!h) { const f = window.pfOf ? window.pfOf({ name }) : {}; h = f.icon || f.src || f.d ? window.pfLogo(f, z) : `<span class="pd-0" style="--h:${hash(f.k || name) % 12 * 30}">${ic('package', Math.round(z * .66))}</span>`; }
    return `<span class="pd-l" style="--z:${z}px">${h}</span>`;
  };
  kit.prod = (id, name, qty) => `<span class="pd-c">${kit.plogo(id, name, 20)}<span class="pd-n">${esc(name)}${qty > 1 ? ` <span class="muted tnum xs">×${qty}</span>` : ''}</span></span>`;
  let SEEN = []; try { SEEN = JSON.parse(localStorage.getItem('rs_wk_seen') || '[]'); } catch (e) { }
  kit.wave = '<i class="wv" aria-hidden="true"></i>';
  kit.keep = (el, html) => { const l = el.querySelector('.wk-l'), t = l ? l.scrollTop : 0; if (kit.put(el, html) && t) { const n = el.querySelector('.wk-l'); if (n) n.scrollTop = t; } };
  kit.when = (day, at) => { if (!at) return null; const m = Math.round((new Date(`${day}T${at}`) - Date.now()) / 60000); return m > 60 || m < -60 ? null : m > 0 ? { soon: m } : { now: 1 }; };
  kit.whenT = w => !w ? '' : w.now ? `<span class="tag gn">${kit.wave}Đang diễn ra</span>` : `<span class="tag am">Còn ${w.soon} phút</span>`;
  kit.isNew = (k, at) => Date.now() / 1000 - at < 86400 && !SEEN.includes(k);
  kit.saw = k => { if (SEEN.includes(k)) return; SEEN = [...SEEN, k].slice(-300); try { localStorage.setItem('rs_wk_seen', JSON.stringify(SEEN)); } catch (e) { } };
  kit.adms = (l, z) => `<span class="ad-l">${l.filter(Boolean).map(n => kit.adm(n, z || 18, n !== 'Tiền chung')).join('')}</span>`;
  kit.adm = (n, z, all) => { const a = A.get(String(n || '').toLowerCase()); return a || all ? `<span class="ad-c">${gav('', z || 18, n)}<span data-noi18n>${esc(a ? a.name : n)}</span></span>` : `<span data-noi18n>${esc(n || '')}</span>`; };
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
  kit.day = (id, t, o) => { DY[id] = { ...(o || {}), v: sod(t) }; return `<div class="drp-wrap kd" id="${id}"><button type="button" class="drp-btn" onclick="kit.dayT('${id}',event)" aria-haspopup="dialog">${ic('calendar', 14)}<span class="kd-l tnum">${(o && o.pre) || ''}${lab(t).slice(0, o && o.short ? 5 : 10)}</span>${ic('chevD', 13)}</button></div>`; };
  kit.dayVal = id => DY[id] && DY[id].v;
  kit.daySet = (id, t, quiet) => { const d = DY[id]; if (!d) return; d.v = sod(t); const l = document.querySelector('#' + id + ' .kd-l'); if (l) l.textContent = (d.pre || '') + lab(d.v).slice(0, d.short ? 5 : 10); if (!quiet && d.cb) d.cb(d.v); };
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
