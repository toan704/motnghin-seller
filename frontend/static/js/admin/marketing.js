'use strict';
(function () {
  if (!ADM.some(x => x[0] === 'marketing')) { const i = ADM.findIndex(x => x[0] === 'users'); ADM.splice(i < 0 ? ADM.length : i + 1, 0, ['marketing', 'Marketing', 'megaphone']); }
  const CP = window.CP, esc = CP.esc, ic = CP.ic, num = CP.num, MK = window.MK = { V: {}, lots: [] };
  const A = MK.A = (m, u, b) => CP.api(m, '/api/admin/marketing' + u, b), $id = i => document.getElementById(i), p2 = n => String(n).padStart(2, '0');
  const TABS = [['send', 'Đợt gửi'], ['thu', 'Hộp thư'], ['kho', 'Kho email'], ['mau', 'Mẫu thư'], ['gmail', 'Gmail']];
  const dt = MK.dt = t => { if (!t) return '—'; const d = new Date(t * 1000), n = new Date(), h = `${p2(d.getHours())}:${p2(d.getMinutes())}`; return d.toDateString() === n.toDateString() ? h : `${h} ${p2(d.getDate())}/${p2(d.getMonth() + 1)}`; };
  MK.btn = (k, i, t, cls) => `<button type="button" class="btn ${cls || 'btn-ghost'}" data-k="${k}">${ic(i, 16)}<span>${t}</span></button>`;
  MK.act = (k, i, t, cls) => `<button type="button" class="cp-act ${cls || ''}" data-k="${k}" data-icon="${i}" aria-label="${t}" data-tip="${t}">${ic(i, 16)}</button>`;
  MK.acts = l => { l = l.filter(Boolean); return l.length ? l.map(x => MK.act(...x)).join('') + MK.act('more', 'ellipsis-vertical', 'Thao tác', 'mk-mo') : ''; };
  MK.more = (b, run) => CP.menuPop(b, [...b.parentElement.querySelectorAll('[data-k]:not(.mk-mo)')].map(x => ({ a: x.dataset.k, t: x.getAttribute('aria-label'), i: x.dataset.icon, danger: /^(rm|cancel)/.test(x.dataset.k) })), run);
  MK.foot = (id, i, t, left) => `<div class="cp-mf">${left || ''}<span class="cp-fill"></span><button type="button" class="btn btn-ghost no" data-x>${ic('x', 16)}<span>Hủy</span></button><button type="button" class="btn btn-primary" id="${id}">${ic(i, 16)}<span>${t}</span></button></div>`;
  MK.modal = (title, bodyHtml, foot, cls) => CP.modal('mk-md ' + (cls || ''), `${CP.mhdr(title)}<div class="mk-mb">${bodyHtml}</div>${foot}`);
  MK.busy = async (b, fn) => { if (b.disabled) return null; b.disabled = true; try { return await fn(); } finally { if (b.isConnected) b.disabled = false; } };
  Object.entries({ 'loader-circle': '<path d="M21 12a9 9 0 1 1-6.219-8.56"/>', 'align-left': '<path d="M21 6H3"/><path d="M15 12H3"/><path d="M17 18H3"/>', 'align-center': '<path d="M21 6H3"/><path d="M17 12H7"/><path d="M19 18H5"/>', heading: '<path d="M6 12h12"/><path d="M6 20V4"/><path d="M18 20V4"/>', type: '<path d="M4 7V4h16v3"/><path d="M9 20h6"/><path d="M12 4v16"/>', minus: '<path d="M5 12h14"/>' }).forEach(([k, v]) => { if (!P[k]) P[k] = v; });
  MK.st = (i, t, c) => `<span class="mk-st ${c}">${ic(i, 15)}<span>${t}</span></span>`;
  MK.b64 = f => new Promise((ok, no) => { if (f.size > 15 * 1048576) { no(new Error('File lớn hơn 15 MB')); return; } const r = new FileReader(); r.onload = () => ok(String(r.result).split(',')[1] || ''); r.onerror = () => no(new Error('Không đọc được file')); r.readAsDataURL(f); });
  MK.down = u => { const a = document.createElement('a'); a.href = '/api/admin/marketing' + u; a.download = ''; document.body.appendChild(a); a.click(); a.remove(); };
  let view = 'send', sub = 0, timer = 0, D = null, T = null, tid = 0, C = null, seq = 0; try { tid = +localStorage.getItem('mk_tpl') || 0; } catch (e) { }
  MK.useT = i => { tid = i; MK.keepT(i); };
  MK.keepT = i => { try { localStorage.setItem('mk_tpl', i); } catch (e) { } };
  const O = MK.O = { text: '', file: null, lot: '', src: null, qty: '' };
  MK.on = v => window.S && S.tab === 'admin' && S.adm === 'marketing' && (!v || view === v);

  MK.frame = (box, html) => {
    if (!box || box._f === html) return; box._f = html; let f = box.querySelector('iframe'); if (!f) { box.innerHTML = '<iframe sandbox="allow-same-origin" aria-label="Xem trước thư" scrolling="no"></iframe>'; f = box.firstChild; }
    f.onload = () => { try { f.style.height = Math.max(120, f.contentDocument.documentElement.scrollHeight, f.contentDocument.body.scrollHeight + 24) + 'px'; } catch (e) { } }; f.srcdoc = html || '';
  };
  MK.templates = async force => { if (!T || force) { const d = await A('GET', '/templates'); T = d.items; MK.prices = d.prices; MK.alias = d.alias; MK.web = d.web; MK.me = d.me; } if (!T.some(x => x.id === tid)) tid = T.length ? T[0].id : 0; return T; };
  MK.setTemplates = l => { T = l; };

  const ST = { completed: ['circle-check', 'Đã xong', 'ok'], cancelled: ['ban', 'Đã dừng', 'mu'], running: ['loader-circle', 'Đang gửi', 'bl'], waiting: ['hourglass', 'Đang chờ', 'wa'], scheduled: ['clock', 'Hẹn giờ', 'vi'], paused: ['circle-pause', 'Tạm dừng', 'wa'] };
  const RS = { pending: ['hourglass', 'Đang chờ', 'mu'], sending: ['loader-circle', 'Đang gửi', 'bl'], retry: ['refresh-cw', 'Gửi lại', 'wa'], sent: ['circle-check', 'Đã gửi', 'ok'], failed: ['circle-x', 'Lỗi', 'bad'], skipped: ['ban', 'Bỏ qua', 'mu'] };

  const tpl = () => (T || []).find(x => x.id === tid), live = r => r.status === 'running' || r.status === 'paused', lotOf = r => (r.lots || []).filter(Boolean).join(', '), n0 = v => parseInt(String(v).replace(/\D/g, ''), 10) || 0;
  const HRS = [['8-17', '8h đến 17h', 'Đề xuất'], ['8-21', '8h đến 21h'], ['7-23', '7h đến 23h'], ['0-24', 'Cả ngày đêm']], RT = [[10, '10 thư'], [20, '20 thư', 'Đề xuất'], [40, '40 thư'], [60, '60 thư']], DM = [[50, '50 thư'], [100, '100 thư', 'Đề xuất'], [200, '200 thư'], [300, '300 thư'], [500, '500 thư']], GN = [[0, 'Tất cả', 'Đề xuất'], [3, '3 Gmail'], [5, '5 Gmail'], [10, '10 Gmail'], [20, '20 Gmail']];
  const hh = h => h[0] === 0 && h[1] === 24 ? 'cả ngày đêm' : `${h[0]}h đến ${h[1]}h`;
  const fld = MK.fld = (l, h, a) => `<div class="ed-f"><label${a ? ` for="${a}"` : ''}>${l}</label>${h}</div>`;
  const loadLots = async () => { const d = await A('GET', '/lots'); MK.lots = d.lots; };
  MK.mine = l => !!l.owner && window.ME && l.owner === ME.username;

  const say = r => r.phase === 'scheduled' ? `Tự gửi lúc ${dt(r.start_at || r.opens_at)}` : r.status === 'paused' ? r.note ? esc(r.note.split('.')[0]) : '' : !live(r) ? '' : r.opens_at ? `Gửi tiếp lúc ${dt(r.opens_at)}` : r.note ? esc(r.note.split(/[.:]/)[0]) : `${num(r.gmails)} Gmail`;
  const row = r => { const t = say(r), by = D.many && r.by ? kit.adm(r.by, 16, 1) : ''; return `<tr class="clickable" data-id="${r.id}" tabindex="0"><td class="mk-nm"><span data-noi18n>${esc(r.name)}</span>${t || by ? `<small class="${(r.note || r.opens_at) && live(r) && r.phase !== 'scheduled' ? 'wa' : ''}">${[by, t].filter(Boolean).join(by && t ? '<i class="sep"></i>' : '')}</small>` : ''}</td><td>${MK.st(...ST[r.phase])}</td><td class="num tnum">${num(r.sent)}<span class="mu"> / ${num(r.target)}</span></td><td class="num tnum">${r.replied ? `<button type="button" class="cp-link tnum" data-k="mails" aria-label="Xem ${num(r.replied)} phản hồi">${num(r.replied)}</button>` : '<span class="mu">0</span>'}</td><td class="num tnum h ${r.failed ? 'bad' : 'mu'}">${num(r.failed)}</td><td class="num tnum h">${live(r) ? r.eta_ts ? `<span class="mu">khoảng</span> ${dt(r.eta_ts)}` : '—' : dt(r.finished_at)}</td><td class="mk-ac">${MK.acts(live(r) ? [r.status === 'paused' ? ['resume', 'play', 'Gửi tiếp', 'go'] : ['pause', 'circle-pause', 'Tạm dừng', 'wa'], ['cancel', 'ban', 'Dừng hẳn', 'bad']] : [['copy', 'send', 'Gửi lại cho danh sách này', 'go']])}</td></tr>`; };
  function list() {
    if (!$id('mkF')) { $id('mkMain').innerHTML = `<div class="mk-hl"><section class="bz-c mk-sd" id="mkF"></section><section id="mkR"></section></div>`; form(); }
    const rk = r => !live(r) ? 3 : r.status === 'paused' ? 2 : r.phase === 'scheduled' ? 1 : 0, R = [...D.runs].sort((a, b) => rk(a) - rk(b) || b.id - a.id), w = $id('mkR'); D.many = new Set(R.map(r => r.by)).size > 1;
    if (!R.length) { w.innerHTML = ''; return; }
    if (!w.querySelector('tbody')) w.innerHTML = '<h3>Các đợt gửi</h3><div class="bz-tw"><table class="bz-tb"><thead><tr><th>Đợt</th><th>Trạng thái</th><th class="num">Đã gửi</th><th class="num">Phản hồi</th><th class="num h">Lỗi</th><th class="num h">Xong</th><th></th></tr></thead><tbody></tbody></table></div>'; kit.patch(w.querySelector('tbody'), R.map(row).join(''));
  }

  const none = () => !O.src && !O.file && !O.text.trim();
  const who = () => O.src ? O.src.lots ? { lots: O.src.lots } : { pick: O.src.pick } : O.file ? { filename: O.file.name, data_b64: O.file.b64, lot: O.lot } : { text: O.text, lot: O.lot };
  const req = again => ({ ...who(), template_id: tid, ...(n0(O.qty) ? { count: n0(O.qty) } : {}), ...(again ? { resend: true } : {}) });
  const ask = async () => { const n = ++seq; if (!$id('mkHint')) return; if (none()) { C = null; hint(); return; } try { const d = await A('POST', '/runs/check', req()); if (n === seq) { C = d; hint(); } } catch (e) { if (n === seq && !e.net) { C = null; hint(e.message); } } }, slow = CP.debounce(ask, 450), quick = CP.debounce(ask, 120), later = () => { const g = $id('mkGo'); if (g) g.disabled = true; (O.text.length > 60000 ? slow : quick)(); };
  function hint(err) {
    const el = $id('mkHint'), go = $id('mkGo'); if (!el || !D) return; const link = (v, t) => `<button type="button" class="cp-link" data-go="${v}">${t}</button>`, L = [], add = (k, t) => L.push(`<li class="${k}">${ic({ ok: 'circle-check', wa: 'circle-alert', bad: 'circle-x', mu: 'info' }[k], 15)}<span>${t}</span></li>`); let bad = false; const no = t => { bad = true; add('bad', t); }, s = D.set;
    if (!tpl()) no(`Chưa có mẫu thư. ${link('mau', 'Soạn mẫu')}`); if (!D.accounts) no(`Chưa có Gmail để gửi. ${link('gmail', 'Thêm Gmail')}`);
    if (err) no(esc(err));
    else if (!C) { if (!bad) add('mu', `Gửi ${s.hour_from === 0 && s.hour_to === 24 ? 'cả ngày đêm' : `từ ${hh([s.hour_from, s.hour_to])}`}, hôm nay còn ${num(D.today)} thư.`); bad = true; }
    else {
      if (!C.ready && !C.again) no('Không còn email nào gửi được'); else if (D.accounts && !C.gmails) no(`Không có Gmail nào gửi được lúc này. ${link('gmail', 'Xem Gmail')}`);
      const n = (i, c, v, t) => v ? `<span class="${c}" data-tip="${t}" aria-label="${num(v)} ${t}">${ic(i, 15)}<b class="tnum">${num(v)}</b><small>${t}</small></span>` : '', bits = [n('user-plus', 'ok', C.take || C.ready, 'người mới'), n('history', 'wa', C.again, 'đã từng nhận'), n('ban', 'mu', C.dup + C.invalid + C.busy + C.bad, 'bỏ qua'), n('mail', 'bl', C.gmails, 'Gmail gửi')].join('');
      if (bits) L.push(`<li class="mk-nn">${bits}</li>`); if (!bad && C.opens) add('wa', `Bắt đầu lúc ${dt(C.opens)}`); else if (!bad && C.ts && C.ready) add('mu', `Xong khoảng ${dt(C.ts)}`); C.warn.slice(0, 2).forEach(x => add('wa', `${esc(x)}. ${link('mau', 'Sửa mẫu')}`)); if (!D.public) add('wa', 'Chưa đặt tên miền nên liên kết trong thư chưa mở được');
    }
    kit.put(el, L.join('')); go.disabled = bad; $id('mkGoT').textContent = !bad && C && C.take ? `Gửi ${num(C.take)} email` : !bad && C && C.again ? 'Gửi lại' : 'Gửi'; const q = $id('mkN'); if (q) q.placeholder = C && C.ready ? num(C.ready) : 'Tất cả';
  }
  function form() {
    if (!$id('mkF')) return;
    $id('mkF').innerHTML = `<div class="mk-who"><div id="mkW"></div></div>
      <div class="mk-do">${fld('Mẫu thư', '<div class="mk-tpv" id="mkT"></div>')}<div class="mk-2">${fld('Tên lô', '<input class="ed-in" id="mkL" maxlength="60" autocomplete="off" placeholder="Không bắt buộc">', 'mkL')}${fld('Số lượng', '<input class="ed-in" id="mkN" inputmode="numeric" autocomplete="off" placeholder="Tất cả">', 'mkN')}</div><button type="button" class="btn btn-primary" id="mkGo" data-k="start" disabled>${ic('send', 16)}<span id="mkGoT">Gửi</span></button><ul id="mkHint" class="mk-wl" aria-live="polite"></ul></div>`;
    $id('mkL').value = O.lot; $id('mkN').value = O.qty; to(); pickT(); hint();
  }
  const pickT = () => { const x = tpl(); if ($id('mkT')) kit.put($id('mkT'), `${CP.combo({ id: 'tpl', t: 'Mẫu thư', i: 'file-text', plain: 1, items: (T || []).length ? T.map(t => [t.id, t.name]) : [[0, 'Chưa có mẫu']] }, tid)}${x ? MK.act('see', 'eye', 'Xem thư') : ''}`); };
  function to() {
    const w = $id('mkW'); if (!w) return; const m = O.src ? 'src' : 'text'; $id('mkL').closest('.ed-f').hidden = !!O.src; $id('mkF').querySelector('.mk-do .mk-2').classList.toggle('one', !!O.src);
    if (m === 'src') { w.innerHTML = `<div class="mk-src">${ic('users', 18)}<span><b class="ellip">${O.src.t}</b></span>${MK.act('nosrc', 'x', 'Bỏ danh sách này')}</div>`; return; }
      w.innerHTML = `<div class="mk-ta"><textarea id="mkX" spellcheck="false" aria-label="Danh sách email" placeholder="Dán email, mỗi dòng một địa chỉ&#10;Nguyễn An &lt;an@gmail.com&gt;&#10;binh@gmail.com"></textarea><div class="mk-if" id="mkFi">${ic('file-text', 18)}<b class="ellip" data-noi18n></b></div><footer>${MK.btn('file', 'upload', 'Chọn file')}<span class="cp-fill"></span>${MK.act('wipe', 'x', 'Xóa hết')}<input type="file" id="mkFl" accept=".csv,.txt,.xlsx" hidden></footer></div>`;
      const x = $id('mkX'), b = w.firstElementChild; x.value = O.text; $id('mkFl').onchange = e => { take(e.target.files[0]); e.target.value = ''; }; b.ondragover = e => { if (e.dataTransfer.types.includes('Files')) { e.preventDefault(); b.classList.add('on'); } }; b.ondragleave = () => b.classList.remove('on'); b.ondrop = e => { b.classList.remove('on'); if (e.dataTransfer.files.length) { e.preventDefault(); take(e.dataTransfer.files[0]); } }; fileUi();
  }
  const fileUi = () => { const x = $id('mkX'); if (!x) return; const f = O.file; x.hidden = !!f; $id('mkFi').classList.toggle('on', !!f); $id('mkFi').querySelector('b').textContent = f ? f.name : ''; x.closest('.mk-ta').querySelector('[data-k=wipe]').hidden = !f && !O.text; };
  const take = async f => { if (!f) return; try { O.file = { name: f.name, b64: await MK.b64(f) }; } catch (e) { CP.toast(e.message, true); return; } if (!O.lot) { O.lot = f.name.replace(/\.\w+$/, '').slice(0, 60); $id('mkL').value = O.lot; } fileUi(); later(); };
  const wipe = () => { O.file = null; O.text = ''; const x = $id('mkX'); if (x) x.value = ''; fileUi(); ask(); };
  MK.compose = (src, lots) => { const l = lots && MK.lots.filter(x => lots.includes(x.id)); O.src = l ? { t: `Lô <span data-noi18n>${esc(l.map(x => x.name).join(', '))}</span>, ${num(l.reduce((a, x) => a + x.total, 0))} email`, lots } : src || null; O.qty = ''; C = null; if (view === 'send' && !sub) { form(); ask(); $id('mkMain').scrollTop = 0; } else MK.go('send'); };
  const see = () => { const x = tpl(), m = CP.modal('mk-md', `${CP.mhdr(`<span data-noi18n>${esc(x.show)}</span>`)}<div class="mk-mb"><div class="mk-lt mk-se"></div></div>`); MK.frame(m.q('.mk-se'), x.html); };

  function prefs() {
    const s = { ...D.set, warmup: !!D.set.warmup }, h = () => `${s.hour_from}-${s.hour_to}`, own = (l, v, t) => l.some(x => String(x[0]) === String(v)) ? l : [...l, [v, t]].sort((a, b) => parseInt(a[0], 10) - parseInt(b[0], 10));
    const F = { hours: ['clock', 'Giờ gửi', () => own(HRS, h(), hh([s.hour_from, s.hour_to])), h, v => { [s.hour_from, s.hour_to] = v.split('-').map(Number); }], gm: ['mail', 'Số Gmail gửi cùng lúc', () => own(GN, s.max_gmails, `${s.max_gmails} Gmail`), () => s.max_gmails, v => { s.max_gmails = +v; }] }, LIM = { daily_max: [5, s.top], rate: [1, 60] };
    const box = k => CP.combo({ id: k, t: F[k][1], i: F[k][0], plain: 1, items: F[k][2]() }, F[k][3]()), row = k => `<div class="ps-r"><span>${F[k][1]}</span><div data-w="${k}">${box(k)}</div></div>`, inp = (k, t) => `<div class="ps-r"><label for="ps_${k}"><span>${t}</span><small id="ps_${k}_n"></small></label><div class="sfx"><input class="ed-in tnum" id="ps_${k}" data-n="${k}" type="text" inputmode="numeric" maxlength="3" autocomplete="off" value="${s[k]}"><span>thư</span></div></div>`;
    const m = MK.modal('Cài đặt gửi', `<h4>Mỗi Gmail</h4>${inp('daily_max', 'Gửi tối đa mỗi ngày')}${inp('rate', 'Gửi tối đa mỗi giờ')}<div class="ps-r"><div><span>Gmail mới tăng dần</span><small id="psR"></small></div><button type="button" class="switch" id="psW" role="switch" aria-label="Gmail mới tăng dần"></button></div><h4>Lịch gửi</h4>${row('hours')}${row('gm')}`, MK.foot('psO', 'check', 'Lưu', '<span class="mk-c" id="psS"></span>'), 'mk-ps'), b = m.q('#psO');
    const bad = k => !(s[k] >= LIM[k][0] && s[k] <= LIM[k][1]), note = (k, t, c) => { const n = m.q(`#ps_${k}_n`); n.textContent = t; n.className = c || ''; };
    const paint = () => {
      const day = s.rate * (s.hour_to - s.hour_from), one = Math.min(s.daily_max, day), N = D.gm.n, all = N.run + N.idle + N.rest + N.bench, g = s.max_gmails ? Math.min(s.max_gmails, all) : all, er = bad('daily_max') || bad('rate'), up = s.ramp.filter(x => x < s.daily_max);
      note('daily_max', bad('daily_max') ? `Từ ${LIM.daily_max[0]} đến ${LIM.daily_max[1]} thư` : '', 'bad'); note('rate', bad('rate') ? `Từ ${LIM.rate[0]} đến ${LIM.rate[1]} thư` : day < s.daily_max && !bad('daily_max') ? `${s.hour_to - s.hour_from} giờ chỉ gửi được ${num(day)} thư` : '', bad('rate') ? 'bad' : 'wa');
      const w = m.q('#psW'); w.classList.toggle('on', s.warmup); w.setAttribute('aria-checked', s.warmup); m.q('#psR').textContent = s.warmup && up.length && !er ? `Từng ngày: ${[...up, s.daily_max].join(', ')} thư` : '';
      kit.put(m.q('#psS'), er ? '' : all ? `${num(g)} Gmail, tối đa <b class="tnum">${num(g * one)}</b> thư mỗi ngày` : 'Chưa có Gmail nào gửi được'); b.disabled = er;
    }; paint();
    m.el.addEventListener('input', e => { const k = e.target.dataset.n; if (!k) return; const v = e.target.value.replace(/\D/g, ''); if (v !== e.target.value) e.target.value = v; s[k] = +v; paint(); });
    m.el.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.dataset.n && !b.disabled) b.click(); });
    m.el.addEventListener('click', e => { if (e.target.closest('#psW')) { s.warmup = !s.warmup; paint(); return; } const c = e.target.closest('[data-cb]'); if (!c) return; const k = c.dataset.cb; CP.comboPop(c, { items: F[k][2]() }, F[k][3](), v => { F[k][4](v); m.q(`[data-w=${k}]`).innerHTML = box(k); paint(); }); });
    b.onclick = () => MK.busy(b, async () => { const r = await CP.act(() => A('PUT', '/settings', { hour_from: s.hour_from, hour_to: s.hour_to, rate: s.rate, daily_max: s.daily_max, max_gmails: s.max_gmails, warmup: s.warmup }), 'Đã lưu'); if (!r) return; D.set = r.set; m.close(true); if (MK.on('gmail')) MK.senders(); else await load(); ask(); });
  }
  MK.prefs = async () => { if (!D) await load(); if (D) prefs(); };

  const back = t => `<header class="mk-hd"><button type="button" class="bkb" data-k="back" aria-label="Về danh sách đợt gửi">${ic('arrow-left', 18)}</button>${t}</header>`;
  MK.said = m => `<button type="button" class="mk-sy ${m.unread ? 'un' : ''}">${MK.st('reply', m.last_self ? 'Đã phản hồi lại' : 'Khách phản hồi', m.last_self ? 'mu' : 'vi')}<small class="ellip" data-noi18n>${esc(m.last_text)}</small></button>`;
  let R1 = null, by = [], rows = [], tot = 0, lf = 'sent', busy = false;
  const doing = r => r.phase === 'scheduled' ? `Bắt đầu lúc ${dt(r.start_at || r.opens_at)}` : r.opens_at ? `Gửi tiếp lúc ${dt(r.opens_at)}` : r.note ? esc(r.note) : r.status === 'paused' ? '' : r.phase !== 'running' ? '' : r.sending.length ? `Đang gửi tới <span data-noi18n>${r.sending.map(esc).join(', ')}</span>` : r.next_in ? `Thư kế tiếp sau ${num(r.next_in)} giây` : '';
  const lr = x => `<tr ${x.mail ? `class="clickable" data-mail="${x.mail}" tabindex="0"` : ''}><td class="mk-em"><div class="mk-pp">${gav(x.pic || '', 28, x.email)}<span data-noi18n><b>${esc(x.email).replace('@', '<wbr>@')}</b></span></div></td><td>${x.mail ? MK.said(x.said) : MK.st(...RS[x.status]) + (x.error_message ? `<small>${esc(x.error_message)}</small>` : '')}</td><td class="h mk-em">${x.sender ? `<div class="mk-pp">${gav('', 24, x.sender)}<span data-noi18n>${esc(x.sender)}</span></div>` : '—'}</td><td class="num tnum">${dt(x.sent_at)}</td></tr>`;
  const span = s => { s = Math.max(0, Math.round(s)); const h = Math.floor(s / 3600), m = Math.round(s % 3600 / 60); return s < 60 ? `${s} giây` : h >= 24 ? `${Math.floor(h / 24)} ngày ${h % 24} giờ` : h ? `${h} giờ ${m} phút` : `${m} phút`; };
  const gms = () => CP.modal('mk-md', `${CP.mhdr('Gmail gửi đợt này')}<div class="mk-mb"><ul class="mk-gu">${by.map(g => `<li><span class="${g.on ? 'bl' : 'mu'}">${ic(g.on ? 'loader-circle' : 'mail', 15)}</span><b data-noi18n>${esc(g.email)}</b><span class="tnum">${num(g.sent)} thư</span></li>`).join('')}</ul></div>`);
  function one() {
    const r = R1, m = $id('mkMain'); if (!r) { m.innerHTML = CP.skel(6); return; } const on = live(r);
    if (!$id('mkD')) m.innerHTML = `<div class="mk-on" id="mkD"><div id="mkH"></div><div id="mkE"></div><div id="mkS"></div><div class="mk-sc" id="lgL">${CP.skel(5)}</div></div>`;
    kit.put($id('mkH'), back(`<h3 data-noi18n>${esc(r.name)}</h3>${MK.act('name', 'pen-line', 'Đổi tên')}${MK.st(...ST[r.phase])}<span class="cp-fill"></span><div class="mk-ha">${r.status === 'running' ? MK.btn('pause', 'circle-pause', 'Tạm dừng') : r.status === 'paused' ? MK.btn('resume', 'play', 'Gửi tiếp', 'btn-primary') : ''}${on ? MK.btn('cancel', 'ban', 'Dừng hẳn', 'btn-ghost no') : MK.btn('copy', 'send', 'Gửi lại danh sách này')}</div>`));
    const end = r.finished_at || (on ? 0 : r.started_at), f = (k, l, n) => `<button type="button" role="tab" data-lf="${k}" class="${lf === k ? 'on' : ''}" aria-selected="${lf === k}">${l}<span class="tnum">${num(n)}</span></button>`;
    const c2 = (i, l, v) => `<div><dt>${l}</dt><dd>${v}</dd></div>`, hd = dt;
    kit.put($id('mkE'), `<dl class="mk-in">${c2('file-text', 'Mẫu thư', `<span data-noi18n>${esc(r.template)}</span>`)}${c2('clock', 'Thời gian', `<span class="tnum">${end && new Date(end * 1000).toDateString() === new Date(r.started_at * 1000).toDateString() ? dt(r.started_at).split(' ')[0] : dt(r.started_at)}${end ? ` đến ${hd(end)}` : r.eta_ts ? `, xong khoảng ${dt(r.eta_ts)}` : ''}</span>`)}${r.sent || r.failed ? c2('hourglass', 'Thời lượng', `<span class="tnum">${span((end || Date.now() / 1000) - r.started_at)}</span>`) : ''}${by.length ? c2('mail', 'Gmail gửi', by.length === 1 ? `<span data-noi18n>${esc(by[0].email)}</span>` : `<button type="button" class="cp-link" data-k="gm">${num(by.length)} Gmail</button>`) : ''}${r.by ? c2('user', 'Người gửi', kit.adm(r.by, 20, 1)) : ''}</dl>${doing(r) ? `<p class="mk-h ${r.note || r.opens_at ? 'wa' : ''}">${doing(r)}</p>` : ''}`);
    kit.put($id('mkS'), `<div class="mk-sg" role="tablist" aria-label="Kết quả">${f('sent', 'Đã gửi', r.sent)}${f('replied', 'Phản hồi', r.replied)}${f('pending', 'Đang chờ', r.pending)}${f('failed', 'Lỗi', r.failed)}${r.skipped ? f('skipped', 'Bỏ qua', r.skipped) : ''}</div>`);
    logs();
  }
  function logs() {
    const L = $id('lgL'); if (!L || L._w === undefined && !R1._got) return; if (!rows.length) { L.innerHTML = CP.empty('Không có email nào', ''); return; }
    if (!L.querySelector('tbody')) { L.innerHTML = '<table class="bz-tb"><thead><tr><th>Người nhận</th><th>Kết quả</th><th class="h">Gmail gửi</th><th class="num">Thời gian</th></tr></thead><tbody></tbody></table><i class="mk-e"></i>'; const io = new IntersectionObserver(x => { if (x[0].isIntersecting) get(true); }, { rootMargin: '400px' }); io.observe(L.querySelector('.mk-e')); }
    kit.patch(L.querySelector('tbody'), rows.map(lr).join(''));
  }
  async function get(more) {
    if (busy || (more && rows.length >= tot)) return; busy = true; const id = sub, f = lf;
    try { const d = await A('GET', `/runs/${id}?status=${f}&before=${more ? rows[rows.length - 1].id : 0}&size=${more ? 60 : Math.min(200, Math.max(60, rows.length))}`); if (id === sub && f === lf) { if (more) { const h = new Set(rows.map(x => x.id)); rows = rows.concat(d.rows.filter(x => !h.has(x.id))); } else rows = rows.length > d.rows.length && rows.length > 200 ? rows : d.rows; tot = d.total; by = d.by; R1 = Object.assign(d.run, { _got: 1 }); if (MK.on('send') && sub === id) one(); } }
    catch (e) { if (!e.net) { CP.fail(e); if (e.status === 404) open(0); } } busy = false; if (id === sub && f !== lf) get();
  }
  const act = async (id, a, msg) => { await CP.act(() => A('POST', `/runs/${id}/${a}`), msg); await load(); if (sub === id) get(); };
  const copy = r => MK.compose({ t: `${num(r.target)} người nhận của <span data-noi18n>${esc(r.name)}</span>`, pick: { run: r.id } });
  function rename(r) { const m = MK.modal('Đổi tên đợt gửi', fld('Tên đợt', `<input class="ed-in" id="mkNm" maxlength="80" autocomplete="off" value="${esc(r.name)}">`, 'mkNm'), MK.foot('mkNo', 'check', 'Lưu')), b = m.q('#mkNo'), i = m.q('#mkNm'); i.oninput = () => { b.disabled = !i.value.trim(); }; i.onkeydown = e => { if (e.key === 'Enter') b.click(); }; b.onclick = () => MK.busy(b, async () => { const x = await CP.act(() => A('PUT', '/runs/' + r.id, { name: i.value }), 'Đã lưu'); if (!x) return; m.close(true); await load(); if (sub === r.id) get(); }); }
  function open(x) { sub = x; C = null; R1 = x > 0 && D ? D.runs.find(r => r.id === x) || null : null; rows = []; tot = 0; by = []; lf = R1 && !R1.sent && live(R1) ? 'pending' : 'sent'; const m = $id('mkMain'); m.innerHTML = ''; m.scrollTop = 0; try { history.pushState(null, '', hash()); } catch (e) { } $id('mkTools').innerHTML = MK.V.send.tools(); MK.V.send.show(); }

  MK.V.send = {
    tools: () => sub ? '' : MK.btn('prefs', 'settings', 'Cài đặt gửi'),
    dirty: () => false,
    async show() { if (MK.pick) { tid = MK.pick; MK.pick = 0; } if (D && T) this.draw(); else $id('mkMain').innerHTML = CP.skel(6); const at = sub; await Promise.all([MK.templates().catch(CP.fail), loadLots().catch(() => { }), load()]); if (at !== sub || view !== 'send') return; if (sub) get(); else { this.draw(); pickT(); ask(); } },
    draw() { if (!D || !T || view !== 'send') return; if (sub) one(); else list(); },
    async click(e) {
      const q = s => e.target.closest(s), ml = q('[data-mail]'); if (ml) { MK.mail(+ml.dataset.mail, sub); return; }
      const g = q('[data-go]'), k = q('[data-k]'), cb = q('[data-cb]'), tr = q('[data-id]'), l = q('[data-lf]'), id = tr ? +tr.dataset.id : sub, r = id > 0 ? (sub ? R1 : D.runs.find(x => x.id === id)) : null;
      if (g) { if (g.dataset.go === 'mau') MK.pick = tid; MK.go(g.dataset.go); return; } if (l) { lf = l.dataset.lf; rows = []; $id('lgL').innerHTML = CP.skel(5); R1._got = 0; one(); get(); if (innerWidth <= 767) $id('lgL').scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
      if (cb) { if (T.length) CP.comboPop(cb, { items: T.map(t => [t.id, t.name]) }, tid, x => { tid = +x; MK.keepT(tid); pickT(); later(); }); return; }
      if (!k) { if (tr && id) open(id); return; } const a = k.dataset.k;
      if (a === 'more') MK.more(k, x => run(x, r, k)); else run(a, r, k);
    },
    input(e) { const t = e.target; if (t.id === 'mkX') { O.text = t.value; fileUi(); later(); } else if (t.id === 'mkL') O.lot = t.value; else if (t.id === 'mkN') { const v = t.value.replace(/\D/g, '').slice(0, 6); O.qty = v ? num(+v) : ''; t.value = O.qty; later(); } },
    key(e) { const t = e.target; if (t.id === 'mkX' && e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { const b = $id('mkGo'); if (!b.disabled) b.click(); return; } if (e.key !== 'Enter') return; if (t.id === 'mkN' || t.id === 'mkL') { const b = $id('mkGo'); if (!b.disabled) b.click(); } else if (t.matches('[data-mail]')) MK.mail(+t.dataset.mail, sub); else if (t.matches('[data-id]')) open(+t.dataset.id); },
  };
  const fire = (k, again) => MK.busy(k, async () => { const x = await CP.act(() => A('POST', '/runs', req(again)), 'Đã bắt đầu gửi'); if (!x) { ask(); return; } Object.assign(O, { text: '', file: null, lot: '', src: null, qty: '' }); C = null; await Promise.all([load(), loadLots().catch(() => { })]); if (!sub && view === 'send') { form(); ask(); } });
  function launch(k) {
    const c = C, mau = `<div class="mk-cf"><span>${ic('file-text', 16)}Mẫu thư</span><b data-noi18n>${esc(tpl().name)}</b></div>`; if (!c.again) { confirmBox({ title: `Gửi cho ${num(c.take)} email?`, body: `Mẫu thư ${tpl().name}`, ok: 'Gửi', onOk: () => fire(k) }); return; }
    const m = CP.modal('mk-md mk-ag', `${CP.mhdr('Có người đã từng nhận thư')}<div class="mk-mb">${mau}${c.ready ? `<div class="mk-cf"><span class="ok">${ic('user-plus', 16)}Người mới</span><b class="tnum">${num(c.ready)}</b></div>` : ''}<div class="mk-cf"><span class="wa">${ic('history', 16)}Đã từng nhận</span><b class="tnum">${num(c.again)}</b></div><p class="mk-h">${c.ready ? 'Bạn muốn gửi cho ai?' : 'Bạn có muốn tiếp tục gửi cho họ không?'}</p></div><div class="cp-mf"><button type="button" class="btn btn-ghost no" data-x>${ic('x', 16)}<span>Hủy</span></button><span class="cp-fill"></span><button type="button" class="btn ${c.ready ? 'btn-ghost' : 'btn-primary'}" data-go2="1">${ic('history', 16)}<span>${c.ready ? 'Gửi cả hai' : `Vẫn gửi ${num(c.again)} người`}</span></button>${c.ready ? `<button type="button" class="btn btn-primary" data-go2="">${ic('send', 16)}<span>Chỉ ${num(c.take)} người mới</span></button>` : ''}</div>`);
    m.el.addEventListener('click', e => { const b = e.target.closest('[data-go2]'); if (b) { m.close(true); fire(k, !!b.dataset.go2); } });
  }
  function run(a, r, k) {
    const id = r && r.id;
    if (a === 'see') see(); else if (a === 'prefs') { if (D) prefs(); } else if (a === 'file') $id('mkFl').click(); else if (a === 'wipe') wipe(); else if (a === 'nosrc') { O.src = null; C = null; to(); ask(); } else if (a === 'mails') MK.go('thu', { run: id }); else if (a === 'gm') gms(); else if (a === 'back') open(0); else if (a === 'copy') copy(r); else if (a === 'name') rename(r);
    else if (a === 'start') launch(k);
    else if (a === 'cancel') confirmBox({ title: 'Dừng hẳn đợt này?', body: 'Email chưa gửi trả về kho. Email đã gửi giữ nguyên kết quả.', ok: 'Dừng hẳn', danger: true, onOk: () => act(id, 'cancel', 'Đã dừng') });
    else if (a === 'pause' || a === 'resume') MK.busy(k, () => act(id, a, a === 'pause' ? 'Đã tạm dừng' : 'Đang gửi tiếp'));
  }

  let prevD = null;
  async function load() {
    clearTimeout(timer); if (!MK.on()) return; const run = () => D && D.runs.some(r => r.phase === 'running');
    try { const d = await A('GET', '/overview'); D = d; if (view === 'send' && !sub && T) list(); else if (view === 'send' && sub > 0 && R1 && live(R1)) get(); if (!sub && $id('mkHint') && !none() && !O.file && O.text.length < 60000 && prevD && [d.never, d.wait, d.gmails].join() !== [prevD.never, prevD.wait, prevD.gmails].join()) quick(); } catch (e) { if (!e.net && !D) CP.fail(e); }
    clearTimeout(timer); if (MK.on()) timer = setTimeout(load, document.hidden ? 20000 : run() ? 2500 : 10000); MK.tick && MK.tick(D, prevD); prevD = D;
  }
  MK.load = load; document.addEventListener('visibilitychange', () => { if (!document.hidden && MK.on()) load(); });

  function mount() {
    if ($id('adm-marketing')) return; const ref = $id('adm-biz') || $id('adm-tx'); if (!ref) return;
    ref.insertAdjacentHTML('afterend', `<div class="adm-sub" id="adm-marketing"><div class="card bz mk"><div class="card-hdr"><h2>Marketing</h2><div class="adm-tools" id="mkTools"></div></div><div class="utabs bz-t" id="mkTabs" role="tablist">${TABS.map(t => `<button type="button" role="tab" data-v="${t[0]}">${t[1]}</button>`).join('')}</div><div class="bz-m" id="mkMain"></div></div></div>`);
    const root = $id('adm-marketing'); $id('mkTabs').addEventListener('click', e => { const b = e.target.closest('[data-v]'); if (b) MK.go(b.dataset.v); });
    ['click', 'input', 'change', 'keydown'].forEach(ev => root.addEventListener(ev, e => { if (e.target.closest('#mkTabs')) return; const h = MK.V[view], f = h[{ keydown: 'key' }[ev] || ev]; f && f.call(h, e); }));
  }
  const hash = (v = view) => '#admin/marketing' + (v === 'send' ? sub ? '/' + sub : '' : '/' + v), from = () => { const x = (/^#admin\/marketing\/(\w+)/.exec(location.hash) || [])[1]; MK.th0 = +(/\/thu\/(\d+)/.exec(location.hash) || [])[1] || 0; if (TABS.some(t => t[0] === x && x !== 'send')) return x; sub = +x || 0; R1 = null; rows = []; return 'send'; };
  const paint = arg => {
    $id('mkTabs').querySelectorAll('button').forEach(b => { b.classList.toggle('on', b.dataset.v === view); b.setAttribute('aria-selected', b.dataset.v === view); });
    const m = $id('mkMain'), h = MK.V[view]; m.dataset.v = view; m.innerHTML = ''; m.scrollTop = 0; m._kh = null; $id('mkTools').innerHTML = h.tools(); h.show(arg); if (view !== 'send') load();
  };
  MK.mails = n => { const b = document.querySelector('#mkTabs [data-v=thu]'); if (b) kit.put(b, `<span>Hộp thư</span>${n ? `<b class="tnum mk-tn">${num(n)}</b>` : ''}`); };
  MK.openRun = id => { const run = () => { view = 'send'; try { history.pushState(null, '', '#admin/marketing/' + id); } catch (e) { } from(); paint(); }, h = MK.V[view]; if (view !== 'send' && h.dirty && h.dirty()) CP.askDrop(run); else run(); };
  MK.mail = (id, run) => MK.go('thu', { th: id, run });
  MK.go = (v, arg) => {
    mount(); if (!$id('mkMain')) return;
    const run = () => { const same = v === view && !sub; view = v; sub = 0; R1 = null; try { history[same ? 'replaceState' : 'pushState'](null, '', hash(v)); } catch (e) { } paint(arg); }, h = MK.V[view];
    if (v !== view && h.dirty && h.dirty()) CP.askDrop(run); else run();
  };
  addEventListener('popstate', () => { if (!MK.on() || !/^#admin\/marketing/.test(location.hash)) return; const o = view + sub, v = from(); if (v + (v === 'send' ? sub : 0) !== o) { view = v; paint(); } else if (v === 'thu') MK.V.thu.nav(); });
  const prev = window.admShow;
  window.admShow = admShow = async function (s) {
    mount(); const m0 = $id('mkMain'), h0 = location.hash, same = s === 'marketing' && m0.childElementCount > 0 && m0.dataset.v === view && (h0 === hash(view) || view === 'thu' && h0.startsWith(hash('thu') + '/'));
    if (same) { await prev.apply(this, arguments); if (location.hash !== h0) try { history.replaceState(null, '', h0); } catch (e) { } load(); const q = MK.V[view].soft; if (q) q(); try { renderAdmTabs(); } catch (e) { } return; }
    const v = /^#admin\/marketing/.test(h0) ? from() : 'send'; await prev.apply(this, arguments);
    if (s !== 'marketing') { clearTimeout(timer); return; }
    view = v; paint(); setTimeout(() => { if (MK.on()) try { history.replaceState(null, '', hash(view) + (view === 'thu' && MB.sel ? '/' + MB.sel : '')); } catch (e) { } }, 0); try { renderAdmTabs(); } catch (e) { }
  };
})();
