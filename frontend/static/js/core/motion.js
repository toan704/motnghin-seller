'use strict';
(function () {
  const spring = (z, k = 7, n = 32) => { const w = k / z, d = w * Math.sqrt(1 - z * z), p = []; for (let i = 0; i <= n; i++) { const t = i / n; p.push((1 - Math.exp(-z * w * t) * (Math.cos(d * t) + z * w / d * Math.sin(d * t))).toFixed(4)); } p[n] = 1; return 'linear(' + p.join(',') + ')'; };
  const ok = window.CSS && CSS.supports && CSS.supports('transition-timing-function', 'linear(0,1)');
  const SP = ok ? spring(.86) : 'cubic-bezier(.2,.9,.25,1)', SPO = ok ? spring(.78, 6.4) : 'cubic-bezier(.2,1,.25,1.02)';
  document.documentElement.style.setProperty('--spring', SP);
  let pt = { x: 0, y: 0, t: -1e4, el: null };
  document.addEventListener('pointerdown', e => { pt = { x: e.clientX, y: e.clientY, t: performance.now(), el: e.target }; }, true);
  const fresh = () => performance.now() - pt.t < 900 ? pt : null;
  const run = (el, kf, o) => { try { return el.animate(kf, o); } catch (e) { return null; } };
  const M = window.MOTION = { SP, SPO, fresh };
  M.menu = (el, btn) => {
    if (!el || !btn) return; const a = el.getBoundingClientRect(), b = btn.getBoundingClientRect();
    const ox = Math.max(0, Math.min(a.width, b.left + b.width / 2 - a.left)), oy = a.top >= b.bottom - 4 ? 0 : a.bottom <= b.top + 4 ? a.height : Math.max(0, Math.min(a.height, b.top - a.top));
    el.style.transformOrigin = `${ox}px ${oy}px`;
    run(el, [{ transform: 'scale(.8)' }, { transform: 'none' }], { duration: 320, easing: SP }); run(el, [{ opacity: 0, filter: 'blur(6px)' }, { opacity: 1, filter: 'blur(0)' }], { duration: 150, easing: 'ease-out' });
  };
  M.sheet = el => {
    if (!el) return; const p = fresh(), r = el.getBoundingClientRect(); if (!r.width) return; let from = 'scale(.94)';
    if (p) {
      const c = p.el && p.el.closest && p.el.closest('.pcard, .sl-row, .g-tile, .ml-c, .ed-way'), q = c ? c.getBoundingClientRect() : { left: p.x, top: p.y, width: 0, height: 0 };
      const s = c ? Math.max(.5, Math.min(.92, q.width / r.width)) : .9, k = c ? .55 : .16;
      from = `translate(${((q.left + q.width / 2 - r.left - r.width / 2) * k).toFixed(1)}px,${((q.top + q.height / 2 - r.top - r.height / 2) * k).toFixed(1)}px) scale(${s.toFixed(3)})`;
    }
    run(el, [{ transform: from }, { transform: 'none' }], { duration: 380, easing: SP }); run(el, [{ opacity: 0 }, { opacity: 1 }], { duration: 130, easing: 'ease-out' });
  };
  M.zoom = (el, back) => {
    if (!el) return; const p = fresh(), r = el.getBoundingClientRect(); el.style.transformOrigin = p && !back ? `${p.x - r.left}px ${p.y - r.top}px` : `50% ${Math.max(0, innerHeight / 2 - r.top)}px`;
    const a = run(el, [{ transform: `scale(${back ? 1.045 : .86})` }, { transform: 'none' }], { duration: back ? 300 : 420, easing: back ? SP : SPO }); run(el, [{ opacity: 0 }, { opacity: 1 }], { duration: 150, easing: 'ease-out' });
    if (a) a.onfinish = () => { el.style.transformOrigin = ''; };
  };
  M.flip = (list, change) => {
    const o = new Map([...list.children].map(e => [e.dataset.k || e, e.getBoundingClientRect().top])); change();
    [...list.children].forEach(e => { const y = o.get(e.dataset.k || e); if (y == null) return; const d = y - e.getBoundingClientRect().top; if (Math.abs(d) > 1) run(e, [{ transform: `translateY(${d}px)` }, { transform: 'none' }], { duration: 320, easing: SP }); });
  };
  M.drag = (row, e, done) => {
    const list = row.parentNode, all = [...list.children], from = all.indexOf(row), tops = all.map(x => x.offsetTop), hs = all.map(x => x.offsetHeight), H = hs[from], y0 = e.clientY, s0 = scrollTop(list); let to = from, y = 0, raf = 0;
    function scrollTop(n) { while (n && n !== document.body) { if (n.scrollHeight > n.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(n).overflowY)) return { n, v: n.scrollTop }; n = n.parentElement; } return { n: null, v: 0 }; }
    list.classList.add('dragging'); row.classList.add('lift'); document.body.classList.add('is-dragging');
    all.forEach(x => { if (x !== row) x.style.transition = `transform 300ms ${SP}`; });
    const paint = () => {
      raf = 0; const dy = y - y0 + (s0.n ? s0.n.scrollTop - s0.v : 0), mid = tops[from] + dy + H / 2; row.style.transform = `translateY(${dy}px) scale(1.015)`;
      let t = from; all.forEach((x, i) => { const c = tops[i] + hs[i] / 2; if (i < from && mid < c) t = Math.min(t, i); if (i > from && mid > c) t = Math.max(t, i); }); to = t;
      all.forEach((x, i) => { if (x === row) return; x.style.transform = i > from && i <= to ? `translateY(${-H}px)` : i < from && i >= to ? `translateY(${H}px)` : ''; });
    };
    const mv = v => { y = v.clientY; if (!raf) raf = requestAnimationFrame(paint); };
    const up = v => {
      removeEventListener('pointermove', mv); removeEventListener('pointerup', up); removeEventListener('pointercancel', up); cancelAnimationFrame(raf); y = v.clientY || y; paint(); if (v.type === 'pointercancel') to = from;
      const end = to === from ? 0 : to > from ? tops[to] + hs[to] - H - tops[from] : tops[to] - tops[from]; row.classList.add('drop'); row.style.transition = `transform 260ms ${SP}, box-shadow 200ms ease`; row.style.transform = `translateY(${end}px)`;
      setTimeout(() => { list.classList.remove('dragging'); document.body.classList.remove('is-dragging'); all.forEach(x => { x.style.transition = x.style.transform = ''; }); row.classList.remove('lift', 'drop'); done(from, to); }, 230);
    };
    y = y0; paint(); addEventListener('pointermove', mv); addEventListener('pointerup', up); addEventListener('pointercancel', up);
  };
  const seen = new WeakSet();
  const look = n => { if (n.classList.contains('open')) { if (!seen.has(n)) { seen.add(n); M.sheet(n.querySelector('.modal, .drawer')); } } else seen.delete(n); };
  new MutationObserver(l => { for (const m of l) { const n = m.target; if (n.classList && (n.classList.contains('modal-bg') || n.classList.contains('drawer-bg'))) look(n); else if (n.classList && n.classList.contains('tb-menu') && n.classList.contains('open') && !seen.has(n)) { seen.add(n); M.menu(n, n.previousElementSibling); } else if (n.classList && n.classList.contains('tb-menu') && !n.classList.contains('open')) seen.delete(n); } }).observe(document.documentElement, { subtree: true, attributes: true, attributeFilter: ['class'] });
})();
(function () {
  const Q = '.utabs, .bz-ch, .adm-tabs', set = e => e.classList.toggle('more-r', innerWidth <= 900 && e.scrollWidth - e.clientWidth - e.scrollLeft > 6);
  let t = 0; const all = () => { cancelAnimationFrame(t); t = requestAnimationFrame(() => document.querySelectorAll(Q).forEach(e => { if (e.offsetWidth) set(e); })); };
  document.addEventListener('scroll', e => { if (e.target.matches && e.target.matches(Q)) set(e.target); }, { capture: true, passive: true });
  document.addEventListener('click', () => { if (innerWidth <= 900) setTimeout(all, 240); }); addEventListener('resize', all); setTimeout(all, 1500);
})();

(function () {
  const strip = t => { for (let e = t; e && e !== document.body; e = e.parentElement) { if (e.scrollWidth - e.clientWidth > 3 && e.clientHeight < 90 && /auto|scroll/.test(getComputedStyle(e).overflowX) && !e.matches('input,textarea')) return e; } return null; };
  let d = null, off = 0;
  document.addEventListener('pointerdown', e => { if (e.pointerType !== 'mouse' || e.button || e.target.closest('input,textarea,[contenteditable="true"]')) return; const s = strip(e.target); d = s && { s, x: e.clientX, l: s.scrollLeft, on: false }; });
  document.addEventListener('pointermove', e => { if (!d) return; if (!(e.buttons & 1)) { d = null; return; } const k = e.clientX - d.x; if (!d.on && Math.abs(k) < 6) return; d.on = true; d.s.scrollLeft = d.l - k; });
  document.addEventListener('pointerup', () => { if (d && d.on) off = Date.now(); d = null; });
  document.addEventListener('click', e => { if (Date.now() - off < 60) { e.stopPropagation(); e.preventDefault(); } }, true);
  document.addEventListener('wheel', e => { if (Math.abs(e.deltaY) <= Math.abs(e.deltaX) || e.ctrlKey) return; const s = strip(e.target); if (!s) return; const m = s.scrollWidth - s.clientWidth, n = Math.max(0, Math.min(m, s.scrollLeft + e.deltaY)); if (n === s.scrollLeft) return; e.preventDefault(); s.scrollLeft = n; }, { passive: false });
})();
