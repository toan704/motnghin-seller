'use strict';
(function () {
  const CP = window.CP, $ = CP.$, esc = CP.esc, ic = CP.ic, ST = CP.store;
  const SORTS = [['rec', 'Đề xuất'], ['name_a', 'Tên A đến Z'], ['name_d', 'Tên Z đến A'], ['cost_a', 'Giá nhập thấp đến cao'], ['cost_d', 'Giá nhập cao đến thấp'], ['stock_d', 'Tồn nhiều nhất'], ['stock_a', 'Tồn ít nhất'], ['chg', 'Giá đổi nhiều nhất'], ['trust', 'Uy tín cao nhất'], ['new', 'Mới về']];
  const F = CP.sf = Object.assign({ q: '', sups: [], cmin: 0, cmax: 0, smin: 0, at: '', chg: 0, out: 0, sort: 'rec', pf: '' }, (() => { try { return JSON.parse(localStorage.getItem('cp_sf') || '{}'); } catch (e) { return {}; } })());
  F.q = ''; if (F.sort === 'name') F.sort = 'name_a'; if (!Array.isArray(F.sups)) F.sups = []; const save = () => { try { localStorage.setItem('cp_sf', JSON.stringify({ ...F, q: '' })); } catch (e) { } };
  let vl = null, view = [], sel = null, mounted = false;
  const isMob = () => innerWidth <= 767, rowH = () => isMob() ? 96 : innerWidth <= 1199 ? 60 : 50, nf = () => (F.at ? 1 : 0) + (F.pf ? 1 : 0) + (F.sups.length ? 1 : 0) + (F.cmin || F.cmax ? 1 : 0) + (F.smin ? 1 : 0);
  const reset = () => { F.sups = []; F.cmin = F.cmax = F.smin = 0; F.at = ''; F.pf = ''; };

  const sc = i => SPEC.score(ST.bySup.get(i.sid), i._pf);
  const AT = { no: i => !i.pid, yes: i => i.pid, new: i => i.new, out: i => i.stock <= 0, chg: i => i.d, risk: i => i.fl.length || i.fast, spec: i => sc(i) > 0, good: i => { const t = SPEC.find(ST.bySup.get(i.sid), i._pf); return t && t.r === 'good'; } }; if (F.at && !AT[F.at]) F.at = '';
  function filtered() {
    const ws = CP.words(F.q);
    const r = ST.i.filter(i => (!ws.length || CP.hit(i._n, ws)) && (!F.sups.length || F.sups.includes(i.sid)) && (!F.cmin || i.cost >= F.cmin) && (!F.cmax || i.cost <= F.cmax) && (!F.smin || i.stock >= F.smin) && (!F.at || AT[F.at](i)) && (!F.pf || i._pf === F.pf));
    const by = { rec: (a, b) => (b.stock > 0) - (a.stock > 0) || (a.fl.length > 0) - (b.fl.length > 0) || sc(b) - sc(a) || (b.tr ?? 50) - (a.tr ?? 50) || a.t.localeCompare(b.t, 'vi') || a.cost - b.cost, name_a: (a, b) => a.t.localeCompare(b.t, 'vi'), name_d: (a, b) => b.t.localeCompare(a.t, 'vi'), stock_a: (a, b) => a.stock - b.stock, cost_a: (a, b) => a.cost - b.cost, cost_d: (a, b) => b.cost - a.cost, trust: (a, b) => (b.tr ?? -1) - (a.tr ?? -1), chg: (a, b) => Math.abs(b.d) - Math.abs(a.d), new: (a, b) => b.new - a.new || b.id - a.id, stock_d: (a, b) => b.stock - a.stock };
    return r.sort(by[F.sort] || by.rec);
  }
  const local = i => (ST.bySup.get(i.sid) || {}).kind === 'local';
  function row(i) {
    const ws = CP.words(F.q), on = sel.has(i.id), own = local(i);
    const prod = i.pid ? `<button type="button" class="cp-lk" data-gop="${i.pid}" aria-label="Mở sản phẩm ${esc(i.pn)}">${CP.norm(i.pn) === CP.norm(i.t) ? `<span class="cp-same">${ic('circle-check', 14)}Đã gắn</span>` : esc(i.pn)}</button>` : `<button type="button" class="btn ed-add sm" data-attach aria-label="Gắn ${esc(i.t)} vào sản phẩm" aria-haspopup="true">${ic('plus', 14)}<span>Gắn</span></button>${i.sug ? `<button type="button" class="cp-lk cp-mut" data-sug="${i.sug.id}" data-tip="Gắn vào ${esc(i.sug.name)}">${esc(i.sug.name)}</button>` : ''}`;
    return `<div class="cp-r ${on ? 'sel' : ''}" data-id="${i.id}"><div class="c-sel"><label class="cp-hit" data-tap-ok><input type="checkbox" class="cb" data-sel aria-label="Chọn ${esc(i.t)}" ${on ? 'checked' : ''}></label></div>
<div class="c-main"><span class="ed-ic">${kit.src(i.sid, 24)}</span><div class="ed-tx"><div class="l1"><span class="t">${CP.hl(i.t, ws)}</span></div><span class="t2"><span class="tn">${CP.hl(i._s, ws)}</span>${i.fl.length ? CP.tag(CP.RISK[i.fl[0]], 'bad') : sc(i) ? SPEC.tag(ST.bySup.get(i.sid), i._pf) : i.fast ? CP.tag('Giá thất thường', 'warn') : i.new ? CP.tag('Mới', 'ok') : ''}${i.need ? ' ' + CP.tag('Cần email khách', 'info') : ''}</span></div></div>
<div class="c-cost num" data-l="Giá nhập"><button type="button" class="cp-hb" data-hist="${i.id}" aria-label="Lịch sử giá nhập ${esc(i.t)}" data-tip="Lịch sử giá nhập">${CP.vnd(i.cost)}${CP.dl(i.d)}</button></div><div class="c-spk">${CP.spark(i)}</div><div class="c-trust num" data-l="Uy tín">${CP.trust(i.tr)}</div><div class="c-stock num" data-l="Tồn">${CP.stock(i.stock)}</div><div class="c-prod" data-l="Sản phẩm">${prod}</div></div>`;
  }
  const head = () => CP.head('cpSAll', [['name', 'Mặt hàng'], ['cost', 'Giá nhập', 'num'], ['', '30 ngày', 'h-spk'], ['', 'Uy tín', 'num'], ['stock', 'Tồn', 'num'], ['', 'Sản phẩm', 'h-prod']], F.sort);
  const combos = () => {
    const cnt = new Map(), n = k => ST.i.filter(AT[k]).length; ST.i.forEach(i => cnt.set(i.sid, (cnt.get(i.sid) || 0) + 1));
    const pc = new Map(); ST.i.forEach(i => { const o = pc.get(i._pf) || { n: 0, t: SPEC.pf(i.t).n }; o.n++; pc.set(i._pf, o); });
    return [{ id: 'pf', ph: 'Món', t: 'Lọc theo món', i: 'layout-grid', items: [['', 'Mọi món'], ...[...pc].sort((a, b) => b[1].n - a[1].n).map(([k, o]) => [k, o.t, o.n])] }, { id: 'sup', ph: 'Nguồn', t: 'Lọc theo nguồn', i: 'truck', items: [[0, 'Mọi nguồn'], ...ST.sups.filter(x => cnt.get(x.id)).map(x => [x.id, x.name + (SPEC.words(x) ? ', ' + SPEC.words(x) : ''), cnt.get(x.id)])] },
      { id: 'at', ph: 'Tình trạng', t: 'Lọc theo tình trạng', i: 'funnel', items: [['', 'Mọi tình trạng'], ...[['spec', 'Nguồn chuyên món này'], ['good', 'Đã thử, ngon'], ['no', 'Chưa gắn'], ['yes', 'Đã gắn'], ['new', 'Mới về'], ['risk', 'Rủi ro'], ['chg', 'Giá nhập vừa đổi'], ['out', 'Hết hàng']].map(([k, t]) => [k, t, n(k)]).filter(x => x[2] || x[0] === F.at)] },
      { id: 'sort', t: 'Sắp xếp', i: 'arrow-up-down', sort: 1, items: SORTS }];
  };
  function warn() { const e = ST.sups.filter(s => s.enabled && s.status === 'err'), w = $('#cpSWarn'); w.hidden = !e.length; if (e.length) w.querySelector('span').textContent = e.map(s => s.name).join(', ') + ' mất kết nối'; }
  function paint() {
    if (!mounted) return; view = filtered(); const n = nf(), more = (F.cmin || F.cmax ? 1 : 0) + (F.smin ? 1 : 0); warn(); CP.put($('#cpSHead'), head());
    $('#cpSCount').textContent = view.length === ST.i.length ? CP.num(ST.i.length) : CP.num(view.length) + ' / ' + CP.num(ST.i.length);
    CP.put($('#cpSCb'), combos().map(c => CP.combo(c, c.id === 'sup' ? F.sups[0] || 0 : F[c.id])).join('') + `<button type="button" class="btn btn-ghost ${more ? 'on' : ''}" id="cpSFilt" aria-label="Lọc giá và tồn" aria-haspopup="true">${CP.filt(more)}</button>` + (n ? '<button type="button" class="cp-link" data-clear>Bỏ lọc</button>' : ''));
    const body = $('#cpSBody'); if (!ST.loadedI) { body.innerHTML = CP.skel(8); vl = null; return; }
    if (!vl || !$('.cp-gs', body)) vl = CP.vlist(body, { rowH, row });
    const em = $('.cp-empty', body); vl.set(view); em && em.remove();
    if (!view.length) body.insertAdjacentHTML('beforeend', ST.i.length ? CP.empty('Không có kết quả', '', '<button type="button" class="btn btn-ghost" data-clear>Bỏ lọc</button>') : CP.empty('Chưa có mặt hàng', 'Kết nối nguồn hàng để lấy hàng về.', '<button type="button" class="btn btn-primary" data-conn>Kết nối</button>'));
    bulk();
  }
  function bulk() {
    const n = sel.size(); $('#cpSBulk').classList.toggle('show', n > 0); $('#cpSBody').classList.toggle('pad', n > 0);
    $('#cpSSel').innerHTML = '<span class="cp-lbl">Đã chọn </span>' + n + (view.length > n && n > 0 ? ` <button class="cp-link" data-b="all">Chọn hết ${CP.num(view.length)}</button>` : '');
    const a = $('#cpSAll'); if (a) { const k = view.filter(i => sel.has(i.id)).length; a.checked = k > 0 && k === view.length; a.indeterminate = k > 0 && k < view.length; }
  }
  function filterPop(btn) {
    const num = v => parseInt(String(v).replace(/\D/g, ''), 10) || 0, box = (id, t) => `<div class="ed-sfx"><input id="${id}" inputmode="numeric" placeholder="${t}" aria-label="Giá nhập ${t.toLowerCase()}" autocomplete="off"><span>đ</span></div>`;
    CP.filterPop(btn, F, [{ t: 'Tồn', k: 'smin', opts: [[0, 'Tất cả'], [1, 'Còn hàng'], [10, 'Từ 10'], [50, 'Từ 50']] }, { t: 'Giá nhập', opts: [], extra: `<div class="ed-2">${box('cpR1', 'Từ')}${box('cpR2', 'Đến')}</div>` }], {
      count: () => view.length, clear: reset, apply: () => { save(); paint(); },
      input: (e, el) => { F.cmin = num($('#cpR1', el).value); F.cmax = num($('#cpR2', el).value); },
      sync: el => { [['#cpR1', F.cmin], ['#cpR2', F.cmax]].forEach(([q, v]) => { $(q, el).value = v ? CP.num(v) : ''; }); },
    });
  }

  CP.attachItems = (ids, btn, done) => {
    const items = ids.map(i => ST.byI.get(i)).filter(Boolean); if (!items.length) return;
    const moving = items.filter(i => i.pid).length, sg = items.find(i => i.sug); let pick = sg ? sg.sug.id : 0, mk = false, nm = String(items[0].t).replace(/\s+/g, ' ').trim(), q = '';
    const html = `<div class="cp-pb"><div class="cp-search">${ic('search', 16)}<input id="cpAq" placeholder="Tìm sản phẩm" aria-label="Tìm sản phẩm" autocomplete="off"></div><div class="cp-pick" id="cpAl"></div><div id="cpAn" hidden><input id="cpAnm" class="ed-in" maxlength="120" aria-label="Tên sản phẩm mới" value="${esc(nm)}"></div></div>
<div class="cp-pf"><span id="cpAs" class="${moving ? 'cp-warn' : ''}"></span><button type="button" class="btn btn-primary" id="cpAok">Gắn${items.length > 1 ? ' ' + items.length + ' hàng' : ''}</button></div>`;
    CP.pop(btn, html, 'wide', el => {
      const list = () => {
        const ws = CP.words(q), l = ST.p.filter(p => !ws.length || CP.hit(p._n, ws)).sort((a, b) => (b.id === pick) - (a.id === pick) || a.name.localeCompare(b.name, 'vi')).slice(0, 50);
        const it = (id, on, nm, n) => `<button type="button" class="cp-mi ${on ? 'on' : ''}" data-p="${id}" aria-pressed="${on}"><span class="nm">${nm}</span><span class="nu">${on ? ic('check', 16) : n}</span></button>`;
        $('#cpAl', el).innerHTML = it('new', mk, 'Tạo sản phẩm mới', ic('plus', 16)) + '<div class="cp-sep"></div>' + l.map(p => it(p.id, !mk && pick === p.id, CP.hl(p.name, ws), p.price ? CP.vnd(p.price) : '')).join('');
        $('#cpAn', el).hidden = !mk; const t = !mk && ST.byP.get(pick);
        $('#cpAs', el).textContent = moving ? moving + ' hàng sẽ chuyển sản phẩm' : (mk ? '' : (t ? t.name : '')); $('#cpAok', el).disabled = !mk && !pick;
      }; list();
      el.addEventListener('input', e => { if (e.target.id === 'cpAq') { q = e.target.value; list(); } else if (e.target.id === 'cpAnm') nm = e.target.value; });
      el.addEventListener('click', async e => {
        const p = e.target.closest('[data-p]'); if (p) { if (p.dataset.p === 'new') mk = true; else { mk = false; pick = +p.dataset.p; } list(); return; }
        if (e.target.id !== 'cpAok') return; const b = { item_ids: ids };
        if (mk) { if (!nm.trim()) { CP.toast('Nhập tên sản phẩm', true); return; } b.new = { name: nm.trim(), sell_now: false }; } else b.product_id = pick;
        e.target.disabled = true; const r = await CP.act(() => CP.api('POST', '/api/admin/cat/attach', b)); e.target.disabled = false; if (!r) return;
        CP.closePop(); sel.clear(); vl && vl.repaint();
        const undo = r.moved.length ? null : () => CP.act(async () => { for (const i of items) await CP.api('POST', '/api/admin/cat/detach', { product_id: r.product_id, item_id: i.id }); CP.syncAll(true); });
        CP.toast('Đã gắn ' + r.attached + ' hàng vào ' + r.name, false, undo); CP.syncAll(true); done && done(r);
      });
    });
  };

  CP.connect = async () => {
    const m = CP.modal('md', CP.mhdr('Nguồn hàng') + `<div class="cp-cnb"><div class="cp-search cn-q">${ic('search', 16)}<input id="cpCq" type="text" placeholder="Tìm nguồn hoặc món, ví dụ canva" aria-label="Tìm nguồn hoặc món" autocomplete="off"></div><div class="ed-tbl cn"><div class="ed-th"><span>Tên</span><span class="num">Số dư</span><span></span></div><div class="ed-tb" id="cpCb"></div></div></div><div class="cp-mf"><button type="button" class="btn ed-add" data-add>${ic('plus', 16)}<span>Thêm nguồn hàng</span></button><span class="cp-fill"></span><button type="button" class="btn btn-ghost" data-x>${ic('x', 16)}<span>Đóng</span></button></div>`);
    let cq = ''; const ord = new Map([...ST.sups].sort((a, b) => b.enabled - a.enabled || a.nokey - b.nokey).map((s, i) => [s.id, i]));
    const rowOf = s => {
      const err = s.enabled && s.status === 'err', sub = s.nokey ? 'Chưa có khóa API' : !s.enabled ? 'Đang tạm dừng' : err && s.last_error ? esc(s.last_error) : s.last_sync ? 'Cập nhật ' + CP.ago(s.last_sync).toLowerCase() : 'Chưa lấy hàng';
      return `<div class="ed-row ${s.enabled ? '' : 'dim'}"><div class="ed-nm"><button type="button" class="sl-bt" onclick="srcPick(${s.id})" aria-label="Đổi logo ${esc(s.name)}" data-tip="Đổi logo">${kit.src(s.id, 28, s)}</button><div class="ed-tx"><div class="l1"><span class="t">${esc(s.name)}</span>${SPEC.text(s)}${err ? CP.tag('Mất kết nối', 'bad') : ''}</div><span class="t2" ${err ? `data-tip="${esc(s.last_error || '')}"` : ''}>${sub}</span></div></div>
<span class="num">${s.last_sync && s.balance != null ? CP.vnd(s.balance) : '<span class="cp-mut">—</span>'}</span><span class="cn-a">${s.nokey ? `<button type="button" class="cp-link" data-edit="${s.id}">Dán khóa</button></span></div>` : `${s.enabled ? `<button type="button" class="cp-act" data-sync="${s.id}" aria-label="Lấy hàng ${esc(s.name)} ngay" data-tip="Lấy hàng ngay">${ic('refresh-cw', 16)}</button>` : ''}<button type="button" class="cp-act" data-edit="${s.id}" aria-label="Sửa ${esc(s.name)}" data-tip="Sửa kết nối">${ic('pencil', 16)}</button><span class="cp-hit cn-sw" data-tap-ok data-tip="${s.enabled ? 'Tạm dừng: không gọi nguồn, không báo, ẩn hàng' : 'Dùng lại'}">${CP.sw(s.enabled, `data-pz="${s.id}"`, 'Dùng nguồn ' + s.name)}</span></span></div>`}`;
    };
    const draw = () => { const ws = CP.words(cq), k = cq.trim() ? SPEC.k(cq) : '', at = s => ord.has(s.id) ? ord.get(s.id) : 1e6 + s.id, L = ST.sups.filter(s => s.kind !== 'local' && (!ws.length || CP.hit(CP.norm(s.name + ' ' + SPEC.words(s)), ws))).sort((a, b) => k && SPEC.score(b, k) - SPEC.score(a, k) || at(a) - at(b)); CP.put($('#cpCb', m.el), L.map(rowOf).join('') || CP.empty(ST.sups.length > 1 && cq ? 'Không có nguồn phù hợp' : 'Chưa có nguồn hàng', '')); };
    const pause = s => {
      const to = s.enabled ? 0 : 1, go = async () => { s.enabled = to; draw(); const r = await CP.act(() => CP.api('PUT', '/api/admin/suppliers/' + s.id, { enabled: to })); if (!r) { s.enabled = to ? 0 : 1; draw(); return; } CP.toast(to ? 'Đã dùng lại, đang lấy hàng' : r.n ? `Đã tạm dừng, ẩn ${CP.num(r.n)} sản phẩm` : 'Đã tạm dừng'); CP.syncAll(true); if (window.loadSuppliers) loadSuppliers(); };
      if (!to && s.hold) confirmBox({ title: `Tạm dừng ${s.name}?`, body: `${CP.num(s.hold)} đơn đang chờ nguồn này. Không có nguồn khác giao được thì khách được hoàn tiền.`, ok: 'Tạm dừng', onOk: go }); else go();
    };
    draw(); $('#cpCq', m.el).addEventListener('input', e => { cq = e.target.value; draw(); });
    m.el.addEventListener('click', async e => {
      const sy = e.target.closest('[data-sync]'), ed = e.target.closest('[data-edit]'), ad = e.target.closest('[data-add]'), pz = e.target.closest('[data-pz]');
      if (pz) return pause(ST.sups.find(s => s.id === +pz.dataset.pz));
      if (sy) { sy.disabled = true; await CP.act(() => CP.api('POST', '/api/admin/suppliers/' + sy.dataset.sync + '/sync'), 'Đã cập nhật'); sy.disabled = false; await CP.loadItems(true); draw(); }
      else if (ed) { if (window.loadSuppliers) await loadSuppliers(); openSup(+ed.dataset.edit); } else if (ad) { if (window.loadSuppliers) await loadSuppliers(); openSup(); }
    });
    m.onClose = CP.sub(w => { if (w === 'i' && $('#cpCb', m.el)) draw(); });
  };

  CP.mountSources = el => {
    sel = CP.selection(() => bulk());
    el.innerHTML = `<div class="card cp-card cp-sg"><div class="cp-hdr"><button type="button" class="bkb ed-bk" data-back aria-label="Quay lại Sản phẩm" data-tip="Quay lại">${ic('arrow-left', 18)}</button><h2>Nguồn</h2><span class="ed-cnt" id="cpSCount"></span><div class="cp-search">${ic('search', 16)}<input id="cpSQ" type="text" placeholder="Tìm mặt hàng" aria-label="Tìm mặt hàng" autocomplete="off"></div><div class="cp-cbs" id="cpSCb"></div>
<div class="cp-tools"><button type="button" class="btn btn-ghost" data-guard>${ic('shield-check', 16)}<span>Quy tắc</span></button><button type="button" class="btn ed-add" data-conn>${ic('link', 16)}<span>Kết nối</span></button></div></div>
<div class="cp-warnbar" id="cpSWarn" hidden>${ic('circle-alert', 16)}<span></span><button type="button" data-conn>Xem</button></div><div class="cp-grid"><div class="cp-gh" id="cpSHead"></div><div class="cp-gb" id="cpSBody"></div></div>
<div class="cp-bulk" id="cpSBulk"><b id="cpSSel"></b><span class="cp-fill"></span><button type="button" class="btn btn-primary" data-b="attach">${ic('plus', 16)}Gắn vào sản phẩm</button><button type="button" class="cp-act" data-b="clear" aria-label="Bỏ chọn">${ic('x', 16)}</button></div></div>`;
    mounted = true;
    $('#cpSQ').addEventListener('input', CP.debounce(e => { F.q = e.target.value; paint(); }, 120));
    el.addEventListener('click', e => {
      const t = e.target; if (t.closest('.cp-hit') && t.tagName !== 'INPUT') return; const r = t.closest('.cp-r'), b = t.closest('[data-b]');
      if (t.closest('[data-back]')) { CP.setView('products'); return; }
      if (t.closest('[data-conn]')) { CP.connect(); return; }
      const sr = t.closest('[data-srt]'); if (sr) { F.sort = CP.nextSort(F.sort, sr.dataset.srt); save(); paint(); return; }
      if (t.closest('[data-clear]')) { reset(); F.q = $('#cpSQ').value = ''; save(); paint(); return; }
      if (t.closest('#cpSFilt')) { filterPop(t.closest('#cpSFilt')); return; } if (t.closest('[data-guard]')) { CP.guard(); return; }
      const cb = t.closest('[data-cb]'); if (cb) { const k = cb.dataset.cb; CP.comboPop(cb, combos().find(c => c.id === k), k === 'sup' ? F.sups[0] || 0 : F[k], v => { if (k === 'sup') F.sups = +v ? [+v] : []; else F[k] = v; save(); paint(); }); return; }
      const hs = t.closest('[data-hist]'); if (hs) { CP.history(hs, +hs.dataset.hist); return; }
      if (b) { const a = b.dataset.b; if (a === 'clear') { sel.clear(); vl && vl.repaint(); } else if (a === 'all') { sel.add(view.map(i => i.id)); vl && vl.repaint(); } else CP.attachItems([...sel.set], b); return; }
      if (t.id === 'cpSAll') { t.checked ? sel.add(view.map(i => i.id)) : sel.clear(); vl && vl.repaint(); return; }
      if (!r) return; const id = +r.dataset.id, i = ST.byI.get(id); if (!i) return;
      if (t.closest('[data-sel]')) { sel.toggle(id, e.shiftKey, view.map(x => x.id)); vl.repaint(); return; }
      const at = t.closest('[data-attach]'); if (at) { CP.attachItems([id], at); return; }
      const sg = t.closest('[data-sug]'); if (sg) { CP.act(() => CP.api('POST', '/api/admin/cat/attach', { item_ids: [id], product_id: +sg.dataset.sug }), 'Đã gắn vào ' + i.sug.name).then(x => x && CP.syncAll(true)); return; }
      const gp = t.closest('[data-gop]'); if (gp) CP.editProduct(+gp.dataset.gop); else if (i.pid) CP.editProduct(i.pid);
    });
    CP.sub(w => { if (w !== 'i') return; sel.prune(new Set(ST.i.map(i => i.id))); if (CP.view === 'sources') paint(); });
    addEventListener('resize', CP.debounce(() => { vl && vl.repaint(); }, 150)); paint();
  };
  CP.openSource = t => { reset(); save(); F.q = t; CP.setView('sources'); $('#cpSQ').value = t; };
  CP.paintSources = paint;
})();
