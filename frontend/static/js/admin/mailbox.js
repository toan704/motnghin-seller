'use strict';
(function () {
  const CP = window.CP, MK = window.MK, esc = CP.esc, ic = CP.ic, num = CP.num, K = '#admin/marketing/thu', $id = i => document.getElementById(i), P = '/api/admin/mailbox', A = (m, u, b) => CP.api(m, P + u, b), p2 = n => String(n).padStart(2, '0');
  const FD = [['all', 'Tất cả', 'mail'], ['inbox', 'Khách gửi tới', 'inbox'], ['wait', 'Cần phản hồi', 'reply'], ['sent', 'Đã gửi', 'send']];
  const NONE = { all: 'Chưa có thư nào', inbox: 'Chưa có khách nào gửi thư tới', wait: 'Đã phản hồi hết', sent: 'Chưa gửi thư nào' };
  const V = window.MB = { s: null, f: 'all', acc: 0, run: 0, lot: 0, q: '', all: false, top: 0, back: false, rows: [], total: 0, ck: new Set(), pick: false, sel: 0, peer: '', auto: false, d: null, files: [], n: 0 };
  let dr = {}; try { dr = JSON.parse(localStorage.getItem('mb_draft') || '{}'); } catch (e) { }
  const draft = (id, t) => { if (!id) return; if (t) dr[id] = t; else delete dr[id]; try { localStorage.setItem('mb_draft', JSON.stringify(dr)); } catch (e) { } };
  let rt = null; const nude = h => h.replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim(), has0 = r => !!r && (r.text() || /<img/.test(r.html())), full0 = () => has0(rt);
  const up = async f => ({ name: f.name || 'anh.png', size: f.size, data: await MK.b64(f) }), on = () => MK.on('thu') && !!$id('mbL'), wide = () => matchMedia('(min-width: 901px)').matches;
  const D = t => new Date(t * 1000), hm = t => `${p2(D(t).getHours())}:${p2(D(t).getMinutes())}`, dm = t => `${p2(D(t).getDate())}/${p2(D(t).getMonth() + 1)}`, now = () => new Date(), ds = t => D(t).toDateString();
  const when = t => ds(t) === now().toDateString() ? hm(t) : D(t).getFullYear() === now().getFullYear() ? dm(t) : `${dm(t)}/${D(t).getFullYear() % 100}`, day = t => ds(t) === now().toDateString() ? 'Hôm nay' : ds(t) === new Date(Date.now() - 864e5).toDateString() ? 'Hôm qua' : `${dm(t)}/${D(t).getFullYear()}`;
  const size = b => b > 1048576 ? (b / 1048576).toFixed(1).replace('.', ',') + ' MB' : Math.max(1, Math.round(b / 1024)) + ' KB', im = f => /^image\/(png|jpe?g|gif|webp)$/.test(f.type);
  const ib = (k, i, t, c) => `<button type="button" class="sp-ib ${c || ''}" data-k="${k}" aria-label="${t}" data-tip="${t}">${ic(i, 17)}</button>`;
  const link = s => esc(s).replace(/(https?:\/\/[^\s<]+[^\s<.,;:!?)\]])/g, '<a href="$1" data-tap-ok target="_blank" rel="noopener noreferrer">$1</a>').replace(/\n/g, '<br>'), err = e => { if (!e.net) CP.fail(e); };

  function shell(h) {
    h.innerHTML = `<div class="sp sp-a zl mbx" id="mbA"><aside class="sp-l"><div class="sp-lh"><div class="sp-sr"><input class="inp no-ico" id="mbQ" type="text" placeholder="Tìm tên, email, nội dung" aria-label="Tìm trong thư" autocomplete="off" value="${esc(V.q)}"><button type="button" class="sp-ib sp-nb" data-k="new" aria-label="Soạn thư" data-tip="Soạn thư">${ic('plus', 18)}</button></div><div class="zl-fl" id="mbB"></div><div class="mb-ft" id="mbF"></div></div><div id="mbW"></div><div class="sp-list" id="mbL"></div></aside><section class="sp-r" id="mbR"></section></div>`;
    const a = $id('mbA'), l = $id('mbL'); let pt = 0, hold = 0;
    const rm = n => { const r = V.rows.find(x => x.id === +n.dataset.t); if (!r || V.pick) return; CP.menuPop(n, [r.unread ? { a: 'read', t: 'Đánh dấu đã đọc', i: 'mail-open' } : { a: 'unread', t: 'Đánh dấu chưa đọc', i: 'mail' }, { a: 'pick', t: 'Chọn nhiều', i: 'list-checks' }, { a: 'delete', t: 'Xóa', i: 'trash-2', danger: true }], k => { if (k === 'pick') { V.pick = true; V.ck = new Set([r.id]); list(); } else act([r.id], k); }); };
    l.addEventListener('scroll', () => { if (l.scrollTop + l.clientHeight > l.scrollHeight - 400) more(); }, { passive: true });
    l.addEventListener('pointerover', e => { const r = e.target.closest('.sp-i'); clearTimeout(pt); if (r && e.pointerType === 'mouse') pt = setTimeout(() => ahead(+r.dataset.t), 90); });
    l.addEventListener('contextmenu', e => { const n = e.target.closest('.sp-i'); if (n) { e.preventDefault(); rm(n); } }); l.addEventListener('touchstart', e => { const n = e.target.closest('.sp-i'); clearTimeout(hold); if (n) hold = setTimeout(() => rm(n), 450); }, { passive: true }); ['touchend', 'touchmove', 'touchcancel'].forEach(t => l.addEventListener(t, () => clearTimeout(hold), { passive: true }));
  }
  const accs = () => (V.s ? V.s.accounts : []), mail = i => (accs().find(a => a.id === i) || {}).email || '', cnt = k => !V.s ? 0 : k === 'inbox' ? V.s.counts.unread : k === 'wait' ? V.s.counts.wait : 0, flt = () => V.run || V.lot || V.acc || V.q;
  const FL = () => [['run', 'Đợt gửi', 'send', 'Mọi đợt gửi', V.s.runs.map(x => [x.id, x.name, num(x.n)])], ['lot', 'Lô email', 'tag', 'Mọi lô', V.s.lots.map(x => [x.id, x.name, num(x.n)])], ['acc', 'Gmail nhận', 'mail', 'Mọi Gmail', accs().map(a => [a.id, a.email])]], has = x => x[4].length > (x[0] === 'acc' ? 1 : 0);
  const cmb = k => { if (k === 'f') return { id: 'f', t: 'Mục thư', i: FD.find(x => x[0] === V.f)[2], plain: 1, items: FD.map(([k, t]) => [k, t, cnt(k) ? num(cnt(k)) : '']) }; const x = FL().find(q => q[0] === k); return { id: k, t: x[1], i: x[2], items: [[0, x[3]], ...x[4]] }; };
  const fmenu = at => { const L = FL().filter(has), one = k => CP.comboPop(at, cmb(k), V[k], v => { V[k] = +v; again0(); }); if (L.length === 1) one(L[0][0]); else CP.menuPop(at, L.map(x => ({ a: x[0], t: x[1], i: x[2] })), k => setTimeout(() => one(k), 0)); };
  const tell = n => { if (n !== V.n) { V.n = n; if (window.renderRail) renderRail(); } MK.mails(n); }; window.mailNav = () => V.n || 0;

  const acts = un => (un ? ib('read', 'mail-open', 'Đánh dấu đã đọc') : ib('unread', 'mail', 'Đánh dấu chưa đọc')) + ib('delete', 'trash-2', 'Xóa', 'bad');
  const isCur = r => !!V.sel && (r.id === V.sel || r.peer === V.peer);
  const row = r => { const df = dr[r.peer] ? nude(dr[r.peer]) || 'Ảnh' : ''; return `<button type="button" class="sp-i ${r.unread > 0 ? 'un' : ''}" data-t="${r.id}" data-p="${esc(r.peer)}">${V.pick ? '<span class="mb-ck"><input type="checkbox" class="cb" tabindex="-1" aria-label="Chọn"></span>' : ''}<span class="zl-fc">${gav(r.pic || '', 40, r.name || r.peer)}</span><span class="sp-ib2"><span class="sp-i1"><b class="ellip" data-noi18n>${esc(r.name || r.peer)}</b><span class="sp-tm tnum">${when(r.last_at)}</span></span><span class="sp-i3"><span class="sp-pv">${df ? `<em>Bản nháp: </em><span data-noi18n>${esc(df)}</span>` : r.last_self ? `<span class="muted">Bạn: </span><span data-noi18n>${esc(r.subject)}</span>` : `<span data-noi18n>${esc(r.last_text || r.subject)}</span>`}</span>${r.unread > 0 ? `<i class="sp-un tnum">${r.unread > 99 ? '99+' : r.unread}</i>` : ''}</span></span></button>`; };
  function bar() {
    const b = $id('mbB'); if (!b || !V.s) return; const c = V.all ? V.total : V.ck.size, un = V.all || V.rows.some(x => V.ck.has(x.id) && x.unread), F = FL(), act1 = F.filter(x => V[x[0]]), every = !V.all && V.total > V.rows.length && c && c === V.rows.length;
    kit.put(b, V.pick ? `<label class="cp-hit" data-tap-ok><input type="checkbox" class="cb" id="mbCk" aria-label="Chọn tất cả"></label><span class="tnum">${c ? `Đã chọn ${num(c)}` : 'Chọn thư'}</span>${every ? `<button type="button" class="cp-link" data-k="every">Cả ${num(V.total)}</button>` : ''}<span class="cp-fill"></span>${c ? acts(un) : ''}<button type="button" class="cp-link" data-k="pick">Xong</button>` : `${CP.combo(cmb('f'), V.f)}${F.some(has) ? ib('filter', 'list-filter', 'Lọc theo đợt gửi, lô, Gmail', act1.length ? 'on' : '') : ''}${ib('pick', 'list-checks', 'Chọn nhiều')}`);
    const k = $id('mbCk'); if (k) k.checked = c > 0 && c >= V.rows.length;
    kit.put($id('mbF'), act1.map(x => `<button type="button" class="mb-cp" data-off="${x[0]}" aria-label="Bỏ lọc ${x[1]}">${ic(x[2], 13)}<span data-noi18n>${esc((x[4].find(q => q[0] === V[x[0]]) || [0, ''])[1])}</span>${ic('x', 13)}</button>`).join(''));
    const bad = accs().filter(a => a.error && a.can); kit.put($id('mbW'), bad.length ? `<div class="zl-warn">${ic('circle-alert', 15)}<span>${bad.length === 1 ? `<span data-noi18n>${esc(bad[0].email)}</span>: <span>${esc(bad[0].error)}</span>` : `<span>${num(bad.length)} Gmail chưa đọc được thư</span>`}</span><button type="button" class="cp-link" data-k="gm">Xem</button></div>` : ''); tell(V.s.counts.unread);
  }
  const marks = () => { const b = $id('mbL'); if (b) b.querySelectorAll('.sp-i').forEach(n => { const i = +n.dataset.t, ck = V.pick && (V.all || V.ck.has(i)), c = n.querySelector('.cb'); n.classList.toggle('on', V.pick ? ck : !!V.sel && (i === V.sel || n.dataset.p === V.peer)); if (c && c.checked !== ck) c.checked = ck; }); };
  function list() {
    const b = $id('mbL'); if (!b || !V.s) return; bar();
    if (!V.rows.length) { b.innerHTML = flt() ? CP.empty('Không tìm thấy thư nào', '') : !accs().length ? CP.empty('Chưa có Gmail nào', 'Thêm Gmail để gửi và nhận thư ở đây.', `<button type="button" class="btn btn-ghost" data-k="gm">${ic('mail', 16)}<span>Thêm Gmail</span></button>`) : CP.empty(NONE[V.f], ''); b._e = 1; return; }
    if (b._e) { b.innerHTML = ''; b._e = 0; } patch(b, V.rows.map(r => ['p' + r.peer, row(r)])); marks();
  }
  function patch(box, L) {
    const old = new Map([...box.children].filter(n => n._k).map(n => [n._k, n])); let at = box.firstElementChild; while (at && !at._k) { const x = at; at = at.nextElementSibling; x.remove(); }
    for (const [k, h] of L) { let n = old.get(k); old.delete(k); if (!n || n._h !== h) { const t = document.createElement('template'); t.innerHTML = h; const x = t.content.firstElementChild; x._k = k; x._h = h; if (n) { if (n === at) at = x; n.replaceWith(x); } n = x; } if (n === at) at = at.nextElementSibling; else box.insertBefore(n, at); }
    old.forEach(n => n.remove());
  }
  let g = 0, wait = false; const FC = {}, qs = x => new URLSearchParams({ f: V.f, acc: V.acc, run: V.run, lot: V.lot, q: V.q, ...x });
  async function load(top) {
    const k = ++g; try {
      const [d, s] = await Promise.all([A('GET', '/threads?' + qs({ size: top ? 50 : Math.min(400, Math.max(50, V.rows.length)) })), A('GET', '/state')]); if (k !== g) return; V.rows = d.rows; V.total = d.total; V.s = s; if (!flt()) FC[V.f] = { rows: d.rows.slice(0, 50), total: d.total };
      const h = new Set(d.rows.map(r => r.id)); V.ck.forEach(i => h.has(i) || V.ck.delete(i)); if (V.acc && !mail(V.acc)) V.acc = 0; if (!on()) { tell(s.counts.unread); return; }
      const o = V.sel && V.peer && d.rows.find(r => r.peer === V.peer); if (o && o.id !== V.sel && !V.busy) { V.sel = o.id; url(o.id); again(); } list(); if (top && !V.sel) $id('mbL').scrollTop = 0; if (wide() && !V.sel && !V.pick && V.rows.length && !inUrl()) sel(V.rows[0].id, 'auto');
    } catch (e) { if (k === g) err(e); }
  }
  async function more() { if (wait || !V.rows.length || V.rows.length >= V.total) return; wait = true; const k = g; try { const d = await A('GET', '/threads?' + qs({ before: V.rows[V.rows.length - 1].id, size: 50 })), h = new Set(V.rows.map(r => r.peer)); if (k === g) { V.rows = V.rows.concat(d.rows.filter(r => !h.has(r.peer))); if (!d.rows.length) V.total = V.rows.length; if (on()) list(); } } catch (e) { err(e); } wait = false; }
  let lt = 0; const soon = (ms = 150) => { clearTimeout(lt); lt = setTimeout(() => { if (on()) load(); else A('GET', '/state').then(s => { V.s = s; tell(s.counts.unread); }).catch(() => { }); }, ms); };

  const rich = m => /<(table|img|style|a|b|strong|i|em|u|ul|ol|font|h[1-6])\b|style\s*=/i.test(m.html || '');
  const frame = id => `<iframe data-m="${id}" sandbox="allow-same-origin allow-popups allow-popups-to-escape-sandbox" scrolling="no" aria-label="Nội dung thư"></iframe>`;
  const doc = h => `<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' https: data:; style-src 'unsafe-inline'; font-src https:"><meta name="referrer" content="no-referrer"><base target="_blank"><style>html,body{margin:0;background:#fff;color:#1c1c1e;font:14px/22px system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-wrap:anywhere}body{padding:1px 0}img{max-width:100%;height:auto}table{max-width:100%}a{color:#c2410c}pre{white-space:pre-wrap}</style><body>${h}`;
  const files = m => { const F = m.files.filter(f => !f.inline), I = F.filter(im), O = F.filter(f => !im(f)), u = f => `${P}/files/${m.id}/${f.n}`; return (I.length ? `<div class="sp-imgs n${Math.min(3, I.length)}">${I.map(f => `<button type="button" class="sp-img" data-im="${u(f)}" aria-label="Xem ảnh ${esc(f.name)}"><img src="${u(f)}" alt="" loading="lazy"></button>`).join('')}</div>` : '') + O.map(f => `<a class="sp-file" href="${u(f)}?dl=1" download>${ic('file-text', 15)}<span class="ellip" data-noi18n>${esc(f.name)}</span><small class="tnum muted">${size(f.size)}</small>${ic('download', 13)}</a>`).join(''); };
  function one(m, i, L) {
    const nx = L[i + 1], pv = L[i - 1], end = !nx || !!nx.self !== !!m.self || nx.at - m.at > 300 || ds(nx.at) !== ds(m.at), sj = m.subject && (!pv || pv.subject !== m.subject) ? m.subject : '', c = rich(m), me = V.d.acc.email;
    const st = m.status === 'sending' ? `<span class="zl-st">${ic('loader-circle', 12)}Đang gửi</span>` : m.status === 'failed' ? `<span class="bad">${esc(m.error || 'Chưa gửi được')}</span><button type="button" class="cp-link" data-again="${m.id}">Gửi lại</button>` : '';
    const body = `${sj ? `<b class="mb-sj" data-noi18n>${esc(sj)}</b>` : ''}${c ? frame(m.id) : m.text ? `<div class="sp-t" data-noi18n>${link(m.text)}</div>` : ''}`;
    return `<div class="sp-mg ${m.self ? 'me' : 'ot has-av'} ${end ? '' : 'zl-mid'}" data-g="${m.id}">${m.self ? '' : `<span class="sp-ma">${end ? gav((V.d.user || {}).picture || '', 28, V.d.thread.name || V.peer) : ''}</span>`}<div class="sp-bub ${c ? 'mb-bx' : ''}">${body}${files(m)}</div>${m.id === 'tmp' ? '' : `<button type="button" class="sp-rb" data-menu="${m.id}" aria-label="Thao tác với thư">${ic('ellipsis', 15)}</button>`}${end || st ? `<div class="sp-mm"><span class="tnum">${hm(m.at)}</span>${m.self && m.addr && m.addr !== me ? `<span class="zl-by" data-noi18n>${gav('', 16, m.addr)}${esc(m.addr)}</span>` : ''}${st}</div>` : ''}</div>`;
  }
  function head() {
    const h = $id('mbH'); if (!h) return; const r = V.rows.find(isCur), t = V.d ? V.d.thread : r; if (!t) return; const a = V.d ? V.d.acc.email : mail(t.acc_id);
    kit.put(h, `<button type="button" class="bkb sp-back" data-k="back" aria-label="Quay lại">${ic('arrow-left', 18)}</button>${gav((V.d && V.d.user || {}).picture || t.pic || '', 36, t.name || t.peer)}<div class="sp-ho"><div class="sp-h1"><span class="ellip" data-noi18n>${esc(t.name || t.peer)}</span></div><div class="sp-h2 muted"><span class="ellip" data-noi18n>${esc(t.peer)}</span></div></div>${a ? `<div class="zl-me" data-tip="Thư đi và về ở Gmail này">${gav('', 24, a)}<span class="ellip" data-noi18n>${esc(a)}</span></div>` : ''}<div class="zl-ha">${ib('info', 'info', 'Đợt gửi, lô, khách trên web')}${acts(0)}</div>`);
  }
  function paint(stick) {
    const M = $id('mbM'); if (!M || !V.d) return; const near = M.scrollHeight - M.scrollTop - M.clientHeight < 140, L = [], X = V.d.msgs; X.forEach((m, i) => { if (!i || ds(X[i - 1].at) !== ds(m.at)) L.push(['d' + ds(m.at), `<div class="sp-day ckp"><span>${day(m.at)}</span></div>`]); L.push([m.id, one(m, i, X)]); });
    patch(M, L); frames(); if (stick || near) V.low = true; if (V.low) end();
  }
  const end = () => { const M = $id('mbM'), l = M && M.querySelector('.sp-mg:last-child'); if (!l) return; M.scrollTop = Math.min(M.scrollHeight, l.offsetHeight > M.clientHeight - 40 ? l.offsetTop - M.offsetTop - 44 : 1e9); };
  function frames() {
    $id('mbM').querySelectorAll('iframe').forEach(f => { if (f._d) return; f._d = 1; const m = msgOf(f.dataset.m); if (!m) return; const fit = () => { const b = f.contentDocument && f.contentDocument.body; if (!b) return; const h = Math.max(24, b.scrollHeight + 2) + 'px'; if (f.style.height !== h) { f.style.height = h; if (V.low) end(); } }; f.onload = () => { fit(); try { new ResizeObserver(fit).observe(f.contentDocument.body); } catch (e) { } }; f.srcdoc = doc(m.html); });
  }
  ['wheel', 'touchmove'].forEach(t => document.addEventListener(t, e => { if (V.low && e.target.closest && e.target.closest('#mbM')) V.low = false; }, { passive: true, capture: true }));
  function right() {
    const r = $id('mbR'); if (!r) return; $id('mbA').classList.toggle('r', !!V.sel); if (!V.sel) { r._t = ''; r.innerHTML = `<div class="zl-none">${ic('mail', 30)}<b>Chọn một người</b></div>`; return; }
    if (r._t !== V.sel + '') { r._t = V.sel + ''; r.innerHTML = '<div class="sp-h" id="mbH"></div><div class="sp-m" id="mbM"></div><div class="mb-r" id="mbC"></div>'; rt = null; } head(); foot();
  }
  function foot() {
    const b = $id('mbC'), d = V.d; if (!b || !d) return;
    if (!d.acc.ok) { kit.put(b, '<p class="muted mb-no">Gmail nhận thư này đã gỡ hoặc chưa có mật khẩu ứng dụng nên không phản hồi được.</p>'); return; }
    if (!V.ed) { kit.put(b, `<div class="mb-r0"><button type="button" class="btn btn-primary" data-k="reply">${ic('reply', 16)}<span>Phản hồi</span></button><button type="button" class="btn btn-ghost" data-k="fwd">${ic('forward', 16)}<span>Chuyển tiếp</span></button></div>`); return; }
    if ($id('mbX')) return;
    b._kh = ''; kit.put(b, `<p class="mb-to">${ic('reply', 14)}<span>Đến <b data-noi18n>${esc(d.thread.peer)}</b></span><span class="muted">từ <span data-noi18n>${esc(d.acc.email)}</span></span></p><div id="mbX"></div><div class="mb-r1">${ib('quick', 'zap', 'Câu mẫu')}<span class="cp-fill"></span><button type="button" class="btn btn-ghost no" data-k="drop">${ic('x', 16)}<span>Hủy</span></button><button type="button" class="btn btn-primary" id="mbS" data-k="send">${ic('send', 16)}<span>Gửi</span></button></div>`);
    let t = 0; const p = V.peer; rt = RT($id('mbX'), { html: dr[V.peer] || '', files: V.files, skip: ['code', 'wipe'], label: 'Nội dung phản hồi', ph: 'Nhập nội dung', send, upload: up, change: () => { ready(); clearTimeout(t); t = setTimeout(() => { if (p === V.peer) keep(); }, 300); } }); ready();
  }
  const url = (id, push) => { try { history[push ? 'pushState' : 'replaceState'](null, '', K + (id ? '/' + id : '')); } catch (e) { } };
  const MEM = new Map(), mem = d => { MEM.delete(d.thread.peer); MEM.set(d.thread.peer, d); if (MEM.size > 60) MEM.delete(MEM.keys().next().value); }, ahead = async id => { const r = V.rows.find(x => x.id === id); if (!r || MEM.has(r.peer) || isCur(r)) return; try { mem(await A('GET', `/threads/${id}?read=0`)); } catch (e) { } };
  async function sel(id, how) {
    if (V.sel === id) { if (V.auto) { V.auto = false; act([id], 'read', 1); } return; }
    keep(); rt = null; const r = V.rows.find(x => x.id === id), first = !V.sel; if (first) V.top = $id('mbL').scrollTop; V.auto = how === 'auto'; if (how !== 'url' && how !== 'auto') { const p = first && !how && !wide(); url(id, p); if (p) V.back = true; }
    V.sel = id; V.peer = r ? r.peer : ''; V.files = []; V.ed = !!dr[V.peer]; V.low = false; V.d = r ? MEM.get(r.peer) || null : null; if (r && r.unread && !V.auto) { r.unread = 0; if (V.s) V.s.counts.unread = Math.max(0, V.s.counts.unread - 1); } right(); list(); if (V.d) paint(true);
    try { const d = await A('GET', '/threads/' + id + (V.auto ? '?read=0' : '')); mem(d); if (V.sel !== id) return; const n = V.d ? V.d.msgs.length : 0; V.d = d; V.peer = d.thread.peer; if (dr[V.peer]) V.ed = true; right(); paint(n !== d.msgs.length); marks(); } catch (e) { if (V.sel === id) { url(0); close(); err(e); } }
  }
  async function again() { const id = V.sel; if (!id) return; try { const d = await A('GET', `/threads/${id}${document.hidden || V.auto ? '?read=0' : ''}`); if (V.sel !== id || !V.d || V.busy) return; V.d = d; mem(d); right(); paint(); } catch (e) { } }
  const keep = () => { if ($id('mbX') && rt && V.sel && V.peer) draft(V.peer, full0() ? rt.html() : ''); };
  const leave = () => { if (V.back) { V.back = false; history.back(); } else { url(0); close(); } };
  function close() { keep(); rt = null; V.ed = false; V.sel = 0; V.peer = ''; V.d = null; V.files = []; V.back = false; if (!$id('mbL')) return; right(); list(); if (!wide()) $id('mbL').scrollTop = V.top; }
  const ready = () => { const b = $id('mbS'); if (b) b.disabled = !!V.busy || !rt || rt.busy() || !(full0() || rt.files.length); };
  function edit() { if (!V.d || !V.d.acc.ok) return; V.ed = true; foot(); V.low = true; end(); if (rt && matchMedia('(hover: hover)').matches) rt.focus(); }
  const shutEd = () => { rt = null; V.ed = false; V.files = []; const c = $id('mbC'); if (c) { c.innerHTML = ''; c._kh = ''; } foot(); };
  async function send() {
    const id = V.sel, p = V.peer, r0 = rt; if (V.busy || !r0 || !V.d || r0.busy()) return; const html = r0.html(), text = r0.text(), F = r0.files.slice(); if (!has0(r0) && !F.length) return; V.busy = 1; V.auto = false; ready(); r0.off(true);
    const tmp = { id: 'tmp', self: 1, addr: V.d.acc.email, name: '', text, html, quote: '', files: [], status: 'sending', at: Date.now() / 1000, subject: (V.d.msgs[V.d.msgs.length - 1] || {}).subject }; V.d.msgs.push(tmp); paint(true);
    try { const r = await A('POST', `/threads/${id}/send`, { html, files: F.map(f => ({ name: f.name, data: f.data })) }); draft(p, ''); r.msg.subject = tmp.subject; if (V.sel === id && V.d) { V.d.msgs = V.d.msgs.filter(m => m !== tmp && m.id !== r.msg.id).concat(r.msg); shutEd(); paint(true); } if (r.msg.status !== 'sent') CP.toast(r.msg.error, true); else if (V.sel !== id) CP.toast('Đã gửi'); }
    catch (e) { if (V.sel === id && V.d) { V.d.msgs = V.d.msgs.filter(m => m !== tmp); paint(); r0.off(false); } else draft(p, html); CP.fail(e); }
    V.busy = 0; if (V.sel) { ready(); again(); } soon(80);
  }
  function view(m) { const x = CP.modal('mb-vw', `${CP.mhdr(`<span data-noi18n>${esc(m.subject || '')}</span>`)}<div class="modal-body"><p class="muted"><span data-noi18n>${esc(m.addr)}</span>, <span class="tnum">${hm(m.at)} ${dm(m.at)}</span></p><iframe sandbox="allow-same-origin allow-popups allow-popups-to-escape-sandbox" aria-label="Nội dung thư"></iframe></div><div class="cp-mf"><span class="cp-fill"></span><button type="button" class="btn btn-ghost" id="mvF">${ic('forward', 16)}<span>Chuyển tiếp</span></button></div>`), f = x.q('iframe'), fit = () => { const b = f.contentDocument && f.contentDocument.body; if (b) f.style.height = Math.max(60, b.scrollHeight + 4) + 'px'; }; f.onload = () => { fit(); try { new ResizeObserver(fit).observe(f.contentDocument.body); } catch (e) { } }; f.srcdoc = doc((m.html || link(m.text)) + (m.quote || '')); x.q('#mvF').onclick = () => { x.close(true); compose(m); }; }
  function info(at) {
    const { thread: th, contact: c, lots: L, run, user: u, acc } = V.d, r = (i, h) => `<div class="zl-ir">${ic(i, 16)}<span>${h}</span></div>`, lk = (a, i, n) => `<button type="button" class="cp-link" data-${a}="${i}" data-noi18n>${esc(n)}</button>`;
    const el = CP.pop(at, `<div class="mb-if">${r('mail', `Gmail nhận <b data-noi18n>${esc(acc.email || 'đã gỡ')}</b>`)}${c && c.email !== th.peer ? r('user', `Thư gửi tới <b data-noi18n>${esc(c.email)}</b>`) : ''}${run ? r('send', `Đợt gửi ${lk('run', run.id, run.name)}`) : ''}${L.length ? r('tag', `Lô ${L.map(l => lk('lot', l.id, l.name)).join(', ')}`) : ''}${u ? r('user', `Khách trên web <b data-noi18n>${esc(u.full_name || u.username)}</b>`) : ''}${c && c.status === 'unsubscribed' ? r('ban', 'Đã hủy nhận thư quảng cáo') : ''}</div>`, 'cp-menu-pop'); if (el) el.addEventListener('click', e => { const a = e.target.closest('[data-run]'), b = e.target.closest('[data-lot]'); if (a) { CP.closePop(); MK.openRun(+a.dataset.run); } else if (b) { CP.closePop(); MK.go('kho', { lot: b.dataset.lot }); } });
  }
  const Q = (m, u, b) => CP.api(m, '/api/zalo/quick' + u, b);
  function quick(at) {
    const L = V.s.quick, el = CP.pop(at, `<div class="zl-qk">${L.map(x => `<div class="zl-qi"><button type="button" class="zl-qt" data-q="${x.id}"><b data-noi18n>${esc(x.title)}</b><span class="ellip" data-noi18n>${esc(x.text)}</span></button><button type="button" class="cp-act" data-e="${x.id}" aria-label="Sửa mẫu" data-tip="Sửa">${ic('pen-line', 14)}</button></div>`).join('') || '<p class="muted">Lưu câu hay dùng để phản hồi nhanh.</p>'}<button type="button" class="btn btn-ghost" data-e="0">${ic('plus', 16)}<span>Thêm mẫu</span></button></div>`, 'cp-menu-pop'); if (!el) return;
    el.addEventListener('click', e => { const q = e.target.closest('[data-q]'), d = e.target.closest('[data-e]'); if (!q && !d) return; const x = L.find(i => i.id === +(q ? q.dataset.q : d.dataset.e)); CP.closePop(); if (!q) return qedit(x); if (rt) rt.put(x.text.replace(/\{ten\}/g, V.d.thread.name)); });
  }
  function qedit(x) {
    const m = MK.modal(x ? 'Sửa câu mẫu' : 'Thêm câu mẫu', `<div class="ed-f"><label for="mqT">Tên</label><input class="ed-in" id="mqT" maxlength="60" autocomplete="off" placeholder="Chào khách" value="${esc(x ? x.title : '')}"></div><div class="ed-f"><label for="mqX">Nội dung</label><textarea class="ed-in" id="mqX" rows="6" maxlength="2000">${esc(x ? x.text : rt && $id('mbX') ? rt.text() : '')}</textarea></div>`, MK.foot('mqO', 'check', 'Lưu', x ? `<button type="button" class="btn btn-ghost no" id="mqD">${ic('trash-2', 16)}<span>Xóa</span></button>` : ''), 'mb-md'), b = m.q('#mqO'), done = r => { if (r) { V.s.quick = r.items; m.close(true); } };
    const sync = () => { b.disabled = !(m.q('#mqT').value.trim() && m.q('#mqX').value.trim()); }; sync(); m.box.addEventListener('input', sync); b.onclick = () => MK.busy(b, async () => done(await CP.act(() => Q('POST', '', { id: x && x.id, title: m.q('#mqT').value, text: m.q('#mqX').value }), 'Đã lưu'))); if (x) m.q('#mqD').onclick = async () => done(await CP.act(() => Q('DELETE', '/' + x.id), 'Đã xóa'));
  }
  const NEW = { get: () => { try { return JSON.parse(localStorage.getItem('mb_new') || 'null'); } catch (e) { return null; } }, put: x => { try { x ? localStorage.setItem('mb_new', JSON.stringify(x)) : localStorage.removeItem('mb_new'); } catch (e) { } } };
  function compose(fw) {
    const nd = fw ? null : NEW.get();
    const L = accs().filter(a => a.can); if (!L.length) { CP.toast('Chưa có Gmail nào để gửi', true); return; } let from = fw ? V.d.thread.acc_id : V.acc || L[0].id; if (nd && nd.from) from = nd.from; if (!L.some(a => a.id === from)) from = L[0].id; let w = null;
    const cb = () => CP.combo({ id: 'from', t: 'Gửi từ', i: 'mail', plain: 1, items: L.map(a => [a.id, a.email]) }, from), had = fw ? fw.files.filter(f => !f.inline) : [];
    const m = MK.modal(fw ? 'Chuyển tiếp thư' : 'Soạn thư', `<div class="ed-f"><label>Gửi từ</label><span id="mcG">${cb()}</span></div><div class="ed-f"><label for="mcT">Đến</label><input class="ed-in" id="mcT" type="email" inputmode="email" autocomplete="off" spellcheck="false" placeholder="ten@gmail.com"></div><div class="ed-f"><label for="mcS">Tiêu đề</label><input class="ed-in" id="mcS" maxlength="300" autocomplete="off" value="${fw ? esc('Fwd: ' + V.d.thread.subject) : ''}"></div><div id="mcX"></div>${fw ? `<p class="mk-h">Thư của <span data-noi18n>${esc(fw.name || fw.addr)}</span>${had.length ? ` và ${num(had.length)} tệp` : ''} được gửi kèm bên dưới.</p>` : ''}`, MK.foot('mcOk', 'send', 'Gửi'), 'mb-md mb-co'), q = m.q, b = q('#mcOk');
    let nt2 = 0; const note = () => { if (fw) return; clearTimeout(nt2); nt2 = setTimeout(() => { const x = { from, to: q('#mcT').value.trim(), subject: q('#mcS').value, html: w.text() || /<img/.test(w.html()) ? w.html() : '' }; NEW.put(x.to || x.subject || x.html ? x : null); }, 250); }, sync = () => { b.disabled = !w || w.busy() || !(q('#mcT').value.trim() && q('#mcS').value.trim() && (fw || w.text() || w.files.length || /<img/.test(w.html()))); }; if (nd) { q('#mcT').value = nd.to || ''; q('#mcS').value = nd.subject || ''; } w = RT(q('#mcX'), { html: nd && nd.html || '', skip: ['code', 'wipe'], ph: 'Nội dung', change: () => { sync(); note(); }, upload: up }); sync(); m.box.addEventListener('input', () => { sync(); note(); }); m.onClose = () => { clearTimeout(nt2); if (!fw) NEW.put(null); }; m.dirty = () => !!(w.text() || w.files.length);
    m.box.addEventListener('click', e => { const c = e.target.closest('[data-cb]'); if (c) CP.comboPop(c, { items: L.map(a => [a.id, a.email]) }, from, v => { from = +v; q('#mcG').innerHTML = cb(); }); });
    b.onclick = () => MK.busy(b, async () => { const r = await CP.act(() => A('POST', '/compose', { acc: from, to: q('#mcT').value, subject: q('#mcS').value, html: w.html(), fwd: fw ? fw.id : 0, files: w.files.map(f => ({ name: f.name, data: f.data })) })); if (!r) return; m.close(true); r.msg.status === 'sent' ? CP.toast('Đã gửi') : CP.toast(r.msg.error, true); if (r.msg.status !== 'sent' && on()) sel(r.thread); load(); });
  }

  async function act(ids, a, one) {
    const every = !one && V.all && V.pick ? { all: true, f: V.f, acc: V.acc, run: V.run, lot: V.lot, q: V.q } : null, n = every ? V.total : ids.length;
    const run = async () => {
      if (a === 'delete') { const i = V.rows.findIndex(isCur), cur = V.sel && (every || ids.includes(V.sel)), nx = cur && wide() ? V.rows.slice(i + 1).concat(V.rows.slice(0, Math.max(0, i)).reverse()).find(r => !ids.includes(r.id)) : null; if (cur) { V.back = false; url(0); close(); } V.rows = every ? [] : V.rows.filter(r => !ids.includes(r.id)); V.total = Math.max(0, V.total - n); if (nx && !every) sel(nx.id, 'auto'); }
      else V.rows.forEach(r => { if (every || ids.includes(r.id)) r.unread = +(a === 'unread'); });
      if (a === 'unread' && V.sel && ids.includes(V.sel)) { if (wide()) V.auto = true; else leave(); } if (!one) { V.ck.clear(); V.all = V.pick = false; } if (on()) list(); if (await CP.act(() => A('POST', '/act', { ...(every || { ids }), act: a })) && a === 'delete') CP.toast('Đã xóa'); load();
    };
    if (a === 'delete') confirmBox({ title: n > 1 ? `Xóa thư với ${num(n)} người?` : 'Xóa thư với người này?', body: 'Thư gốc trong Gmail vẫn còn.', ok: 'Xóa', danger: true, onOk: run }); else run();
  }
  const msgOf = i => V.d && V.d.msgs.find(x => String(x.id) === String(i));
  function click(e) {
    const q = s => e.target.closest(s), k = q('[data-k]'), it = q('.sp-i'), cb = q('[data-cb]'), off = q('[data-off]'), mn = q('[data-menu]'), im1 = q('[data-im]'), ag = q('[data-again]');
    if (off) { V[off.dataset.off] = 0; return again0(); } if (cb) { CP.comboPop(cb, cmb('f'), V.f, v => folder(v)); return; }
    if (im1) { const m = CP.modal('zl-vw', `${kit.close('')}<img src="${esc(im1.dataset.im)}" alt="Ảnh trong thư">`); m.q('.icon-btn').onclick = () => m.close(true); return; }
    if (ag) { const m = msgOf(ag.dataset.again); m.status = 'sending'; m.error = ''; paint(); A('POST', `/msgs/${m.id}/retry`).then(r => { if (r.msg.status !== 'sent') CP.toast(r.msg.error, true); again(); }).catch(x => { CP.fail(x); again(); }); return; }
    if (mn) { const m = msgOf(mn.dataset.menu); CP.menuPop(mn, [...(m.quote ? [{ a: 'view', t: 'Xem kèm thư trước đó', i: 'mail-open' }] : []), { a: 'fwd', t: 'Chuyển tiếp', i: 'forward' }, ...(m.text ? [{ a: 'copy', t: 'Sao chép', i: 'copy' }] : [])], a => { if (a === 'view') view(m); else if (a === 'fwd') compose(m); else copyTxt(m.text); }); return; }
    if (k) {
      const a = k.dataset.k; if (a === 'new') return compose(); if (a === 'gm') return MK.go('gmail'); if (a === 'every') { V.all = true; bar(); return marks(); } if (a === 'filter') return fmenu(k); if (a === 'pick') { V.pick = !V.pick; V.ck.clear(); V.all = false; return list(); }
      if (a === 'quick') return quick(k); if (a === 'info') return V.d && info(k); if (a === 'sync') return sync(k); if (a === 'back') return leave(); if (a === 'reply') return edit(); if (a === 'fwd') return compose([...V.d.msgs].reverse().find(x => x.status === 'sent')); if (a === 'send') return send();
      if (a === 'drop') { const run = () => { draft(V.peer, ''); shutEd(); }; return full0() || rt && rt.files.length ? CP.askDrop(run) : run(); }
      return k.closest('#mbH') ? act([V.sel], a, 1) : act([...V.ck], a);
    }
    if (it) { const id = +it.dataset.t; if (!V.pick) return sel(id); if (V.all) { V.all = false; V.ck = new Set(V.rows.map(r => r.id)); } V.ck.has(id) ? V.ck.delete(id) : V.ck.add(id); marks(); bar(); }
  }
  const again0 = () => { V.ck.clear(); V.all = false; if (V.sel) { V.back = false; url(0); close(); } load(1); };
  const folder = f => { V.f = f; V.q = ''; $id('mbQ').value = ''; V.pick = V.all = false; V.ck.clear(); if (V.sel) { V.back = false; url(0); close(); } const c = FC[f]; if (c && !flt()) { V.rows = c.rows; V.total = c.total; list(); $id('mbL').scrollTop = 0; } else bar(); load(1); };
  let spin = 0; const calm = () => { clearTimeout(spin); const b = document.querySelector('#mkTools [data-k=sync]'); if (b) { b.disabled = false; b.classList.remove('spin'); } };
  async function sync(b) { if (b.disabled) return; b.disabled = true; b.classList.add('spin'); clearTimeout(spin); spin = setTimeout(calm, 60000); try { const r = await A('POST', '/sync'); if (!r.n) { calm(); load(); } } catch (e) { calm(); err(e); } }

  let nw = [], nt = 0; const pop = () => { const L = nw; nw = []; if (L.length === 1) CP.toast(`Thư mới, ${L[0].name}: ${L[0].text}`); else if (L.length) CP.toast(`${num(L.length)} thư mới`); };
  window.mailLive = m => {
    if (m.what === 'spam') { CP.toast(`${m.email} đang vào Spam, đã ngừng gửi`, true); if (MK.senders) MK.senders(); MK.load && MK.load(); return; }
    if (m.what === 'state' && MK.senders) MK.senders(); if (m.what === 'synced') { calm(); if (on()) load(); return; } if (m.peer) MEM.delete(m.peer);
    soon(m.what === 'new' ? 120 : 300); if (V.sel && on() && (!m.peer || m.peer === V.peer) && !V.busy) again();
    if (m.what === 'new' && !(on() && m.peer === V.peer && document.hasFocus())) { if (!nw.length) { try { window.sfx && sfx('msg'); } catch (e) { } } nw.push(m); clearTimeout(nt); nt = setTimeout(pop, nw.length > 1 ? 1200 : 500); }
  };
  setInterval(() => { if (on() && !document.hidden) soon(0); }, 25000);
  addEventListener('focus', () => { if (on()) { soon(10); if (V.sel && !V.busy) again(); } }); addEventListener('beforeunload', keep);
  const inUrl = () => +(/^#admin\/marketing\/thu\/(\d+)/.exec(location.hash) || [])[1] || 0, find = CP.debounce(v => { if (v === V.q) return; V.q = v; again0(); }, 200);
  MK.V.thu = {
    tools: () => ib('sync', 'refresh-cw', 'Làm mới'),
    dirty: () => { keep(); return !!(rt && rt.files.length); },
    async show(x) {
      const at = x && x.th || inUrl() || MK.th0; MK.th0 = 0; if (x && (x.run || x.lot)) { V.f = 'all'; V.q = ''; V.run = x.run || 0; V.lot = x.lot || 0; V.acc = 0; V.rows = []; } shell($id('mkMain')); V.sel = 0; V.peer = ''; V.d = null; V.files = []; V.back = false; V.ck.clear(); V.all = V.pick = false;
      right(); if (V.s) list(); else $id('mbL').innerHTML = CP.skel(8); if (at) { sel(at, 'open'); V.back = !!(x && x.th); } await load(!V.sel); if (NEW.get() && !document.querySelector('.mb-co')) compose();
    },
    soft: () => soon(0), nav() { const i = inUrl(); if (i && i !== V.sel) sel(i, 'url'); else if (!i && V.sel) close(); },
    input: e => { if (e.target.id === 'mbQ') find(e.target.value.trim()); }, click,
    change(e) { if (e.target.id === 'mbCk') { V.all = false; V.ck = new Set(e.target.checked ? V.rows.map(r => r.id) : []); marks(); bar(); } },
  };
  const prev = window.admShow; window.admShow = admShow = function (s) { keep(); if (s === 'mail') { try { history.replaceState(null, '', K); } catch (e) { } s = 'marketing'; S.adm = s; return prev.call(this, s); } return prev.apply(this, arguments); };
  setTimeout(() => { if (window.ME && ME.role === 'admin') soon(0); }, 2600);
})();
