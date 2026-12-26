(function () {
  if (!/^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname)) return;
  let last = null;
  let last_in = 0; addEventListener('input', () => { last_in = Date.now(); }, true);
  const typing = () => { const a = document.activeElement; return Date.now() - last_in < 120000 || !!(a && (a.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName))) || !!document.querySelector('.modal-bg.open') || !!(window.roomIn && roomIn()); };
  async function tick() {
    if (document.hidden) return;
    try {
      const r = await fetch('/api/dev/ver', { cache: 'no-store' }); const d = await r.json();
      if (d && d.ok) { if (last !== null && d.v !== last && !typing()) { location.reload(); return; } if (last === null) last = d.v; }
    } catch (e) { }
  }
  setInterval(tick, 5000); tick();
})();
