'use strict';
/* Kho dữ liệu của hai màn: tải có ETag, đẩy thay đổi qua luồng sự kiện, chỉ báo dòng nào đổi để vá đúng dòng đó. */
(function () {
  const CP = window.CP;
  const ST = CP.store = { p: [], i: [], sups: [], cats: [], byP: new Map(), byI: new Map(), bySup: new Map(), tagP: '', tagI: '', loadedP: false, loadedI: false, subs: new Set() };
  CP.sub = fn => { ST.subs.add(fn); return () => ST.subs.delete(fn); };
  const emit = (what, changed) => ST.subs.forEach(f => { try { f(what, changed || []); } catch (e) { console.error(e); } });

  async function get(url, tag) {
    let r;
    try { r = await fetch(url, { credentials: 'same-origin', headers: tag ? { 'If-None-Match': tag } : {} }); }
    catch (e) { const er = new Error('Mất kết nối'); er.net = true; throw er; }
    if (r.status === 304) return null;
    let d = {}; try { d = await r.json(); } catch (e) { }
    if (!r.ok || d.ok === false) { const er = new Error(d.error || (d.detail && String(d.detail)) || 'Có lỗi xảy ra'); er.status = r.status; throw er; }
    d._tag = r.headers.get('ETag') || ''; return d;
  }
  const sigP = p => [p.on, p.state, p.price, p.profit, p.stock, p.n, p.loss, p.src && p.src.name, p.src && p.src.cost, p.src && p.src.d, p.name].join('|');
  const sigI = i => [i.cost, i.d, i.stock, i.pid, i.sug && i.sug.id].join('|');

  function prepP(list) { for (const p of list) { p._n = CP.norm(p.name + ' ' + p.sku + ' ' + p.cat); p._sig = sigP(p); } }
  try { const s = JSON.parse(localStorage.getItem('cp_snap') || 'null'); if (Array.isArray(s) && s.length) { prepP(s); ST.p = s; ST.byP = new Map(s.map(p => [p.id, p])); ST.snap = true; } } catch (e) { }

  let busyP = null, busyI = null;
  CP.loadProducts = force => busyP || (busyP = (async () => {
    try {
      const d = await get('/api/admin/cat/products', force || ST.snap ? '' : ST.tagP); if (!d) return false;
      const old = ST.byP, changed = [], nm = new Map(); prepP(d.products);
      for (const p of d.products) { const o = old.get(p.id); if (ST.loadedP && (!o || o._sig !== p._sig)) changed.push(p.id); nm.set(p.id, p); }
      ST.p = d.products; ST.byP = nm; ST.cats = d.cats; ST.tagP = d._tag; ST.loadedP = true; ST.snap = false;
      try { localStorage.setItem('cp_snap', JSON.stringify(d.products.map(({ _n, _sig, ...x }) => x))); } catch (e) { }
      emit('p', changed); return true;
    } finally { busyP = null; }
  })());
  CP.loadItems = force => busyI || (busyI = (async () => {
    try {
      const d = await get('/api/admin/cat/items', force ? '' : ST.tagI); if (!d) return false;
      const sm = new Map(d.suppliers.map(s => [s.id, s])), old = ST.byI, changed = [], nm = new Map();
      for (const i of d.items) {
        const s = sm.get(i.sid); i._s = s ? s.name : ''; i._n = CP.norm(i.t + ' ' + i.c + ' ' + i._s + ' ' + i.pn); i._sig = sigI(i);
        const o = old.get(i.id); if (ST.loadedI && (!o || o._sig !== i._sig)) changed.push(i.id); nm.set(i.id, i);
      }
      ST.i = d.items; ST.byI = nm; ST.sups = d.suppliers; ST.bySup = sm; ST.tagI = d._tag; ST.loadedI = true;
      emit('i', changed); return true;
    } finally { busyI = null; }
  })());
  CP.syncAll = force => Promise.all([CP.loadProducts(force), ST.loadedI ? CP.loadItems(force) : 0]).catch(e => { if (!e.net) console.error(e); });
  CP.detail = async id => (await get('/api/admin/cat/products/' + id)).product;

  CP.watching = () => document.visibilityState === 'visible' && window.S && S.tab === 'admin' && S.adm === 'products';
  const kick = CP.debounce(() => { if (CP.watching() || (CP.editing && CP.editing())) CP.syncAll(); }, 250);
  CP.kick = kick;
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') kick(); });
})();
