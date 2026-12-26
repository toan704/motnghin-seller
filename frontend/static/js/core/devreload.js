(function () {
  const mine = ((document.currentScript || {}).src || '').split('v=')[1] || '', near = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname); if (!mine) return;
  let typed = 0, at = 0, late = 0; addEventListener('input', () => { typed = Date.now(); }, true);
  const full = e => e.offsetWidth && (e.isContentEditable ? e.innerText.trim() : e.value !== e.defaultValue && e.value);
  const busy = () => Date.now() - typed < 20000 || !!document.querySelector('.modal-bg.open, #drawerBg.open, .rt-a, .sp-tray:not([hidden]) > *') || !!(window.roomIn && roomIn()) || [...document.querySelectorAll('textarea, [contenteditable="true"], input:not([type]), input[type="text"]')].some(full);
  async function look(force) {
    if (document.hidden || !force && Date.now() - at < 4000) return; at = Date.now(); clearTimeout(late);
    try { const d = await (await fetch('/api/ver', { cache: 'no-store' })).json(); if (!d.ok || !d.v || d.v === mine) return; let k = ''; try { k = sessionStorage.getItem('ver_try'); } catch (e) { } if (k === d.v) return; if (busy()) { late = setTimeout(() => look(true), 5000); return; } try { sessionStorage.setItem('ver_try', d.v); } catch (e) { } location.reload(); } catch (e) { }
  }
  window.verLook = look; document.addEventListener('visibilitychange', () => look()); addEventListener('pageshow', e => { if (e.persisted) look(true); }); addEventListener('online', () => look()); setInterval(look, near ? 5000 : 120000); setTimeout(look, 8000);
})();
