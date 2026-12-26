'use strict';
(function () {
  const CP = window.CP, MK = window.MK, esc = CP.esc, ic = CP.ic, num = CP.num, K = '#admin/marketing/thu', $id = i => document.getElementById(i), P = '/api/admin/mailbox', A = (m, u, b) => CP.api(m, P + u, b), p2 = n => String(n).padStart(2, '0');
  const FD = [['all', 'Tất cả', 'mail'], ['inbox', 'Hộp thư đến', 'inbox'], ['wait', 'Cần phản hồi', 'reply'], ['sent', 'Đã gửi', 'send']];
  const NONE = { all: ['Chưa có thư nào', ''], inbox: ['Chưa có thư nào', 'Khách phản hồi là thư hiện ngay ở đây.'], wait: ['Đã phản hồi hết', ''], sent: ['Chưa gửi thư nào', ''] };
  const V = window.MB = { s: null, f: 'inbox', acc: 0, run: 0, lot: 0, q: '', all: false, pos: 0, top: 0, back: false, rows: [], total: 0, ck: new Set(), sel: 0, d: null, open: new Set(), quo: new Set(), ed: false, files: [], n: 0 };
  let dr = {}; try { dr = JSON.parse(localStorage.getItem('mb_draft') || '{}'); } catch (e) { }
  const draft = (id, t) => { if (t) dr[id] = t; else delete dr[id]; try { localStorage.setItem('mb_draft', JSON.stringify(dr)); } catch (e) { } };
  let rt = null; const nude = h => h.replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&').replace(/\s+/g, ' ').trim(), full0 = () => !!rt && (rt.text() || /<img/.test(rt.html())), up = async f => ({ name: f.name || 'anh.png', size: f.size, data: await MK.b64(f) });
  const on = () => MK.on('thu') && !!$id('mbL');
  const D = t => new Date(t * 1000), hm = t => `${p2(D(t).getHours())}:${p2(D(t).getMinutes())}`, dm = t => `${p2(D(t).getDate())}/${p2(D(t).getMonth() + 1)}`, now = () => new Date();
  const when = t => D(t).toDateString() === now().toDateString() ? hm(t) : D(t).getFullYear() === now().getFullYear() ? dm(t) : `${dm(t)}/${D(t).getFullYear() % 100}`, full = t => `${hm(t)} ${dm(t)}/${D(t).getFullYear()}`;
  const size = b => b > 1048576 ? (b / 1048576).toFixed(1).replace('.', ',') + ' MB' : Math.max(1, Math.round(b / 1024)) + ' KB';
  const ib = (k, i, t, c) => `<button type="button" class="sp-ib ${c || ''}" data-k="${k}" aria-label="${t}" data-tip="${t}">${ic(i, 17)}</button>`;
  const link = s => esc(s).replace(/https?:\/\/[^\s<]+[^\s<.,;:!?)\]]/g, u => `<a href="${u}" target="_blank" rel="noopener noreferrer">${u}</a>`);
  const err = e => { if (!e.net) CP.fail(e); };

  let io = null; const box = () => $id('mbL').parentElement;
  function shell(h) {
h.innerHTML = `<div class="mb" id="mbA"><nav class="mb-n" aria-label="Mục thư"><div id="mbN"></div><p id="mbU" class="muted"></p></nav><section class="mb-k" aria-label="Danh sách thư"><div class="mb-q">${ic('search', 16)}<input class="inp no-ico" id="mbQ" type="text" placeholder="Tìm tên, email, nội dung" aria-label="Tìm trong thư" autocomplete="off" value="${esc(V.q)}"><button type="button" class="sp-ib" id="mbQx" data-k="noq" aria-label="Xóa tìm kiếm" hidden>${ic('x', 15)}</button></div><div class="mb-b" id="mbB"></div><div id="mbW"></div><div class="mb-l"><div id="mbL"></div><i class="mk-e" id="mbE"></i></div></section><section class="mb-m" aria-label="Nội dung thư"><div class="mb-b" id="mbH" hidden></div><div class="mb-t" id="mbT" hidden></div><div class="mb-r" id="mbR" hidden></div><div class="mb-z" id="mbZ">${ic('mail', 30)}<span>Chọn một thư để đọc</span></div></section></div>`;
    io && io.disconnect(); io = new IntersectionObserver(x => { if (x[0].isIntersecting) more(); }, { rootMargin: '500px' }); io.observe($id('mbE'));
    const m = h.querySelector('.mb-m'), l = $id('mbL'); let pt = 0; l.addEventListener('pointerover', e => { const r = e.target.closest('.mb-i'); clearTimeout(pt); if (r && e.pointerType === 'mouse') pt = setTimeout(() => ahead(+r.dataset.t), 90); }); m.addEventListener('dragover', e => { if (V.sel && e.dataTransfer.types.includes('Files')) e.preventDefault(); }); m.addEventListener('drop', e => { if (V.sel && e.dataTransfer.files.length) { e.preventDefault(); edit(true); if (rt && !e.target.closest('.rt')) rt.attach(e.dataTransfer.files); } });
  }
  const accs = () => (V.s ? V.s.accounts : []), mail = i => (accs().find(a => a.id === i) || {}).email || '';
  const FL = () => [['run', 'Đợt gửi', 'send', 'Mọi đợt gửi', V.s.runs.map(x => [x.id, x.name, num(x.n)])], ['lot', 'Lô email', 'tag', 'Mọi lô', V.s.lots.map(x => [x.id, x.name, num(x.n)])], ['acc', 'Gmail nhận', 'mail', 'Mọi Gmail', accs().map(a => [a.id, a.email])]];
  const cmb = k => { if (k === 'f') return { id: 'f', t: 'Mục thư', i: FD.find(x => x[0] === V.f)[2], plain: 1, items: FD.map(([k, t]) => [k, t, cnt(k) ? num(cnt(k)) : '']) }; const x = FL().find(q => q[0] === k); return { id: k, t: x[1], i: x[2], items: [[0, x[3]], ...x[4]] }; };
  const cnt = k => !V.s ? 0 : k === 'inbox' ? V.s.counts.unread : k === 'wait' ? V.s.counts.wait : 0, flt = () => V.run || V.lot || V.acc || V.q;
  function side() {
    if (!V.s) return;
    kit.put($id('mbN'), FD.map(([k, t, i]) => `<button type="button" class="${k === V.f && !V.q ? 'on' : ''}" data-f="${k}" ${k === V.f && !V.q ? 'aria-current="true"' : ''}>${ic(i, 17)}<span>${t}</span>${cnt(k) ? `<b class="tnum">${num(cnt(k))}</b>` : ''}</button>`).join(''));
    kit.put($id('mbU'), V.s.at && Date.now() / 1000 - V.s.at > 300 ? `Đọc thư lúc ${when(V.s.at)}` : '');
    const bad = accs().filter(a => a.error && a.can);
    kit.put($id('mbW'), bad.length ? `<div class="zl-warn">${ic('circle-alert', 15)}<span>${bad.length === 1 ? `<span data-noi18n>${esc(bad[0].email)}</span>: <span>${esc(bad[0].error)}</span>` : `<span>${num(bad.length)} Gmail chưa đọc được thư</span>`}</span><button type="button" class="cp-link" data-k="gm">Xem Gmail</button></div>` : '');
    tell(V.s.counts.unread);
  }
  const tell = n => { if (n !== V.n) { V.n = n; if (window.renderRail) renderRail(); } MK.mails(n); };
  window.mailNav = () => V.n || 0;

  const day = t => { const d = Math.round((new Date(now()).setHours(0, 0, 0, 0) - new Date(D(t)).setHours(0, 0, 0, 0)) / 864e5); return d < 1 ? 'Hôm nay' : d < 2 ? 'Hôm qua' : d < 7 ? '7 ngày qua' : 'Cũ hơn'; };
  const row = r => { const df = dr[r.id], me = r.last_self; return `<div class="mb-i ${r.unread > 0 ? 'un' : ''}" data-t="${r.id}"><label class="cp-hit" data-tap-ok><input type="checkbox" class="cb" data-c="${r.id}" aria-label="Chọn thư"></label><button type="button" class="mb-o"><span class="mb-av">${gav(r.pic || '', 34, r.peer)}</span><span class="mb-w"><span data-noi18n>${esc(r.name || r.peer)}</span>${r.n > 1 ? `<i class="tnum">${r.n}</i>` : ''}</span><time class="tnum">${when(r.last_at)}</time><span class="mb-x">${df ? `<em>Bản nháp</em><span data-noi18n>${esc(nude(df))}</span>` : me ? `${ic('send', 13)}<span data-noi18n>${esc(r.subject)}</span>` : `<span data-noi18n>${esc(r.last_text || r.subject)}</span>`}</span>${r.files ? ic('paperclip', 14) : ''}</button><span class="mb-a">${acts(r)}</span></div>`; };
  const acts = r => (r && r.unread ? ib('read', 'mail-open', 'Đánh dấu đã đọc') : ib('unread', 'mail', 'Đánh dấu chưa đọc')) + ib('delete', 'trash-2', 'Xóa', 'bad');
  function bar() {
    const b = $id('mbB'), c = V.all ? V.total : V.ck.size, r = V.d && V.d.thread;
    const H = $id('mbH'); if (H) H.hidden = !V.sel; if (V.sel) { const i = V.rows.findIndex(x => x.id === V.sel), p = i < 0 ? V.pos - 1 : i - 1, n = i < 0 ? V.pos : i + 1; kit.put(H, `${ib('back', 'arrow-left', 'Quay lại')}<i></i>${acts({ ...(r || {}), unread: 0 })}<span class="cp-fill"></span>${i < 0 ? '' : `<span class="muted tnum">${num(i + 1)} trên ${num(V.total)}</span>`}<button type="button" class="sp-ib" data-go="${p}" aria-label="Thư mới hơn" ${V.rows[p] ? '' : 'disabled'}>${ic('chevron-left', 17)}</button><button type="button" class="sp-ib" data-go="${n}" aria-label="Thư cũ hơn" ${V.rows[n] ? '' : 'disabled'}>${ic('chevron-right', 17)}</button>`); if (n > V.rows.length - 5) more(); }
    if (!V.s) return; const un = V.all || V.rows.some(x => V.ck.has(x.id) && x.unread), every = !V.all && V.total > V.rows.length && c && c === V.rows.length, qx = $id('mbQx'); if (qx) qx.hidden = !V.q; $id('mbA').classList.toggle('pick', !!c);
    kit.put(b, `<label class="cp-hit" data-tap-ok><input type="checkbox" class="cb" id="mbCk" aria-label="Chọn tất cả"></label>${c ? `<span class="tnum mb-c">Đã chọn ${num(c)}</span>${every ? `<button type="button" class="cp-link" data-k="every">Chọn cả ${num(V.total)}</button>` : ''}<i></i>${acts({ unread: un })}` : `<span class="mb-fc">${CP.combo(cmb('f'), V.f)}</span><span class="muted tnum mb-c">${num(V.total)} thư</span><span class="cp-fill"></span>${FL().map(x => x[4].length > (x[0] === 'acc' ? 1 : 0) ? `<span class="mb-fl">${CP.combo(cmb(x[0]), V[x[0]])}</span>` : '').join('')}${V.run || V.lot || V.acc ? '<button type="button" class="cp-link" data-k="clr">Bỏ lọc</button>' : ''}`}`); $id('mbCk').checked = c > 0 && c >= V.rows.length;
  }
  function list() {
    const b = $id('mbL'); if (!b || !V.s) return; side(); bar();
    if (!V.rows.length) { const g = accs().length; b.innerHTML = flt() ? CP.empty('Không tìm thấy thư nào', '') : V.f === 'inbox' && !g ? CP.empty('Chưa có Gmail nào', 'Thêm Gmail để gửi thư, thư khách phản hồi sẽ hiện ở đây.', `<button type="button" class="btn btn-ghost" data-k="gm">${ic('mail', 16)}<span>Thêm Gmail</span></button>`) : CP.empty(...NONE[V.f]); b._e = 1; return; }
    if (b._e) { b.innerHTML = ''; b._e = 0; } let g = ''; patch(b, V.rows.flatMap(r => { const d = day(r.last_at), x = [r.id, row(r)]; if (d === g) return [x]; g = d; return [['d' + d, `<p class="mb-d">${d}</p>`], x]; })); marks();
  }
  const marks = () => { const b = $id('mbL'); if (b) b.querySelectorAll('.mb-i').forEach(n => { const i = +n.dataset.t, ck = V.all || V.ck.has(i), c = n.querySelector('.cb'); n.classList.toggle('on', ck); n.classList.toggle('cur', i === V.sel); if (c.checked !== ck) c.checked = ck; }); };
  function patch(box, L) {
    const old = new Map([...box.children].filter(n => n._k).map(n => [n._k, n])); let at = box.firstElementChild; while (at && !at._k) { const x = at; at = at.nextElementSibling; x.remove(); }
    for (const [k, h] of L) { let n = old.get(k); old.delete(k); if (!n || n._h !== h) { const t = document.createElement('template'); t.innerHTML = h; const x = t.content.firstElementChild; x._k = k; x._h = h; if (n) { if (n === at) at = x; n.replaceWith(x); } n = x; } if (n === at) at = at.nextElementSibling; else box.insertBefore(n, at); }
    old.forEach(n => n.remove());
  }
  let g = 0, wait = false; const qs = x => new URLSearchParams({ f: V.f, acc: V.acc, run: V.run, lot: V.lot, q: V.q, ...x });
  async function load(top) { const k = ++g; try { const [d, s] = await Promise.all([A('GET', '/threads?' + qs({ size: top ? 50 : Math.min(400, Math.max(50, V.rows.length)) })), A('GET', '/state')]); if (k !== g) return; V.rows = d.rows; V.total = d.total; V.s = s; if (!flt()) FC[V.f] = { rows: d.rows.slice(0, 50), total: d.total }; const h = new Set(d.rows.map(r => r.id)); V.ck.forEach(i => h.has(i) || V.ck.delete(i)); if (V.acc && !mail(V.acc)) V.acc = 0; if (on()) { list(); if (top && !V.sel) box().scrollTop = 0; } else tell(s.counts.unread); } catch (e) { if (k === g) err(e); } }
  async function more() { if (wait || !V.rows.length || V.rows.length >= V.total) return; wait = true; const k = g; try { const d = await A('GET', '/threads?' + qs({ before: V.rows[V.rows.length - 1].id, size: 50 })), h = new Set(V.rows.map(r => r.id)); if (k === g) { V.rows = V.rows.concat(d.rows.filter(r => !h.has(r.id))); if (!d.rows.length) V.total = V.rows.length; if (on()) list(); } } catch (e) { err(e); } wait = false; }
  let lt = 0; const soon = (ms = 150) => { clearTimeout(lt); lt = setTimeout(() => { if (on()) load(); else A('GET', '/state').then(s => { V.s = s; tell(s.counts.unread); }).catch(() => { }); }, ms); };

  const rich = m => /<(table|img|style|a|b|strong|i|em|u|ul|ol|font|h[1-6])\b|style\s*=/i.test(m.html || '');
  const doc = h => `<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' https: data:; style-src 'unsafe-inline'; font-src https:"><meta name="referrer" content="no-referrer"><base target="_blank"><style>html,body{margin:0;background:#fff;color:#1c1c1e;font:14px/22px system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-wrap:anywhere}body{padding:1px 0}img{max-width:100%;height:auto}table{max-width:100%}a{color:#c2410c}pre{white-space:pre-wrap}</style><body>${h}`;
  const frame = (id, q) => `<iframe data-m="${id}" data-q="${q ? 1 : 0}" sandbox="allow-same-origin allow-popups allow-popups-to-escape-sandbox" scrolling="no" aria-label="Nội dung thư"></iframe>`;
  const chip = (m, f) => { const u = `${P}/files/${m.id}/${f.n}`, im = /^image\/(png|jpe?g|gif|webp)$/.test(f.type); return `<span class="mb-f"><a href="${u}" target="_blank" rel="noopener">${im ? `<img src="${u}" alt="" loading="lazy">` : ic('file-text', 20)}<span><b class="ellip" data-noi18n>${esc(f.name)}</b><small class="tnum">${size(f.size)}</small></span></a><a class="sp-ib" href="${u}?dl=1" download aria-label="Tải về" data-tip="Tải về">${ic('download', 16)}</a></span>`; };
  function msg(m) {
    const op = V.open.has(m.id), av = m.self ? gav('', 30, V.d.acc.email || 'Bạn') : gav((V.d.user || {}).picture || '', 30, m.addr || m.name), st = m.status, who = m.self ? 'Bạn' : esc(m.name || m.addr), fs = m.files.filter(f => !f.inline);
    const tag = st === 'sending' ? `<span class="mk-st bl">${ic('loader-circle', 14)}Đang gửi</span>` : st === 'failed' ? `<span class="mk-st bad">${ic('circle-x', 14)}Chưa gửi được</span>` : '';
    if (!op) return `<article class="mb-g no" data-g="${m.id}"><button type="button" class="mb-gh" aria-expanded="false">${av}<b ${m.self ? '' : 'data-noi18n'}>${who}</b><span class="mb-gs" data-noi18n>${esc(m.text.slice(0, 200)) || esc(fs.map(f => f.name).join(', '))}</span>${tag}<time class="tnum">${when(m.at)}</time></button></article>`;
    return `<article class="mb-g" data-g="${m.id}"><header><button type="button" class="mb-gh" aria-expanded="true">${av}<b ${m.self ? '' : 'data-noi18n'}>${who}</b><span class="mb-gs" data-noi18n>${esc(m.addr)}</span>${tag}<time class="tnum">${full(m.at)}</time></button>${st === 'sent' ? ib('reply', 'reply', 'Phản hồi') + ib('fwd', 'forward', 'Chuyển tiếp') : ''}</header>${rich(m) ? frame(m.id) : m.text ? `<div class="mb-tx" data-noi18n>${link(m.text)}</div>` : ''}${fs.length ? `<div class="mb-fs">${fs.map(f => chip(m, f)).join('')}</div>` : ''}${st === 'failed' ? `<p class="mb-er"><span>${esc(m.error)}</span><button type="button" class="cp-link" data-k="again">Gửi lại</button></p>` : ''}${m.quote ? `<button type="button" class="mb-qb" data-k="quote" aria-expanded="${V.quo.has(m.id)}" aria-label="Thư trước đó" data-tip="Thư trước đó">${ic('ellipsis', 16)}</button>${V.quo.has(m.id) ? frame(m.id, 1) : ''}` : ''}</article>`;
  }
  function frames() {
    $id('mbT').querySelectorAll('iframe').forEach(f => { if (f._d) return; f._d = 1; const m = V.d.msgs.find(x => x.id === +f.dataset.m); if (!m) return; const fit = () => { const b = f.contentDocument && f.contentDocument.body; if (b) f.style.height = Math.max(24, b.scrollHeight + 2) + 'px'; }; f.onload = () => { fit(); try { new ResizeObserver(fit).observe(f.contentDocument.body); } catch (e) { } }; f.srcdoc = doc(f.dataset.q === '1' ? m.quote : m.html); });
  }
  function about() {
    const { thread: t, acc, contact: c, lots: L, run, user: u } = V.d, x = [], lk = (a, i, n) => `<button type="button" class="cp-link" data-${a}="${i}" data-noi18n>${esc(n)}</button>`;
    if (c && c.email !== t.peer) x.push(`<span>${ic('user', 14)}Thư gửi tới <b data-noi18n>${esc(c.email)}</b></span>`); if (run) x.push(`<span>${ic('send', 14)}Đợt gửi ${lk('run', run.id, run.name)}</span>`); if (t.about && !(run && run.name === t.about)) x.push(`<span>${ic('file-text', 14)}Mẫu thư <b data-noi18n>${esc(t.about)}</b></span>`); if (L.length) x.push(`<span>${ic('tag', 14)}Lô <span>${L.map(l => lk('lot', l.id, l.name)).join(', ')}</span></span>`);
    x.push(`<span>${ic('mail', 14)}Gmail nhận <b data-noi18n>${esc(acc.email || 'đã gỡ')}</b></span>`); if (u) x.push(`<span>${ic('user', 14)}Khách trên web <b data-noi18n>${esc(u.full_name || u.username)}</b></span>`); if (c && c.status === 'unsubscribed') x.push(`<span class="wa">${ic('ban', 14)}Đã hủy nhận thư quảng cáo</span>`); return x.join('');
  }
  function thread(end) {
    const b = $id('mbT'), d = V.d; if (!b || !d) return; bar();
    if (!b.querySelector('.mb-gl')) b.innerHTML = '<header class="mb-th"></header><div class="mb-gl"></div>';
    kit.put(b.firstElementChild, `<h3 data-noi18n>${esc(d.thread.subject)}</h3><p>${about()}</p>`); patch(b.lastElementChild, d.msgs.map(m => [m.id, msg(m)])); frames(); foot();
    if (end) { const l = b.querySelector('.mb-g:last-child'); if (l && d.msgs.length > 1) b.scrollTop = l.offsetTop - 12; }
  }
  const url = (id, push) => { try { history[push ? 'pushState' : 'replaceState'](null, '', K + (id ? '/' + id : '')); } catch (e) { } };
  const MEM = new Map(), mem = d => { MEM.delete(d.thread.id); MEM.set(d.thread.id, d); if (MEM.size > 60) MEM.delete(MEM.keys().next().value); }, ahead = async id => { if (MEM.has(id) || V.sel === id) return; try { mem(await A('GET', `/threads/${id}?read=0`)); } catch (e) { } };
  async function openT(id, how) {
    if (V.sel === id) return;
    if (V.sel && V.sel !== id) keep(); if (!V.sel) { V.top = box().scrollTop; if (!how) V.back = true; } if (how !== 'url') url(id, !V.sel && !how); V.sel = id; V.d = null; V.open = new Set(); V.quo = new Set(); V.ed = !!dr[id]; V.files = []; rt = null; const b = $id('mbT'); $id('mbA').classList.add('in'); b.hidden = false; $id('mbR').hidden = false; $id('mbR')._kh = ''; $id('mbZ').hidden = true; b.innerHTML = $id('mbR').innerHTML = ''; b.scrollTop = 0; const old = MEM.get(id), sk = old ? 0 : setTimeout(() => { if (V.sel === id && !V.d) b.innerHTML = CP.skel(3); }, 180); marks(); bar();
    const at = V.rows.findIndex(x => x.id === id), r = V.rows[at], un = r ? r.unread : 0; if (at >= 0) V.pos = at; if (r && un) { r.unread = 0; if (V.s) { V.s.counts.unread = Math.max(0, V.s.counts.unread - 1); side(); } }
    const fill = d => { V.d = d; d.msgs.forEach((m, i) => { if (i === d.msgs.length - 1 || m.status !== 'sent' || (!m.self && d.msgs.slice(i).filter(x => !x.self).length <= un)) V.open.add(m.id); }); };
    if (old) { fill(old); thread(true); }
    try { const d = await A('GET', '/threads/' + id); clearTimeout(sk); mem(d); if (V.sel !== id) return; const n = old ? old.msgs.length : 0; fill(d); if (!old) b.innerHTML = ''; thread(d.msgs.length !== n); } catch (e) { clearTimeout(sk); if (V.sel === id) { url(0); close(); err(e); } }
  }
  async function again() { const id = V.sel; if (!id) return; try { const d = await A('GET', `/threads/${id}${document.hidden ? '?read=0' : ''}`); if (V.sel !== id || !V.d) return; const had = new Set(V.d.msgs.map(m => m.id)), add = d.msgs.filter(m => !had.has(m.id)), b = $id('mbT'), low = b.scrollTop + b.clientHeight > b.scrollHeight - 120; V.d = d; mem(d); add.forEach(m => V.open.add(m.id)); thread(add.length && low); } catch (e) { } }
  const keep = () => { if ($id('mbX') && rt && V.sel) draft(V.sel, full0() ? rt.html() : ''); };
  const leave = () => { if (V.back) { V.back = false; history.back(); } else { url(0); close(); } };
  function close() { keep(); V.sel = 0; V.d = null; V.files = []; V.back = false; if (!$id('mbL')) return; $id('mbA').classList.remove('in'); $id('mbT').hidden = $id('mbR').hidden = true; $id('mbZ').hidden = false; $id('mbT').innerHTML = ''; list(); if (!matchMedia('(min-width: 1151px)').matches) box().scrollTop = V.top; }

  function foot() {
    const b = $id('mbR'), d = V.d; if (!d || V.ed && $id('mbX')) return; const ok = d.acc.ok;
    if (!ok) { kit.put(b, '<p class="muted">Gmail nhận thư này đã gỡ hoặc chưa có mật khẩu ứng dụng nên không phản hồi được.</p>'); return; }
    if (!V.ed) { kit.put(b, `<div class="mb-r0"><button type="button" class="btn btn-primary" data-k="reply">${ic('reply', 16)}<span>Phản hồi</span></button><button type="button" class="btn btn-ghost" data-k="fwd">${ic('forward', 16)}<span>Chuyển tiếp</span></button></div>`); return; }
    if ($id('mbX')) return;
    kit.put(b, `<p class="mb-to">${ic('reply', 14)}<span>Đến <b data-noi18n>${esc(d.thread.peer)}</b></span><span class="muted">từ <span data-noi18n>${esc(d.acc.email)}</span></span></p><div id="mbX"></div><div class="mb-r1">${ib('quick', 'zap', 'Câu mẫu')}<span class="cp-fill"></span><button type="button" class="btn btn-ghost no" data-k="drop">${ic('x', 16)}<span>Hủy</span></button><button type="button" class="btn btn-primary" id="mbS" data-k="send">${ic('send', 16)}<span>Gửi</span></button></div>`);
    let t = 0; rt = RT($id('mbX'), { html: dr[V.sel] || '', files: V.files, skip: ['code', 'wipe'], label: 'Nội dung phản hồi', ph: 'Nhập nội dung', send, upload: up, change: () => { ready(); clearTimeout(t); t = setTimeout(keep, 300); } }); ready();
  }
  const Q = (m, u, b) => CP.api(m, '/api/zalo/quick' + u, b);
  function quick(at) {
    const L = V.s.quick, el = CP.pop(at, `<div class="zl-qk">${L.map(x => `<div class="zl-qi"><button type="button" class="zl-qt" data-q="${x.id}"><b data-noi18n>${esc(x.title)}</b><span class="ellip" data-noi18n>${esc(x.text)}</span></button><button type="button" class="cp-act" data-e="${x.id}" aria-label="Sửa mẫu" data-tip="Sửa">${ic('pen-line', 14)}</button></div>`).join('') || '<p class="muted">Lưu câu hay dùng để phản hồi nhanh.</p>'}<button type="button" class="btn btn-ghost" data-e="0">${ic('plus', 16)}<span>Thêm mẫu</span></button></div>`, 'cp-menu-pop'); if (!el) return;
    el.addEventListener('click', e => { const q = e.target.closest('[data-q]'), d = e.target.closest('[data-e]'); if (!q && !d) return; const x = L.find(i => i.id === +(q ? q.dataset.q : d.dataset.e)); CP.closePop(); if (q) rt.put(x.text.replace(/\{ten\}/g, V.d.thread.name)); else qedit(x); });
  }
  function qedit(x) {
    const m = MK.modal(x ? 'Sửa câu mẫu' : 'Thêm câu mẫu', `<div class="ed-f"><label for="mqT">Tên</label><input class="ed-in" id="mqT" maxlength="60" autocomplete="off" placeholder="Chào khách" value="${esc(x ? x.title : '')}"></div><div class="ed-f"><label for="mqX">Nội dung</label><textarea class="ed-in" id="mqX" rows="6" maxlength="2000">${esc(x ? x.text : rt && $id('mbX') ? rt.text() : '')}</textarea></div>`, MK.foot('mqO', 'check', 'Lưu', x ? `<button type="button" class="btn btn-ghost no" id="mqD">${ic('trash-2', 16)}<span>Xóa</span></button>` : ''), 'mb-md'), b = m.q('#mqO'), done = r => { if (r) { V.s.quick = r.items; m.close(true); } };
    const sync = () => { b.disabled = !(m.q('#mqT').value.trim() && m.q('#mqX').value.trim()); }; sync(); m.box.addEventListener('input', sync); b.onclick = () => MK.busy(b, async () => done(await CP.act(() => Q('POST', '', { id: x && x.id, title: m.q('#mqT').value, text: m.q('#mqX').value }), 'Đã lưu'))); if (x) m.q('#mqD').onclick = async () => done(await CP.act(() => Q('DELETE', '/' + x.id), 'Đã xóa'));
  }
  const ready = () => { const s = $id('mbS'); if (s) s.disabled = !!V.busy || !rt || rt.busy() || !(full0() || rt.files.length); };
  function edit(x) { if (!V.d || !V.d.acc.ok) return; V.ed = true; foot(); if (!x && matchMedia('(hover: hover)').matches) rt.focus(); }
  async function send() {
    const id = V.sel, r0 = rt, html = r0.html(), text = r0.text(), files = r0.files.slice(); if (V.busy || r0.busy() || (!full0() && !files.length)) return; V.busy = 1; ready(); r0.off(true);
    const tmp = { id: 'tmp', self: 1, addr: V.d.acc.email, name: '', text, html, quote: '', files: [], status: 'sending', at: Date.now() / 1000 }; V.d.msgs.push(tmp); V.open.add('tmp'); thread(true);
    try { const r = await A('POST', `/threads/${id}/send`, { html, files: files.map(f => ({ name: f.name, data: f.data })) }); draft(id, ''); if (V.sel === id && V.d) { V.d.msgs = V.d.msgs.filter(m => m !== tmp && m.id !== r.msg.id).concat(r.msg); V.open.add(r.msg.id); V.files = []; V.ed = false; rt = null; $id('mbR').innerHTML = ''; $id('mbR')._kh = ''; thread(true); } r.msg.status === 'sent' ? CP.toast('Đã gửi') : CP.toast(r.msg.error, true); }
    catch (e) { if (V.sel === id && V.d) { V.d.msgs = V.d.msgs.filter(m => m !== tmp); thread(); r0.off(false); } CP.fail(e); }
    V.busy = 0; if (V.sel === id && $id('mbX')) ready();
  }
  const NEW = { get: () => { try { return JSON.parse(localStorage.getItem('mb_new') || 'null'); } catch (e) { return null; } }, put: x => { try { x ? localStorage.setItem('mb_new', JSON.stringify(x)) : localStorage.removeItem('mb_new'); } catch (e) { } } };
  function compose(fw) {
    const nd = fw ? null : NEW.get();
    const L = accs().filter(a => a.can); if (!L.length) { CP.toast('Chưa có Gmail nào để gửi', true); return; } let from = fw ? V.d.thread.acc_id : V.acc || L[0].id; if (nd && nd.from) from = nd.from; if (!L.some(a => a.id === from)) from = L[0].id; let w = null;
    const cb = () => CP.combo({ id: 'from', t: 'Gửi từ', i: 'mail', plain: 1, items: L.map(a => [a.id, a.email]) }, from), had = fw ? fw.files.filter(f => !f.inline) : [];
    const m = MK.modal(fw ? 'Chuyển tiếp thư' : 'Soạn thư', `<div class="ed-f"><label>Gửi từ</label><span id="mcG">${cb()}</span></div><div class="ed-f"><label for="mcT">Đến</label><input class="ed-in" id="mcT" type="email" inputmode="email" autocomplete="off" spellcheck="false" placeholder="ten@gmail.com"></div><div class="ed-f"><label for="mcS">Tiêu đề</label><input class="ed-in" id="mcS" maxlength="300" autocomplete="off" value="${fw ? esc('Fwd: ' + V.d.thread.subject) : ''}"></div><div id="mcX"></div>${fw ? `<p class="mk-h">Thư của <span data-noi18n>${esc(fw.name || fw.addr)}</span>${had.length ? ` và ${num(had.length)} tệp` : ''} được gửi kèm bên dưới.</p>` : ''}`, MK.foot('mcOk', 'send', 'Gửi'), 'mb-md mb-co'), q = m.q, b = q('#mcOk');
    let nt2 = 0; const note = () => { if (fw) return; clearTimeout(nt2); nt2 = setTimeout(() => { const x = { from, to: q('#mcT').value.trim(), subject: q('#mcS').value, html: w.text() || /<img/.test(w.html()) ? w.html() : '' }; NEW.put(x.to || x.subject || x.html ? x : null); }, 250); }, sync = () => { b.disabled = !w || w.busy() || !(q('#mcT').value.trim() && q('#mcS').value.trim() && (fw || w.text() || w.files.length || /<img/.test(w.html()))); }; if (nd) { q('#mcT').value = nd.to || ''; q('#mcS').value = nd.subject || ''; } w = RT(q('#mcX'), { html: nd && nd.html || '', skip: ['code', 'wipe'], ph: 'Nội dung', change: () => { sync(); note(); }, upload: up }); sync(); m.box.addEventListener('input', () => { sync(); note(); }); m.onClose = () => { clearTimeout(nt2); if (!fw) NEW.put(null); }; m.dirty = () => !!(w.text() || w.files.length);
    m.box.addEventListener('click', e => { const c = e.target.closest('[data-cb]'); if (c) CP.comboPop(c, { items: L.map(a => [a.id, a.email]) }, from, v => { from = +v; q('#mcG').innerHTML = cb(); }); });
    b.onclick = () => MK.busy(b, async () => { const r = await CP.act(() => A('POST', '/compose', { acc: from, to: q('#mcT').value, subject: q('#mcS').value, html: w.html(), fwd: fw ? fw.id : 0, files: w.files.map(f => ({ name: f.name, data: f.data })) })); if (!r) return; m.close(true); r.msg.status === 'sent' ? CP.toast('Đã gửi') : CP.toast(r.msg.error, true); if (r.msg.status !== 'sent' && on()) openT(r.thread); load(); });
  }

  async function act(ids, a) {
    const every = V.all && !V.sel && ids.length !== 1 ? { all: true, f: V.f, acc: V.acc, run: V.run, lot: V.lot, q: V.q } : null, n = every ? V.total : ids.length;
    const run = async () => {
      if (a === 'delete') { if (V.sel && ids.includes(V.sel)) leave(); V.rows = V.rows.filter(r => !ids.includes(r.id)); V.total = Math.max(0, V.total - n); } else V.rows.forEach(r => { if (ids.includes(r.id)) r.unread = +(a === 'unread'); });
      if (a === 'unread' && V.sel) leave(); V.ck.clear(); V.all = false; if (on()) list(); if (await CP.act(() => A('POST', '/act', { ...(every || { ids }), act: a })) && a === 'delete') CP.toast('Đã xóa'); load();
    };
    if (a === 'delete') confirmBox({ title: n > 1 ? `Xóa ${num(n)} thư?` : 'Xóa thư này?', body: 'Thư gốc trong Gmail vẫn còn.', ok: 'Xóa', danger: true, onOk: run }); else run();
  }
  function click(e) {
    const q = s => e.target.closest(s), k = q('[data-k]'), it = q('.mb-i'), gm = q('.mb-g'), f = q('[data-f]'), cb = q('[data-cb]'), go = q('[data-go]');
    if (cb) { const c = cb.dataset.cb; CP.comboPop(cb, cmb(c), V[c], v => { if (c === 'f') return folder(v); V[c] = +v; again0(); }); return; }
    if (f) return folder(f.dataset.f); if (go) return openT(V.rows[+go.dataset.go].id, 'step'); if (q('[data-run]')) return MK.openRun(+q('[data-run]').dataset.run); if (q('[data-lot]')) return MK.go('kho', { lot: q('[data-lot]').dataset.lot });
    if (k) {
      const a = k.dataset.k, m = gm && V.d && V.d.msgs.find(x => String(x.id) === gm.dataset.g), ids = it ? [+it.dataset.t] : V.sel ? [V.sel] : [...V.ck];
      if (a === 'new') return compose(); if (a === 'gm') return MK.go('gmail'); if (a === 'every') { V.all = true; return list(); } if (a === 'noq') { $id('mbQ').value = ''; V.q = ''; $id('mbQ').focus(); return again0(); } if (a === 'clr') { V.run = V.lot = V.acc = 0; return again0(); } if (a === 'quick') return quick(k); if (a === 'sync') return sync(k); if (a === 'back') return leave();
      if (a === 'reply') return edit(); if (a === 'fwd') return compose(m || [...V.d.msgs].reverse().find(x => x.status === 'sent')); if (a === 'send') return send();
      if (a === 'drop') { const run = () => { const x = V.sel; rt = null; V.ed = false; V.files = []; draft(x, ''); $id('mbR').innerHTML = ''; $id('mbR')._kh = ''; foot(); }; return full0() || rt && rt.files.length ? CP.askDrop(run) : run(); }
      if (a === 'quote') { V.quo.has(m.id) ? V.quo.delete(m.id) : V.quo.add(m.id); return thread(); }
      if (a === 'again') { m.status = 'sending'; m.error = ''; thread(); return A('POST', `/msgs/${m.id}/retry`).then(r => { if (r.msg.status !== 'sent') CP.toast(r.msg.error, true); again(); }).catch(x => { CP.fail(x); again(); }); }
      return act(ids, a);
    }
    if (q('.mb-gh') && gm) { const id = +gm.dataset.g, L = V.d.msgs; if (!id || (V.open.has(id) && L.length === 1)) return; V.open.has(id) ? V.open.delete(id) : V.open.add(id); return thread(); }
    if (q('.mb-o')) openT(+it.dataset.t);
  }
  const again0 = () => { V.ck.clear(); V.all = false; if (V.sel) { url(0); close(); } load(1); };
  const folder = f => { V.f = f; V.q = ''; $id('mbQ').value = ''; V.ck.clear(); V.all = false; if (V.sel) { url(0); close(); } const c = FC[f]; if (c && !flt()) { V.rows = c.rows; V.total = c.total; list(); box().scrollTop = 0; } else side(); load(1); }; const FC = {};
  let spin = 0; const calm = () => { clearTimeout(spin); const b = document.querySelector('#mkTools [data-k=sync]'); if (b) { b.disabled = false; b.classList.remove('spin'); } };
  async function sync(b) { if (b.disabled) return; b.disabled = true; b.classList.add('spin'); clearTimeout(spin); spin = setTimeout(calm, 60000); try { const r = await A('POST', '/sync'); if (!r.n) { calm(); load(); } } catch (e) { calm(); err(e); } }

  let nw = [], nt = 0; const pop = () => { const L = nw; nw = []; if (L.length === 1) CP.toast(`Thư mới, ${L[0].name}: ${L[0].text}`); else if (L.length) CP.toast(`${num(L.length)} thư mới`); };
  window.mailLive = m => {
    if (m.what === 'spam') { CP.toast(`${m.email} đang vào Spam, đã ngừng gửi`, true); if (MK.senders) MK.senders(); MK.load && MK.load(); return; }
    if (m.what === 'state' && MK.senders) MK.senders(); if (m.what === 'synced') { calm(); if (on()) load(); return; }
    soon(m.what === 'new' ? 150 : 300); if (V.sel && on() && (!m.thread || m.thread === V.sel) && !V.busy) again();
    if (m.what === 'new' && !(on() && m.thread === V.sel && document.hasFocus())) { if (!nw.length) { try { window.sfx && sfx('msg'); } catch (e) { } } nw.push(m); clearTimeout(nt); nt = setTimeout(pop, nw.length > 1 ? 1200 : 500); }
  };
  setInterval(() => { if (on() && !document.hidden) soon(0); }, 25000);
  addEventListener('focus', () => { if (on()) { soon(10); if (V.sel && !V.busy) again(); } }); addEventListener('beforeunload', keep);

  const inUrl = () => +(/^#admin\/marketing\/thu\/(\d+)/.exec(location.hash) || [])[1] || 0;
  const find = CP.debounce(v => { if (v === V.q) return; V.q = v; again0(); }, 220);
  MK.V.thu = {
    tools: () => `${ib('sync', 'refresh-cw', 'Làm mới')}${MK.btn('new', 'pen-line', 'Soạn thư', 'btn-primary').replace('>', ' aria-label="Soạn thư">')}`,
    dirty: () => { keep(); return !!(rt && rt.files.length); },
    async show(x) {
      const at = x && x.th || inUrl() || MK.th0; MK.th0 = 0; shell($id('mkMain')); V.sel = 0; V.d = null; V.files = []; V.back = false; V.ck.clear(); V.all = false; if (x && (x.run || x.lot)) { V.f = 'inbox'; V.q = ''; V.run = x.run || 0; V.lot = x.lot || 0; V.acc = 0; V.rows = []; $id('mbQ').value = ''; }
      if (V.s) list(); else $id('mbL').innerHTML = CP.skel(8); if (at) { openT(at, 'open'); V.back = !!(x && x.th); } await load(!V.sel); if (NEW.get() && !document.querySelector('.mb-co')) compose();
    },
    soft: () => soon(0),
    nav() { const i = inUrl(); if (i && i !== V.sel) openT(i, 'url'); else if (!i && V.sel) close(); },
    input: e => { if (e.target.id === 'mbQ') find(e.target.value.trim()); }, click,
    change(e) { const c = e.target.closest('[data-c]'); if (c) { const id = +c.dataset.c; if (V.all) { V.all = false; V.ck = new Set(V.rows.map(r => r.id)); } c.checked ? V.ck.add(id) : V.ck.delete(id); list(); } else if (e.target.id === 'mbCk') { V.all = false; V.ck = new Set(e.target.checked ? V.rows.map(r => r.id) : []); list(); } },
  };
  const prev = window.admShow; window.admShow = admShow = function (s) { keep(); if (s === 'mail') { try { history.replaceState(null, '', K); } catch (e) { } s = 'marketing'; S.adm = s; return prev.call(this, s); } return prev.apply(this, arguments); };
  setTimeout(() => { if (window.ME && ME.role === 'admin') soon(0); }, 2600);
})();
