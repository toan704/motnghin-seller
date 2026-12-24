'use strict';
(function () {
  const CP = window.CP, $ = CP.$, esc = CP.esc, ic = CP.ic;
  const G = [['product', 'Sản phẩm', 'package', 't-amber'], ['cat|item|supplier|risk', 'Nguồn hàng', 'truck', 't-blue'], ['order|warranty', 'Đơn và hỗ trợ', 'shopping-cart', 't-green'], ['wallet|bank|webhook', 'Tiền', 'wallet', 't-green'], ['user|login', 'Khách', 'users', 't-violet'], ['settings|pricing|audit|backup|sample', 'Cấu hình', 'settings', 't-grey'], ['mail', 'Email', 'mail', 't-blue'], ['js', 'Lỗi giao diện', 'circle-alert', 't-red']].map(([k, t, i, c]) => ({ k, t, i, c, re: new RegExp('^(' + k + ')(\\.|$)') }));
  const bit = (a, o, i) => { const n = name(a.action).toLowerCase(); return { o: o === a.actor ? '' : o, i: i && n.includes(i.toLowerCase()) ? '' : i }; };
  const gOf = a => G.find(g => g.re.test(a)) || G[5], X = { 'mail.tpl': 'Sửa mẫu thư', 'sample.create': 'Tạo dữ liệu mẫu', 'sample.drop': 'Xóa dữ liệu mẫu', 'product.bulk.rule': 'Gán quy tắc giá' }, name = a => X[a] || AUDIT_T[a] || a;
  const KEEP = [[7, '7 ngày'], [10, '10 ngày'], [30, '30 ngày'], [90, '90 ngày'], [180, '6 tháng'], [365, '1 năm'], [0, 'Mãi mãi']];
  const F = { q: '', g: '' }; let D = null, B = null;
  const day = t => { const d = new Date(t * 1000), n = new Date(), y = new Date(n - 864e5), s = x => x.toDateString(); return s(d) === s(n) ? 'Hôm nay' : s(d) === s(y) ? 'Hôm qua' : `${pad(d.getDate())}/${pad(d.getMonth() + 1)}/${d.getFullYear()}`; };
  const hm = t => { const d = new Date(t * 1000); return pad(d.getHours()) + ':' + pad(d.getMinutes()); };
  window.paneAudit = paneAudit = () => `<div class="sec au" data-t="log"><div class="sec-h" hidden><span>Nhật ký thao tác</span></div><div class="au-b"><div class="cp-search">${ic('search', 16)}<input id="auQ" type="text" placeholder="Tìm trong nhật ký" aria-label="Tìm trong nhật ký" autocomplete="off" data-live="0" value="${esc(F.q)}"></div><span id="auG"></span><span class="cp-fill"></span><span class="au-k" id="auK"></span></div><div class="au-l" id="auditBody">${CP.skel(8)}</div></div>
<div class="sec au" data-t="bak"><div class="sec-h" hidden><span>Sao lưu dữ liệu</span></div><div class="au-b"><span class="au-n" id="bkN"></span><span class="cp-fill"></span><button type="button" class="btn btn-primary" id="bkGo">${ic('database', 16)}<span>Sao lưu ngay</span></button></div><div class="au-l" id="bkList">${CP.skel(4)}</div></div>`;
  PANES.audit = paneAudit;
  function paint() {
    const h = $('#auditBody'); if (!h || !D) return; const ws = CP.words(F.q), g = G.find(x => x.k === F.g);
    CP.put($('#auG'), CP.combo({ id: 'g', ph: 'Mọi việc', t: 'Lọc theo loại việc', i: 'funnel', items: gi() }, F.g)); CP.put($('#auK'), CP.combo({ id: 'k', t: 'Giữ nhật ký trong', i: 'history', plain: 1, items: KEEP.map(([v, t]) => [v, 'Giữ ' + t.toLowerCase()]) }, D.keep_days));
    const l = D.items.filter(a => (!g || gOf(a.action) === g) && (!ws.length || CP.hit(CP.norm(name(a.action) + ' ' + a.obj + ' ' + a.info + ' ' + a.actor), ws))); let last = '';
    const sg = a => [a.action, a.obj, a.info, a.actor, day(a.at)].join('|'), z = []; l.forEach(a => { const p = z[z.length - 1]; if (p && sg(p) === sg(a)) p._n++; else z.push(Object.assign({}, a, { _n: 1 })); });
    h.innerHTML = z.length ? z.map(a => { const c = gOf(a.action), t = bit(a, a.obj, a.info), d = day(a.at), hd = d !== last ? `<div class="au-d">${d}</div>` : ''; last = d; return hd + `<div class="au-r"><span class="ci ${c.c}">${ic(c.i, 16)}</span><div class="au-m"><b>${esc(name(a.action))}</b><span class="o">${esc([t.o, a._n > 1 ? a._n + ' lần' : ''].filter(Boolean).join(', '))}</span></div><div class="au-i">${esc(t.i)}</div><span class="au-w">${esc(a.actor)}</span><span class="au-t tnum">${hm(a.at)}</span></div>`; }).join('') : CP.empty(D.items.length ? 'Không có kết quả' : 'Chưa có thao tác nào', '');
  }
  const gi = () => [['', 'Mọi việc', D.items.length], ...G.map(g => [g.k, g.t, D.items.filter(a => gOf(a.action) === g).length]).filter(x => x[2])];
  window.loadAudit = loadAudit = async () => { try { D = await API.get('/api/admin/audit'); paint(); } catch (e) { const h = $('#auditBody'); if (h) h.innerHTML = CP.empty('Không tải được nhật ký', e.message); } };
  const mb = n => (n / 1048576).toFixed(1).replace('.', ',') + ' MB';
  window.backupLoad = backupLoad = async () => {
    const h = $('#bkList'); if (!h) return; try { B = (await API.get('/api/admin/backups')).items || []; } catch (e) { h.innerHTML = CP.empty('Không tải được danh sách', e.message); return; }
    if (!h.isConnected || !$('#bkN')) return; $('#bkN').textContent = B.length ? `${B.length} bản, ${mb(B.reduce((a, b) => a + b.size, 0))}` : '';
    h.innerHTML = B.length ? B.map((b, i) => `<div class="au-r"><span class="ci ${i ? 't-grey' : 't-green'}">${ic('database', 16)}</span><div class="au-m"><b>${day(b.at)}, ${hm(b.at)}</b><span class="o">${esc(b.name)}</span></div><div class="au-i">${i ? '' : CP.tag('Mới nhất', 'ok')}</div><span class="au-w tnum">${mb(b.size)}</span><span class="au-t"></span></div>`).join('') : CP.empty('Chưa có bản sao lưu', '');
  };
  document.addEventListener('input', CP.debounce(e => { if (e.target.id === 'auQ') { F.q = e.target.value; paint(); } }, 120));
  document.addEventListener('click', async e => {
    const c = e.target.closest && e.target.closest('#pane-audit [data-cb]');
    if (c) { if (c.dataset.cb === 'g') CP.comboPop(c, { items: gi() }, F.g, v => { F.g = v; paint(); }); else CP.comboPop(c, { items: KEEP }, D.keep_days, async v => { if (+v === D.keep_days) return; if (await CP.act(() => API.put('/api/admin/audit/config', { keep_days: +v }), 'Đã lưu')) loadAudit(); }); return; }
    const b = e.target.closest && e.target.closest('#bkGo'); if (b) { b.disabled = true; await CP.act(() => API.post('/api/admin/backups'), 'Đã sao lưu'); await backupLoad(); b.disabled = false; }
  });
})();
