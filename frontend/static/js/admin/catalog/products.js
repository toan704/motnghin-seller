'use strict';
(function () {
  const CP = window.CP, $ = CP.$, esc = CP.esc, ic = CP.ic, ST = CP.store;
  const SORTS = [['name_a', 'Tên A đến Z'], ['price_d', 'Giá bán cao nhất'], ['price_a', 'Giá bán thấp nhất'], ['profit_d', 'Lãi cao nhất'], ['profit_a', 'Lãi thấp nhất'], ['trust_d', 'Uy tín cao nhất'], ['cost_a', 'Giá nhập rẻ nhất'], ['chg', 'Giá nhập đổi nhiều nhất'], ['stock_d', 'Tồn nhiều nhất'], ['stock_a', 'Tồn ít nhất'], ['sold', 'Bán chạy nhất']];
  const F = CP.pf = Object.assign({ q: '', st: '', cat: '', sup: 0, sort: 'name_a' }, (() => { try { return JSON.parse(localStorage.getItem('cp_pf') || '{}'); } catch (e) { return {}; } })());
  F.q = ''; if (F.sort === 'name') F.sort = 'name_a';
  const save = () => { try { localStorage.setItem('cp_pf', JSON.stringify({ ...F, q: '' })); } catch (e) { } };
  let vl = null, view = [], sel = null, mounted = false;
  const isMob = () => innerWidth <= 767, rowH = () => isMob() ? 96 : innerWidth <= 1199 ? 60 : 50;
  const ST_IS = { out: p => p.state === 'out', selling: p => p.state === 'selling', nosrc: p => p.state === 'nosrc', off: p => p.state === 'off', loss: p => p.loss, risk: p => p.risk, chg: p => p.src && p.src.d, own: p => p.own, seen: p => p.seen && !p.trial, hid: p => p.on && !p.seen && !p.trial, trial: p => p.trial, paused: p => p.paused && !p.trial };
  const real = () => ST.p.some(p => !p.trial), pool = () => F.st === 'paused' ? ST.p.filter(p => p.paused && !p.trial) : ST.p.filter(p => !p.paused && (F.st === 'trial' || !p.trial || !real()));
  const nf = () => (F.st ? 1 : 0) + (F.cat ? 1 : 0) + (F.sup ? 1 : 0);

  function filtered() {
    const ws = CP.words(F.q); let r = pool().filter(p => {
      if (ws.length && !CP.hit(p._n, ws)) return false;
      if (F.st && !(ST_IS[F.st] || (() => 1))(p)) return false; return (!F.cat || p.cat === F.cat) && (!F.sup || (p.src && p.src.sid === F.sup));
    });
    const by = { name_a: (a, b) => a.name.localeCompare(b.name, 'vi'), name_d: (a, b) => b.name.localeCompare(a.name, 'vi'), price_d: (a, b) => (b.price || 0) - (a.price || 0), price_a: (a, b) => (a.price || 1e12) - (b.price || 1e12),
      profit_d: (a, b) => (b.profit ?? -1e12) - (a.profit ?? -1e12), profit_a: (a, b) => (a.profit ?? 1e12) - (b.profit ?? 1e12), cost_a: (a, b) => (a.src ? a.src.cost : 1e12) - (b.src ? b.src.cost : 1e12), cost_d: (a, b) => (b.src ? b.src.cost : -1) - (a.src ? a.src.cost : -1),
      chg: (a, b) => Math.abs(b.src ? b.src.d : 0) - Math.abs(a.src ? a.src.d : 0), stock_d: (a, b) => b.stock - a.stock, stock_a: (a, b) => a.stock - b.stock, sold: (a, b) => b.sold - a.sold, trust_d: (a, b) => (b.trust ?? -1) - (a.trust ?? -1), trust_a: (a, b) => (a.trust ?? 101) - (b.trust ?? 101) };
    return r.sort(by[F.sort] || by.name_a);
  }

  function row(p) {
    const ws = CP.words(F.q), q = p.src, on = sel.has(p.id);
    return `<div class="cp-r ${on ? 'sel' : ''} ${p.on ? '' : 'dim'}" data-id="${p.id}"><div class="c-sel"><label class="cp-hit" data-tap-ok><input type="checkbox" class="cb" data-sel aria-label="Chọn ${esc(p.name)}" ${on ? 'checked' : ''}></label></div>
<div class="c-main">${CP.logo(p)}<div class="ed-tx"><div class="l1"><button type="button" class="t" data-edit>${CP.hl(p.name, ws)}</button></div><span class="t2">${q ? kit.src(q.sid, 15) + esc(q.name) + (p.n > 1 ? ` +${p.n - 1}` : '') + (p.loss ? ' ' + CP.tag('Bán lỗ', 'bad') : p.lossn ? ' ' + CP.tag(p.lossn + ' nguồn lỗ', 'warn') : p.risk ? ' ' + CP.tag('Nguồn rủi ro', 'warn') : '') : `<span class="cp-low" data-tip="Khách chưa thấy sản phẩm này. Gắn một nguồn vào là tự hiện">Chưa có nguồn</span>`}${p.paused ? ' ' + CP.tag('Tạm dừng', 'mut') : ''}${p.trial ? ' ' + CP.tag('Hàng thử', 'mut') : ''}</span></div></div>
<div class="c-cost num" data-l="Giá nhập">${q ? `<button type="button" class="cp-hb" data-hist="${q.item}" aria-label="Lịch sử giá nhập ${esc(p.name)}" data-tip="Lịch sử giá nhập">${CP.vnd(q.cost)}${CP.dl(q.d)}</button>` : '<span class="cp-mut">—</span>'}</div>
<div class="c-price num" data-l="Giá bán">${p.price ? CP.vnd(p.price) : '<span class="cp-mut">—</span>'}</div><div class="c-profit num" data-l="Lãi">${CP.profit(p.profit == null && p.loss && q ? p.price - q.cost : p.profit)}</div><div class="c-trust num" data-l="Uy tín">${CP.trust(p.trust)}</div><div class="c-stock num" data-l="Tồn">${CP.stock(p.stock, !p.n || p.paused)}</div>
<div class="c-on">${CP.sw(p.on, 'data-on', 'Đang bán ' + p.name)}</div><div class="c-act"><button type="button" class="cp-act" data-menu aria-label="Thao tác với ${esc(p.name)}" aria-haspopup="menu">${ic('ellipsis', 16)}</button></div></div>`;
  }
  const head = () => CP.head('cpPAll', [['name', 'Sản phẩm'], ['cost', 'Giá nhập', 'num'], ['price', 'Giá bán', 'num'], ['profit', 'Lãi mỗi đơn', 'num'], ['trust', 'Uy tín', 'num'], ['stock', 'Tồn', 'num'], ['', 'Bán', 'h-on'], ['', '']], F.sort);
  const clear = () => { F.st = F.cat = ''; F.sup = 0; };
  const combos = () => {
    const cnt = new Map(), nm = new Map(), P0 = ST.p.filter(p => !p.paused && (!p.trial || !real())), n = k => (k === 'trial' || k === 'paused' ? ST.p : P0).filter(ST_IS[k]).length; P0.forEach(p => { if (p.src) { cnt.set(p.src.sid, (cnt.get(p.src.sid) || 0) + 1); nm.set(p.src.sid, p.src.name); } });
    return [{ id: 'sup', ph: 'Nguồn', t: 'Lọc theo nguồn', i: 'truck', items: [[0, 'Mọi nguồn'], ...[...cnt].map(([id, c]) => [id, nm.get(id), c])] },
      { id: 'st', ph: 'Trạng thái', t: 'Lọc theo trạng thái', i: 'funnel', items: [['', 'Mọi trạng thái'], ...[['seen', 'Khách đang thấy'], ['hid', 'Bật mà khách chưa thấy'], ['selling', 'Đang bán'], ['out', 'Hết hàng'], ['risk', 'Nguồn rủi ro'], ['loss', 'Bán lỗ'], ['chg', 'Giá nhập vừa đổi'], ['nosrc', 'Chưa có nguồn'], ['paused', 'Nguồn tạm dừng'], ['off', 'Đang tắt'], ['trial', 'Hàng thử']].map(([k, t]) => [k, t, n(k)]).filter(x => x[2] || x[0] === F.st)] },
      { id: 'cat', ph: 'Danh mục', t: 'Lọc theo danh mục', i: 'layout-grid', items: [['', 'Mọi danh mục'], ...(ST.cats || []).map(c => [c, c, P0.filter(p => p.cat === c).length]).filter(x => x[2])] },
      { id: 'sort', t: 'Sắp xếp', i: 'arrow-up-down', sort: 1, items: SORTS.some(s => s[0] === F.sort) ? SORTS : [[F.sort, 'Theo cột'], ...SORTS] }];
  };

  function paint() {
    if (!mounted) return; view = filtered(); const n = nf();
    const tot = pool().length, tr = F.st === 'trial' || !real() ? 0 : ST.p.filter(p => p.trial).length; $('#cpPCount').textContent = view.length === tot ? CP.num(tot) : CP.num(view.length) + ' / ' + CP.num(tot);
    CP.put($('#cpPTr'), tr ? `<button type="button" class="cp-link" data-trial data-tip="Hàng của bộ dữ liệu thử, khách thật không thấy. Xóa ở Cấu hình, Nhật ký, Dữ liệu thử">${CP.num(tr)} hàng thử đang ẩn</button>` : '');
    CP.put($('#cpPCb'), combos().map(c => CP.combo(c, F[c.id])).join('') + (n ? '<button type="button" class="cp-link" data-clear>Bỏ lọc</button>' : '')); CP.put($('#cpPHead'), head());
    const body = $('#cpPBody');
    if (!ST.loadedP && !ST.p.length) { body.innerHTML = CP.skel(8); vl = null; return; }
    if (!vl || !$('.cp-gs', body)) vl = CP.vlist(body, { rowH, row });
    const em = $('.cp-empty', body); vl.set(view); em && em.remove();
    if (!view.length) body.insertAdjacentHTML('beforeend', ST.p.length ? CP.empty('Không có kết quả', '', '<button type="button" class="btn btn-ghost" data-clear>Bỏ lọc</button>') : CP.empty('Chưa có sản phẩm', 'Chọn mặt hàng ở trang Nguồn rồi gắn vào sản phẩm.', '<button type="button" class="btn btn-primary" data-goto="sources">Mở Nguồn</button>'));
    bulk();
  }
  function bulk() {
    const n = sel.size(), b = $('#cpPBulk'); b.classList.toggle('show', n > 0); $('#cpPBody').classList.toggle('pad', n > 0);
    $('#cpPSel').innerHTML = '<span class="cp-lbl">Đã chọn </span>' + n; const a = $('#cpPAll'); if (a) { const k = view.filter(p => sel.has(p.id)).length; a.checked = k > 0 && k === view.length; a.indeterminate = k > 0 && k < view.length; }
  }

  async function bulkAct(action, value) {
    const ids = [...sel.set]; if (!ids.length) return;
    const go = async () => { const r = await CP.act(() => CP.api('POST', '/api/admin/products/bulk', { ids, action, value }), action === 'delete' ? 'Đã xóa ' + ids.length + ' sản phẩm' : 'Đã cập nhật ' + ids.length + ' sản phẩm'); if (r) { if (action === 'delete') sel.clear(); CP.loadProducts(true); } };
    if (action === 'delete') confirmBox({ title: 'Xóa ' + ids.length + ' sản phẩm?', body: 'Sản phẩm đã có đơn sẽ được lưu trữ, còn lại bị xóa. Mặt hàng nguồn vẫn còn ở trang Nguồn.', ok: 'Xóa', danger: true, onOk: go }); else go();
  }

  function rowMenu(btn, id) {
    const p = ST.byP.get(id); if (!p) return;
    CP.menuPop(btn, [{ a: 'edit', i: 'pencil', t: 'Sửa' }, { a: 'attach', i: 'plus', t: 'Thêm nguồn' }, { a: 'stock', i: 'key', t: 'Nhập tài khoản' }, { a: 'link', i: 'link', t: 'Sao chép liên kết' }, '-', { a: 'del', i: 'trash', t: 'Xóa', danger: true }], a => {
      if (a === 'edit') CP.editProduct(id); else if (a === 'attach') CP.editProduct(id, 'pick'); else if (a === 'stock') CP.editProduct(id, 'stock'); else if (a === 'link') copyTxt(SITE() + '/#shop/' + id);
      else if (a === 'del') confirmBox({ title: 'Xóa ' + p.name + '?', body: 'Sản phẩm đã có đơn sẽ được lưu trữ. Mặt hàng nguồn vẫn còn ở trang Nguồn.', ok: 'Xóa', danger: true, onOk: async () => { if (await CP.act(() => CP.api('DELETE', '/api/admin/products/' + id), 'Đã xóa sản phẩm')) CP.loadProducts(true); } });
    });
  }

  async function toggle(p, sw) {
    const to = p.on ? 0 : 1; p.on = to; p.state = !to ? 'off' : (!p.n ? 'nosrc' : (p.stock > 0 ? 'selling' : 'out')); sw.classList.toggle('on', !!to); sw.setAttribute('aria-checked', !!to);
    const r = await CP.act(() => CP.api('PUT', '/api/admin/products/' + p.id, { enabled: to })); if (!r) { p.on = to ? 0 : 1; paint(); } else CP.loadProducts(true);
  }

  CP.mountProducts = el => {
    sel = CP.selection(() => bulk());
    el.innerHTML = `<div class="card cp-card cp-pg"><div class="cp-hdr"><h2>Sản phẩm</h2><span class="ed-cnt" id="cpPCount"></span><div class="cp-search">${ic('search', 16)}<input id="cpPQ" type="text" placeholder="Tìm sản phẩm" aria-label="Tìm sản phẩm" autocomplete="off"></div><div class="cp-cbs" id="cpPCb"></div>
<div class="cp-tools"><span id="cpPTr"></span><button type="button" class="btn btn-ghost" data-guard>${ic('shield-check', 16)}<span>Quy tắc</span></button><button type="button" class="btn ed-add" data-goto="sources">${ic('truck', 16)}<span>Nguồn</span></button></div></div>
<div class="cp-grid"><div class="cp-gh" id="cpPHead"></div><div class="cp-gb" id="cpPBody"></div></div>
<div class="cp-bulk" id="cpPBulk"><b id="cpPSel"></b><span class="cp-fill"></span><button type="button" class="btn btn-ghost" data-b="rule" aria-haspopup="menu">${ic('percent', 16)}<span class="cp-lbl">Giá bán</span></button><button type="button" class="btn btn-ghost" data-b="set" aria-haspopup="menu">${ic('settings', 16)}<span class="cp-lbl">Thiết lập</span></button><button type="button" class="btn btn-ghost" data-b="show">${ic('circle-play', 16)}<span class="cp-lbl">Bật bán</span></button><button type="button" class="btn btn-ghost" data-b="hide">${ic('circle-pause', 16)}<span class="cp-lbl">Tắt bán</span></button><button type="button" class="btn btn-ghost cp-tx-del" data-b="delete" aria-label="Xóa">${ic('trash', 16)}<span class="cp-lbl">Xóa</span></button><button type="button" class="cp-act" data-b="clear" aria-label="Bỏ chọn">${ic('x', 16)}</button></div></div>`;
    mounted = true;
    $('#cpPQ').addEventListener('input', CP.debounce(e => { F.q = e.target.value; paint(); }, 120));
    el.addEventListener('click', e => {
      const t = e.target; if (t.closest('.cp-hit') && t.tagName !== 'INPUT') return; const r = t.closest('.cp-r'), g = t.closest('[data-goto]'), b = t.closest('[data-b]'), so = t.closest('[data-srt]');
      if (t.closest('[data-trial]')) { F.st = 'trial'; save(); paint(); return; }
      if (t.closest('[data-clear]')) { clear(); F.q = $('#cpPQ').value = ''; save(); paint(); return; }
      if (g) { CP.setView('sources'); return; } const gq = t.closest('[data-guard]'); if (gq) { CP.menuPop(gq, [{ a: 'sell', i: 'percent', t: 'Quy tắc giá bán' }, { a: 'buy', i: 'shield-check', t: 'Quy tắc mua hàng' }], a => a === 'sell' ? CP.rules() : CP.guard()); return; }
      const cb = t.closest('[data-cb]'); if (cb) { const k = cb.dataset.cb; CP.comboPop(cb, combos().find(c => c.id === k), F[k], v => { F[k] = k === 'sup' ? +v : v; save(); paint(); }); return; }
      const hs = t.closest('[data-hist]'); if (hs) { CP.history(hs, +hs.dataset.hist); return; }
      if (so) { F.sort = CP.nextSort(F.sort, so.dataset.srt); save(); paint(); return; }
      if (b) { const a = b.dataset.b; if (a === 'set') { CP.menuPop(b, [...CP.SHOWQ.map(([k, t, i]) => ({ a: 'qty:' + k, i, t })), '-', ...CP.WAYS.map(([k, t, i]) => ({ a: 'route:' + k, i, t }))], v => bulkAct(...v.split(':'))); return; } if (a === 'rule') { CP.api('GET', '/api/admin/cat/rules').then(D => CP.menuPop(b, [{ a: '', i: 'percent', t: 'Quy tắc chung' }, ...D.rules.map(r => ({ a: r.id, i: 'percent', t: r.name })), '-', { a: '+', i: 'plus', t: 'Thêm quy tắc' }], v => { if (v === '+') CP.ruleEdit('new', { ...D, products: D.products.map(p => sel.has(p.id) ? { ...p, rid: 'new', own: '' } : p) }, () => sel.clear()); else bulkAct('rule', v); })).catch(CP.fail); return; } if (a === 'clear') sel.clear(); else bulkAct(a === 'show' ? 'show' : a === 'hide' ? 'hide' : 'delete'); if (a === 'clear') paint(); return; }
      if (t.id === 'cpPAll') { t.checked ? sel.add(view.map(p => p.id)) : sel.clear(); vl && vl.repaint(); return; }
      if (!r) return; const id = +r.dataset.id, p = ST.byP.get(id); if (!p) return;
      if (t.closest('[data-sel]')) { sel.toggle(id, e.shiftKey, view.map(x => x.id)); vl.repaint(); return; }
      if (t.closest('.c-on')) { toggle(p, r.querySelector('[data-on]')); return; }
      if (t.closest('[data-menu]')) { rowMenu(t.closest('[data-menu]'), id); return; }
      CP.editProduct(id);
    });
    el.addEventListener('keydown', e => { const s = e.target.closest && e.target.closest('[data-on]'); if (s && (e.key === ' ' || e.key === 'Enter')) { e.preventDefault(); s.click(); } });
    CP.sub(w => { if (w !== 'p') return; sel.prune(new Set(ST.p.map(p => p.id))); if (CP.view === 'products') paint(); });
    addEventListener('resize', CP.debounce(() => { vl && vl.repaint(); }, 150));
    paint();
  };
  CP.paintProducts = paint;
  CP.productsFilterSup = id => { F.sup = id; F.st = ''; save(); if (mounted) paint(); };
})();
