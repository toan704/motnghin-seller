(function () {
  const cfg = () => { try { return Object.assign({ on: true, ms: 2000, effect: 'pop', boot: true, login: false, admin: false }, JSON.parse(localStorage.getItem('rs_splash') || '{}')); } catch (e) { return { on: true, ms: 2000, effect: 'pop', boot: true }; } };
  const wait = ms => new Promise(r => setTimeout(r, ms));
  window.splashFinishBoot = async function () {
    const c = cfg(), show = c.on !== false && c.boot !== false;
    const FADE = 280; if (show) await wait(Math.max(0, (c.ms || 2000) - FADE - performance.now()));
    document.body.classList.add('sp-out'); await wait(show ? 280 : 0);
    document.body.classList.remove('booting', 'sp-out');
  };
  let busy = false;
  window.splashPlay = async function (opt) {
    const c = Object.assign(cfg(), opt || {}); if (busy || c.on === false) return; busy = true;
    const ov = document.createElement('div'); ov.id = 'splashOv'; ov.dataset.fx = c.effect || 'pop'; ov.innerHTML = '<img class="sp-logo" src="/static/logo.png?v=48" alt="">';
    document.body.appendChild(ov); await wait(Math.max(0, (c.ms || 2000) - 280)); ov.classList.add('out'); await wait(280); ov.remove(); busy = false;
  };
  window.splashPreview = function () {
    const d = (typeof DR !== 'undefined' && DR.splash) || {}; splashPlay({ on: true, ms: Math.round((+d.sec || 2) * 1000), effect: d.effect || 'pop' });
  };
  const hook = () => {
    if (typeof afterAuth === 'function') { const a0 = afterAuth; afterAuth = async function () { const r = await a0.apply(this, arguments); if (cfg().login) splashPlay(); return r; }; }
    if (typeof go === 'function') { const g0 = go; go = function (tab) { const was = S.tab, r = g0.apply(this, arguments); if (tab === 'admin' && was !== 'admin' && !document.body.classList.contains('booting') && cfg().admin) splashPlay(); return r; }; }
  };
  window.addEventListener('load', hook);
})();
