'use strict';
(function () {
  let portal = null;
  function unportal() {
    if (!portal) return; const { menu, home } = portal; menu.classList.remove('portal'); menu.removeAttribute('style');
    if (home.isConnected) home.appendChild(menu); else menu.remove(); portal = null;
  }
  const baseToggle = window.ddToggle, basePick = window.ddPick, baseRender = window.ddRender;
  function place() {
    if (!portal) return; const { menu, home: el } = portal, btn = el.querySelector('.c-dd-btn'); if (!btn) return;
    const r = btn.getBoundingClientRect(), vw = innerWidth, vh = innerHeight; menu.style.width = ''; const mw = Math.max(r.width, menu.scrollWidth + 2);
    const below = vh - r.bottom - 12, above = r.top - 12, up = below < Math.min(menu.scrollHeight + 10, 200) && above > below, mh = Math.min(320, up ? above : below);
    const left = el.classList.contains('left') || r.left + mw > vw - 8 ? Math.max(8, Math.min(r.left, vw - mw - 8)) : r.left;
    Object.assign(menu.style, { left: left + 'px', width: mw + 'px', maxHeight: mh + 'px', top: up ? 'auto' : r.bottom + 5 + 'px', bottom: up ? vh - r.top + 5 + 'px' : 'auto' });
  }
  window.ddCloseAll = function () { document.querySelectorAll('.c-dd.open').forEach(x => x.classList.remove('open')); unportal(); };
  window.ddToggle = function (id, ev) {
    ev.stopPropagation(); document.querySelectorAll('.kd-pop.open').forEach(p => p.classList.remove('open')); const el = document.getElementById(id), was = el.classList.contains('open');
    unportal(); document.querySelectorAll('.c-dd.open').forEach(x => x.classList.remove('open')); if (was) return;
    el.classList.add('open'); const menu = el.querySelector('.c-dd-menu'), btn = el.querySelector('.c-dd-btn'); if (!menu || !btn) return;
    portal = { menu, home: el }; document.body.appendChild(menu); menu.classList.add('portal');
    place(); MOTION.menu(menu, btn); const q = menu.querySelector('.cbq input'); if (q) { q.value = ''; q.dispatchEvent(new Event('input')); if (matchMedia('(hover:hover)').matches) q.focus({ preventScroll: true }); }
  };
  ['go', 'closeDrawer', 'closeModal', '_closeModal', 'openModal'].forEach(n => { const f = window[n]; if (typeof f === 'function') window[n] = function () { document.querySelectorAll('.c-dd.open').forEach(x => x.classList.remove('open')); unportal(); return f.apply(this, arguments); }; });
  window.ddPick = function (id, v, ev) { if (v === '__hint') { if (ev) ev.stopPropagation(); return; } unportal(); return basePick(id, v, ev); };
  const E = v => String(v == null ? '' : v).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const nrm = v => String(v || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[đĐ]/g, 'd').toLowerCase();
  const items = (id, st, q) => {
    const k = nrm(q).trim(), all = k ? st.options.filter(o => nrm(o.label).includes(k)) : st.options, l = all.slice(0, 100), cur = st.options.find(o => String(o.value) === String(st.value));
    if (!k && cur && !l.includes(cur)) l.push(cur);
    return l.map(o => { const a = o === cur; return `<button type="button" role="option" aria-selected="${a}" class="c-dd-item ${a ? 'active' : ''}" onclick="ddPick('${id}',${E(JSON.stringify(String(o.value)))},event)">${o.icon || ''}<span>${E(o.label)}</span>${o.count !== undefined || a ? `<span class="tnum">${a ? ic('check', 14) : o.count}</span>` : ''}</button>`; }).join('') + (all.length ? all.length > l.length ? `<div class="cb0">Còn ${all.length - l.length} mục, gõ để tìm</div>` : '' : '<div class="cb0">Không có kết quả</div>');
  };
  window.ddRender = function (id) {
    if (portal && portal.home && portal.home.id === id) unportal();
    const el = document.getElementById(id), st = window.DD && DD[id]; if (!el || !st) return;
    const cur = st.options.find(o => String(o.value) === String(st.value)) || st.options[0] || { label: '', value: '' }, on = st.options[0] && String(st.value) !== String(st.options[0].value) && st.filter !== false;
    el.innerHTML = `<button type="button" class="c-dd-btn${on ? ' on' : ''}" onclick="ddToggle('${id}',event)" aria-haspopup="listbox"${el.dataset.lb ? ` aria-label="${E(el.dataset.lb)}"` : ''}>${cur.icon || ''}<span class="v">${E(cur.btn || cur.label)}</span><span class="cb-ud">${ic('chevrons-up-down', 14)}</span></button><div class="c-dd-menu" role="listbox">${st.options.length > 7 ? `<div class="cbq">${ic('search', 14)}<input type="text" placeholder="Tìm" aria-label="Tìm trong danh sách" autocomplete="off"></div>` : ''}<div class="cbl">${items(id, st, '')}</div></div>`;
    const q = el.querySelector('.cbq input'), box = el.querySelector('.cbl'); if (q) q.addEventListener('input', () => { box.innerHTML = items(id, st, q.value); place(); });
  };
  document.addEventListener('keydown', e => {
    if (!['ArrowDown', 'ArrowUp', 'Enter'].includes(e.key)) return; const m = document.querySelector('.c-dd-menu.portal, .cp-pop.open.cp-menu-pop'); if (!m) return;
    const l = [...m.querySelectorAll('.c-dd-item, .cp-mi')].filter(x => !x.hidden); if (!l.length) return; let i = l.findIndex(x => x.classList.contains('cur'));
    if (e.key === 'Enter') { if (i >= 0) { e.preventDefault(); l[i].click(); } return; }
    e.preventDefault(); if (i >= 0) l[i].classList.remove('cur'); i = (i + (e.key === 'ArrowDown' ? 1 : -1) + l.length) % l.length; l[i].classList.add('cur'); l[i].scrollIntoView({ block: 'nearest' });
  });
  document.addEventListener('click', e => { if (portal && !e.target.closest('.c-dd, .c-dd-menu.portal')) unportal(); }, true);
  document.addEventListener('keydown', e => { if (e.key === 'Escape') unportal(); });
  addEventListener('resize', unportal);
  document.addEventListener('scroll', e => {
    if (!portal || (e.target.closest && e.target.closest('.c-dd-menu'))) return; const b = portal.home.querySelector('.c-dd-btn'), r = b && b.getBoundingClientRect();
    if (!r || r.bottom < 0 || r.top > innerHeight) { portal.home.classList.remove('open'); unportal(); } else place();
  }, true);

  if (matchMedia('(hover:hover)').matches) {
    const tip = document.createElement('div'); tip.className = 'tipbox'; document.body.appendChild(tip); let cur = null, timer = 0;
    const hide = () => { clearTimeout(timer); cur = null; tip.classList.remove('on'); };
    document.addEventListener('mouseover', e => {
      const t = e.target.closest && e.target.closest('[data-tip]'); if (t === cur) return; hide(); if (!t || !t.dataset.tip) return; cur = t;
      timer = setTimeout(() => {
        if (!cur || !cur.isConnected) return; tip.textContent = cur.dataset.tip; tip.classList.add('on');
        const r = cur.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight, below = cur.classList.contains('tip-bottom') || r.top < h + 14;
        tip.style.left = Math.max(8, Math.min(innerWidth - w - 8, r.left + r.width / 2 - w / 2)) + 'px'; tip.style.top = (below ? r.bottom + 7 : r.top - h - 7) + 'px';
      }, 350);
    });
    document.addEventListener('mouseout', e => { if (cur && !(e.relatedTarget && cur.contains(e.relatedTarget))) hide(); });
    document.addEventListener('click', hide, true); document.addEventListener('scroll', hide, true);
  }

  const sel = '.modal-bg.open, .drawer-bg.open, .pal-bg.open';
  const sync = () => document.body.classList.toggle('has-modal', !!document.querySelector(sel));
  new MutationObserver(sync).observe(document.documentElement, { subtree: true, attributes: true, attributeFilter: ['class'] });
  sync();
})();
