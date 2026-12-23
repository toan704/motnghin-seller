'use strict';
window.TSORT = { hooks: [], st: new Map() };
(function () {
  const SEL = '#view-admin table, .drawer table';
  const num = s => { const m = String(s).replace(/\s/g, '').match(/^[+\-↑↓]?[+\-]?[\d.,]+/); if (!m) return null; const t = m[0].replace(/[↑↓]/g, ''); const v = parseFloat(t.replace(/\./g, '').replace(',', '.')); return isNaN(v) ? null : v; };
  const val = td => { if (!td) return ''; if (td.dataset.v !== undefined) return td.dataset.v; return (td.textContent || '').trim(); };
  const sig = t => (t.id || (t.closest('[id]') || {}).id || '') + '|' + [...t.querySelectorAll('thead th')].map(h => h.textContent.trim()).join(',');
  const sortable = th => th && th.tagName === 'TH' && th.textContent.trim() && !th.classList.contains('chk') && !th.classList.contains('act') && !th.querySelector('input,button');
  function mark(t, idx, dir) { t.querySelectorAll('thead th').forEach((h, i) => { h.classList.remove('s-asc', 's-desc'); h.removeAttribute('aria-sort'); if (i === idx && dir) { h.classList.add(dir > 0 ? 's-asc' : 's-desc'); h.setAttribute('aria-sort', dir > 0 ? 'ascending' : 'descending'); } }); }
  function apply(t, idx, dir) {
    const bodies = [...t.tBodies]; if (!bodies.length || t.classList.contains('kh-tg')) return;
    bodies.forEach(b => {
      const rows = [...b.rows].filter(r => r.cells.length > 1 && !r.classList.contains('stk-sum') && !r.classList.contains('kh-gh'));
      if (rows.length < 2) return;
      const keyed = rows.map(r => { const v = val(r.cells[idx]); return { r, v, n: num(v) }; });
      const allNum = keyed.every(k => k.n !== null || k.v === '' || k.v === '—');
      keyed.sort((a, b) => (allNum ? ((a.n ?? -Infinity) - (b.n ?? -Infinity)) : a.v.localeCompare(b.v, 'vi', { numeric: true })) * dir);
      const f = document.createDocumentFragment(); keyed.forEach(k => f.appendChild(k.r)); const tail = rows[rows.length - 1].nextSibling; b.insertBefore(f, tail && tail.parentNode === b ? tail : null);
    });
    mark(t, idx, dir);
  }
  document.addEventListener('click', e => {
    const th = e.target.closest && e.target.closest('thead th'); if (!sortable(th)) return; const t = th.closest('table'); if (!t || !t.matches(SEL)) return;
    const idx = th.cellIndex, s = sig(t), p = TSORT.st.get(s), dir = p && p.idx === idx ? (p.dir === 1 ? -1 : p.dir === -1 ? 0 : 1) : 1;
    const hk = TSORT.hooks.find(h => h.match(t)); if (hk) { const done = hk.run(th.textContent.trim(), dir || 1, t); if (done) { TSORT.st.set(s, { idx, dir: dir || 1 }); return; } }
    if (dir) TSORT.st.set(s, { idx, dir }); else TSORT.st.delete(s);
    if (dir) apply(t, idx, dir); else { mark(t, idx, 0); if (window.renderCfgKeep && false) renderCfgKeep(); }
  });
  let q = 0; const re = () => { q = 0; TSORT.st.forEach((p, s) => document.querySelectorAll(SEL).forEach(t => { if (sig(t) === s && !t.dataset.ts) { t.dataset.ts = 1; if (!TSORT.hooks.find(h => h.match(t))) apply(t, p.idx, p.dir); else mark(t, p.idx, p.dir); } })); };
  new MutationObserver(ms => { if (!TSORT.st.size) return; if (ms.some(m => m.addedNodes.length) && !q) q = requestAnimationFrame(re); }).observe(document.body, { subtree: true, childList: true });
  window.tsortMark = mark;
})();
