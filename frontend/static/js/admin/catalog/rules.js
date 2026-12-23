'use strict';
(function () {
  const CP = window.CP, $ = CP.$, esc = CP.esc, ic = CP.ic;
  const KIND = [['pct', 'Theo phần trăm', 'percent', 'Một mức lãi cho mọi giá'], ['tier', 'Theo khoảng giá', 'chart-no-axes-column-decreasing', 'Hàng rẻ lãi cao, hàng đắt lãi thấp'], ['add', 'Cộng tiền', 'circle-plus', 'Giá nhập cộng một khoản']];
  const ROUND = [['up', 'Làm tròn lên'], ['nearest', 'Làm tròn gần nhất'], ['down', 'Làm tròn xuống'], ['nine', 'Đuôi số 9']], STEP = [100, 500, 1000, 2000, 5000, 10000];
  const TIER = [[0, 60], [20000, 40], [100000, 25], [500000, 15]];
  const load = () => CP.api('GET', '/api/admin/cat/rules');
  const uses = (D, r) => D.products.filter(p => !p.own && p.eff === r.id);
  const where = (D, r) => r.id === '' ? 'Mọi sản phẩm còn lại' : r.cats.length ? r.cats.join(', ') : uses(D, r).length ? 'Sản phẩm chọn riêng' : 'Chưa áp dụng';

  CP.rulesPanel = async (host, done) => {
    let D; host.innerHTML = CP.skel(4); try { D = await load(); } catch (e) { CP.fail(e); return; }
    const combo = (id, cur, items, i, t) => CP.combo({ id, t, i, items, plain: 1 }, cur);
    const row = r => { const n = uses(D, r).length; return `<div class="ed-row rl-r" data-rl="${r.id || 'base'}"><button type="button" class="ed-nm" data-open><span class="ci ${r.id ? { pct: 't-blue', tier: 't-violet', add: 't-green' }[r.kind] : 't-grey'}">${ic(KIND.find(k => k[0] === r.kind)[2], 16)}</span><span class="ed-tx"><span class="t">${esc(r.name)}</span><span class="t2">${esc(where(D, r))}</span></span></button><span data-l="Cách tính">${esc(CP.ruleTx(r))}</span><span class="num" data-l="Lãi tối thiểu">${r.min_profit ? CP.vnd(r.min_profit) : '<span class="cp-mut">—</span>'}</span><span class="num" data-l="Sản phẩm">${n || '<span class="cp-mut">0</span>'}</span>${r.id ? `<button type="button" class="cp-act" data-rm aria-label="Thao tác với ${esc(r.name)}" aria-haspopup="menu">${ic('ellipsis', 16)}</button>` : '<span></span>'}</div>`; };
    const paint = () => {
      const own = D.products.filter(p => p.own).length;
      host.innerHTML = `<section><div class="ed-rh"><h3>Các quy tắc</h3><span class="ed-cnt">${D.rules.length + 1}</span><span class="cp-fill"></span><button type="button" class="btn ed-add" data-new>${ic('plus', 16)}<span>Thêm quy tắc</span></button></div>
<div class="ed-tbl prt"><div class="ed-th"><span>Quy tắc</span><span>Cách tính</span><span class="num">Lãi tối thiểu</span><span class="num">Sản phẩm</span><span></span></div>${D.rules.map(row).join('')}${row(D.base)}${own ? `<div class="ed-row rl-r own"><span class="ed-nm"><span class="ci t-amber">${ic('tag', 16)}</span><span class="ed-tx"><span class="t">Giá riêng</span><span class="t2">Đặt trong từng sản phẩm, luôn được ưu tiên</span></span></span><span data-l="Cách tính">Theo sản phẩm</span><span class="num" data-l="Lãi tối thiểu"><span class="cp-mut">—</span></span><span class="num" data-l="Sản phẩm">${own}</span><span></span></div>` : ''}</div></section>
<section class="rl-2"><div><h3>Làm tròn giá bán</h3><div class="cp-cbs">${combo('rmode', D.mode, ROUND, 'arrow-up-down', 'Cách làm tròn')}${combo('rstep', D.step, STEP.map(v => [v, 'Bội số ' + CP.vnd(v)]), 'hash', 'Bội số làm tròn')}<span class="cp-hint">Giá nhập 13.200đ bán ${CP.vnd(CP.applyRule(13200, D.base, D))}</span></div></div>
<div><h3>Khi giá cố định không còn đủ lãi</h3><div class="cp-cbs">${combo('rlow', D.on_cost_up === 'hide' ? 'hide' : 'auto', [['auto', 'Vẫn bán'], ['hide', 'Tự ẩn khỏi cửa hàng']], 'eye-off', 'Khi giá cố định không còn đủ lãi')}</div></div></section>`;
    };
    const reload = async () => { try { D = await load(); if (host.isConnected) paint(); } catch (e) { } done && done(); };
    paint();
    host.onclick = e => {
      const cb = e.target.closest('[data-cb]'), rm = e.target.closest('[data-rm]'), r = e.target.closest('[data-rl]');
      if (e.target.closest('[data-new]')) { CP.ruleEdit('new', D, reload); return; }
      if (cb) {
        const k = cb.dataset.cb, o = { rmode: [ROUND, D.mode, 'mode'], rstep: [STEP.map(v => [v, 'Bội số ' + CP.vnd(v)]), D.step, 'step'], rlow: [[['auto', 'Vẫn bán'], ['hide', 'Tự ẩn khỏi cửa hàng']], D.on_cost_up === 'hide' ? 'hide' : 'auto', 'on_cost_up'] }[k];
        CP.comboPop(cb, { items: o[0] }, o[1], async v => { if (await CP.act(() => CP.api('PUT', '/api/admin/settings', { pricing: { [o[2]]: k === 'rstep' ? +v : v } }), 'Đã lưu')) reload(); }); return;
      }
      if (rm) {
        const x = D.rules.find(q => q.id === r.dataset.rl);
        CP.menuPop(rm, [{ a: 'edit', i: 'pencil', t: 'Sửa' }, '-', { a: 'del', i: 'trash', t: 'Xóa', danger: true }], a => {
          if (a === 'edit') CP.ruleEdit(x.id, D, reload);
          else confirmBox({ title: 'Xóa quy tắc ' + x.name + '?', body: uses(D, x).length + ' sản phẩm sẽ về quy tắc chung và đổi giá theo.', ok: 'Xóa', danger: true, onOk: async () => { if (await CP.act(() => CP.api('DELETE', '/api/admin/cat/rules/' + x.id), 'Đã xóa quy tắc')) reload(); } });
        }); return;
      }
      if (r) CP.ruleEdit(r.dataset.rl, D, reload);
    };
  };
  CP.rules = done => { const m = CP.modal('rlm', CP.mhdr('Quy tắc giá bán') + `<div class="gd-b"></div><div class="cp-mf"><span class="cp-fill"></span><button type="button" class="btn btn-ghost" data-x>${ic('x', 16)}<span>Đóng</span></button></div>`); let ch = false; CP.rulesPanel($('.gd-b', m.el), () => { ch = true; }); m.onClose = () => { if (ch) { CP.syncAll(true); done && done(); } }; };

  CP.ruleEdit = async (id, D, done) => {
    const isB = id === 'base', isN = id === 'new';
    const m = CP.modal('rle', CP.mhdr(isN ? 'Quy tắc mới' : isB ? 'Quy tắc chung' : 'Sửa quy tắc') + `<div class="ed-b"><div class="ed-l"></div><div class="ed-r"></div></div><div class="cp-mf"><span class="ed-ft" id="rlF" aria-live="polite"></span><button type="button" class="btn btn-ghost no" data-x>${ic('x', 16)}<span>Hủy</span></button><button type="button" class="btn btn-primary" id="rlSave">${ic('check', 16)}<span>Lưu</span></button></div>`);
    if (!D) try { D = await load(); } catch (e) { m.close(true); CP.fail(e); return; }
    const o = isB ? D.base : isN ? { ...D.base, name: '', cats: [], id: 'new' } : D.rules.find(r => r.id === id); if (!o) { m.close(true); return; }
    const S = { name: o.name, kind: o.kind, pct: o.pct, add: o.add || '', min: o.min_profit || '', cats: [...o.cats], t: TIER.map(([f, p], i) => o.tiers.length ? { from: o.tiers[i] ? o.tiers[i].from : '', pct: o.tiers[i] ? o.tiers[i].pct : '' } : { from: f, pct: p }) };
    const set = new Set(D.products.filter(p => !p.own && p.rid === id).map(p => p.id)); let q = '';
    const rule = () => ({ id, name: S.name.trim(), kind: S.kind, pct: +S.pct || 0, add: +S.add || 0, min_profit: +S.min || 0, cats: S.cats, tiers: S.t.map((t, i) => ({ from: i ? t.from : 0, pct: t.pct })).filter((t, i) => t.pct !== '' && (!i || +t.from > 0)).map(t => ({ from: +t.from, pct: +t.pct })).sort((a, b) => a.from - b.from) });
    const byCat = p => !p.own && !p.rid && S.cats.includes(p.cat);
    const eff = p => isB ? !p.own && p.eff === '' : set.has(p.id) || byCat(p);
    const np = p => p.cost && eff(p) ? CP.applyRule(p.cost, rule(), D) : null;
    const snap = () => JSON.stringify([rule(), [...set].sort()]), base = snap(); m.dirty = () => snap() !== base;
    const inp = (k, v, u, l, ph, i) => `<div class="ed-f">${l ? `<label for="rl_${k}">${l}</label>` : ''}<div class="ed-sfx"><input id="rl_${k}" data-k="${k}" ${i != null ? `data-i="${i}"` : ''} inputmode="numeric" autocomplete="off" placeholder="${ph || ''}" value="${u === 'đ' && v !== '' ? CP.num(v) : String(v).replace('.', ',')}" ${l ? '' : `aria-label="${k === 'tf' ? 'Giá nhập từ' : 'Phần trăm lãi'} khoảng ${i + 1}"`}><span>${u}</span></div></div>`;
    const body = () => S.kind === 'pct' ? inp('pct', S.pct, '%', 'Lãi trên giá nhập') : S.kind === 'add' ? inp('add', S.add, 'đ', 'Cộng thêm', 'Ví dụ 5.000')
      : `<div class="rul-t"><span>Giá nhập từ</span><span>Lãi</span>${S.t.map((t, i) => (i ? inp('tf', t.from, 'đ', '', 'Bỏ trống', i) : '<div class="rl-z">0đ</div>') + inp('tp', t.pct, '%', '', '', i)).join('')}</div>`;
    const kinds = () => KIND.map(([k, t, i, d]) => `<button type="button" role="radio" aria-checked="${S.kind === k}" class="ed-way ${S.kind === k ? 'on' : ''}" data-kind="${k}"><span class="h">${ic(i, 16)}<span>${t}</span></span><span class="n">${d}</span></button>`).join('');
    const catBox = () => isB ? '' : `<div class="ed-f"><label>Áp dụng cho danh mục</label><button type="button" class="cp-cb rl-c" data-cats aria-haspopup="menu" aria-label="Chọn danh mục">${ic('layout-grid', 16)}<span class="v">${S.cats.length ? esc(S.cats.join(', ')) : 'Không theo danh mục'}</span><span class="cb-ud">${ic('chevrons-up-down', 14)}</span></button></div>`;
    $('.ed-l', m.el).innerHTML = `${isB ? '' : `<div class="ed-f"><label for="rlN">Tên quy tắc</label><input class="ed-in" id="rlN" maxlength="60" placeholder="Ví dụ: Hàng giá rẻ" value="${esc(S.name)}" autocomplete="off"></div>`}<div class="ed-ways one" id="rlK" role="radiogroup" aria-label="Cách tính giá">${kinds()}</div><div id="rlB">${body()}</div>${inp('min', S.min, 'đ', 'Lãi tối thiểu mỗi đơn', 'Không đặt')}<div id="rlC">${catBox()}</div>`;
    $('.ed-r', m.el).innerHTML = `<div class="ed-rh"><h3>${isB ? 'Sản phẩm theo quy tắc chung' : 'Sản phẩm áp dụng'}</h3><span class="ed-cnt" id="rlCnt"></span><div class="cp-search">${ic('search', 16)}<input id="rlQ" type="text" placeholder="Tìm sản phẩm" aria-label="Tìm sản phẩm" autocomplete="off"></div></div>
<div class="ed-tbl rlp ${isB ? 'nb' : ''}"><div class="ed-th">${isB ? '' : '<span></span>'}<span>Sản phẩm</span><span class="num">Giá nhập</span><span class="num">Giá đang bán</span><span class="num">Giá mới</span><span class="num">Lãi mỗi đơn</span></div><div class="ed-tb" id="rlP"></div></div>`;
    const row = p => { const on = eff(p), n = np(p), lock = byCat(p) && !set.has(p.id), pr = n == null ? p.price : n; return `<div class="ed-row pk ${on && !isB ? 'on' : ''} ${isB || lock ? 'lock' : ''}" data-id="${p.id}">${isB ? '' : `<label class="cp-hit"><input type="checkbox" class="cb" data-ck aria-label="Áp dụng cho ${esc(p.name)}" ${on ? 'checked' : ''} ${lock ? 'disabled' : ''}></label>`}<div class="ed-nm">${CP.logo(p)}<div class="ed-tx"><span class="t">${esc(p.name)}</span><span class="t2">${lock ? 'Theo danh mục ' + esc(p.cat) : p.own && !on ? 'Đang đặt giá riêng' : p.rid && !on ? esc((D.rules.find(r => r.id === p.rid) || {}).name || '') : esc(p.cat || '')}</span></div></div><span class="num" data-l="Giá nhập">${CP.vnd(p.cost)}</span><span class="num" data-l="Đang bán">${CP.vnd(p.price)}</span><span class="num ${n != null && n !== p.price ? 'w5' : 'cp-mut'}" data-l="Giá mới">${n != null && n !== p.price ? CP.vnd(n) : '—'}</span><span class="num" data-l="Lãi">${CP.profit(p.cost && pr ? pr - p.cost : null)}</span></div>`; };
    let vl = CP.vlist($('#rlP', m.el), { rowH: () => innerWidth <= 767 ? 88 : 52, row: p => row(p) });
    const list = () => { const ws = CP.words(q); return D.products.filter(p => (!isB || eff(p)) && (!ws.length || CP.hit(CP.norm(p.name + ' ' + p.cat), ws))).sort((a, b) => first.has(b.id) - first.has(a.id) || a.name.localeCompare(b.name, 'vi')); };
    const first = new Set(D.products.filter(eff).map(p => p.id));
    const paint = () => { const l = list(), ch = D.products.filter(p => { const n = np(p); return n != null && n !== p.price; }).length, n = D.products.filter(eff).length; vl.set(l); $('#rlCnt', m.el).textContent = n; $('#rlF', m.el).textContent = ch ? ch + ' giá sẽ đổi' : ''; $('#rlSave', m.el).disabled = !m.dirty(); };
    paint();
    m.el.addEventListener('input', e => {
      const t = e.target, k = t.dataset.k, i = +t.dataset.i;
      if (t.id === 'rlQ') { q = t.value; paint(); return; } if (t.id === 'rlN') { S.name = t.value; paint(); return; } if (!k) return;
      if (k === 'pct' || k === 'tp') { let v = t.value.replace(/[^\d.,]/g, '').slice(0, 6); if (+v.replace(',', '.') > 1000) v = '1000'; t.value = v; const n = v === '' ? '' : +v.replace(',', '.') || 0; if (k === 'pct') S.pct = n; else S.t[i].pct = n; }
      else { const n = +t.value.replace(/\D/g, '').slice(0, 10) || ''; t.value = n === '' ? '' : CP.num(n); if (k === 'tf') S.t[i].from = n; else S[k] = n; }
      paint();
    });
    m.el.addEventListener('click', async e => {
      const t = e.target, kd = t.closest('[data-kind]'), rw = t.closest('.ed-row.pk'), ct = t.closest('[data-cats]');
      if (kd) { S.kind = kd.dataset.kind; $('#rlK', m.el).innerHTML = kinds(); $('#rlB', m.el).innerHTML = body(); paint(); return; }
      if (ct) {
        const pick = () => CP.menuPop(ct, D.cats.map(c => ({ a: c, t: c, on: S.cats.includes(c), n: D.products.filter(p => p.cat === c).length })), c => { S.cats = S.cats.includes(c) ? S.cats.filter(x => x !== c) : [...S.cats, c]; $('.v', ct).textContent = S.cats.join(', ') || 'Không theo danh mục'; paint(); pick(); });
        pick(); return;
      }
      if (rw && !rw.classList.contains('lock')) { if (t.closest('.cp-hit') && t.tagName !== 'INPUT') return; const x = +rw.dataset.id; set.has(x) ? set.delete(x) : set.add(x); paint(); return; }
      if (t.closest('#rlSave')) {
        const r = rule(); if (!isB && !r.name) { CP.toast('Nhập tên quy tắc', true); $('#rlN', m.el).focus(); return; }
        if (r.kind === 'add' && !r.add) { CP.toast('Nhập số tiền cộng thêm', true); return; } if (r.kind === 'tier' && !r.tiers.length) { CP.toast('Nhập phần trăm lãi', true); return; }
        $('#rlSave', m.el).disabled = true; const x = await CP.act(() => CP.api('PUT', '/api/admin/cat/rules/' + id, isB ? { rule: r } : { rule: r, products: [...set] }), 'Đã lưu quy tắc');
        if (x) { m.close(true); CP.syncAll(true); done && done(x.id); } else paint();
      }
    });
  };
})();
