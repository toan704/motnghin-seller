'use strict';
(function () {
  const CP = window.CP, esc = CP.esc, ic = CP.ic, num = CP.num, MK = window.MK, A = MK.A, $id = i => document.getElementById(i);
  const bad = s => s.status !== 'stored' && !!(s.status === 'error' || s.read_error);
  const TB = [['', 'Mọi Gmail', () => true], ['run', 'Đang gửi', s => !!s.run], ['idle', 'Đang rảnh', s => s.status === 'active' && !s.run && s.left_today > 0], ['rest', 'Hết lượt', s => s.status === 'active' && !s.left_today], ['error', 'Có lỗi', s => bad(s)], ['spam', 'Vào Spam', s => !!s.spam_at], ['paused', 'Tạm dừng', s => s.status === 'paused' && !s.spam_at], ['stored', 'Chưa có mật khẩu', s => s.status === 'stored']];
  const TC = () => ({ id: 'tab', t: 'Trạng thái', i: 'list-filter', plain: 1, items: TB.map(t => [t[0], t[1], num(L.filter(t[2]).length)]).filter(x => !x[0] || x[2] !== '0' || x[0] === tab) });
  const COLS = [['email', 'Gmail'], ['pw', 'Mật khẩu'], ['password', 'Mật khẩu ứng dụng'], ['totp', 'Khóa 2FA'], ['remail', 'Email khôi phục'], ['rphone', 'SĐT khôi phục'], ['label', 'Ghi chú']], col = k => COLS.find(c => c[0] === k);
  const b32 = s => { const a = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'; let v = 0, n = 0; const o = []; for (const c of s) { const i = a.indexOf(c); if (i < 0) continue; v = v << 5 | i; n += 5; if (n >= 8) { o.push(v >>> n - 8 & 255); n -= 8; } } return new Uint8Array(o); };
  const otp = async (key, at) => { const k = await crypto.subtle.importKey('raw', b32(key), { name: 'HMAC', hash: 'SHA-1' }, false, ['sign']), m = new DataView(new ArrayBuffer(8)); m.setUint32(4, at); const h = new Uint8Array(await crypto.subtle.sign('HMAC', k, m.buffer)), o = h[19] & 15; return String(((h[o] & 127) << 24 | h[o + 1] << 16 | h[o + 2] << 8 | h[o + 3]) % 1e6).padStart(6, '0'); };
  const OTP = {}; let slot = 0;
  async function codes() { if (!MK.on('gmail') || !L || !window.crypto || !crypto.subtle) return; const t = Math.floor(Date.now() / 30000); if (t !== slot) { slot = t; Object.keys(OTP).forEach(k => delete OTP[k]); } let n = 0; for (const s of L) if (s.totp && !OTP[s.id]) { try { OTP[s.id] = await otp(s.totp, t); n++; } catch (e) { } } if (n) draw(); if (late) document.querySelectorAll('#sdL .mk-ot[data-k="otp"]').forEach(b => { const c = OTP[b.closest('tr').dataset.id]; if (c && b.firstChild) b.firstChild.textContent = c.slice(0, 3) + ' ' + c.slice(3); }); }
  setInterval(codes, 1000);
  let late = false; document.addEventListener('focusout', e => { if (e.target.dataset && e.target.dataset.c && e.target.closest('#sdL')) setTimeout(() => { if (late) draw(); }, 0); });
  let L = null, chk = new Set(), tab = '', q = '', sel = new Set(), max = 80, io = null;
  const why = t => /mật khẩu|đăng nhập lại/i.test(t) ? 'Sai mật khẩu' : /IMAP/i.test(t) ? 'Chưa bật IMAP' : /kết nối/i.test(t) ? 'Mất kết nối' : /hạn mức/i.test(t) ? 'Hết hạn mức' : esc(t) || 'Lỗi gửi';
  const ST = s => chk.has(s.id) ? ['loader-circle', 'Đang kiểm tra', 'bl'] : s.status === 'stored' ? ['key-round', 'Thiếu mật khẩu', 'wa'] : s.spam_at ? ['ban', 'Ngừng gửi', 'bad'] : s.status === 'error' ? ['circle-x', why(s.last_error), 'bad'] : s.read_error ? ['circle-x', why(s.read_error), 'bad'] : s.status === 'paused' ? ['circle-pause', 'Tạm dừng', 'mu'] : s.rest_until ? ['hourglass', 'Tạm nghỉ', 'wa'] : s.bench ? ['clock', 'Dự phòng', 'vi'] : s.run ? ['loader-circle', 'Đang gửi', 'bl'] : s.left_today ? ['circle-check', 'Sẵn sàng', 'ok'] : ['hourglass', 'Hết lượt', 'wa'];
  const sub = s => chk.has(s.id) ? '' : s.status === 'error' ? '' : s.rest_until ? `Đến ${MK.dt(s.rest_until)}` : s.status === 'active' && !s.bench ? `<span class="tnum">${num(s.sent_today)} / ${num(s.cap)} thư</span>${s.run ? `, <span data-noi18n>${esc(s.run)}</span>` : ''}` : '';
  const cell = (s, [k, l]) => { const v = s[k]; return `<div><input data-c="${k}" value="${esc(v)}" ${s.provider === 'gmail_oauth' && k === 'email' ? 'readonly' : ''} aria-label="${l} của ${esc(s.email)}" placeholder="${k === 'label' ? 'Ghi chú' : k === 'remail' ? 'Email' : k === 'rphone' ? 'Số điện thoại' : 'Chưa có'}" autocomplete="off" spellcheck="false" data-noi18n-v>${v ? `<button type="button" class="mk-cpb" data-cp="${k}" aria-label="Chép ${l}" data-tip="Chép">${ic('copy', 14)}</button>` : ''}</div>`; };
  const tr = s => { const x = ST(s), t = sub(s), td = (l, ks, c) => `<td class="mk-xc ${c || ''}" data-l="${l}">${ks.map(k => cell(s, col(k))).join('')}</td>`; return `<tr data-id="${s.id}" class="${bad(s) && !chk.has(s.id) ? 'er' : ''}"><td class="mk-cb"><label class="cp-hit" data-tap-ok><input type="checkbox" class="cb" data-ck aria-label="Chọn ${esc(s.email)}" ${sel.has(s.id) ? 'checked' : ''}></label></td>${td('Gmail', ['email', 'label'], 'g').replace('><div', `>${gav(s.pic || '', 32, s.email)}<div`)}${td('Mật khẩu', ['pw'])}${td('Mật khẩu ứng dụng', ['password'])}<td class="mk-xc" data-l="Mã 2FA"><div>${s.totp ? `<button type="button" class="mk-ot tnum" data-k="otp" aria-label="Chép mã 2FA của ${esc(s.email)}" data-tip="Chép mã">${(c => c ? c.slice(0, 3) + ' ' + c.slice(3) : '')(OTP[s.id])}${ic('copy', 14)}</button>` : '<button type="button" class="mk-ot mu" data-k="join">Thêm</button>'}</div></td>${td('Khôi phục', ['remail', 'rphone'])}<td class="mk-xs" data-l="Trạng thái"><div>${MK.st(...x)}${t ? `<small>${t}</small>` : ''}</div></td><td class="mk-xs mk-xp" data-l="Thư vào"><div ${s.spam_at ? `data-tip="${esc(s.spam_why)}"` : ''}>${s.spam_at ? `${MK.st('circle-alert', 'Spam', 'bad')}<small class="tnum">${MK.dt(s.spam_at)}</small>` : s.good_at ? `${MK.st('inbox', 'Hộp chính', 'ok')}<small class="tnum">${MK.dt(s.good_at)}</small>` : '<span class="mu">Chưa rõ</span>'}</div></td><td class="mk-ac">${MK.acts([['join', 'pen-line', 'Sửa'], s.status !== 'stored' && ['try1', 'send', 'Gửi thử', 'vi'], s.status !== 'stored' && ['chk1', 'refresh-cw', 'Kiểm tra gửi và đọc thư', 'bl'], s.status !== 'stored' && (s.status === 'paused' ? ['on1', 'play', 'Dùng lại', 'ok'] : ['off1', 'circle-pause', 'Tạm dừng', 'wa']), ['rm1', 'trash-2', 'Xóa', 'bad']])}</td></tr>`; };
  const shown = () => { const f = TB.find(t => t[0] === tab)[2], w = q.toLowerCase(); return L.filter(s => f(s) && (!w || [s.email, s.label, s.remail, s.rphone].some(x => String(x || '').toLowerCase().includes(w)))); };

  function bar(R) {
    const c = sel.size; kit.put($id('sdB'), c ? `<span class="mk-c tnum">Đã chọn ${num(c)}</span><button type="button" class="cp-link" data-k="none">Bỏ chọn</button><span class="cp-fill"></span><span class="mk-sel">${MK.btn('chk', 'refresh-cw', 'Kiểm tra')}${MK.btn('set', 'pen-line', 'Tên gửi')}${MK.btn('on', 'play', 'Dùng lại')}${MK.btn('off', 'circle-pause', 'Tạm dừng')}${MK.btn('rm', 'trash-2', 'Xóa', 'btn-ghost no')}</span>` : `${CP.combo(TC(), tab)}${tab || q ? '<button type="button" class="cp-link" data-k="clr">Bỏ lọc</button>' : ''}<span class="cp-fill"></span><span class="mk-c mu tnum">${num(R.length)} Gmail</span>`);
    const h = $id('sdA'); if (h) h.checked = R.length > 0 && R.every(s => sel.has(s.id));
  }
  function draw() {
    const m = $id('mkMain'); if (!MK.on('gmail') || !L) return;
    if (!L.length) { m.innerHTML = CP.empty('Kho Gmail đang trống', 'Thêm Gmail kèm mật khẩu ứng dụng để gửi và nhận thư.', MK.btn('add', 'plus', 'Thêm Gmail')); return; }
    if (!$id('sdB')) { m.innerHTML = '<div class="mk-lb" id="sdB"></div><div class="mk-sc" id="sdL"></div>'; }
    const R = shown(), b = $id('sdL'), ae = document.activeElement; if (ae && ae.dataset.c && b.contains(ae)) { late = true; return; } late = false; bar(R);
    if (!b.querySelector('tbody')) { b.innerHTML = `<table class="bz-tb mk-xt"><thead><tr><th class="mk-cb"><label class="cp-hit" data-tap-ok><input type="checkbox" class="cb" id="sdA" aria-label="Chọn tất cả"></label></th><th>Gmail</th><th>Mật khẩu</th><th>Mật khẩu ứng dụng</th><th>Mã 2FA</th><th>Khôi phục</th><th>Trạng thái</th><th data-tip="Gửi thử tới một Gmail khác trong kho để biết">Thư vào</th><th></th></tr></thead><tbody></tbody></table><i class="mk-e" id="sdE"></i>`; io && io.disconnect(); io = new IntersectionObserver(x => { if (x[0].isIntersecting && max < shown().length) { max += 80; draw(); } }, { rootMargin: '400px' }); io.observe($id('sdE')); bar(R); }
    kit.patch(b.querySelector('tbody'), R.slice(0, max).map(tr).join('')); b.querySelectorAll('[data-ck]').forEach(x => { x.checked = sel.has(+x.closest('tr').dataset.id); });
  }
  const load = async () => { try { const d = await A('GET', '/senders'); L = d.items; const h = new Set(L.map(s => s.id)); sel = new Set([...sel].filter(i => h.has(i))); draw(); codes(); } catch (e) { CP.fail(e); } MK.load(); };
  MK.senders = () => { if (MK.on('gmail') && !document.activeElement.closest('#sdL')) load(); };
  const check = async ids => { chk = new Set(ids); draw(); const r = await CP.act(() => A('POST', '/senders/check', { ids })); chk.clear(); if (r) { const er = r.checks.filter(x => !x.ok); CP.toast(er.length ? ids.length > 1 ? `${num(er.length)} trên ${num(ids.length)} Gmail có lỗi, xem dòng đỏ` : er[0].error : ids.length > 1 ? `Cả ${num(ids.length)} Gmail gửi và đọc thư tốt` : 'Gửi và đọc thư đều tốt', !!er.length); } load(); };
  const live = l => l.filter(s => s.status !== 'stored').map(s => s.id);
  const bulk = async (action, o, msg, ids) => { const r = await CP.act(() => A('POST', '/senders/bulk', { ids: ids || [...sel], action, ...o })); if (r) { CP.toast(`${msg} ${num(r.changed)} Gmail`); sel.clear(); load(); } };
  async function put(inp) {
    const s = L.find(x => x.id === +inp.closest('tr').dataset.id), k = inp.dataset.c, v = inp.value.trim(); if (!s || v === s[k]) return; const td = inp.parentElement;
    try { const r = await A('PUT', '/senders/' + s.id, { [k]: v }); Object.assign(s, r.item); td.classList.remove('er'); td.classList.add('sv'); setTimeout(() => td.classList.remove('sv'), 900); if (r.check && !r.check.ok) CP.toast(r.check.error, true); if (k === 'password') load(); else draw(); }
    catch (e) { td.classList.add('er'); CP.fail(e); }
  }

  MK.V.gmail = {
    tools: () => `<input class="inp-mini" id="sdQ" type="text" placeholder="Tìm" aria-label="Tìm Gmail" autocomplete="off" value="${esc(q)}">${MK.act('all', 'refresh-cw', 'Kiểm tra tất cả')}${MK.act('exp', 'download', 'Tải cả kho')}${MK.btn('add', 'plus', 'Thêm Gmail', 'btn-primary')}`,
    soft: () => MK.senders(),
    async show() { max = 80; sel.clear(); if (L) draw(); else $id('mkMain').innerHTML = CP.skel(5); await load(); },
    input(e) { if (e.target.id !== 'sdQ' || !L) return; q = e.target.value.trim(); max = 80; sel.clear(); draw(); },
    change(e) { const t = e.target; if (t.id === 'sdA') { sel = new Set(t.checked ? shown().map(s => s.id) : []); draw(); } else if (t.matches('[data-ck]')) { const i = +t.closest('tr').dataset.id; t.checked ? sel.add(i) : sel.delete(i); bar(shown()); } else if (t.dataset.c) put(t); },
    key(e) { const t = e.target; if (!t.dataset.c) return; const s = L.find(x => x.id === +t.closest('tr').dataset.id); if (e.key === 'Escape') { t.value = s[t.dataset.c]; t.parentElement.classList.remove('er'); t.blur(); } else if (e.key === 'Enter') { e.preventDefault(); const n = t.closest('tr').nextElementSibling, x = n && n.querySelector(`[data-c="${t.dataset.c}"]`); x ? x.focus() : t.blur(); } },
    click(e) {
      const cb = e.target.closest('[data-cb]'), c = e.target.closest('[data-cp]'), k = e.target.closest('[data-k]'); if (cb) { CP.comboPop(cb, TC(), tab, v => { tab = v; max = 80; sel.clear(); $id('sdL').scrollTop = 0; draw(); }); return; }
      if (c) { copyTxt(L.find(y => y.id === +c.closest('tr').dataset.id)[c.dataset.cp]); return; } if (!k) return; const a = k.dataset.k, row = k.closest('tr') && L.find(y => y.id === +k.closest('tr').dataset.id);
      if (a === 'add') card(); else if (a === 'clr') { tab = q = ''; $id('sdQ').value = ''; draw(); } else if (a === 'more') MK.more(k, x => one(x, row)); else if (row) one(a, row); else if (a === 'none') { sel.clear(); draw(); }
      else if (a === 'all') { const ids = live(L || []); if (ids.length) MK.busy(k, () => check(ids)); else CP.toast('Chưa có Gmail nào được nối', true); }
      else if (a === 'exp') MK.menuDown(k, x => `/senders/export?kind=${x}`); else many(a);
    },
  };
  function one(a, s) {
    if (a === 'join') card(s); else if (a === 'otp') { if (OTP[s.id]) copyTxt(OTP[s.id]); } else if (a === 'chk1') check([s.id]); else if (a === 'try1') tryOut(s); else if (a === 'on1' && s.spam_at) confirmBox({ title: 'Dùng lại Gmail này?', body: `${s.spam_why}. Nên sửa nội dung thư trước.`, ok: 'Dùng lại', onOk: () => bulk('active', {}, 'Đã dùng lại', [s.id]) }); else if (a === 'on1' || a === 'off1') bulk(a === 'on1' ? 'active' : 'paused', {}, a === 'on1' ? 'Đã dùng lại' : 'Đã tạm dừng', [s.id]);
    else if (a === 'rm1') confirmBox({ title: 'Xóa Gmail này?', body: `${s.email}. Mật khẩu và thông tin khôi phục đã lưu cũng bị xóa.`, ok: 'Xóa', danger: true, onOk: () => bulk('delete', {}, 'Đã xóa', [s.id]) });
  }
  async function tryOut(s) {
    const T = await MK.templates().catch(() => []); if (!T.length) { CP.toast('Chưa có mẫu thư', true); return; } let to = '', t = T[0].id; try { to = localStorage.getItem('mk_test') || ''; } catch (e) { }
    const items = () => T.map(x => [x.id, x.name]), cb = () => CP.combo({ id: 'tpl', t: 'Mẫu thư', i: 'file-text', plain: 1, items: items() }, t);
    const m = MK.modal('Gửi thử', `<div class="mk-tr">${gav(s.pic || '', 36, s.email)}<span><b data-noi18n>${esc(s.email)}</b><small>Thư đi từ Gmail này</small></span></div><div class="ed-f"><label for="tyE">Gửi tới</label><input class="ed-in" id="tyE" value="${esc(to)}" autocomplete="off" inputmode="email" placeholder="email của bạn"></div><div class="ed-f"><label>Mẫu thư</label><div id="tyT">${cb()}</div></div>`, MK.foot('tyO', 'send', 'Gửi thử')), b = m.q('#tyO'), i = m.q('#tyE'), y = () => { b.disabled = !/\S+@\S+\.\S+/.test(i.value); };
    i.oninput = y; y(); i.onkeydown = e => { if (e.key === 'Enter' && !b.disabled) b.click(); }; m.q('#tyT').onclick = e => { const c = e.target.closest('[data-cb]'); if (c) CP.comboPop(c, { items: items() }, t, v => { t = +v; m.q('#tyT').innerHTML = cb(); }); };
    b.onclick = () => MK.busy(b, async () => { const x = i.value.trim(); if (!await CP.act(() => A('POST', '/templates/test', { acc: s.id, tid: t, to: x }), `Đã gửi tới ${x}`)) return; try { localStorage.setItem('mk_test', x); } catch (e) { } m.close(true); load(); }); if (matchMedia('(hover: hover)').matches) i.focus();
  }
  function many(a) {
    if (a === 'chk') { const ids = live(L.filter(s => sel.has(s.id))); if (ids.length) check(ids); else CP.toast('Các Gmail này chưa nối', true); }
    else if (a === 'on' || a === 'off') bulk(a === 'on' ? 'active' : 'paused', {}, a === 'on' ? 'Đã dùng lại' : 'Đã tạm dừng');
    else if (a === 'rm') confirmBox({ title: `Xóa ${num(sel.size)} Gmail?`, body: 'Mật khẩu và thông tin khôi phục đã lưu cũng bị xóa, không lấy lại được.', ok: 'Xóa', danger: true, onOk: () => bulk('delete', {}, 'Đã xóa') });
    else if (a === 'set') { const m = MK.modal(`Tên gửi của ${num(sel.size)} Gmail`, two(''), MK.foot('sdOk', 'check', 'Áp dụng')), b = m.q('#sdOk'), i = m.q('#sdN'), y = () => { b.disabled = !i.value.trim(); }; i.oninput = y; y(); b.onclick = () => MK.busy(b, async () => { const v = i.value.trim(); m.close(true); await bulk('set', { from_name: v }, 'Đã đổi'); }); }
  }
  const two = n => `<div class="ed-f"><label for="sdN">Tên người gửi hiện trong thư</label><input class="ed-in" id="sdN" maxlength="60" value="${esc(n)}" autocomplete="off" placeholder="Tên người nhận sẽ thấy"></div>`;

  function card(s) {
    let id = s ? s.id : 0, base = ''; const v = Object.assign({ from_name: (L && L[0] && L[0].from_name) || '' }, s || {});
    const f = (k, l, x) => `<div class="ed-f"><label for="gc_${k}">${l}</label><input class="ed-in" id="gc_${k}" data-g="${k}" value="${esc(v[k] || '')}" autocomplete="off" spellcheck="false" ${x || ''}></div>`, two2 = (a, b) => `<div class="mk-2">${a}${b}</div>`;
    const m = MK.modal(s ? 'Sửa Gmail' : 'Thêm Gmail', `${two2(f('email', 'Gmail', `placeholder="ten@gmail.com" ${s && s.provider === 'gmail_oauth' ? 'readonly' : ''}`), f('password', 'Mật khẩu ứng dụng', 'placeholder="abcd efgh ijkl mnop"'))}<p class="mk-h gc-a"><a href="https://myaccount.google.com/apppasswords" target="_blank" rel="noopener">Lấy mật khẩu ứng dụng</a></p><p class="mk-h bad" id="gcE" role="alert" hidden></p><section class="mk-jn">${two2(f('pw', 'Mật khẩu Gmail'), f('totp', 'Khóa 2FA', 'placeholder="abcd efgh 2345…"'))}${two2(f('remail', 'Email khôi phục'), f('rphone', 'SĐT khôi phục', 'inputmode="tel"'))}${two2(f('from_name', 'Tên hiện khi gửi', 'maxlength="60" placeholder="Tên người nhận sẽ thấy"'), f('label', 'Ghi chú'))}</section>`,
      MK.foot('gcOk', 'check', 'Lưu', s ? '' : `<button type="button" class="btn btn-ghost" id="gcMany">${ic('upload', 16)}<span>Nhập nhiều</span></button>`), 'mk-gc'), b = m.q('#gcOk'), val = () => Object.fromEntries([...m.el.querySelectorAll('[data-g]')].map(i => [i.dataset.g, i.value.trim()])), say = t => { const e = m.q('#gcE'); e.hidden = !t; e.textContent = t || ''; };
    const pack = () => JSON.stringify(val()), sync = () => { b.disabled = !/@g(oogle)?mail\.com$/i.test(m.q('#gc_email').value.trim()); }; base = pack(); m.dirty = () => pack() !== base; sync(); if (s && bad(s)) say(s.last_error || s.read_error);
    m.el.addEventListener('input', sync); m.el.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.dataset.g && !b.disabled) b.click(); }); if (!s) m.q('#gcMany').onclick = () => { m.close(true); add(); };
    b.onclick = () => MK.busy(b, async () => {
      const d = val(); say(''); if (s && d.password.replace(/\s/g, '') === (s.password || '').replace(/\s/g, '') && s.status !== 'error') delete d.password; const r = await CP.act(() => id ? A('PUT', '/senders/' + id, d) : A('POST', '/senders', { rows: [d], from_name: d.from_name })), e = r && r.errors && r.errors[0]; if (!r) return; if (e) { say(e.msg); return; }
      await load(); const me = L.find(x => x.email === d.email.toLowerCase()); if (me) id = me.id; base = pack(); const c = r.check || (r.checks || [])[0]; if (c && !c.ok) { say(c.error); return; } m.close(true); CP.toast(c ? 'Đã lưu, gửi và đọc thư đều tốt' : 'Đã lưu'); if (!s && c && me) tryOut(me);
    });
    if (!s && matchMedia('(hover: hover)').matches) m.q('#gc_email').focus();
  }

  function add() {
    const cell = (c, v) => `<input class="ed-in" data-c="${c[0]}" value="${esc(v || '')}" placeholder="${c[1]}" aria-label="${c[1]}" autocomplete="off" spellcheck="false">`, line = r => `<div class="mk-gr">${COLS.map(c => cell(c, r && r[c[0]])).join('')}${MK.act('cut', 'x', 'Bỏ dòng')}<small class="bad">${esc((r && r.msg) || '')}</small></div>`;
    const m = CP.modal('mk-xl', `${CP.mhdr('Nhập nhiều Gmail')}<div class="mk-mb"><p class="mk-h">Dán cả danh sách, mỗi dòng một Gmail, tự xếp đúng cột.</p><div class="mk-gh">${COLS.map(c => `<span>${c[1]}</span>`).join('')}</div><div id="sdG">${line() + line() + line()}</div><div class="mk-ft">${MK.btn('row', 'plus', 'Thêm dòng')}<label class="btn btn-ghost">${ic('upload', 16)}<span>Chọn file</span><input type="file" id="sdFl" accept=".csv,.txt,.xlsx" hidden></label><span class="cp-fill"></span><a class="cp-link" href="https://myaccount.google.com/apppasswords" target="_blank" rel="noopener">Lấy mật khẩu ứng dụng</a></div>${two((L && L[0] && L[0].from_name) || '')}</div>`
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
      const r = await CP.act(() => A('POST', '/senders', { rows: read(), from_name: m.q('#sdN').value, daily_quota: '' })); if (!r) return; tab = ''; await load();
      const n = r.created + r.updated, bad = r.checks.filter(x => !x.ok).length; if (r.errors.length) { put2(r.errors.map(x => ({ ...x.row, msg: x.msg }))); CP.toast(`Đã lưu ${num(n)}, còn ${num(r.errors.length)} dòng cần sửa`, true); return; }
      m.close(true); CP.toast(bad ? `Đã lưu ${num(n)} Gmail, ${num(bad)} chưa nối được` : `Đã lưu ${num(n)} Gmail`, !!bad);
    });
  }
})();
