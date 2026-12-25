'use strict';
(function () {
  const CP = window.CP, esc = CP.esc, ic = CP.ic, num = CP.num, MK = window.MK, A = MK.A, $id = i => document.getElementById(i);
  const TB = [['all', 'Tất cả'], ['never', 'Chưa gửi'], ['wait', 'Đang chờ gửi'], ['sent', 'Đã gửi'], ['reply', 'Có phản hồi'], ['bad', 'Không gửi được']], WHY = { unsubscribed: 'Đã hủy nhận thư', bounced: 'Hộp thư không tồn tại', invalid: 'Sai địa chỉ' };
  const TC = () => ({ id: 'tab', t: 'Tình trạng', i: 'list-filter', plain: 1, items: TB.map(t => [t[0], t[0] === 'all' ? 'Mọi email' : t[1], n ? num(n[t[0] === 'all' ? 'total' : t[0]]) : '']) });
  const LT = () => ({ id: 'lot', t: 'Lô email', i: 'tag', ph: 'Mọi lô', items: [['', 'Mọi lô'], ...(new Set(MK.lots.map(l => l.owner)).size > 1 ? [['u:' + ME.username, 'Lô tôi đã nhập']] : []), ...MK.lots.map(l => [l.id, l.name, num(l.total)]), ...(MK.lots.length ? [['none', 'Chưa thuộc lô nào']] : [])] });
  let imp = false, tab = 'all', lot = '',  q = '', rows = [], total = 0, n = null, wait = false, gen = 0, sel = new Set(), all = false, io = null;
  const state = r => WHY[r.status] ? MK.st('ban', 'Không gửi được', 'bad') + `<small>${WHY[r.status]}</small>` : r.sending ? MK.st('loader-circle', 'Đang gửi', 'bl') : r.locked ? MK.st('hourglass', 'Đang chờ gửi', 'vi') : r.mail ? `<button type="button" class="mk-sy" data-k="mail">${MK.st('reply', 'Có phản hồi', 'vi')}</button>` : r.send_count ? MK.st('circle-check', 'Đã gửi', 'ok') : MK.st('mail', 'Chưa gửi', 'mu') + (r.error ? `<small class="wa">Lần trước lỗi: ${esc(r.error)}</small>` : '');
  const tr = r => `<tr class="clickable" data-id="${r.id}"><td class="mk-cb"><label class="cp-hit" data-tap-ok><input type="checkbox" class="cb" data-s aria-label="Chọn ${esc(r.email)}" ${all || sel.has(r.id) ? 'checked' : ''}></label></td><td class="mk-em" data-noi18n>${esc(r.email).replace('@', '<wbr>@')}${r.lots ? `<small class="mo">${esc(r.lots)}</small>` : ''}</td><td class="mk-lo" data-noi18n>${r.lots ? esc(r.lots) : '<span class="mu">—</span>'}</td><td>${state(r)}</td><td class="num tnum h">${num(r.send_count)}</td><td class="num tnum h">${r.last_sent_at ? MK.dt(r.last_sent_at) : '—'}</td><td class="mk-ac">${MK.acts([r.status === 'unsubscribed' || WHY[r.status] || r.locked ? null : ['go', 'send', 'Gửi cho email này', 'go'], ['hs', 'history', 'Lịch sử gửi'], !r.send_count && !r.locked && r.status !== 'unsubscribed' && ['ed', 'pen-line', 'Sửa địa chỉ'], r.status !== 'unsubscribed' && !r.locked && ['rm', 'trash-2', 'Xóa']])}</td></tr>`;

  function bar() {
    const c = all ? total : sel.size, L = +lot && MK.lots.find(l => l.id === +lot);
    kit.put($id('ktB'), c ? `<span class="mk-c tnum">Đã chọn ${num(c)}</span>${!all && total > rows.length && sel.size >= rows.length ? `<button type="button" class="cp-link" data-k="every">Chọn cả ${num(total)}</button>` : ''}<button type="button" class="cp-link" data-k="none">Bỏ chọn</button><span class="cp-fill"></span><span class="mk-sel">${MK.btn('mark', 'tag', 'Đánh dấu lô')}${MK.btn('del', 'trash-2', 'Xóa', 'btn-ghost no')}${MK.btn('send', 'send', 'Gửi email', 'btn-primary')}</span>` : `${CP.combo(LT(), lot)}${L ? MK.act('ledit', 'pen-line', 'Sửa lô') : ''}${CP.combo(TC(), tab)}${lot || tab !== 'all' || q ? '<button type="button" class="cp-link" data-k="clr">Bỏ lọc</button>' : ''}<span class="cp-fill"></span><span class="mk-c mu tnum">${num(total)} email</span>${L ? MK.btn('sendlot', 'send', 'Gửi lô này') : ''}`);
    const h = $id('ktA'); if (h) h.checked = rows.length > 0 && (all || rows.every(r => sel.has(r.id)));
  }
  function draw() {
    const b = $id('ktL'); if (!b) return; bar();
    if (!rows.length) { b.innerHTML = q || lot ? CP.empty('Không tìm thấy email nào', '') : tab === 'all' || (tab === 'never' && n && !n.total) ? CP.empty('Kho chưa có email', 'Bấm Nhập email để dán danh sách hoặc chọn file.', imp ? '' : MK.btn('imp', 'plus', 'Nhập email')) : CP.empty({ never: 'Đã gửi hết kho', wait: 'Không có email nào đang chờ', sent: 'Chưa gửi email nào', reply: 'Chưa có khách nào phản hồi', bad: 'Không có email hỏng' }[tab], ''); return; }
    if (!b.querySelector('tbody')) { b.innerHTML = `<table class="bz-tb"><thead><tr><th class="mk-cb"><label class="cp-hit" data-tap-ok><input type="checkbox" class="cb" id="ktA" aria-label="Chọn tất cả"></label></th><th>Email</th><th class="mk-lo">Lô</th><th>Tình trạng</th><th class="num h">Số lần gửi</th><th class="num h">Lần cuối</th><th></th></tr></thead><tbody></tbody></table><i id="ktE"></i>`; io && io.disconnect(); io = new IntersectionObserver(x => { if (x[0].isIntersecting) more(); }, { rootMargin: '400px' }); io.observe($id('ktE')); bar(); }
    kit.patch(b.querySelector('tbody'), rows.map(tr).join('')); b.querySelectorAll('[data-s]').forEach(x => { x.checked = all || sel.has(+x.closest('tr').dataset.id); });
  }
  const flt = () => `tab=${tab}&lot=${lot}&q=${encodeURIComponent(q)}`, url = (off, size) => `/contacts?${flt()}&offset=${off}&size=${size || 80}`;
  async function load(keep) { const g = ++gen; wait = true; try { const d = await A('GET', url(0, keep ? Math.min(400, Math.max(80, rows.length)) : 80)); if (g !== gen) return; rows = d.rows; total = d.total; n = d.counts; MK.lots = d.lots; if (+lot && !MK.lots.some(l => l.id === +lot)) lot = ''; draw(); } catch (e) { if (g === gen && !keep) CP.fail(e); } finally { if (g === gen) wait = false; } }
  async function more() { if (wait || rows.length >= total) return; wait = true; const g = gen; try { const d = await A('GET', url(rows.length)); if (g !== gen) return; const h = new Set(rows.map(r => r.id)); rows = rows.concat(d.rows.filter(r => !h.has(r.id))); if (!d.rows.length) total = rows.length; draw(); } catch (e) { CP.fail(e); } finally { if (g === gen) wait = false; } }
  const pick = t => { tab = t; sel.clear(); all = false; rows = []; const b = $id('ktL'); b.scrollTop = 0; bar(); load(); };
  const del = (o, c) => confirmBox({ title: c === 1 && o.email ? 'Xóa email này?' : `Xóa ${num(c)} email?`, body: o.email || 'Số lần đã gửi của các email này cũng mất, nhập lại sẽ tính từ đầu.', ok: 'Xóa', danger: true, onOk: async () => { const { email, ...b } = o, r = await CP.act(() => A('POST', '/contacts/delete', b)); if (!r) return; CP.toast(r.kept ? `Đã xóa ${num(r.deleted)}, giữ ${num(r.kept)} đang chờ gửi hoặc đã hủy nhận` : `Đã xóa ${num(r.deleted)} email`); sel.clear(); all = false; load(); MK.load(); } });

  const imp0 = () => `<div class="mk-ta" id="kiB"><textarea id="kiX" spellcheck="false" aria-label="Danh sách email" placeholder="Dán email vào đây, mỗi dòng một địa chỉ hoặc cách nhau bằng dấu phẩy. Kéo thả file CSV, Excel cũng được."></textarea><div class="mk-if" id="kiD">${ic('file-text', 18)}<b class="ellip" id="kiN" data-noi18n></b></div><footer>${MK.btn('file', 'upload', 'Chọn file')}<span class="cp-fill"></span>${MK.act('nofile', 'x', 'Xóa hết')}<input type="file" id="kiF" accept=".csv,.txt,.xlsx" hidden></footer></div><div class="mk-do">${lotFld('kiL')}<p class="mk-ir" id="kiR" aria-live="polite"></p><div class="mk-ib"><button type="button" class="btn btn-ghost no" data-k="imp">${ic('x', 16)}<span>Đóng</span></button><button type="button" class="btn btn-primary" id="kiOk" data-k="add" disabled>${ic('plus', 16)}<span>Thêm vào kho</span></button></div></div>`;
  function panel() {
    const b = $id('ktI'), t = document.querySelector('#mkTools [data-k=imp]'); if (!b) return; b.hidden = !imp; if (t) t.setAttribute('aria-expanded', imp); if (!imp) { b.innerHTML = ''; file = null; return; } b.innerHTML = imp0(); lotBind({ q: z => b.querySelector(z) }, 'kiL'); $id('kiF').onchange = e => { take(e.target.files[0]); e.target.value = ''; }; syncI();
    const im = $id('kiB'); im.ondragover = e => { if (e.dataTransfer.types.includes('Files')) { e.preventDefault(); im.classList.add('on'); } }; im.ondragleave = () => im.classList.remove('on'); im.ondrop = e => { im.classList.remove('on'); if (e.dataTransfer.files.length) { e.preventDefault(); take(e.dataTransfer.files[0]); } };
  }
  let file = null; const syncI = () => { const x = $id('kiX'); if (!x) return; $id('kiD').classList.toggle('on', !!file); $id('kiN').textContent = file ? file.name : ''; x.hidden = !!file; $id('kiOk').disabled = !file && !x.value.trim(); $id('kiB').querySelector('[data-k=nofile]').hidden = !file && !x.value; }, take = f => { if (!f) return; file = f; if (!$id('kiL').value) $id('kiL').value = f.name.replace(/\.\w+$/, '').slice(0, 60); syncI(); };
  async function add() {
    const x = $id('kiX'), L = $id('kiL'), b = $id('kiOk'); if (b.disabled) return; b.disabled = true; $id('kiR').textContent = 'Đang nhập'; let r = null;
    try { r = await A('POST', '/contacts/import', { lot: L.value, ...(file ? { filename: file.name, data_b64: await MK.b64(file) } : { text: x.value }) }); } catch (e) { $id('kiR').innerHTML = `<span class="bad">${esc(e.message)}</span>`; syncI(); return; }
    const dup = r.duplicates - (r.lot ? r.existed : 0), o = [dup ? `${num(dup)} trùng` : '', r.invalid ? `${num(r.invalid)} sai địa chỉ` : ''].filter(Boolean).join(', ');
    $id('kiR').innerHTML = `${ic('circle-check', 15)}<span>${`Đã thêm ${num(r.new)} email${r.lot && r.existed ? `, đánh dấu lô cho ${num(r.existed)} email có sẵn` : ''}${o ? `, bỏ qua ${o}` : ''}`}</span>`;
    x.value = ''; L.value = ''; file = null; syncI(); q = ''; $id('ktQ').value = ''; lot = r.lot ? String(r.lot) : ''; if (r.new || r.existed) $id('kiR').className = 'mk-ir'; pick('all'); MK.load();
  }

  const find = CP.debounce(() => { if (!$id('ktL')) return; q = $id('ktQ').value.trim(); sel.clear(); all = false; $id('ktL').scrollTop = 0; load(); }, 220);
  MK.V.kho = {
    tools: () => `<input class="inp-mini" id="ktQ" type="text" placeholder="Tìm email" aria-label="Tìm email" autocomplete="off" value="${esc(q)}">${MK.act('exp', 'download', 'Tải danh sách')}${MK.btn('imp', 'plus', 'Nhập email', 'btn-primary')}`,
    dirty: () => !!file || !!($id('kiX') || { value: '' }).value.trim(),
    async show(t) {
      if (t) { tab = t.lot ? 'all' : t; q = ''; lot = t.lot ? String(t.lot) : ''; $id('ktQ').value = ''; rows = []; } sel.clear(); all = false; file = null;
      $id('mkMain').innerHTML = `<section class="mk-im" id="ktI" hidden></section><div class="mk-lb" id="ktB"></div><div class="mk-sc" id="ktL">${CP.skel(8)}</div>`; panel();
      if (rows.length) draw(); else bar(); await load();
    },
    input(e) { if (e.target.id === 'kiX') syncI(); else if (e.target.id === 'ktQ') find(); },
    key(e) { if (e.target.id === 'kiL' && e.key === 'Enter') add(); },
    change(e) {
      const t = e.target; if (t.id === 'ktA') { all = false; sel = new Set(t.checked ? rows.map(r => r.id) : []); draw(); }
      else if (t.matches('[data-s]')) { const id = +t.closest('tr').dataset.id; if (all) { all = false; sel = new Set(rows.map(r => r.id)); } t.checked ? sel.add(id) : sel.delete(id); bar(); }
    },
    click(e) {
      const cb = e.target.closest('[data-cb]'), k = e.target.closest('[data-k]'); if (cb) { const T = cb.dataset.cb === 'tab'; CP.comboPop(cb, T ? TC() : LT(), T ? tab : lot, v => { if (T) pick(v); else { lot = v; pick(tab); } }); return; } if (!k) { const w = e.target.closest('tr[data-id]'); if (w && !e.target.closest('label')) hist(rows.find(r => r.id === +w.dataset.id)); return; } const a = k.dataset.k, row = k.closest('tr') && rows.find(r => r.id === +k.closest('tr').dataset.id);
      if (a === 'mail') MK.mail(row.mail); else if (a === 'add') add(); else if (a === 'file') $id('kiF').click(); else if (a === 'nofile') { file = null; $id('kiX').value = ''; syncI(); } else if (a === 'imp') { const go = () => { imp = !imp; panel(); if (!rows.length) draw(); if (imp && matchMedia('(hover: hover)').matches) $id('kiX').focus(); }; if (imp && this.dirty()) CP.askDrop(go); else go(); } else if (a === 'clr') { q = lot = ''; $id('ktQ').value = ''; pick('all'); } else if (a === 'sendlot') MK.compose(null, [+lot]); else if (a === 'send') { const c = all ? total : sel.size; MK.compose({ t: `${num(c)} email đã chọn`, pick: sels() }); } else if (a === 'exp') MK.menuDown(k, x => `/contacts/export?${flt()}&kind=${x}`); else if (a === 'every') { all = true; draw(); } else if (a === 'none') { all = false; sel.clear(); draw(); }
      else if (a === 'del') del(sels(), all ? total : sel.size); else if (a === 'mark') mark(); else if (a === 'ledit') lotEdit(); else if (a === 'more') MK.more(k, x => one(x, row)); else one(a, row);
    },
  };

  MK.tick = (d, p) => { if (!MK.on('kho') || !p || wait || !$id('ktL')) return; const k = x => [x.total, x.never, x.wait, x.sent, x.bad, (x.runs[0] || {}).sent, ((x.runs[0] || {}).sending || []).join()].join(); if (k(d) !== k(p)) load(true); };
  MK.menuDown = (b, u) => CP.menuPop(b, [{ a: 'xlsx', t: 'Excel', i: 'file-text' }, { a: 'csv', t: 'CSV', i: 'file-text' }], x => MK.down(u(x)));
  async function hist(r) {
    const m = CP.modal('mk-lg mk-hs', `${CP.mhdr(`<span data-noi18n>${esc(r.email)}</span>`)}<div class="mk-sc">${CP.skel(3)}</div>`), b = m.q('.mk-sc'), d = await CP.act(() => A('GET', `/contacts/${r.id}/history`)); if (!d) return;
    const S = { sent: ['circle-check', 'Đã gửi', 'ok'], failed: ['circle-x', 'Lỗi', 'bad'], pending: ['hourglass', 'Đang chờ gửi', 'vi'], skipped: ['ban', 'Không gửi', 'mu'] };
    const ml = d.mails.map(x => `<li><button type="button" data-mail="${x.id}"><span class="vi">${ic('reply', 16)}</span><span><b class="ellip" data-noi18n>${esc(x.subject)}</b><small class="ellip" data-noi18n>${esc(x.last_text)}</small></span><time class="tnum">${MK.dt(x.last_at)}</time></button></li>`).join(''); m.box.addEventListener('click', e => { const t = e.target.closest('[data-mail]'); if (t) { m.close(true); MK.mail(+t.dataset.mail); } });
    b.innerHTML = (ml ? `<h4 class="mk-hh">Khách phản hồi</h4><ul class="mk-ml">${ml}</ul><h4 class="mk-hh">Thư đã gửi</h4>` : '') + (d.rows.length ? `<table class="bz-tb"><thead><tr><th>Lúc</th><th>Mẫu thư</th><th>Kết quả</th><th class="h">Gmail gửi</th></tr></thead><tbody>${d.rows.map(x => `<tr><td class="tnum">${MK.dt(x.sent_at || x.created_at)}</td><td class="mk-nm" data-noi18n>${esc(x.name)}</td><td>${MK.st(...S[x.status])}${x.error_message ? `<small>${esc(x.error_message)}</small>` : ''}</td><td class="h mk-em" data-noi18n>${esc(x.sender) || '—'}</td></tr>`).join('')}</tbody></table>` : CP.empty('Chưa gửi lần nào', `Nhập vào kho lúc ${MK.dt(r.created_at)}`));
  }

  const sels = () => all ? { all: true, tab, q, lot } : { ids: [...sel] };
  const lotFld = (id, hint) => `<div class="ed-f"><label for="${id}">Tên lô</label><div class="ed-sfx"><input id="${id}" maxlength="60" placeholder="Ví dụ: K22 DTU" autocomplete="off">${MK.lots.length ? `<button type="button" class="cp-link" id="${id}B">Lô đã có</button>` : ''}</div>${hint ? `<small class="mu">${hint}</small>` : ''}</div>`;
  const lotBind = (m, id, fn) => { const b = m.q(`#${id}B`), i = m.q('#' + id); if (b) b.onclick = () => CP.comboPop(b, { items: MK.lots.map(l => [l.id, l.name, num(l.total)]) }, 0, v => { i.value = MK.lots.find(l => l.id === +v).name; fn && fn(); }); };
  function mark() {
    const c = all ? total : sel.size, L = MK.lots.find(l => l.id === +lot), s = sels(), m = MK.modal(`Đánh dấu lô cho ${num(c)} email`, lotFld('klN'), MK.foot('klOk', 'check', 'Đánh dấu', L ? `<button type="button" class="btn btn-ghost no" id="klX">${ic('minus', 16)}<span>Gỡ lô</span></button>` : '')), b = m.q('#klOk'), i = m.q('#klN'), sync = () => { b.disabled = !i.value.trim(); };
    sync(); i.oninput = sync; lotBind(m, 'klN', sync); const go = (e, d, msg) => MK.busy(e, async () => { const r = await CP.act(() => A('POST', '/contacts/lot', { ...s, ...d })); if (!r) return; m.close(true); CP.toast(msg(r.n)); sel.clear(); all = false; load(); });
    b.onclick = () => go(b, { name: i.value }, k => k ? `Đã đánh dấu ${num(k)} email` : 'Các email này đã ở trong lô đó'); if (L) m.q('#klX').onclick = e => go(e.currentTarget, { off: L.id }, k => `Đã gỡ ${num(k)} email khỏi lô`); i.onkeydown = e => { if (e.key === 'Enter' && !b.disabled) b.click(); };
  }
  function lotEdit() {
    const L = MK.lots.find(l => l.id === +lot), m = MK.modal('Sửa lô', `<div class="ed-f"><label for="klE">Tên lô</label><input class="ed-in" id="klE" maxlength="60" value="${esc(L.name)}" autocomplete="off"></div>`, MK.foot('klS', 'check', 'Lưu', `<button type="button" class="btn btn-ghost no" id="klD">${ic('trash-2', 16)}<span>Xóa lô</span></button>`)), b = m.q('#klS');
    b.onclick = () => MK.busy(b, async () => { const r = await CP.act(() => A('PUT', '/lots/' + L.id, { name: m.q('#klE').value }), 'Đã lưu'); if (r) { m.close(true); load(); } }); m.q('#klE').onkeydown = e => { if (e.key === 'Enter') b.click(); };
    m.q('#klD').onclick = () => { m.close(true); confirmBox({ title: 'Xóa lô này?', body: `${num(L.total)} email vẫn ở trong kho, chỉ bỏ dấu lô.`, ok: 'Xóa lô', danger: true, onOk: async () => { if (await CP.act(() => A('DELETE', '/lots/' + L.id), 'Đã xóa lô')) { lot = ''; pick(tab); } } }); };
  }
  const one = (a, r) => { if (a === 'go') MK.compose({ t: `<span data-noi18n>${esc(r.email)}</span>`, pick: { ids: [r.id] } }); else if (a === 'hs') hist(r); else if (a === 'rm') del({ ids: [r.id], email: r.email }, 1); else if (a === 'ed') edit(r); };
  function edit(r) {
    const m = MK.modal('Sửa email', `<div class="ed-f"><label for="keE">Địa chỉ email</label><input class="ed-in" id="keE" value="${esc(r.email)}" autocomplete="off" spellcheck="false"></div>`, MK.foot('keOk', 'check', 'Lưu')), b = m.q('#keOk');
    b.onclick = () => MK.busy(b, async () => { if (await CP.act(() => A('PUT', '/contacts/' + r.id, { email: m.q('#keE').value }), 'Đã lưu')) { m.close(true); load(); } });
    m.q('#keE').onkeydown = e => { if (e.key === 'Enter') b.click(); };
  }

})();
