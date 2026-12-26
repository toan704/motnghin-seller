'use strict';
var $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
var NOW = Date.now(); const DAY = 864e5, HOUR = 36e5, MIN = 6e4;
var nowT = () => Date.now();
var pad = n => String(n).padStart(2, '0');
var fmtN = n => Number(n).toLocaleString('vi-VN');
var fmt = n => fmtN(n) + 'đ';
var sgn = n => (n > 0 ? '+' : n < 0 ? '−' : '') + fmt(Math.abs(n));
var parseN = s => Number(String(s).replace(/[^\d-]/g, '')) || 0;
var FANCY = /[\u{1D400}-\u{1D7FF}\u{1F130}-\u{1F149}\uFF01-\uFF5E]/gu, plainT = s => { s = String(s ?? ''); return FANCY.test(s) ? s.replace(FANCY, c => c.normalize('NFKC')) : s; };
var esc = s => plainT(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
var clone = o => JSON.parse(JSON.stringify(o));
var sod = t => { const d = new Date(t); d.setHours(0, 0, 0, 0); return d.getTime(); };
var dmy = t => { const d = new Date(t); return pad(d.getDate()) + '/' + pad(d.getMonth() + 1); };
var hm = t => { const d = new Date(t); return pad(d.getHours()) + ':' + pad(d.getMinutes()); };
var dt = t => hm(t) + ' ' + dmy(t);
var hms = t => { const d = new Date(t); return pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds()); };
function rel(t) { const d = nowT() - t; if (d < MIN) return 'Vừa xong'; if (d < HOUR) return Math.floor(d / MIN) + ' phút'; if (d < DAY) return Math.floor(d / HOUR) + ' giờ'; return dt(t); }
function short(n) { const a = Math.abs(n); if (a >= 1e9) return (n / 1e9).toFixed(1).replace('.', ',') + ' tỷ'; if (a >= 1e6) return (n / 1e6).toFixed(1).replace('.', ',').replace(/,0$/, '') + 'tr'; if (a >= 1e3) { const v = n / 1e3; return (Number.isInteger(v) ? v : v.toFixed(1).replace('.', ',')) + 'k'; } return String(n); }
var _seed = 20261206; const rand = () => (_seed = (_seed * 16807) % 2147483647) / 2147483647;
var pick = a => a[Math.floor(rand() * a.length)];
var getK = (o, k) => k.split('.').reduce((a, b) => (a == null ? a : a[b]), o);
function setK(o, k, v) { const ks = k.split('.'), last = ks.pop(); const t = ks.reduce((a, b) => a[b] ?? (a[b] = {}), o); t[last] = v; }

var P = {
  activity: '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
  file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>',
  box: '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/><polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/>',
  users: '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
  card: '<rect x="1" y="4" width="22" height="16" rx="2"/><line x1="1" y1="10" x2="23" y2="10"/>',
  shield: '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
  life: '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="4"/><line x1="4.93" y1="4.93" x2="9.17" y2="9.17"/><line x1="14.83" y1="14.83" x2="19.07" y2="19.07"/><line x1="14.83" y1="9.17" x2="19.07" y2="4.93"/><line x1="4.93" y1="19.07" x2="9.17" y2="14.83"/>',
  sync: '<polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>',
  plus: '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
  minus: '<line x1="5" y1="12" x2="19" y2="12"/>',
  search: '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
  copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
  eye: '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>',
  eyeoff: '<path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"/><line x1="1" y1="1" x2="23" y2="23"/>',
  edit: '<path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/>',
  ban: '<circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/>',
  trash: '<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/>',
  more: '<circle cx="12" cy="5" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="12" cy="19" r="1"/>',
  check: '<polyline points="20 6 9 17 4 12"/>',
  x: '<line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/>',
  chevL: '<polyline points="15 18 9 12 15 6"/>', chevR: '<polyline points="9 18 15 12 9 6"/>', chevD: '<polyline points="6 9 12 15 18 9"/>',
  calendar: '<rect x="3" y="4" width="18" height="18" rx="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>',
  wallet: '<path d="M20 12V8H6a2 2 0 0 1-2-2c0-1.1.9-2 2-2h12v4"/><path d="M4 6v12c0 1.1.9 2 2 2h14v-4"/><path d="M18 12a2 2 0 0 0-2 2c0 1.1.9 2 2 2h4v-4h-4z"/>',
  bell: '<path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/>',
  tag: '<path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"/><line x1="7" y1="7" x2="7.01" y2="7"/>',
  percent: '<line x1="19" y1="5" x2="5" y2="19"/><circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/>',
  link: '<path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>',
  bolt: '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
  alert: '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
  clock: '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
  send: '<line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>',
  undo: '<polyline points="1 4 1 10 7 10"/><path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10"/>',
  bag: '<path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/>',
  bank: '<line x1="3" y1="22" x2="21" y2="22"/><line x1="6" y1="18" x2="6" y2="11"/><line x1="10" y1="18" x2="10" y2="11"/><line x1="14" y1="18" x2="14" y2="11"/><line x1="18" y1="18" x2="18" y2="11"/><polygon points="12 2 20 7 4 7"/>',
  key: '<path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.778 7.778 5.5 5.5 0 0 1 7.777-7.777zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/>',
  server: '<rect x="2" y="2" width="20" height="8" rx="2"/><rect x="2" y="14" width="20" height="8" rx="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/>',
  sun: '<circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>',
  moon: '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>',
  logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>',
  login: '<path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/><polyline points="10 17 15 12 10 7"/><line x1="15" y1="12" x2="3" y2="12"/>',
  arrUp: '<line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/>',
  arrDn: '<line x1="12" y1="5" x2="12" y2="19"/><polyline points="19 12 12 19 5 12"/>',
  cart: '<circle cx="9" cy="21" r="1"/><circle cx="20" cy="21" r="1"/><path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6"/>',
  info: '<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>',
  msg: '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  sliders: '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/>',
  filter: '<polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/>',
  pkg: '<line x1="16.5" y1="9.4" x2="7.5" y2="4.21"/><path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/>',
  trend: '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/>'
};
var ic = (n, s = 14, x = '') => `<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" class="i-${n}" style="flex-shrink:0;${x}">${P[n] || ''}</svg>`;
function hydrate(root = document) { $$('[data-ic]', root).forEach(e => { if (e.dataset.done) return; e.innerHTML = ic(e.dataset.ic, +e.dataset.s || 14); e.dataset.done = 1; if (!e.style.display) e.style.display = 'inline-flex'; e.style.alignItems = 'center'; }); }

function toast(m, err) { const t = $('#toast'); t.className = 'toast show' + (err ? ' err' : ''); t.innerHTML = ic(err ? 'alert' : 'check', 14) + '<span>' + esc(m) + '</span>'; clearTimeout(t._t); t._t = setTimeout(() => t.classList.remove('show'), 2200); }
function copyTxt(s) { try { navigator.clipboard?.writeText(s); } catch (e) { } toast('Đã sao chép'); }

var DD = {};
var chevSvg = `<svg class="c-dd-chev" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>`;
function ddInit(id, options, value, onChange) { if (!$('#' + id)) return; DD[id] = { options, value: value ?? options[0]?.value ?? '', onChange }; ddRender(id); }
function ddRender(id) {
  const el = $('#' + id), st = DD[id]; if (!el || !st) return;
  const cur = st.options.find(o => String(o.value) === String(st.value)) || st.options[0] || { label: '', value: '' };
  const on = st.options[0] && String(st.value) !== String(st.options[0].value) && st.filter !== false;
  el.innerHTML = `<button type="button" class="c-dd-btn${on ? ' on' : ''}" onclick="ddToggle('${id}',event)" aria-haspopup="listbox"><span style="display:inline-flex;align-items:center;gap:5px">${cur.icon || ''}<span>${esc(cur.btn || cur.label)}</span></span>${chevSvg}</button>
  <div class="c-dd-menu" role="listbox">${st.options.map(o => { const a = String(o.value) === String(st.value); return `<button type="button" class="c-dd-item ${a ? 'active' : ''}" onclick="ddPick('${id}',${JSON.stringify(String(o.value)).replace(/"/g, '&quot;')},event)"><span style="display:inline-flex;align-items:center;gap:7px">${o.icon || ''}<span>${esc(o.label)}</span></span><span style="display:inline-flex;align-items:center;gap:6px">${o.count !== undefined ? `<span class="tnum muted" style="font-size:12px">${o.count}</span>` : ''}${a ? ic('check', 13) : ''}</span></button>`; }).join('')}</div>`;
}
function ddToggle(id, ev) { ev.stopPropagation(); const el = $('#' + id), w = el.classList.contains('open'); $$('.c-dd.open').forEach(x => x.classList.remove('open')); if (!w) el.classList.add('open'); }
function ddPick(id, v, ev) { ev.stopPropagation(); const st = DD[id]; st.value = v; $('#' + id).classList.remove('open'); ddRender(id); st.onChange && st.onChange(v); }
var ddVal = id => DD[id]?.value ?? '';
function ddCounts(id, rows, f) { const st = DD[id]; if (!st) return; const c = {}; rows.forEach(r => { const k = String(r[f] ?? ''); c[k] = (c[k] || 0) + 1; }); st.options = st.options.map(o => ({ ...o, count: o.value === '' ? rows.length : (c[String(o.value)] || 0) })); ddRender(id); }
function ddSet(id, v) { if (DD[id]) { DD[id].value = v; ddRender(id); } }
function filterRows(rows, q, fields, f) { const t = (q || '').trim().toLowerCase().split(/\s+/).filter(Boolean); return rows.filter(r => { for (const [k, v] of Object.entries(f || {})) { if (v !== '' && v != null && String(r[k] ?? '') !== String(v)) return false; } if (!t.length) return true; const h = fields.map(x => String(r[x] ?? '').toLowerCase()).join(' '); return t.every(x => h.includes(x)); }); }
function stTxt(cls, txt) { return `<span class="st-txt ${cls}"><i></i>${esc(txt)}</span>`; }

var CATS = [];
var catHue = c => { let h = 0; for (const ch of String(c || '')) h = (h * 31 + ch.charCodeAt(0)) % 360; return h; };
var PRODUCTS = [];
var GROUPS = [{ value: 'retail', label: 'Khách lẻ' }, { value: 'agent', label: 'Đại lý' }];
var grpName = v => GROUPS.find(g => g.value === v)?.label || v;
var USERS = [];
var CFG = { shop: {}, pricing: { cats: {} }, sup: {}, bank: {}, wallet: { tiers: [] }, tg: { ev: {} } };
var SUP = { balance: 0, latency: 0, lastSync: 0, ok: true, list: [] };
var DR = clone(CFG);

var rnd;
var ruleOf;
var calcSteps;
function calcPrice(p, c = CFG.pricing) { if (p.fixed) return p.fixed; return calcSteps(p.cost, ruleOf(p, c).pct, c).price; }
function userPrice(p, grp, c = CFG.pricing) { const base = calcPrice(p, c); const d = grp === 'retail' ? 0 : (c.groups[grp] || 0); return d ? Math.max(p.cost, rnd(base * (1 - d / 100), c.mode === 'up' ? 'nearest' : c.mode, c.step)) : base; }
var margin = p => { const pr = calcPrice(p); return pr ? (pr - p.cost) / pr * 100 : 0; };
var fmtPct = v => (Math.round(v * 10) / 10).toString().replace('.', ',') + '%';
var pOf = id => PRODUCTS.find(p => p.id === id);
var visible = p => p.show && !p.gone && !p.isNew;
var stockCls = n => n <= 0 ? 'out' : n < 10 ? 'low' : '';

var ORD = [];
function pad3(n) { return String(n).padStart(3, '0'); }
var payTxt = { PAID: ['', 'Đã TT', 'var(--green)'], PENDING: ['', 'Chờ TT', 'var(--amber)'], EXPIRED: ['', 'Hết hạn', 'var(--red)'], CANCELLED: ['', 'Đã hủy', 'var(--muted)'] };
var payHtml = o => `<span style="color:${payTxt[o.pay][2]}">${payTxt[o.pay][1]}</span>`;
var DLV = { DONE: ['st-ok', 'Hoàn tất'], RUN: ['st-run', 'Đang xử lý'], FAIL: ['st-err', 'Lỗi'], REF: ['st-idle', 'Đã hoàn'] };
var dlvHtml = o => o.st ? stTxt(DLV[o.st][0], DLV[o.st][1]) : '<span class="muted">—</span>';
var profitOf = o => (o.pay === 'PAID' && o.st !== 'REF' && o.st !== 'FAIL') ? o.total - o.costTotal : 0;
var countsRev = o => o.pay === 'PAID' && o.st !== 'REF' && o.st !== 'FAIL';
var TX = [], WARR = [], MYTOP = [];

function qrSvg(seed) {
  let s = (seed || 7) * 9301 % 233280 || 7; const r = () => (s = (s * 9301 + 49297) % 233280) / 233280; const N = 29, c = 100 / N; let out = '';
  const finder = (x, y) => (x < 8 && y < 8) || (x > N - 9 && y < 8) || (x < 8 && y > N - 9);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { if (finder(x, y)) continue; if (r() > .52) out += `<rect x="${(x * c).toFixed(2)}" y="${(y * c).toFixed(2)}" width="${(c + .15).toFixed(2)}" height="${(c + .15).toFixed(2)}"/>`; }
  const f = (x, y) => `<rect x="${x * c}" y="${y * c}" width="${7 * c}" height="${7 * c}" fill="none" stroke="#0f172a" stroke-width="${c}"/><rect x="${(x + 2) * c}" y="${(y + 2) * c}" width="${3 * c}" height="${3 * c}"/>`;
  return `<svg viewBox="0 0 100 100" fill="#0f172a" shape-rendering="crispEdges" role="img" aria-label="Mã QR mẫu">${out}${f(0.5, 0.5)}${f(N - 7.5, 0.5)}${f(0.5, N - 7.5)}</svg>`;
}

var S = { tab: 'shop', adm: 'dash', me: null, sel: null, qty: 1, method: 'wallet', side: 'todo', cfgTab: 'price' };
var oPage = 1, oSize = 40, pPage = 1, pSize = 40; const oSel = new Set(), pSel = new Set();
var RANGE = { key: 'today', label: 'Hôm nay', from: sod(NOW), to: NOW };
var FLASH = new Set(), tryCat = '';
var ADM = [['dash', 'Tổng quan', 'activity'], ['orders', 'Đơn hàng', 'file'], ['products', 'Sản phẩm', 'box'], ['users', 'Khách hàng', 'users'], ['tx', 'Giao dịch', 'card'], ['cfg', 'Cấu hình', 'gear']];
var RANGE_TABS = ['dash', 'orders', 'tx'];
var ordersIn = (a, b) => ORD.filter(o => o.ts >= a && o.ts <= b);
function sums(l) { const ok = l.filter(countsRev); const rev = ok.reduce((s, o) => s + o.total, 0), cost = ok.reduce((s, o) => s + o.costTotal, 0); return { rev, cost, profit: rev - cost, n: ok.length, all: l.length, fail: l.filter(o => o.st === 'FAIL').length }; }
var deltaHtml = (a, b) => { if (!a) return ''; if (!b) return '<span class="delta flat">—</span>'; const d = (a - b) / b * 100; if (Math.abs(d) < .05) return `<span class="delta flat">0%</span>`; return `<span class="delta ${d > 0 ? 'up' : 'down'}">${ic(d > 0 ? 'arrUp' : 'arrDn', 11)}${fmtPct(Math.abs(d))}</span>`; };
var needCount = () => ORD.filter(o => NOW - o.ts < DAY && (o.st === 'FAIL' || o.pay === 'PENDING')).length;
var supDays = () => { const w = sums(ordersIn(NOW - 7 * DAY, NOW)); const avg = w.cost / 7; return avg ? SUP.balance / avg : 99; };

function go(tab, adm) {
  S.tab = tab; if (adm) S.adm = adm;
  $$('.view').forEach(v => v.classList.toggle('active', v.id === 'view-' + tab));
  const A = tab === 'admin';
  $('#hdrBal').style.display = A ? 'none' : ''; $('#btnHist').style.display = A ? 'none' : '';
  $('#hdrSup').style.display = A ? '' : 'none'; $('#hdrSupBal').style.display = A ? '' : 'none';
  $('#btnAdmin').classList.toggle('in-admin', A); $('#btnHist').classList.toggle('is-active-tab', tab === 'history');
  $('#socialDock').style.display = A ? 'none' : '';
  if (A) admShow(S.adm);
  if (tab === 'history') renderHist();
  if (tab === 'shop') { renderShop(); renderBuy(); }
  try { history.replaceState(null, '', '#' + tab + (A ? '/' + S.adm : '')); } catch (e) { }
  window.scrollTo(0, 0);
}
function admShow(s) {
  S.adm = s;
  $$('#admSeg button').forEach(b => b.classList.toggle('active', b.dataset.k === s));
  $$('.adm-sub').forEach(e => e.classList.toggle('active', e.id === 'adm-' + s));
  placeDrp(s);
  ({ dash: renderDash, orders: renderOrders, products: renderProducts, users: renderUsers, tx: renderTx, cfg: () => { } })[s]();
  try { history.replaceState(null, '', '#admin/' + s); } catch (e) { }
}
function renderAdmTabs() {
  const badge = { orders: needCount(), products: PRODUCTS.filter(p => p.isNew || p.gone).length };
  $('#admSeg').innerHTML = ADM.map(([k, l, i]) => `<button class="adm-tab ${S.adm === k && S.tab === 'admin' ? 'active' : ''}" data-k="${k}" role="tab" onclick="admShow('${k}')">${ic(i)}${l}${badge[k] ? `<span class="tab-n tnum">${badge[k]}</span>` : ''}</button>`).join('');
}

var PRESETS = [['today', 'Hôm nay'], ['yesterday', 'Hôm qua'], ['7d', '7 ngày'], ['30d', '30 ngày'], ['month', 'Tháng này']];
var cal = { y: new Date().getFullYear(), m: new Date().getMonth(), a: null, b: null };
function pickRange(k, a, b) {
  const t = sod(NOW);
  if (k === 'today') RANGE = { key: k, label: 'Hôm nay', from: t, to: NOW };
  else if (k === 'yesterday') RANGE = { key: k, label: 'Hôm qua', from: t - DAY, to: t - 1 };
  else if (k === '7d') RANGE = { key: k, label: '7 ngày', from: t - 6 * DAY, to: NOW };
  else if (k === '30d') RANGE = { key: k, label: '30 ngày', from: t - 29 * DAY, to: NOW };
  else if (k === 'month') RANGE = { key: k, label: 'Tháng này', from: new Date(new Date(NOW).getFullYear(), new Date(NOW).getMonth(), 1).getTime(), to: NOW };
  else RANGE = { key: 'custom', label: a === b ? dmy(a) + '/' + new Date(a).getFullYear() : dmy(a) + ' – ' + dmy(b), from: a, to: Math.min(b + DAY - 1, NOW) };
  $('#drpLbl').textContent = RANGE.label; $('#drpPop').classList.remove('open'); oPage = 1; renderPresets(); admShow(S.adm);
}
function renderPresets() { $('#drpPresets').innerHTML = PRESETS.map(([k, l]) => `<button class="${RANGE.key === k ? 'active' : ''}" onclick="pickRange('${k}')">${l}</button>`).join(''); }
var toggleDrp;
function calNav(d) { cal.m += d; if (cal.m < 0) { cal.m = 11; cal.y--; } if (cal.m > 11) { cal.m = 0; cal.y++; } buildCal(); }
function buildCal() {
  $('#calTitle').textContent = 'Tháng ' + (cal.m + 1) + ', ' + cal.y;
  const first = new Date(cal.y, cal.m, 1), off = (first.getDay() + 6) % 7, nd = new Date(cal.y, cal.m + 1, 0).getDate(); let h = '';
  for (let i = 0; i < off; i++) h += '<div></div>';
  for (let d = 1; d <= nd; d++) {
    const t = new Date(cal.y, cal.m, d).getTime(); const fut = t > NOW; const a = cal.a, b = cal.b ?? (cal.a != null ? null : null);
    const cur = RANGE.key === 'custom' || cal.a != null ? null : null;
    const sa = cal.a != null ? cal.a : RANGE.from, sb = cal.a != null ? cal.b : sod(RANGE.to);
    const isA = t === sa, isB = sb != null && t === sb, inr = sb != null && t > sa && t < sb;
    h += `<div class="cal-day ${fut ? 'off' : ''} ${t === sod(NOW) ? 'today' : ''} ${isA || isB ? 'sel' : ''} ${inr ? 'inr' : ''}" onclick="calPick(${t})">${d}</div>`;
  }
  $('#calDays').innerHTML = h;
}
function calPick(t) { if (cal.a == null || cal.b != null) { cal.a = t; cal.b = null; buildCal(); return; } if (t < cal.a) { cal.b = cal.a; cal.a = t; } else cal.b = t; const a = cal.a, b = cal.b; cal.a = cal.b = null; pickRange('custom', a, b); }

var renderDash;
var renderChart;
function renderSide() {
  $$('#sideSeg button').forEach(b => b.classList.toggle('on', b.dataset.v === S.side));
  if (S.side === 'todo') {
    const fail = ORD.filter(o => o.st === 'FAIL' && NOW - o.ts < DAY).length, pend = ORD.filter(o => o.pay === 'PENDING').length, low = PRODUCTS.filter(p => visible(p) && p.stock < 10).length, chg = PRODUCTS.filter(p => p.cost !== p.prev && !p.gone).length, nw = PRODUCTS.filter(p => p.isNew).length, wn = WARR.filter(w => w.st === 'new').length, days = supDays();
    const items = [
      fail && ['err', 'alert', 'Đơn lỗi', '24 giờ', fail, "oGo('st','FAIL','month')"],
      days < 3 && ['err', 'wallet', 'Ví nguồn thấp', '~' + Math.floor(days) + ' ngày', '', "go('admin','cfg');cfgGo('sup')"],
      low && ['warn', 'box', 'Sắp hết hàng', 'Tồn dưới 10', low, "pGo('low')"],
      chg && ['warn', 'tag', 'Giá nhập đổi', 'Chờ xem giá', chg, "pGo('')"],
      nw && ['info', 'plus', 'Sản phẩm mới', 'Chờ duyệt', nw, "pGo('new')"],
      pend && ['warn', 'clock', 'Chờ thanh toán', 'Đang mở', pend, "oGo('pay','PENDING','month')"]].filter(Boolean);
    $('#sideCnt').textContent = items.length + ' mục';
    $('#sideBody').innerHTML = items.length ? items.map(x => `<div class="todo" onclick="${x[5]}" role="button" tabindex="0"><span class="ti ${x[0]}">${ic(x[1], 14)}</span><span class="tt">${x[2]}<small>${x[3]}</small></span><span class="tn tnum">${x[4]}</span>${ic('chevR', 13, 'color:var(--subtle)')}</div>`).join('') : `<div class="empty"><span class="ei">${ic('check', 18)}</span>Ổn định</div>`;
  } else {
    const l = ordersIn(RANGE.from, RANGE.to).filter(countsRev), m = {}; l.forEach(o => { const x = m[o.pid] || (m[o.pid] = { q: 0, pr: 0 }); x.q += o.qty; x.pr += o.total - o.costTotal; });
    const top = Object.entries(m).sort((a, b) => b[1].pr - a[1].pr).slice(0, 6), mx = top[0]?.[1].pr || 1; $('#sideCnt').textContent = 'Lãi';
    $('#sideBody').innerHTML = top.length ? top.map(([id, x], i) => `<div class="rank"><span class="rn tnum">${i + 1}</span><div style="min-width:0"><div class="ellip" style="font-weight:500">${esc(pOf(+id).name)}</div><div class="rb"><i style="width:${x.pr / mx * 100}%"></i></div></div><div class="num tnum"><b style="color:var(--green)">${short(x.pr)}</b><div class="muted" style="font-size:12px">${x.q} đơn vị</div></div></div>`).join('') : `<div class="empty">Chưa có dữ liệu</div>`;
  }
}
var renderRecent;
var emptyRow = (c, t, b = '') => `<tr><td colspan="${c}"><div class="empty"><span class="ei">${ic('search', 18)}</span>${t}${b}</div></td></tr>`;

function getOrders() {
  let l = filterRows(ordersIn(RANGE.from, RANGE.to), $('#oQ')?.value, ['id', 'user', 'pname'], { user: ddVal('oUser'), pay: ddVal('oPay'), st: ddVal('oSt') });
  const s = ddVal('oSort');
  if (s === 'oldest') l = [...l].sort((a, b) => a.ts - b.ts); else if (s === 'amt') l = [...l].sort((a, b) => b.total - a.total); else if (s === 'pro') l = [...l].sort((a, b) => profitOf(b) - profitOf(a));
  return l;
}
function renderChips(id, defs, kind) {
  const ch = defs.filter(d => d.on).map(d => `<span class="chip">${esc(d.l)}<button onclick="${d.clr}" aria-label="Bỏ lọc">${ic('x', 11)}</button></span>`).join('');
  const el = $('#' + id); el.classList.toggle('has', !!ch); el.innerHTML = ch + (ch ? `<button class="link-btn" onclick="clearAll('${kind}')">Xóa lọc</button>` : '');
}
var clearAll;
var renderOrders;
var selRow;

var bulkBar;
var orderMenu;
var oGo;
var userGo;

var getProducts;
var pmark;
var renderProducts;
var pGo;
var productMenu;
var toggleShow;
var approve;
var bulkShow;
var bkMode = 'set';
var bulkOpen;
var bulkApply;
var syncing = false;
function syncNow(silent) {
  if (syncing) return; syncing = true; const b = $('#btnSync'); b.disabled = true; b.innerHTML = `<div class="spinner" style="width:12px;height:12px;border-width:2px"></div>Đang lấy`;
  setTimeout(() => {
    let n = 0; PRODUCTS.filter(p => !p.gone).forEach(p => { if (rand() < .2) { const d = pick([-500, 500, -1000, 1000]); p.prev = p.cost; p.cost = Math.max(1000, p.cost + d); FLASH.add(p.id); n++; } if (rand() < .35) { p.stock = Math.max(0, p.stock + pick([-3, -2, -1, 5, 8])); FLASH.add(p.id); } });
    SUP.lastSync = nowT(); SUP.latency = 150 + Math.floor(rand() * 110); b.disabled = false; b.innerHTML = `${ic('sync', 13)}Đồng bộ`; syncing = false; updateSupChips(); renderProducts(); renderShop(); renderBuy();
    if (S.adm === 'dash') renderDash(); if (!silent) toast(n ? n + ' sản phẩm đổi giá nhập' : 'Đã đồng bộ');
  }, 900);
}
var updateSupChips;

function userStats(u) { const l = ORD.filter(o => o.user === u.name); return { n: l.length, fail: l.filter(o => o.st === 'FAIL').length, spent: l.filter(countsRev).reduce((s, o) => s + o.total, 0) }; }
var renderUsers;
var userMenu;
var openUserModal;
var saveUser;
var crU = null, crSign = 1;
var openCredit;
function crAmtV() { return parseN($('#crAmt').value) * crSign; }
var bonusOf;
function crPrev() { const a = parseN($('#crAmt').value), b = crSign > 0 && isSw($('#crBonus')) ? Math.round(a * bonusOf(a) / 100) : 0; $('#crAfter').textContent = fmt(Math.max(0, crU.bal + crSign * a + b)); $('#crBonusRow').style.display = crSign > 0 ? '' : 'none'; $('#crOk').disabled = !$('#crNote').value.trim() || !a; }
var crSubmit;
var isSw = e => e.classList.contains('on'); const setSw = (e, v) => { e.classList.toggle('on', v); e.setAttribute('aria-checked', v); };

var renderTx;
var refreshBank;
var matchTx;

function refund(oid) { const o = ORD.find(x => x.id === oid); confirmBox({ title: 'Hoàn tiền', body: `${fmt(o.total)} về ví ${o.user}.`, ok: 'Hoàn', danger: 1, onOk: () => { o.st = 'REF'; const u = USERS.find(x => x.name === o.user); if (u) u.bal += o.total; closeDrawer(); renderAll(); toast('Đã hoàn ' + fmt(o.total)); } }); }

function exportCsv(k, sel) {
  const rows = k === 'orders' ? [['Thoi gian', 'Ma don', 'Khach', 'San pham', 'SL', 'Tong', 'Lai', 'Thanh toan', 'Giao hang'], ...(sel ? ORD.filter(o => oSel.has(o.id)) : getOrders()).map(o => [dt(o.ts), o.id, o.user, o.pname, o.qty, o.total, profitOf(o), payTxt[o.pay][1], o.st ? DLV[o.st][1] : ''])] : [['Thoi gian', 'Ma GD', 'Cong', 'So tien', 'Noi dung'], ...TX.filter(x => x.ts >= RANGE.from && x.ts <= RANGE.to).map(x => [dt(x.ts), x.id, x.gate, x.amt, x.txt])];
  const csv = '﻿' + rows.map(r => r.map(v => `"${String(v ?? '').replace(/"/g, '""')}"`).join(',')).join('\n'); const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8;' })); a.download = `${k}-${dmy(RANGE.from).replace('/', '')}-${dmy(RANGE.to).replace('/', '')}.csv`; a.click(); toast('Đã xuất ' + (rows.length - 1) + ' dòng');
}

var shopList;
var stockLbl = n => n <= 0 ? stTxt('st-err', 'Hết hàng') : n < 10 ? stTxt('st-wait', 'Sắp hết') : stTxt('st-ok', 'Còn hàng');
function renderShop() {
  const l = shopList(); $('#shopCnt').textContent = l.length;
  $('#shopGrid').innerHTML = l.length ? l.map(p => { const out = p.stock <= 0; return `<button class="ptile ${S.sel === p.id ? 'sel' : ''} ${out ? 'out' : ''}" ${out ? 'disabled aria-disabled="true"' : ''} onclick="pickProd(${p.id})"><span class="pt-tick">${ic('check', 11)}</span><span class="pt-top">${pmark(p, 34)}<span style="min-width:0"><span class="pname ellip" style="display:block">${esc(p.name)}</span><span class="psub">${esc(p.cat)}</span></span></span><span class="pt-foot"><span class="pt-price tnum">${fmt(userPrice(p, S.me.grp))}</span>${stockLbl(p.stock)}</span></button>`; }).join('') : `<div class="empty" style="grid-column:1/-1"><span class="ei">${ic('search', 18)}</span>Không tìm thấy</div>`;
}
var pickProd;
var renderBuy;
var setQty;
function setMethod(m) { S.method = m; renderBuy(); }
function makeOrder(p, q, via) {
  const t = nowT(), key = pad(new Date(t).getMonth() + 1) + pad(new Date(t).getDate()); const seq = ORD.filter(o => o.id.startsWith('DH' + key)).length + 1; const price = userPrice(p, S.me.grp);
  const o = { id: 'DH' + key + '-' + pad3(seq), ts: t, user: S.me.name, grp: S.me.grp, pid: p.id, pname: p.name, qty: q, price, cost: p.cost, total: price * q, costTotal: p.cost * q, pay: 'PAID', st: 'DONE', via, ncc: 'PT1781' + Math.floor(rand() * 1e12), acc: Array.from({ length: q }, (_, i) => `${p.code.slice(0, 5)}${Math.floor(rand() * 9000 + 1000)}${i}@mail.example|${Math.random().toString(36).slice(2, 10)}`) };
  ORD.unshift(o); p.stock -= q; p.sold += q; SUP.balance -= o.costTotal; return o;
}
function buy() { const p = pOf(S.sel); if (S.method === 'qr') { startPay(); return; } const tot = userPrice(p, S.me.grp) * S.qty; S.me.bal -= tot; const o = makeOrder(p, S.qty, 'wallet'); showDone(o); afterBuy(); }
var afterBuy;
var showDone;
var payT = null, payLeft = 0;
function startPay() {
  const p = pOf(S.sel), tot = userPrice(p, S.me.grp) * S.qty, code = 'RS' + Math.floor(100000 + rand() * 899999), b = CFG.bank;
  $('#payQr').innerHTML = qrSvg(tot % 9973 + 11); $('#payOrd').textContent = code; $('#payBank').textContent = b.bank; $('#payStk').textContent = b.stk; $('#payOwner').textContent = b.owner; $('#payAmt').textContent = fmt(tot); $('#payTxt').textContent = code;
  $('#payWait').style.display = 'flex'; $('#payExp').style.display = 'none'; payLeft = b.expire; tickPay(); clearInterval(payT); payT = setInterval(tickPay, 1000); openModal('modalPay');
}
function tickPay() { const e = $('#payCd'); e.textContent = pad(Math.floor(payLeft / 60)) + ':' + pad(payLeft % 60); if (payLeft <= 0) { clearInterval(payT); $('#payWait').style.display = 'none'; $('#payExp').style.display = 'flex'; } payLeft--; }
function simulatePaid() { clearInterval(payT); closeModal('modalPay'); const o = makeOrder(pOf(S.sel), S.qty, 'qr'); TX.unshift({ ts: o.ts, id: 'FT26' + Math.floor(1e8 + rand() * 8e8), gate: CFG.bank.gate === 'auto' ? 'Auto Bank' : CFG.bank.gate === 'casso' ? 'Casso' : 'SePay', amt: o.total, txt: $('#payTxt').textContent, match: 'order', ref: o.id }); showDone(o); afterBuy(); }
var tpT = null, tpLeft = 0, tpCur = null;
function openTopup(suggest) {
  $('#tpBal').textContent = fmt(S.me.bal); $('#tpPick').style.display = ''; $('#tpQr').style.display = 'none';
  const pre = [20000, 50000, 100000, 200000, 500000, 1000000].filter(v => v >= CFG.wallet.minTopup);
  $('#tpPresets').innerHTML = pre.map(v => { const bp = bonusOf(v); return `<button class="btn btn-ghost btn-sm tnum" style="height:38px;flex-direction:column;gap:0;line-height:1.15" onclick="tpSet(${v})"><span style="font-weight:500">${short(v)}</span>${bp ? `<span style="font-size:12px;color:var(--green)">+${bp}%</span>` : ''}</button>`; }).join('');
  $('#tpAmt').value = fmtN(Math.max(CFG.wallet.minTopup, suggest ? Math.ceil(suggest / 10000) * 10000 : 100000)); tpPrev(); openModal('modalTopup');
}
var tpSet;
function tpPrev() { const a = parseN($('#tpAmt').value), bp = bonusOf(a), b = Math.round(a * bp / 100); $('#tpPct').textContent = bp ? '+' + bp + '%' : ''; $('#tpTot').textContent = fmt(a + b); $$('#tpPresets button').forEach(x => x.style.borderColor = ''); }
var tpCreate;
var tpBack;
function tpPaid() { clearInterval(tpT); S.me.bal += tpCur.amt + tpCur.bonus; MYTOP.unshift({ ts: nowT(), id: tpCur.id, amt: tpCur.amt, bonus: tpCur.bonus, st: 'ok' }); closeModal('modalTopup'); renderBuy(); toast('Đã nạp ' + fmt(tpCur.amt + tpCur.bonus)); if (S.tab === 'history') renderHist(); }
var histK = 'orders';
var histTab;
function renderHist() {
  const mine = ORD.filter(o => o.user === S.me.name); const l = filterRows(mine, $('#hQ').value, ['id', 'pname'], { st: ddVal('hSt') });
  $('#hCnt').textContent = l.length + ' đơn';
  $('#hBody').innerHTML = l.length ? l.map(o => `<tr class="clickable" onclick="openOrder('${o.id}',false)"><td class="tnum muted nowrap">${dt(o.ts)}</td><td><span class="cell-link tnum">${o.id}</span></td><td>${esc(o.pname)}${o.qty > 1 ? ` <span class="muted">×${o.qty}</span>` : ''}</td><td class="num tnum">${fmt(o.total)}</td><td>${payHtml(o)}</td><td>${dlvHtml(o)}</td><td style="width:38px"><button class="icon-btn" aria-label="Xem">${ic('eye')}</button></td></tr>`).join('') : emptyRow(7, 'Chưa có đơn', `<button class="btn btn-primary btn-sm" style="width:auto" onclick="go('shop')">${ic('bag', 13)}Mua ngay</button>`);
  $('#tCnt').textContent = MYTOP.length + ' giao dịch';
  $('#tBody').innerHTML = MYTOP.map(t => `<tr><td class="tnum muted">${dt(t.ts)}</td><td class="tnum">${t.id}</td><td class="num tnum">${fmt(t.amt)}</td><td class="num tnum" style="color:var(--green)">${t.bonus ? '+' + fmtN(t.bonus) : '—'}</td><td class="num tnum" style="font-weight:500">${fmt(t.amt + t.bonus)}</td><td>${stTxt('st-ok', 'Hoàn tất')}</td></tr>`).join('');
}

function openDrawer(html) { $('#drawer').innerHTML = html; $('#drawerBg').classList.add('open'); $('#drawer').className = 'drawer'; }
function closeDrawer() { $('#drawerBg').classList.remove('open'); }
var dwHdr = (t) => `<div class="dw-hdr"><h3>${t}</h3>${kit.close("closeDrawer()")}</div>`;
function openOrder(id, admin = true) {
  const o = ORD.find(x => x.id === id); if (!o) return; const p = pOf(o.pid), t = o.ts;
  const ev = [['Tạo đơn', t, 'done']];
  if (o.pay === 'PAID') { ev.push([o.via === 'qr' ? 'Nhận chuyển khoản' : 'Trừ số dư', t + 40000, 'done']); if (admin) ev.push(['Gọi nguồn hàng', t + 41000, o.st === 'FAIL' ? 'err' : 'done']); ev.push(o.st === 'FAIL' ? [o.err || 'Lỗi', t + 43000, 'err'] : o.st === 'RUN' ? ['Đang xử lý', t + 42000, 'run'] : ['Giao khách', t + 43500, 'done']); if (o.st === 'REF') ev.push(['Hoàn tiền', t + 3 * HOUR, 'done']); }
  else ev.push([o.pay === 'PENDING' ? 'Chờ thanh toán' : o.pay === 'EXPIRED' ? 'Hết hạn' : 'Đã hủy', t + 300000, o.pay === 'PENDING' ? 'run' : 'err']);
  const accs = (o.st === 'DONE') ? o.acc : [];
  const html = dwHdr(`${ic('file', 15)}<span class="tnum">${o.id}</span>${o.st ? dlvHtml(o) : payHtml(o)}`) + `<div class="dw-body">
    <div class="dw-sec"><div class="kv">
      ${admin ? `<span>Khách</span><span class="v"><button class="cell-link" onclick="closeDrawer();userGo('${esc(o.user)}')">${esc(o.user)}</button></span>` : ''}
      <span>Sản phẩm</span><span class="v">${esc(o.pname)}</span>
      <span>Số lượng</span><span class="v tnum">${o.qty} × ${fmt(o.price)}</span>
      <span>Tổng</span><span class="v tnum" style="font-weight:500;color:var(--brand)">${fmt(o.total)}</span>
      ${admin ? `<span>Giá nhập</span><span class="v tnum">${fmt(o.costTotal)}</span><span>Lãi</span><span class="v tnum" style="color:var(--green);font-weight:500">${profitOf(o) ? '+' + fmt(profitOf(o)) : '—'}</span>` : ''}
      <span>Thanh toán</span><span class="v">${payHtml(o)}<span class="muted">${o.via === 'qr' ? 'Chuyển khoản' : 'Số dư'}</span></span>
      <span>Thời gian</span><span class="v tnum">${dt(o.ts)}</span>
      ${admin ? `<span>Mã ở nguồn</span><span class="v"><code class="tnum" id="nccRef" style="font-size:12px">${o.ncc.slice(0, 6)}••••••${o.ncc.slice(-3)}</code><button class="icon-btn" style="width:24px;height:24px" onclick="$('#nccRef').textContent='${o.ncc}'" data-tip="Hiện" aria-label="Hiện mã">${ic('eye', 13)}</button></span>` : ''}
    </div></div>
    <div class="dw-sec"><h4>Tiến trình</h4><div class="tl">${ev.map(e => `<div class="tl-i ${e[2]}"><i></i><span class="tt">${esc(e[0])}</span><span class="tm tnum">${hms(e[1])}</span></div>`).join('')}</div></div>
    ${accs.length ? `<div class="dw-sec"><h4>Tài khoản<span style="display:inline-flex;gap:2px"><button class="link-btn" onclick="toggleAccs(this)" data-on="0">${ic('eye', 12)} Hiện</button><button class="link-btn" onclick="copyTxt(${JSON.stringify(accs.join('\n')).replace(/"/g, '&quot;')})">${ic('copy', 12)} Sao chép</button></span></h4><div style="display:flex;flex-direction:column;gap:6px" id="accList">${accs.map(a => `<div class="acc-line"><code data-v="${esc(a)}">${esc(a.split('|')[0].replace(/^(.{3}).*(@.*)$/, '$1•••••$2'))} | ••••••••</code><button class="icon-btn" style="width:26px;height:26px" onclick="copyTxt(this.previousElementSibling.dataset.v)" aria-label="Sao chép">${ic('copy', 13)}</button></div>`).join('')}</div></div>` : ''}
  </div>`;
  const foot = admin ? (o.st === 'DONE' ? `<button class="btn btn-ghost btn-sm" onclick="refund('${o.id}')" style="color:var(--red);margin-right:auto">${ic('undo', 13)}Hoàn tiền</button><button class="btn btn-primary btn-sm" style="width:auto" onclick="toast('Đã gửi lại')">${ic('send', 13)}Gửi lại</button>`
    : o.st === 'FAIL' ? `<button class="btn btn-ghost btn-sm" onclick="refund('${o.id}')" style="color:var(--red);margin-right:auto">${ic('undo', 13)}Hoàn tiền</button><button class="btn btn-primary btn-sm" style="width:auto" onclick="retry('${o.id}')" data-tip="Cùng mã đơn, không trừ tiền hai lần">${ic('sync', 13)}Thử lại</button>`
      : o.pay === 'PENDING' || o.pay === 'EXPIRED' ? `<button class="btn btn-primary btn-sm" style="width:auto" onclick="reconcile('${o.id}')">${ic('link', 13)}Đối soát</button>` : '')
    : (o.st === 'DONE' ? `<button class="btn btn-primary btn-sm" style="width:auto" onclick="closeDrawer();pickProd(${o.pid});go('shop')">${ic('cart', 13)}Mua lại</button>` : '');
  openDrawer(html + (foot ? `<div class="dw-foot">${foot}</div>` : ''));
}
function toggleAccs(b) { const on = b.dataset.on !== '1'; b.dataset.on = on ? '1' : '0'; b.innerHTML = ic(on ? 'eyeoff' : 'eye', 12) + (on ? ' Ẩn' : ' Hiện'); $$('#accList code').forEach(c => { const v = c.dataset.v; c.textContent = on ? v.replace('|', ' | ') : v.split('|')[0].replace(/^(.{3}).*(@.*)$/, '$1•••••$2') + ' | ••••••••'; }); }
var retry;
function reconcile(id) { const o = ORD.find(x => x.id === id); confirmBox({ title: 'Đối soát', body: `Xác nhận đã nhận ${fmt(o.total)} cho ${o.id}.`, ok: 'Xác nhận', onOk: () => { o.pay = 'PAID'; o.st = 'DONE'; renderAll(); openOrder(id); toast('Đã xử lý ' + id); } }); }
var PE = null;
function openProduct(id) {
  const p = pOf(id); PE = { id, mode: p.fixed ? 'fixed' : p.pct != null ? 'pct' : 'rule', pct: p.pct ?? ruleOf({ ...p, pct: null, fixed: null }, CFG.pricing).pct, fixed: p.fixed || calcPrice(p) };
  const r = ruleOf({ ...p, pct: null, fixed: null }, CFG.pricing), hist = p.hist.concat([p.cost]), mn = Math.min(...hist), mx = Math.max(...hist), W = 400, H = 54; const pts = hist.map((v, i) => `${(i / (hist.length - 1) * W).toFixed(1)},${(H - 6 - (mx === mn ? .5 : (v - mn) / (mx - mn)) * (H - 12)).toFixed(1)}`).join(' ');
  const html = dwHdr(`${pmark(p, 26)}<span class="ellip">${esc(p.name)}</span>`) + `<div class="dw-body">
    ${p.isNew ? `<div class="impact" style="background:var(--brand-soft);border-color:rgba(224,78,8,.25)"><span class="il" style="color:var(--brand)">${ic('plus')}Mới từ nguồn hàng</span><button class="btn btn-primary btn-sm" style="width:auto" onclick="approve(${id});closeDrawer()">${ic('check', 13)}Duyệt</button></div>` : ''}
    ${p.gone ? `<div class="impact" style="background:var(--red-soft);border-color:transparent"><span class="il" style="color:var(--red)">${ic('alert')}Nguồn hàng đã gỡ</span></div>` : ''}
    <div class="dw-sec"><h4>Giá bán</h4>
      <div class="seg full" id="peSeg"><button data-v="rule">Theo quy tắc</button><button data-v="pct">Lãi riêng</button><button data-v="fixed">Giá cố định</button></div>
      <div id="peIn"></div>
      <div class="pipe" style="grid-template-columns:repeat(3,1fr)" id="pePipe"></div>
    </div>
    <div class="dw-sec"><h4>Nguồn</h4><div class="kv">
      <span>Mã ở nguồn</span><span class="v"><code style="font-size:12px">${esc(p.code)}</code><button class="icon-btn" style="width:24px;height:24px" onclick="copyTxt('${esc(p.code)}')" aria-label="Sao chép">${ic('copy', 13)}</button></span>
      <span>Tên ở nguồn</span><span class="v muted">${esc(p.up)}</span>
      <span>Giá nhập</span><span class="v tnum">${fmt(p.cost)}${p.cost !== p.prev ? `<span class="delta ${p.cost > p.prev ? 'down' : 'up'}">${ic(p.cost > p.prev ? 'arrUp' : 'arrDn', 10)}${fmtN(Math.abs(p.cost - p.prev))}</span>` : ''}</span>
      <span>Tồn ở nguồn</span><span class="v tnum">${p.stock}</span>
      <span>Cập nhật</span><span class="v tnum muted">${hms(SUP.lastSync)}</span>
    </div></div>
    <div class="dw-sec"><h4>Giá nhập 14 ngày<span class="tnum muted" style="font-weight:500">${fmt(mn)} – ${fmt(mx)}</span></h4><div class="box" style="padding:8px 10px"><svg class="spark" viewBox="0 0 ${W} ${H}" preserveAspectRatio="none"><polyline points="${pts}" fill="none" stroke="#e04e08" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg></div></div>
    <div class="dw-sec"><div class="opt-row line" style="cursor:pointer" onclick="toggleShow(${id},()=>setSw($('#peShow'),pOf(${id}).show))"><span class="ol">${ic('eye')}Hiện trên cửa hàng</span><span class="switch ${p.show ? 'on' : ''} ${p.gone || p.isNew ? 'dis' : ''}" id="peShow" role="switch" aria-checked="${p.show}"></span></div></div>
  </div><div class="dw-foot"><button class="btn btn-ghost btn-sm no" onclick="closeDrawer()">Hủy</button><button class="btn btn-primary btn-sm" style="width:auto" onclick="peSave()">${ic('check', 13)}Lưu</button></div>`;
  openDrawer(html); $$('#peSeg button').forEach(b => b.onclick = () => { PE.mode = b.dataset.v; peRender(); }); peRender();
  PE.ruleTxt = r.kind === 'cat' ? `${p.cat}, ${r.pct}%` : `Mặc định, ${r.pct}%`;
  peRender();
}
var peRender;
var pePipe;
function peSave() { const p = pOf(PE.id); p.pct = PE.mode === 'pct' ? PE.pct : null; p.fixed = PE.mode === 'fixed' ? PE.fixed : null; FLASH.add(p.id); closeDrawer(); renderProducts(); renderShop(); renderBuy(); toast('Đã lưu giá ' + p.sku); }

var RM = [];
function rowMenu(e, items) {
  e.stopPropagation(); RM = items; const m = $('#rmenu'), r = e.currentTarget.getBoundingClientRect();
  m.innerHTML = items.map((x, i) => x === 'hr' ? '<hr>' : `<button class="${x.d ? 'danger' : ''}" onclick="rmGo(${i})">${ic(x.i, 14)}${esc(x.l)}</button>`).join('');
  m.classList.add('open'); const h = m.offsetHeight; let top = r.bottom + 4; if (top + h > innerHeight - 8) top = r.top - h - 4; m.style.top = top + 'px'; m.style.left = Math.max(8, r.right - m.offsetWidth) + 'px'; m.querySelector('button')?.focus();
}
function rmGo(i) { $('#rmenu').classList.remove('open'); RM[i].f(); }
var msgCb = null;
function confirmBox({ title, body, ok = 'Đồng ý', no = 'Hủy', danger, onOk, keepExtra }) {
  const nb = [...document.querySelectorAll('#modalMsg button')].find(x => !x.closest('#msgExtra') && /closeModal/.test(x.getAttribute('onclick') || '') && !x.classList.contains('icon-btn')); if (nb) nb.textContent = no;
  $('#msgTitle').textContent = title; $('#msgBody').textContent = body; if (!keepExtra) $('#msgExtra').innerHTML = '';
  const b = $('#msgOk'); b.textContent = ok; b.style.background = ''; b.classList.toggle('is-danger', !!danger); msgCb = onOk; b.onclick = () => { closeModal('modalMsg'); msgCb && msgCb(); }; openModal('modalMsg'); setTimeout(() => b.focus(), 60);
}
function openModal(id) { $('#' + id).classList.add('open'); }
function closeModal(id) { $('#' + id).classList.remove('open'); if (id === 'modalPay') clearInterval(payT); if (id === 'modalTopup') clearInterval(tpT); }

var PAL = () => [
  ...ADM.map(([k, l, i]) => ({ g: 'Quản trị', i, l, f: () => go('admin', k) })),
  { g: 'Trang', i: 'bag', l: 'Cửa hàng', f: () => go('shop') }, { g: 'Trang', i: 'file', l: 'Lịch sử mua', f: () => go('history') },
  { g: 'Hành động', i: 'sync', l: 'Đồng bộ sản phẩm', f: () => { go('admin', 'products'); syncNow(); } }, { g: 'Hành động', i: 'percent', l: 'Sửa quy tắc giá', f: () => { go('admin', 'cfg'); cfgGo('price'); } }, { g: 'Hành động', i: 'wallet', l: 'Nạp số dư', f: () => openTopup() }, { g: 'Hành động', i: 'moon', l: 'Đổi giao diện', f: toggleTheme }, { g: 'Hành động', i: 'download', l: 'Xuất đơn hàng', f: () => exportCsv('orders') }];
var palI = 0, palL = [];
function openPal() { $('#palBg').classList.add('open'); $('#palQ').value = ''; palI = 0; renderPal(); setTimeout(() => $('#palQ').focus(), 30); }
function closePal() { $('#palBg').classList.remove('open'); }
function renderPal() { const q = $('#palQ').value.trim().toLowerCase(); palL = PAL().filter(x => !q || x.l.toLowerCase().includes(q)); if (palI >= palL.length) palI = 0; let g = ''; $('#palList').innerHTML = palL.length ? palL.map((x, i) => (x.g !== g ? `<div class="pal-sec">${(g = x.g)}</div>` : '') + `<button class="pal-it ${i === palI ? 'on' : ''}" onclick="palRun(${i})">${ic(x.i, 15)}${esc(x.l)}${i === palI ? '<span class="ph">Enter</span>' : ''}</button>`).join('') : '<div class="empty">Không có kết quả</div>'; }
function palRun(i) { const x = palL[i]; closePal(); x && x.f(); }

var CFG_TABS = [['price', 'Giá & lãi', 'percent', 'pricing'], ['sup', 'Nguồn hàng', 'truck', 'sup'], ['bank', 'Thanh toán', 'bank', 'bank'], ['wallet', 'Ví & thưởng', 'wallet', 'wallet'], ['shop', 'Cửa hàng', 'bag', 'shop'], ['tg', 'Thông báo', 'send', 'tg']];
var F = (label, inner, tip) => `<div class="fg"><label>${label}${tip ? `<span class="tip-i" data-tip="${esc(tip)}">${ic('info', 12)}</span>` : ''}</label>${inner}</div>`;
function IN(k, o = {}) { const { t = 's', ph = '', sfx = '', type = 'text', ro = false, w } = o; const v = getK(DR, k); const val = v == null ? '' : (t === 'money' ? fmtN(v) : v); const inp = `<input class="inp no-ico ${t !== 's' ? 'tnum' : ''}" type="${type}" data-k="${k}" data-t="${t}" value="${esc(val)}" placeholder="${esc(ph)}" autocomplete="off" ${t === 'money' ? 'inputmode="numeric"' : ''} ${ro ? 'readonly' : ''} ${w ? `style="width:${w}"` : ''}>`; return sfx ? `<div class="sfx">${inp}<span>${sfx}</span></div>` : inp; }
var SEG = (k, opts, full = true, num) => `<div class="seg ${full ? 'full' : ''}" data-segk="${k}" ${num ? 'data-n="1"' : ''}>${opts.map(([v, l, i]) => `<button type="button" data-v="${v}" class="${String(getK(DR, k)) === String(v) ? 'on' : ''}">${i ? ic(i, 13) : ''}${l}</button>`).join('')}</div>`;
var SW = (k, l, i) => `<div class="opt-row line" data-sw="${k}"><span class="ol">${i ? ic(i) : ''}${l}</span><span class="switch ${getK(DR, k) ? 'on' : ''}" role="switch" tabindex="0" aria-checked="${!!getK(DR, k)}"></span></div>`;
var SEC = (ico, t, body, right = '') => `<div class="sec"><div class="sec-h"><span>${ic(ico, 15)}${t}</span>${right}</div><div class="sec-b">${body}</div></div>`;

function panePrice() {
  const c = DR.pricing, cnt = k => PRODUCTS.filter(p => p.cat === k && !p.gone).length;
  return SEC('percent', 'Lãi mặc định', `
    <div class="row3">${F('Lãi', IN('pricing.pct', { t: 'n', type: 'number', sfx: '%' }))}${F('Lãi tối thiểu', IN('pricing.minProfit', { t: 'money', sfx: 'đ' }), 'Giá sau làm tròn luôn lãi ít nhất mức này')}${F('Khi giá nhập đổi', '<div class="c-dd full left" id="cfg_onCost"></div>')}</div>
    <div class="row2">${F('Làm tròn', SEG('pricing.mode', [['nearest', 'Gần nhất'], ['up', 'Lên', 'arrUp'], ['down', 'Xuống', 'arrDn']]))}${F('Bước làm tròn', '<div class="c-dd full left" id="cfg_step"></div>')}</div>
    ${SW('pricing.hideLow', 'Ẩn khi lãi dưới tối thiểu', 'eyeoff')}`) +
    SEC('sliders', 'Thử giá', `
    <div class="row2">${F('Giá nhập', `<div class="sfx"><input id="tryCost" class="inp no-ico tnum" value="6.500" inputmode="numeric" oninput="updateTry()"><span>đ</span></div>`)}${F('Áp quy tắc', '<div class="c-dd full left" id="tryCat"></div>')}</div>
    <div class="pipe" id="pipe"></div><div class="modes" id="modes" data-segk="pricing.mode"></div>`, `<span style="display:inline-flex;gap:4px">${[3000, 6500, 25000, 85000].map(v => `<button class="link-btn tnum" onclick="$('#tryCost').value='${fmtN(v)}';updateTry()">${short(v)}</button>`).join('')}</span>`) +
    SEC('tag', 'Theo danh mục', `<table class="tbl-mini"><thead><tr><th>Danh mục</th><th class="num">Sản phẩm</th><th class="num" style="width:120px">Lãi</th><th class="num" style="width:110px">Mẫu 10.000đ</th></tr></thead><tbody>${CATS.map(k => `<tr><td>${esc(k)}</td><td class="num tnum muted">${cnt(k)}</td><td><div class="sfx"><input class="inp no-ico tnum" type="number" data-k="pricing.cats.${esc(k)}" data-t="pct0" value="${c.cats[k] ?? ''}" placeholder="${c.pct}"><span>%</span></div></td><td class="num tnum" data-cat-prev="${esc(k)}"></td></tr>`).join('')}</tbody></table>`) +
    SEC('users', 'Theo nhóm khách', `<table class="tbl-mini"><thead><tr><th>Nhóm</th><th class="num">Khách</th><th class="num" style="width:120px">Giảm</th></tr></thead><tbody>${GROUPS.map(g => `<tr><td>${g.label}</td><td class="num tnum muted">${USERS.filter(u => u.grp === g.value).length}</td><td>${g.value === 'retail' ? '<div class="num muted">—</div>' : `<div class="sfx"><input class="inp no-ico tnum" type="number" data-k="pricing.groups.${g.value}" data-t="n" value="${c.groups[g.value]}"><span>%</span></div>`}</td></tr>`).join('')}</tbody></table>`) +
    `<div class="impact"><span class="il">${ic('tag')}<span id="impTxt"></span></span><button class="btn btn-ghost btn-sm" id="impBtn" onclick="showDiff()">${ic('eye', 13)}Xem</button></div>`;
}
function paneSup() {
  const days = supDays();
  return SEC('truck', 'Nas Nabi', `
    <div class="row3"><div class="box"><div class="muted" style="font-size:12px">Trạng thái</div><div style="font-weight:500;display:flex;align-items:center;gap:6px;margin-top:2px" id="supSt"><span class="dot live"></span>Kết nối, <span class="tnum">${SUP.latency}ms</span></div></div><div class="box"><div class="muted" style="font-size:12px">Ví nguồn</div><div class="tnum" style="font-weight:500;margin-top:2px;color:${SUP.balance < DR.sup.warnBal ? 'var(--red)' : 'var(--text)'}">${fmt(SUP.balance)}</div></div><div class="box"><div class="muted" style="font-size:12px">Đủ dùng</div><div class="tnum" style="font-weight:500;margin-top:2px">~${Math.floor(days)} ngày</div></div></div>
    ${F('Địa chỉ API', `<div style="display:flex;gap:6px">${IN('sup.url', { ro: true })}<button class="btn btn-ghost btn-sm" style="height:32px" onclick="copyTxt(DR.sup.url)" aria-label="Sao chép">${ic('copy', 13)}</button></div>`)}
    <div class="row2">${F('Shop ID', IN('sup.shopId', { ro: true }))}${F('API key', `<div style="display:flex;gap:6px"><input class="inp no-ico tnum" value="${esc(DR.sup.key)}" readonly aria-label="API key"><button class="btn btn-ghost btn-sm" style="height:32px" onclick="changeKey()">${ic('key', 13)}Đổi</button></div>`, 'Chỉ lưu ở máy chủ, không hiển thị lại')}</div>
    <div class="muted" style="font-size:12px;margin-top:-4px">Đặt lúc ${esc(DR.sup.keyAt)}</div>`, `<button class="btn btn-ghost btn-sm" onclick="testSup(this)">${ic('activity', 13)}Kiểm tra</button>`) +
    SEC('sync', 'Đồng bộ', `
    <div class="row2">${F('Chu kỳ', SEG('sup.poll', [[15, '15s'], [30, '30s'], [60, '1 phút'], [300, '5 phút']], true, 1))}${F('Cảnh báo ví dưới', IN('sup.warnBal', { t: 'money', sfx: 'đ' }))}</div>
    ${SW('sup.hideOut', 'Ẩn khi hết hàng', 'box')}${SW('sup.hideDown', 'Tạm ngừng bán khi nguồn lỗi', 'alert')}`);
}
function paneBank() {
  const b = DR.bank, auto = b.gate === 'auto';
  return `<div style="display:grid;grid-template-columns:1fr 230px;gap:14px;align-items:start" class="bank-grid">` + SEC('bank', 'Tài khoản nhận', `
    ${F('Cổng xác nhận', SEG('bank.gate', [['sepay', 'SePay'], ['casso', 'Casso'], ['auto', 'Auto Bank']]))}
    <div class="row2">${F('Ngân hàng', '<div class="c-dd full left" id="cfg_bank"></div>')}${F('Số tài khoản', IN('bank.stk', { t: 'raw' }))}</div>
    <div class="row2">${F('Chủ tài khoản', IN('bank.owner'))}${F('Hết hạn QR', IN('bank.expire', { t: 'n', type: 'number', sfx: 'giây' }))}</div>
    ${auto ? `<div class="row2">${F('Đăng nhập (SĐT)', IN('bank.bankLogin', { ph: '09xx' }))}${F('Mật khẩu', IN('bank.bankPass', { type: 'password', ph: '••••••••' }))}</div>${F('Browser ID', `<div style="display:flex;gap:6px">${IN('bank.devId', { ph: 'Tự lấy' })}<button class="btn btn-ghost btn-sm" style="height:32px" onclick="DR.bank.devId='vcb_'+Math.random().toString(36).slice(2,12);renderCfg();cfgChanged()">${ic('download', 13)}Lấy</button></div>`)}`
      : `${F('Webhook', `<div style="display:flex;gap:6px"><input class="inp no-ico" value="https://shop.example/api/pay/${b.gate}" readonly aria-label="Webhook"><button class="btn btn-ghost btn-sm" style="height:32px" onclick="copyTxt('https://shop.example/api/pay/${b.gate}')" aria-label="Sao chép">${ic('copy', 13)}</button></div>`)}${F('Token', IN('bank.token', { type: 'password' }))}`}`, `<button class="btn btn-ghost btn-sm" onclick="testBank(this)">${ic('activity', 13)}Kiểm tra</button>`) +
    `<div class="sec"><div class="sec-h"><span>${ic('eye', 15)}Xem trước</span></div><div class="sec-b" style="align-items:center;text-align:center"><div class="qr-wrap" style="width:150px;height:150px;padding:6px;background:#fff;border:1px solid var(--border);border-radius:10px">${qrSvg(77)}</div><div style="font-weight:500" id="bpBank">${esc(b.bank)}</div><div class="tnum" style="font-size:13px" id="bpStk">${esc(b.stk)}</div><div class="muted" style="font-size:12px" id="bpOwner">${esc(b.owner)}</div></div></div></div>`;
}
function paneWallet() {
  const w = DR.wallet;
  return SEC('wallet', 'Nạp tiền', `<div class="row2">${F('Nạp tối thiểu', IN('wallet.minTopup', { t: 'money', sfx: 'đ' }))}${F('Thưởng mặc định', IN('wallet.bonusDef', { t: 'n', type: 'number', sfx: '%' }))}</div>`) +
    SEC('trend', 'Bậc thưởng', `<table class="tbl-mini"><thead><tr><th>Nạp từ</th><th style="width:130px">Thưởng</th><th style="width:40px"></th></tr></thead><tbody>${w.tiers.map((t, i) => `<tr><td><div class="sfx"><input class="inp no-ico tnum" data-k="wallet.tiers.${i}.from" data-t="money" value="${fmtN(t.from)}" inputmode="numeric"><span>đ</span></div></td><td><div class="sfx"><input class="inp no-ico tnum" type="number" data-k="wallet.tiers.${i}.pct" data-t="n" value="${t.pct}"><span>%</span></div></td><td>${kit.del(`DR.wallet.tiers.splice(${i},1);renderCfg();cfgChanged()`, 'Xóa bậc')}</td></tr>`).join('')}</tbody></table>
    <div style="display:flex;align-items:center;justify-content:space-between;gap:10px"><button class="btn btn-ghost btn-sm" onclick="DR.wallet.tiers.push({from:(DR.wallet.tiers.at(-1)?.from||0)*2||100000,pct:(DR.wallet.tiers.at(-1)?.pct||0)+2});renderCfg();cfgChanged()">${ic('plus', 13)}Thêm bậc</button><span class="muted tnum" style="font-size:12px" id="tierPrev"></span></div>`, '');
}
function paneShop() {
  return SEC('bag', 'Thương hiệu', `<div class="row2">${F('Tên cửa hàng', IN('shop.name'))}${F('Khẩu hiệu', IN('shop.slogan'))}</div><div class="row2">${F('Zalo / SĐT', IN('shop.zalo'))}${F('Telegram', IN('shop.tg'))}</div>`) +
    SEC('bell', 'Thông báo trang chủ', `${SW('shop.noticeOn', 'Hiện khi khách vào', 'bell')}${F('Tiêu đề', IN('shop.noticeTitle'))}${F('Nội dung', `<textarea class="inp no-ico" data-k="shop.noticeBody" data-t="s" rows="3" style="height:auto;padding:8px 10px;resize:vertical">${esc(DR.shop.noticeBody)}</textarea>`)}`, `<button class="btn btn-ghost btn-sm" onclick="$('#ntTitle').textContent=DR.shop.noticeTitle;$('#ntBody').textContent=DR.shop.noticeBody;openModal('modalNotice')">${ic('eye', 13)}Xem trước</button>`) +
    SEC('alert', 'Bảo trì', SW('shop.maint', 'Tạm ngừng nhận đơn', 'ban'));
}
function paneTg() {
  const evs = [['order', 'Đơn mới', 'file'], ['fail', 'Đơn lỗi', 'alert'], ['wallet', 'Ví nguồn thấp', 'truck'], ['stock', 'Hết hàng', 'box'], ['cost', 'Giá nhập đổi', 'tag'], ['topup', 'Khách nạp tiền', 'wallet']];
  return SEC('send', 'Bot Telegram', `${SW('tg.on', 'Bật bot', 'send')}<div class="row2">${F('Bot token', IN('tg.token', { type: 'password', ph: '123456:ABC…' }))}${F('Chat ID', IN('tg.chat', { t: 'raw', ph: '-100…' }))}</div>`, `<button class="btn btn-ghost btn-sm" onclick="toast('Đã gửi tin thử')">${ic('send', 13)}Gửi thử</button>`) +
    SEC('bell', 'Sự kiện', `<div class="tg-grid">${evs.map(([k, l, i]) => SW('tg.ev.' + k, l, i)).join('')}</div>`);
}
var PANES = { price: panePrice, sup: paneSup, bank: paneBank, wallet: paneWallet, shop: paneShop, tg: paneTg };
var renderCfg;
var BANKS = ['MB Bank', 'Vietcombank', 'ACB', 'TPBank', 'BIDV', 'Techcombank', 'VPBank', 'Sacombank'];
function cfgGo(k) { S.cfgTab = k; $$('#cfgNav button').forEach(b => b.classList.toggle('on', b.dataset.k === k)); $$('.cfg-pane').forEach(p => p.classList.toggle('on', p.id === 'pane-' + k)); $('#cfgMain').scrollTop = 0; }
var cfgChanged;
var cfgDirty;
var cfgSave;
var cfgReset;
var applyShop;
function bindCfg() {
  const m = $('#cfgMain');
  m.addEventListener('input', e => {
    const el = e.target, k = el.dataset.k; if (!k) return; const t = el.dataset.t; let v = el.value;
    if (t === 'n') v = v === '' ? 0 : +v; else if (t === 'pct0') v = v === '' ? null : +v; else if (t === 'money') { v = parseN(v); const pos = el.value.length - el.selectionStart; el.value = v ? fmtN(v) : ''; const np = Math.max(0, el.value.length - pos); el.setSelectionRange(np, np); }
    setK(DR, k, v); cfgChanged(k);
  });
  m.addEventListener('click', e => {
    const sb = e.target.closest('[data-segk] [data-v]'); if (sb) { const g = sb.closest('[data-segk]'), k = g.dataset.segk; let v = sb.dataset.v; if (g.dataset.n) v = +v; setK(DR, k, v); if (k === 'bank.gate') { renderCfg(); cfgChanged(k); return; } $$(`[data-segk="${k}"]`).forEach(gg => $$('[data-v]', gg).forEach(b => b.classList.toggle('on', String(b.dataset.v) === String(v)))); cfgChanged(k); return; }
    const sw = e.target.closest('[data-sw]'); if (sw) { const k = sw.dataset.sw, v = !getK(DR, k); setK(DR, k, v); setSw($('.switch', sw), v); cfgChanged(k); }
  });
  m.addEventListener('keydown', e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.classList.contains('switch')) { e.preventDefault(); e.target.closest('[data-sw]')?.click(); } });
}
var MODE_L = { nearest: 'Gần nhất', up: 'Lên', down: 'Xuống' };
var updateTry;
var diffs;
var updateImpact;
var showDiff;
var tierPrev;
function testSup(b) { const h = b.innerHTML; b.innerHTML = `<div class="spinner" style="width:12px;height:12px;border-width:2px"></div>Đang thử`; b.disabled = true; setTimeout(() => { SUP.latency = 140 + Math.floor(rand() * 120); b.innerHTML = h; b.disabled = false; updateSupChips(); const s = $('#supSt'); if (s) s.innerHTML = `<span class="dot live"></span>Kết nối, <span class="tnum">${SUP.latency}ms</span>`; toast('Kết nối ổn, ' + SUP.latency + 'ms'); }, 800); }
var testBank;
function changeKey() {
  $('#msgExtra').innerHTML = `<div class="fg" style="margin-bottom:14px"><label>Key mới</label><input id="newKey" class="inp no-ico" type="password" placeholder="psk_…" autocomplete="off"></div>`;
  confirmBox({ title: 'Đổi API key', body: 'Key cũ ngừng hoạt động ngay khi lưu.', ok: 'Lưu key', keepExtra: true, onOk: () => { const v = $('#newKey').value.trim(); if (v.length < 8) { toast('Key không hợp lệ', 1); return; } DR.sup.key = 'psk_••••••••••••' + v.slice(-4); CFG.sup.key = DR.sup.key; DR.sup.keyAt = CFG.sup.keyAt = dt(nowT()); renderCfg(); toast('Đã lưu key'); } }); setTimeout(() => $('#newKey')?.focus(), 80);
}

function applyTheme(t) { document.documentElement.setAttribute('data-theme', t); try { localStorage.setItem('rs_theme', t); } catch (e) { } $('#btnTheme').innerHTML = ic(t === 'dark' ? 'sun' : 'moon'); }
function toggleTheme() { applyTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark'); }
var flagVi = `<span class="flag-ico"><svg viewBox="0 0 24 16" width="17" height="12"><rect width="24" height="16" fill="#da251d"/><polygon points="12.00,3.55 13.08,6.87 16.57,6.87 13.74,8.92 14.82,12.23 12.00,10.18 9.18,12.23 10.26,8.92 7.43,6.87 10.92,6.87" fill="#ff0"/></svg></span>`;
var flagTh = `<span class="flag-ico"><svg viewBox="0 0 24 16" width="17" height="12"><rect width="24" height="16" fill="#a51931"/><rect y="2.67" width="24" height="10.66" fill="#f4f5f8"/><rect y="5.33" width="24" height="5.34" fill="#2d2a4a"/></svg></span>`;
var flagEn = `<span class="flag-ico"><svg viewBox="0 0 24 16" width="17" height="12"><rect width="24" height="16" fill="#012169"/><path d="M0,0 L24,16 M24,0 L0,16" stroke="#fff" stroke-width="3"/><path d="M12,0 V16 M0,8 H24" stroke="#fff" stroke-width="5"/><path d="M12,0 V16 M0,8 H24" stroke="#c8102e" stroke-width="3"/></svg></span>`;

function renderAll() { renderAdmTabs(); if (S.tab === 'admin') admShow(S.adm); renderShop(); renderBuy(); if (S.tab === 'history') renderHist(); }
function initDD() {
  ddInit('langSelect', [{ value: 'vi', label: 'Tiếng Việt', btn: 'VI', icon: flagVi }, { value: 'en', label: 'English', btn: 'EN', icon: flagEn }], 'vi', v => toast(v === 'en' ? 'English (bản mẫu)' : 'Tiếng Việt')); DD.langSelect.filter = false; ddRender('langSelect');
  ddInit('shopCat', [{ value: '', label: 'Tất cả danh mục' }, ...CATS.map(c => ({ value: c, label: c }))], '', renderShop);
  ddInit('shopSort', [{ value: 'hot', label: 'Bán chạy' }, { value: 'pa', label: 'Giá thấp' }, { value: 'pd', label: 'Giá cao' }], 'hot', renderShop);
  ddInit('hSt', [{ value: '', label: 'Tất cả' }, { value: 'DONE', label: 'Hoàn tất' }, { value: 'FAIL', label: 'Lỗi' }, { value: 'REF', label: 'Đã hoàn' }], '', renderHist);
  ddInit('rtSt', [{ value: '', label: 'Tất cả' }, { value: 'DONE', label: 'Hoàn tất' }, { value: 'RUN', label: 'Đang xử lý' }, { value: 'FAIL', label: 'Lỗi' }, { value: 'REF', label: 'Đã hoàn' }], '', renderRecent);
  const oo = () => { oPage = 1; renderOrders(); };
  ddInit('oUser', [{ value: '', label: 'Tất cả khách' }, ...USERS.map(u => ({ value: u.name, label: u.name }))], '', oo);
  ddInit('oPay', [{ value: '', label: 'Thanh toán' }, { value: 'PAID', label: 'Đã TT' }, { value: 'PENDING', label: 'Chờ TT' }, { value: 'EXPIRED', label: 'Hết hạn' }, { value: 'CANCELLED', label: 'Đã hủy' }], '', oo);
  ddInit('oSt', [{ value: '', label: 'Trạng thái' }, { value: 'DONE', label: 'Hoàn tất' }, { value: 'RUN', label: 'Đang xử lý' }, { value: 'FAIL', label: 'Lỗi' }, { value: 'REF', label: 'Đã hoàn' }], '', oo);
  ddInit('oSort', [{ value: 'new', label: 'Mới nhất' }, { value: 'oldest', label: 'Cũ nhất' }, { value: 'amt', label: 'Tiền cao' }, { value: 'pro', label: 'Lãi cao' }], 'new', oo); DD.oSort.filter = false; ddRender('oSort');
  const po = () => { pPage = 1; renderProducts(); };
  ddInit('pCat', [{ value: '', label: 'Danh mục' }, ...CATS.map(c => ({ value: c, label: c }))], '', po);
  ddInit('pStk', [{ value: '', label: 'Tồn kho' }, { value: 'in', label: 'Còn hàng' }, { value: 'low', label: 'Sắp hết' }, { value: 'out', label: 'Hết hàng' }, { value: 'hide', label: 'Đang ẩn' }, { value: 'new', label: 'Mới / hết nguồn' }], '', po);
  ddInit('pSort', [{ value: 'sold', label: 'Bán chạy' }, { value: 'name', label: 'Tên A–Z' }, { value: 'm', label: 'Biên cao' }, { value: 'pa', label: 'Giá thấp' }, { value: 'pd', label: 'Giá cao' }, { value: 'stk', label: 'Tồn thấp' }], 'sold', po); DD.pSort.filter = false; ddRender('pSort');
  ddInit('uGrp', [{ value: '', label: 'Nhóm' }, ...GROUPS], '', renderUsers);
  ddInit('uSt', [{ value: '', label: 'Trạng thái' }, { value: 'online', label: 'Đang online' }, { value: 'offline', label: 'Không online' }, { value: 'blocked', label: 'Đã khóa' }], '', renderUsers);
  ddInit('uFr', [{ value: '', label: 'Đến từ' }, { value: 'gmail', label: 'Gmail' }, { value: 'web', label: 'Tự đến' }], '', renderUsers);
  ddInit('uSort', [{ value: 'new', label: 'Mới nhất' }, { value: 'bal', label: 'Số dư cao' }, { value: 'n', label: 'Nhiều đơn' }, { value: 'spent', label: 'Chi tiêu cao' }], 'new', renderUsers); DD.uSort.filter = false; ddRender('uSort');
  ddInit('xMatch', [{ value: '', label: 'Khớp' }, { value: 'order', label: 'Đơn hàng' }, { value: 'wallet', label: 'Ví' }, { value: 'none', label: 'Chưa khớp' }], '', renderTx);
}
document.addEventListener('click', e => {
  if (!e.target.closest('.drp-wrap')) $('#drpPop').classList.remove('open');
  if (!e.target.closest('.c-dd')) $$('.c-dd.open').forEach(x => x.classList.remove('open'));
  if (!e.target.closest('#rmenu')) $('#rmenu').classList.remove('open');
});
document.addEventListener('keydown', e => {
  const tag = (e.target.tagName || '').toLowerCase(), typing = tag === 'input' || tag === 'textarea';
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openPal(); return; }
  if ($('#palBg').classList.contains('open')) { if (e.key === 'ArrowDown') { e.preventDefault(); palI = (palI + 1) % Math.max(1, palL.length); renderPal(); } else if (e.key === 'ArrowUp') { e.preventDefault(); palI = (palI - 1 + palL.length) % Math.max(1, palL.length); renderPal(); } else if (e.key === 'Enter') { e.preventDefault(); palRun(palI); } else if (e.key === 'Escape') closePal(); return; }
  if (e.key === 'Escape') {
    if ($('#rmenu').classList.contains('open')) { $('#rmenu').classList.remove('open'); return; }
    if ($$('.c-dd.open').length) { $$('.c-dd.open').forEach(x => x.classList.remove('open')); return; }
    const m = $$('.modal-bg.open'); if (m.length) { closeModal(m[m.length - 1].id); return; }
    if ($('#drawerBg').classList.contains('open')) { (window.pgBack || closeDrawer)(); return; }
    $('#drpPop').classList.remove('open');
  }
  if (e.key === '/' && !typing) { const q = S.tab === 'admin' ? { dash: '#rtQ', orders: '#oQ', products: (window.CP && CP.view === 'sources' ? '#cpSQ' : '#cpPQ'), users: '#uQ', tx: '#xQ' }[S.adm] : S.tab === 'shop' ? '#shopQ' : '#hQ'; if (q && $(q)) { e.preventDefault(); $(q).focus(); } }
});
$('#palQ').addEventListener('input', () => { palI = 0; renderPal(); });
$('#sideSeg').addEventListener('click', e => { const b = e.target.closest('button'); if (b) { S.side = b.dataset.v; renderSide(); } });
$('#crSeg').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; crSign = +b.dataset.v; $$('#crSeg button').forEach(x => x.classList.toggle('on', x === b)); crPrev(); });
$('#crBonusRow').addEventListener('click', () => { setSw($('#crBonus'), !isSw($('#crBonus'))); crPrev(); });
$('#bkSeg').addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; bkMode = b.dataset.v; $$('#bkSeg button').forEach(x => x.classList.toggle('on', x === b)); $('#bkRow').style.display = bkMode === 'reset' ? 'none' : ''; $('#bkRow label').textContent = bkMode === 'add' ? 'Cộng thêm' : 'Lãi'; });
$('#tpAmt').addEventListener('input', e => { const el = e.target, v = parseN(el.value); el.value = v ? fmtN(v) : ''; tpPrev(); });
$('#crAmt').addEventListener('input', e => { const el = e.target, v = parseN(el.value); el.value = v ? fmtN(v) : ''; });
window.addEventListener('online', () => $('#netBanner').classList.remove('show'));
window.addEventListener('offline', () => $('#netBanner').classList.add('show'));
