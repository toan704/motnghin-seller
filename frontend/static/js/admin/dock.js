(function () {
  const W = 1100;
  const wrap = (name, fn) => { const f = window[name]; if (typeof f !== 'function') return; window[name] = function () { const r = f.apply(this, arguments); fn.apply(this, arguments); return r; }; };
  const can = () => window.innerWidth >= W && window.S && S.adm === 'products';
  const mark = id => { document.querySelectorAll('#pBody tr.pe-cur').forEach(r => r.classList.remove('pe-cur')); const r = document.querySelector(`#pBody tr[onclick="openProduct(${id})"]`); if (r) r.classList.add('pe-cur'); };
  (function () { const f = window.openDrawer; if (typeof f !== 'function') return; window.openDrawer = function () { const b = $('#drawerBg'); if (b) b.classList.remove('dock'); const a = $('#adm-products'); if (a) a.classList.remove('docked'); return f.apply(this, arguments); }; })();
  wrap('openProduct', function (id) {
    if (!can()) return;
    $('#drawerBg').classList.add('dock'); $('#drawer').classList.add('dock'); $('#adm-products').classList.add('docked'); mark(id);
  });
  wrap('closeDrawer', function () {
    const b = $('#drawerBg'); if (b) b.classList.remove('dock');
    const a = $('#adm-products'); if (a) a.classList.remove('docked');
    document.querySelectorAll('#pBody tr.pe-cur').forEach(r => r.classList.remove('pe-cur'));
  });
  wrap('go', function () { if (!can()) { const a = $('#adm-products'); if (a && a.classList.contains('docked')) closeDrawer(); } });
  window.addEventListener('resize', function () { const a = $('#adm-products'); if (a && a.classList.contains('docked') && window.innerWidth < W) closeDrawer(); });
})();
