'use strict';
(function () {
  const CP = window.CP, $ = CP.$, esc = CP.esc, ic = CP.ic;
  const TAG = { cap: [CP.RISK.cap, 'bad'], jump: [CP.RISK.jump, 'bad'], fail: [CP.RISK.fail, 'bad'], war: [CP.RISK.war, 'bad'], use: ['Đang mua', 'ok'], off: ['Tạm dừng', 'mut'], out: ['Hết hàng', 'warn'], loss: ['Bán lỗ', 'bad'], err: ['Lỗi kết nối', 'bad'], supoff: ['Nguồn tắt', 'mut'], gone: ['Ngừng bán', 'mut'] };
  const WT = { order: 'Mua từ nguồn đứng đầu danh sách, hết hàng mới sang nguồn kế tiếp', cheap: 'Mỗi đơn tự chọn nguồn có giá nhập thấp nhất đang còn hàng', trust: 'Mỗi đơn tự chọn nguồn giao đủ nhiều nhất và ít phải bảo hành nhất' };
  const sfx = (id, val, unit, ph, lbl, cls) => `<div class="ed-sfx ${cls || ''}"><input id="${id}" inputmode="numeric" value="${esc(val)}" placeholder="${esc(ph || '')}" ${lbl ? `aria-label="${esc(lbl)}"` : ''} autocomplete="off"><span>${unit}</span></div>`;

  CP.editProduct = async (id, focus) => {
    const m = CP.page(CP.home(), 'ed', `<div class="modal-hdr"><button type="button" class="cp-act ed-bk" data-x aria-label="Quay lại danh sách">${ic('arrow-left', 18)}</button><div class="ttl"><span>Đang tải</span></div></div><div class="ed-b"><div class="ed-l">${CP.skel(5)}</div><div class="ed-r">${CP.skel(5)}</div></div><div class="cp-mf"></div>`, '#admin/products/' + id);
    let D; try { D = await CP.detail(id); } catch (e) { m.close(true); CP.fail(e); return; }
    const S = { name: D.name, w: D.warranty || 0, d: D.desc || '', mq: D.max_qty || '', on: D.on, img: D.img || '', ico: D.icon || '', mode: D.mode === 'fixed' ? 'fixed' : D.mode === 'pct' && D.pct != null ? 'pct' : 'rule', rid: D.price_rule || '', pct: D.mode === 'pct' && D.pct != null ? D.pct : '', fixed: D.fixed || '', route: D.route || D.routing_default, sq: D.show, cap: D.max_cost || '', src: D.sources.map(s => ({ ...s, _on: s.on })) };
    const snap = () => JSON.stringify([S.name.trim(), +S.w || 0, S.d, S.sq + (+S.mq || 0), S.on, S.img, S.mode, S.mode === 'pct' ? S.pct : S.mode === 'rule' ? S.rid : '', S.mode === 'fixed' ? +S.fixed || 0 : 0, S.route, S.src.map(s => s.ps + ':' + s._on).join(), +S.cap || 0]);
    let base = snap(); m.dirty = () => snap() !== base;
    let RL = D.rule; const curRule = () => S.mode === 'pct' ? { kind: 'pct', pct: S.pct === '' ? RL.base.pct : +S.pct, min_profit: RL.base.min_profit } : RL.list.find(r => r.id === S.rid) || RL.auto; const E = { m, S, D, id, view: 'srcs' }; CP.edCur = E;
    const byWay = { order: l => l, cheap: l => [...l].sort((a, b) => a.cost - b.cost), trust: l => [...l].sort((a, b) => (a.tr == null) - (b.tr == null) || (b.tr || 0) - (a.tr || 0)) };
    const order = w => (byWay[w || S.route] || byWay.order)(S.src);
    const why = (s, pr) => !s._on ? 'off' : ['gone', 'supoff', 'err'].includes(s.why) ? s.why : S.cap && s.cost > +S.cap ? 'cap' : D.act === 'skip' && s.fl.find(f => f !== 'cap') || (s.stock <= 0 ? 'out' : pr && s.cost >= pr ? 'loss' : '');
    const act = (w, pr) => order(w).find(s => !why(s, pr)) || null;
    const price = E.price = () => { if (S.mode === 'fixed') return +S.fixed || null; const a = act() || order().find(s => s._on); return a ? CP.applyRule(a.cost, curRule(), RL) : null; };
    const NO = { out: 'Hết hàng', off: 'Đang tạm dừng', gone: 'Nguồn ngừng bán', supoff: 'Nguồn đang tắt', err: 'Nguồn lỗi kết nối', cap: 'Vượt giá tối đa', loss: 'Bán sẽ lỗ', jump: 'Giá tăng vọt', fail: 'Giao lỗi nhiều', war: 'Bảo hành nhiều' };
    const noWhy = pr => { if (!S.src.length) return 'Chưa có nguồn'; const w = [...new Set(S.src.map(s => why(s, pr)))]; return w.length === 1 && NO[w[0]] || 'Chưa mua được'; };
    const useId = pr => { const a = order().find(s => !why(s, pr)); return a ? a.item : 0; };

    function row(s, i, pr, u) {
      const w = why(s, pr), use = s.item === u, t = use ? TAG.use : TAG[w], nm = s.local ? 'Kho riêng' : s.sup, dif = !s.local && CP.norm(s.title) !== CP.norm(S.name), sg = !s.local && SPEC.find((window.SUPS || []).find(x => x.id === s.sid), SPEC.k(S.name)), sb = sg && (sg.r === 'weak' || sg.r === 'scam') ? SPEC.tag({ tags: [sg] }, SPEC.k(S.name)) : '', rk = s.fl.find(f => f !== 'cap' && f !== w), drag = S.route === 'order' && S.src.length > 1, rs = !use && t ? t : rk ? [CP.RISK[rk], 'bad'] : s.fast ? ['Giá thất thường', 'warn'] : null;
      return `<div class="ed-row ${w && !use ? 'dim' : ''}" data-i="${i}"><button type="button" class="ed-grip" data-grip aria-label="Kéo để đổi thứ tự ${esc(nm)}" ${drag ? '' : 'disabled'}>${ic('grip-vertical', 15)}</button>
<div class="ed-nm"><span class="ed-ic">${kit.src(s.sid, 24)}</span><div class="ed-tx"><div class="l1"><span class="t" data-tip="${esc(nm)}">${esc(nm)}</span>${use ? CP.tag(t[0], t[1]) : ''}</div><span class="t2">${s.local ? '<span class="tn">Tài khoản tự nhập</span>' : dif ? `<span class="tn">${esc(s.title)}</span>` : ''}${rs ? ` <span class="cp-tag ${rs[1]}">${rs[0]}</span>` : ''}${sb}${s.need ? ' ' + CP.tag('Cần email khách', 'info') : ''}</span></div></div>
<button type="button" class="ed-cost num" data-l="Giá nhập" data-hist="${s.item}" aria-label="Lịch sử giá nhập ${esc(nm)}" data-tip="Lịch sử giá nhập">${CP.vnd(s.cost)}${s.d ? CP.dl(s.d) : ''}</button><button type="button" class="ed-spk" data-hist="${s.item}" aria-label="Giá 30 ngày ${esc(nm)}">${CP.spark(s)}</button><span class="num" data-l="Tồn">${CP.stock(s.stock)}</span><span class="num" data-l="Giao đủ">${CP.okr(s)}</span><span class="num" data-l="Bảo hành">${CP.war(s)}</span><span class="num" data-l="Lãi">${CP.profit(pr ? pr - s.cost : null)}</span>
<button type="button" class="cp-act" data-more aria-label="Thao tác với ${esc(nm)}" aria-haspopup="menu">${ic('ellipsis', 16)}</button></div>`;
    }
    const rows = pr => { const u = useId(pr); return S.src.map((s, i) => row(s, i, pr, u)).join('') || CP.empty('Chưa có nguồn', 'Bấm Thêm để gắn hàng từ nguồn hàng hoặc kho riêng.'); };
    const ways = pr => CP.WAYS.map(([k, t, i]) => { const a = act(k, pr), on = S.route === k; return `<button type="button" role="radio" aria-checked="${on}" class="ed-way ${on ? 'on' : ''}" data-way="${k}" data-tip="${WT[k]}"><span class="h">${ic(i, 16)}<span>${t}</span></span>${a ? `<span class="n">${esc(a.local ? 'Kho riêng' : a.sup)}</span><span class="v"><span>${CP.vnd(a.cost)}</span>${CP.profit(pr ? pr - a.cost : null)}</span>` : `<span class="n ed-no">${noWhy(pr)}</span><span class="v"></span>`}</button>`; }).join('');
    const srcPane = () => `<div class="ed-rh"><h3>Nguồn hàng</h3><span class="ed-cnt">${S.src.length}</span><span class="cp-fill"></span><button type="button" class="btn btn-ghost" data-guard>${ic('shield-check', 16)}<span>Quy tắc</span></button><button type="button" class="btn ed-add" id="edAdd" aria-haspopup="menu">${ic('plus', 16)}<span>Thêm nguồn</span></button></div>
<div class="ed-ways${S.src.length < 2 ? ' one' : ''}" id="edWy" role="radiogroup" aria-label="Mua từ nguồn nào">${ways(price())}</div>
<div class="ed-tbl"><div class="ed-th"><span></span><span>Nguồn</span><span class="num">Giá nhập</span><span data-tip="Giá nhập lên xuống trong 30 ngày">30 ngày</span><span class="num" data-tip="Số tài khoản nguồn báo còn">Tồn</span><span class="num" data-tip="Số đơn nguồn giao đủ trên tổng số đơn đã mua từ nguồn này">Giao đủ</span><span class="num" data-tip="Số đơn phải đổi hoặc hoàn vì tài khoản lỗi">Bảo hành</span><span class="num" data-tip="Giá bán trừ giá nhập của nguồn này">Lãi mỗi đơn</span><span></span></div><div class="ed-tb" id="edSl">${rows(price())}</div></div>
<div class="ed-cap"><label for="edCap" data-tip="Nguồn tăng giá quá mức này thì hệ thống bỏ qua nguồn đó, không tự mua">Không mua khi giá nhập trên</label>${sfx('edCap', S.cap ? CP.num(S.cap) : '', 'đ', 'Không đặt', '', 'w130')}</div>`;

    function imgTile() {
      return S.img ? `<div class="ed-img has" id="edImg"><button type="button" class="ed-imgb" data-up aria-label="Đổi ảnh"><img src="${esc(S.img)}" alt=""></button><div class="ed-imga"><button type="button" data-crop aria-label="Chỉnh ảnh" data-tip="Chỉnh ảnh">${ic('crop', 14)}</button><button type="button" data-imgx aria-label="Bỏ ảnh" data-tip="Bỏ ảnh">${ic('trash', 14)}</button></div></div>`
        : `<button type="button" class="ed-img" id="edImg" data-up aria-label="Tải ảnh sản phẩm">${ic('image-plus', 20)}<span>Tải ảnh</span></button>`;
    }
    function priceBox() {
      const pr = price(), a = act(), md = S.mode, seg = [['rule', 'Theo quy tắc', 'Lấy giá nhập cộng phần lãi trong quy tắc chung. Giá nhập đổi thì giá bán tự đổi theo'], ['pct', '% riêng', 'Sản phẩm này có phần trăm lãi của riêng nó, không theo quy tắc chung. Giá nhập đổi thì giá bán vẫn tự đổi'], ['fixed', 'Cố định', 'Tự gõ một giá bán và giữ nguyên, giá nhập tăng hay giảm cũng không đổi']], r = curRule();
      const hint = md === 'fixed' ? (a && pr ? `Lãi ${CP.signed(pr - a.cost)} mỗi đơn, giữ nguyên khi giá nhập đổi` : 'Giữ nguyên khi giá nhập đổi') : a ? `${md === 'rule' ? CP.ruleTx(r) + ', t' : 'T'}ính trên giá nhập ${CP.vnd(a.cost)}` : S.src.length ? `Tạm tính theo nguồn đầu tiên, đang ${noWhy(pr).toLowerCase().replace(/^đang /, '')}` : 'Chưa có nguồn hàng';
      const val = `<span class="ed-arr">${ic('arrow-right', 16)}</span><b class="ed-pv" id="edPv">${pr ? CP.vnd(pr) : '—'}</b>`;
      return `<div class="ed-pbh"><span>Giá bán</span><div class="cp-seg" role="group" aria-label="Cách tính giá">${seg.map(([k, t, h]) => `<button type="button" data-tip="${h}" data-pm="${k}" class="${md === k ? 'on' : ''}" aria-pressed="${md === k}">${t}</button>`).join('')}</div></div>
<div class="ed-pr">${md === 'rule' ? `<button type="button" class="cp-cb" data-rlc aria-haspopup="menu" aria-label="Quy tắc giá">${ic('percent', 16)}<span class="v">${esc(r.name)}</span><span class="cb-ud">${ic('chevrons-up-down', 14)}</span></button><button type="button" class="cp-act" data-rle aria-label="Sửa quy tắc ${esc(r.name)}" data-tip="Sửa quy tắc">${ic('pencil', 15)}</button>` + val : md === 'pct' ? sfx('edPc', S.pct, '%', RL.base.pct, 'Phần trăm lãi', 'w96') + val : sfx('edFx', S.fixed ? CP.num(S.fixed) : '', 'đ', 'Ví dụ 50.000', 'Giá bán', 'grow')}</div><span class="ed-hint" id="edPh">${hint}</span>`;
    }
    const sqTx = () => { const q = CP.SHOWQ.find(x => x[0] === S.sq); return `${ic(q[2], 16)}<span class="v">${q[1]}</span><span class="cb-ud">${ic('chevrons-up-down', 14)}</span>`; };
    const left = () => `<div class="ed-id">${imgTile()}<div class="ed-f grow"><label for="edN">Tên</label><input id="edN" class="ed-in" maxlength="120" value="${esc(S.name)}" autocomplete="off"><span class="ed-hint">Ảnh vuông, tối thiểu 256px</span></div></div>
<div class="ed-2"><div class="ed-f"><label for="edW" data-tip="Trong số ngày này khách được đổi mới hoặc hoàn tiền khi tài khoản lỗi">Bảo hành</label>${sfx('edW', S.w || '', 'ngày', '0')}</div><div class="ed-f"><label for="edQ" data-tip="Một lần mua khách lấy được nhiều nhất bao nhiêu tài khoản">Tối đa mỗi đơn</label>${sfx('edQ', S.mq || '', '', 'Không giới hạn')}</div></div>
<div class="ed-f"><span class="ed-lb">Số lượng hiển thị<button type="button" class="bz-q" data-help="Mua được ngay: chỉ hiện số mà tiền trong ví nguồn đủ mua. Đúng tồn kho: hiện hết số nguồn hàng đang có, thiếu tiền ví nguồn thì đơn chờ bạn nạp." aria-label="Giải thích">${ic('circle-question-mark', 13)}</button></span><button type="button" class="cp-cb" data-sq aria-haspopup="menu" aria-label="Số lượng hiển thị">${sqTx()}</button></div>
<div class="ed-sold" data-tip="Đếm từ đơn đã giao. Khách thấy đúng số này ở trang sản phẩm"><span>Đã bán</span><b class="tnum">${CP.num(D.sold || 0)}</b><small class="tnum">${D.sold_day ? `hôm nay ${CP.num(D.sold_day)}` : 'hôm nay chưa có đơn'}</small></div>
<div class="ed-f"><label for="edD">Mô tả</label><textarea id="edD" class="ed-in" placeholder="Khách sẽ thấy đoạn này ở trang sản phẩm">${esc(S.d)}</textarea></div><div class="gv-ed0" id="edGd"></div><div class="ed-pb" id="edPb">${priceBox()}</div>`;
    const onBtn = () => `<button type="button" class="ed-onp ${S.on ? 'on' : ''}" id="edOn" role="switch" aria-checked="${!!S.on}" aria-label="Bán sản phẩm này"><span class="switch ${S.on ? 'on' : ''}" aria-hidden="true"></span><span>${S.on ? 'Đang bán' : 'Đang tắt'}</span></button>`;
    const hdr = v => v !== 'srcs' ? `<div class="modal-hdr"><button type="button" class="cp-act ed-bk" data-back aria-label="Quay lại sản phẩm" data-tip="Quay lại">${ic('arrow-left', 18)}</button><div class="ttl"><span>${v === 'pick' ? 'Thêm nguồn' : 'Kho riêng'}</span><span class="sub ellip">${esc(S.name)}</span></div></div>` : `<div class="modal-hdr"><button type="button" class="cp-act ed-bk" data-x aria-label="Quay lại danh sách" data-tip="Quay lại">${ic('arrow-left', 18)}</button><div class="ttl"><span id="edLg">${CP.logo({ name: S.name, img: S.img, icon: S.ico })}</span><span class="ellip" id="edT">${esc(S.name)}</span></div>${onBtn()}</div>`;
    const footSrc = () => `<span class="ed-ft"></span><button type="button" class="btn btn-ghost no" data-x>${ic('x', 16)}<span>Hủy</span></button><button type="button" class="btn btn-primary" id="edSave" ${m.dirty() ? '' : 'disabled'}>${ic('check', 16)}<span>Lưu</span></button>`;

    E.setView = v => {
      CP.closePop(); E.view = v; E.pane = v === 'pick' ? CP.edPick(E) : v === 'stock' ? CP.edStock(E) : null;
      m.box.classList.toggle('alt', v !== 'srcs'); $('.modal-hdr', m.el).outerHTML = hdr(v); $('.ed-r', m.el).innerHTML = E.pane ? E.pane.html() : srcPane(); $('.cp-mf', m.el).innerHTML = E.pane ? E.pane.foot() : footSrc();
      E.pane && E.pane.mount && E.pane.mount();
    };
    E.refresh = () => {
      const pr = price(), v = $('#edPv', m.el); if (v) v.textContent = pr ? CP.vnd(pr) : '—';
      const h = $('#edPh', m.el); if (h) { const t = document.createElement('div'); t.innerHTML = priceBox(); h.textContent = t.querySelector('#edPh').textContent; }
      const l = $('#edSl', m.el); if (l) l.innerHTML = rows(pr); const y = $('#edWy', m.el); if (y) y.innerHTML = ways(pr); const c = $('.ed-cnt', m.el); if (c && E.view === 'srcs') c.textContent = S.src.length; E.mark();
    };
    E.mark = () => { const b = $('#edSave', m.el); if (b) b.disabled = !m.dirty(); };
    E.reload = async () => { try { const n = await CP.detail(id); D.sources = n.sources; S.src = n.sources.map(s => { const o = S.src.find(x => x.ps === s.ps); return { ...s, _on: o ? o._on : s.on }; }); } catch (e) { } };
    const paintImg = () => { $('#edImg', m.el).outerHTML = imgTile(); const lg = $('#edLg', m.el); if (lg) lg.innerHTML = CP.logo({ name: S.name, img: S.img, icon: S.ico }); E.mark(); };
    const useFile = f => CP.readImage(f).then(s => CP.crop(s, u => { S.img = u; paintImg(); })).catch(CP.fail);

    m.box.innerHTML = hdr('srcs') + `<div class="ed-b"><div class="ed-l">${left()}</div><div class="ed-r"></div></div><div class="cp-mf"></div>`;
    CP.edGuide($('#edGd', m.el), id);
    E.setView(focus === 'pick' || focus === 'stock' ? focus : 'srcs');

    m.el.addEventListener('input', e => {
      const t = e.target; if (E.pane && E.pane.input && E.pane.input(e)) return;
      if (t.id === 'edN') { S.name = t.value; $('#edT', m.el).textContent = t.value || 'Sản phẩm'; }
      else if (t.id === 'edD') S.d = t.value;
      else if (t.id === 'edCap') { S.cap = +t.value.replace(/\D/g, '').slice(0, 10) || ''; t.value = S.cap ? CP.num(S.cap) : ''; E.refresh(); return; }
      else if (t.id === 'edW' || t.id === 'edQ') { t.value = t.value.replace(/\D/g, '').slice(0, 5); S[t.id === 'edW' ? 'w' : 'mq'] = t.value; }
      else if (t.id === 'edPc') { const v = t.value.replace(',', '.').replace(/[^\d.]/g, '').slice(0, 6); t.value = v; S.pct = v === '' ? '' : Math.min(1000, +v); E.refresh(); return; }
      else if (t.id === 'edFx') { S.fixed = +t.value.replace(/\D/g, '').slice(0, 10) || ''; t.value = S.fixed ? CP.num(S.fixed) : ''; E.refresh(); return; }
      E.mark();
    });
    m.el.addEventListener('click', async e => {
      const t = e.target; if (E.pane && E.pane.click && await E.pane.click(e)) return;
      if (t.closest('[data-back]')) { E.setView('srcs'); return; }
      if (t.closest('[data-up]')) { CP.pickFile(useFile); return; }
      if (t.closest('[data-crop]')) { CP.loadImage(S.img).then(s => CP.crop(s, u => { S.img = u; paintImg(); })).catch(CP.fail); return; }
      if (t.closest('[data-imgx]')) { S.img = ''; paintImg(); return; }
      if (t.closest('#edOn')) { S.on = S.on ? 0 : 1; $('#edOn', m.el).outerHTML = onBtn(); E.mark(); return; }
      if (t.closest('[data-rlc]')) { CP.comboPop(t.closest('[data-rlc]'), { items: [['', 'Tự nhận, ' + RL.auto.name], ...RL.list.map(r => [r.id, r.name])] }, S.rid, v => { S.rid = v; $('#edPb', m.el).innerHTML = priceBox(); E.refresh(); }); return; }
      if (t.closest('[data-rle]')) { const r = RL.list.find(x => x.id === S.rid) || RL.auto; CP.ruleEdit(r.id || 'base', null, async () => { const n = await CP.detail(id).catch(() => null); if (n) { RL = n.rule; $('#edPb', m.el).innerHTML = priceBox(); E.refresh(); } }); return; }
      const sq = t.closest('[data-sq]'); if (sq) { CP.comboPop(sq, { items: CP.SHOWQ.map(x => [x[0], x[1]]) }, S.sq, v => { S.sq = v; sq.innerHTML = sqTx(); E.mark(); }); return; }
      const pm = t.closest('[data-pm]'); if (pm) { S.mode = pm.dataset.pm; $('#edPb', m.el).innerHTML = priceBox(); E.refresh(); return; }
      const wy = t.closest('[data-way]'); if (wy) { S.route = wy.dataset.way; E.refresh(); if (S.mode !== 'fixed') $('#edPb', m.el).innerHTML = priceBox(); return; }
      if (t.closest('[data-guard]')) { CP.guard(async () => { const n = await CP.detail(id).catch(() => null); if (n) { D.act = n.act; await E.reload(); E.refresh(); } }); return; }
      if (t.closest('#edAdd')) { CP.menuPop(t.closest('#edAdd'), [{ a: 'pick', i: 'truck', t: 'Nguồn hàng' }, { a: 'stock', i: 'key', t: 'Kho riêng' }], a => E.setView(a)); return; }
      const hs = t.closest('[data-hist]'); if (hs) { CP.history(hs, +hs.dataset.hist); return; }
      const mo = t.closest('[data-more]'); if (mo) { rowMenu(mo, +mo.closest('.ed-row').dataset.i); return; }
      if (t.closest('#edSave')) save();
    });
    function rowMenu(btn, i) {
      const s = S.src[i]; if (!s) return;
      CP.menuPop(btn, [i > 0 && S.route === 'order' && { a: 'top', i: 'arrow-up-to-line', t: 'Lên đầu' }, { a: 'hist', i: 'history', t: 'Lịch sử giá nhập' }, !s.local && { a: 'open', i: 'external-link', t: 'Mở trang nguồn' }, s.local && { a: 'stock', i: 'key', t: 'Nhập thêm tài khoản' },
        { a: 'pause', i: s._on ? 'circle-pause' : 'circle-play', t: s._on ? 'Tạm dừng' : 'Bật lại' }, S.src.length > 1 && { a: 'split', i: 'split', t: 'Tách thành sản phẩm riêng' }, '-', { a: 'detach', i: 'unlink', t: 'Gỡ', danger: true }], async a => {
        if (a === 'top') { S.src.unshift(S.src.splice(i, 1)[0]); E.refresh(); }
        else if (a === 'hist') CP.history(btn, s.item);
        else if (a === 'open') { m.close(); if (!m.el.classList.contains('open')) CP.openSource(s.title); }
        else if (a === 'stock') E.setView('stock');
        else if (a === 'pause') { s._on = s._on ? 0 : 1; E.refresh(); }
        else if (a === 'split') confirmBox({ title: 'Tách thành sản phẩm riêng?', body: 'Nguồn này thành sản phẩm mới, đang tắt bán.', ok: 'Tách', onOk: async () => { if (await CP.act(() => CP.api('POST', '/api/admin/products/' + id + '/split', { ps_id: s.ps }), 'Đã tách')) { m.close(true); CP.loadProducts(true); } } });
        else if (a === 'detach' && await CP.act(() => CP.api('POST', '/api/admin/cat/detach', { product_id: id, item_id: s.item }))) {
          await E.reload(); E.rebase(); E.refresh(); CP.loadProducts(true);
          CP.toast('Đã gỡ ' + (s.local ? 'Kho riêng' : s.title), false, () => CP.act(async () => { await CP.api('POST', '/api/admin/cat/attach', { item_ids: [s.item], product_id: id }); await E.reload(); E.rebase(); E.refresh(); CP.syncAll(true); }));
        }
      });
    }
    E.rebase = () => { const b = JSON.parse(base); b[10] = S.src.map(s => s.ps + ':' + s._on).join(); base = JSON.stringify(b); };
    m.el.addEventListener('dragover', e => { const b = e.target.closest && e.target.closest('#edImg'); if (b) { e.preventDefault(); b.classList.add('over'); } });
    m.el.addEventListener('dragleave', e => { const b = e.target.closest && e.target.closest('#edImg'); b && b.classList.remove('over'); });
    m.el.addEventListener('drop', e => { const b = e.target.closest && e.target.closest('#edImg'); if (!b) return; e.preventDefault(); b.classList.remove('over'); const f = e.dataTransfer.files[0]; f && useFile(f); });
    m.el.addEventListener('paste', e => { const f = [...(e.clipboardData || {}).files || []].find(x => /^image\//.test(x.type)); if (f && !/INPUT|TEXTAREA/.test(e.target.tagName)) { e.preventDefault(); useFile(f); } });
    m.el.addEventListener('pointerdown', e => {
      const g = e.target.closest('[data-grip]'); if (!g || g.disabled) return; e.preventDefault();
      if (e.button) return; const row = g.closest('.ed-row');
      MOTION.drag(row, e, (i, j) => { if (i === j) return; S.src.splice(j, 0, S.src.splice(i, 1)[0]); E.refresh(); });
    });
    m.el.addEventListener('keydown', e => {
      const g = e.target.closest && e.target.closest('[data-grip]'); if (!g || !['ArrowUp', 'ArrowDown'].includes(e.key)) return; e.preventDefault();
      const i = +g.closest('.ed-row').dataset.i, j = i + (e.key === 'ArrowUp' ? -1 : 1); if (j < 0 || j >= S.src.length) return;
      S.src.splice(j, 0, S.src.splice(i, 1)[0]); E.refresh(); const n = $('#edSl', m.el).children[j]; n && n.querySelector('[data-grip]').focus();
    });
    async function save() {
      if (!S.name.trim()) { CP.toast('Nhập tên sản phẩm', true); $('#edN', m.el).focus(); return; }
      if (S.mode === 'fixed' && !(+S.fixed > 0)) { CP.toast('Nhập giá bán', true); return; }
      const body = { name: S.name.trim(), description: S.d, warranty_days: +S.w || 0, enabled: S.on, image: S.img, icon: S.ico, max_qty: +S.mq || 0, show_mode: S.sq, max_cost: +S.cap || 0, route: S.route === D.routing_default && !D.route ? '' : S.route,
        retail_mode: S.mode === 'pct' && S.pct === '' ? 'rule' : S.mode, price_rule: S.mode === 'rule' ? S.rid : '', retail_pct: S.mode === 'pct' && S.pct !== '' ? +S.pct : null, retail_fixed: S.mode === 'fixed' ? +S.fixed : null,
        sources: S.src.map((s, i) => ({ ps_id: s.ps, priority: (i + 1) * 10, enabled: s._on })) };
      const b = $('#edSave', m.el); b.disabled = true;
      const r = await CP.act(() => CP.api('PUT', '/api/admin/products/' + id, body), 'Đã lưu');
      if (r) { base = snap(); m.close(true); CP.loadProducts(true); } else E.mark();
    }
    m.onClose = () => { if (CP.edCur === E) CP.edCur = null; };
  };
})();
