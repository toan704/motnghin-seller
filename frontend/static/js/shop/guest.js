'use strict';
(function () {
  const PF_RE = PLATFORMS.map(p => ({ ...p, rx: new RegExp(p.re, 'i') }));
  const slug = s => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') || 'khac';
  const pfBase = p => {
    const hit = PF_RE.find(x => x.rx.test(p.name));
    if (hit) return { k: hit.k, n: hit.n, c: hit.c, d: hit.d, src: hit.src || '', icon: '' };
    const w = String(p.name || '').trim().split(/\s+/)[0] || 'Khác';
    return { k: 'x-' + slug(w), n: w, c: '', d: '', icon: '' };
  };
  const plats = () => (CFG.shop && CFG.shop.platforms) || {};
  const pfOf = (p, ov) => {
    const b = pfBase(p), o = (ov || plats())[b.k];
    if (o) { if (o.n) b.n = o.n; if (o.icon) { b.icon = o.icon; b.d = ''; b.src = ''; } }
    return b;
  };
  const view = () => { const v = LS.get('rs_view', ''); return v === 'list' || v === 'card' ? v : ((CFG.shop && CFG.shop.view) === 'list' ? 'list' : 'card'); };
  const imgBy = {};
  const logoHtml = (pf, z) => {
    if (pf.icon) return `<span class="g-ic" style="color:var(--brand)">${ic(pf.icon, Math.round(z * .92))}</span>`;
    if (pf.src) return `<img src="${esc(pf.src)}" alt="" width="${z}" height="${z}" class="g-lg-img" style="object-fit:contain">`;
    if (pf.d) return `<svg width="${z}" height="${z}" viewBox="0 0 24 24" style="color:${pf.c}" aria-hidden="true"><path fill="currentColor" d="${pf.d}"/></svg>`;
    const src = imgBy[pf.k];
    return src ? `<img src="${esc(src)}" alt="" width="${z}" height="${z}" class="g-lg-img">` : ic('shopping-bag', Math.round(z * .8));
  };
  const prodLogo = (p, z) => p.icon ? `<span class="g-ic" style="color:${okColor(p.accent) || 'var(--brand)'}">${ic(p.icon, Math.round(z * .92))}</span>` : logoHtml(pfOf(p), z);
  window.pfBase = pfBase; window.pfOf = pfOf; window.pfLogo = logoHtml;
  function index() {
    const m = new Map();
    SHOP.forEach(p => {
      const pf = pfOf(p); let e = m.get(pf.k);
      if (!e) { e = { pf, n: 0, sold: 0, stock: 0, min: 0 }; m.set(pf.k, e); }
      if (p.price && (!e.min || p.price < e.min)) e.min = p.price;
      e.n++; e.sold = Math.max(e.sold, p.sold || 0); e.stock += Math.max(0, p.stock);
      if (p.img && !imgBy[pf.k]) imgBy[pf.k] = p.img;
    });
    return [...m.values()].sort((a, b) => (b.stock > 0) - (a.stock > 0) || b.sold - a.sold);
  }
  S.plat = '';
  shopList = function () {
    let l = filterRows(SHOP, $('#shopQ')?.value, ['name', 'cat', 'desc']); if (S.plat) l = l.filter(p => pfOf(p).k === S.plat);
    const s = ddVal('shopSort');
    if (s === 'pa') l.sort((a, b) => a.price - b.price); else if (s === 'pd') l.sort((a, b) => b.price - a.price); else if (s === 'name') l.sort((a, b) => a.name.localeCompare(b.name, 'vi')); else l.sort((a, b) => b.sold - a.sold);
    return l.filter(p => p.stock > 0).concat(l.filter(p => p.stock <= 0));
  };
  imgOf = function (p) { if (!p.icon && !pfOf(p).d && !imgBy[pfOf(p).k] && p.img) imgBy[pfOf(p).k] = p.img; return `<span class="g-lg">${prodLogo(p, 30)}</span>`; };
  const edge = () => { const h = document.getElementById('gHead'), g = document.getElementById('shopGrid'); if (!h || !g || !g.children.length) return; const k = [...g.children].filter(e => e.offsetWidth), t = k.length && k[0].getBoundingClientRect().top; const r = Math.max(0, ...k.filter(e => Math.abs(e.getBoundingClientRect().top - t) < 4).map(e => e.getBoundingClientRect().right)); if (r) h.style.width = Math.max(280, Math.round(r - h.getBoundingClientRect().left)) + 'px'; };
  { const g = document.getElementById('shopGrid'); if (g) { new MutationObserver(() => requestAnimationFrame(edge)).observe(g, { childList: true }); new ResizeObserver(edge).observe(g); } }
  const _row = rowHtml;
  rowHtml = function (p) {
    if (view() !== 'list') return _row(p);
    const out = p.stock <= 0;
    return `<button type="button" class="sl-row ${out ? 'out' : ''}" data-id="${p.id}" onclick="openBuy(${p.id})"><span class="sl-lg">${prodLogo(p, 22)}</span><span class="sl-n"><span>${esc(p.name)}</span>${(p.badges || []).length ? `<span class="sl-b">${p.badges.slice(0, 2).map(b => chipHtml(b, 1)).join('')}</span>` : ''}</span>${window.gdMark ? gdMark(p.guides) : ''}<span class="sl-s tnum">${out ? 'Hết hàng' : stockLbl(p.stock)}</span><span class="sl-p tnum">${fmt(p.price)}${p.orig ? `<s>${fmt(p.orig)}</s>` : ''}</span>${out ? '<span class="sl-go off">Hết</span>' : `<span class="sl-go">${ic('shopping-cart', 15)}Mua</span>`}</button>`;
  };
  const top = () => { const m = document.querySelector('#view-shop .shop-main'); if (m) m.scrollTop = 0; window.scrollTo(0, 0); };

  window.gPick = k => {
    if (!k || S.plat === k) return;
    try { history.pushState({ gp: k }, ''); } catch (e) { }
    S.plat = k; renderShop(); top(); MOTION.zoom(document.querySelector('#view-shop .shop-main'));
  };
  window.gBack = () => {
    if (history.state && history.state.gp) { history.back(); return; }
    S.plat = ''; renderShop(); top(); MOTION.zoom(document.querySelector('#view-shop .shop-main'), 1);
  };
  window.addEventListener('popstate', e => { const k = (e.state && e.state.gp) || ''; if (k !== S.plat) { const fw = !!k; S.plat = k; renderShop(); top(); MOTION.zoom(document.querySelector('#view-shop .shop-main'), !fw); } });
  window.gView = v => { if (v === view()) return; LS.set('rs_view', v); renderShop(); const g = document.getElementById('shopGrid'); g && g.animate([{ opacity: 0, transform: 'scale(.985)' }, { opacity: 1, transform: 'none' }], { duration: 260, easing: MOTION.SP }); };
  function hero(items) {
    const min = items.reduce((m, e) => e.min && (!m || e.min < m) ? e.min : m, 0), z = (window.PUB && PUB.shop && (PUB.shop.zalo || '')) || '', tg = (window.PUB && PUB.shop && (PUB.shop.telegram || '')) || '';
    const link = z ? (/^https?:/i.test(z) ? z : /^\d+$/.test(z.replace(/\D/g, '')) ? 'https://zalo.me/' + z.replace(/\D/g, '') : '') : tg ? (/^https?:/i.test(tg) ? tg : 'https://t.me/' + tg.replace(/^@/, '')) : '';
    const art = items.slice(0, 6).map((e, i) => `<span style="--i:${i}">${logoHtml(e.pf, 38)}</span>`).join('');
    const h = (window.PUB && PUB.shop) || {}; if (h.hero_on === false) return '';
    const T = (v, d) => (v == null || v === '') ? d : v;
    const perks = (Array.isArray(h.hero_perks) ? h.hero_perks : []).map(x => String(x).replace('{gia}', min ? fmt(min) : '')).filter(x => x.trim() && !/\{gia\}/.test(x));
    const ico = ['zap', 'shield-check', 'tag', 'check', 'headset'];
    const help = T(h.hero_help, ''), btn = T(h.hero_btn, '');
    return `<section class="g-hero" aria-label="Giới thiệu"><div class="g-hero-tx"><h1>${esc(T(h.hero_title, ''))}</h1><p>${esc(T(h.hero_sub, ''))}</p>
      <ul class="g-perks">${perks.map((x, i) => `<li>${ic(ico[i % 5], 15)}${esc(x)}</li>`).join('')}</ul>
      <div class="g-hero-cta">${btn ? `<button type="button" class="btn btn-primary btn-sm" onclick="document.getElementById('shopGrid').scrollIntoView({behavior:'smooth',block:'start'})">${ic('shopping-cart', 14)}${esc(btn)}</button>` : ''}${help ? `<button type="button" class="btn btn-ghost btn-sm" onclick="gHelp()">${ic('headset', 14)}${esc(help)}</button>` : ''}</div></div><div class="g-hero-art n${Math.min(6, items.length)}" aria-hidden="true">${art}</div></section>`;
  }
  function tiles(items) {
    let t = document.getElementById('gCats');
    if (!t) { t = document.createElement('section'); t.id = 'gCats'; t.className = 'g-cats'; t.setAttribute('aria-label', 'Danh mục'); document.querySelector('#view-shop .shop-main').insertAdjacentElement('afterbegin', t); }
    const sig = items.map(e => e.pf.k + '|' + e.min + '|' + e.n + '|' + e.pf.n + '|' + e.pf.icon + '|' + (imgBy[e.pf.k] || '') + '|' + (e.stock > 0)).join(';');
    if (t.dataset.sig !== sig) {
      t.dataset.sig = sig;
      const tl = items.map(e => `<button type="button" class="g-tile ${e.stock <= 0 ? 'out' : ''}" data-k="${e.pf.k}" onclick="gPick('${e.pf.k}')"><span class="g-tl">${logoHtml(e.pf, 30)}</span><span class="g-tx"><span class="g-tn">${esc(e.pf.n)}</span><span class="g-ts tnum">${e.min ? 'Từ ' + fmt(e.min) : e.n + ' gói'}</span></span></button>`);
      const pages = []; for (let i = 0; i < tl.length; i += 8) pages.push(tl.slice(i, i + 8).join(''));
      t.innerHTML = hero(items) + `<div class="g-cats-h"><h2>Danh mục</h2></div><div class="g-cats-row"><div class="g-tiles">${pages.map(x => `<div class="g-page">${x}</div>`).join('')}</div></div>${pages.length > 1 ? `<div class="g-dots" aria-hidden="true">${pages.map((_, i) => `<i class="${i ? '' : 'on'}"></i>`).join('')}</div>` : ''}`;
      const sc = t.querySelector('.g-tiles'), dots = t.querySelectorAll('.g-dots i');
      if (dots.length) sc.addEventListener('scroll', () => { const i = Math.round(sc.scrollLeft / Math.max(1, sc.clientWidth)); dots.forEach((d, j) => d.classList.toggle('on', j === i)); }, { passive: true });
    }
    t.hidden = !!S.plat;
  }
  function chrome() {
    const main = document.querySelector('#view-shop .shop-main'); if (!main) return;
    const items = index(); if (S.plat && !items.some(x => x.pf.k === S.plat)) S.plat = '';
    tiles(items);
    const bar = $('.shop-bar'), v = view(); let vt = document.getElementById('gVt');
    if (bar && !vt) {
      vt = document.createElement('div'); vt.id = 'gVt'; vt.className = 'g-vt'; vt.setAttribute('role', 'group'); vt.setAttribute('aria-label', 'Kiểu hiển thị'); vt.innerHTML = `<button type="button" data-v="card" onclick="gView('card')" aria-label="Dạng thẻ" data-tip="Dạng thẻ">${ic('layout-grid', 16)}</button><button type="button" data-v="list" onclick="gView('list')" aria-label="Dạng danh sách" data-tip="Dạng danh sách">${ic('layout-list', 16)}</button>`;
      const ctl = document.createElement('div'); ctl.id = 'gCtl'; ctl.className = 'g-ctl'; const sort = document.getElementById('shopSort');
      if (sort) { sort.insertAdjacentElement('beforebegin', ctl); ctl.appendChild(sort); } else bar.appendChild(ctl);
      ctl.appendChild(vt);
    }
    if (vt) { vt.style.setProperty('--i', v === 'list' ? 1 : 0); vt.querySelectorAll('button').forEach(b => { const on = b.dataset.v === v; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); }); }
    const g = $('#shopGrid'); if (!g) return; g.classList.toggle('is-list', v === 'list');
    let h = document.getElementById('gHead');
    if (!h) { h = document.createElement('div'); h.id = 'gHead'; h.className = 'g-head'; }
    const e = items.find(x => x.pf.k === S.plat), n = shopList().length, cnt = `<span class="g-cnt tnum">${n} sản phẩm</span>`;
    const hs = (e ? 'p' + e.pf.k + e.pf.n : 'a') + '|' + n;
    if (h.dataset.s !== hs) {
      h.dataset.s = hs;
      h.innerHTML = e ? `<button type="button" class="g-back" onclick="gBack()" aria-label="Quay lại danh mục">${ic('chevL', 16)}<span>Danh mục</span></button><div class="g-ph"><span class="g-hl">${logoHtml(e.pf, 30)}</span><h2>${esc(e.pf.n)}</h2></div>` : `<h2>Tất cả</h2>${cnt}`;
    }
    h.classList.toggle('is-plat', !!e);
    if (e) { if (main.firstElementChild !== h) main.insertAdjacentElement('afterbegin', h); }
    else if (h.nextElementSibling !== g) g.insertAdjacentElement('beforebegin', h);
  }
  function scroller(el) { for (let n = el.parentElement; n && n !== document.body; n = n.parentElement) { const o = getComputedStyle(n).overflowY; if ((o === 'auto' || o === 'scroll') && n.scrollHeight > n.clientHeight + 2) return n; } return document.scrollingElement; }
  function fold() {
    const m = document.querySelector('#view-shop .shop-main'), g = $('#shopGrid'); if (!m || !g) return;
    g.style.minHeight = '';
    if (!document.getElementById('shopInfo')) return;
    const sc = scroller(g), root = !sc || sc === document.scrollingElement || sc === document.documentElement || sc === document.body, base = root ? 0 : sc.getBoundingClientRect().top, vh = root ? innerHeight : sc.clientHeight;
    const top = g.getBoundingClientRect().top - base + (root ? Math.max(window.pageYOffset || 0, document.documentElement.scrollTop || 0, document.body.scrollTop || 0) : sc.scrollTop);
    g.style.minHeight = Math.max(0, vh - top) + 'px';
  }
  window.addEventListener('resize', fold);
  if ('ResizeObserver' in window) { const mo = new ResizeObserver(fold); const tryObs = () => { const m = document.querySelector('#view-shop .shop-main'); if (!m) return false; mo.observe(m); return true; }; if (!tryObs()) { const iv = setInterval(() => { if (tryObs()) clearInterval(iv); }, 300); } }
  window.gHelp = function () {
    const h = (window.PUB && PUB.shop) || {}, st = (Array.isArray(h.help_steps) ? h.help_steps : []).filter(Boolean);
    const x = document.getElementById('msgExtra');
    x.innerHTML = `<ol class="hp-steps">${st.map((t, i) => `<li><span class="hp-n tnum">${i + 1}</span><span>${esc(t)}</span></li>`).join('')}</ol>`;
    confirmBox({ title: 'Gửi yêu cầu hỗ trợ', body: '', ok: 'Gửi yêu cầu', keepExtra: true, onOk: () => gSupport() });
  };
  function cntAlign() {
    const c = document.querySelector('.g-head .g-cnt'), g = document.getElementById('shopGrid'); if (!c || !g) return;
    const cs = [...g.children].filter(x => x.getBoundingClientRect().width > 0); if (!cs.length) { c.style.marginRight = ''; return; }
    const edge = Math.max(...cs.map(x => x.getBoundingClientRect().right)), head = c.parentElement.getBoundingClientRect().right;
    c.style.marginRight = Math.max(0, Math.round(head - edge)) + 'px';
  }
  window.addEventListener('resize', cntAlign);
  const _rs = renderShop;
  renderShop = function () {
    _rs(); chrome(); fold(); cntAlign(); requestAnimationFrame(cntAlign);
  };
  const _am = applyMe; applyMe = function () { _am(); chrome(); };
})();
