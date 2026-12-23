'use strict';
(function () {
  const CP = window.CP, esc = CP.esc, ic = CP.ic;
  const dt = t => { const d = new Date(t * 1000), p = n => String(n).padStart(2, '0'); return p(d.getDate()) + '/' + p(d.getMonth() + 1) + ' ' + p(d.getHours()) + ':' + p(d.getMinutes()); };
  function chart(pts) {
    const W = 340, H = 96, pad = 8, mn = Math.min(...pts), mx = Math.max(...pts), r = (mx - mn) || 1;
    const xy = pts.map((v, i) => [pad + (pts.length === 1 ? (W - 2 * pad) / 2 : i * (W - 2 * pad) / (pts.length - 1)), H - pad - ((v - mn) / r) * (H - 2 * pad)]);
    const line = xy.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' ');
    const area = `${pad},${H - pad} ${line} ${xy[xy.length - 1][0].toFixed(1)},${H - pad}`;
    const up = pts[pts.length - 1] > pts[0], col = pts.length < 2 ? 'var(--muted)' : up ? 'var(--red)' : 'var(--green)';
    return `<svg class="cp-chart" viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="Biểu đồ giá nhập"><polygon points="${area}" fill="${col}" opacity=".08"/><polyline points="${line}" fill="none" stroke="${col}" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"/>${xy.map(p => `<circle cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="2" fill="${col}"/>`).join('')}</svg>`;
  }
  CP.history = async (btn, iid) => {
    const el = CP.pop(btn, `<div class="cp-pb">${CP.skel(4)}</div>`, 'hist'); if (!el) return;
    let d; try { d = await CP.api('GET', '/api/admin/cat/history/' + iid); } catch (e) { CP.closePop(); CP.fail(e); return; }
    if (!el.isConnected) return;
    const ch = d.changes.slice(0, 20), asc = ch.slice().reverse(), pts = asc.length ? [asc[0].old_cost, ...asc.map(c => c.new_cost)] : [d.item.cost];
    const mn = Math.min(...pts, d.item.cost), mx = Math.max(...pts, d.item.cost);
    el.innerHTML = `<div class="cp-pb"><div class="cp-hh"><b>${esc(d.item.title)}</b><span>${esc(d.item.sup)}</span></div>
<div class="cp-three"><div class="cp-k2"><span>Hiện tại</span><b>${CP.vnd(d.item.cost)}</b></div><div class="cp-k2"><span>Thấp nhất</span><b class="cp-pos">${CP.vnd(mn)}</b></div><div class="cp-k2"><span>Cao nhất</span><b class="cp-neg">${CP.vnd(mx)}</b></div></div>
${pts.length > 1 ? chart(pts) : '<div class="cp-hint">Giá chưa thay đổi lần nào</div>'}
<div class="cp-hl-list">${ch.slice(0, 6).map(c => { const x = c.new_cost - c.old_cost; return `<div class="cp-li2"><span class="cp-mut">${dt(c.at)}</span><span>${CP.vnd(c.old_cost)} → ${CP.vnd(c.new_cost)}</span>${CP.dl(x)}</div>`; }).join('')}</div></div>`;
  };
})();
