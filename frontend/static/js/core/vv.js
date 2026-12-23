'use strict';
(function () {
  const vv = window.visualViewport, root = document.documentElement; if (!vv) return;
  let raf = 0;
  function sync() {
    raf = 0;
    const kb = window.innerHeight - vv.height > 120 && /input|textarea/i.test((document.activeElement || {}).tagName || '');
    root.style.setProperty('--vv-h', Math.round(vv.height) + 'px');
    root.style.setProperty('--vv-t', Math.round(vv.offsetTop) + 'px');
    root.classList.toggle('kb', kb);
    if (kb && (window.scrollY || vv.pageTop)) window.scrollTo(0, 0);
  }
  const q = () => { if (!raf) raf = requestAnimationFrame(sync); };
  vv.addEventListener('resize', q); vv.addEventListener('scroll', q);
  document.addEventListener('focusin', () => { q(); setTimeout(q, 250); setTimeout(q, 600); });
  document.addEventListener('focusout', () => setTimeout(q, 120));
  sync();
})();
