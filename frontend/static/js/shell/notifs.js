'use strict';
(function () {
  const NF = { items: [], unread: 0, by: {}, hl: new Set(), filter: '', maxId: 0, who: '', open: false, more: true, busy: false };
  window.NF = NF;
  Object.defineProperty(NF, 'prefs', { get() { const n = (window.PUB && PUB.ops && PUB.ops.notif) || {}; return { on: true, popup: n.popup !== false, sound: n.sound !== false, volume: n.volume == null ? 60 : +n.volume, groups: {} }; } });
  const isA = () => !!(ME && ME.role === 'admin');
  const GU = [['order', 'Đơn hàng', 'file'], ['wallet', 'Ví', 'wallet'], ['support', 'Hỗ trợ', 'headset'], ['shop', 'Cửa hàng', 'shopping-bag'], ['account', 'Tài khoản', 'user']];
  const GA = [['order', 'Đơn hàng', 'file'], ['wallet', 'Ví và nạp tiền', 'wallet'], ['support', 'Hỗ trợ', 'headset'], ['customer', 'Khách hàng', 'users'], ['cost', 'Giá nhập', 'tag'], ['source', 'Nguồn và kho', 'truck'], ['team', 'HĐQT', 'calendar'], ['sys', 'Bảo mật', 'shield']];
  const groups = () => isA() ? GA : GU;
  const gInfo = k => groups().concat(GU, GA).find(g => g[0] === k) || [k, 'Khác', 'bell'];
  const ago = t => {
    const s = Math.max(0, Math.round(Date.now() / 1000 - t));
    if (s < 45) return 'Vừa xong'; if (s < 3600) return Math.round(s / 60) + ' phút trước'; if (s < 86400) return Math.floor(s / 3600) + ' giờ trước';
    const d = new Date(t * 1000), p = n => String(n).padStart(2, '0'); return p(d.getDate()) + '/' + p(d.getMonth() + 1) + ' ' + p(d.getHours()) + ':' + p(d.getMinutes());
  };
  const allowed = n => { const p = (window.PUB && PUB.ops && PUB.ops.notif && PUB.ops.notif.pop) || {}; return p[n.ref] !== false; };

  let AC = null, pend = null;
  const BELL = { order: 1175, wallet: 1319, support: 988, cost: 784, customer: 1047, shop: 1175, account: 1047 };
  function bell(f, t0, vol) {
    [[1, 1], [2.76, .5], [5.4, .22], [8.93, .1]].forEach(([r, a], k) => {
      const o = AC.createOscillator(), gn = AC.createGain(); o.type = 'sine'; o.frequency.value = f * r;
      gn.gain.setValueAtTime(.0001, t0); gn.gain.exponentialRampToValueAtTime(Math.max(.0002, vol * a), t0 + .008); gn.gain.exponentialRampToValueAtTime(.0001, t0 + (k ? .5 : 1.1) / (k ? 1 : 1));
      o.connect(gn); gn.connect(AC.destination); o.start(t0); o.stop(t0 + 1.2);
    });
  }
  function play(g) {
    try {
      const t = AC.currentTime + .02, vol = Math.max(0, Math.min(100, NF.prefs.volume)) / 100 * .22, f = BELL[g] || BELL.order; window.__chimes = (window.__chimes || 0) + 1;
      bell(f, t, vol); bell(f * 1.26, t + .22, vol * .9); bell(f, t + .62, vol * .8); bell(f * 1.26, t + .84, vol * .7);
    } catch (e) { }
  }
  function sound(g) {
    if (!NF.prefs.sound || NF.prefs.volume <= 0) return;
    try {
      AC = AC || new (window.AudioContext || window.webkitAudioContext)();
      if (AC.state === 'suspended') AC.resume().catch(() => { });
      if (AC.state === 'running') play(g); else { pend = g; window.__chimePending = true; }
    } catch (e) { pend = g; window.__chimePending = true; }
  }
  const unlock = () => { if (!pend) return; const g = pend; pend = null; window.__chimePending = false; try { AC = AC || new (window.AudioContext || window.webkitAudioContext)(); AC.resume().then(() => play(g)).catch(() => { }); } catch (e) { } };
  ['pointerdown', 'keydown', 'touchstart', 'click'].forEach(ev => document.addEventListener(ev, unlock, true));
  window.nfSound = sound;

  window.nfBell = cls => (typeof ME === 'undefined' || !ME) ? '' : `<button class="${cls} nf-bell" onclick="nfToggle(event)" aria-label="Thông báo" aria-haspopup="dialog" data-tip="Thông báo">${ic('bell', 16)}<i class="bell-n tnum" ${NF.unread ? '' : 'hidden'}>${NF.unread > 99 ? '99+' : NF.unread || ''}</i></button>`;
  window.supBell = window.nfBell;
  function badge() {
    document.querySelectorAll('.nf-bell').forEach(b => { const i = b.querySelector('.bell-n'); if (i) { i.textContent = NF.unread > 99 ? '99+' : NF.unread || ''; i.hidden = !NF.unread; } });
    if (window.__setTitleN) window.__setTitleN(NF.unread);
  }

  const uniq = l => { const k = new Set(); return l.filter(n => { const x = n.grp === 'support' ? 'i' + n.id : n.title + '|' + (n.body || ''); return k.has(x) ? false : k.add(x); }); };
  const row = n => { const g = gInfo(n.grp); return `<button type="button" class="nf-i ${n.read && !NF.hl.has(n.id) ? '' : 'un'}" data-id="${n.id}" onclick="nfOpen(${n.id})"><span class="nf-ic g-${esc(n.grp)}">${ic(g[2], 15)}</span><span class="nf-tx"><b>${esc(n.title)}</b>${n.body ? `<span>${esc(n.body)}</span>` : ''}<small>${ago(n.created_at)}</small></span></button>`; };
  const chips = () => '';
  const cats = () => { if (!isA()) return ''; const c = {}; NF.items.forEach(n => { c[n.grp] = (c[n.grp] || 0) + 1; }); return `<div class="nf-cats">${[['', 'Tất cả', NF.items.length]].concat(GA.map(g => [g[0], g[1], c[g[0]] || 0])).map(x => `<button type="button" class="${(NF.filter || '') === x[0] ? 'on' : ''}" onclick="nfFilter('${x[0]}')">${x[1]}${x[2] ? `<i class="tnum">${x[2]}</i>` : ''}</button>`).join('')}</div>`; };
  const list = (max) => { const l = NF.items.filter(n => !NF.filter || n.grp === NF.filter).slice(0, max || 200); return l.length ? uniq(l).map(row).join('') : `<div class="nf-empty"><b>Chưa có thông báo</b><span>${isA() ? 'Đơn, tiền nạp và yêu cầu hỗ trợ mới sẽ tự hiện ở đây.' : 'Phản hồi hỗ trợ sẽ tự hiện ở đây.'}</span></div>`; };

  function paintPanel() {
    const p = document.getElementById('nfPanel'); if (!p) return;
    p.innerHTML = `<div class="nf-h"><b>Thông báo</b>${isA() ? `<span class="nf-hb"><button type="button" class="icon-btn" onclick="nfClose();go('admin','cfg');cfgGo('tg')" aria-label="Cài đặt thông báo" data-tip="Cài đặt">${ic('settings', 15)}</button></span>` : ''}</div>${chips()}<div class="nf-list">${list(30)}</div><div class="nf-f"><button type="button" class="btn btn-ghost btn-sm" onclick="nfClose();go('notifs')">Xem tất cả</button></div>`;
  }
  function paintPage() {
    const m = document.getElementById('nfMain'); if (!m) return;
    m.innerHTML = `<div class="pg-sh"><h3>Tất cả thông báo</h3></div>${cats()}<div class="nf-list nf-full">${list(500)}</div>${NF.more && NF.items.length >= 40 ? kit.more('nfMore()') : ''}`;
  }
  const paintAll = () => { badge(); paintPanel(); paintPage(); };

  window.nfToggle = ev => {
    if (ev) ev.stopPropagation();
    if (NF.open) { nfClose(); return; }
    let p = document.getElementById('nfPanel');
    if (!p) { document.body.insertAdjacentHTML('beforeend', '<div class="nf-panel" id="nfPanel" role="dialog" aria-label="Thông báo"></div>'); p = document.getElementById('nfPanel'); }
    const b = ev && ev.currentTarget || document.querySelector('.nf-bell'), r = b ? b.getBoundingClientRect() : { left: innerWidth - 60, right: innerWidth - 20, top: 20, bottom: 56 };
    const w = Math.min(380, innerWidth - 24); p.style.width = w + 'px'; p.style.left = Math.max(12, Math.min(r.right - w, innerWidth - w - 12)) + 'px';
    if (r.top > innerHeight / 2) { p.style.top = 'auto'; p.style.bottom = (innerHeight - r.top + 8) + 'px'; p.style.maxHeight = Math.min(560, r.top - 24) + 'px'; } else { p.style.bottom = 'auto'; p.style.top = (r.bottom + 8) + 'px'; p.style.maxHeight = Math.min(560, innerHeight - r.bottom - 24) + 'px'; }
    NF.open = true; snap(); paintPanel(); requestAnimationFrame(() => p.classList.add('open'));
    nfSync(false).then(() => { snap(); paintPanel(); });
    clearTimeout(NF.rt); NF.rt = setTimeout(autoRead, 1500);
  };
  const snap = () => NF.items.forEach(n => { if (!n.read) NF.hl.add(n.id); });
  const autoRead = () => { const ids = NF.items.filter(n => !n.read).map(n => n.id); if (ids.length) markRead(ids, true); };
  window.nfClose = () => { NF.open = false; clearTimeout(NF.rt); NF.hl.clear(); const p = document.getElementById('nfPanel'); if (p) p.classList.remove('open'); paintAll(); };
  document.addEventListener('pointerdown', e => { if (NF.open && !e.target.closest('#nfPanel') && !e.target.closest('.nf-bell')) nfClose(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && NF.open) nfClose(); });
  window.nfFilter = k => { NF.filter = k; paintPanel(); paintPage(); };

  function target(n) {
    if (isA()) { const L = { sources: () => { go('admin', 'products'); setTimeout(() => CP.setView('sources'), 60); }, team: () => teamSub(n.ref === 'team_fund' ? 'money' : 'chat'), log: () => { go('admin', 'cfg'); cfgGo('audit', 'log'); } }; if (L[n.link]) L[n.link](); else if (n.link) go('admin', n.link); return; }
    if (n.link === 'support') { go('support'); } else if (n.link) go(n.link);
  }
  window.nfOpen = id => {
    const n = NF.items.find(x => x.id === id); if (!n) return;
    markRead([id]); nfClose(); target(n);
  };
  async function markRead(ids, quiet) {
    const hit = NF.items.filter(n => ids.includes(n.id) && !n.read); if (!hit.length) return;
    hit.forEach(n => { n.read = true; NF.unread = Math.max(0, NF.unread - 1); NF.by[n.grp] = Math.max(0, (NF.by[n.grp] || 0) - 1); }); if (quiet) badge(); else paintAll();
    try { await API.post('/api/notifs/read', { ids }); } catch (e) { }
  }
  window.nfReadAll = async () => {
    const g = NF.filter; NF.items.forEach(n => { if (!g || n.grp === g) n.read = true; });
    if (g) { NF.unread = Math.max(0, NF.unread - (NF.by[g] || 0)); NF.by[g] = 0; } else { NF.unread = 0; NF.by = {}; }
    paintAll();
    try { const d = await API.post('/api/notifs/read', g ? { all: true, group: g } : { all: true }); NF.unread = d.unread; badge(); } catch (e) { }
  };

  function toastBox() { let b = document.getElementById('nfToasts'); if (!b) { document.body.insertAdjacentHTML('beforeend', '<div class="nf-toasts" id="nfToasts" aria-live="polite"></div>'); b = document.getElementById('nfToasts'); } return b; }
  function popup(n, opt) {
    if (!NF.prefs.popup || / đang họp$/.test(n.title || '')) return; const t0 = Date.now(); if (n.id && (n.grp === 'cost' || n.grp === 'team' && S.tab === 'admin' && S.adm === 'team')) return;
    const b = toastBox(), g = gInfo(n.grp), el = document.createElement('div'); el.className = 'nf-t';
    el.innerHTML = `<button type="button" class="nf-tb" aria-label="${esc(n.title)}"><span class="nf-ic g-${esc(n.grp)}">${ic(g[2], 16)}</span><span class="nf-tx"><b>${esc(n.title)}</b>${n.body ? `<span>${esc(n.body)}</span>` : ''}${opt && opt.cta ? `<small>${esc(opt.cta)}</small>` : ''}</span></button><button type="button" class="nf-x" aria-label="Đóng">${ic('x', 14)}</button>`;
    const kill = () => { el.classList.remove('in'); setTimeout(() => el.remove(), 220); };
    el.querySelector('.nf-tb').onclick = () => { kill(); if (opt && opt.all) { go('notifs'); } else if (n.id) nfOpen(n.id); };
    el.querySelector('.nf-x').onclick = kill;
    let tm = setTimeout(kill, 5000); el.onmouseenter = () => clearTimeout(tm); el.onmouseleave = () => { tm = setTimeout(kill, 3000); };
    b.appendChild(el); while (b.children.length > 3) b.firstChild.remove();
    requestAnimationFrame(() => el.classList.add('in'));
  }

  const lsk = () => 'nf_seen_' + (ME ? ME.id : 0);
  async function nfSync(initial) {
    if (!ME || NF.busy) return; NF.busy = true;
    try {
      const d = await API.get('/api/notifs?limit=40');
      const fresh = d.items.filter(n => !n.read && n.id > NF.maxId);
      NF.items = d.items; NF.unread = d.unread; NF.by = d.by || {}; NF.more = d.items.length >= 40;
      const top = d.items.length ? d.items[0].id : 0;
      if (initial) {
        const seen = +LS.get(lsk(), 0) || 0, sk = 'nf_sess_' + ME.id; let shown = false; try { shown = !!sessionStorage.getItem(sk); sessionStorage.setItem(sk, '1'); } catch (e) { }
        const nw = d.items.filter(n => !n.read && allowed(n) && (n.id > seen || !shown));
        if (nw.length === 1) { popup(nw[0]); sound(nw[0].grp); }
        if (top) LS.set(lsk(), top);
      } else {
        const nw = fresh.filter(allowed).slice(0, 3); nw.reverse().forEach(n => popup(n)); if (nw.length) sound(nw[nw.length - 1].grp);
        if (top) LS.set(lsk(), top);
      }
      NF.maxId = Math.max(NF.maxId, top);
    } catch (e) { } finally { NF.busy = false; }
    paintAll();
  }
  window.nfSync = nfSync;
  window.nfMore = async () => {
    const last = NF.items.length ? NF.items[NF.items.length - 1].id : 0; if (!last) return;
    try { const d = await API.get('/api/notifs?limit=50&before=' + last); NF.items = NF.items.concat(d.items); NF.more = d.items.length >= 50; } catch (e) { } paintPage();
  };
  function live(n) {
    if (!n || NF.items.some(x => x.id === n.id)) return;
    NF.items.unshift(n); NF.unread++; NF.by[n.grp] = (NF.by[n.grp] || 0) + 1; NF.maxId = Math.max(NF.maxId, n.id); if (ME) LS.set(lsk(), n.id);
    paintAll();
    if (allowed(n)) { popup(n); sound(n.grp); }
  }
  const _cs = connectStream;
  connectStream = function () {
    _cs.apply(this, arguments);
    if (typeof es === 'undefined' || !es) return;
    let first = true; es.addEventListener('open', () => { if (first) { first = false; return; } nfSync(false); });
    es.addEventListener('message', ev => {
      let m; try { m = JSON.parse(ev.data); } catch (e) { return; } if (!m || m.type !== 'notif' || !ME) return;
      if (m.to === 0 ? isA() : m.to === ME.id) live(m.n);
    });
  };

  window.nfTest = () => { const o = (window.DR && DR.ops) || null; if (o && window.PUB) { PUB.ops = PUB.ops || {}; PUB.ops.notif = { popup: !!o.nPopup, sound: !!o.nSound, volume: +o.nVol || 0 }; } sound('order'); popup({ id: 0, grp: 'order', title: 'Thông báo thử', body: 'Pop-up và âm thanh đang hoạt động.' }); };

  function mountPage() {
    if (document.getElementById('view-notifs')) return; const m = $('.main'); if (!m) return;
    m.insertAdjacentHTML('beforeend', `<section class="view" id="view-notifs"><div class="pg pg-narrow"><div class="pg-hd"><h1>Thông báo</h1></div><div class="card pg-card" id="nfMain"></div></div></section>`);
  }
  const _go = go;
  go = function (tab, adm) {
    if (tab !== 'notifs') return _go.apply(this, arguments);
    if (!ME) { openAuth('login'); return; }
    mountPage(); S.tab = 'notifs'; $$('.view').forEach(v => v.classList.toggle('active', v.id === 'view-notifs'));
    try { history.replaceState(null, '', '#notifs'); } catch (e) { }
    document.body.classList.remove('m-admin'); document.body.classList.add('m-shop'); window.scrollTo(0, 0);
    NF.filter = ''; snap(); paintAll(); nfSync(false).then(() => { snap(); paintAll(); }); clearTimeout(NF.rt); NF.rt = setTimeout(autoRead, 1800); if (typeof renderRail === 'function') renderRail();
  };

  const _am = applyMe;
  applyMe = function () {
    _am.apply(this, arguments);
    const k = ME ? ME.id + ':' + ME.role : '';
    if (k !== NF.who) {
      NF.who = k; NF.items = []; NF.unread = 0; NF.by = {}; NF.maxId = 0; NF.filter = '';
      const t = document.getElementById('nfToasts'); if (t) t.innerHTML ? t.innerHTML = '' : 0; nfClose();
      if (ME) nfSync(true);
      badge();
    }
  };
  badge();
})();
