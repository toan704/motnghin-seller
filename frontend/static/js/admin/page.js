(function () {
  let st = [];
  const bg = () => document.getElementById('drawerBg'), adm = () => window.S && S.tab === 'admin';
  const label = el => el.querySelectorAll('table:not(.acct)').forEach(tb => { const h = [...tb.querySelectorAll('thead th')].map(x => x.textContent.trim()); tb.classList.add('pg-t'); tb.classList.toggle('nohead', !h.length); if (h.length) tb.querySelectorAll('tbody tr').forEach(r => [...r.children].forEach((c, i) => { if (h[i] && c.colSpan === 1) c.dataset.l = h[i]; })); });
  const open0 = window.openDrawer, close0 = window.closeDrawer;
  window.openDrawer = function (html) {
    open0(html); const B = bg(), a = adm(); B.classList.toggle('pp', a); if (!a) return; const d = document.getElementById('drawer'); d.setAttribute('role', 'dialog'); d.setAttribute('aria-modal', 'true');
    const h = B.querySelector('.dw-hdr'); if (h && st.length > 1) h.insertAdjacentHTML('afterbegin', `<button type="button" class="icon-btn pg-back" onclick="pgBack()" aria-label="Quay lại">${ic('arrow-left', 17)}</button>`);
    label(B);
  };
  window.closeDrawer = function () { st = []; close0(); };
  window.pgNote = (key, fn) => { if (!bg().classList.contains('open')) st = []; const i = st.findIndex(x => x.key === key); if (i >= 0) st.length = i; st.push({ key, fn }); };
  window.pgBack = function () { st.pop(); const p = st.pop(); if (p) p.fn(); else window.closeDrawer(); };
  window.pgLabel = () => label(bg());
  window.PP = {
    row: (l, v, sub, tone, k) => `<div class="pp-r ${tone ? 't-' + tone : ''}" ${k ? `data-k="${k}" role="button" tabindex="0"` : ''}><span>${l}</span><b class="tnum">${v}</b>${sub ? `<small class="tnum">${sub}</small>` : ''}</div>`,
    group: (t, rows, note) => `<section class="pp-g">${t ? `<h4>${t}${note ? `<small>${note}</small>` : ''}</h4>` : ''}${rows.filter(Boolean).join('')}</section>`,
    body: (aside, main) => `<div class="dw-body pp-b"><aside class="pp-a">${aside}</aside><div class="pp-m">${main}</div></div>`,
    chart: on => on ? '<div class="pp-c"><div class="bz-a" id="bzD"></div><footer id="bzDf"></footer></div>' : '',
    tabs: (id, l, cur, fn) => l.length < 2 ? `<h4 class="pp-h">${l[0][1]}</h4>` : `<div class="utabs bz-t pp-tb" id="${id}" role="tablist">${l.map(t => `<button type="button" role="tab" data-t="${t[0]}" class="${t[0] === cur ? 'on' : ''}" aria-selected="${t[0] === cur}" onclick="${fn}('${t[0]}')">${t[1]}</button>`).join('')}</div>`,
    tabOn: (id, t) => document.querySelectorAll(`#${id} button`).forEach(b => { const on = b.dataset.t === t; b.classList.toggle('on', on); b.setAttribute('aria-selected', on); }),
    table: (h, rows, cls) => `<table class="tbl-mini ${cls || ''}"><thead><tr>${h.map(x => `<th class="${x[1] ? 'num' : ''}">${x[0]}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table>`,
    none: t => `<p class="pp-0">${t}</p>`,
    draw(trend, first) { const F = { rev: fmt, profit: fmt, bal: fmt, qty: fmtN }, go = k => { document.querySelectorAll('#drawer .pp-r[data-k]').forEach(e => e.classList.toggle('on', e.dataset.k === k)); bzChart('bzD', 'bzDf', trend, k, F[k], 150); }; document.querySelectorAll('#drawer .pp-r[data-k]').forEach(e => { e.onclick = () => go(e.dataset.k); e.onkeydown = v => { if (v.key === 'Enter') go(e.dataset.k); }; }); go(first); }
  };
  const go0 = window.go; window.go = function () { if (bg().classList.contains('pp') && bg().classList.contains('open')) window.closeDrawer(); return go0.apply(this, arguments); };
})();
