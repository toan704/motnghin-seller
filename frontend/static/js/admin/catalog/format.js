'use strict';
(function () {
  const CP = window.CP = window.CP || {};
  const ESC = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  CP.esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ESC[c]);
  CP.$ = (s, r) => (r || document).querySelector(s);
  CP.$$ = (s, r) => [...(r || document).querySelectorAll(s)];
  CP.num = n => String(Math.round(n || 0)).replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  CP.vnd = n => n == null ? '—' : CP.num(n) + 'đ';
  CP.signed = n => n == null ? '—' : (n > 0 ? '+' : n < 0 ? '-' : '') + CP.vnd(Math.abs(n));
  CP.norm = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').toLowerCase();
  CP.words = q => CP.norm(q).split(/\s+/).filter(Boolean);
  CP.hit = (hay, ws) => { for (let i = 0; i < ws.length; i++) if (hay.indexOf(ws[i]) < 0) return false; return true; };
  CP.hl = (text, ws) => {
    text = String(text || ''); if (!ws || !ws.length) return CP.esc(text);
    let n = '', map = [];
    for (let i = 0; i < text.length; i++) { const c = CP.norm(text[i]); for (let k = 0; k < c.length; k++) { n += c[k]; map.push(i); } }
    const mk = new Uint8Array(text.length);
    for (const w of ws) { let p = 0; while ((p = n.indexOf(w, p)) >= 0) { for (let k = p; k < p + w.length; k++) mk[map[k]] = 1; p += w.length; } }
    let out = '', on = false;
    for (let i = 0; i < text.length; i++) { if (mk[i] && !on) { out += '<mark class="cp-hl">'; on = true; } if (!mk[i] && on) { out += '</mark>'; on = false; } out += CP.esc(text[i]); }
    return on ? out + '</mark>' : out;
  };
  CP.debounce = (f, ms) => { let t = 0; const g = (...a) => { clearTimeout(t); t = setTimeout(() => f(...a), ms); }; g.now = (...a) => { clearTimeout(t); f(...a); }; return g; };
  CP.ago = t => { if (!t) return '—'; const d = Math.max(0, Date.now() / 1000 - t); return d < 60 ? 'Vừa xong' : d < 3600 ? Math.floor(d / 60) + ' phút trước' : d < 86400 ? Math.floor(d / 3600) + ' giờ trước' : Math.floor(d / 86400) + ' ngày trước'; };

  const ic = (n, s) => (typeof window.ic === 'function' ? window.ic(n, s || 14) : '');
  CP.ic = ic;

  const LG = new Map();
  CP.logo = p => {
    const k = (p.name || '') + '|' + (p.img || '') + '|' + (p.icon || ''); let v = LG.get(k);
    if (v === undefined) {
      let inner = ''; const u = p.img || (/^\/uploads\//.test(p.icon || '') ? p.icon : '');
      if (u) inner = `<img src="${CP.esc(u)}" alt="" loading="lazy">`;
      else if (window.pfOf && window.pfLogo) { try { const pf = window.pfOf({ name: p.name }); if (pf && (pf.icon || pf.src || pf.d)) inner = window.pfLogo(pf, 22); } catch (e) { } }
      if (!inner) inner = ic('package', 16);
      v = `<span class="cp-lg">${inner}</span>`; if (LG.size > 2000) LG.clear(); LG.set(k, v);
    }
    return v;
  };
  CP.dl = d => d ? `<span class="cp-dl ${d > 0 ? 'cp-up' : 'cp-dn'}">${ic(d > 0 ? 'arrow-up' : 'arrow-down', 12)}${CP.vnd(Math.abs(d))}</span>` : '';
  CP.sw = (on, attrs, label) => `<span class="switch ${on ? 'on' : ''}" role="switch" tabindex="0" aria-checked="${!!on}" aria-label="${CP.esc(label)}" ${attrs || ''}></span>`;
  CP.profit = n => n == null ? '<span class="cp-mut">—</span>' : `<span class="${n > 0 ? 'cp-pos' : n < 0 ? 'cp-neg' : 'cp-mut'}">${CP.signed(n)}</span>`;
  CP.stock = (n, none) => none ? '<span class="cp-mut">—</span>' : n <= 0 ? '<span class="cp-out">Hết</span>' : `<span class="${n < 5 ? 'cp-low' : ''}">${n}</span>`;

  CP.roundStep = (v, mode, step) => {
    step = Math.max(1, Math.floor(step) || 1); const q = v / step;
    if (mode === 'down') return Math.floor(q + 1e-9) * step;
    if (mode === 'nearest') return Math.floor(q + .5) * step;
    if (mode === 'nine') { const tail = Math.floor(step / 10); return Math.ceil((v + tail) / step - 1e-9) * step - tail; }
    return Math.ceil(q - 1e-9) * step;
  };
  CP.calc = (cost, pct, rule) => {
    let price = CP.roundStep(cost * (1 + pct / 100), rule.mode, rule.step);
    if (price - cost < (rule.min_profit || 0)) price = CP.roundStep(cost + rule.min_profit, rule.mode !== 'nine' ? 'up' : 'nine', rule.step);
    return price;
  };

  CP.applyRule = (cost, r, pr) => {
    const rule = { mode: pr.mode, step: pr.step, min_profit: r.min_profit };
    if (r.kind === 'add') { const p = CP.roundStep(cost + r.add, pr.mode, pr.step); return p - cost < r.min_profit ? CP.calc(cost, 0, rule) : p; }
    let pct = r.pct; if (r.kind === 'tier' && r.tiers.length) { pct = r.tiers[0].pct; r.tiers.forEach(t => { if (cost >= t.from) pct = t.pct; }); }
    return CP.calc(cost, pct, rule);
  };
  CP.pctTx = n => String(n).replace('.', ',') + '%';
  CP.ruleTx = r => r.kind === 'add' ? 'Cộng ' + CP.vnd(r.add) : r.kind === 'tier' && r.tiers.length ? (r.tiers.length > 1 ? `Lãi ${CP.pctTx(r.tiers[0].pct)} đến ${CP.pctTx(r.tiers[r.tiers.length - 1].pct)}` : 'Lãi ' + CP.pctTx(r.tiers[0].pct)) : 'Lãi ' + CP.pctTx(r.pct);

  CP.toast = (msg, err, undo) => {
    if (!undo) { if (typeof toast === 'function') toast(msg, err); return; }
    const t = document.getElementById('toast'); if (!t) return;
    t.className = 'toast show'; t.innerHTML = ic('check', 14) + '<span>' + CP.esc(msg) + '</span><button type="button" class="cp-undo">Hoàn tác</button>';
    t.querySelector('.cp-undo').onclick = () => { t.className = 'toast'; undo(); };
    clearTimeout(CP._tt); CP._tt = setTimeout(() => { t.className = 'toast'; }, 5000);
  };
})();
