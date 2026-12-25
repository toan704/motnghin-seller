'use strict';
(function () {
  const CP = window.CP, esc = CP.esc, ic = CP.ic, num = CP.num, MK = window.MK, A = MK.A, $id = i => document.getElementById(i);
  const TB = [['', 'Mọi Gmail', () => true], ['run', 'Đang gửi', s => !!s.run], ['idle', 'Đang rảnh', s => s.status === 'active' && !s.run && s.left_today > 0], ['rest', 'Hết lượt hôm nay', s => s.status === 'active' && !s.left_today], ['error', 'Chưa nối được', s => s.status === 'error'], ['paused', 'Tạm dừng', s => s.status === 'paused'], ['stored', 'Chỉ lưu trữ', s => s.status === 'stored']];
  const TC = () => ({ id: 'tab', t: 'Tình trạng', i: 'list-filter', plain: 1, items: TB.map(t => [t[0], t[1], num(L.filter(t[2]).length)]).filter(x => !x[0] || x[2] !== '0' || x[0] === tab) });
  const COLS = [['email', 'Gmail'], ['pw', 'Mật khẩu'], ['password', 'Mật khẩu ứng dụng'], ['remail', 'Email khôi phục'], ['rphone', 'SĐT khôi phục'], ['label', 'Ghi chú']], TCOL = [['email'], ['pw'], ['password'], ['remail', 'rphone'], ['label']].map(g => g.map(k => COLS.find(c => c[0] === k)));
  let L = null, google = false, chk = new Set(), tab = '', q = '', sel = new Set(), max = 80, io = null;
  const ST = s => chk.has(s.id) ? ['loader-circle', 'Đang kiểm tra', 'bl'] : s.status === 'stored' ? ['key-round', 'Chỉ lưu trữ', 'mu'] : s.status === 'paused' ? ['circle-pause', 'Tạm dừng', 'mu'] : s.status !== 'active' ? ['circle-x', 'Chưa nối được', 'bad'] : s.rest_until ? ['hourglass', 'Google tạm chặn', 'wa'] : s.run ? ['loader-circle', 'Đang gửi', 'bl'] : s.left_today ? ['circle-check', 'Đang rảnh', 'ok'] : ['hourglass', 'Hết hạn mức hôm nay', 'wa'];
  const sub = s => s.status === 'error' ? esc(s.last_error) : s.rest_until ? `Gửi lại lúc ${MK.dt(s.rest_until)}` : s.status === 'active' ? `<span class="tnum">${num(s.sent_today)} / ${num(s.cap)} hôm nay</span>${s.run ? `, <span data-noi18n>${esc(s.run)}</span>` : ''}` : '';
  const cell = (s, [k, l]) => { const lock = s.provider === 'gmail_oauth' && (k === 'email' || k === 'password'), v = k === 'password' && lock ? '' : s[k]; return `<div><input data-c="${k}" value="${esc(v)}" ${lock ? 'readonly' : ''} aria-label="${l} của ${esc(s.email)}" placeholder="${lock && k === 'password' ? 'Đăng nhập Google' : '—'}" autocomplete="off" spellcheck="false" data-noi18n-v>${v ? `<button type="button" class="mk-cpb" data-cp="${k}" aria-label="Chép ${l}" data-tip="Chép">${ic('copy', 14)}</button>` : ''}</div>`; };
  const tr = s => { const x = ST(s), t = sub(s); return `<tr data-id="${s.id}"><td class="mk-cb"><label class="cp-hit" data-tap-ok><input type="checkbox" class="cb" data-ck aria-label="Chọn ${esc(s.email)}" ${sel.has(s.id) ? 'checked' : ''}></label></td>${TCOL.map(g => `<td class="mk-xc ${g[0][0] === 'label' ? 'h' : ''}" data-l="${g.length > 1 ? 'Khôi phục' : g[0][1]}">${g.map(c => cell(s, c)).join('')}</td>`).join('')}<td class="mk-xs" data-l="Tình trạng"><div>${MK.st(...x)}${t ? `<small>${t}</small>` : ''}</div></td><td class="mk-ac">${MK.acts([s.status !== 'stored' && ['chk1', 'refresh-cw', 'Kiểm tra kết nối'], s.status !== 'stored' && (s.status === 'paused' ? ['on1', 'play', 'Dùng lại', 'go'] : ['off1', 'circle-pause', 'Tạm dừng', 'wa']), ['rm1', 'trash-2', 'Xóa']])}</td></tr>`; };
  const shown = () => { const f = TB.find(t => t[0] === tab)[2], w = q.toLowerCase(); return L.filter(s => f(s) && (!w || [s.email, s.label, s.remail, s.rphone].some(x => String(x || '').toLowerCase().includes(w)))); };

  function bar(R) {
    const c = sel.size; kit.put($id('sdB'), c ? `<span class="mk-c tnum">Đã chọn ${num(c)}</span><button type="button" class="cp-link" data-k="none">Bỏ chọn</button><span class="cp-fill"></span><span class="mk-sel">${MK.btn('chk', 'refresh-cw', 'Kiểm tra')}${MK.btn('set', 'send', 'Hạn mức')}${MK.btn('on', 'play', 'Dùng lại')}${MK.btn('off', 'circle-pause', 'Tạm dừng')}${MK.btn('rm', 'trash-2', 'Xóa', 'btn-ghost no')}</span>` : `${CP.combo(TC(), tab)}${tab || q ? '<button type="button" class="cp-link" data-k="clr">Bỏ lọc</button>' : ''}<span class="cp-fill"></span><span class="mk-c mu tnum">${num(R.length)} Gmail</span>`);
    const h = $id('sdA'); if (h) h.checked = R.length > 0 && R.every(s => sel.has(s.id));
  }
  function draw() {
    const m = $id('mkMain'); if (!MK.on('gmail') || !L) return;
    if (!L.length) { m.innerHTML = CP.empty('Kho Gmail đang trống', 'Cất Gmail, mật khẩu, email và số khôi phục vào một chỗ. Có mật khẩu ứng dụng là gửi thư được ngay.', MK.btn('add', 'plus', 'Thêm Gmail')); return; }
    if (!$id('sdB')) { m.innerHTML = '<div class="mk-lb" id="sdB"></div><div class="mk-sc" id="sdL"></div>'; }
    const R = shown(), b = $id('sdL'); bar(R); if (!R.length) { b.innerHTML = CP.empty('Không có Gmail nào khớp', ''); return; }
    if (!b.querySelector('tbody')) { b.innerHTML = `<table class="bz-tb mk-xt"><thead><tr><th class="mk-cb"><label class="cp-hit" data-tap-ok><input type="checkbox" class="cb" id="sdA" aria-label="Chọn tất cả"></label></th>${TCOL.map(g => `<th ${g[0][0] === 'label' ? 'class="h"' : ''}>${g.length > 1 ? 'Email, SĐT khôi phục' : g[0][1]}</th>`).join('')}<th>Tình trạng</th><th></th></tr></thead><tbody></tbody></table><i class="mk-e" id="sdE"></i>`; io && io.disconnect(); io = new IntersectionObserver(x => { if (x[0].isIntersecting && max < shown().length) { max += 80; draw(); } }, { rootMargin: '400px' }); io.observe($id('sdE')); bar(R); }
    kit.patch(b.querySelector('tbody'), R.slice(0, max).map(tr).join('')); b.querySelectorAll('[data-ck]').forEach(x => { x.checked = sel.has(+x.closest('tr').dataset.id); });
  }
  const load = async () => { try { const d = await A('GET', '/senders'); L = d.items; google = d.google; const h = new Set(L.map(s => s.id)); sel = new Set([...sel].filter(i => h.has(i))); draw(); } catch (e) { CP.fail(e); } MK.load(); };
  const check = async ids => { chk = new Set(ids); draw(); const r = await CP.act(() => A('POST', '/senders/check', { ids })); chk.clear(); if (r) { const bad = r.checks.filter(x => !x.ok).length; CP.toast(bad ? `${num(bad)} trên ${num(ids.length)} Gmail chưa nối được` : ids.length > 1 ? `Cả ${num(ids.length)} Gmail đều tốt` : 'Kết nối tốt', !!bad); } load(); };
  const live = l => l.filter(s => s.status !== 'stored').map(s => s.id);
  const bulk = async (action, o, msg, ids) => { const r = await CP.act(() => A('POST', '/senders/bulk', { ids: ids || [...sel], action, ...o })); if (r) { CP.toast(`${msg} ${num(r.changed)} Gmail`); sel.clear(); load(); } };
  async function put(inp) {
    const s = L.find(x => x.id === +inp.closest('tr').dataset.id), k = inp.dataset.c, v = inp.value.trim(); if (!s || v === s[k]) return; const td = inp.parentElement;
    try { const r = await A('PUT', '/senders/' + s.id, { [k]: v }); Object.assign(s, r.item); td.classList.remove('er'); td.classList.add('sv'); setTimeout(() => td.classList.remove('sv'), 900); if (r.check && !r.check.ok) CP.toast(r.check.error, true); if (k === 'password') load(); else draw(); }
    catch (e) { td.classList.add('er'); CP.fail(e); }
  }

  MK.V.gmail = {
    tools: () => `<input class="inp-mini" id="sdQ" type="text" placeholder="Tìm" aria-label="Tìm Gmail" autocomplete="off" value="${esc(q)}">${MK.act('all', 'refresh-cw', 'Kiểm tra tất cả')}${MK.act('exp', 'download', 'Tải cả kho')}${MK.btn('google', 'key-round', 'Đăng nhập Google')}${MK.btn('add', 'plus', 'Thêm Gmail', 'btn-primary')}`,
    async show() { max = 80; sel.clear(); if (L) draw(); else $id('mkMain').innerHTML = CP.skel(5); await load(); },
    input(e) { if (e.target.id !== 'sdQ' || !L) return; q = e.target.value.trim(); max = 80; sel.clear(); draw(); },
    change(e) { const t = e.target; if (t.id === 'sdA') { sel = new Set(t.checked ? shown().map(s => s.id) : []); draw(); } else if (t.matches('[data-ck]')) { const i = +t.closest('tr').dataset.id; t.checked ? sel.add(i) : sel.delete(i); bar(shown()); } else if (t.dataset.c) put(t); },
    key(e) { const t = e.target; if (!t.dataset.c) return; const s = L.find(x => x.id === +t.closest('tr').dataset.id); if (e.key === 'Escape') { t.value = s[t.dataset.c]; t.parentElement.classList.remove('er'); t.blur(); } else if (e.key === 'Enter') { e.preventDefault(); const n = t.closest('tr').nextElementSibling, x = n && n.querySelector(`[data-c="${t.dataset.c}"]`); x ? x.focus() : t.blur(); } },
    click(e) {
      const cb = e.target.closest('[data-cb]'), c = e.target.closest('[data-cp]'), k = e.target.closest('[data-k]'); if (cb) { CP.comboPop(cb, TC(), tab, v => { tab = v; max = 80; sel.clear(); $id('sdL').scrollTop = 0; draw(); }); return; }
      if (c) { copyTxt(L.find(y => y.id === +c.closest('tr').dataset.id)[c.dataset.cp]); return; } if (!k) return; const a = k.dataset.k, row = k.closest('tr') && L.find(y => y.id === +k.closest('tr').dataset.id);
      if (a === 'add') add(); else if (a === 'clr') { tab = q = ''; $id('sdQ').value = ''; draw(); } else if (a === 'more') MK.more(k, x => one(x, row)); else if (row) one(a, row); else if (a === 'google') google ? login() : cfg(); else if (a === 'none') { sel.clear(); draw(); }
      else if (a === 'all') { const ids = live(L || []); if (ids.length) MK.busy(k, () => check(ids)); else CP.toast('Chưa có Gmail nào có mật khẩu ứng dụng', true); }
      else if (a === 'exp') MK.menuDown(k, x => `/senders/export?kind=${x}`); else many(a);
    },
  };
  function one(a, s) {
    if (a === 'chk1') check([s.id]); else if (a === 'on1' || a === 'off1') bulk(a === 'on1' ? 'active' : 'paused', {}, a === 'on1' ? 'Đã dùng lại' : 'Đã tạm dừng', [s.id]);
    else if (a === 'rm1') confirmBox({ title: 'Xóa Gmail này?', body: `${s.email}. Mật khẩu và thông tin khôi phục đã lưu cũng bị xóa.`, ok: 'Xóa', danger: true, onOk: () => bulk('delete', {}, 'Đã xóa', [s.id]) });
  }
  function many(a) {
    if (a === 'chk') { const ids = live(L.filter(s => sel.has(s.id))); if (ids.length) check(ids); else CP.toast('Các Gmail này chưa có mật khẩu ứng dụng', true); }
    else if (a === 'on' || a === 'off') bulk(a === 'on' ? 'active' : 'paused', {}, a === 'on' ? 'Đã dùng lại' : 'Đã tạm dừng');
    else if (a === 'rm') confirmBox({ title: `Xóa ${num(sel.size)} Gmail?`, body: 'Mật khẩu và thông tin khôi phục đã lưu cũng bị xóa, không lấy lại được.', ok: 'Xóa', danger: true, onOk: () => bulk('delete', {}, 'Đã xóa') });
    else if (a === 'set') { const m = MK.modal(`Đặt cho ${num(sel.size)} Gmail`, `${two('', '')}<p class="mk-h">Ô nào để trống thì giữ nguyên.</p>`, MK.foot('sdOk', 'check', 'Áp dụng')), b = m.q('#sdOk'); b.onclick = () => MK.busy(b, async () => { const o = { from_name: m.q('#sdN').value.trim(), daily_quota: m.q('#sdQt').value.trim() }; if (!o.from_name && !o.daily_quota) { CP.toast('Chưa nhập gì để đổi', true); return; } m.close(true); await bulk('set', o, 'Đã đổi'); }); }
  }
  const two = (n, qt) => `<div class="mk-2"><div class="ed-f"><label for="sdN">Tên người gửi hiện trong thư</label><input class="ed-in" id="sdN" maxlength="60" value="${esc(n)}" autocomplete="off" placeholder="Tên shop"></div><div class="ed-f"><label for="sdQt">Số thư tối đa mỗi ngày</label><input class="ed-in" id="sdQt" inputmode="numeric" value="${qt}" autocomplete="off" placeholder="400"></div></div>`;

  function add() {
    const cell = (c, v) => `<input class="ed-in" data-c="${c[0]}" value="${esc(v || '')}" placeholder="${c[1]}" aria-label="${c[1]}" autocomplete="off" spellcheck="false">`, line = r => `<div class="mk-gr">${COLS.map(c => cell(c, r && r[c[0]])).join('')}${MK.act('cut', 'x', 'Bỏ dòng')}<small class="bad">${esc((r && r.msg) || '')}</small></div>`;
    const m = CP.modal('mk-xl', `${CP.mhdr('Thêm Gmail vào kho')}<div class="mk-mb"><p class="mk-h">Gõ từng ô, dán cả danh sách hoặc chọn file CSV, Excel, hệ thống tự xếp đúng cột. Chỉ bắt buộc ô Gmail; có mật khẩu ứng dụng thì gửi thư được ngay.</p><div class="mk-gh">${COLS.map(c => `<span>${c[1]}</span>`).join('')}</div><div id="sdG">${line() + line() + line()}</div><div class="mk-ft">${MK.btn('row', 'plus', 'Thêm dòng')}<label class="btn btn-ghost">${ic('upload', 16)}<span>Chọn file</span><input type="file" id="sdFl" accept=".csv,.txt,.xlsx" hidden></label><span class="cp-fill"></span><a class="cp-link" href="https://myaccount.google.com/apppasswords" target="_blank" rel="noopener">Lấy mật khẩu ứng dụng</a></div>${two((L && L[0] && L[0].from_name) || '', 400)}</div>`
      + MK.foot('sdOk', 'check', 'Lưu vào kho', '<span class="mk-c tnum" id="sdCt"></span>')), G = m.q('#sdG'), b = m.q('#sdOk');
    const read = () => [...G.children].map(d => Object.fromEntries([...d.querySelectorAll('[data-c]')].map(i => [i.dataset.c, i.value.trim()]))).filter(r => Object.values(r).some(Boolean)), sync = () => { const n = read().length; b.disabled = !n; m.q('#sdCt').textContent = n ? `${num(n)} Gmail` : ''; };
    const put2 = R => { G.innerHTML = R.map(line).join('') + (R.length < 3 ? line().repeat(3 - R.length) : ''); sync(); }; sync(); m.dirty = () => read().length > 0;
    G.addEventListener('input', e => { sync(); const d = e.target.closest('.mk-gr'); if (d) d.lastElementChild.textContent = ''; if (d && d === G.lastElementChild && e.target.value) G.insertAdjacentHTML('beforeend', line()); });
    G.addEventListener('paste', async e => {
      const x = (e.clipboardData || window.clipboardData).getData('text'); if (!/[\n\t|;]|@\S+\s+\S/.test(x.trim())) return; e.preventDefault(); const at = [...G.children].indexOf(e.target.closest('.mk-gr'));
      const r = await CP.act(() => A('POST', '/senders/parse', { text: x })); if (!r) return; const have = [...G.children].slice(0, at).map(d => Object.fromEntries([...d.querySelectorAll('[data-c]')].map(i => [i.dataset.c, i.value]))).filter(y => Object.values(y).some(Boolean)); put2(have.concat(r.rows));
    });
    m.q('#sdFl').onchange = async e => { const f = e.target.files[0]; e.target.value = ''; if (!f) return; const r = await CP.act(async () => A('POST', '/senders/parse', { filename: f.name, data_b64: await MK.b64(f) })); if (r) r.rows.length ? put2(read().concat(r.rows)) : CP.toast('File không có dòng nào', true); };
    m.el.addEventListener('click', e => { const k = e.target.closest('[data-k]'); if (!k) return; if (k.dataset.k === 'row') { G.insertAdjacentHTML('beforeend', line()); G.lastElementChild.querySelector('input').focus(); } else if (k.dataset.k === 'cut') { k.closest('.mk-gr').remove(); if (!G.children.length) G.innerHTML = line(); sync(); } });
    b.onclick = () => MK.busy(b, async () => {
      const r = await CP.act(() => A('POST', '/senders', { rows: read(), from_name: m.q('#sdN').value, daily_quota: m.q('#sdQt').value })); if (!r) return; tab = ''; await load();
      const n = r.created + r.updated, bad = r.checks.filter(x => !x.ok).length; if (r.errors.length) { put2(r.errors.map(x => ({ ...x.row, msg: x.msg }))); CP.toast(`Đã lưu ${num(n)}, còn ${num(r.errors.length)} dòng cần sửa`, true); return; }
      m.close(true); CP.toast(bad ? `Đã lưu ${num(n)} Gmail, ${num(bad)} chưa nối được` : `Đã lưu ${num(n)} Gmail`, !!bad);
    });
  }
  addEventListener('message', e => { if (e.origin === location.origin && e.data && 'mkOauth' in e.data && e.data.mkOauth) { CP.toast('Đã nối Gmail'); load(); } });
  async function login() {
    const w = window.open('', 'mkOauth', 'width=520,height=680'), r = await CP.act(() => A('POST', '/senders/oauth/start', { from_name: (L && L[0] && L[0].from_name) || '' }));
    if (!r) { w && w.close(); return; } if (w) w.location = r.url; else CP.toast('Trình duyệt đang chặn cửa sổ đăng nhập, hãy cho phép rồi bấm lại', true);
  }
  async function cfg() {
    const c = await CP.act(() => A('GET', '/oauth/config')); if (!c) return;
    const m = MK.modal('Đăng nhập Google', `<p class="mk-h">Nối Gmail bằng một lần đăng nhập, không cần mật khẩu ứng dụng. Chỉ khai một lần cho cả web.</p><ol class="mk-ol"><li>Mở <a href="https://console.cloud.google.com/apis/credentials" target="_blank" rel="noopener">Google Cloud</a>, bật Gmail API, tạo OAuth client loại Web.</li><li>Dán địa chỉ này vào mục Authorized redirect URIs.<button type="button" class="mk-cp" data-c="${esc(c.redirect_uri)}"><span>${esc(c.redirect_uri)}</span>${ic('copy', 15)}</button></li><li>Chép Client ID và Client secret vào đây.</li></ol>
      <div class="ed-f"><label for="goI">Client ID</label><input class="ed-in" id="goI" value="${esc(c.client_id)}" autocomplete="off" spellcheck="false"></div><div class="ed-f"><label for="goS">Client secret</label><input class="ed-in" id="goS" autocomplete="off" spellcheck="false" placeholder="${c.has_secret ? 'Để trống nếu giữ nguyên' : ''}"></div>`, MK.foot('goOk', 'check', 'Lưu')), b = m.q('#goOk');
    m.q('.mk-cp').onclick = e => copyTxt(e.currentTarget.dataset.c);
    b.onclick = () => MK.busy(b, async () => { const r = await CP.act(() => A('PUT', '/oauth/config', { client_id: m.q('#goI').value, client_secret: m.q('#goS').value })); if (!r) return; if (!r.ready) { CP.toast('Còn thiếu Client ID hoặc Client secret', true); return; } google = true; m.close(true); CP.toast('Đã lưu, bấm Đăng nhập Google để nối Gmail'); });
  }
})();
