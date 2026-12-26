'use strict';
(function () {
  const CP = window.CP, $ = CP.$, esc = CP.esc, ic = CP.ic;

  CP.api = async (m, u, b) => { try { return await API.req(m, u, b); } catch (e) { if (!e.net) { } throw e; } };
  CP.fail = e => { if (typeof toast === 'function') toast(e && e.message ? e.message : 'Có lỗi xảy ra', true); };
  CP.act = async (fn, okMsg) => { try { const r = await fn(); if (okMsg) CP.toast(okMsg); return r; } catch (e) { CP.fail(e); return null; } };

  let mid = 0; const open = [];
  CP.modal = (cls, html, onClose) => {
    const host = $('#cpModals') || document.body, id = 'cpm' + (++mid), bg = document.createElement('div');
    bg.className = 'modal-bg cp-bg'; bg.id = id;
    bg.innerHTML = `<div class="modal cp-m ${cls || ''}" role="dialog" aria-modal="true">${html}</div>`;
    host.appendChild(bg);
    const m = { el: bg, box: bg.firstElementChild, q: s => bg.querySelector(s), onClose, dirty: () => false };
    m.close = force => {
      if (!force && m.dirty()) { confirmBox({ title: 'Bỏ thay đổi?', body: 'Bạn có thay đổi chưa lưu.', ok: 'Bỏ thay đổi', danger: true, onOk: () => m.close(true) }); return; }
      bg.classList.remove('open'); const i = open.indexOf(m); if (i >= 0) open.splice(i, 1);
      setTimeout(() => bg.remove(), 200); m.onClose && m.onClose();
    };
    bg.addEventListener('mousedown', e => { m._dn = e.target === bg; });
    bg.addEventListener('click', e => { if (e.target === bg && m._dn) m.close(); });
    bg.addEventListener('click', e => { if (e.target.closest('[data-x]')) m.close(); });
    open.push(m); bg.classList.add('open');
    return m;
  };
  let page = null; const pgHash = h => { try { history.replaceState(null, '', h); } catch (e) { } };
  CP.page = (host, cls, html, hash) => {
    if (page) page.close(true);
    const el = document.createElement('div'), top = [...host.querySelectorAll('.cp-gb, #cfgMain')].map(e => [e, e.scrollTop]), home = location.hash;
    el.className = 'cp-pg-v cp-m ' + (cls || ''); el.setAttribute('role', 'region'); el.innerHTML = html; host.appendChild(el); host.classList.add('has-pg');
    const m = { el, box: el, page: true, q: s => el.querySelector(s), dirty: () => false };
    m.close = force => {
      if (page !== m) return;
      if (!force && m.dirty()) { CP.askDrop(() => m.close(true)); return; }
      page = null; const i = open.indexOf(m); if (i >= 0) open.splice(i, 1); CP.closePop(); el.remove(); host.classList.remove('has-pg'); top.forEach(([e, v]) => { e.scrollTop = v; });
      if (hash && location.hash === hash) pgHash(home); const b = [...host.children].find(c => !c.hidden && c.offsetParent); if (b) { b.classList.remove('cp-pg-out'); void b.offsetWidth; b.classList.add('cp-pg-out'); setTimeout(() => b.classList.remove('cp-pg-out'), 300); }
      m.onClose && m.onClose();
    };
    el.addEventListener('click', e => { if (e.target.closest('[data-x]')) m.close(); });
    page = m; open.push(m); if (hash) try { history.pushState({ pg: 1 }, '', hash); } catch (e) { }
    el.classList.add('cp-pg-in'); setTimeout(() => el.classList.remove('cp-pg-in'), 340); return m;
  };
  CP.askDrop = ok => confirmBox({ title: 'Bỏ thay đổi?', body: 'Bạn có thay đổi chưa lưu.', ok: 'Bỏ thay đổi', danger: true, onOk: ok });
  CP.pgClose = force => { page && page.close(force); };
  addEventListener('popstate', () => { if (page) page.close(); });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    const pop = $('.cp-pop.open'); if (pop) { CP.closePop(); e.stopPropagation(); return; }
    if (document.querySelector('.modal-bg.open:not(.cp-bg)')) return;
    const m = open[open.length - 1]; if (m) { m.close(); e.stopPropagation(); }
  }, true);
  CP.editing = () => open.length > 0;
  CP.mhdr = (title, extra) => `<div class="modal-hdr"><div class="ttl">${title}</div>${extra || ''}<button class="icon-btn" data-x aria-label="Đóng">${ic('x', 16)}</button></div>`;

  let cur = null;
  CP.closePop = () => { if (!cur) return; const c = cur; cur = null; c.el.classList.remove('open'); c.btn && c.btn.setAttribute('aria-expanded', 'false'); setTimeout(() => c.el.remove(), 140); };
  CP.pop = (btn, html, cls, onMount) => {
    if (cur && cur.btn === btn) { CP.closePop(); return null; }
    CP.closePop();
    const el = document.createElement('div'); el.className = 'cp-pop ' + (cls || ''); el.innerHTML = html; document.body.appendChild(el);
    if (btn.classList.contains('cp-cb') && !el.classList.contains('cbx')) el.style.minWidth = Math.min(btn.offsetWidth, innerWidth - 16) + 'px';
    if (el.classList.contains('cbx')) { const bw = btn.offsetWidth; el.style.minWidth = Math.max(bw, 160) + 'px'; el.style.width = 'max-content'; el.style.maxWidth = Math.min(innerWidth - 16, Math.max(bw, 360)) + 'px'; }
    const place = () => {
      if (!btn.isConnected) return;
      const r = btn.getBoundingClientRect(), w = el.offsetWidth, vw = innerWidth, vh = innerHeight, mn = el.querySelector('.cp-menu'), room = Math.max(vh - 14 - r.bottom, r.top - 14); let h = el.offsetHeight;
      if (mn && h > room) { mn.style.maxHeight = Math.max(120, room - (h - mn.offsetHeight)) + 'px'; mn.style.overflowY = 'auto'; h = el.offsetHeight; }
      let x = Math.min(Math.max(8, el.classList.contains('cbx') && r.left + w <= vw - 8 ? r.left : r.right - w), vw - w - 8), y = r.bottom + 4; if (vw <= 767 && !el.classList.contains('cp-menu-pop')) { el.style.width = (vw - 16) + 'px'; x = 8; } if (y + h > vh - 8 && r.top - 12 > vh - 12 - r.bottom) y = Math.max(8, r.top - h - 4);
      el.style.left = x + 'px'; el.style.top = y + 'px';
    };
    cur = { el, btn }; btn.setAttribute('aria-expanded', 'true'); place(); el.classList.add('open'); MOTION.menu(el, btn);
    el._place = place; onMount && onMount(el); return el;
  };
  document.addEventListener('mousedown', e => { if (cur && !cur.el.contains(e.target) && !(cur.btn && cur.btn.contains(e.target))) CP.closePop(); }, true);
  addEventListener('resize', () => CP.closePop());
  addEventListener('hashchange', () => CP.closePop());
  if (typeof window.go === 'function') { const g = window.go; window.go = function () { CP.closePop(); const a = arguments; if (page) { if (page.dirty()) { CP.askDrop(() => { page && page.close(true); g.apply(this, a); }); return; } page.close(true); } return g.apply(this, a); }; }

  const parse = h => { const t = document.createElement('template'); t.innerHTML = h; return t.content.firstElementChild; };
  function morph(n, html) {
    const o = parse(n._h), w = parse(html); n._h = html; if (n.className !== w.className) n.className = w.className;
    if (o.children.length !== w.children.length) { n.replaceChildren(...w.childNodes); return; }
    const nw = [...w.children]; [...o.children].forEach((c, k) => { if (!c.isEqualNode(nw[k])) n.children[k].replaceWith(nw[k]); });
  }
  CP.vlist = (host, o) => {
    host.innerHTML = '<div class="cp-gs"><div class="cp-gw"></div></div>';
    const sp = host.firstChild, win = sp.firstChild, map = new Map(); let rows = [], first = -1, last = -1, tall = -1;
    function paint(force) {
      const rh = o.rowH(), H = rows.length * rh; if (H !== tall) { sp.style.height = H + 'px'; tall = H; }
      const top = host.scrollTop, h = host.clientHeight || 600, a = Math.max(0, Math.floor(top / rh) - 6), b = Math.min(rows.length, Math.ceil((top + h) / rh) + 6);
      if (!force && a === first && b === last) return; first = a; last = b; const live = new Set();
      for (let i = a; i < b; i++) live.add(rows[i].id);
      for (const [k, n] of map) if (!live.has(k)) { n.remove(); map.delete(k); }
      let cur = win.firstElementChild;
      for (let i = a; i < b; i++) {
        const r = rows[i]; let n = map.get(r.id);
        if (!n) { const s = o.row(r, i); n = parse(s); n._h = s; map.set(r.id, n); } else if (force) { const s = o.row(r, i); if (s !== n._h) morph(n, s); }
        if (n._y !== i * rh) { n._y = i * rh; n.style.top = n._y + 'px'; }
        if (n === cur) cur = cur.nextElementSibling; else win.insertBefore(n, cur);
      }
    }
    let raf = 0; host.addEventListener('scroll', () => { if (!raf) raf = requestAnimationFrame(() => { raf = 0; paint(false); }); }, { passive: true });
    new ResizeObserver(() => paint(true)).observe(host);
    return { set(r) { rows = r; paint(true); }, repaint() { paint(true); } };
  };
  CP.put = (el, html) => { if (el && el._put !== html) { el._put = html; el.innerHTML = html; } };

  CP.skel = n => Array.from({ length: n }, () => '<div class="cp-sk"><i style="width:32px;height:32px;border-radius:8px"></i><i style="width:32%"></i><i style="width:14%;margin-left:auto"></i><i style="width:10%"></i></div>').join('');
  CP.empty = (title, sub, btn) => `<div class="cp-empty">${ic('package', 28)}<b>${esc(title)}</b>${sub ? `<span>${esc(sub)}</span>` : ''}${btn || ''}</div>`;

  CP.selection = onChange => {
    const set = new Set(); let lastId = null;
    return { set, has: id => set.has(id), size: () => set.size, clear() { set.clear(); lastId = null; onChange(); },
      toggle(id, shift, ids) {
        if (shift && lastId != null && ids) { const a = ids.indexOf(lastId), b = ids.indexOf(id); if (a >= 0 && b >= 0) { const on = !set.has(id); for (let i = Math.min(a, b); i <= Math.max(a, b); i++) on ? set.add(ids[i]) : set.delete(ids[i]); } }
        else { set.has(id) ? set.delete(id) : set.add(id); } lastId = id; onChange();
      }, add(ids) { ids.forEach(i => set.add(i)); onChange(); }, prune(valid) { let ch = false; for (const i of [...set]) if (!valid.has(i)) { set.delete(i); ch = true; } if (ch) onChange(); } };
  };
})();
'use strict';
(function () {
  const CP = window.CP, esc = CP.esc, ic = CP.ic;
  CP.menu = items => `<div class="cp-menu" role="menu">${items.filter(Boolean).map(x => x === '-' ? '<div class="cp-sep" role="separator"></div>' : `<button type="button" role="menuitem" class="cp-mi ${x.danger ? 'danger' : ''} ${x.on ? 'on' : ''}" data-a="${x.a}">${x.i ? ic(x.i, 16) : ''}<span>${esc(x.t)}</span>${x.on ? `<span class="ck">${ic('check', 14)}</span>` : x.n != null ? `<span class="ck nu">${x.n}</span>` : ''}</button>`).join('')}</div>`;
  CP.menuPop = (btn, items, onPick) => CP.pop(btn, CP.menu(items), 'cp-menu-pop', el => el.addEventListener('click', e => { const b = e.target.closest('[data-a]'); if (!b) return; CP.closePop(); onPick(b.dataset.a); }));
  CP.tag = (t, k) => `<span class="cp-tag ${k || ''}">${esc(t)}</span>`;

  CP.filterPop = (btn, F, groups, o) => {
    const val = g => g.get ? g.get() : F[g.k], on = (g, v) => g.tog ? !!F[v] : g.multi ? (v === '' ? !F[g.k].length : F[g.k].includes(+v)) : String(val(g)) === String(v);
    const opt = (g, n) => ([v, t, c]) => `<button type="button" class="cp-o ${on(g, v) ? 'on' : ''}" data-g="${n}" data-v="${esc(v)}" aria-pressed="${on(g, v)}">${esc(t)}${c != null ? `<span class="cp-cnt">${c}</span>` : ''}</button>`;
    const el = CP.pop(btn, `<div class="cp-pb">${groups.map((g, n) => `<div class="cp-pg2"><label>${g.t}</label><div class="cp-opts">${g.opts.map(opt(g, n)).join('')}</div>${g.extra || ''}</div>`).join('')}</div><div class="cp-pf"><span></span><button type="button" class="cp-link" data-clear>Bỏ lọc</button></div>`); if (!el) return;
    const sync = () => { el.querySelectorAll('.cp-o').forEach(b => { const x = on(groups[b.dataset.g], b.dataset.v); b.classList.toggle('on', x); b.setAttribute('aria-pressed', x); }); el.querySelector('.cp-pf span').textContent = CP.num(o.count()) + ' kết quả'; o.sync && o.sync(el); };
    const go = () => { o.apply(); sync(); }; sync();
    el.addEventListener('click', e => {
      const b = e.target.closest('.cp-o'); if (e.target.closest('[data-clear]')) { o.clear(); go(); return; } if (!b) return;
      const g = groups[b.dataset.g], v = b.dataset.v;
      if (g.set) g.set(v); else if (g.tog) F[v] = F[v] ? 0 : 1; else if (g.multi) F[g.k] = v === '' ? [] : F[g.k].includes(+v) ? F[g.k].filter(x => x !== +v) : [...F[g.k], +v]; else F[g.k] = typeof F[g.k] === 'number' ? +v : v;
      go();
    });
    o.input && el.addEventListener('input', CP.debounce(e => { o.input(e, el); go(); }, 160));
  };
  CP.head = (all, cols, sort) => `<div class="h-sel"><label class="cp-hit" data-tap-ok><input type="checkbox" class="cb" id="${all}" aria-label="Chọn tất cả"></label></div>` + cols.map(([k, t, c]) => { const on = k && sort.startsWith(k + '_'); return `<div class="${c || ''}">${k ? `<button type="button" class="cp-hs ${on ? 'on' : ''}" data-srt="${k}" aria-label="Sắp xếp theo ${t}">${t}${on ? ic(sort.endsWith('_a') ? 'arrow-up' : 'arrow-down', 12) : ''}</button>` : t}</div>`; }).join('');
  CP.nextSort = (cur, k) => { const a = k + '_a', d = k + '_d', f = k === 'name' ? a : d; return cur === f ? (f === a ? d : a) : f; };
  CP.combo = (c, cur) => { if (c.sort) return `<button type="button" class="cp-cb sq" data-cb="${c.id}" aria-haspopup="menu" aria-label="${c.t}" data-tip="${c.t}">${ic(c.i, 16)}</button>`; const x = c.items.find(r => String(r[0]) === String(cur)) || c.items[0]; return `<button type="button" class="cp-cb ${String(cur) !== String(c.items[0][0]) && !c.plain ? 'on' : ''}" data-cb="${c.id}" aria-haspopup="menu" aria-label="${c.t}">${ic(c.i, 16)}<span class="v">${esc(x === c.items[0] && c.ph || x[1])}</span><span class="cb-ud">${ic('chevrons-up-down', 14)}</span></button>`; };
  CP.comboPop = (btn, c, cur, pick) => {
    const l = c.items.map(([a, t, n]) => ({ a, t, n, on: String(a) === String(cur) }));
    const el = CP.pop(btn, (l.length > 7 ? `<div class="cbq">${ic('search', 14)}<input type="text" placeholder="Tìm" aria-label="Tìm trong danh sách" autocomplete="off"></div>` : '') + CP.menu(l), 'cp-menu-pop cbx', el => el.addEventListener('click', e => { const b = e.target.closest('[data-a]'); if (!b) return; CP.closePop(); pick(b.dataset.a); }));
    const q = el && el.querySelector('.cbq input'); if (!q) return el; if (matchMedia('(hover:hover)').matches) q.focus({ preventScroll: true });
    q.addEventListener('input', () => { const w = CP.words(q.value); let n = 0; el.querySelectorAll('.cp-mi').forEach((b, i) => { const h = !CP.hit(CP.norm(l[i].t), w); b.hidden = h; h || n++; }); let z = el.querySelector('.cb0'); if (!n && !z) el.querySelector('.cp-menu').insertAdjacentHTML('beforeend', '<div class="cb0">Không có kết quả</div>'); else if (n && z) z.remove(); });
    return el;
  };
  const none = tip => `<span class="cp-mut" data-tip="${tip}">—</span>`;
  CP.okr = s => s.okr == null ? none('Chưa mua lần nào') : `<span class="${s.fl.includes('fail') ? 'cp-neg' : ''}" data-tip="${s.cnt} lần mua trong 30 ngày">${String(s.okr).replace('.', ',')}%</span>`;
  CP.war = s => s.war == null ? none('Chưa mua lần nào') : `<span class="${s.fl.includes('war') ? 'cp-neg' : s.war >= 5 ? 'cp-low' : ''}">${String(s.war).replace('.', ',')}%</span>`;
  CP.trust = t => t == null ? none('Chưa đủ đơn để xếp hạng') : `<span class="cp-ts ${t >= 90 ? 'cp-pos' : t >= 75 ? 'cp-low' : 'cp-neg'}">${t}</span>`;
  CP.spark = s => {
    const h = s.h || []; if (h.length < 2) return '<svg class="cp-spk" width="64" height="20" viewBox="0 0 64 20" aria-hidden="true"><path d="M2 10h60"/></svg>'; const a = Math.min(...h), r = (Math.max(...h) - a) || 1;
    return `<svg class="cp-spk" width="64" height="20" viewBox="0 0 64 20" role="img" aria-label="Giá nhập 30 ngày từ ${CP.vnd(s.lo)} đến ${CP.vnd(s.hi)}" data-tip="${CP.vnd(s.lo)} đến ${CP.vnd(s.hi)}"><polyline points="${h.map((v, i) => (2 + i * 60 / (h.length - 1)).toFixed(1) + ',' + (17 - (v - a) / r * 14).toFixed(1)).join(' ')}"/></svg>`;
  };
  CP.SHOWQ = [['wallet', 'Mua được ngay', 'wallet'], ['exact', 'Đúng tồn kho nguồn', 'package']];
  CP.WAYS = [['order', 'Theo thứ tự', 'list-ordered', 'Kéo thả để xếp'], ['cheap', 'Rẻ nhất', 'tag', 'Giá nhập thấp trước'], ['trust', 'Uy tín nhất', 'shield-check', 'Giao đủ, ít bảo hành']];
  CP.RISK = { cap: 'Vượt giá tối đa', jump: 'Giá tăng vọt', fail: 'Giao lỗi nhiều', war: 'Bảo hành nhiều' };
  CP.filt = n => ic('funnel', 16) + '<span>Lọc</span>' + (n ? `<span class="cp-n">${n}</span>` : '');
})();
