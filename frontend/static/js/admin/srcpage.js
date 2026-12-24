'use strict';
(function () {
  let X = null, tab = 'wal', W = { k: '', p: 1, rows: [], more: false };
  const p2 = n => String(n).padStart(2, '0'), dtm = t => { const d = new Date(t * 1000), y = d.getFullYear() !== new Date().getFullYear(); return `${p2(d.getHours())}:${p2(d.getMinutes())} ${p2(d.getDate())}/${p2(d.getMonth() + 1)}${y ? '/' + d.getFullYear() : ''}`; };
  const pc = v => (Math.round(v * 10) / 10 + '%').replace('.', ','), sg = v => (v > 0 ? '+' : v < 0 ? '−' : '') + fmt(Math.abs(v)), num = v => v < 10 ? String(v).replace('.', ',') : String(Math.floor(v));
  const none = t => PP.none(t), tbl = (h, r, c) => PP.table(h, r, c);
  window.srcPage = function (d) {
    const same = X && X.head.id === d.head.id; X = d; if (!same) { tab = d.head.kind === 'local' ? 'prod' : 'wal'; } W = { k: same ? W.k : '', p: 1, rows: [], more: false };
    const h = d.head, w = d.wal, own = h.kind === 'local', R = d.rows, sum = k => R.reduce((a, x) => a + x[k], 0), rev = sum('rev'), cost = sum('cost'), qty = sum('qty'), pro = rev - cost, n = d.fail.n || 0, bad = d.fail.failed || 0;
    const on = d.trend && d.trend.rows.some(x => x.qty || x.rev || x.bal), P = PP, red = d.days != null && d.days < 3;
    const tabs = [['wal', 'Lịch sử ví'], ['prod', 'Sản phẩm ' + R.length], ['user', 'Khách mua ' + d.users.length], ['err', 'Lỗi, sự cố ' + (d.errs.length + d.incidents.length)]].filter(t => !own || t[0] !== 'wal');
    const T = (i, l, v, s, tone, k, go) => `<button type="button" class="ngp-k ${tone ? 't-' + tone : ''}" ${k ? `data-k="${k}"` : `onclick="srcTab('${go}')"`}><span>${ic(i, 15)}${l}</span><b class="tnum">${v}${s ? `<small>${s}</small>` : ''}</b></button>`;
    const L = (c, l, v, k) => `<${k ? `button type="button" class="ngp-k" data-k="${k}"` : 'div'}><i style="background:${c}"></i><span>${l}</span><b class="tnum">${v}</b></${k ? 'button' : 'div'}>`;
    const left = own ? (rev ? [[['', cost, 'var(--c-cost)'], ['', Math.max(0, pro), 'var(--c-net)']], pc(100 * pro / rev), 'lãi', L('var(--c-cost)', 'Tiền nhập', fmt(cost))] : null)
      : [[['', Math.max(0, h.balance), 'var(--t-amber)'], ['', w.dung, 'var(--t-violet)']], d.days != null ? num(d.days) + ' ngày' : '—', d.days != null ? 'đủ mua' : 'chưa mua', L('var(--t-amber)', 'Còn trong ví', fmt(h.balance), on && 'bal') + L('var(--t-violet)', 'Đã mua', fmt(w.dung)) + `<div class="sum"><span>Đã nạp ${w.n > 1 ? w.n + ' lần' : ''}</span><b class="tnum">${fmt(w.nap)}</b></div>`];
    const zs = !h.enabled ? ['mu', 'Đang tắt'] : h.status === 'err' ? ['bad', 'Mất kết nối'] : null;
    return {
      hdr: `<button type="button" class="sl-bt" onclick="srcPick(${h.id})" aria-label="Đổi logo nguồn" data-tip="Đổi logo">${kit.src(h.id, 26, h)}</button><span>${esc(h.name)}</span>${zs ? `<em class="ngp-st ${zs[0]}">${zs[1]}</em>` : ''}`,
      body: `<div class="dw-body pp-b ngp-b"><div class="pp-m"><div class="ngp ${left ? '' : 'one'}">${left ? `<section class="ngp-w ${red ? 'red' : ''}">${bzDonut(left[0], left[1], left[2]).split('<dl')[0]}<div class="ngp-l">${left[3]}</div></section>` : ''}
        <section class="ngp-m"><div class="ngp-t">${T('banknote', 'Doanh thu', fmt(rev), '', 'blue', on && 'rev', 'prod')}${T('trend', 'Lãi', sg(pro), rev ? pc(100 * pro / rev) : '', pro < 0 ? 'red' : 'green', on && 'profit', 'prod')}${T('truck', 'Giao đủ', n ? pc(100 * (n - bad) / n) : '—', n && bad ? bad + ' lỗi' : '', n && bad / n >= .15 ? 'red' : '', '', 'err')}${T('shield', 'Bảo hành', fmtN(d.war), qty && d.war ? pc(100 * d.war / qty) : '', '', '', 'prod')}</div>${on ? '<div class="bz-a" id="bzD"></div>' : `<div class="bz-e">${ic('trend', 20)}<span>Chưa bán trong kỳ này</span></div>`}</section></div>${P.tabs('srcTabs', tabs, tab, 'srcTab')}<div class="pp-w2" id="srcT"></div></div></div>`,
      after() { if (on) { const F = { rev: 'rev', profit: 'profit', bal: 'bal' }, go = k => { document.querySelectorAll('#drawer .ngp-k[data-k]').forEach(e => { const x = e.dataset.k === k; e.classList.toggle('on', x); e.setAttribute('aria-pressed', x); }); bzChart('bzD', '', d.trend, F[k], fmt, 158); }; document.querySelectorAll('#drawer .ngp-k[data-k]').forEach(e => { e.onclick = () => go(e.dataset.k); }); go(own ? 'rev' : 'bal'); } paint(); }
    };
  };
  window.srcTab = t => { tab = t; PP.tabOn('srcTabs', t); paint(); };
  function paint() {
    const box = document.getElementById('srcT'); if (!box) return; if (tab === 'wal') { wal(box); return; } box.innerHTML = '<div class="pp-t"></div>'; const el = box.firstChild, pr = v => `<td class="num tnum ${v < 0 ? 'biz-bad' : 'biz-ok'}">${sg(v)}</td>`;
    if (tab === 'prod') el.innerHTML = X.rows.length ? tbl([['Sản phẩm'], ['Đã bán', 1], ['Tiền nhập', 1], ['Doanh thu', 1], ['Lãi', 1]], X.rows.map(x => `<tr class="clickable" onclick="bzDrill('prod',${x.id})"><td><span class="src-c">${window.khLg ? khLg(x.name) : ''}<span>${esc(x.name)}</span></span></td><td class="num tnum">${x.qty}</td><td class="num tnum">${fmt(x.cost)}</td><td class="num tnum">${fmt(x.rev)}</td>${pr(x.rev - x.cost)}</tr>`).join('')) : none('Chưa bán trong kỳ này.');
    if (tab === 'user') el.innerHTML = X.users.length ? tbl([['Khách'], ['Đơn', 1], ['Doanh thu', 1], ['Mua gần nhất', 1]], X.users.map(x => `<tr class="clickable" onclick="bzDrill('user',${x.id})"><td>${esc(x.name)}</td><td class="num tnum">${x.orders}</td><td class="num tnum">${fmt(x.rev)}</td><td class="num tnum muted">${dtm(x.last)}</td></tr>`).join('')) : none('Chưa có khách mua trong kỳ này.');
    if (tab === 'err') { const K = { down: 'Mất kết nối', wallet: 'Ví hết tiền', auth: 'Sai khóa API' }, len = (a, b) => { const m = Math.max(1, Math.round((b - a) / 60)); return m < 60 ? m + ' phút' : m < 1440 ? Math.round(m / 60) + ' giờ' : Math.round(m / 1440) + ' ngày'; };
      const L = X.incidents.map(i => [i.started_at, K[i.kind] ? i.kind : 'down', K[i.kind] || K.down, '', i.ended_at ? 'Nối lại sau ' + len(i.started_at, i.ended_at) : 'Đang xảy ra', !i.ended_at]).concat(X.errs.map(e => [e.at, 'order', e.name, e.error || 'Nguồn từ chối', '', 0, e.code])).sort((a, b) => b[0] - a[0]), I = { down: 'unlink', wallet: 'wallet', auth: 'key-round', order: 'circle-x' };
      el.innerHTML = L.length ? tbl([['Thời gian'], ['Sự việc'], ['Chi tiết']], L.map(r => `<tr ${r[6] ? `class="clickable" onclick="openOrder('${esc(r[6])}',1)"` : ''}><td class="tnum muted nowrap">${dtm(r[0])}</td><td><span class="ngp-i bad">${ic(I[r[1]], 15)}<span>${esc(r[2])}</span></span></td><td class="${r[5] ? 'biz-bad' : 'muted'}">${esc(r[3] || r[4])}</td></tr>`).join(''), 'ngp-c') : none('Không có lỗi nào trong kỳ.'); }
    pgLabel();
  }
  const WHAT = r => { const w = { open: ['history', '', 'Số dư trước khi theo dõi'], topup: ['arrow-down', 'ok', 'Nạp tiền'], buy: ['shopping-cart', '', esc(r.name || 'Mua hàng') + (r.qty > 1 ? ' ×' + r.qty : '')], back: ['rotate-ccw', 'ok', 'Trả lại' + (r.name ? ' ' + esc(r.name) : ' tiền')] }[r.kind] || ['minus', '', esc(r.note || 'Trừ khác')]; return `<span class="ngp-i ${w[1]}">${ic(w[0], 15)}<span>${w[2]}</span></span>`; };
  async function wal(el) {
    const FK = [['', 'Tất cả'], ['in', 'Nạp tiền'], ['buy', 'Mua hàng'], ['other', 'Khác']];
    el.innerHTML = `<div class="bz-bar wl-b"><div class="bz-ch" role="group">${FK.map(f => `<button type="button" class="${W.k === f[0] ? 'on' : ''}" onclick="srcKind('${f[0]}')">${f[1]}</button>`).join('')}</div>${X.wal.open > 0 ? `<span class="cp-fill"></span><button type="button" class="btn btn-ghost btn-sm" onclick="srcAdd()">${ic('plus', 14)}Ghi lần nạp cũ</button>` : ''}</div><div class="pp-t" id="wlT">${W.rows.length ? '' : (typeof dsk === 'function' ? dsk(5) : '')}</div>`;
    await load();
  }
  let PRE = null; const get = (id, k, p) => API.get(`/api/admin/suppliers/${id}/wallet?kind=${k}&page=${p}`);
  window.srcPre = id => { PRE = { id, p: get(id, '', 1).catch(() => null) }; };
  async function load(more) {
    const id = X.head.id, k = W.k; let d; const pre = PRE; PRE = null; try { d = await (pre && pre.id === id && !k && W.p === 1 ? pre.p.then(x => x || get(id, k, 1)) : get(id, k, W.p)); } catch (e) { toast(e.message, 1); return; }
    const el = document.getElementById('wlT'); if (!el || !X || X.head.id !== id || W.k !== k || tab !== 'wal') return; W.rows = more ? W.rows.concat(d.rows) : d.rows; W.more = d.more;
    const del = W.rows.some(r => r.kind === 'topup' && !r.auto);
    el.innerHTML = W.rows.length ? tbl([['Thời gian'], ['Nội dung'], ['Khách'], ['Số tiền', 1], ['Ví còn', 1]].concat(del ? [['', 1]] : []), W.rows.map(r => `<tr ${r.code ? `class="clickable" onclick="openOrder('${esc(r.code)}',1)"` : ''}><td class="tnum muted nowrap">${dtm(r.at)}</td><td class="wl-n">${WHAT(r)}</td><td class="muted">${r.user ? esc(r.user) : ''}</td><td class="num tnum ${r.amount > 0 ? 'biz-ok' : ''}">${sg(r.amount)}</td><td class="num tnum">${fmt(r.bal)}</td>${del ? `<td class="num">${r.kind === 'topup' && !r.auto ? `<button type="button" class="icon-btn" onclick="srcDel(${r.id})" aria-label="Xóa lần nạp này" data-tip="Xóa">${ic('trash-2', 14)}</button>` : ''}</td>` : ''}</tr>`).join(''), 'ngp-c') + (W.more ? `<button type="button" class="btn btn-ghost btn-sm wl-m" onclick="srcMore()">Xem thêm</button>` : '') : none(k === 'in' ? 'Chưa có lần nạp nào.' : 'Chưa có giao dịch.');
    pgLabel();
  }
  window.srcKind = k => { W = { k, p: 1, rows: [], more: false }; paint(); };
  window.srcMore = () => { W.p++; load(true); };
  window.srcRedraw = id => { if (X && X.head.id === id && document.getElementById('srcTabs')) bzDrill('sup', id); };
  window.srcAdd = () => {
    document.getElementById('msgExtra').innerHTML = `<div class="row2"><div class="fg"><label for="waAmt">Số tiền đã nạp</label><div class="sfx"><input id="waAmt" class="inp no-ico tnum" inputmode="numeric" autocomplete="off" oninput="const v=parseN(this.value);this.value=v?fmtN(v):''"><span>đ</span></div></div><div class="fg"><label for="waAt">Ngày nạp</label><input id="waAt" class="inp no-ico tnum" inputmode="numeric" autocomplete="off" placeholder="Ngày/tháng/năm" maxlength="10"></div></div>`;
    confirmBox({ title: 'Ghi lần nạp cũ', body: `Còn ${fmt(X.wal.open)} đã nạp từ trước chưa rõ ngày. Lần nạp mới hệ thống tự ghi.`, ok: 'Ghi lại', keepExtra: true, onOk: async () => {
      const amt = parseN(document.getElementById('waAmt').value), m = document.getElementById('waAt').value.trim().match(/^(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{4})$/), d = m && new Date(+m[3], +m[2] - 1, +m[1], 0, 0); if (!d || d.getDate() !== +m[1]) { toast('Nhập ngày theo dạng 25/11/2026', 1); return; }
      try { await API.post(`/api/admin/suppliers/${X.head.id}/wallet`, { amount: amt, at: Math.floor(d / 1000) }); toast('Đã ghi lần nạp'); bzDrill('sup', X.head.id); } catch (e) { toast(e.message, 1); } } });
  };
  window.srcDel = id => confirmBox({ title: 'Xóa lần nạp này?', body: 'Số tiền trở lại khoản chưa rõ ngày, tổng đã nạp không đổi.', ok: 'Xóa', danger: 1, onOk: async () => { try { await API.del(`/api/admin/suppliers/${X.head.id}/wallet/${id}`); bzDrill('sup', X.head.id); } catch (e) { toast(e.message, 1); } } });
})();
