'use strict';
(function () {
  if (!ADM.some(x => x[0] === 'marketing')) { const i = ADM.findIndex(x => x[0] === 'users'); ADM.splice(i < 0 ? ADM.length : i + 1, 0, ['marketing', 'Marketing', 'megaphone']); }
  const CP = window.CP, esc = CP.esc, ic = CP.ic, num = CP.num, MK = window.MK = { V: {}, lots: [] };
  const A = MK.A = (m, u, b) => CP.api(m, '/api/admin/marketing' + u, b), $id = i => document.getElementById(i), p2 = n => String(n).padStart(2, '0');
  const TABS = [['send', 'Đợt gửi'], ['thu', 'Hộp thư'], ['kho', 'Kho email'], ['mau', 'Mẫu thư'], ['gmail', 'Gmail']];
  const dt = MK.dt = t => { if (!t) return '—'; const d = new Date(t * 1000), n = new Date(), h = `${p2(d.getHours())}:${p2(d.getMinutes())}`; return d.toDateString() === n.toDateString() ? h + ' hôm nay' : `${h} ${p2(d.getDate())}/${p2(d.getMonth() + 1)}`; };
  MK.btn = (k, i, t, cls) => `<button type="button" class="btn ${cls || 'btn-ghost'}" data-k="${k}">${ic(i, 16)}<span>${t}</span></button>`;
  MK.act = (k, i, t, cls) => `<button type="button" class="cp-act ${cls || ''}" data-k="${k}" aria-label="${t}" data-tip="${t}">${ic(i, 16)}</button>`;
  MK.acts = l => { l = l.filter(Boolean); return l.length ? l.map(x => MK.act(...x)).join('') + MK.act('more', 'ellipsis-vertical', 'Thao tác', 'mk-mo') : ''; };
  MK.more = (b, run) => CP.menuPop(b, [...b.parentElement.querySelectorAll('[data-k]:not(.mk-mo)')].map(x => ({ a: x.dataset.k, t: x.getAttribute('aria-label'), danger: x.dataset.k === 'rm' })), run);
  MK.foot = (id, i, t, left) => `<div class="cp-mf">${left || ''}<span class="cp-fill"></span><button type="button" class="btn btn-ghost no" data-x>${ic('x', 16)}<span>Hủy</span></button><button type="button" class="btn btn-primary" id="${id}">${ic(i, 16)}<span>${t}</span></button></div>`;
  MK.modal = (title, bodyHtml, foot, cls) => CP.modal('mk-md ' + (cls || ''), `${CP.mhdr(title)}<div class="mk-mb">${bodyHtml}</div>${foot}`);
  MK.busy = async (b, fn) => { if (b.disabled) return null; b.disabled = true; try { return await fn(); } finally { if (b.isConnected) b.disabled = false; } };
  Object.entries({ 'loader-circle': '<path d="M21 12a9 9 0 1 1-6.219-8.56"/>', 'align-left': '<path d="M21 6H3"/><path d="M15 12H3"/><path d="M17 18H3"/>', 'align-center': '<path d="M21 6H3"/><path d="M17 12H7"/><path d="M19 18H5"/>', heading: '<path d="M6 12h12"/><path d="M6 20V4"/><path d="M18 20V4"/>', type: '<path d="M4 7V4h16v3"/><path d="M9 20h6"/><path d="M12 4v16"/>', minus: '<path d="M5 12h14"/>' }).forEach(([k, v]) => { if (!P[k]) P[k] = v; });
  MK.st = (i, t, c) => `<span class="mk-st ${c}">${ic(i, 15)}<span>${t}</span></span>`;
  MK.b64 = f => new Promise((ok, no) => { if (f.size > 15 * 1048576) { no(new Error('File lớn hơn 15 MB')); return; } const r = new FileReader(); r.onload = () => ok(String(r.result).split(',')[1] || ''); r.onerror = () => no(new Error('Không đọc được file')); r.readAsDataURL(f); });
  MK.down = u => { const a = document.createElement('a'); a.href = '/api/admin/marketing' + u; a.download = ''; document.body.appendChild(a); a.click(); a.remove(); };
  let view = 'send', sub = 0, timer = 0, D = null, T = null, G = null, tid = 0, C = null, seq = 0;
  const O = MK.O = { name: '', qty: '', times: [0], lots: [], senders: [], when: 'now', at: '', hours: '8-21', rate: 40, gap: 7, same: 1, more: 0 };
  try { const x = JSON.parse(localStorage.getItem('mk_send') || '{}'); ['hours', 'rate', 'gap', 'same'].forEach(k => { if (k in x) O[k] = x[k]; }); } catch (e) { }
  MK.on = v => window.S && S.tab === 'admin' && S.adm === 'marketing' && (!v || view === v);

  MK.frame = (box, html) => {
    if (!box || box._f === html) return; box._f = html; let f = box.querySelector('iframe'); if (!f) { box.innerHTML = '<iframe sandbox="allow-same-origin" aria-label="Xem trước thư" scrolling="no"></iframe>'; f = box.firstChild; }
    f.onload = () => { try { f.style.height = Math.max(120, f.contentDocument.body.scrollHeight) + 'px'; } catch (e) { } }; f.srcdoc = html || '';
  };
  MK.templates = async force => { if (!T || force) { const d = await A('GET', '/templates'); T = d.items; MK.icons = d.icons; MK.contacts = d.contacts; } if (!T.some(x => x.id === tid)) tid = T.length ? T[0].id : 0; return T; };
  MK.setTemplates = l => { T = l; };

  const ST = { completed: ['circle-check', 'Đã xong', 'ok'], cancelled: ['ban', 'Đã dừng', 'mu'], running: ['loader-circle', 'Đang gửi', 'bl'], waiting: ['hourglass', 'Đang chờ', 'wa'], scheduled: ['clock', 'Hẹn giờ', 'vi'], paused: ['circle-pause', 'Tạm dừng', 'wa'] };
  const RS = { pending: ['hourglass', 'Đang chờ gửi', 'mu'], sending: ['loader-circle', 'Đang gửi', 'bl'], retry: ['refresh-cw', 'Chờ gửi lại', 'wa'], sent: ['circle-check', 'Đã gửi', 'ok'], failed: ['circle-x', 'Lỗi', 'bad'], skipped: ['ban', 'Không gửi', 'mu'] };
  const GR = [[0, 'Chưa gửi'], [1, 'Đã gửi 1 lần'], [2, 'Đã gửi 2 lần'], [3, 'Từ 3 lần']], tpl = () => (T || []).find(x => x.id === tid);
  const live = r => r.status === 'running' || r.status === 'paused', lotOf = r => (r.lots || []).filter(Boolean).join(', '), grp = r => (r.times || []).map(x => GR[x][1]).join(', '), hh = h => h[0] === 0 && h[1] === 24 ? 'Cả ngày đêm' : `${h[0]}h đến ${h[1]}h`;
  const HRS = [['8-21', '8h đến 21h'], ['8-12', '8h đến 12h'], ['13-18', '13h đến 18h'], ['18-22', '18h đến 22h'], ['0-24', 'Cả ngày đêm']], RT = [[20, '20 thư mỗi giờ'], [40, '40 thư mỗi giờ'], [60, '60 thư mỗi giờ']];
  const CB = {
    tpl: () => ({ id: 'tpl', t: 'Mẫu thư', i: 'file-text', plain: 1, items: (T || []).map(t => [t.id, t.name]) }),
    when: () => ({ id: 'when', t: 'Bắt đầu', i: 'calendar', plain: 1, items: [['now', 'Gửi ngay'], ['at', 'Hẹn giờ']] }),
    hours: v => ({ id: 'hours', t: 'Giờ gửi', i: 'clock', plain: 1, items: HRS.some(x => x[0] === v) ? HRS : [[v, hh(v.split('-').map(Number))], ...HRS] }),
    rate: v => ({ id: 'rate', t: 'Tốc độ mỗi Gmail', i: 'zap', plain: 1, items: RT.some(x => x[0] === v) ? RT : [[v, `${v} thư mỗi giờ`], ...RT] }),
    gap: () => ({ id: 'gap', t: 'Cách lần gửi trước', i: 'history', plain: 1, items: [[3, 'Ít nhất 3 ngày'], [7, 'Ít nhất 7 ngày'], [14, 'Ít nhất 14 ngày'], [30, 'Ít nhất 30 ngày'], [0, 'Không cần nghỉ']] }),
  };
  const fld = (l, h, a) => `<div class="ed-f"><label${a ? ` for="${a}"` : ''}>${l}</label>${h}</div>`, cbo = (k, v) => fld(CB[k](v).t, CP.combo(CB[k](v), v));
  const mTxt = (a, items, all, unit) => a.length > 1 ? `${num(a.length)} ${unit}` : a.length ? (items.find(x => x[0] === a[0]) || [0, `1 ${unit}`])[1] : all;
  const MU = { lots: ['Lô email', 'tag', 'Mọi lô', 'lô', () => MK.lots.map(l => [l.id, l.name, num(l.total)])], senders: ['Gmail dùng để gửi', 'mail', 'Tự chia Gmail rảnh', 'Gmail', () => (G || []).map(g => [g.id, g.email || g.label, g.run ? 'Đang gửi' : g.status === 'active' && g.left_today ? 'Rảnh' : ''])] };
  const multi = (k, v) => { const m = MU[k], t = mTxt(v, m[4](), m[2], m[3]); return fld(m[0], `<div ${v.length === 1 ? 'data-noi18n' : ''}>${CP.combo({ id: k, t: m[0], i: m[1], plain: 1, items: [[0, t]] }, 0)}</div>`); };
  function multiPop(at, k, cur, on) {
    const m = MU[k], L = m[4](), el = CP.pop(at, `${L.length > 7 ? `<div class="cbq">${ic('search', 14)}<input type="text" placeholder="Tìm" aria-label="Tìm trong danh sách" autocomplete="off"></div>` : ''}<div class="mk-chn mk-lots"><label><span>${m[2]}</span><input type="checkbox" class="cb" data-l="0" ${cur.length ? '' : 'checked'}></label>${L.map(l => `<label><span class="ellip" data-noi18n>${esc(l[1])}</span><small class="tnum">${l[2]}</small><input type="checkbox" class="cb" data-l="${l[0]}" ${cur.includes(l[0]) ? 'checked' : ''}></label>`).join('')}</div>`, 'cp-menu-pop cbx'); if (!el) return;
    el.addEventListener('change', e => { const l = +e.target.dataset.l; cur = l ? e.target.checked ? [...cur, l] : cur.filter(x => x !== l) : []; el.querySelectorAll('[data-l]').forEach(b => { b.checked = +b.dataset.l ? cur.includes(+b.dataset.l) : !cur.length; }); const v = at.querySelector('.v'); v.textContent = mTxt(cur, L, m[2], m[3]); v.closest('div').toggleAttribute('data-noi18n', cur.length === 1); on(cur); });
    const q = el.querySelector('.cbq input'); if (q) q.oninput = () => { const w = CP.words(q.value); el.querySelectorAll('label').forEach(b => { b.hidden = !CP.hit(CP.norm(b.textContent), w); }); };
  }
  const loadLots = async () => { const d = await A('GET', '/lots'); MK.lots = d.lots; O.lots = O.lots.filter(i => d.lots.some(l => l.id === i)); }, loadG = async () => { G = (await A('GET', '/senders')).items.filter(g => g.status !== 'stored'); };

  const fin = r => r.finished_at ? dt(r.finished_at) : r.eta_ts ? dt(r.eta_ts) : '—';
  const say = r => r.phase === 'scheduled' ? `Tự gửi lúc ${dt(r.start_at || r.opens_at)}` : r.status === 'paused' ? r.note ? esc(r.note.split('.')[0]) : 'Email chưa gửi đã trả về kho' : r.opens_at ? `Ngoài giờ gửi, ${dt(r.opens_at)} gửi tiếp` : r.note ? esc(r.note.split(/[.:]/)[0]) : `${num(r.gmails)} Gmail đang gửi${r.eta_ts ? `, xong khoảng ${dt(r.eta_ts)}` : ''}`;
  const said = r => r.replied ? `<button type="button" class="cp-link mk-rp tnum" data-k="mails">${ic('reply', 14)}<span>${num(r.replied)} phản hồi</span></button>` : '';
  const card = r => `<article class="mk-cd clickable" data-id="${r.id}" tabindex="0"><header><b class="ellip" data-noi18n>${esc(r.name)}</b>${MK.st(...ST[r.phase])}</header><div class="mk-cn"><b class="tnum">${num(r.sent)}</b><span class="mu tnum">trên ${num(r.target)} email</span>${r.failed ? `<span class="bad tnum">${num(r.failed)} lỗi</span>` : ''}${said(r)}</div><p class="${(r.note || r.opens_at) && r.phase !== 'scheduled' ? 'wa' : ''}">${say(r)}</p><footer>${r.status === 'paused' ? MK.btn('resume', 'play', 'Gửi tiếp') : MK.btn('pause', 'circle-pause', 'Tạm dừng')}</footer></article>`;
  const row = r => `<tr class="clickable" data-id="${r.id}" tabindex="0"><td class="mk-nm"><span data-noi18n>${esc(r.name)}</span>${r.status === 'cancelled' ? '<small>Đã dừng giữa chừng</small>' : r.template !== r.name ? `<small data-noi18n>${esc(r.template)}</small>` : ''}</td><td class="num tnum">${num(r.sent)}<span class="mu"> / ${num(r.target)}</span></td><td class="num tnum">${r.replied ? `<button type="button" class="cp-link tnum" data-k="mails" aria-label="Xem ${num(r.replied)} phản hồi">${num(r.replied)}</button>` : '<span class="mu">0</span>'}</td><td class="num tnum ${r.failed ? 'bad' : 'mu'}">${num(r.failed)}</td><td class="num tnum">${dt(r.finished_at)}</td><td class="mk-ac">${MK.act('copy', 'copy', 'Gửi đợt giống vậy')}</td></tr>`;
  const GS = { run: ['loader-circle', 'bl'], idle: ['circle-check', 'ok'], rest: ['hourglass', 'wa'], err: ['circle-x', 'bad'], off: ['circle-pause', 'mu'] };
  const gsay = g => g.st === 'run' ? `Đang gửi <span data-noi18n>${esc(g.run)}</span>` : { idle: 'Đang rảnh', rest: 'Hết lượt hôm nay', err: 'Chưa nối được', off: 'Tạm dừng' }[g.st];
  const gm = g => `<li><span class="${GS[g.st][1]}">${ic(GS[g.st][0], 16)}</span><div><b class="ellip" data-noi18n>${esc(g.email)}</b><small class="ellip">${gsay(g)}</small></div><span class="tnum mu" data-tip="Đã gửi trên hạn mức hôm nay">${num(g.sent)}/${num(g.cap)}</span></li>`;
  function patch(box, L) {
    const old = new Map([...box.children].map(n => [n._k, n])); let at = box.firstElementChild;
    for (const [k, h] of L) { let n = old.get(k); old.delete(k); if (!n || n._h !== h) { const t = document.createElement('template'); t.innerHTML = h; const x = t.content.firstElementChild; x._k = k; x._h = h; if (n) { if (n === at) at = n.nextElementSibling; n.replaceWith(x); if (x.nextElementSibling !== at) box.insertBefore(x, at); continue; } n = x; } if (n === at) at = at.nextElementSibling; else box.insertBefore(n, at); }
    old.forEach(n => n.remove());
  }
  function list() {
    const R = D.runs, rk = r => r.status === 'paused' ? 2 : r.phase === 'scheduled' ? 1 : 0, on = R.filter(live).sort((a, b) => rk(a) - rk(b) || b.id - a.id), off = R.filter(r => !live(r)), g = D.gm; if (!$id('mkF')) { $id('mkMain').innerHTML = `<div class="mk-hm"><div class="mk-hl"><section class="bz-c mk-sd" id="mkF"></section><section id="mkO"></section><section id="mkR"></section></div><aside class="mk-gl" id="mkG"></aside></div>`; form(); }
    const o = $id('mkO'); if (!on.length) o.innerHTML = ''; else { if (!o.firstChild) o.innerHTML = '<h3>Đang chạy</h3><div class="mk-cs"></div>'; patch(o.lastElementChild, on.map(r => [r.id, card(r)])); }
    const w = $id('mkR'); if (!off.length) w.innerHTML = ''; else { if (!w.querySelector('tbody')) w.innerHTML = '<h3>Đã xong</h3><div class="bz-tw"><table class="bz-tb"><thead><tr><th>Đợt gửi</th><th class="num">Đã gửi</th><th class="num">Phản hồi</th><th class="num">Lỗi</th><th class="num">Xong lúc</th><th></th></tr></thead><tbody></tbody></table></div>'; kit.patch(w.querySelector('tbody'), off.map(row).join('')); }
    const all = Object.values(g.n).reduce((x, y) => x + y, 0), bad = g.n.err + g.n.off, t = [g.n.run && `${num(g.n.run)} đang gửi`, `${num(g.n.idle)} rảnh`, g.n.rest && `${num(g.n.rest)} hết lượt`, bad && `${num(bad)} không dùng được`].filter(Boolean).join(', ');
    kit.put($id('mkG'), `<header><h3>Gmail gửi thư</h3>${all ? '<button type="button" class="bz-more" data-go="gmail">Quản lý</button>' : ''}</header>` + (all ? `<p class="mk-h">${t}. Hôm nay còn gửi được ${num(D.today)} thư.</p><ul>${g.rows.map(gm).join('')}</ul>${all > g.rows.length ? `<button type="button" class="cp-link" data-go="gmail">Xem cả ${num(all)} Gmail</button>` : ''}` : `<p class="mk-h">Chưa có Gmail nào. Thêm Gmail có mật khẩu ứng dụng là gửi được ngay.</p><button type="button" class="btn btn-ghost" data-go="gmail">${ic('plus', 16)}<span>Thêm Gmail</span></button>`));
  }

  const nq = () => parseInt(String(O.qty).replace(/\D/g, ''), 10) || 0, again = () => O.times.some(x => x > 0), auto = () => O.lots.length ? O.lots.map(i => (MK.lots.find(l => l.id === i) || {}).name).join(', ') : (tpl() || {}).name || '';
  const req = () => { const [a, b] = O.hours.split('-').map(Number); return { name: O.name, count: nq(), template_id: tid, times: O.times, lots: O.lots, senders: O.senders, start_at: O.when === 'at' && O.at ? Math.floor(new Date(O.at).getTime() / 1000) : 0, hour_from: a, hour_to: b, rate: O.rate, gap_days: O.gap, skip_same: !!O.same }; };
  const ask = async () => { const n = ++seq; if (!$id('mkHint')) return; try { const d = await A('POST', '/runs/check', req()); if (n === seq) { C = d; const q = $id('mkN'); if (O.all && q && document.activeElement !== q) { O.qty = d.ready ? num(d.ready) : ''; q.value = O.qty; if (nq() !== d.take) return ask(); } hint(); } } catch (e) { if (n === seq && !e.net) { C = null; hint(e.message); } } }, later = CP.debounce(ask, 180);
  function hint(err) {
    const el = $id('mkHint'), go = $id('mkGo'); if (!el || !D) return; const n = nq(), link = (v, t) => `<button type="button" class="cp-link" data-go="${v}">${t}</button>`, L = [], add = (k, t) => L.push(`<li class="${k}">${ic({ ok: 'circle-check', wa: 'circle-alert', bad: 'circle-x', mu: 'info' }[k], 15)}<span>${t}</span></li>`); let bad = false; const no = t => { bad = true; add('bad', t); };
    if (err) no(esc(err)); else if (!C) { go.disabled = true; return; }
    else {
      if (!O.times.length) no('Chọn ít nhất một nhóm nhận thư.');
      else if (!C.ready) no(C.group ? 'Không còn ai sau khi lọc trùng.' : !D.total ? `Kho chưa có email. ${link('kho', 'Nhập email')}` : O.lots.length ? 'Lô này đã gửi hết hoặc đang nằm trong đợt khác.' : 'Mọi email đã gửi hết hoặc đang nằm trong đợt khác.');
      if (!tpl()) no(`Chưa có mẫu thư. ${link('mau', 'Soạn mẫu')}`);
      if (!C.accounts) no(`Chưa có tài khoản Gmail để gửi. ${link('gmail', 'Thêm Gmail')}`); else if (!C.gmails && O.when === 'now') no(`Không có Gmail nào gửi được lúc này. ${link('gmail', 'Xem tài khoản')}`);
      if (O.when === 'at' && !(O.at && new Date(O.at) > new Date())) no('Chọn giờ hẹn ở tương lai.');
      if (!bad) {
        const who = O.when === 'at' ? 'Tới giờ thì Gmail nào rảnh sẽ gửi' : C.idle ? `${num(Math.min(C.idle, C.take || C.idle))} Gmail đang rảnh sẽ gửi` : 'Các Gmail đang bận, hệ thống tự chia lại cho đợt này';
        add(n ? 'ok' : 'mu', n ? `${who}, xong khoảng ${dt(C.ts)}. Mỗi người chỉ nhận một thư.` : `Còn ${num(C.ready)} email gửi được. Nhập số lượng muốn gửi.`);
        if (n > C.ready) add('mu', `Chỉ còn ${num(C.ready)} email gửi được, sẽ gửi hết số đó.`); if (C.recent + C.same) add('mu', `Bỏ qua ${num(C.recent + C.same)} người mới nhận gần đây hoặc đã nhận mẫu này.`);
      }
      C.warn.forEach(x => add('wa', `${esc(x)}. ${link('mau', 'Sửa mẫu')}`)); if (!D.public) add('wa', 'Web đang chạy trên máy này nên người nhận chưa mở được liên kết trong thư.');
    }
    kit.put(el, L.join('')); go.disabled = bad || !n; $id('mkGoT').textContent = O.when === 'at' ? 'Hẹn giờ gửi' : 'Gửi';
  }
  function form() {
    const x = tpl(); kit.put($id('mkF'), `<div class="mk-q">${multi('lots', O.lots)}${fld('Mẫu thư', `<div class="mk-tpv">${CP.combo(CB.tpl(), tid)}${x ? MK.act('see', 'eye', 'Xem thư') : ''}</div>`)}${fld('Số lượng', `<div class="ed-sfx"><input id="mkN" inputmode="numeric" autocomplete="off" placeholder="500" value="${esc(O.qty)}"><button type="button" class="cp-link" data-k="all">Tất cả</button></div>`, 'mkN')}<button type="button" class="btn btn-primary" id="mkGo" data-k="start" disabled>${ic('send', 16)}<span id="mkGoT">Gửi</span></button></div>
    <ul id="mkHint" class="mk-wl" aria-live="polite"></ul>
    ${O.more ? `<div class="mk-op"><div class="mk-3c">${fld('Tên đợt', `<input class="ed-in" id="mkNm" maxlength="80" autocomplete="off" placeholder="${esc(auto() || 'Không bắt buộc')}" value="${esc(O.name)}">`, 'mkNm')}${cbo('when', O.when)}${O.when === 'at' ? fld('Lúc', kit.dtp('mkAt', O.at)) : ''}${multi('senders', O.senders)}${cbo('hours', O.hours)}${cbo('rate', O.rate)}${again() ? cbo('gap', O.gap) : ''}</div>${fld('Nhóm nhận', `<div class="mk-ck">${GR.map(g => `<label data-tap-ok><input type="checkbox" class="cb" data-gr="${g[0]}" ${O.times.includes(g[0]) ? 'checked' : ''}>${g[1]}</label>`).join('')}</div>`)}<div class="mk-ck">${again() ? `<label data-tap-ok><input type="checkbox" class="cb" id="mkSame" ${O.same ? 'checked' : ''}>Bỏ qua người đã nhận mẫu này</label>` : ''}<label data-tap-ok data-tip="Gmail mới gửi 50 thư ngày đầu rồi tăng dần tới hạn mức"><input type="checkbox" class="cb" id="mkWarm" ${D.warmup ? 'checked' : ''}>Tăng dần số thư mỗi ngày</label></div></div>` : ''}
    <button type="button" class="mk-mb0" data-k="more" aria-expanded="${!!O.more}">${ic(O.more ? 'chevron-up' : 'chevron-down', 16)}<span>${O.more ? 'Thu gọn' : 'Hẹn giờ, chọn Gmail và tùy chọn khác'}</span></button>`); hint();
  }
  const redo = () => { try { localStorage.setItem('mk_send', JSON.stringify({ hours: O.hours, rate: O.rate, gap: O.gap, same: O.same })); } catch (e) { } form(); later(); };
  const see = () => { const x = tpl(), m = CP.modal('mk-md', `${CP.mhdr(`<span data-noi18n>${esc(x.subject)}</span>`)}<div class="mk-mb"><div class="mk-lt mk-se"></div></div>`); MK.frame(m.q('.mk-se'), x.html); };
  const back = t => `<header class="mk-hd"><button type="button" class="sp-ib" data-k="back" aria-label="Về danh sách đợt gửi">${ic('arrow-left', 18)}</button>${t}</header>`;

  MK.said = m => `<button type="button" class="mk-sy ${m.unread ? 'un' : ''}">${MK.st('reply', m.last_self ? 'Đã phản hồi lại' : 'Khách phản hồi', m.last_self ? 'mu' : 'vi')}<small class="ellip" data-noi18n>${esc(m.last_text)}</small></button>`;
  let R1 = null, by = [], rows = [], tot = 0, lf = 'sent', busy = false;
  const doing = r => r.phase === 'scheduled' ? `Tự bắt đầu lúc ${dt(r.start_at || r.opens_at)}.` : r.opens_at ? `Ngoài giờ gửi, ${dt(r.opens_at)} tự gửi tiếp.` : r.note ? esc(r.note) : r.status === 'paused' ? 'Email chưa gửi đã trả về kho.' : r.phase !== 'running' ? '' : r.sending.length ? `Đang gửi tới <span data-noi18n>${r.sending.map(esc).join(', ')}</span>` : r.next_in ? `Thư kế tiếp sau ${num(r.next_in)} giây.` : 'Đang chuẩn bị thư kế tiếp.';
  const lr = x => { const s = RS[x.status]; if (x.mail) return `<tr class="clickable" data-mail="${x.mail}" tabindex="0"><td class="mk-em" data-noi18n>${esc(x.email)}</td><td>${MK.said(x.said)}</td><td class="h mk-em" data-noi18n>${esc(x.sender) || '—'}</td><td class="num tnum">${dt(x.sent_at)}</td></tr>`; return `<tr><td class="mk-em" data-noi18n>${esc(x.email)}</td><td>${MK.st(...s)}${x.error_message ? `<small>${esc(x.error_message)}</small>` : ''}</td><td class="h mk-em" data-noi18n>${esc(x.sender) || '—'}</td><td class="num tnum">${dt(x.sent_at)}</td></tr>`; };
  function one() {
    const r = R1, m = $id('mkMain'); if (!r) { m.innerHTML = CP.skel(6); return; } const on = live(r), begun = r.sent + r.failed > 0, s = r.set, hrs = r.hours.join('-');
    if (!$id('mkD')) m.innerHTML = `<div id="mkH"></div><div class="mk-dt" id="mkD"><section class="mk-dm"><div id="mkS"></div><div id="lgL">${CP.skel(5)}</div></section><aside class="mk-ds"><div id="mkE"></div><div id="mkB"></div></aside></div>`;
    kit.put($id('mkH'), back(`<h3 data-noi18n>${esc(r.name)}</h3>${MK.st(...ST[r.phase])}<span class="cp-fill"></span><div class="mk-ha">${r.status === 'running' ? MK.btn('pause', 'circle-pause', 'Tạm dừng') : r.status === 'paused' ? MK.btn('resume', 'play', 'Gửi tiếp', 'btn-primary') : ''}${on ? MK.btn('cancel', 'ban', 'Dừng hẳn', 'btn-ghost no') : MK.btn('copy', 'copy', 'Gửi đợt giống vậy')}</div>`));
    const c = (l, v, k) => `<div><small>${l}</small><b class="tnum ${k || ''}">${v}</b></div>`, f = (k, l, n, cls) => `<button type="button" data-lf="${k}" class="${lf === k ? 'on' : ''}" aria-pressed="${lf === k}"><small>${l}</small><b class="tnum ${n ? cls || '' : 'mu'}">${num(n)}</b></button>`;
    kit.put($id('mkS'), `<div class="mk-nb">${f('sent', 'Đã gửi', r.sent, 'ok')}${f('replied', 'Phản hồi', r.replied, 'bl')}${f('pending', 'Đang chờ', r.pending)}${f('failed', 'Lỗi', r.failed, 'bad')}${r.skipped ? f('skipped', 'Không gửi', r.skipped) : ''}${c('Bắt đầu', dt(r.started_at), 't')}${c(r.finished_at ? 'Kết thúc' : 'Dự kiến xong', fin(r), 't')}</div>${doing(r) ? `<p class="mk-h ${r.note || r.opens_at ? 'wa' : ''}">${doing(r)}</p>` : ''}`);
    kit.put($id('mkB'), by.length ? `<h4>Gmail gửi đợt này</h4><ul class="mk-gu">${by.map(g => `<li><span class="${g.on ? 'bl' : 'mu'}">${ic(g.on ? 'loader-circle' : 'mail', 15)}</span><b class="ellip" data-noi18n>${esc(g.email)}</b><span class="tnum">${num(g.sent)} thư</span></li>`).join('')}</ul>` : '');
    if (!$id('mkE').contains(document.activeElement)) kit.put($id('mkE'), `<h4>Cài đặt đợt này</h4>${fld('Tên đợt', `<input class="ed-in" id="mkNm" maxlength="80" autocomplete="off" value="${esc(r.name)}">`, 'mkNm')}
      ${on ? `${begun ? '' : cbo('tpl', s.template_id)}${r.phase === 'scheduled' ? fld('Bắt đầu lúc', kit.dtp('mkAt', iso(r.started_at))) : ''}${cbo('hours', hrs)}${cbo('rate', r.rate)}${multi('senders', s.senders)}` : ''}
      <dl class="mk-dl">${begun || !on ? `<dt>Mẫu thư</dt><dd data-noi18n>${esc(r.template)}</dd>` : ''}${lotOf(r) ? `<dt>Lô email</dt><dd data-noi18n>${esc(lotOf(r))}</dd>` : ''}<dt>Nhóm nhận</dt><dd>${grp(r)}</dd>${on ? '' : `<dt>Giờ gửi</dt><dd>${hh(r.hours)}</dd><dt>Tốc độ mỗi Gmail</dt><dd>${num(r.rate)} thư mỗi giờ</dd>`}</dl>${on ? '<p class="mk-h">Đổi là áp dụng ngay cho những thư chưa gửi.</p>' : ''}`);
    logs();
  }
  const iso = t => { const d = new Date(t * 1000); return `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}T${p2(d.getHours())}:${p2(d.getMinutes())}`; };
  function logs() {
    const L = $id('lgL'); if (!L || L._w === undefined && !R1._got) return; if (!rows.length) { L.innerHTML = CP.empty('Không có email nào', ''); return; }
    if (!L.querySelector('tbody')) { L.innerHTML = '<div class="bz-tw"><table class="bz-tb"><thead><tr><th>Email</th><th>Kết quả</th><th class="h">Gmail gửi</th><th class="num">Lúc</th></tr></thead><tbody></tbody></table></div><i class="mk-e"></i>'; const io = new IntersectionObserver(x => { if (x[0].isIntersecting) get(true); }, { rootMargin: '400px' }); io.observe(L.querySelector('.mk-e')); }
    kit.patch(L.querySelector('tbody'), rows.map(lr).join(''));
  }
  async function get(more) {
    if (busy || (more && rows.length >= tot)) return; busy = true; const id = sub, f = lf;
    try { const d = await A('GET', `/runs/${id}?status=${f}&before=${more ? rows[rows.length - 1].id : 0}&size=${more ? 60 : Math.min(200, Math.max(60, rows.length))}`); if (id === sub && f === lf) { if (more) { const h = new Set(rows.map(x => x.id)); rows = rows.concat(d.rows.filter(x => !h.has(x.id))); } else rows = rows.length > d.rows.length && rows.length > 200 ? rows : d.rows; tot = d.total; by = d.by; R1 = Object.assign(d.run, { _got: 1 }); if (MK.on('send') && sub === id) one(); } }
    catch (e) { if (!e.net) { CP.fail(e); if (e.status === 404) open(0); } } busy = false; if (id === sub && f !== lf) get();
  }
  const set = CP.debounce(async d => { const id = sub, r = await CP.act(() => A('PUT', '/runs/' + id, d), 'Đã lưu'); if (r && sub === id) { R1 = Object.assign(r.run, { _got: 1 }); one(); } else if (sub === id) { $id('mkE')._kh = null; get(); } }, 60);
  const act = async (id, a, msg) => { await CP.act(() => A('POST', `/runs/${id}/${a}`), msg); await load(); if (sub === id) get(); };
  function copy(r) { Object.assign(O, { name: '', qty: '', all: 1, times: [...r.set.times], lots: r.set.lots.filter(i => MK.lots.some(l => l.id === i)), senders: r.set.senders.filter(i => (G || []).some(g => g.id === i)), when: 'now', at: '', hours: r.hours.join('-'), rate: r.rate, gap: r.set.gap, same: r.set.same }); if ((T || []).some(t => t.id === r.set.template_id)) tid = r.set.template_id; if (sub) open(0); else { form(); ask(); $id('mkMain').scrollTop = 0; } }
  function open(x) { sub = x; C = null; R1 = x > 0 && D ? D.runs.find(r => r.id === x) || null : null; rows = []; tot = 0; by = []; lf = R1 && !R1.sent && live(R1) ? 'pending' : 'sent'; const m = $id('mkMain'); m.innerHTML = ''; m.scrollTop = 0; try { history.pushState(null, '', hash()); } catch (e) { } $id('mkTools').innerHTML = MK.V.send.tools(); MK.V.send.show(); }
  MK.compose = lot => { O.lots = lot ? [lot] : []; O.name = ''; O.qty = ''; O.all = lot ? 1 : 0; MK.go('send'); };

  MK.V.send = {
    tools: () => '',
    async show() { if (MK.pick) { tid = MK.pick; MK.pick = 0; } if (D && T) this.draw(); else $id('mkMain').innerHTML = CP.skel(6); const at = sub; await Promise.all([MK.templates().catch(CP.fail), loadLots().catch(() => { }), loadG().catch(() => { }), load()]); if (at !== sub || view !== 'send') return; if (sub) get(); else { this.draw(); form(); ask(); } },
    draw() { if (!D || !T || view !== 'send') return; if (sub) one(); else list(); },
    async click(e) {
      const ml = e.target.closest('[data-mail]'); if (ml) { MK.mail(+ml.dataset.mail, sub); return; }
      const q = s => e.target.closest(s), g = q('[data-go]'), k = q('[data-k]'), cb = q('[data-cb]'), tr = q('[data-id]'), l = q('[data-lf]'), id = tr ? +tr.dataset.id : sub, r = id > 0 ? (sub ? R1 : D.runs.find(x => x.id === id)) : null;
      if (g) { if (g.dataset.go === 'mau') MK.pick = tid; MK.go(g.dataset.go); return; } if (l) { lf = l.dataset.lf; rows = []; $id('lgL').innerHTML = CP.skel(5); R1._got = 0; one(); get(); if (innerWidth <= 767) $id('lgL').scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
      if (cb) {
        const c = cb.dataset.cb; if (MU[c]) { multiPop(cb, c, !sub ? O[c] : R1.set.senders, v => { if (!sub) { O[c] = v; const n = $id('mkNm'); if (n) n.placeholder = auto(); if (c === 'lots') O.all = v.length ? 1 : O.all; later(); } else { R1.set.senders = v; set({ senders: v }); } }); return; }
        const v = !sub ? c === 'tpl' ? tid : O[c] : c === 'tpl' ? R1.set.template_id : c === 'hours' ? R1.hours.join('-') : R1.rate;
        CP.comboPop(cb, CB[c](v), v, x => { if (sub) { const h = String(x).split('-').map(Number); set(c === 'tpl' ? { template_id: +x } : c === 'hours' ? { hour_from: h[0], hour_to: h[1] } : { rate: +x }); return; } if (c === 'tpl') tid = +x; else O[c] = isNaN(+x) ? x : +x; if (c === 'when' && x === 'at' && !O.at) { const d = new Date(Date.now() + 3600e3); d.setMinutes(0); O.at = iso(d / 1000); } redo(); }); return;
      }
      if (!k) { if (tr && id) open(id); return; } const a = k.dataset.k;
      if (a === 'see') see(); else if (a === 'mails') MK.go('thu', { run: id }); else if (a === 'back') open(0); else if (a === 'more') { O.more = O.more ? 0 : 1; form(); } else if (a === 'copy') copy(r);
      else if (a === 'all') { O.all = 1; k.focus(); ask(); }
      else if (a === 'start') {
        const at = O.when === 'at', n = C.take; confirmBox({ title: at ? `Hẹn gửi cho ${num(n)} email?` : `Gửi cho ${num(n)} email?`, body: `Mẫu thư ${tpl().name}. ${at ? `Bắt đầu lúc ${dt(req().start_at)}.` : 'Thư đã gửi đi thì không thu lại được.'}`, ok: at ? 'Hẹn giờ gửi' : 'Bắt đầu gửi', onOk: () => MK.busy(k, async () => { const x = await CP.act(() => A('POST', '/runs', req()), at ? 'Đã hẹn giờ' : 'Đã bắt đầu gửi'); if (x) { Object.assign(O, { name: '', qty: '', when: 'now', at: '' }); C = null; await load(); if (!sub) { form(); ask(); } } }) });
      } else if (a === 'cancel') confirmBox({ title: 'Dừng hẳn đợt này?', body: 'Email chưa gửi trả về kho. Email đã gửi giữ nguyên kết quả.', ok: 'Dừng hẳn', danger: true, onOk: () => act(id, 'cancel', 'Đã dừng') });
      else if (a === 'pause' || a === 'resume') MK.busy(k, () => act(id, a, a === 'pause' ? 'Đã tạm dừng' : 'Đang gửi tiếp'));
    },
    async change(e) { const t = e.target; if (t.dataset.gr) { const v = +t.dataset.gr; O.times = t.checked ? [...O.times, v].sort() : O.times.filter(x => x !== v); redo(); } else if (t.id === 'mkSame') { O.same = t.checked ? 1 : 0; redo(); } else if (t.id === 'mkWarm') { D.warmup = t.checked; if (await CP.act(() => A('PUT', '/warmup', { on: t.checked }))) load(); } else if (t.id === 'mkNm' && sub && t.value.trim() && t.value.trim() !== R1.name) set({ name: t.value }); },
    input(e) { const t = e.target; if (t.dataset.k === 'mkAt') { if (!sub) { O.at = t.value; later(); } else if (new Date(t.value) > new Date()) set({ start_at: Math.floor(new Date(t.value) / 1000) }); } else if (t.id === 'mkNm') { if (!sub) O.name = t.value; } else if (t.id === 'mkN') { const v = t.value.replace(/\D/g, '').slice(0, 6); O.all = 0; O.qty = v ? num(+v) : ''; t.value = O.qty; later(); } },
    key(e) { if (e.key !== 'Enter') return; const t = e.target; if (t.id === 'mkN') { const b = $id('mkGo'); if (!b.disabled) b.click(); } else if (t.id === 'mkNm' && sub) t.blur(); else if (t.matches('[data-mail]')) MK.mail(+t.dataset.mail, sub); else if (t.matches('[data-id]')) open(+t.dataset.id); },
  };

  let prevD = null;
  async function load() {
    clearTimeout(timer); if (!MK.on()) return; const run = () => D && D.runs.some(r => r.phase === 'running');
    try { const d = await A('GET', '/overview'); D = d; if (view === 'send' && !sub && T) list(); else if (view === 'send' && sub > 0 && R1 && live(R1)) get(); if (!sub && $id('mkHint') && prevD && [d.never, d.wait, d.gm.n.idle].join() !== [prevD.never, prevD.wait, prevD.gm.n.idle].join()) later(); } catch (e) { if (!e.net && !D) CP.fail(e); }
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
    mount(); const v = /^#admin\/marketing/.test(location.hash) ? from() : 'send'; await prev.apply(this, arguments);
    if (s !== 'marketing') { clearTimeout(timer); return; }
    view = v; paint(); setTimeout(() => { if (MK.on()) try { history.replaceState(null, '', hash(view) + (view === 'thu' && MB.sel ? '/' + MB.sel : '')); } catch (e) { } }, 0); try { renderAdmTabs(); } catch (e) { }
  };
})();
