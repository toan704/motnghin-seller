(function () {
  const PICK = '.c-dd, .seg, .fchips, .bz-ch, .bz-tg, .u-strip, .cp-search, .search, .drp-wrap, .adm-tools, .bar, [id$="Seg"]';
  let job = 0, pad = null;
  const scrollerOf = e => { for (let p = e.parentElement; p; p = p.parentElement) if (/auto|scroll/.test(getComputedStyle(p).overflowY) && p.scrollHeight > p.clientHeight + 1) return p; return document.scrollingElement; };
  const clear = () => { if (pad) { pad.style.paddingBottom = ''; pad = null; } };
  const where = () => window.S ? S.tab + '/' + S.adm + '/' + (document.querySelector('#histSeg .on, #bizTabs .on') || {}).textContent : '';
  function hold(el) {
    if (!el || !el.isConnected) return; const s = scrollerOf(el); if (s.scrollTop < 2) return;
    const y = el.getBoundingClientRect().top, at = where(), my = ++job, t0 = performance.now(), id = el.id, box = s === document.scrollingElement ? document.querySelector('.view.active') || document.body : s;
    const step = () => {
      if (my !== job || where() !== at) return; const e = el.isConnected ? el : id && document.getElementById(id);
      if (e) { const d = e.getBoundingClientRect().top - y; if (Math.abs(d) > 1) { const want = s.scrollTop + d, room = s.scrollHeight - s.clientHeight; if (want > room) { pad = box; box.style.paddingBottom = (parseFloat(getComputedStyle(box).paddingBottom) + want - room + 1) + 'px'; } s.scrollTop = want; } }
      if (performance.now() - t0 < 1500) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  const stop = () => { job++; }; ['wheel', 'touchmove'].forEach(n => addEventListener(n, stop, { passive: true }));
  const dd = window.ddPick; window.ddPick = function (id) { hold(document.getElementById(id)); return dd.apply(this, arguments); };
  document.addEventListener('click', e => { const a = e.target.closest && e.target.closest(PICK); if (a && a.closest('.view')) hold(a); }, true);
  document.addEventListener('input', e => { const a = e.target; if (a.closest && a.closest('.view') && a.closest(PICK)) hold(a.closest(PICK)); }, true);
  const go0 = window.go; window.go = function () { stop(); clear(); return go0.apply(this, arguments); };
})();
