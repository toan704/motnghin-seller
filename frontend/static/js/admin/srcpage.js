'use strict';
(function () {
  let X = null, tab = 'wal', W = { k: '', p: 1, rows: [], more: false };
  const p2 = n => String(n).padStart(2, '0'), dtm = t => { const d = new Date(t * 1000), y = d.getFullYear() !== new Date().getFullYear(); return `${p2(d.getHours())}:${p2(d.getMinutes())} ${p2(d.getDate())}/${p2(d.getMonth() + 1)}${y ? '/' + d.getFullYear() : ''}`; };
  const pc = v => (Math.round(v * 10) / 10 + '%').replace('.', ','), sg = v => (v > 0 ? '+' : v < 0 ? '−' : '') + fmt(Math.abs(v)), num = v => v < 10 ? String(v).replace('.', ',') : String(Math.floor(v));
  const none = t => PP.none(t), tbl = (h, r) => PP.table(h, r);
  window.srcPage = function (d) {
    const same = X && X.head.id === d.head.id; X = d; if (!same) { tab = d.head.kind === 'local' ? 'prod' : 'wal'; } W = { k: same ? W.k : '', p: 1, rows: [], more: false };
    const h = d.head, w = d.wal, own = h.kind === 'local', R = d.rows, sum = k => R.reduce((a, x) => a + x[k], 0), rev = sum('rev'), cost = sum('cost'), qty = sum('qty'), pro = rev - cost, n = d.fail.n || 0, bad = d.fail.failed || 0;
    const other = w.back - w.khac, on = d.trend && d.trend.rows.some(x => x.qty || x.rev || x.bal), P = PP;
    const tabs = [['wal', 'Lịch sử ví'], ['prod', 'Sản phẩm ' + R.length], ['user', 'Khách mua ' + d.users.length], ['err', 'Lỗi, sự cố ' + (d.errs.length + d.incidents.length)]].filter(t => !own || t[0] !== 'wal');
    return {
      hdr: `<button type="button" class="sl-bt" onclick="srcPick(${h.id})" aria-label="Đổi logo nguồn" data-tip="Đổi logo">${kit.src(h.id, 20, h)}</button><span>${esc(h.name)}</span>`,
      aside: (own ? '' : P.group('Ví ở nguồn', [P.row('Còn trong ví', fmt(h.balance), d.days != null ? 'Đủ mua khoảng ' + num(d.days) + ' ngày' : 'Tuần này chưa mua', d.days != null && d.days < 3 ? 'red' : 'amber', 'bal'), P.row('Đã nạp', fmt(w.nap), w.top_at ? `${w.n} lần, gần nhất ${dtm(w.top_at)}` : '', 'blue'), P.row('Đã mua hàng', fmt(w.dung), w.nap ? pc(100 * w.dung / w.nap) + ' số tiền đã nạp' : '', 'violet'), (w.back || w.khac) && P.row('Cộng trừ khác', sg(other), 'Nguồn trả lại hoặc trừ ngoài đơn')]))
        + P.group('Trong kỳ đang xem', [P.row('Doanh thu', fmt(rev), fmtN(qty) + ' sản phẩm', 'blue', 'rev'), P.row('Tiền nhập', fmt(cost)), P.row('Lãi', sg(pro), rev ? 'Giữ lại ' + pc(100 * pro / rev) + ' doanh thu' : '', pro < 0 ? 'red' : 'green', 'profit'), P.row('Giao đủ', n ? pc(100 * (n - bad) / n) : '—', n ? `${fmtN(bad)} lỗi trên ${fmtN(n)} lần mua` : ''), P.row('Bảo hành', fmtN(d.war), qty ? pc(100 * d.war / qty) + ' số đã bán' : '', d.war ? 'red' : '')]),
      main: P.chart(on) + P.tabs('srcTabs', tabs, tab, 'srcTab') + '<div class="pp-w2" id="srcT"></div>',
      after() { if (on) P.draw(d.trend, own ? 'rev' : 'bal'); paint(); }
    };
  };
  window.srcTab = t => { tab = t; PP.tabOn('srcTabs', t); paint(); };
  function paint() {
    const box = document.getElementById('srcT'); if (!box) return; if (tab === 'wal') { wal(box); return; } box.innerHTML = '<div class="pp-t"></div>'; const el = box.firstChild, pr = v => `<td class="num tnum ${v < 0 ? 'biz-bad' : 'biz-ok'}">${sg(v)}</td>`;
    if (tab === 'prod') el.innerHTML = X.rows.length ? tbl([['Sản phẩm'], ['Đơn', 1], ['Đã bán', 1], ['Doanh thu', 1], ['Tiền nhập', 1], ['Lãi', 1]], X.rows.map(x => `<tr class="clickable" onclick="bzDrill('prod',${x.id})"><td>${esc(x.name)}</td><td class="num tnum">${x.orders}</td><td class="num tnum">${x.qty}</td><td class="num tnum">${fmt(x.rev)}</td><td class="num tnum">${fmt(x.cost)}</td>${pr(x.rev - x.cost)}</tr>`).join('')) : none('Chưa bán hàng của nguồn này trong kỳ.');
    if (tab === 'user') el.innerHTML = X.users.length ? tbl([['Khách'], ['Đơn', 1], ['Sản phẩm', 1], ['Doanh thu', 1], ['Mua gần nhất', 1]], X.users.map(x => `<tr class="clickable" onclick="bzDrill('user',${x.id})"><td>${esc(x.name)}</td><td class="num tnum">${x.orders}</td><td class="num tnum">${x.qty}</td><td class="num tnum">${fmt(x.rev)}</td><td class="num tnum muted">${dtm(x.last)}</td></tr>`).join('')) : none('Chưa có khách mua hàng của nguồn này trong kỳ.');
    if (tab === 'err') { const K = { down: 'Không phản hồi', wallet: 'Hết tiền trong ví', auth: 'Sai khóa API' }, len = (a, b) => { const m = Math.max(1, Math.round((b - a) / 60)); return m < 60 ? m + ' phút' : m < 1440 ? Math.round(m / 60) + ' giờ' : Math.round(m / 1440) + ' ngày'; };
      const L = X.incidents.map(i => [i.started_at, K[i.kind] || K.down, i.message, i.ended_at ? 'Đã nối lại sau ' + len(i.started_at, i.ended_at) : 'Đang xảy ra', !i.ended_at]).concat(X.errs.map(e => [e.at, 'Đơn không giao được', e.name + ', ' + (e.error || 'Nguồn từ chối đơn'), `<button type="button" class="cell-link tnum" onclick="openOrder('${esc(e.code)}',1)">${esc(e.code)}</button>`, 0])).sort((a, b) => b[0] - a[0]);
      el.innerHTML = L.length ? tbl([['Thời gian'], ['Việc xảy ra'], ['Chi tiết'], ['Kết quả']], L.map(r => `<tr><td class="tnum muted nowrap">${dtm(r[0])}</td><td>${r[1]}</td><td class="muted">${esc(r[2] || '')}</td><td class="${r[4] ? 'biz-bad' : ''}">${r[3]}</td></tr>`).join('')) : none('Không có lỗi nào trong kỳ.'); }
    pgLabel();
  }
  const WHAT = r => r.kind === 'open' ? 'Số dư trước khi theo dõi' : r.kind === 'topup' ? 'Nạp tiền' + (r.note ? `<small>${esc(r.note)}</small>` : '') : r.kind === 'buy' ? `Mua ${esc(r.name || 'hàng')}${r.qty > 1 ? ' ×' + r.qty : ''}` : r.kind === 'back' ? 'Nguồn trả lại tiền' + (r.name ? `<small>${esc(r.name)}</small>` : '') : 'Trừ khác' + (r.note ? `<small>${esc(r.note)}</small>` : '');
  async function wal(el) {
    const FK = [['', 'Tất cả'], ['in', 'Nạp tiền'], ['buy', 'Mua hàng'], ['other', 'Khác']];
    el.innerHTML = `<div class="bz-bar wl-b"><div class="bz-ch" role="group">${FK.map(f => `<button type="button" class="${W.k === f[0] ? 'on' : ''}" onclick="srcKind('${f[0]}')">${f[1]}</button>`).join('')}</div>${X.wal.open > 0 ? `<span class="wl-h">${fmt(X.wal.open)} nạp từ trước chưa rõ ngày</span><button type="button" class="btn btn-ghost btn-sm" onclick="srcAdd()">${ic('plus', 14)}Ghi lần nạp cũ</button>` : ''}</div><div class="pp-t" id="wlT">${W.rows.length ? '' : (typeof dsk === 'function' ? dsk(5) : '')}</div>`;
    await load();
  }
  async function load(more) {
    const id = X.head.id, k = W.k; let d; try { d = await API.get(`/api/admin/suppliers/${id}/wallet?kind=${k}&page=${W.p}`); } catch (e) { toast(e.message, 1); return; }
    const el = document.getElementById('wlT'); if (!el || !X || X.head.id !== id || W.k !== k || tab !== 'wal') return; W.rows = more ? W.rows.concat(d.rows) : d.rows; W.more = d.more;
    el.innerHTML = W.rows.length ? tbl([['Thời gian'], ['Nội dung'], ['Đơn'], ['Khách'], ['Số tiền', 1], ['Ví còn', 1], ['', 1]], W.rows.map(r => `<tr><td class="tnum muted nowrap">${dtm(r.at)}</td><td class="wl-n">${WHAT(r)}</td><td>${r.code ? `<button type="button" class="cell-link tnum" onclick="openOrder('${esc(r.code)}',1)">${esc(r.code)}</button>` : '—'}</td><td>${r.user ? esc(r.user) : '—'}</td><td class="num tnum ${r.amount > 0 ? 'biz-ok' : ''}">${sg(r.amount)}</td><td class="num tnum">${fmt(r.bal)}</td><td class="num">${r.kind === 'topup' && !r.auto ? `<button type="button" class="icon-btn" onclick="srcDel(${r.id})" aria-label="Xóa lần nạp này" data-tip="Xóa">${ic('trash-2', 14)}</button>` : ''}</td></tr>`).join('')) + (W.more ? `<button type="button" class="btn btn-ghost btn-sm wl-m" onclick="srcMore()">Xem thêm</button>` : '') : none(k === 'in' ? 'Chưa ghi nhận lần nạp nào. Khi số dư ở nguồn tăng, hệ thống tự ghi vào đây.' : 'Chưa có giao dịch.');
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
