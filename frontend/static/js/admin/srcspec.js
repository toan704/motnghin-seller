'use strict';
(function () {
  const RS = { wait: ['hourglass', 'Đang thử'], good: ['circle-check', 'Ngon'], weak: ['triangle-alert', 'Kém'], scam: ['ban', 'Lừa'] }, W = { good: 3, '': 2, wait: 1, weak: -1, scam: -4 }, memo = new Map();
  const pf = p => { let v = memo.get(p); if (!v) { v = pfOf({ name: p }); if (v.k.startsWith('x-')) v.n = p.charAt(0).toUpperCase() + p.slice(1); memo.set(p, v); } return v; };
  const of = s => (s && s.tags) || [], find = (s, k) => of(s).find(t => pf(t.p).k === k), bad = t => t.r === 'weak' || t.r === 'scam';
  let old = [];
  const SP = window.SPEC = {
    pf, find, k: n => pf(String(n || '')).k,
    score: (s, k) => { const t = k && find(s, k); return t ? W[t.r || ''] : 0; },
    words: s => of(s).map(t => pf(t.p).n).join(' '),
    text: s => { const l = of(s); return l.length ? `<span class="sx-l">${l.map(t => bad(t) ? `<i class="${t.r}">${esc(pf(t.p).n)} ${RS[t.r][1].toLowerCase()}</i>` : esc(pf(t.p).n)).join(', ')}</span>` : ''; },
    tag: (s, k) => { const t = k && find(s, k); if (!t) return ''; const n = pf(t.p).n, c = { good: ['Đã thử, ngon', 'ok'], wait: ['Đang thử ' + n, 'info'], weak: ['Đã thử, kém', 'warn'], scam: ['Đã thử, lừa', 'bad'] }[t.r] || ['Chuyên ' + n, 'info']; return `<span ${t.note ? `data-tip="${esc(t.note)}"` : ''}>${CP.tag(c[0], c[1])}</span>`; },
    form: s => { old = of(s); document.getElementById('spSpec').value = old.map(t => t.p).join(', '); },
    name: el => { const m = /^\s*([^_]+)_(.*)$/.exec(el.value), q = document.getElementById('spSpec'); if (!m) return; el.value = m[1].trim(); q.value = [q.value, m[2]].filter(x => x.trim()).join(', '); },
    value: () => { SP.name(document.getElementById('spName')); const o = new Map(); document.getElementById('spSpec').value.split(/[,;]/).forEach(x => { x = x.trim(); if (!x) return; const k = pf(x).k.replace(/^x-/, ''), t = old.find(y => pf(y.p).k === pf(x).k); if (!o.has(k)) o.set(k, { p: k, r: t && !t.auto ? t.r : '', note: t && !t.auto ? t.note : '' }); }); return [...o.values()]; },
  };
  document.getElementById('spName').addEventListener('change', e => SP.name(e.target));
})();
