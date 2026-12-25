'use strict';
(function () {
  const CP = window.CP, $ = CP.$, esc = CP.esc, ic = CP.ic, ST = CP.store;
  const SORTS = [['rel', 'Đề xuất'], ['cost', 'Giá nhập rẻ nhất'], ['trust', 'Uy tín cao nhất'], ['stock', 'Tồn nhiều nhất']];
  const foot = (id, label, info, i) => `<span class="ed-ft" id="${id}">${info}</span><button type="button" class="btn btn-ghost" data-back>${ic('chevron-left', 16)}<span>Quay lại</span></button><button type="button" class="btn btn-primary" id="${id}Go" disabled>${ic(i, 16)}<span>${label}</span></button>`;

  CP.edPick = E => {
    const { m, S, id } = E, F = { q: '', sup: 0, inst: 1, free: 1, sort: 'rel', spec: '' }, picked = new Set(); let vl = null, view = [];
    const local = i => { const s = ST.bySup.get(i.sid); return s && s.kind === 'local'; };
    const pk = () => SPEC.k(S.name), sp = i => SPEC.score(ST.bySup.get(i.sid), pk()), same1 = i => i._pf === pk();
    const nf = () => (F.sup ? 1 : 0) + (F.spec ? 1 : 0) + (F.inst ? 0 : 1) + (F.free ? 0 : 1) + (F.sort !== 'rel' ? 1 : 0);
    function list() {
      const ws = CP.words(F.q), own = new Set(S.src.map(s => s.item)), g = CP.words((S.name.split(/\s+/)[0] || ''));
      const r = ST.i.filter(i => !local(i) && (!ws.length || CP.hit(i._n, ws)) && (!F.sup || i.sid === F.sup) && (!F.spec || (same1(i) && (F.spec === 'spec' ? sp(i) > 0 : (SPEC.find(ST.bySup.get(i.sid), pk()) || {}).r === 'good'))) && (!F.inst || i.stock > 0 || own.has(i.id)) && (!F.free || !i.pid || i.pid === id || own.has(i.id)));
      const by = { rel: (a, b) => (own.has(b.id) - own.has(a.id)) || (!ws.length && g.length ? CP.hit(b._n, g) - CP.hit(a._n, g) : 0) || same1(b) - same1(a) || (same1(a) && same1(b) ? sp(b) - sp(a) : 0) || a.cost - b.cost, cost: (a, b) => a.cost - b.cost, stock: (a, b) => b.stock - a.stock, trust: (a, b) => (b.tr ?? -1) - (a.tr ?? -1) };
      return r.sort(by[F.sort]).map(i => Object.assign(i, { _own: own.has(i.id) }));
    }
    let best = {};
    function row(i) {
      const ws = CP.words(F.q), on = i._own || picked.has(i.id), pr = E.price(), far = !i._own && i.pid && i.pid !== id;
      const st = same1(i) ? SPEC.tag(ST.bySup.get(i.sid), i._pf) : '', tg = (i.fl.length && sp(i) > 0 ? '' : st) + (i._own ? CP.tag('Đã gắn', 'mut') : '') + (i.fl.length ? CP.tag(CP.RISK[i.fl[0]], 'bad') : i.id === best.c ? CP.tag('Rẻ nhất', 'ok') : i.id === best.t ? CP.tag('Uy tín nhất', 'ok') : i.fast ? CP.tag('Giá thất thường', 'warn') : i.new && !i._own ? CP.tag('Mới', 'ok') : '') + (i.need ? CP.tag('Cần email khách', 'info') : '');
      return `<div class="ed-row pk ${picked.has(i.id) ? 'on' : ''} ${i._own ? 'lock' : ''}" data-pi="${i.id}"><button type="button" class="ed-ck ${on ? 'on' : ''}" role="checkbox" aria-checked="${on}" aria-label="Chọn ${esc(i.t)}" ${i._own ? 'disabled' : ''}>${ic('check', 12)}</button>
<div class="ed-nm"><span class="ed-ic">${kit.src(i.sid, 24)}</span><div class="ed-tx"><div class="l1"><span class="t" data-tip="${esc(i.t)}">${CP.hl(i.t, ws)}</span></div><span class="t2"><span class="tn">${CP.hl(i._s, ws)}${far ? `, đang ở ${esc(i.pn)}` : ''}</span>${tg}</span></div></div>
<span class="num" data-l="Giá nhập">${CP.vnd(i.cost)}${i.d ? CP.dl(i.d) : ''}</span><span class="ed-spk">${CP.spark(i)}</span><span class="num" data-l="Tồn">${CP.stock(i.stock)}</span><span class="num" data-l="Giao đủ">${CP.okr(i)}</span><span class="num" data-l="Bảo hành">${CP.war(i)}</span><span class="num c-tr" data-l="Uy tín">${CP.trust(i.tr)}</span><span class="num" data-l="Lãi">${CP.profit(pr ? pr - i.cost : null)}</span></div>`;
    }
    const combos = () => {
      const cnt = new Map(); ST.i.forEach(i => { if (!local(i)) cnt.set(i.sid, (cnt.get(i.sid) || 0) + 1); });
      return [{ id: 'spec', ph: 'Chuyên môn', t: 'Lọc theo chuyên môn', i: 'badge-check', items: [['', 'Mọi nguồn'], ['spec', 'Chuyên ' + SPEC.pf(S.name).n], ['good', 'Đã thử, ngon']] }, { id: 'sup', ph: 'Nguồn', t: 'Lọc theo nguồn', i: 'truck', items: [[0, 'Mọi nguồn'], ...ST.sups.filter(s => cnt.get(s.id)).map(s => [s.id, s.name + (SPEC.words(s) ? ', ' + SPEC.words(s) : ''), cnt.get(s.id)])] }, { id: 'inst', t: 'Lọc theo tồn', i: 'package', items: [[1, 'Còn hàng'], [0, 'Cả hàng hết']] },
        { id: 'free', t: 'Hàng đã gắn nơi khác', i: 'link', items: [[1, 'Chưa gắn'], [0, 'Cả hàng đã gắn']] }, { id: 'sort', t: 'Sắp xếp', i: 'arrow-up-down', sort: 1, items: SORTS }];
    };
    function paint() {
      view = list(); const cbs = $('#edPf', m.el); if (!cbs) return;
      const g = CP.words(F.q || S.name.split(/\s+/)[0] || ''), same = view.filter(i => i.stock > 0 && !i.fl.length && CP.hit(i._n, g)), rk = same.filter(i => i.tr != null);
      best = same.length > 1 ? { c: same.reduce((a, b) => b.cost < a.cost ? b : a).id, t: rk.length ? rk.reduce((a, b) => b.tr > a.tr ? b : a).id : 0 } : {};
      CP.put(cbs, combos().map(c => CP.combo(c, F[c.id])).join(''));
      const host = $('#edPl', m.el); if (!ST.loadedI) { host.innerHTML = CP.skel(6); vl = null; return; }
      if (!vl || !$('.cp-gs', host)) vl = CP.vlist(host, { rowH: () => innerWidth <= 767 ? 148 : 52, row });
      const em = $('.cp-empty', host); em && em.remove(); vl.set(view);
      if (!view.length) host.insertAdjacentHTML('beforeend', `<div class="cp-empty" style="position:absolute;inset:0">${ic('search', 24)}<b>Không có mặt hàng phù hợp</b>${nf() ? '<button type="button" class="btn btn-ghost" data-clear>Bỏ lọc</button>' : ''}</div>`);
      sum();
    }
    function sum() {
      const k = picked.size, mv = [...picked].filter(x => { const i = ST.byI.get(x); return i && i.pid && i.pid !== id; }).length;
      $('#edSel', m.el).innerHTML = k ? `Đã chọn ${k}${mv ? `<span class="cp-mut">, ${mv} chuyển từ sản phẩm khác</span>` : ''}` : '';
      const b = $('#edSelGo', m.el); b.disabled = !k; b.lastElementChild.textContent = k ? `Gắn ${k} nguồn` : 'Gắn nguồn';
    }
    const clear = () => { F.sup = 0; F.inst = 1; F.free = 1; F.sort = 'rel'; F.spec = ''; };
    return {
      html: () => `<div class="ed-sb"><div class="cp-search">${ic('search', 16)}<input id="edPq" type="text" placeholder="Tìm mặt hàng ở mọi nguồn" aria-label="Tìm mặt hàng ở mọi nguồn" autocomplete="off"></div><div class="cp-cbs" id="edPf"></div></div>
<div class="ed-tbl pk"><div class="ed-th"><span></span><span>Mặt hàng</span><span class="num">Giá nhập</span><span>30 ngày</span><span class="num">Tồn</span><span class="num">Giao đủ</span><span class="num">Bảo hành</span><span class="num">Uy tín</span><span class="num">Lãi mỗi đơn</span></div><div class="ed-tb" id="edPl"></div></div>`,
      foot: () => foot('edSel', 'Gắn nguồn', '', 'link'),
      async mount() { paint(); if (matchMedia('(hover:hover)').matches) $('#edPq', m.el).focus(); if (!ST.loadedI) { await CP.loadItems(true).catch(CP.fail); paint(); } },
      input(e) { if (e.target.id !== 'edPq') return false; F.q = e.target.value; clearTimeout(this._t); this._t = setTimeout(paint, 100); return true; },
      async click(e) {
        const t = e.target;
        const cb = t.closest('[data-cb]'); if (cb) { const c = combos().find(x => x.id === cb.dataset.cb); CP.comboPop(cb, c, F[c.id], v => { F[c.id] = c.id === 'sort' || c.id === 'spec' ? v : +v; paint(); }); return true; }
        if (t.closest('[data-clear]')) { clear(); paint(); return true; }
        const r = t.closest('[data-pi]'); if (r) { const k = +r.dataset.pi; if (!r.classList.contains('lock')) { picked.has(k) ? picked.delete(k) : picked.add(k); vl && vl.repaint(); sum(); } return true; }
        const go = t.closest('#edSelGo'); if (!go) return false;
        go.disabled = true; const n = picked.size, res = await CP.act(() => CP.api('POST', '/api/admin/cat/attach', { item_ids: [...picked], product_id: id }));
        if (!res) { go.disabled = false; return true; }
        await E.reload(); E.rebase(); E.setView('srcs'); E.refresh(); CP.toast('Đã gắn ' + n + ' nguồn'); CP.syncAll(true); return true;
      },
    };
  };

  CP.edStock = E => {
    const { m, id } = E; let rows = [], dry = null, tm = 0;
    const draw = () => {
      const b = $('#edLl', m.el); if (!b) return; const left = rows.filter(l => !l.sold_ref).length; const ln = $('#edLn', m.el); if (ln) ln.textContent = left;
      b.innerHTML = rows.length ? rows.map(l => `<div class="ed-row st"><span class="t">${esc(l.line.replace(/\|.*$/, '|••••'))}</span><span class="num">${CP.vnd(l.cost)}</span><span>${l.sold_ref ? CP.tag('Đã bán', 'mut') : CP.tag('Còn', 'ok')}</span>${l.sold_ref ? '<span></span>' : `<button type="button" class="cp-act cp-tx-del" data-ld="${l.id}" aria-label="Xóa tài khoản này" data-tip="Xóa">${ic('trash', 15)}</button>`}</div>`).join('')
        : `<div class="cp-empty">${ic('key', 24)}<b>Chưa có tài khoản</b><span>Dán tài khoản bạn đã mua và kiểm tra vào ô bên trên.</span></div>`;
    };
    const load = async () => { const r = await CP.act(() => CP.api('GET', '/api/admin/cat/products/' + id + '/local')); if (r) { rows = r.rows; draw(); } };
    const lines = () => ($('#edSt', m.el) || {}).value || '';
    const sum = () => {
      const g = $('#edSh', m.el), b = $('#edSkGo', m.el); if (!g) return; const v = dry && lines().trim() ? dry : null;
      g.innerHTML = v ? CP.tag('Hợp lệ ' + v.valid, 'ok') + (v.dupe ? CP.tag('Trùng ' + v.dupe, 'warn') : '') : '';
      b.disabled = !(v && v.valid); b.lastElementChild.textContent = v && v.valid ? `Thêm ${v.valid} tài khoản` : 'Thêm tài khoản';
    };
    const check = async () => { const v = lines(); if (!v.trim()) { dry = null; sum(); return; } const r = await CP.api('POST', '/api/admin/products/' + id + '/stock', { lines: v, dry: 1 }).catch(() => null); if (v === lines()) { dry = r; sum(); } };
    return {
      html: () => `<div class="ed-f"><label for="edSt">Tài khoản, mỗi dòng một tài khoản</label><textarea id="edSt" class="ed-in ed-ta" placeholder="email|mật khẩu" spellcheck="false"></textarea></div>
<div class="ed-2"><div class="ed-f"><label for="edSc">Giá nhập mỗi tài khoản</label><div class="ed-sfx"><input id="edSc" inputmode="numeric" placeholder="0" autocomplete="off"><span>đ</span></div></div><div class="ed-f"><label for="edSo">Mua từ</label><input id="edSo" class="ed-in" maxlength="60" placeholder="Không bắt buộc" autocomplete="off"></div></div>
<div class="ed-chk" id="edSh"></div><div class="ed-tbl"><div class="ed-th st"><span>Đã nhập, còn <span id="edLn">0</span></span><span class="num">Giá nhập</span><span>Trạng thái</span><span></span></div><div class="ed-tb" id="edLl">${CP.skel(3)}</div></div>`,
      foot: () => foot('edSk', 'Thêm tài khoản', '', 'plus'),
      mount() { load(); },
      input(e) {
        const t = e.target; if (t.id === 'edSc') { const v = +t.value.replace(/\D/g, '').slice(0, 10); t.value = v ? CP.num(v) : ''; return true; }
        if (t.id === 'edSo') return true; if (t.id !== 'edSt') return false; clearTimeout(tm); tm = setTimeout(check, 300); return true;
      },
      async click(e) {
        const t = e.target, ld = t.closest('[data-ld]');
        if (ld) { if (await CP.act(() => CP.api('DELETE', '/api/admin/cat/local/' + ld.dataset.ld))) { await load(); await E.reload(); E.rebase(); CP.loadProducts(true); } return true; }
        const go = t.closest('#edSkGo'); if (!go) return false;
        go.disabled = true; const r = await CP.act(() => CP.api('POST', '/api/admin/products/' + id + '/stock', { lines: lines(), cost: +($('#edSc', m.el).value.replace(/\D/g, '')) || 0, origin: $('#edSo', m.el).value }));
        if (r) { CP.toast(`Đã thêm ${r.added} tài khoản` + (r.skipped ? `, bỏ qua ${r.skipped} trùng` : '')); $('#edSt', m.el).value = ''; dry = null; sum(); await load(); await E.reload(); E.rebase(); E.refresh(); CP.loadProducts(true); } else go.disabled = false;
        return true;
      },
    };
  };
})();
