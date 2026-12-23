'use strict';
(function () {
  const CP = window.CP, $ = CP.$, ST = CP.store; let mounted = false;
  try { CP.view = sessionStorage.getItem('cp_view') === 'sources' ? 'sources' : 'products'; } catch (e) { CP.view = 'products'; }
  CP.setView = async v => {
    CP.view = v; try { sessionStorage.setItem('cp_view', v); } catch (e) { }
    CP.closePop && CP.closePop(); $('#cpV-p').hidden = v !== 'products'; $('#cpV-s').hidden = v !== 'sources';
    if (v === 'sources') { if (!ST.loadedI) { CP.paintSources(); try { await CP.loadItems(); } catch (e) { CP.fail(e); } } CP.paintSources(); } else CP.paintProducts();
    const q = $(v === 'sources' ? '#cpSQ' : '#cpPQ'); q && q.blur();
  };
  CP.show = async () => {
    const el = $('#adm-products'); if (!el) return;
    if (!mounted) { el.innerHTML = '<div class="cp-v" id="cpV-p"></div><div class="cp-v" id="cpV-s" hidden></div>'; CP.mountProducts($('#cpV-p')); CP.mountSources($('#cpV-s')); mounted = true; }
    $('#cpV-p').hidden = CP.view !== 'products'; $('#cpV-s').hidden = CP.view !== 'sources';
    try {
      const jobs = [CP.loadProducts()]; if (CP.view === 'sources' || ST.loadedI) jobs.push(CP.loadItems()); else CP.loadItems().catch(() => { });
      await Promise.all(jobs); if (window.loadSuppliers) loadSuppliers().catch(() => { });
    } catch (e) { if (e.net) { if (typeof toast === 'function') toast('Mất kết nối, đang hiện dữ liệu đã lưu', true); } else CP.fail(e); }
    CP.paintProducts(); CP.paintSources(); if (first) { const i = +first; first = 0; if (ST.byP.has(i)) CP.editProduct(i); }
  };
  let first = (location.hash.match(/^#admin\/products\/(\d+)/) || [])[1];
  CP.home = () => { if (S.tab !== 'admin' || S.adm !== 'products' || !mounted) go('admin', 'products'); return $('#adm-products'); };
  const prev = window.admShow;
  window.admShow = admShow = async function (s) {
    if (s !== 'products' && s !== 'sources') return prev.apply(this, arguments);
    if (s === 'sources') { CP.view = 'sources'; s = 'products'; }
    S.adm = 'products';
    $$('#admSeg button').forEach(b => b.classList.toggle('active', b.dataset.k === 'products'));
    $$('.adm-sub').forEach(e => e.classList.toggle('active', e.id === 'adm-products'));
    try { placeDrp('products'); } catch (e) { } try { history.replaceState(null, '', '#admin/products'); } catch (e) { }
    await CP.show(); try { renderAdmTabs(); } catch (e) { }
  };
  window.renderProducts = window.drawProducts = function () { if (S.adm === 'products' && window.CP && CP.paintProducts) CP.paintProducts(); };
  window.openProduct = id => CP.editProduct(+id);
  window.pTab = () => go('admin', 'products'); window.pGo = () => go('admin', 'products');
  window.khLg = name => CP.logo({ name });
  window.supPop = () => CP.connect();
  window.syncNow = async function () { await CP.syncAll(true); };
  setTimeout(() => { if (window.ME && ME.role === 'admin') { CP.loadProducts().catch(() => { }); CP.loadItems().catch(() => { }); } }, 1500);
})();
