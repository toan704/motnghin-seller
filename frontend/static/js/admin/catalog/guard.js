'use strict';
(function () {
  const CP = window.CP, $ = CP.$, esc = CP.esc, ic = CP.ic;
  const LIM = [['src_jump', 'Giá nhập tăng quá', '%', 'So với giá trung bình 7 ngày'], ['src_fail', 'Giao lỗi từ', '%', 'Trong 30 ngày, không tính lỗi hết tiền ví'], ['sup_rate', 'Bảo hành từ', '%', 'Trong 30 ngày'], ['src_min', 'Chấm điểm khi đủ', 'đơn', 'Ít hơn thì chưa xếp hạng uy tín']];
  CP.guardPanel = async (host, o) => {
    const m = { el: host };
    host.innerHTML = CP.skel(6);
    let D, tm = 0, dirty = {}, touched = false;
    const load = () => CP.api('GET', '/api/admin/cat/guard');
    try { D = await load(); } catch (e) { CP.fail(e); o.fail && o.fail(); return; }
    const ways = () => CP.WAYS.map(([k, t, i, d]) => `<button type="button" role="radio" aria-checked="${D.route === k}" class="ed-way ${D.route === k ? 'on' : ''}" data-way="${k}"><span class="h">${ic(i, 16)}<span>${t}</span></span><span class="n">${d}</span></button>`).join('');
    const acts = () => [['warn', 'Vẫn mua', 'circle-play'], ['skip', 'Tự bỏ qua', 'shield-check']].map(([k, t, i]) => `<button type="button" role="radio" aria-checked="${D.cfg.src_act === k}" class="ed-way ${D.cfg.src_act === k ? 'on' : ''}" data-act="${k}"><span class="h">${ic(i, 16)}<span>${t}</span></span></button>`).join('');
    const hits = s => D.hits.filter(h => h.sup === s.name).length;
    const sups = () => D.sups.map(s => `<div class="ed-row"><div class="ed-nm"><span class="ed-ic">${kit.src(s.id, 24)}</span><div class="ed-tx"><div class="l1"><span class="t">${esc(s.name)}</span>${s.err ? CP.tag('Mất kết nối', 'bad') : s.low ? CP.tag('Ví sắp hết', 'warn') : ''}</div></div></div><span class="num">${CP.trust(s.tr)}</span><span class="num">${CP.okr({ ...s, fl: [] })}</span><span class="num">${CP.war({ ...s, fl: [] })}</span><span class="num">${CP.num(s.qty)}</span><span class="num ${s.low ? 'cp-low' : ''}">${s.local ? '<span class="cp-mut">—</span>' : CP.vnd(s.balance)}</span><span class="num ${hits(s) ? 'cp-neg' : 'cp-mut'}">${hits(s) || '—'}</span></div>`).join('');
    const over = () => D.hits.length ? D.hits.map(h => `<button type="button" class="ed-row gd-h" data-gp="${h.pid}"><span class="ed-tx"><span class="t">${esc(h.p)}</span><span class="t2">${esc(h.sup)}</span></span><span>${CP.tag(CP.RISK[h.f], 'bad')}</span><span class="num">${h.block ? 'Đang chặn' : 'Vẫn mua'}</span></button>`).join('') : `<div class="gd-z">${ic('circle-check', 16)}Không có mặt hàng nào vượt giới hạn</div>`;
    const live = () => { CP.put($('#gdS', m.el), sups()); CP.put($('#gdH', m.el), over()); CP.put($('#gdW', m.el), ways()); CP.put($('#gdA', m.el), acts()); };
    host.innerHTML = `<section><h3>Mua từ nguồn nào trước</h3><div class="ed-ways" id="gdW" role="radiogroup" aria-label="Mua từ nguồn nào trước"></div></section>
<section class="gd-2"><div><h3>Khi nguồn vượt giới hạn</h3><div class="ed-ways two" id="gdA" role="radiogroup" aria-label="Khi nguồn vượt giới hạn"></div></div><div class="gd-l">${LIM.map(([k, t, u, d]) => `<div class="ed-f"><label for="gd_${k}" data-tip="${d}">${t}</label><div class="ed-sfx"><input id="gd_${k}" data-k="${k}" inputmode="numeric" autocomplete="off" value="${D.cfg[k]}"><span>${u}</span></div></div>`).join('')}</div></section>
<section><h3>Các nguồn trong 30 ngày</h3><div class="ed-tbl gs"><div class="ed-th"><span>Nguồn</span><span class="num">Uy tín</span><span class="num">Giao đủ</span><span class="num">Bảo hành</span><span class="num">Đã mua</span><span class="num">Tiền trong ví</span><span class="num">Vượt giới hạn</span></div><div id="gdS"></div></div></section>
<section><h3>Mặt hàng đang vượt giới hạn</h3><div class="ed-tbl gh"><div id="gdH"></div></div></section>`;
    live();
    const push = () => { clearTimeout(tm); tm = setTimeout(async () => { const b = dirty; dirty = {}; touched = true; const r = await CP.act(() => CP.api('PUT', '/api/admin/settings', b)); if (!r) return; const n = await load().catch(() => null); if (n && m.el.isConnected) { D = n; live(); o.saved && o.saved(); } }, 600); };
    m.el.addEventListener('input', e => { const k = e.target.dataset.k; if (!k) return; const v = +(e.target.value = e.target.value.replace(/\D/g, '').slice(0, 3)); if (!v) return; D.cfg[k] = v; (dirty.risk = dirty.risk || {})[k] = v; push(); });
    m.el.addEventListener('change', e => { const k = e.target.dataset.k; if (k) e.target.value = D.cfg[k]; });
    m.el.addEventListener('click', e => {
      const w = e.target.closest('[data-way]'), a = e.target.closest('[data-act]'), p = e.target.closest('[data-gp]');
      if (w) { D.route = w.dataset.way; dirty.pricing = { routing: { order: 'priority', cheap: 'cheapest', trust: 'trusted' }[D.route] }; live(); push(); }
      else if (a) { D.cfg.src_act = a.dataset.act; (dirty.risk = dirty.risk || {}).src_act = D.cfg.src_act; live(); push(); }
      else if (p) o.open ? o.open(+p.dataset.gp) : CP.editProduct(+p.dataset.gp);
    });
    return async () => { if (Object.keys(dirty).length) { clearTimeout(tm); await CP.act(() => CP.api('PUT', '/api/admin/settings', dirty)); touched = true; } return touched; };
  };
  CP.guard = async done => {
    const m = CP.modal('gd', CP.mhdr('Quy tắc mua hàng') + `<div class="gd-b"></div><div class="cp-mf"><span class="cp-fill"></span><span class="cp-hint" id="gdOk" aria-live="polite"></span><button type="button" class="btn btn-ghost" data-x>${ic('x', 16)}<span>Đóng</span></button></div>`);
    let flush = null; m.onClose = async () => { if (flush && await flush()) { CP.syncAll(true); done && done(); } };
    flush = await CP.guardPanel($('.gd-b', m.el), { fail: () => m.close(true), saved: () => { $('#gdOk', m.el).textContent = 'Đã lưu'; }, open: id => { m.close(true); if (!CP.edCur) CP.editProduct(id); } });
  };
})();
