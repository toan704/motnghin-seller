(function () {
  const plg = (n, z) => { try { return window.pfLogo(window.pfOf({ name: n }), z); } catch (e) { return ic('shopping-bag', Math.round(z * .8)); } };
  const KIND = { refund: 'Hoàn tiền vào ví', replace: 'Đổi sản phẩm mới' };
  const p2 = pad;
  const d2 = ts => new Date(ts * 1000);
  const hm = ts => p2(d2(ts).getHours()) + ':' + p2(d2(ts).getMinutes());
  const dm = ts => p2(d2(ts).getDate()) + '/' + p2(d2(ts).getMonth() + 1);
  const dmy = ts => dm(ts) + '/' + d2(ts).getFullYear();
  const dayKey = ts => { const d = d2(ts); return d.getFullYear() * 10000 + (d.getMonth() + 1) * 100 + d.getDate(); };
  const dayLbl = ts => { const t = Date.now() / 1000; return dayKey(ts) === dayKey(t) ? 'Hôm nay' : dayKey(ts) === dayKey(t - 86400) ? 'Hôm qua' : dmy(ts); };
  const stamp = ts => dayKey(ts) === dayKey(Date.now() / 1000) ? hm(ts) : dm(ts);
  const bytes = n => n >= 1048576 ? (n / 1048576).toFixed(1).replace('.', ',') + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB';
  const EXT = ['png', 'jpg', 'jpeg', 'gif', 'webp', 'pdf', 'txt', 'csv', 'zip', 'doc', 'docx', 'xls', 'xlsx', 'mp4'];
  const isImg = n => /\.(png|jpe?g|gif|webp)$/i.test(n || '');
  const EMPTY = () => ({ claims: [], orders: [], eligible: [], unread: 0, open: 0, gates: {}, blocked: false });
  var WAR = EMPTY();
  var ADMW = { claims: [], pending: 0, unread: 0, full: false };
  var SP = { sel: null, q: '', flt: 'all', nf: { code: '', kind: 'replace', qty: 1, reason: '', files: [], oq: '' }, act: null, busy: false, lb: null };
  const DR = {}; let UID = 0;
  if (!ADM.some(x => x[0] === 'sup')) { const i = ADM.findIndex(x => x[0] === 'orders'); ADM.splice(i < 0 ? 1 : i + 1, 0, ['sup', 'Hỗ trợ', 'headset']); }
  let WANT = null;
  const adm = () => S.tab === 'admin';
  const sfx = () => adm() ? 'A' : 'U';
  const E = id => document.getElementById(id + sfx());
  const claims = () => adm() ? ADMW.claims : WAR.claims;
  const byId = id => claims().find(c => c.id === id);
  const isOpenSt = c => c.status === 'pending' || c.status === 'working';
  const lastAt = c => (c.msgs[c.msgs.length - 1] || {}).at || c.created_at;
  const unreadOf = c => adm() ? (isOpenSt(c) ? c.unread_admin : 0) : c.unread_user;
  const draft = id => DR[id] || (DR[id] = { text: '', files: [], reply: null });
  const mob = () => window.matchMedia('(max-width: 900px)').matches;
  const link = t => esc(t).replace(/(https?:\/\/[^\s<]+)/g, u => `<a href="${u}" target="_blank" rel="noopener noreferrer">${u}</a>`).replace(/\n/g, '<br>');

  (function () {
    const el = document.querySelector('title'); if (!el) return; var base = el.textContent, n = 0;
    const paint = () => { el.textContent = (n > 0 ? '(' + n + ') ' : '') + base; };
    try { Object.defineProperty(document, 'title', { configurable: true, get() { return base; }, set(v) { base = String(v); paint(); } }); } catch (e) { }
    window.__setTitleN = v => { n = v | 0; paint(); };
  })();

  const nUnread = () => (isAdmin() ? ADMW.unread : WAR.unread) | 0;
  window.supBell = function (cls) {
    if (typeof ME === 'undefined' || !ME) return '';
    const n = nUnread(); return `<button class="${cls} sp-bell" onclick="supGo()" aria-label="Hỗ trợ" data-tip="Hỗ trợ">${ic('bell', 16)}<i class="bell-n tnum" ${n ? '' : 'hidden'}>${n || ''}</i></button>`;
  };
  window.supNav = () => (typeof ME === 'undefined' || !ME) ? 0 : (isAdmin() ? ADMW.pending : WAR.unread) | 0;
  window.supGo = () => { if (isAdmin() && !(ME && ME.imp)) go('admin', 'sup'); else go('support'); };
  var lastNav = -1;
  function paintBadges() {
    const n = nUnread(); if (window.__setTitleN) window.__setTitleN(n);
    document.querySelectorAll('.sp-bell').forEach(b => { const i = b.querySelector('.bell-n'); if (i) { i.textContent = n || ''; i.hidden = !n; } });
    const nav = window.supNav(); if (nav !== lastNav) { lastNav = nav; if (typeof renderRail === 'function') renderRail(); }
  }
  const norm = l => { (l || []).forEach(c => { if (!c.msgs || !c.msgs.length) c.msgs = [{ id: 0, from: 'user', text: c.reason || '-', at: c.created_at, atts: [], reply: null }]; }); return l; };
  async function loadWar() { try { WAR = await API.get('/api/warranty'); norm(WAR.claims); window.__warOk = 1; } catch (e) { } paintBadges(); return WAR; }
  async function loadAdm(full) { try { const d = await API.get('/api/admin/warranty?status=' + (full ? 'all' : 'pending')); if (full) { ADMW = { ...d, full: true }; norm(ADMW.claims); } else { ADMW.pending = d.pending; ADMW.unread = d.unread; if (!ADMW.full) ADMW.claims = norm(d.claims); } } catch (e) { } paintBadges(); return ADMW; }

  const cu = c => c.email || c.username || '';
  const uav = (c, z) => gav(c.picture, z, c.username || c.email);
  const SHELL = (a, m) => `<aside class="sp-l"><div class="sp-lh"><div class="sp-sr"><input class="inp no-ico" id="spQ${m}" type="text" placeholder="Tìm đơn, sản phẩm${a ? ', khách' : ''}" oninput="supQ(this.value)" autocomplete="off">${a ? `<button type="button" class="sp-ib sp-nb" id="spNewBtn${m}" onclick="supANew()" aria-label="Tạo yêu cầu hỗ trợ" data-tip="Tạo yêu cầu hỗ trợ">${ic('plus', 16)}</button>` : `<button type="button" class="btn btn-primary sp-nbt" id="spNewBtn${m}" onclick="supNew()">${ic('plus', 15)}Gửi yêu cầu</button>`}</div><div class="c-dd" id="spF${m}"></div><div class="c-dd" id="spG${m}"></div></div><div class="sp-list" id="spList${m}"></div></aside><section class="sp-r" id="spR${m}"></section>`;
  function mount() {
    if (!document.getElementById('view-support')) {
      const m = document.querySelector('.main'); if (m) m.insertAdjacentHTML('beforeend', `<section class="view" id="view-support"><div class="pg sp-pg"><div class="card sp" id="spU">${SHELL(false, 'U')}</div></div></section>`);
    }
    if (!document.getElementById('adm-sup')) {
      const ref = document.getElementById('adm-tx') || document.querySelector('.adm-sub:last-of-type');
      if (ref) ref.insertAdjacentHTML('afterend', `<div class="adm-sub" id="adm-sup"><div class="card sp-card"><div class="sp sp-a" id="spA">${SHELL(true, 'A')}</div></div></div>`);
    }
    ['U', 'A'].forEach(m => { if (document.getElementById('spF' + m) && !DD['spF' + m]) { ddInit('spF' + m, [{ value: 'all', label: 'Tất cả' }], 'all', v => { SP.flt = v; SP.lim = 40; list(); }); if (DD['spF' + m]) DD['spF' + m].filter = false; } });
    ['U', 'A'].forEach(m => { if (document.getElementById('spG' + m) && !DD['spG' + m]) { ddInit('spG' + m, [{ value: '', label: 'Mọi sản phẩm' }], '', v => { SP.grp = v; SP.lim = 40; list(); }); if (DD['spG' + m]) DD['spG' + m].filter = false; } });
  }
  const FLT = () => adm() ? { all: 'Tất cả', wait: 'Chờ phản hồi', talk: 'Đã phản hồi', closed: 'Đã xử lý' } : { all: 'Tất cả', open: 'Đang xử lý', closed: 'Đã xử lý' };
  const grpOf = c => String(c.product_name || '').trim().split(/\s+/)[0] || 'Khác';
  function filtered() {
    const q = SP.q.trim().toLowerCase();
    return claims().filter(c => {
      if (SP.flt === 'open' && !isOpenSt(c)) return false; if (SP.flt === 'closed' && isOpenSt(c)) return false; if (SP.flt === 'wait' && !(isOpenSt(c) && c.last !== 'admin')) return false; if (SP.flt === 'talk' && !(isOpenSt(c) && c.last === 'admin')) return false;
      if (SP.grp && grpOf(c) !== SP.grp) return false;
      if (!q) return true; const lm = c.msgs[c.msgs.length - 1] || {};
      return [c.order, c.product_name, c.username, c.email, c.name, lm.text].some(x => String(x || '').toLowerCase().includes(q));
    }).sort((a, b) => (isOpenSt(b) - isOpenSt(a)) || (lastAt(b) - lastAt(a)));
  }
  window.supFlt = k => { SP.flt = k; SP.lim = 40; list(); };
  window.supMore = () => { SP.lim = (SP.lim || 40) + 40; list(); };
  function waitTxt(c) {
    const um = [...(c.msgs || [])].reverse().find(m => m.from === 'user'), at = um ? um.at : (c.created_at || lastAt(c)), s = Math.max(0, Math.round(Date.now() / 1000 - at));
    return s < 3600 ? Math.max(1, Math.round(s / 60)) + 'p' : s < 86400 ? Math.floor(s / 3600) + 'h' : Math.floor(s / 86400) + ' ngày';
  }
  function chipOf(c) {
    const P = (k, s) => `<span class="sp-pill ${k}">${esc(s)}</span>`;
    if (isOpenSt(c)) return adm() ? (c.last === 'admin' ? P('go', 'Đã phản hồi') : P('wait', 'Đợi ' + waitTxt(c))) : (c.last === 'admin' ? P('go', 'Đã phản hồi') : P('wait', 'Đã tiếp nhận'));
    if (c.status === 'rejected') return P('bad', 'Bị từ chối');
    if (c.status === 'cancelled') return P('off', 'Đã đóng');
    return P('ok', RES(c));
  }
  const RES = c => c.resolution === 'refund' || c.resolution === 'partial' ? 'Đã hoàn' : c.resolution === 'solved' ? 'Đã đóng' : 'Đã đổi';
  function softL(x, n) { if (x.n.className !== n.className) x.n.className = n.className; const a = x.n.children, b = n.children; for (let i = 0; i < b.length; i++) if (a[i] && a[i].outerHTML !== b[i].outerHTML) a[i].replaceWith(b[i].cloneNode(true)); return true; }
  function list() {
    const L = E('spList'); if (!L) return; const all = filtered(), a = adm(), lim = SP.lim || 40, l = all.slice(0, lim), F = FLT();
    const base = claims().filter(c => !SP.grp || grpOf(c) === SP.grp);
    const cnt = { all: base.length, open: base.filter(isOpenSt).length, wait: base.filter(c => isOpenSt(c) && c.last !== 'admin').length, talk: base.filter(c => isOpenSt(c) && c.last === 'admin').length, closed: base.filter(c => !isOpenSt(c)).length };
    const df = DD['spF' + sfx()]; if (df) { const lab = Object.keys(F).map(k => ({ value: k, label: F[k] + (cnt[k] ? ' ' + cnt[k] : '') })); if (JSON.stringify(lab) !== JSON.stringify(df.options)) { df.options = lab; ddRender('spF' + sfx()); } }
    const gs = [...new Set(claims().map(grpOf))].sort((x, y) => x.localeCompare(y, 'vi')), dg = DD['spG' + sfx()];
    if (dg) { const lab = [{ value: '', label: 'Mọi sản phẩm' }].concat(gs.map(g => ({ value: g, label: g }))); if (JSON.stringify(lab) !== JSON.stringify(dg.options)) { dg.options = lab; ddRender('spG' + sfx()); } } const gw = document.getElementById('spG' + sfx()); const gr = document.getElementById('spG' + sfx()); if (gr) gr.style.display = gs.length > 1 && claims().length > 5 ? '' : 'none';
    kit.patch(L, l.length ? l.map(c => { const lm = [...c.msgs].reverse().find(m => m.from !== 'sys') || { text: '', from: 'user', atts: [] }, u = unreadOf(c), mine = lm.from === 'admin' ? a : !a, pre = mine ? (a && lm.by ? esc(lm.by.name) + ': ' : '') : (a ? '' : 'Hỗ trợ: '), tone = isOpenSt(c) ? (u > 0 || (!a && c.last === 'admin') ? 'go' : 'wait') : (c.status === 'done' ? 'ok' : c.status === 'rejected' ? 'bad' : 'off');
      return `<button id="si${c.id}${sfx()}" class="sp-i ${SP.sel === c.id ? 'on' : ''} ${u > 0 ? 'un' : ''} ${isOpenSt(c) ? '' : 'rg-' + tone}" data-id="${c.id}" onclick="supSel(${c.id})"><span class="sp-lg">${plg(c.product_name, 28)}</span><span class="sp-ib2"><span class="sp-i1"><b class="ellip">${esc(c.product_name)}${c.qty > 1 ? ' x' + c.qty : ''}</b><span class="sp-tm tnum">${stamp(lastAt(c))}</span></span><span class="sp-i3"><span class="sp-pv">${pre ? `<span>${pre}</span>` : ''}${esc(lm.text) || (lm.atts && lm.atts.length ? 'Tệp đính kèm' : esc(c.order))}</span>${u > 0 ? `<i class="sp-un tnum">${u}</i>` : ''}</span><span class="sp-i2b"><span class="ellip sp-cu">${a ? ic('user', 11) + esc(cu(c)) : esc(c.order)}</span><span class="sp-i4">${chipOf(c)}</span></span></span></button>`; }).join('') + (all.length > lim ? kit.more('supMore()') : '')
      : kit.empty('msg', claims().length ? 'Không có kết quả' : (a ? 'Chưa có yêu cầu hỗ trợ' : 'Bạn chưa có yêu cầu hỗ trợ'), 'sp-e'), softL);
    const nb = document.getElementById('spNewBtnU'); if (nb) nb.disabled = !!WAR.blocked;
  }

  function resultText(c) {
    if (c.status === 'done') return c.resolution === 'refund' || c.resolution === 'partial' ? `Đã hoàn ${c.resolution === 'partial' ? 'một phần ' : ''}${fmt(c.amount)} vào ví${c.resolved_at ? ', ' + dmy(c.resolved_at) : ''}` : c.resolution === 'solved' ? `Đã xử lý${c.resolved_at ? ', ' + dmy(c.resolved_at) : ''}` : `Đã đổi sản phẩm mới${c.new_code ? ', đơn <button class="cell-link tnum" onclick="supOrder(\'' + c.new_code + '\')">' + c.new_code + '</button>' : ''}${c.resolved_at ? ', ' + dmy(c.resolved_at) : ''}`;
    if (c.status === 'rejected') return `Yêu cầu bị từ chối${c.resolved_at ? ', ' + dmy(c.resolved_at) : ''}`;
    if (c.status === 'cancelled') return `${adm() ? 'Khách đã hủy' : 'Đã hủy'}${c.resolved_at ? ', ' + dmy(c.resolved_at) : ''}`;
    return '';
  }
  function right() {
    if (SP.sel === 'new') return newForm();
    if (SP.sel === 'anew') return aNewForm();
    const c = typeof SP.sel === 'number' ? byId(SP.sel) : null;
    if (!c && typeof SP.sel === 'number' && !SP.retry) { SP.retry = 1; const id = SP.sel; (adm() ? loadAdm(true) : loadWar()).then(() => { SP.retry = 0; if (SP.sel === id && byId(id)) show(id, true); }).catch(() => { SP.retry = 0; }); return '<div class="sp-sk" style="padding:20px">' + (typeof dsk === 'function' ? dsk(6) : '') + '</div>'; }
    if (!c) return kit.empty('msg', adm() ? 'Chọn một yêu cầu để xử lý' : 'Chọn một yêu cầu hoặc gửi yêu cầu mới', 'sp-e sp-eb');
    return `<div class="sp-h" id="spH"></div><div class="sp-stw" id="spSt"></div><div class="sp-act" id="spAct"></div><div class="sp-m" id="spM"></div><div class="sp-c" id="spC"></div>`;
  }
  function stepsOf(c) {
    const fin = c.status === 'rejected' ? ['Bị từ chối', 'err'] : c.status === 'cancelled' ? ['Đã đóng', 'idle'] : c.status === 'done' ? [RES(c), 'ok'] : ['Hoàn tất', ''];
    const rep = c.status === 'working' || c.last === 'admin' || (c.msgs || []).some(m => m.from === 'admin'), cur = !isOpenSt(c) ? 3 : 1;
    return `<ol class="sp-st" aria-label="Tiến trình xử lý">${[['Gửi yêu cầu', ''], ['Đang xử lý', ''], ['Đã xử lý', '']].map((s, i) => { const st = i === 0 || i < cur || (i === 2 && cur === 3) ? 'done' : i === cur ? 'now' : ''; const k = i === 2 && cur === 3 ? fin[1] : ''; return `<li class="${st} ${k}"><i>${st === 'done' ? ic(k === 'err' ? 'x' : 'check', 12) : i + 1}</i><b>${esc(s[0])}</b></li>`; }).join('')}</ol>`;
  }
  window.supSteps = stepsOf;
  function paintHead(c) {
    const a = adm(), open = isOpenSt(c); const stw = document.getElementById('spSt'); if (stw) stw.innerHTML = '';
    kit.put(document.getElementById('spH'), `<button class="sp-ib sp-back" onclick="supBack()" aria-label="Quay lại">${ic('arrow-left', 18)}</button><div class="sp-ho"><div class="sp-h1"><span class="ellip">${esc(c.product_name)}${c.qty > 1 ? ' x' + c.qty : ''}</span></div><div class="sp-h2 muted">${a ? `<span class="sp-hi" ${c.name ? `data-tip="${esc(c.name)}"` : ''}>${esc(cu(c))}</span>` : ''}</div></div>`);
    paintQa(c);
  }
  function paintQa(c) {
    const q = document.getElementById('spQa'); if (!q) return; const a = adm();
    const B = (k, i, l, tn, f) => `<button type="button" class="sp-qb ${tn}" onclick="${f || `supAct('${k}')`}">${i ? ic(i, 15) : ''}${l}</button>`;
    q.innerHTML = a ? (c.kind === 'replace' ? B('approve', 'package', 'Đổi mới', 'rp') : '') + B('refund', 'banknote', 'Hoàn tiền', 'rf') + B('partial', 'tag', 'Hoàn một phần', 'pt') + B('reject', 'ban', 'Từ chối', 'no') + B('close', 'lock', 'Đóng yêu cầu', 'ok') : '';
    q.hidden = !q.innerHTML;
  }
  const AUTO = /^(Shop|Chúng tôi) đã (nhận|tiếp nhận)/;
  function msgHtml(c, m, prev, lastOwn) {
    if (m.from === 'sys' && AUTO.test(m.text)) return `<div class="sp-mg ${adm() ? 'me' : 'ot'} sp-auto" id="sm${m.id}">${adm() ? '' : '<small class="sp-who">Hỗ trợ</small>'}<div class="sp-bub"><div class="sp-t">${esc(m.text)}</div></div><div class="sp-mm"><span class="tnum">${hm(m.at)}</span></div></div>`;
    if (m.from === 'sys') return `<div class="sp-sys">${esc(m.text)}</div>`;
    const a = adm(), mine = m.from === (a ? 'admin' : 'user'), who = m.from === 'admin' ? 'Hỗ trợ' : (a ? cu(c) : 'Bạn');
    const showWho = !prev || prev.from !== m.from || dayKey(prev.at) !== dayKey(m.at);
    const imgs = m.atts.filter(x => x.img), files = m.atts.filter(x => !x.img);
    const rd = mine && m === lastOwn ? ((a ? c.user_seen : c.admin_seen) >= m.at ? 'Đã xem' : m.tmp ? 'Đang gửi' : 'Đã gửi') : '';
    return `<div class="sp-mg ${mine ? 'me' : 'ot'}${a && m.from === 'user' ? ' has-av' : ''}" id="sm${m.id}">${a && m.from === 'user' ? `<span class="sp-ma">${showWho ? gav(c.picture, 28, c.username || c.email) : ''}</span>` : showWho && !mine ? `<small class="sp-who">${esc(who)}</small>` : ''}<div class="sp-bub">
      ${m.reply ? `<button class="sp-q" onclick="supJump(${m.reply.id})"><b>${m.reply.from === 'admin' ? 'Hỗ trợ' : (a ? esc(cu(c)) : 'Bạn')}</b><span class="ellip">${esc(m.reply.text) || 'Tệp đính kèm'}</span></button>` : ''}
      ${m.text ? `<div class="sp-t">${link(m.text)}</div>` : ''}
      ${imgs.length ? `<div class="sp-imgs n${Math.min(imgs.length, 3)}">${imgs.map(x => `<button class="sp-img" onclick="supView(${x.id})" aria-label="Xem ảnh"><img loading="lazy" src="/api/support/file/${x.id}" alt="${esc(x.name)}"></button>`).join('')}</div>` : ''}
      ${files.map(x => `<a class="sp-file" href="/api/support/file/${x.id}?dl=1" download="${esc(x.name)}">${ic('file-text', 15)}<span class="ellip">${esc(x.name)}</span><small class="tnum muted">${bytes(x.size)}</small>${ic('download', 13)}</a>`).join('')}
    </div>${m.id && !m.tmp ? `<button class="sp-rb" onclick="supReply(${m.id})" aria-label="Phản hồi" data-tip="Phản hồi">${ic('reply', 15)}</button>` : ''}<div class="sp-mm"><span class="tnum">${hm(m.at)}</span>${m.by ? `<span class="sp-by" data-noi18n>${gav(m.by.pic || '', 16, m.by.name)}${esc(m.by.name)}</span>` : ''}${rd ? `<span>${rd}</span>` : ''}</div></div>`;
  }
  function orderCard(c) {
    const a = adm(), now = Date.now() / 1000, d = c.until && c.until > now ? daysLeft(c.until) : 0;
    const war = !c.until ? 'Không hỗ trợ' : c.until > now ? `Bảo hành còn ${d} ngày` : 'Hết bảo hành';
    const k = c.kind === 'replace' ? 'rp' : 'rf';
    const x = a && c.ctx ? c.ctx : null, dt = t => { const q = new Date(t * 1000); return q.getDate() + '/' + (q.getMonth() + 1) + '/' + q.getFullYear(); };
    const side = x ? `<ul class="sp-ocx">
      <li>${ic('calendar-check', 13)}<span>Mua ngày</span><b class="tnum">${x.bought ? dt(x.bought) : '-'}</b></li>
      <li>${ic('key', 13)}<span>Tài khoản</span><b class="tnum acc">${esc(x.acc) || '-'}</b></li>
      ${c.adm ? `<li class="${c.adm.risk ? 'bad' : ''}">${ic('user', 13)}<span>Khách</span><b class="tnum">${c.adm.orders} đơn, ${c.adm.claims} yêu cầu${c.adm.risk ? ', nên kiểm tra kỹ' : ''}</b></li><li>${ic('trend', 13)}<span>Lãi đơn</span><b class="tnum">${(c.adm.profit < 0 ? '−' : '') + fmt(Math.abs(c.adm.profit))}</b></li>` : ''}
      ${x.refund ? `<li>${ic('rotate-ccw', 13)}<span>Đã hoàn</span><b class="tnum">${fmt(x.refund)}</b></li>` : ''}</ul>` : '';
    return `<div class="sp-oc ${a ? "ot" : "me"} ${k}${x ? ' wide' : ''}" role="button" tabindex="0" data-tip="Bấm để xem đơn" onclick="supOrder('${esc(c.order)}')" onkeydown="if(event.key==='Enter')supOrder('${esc(c.order)}')"><div class="sp-ocm1"><span class="sp-oci">${plg(c.product_name, 24)}</span><div class="sp-ocb"><b>${esc(c.product_name)}${c.qty > 1 ? ' x' + c.qty : ''}</b><span class="sp-ock">${KIND[c.kind] || ''}</span><ul class="sp-ocl"><li>${ic('file-text', 13)}<span class="tnum">${esc(c.order)}</span></li>${c.unit_price ? `<li>${ic('wallet', 13)}<span class="tnum">${fmt(c.unit_price)}</span></li>` : ''}<li>${ic('shield', 13)}<span>${war}</span></li></ul></div></div>${side}${!a && c.status === 'pending' ? `<div class="sp-ocf"><button type="button" class="btn btn-ghost btn-sm no" onclick="event.stopPropagation();supCancel()">${ic('x', 13)}Hủy yêu cầu</button></div>` : ''}</div>`;
  }
  let STK = null;
  function stkFirst(k) { if (!STK) { try { STK = JSON.parse(localStorage.getItem('rs_stk') || '[]'); } catch (e) { STK = []; } } if (STK.includes(k)) return false; STK.push(k); if (STK.length > 600) STK.splice(0, 200); try { localStorage.setItem('rs_stk', JSON.stringify(STK)); } catch (e) { } return true; }
  function sticker(c, close) {
    let k, ts;
    if (!close) { k = 'open'; ts = c.created_at || (c.msgs[0] || {}).at; }
    else {
      ts = c.resolved_at;
      k = c.status === 'rejected' ? 'rej' : c.status === 'cancelled' ? 'off' : c.resolution === 'refund' ? 'rf' : c.resolution === 'partial' ? 'pt' : c.resolution === 'solved' ? 'ok' : 'rp';
    }
    const side = k === 'off' ? !adm() : adm();
    const first = stkFirst(c.id + ':' + k);
    return `<div id="sk${c.id}${close ? 'c' : 'o'}" class="sp-sk1 ${side ? 'me' : 'ot'}${first ? ' pop' : ''}">${window.stkHtml(k, close && ts ? dmy(ts) : '')}</div>`;
  }
  const cut = s => s.replace(/<div class="sp-mm">.*?<\/div>/s, '').replace(' pop"', '"');
  function soft(x, n, s) { if (x.n._tmp) { x.n._tmp = 0; if (x.n.innerHTML !== n.innerHTML) x.n.innerHTML = n.innerHTML; return true; } if (cut(x.s) !== cut(s)) return false; const a = x.n.querySelector('.sp-mm'), b = n.querySelector('.sp-mm'); if (a && b && a.innerHTML !== b.innerHTML) a.innerHTML = b.innerHTML; return true; }
  function paintMsgs(c, stick) {
    const M = document.getElementById('spM'); if (!M) return; M.classList.toggle('res-ok', c.status === 'done'); M.classList.toggle('res-bad', c.status === 'rejected'); const near = M.scrollHeight - M.scrollTop - M.clientHeight < 80;
    let h = '', prev = null, day = 0; const own = adm() ? 'admin' : 'user', lastOwn = [...c.msgs].reverse().find(m => m.from === own);
    const auto = m => m.from === 'sys' && AUTO.test(m.text), ms = c.msgs.slice(), m0 = ms[0], m2 = ms[2];
    if (m0 && m2 && m0.from === 'user' && auto(ms[1]) && m2.from === 'user' && !m2.text && m2.atts.length && !m2.reply && m2.at - m0.at < 180) { ms[0] = { ...m0, atts: m0.atts.concat(m2.atts) }; ms.splice(2, 1); }
    let at = ms.findIndex(auto); if (at < 0) at = ms.length && ms[0].from !== 'admin' ? 0 : ms.findIndex(m => m.from === 'admin');
    ms.forEach((m, i) => { const k = dayKey(m.at); if (k !== day) { day = k; h += `<div class="sp-day ckp"><span>${dayLbl(m.at)}</span></div>`; } if (!i) h += orderCard(c); h += msgHtml(c, m, prev, lastOwn && lastOwn.id === m.id ? m : lastOwn); prev = m.from === 'sys' ? null : m; if (i === at) { h += sticker(c, false); prev = null; } });
    if (!ms.length) h = orderCard(c);
    if (!isOpenSt(c)) h += sticker(c, true);
    const old = M._ids && M._cid === c.id ? M._ids : null; h += `<div class="sp-dnw"><button type="button" class="sp-dn" onclick="supDown()" aria-label="Xuống tin mới nhất" data-tip="Xuống tin mới nhất">${ic('arrDn', 16)}</button></div>`; if (!old) M._kp = null; const fresh = new Set(kit.patch(M, h, soft)); if (!old) { M.classList.add('sp-open'); setTimeout(() => M.classList.remove('sp-open'), 260); } M._cid = c.id; M._ids = new Set(c.msgs.map(m => m.id));
    if (old) c.msgs.forEach(m => { if (m.id && !old.has(m.id)) { const e = document.getElementById('sm' + m.id); if (e && fresh.has(e)) e.classList.add('sp-new'); } });
    if (stick || near) M._stuck = true;
    stickBind(M); if (M._stuck) stickNow(M);
  }
  function stickNow(M) { M.scrollTop = M.scrollHeight; requestAnimationFrame(() => { if (M._stuck) M.scrollTop = M.scrollHeight; }); }
  function stickBind(M) {
    M.querySelectorAll('img').forEach(im => { if (!im.complete) im.addEventListener('load', () => { if (M._stuck) M.scrollTop = M.scrollHeight; }, { once: true }); });
    if (M._sb) return; M._sb = 1;
    const away = () => { const d = M.scrollHeight - M.scrollTop - M.clientHeight; M._stuck = d < 60; M.classList.toggle('away', d > 120); };
    M.addEventListener('scroll', away, { passive: true });
    if (window.ResizeObserver) { const ro = new ResizeObserver(() => { if (M._stuck) M.scrollTop = M.scrollHeight; else away(); }); ro.observe(M); const par = M.parentElement; if (par) ro.observe(par); }
  }
  window.supDown = () => { const M = document.getElementById('spM'); if (!M) return; M._stuck = true; M.scrollTo({ top: M.scrollHeight, behavior: 'smooth' }); };
  function paintComposer(c) {
    const C = document.getElementById('spC'); if (!C) return; const a = adm();
    if (!isOpenSt(c)) {
      const gate = !a && (WAR.orders.find(o => o.code === c.order) || {}).gate, can = !a && !gate && WAR.orders.some(o => o.code === c.order);
      const tn = c.status === 'rejected' ? 'bad' : c.status === 'cancelled' ? 'off' : 'ok'; C.innerHTML = `<div class="sp-closed ${tn}">${ic(tn === 'bad' ? 'x' : tn === 'off' ? 'lock' : 'check', 15)}<span>${resultText(c) || 'Đã đóng'}</span></div>`; return;
    }
    const D = draft(c.id);
    C.innerHTML = `<div class="sp-qa" id="spQa"></div><div class="sp-rp" id="spRp"></div><div class="sp-pi"><div class="sp-tray" id="spTray"></div><textarea class="sp-ta" id="spIn" rows="1" maxlength="500" placeholder="${a ? 'Nhập phản hồi cho khách' : 'Nhập phản hồi'}" aria-label="Nội dung phản hồi" oninput="supType(this)" onkeydown="supKey(event)"></textarea><div class="sp-pb"><div class="sp-pt"><button type="button" class="sp-ib" onclick="document.getElementById('spFile').click()" aria-label="Đính kèm" data-tip="Đính kèm, hoặc dán ảnh bằng Ctrl+V">${ic('paperclip', 16)}</button><input type="file" id="spFile" multiple hidden onchange="supPick(this)">${a ? `<button type="button" class="sp-ib" id="spTplB" onclick="supTpl(event)" aria-label="Tin nhắn mẫu" data-tip="Tin nhắn mẫu">${ic('zap', 16)}</button>` : ''}</div><button type="button" class="btn btn-primary sp-send" id="spSend" onclick="supSay()" aria-label="Gửi" data-tip="Gửi. Enter để gửi, Shift và Enter để xuống dòng">${ic('arrUp', 16)}</button></div></div>`;
    const ta = document.getElementById('spIn'); ta.value = D.text || ''; autosize(ta); paintReply(); paintTray(); paintQa(c); sendState();
  }
  const autosize = t => { t.style.height = 'auto'; t.style.height = Math.min(120, t.scrollHeight) + 'px'; };
  function paintReply() {
    const el = document.getElementById('spRp'); if (!el || typeof SP.sel !== 'number') return; const D = draft(SP.sel), r = D.reply;
    el.innerHTML = r ? `<div class="sp-rpi"><div class="sp-rpt"><b>Phản hồi ${r.from === 'admin' ? 'Hỗ trợ' : (adm() ? 'khách' : 'bạn')}</b><span class="ellip muted">${esc(r.text) || 'Tệp đính kèm'}</span></div><button class="sp-ib" onclick="supReply(0)" aria-label="Bỏ phản hồi">${ic('x', 14)}</button></div>` : '';
  }
  function trayHtml(files, rm) {
    return files.map(f => `<div class="sp-tf ${f.st === 'err' ? 'er' : ''}" ${pv(f)}>${f.img && f.url ? `<img src="${f.url}" alt="">` : `<span class="sp-tfi">${ic('file-text', 16)}</span>`}<span class="sp-tfn"><b class="ellip">${esc(f.name)}</b><small class="muted tnum">${f.st === 'up' ? 'Đang tải' : f.st === 'err' ? esc(f.err || 'Lỗi') : bytes(f.size)}</small></span><button class="sp-ib" onclick="${rm}(${f.k})" aria-label="Bỏ tệp">${ic('x', 14)}</button></div>`).join('');
  }
  function paintTray() {
    const el = document.getElementById('spTray'); if (!el || typeof SP.sel !== 'number') return; const D = draft(SP.sel);
    el.innerHTML = trayHtml(D.files, 'supRm'); el.hidden = !D.files.length;
    const s = document.getElementById('spSend'); if (s) s.disabled = D.files.some(f => f.st === 'up'); sendState();
  }
  function paintAll(stick) {
    const c = typeof SP.sel === 'number' ? byId(SP.sel) : null; if (!c) return;
    paintHead(c); paintMsgs(c, stick); paintComposer(c); paintAct(c);
  }

  const ACT = { close: ['Đóng yêu cầu', '', false, 'Đóng yêu cầu'], approve: ['Đổi sản phẩm mới', '', false, 'Đổi mới'], refund: ['Hoàn toàn bộ', '', false, 'Hoàn ví'], partial: ['Hoàn một phần', '', false, 'Hoàn ví'], reject: ['Từ chối yêu cầu', '', true, 'Từ chối'] };
  function paintAct(c) {
    const k = SP.act;
    if (!k || !adm() || !isOpenSt(c)) { if (SP.md === 'act') { SP.md = null; const m = document.getElementById('spMd'); if (m) m.classList.remove('open'); } SP.actK = null; return; }
    if (SP.md === 'act' && SP.actK === k) return;
    const t = ACT[k], sub = k === 'refund' ? `Hoàn ${fmt((c.unit_price || 0) * c.qty)} vào ví khách` : t[1];
    const fld = (id, l, v, on) => `<div class="fg"><label>${l}</label><input class="inp no-ico tnum" id="${id}" inputmode="numeric" value="${v}" oninput="${on}"></div>`;
    const pt = k === 'partial' ? (PT.cid === c.id ? PT : ptInit(c)) : null;
    const html = `${pt ? `<div class="sp-pf">${fld('ptTot', 'Gói (ngày)', pt.tot || '', "supPt('tot',this.value)")}${fld('ptUsed', 'Khách dùng được (ngày)', pt.used, "supPt('used',this.value)")}${fld('ptPct', 'Tỷ lệ hoàn (%)', pt.pct, "supPt('pct',this.value)")}${fld('ptAmt', 'Số tiền hoàn', fmtN(pt.amt), "supPt('amt',this.value)")}</div><div class="sp-pv muted tnum" id="ptPv"></div>` : ''}<div class="sp-box"><textarea class="sp-ta2" id="spNote" rows="3" maxlength="300" placeholder="${t[2] ? 'Lý do từ chối, khách sẽ thấy' : 'Ghi chú cho khách, không bắt buộc'}"></textarea></div><div class="inline-err" id="spNoteErr"></div><div class="sp-pa">${kit.actions('supAct(null)', 'supDo()', { save: t[3] })}</div>`;
    SP.md = 'act'; SP.actK = k;
    mdOpen(t[0], sub, () => { const F = document.getElementById('spForm'); F.innerHTML = html; if (pt) ptPaint(); });
    SP.md = 'act';
  }
  var PT = { cid: 0, tot: 0, used: 0, pct: 100, amt: 0, base: 0 };
  function ptInit(c) {
    const m = /(\d+)\s*(ngày|tháng|năm)/i.exec(c.product_name || ''), tot = m ? (+m[1]) * ({ 'ngày': 1, 'tháng': 30, 'năm': 365 }[m[2].toLowerCase()]) : 0, base = Math.max(0, (c.unit_price || 0) * c.qty);
    const used = tot && c.ctx && c.ctx.bought ? Math.min(tot, Math.max(0, Math.floor(((c.created_at || Date.now() / 1000) - c.ctx.bought) / 86400))) : 0, miss = tot ? tot - used : 0;
    PT = { cid: c.id, tot, used, pct: tot ? Math.round(miss * 1000 / tot) / 10 : 100, amt: tot ? Math.round(base * miss / tot) : base, base, note: '' }; return PT;
  }
  window.supPt = (k, v) => {
    const n = parseN(v), P = PT; if (k === 'tot') P.tot = n; else if (k === 'used') P.used = n; else if (k === 'pct') { P.pct = Math.min(100, n); P.amt = Math.round(P.base * P.pct / 100); } else { P.amt = Math.min(P.base, n); P.pct = P.base ? Math.round(P.amt * 1000 / P.base) / 10 : 0; }
    if (k === 'tot' || k === 'used') { if (P.tot > 0) { const miss = P.tot - Math.min(P.used, P.tot); P.pct = Math.round(miss * 1000 / P.tot) / 10; P.amt = Math.round(P.base * miss / P.tot); } }
    ptPaint(k);
  };
  const ptSum = P => { const c = byId(P.cid), g = c && c.adm ? c.adm.profit - P.amt : null; return `Hoàn ${fmt(P.amt)} vào ví.` + (g == null ? '' : g >= 0 ? ` Đơn vẫn lãi ${fmt(g)}.` : ` Đơn lỗ ${fmt(-g)}, nên đòi nguồn bù.`); };
  function ptPaint(skip) {
    const P = PT, set = (id, v, k) => { const e = document.getElementById(id); if (e && k !== skip) e.value = v; };
    set('ptPct', String(P.pct).replace('.', ','), 'pct'); set('ptAmt', fmtN(P.amt), 'amt');
    const pv = document.getElementById('ptPv'); if (pv) pv.textContent = P.amt > 0 ? ptSum(P) : 'Nhập số tiền hoàn';
    const nt = document.getElementById('spNote'), miss = P.tot - Math.min(P.used, P.tot); if (nt && nt.value === (P.note || '')) { P.note = P.tot && miss > 0 && P.amt > 0 && P.amt === Math.round(P.base * miss / P.tot) ? T(`Gói ${P.tot} ngày, bạn dùng được ${Math.min(P.used, P.tot)} ngày. Chúng tôi hoàn ${miss} ngày còn lại là ${fmt(P.amt)} vào ví. Mong bạn thông cảm.`) : ''; nt.value = P.note; }
  }
  window.supAct = k => { SP.act = k; const c = byId(SP.sel); if (c) paintAct(c); const n = document.getElementById('spNote'); if (n && !mob()) setTimeout(() => n.focus(), 60); };
  window.supDo = async function () {
    const c = byId(SP.sel), k = SP.act; if (!c || !k || SP.busy) return; const note = (document.getElementById('spNote').value || '').trim(), er = document.getElementById('spNoteErr');
    if (k === 'reject' && note.length < 3) { er.textContent = 'Nhập lý do từ chối để khách biết'; er.classList.add('show'); return; }
    if (k === 'partial' && !(PT.amt > 0)) { er.textContent = 'Nhập số tiền hoàn lớn hơn 0'; er.classList.add('show'); return; }
    SP.busy = true;
    try { await API.post('/api/admin/warranty/' + c.id + '/resolve', { action: k, note, amount: k === 'partial' ? PT.amt : 0 }); toast(k === 'reject' ? 'Đã từ chối' : k === 'close' ? 'Đã đóng' : 'Đã xử lý'); SP.act = null; await loadAdm(true); list(); paintAll(true); }
    catch (e) { er.textContent = e.message; er.classList.add('show'); } finally { SP.busy = false; }
  };

  function toggleIn(on) { const r = E('spR'), p = document.getElementById(adm() ? 'adm-sup' : 'view-support'); const box = document.getElementById(adm() ? 'spA' : 'spU'); if (box) box.classList.toggle('r', on); if (p) p.classList.toggle('in-thread', on); }
  function show(sel, stick) {
    SP.sel = sel; SP.act = null; const R = E('spR'); if (!R) return; R.innerHTML = right(); toggleIn(sel != null);
    if (typeof sel === 'number') paintAll(true); else if (sel === 'new') paintForm(); else if (sel === 'anew') paintAForm();
    const L0 = E('spList'); if (L0 && typeof sel === 'number') { L0.querySelectorAll('.sp-i.on').forEach(e => e.classList.remove('on')); const o0 = L0.querySelector('.sp-i[data-id="' + sel + '"]'); if (o0) o0.classList.add('on'); }
    R.classList.remove('sp-r-in'); void R.offsetWidth; R.classList.add('sp-r-in');
    requestAnimationFrame(() => { list(); if (stick) { const L = E('spList'); const on = L && L.querySelector('.sp-i.on'); if (on) { const a = on.offsetTop, h = on.offsetHeight; if (a < L.scrollTop) L.scrollTop = a - 8; else if (a + h > L.scrollTop + L.clientHeight) L.scrollTop = a + h - L.clientHeight + 8; } } });
  }
  window.supQ = v => { SP.q = v; list(); };
  window.supSel = async function (id) {
    show(id, false); const c = byId(id); if (!c) return; if (!mob()) { const t = document.getElementById('spIn'); if (t && matchMedia('(hover:hover)').matches) t.focus(); }
    markSeen(c);
  };
  async function markSeen(c) {
    if (!c || unreadOf(c) <= 0 || document.visibilityState === 'hidden') return;
    try { await API.post((adm() ? '/api/admin/warranty/' : '/api/warranty/') + c.id + '/seen', {}); } catch (e) { return; }
    if (adm()) { c.unread_admin = 0; c.admin_seen = Math.floor(Date.now() / 1000) + 1; ADMW.unread = ADMW.claims.filter(x => isOpenSt(x) && x.unread_admin > 0).length; } else { c.unread_user = 0; c.user_seen = Math.floor(Date.now() / 1000) + 1; WAR.unread = WAR.claims.filter(x => x.unread_user > 0).length; }
    paintBadges(); list(); if (SP.sel === c.id) { const M = document.getElementById('spM'); if (M) paintMsgs(c, false); }
  }
  window.supBack = () => { if (mdOn()) { mdClose(); return; } SP.sel = null; SP.act = null; show(null); };
  window.supJump = id => { const el = document.getElementById('sm' + id); if (!el) return; el.scrollIntoView({ block: 'center', behavior: 'smooth' }); el.classList.add('flash'); setTimeout(() => el.classList.remove('flash'), 1200); };
  window.supOrder = code => { openOrder(code, adm()); };
  (function swipe() {
    let g = null;
    document.addEventListener('touchstart', e => { const m = e.target.closest && e.target.closest('#spM .sp-mg[id^=sm]'); if (!m || e.target.closest('a,button,img')) return; const t = e.touches[0]; g = { m, x: t.clientX, y: t.clientY, dx: 0, on: false }; }, { passive: true });
    document.addEventListener('touchmove', e => { if (!g) return; const t = e.touches[0], dx = t.clientX - g.x, dy = t.clientY - g.y; if (!g.on) { if (Math.abs(dy) > 10 && Math.abs(dy) > Math.abs(dx)) { g = null; return; } if (dx > 12 && dx > Math.abs(dy)) g.on = true; else return; } g.dx = Math.min(72, Math.max(0, dx)); const b = g.m.querySelector('.sp-bub'); if (b) b.style.transform = 'translateX(' + g.dx + 'px)'; g.m.classList.toggle('sw', g.dx > 48); g.m.style.setProperty('--sw', Math.min(1, g.dx / 48)); }, { passive: true });
    document.addEventListener('touchend', () => { if (!g) return; const m = g.m, hit = g.dx > 48, b = m.querySelector('.sp-bub'); if (b) { b.style.transition = 'transform .16s ease'; b.style.transform = ''; setTimeout(() => { b.style.transition = ''; }, 200); } m.classList.remove('sw'); m.style.removeProperty('--sw'); if (hit) { const id = +m.id.slice(2); if (navigator.vibrate) navigator.vibrate(8); window.supReply(id); } g = null; });
  })();
  window.supReply = id => { const c = byId(SP.sel); if (!c) return; const D = draft(c.id), m = id ? c.msgs.find(x => x.id === id) : null; D.reply = m ? { id: m.id, from: m.from, text: m.text } : null; paintReply(); const t = document.getElementById('spIn'); if (t && m) t.focus(); };
  window.supType = t => { if (typeof SP.sel !== 'number') return; draft(SP.sel).text = t.value; autosize(t); sendState(); };
  function sendState() { const b = document.getElementById('spSend'); if (!b || typeof SP.sel !== 'number') return; const D = draft(SP.sel); b.classList.toggle('idle', !(D.text || '').trim() && !D.files.some(f => f.st === 'ok')); }
  window.supKey = e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); supSay(); } };

  function check(f) {
    const ext = (f.name.split('.').pop() || '').toLowerCase();
    if (!EXT.includes(ext)) return 'Định dạng không được hỗ trợ';
    if (f.size > 5 * 1024 * 1024) return 'Tệp quá lớn, tối đa 5 MB';
    return '';
  }
  async function upload(cid, f) {
    const r = await fetch((adm() ? '/api/admin/warranty/' : '/api/warranty/') + cid + '/file', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/octet-stream', 'x-filename': encodeURIComponent(f.name) }, body: f });
    let d = {}; try { d = await r.json(); } catch (e) { } if (!r.ok || d.ok === false) throw new Error(d.error || 'Không tải lên được'); return d.file;
  }
  function addFiles(files) {
    const arr = [...files].slice(0, 6);
    if (SP.md === 'new') {
      arr.forEach(f => { const er = check(f); if (er) { toast(f.name + ': ' + er, 1); return; } if (SP.nf.files.length >= 6) return; SP.nf.files.push({ k: ++UID, file: f, name: f.name, size: f.size, img: isImg(f.name), url: isImg(f.name) ? URL.createObjectURL(f) : '', st: 'ok' }); });
      paintNfTray(); return;
    }
    const c = byId(SP.sel); if (!c || !isOpenSt(c)) return; const D = draft(c.id);
    arr.forEach(f => {
      const er = check(f); if (er) { toast(f.name + ': ' + er, 1); return; } if (D.files.length >= 6) { toast('Tối đa 6 tệp mỗi tin nhắn', 1); return; }
      const it = { k: ++UID, name: f.name, size: f.size, img: isImg(f.name), url: isImg(f.name) ? URL.createObjectURL(f) : '', st: 'up', file: f }; D.files.push(it);
      upload(c.id, f).then(r => { it.id = r.id; it.st = 'ok'; }).catch(e => { it.st = 'err'; it.err = e.message; toast(e.message, 1); }).finally(() => { if (SP.sel === c.id) paintTray(); });
    });
    paintTray();
  }
  window.supPick = inp => { addFiles(inp.files); inp.value = ''; };
  window.supRm = k => { if (typeof SP.sel !== 'number') return; const D = draft(SP.sel); D.files = D.files.filter(f => f.k !== k); paintTray(); };
  document.addEventListener('paste', e => {
    const onPage = (S.tab === 'support') || (S.tab === 'admin' && S.adm === 'sup'); if (!onPage) return;
    const t = e.target, other = t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA') && !(t.id === 'spIn' || t.id === 'spReason'); if (other) return;
    const fs = [...(e.clipboardData && e.clipboardData.files || [])].map(f => (f.name && f.name !== 'image.png') ? f : new File([f], 'anh-' + Date.now().toString(36) + '.' + ((f.type.split('/')[1] || 'png').replace('jpeg', 'jpg')), { type: f.type }));
    if (!fs.length) return; e.preventDefault(); addFiles(fs);
  });
  (function () {
    let n = 0; const root = () => document.querySelector('.sp-r:not([hidden])');
    const over = on => document.querySelectorAll('.sp-r').forEach(r => r.classList.toggle('drop', on));
    document.addEventListener('dragenter', e => { if (!e.target.closest || !e.target.closest('.sp-r') || !(e.dataTransfer && [...e.dataTransfer.types].includes('Files'))) return; n++; over(true); });
    document.addEventListener('dragleave', e => { if (!e.target.closest || !e.target.closest('.sp-r')) return; n = Math.max(0, n - 1); if (!n) over(false); });
    document.addEventListener('dragover', e => { if (e.target.closest && e.target.closest('.sp-r') && e.dataTransfer && [...e.dataTransfer.types].includes('Files')) e.preventDefault(); });
    document.addEventListener('drop', e => { if (!e.target.closest || !e.target.closest('.sp-r')) return; e.preventDefault(); n = 0; over(false); addFiles(e.dataTransfer.files); });
  })();

  window.supView = fid => {
    const c = byId(SP.sel); if (!c) return; const list_ = []; c.msgs.forEach(m => m.atts.filter(x => x.img).forEach(x => list_.push(x)));
    const i = list_.findIndex(x => x.id === fid); if (i < 0) return; SP.lb = { l: list_, i };
    let lb = document.getElementById('spLb'); if (!lb) { document.body.insertAdjacentHTML('beforeend', `<div class="sp-lb" id="spLb" onclick="if(event.target===this)supLb(0)"></div>`); lb = document.getElementById('spLb'); }
    lbPaint(); requestAnimationFrame(() => lb.classList.add('open'));
  };
  function lbPaint() {
    const lb = document.getElementById('spLb'); if (!lb || !SP.lb) return; const { l, i } = SP.lb, x = l[i];
    lb.innerHTML = `<button class="sp-ib sp-lb-x" onclick="supLb(0)" aria-label="Đóng">${ic('x', 18)}</button>${l.length > 1 ? `<button class="sp-ib sp-lb-p" onclick="supLb(-1)" aria-label="Ảnh trước">${ic('chevL', 18)}</button><button class="sp-ib sp-lb-n" onclick="supLb(1)" aria-label="Ảnh sau">${ic('chevR', 18)}</button>` : ''}<img src="/api/support/file/${x.id}" alt="${esc(x.name)}"><div class="sp-lb-c"><span class="ellip">${esc(x.name)}</span><span class="tnum muted">${i + 1}/${l.length}</span><a class="sp-ib" href="/api/support/file/${x.id}?dl=1" download="${esc(x.name)}" aria-label="Tải xuống">${ic('download', 16)}</a></div>`;
  }
  window.supLb = d => { const lb = document.getElementById('spLb'); if (!lb || !SP.lb) return; if (!d) { lb.classList.remove('open'); SP.lb = null; setTimeout(() => { if (!SP.lb) lb.remove(); }, 180); return; } SP.lb.i = (SP.lb.i + d + SP.lb.l.length) % SP.lb.l.length; lbPaint(); };
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && mdOn() && !SP.lb) { mdClose(); return; } if (!SP.lb) return; if (e.key === 'Escape') { e.stopPropagation(); supLb(0); } else if (e.key === 'ArrowLeft') supLb(-1); else if (e.key === 'ArrowRight') supLb(1); }, true);

  window.supSay = async function () {
    const c = byId(SP.sel); if (!c || SP.busy) return; const D = draft(c.id), text = (D.text || '').trim(), ok = D.files.filter(f => f.st === 'ok');
    if (D.files.some(f => f.st === 'up')) return; if (!text && !ok.length) return;
    SP.busy = true; const b = document.getElementById('spSend'), rep = D.reply, tmp = ok.length ? null : { id: 't' + Date.now(), from: adm() ? 'admin' : 'user', text, at: Math.floor(Date.now() / 1000), atts: [], reply: rep, tmp: 1, ...(adm() && window.ME ? { by: { id: ME.username, name: ME.name || ME.username, pic: ME.picture || '' } } : {}) };
    const clear = () => { D.text = ''; D.files = []; D.reply = null; const t = document.getElementById('spIn'); if (t && SP.sel === c.id) { t.value = ''; autosize(t); paintReply(); paintTray(); sendState(); if (!mob()) t.focus(); } };
    if (tmp) { c.msgs.push(tmp); clear(); paintMsgs(c, true); } else if (b) b.disabled = true;
    try {
      const d = await API.post((adm() ? '/api/admin/warranty/' : '/api/warranty/') + c.id + '/say', { text, atts: ok.map(f => f.id), reply: rep ? rep.id : 0 });
      const l = claims(), i = l.findIndex(x => x.id === d.claim.id), n = norm([d.claim])[0]; if (i >= 0) { Object.entries(l[i]).forEach(([k, v]) => { if (n[k] == null || n[k] === '') n[k] = v; }); l[i] = n; }
      const nd = tmp && document.getElementById('sm' + tmp.id), last = n.msgs[n.msgs.length - 1]; if (nd && last) { nd.id = 'sm' + last.id; nd._tmp = 1; }
      if (!tmp) clear(); list(); if (SP.sel === c.id) { paintHead(n); paintMsgs(n, true); if (!isOpenSt(n)) paintComposer(n); }
    } catch (e) { toast(e.message, 1); if (tmp) { c.msgs = c.msgs.filter(m => m !== tmp); D.text = D.text || text; D.reply = rep; if (SP.sel === c.id) { paintMsgs(c, true); const t = document.getElementById('spIn'); if (t) { t.value = D.text; autosize(t); } paintReply(); sendState(); } } } finally { SP.busy = false; if (b) b.disabled = false; }
  };
  window.supCancel = function () {
    const c = byId(SP.sel); if (!c) return;
    confirmBox({ title: 'Hủy yêu cầu?', body: 'Mỗi đơn chỉ gửi được một yêu cầu. Hủy rồi sẽ không gửi lại được.', ok: 'Hủy yêu cầu', onOk: async () => {
      try { await API.post('/api/warranty/' + c.id + '/cancel', {}); toast('Đã hủy yêu cầu'); await loadWar(); list(); paintAll(true); } catch (e) { toast(e.message, 1); }
    } });
  };

  function mdOpen(title, sub, body) {
    const page = SP.md !== 'act', host = page && document.querySelector('.view.active .adm-sub.active .sp, .view.active#view-support .sp'), old = document.getElementById('spMd'); if (old) old.remove();
    const inner = `<div class="modal-hdr">${host ? `<button type="button" class="icon-btn" onclick="supBack()" aria-label="Quay lại">${ic('arrow-left', 18)}</button>` : ''}<span id="spMdT"></span>${host ? '' : `<button class="icon-btn" onclick="supBack()" aria-label="Đóng">${ic('x', 16)}</button>`}</div><div class="modal-body" id="spMdB"></div>`;
    if (host) host.insertAdjacentHTML('beforeend', `<section class="sp-page ${SP.md === 'anew' ? 'two' : ''}" id="spMd" aria-labelledby="spMdT">${inner}</section>`);
    else document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="spMd" onclick="if(event.target===this)supBack()"><div class="modal sp-mdl ${page ? 'sp-m-big' : 'sp-m-sm'}" role="dialog" aria-modal="true" aria-labelledby="spMdT">${inner}</div></div>`);
    const m = document.getElementById('spMd'); document.getElementById('spMdT').textContent = title; document.getElementById('spMdB').innerHTML = `${sub ? `<div class="muted sp-mds">${sub}</div>` : ''}<div class="sp-form" id="spForm"></div>`;
    if (body) body(); requestAnimationFrame(() => m.classList.add('open'));
  }
  const mdClose = () => { const m = document.getElementById('spMd'); if (m) { m.classList.remove('open'); if (m.matches('.sp-page')) m.remove(); } if (SP.md === 'act') { SP.act = null; SP.actK = null; } SP.md = null; };
  const mdOn = () => !!SP.md;
  const daysLeft = u => Math.max(0, Math.ceil((u - Date.now() / 1000) / 86400));
  const NF = () => SP.nf;
  const keepReason = () => { const r = document.getElementById('spReason'); if (r) SP.nf.reason = r.value; const e = document.getElementById('wkErr'); if (e && r && r.value.trim().length >= 3 && /mô tả/.test(e.textContent)) e.classList.remove('show'); };
  const orderOf = code => WAR.orders.find(o => o.code === code);
  const roomOf = (o, k) => o ? (k === 'replace' ? o.room_replace : o.room_refund) : 1;
  function newForm() { return `<div class="sp-h"><button class="sp-ib sp-back" onclick="supBack()" aria-label="Quay lại">${ic('arrow-left', 18)}</button><div class="sp-ho"><div class="sp-h1"><b>Gửi yêu cầu hỗ trợ</b></div></div></div><div class="sp-form" id="spForm"></div>`; }
  function paintForm() {
    const F = document.getElementById('spForm'); if (!F) return; const f = SP.nf, o = orderOf(f.code), q = (f.oq || '').trim().toLowerCase();
    if (WAR.blocked) { F.innerHTML = kit.empty('shield', 'Tài khoản này tạm dừng gửi yêu cầu hỗ trợ. Bạn liên hệ Zalo của cửa hàng để được mở lại.', 'sp-e'); return; }
    const nowS = Date.now() / 1000, pool = WAR.orders.filter(x => !(x.until && x.until < nowS) && (!x.gate || /đang có yêu cầu/i.test(x.gate))), ords = pool.filter(x => !q || (x.code + ' ' + x.product_name).toLowerCase().includes(q)).sort((a, b) => (!!a.gate - !!b.gate) || (b.at - a.at));
    if (!pool.length) { F.innerHTML = `<div class="sp-none">${ic('bag', 30)}<b>Chưa có đơn để hỗ trợ</b><span>Đơn còn bảo hành sẽ hiện ở đây để bạn chọn.</span><div class="btn-row"><button type="button" class="btn btn-ghost" onclick="supBack();go('history')">${ic('file', 14)}Xem đơn</button><button type="button" class="btn btn-primary" onclick="supBack();go('shop')">${ic('store', 14)}Mua hàng</button></div></div>`; return; }
    const room = o ? roomOf(o, f.kind) : 1, kinds = o ? [['replace', 'Đổi sản phẩm mới', o.room_replace], ['refund', 'Hoàn tiền vào ví', o.room_refund]].filter(x => x[2] > 0) : [];
    const card = x => `<span class="sp-oci">${plg(x.product_name, 22)}</span><span class="sp-o1"><b class="ellip">${esc(x.product_name)}</b><small class="muted tnum">${esc(x.code)}</small></span><span class="sp-op${x.gate ? ' gate' : ''}">${x.gate ? esc(/đang có yêu cầu/i.test(x.gate) ? 'Đang xử lý' : x.gate) : 'Còn ' + daysLeft(x.until) + ' ngày'}</span>`;
    const pick = o ? `<div class="sp-ps"><div class="sp-o on">${card(o)}${pool.length > 1 ? `<button type="button" class="sp-lk" onclick="supUnpick()">Đổi đơn</button>` : ''}</div></div>`
      : `<div class="sp-ps">${pool.length > 4 ? `<input class="inp no-ico" id="spOq" type="text" placeholder="Tìm mã đơn hoặc sản phẩm" value="${esc(f.oq || '')}" oninput="supOq(this.value)" autocomplete="off">` : ''}<div class="sp-os" id="spOs">${ords.length ? ords.map(x => `<button type="button" class="sp-o ${x.gate ? 'dis' : ''}" data-code="${esc(x.code)}" onclick="supPickO('${esc(x.code)}')">${card(x)}</button>`).join('') : `<div class="empty sp-e">${q ? 'Không có đơn phù hợp' : 'Không có đơn nào còn hạn hỗ trợ'}</div>`}</div></div>`;
    const qtyH = room > 1 ? `<div class="sp-fld sp-fq"><label>Số lượng lỗi</label><div class="qty"><button type="button" onclick="supQty(-1)" ${f.qty <= 1 ? 'disabled' : ''} aria-label="Giảm">${ic('minus', 14)}</button><input id="spQty" value="${f.qty}" inputmode="numeric" aria-label="Số lượng lỗi" onchange="supQty(0,this.value)"><button type="button" onclick="supQty(1)" ${f.qty >= room ? 'disabled' : ''} aria-label="Tăng">${ic('plus', 14)}</button></div></div>` : '';
    const opts = o ? `<div class="sp-fr"><div class="sp-fld"><label>Hình thức</label><div class="seg sp-kind" id="spKd">${kinds.map(k => `<button type="button" class="${k[0] === f.kind ? 'on' : ''}" onclick="supKind('${k[0]}')">${ic(k[0] === 'replace' ? 'sync' : 'wallet', 14)}${k[1]}</button>`).join('')}</div></div>${qtyH}</div>
      <div class="sp-fld"><label for="spReason">Mô tả vấn đề</label><div class="sp-box"><textarea class="sp-ta2" id="spReason" rows="5" maxlength="300" oninput="supRsn()" placeholder="Ví dụ: không đăng nhập được, báo sai mật khẩu" onkeydown="if((event.ctrlKey||event.metaKey)&&event.key==='Enter')supSend()">${esc(f.reason)}</textarea><div class="sp-tray" id="spNfTray" ${f.files.length ? '' : 'hidden'}></div><div class="sp-bx"><button type="button" class="sp-ib" onclick="document.getElementById('spNfFile').click()" aria-label="Đính kèm ảnh hoặc tệp" data-tip="Đính kèm ảnh, hoặc dán bằng Ctrl+V">${ic('paperclip', 16)}</button><input type="file" id="spNfFile" multiple hidden onchange="supPick(this)"><span class="muted sp-bh">Ảnh hoặc tệp, tối đa 6</span></div></div></div>
      <div class="inline-err" id="wkErr"></div><div class="sp-fa"><button type="button" class="btn btn-ghost no" onclick="supBack()">Hủy</button><button type="button" class="btn btn-primary" onclick="supSend()">${ic('send', 14)}Gửi yêu cầu</button></div>` : '';
    F.innerHTML = pick + opts;
    if (o) paintNfTray();
  }
  window.supRsn = () => keepReason();
  window.supKind = k => { keepReason(); SP.nf.kind = k; SP.nf.qty = 1; paintForm(); };
  window.supUnpick = () => { keepReason(); SP.nf.code = ''; SP.nf.oq = ''; paintForm(); };
  function paintNfTray() { const t = document.getElementById('spNfTray'); if (!t) return; t.innerHTML = trayHtml(SP.nf.files, 'supNfRm'); t.hidden = !SP.nf.files.length; }
  window.supNfRm = k => { SP.nf.files = SP.nf.files.filter(f => f.k !== k); paintNfTray(); };
  window.supOq = v => { SP.nf.oq = v; const s = document.getElementById('spOq'), pos = s ? s.selectionStart : 0; keepReason(); paintForm(); const n = document.getElementById('spOq'); if (n) { n.focus(); try { n.setSelectionRange(pos, pos); } catch (e) { } } };
  window.supPickO = code => { const o = orderOf(code); if (!o) return; if (o.gate) { toast(o.gate, 1); return; } keepReason(); SP.nf.code = code; SP.nf.kind = o.room_replace > 0 ? 'replace' : 'refund'; SP.nf.qty = 1; paintForm(); };
  window.supQty = (d, v) => { keepReason(); const max = Math.max(1, roomOf(orderOf(SP.nf.code), SP.nf.kind)); SP.nf.qty = Math.max(1, Math.min(max, d ? SP.nf.qty + d : (parseInt(v, 10) || 1))); paintForm(); };
  window.supNew = function (code) {
    if (WAR.blocked) { toast('Tài khoản tạm dừng hỗ trợ tự động', 1); return; }
    const o = orderOf(code); SP.nf = { code: o && !o.gate ? o.code : '', kind: o && o.room_replace <= 0 ? 'refund' : 'replace', qty: 1, reason: '', files: [], oq: '' };
    if (!SP.nf.code) { const el = WAR.orders.filter(x => !x.gate && !(x.until && x.until < Date.now() / 1000)); if (el.length === 1) { SP.nf.code = el[0].code; SP.nf.kind = el[0].room_replace > 0 ? 'replace' : 'refund'; } }
    SP.md = 'new'; mdOpen('Gửi yêu cầu hỗ trợ', '', paintForm);
  };
  const byId2 = id => WAR.claims.find(c => c.id === id);
  window.supGoClaim = id => { mdClose(); WANT = null; if (S.tab !== 'support') { go('support'); const w = setInterval(() => { if (byId2(id) && document.getElementById('spUR') !== undefined && S.tab === 'support') { clearInterval(w); SP.sel = id; show(id, true); markSeen(byId2(id)); } }, 120); setTimeout(() => clearInterval(w), 4000); } else { SP.sel = id; show(id, true); markSeen(byId2(id)); } };
  window.supSend = async function () {
    keepReason(); const f = SP.nf, er = document.getElementById('wkErr'); const fail = m => { if (er) { er.textContent = m; er.classList.add('show'); } };
    if (!f.code) { fail('Chọn đơn cần hỗ trợ'); return; } if ((f.reason || '').trim().length < 3) { fail('Nhập mô tả vấn đề'); return; }
    if (SP.busy) return; SP.busy = true; if (er) er.classList.remove('show'); const sb = document.querySelector('#spMdB .btn-primary'); if (sb) sb.classList.add('is-busy');
    try {
      const d = await API.post('/api/warranty', { order: f.code, kind: f.kind, qty: f.qty, reason: f.reason.trim() }); let cl = d.claim;
      if (f.files.length) {
        const ids = []; for (const it of f.files) { try { const r = await fetch('/api/warranty/' + cl.id + '/file', { method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/octet-stream', 'x-filename': encodeURIComponent(it.name) }, body: it.file }); const j = await r.json(); if (j.ok) ids.push(j.file.id); else toast(j.error || 'Không tải được ' + it.name, 1); } catch (e) { toast('Không tải được ' + it.name, 1); } }
        if (ids.length) { try { cl = (await API.post('/api/warranty/' + cl.id + '/say', { text: '', atts: ids, first: true })).claim; } catch (e) { } }
      }
      norm([cl]); const nc = cl; SP.md = 'done'; const T = document.getElementById('spMdT'); if (T) T.textContent = 'Yêu cầu đã được gửi'; const B = document.getElementById('spMdB'); if (B) B.innerHTML = `<div class="sp-ok"><div class="sp-oki">${ic('check', 22)}</div><b>Đã gửi yêu cầu hỗ trợ</b><span class="muted">${esc(nc.product_name || '')}, đơn ${esc(nc.order || f.code)}. Bạn sẽ nhận thông báo ngay khi chúng tôi phản hồi.</span></div>${stepsOf(nc)}<div class="sp-fa"><button class="btn btn-ghost" onclick="supBack()">Đóng</button><button class="btn btn-primary" onclick="supGoClaim(${cl.id})">Xem yêu cầu</button></div>`;
      loadWar().then(() => { norm(WAR.claims); if (S.tab === 'support') { SP.sel = cl.id; show(cl.id, true); } return loadMine(); }).then(() => { if (S.tab === 'history') renderHist(); }).catch(() => { });
    } catch (e) { fail(e.message); } finally { SP.busy = false; }
  };

  window.supTpl = function (ev) {
    ev.stopPropagation(); const old = document.getElementById('spTpl'); if (old) { old.remove(); return; }
    const c = byId(SP.sel); if (!c || !window.SUP_TPL) return; const T = window.SUP_TPL, btn = document.getElementById('spTplB');
    const m = document.createElement('div'); m.id = 'spTpl'; m.className = 'sp-tpl';
    m.innerHTML = `<div class="sp-tpl-h"><input class="inp no-ico" id="spTplQ" type="text" placeholder="Tìm mẫu" autocomplete="off" oninput="supTplQ()"></div><div class="sp-tpl-c" id="spTplC"></div><div class="sp-tpl-l" id="spTplL"></div>`;
    document.body.appendChild(m); const r = btn.getBoundingClientRect(), w = Math.min(460, innerWidth - 16); m.style.width = w + 'px'; m.style.left = Math.max(8, Math.min(innerWidth - w - 8, r.left - 8)) + 'px'; m.style.bottom = (innerHeight - r.top + 8) + 'px';
    SP.tg = 0; window.supTplQ(); const off = e => { if (!m.contains(e.target)) { m.remove(); document.removeEventListener('mousedown', off, true); } }; document.addEventListener('mousedown', off, true);
    setTimeout(() => { const q = document.getElementById('spTplQ'); if (q && matchMedia('(hover:hover)').matches) q.focus(); }, 30);
  };
  window.supTplQ = function () {
    const c0 = byId(SP.sel), T = window.SUP_TPL, q = ((document.getElementById('spTplQ') || {}).value || '').trim().toLowerCase(), C = document.getElementById('spTplC'), L = document.getElementById('spTplL'); if (!C) return;
    C.innerHTML = q ? '' : T.map((g, i) => `<button type="button" class="${i === SP.tg ? 'on' : ''}" onclick="supTplG(${i})">${esc(g[0])}</button>`).join('');
    const rows = []; T.forEach((g, gi) => g[1].forEach((t, ti) => { if (q ? (t[0] + ' ' + t[1] + ' ' + g[0]).toLowerCase().includes(q) : gi === SP.tg) rows.push([gi, ti, t]); }));
    L.innerHTML = rows.length ? rows.map(r => `<button type="button" onclick="supTplUse(${r[0]},${r[1]})"><b>${esc(r[2][0])}</b><span>${esc(window.supTplFill(r[2][1], c0))}</span></button>`).join('') : '<div class="muted sp-tpl-e">Không có mẫu phù hợp</div>';
  };
  window.supTplG = i => { SP.tg = i; window.supTplQ(); };
  window.supTplUse = function (g, t) {
    const c = byId(SP.sel), ta = document.getElementById('spIn'); if (!c || !ta) return; if (window.SUP_TPL[g][2]) { copyTxt(window.supTplFill(window.SUP_TPL[g][1][t][1], c)); const m0 = document.getElementById('spTpl'); if (m0) m0.remove(); toast('Đã sao chép. Dán vào khung chat với ' + ((c.adm || {}).sup || 'nguồn')); return; } const txt = window.supTplFill(window.SUP_TPL[g][1][t][1], c);
    ta.value = ta.value && !/\s$/.test(ta.value) ? ta.value + ' ' + txt : ta.value + txt; draft(c.id).text = ta.value; autosize(ta); sendState(); const m = document.getElementById('spTpl'); if (m) m.remove(); ta.focus();
  };
  var AWANT = null, AF = { q: '', rows: [], code: '', reason: '', kind: 'replace' };
  function aNewForm() { return `<div class="sp-h"><button class="sp-ib sp-back" onclick="supBack()" aria-label="Quay lại">${ic('arrow-left', 18)}</button><div class="sp-ho"><div class="sp-h1"><b>Tạo yêu cầu hỗ trợ</b></div></div></div><div class="sp-form" id="spForm"></div>`; }
  function paintAForm() {
    const F = document.getElementById('spForm'); if (!F) return;
    F.innerHTML = `<div class="sp-two"><div class="sp-ps"><input class="inp no-ico" id="spAq" type="text" placeholder="Tìm mã đơn, khách hoặc sản phẩm" value="${esc(AF.q)}" oninput="supAq(this.value)" autocomplete="off"><div class="sp-os" id="spAs"></div></div><div class="sp-pr"><div class="sp-sel" id="spSel"></div><label class="sp-nlb">Khách cần</label><div class="seg sp-kind" id="spKind"><button type="button" class="${AF.kind === 'replace' ? 'on' : ''}" onclick="supAKind('replace')">${ic('sync', 14)}Đổi sản phẩm mới</button><button type="button" class="${AF.kind === 'refund' ? 'on' : ''}" onclick="supAKind('refund')">${ic('wallet', 14)}Hoàn tiền vào ví</button></div><label class="sp-nlb" for="spAr">Ghi chú gửi khách</label><textarea class="inp no-ico sp-ta2" id="spAr" rows="4" maxlength="300" placeholder="Không bắt buộc">${esc(AF.reason)}</textarea><div class="inline-err" id="wkErr"></div><div class="sp-fa">${kit.actions('supBack()', 'supACreate()', { save: 'Tạo yêu cầu' })}</div></div></div>`;
    paintAs(); paintSel(); if (!AF.rows.length) supAq(AF.q, true);
  }
  function paintSel() {
    const el = document.getElementById('spSel'); if (!el) return; const o = AF.sel;
    el.innerHTML = o ? `<span class="sp-oci">${plg(o.product_name, 28)}</span><div class="sp-selb"><b>${esc(o.product_name)}</b><span class="muted tnum">${esc(o.code)}</span><span class="muted">Khách ${esc(o.username)}, ${fmt(o.total)}</span></div>` : `<div class="sp-selb"><span class="muted">Chọn một đơn trong danh sách</span></div>`;
  }
  function paintAs() {
    const el = document.getElementById('spAs'); if (!el) return;
    el.innerHTML = AF.rows.length ? AF.rows.map(o => `<button type="button" class="sp-o ${o.code === AF.code ? 'on' : ''}" onclick="supAPick('${esc(o.code)}')"><span class="sp-oci">${plg(o.product_name, 22)}</span><span class="sp-o1"><b class="ellip">${esc(o.product_name)}</b><small class="muted tnum">${esc(o.code)}, ${esc(o.username)}</small></span><span class="sp-op tnum">${fmt(o.total)}</span></button>`).join('') : '<div class="empty sp-e">Không có đơn phù hợp</div>';
  }
  window.supAq = (v, now) => { AF.q = v; later('spaq', async () => { try { const d = await API.get('/api/admin/orders?' + qs({ from: 0, to: Math.floor(Date.now() / 1000) + 86400, size: 10, q: v.trim() })); AF.rows = d.rows; paintAs(); } catch (e) { } }, now ? 0 : 250); };
  window.supAKind = k => { const r = document.getElementById('spAr'); if (r) AF.reason = r.value; AF.kind = k; paintAForm(); };
  window.supAPick = code => { const r = document.getElementById('spAr'); if (r) AF.reason = r.value; AF.code = code; AF.sel = AF.rows.find(o => o.code === code) || AF.sel; paintAs(); paintSel(); };
  window.supANew = () => { AF = { q: '', rows: [], code: '', reason: '' }; SP.md = 'anew'; mdOpen('Tạo yêu cầu hỗ trợ', '', paintAForm); };
  window.supACreate = async function () {
    const r = document.getElementById('spAr'), er = document.getElementById('wkErr'); if (r) AF.reason = r.value;
    if (!AF.code) { er.textContent = 'Chọn đơn cần hỗ trợ'; er.classList.add('show'); return; } if (SP.busy) return; SP.busy = true;
    try { const d = await API.post('/api/admin/warranty', { order: AF.code, reason: AF.reason.trim(), kind: AF.kind }); toast('Đã tạo yêu cầu hỗ trợ'); mdClose(); await loadAdm(true); show(d.claim.id, true); }
    catch (e) { er.textContent = e.message; er.classList.add('show'); } finally { SP.busy = false; }
  };
  window.supAdm = async function (code) {
    closeDrawer();
    try {
      const d = await API.get('/api/admin/warranty?status=all&order=' + encodeURIComponent(code)), cl = d.claims;
      if (cl.length) { AWANT = (cl.find(isOpenSt) || cl[0]).id; go('admin', 'sup'); return; }
      $('#msgExtra').innerHTML = `<div class="seg" id="spKQ"><button type="button" class="on" data-k="replace" onclick="$$('#spKQ button').forEach(b=>b.classList.toggle('on',b===this))">${ic('sync', 14)}Đổi sản phẩm mới</button><button type="button" data-k="refund" onclick="$$('#spKQ button').forEach(b=>b.classList.toggle('on',b===this))">${ic('wallet', 14)}Hoàn tiền vào ví</button></div>`; confirmBox({ title: 'Tạo yêu cầu hỗ trợ', body: 'Tạo yêu cầu cho đơn ' + code + '. Khách sẽ nhận thông báo.', keepExtra: true, ok: 'Tạo yêu cầu', onOk: async () => { try { const r = await API.post('/api/admin/warranty', { order: code, kind: ($('#spKQ .on') || {}).dataset?.k || '' }); toast('Đã tạo yêu cầu hỗ trợ'); AWANT = r.claim.id; go('admin', 'sup'); } catch (e) { toast(e.message, 1); } } });
    } catch (e) { toast(e.message, 1); }
  };

  function enterUser(code) {
    mount(); const l = WAR.claims.slice().sort((a, b) => lastAt(b) - lastAt(a)); let sel = null;
    if (code) { const th = WAR.claims.filter(c => c.order === code).sort((a, b) => b.id - a.id), open = th.find(isOpenSt); if (open || th.length) sel = (open || th[0]).id; else { const o = orderOf(code); if (o && !o.gate) setTimeout(() => supNew(code), 60); } }
    else if (!mob()) sel = l.length ? l[0].id : null;
    SP.q = ''; SP.flt = 'all'; const q = document.getElementById('spQU'); if (q) q.value = ''; SP.grp = ''; SP.lim = 40; if (DD.spGU) ddSet('spGU', '');
    show(sel, true); if (typeof sel === 'number') markSeen(byId(sel));
  }
  window.supOpen = function (code) { closeDrawer(); WANT = code || null; go('support'); };
  const _g = go;
  go = function (tab, a) {
    if (tab !== 'support') return _g.apply(this, arguments);
    if (!ME) { openAuth('login'); return; }
    if (isAdmin() && !(ME && ME.imp)) { return _g('admin', 'sup'); }
    mount(); S.tab = 'support'; document.querySelectorAll('.view').forEach(v => v.classList.toggle('active', v.id === 'view-support'));
    try { history.replaceState(null, '', '#support'); } catch (e) { }
    document.body.classList.remove('m-admin'); document.body.classList.add('m-shop'); const dock = document.getElementById('socialDock'); if (dock) dock.style.display = 'none'; window.scrollTo(0, 0);
    renderRail(); const w = WANT; WANT = null;
    loadWar().then(() => { if (S.tab === 'support') enterUser(w); });
  };
  const _as = admShow;
  admShow = async function (s) {
    mount();
    if (s !== 'sup') { SP.on = false; const r = await _as.apply(this, arguments); if (s === 'orders') loadAdm(false); return r; }
    const was = S.tab === 'admin' && S.adm === 'sup' && SP.on;
    await _as.apply(this, arguments);
    await loadAdm(true); SP.on = true;
    if (AWANT) { const id = AWANT; AWANT = null; SP.q = ''; SP.flt = 'all'; show(byId(id) ? id : null, true); if (byId(id)) markSeen(byId(id)); return; }
    if (was) { refreshOnPage(); return; }
    SP.q = ''; SP.flt = 'all'; const q = document.getElementById('spQA'); if (q) q.value = ''; SP.grp = ''; SP.lim = 40; if (DD.spGA) ddSet('spGA', '');
    const l = filtered(); show(mob() ? null : (l.length ? l[0].id : null), true); if (typeof SP.sel === 'number') markSeen(byId(SP.sel));
  };

  const _oo = openOrder;
  openOrder = async function (id, admin) {
    window.__preCl = (admin === undefined ? isAdmin() : admin) && isAdmin() ? API.get('/api/admin/warranty?status=all&order=' + encodeURIComponent(id)).catch(() => null) : null;
    const asAdm = (admin === undefined ? isAdmin() : admin) && isAdmin();
    if (!asAdm && ME) { if (!window.__warOk) await loadWar(); else loadWar(); }
    await _oo.apply(this, arguments);
    if ((admin === undefined ? isAdmin() : admin) && isAdmin()) { await adminDrawer(id); return; }
    const o = ORD.find(x => x.id === id); if (!o || !ME || !((o.st === 'DONE' || o.st === 'PART') && o.delivered > 0)) return;
    const w = (o.raw && o.raw.war) || { t: '' }, rc = w.r || id, body = document.querySelector('#drawer .dw-body'); if (!body || document.getElementById('warSec')) return;
    const th = WAR.claims.filter(c => c.order === rc).sort((a, b) => b.id - a.id), can = WAR.orders.some(e => e.code === rc && !e.gate), last = th[0];
    const st = last ? chipOfUser(last) : '';
    const nowS = Date.now() / 1000, un = o.raw && o.raw.warranty_until, none = !un || w.s === 'none';
    const wtxt = w.s === 'replace' ? (w.t || 'Đơn đổi') : none ? 'Không hỗ trợ' : un < nowS ? 'Đã hết hạn' : 'Còn ' + daysLeft(un) + ' ngày, đến ' + dm(un);
    const kv = body.querySelector('.kv'); if (kv) kv.insertAdjacentHTML('beforeend', `<span>Bảo hành</span><span class="v${none || (un && un < nowS) ? ' muted' : ''}" id="warSec">${esc(wtxt)}</span>${last ? `<span>Hỗ trợ</span><span class="v">${st}</span>` : ''}`);
    const closed = last && !isOpenSt(last), want = !closed && (last || can);
    if (want) { let ft = document.querySelector('#drawer .dw-foot'); if (!ft) { document.getElementById('drawer').insertAdjacentHTML('beforeend', '<div class="dw-foot"></div>'); ft = document.querySelector('#drawer .dw-foot'); } ft.insertAdjacentHTML('afterbegin', `<button class="btn btn-ghost btn-sm" id="warOrdBtn" style="margin-right:auto;width:auto" onclick="supOpen('${rc}')">${ic('msg', 13)}${th.length ? 'Xem yêu cầu hỗ trợ' : 'Yêu cầu hỗ trợ'}</button>`); }
  };
  async function adminDrawer(code) {
    const body = document.querySelector('#drawer .dw-body'); if (!body || document.getElementById('warSec')) return;
    let cl = []; try { const r = await (window.__preCl || API.get('/api/admin/warranty?status=all&order=' + encodeURIComponent(code))); if (!r) return; cl = r.claims; } catch (e) { return; }
    if (document.getElementById('warSec')) return;
    if (cl.length) (body.querySelector('.pp-a .kv') || body).insertAdjacentHTML('beforeend', `<span>Hỗ trợ</span><span class="v" id="warSec">${chipOfUser(cl[0])}</span>`);
    let ft = document.querySelector('#drawer .dw-foot'); if (!ft) { document.getElementById('drawer').insertAdjacentHTML('beforeend', '<div class="dw-foot"></div>'); ft = document.querySelector('#drawer .dw-foot'); }
    ft.insertAdjacentHTML('afterbegin', `<button class="btn btn-ghost btn-sm" style="margin-right:auto;width:auto" onclick="supAdm('${esc(code)}')">${ic('msg', 13)}${cl.length ? 'Xem yêu cầu hỗ trợ' : 'Tạo yêu cầu hỗ trợ'}</button>`);
  }
  function chipOfUser(c) { const a = S.tab; return isOpenSt(c) ? (c.last === 'admin' ? stTxt('st-run', 'Đã phản hồi') : stTxt('st-wait', adm() ? 'Chờ phản hồi' : 'Đã tiếp nhận')) : c.status === 'rejected' ? stTxt('st-err', 'Từ chối') : c.status === 'cancelled' ? stTxt('st-idle', 'Đã đóng') : stTxt('st-ok', RES(c)); }

  const WCLS = { pending: 'st-wait', active: 'st-ok', done: 'st-ok', rejected: 'st-err', expired: 'st-idle', none: 'st-idle', replace: 'st-idle' };
  function decorate() {
    document.querySelectorAll('#hBody tr.clickable').forEach(tr => {
        const m = /openOrder\('([^']+)'/.exec(tr.getAttribute('onclick') || ''); const last = tr.lastElementChild; if (!m || !last) return;
        const o = ORD.find(x => x.id === m[1]), w = (o && o.raw && o.raw.war) || { s: '', t: '' }, code = w.r || m[1];
        if (!tr.querySelector('.td-war')) {
          const st5 = tr.children[4]; const os = (o && o.raw && o.raw.status) || '', hd = o && o.raw && o.raw.hold, spec = { processing: hd ? ['st-run', 'Đang chuẩn bị', 'Chậm nhất ' + hmd(hd.until)] : ['st-run', 'Đang xử lý', 'Tự cập nhật khi xong'], failed: o && o.raw && o.raw.cancelled ? ['st-idle', 'Đã hủy', 'Đã hoàn tiền vào ví'] : ['st-err', 'Chưa giao được', 'Đã hoàn tiền vào ví'], refunded: ['st-idle', 'Đã hoàn tiền', 'Vào ví của bạn'] }[os]; if (!(o && o.raw && o.raw.warranty_until) && !spec) tr.classList.add('no-war'); if (st5 && st5 !== last) st5.classList.add('td-oc');
          const until = o && o.raw && o.raw.warranty_until, now = Date.now() / 1000, cl = WAR.claims.find(c => c.order === code && isOpenSt(c));
          let main = '', cls = 'st-idle', sub = '';
          if (w.s === 'replace') { main = w.t || 'Đơn đổi'; }
          else if (!until || w.s === 'none') { main = 'Không hỗ trợ'; }
          else if (until < now) { main = 'Hết hạn'; sub = 'từ ' + dm(until); }
          else { main = 'Còn ' + daysLeft(until) + ' ngày'; cls = 'st-ok'; sub = 'đến ' + dm(until); }
          const lc = WAR.claims.filter(c => c.order === code).sort((x, y) => y.id - x.id)[0]; let tone = '';
          if (os === 'partial') { sub = `Giao ${o.raw.delivered}/${o.raw.qty}, đã hoàn phần thiếu`; tone = 'go'; }
          if (cl) { sub = cl.last === 'admin' ? 'Hỗ trợ: đã phản hồi' : 'Hỗ trợ: đã tiếp nhận'; tone = 'go'; }
          else if (lc && lc.status === 'done') { sub = 'Bảo hành thành công'; tone = 'ok'; }
          else if (lc && lc.status === 'rejected') { sub = 'Chưa đủ điều kiện bảo hành'; tone = 'bad'; }
          if (spec && !cl) { [cls, main, sub] = spec; tone = ''; }
          last.insertAdjacentHTML('beforebegin', `<td class="td-war nowrap${spec && !cl ? ' td-sp' : ''}"><span class="sp-wc">${stTxt(cls, main)}${sub ? `<small class="tnum ${tone ? 'sp-wo ' + tone : 'muted'}">${esc(sub)}</small>` : ''}</span></td>`);
        }
        const acts = last.querySelector('.row-acts'); if (!acts || acts.querySelector('.hs-btn')) return;
        const lc = WAR.claims.filter(c => c.order === code).sort((x, y) => y.id - x.id)[0], open = WAR.claims.find(c => c.order === code && isOpenSt(c)), ok = WAR.orders.find(e => e.code === code && !e.gate && !(e.until && e.until < Date.now() / 1000));
        if (open) acts.insertAdjacentHTML('afterbegin', `<button class="icon-btn hs-btn on" onclick="event.stopPropagation();supOpen('${esc(code)}')" data-tip="Xem yêu cầu hỗ trợ" aria-label="Mở yêu cầu hỗ trợ">${ic('msg', 15)}</button>`);
        else if (ok && !WAR.blocked && !lc) acts.insertAdjacentHTML('afterbegin', `<button class="icon-btn hs-btn" onclick="event.stopPropagation();supNew('${esc(code)}')" data-tip="Yêu cầu hỗ trợ, bảo hành" aria-label="Yêu cầu hỗ trợ">${ic('msg', 15)}</button>`);
        last.style.width = '124px';
      });
  }
  var hObs = null;
  function watchHist() { const hb = document.getElementById('hBody'); if (!hb || hObs) return; hObs = new MutationObserver(() => decorate()); hObs.observe(hb, { childList: true, subtree: true }); }
  function wrapHist() {
    if (typeof renderHist !== 'function' || renderHist._war) return;
    const orig = renderHist;
    renderHist = function () {
      orig.apply(this, arguments);
      if (ME && !WAR.loaded && !WAR._ld) { WAR._ld = 1; loadWar().then(() => { WAR.loaded = 1; if (S.tab === 'history') renderHist(); }).catch(() => { }); }
      const hb = document.getElementById('hBody'), tbl = hb && hb.closest('table'), thr = tbl && tbl.querySelector('thead tr');
      if (thr && !thr.querySelector('.th-war')) {
        thr.innerHTML = '<th>Thời gian</th><th>Mã đơn</th><th>Sản phẩm</th><th class="num">Thanh toán</th><th class="th-oc">Tình trạng đơn</th><th class="th-war">Tình trạng</th><th class="th-act">Thao tác</th>';
      }
      decorate(); watchHist();
      const em = document.querySelector('#hBody td[colspan]'); if (em) em.colSpan = 7;
    };
    renderHist._war = 1;
  }
  wrapHist(); document.addEventListener('DOMContentLoaded', wrapHist);

  var booted = null;
  async function announce(first) {
    const a = isAdmin(), onPage = (S.tab === 'support') || (S.tab === 'admin' && S.adm === 'sup');
    if (a) await loadAdm(onPage && S.tab === 'admin'); else await loadWar();
    if (onPage) refreshOnPage();
  }
  function refreshOnPage() { list(); if (!mob() && SP.sel !== 'new' && SP.sel !== 'anew' && !(typeof SP.sel === 'number' && byId(SP.sel))) { const l0 = filtered(); if (l0.length) { show(l0[0].id, true); markSeen(byId(l0[0].id)); return; } } const c = typeof SP.sel === 'number' ? byId(SP.sel) : null; if (c) { const t = document.getElementById('spIn'); paintHead(c); paintMsgs(c, false); if (!isOpenSt(c) || !t) paintComposer(c); if (SP.act && !isOpenSt(c)) { SP.act = null; paintAct(c); } markSeen(c); } }
  const _am = applyMe;
  applyMe = function () {
    _am.apply(this, arguments);
    if (typeof ME !== 'undefined' && ME) { const k = ME.id + ':' + (ME.role || ''); if (booted !== k) { booted = k; mount(); announce(true).catch(() => { }); } }
    else { booted = null; WAR = EMPTY(); ADMW = { claims: [], pending: 0, unread: 0, full: false }; paintBadges(); }
  };
  const _cs = connectStream;
  connectStream = function () {
    _cs.apply(this, arguments);
    if (typeof es !== 'undefined' && es) es.addEventListener('message', ev => { let m; try { m = JSON.parse(ev.data); } catch (e) { return; } if (m && m.what === 'warranty') later('warlive', function run() { if (SP.busy) { later('warlive', run, 200); return; } announce(false).catch(() => { }); }, 300); });
  };
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible' && typeof SP.sel === 'number') { const c = byId(SP.sel); if (c) markSeen(c); } });
  window.warState = () => ({ WAR, ADMW, SP });
})();
