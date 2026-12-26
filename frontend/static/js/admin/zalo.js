'use strict';
(function () {
  { const i = ADM.findIndex(x => x[0] === 'sup'); if (!ADM.some(x => x[0] === 'zalo')) ADM.splice(i < 0 ? ADM.length : i + 1, 0, ['zalo', 'Zalo', 'message-circle']); }
  const CP = window.CP, esc = CP.esc, ic = CP.ic, num = CP.num, $id = i => document.getElementById(i), A = (m, u, b) => CP.api(m, '/api/zalo' + u, b), p2 = n => String(n).padStart(2, '0');
  const act = (k, i, t, c) => `<button type="button" class="sp-ib ${c || ''}" data-k="${k}" aria-label="${t}" data-tip="${t}">${ic(i, 17)}</button>`;
  const FL = () => [['all', 'Tất cả'], ['unread', 'Chưa đọc'], ...(V.kind ? [] : [['wait', 'Chờ phản hồi']])];
  const RX = [['/-heart', 'heart', 'Tim', 'bad'], ['/-strong', 'thumbs-up', 'Thích', 'bl'], [':>', 'laugh', 'Haha', 'wa'], [':o', 'surprised', 'Ngạc nhiên', 'wa'], [':-((', 'frown', 'Khóc', 'wa'], [':-h', 'angry', 'Giận', 'bad']], RXI = (k, z) => { const x = RX.find(r => r[0] === k) || RX[1]; return `<span class="${x[3]}">${ic(x[1], z)}</span>`; };
  const V = window.ZL = { s: null, rows: [], counts: {}, more: false, f: 'all', kind: 0, acc: 0, fresh: [0, 0], q: '', sel: 0, th: null, info: null, msgs: [], mmore: false, reply: null, files: [], draft: {}, staff: {}, cust: 0 };
  try { const x = JSON.parse(localStorage.getItem('zl_view') || '{}'); V.acc = x.acc || 0; V.kind = x.kind ? 1 : 0; } catch (e) { }
  const keepV = () => { try { localStorage.setItem('zl_view', JSON.stringify({ acc: V.acc, kind: V.kind })); } catch (e) { } };
  const on = () => window.S && (S.tab === 'zalo' || (S.tab === 'admin' && S.adm === 'zalo')) && !!$id('zlL'), mob = () => innerWidth <= 767, wide = () => innerWidth >= 1360;
  const hm = t => { const d = new Date(t); return `${p2(d.getHours())}:${p2(d.getMinutes())}`; }, dm = t => { const d = new Date(t); return `${p2(d.getDate())}/${p2(d.getMonth() + 1)}`; }, sameDay = (a, b) => new Date(a).toDateString() === new Date(b).toDateString();
  const ago = t => { const m = Math.max(1, Math.round((Date.now() - t) / 60000)); return m < 60 ? `${m} phút` : m < 1440 ? `${Math.floor(m / 60)} giờ` : `${Math.floor(m / 1440)} ngày`; };
  const day = t => sameDay(t, Date.now()) ? 'Hôm nay' : sameDay(t, Date.now() - 864e5) ? 'Hôm qua' : dm(t) + '/' + new Date(t).getFullYear();
  const size = b => b > 1048576 ? (b / 1048576).toFixed(1).replace('.', ',') + ' MB' : Math.max(1, Math.round(b / 1024)) + ' KB';
  const tel = p => String(p || '').replace(/^\+?84(?=\d{9}$)/, '0');
  const face = (u, k, z) => `<span class="zl-av" style="--z:${z}px">${u ? `<img src="${esc(u)}" alt="" loading="lazy" referrerpolicy="no-referrer">` : ic(k ? 'users' : 'user', Math.round(z * .5))}</span>`;
  document.addEventListener('error', e => { const t = e.target; if (t && t.tagName === 'IMG' && t.closest && t.closest('.zl-av')) t.remove(); }, true);
  const acc = i => V.s && V.s.accounts.find(a => a.id === i), many = () => V.s && V.s.accounts.length > 1;

  const own = (a, z, c) => a ? `<span class="zl-ow ${c || ''}" data-tip="Zalo ${esc(a.name)}">${a.avatar ? face(a.avatar, 0, z) : gav('', z, a.name)}</span>` : '';
  function strip() {
    const n = V.fresh_acc || {}, b = (i, h, t, c, off) => `<button type="button" role="tab" data-ac="${i}" aria-selected="${V.acc === i}" class="${V.acc === i ? 'on' : ''} ${off ? 'off' : ''}">${h}<span class="ellip" ${i ? 'data-noi18n' : ''}>${t}</span>${c ? `<i class="sp-un tnum">${c > 99 ? '99+' : c}</i>` : ''}</button>`;
    kit.put($id('zlAc'), many() ? b(0, `<span class="zl-al">${ic('users', 15)}</span>`, 'Tất cả', 0) + V.s.accounts.map(a => b(a.id, own(a, 24), esc(a.name), n[a.id], a.status !== 'on')).join('') : '');
  }
  function shell(host) {
    host.innerHTML = `<div class="card sp-card"><div class="sp sp-a zl" id="zlA"><aside class="sp-l"><div class="sp-lh"><div class="sp-sr"><input class="inp no-ico" id="zlQ" type="text" placeholder="Tìm tên, số, tin nhắn" aria-label="Tìm tên, số, tin nhắn" autocomplete="off"><button type="button" class="sp-ib sp-nb" data-k="new" aria-label="Tìm người, danh bạ" data-tip="Tìm người, danh bạ">${ic('plus', 18)}</button></div><div class="zl-as" id="zlAc" role="tablist" aria-label="Tài khoản Zalo đang xem"></div><div class="tm-seg zl-kd" id="zlKd" role="tablist" aria-label="Loại hội thoại"></div><div class="zl-fl" id="zlF"></div></div><div id="zlW"></div><div class="sp-list" id="zlL"></div></aside><section class="sp-r" id="zlR"></section><aside class="zl-info" id="zlI" hidden></aside></div></div>`;
    host.addEventListener('click', click); host.addEventListener('input', input); host.addEventListener('keydown', key); $id('zlL').addEventListener('scroll', e => { const l = e.target; if (V.more && l.scrollTop + l.clientHeight > l.scrollHeight - 300) older(); }, { passive: true });
    host.addEventListener('dragover', e => { if (V.sel && e.dataTransfer.types.includes('Files')) e.preventDefault(); }); host.addEventListener('drop', e => { if (V.sel && e.dataTransfer.files.length) { e.preventDefault(); pick(e.dataTransfer.files); } });
    host.addEventListener('paste', e => { if (e.target.id === 'zlT' && e.clipboardData && e.clipboardData.files.length) { e.preventDefault(); pick(e.clipboardData.files); } });
  }
  function combos() {
    return { f: { id: 'f', t: 'Lọc hội thoại', i: 'message-circle', plain: 1, items: FL().map(([k, t]) => [k, t, V.counts[k] ? num(V.counts[k]) : '']) }, acc: { id: 'acc', t: 'Tài khoản Zalo', i: 'users', plain: 1, items: [[0, 'Mọi Zalo'], ...V.s.accounts.map(a => [a.id, a.name])] } };
  }
  function filters() { if (!V.s) return; const c = combos(); kit.put($id('zlKd'), [['user', 'Cá nhân'], ['users', 'Nhóm']].map(([i, t], k) => `<button type="button" role="tab" data-kd="${k}" aria-selected="${V.kind === k}" class="${V.kind === k ? 'on' : ''}">${ic(i, 15)}<span>${t}</span>${V.fresh[k] ? `<i class="sp-un tnum ${k ? 'mu' : ''}">${V.fresh[k] > 99 ? '99+' : V.fresh[k]}</i>` : ''}</button>`).join('')); kit.put($id('zlF'), CP.combo(c.f, V.f) + (V.s.admin ? act('cfg', 'settings', 'Tài khoản Zalo') : '')); strip(); warn(); }
  function warn() {
    const bad = V.s.accounts.filter(a => a.status !== 'on'), b = V.s.bridge; let h = '';
    if (b.startsWith('err_')) h = `${esc(V.s.bridge_error)}`; else if (b === 'install') h = 'Đang cài phần Zalo lần đầu, mất khoảng một phút.'; else if (bad.length && b === 'on') h = bad.map(a => `${esc(a.name)}: ${esc(a.error || 'Đang tắt')}`).join('<br>');
    kit.put($id('zlW'), h ? `<div class="zl-warn">${ic('circle-alert', 15)}<span>${h}</span>${V.s.admin ? '<button type="button" class="cp-link" data-k="cfg">Xem</button>' : ''}</div>` : '');
  }

  const by = t => t.last_self ? (t.last_by && t.last_by !== V.s.me_name ? `<span class="muted">${esc(t.last_by)}: </span>` : '<span class="muted">Bạn: </span>') : t.kind && t.last_by ? esc(t.last_by) + ': ' : '';
  const item = t => { const tp = V['typ' + t.id] > Date.now(), two = many() && !V.acc;
    return `<button type="button" class="sp-i ${two ? 'two' : ''} ${t.unread ? 'un' : ''} ${t.id === V.sel ? 'on' : ''}" data-t="${t.id}"><span class="zl-fc">${face(t.avatar, t.kind, 40)}${two ? own(acc(t.acc_id), 18, 'bd') : ''}</span><span class="sp-ib2"><span class="sp-i1"><b class="ellip" data-noi18n>${t.pin ? ic('pin', 12) : ''}${esc(t.name)}</b>${t.wait_at ? `<span class="sp-tm zl-wt tnum" aria-label="Khách đợi ${ago(t.wait_at)}">${ic('clock', 12)}${ago(t.wait_at)}</span>` : `<span class="sp-tm tnum">${t.last_at ? sameDay(t.last_at, Date.now()) ? hm(t.last_at) : dm(t.last_at) : ''}</span>`}</span><span class="sp-i3"><span class="sp-pv" ${tp ? '' : 'data-noi18n'}>${tp ? 'Đang nhập' : by(t) + esc(t.last_text)}</span>${t.unread ? `<i class="sp-un tnum">${t.unread > 99 ? '99+' : t.unread}</i>` : ''}</span>${two ? `<span class="zl-ac1 ellip" data-noi18n>${esc((acc(t.acc_id) || {}).name || '')}</span>` : ''}</span></button>`; };
  function patch(box, L) {
    const old = new Map([...box.children].map(n => [n._k, n])); let at = box.firstElementChild;
    for (const [k, h] of L) { let n = old.get(k); old.delete(k); if (!n || n._h !== h) { const t = document.createElement('template'); t.innerHTML = h; const x = t.content.firstElementChild; x._k = k; x._h = h; if (n) { if (n === at) at = n.nextElementSibling; n.replaceWith(x); if (x !== at && x.nextElementSibling !== at) box.insertBefore(x, at); n = x; continue; } n = x; } if (n === at) at = at.nextElementSibling; else box.insertBefore(n, at); }
    old.forEach(n => n.remove());
  }
  function list() {
    const b = $id('zlL'); if (!b || !V.s) return; filters();
    if (!V.s.accounts.length) { b.innerHTML = ''; b._e = 1; return; }
    if (!V.rows.length) { b.innerHTML = CP.empty(V.q ? 'Không tìm thấy hội thoại nào' : { all: V.kind ? 'Chưa có nhóm nào' : 'Chưa có hội thoại nào', unread: 'Đã đọc hết', wait: 'Không có khách nào đang chờ' }[V.f], ''); b._e = 1; return; }
    if (b._e) { b.innerHTML = ''; b._e = 0; } patch(b, V.rows.map(t => [t.id, item(t)]));
  }
  let lg = 0, lt = 0;
  const qs = (x = {}) => new URLSearchParams({ f: V.f, kind: V.kind, acc: V.acc, q: V.q, size: Math.min(200, Math.max(60, V.rows.length)), ...x });
  async function loadList() { const g = ++lg; try { const d = await A('GET', '/threads?' + qs()); if (g !== lg) return; V.rows = d.rows; V.counts = d.counts; V.fresh = d.new; V.fresh_acc = d.new_acc; V.more = d.more; badge(d.badge); if (V.sel) { const t = d.rows.find(x => x.id === V.sel); if (t) { V.th = t; head(); } } list(); } catch (e) { if (!e.net && g === lg) CP.fail(e); } }
  const soon = (ms = 120) => { clearTimeout(lt); lt = setTimeout(() => { if (on()) loadList(); }, ms); };
  let ow = false; async function older() { if (ow || !V.rows.length) return; ow = true; try { const d = await A('GET', '/threads?' + qs({ before: V.rows[V.rows.length - 1].last_at, size: 60 })), h = new Set(V.rows.map(x => x.id)); V.rows = V.rows.concat(d.rows.filter(x => !h.has(x.id))); V.more = d.more; list(); } catch (e) { } ow = false; }
  function badge(n) { if (n === V.n) return; V.n = n; if (window.renderRail) renderRail(); }
  window.zaloNav = () => V.n || 0;

  function right() {
    const r = $id('zlR'); if (!r) return; $id('zlA').classList.toggle('r', !!V.sel); const h = r.closest('#adm-zalo'); h && h.classList.toggle('in-thread', !!V.sel);
    if (!V.sel) { r._t = 0; const none = V.s && !V.s.accounts.length; r.innerHTML = `<div class="zl-none">${ic('message-circle', 30)}<b>${none ? 'Chưa nối tài khoản Zalo nào' : 'Chọn một hội thoại'}</b><span>${none ? V.s.admin ? 'Quét mã QR bằng Zalo trên điện thoại.' : 'Quản trị chưa nối tài khoản Zalo.' : ''}</span>${none && V.s.admin ? `<button type="button" class="btn btn-primary" data-k="qr">${ic('qr-code', 16)}<span>Nối Zalo</span></button>` : ''}</div>`; info(); return; }
    if (r._t !== V.sel) {
      r._t = V.sel; r.innerHTML = `<div class="sp-h" id="zlH"></div><div class="sp-m" id="zlM"></div><div class="sp-c" id="zlC"><div class="zl-ty" id="zlY"></div><div class="sp-rp" id="zlP"></div><div class="sp-pi"><div class="sp-tray" id="zlTr" hidden></div><textarea class="sp-ta" id="zlT" rows="1" maxlength="3000" placeholder="${many() ? 'Nhập tin, gửi từ Zalo ' + esc((acc(V.th.acc_id) || {}).name || '') : 'Nhập tin nhắn'}" aria-label="Nội dung tin nhắn"></textarea><div class="sp-pb"><div class="sp-pt">${act('file', 'paperclip', 'Gửi ảnh, tệp')}<input type="file" id="zlFi" multiple hidden>${act('stk', 'smile', 'Nhãn dán')}${act('quick', 'zap', 'Tin nhắn mẫu')}</div><button type="button" class="btn btn-primary sp-send idle" data-k="send" id="zlS" aria-label="Gửi" data-tip="Enter để gửi, Shift và Enter để xuống dòng">${ic('arrow-up', 17)}</button></div></div></div>`;
      $id('zlFi').onchange = e => { pick(e.target.files); e.target.value = ''; }; $id('zlM').addEventListener('scroll', e => { if (e.target.scrollTop < 120 && V.mmore) olderMsgs(); }, { passive: true });
      const t = $id('zlT'); t.value = V.draft[V.sel] || ''; grow(); if (!mob() && matchMedia('(hover:hover)').matches) t.focus({ preventScroll: true });
    }
    head(); tray(); replyBar(); typing(); info();
  }
  function head() {
    const h = $id('zlH'), t = V.th; if (!h || !t) return; const a = acc(t.acc_id) || {};
    kit.put(h, `<button type="button" class="sp-ib sp-back" data-k="back" aria-label="Quay lại">${ic('arrow-left', 18)}</button>${face(t.avatar, t.kind, 36)}<div class="sp-ho"><div class="sp-h1"><span class="ellip" data-noi18n>${esc(t.name)}</span></div><div class="sp-h2 muted"><span class="ellip" data-noi18n>${t.kind ? `<span>${num(t.total)} thành viên</span>` : esc(tel((V.info && V.info.person || {}).phone)) || 'Khách Zalo'}</span></div></div>${a.id ? `<div class="zl-me" data-tip="Hội thoại này nằm trên Zalo ${esc(a.name)}">${own(a, 24)}<span class="ellip" data-noi18n>${esc(a.name)}</span></div>` : ''}<div class="zl-ha">${act('info', 'info', 'Thông tin khách', V.show ? 'on' : '')}</div>`);
  }
  const link = s => esc(s).replace(/(https?:\/\/[^\s<]+[^\s<.,;:!?)])/g, '<a href="$1" data-tap-ok target="_blank" rel="noopener noreferrer">$1</a>').replace(/\n/g, '<br>');
  function body(m) {
    const d = m.data || {}, w = d.w && d.h ? `style="aspect-ratio:${d.w}/${d.h};width:${Math.min(260, Math.round(260 * Math.min(1, d.w / d.h * 1.2)))}px"` : '';
    if (m.undone) return '<div class="sp-t zl-un">Tin nhắn đã thu hồi</div>';
    if (m.type === 'photo' || m.type === 'gif') return (d.url || d.thumb ? `<button type="button" class="zl-im" data-im="${esc(d.url || d.thumb)}" ${w} aria-label="Xem ảnh"><img src="${esc(d.thumb || d.url)}" alt="Ảnh trong tin nhắn" loading="lazy" referrerpolicy="no-referrer"></button>` : '<div class="sp-t zl-un">Ảnh không còn trên Zalo</div>') + (m.text ? `<div class="sp-t">${link(m.text)}</div>` : '');
    if (m.type === 'sticker') return d.url ? `<img class="zl-stk" src="${esc(d.url)}" alt="Nhãn dán" loading="lazy" referrerpolicy="no-referrer">` : '<div class="sp-t zl-un">Nhãn dán</div>';
    if (m.type === 'voice') return `<audio class="zl-au" controls preload="none" src="${esc(d.url)}"></audio>`;
    if (m.type === 'video') return `<video class="zl-vi" ${d.w && d.h ? `style="aspect-ratio:${d.w}/${d.h}"` : ''} controls preload="none" playsinline ${d.thumb ? `poster="${esc(d.thumb)}"` : ''} src="${esc(d.url)}"></video>`;
    if (m.type === 'file') return `<a class="sp-file" href="${esc(d.url || '#')}" target="_blank" rel="noopener noreferrer" download>${ic('file-text', 15)}<span class="ellip" data-noi18n>${esc(d.name || 'Tệp')}</span>${d.size ? `<small class="tnum muted">${size(d.size)}</small>` : ''}${ic('download', 13)}</a>`;
    if (m.type === 'link' || m.type === 'place') return `<a class="zl-ln" href="${esc(d.url)}" target="_blank" rel="noopener noreferrer">${d.thumb ? `<img src="${esc(d.thumb)}" alt="" loading="lazy" referrerpolicy="no-referrer">` : ic(m.type === 'place' ? 'map-pin' : 'link', 18)}<span><b data-noi18n>${esc(m.text || 'Vị trí')}</b>${d.desc ? `<small data-noi18n>${esc(d.desc)}</small>` : ''}</span></a>`;
    if (m.type === 'card') return `<div class="zl-ln">${face(d.thumb, 0, 34)}<span><b data-noi18n>${esc(m.text || 'Danh thiếp')}</b><small>${esc(tel(d.phone) || 'Danh thiếp Zalo')}</small></span></div>`;
    if (m.type === 'call') return `<div class="sp-t">${esc(m.text)}</div>`;
    return `<div class="sp-t" data-noi18n>${m.text ? link(m.text) : '<span class="muted">Tin nhắn này chỉ xem được trên Zalo</span>'}</div>`;
  }
  const mine = m => (m.react || {})[(acc(V.th.acc_id) || {}).uid] || '';
  function one(m, i, L) {
    const nx = L[i + 1], pv = L[i - 1], end = !nx || nx.self !== m.self || nx.uid !== m.uid || nx.at - m.at > 3e5 || nx.staff !== m.staff, top = !pv || pv.self !== m.self || pv.uid !== m.uid || m.at - pv.at > 3e5, t = V.th, bare = ['photo', 'gif', 'sticker', 'video', 'voice', 'file'].includes(m.type) && !m.text && !m.quote && !m.undone;
    const rx = Object.values(m.react || {}), rc = rx.length ? `<button type="button" class="zl-rx ${mine(m) ? 'me' : ''}" data-m="${m.id}" data-a="menu" aria-label="${rx.length} cảm xúc">${[...new Set(rx)].slice(0, 3).map(x => RXI(x, 13)).join('')}${rx.length > 1 ? `<i class="tnum">${rx.length}</i>` : ''}</button>` : '';
    const st = m.status === 'sending' ? `<span class="zl-st">${ic('loader-circle', 12)}Đang gửi</span>` : m.status === 'failed' ? `<span class="bad">${esc(m.error || 'Chưa gửi được')}</span><button type="button" class="cp-link" data-m="${m.id}" data-a="retry">Gửi lại</button>` : m.self && !nx && t.seen_at >= m.at ? '<span>Đã xem</span>' : '';
    return `<div class="sp-mg ${m.self ? 'me' : 'ot has-av'} ${bare ? 'zl-bare' : ''} ${end ? '' : 'zl-mid'}" id="zm${m.id}">${m.self ? '' : `<span class="sp-ma">${end ? face(t.kind ? '' : t.avatar, 0, 28) : ''}</span>`}<div class="sp-bub">${!m.self && t.kind && top ? `<b class="zl-nm" data-noi18n>${esc(m.from)}</b>` : ''}${m.quote ? `<button type="button" class="sp-q" data-j="${esc(m.quote.msg)}"><b data-noi18n>${esc(m.quote.name || '')}</b><span class="ellip" data-noi18n>${esc(m.quote.text)}</span></button>` : ''}${body(m)}${rc}</div>${m.undone || m.status !== 'sent' ? '' : `<button type="button" class="sp-rb" data-m="${m.id}" data-a="menu" aria-label="Thao tác với tin nhắn" data-tip="Phản hồi, cảm xúc, thu hồi">${ic('ellipsis', 15)}</button>`}${end || st || m.status === 'failed' ? `<div class="sp-mm"><span class="tnum">${hm(m.at)}</span>${m.self && m.staff ? `<span class="zl-by" data-noi18n>${gav('', 16, m.staff)}${esc(m.staff)}</span>` : m.self && !m.staff ? '<span>Từ điện thoại</span>' : ''}${st}</div>` : ''}</div>`;
  }
  function paint(stick) {
    const M = $id('zlM'); if (!M || !V.th) return; const near = M.scrollHeight - M.scrollTop - M.clientHeight < 120; if (M._e) { M.innerHTML = ''; M._e = 0; } const L = [];
    if (!V.msgs.length) { M.innerHTML = `<div class="zl-none"><span>${V.loaded ? 'Chưa có tin nhắn nào. Gửi lời chào đầu tiên.' : 'Đang tải tin nhắn'}</span></div>`; M._e = 1; return; }
    V.msgs.forEach((m, i) => { if (!i || !sameDay(V.msgs[i - 1].at, m.at)) L.push(['d' + new Date(m.at).toDateString(), `<div class="sp-day ckp"><span>${day(m.at)}</span></div>`]); L.push([m.id, one(m, i, V.msgs)]); });
    patch(M, L); if (stick || near) { M.scrollTop = M.scrollHeight; requestAnimationFrame(() => { M.scrollTop = M.scrollHeight; }); }
  }
  document.addEventListener('load', e => { const M = $id('zlM'); if (M && e.target.tagName === 'IMG' && M.contains(e.target) && M.scrollHeight - M.scrollTop - M.clientHeight < 340) M.scrollTop = M.scrollHeight; }, true);
  let mg = 0;
  async function loadMsgs(stick) {
    const id = V.sel, g = ++mg; if (!id) return; try { const d = await A('GET', `/threads/${id}/msgs?size=${Math.min(100, Math.max(50, V.msgs.length))}`); if (g !== mg || id !== V.sel) return; V.th = d.thread; const first = d.rows[0]; V.loaded = 1; V.mmore = V.msgs.length > d.rows.length ? V.mmore : d.more; V.msgs = first ? V.msgs.filter(m => m.at < first.at && !d.rows.some(x => x.id === m.id)).concat(d.rows) : []; paint(stick); head(); if (d.thread.unread && !document.hidden && document.hasFocus()) A('POST', `/threads/${id}/read`).catch(() => { }); } catch (e) { if (!e.net) CP.fail(e); }
  }
  let om = false; async function olderMsgs() { if (om) return; om = true; const id = V.sel, M = $id('zlM'), h = M.scrollHeight, t = M.scrollTop; try { const d = await A('GET', `/threads/${id}/msgs?before=${V.msgs[0].id}`); if (id === V.sel) { V.msgs = d.rows.concat(V.msgs); V.mmore = d.more; paint(); M.scrollTop = t + M.scrollHeight - h; } } catch (e) { } om = false; }
  function sel(id) {
    if (V.sel === id && $id('zlM')) return; const t = $id('zlT'); if (t && V.sel) V.draft[V.sel] = t.value; V.sel = id; V.th = V.rows.find(x => x.id === id) || null; V.msgs = []; V.loaded = 0; V.info = null; V.reply = null; V.files = []; const r = $id('zlR'); r._t = 0; list();
    if (!id) { right(); return; } if (V.th) { right(); paint(); } A('GET', `/threads/${id}`).then(d => { if (id !== V.sel) return; V.th = d.thread; V.info = d; right(); if (!V.loaded) paint(); }).catch(CP.fail); loadMsgs(true);
  }

  function grow() { const t = $id('zlT'); if (!t) return; t.style.height = 'auto'; t.style.height = Math.min(140, t.scrollHeight) + 'px'; $id('zlS').classList.toggle('idle', !t.value.trim() && !V.files.length); }
  function tray() { const b = $id('zlTr'); if (!b) return; b.hidden = !V.files.length; b.innerHTML = V.files.map((f, i) => `<span class="zl-f" ${pv(f)}>${f.url ? `<img src="${f.url}" alt="">` : ic('file-text', 16)}<span class="ellip" data-noi18n>${esc(f.name)}</span><button type="button" class="sp-ib" data-df="${i}" aria-label="Bỏ tệp">${ic('x', 13)}</button></span>`).join(''); grow(); }
  async function pick(l) { for (const f of [...l]) { if (V.files.length >= 10) { CP.toast('Tối đa 10 tệp mỗi lần', true); break; } if (f.size > 30 * 1048576) { CP.toast(`${f.name} lớn hơn 30 MB`, true); continue; } const u = await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = no; r.readAsDataURL(f); }); V.files.push({ name: f.name || 'anh.png', data: String(u).split(',')[1], url: /^image\//.test(f.type) ? u : '' }); } tray(); const t = $id('zlT'); t && t.focus(); }
  function replyBar() { const m = V.reply; kit.put($id('zlP'), m ? `<div class="sp-rpi"><div class="sp-rpt"><b>Phản hồi ${m.self ? 'tin của bạn' : `<span data-noi18n>${esc(m.from || V.th.name)}</span>`}</b><span class="ellip muted" data-noi18n>${esc(m.text) || 'Tệp đính kèm'}</span></div><button type="button" class="sp-ib" data-k="unreply" aria-label="Bỏ phản hồi">${ic('x', 14)}</button></div>` : ''); }
  function typing() { const s = V.staff[V.sel]; kit.put($id('zlY'), s && s.t > Date.now() && s.id !== V.s.me ? `${ic('pen-line', 13)}<span><span data-noi18n>${esc(s.name)}</span> đang phản hồi khách này</span>` : V['typ' + V.sel] > Date.now() ? '<span>Khách đang nhập</span>' : ''); }
  async function send(x) {
    const id = V.sel, t = $id('zlT'), text = x ? '' : t.value.trim(), files = x ? [] : V.files; if (!x && !text && !files.length) return; if (V.busy) return; V.busy = 1; const rp = V.reply;
    if (!x) { t.value = ''; V.files = []; V.reply = null; V.draft[id] = ''; tray(); replyBar(); }
    try { const d = await A('POST', `/threads/${id}/send`, x ? { sticker: x } : { text, reply: rp && rp.id, files: files.map(f => ({ name: f.name, data: f.data })) }); if (id === V.sel) { V.msgs = V.msgs.concat(d.rows.filter(r => !V.msgs.some(m => m.id === r.id))); paint(true); } soon(60); }
    catch (e) { CP.fail(e); if (!x && id === V.sel) { if (!t.value) t.value = text; V.files = files; V.reply = rp; tray(); replyBar(); } } V.busy = 0;
  }
  const put = async d => { const id = V.sel; try { const r = await A('PUT', `/threads/${id}`, d); if (id === V.sel) { V.th = r.thread; head(); info(); } soon(30); return true; } catch (e) { CP.fail(e); return false; } };

  const infoHtml = () => {
    const t = V.th, d = V.info || {}, p = d.person || {}, u = d.user, a = acc(t.acc_id) || {}, r = (i, h, c) => `<div class="zl-ir ${c || ''}">${ic(i, 16)}${h}</div>`, nm = u && (u.full_name || u.username);
    return `<div class="zl-ip">${face(t.avatar, t.kind, 60)}<b data-noi18n>${esc(t.name)}</b>${p.real && p.real !== t.name ? `<span class="muted" data-noi18n>${esc(p.real)}</span>` : ''}<div class="zl-ia">${act('pin', 'pin', t.pin ? 'Bỏ ghim' : 'Ghim lên đầu', t.pin ? 'on' : '')}${t.kind ? act('hist', 'history', 'Lấy tin cũ') : p.asking ? act('accept', 'user-check', 'Đồng ý kết bạn') : p.friend || !d.person ? '' : act('add', 'user-plus', 'Gửi lời mời kết bạn')}</div></div>
    <div class="zl-il">${p.phone ? r('phone', `<button type="button" class="zl-tel tnum" data-cp="${esc(tel(p.phone))}" data-tip="Bấm để sao chép">${esc(tel(p.phone))}${ic('copy', 14)}</button>`) : ''}${t.kind ? r('users', `<span>${num(t.total)} thành viên</span>`) : d.person ? r(p.friend ? 'user-check' : 'user', `<span>${p.friend ? 'Đã là bạn' : p.asking ? 'Đang xin kết bạn' : 'Chưa kết bạn'}</span>`) : ''}${many() ? r('message-circle', `<span class="ellip" data-noi18n>${esc(a.name || '')}</span>`) : ''}</div>
    ${t.kind ? '' : `<div class="zl-cu"><header><h4>Khách trên web</h4>${u ? act('cust', 'pen-line', 'Đổi khách') : ''}</header>${u ? `<button type="button" class="zl-wc" data-u="${u.id}">${gav(u.picture || '', 36, nm)}<span><b data-noi18n>${esc(nm)}</b><small class="tnum">Ví ${fmt(u.balance)}, ${d.bought ? num(d.bought) + ' đơn' : 'chưa mua'}</small></span>${ic('chevron-right', 16)}</button>${(d.orders || []).map(o => `<div class="zl-or"><span class="ellip" data-noi18n>${esc(o.product_name)}</span><b class="tnum">${fmt(o.total)}</b><small class="tnum">${dm(o.created_at * 1000)}</small></div>`).join('')}` : `<button type="button" class="btn btn-ghost" data-k="cust">${ic('link', 16)}<span>Gắn khách</span></button>`}</div>`}
    <div class="ed-f"><label for="zlN">Ghi chú</label><textarea class="ed-in" id="zlN" maxlength="1000">${esc(t.note)}</textarea></div>`;
  };
  function pickCust(at) {
    const u = (V.info || {}).user, id = V.sel, el = CP.pop(at, `<div class="cbq">${ic('search', 14)}<input type="text" placeholder="Tên, email, số điện thoại" aria-label="Tìm khách trên web" autocomplete="off"></div><div class="zl-cl"></div>`, 'cp-menu-pop zl-cp'); if (!el) return; const q = el.querySelector('input'), L = el.querySelector('.zl-cl'); let n = 0;
    const off = u && V.th.user_id ? `<button type="button" class="cp-mi danger" data-c="0">${ic('unlink', 16)}<span>Bỏ gắn ${esc(u.full_name || u.username)}</span></button>` : '', none = t => `<p class="muted">${t}</p>`;
    const get = async () => { const c = ++n, v = q.value.trim(); if (v.length < 2) { L.innerHTML = off || none('Gõ ít nhất 2 ký tự'); el._place(); return; } try { const d = await A('GET', '/customers?q=' + encodeURIComponent(v)); if (c !== n) return; L.innerHTML = d.rows.map(x => `<button type="button" class="zl-cx" data-c="${x.id}">${gav(x.picture || '', 28, x.full_name || x.username)}<span><b data-noi18n>${esc(x.full_name || x.username)}</b><small data-noi18n>${esc(x.phone || x.email || x.username)}</small></span></button>`).join('') || none('Không tìm thấy khách nào'); el._place(); } catch (e) { CP.fail(e); } };
    q.addEventListener('input', CP.debounce(get, 200)); L.addEventListener('click', async e => { const b = e.target.closest('[data-c]'); if (!b) return; CP.closePop(); if (await put({ customer: +b.dataset.c })) { const d = await A('GET', `/threads/${id}`); if (id === V.sel) { V.info = d; info(); } } }); get(); q.focus();
  }
  let nt = 0;
  function info() {
    const b = $id('zlI'); if (!b) return; const sh = V.sel && V.th && V.show && wide(); $id('zlA').classList.toggle('i', !!sh); b.hidden = !sh; if (sh && !b.contains(document.activeElement)) kit.put(b, infoHtml()); if (V.pop && V.pop.el.isConnected && !V.pop.box.contains(document.activeElement)) { V.pop.q('.mk-mb').innerHTML = V.sel ? infoHtml() : ''; }
  }
  try { V.show = localStorage.getItem('zl_info') !== '0'; } catch (e) { V.show = true; }
  function infoTog() { if (wide()) { V.show = !V.show; try { localStorage.setItem('zl_info', V.show ? 1 : 0); } catch (e) { } head(); info(); return; } V.pop = CP.modal('mk-md', `${CP.mhdr('Thông tin khách')}<div class="mk-mb zl-info2">${infoHtml()}</div>`, () => { V.pop = null; }); V.pop.el.addEventListener('click', click); V.pop.el.addEventListener('input', input); }

  async function click(e) {
    const q = s => e.target.closest(s), t = q('[data-t]'), cb = q('[data-cb]'), k = q('[data-k]'), m = q('[data-m]'), j = q('[data-j]'), im = q('[data-im]'), cp = q('[data-cp]'), df = q('[data-df]'), u = q('[data-u]'), kd = q('[data-kd]');
    if (kd) { const v = +kd.dataset.kd; if (v === V.kind) return; V.kind = v; V.f = 'all'; keepV(); V.rows = []; $id('zlL').innerHTML = CP.skel(7); $id('zlL')._e = 1; $id('zlL').scrollTop = 0; filters(); loadList(); return; }
    if (t) return sel(+t.dataset.t); if (cp) return copyTxt(cp.dataset.cp); if (im) return view(im.dataset.im); if (df) { V.files.splice(+df.dataset.df, 1); return tray(); }
    if (u) { if (V.s.admin && window.userInfo) { V.pop && V.pop.close(true); userInfo(+u.dataset.u); } return; }
    const ac = e.target.closest('[data-ac]'); if (ac) { V.acc = +ac.dataset.ac; keepV(); if (V.acc && V.th && V.sel && V.th.acc_id !== V.acc) { V.sel = 0; V.th = null; right(); } V.rows = []; $id('zlL').scrollTop = 0; filters(); loadList(); return; }
    if (cb) { const c = cb.dataset.cb; CP.comboPop(cb, combos()[c], c === 'f' ? V.f : V.acc, v => { if (c === 'f') V.f = v; else { V.acc = +v; keepV(); } V.rows = []; $id('zlL').scrollTop = 0; loadList(); }); return; }
    if (j) { const x = V.msgs.find(y => y.mid === j.dataset.j), n = x && $id('zm' + x.id); if (n) { n.scrollIntoView({ block: 'center', behavior: 'smooth' }); n.classList.add('flash'); setTimeout(() => n.classList.remove('flash'), 1200); } return; }
    if (m) { const x = V.msgs.find(y => y.id === +m.dataset.m); if (!x) return; if (m.dataset.a === 'retry') { CP.act(() => A('POST', `/msgs/${x.id}/retry`)); return; } menu(m, x); return; }
    if (!k) return; const a = k.dataset.k;
    if (a === 'send') send(); else if (a === 'back') sel(0); else if (a === 'file') $id('zlFi').click(); else if (a === 'unreply') { V.reply = null; replyBar(); } else if (a === 'stk') stickers(k); else if (a === 'quick') quick(k); else if (a === 'new') find(); else if (a === 'cfg') settings(); else if (a === 'qr') qr(); else if (a === 'info') infoTog();
    else if (a === 'pin') put({ pin: !V.th.pin });
    else if (a === 'cust') pickCust(k);
    else if (a === 'add') addFriend(V.th.acc_id, V.th.tid, V.th.name); else if (a === 'accept') { if (await CP.act(() => A('POST', '/friend', { acc: V.th.acc_id, uid: V.th.tid, act: 'accept' }), 'Đã kết bạn')) { V.info = await A('GET', `/threads/${V.sel}`); info(); } }
    else if (a === 'hist') { const r = await CP.act(() => A('POST', `/threads/${V.sel}/history`)); if (r) { CP.toast(r.n ? `Đã lấy ${num(r.n)} tin gần nhất` : 'Không có tin cũ hơn'); loadMsgs(); } }
  }
  let tyT = 0;
  function input(e) {
    if (e.target.id === 'zlQ') { V.q = e.target.value.trim(); clearTimeout(lt); lt = setTimeout(loadList, 220); }
    else if (e.target.id === 'zlT') { grow(); V.draft[V.sel] = e.target.value; if (Date.now() - tyT > 4000 && e.target.value.trim()) { tyT = Date.now(); A('POST', `/threads/${V.sel}/typing`).catch(() => { }); } }
    else if (e.target.id === 'zlN') { const id = V.sel, v = e.target.value; clearTimeout(nt); nt = setTimeout(() => A('PUT', `/threads/${id}`, { note: v }).then(r => { if (id === V.sel) V.th = r.thread; }).catch(CP.fail), 500); }
  }
  function key(e) { if (e.target.id === 'zlT' && e.key === 'Enter' && !e.shiftKey && !e.isComposing && matchMedia('(hover:hover)').matches) { e.preventDefault(); send(); } }
  function view(u) { CP.modal('zl-vw', `<button type="button" class="icon-btn" data-x aria-label="Đóng">${ic('x', 18)}</button><img src="${esc(u)}" alt="Ảnh trong tin nhắn" referrerpolicy="no-referrer"><a class="btn btn-ghost" href="${esc(u)}" target="_blank" rel="noopener noreferrer" download>${ic('download', 16)}<span>Tải ảnh</span></a>`); }
  async function rxn(m, icon) {
    const u = (acc(V.th.acc_id) || {}).uid, old = m.react || {}, set = r => { const x = V.msgs.find(y => y.id === m.id); if (x) { x.react = r; paint(); } }, n = { ...old }; delete n[u]; if (icon) n[u] = icon; set(n);
    try { await A('POST', `/msgs/${m.id}/react`, { icon }); } catch (e) { set(old); CP.fail(e); }
  }
  function menu(at, m) {
    const my = mine(m), el = CP.pop(at, `<div class="zl-rxs">${RX.map(x => `<button type="button" class="${x[0] === my ? 'on' : ''}" data-rx="${x[0] === my ? '' : esc(x[0])}" aria-pressed="${x[0] === my}" aria-label="${x[0] === my ? 'Bỏ ' + x[2] : x[2]}" data-tip="${x[0] === my ? 'Bỏ ' + x[2] : x[2]}">${RXI(x[0], 20)}</button>`).join('')}${my ? `<button type="button" class="no" data-rx="" aria-label="Bỏ cảm xúc" data-tip="Bỏ cảm xúc">${ic('x', 18)}</button>` : ''}</div>${CP.menu([{ a: 'reply', t: 'Phản hồi', i: 'reply' }, m.text && { a: 'copy', t: 'Chép nội dung', i: 'copy' }, m.self && { a: 'undo', t: 'Thu hồi', i: 'rotate-ccw', danger: true }])}`, 'cp-menu-pop'); if (!el) return;
    el.addEventListener('click', e => { const r = e.target.closest('[data-rx]'), a = (e.target.closest('[data-a]') || { dataset: {} }).dataset.a; if (!r && !a) return; CP.closePop(); if (r) rxn(m, r.dataset.rx); else if (a === 'reply') { V.reply = m; replyBar(); $id('zlT').focus(); } else if (a === 'copy') copyTxt(m.text); else confirmBox({ title: 'Thu hồi tin này?', body: 'Khách cũng không còn thấy tin nhắn.', ok: 'Thu hồi', danger: true, onOk: () => CP.act(() => A('POST', `/msgs/${m.id}/undo`), 'Đã thu hồi') }); });
  }

  function stickers(at) {
    const el = CP.pop(at, `<div class="zl-sk"><input class="inp no-ico" placeholder="Tìm nhãn dán" aria-label="Tìm nhãn dán" autocomplete="off"><div class="zl-skg">${CP.skel(2)}</div></div>`, 'cp-menu-pop'); if (!el) return; const g = el.querySelector('.zl-skg'), q = el.querySelector('input'); let L = [], n = 0;
    const get = async () => { const c = ++n; try { const d = await A('GET', `/stickers?acc=${V.th.acc_id}&q=${encodeURIComponent(q.value.trim() || 'xin chào')}`); if (c !== n) return; L = d.list; g.innerHTML = L.map((s, i) => `<button type="button" data-i="${i}" aria-label="Nhãn dán ${i + 1}"><img src="${esc(s.url)}" alt="" loading="lazy" referrerpolicy="no-referrer"></button>`).join('') || '<p class="muted">Không có nhãn dán nào</p>'; el._place && el._place(); } catch (e) { g.innerHTML = `<p class="muted">${esc(e.message)}</p>`; } };
    q.addEventListener('input', CP.debounce(get, 260)); g.addEventListener('click', e => { const b = e.target.closest('[data-i]'); if (!b) return; CP.closePop(); send(L[+b.dataset.i]); }); get();
  }
  function quick(at) {
    const L = V.s.quick, el = CP.pop(at, `<div class="zl-qk">${L.map(x => `<div class="zl-qi"><button type="button" class="zl-qt" data-q="${x.id}"><b data-noi18n>${esc(x.title)}</b><span class="ellip" data-noi18n>${esc(x.text)}</span></button><button type="button" class="cp-act" data-e="${x.id}" aria-label="Sửa mẫu" data-tip="Sửa">${ic('pen-line', 14)}</button></div>`).join('') || '<p class="muted">Lưu câu hay dùng để phản hồi nhanh.</p>'}<button type="button" class="btn btn-ghost" data-e="0">${ic('plus', 16)}<span>Thêm mẫu</span></button></div>`, 'cp-menu-pop'); if (!el) return;
    el.addEventListener('click', e => { const q = e.target.closest('[data-q]'), d = e.target.closest('[data-e]'); if (q) { const x = L.find(y => y.id === +q.dataset.q), t = $id('zlT'); CP.closePop(); t.setRangeText(x.text.replace(/\{ten\}/g, V.th.kind ? 'mọi người' : V.th.name), t.selectionStart, t.selectionEnd, 'end'); t.dispatchEvent(new Event('input', { bubbles: true })); t.focus(); } else if (d) { CP.closePop(); editQuick(L.find(y => y.id === +d.dataset.e)); } });
  }
  function editQuick(x) {
    const m = CP.modal('mk-md', `${CP.mhdr(x ? 'Sửa tin nhắn mẫu' : 'Thêm tin nhắn mẫu')}<div class="mk-mb"><div class="ed-f"><label for="zqT">Tên mẫu</label><input class="ed-in" id="zqT" maxlength="60" value="${esc(x ? x.title : '')}" placeholder="Chào khách" autocomplete="off"></div><div class="ed-f"><label for="zqX">Nội dung</label><textarea class="ed-in" id="zqX" maxlength="2000" placeholder="Chào {ten}, mình hỗ trợ gì cho bạn ạ?">${esc(x ? x.text : ($id('zlT') || {}).value || '')}</textarea></div><p class="mk-h">Gõ {ten} ở chỗ muốn hiện tên khách.</p></div><div class="cp-mf">${x ? `<button type="button" class="btn btn-ghost no" data-del>${ic('trash-2', 16)}<span>Xóa</span></button>` : ''}<span class="cp-fill"></span><button type="button" class="btn btn-ghost no" data-x>${ic('x', 16)}<span>Hủy</span></button><button type="button" class="btn btn-primary" id="zqO">${ic('check', 16)}<span>Lưu</span></button></div>`);
    const done = r => { if (r) { V.s.quick = r.items; m.close(true); } }; m.q('#zqO').onclick = async () => done(await CP.act(() => A('POST', '/quick', { id: x && x.id, title: m.q('#zqT').value, text: m.q('#zqX').value }), 'Đã lưu')); const d = m.q('[data-del]'); if (d) d.onclick = async () => done(await CP.act(() => A('DELETE', '/quick/' + x.id), 'Đã xóa'));
  }

  function addFriend(a, uid, name) {
    const m = CP.modal('mk-md', `${CP.mhdr('Gửi lời mời kết bạn')}<div class="mk-mb"><div class="ed-f"><label for="zfT">Lời nhắn tới <span data-noi18n>${esc(name)}</span></label><textarea class="ed-in" id="zfT" maxlength="150">Chào bạn, kết bạn để mình hỗ trợ đơn hàng nhanh hơn nhé.</textarea></div></div><div class="cp-mf"><span class="cp-fill"></span><button type="button" class="btn btn-ghost no" data-x>${ic('x', 16)}<span>Hủy</span></button><button type="button" class="btn btn-primary" id="zfO">${ic('user-plus', 16)}<span>Gửi lời mời</span></button></div>`), b = m.q('#zfO');
    b.onclick = async () => { b.disabled = true; if (await CP.act(() => A('POST', '/friend', { acc: a, uid, act: 'add', text: m.q('#zfT').value }), 'Đã gửi lời mời')) m.close(true); else b.disabled = false; };
  }
  function find() {
    const L = V.s.accounts.filter(a => a.status === 'on'); if (!L.length) { CP.toast('Chưa có tài khoản Zalo nào đang nối', true); return; } let a = L.some(x => x.id === V.acc) ? V.acc : L[0].id, D = { asking: [], friends: [] }, hit = null;
    const m = CP.modal('mk-md zl-fd', `${CP.mhdr('Tìm người, danh bạ')}<div class="mk-mb"><div class="zl-fq">${L.length > 1 ? '<div id="zpA"></div>' : ''}<input class="ed-in" id="zpQ" placeholder="Số điện thoại hoặc tên bạn bè" aria-label="Số điện thoại hoặc tên bạn bè" autocomplete="off" inputmode="search"><button type="button" class="btn btn-primary" id="zpG">${ic('search', 16)}<span>Tìm số</span></button></div><div class="zl-pl" id="zpL">${CP.skel(4)}</div></div>`), q = m.q('#zpQ');
    const row = (p, x) => `<div class="zl-pr"><button type="button" class="zl-pm" data-o="${esc(p.uid)}">${face(p.avatar, 0, 36)}<span><b data-noi18n>${esc(p.name || 'Người dùng Zalo')}</b><small data-noi18n>${esc(x || tel(p.phone))}</small></span></button>${p.asking ? `<button type="button" class="btn btn-ghost" data-ok="${esc(p.uid)}">${ic('user-check', 15)}<span>Đồng ý</span></button><button type="button" class="cp-act" data-no="${esc(p.uid)}" aria-label="Từ chối" data-tip="Từ chối">${ic('x', 15)}</button>` : p.friend ? '' : `<button type="button" class="btn btn-ghost" data-ad="${esc(p.uid)}">${ic('user-plus', 15)}<span>Kết bạn</span></button>`}</div>`;
    const paint = () => { const w = m.q('#zpA'); if (w) kit.put(w, CP.combo({ id: 'pa', t: 'Tài khoản Zalo', i: 'users', plain: 1, items: L.map(x => [x.id, x.name]) }, a)); m.q('#zpG').disabled = q.value.replace(/\D/g, '').length < 9; m.q('#zpL').innerHTML = (hit ? `<h4>Kết quả</h4>${row(hit)}` : '') + (D.asking.length ? `<h4>Đang xin kết bạn</h4>${D.asking.map(p => row(p, p.asking)).join('')}` : '') + (D.friends.length ? `<h4>Bạn bè</h4>${D.friends.map(p => row(p)).join('')}` : '') || CP.empty('Không có ai khớp', 'Gõ đủ số điện thoại rồi bấm Tìm số.'); };
    const load = async () => { try { D = await A('GET', `/people?acc=${a}&q=${encodeURIComponent(q.value.trim())}`); if (m.el.isConnected) paint(); } catch (e) { CP.fail(e); } }; load(); q.focus();
    q.addEventListener('input', CP.debounce(() => { hit = null; load(); }, 200)); q.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); const b = m.q('#zpG'); if (!b.disabled) b.click(); } });
    m.box.addEventListener('click', async e => {
      const c = e.target.closest('[data-cb]'), o = e.target.closest('[data-o]'), ok = e.target.closest('[data-ok]'), no = e.target.closest('[data-no]'), ad = e.target.closest('[data-ad]');
      if (c) CP.comboPop(c, { id: 'pa', items: L.map(x => [x.id, x.name]) }, a, v => { a = +v; hit = null; load(); });
      else if (e.target.closest('#zpG')) { const b = m.q('#zpG'); b.disabled = true; const r = await CP.act(() => A('POST', '/find', { acc: a, phone: q.value })); b.disabled = false; if (r) { hit = { ...r.user, phone: q.value }; paint(); } }
      else if (o) { const r = await CP.act(() => A('POST', '/open', { acc: a, uid: o.dataset.o })); if (r) { m.close(true); if (V.kind) { V.kind = 0; V.f = 'all'; keepV(); V.rows = []; loadList(); } if (!V.rows.some(x => x.id === r.thread.id)) V.rows.unshift(r.thread); sel(r.thread.id); } }
      else if (ok || no) { if (await CP.act(() => A('POST', '/friend', { acc: a, uid: (ok || no).dataset[ok ? 'ok' : 'no'], act: ok ? 'accept' : 'reject' }), ok ? 'Đã kết bạn' : 'Đã từ chối')) load(); }
      else if (ad) { const p = hit && hit.uid === ad.dataset.ad ? hit : D.friends.concat(D.asking).find(x => x.uid === ad.dataset.ad); addFriend(a, ad.dataset.ad, p ? p.name : ''); }
    });
  }

  async function qr() {
    const r = await CP.act(() => A('POST', '/qr')); if (!r) return; let end = false, tm = 0;
    const m = CP.modal('mk-md zl-qr', `${CP.mhdr('Nối tài khoản Zalo')}<div class="mk-mb"><div class="zl-qb" id="zqB"></div><ol class="mk-ol"><li>Mở Zalo trên điện thoại, bấm biểu tượng quét mã ở góc trên.</li><li>Quét mã này rồi bấm Đăng nhập trên điện thoại.</li></ol></div>`, () => { clearTimeout(tm); QT = null; if (!end) A('DELETE', '/qr/' + r.sess).catch(() => { }); });
    const tick = async () => { clearTimeout(tm); if (!m.el.isConnected) return; let d; try { d = await A('GET', '/qr/' + r.sess); } catch (e) { if (!e.net) { m.close(true); return; } } if (d) {
      const w = t => `<div class="zl-qw">${ic('loader-circle', 26)}<span>${t}</span></div>`; kit.put(m.q('#zqB'), d.step === 'show' ? `<img src="${esc(d.image)}" alt="Mã QR đăng nhập Zalo">` : d.step === 'scanned' ? `<div class="zl-qw">${face(d.avatar, 0, 64)}<b data-noi18n>${esc(d.name || '')}</b><span>Bấm Đăng nhập trên điện thoại</span></div>` : d.step === 'error' || d.step === 'declined' ? `<div class="zl-qw bad">${ic('circle-x', 26)}<span>${esc(d.step === 'declined' ? 'Bạn đã từ chối trên điện thoại' : d.error)}</span><button type="button" class="btn btn-ghost" data-again>${ic('refresh-cw', 16)}<span>Thử lại</span></button></div>` : w(d.bridge === 'install' ? 'Đang cài phần Zalo lần đầu, khoảng một phút' : 'Đang lấy mã QR'));
      if (d.step === 'done') { end = true; m.close(true); CP.toast('Đã nối Zalo, đang lấy danh bạ và tin gần đây'); state(); return; } if (d.step === 'error' || d.step === 'declined') return; } tm = setTimeout(tick, 1500); };
    let QT = tick; V.qt = () => QT && QT(); m.box.addEventListener('click', e => { if (e.target.closest('[data-again]')) { end = true; m.close(true); qr(); } }); tick();
  }
  function settings() {
    let tab = 'acc', ST = null, q = '';
    const m = CP.modal('mk-lg zl-set', `${CP.mhdr('Tài khoản Zalo')}<div class="utabs bz-t" role="tablist"><button type="button" role="tab" data-tab="acc" class="on">Tài khoản</button><button type="button" role="tab" data-tab="staff">Người phản hồi</button></div><div class="mk-mb" id="zsB"></div>`, () => { V.set = null; }), B = m.q('#zsB');
    const AS = { on: ['circle-check', 'Đang nối', 'ok'], wait: ['loader-circle', 'Đang nối lại', 'bl'], stopped: ['circle-pause', 'Đã tắt', 'mu'], off: ['loader-circle', 'Đang khởi động', 'bl'], taken: ['circle-x', 'Bị ngắt', 'bad'], expired: ['circle-x', 'Hết phiên', 'bad'], error: ['circle-x', 'Lỗi', 'bad'] }, st = x => `<span class="mk-st ${x[2]}">${ic(x[0], 15)}<span>${x[1]}</span></span>`;
    const paint = () => {
      if (tab === 'acc') B.innerHTML = (V.s.bridge.startsWith('err_') ? `<div class="zl-warn">${ic('circle-alert', 15)}<span>${esc(V.s.bridge_error)}</span><button type="button" class="cp-link" data-k="retry">Thử lại</button></div>` : '') + V.s.accounts.map(a => `<div class="zl-ac" data-id="${a.id}">${a.avatar ? face(a.avatar, 0, 40) : gav('', 40, a.name)}<div class="zl-an"><input class="ed-in" value="${esc(a.name)}" maxlength="40" aria-label="Tên gọi trong đội" data-noi18n><small>${st(AS[a.status] || AS.error)}${a.error ? `<span>${esc(a.error)}</span>` : ''}</small></div>${a.status === 'on' ? act('sync', 'refresh-cw', 'Lấy lại danh bạ và tin gần đây') + act('stop', 'circle-pause', 'Tắt') : act(a.status === 'expired' || !a.has_cred ? 'qr' : 'connect', a.status === 'expired' ? 'qr-code' : 'play', a.status === 'expired' ? 'Quét lại mã' : 'Kết nối')}${act('rm', 'trash-2', 'Gỡ tài khoản')}</div>`).join('') + `<button type="button" class="btn btn-primary" data-k="qr">${ic('qr-code', 16)}<span>Nối thêm tài khoản</span></button>`;
      else B.innerHTML = `<div class="ed-f"><label for="zsQ">Thêm người</label><input class="ed-in" id="zsQ" value="${esc(q)}" placeholder="Tên đăng nhập, email hoặc số điện thoại" autocomplete="off"></div><div id="zsL"></div>`, who();
    };
    const who = () => { const b = m.q('#zsL'); if (!b || !ST) return; const r = (u, on) => `<div class="zl-pr"><span class="zl-pm">${gav('', 32, u.full_name || u.username)}<span><b data-noi18n>${esc(u.full_name || u.username)}</b>${u.full_name || u.email ? `<small data-noi18n>${esc(u.email || u.username)}</small>` : ''}</span></span>${u.role === 'admin' ? '<span class="muted">Quản trị</span>' : on ? `<button type="button" class="btn btn-ghost no" data-s="${u.id}" data-on="0">${ic('x', 15)}<span>Thu quyền</span></button>` : `<button type="button" class="btn btn-ghost" data-s="${u.id}" data-on="1">${ic('plus', 15)}<span>Cho phản hồi</span></button>`}</div>`; b.innerHTML = (ST.found ? `<h4>Kết quả</h4>${ST.found.map(u => r(u, 0)).join('') || '<p class="muted">Không tìm thấy ai</p>'}` : '') + `<h4>Đang được phản hồi</h4>${ST.rows.map(u => r(u, 1)).join('')}`; };
    const staff = async () => { try { ST = await A('GET', '/staff?q=' + encodeURIComponent(q)); who(); } catch (e) { CP.fail(e); } };
    V.set = () => { if (tab === 'acc' && !B.contains(document.activeElement)) paint(); }; paint();
    m.box.addEventListener('input', CP.debounce(e => { if (e.target.id === 'zsQ') { q = e.target.value.trim(); staff(); } }, 220));
    m.box.addEventListener('change', e => { const r = e.target.closest('.zl-ac'); if (r) CP.act(() => A('PUT', '/accounts/' + r.dataset.id, { label: e.target.value }), 'Đã đổi tên'); });
    m.box.addEventListener('click', async e => {
      const t = e.target.closest('[data-tab]'), s = e.target.closest('[data-s]'), k = e.target.closest('[data-k]'); if (t) { tab = t.dataset.tab; m.box.querySelectorAll('[data-tab]').forEach(b => b.classList.toggle('on', b === t)); paint(); if (tab === 'staff') staff(); return; }
      if (s) { if (await CP.act(() => A('PUT', '/staff/' + s.dataset.s, { on: s.dataset.on === '1' }), s.dataset.on === '1' ? 'Đã cho phản hồi' : 'Đã thu quyền')) { q = ''; m.q('#zsQ').value = ''; staff(); } return; } if (!k) return; const a = k.dataset.k, r = k.closest('.zl-ac'), id = r && r.dataset.id;
      if (a === 'retry') { k.disabled = true; await CP.act(() => A('POST', '/retry')); setTimeout(async () => { await state(); paint(); }, 1200); } else if (a === 'qr') { m.close(true); qr(); } else if (a === 'rm') confirmBox({ title: 'Gỡ tài khoản này?', body: 'Web ngừng nhận tin của tài khoản. Tin nhắn đã lưu vẫn giữ, nối lại là hiện đủ.', ok: 'Gỡ', danger: true, onOk: async () => { if (await CP.act(() => A('DELETE', '/accounts/' + id), 'Đã gỡ')) { V.sel = 0; await state(); loadList(); paint(); } } });
      else { k.disabled = true; await CP.act(() => A('POST', `/accounts/${id}/${a}`), { sync: 'Đang lấy lại', stop: 'Đã tắt', connect: 'Đang kết nối' }[a]); await state(); paint(); }
    });
  }

  async function state() { try { V.s = await A('GET', '/state'); badge(V.s.badge); if (V.acc && !acc(V.acc)) V.acc = 0; if (on()) { filters(); if (!V.sel) right(); else head(); } V.set && V.set(); } catch (e) { if (!e.net) CP.fail(e); } }
  const allow = () => ME && (ME.role === 'admin' || ME.zalo); let st = 0, mt = 0;
  window.zaloLive = m => {
    if (!allow()) return; const w = m.what;
    if (w === 'acc') { clearTimeout(st); st = setTimeout(() => { if (on() || V.set) state(); }, 150); } else if (w === 'qr') V.qt && V.qt(); else if (w === 'list') soon();
    else if (w === 'staff') { if (V.s && m.who !== V.s.me) { V.staff[m.thread] = { id: m.who, name: m.name, t: Date.now() + 7000 }; if (m.thread === V.sel) { typing(); setTimeout(typing, 7100); } } }
    else if (w === 'typing') { V['typ' + m.thread] = Date.now() + 6000; if (on()) { list(); typing(); setTimeout(() => { if (on()) { list(); typing(); } }, 6100); } }
    else if (w === 'seen') { if (m.thread === V.sel && on()) loadMsgs(); }
    else if (w === 'msg') { if (m.inn) { V['typ' + m.thread] = 0; ring(m); } if (on()) { soon(); if (m.thread === V.sel) { clearTimeout(mt); mt = setTimeout(() => loadMsgs(), 40); } } else if (m.inn || !m.name) { clearTimeout(st); st = setTimeout(() => A('GET', '/threads?size=10').then(d => badge(d.badge)).catch(() => { }), 300); } }
  };
  function ring(m) { if (m.kind || (on() && m.thread === V.sel && document.hasFocus())) return; try { window.sfx && sfx('msg'); } catch (e) { } if (!on()) CP.toast(`Zalo, ${m.name}: ${m.text}`); }
  addEventListener('focus', () => { if (on()) { soon(10); if (V.sel) loadMsgs(); } }); setInterval(() => { if (on() && !document.hidden) { loadList(); if (V.sel) loadMsgs(); } }, 30000);
  addEventListener('resize', () => { if (on()) { info(); head(); } });

  async function open(host) { if (!host.firstElementChild) shell(host); if (V.s) { list(); right(); if (V.sel && V.loaded) paint(true); } else { $id('zlL').innerHTML = CP.skel(7); $id('zlL')._e = 1; } await state(); right(); await loadList(); if (V.sel) loadMsgs(); }
  function mount() { if ($id('adm-zalo')) return $id('adm-zalo'); const d = document.createElement('div'); d.className = 'adm-sub'; d.id = 'adm-zalo'; const r = $id('adm-sup') || $id('adm-users'); r.after(d); return d; }
  const prev = window.admShow; window.admShow = admShow = async function (s) { const h = mount(); if (s !== 'zalo') return prev.apply(this, arguments); await prev.apply(this, arguments).catch?.(() => { }); await open(h); try { renderAdmTabs(); } catch (e) { } };
  const g0 = window.go; window.go = go = function (tab) { if (tab === 'zalo') { if (!allow()) return g0.call(this, 'shop'); if (ME.role === 'admin') return g0.call(this, 'admin', 'zalo'); let v = $id('view-zalo'); if (!v) { v = document.createElement('section'); v.className = 'view'; v.id = 'view-zalo'; $id('view-shop').after(v); const d = document.createElement('div'); d.className = 'adm-sub active'; d.id = 'adm-zalo'; v.appendChild(d); } } const r = g0.apply(this, arguments); document.body.classList.toggle('on-zl', tab === 'zalo'); if (tab === 'zalo') { try { history.replaceState(null, '', '#zalo'); } catch (e) { } open($id('adm-zalo')); } return r; };
  const boot = () => { if (allow()) A('GET', '/threads?size=10').then(d => badge(d.badge)).catch(() => { }); }; setTimeout(boot, 2500);
})();
