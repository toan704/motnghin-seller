(function () {
  if (!/^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname)) return;
  let last = null;
  const typing = () => { const a = document.activeElement; return a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) && a.value; };
  async function tick() {
    if (document.hidden) return;
    try {
      const r = await fetch('/api/dev/ver', { cache: 'no-store' }); const d = await r.json();
      if (d && d.ok) { if (last !== null && d.v !== last && !typing()) { location.reload(); return; } if (last === null || !typing()) last = d.v; }
    } catch (e) { }
  }
  setInterval(tick, 5000); tick();
})();
