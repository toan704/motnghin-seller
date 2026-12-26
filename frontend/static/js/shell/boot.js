'use strict';
(function () { const O = ['dash', 'biz', 'tx', 'users', 'orders', 'sup', 'products', 'sources', 'cfg']; ADM.sort((a, b) => { const x = O.indexOf(a[0]), y = O.indexOf(b[0]); return (x < 0 ? 99 : x) - (y < 0 ? 99 : y); }); })();
const UI_ST = [{ value: '', label: 'Tất cả' }, { value: 'DONE', label: 'Hoàn tất' }, { value: 'RUN', label: 'Đang xử lý' }, { value: 'PART', label: 'Một phần' }, { value: 'FAIL', label: 'Lỗi' }, { value: 'REF', label: 'Đã hoàn' }];
initDD = function () {
  if ($('#hTFslot') && !$('#hTF')) $('#hTFslot').innerHTML = kit.tbar('hTF');
  const cats = () => [{ value: '', label: 'Tất cả danh mục' }, ...CATS.map(c => ({ value: c, label: c }))];
  ddInit('shopSort', [{ value: 'hot', label: 'Bán chạy' }, { value: 'name', label: 'Tên A-Z' }, { value: 'pa', label: 'Giá thấp' }, { value: 'pd', label: 'Giá cao' }], 'hot', renderShop); DD.shopSort.filter = false; ddRender('shopSort');
  ddInit('hSt', UI_ST, '', renderHist);
  if (!$('#hRg')) { $('#hSt').insertAdjacentHTML('afterend', kit.drp('hRg', renderHist)); }
  ddInit('rtSt', [{ value: '', label: 'Mọi trạng thái' }, ...ST_OPTS], '', renderRecent);
  const oo = () => { oPage = 1; renderOrders(); };
  ddInit('oUser', [{ value: '', label: 'Tất cả khách' }], '', oo);
  ddInit('oSt', [{ value: '', label: 'Trạng thái' }, ...ST_OPTS], '', oo);
  ddInit('oSort', [{ value: 'new', label: 'Mới nhất' }, { value: 'oldest', label: 'Cũ nhất' }, { value: 'amt', label: 'Tiền cao' }, { value: 'pro', label: 'Lãi cao' }], 'new', oo); DD.oSort.filter = false; ddRender('oSort');
  ddInit('uSt', [{ value: '', label: 'Trạng thái' }, { value: 'online', label: 'Đang trực tuyến' }, { value: 'offline', label: 'Ngoại tuyến' }, { value: 'blocked', label: 'Đã khóa' }], '', renderUsers);
  ddInit('uFr', [{ value: '', label: 'Đến từ' }, { value: 'gmail', label: 'Gmail' }, { value: 'web', label: 'Tự đến' }], '', renderUsers);
  ddInit('uSort', [{ value: 'new', label: 'Mới nhất' }, { value: 'bal', label: 'Số dư cao' }, { value: 'n', label: 'Nhiều đơn' }, { value: 'spent', label: 'Chi tiêu cao' }], 'new', renderUsers); DD.uSort.filter = false; ddRender('uSort');
  ddInit('xMatch', [{ value: '', label: 'Khớp' }, { value: 'order', label: 'Đơn hàng' }, { value: 'wallet', label: 'Ví' }, { value: 'none', label: 'Chưa khớp' }], '', renderTx);
};

const _initDD0 = initDD; initDD = function () { _initDD0(); tmMount('uTm', '#uSort', async () => { await loadUsers(); renderUsers(); }); };
function showNotice() {
  const s = PUB && PUB.shop; if (!s || !s.notice_on || !String(s.notice_body || '').trim()) return;
  const h = (s.notice_title || '') + '|' + (s.notice_body || ''); let seen = ''; try { seen = localStorage.getItem('rs_notice') || ''; } catch (e) { }
  if (seen === h) return; $('#ntTitle').textContent = s.notice_title || 'Thông báo'; $('#ntBody').textContent = s.notice_body || '';
  openModal('modalNotice'); try { localStorage.setItem('rs_notice', h); } catch (e) { }
}

async function boot() {
  hydrate(document);
  let th = 'light'; try { th = localStorage.getItem('rs_theme') || (matchMedia('(prefers-color-scheme:dark)').matches ? 'dark' : 'light'); } catch (e) { } applyTheme(th);
  setTimeout(() => document.body.classList.remove('booting', 'sp-out'), 12000);
  const h0 = (location.hash || '').replace('#', '').split('/')[0];
  window.MEP = loadMe().catch(() => { });
  const P = [loadPublic().catch(() => toast('Không tải được cấu hình', 1)), window.MEP, loadShop().catch(() => { })];
  if (['history', 'topup', 'account'].includes(h0)) P.push(loadMine().catch(() => { }));
  P.push(window.MEP.then(() => (ME && ME.role === 'admin') ? Promise.all([loadSettings(), loadSuppliers(), loadOverviewQuiet()]).catch(() => { }) : 0));
  await Promise.all(P);
  initDD(); (function () { const sv = LS.get('rs_sort', ''), ct = LS.get('rs_cat', ''); if (sv && DD.shopSort && DD.shopSort.options.some(o => o.value === sv)) ddSet('shopSort', sv); if (DD.shopSort) { const f = DD.shopSort.onChange; DD.shopSort.onChange = v => { LS.set('rs_sort', v); f && f(v); }; } if (ct && (PUB.shop && (PUB.shop.categories || []).includes(ct) || (window.CATS || []).includes(ct))) S.cat = ct; })(); renderPresets(); bindCfg(); applyShop(); applyMe(); updateSupChips();
  const h = (location.hash || '').replace('#', '').split('/'); let tab = h[0] || 'shop', adm = h[1];
  if (!['shop', 'history', 'admin', 'topup', 'account', 'support', 'api', 'zalo'].includes(tab)) tab = 'shop';
  if ((tab === 'admin' && !isAdmin()) || (tab === 'api' && !PUB.api)) tab = 'shop'; if ((tab === 'history' || tab === 'topup' || tab === 'account' || tab === 'support' || tab === 'zalo') && !ME) tab = 'shop';
  go(tab, tab === 'shop' ? 'dash' : adm || 'dash'); renderShop(); renderBuy();
  if (ME && ME.role !== 'admin' && !LOAD.mine) setTimeout(() => { if (ME && !LOAD.mine) loadMine().then(() => { if (S.tab === 'history') renderHist(); }).catch(() => { }); }, 500);
  await splashFinishBoot();
  if (tab === 'shop' && +adm) shopLink(+adm); else setTimeout(showNotice, 600);
  connectStream(); setInterval(() => { NOW = Date.now(); }, 30000);
}
function shopLink(id) { if (shopOf(id)) openBuy(id); else toast('Sản phẩm này tạm ngừng bán', 1); }
window.addEventListener('hashchange', () => { const h = (location.hash || '').replace('#', '').split('/'); if (h[0] === 'shop' && +h[1]) { if (S.tab !== 'shop') go('shop'); shopLink(+h[1]); return; } if (h[0] && (h[0] !== S.tab || (h[1] && h[1] !== S.adm))) go(h[0], h[1]); });
boot();
(function () {
  var t = null;
  function fit() {
    document.querySelectorAll('.utabs,.biz-sub,#adm-cfg .cfg-nav').forEach(function (c) {
      var on = c.querySelector('.on,[aria-selected="true"]'); if (!on || c._on === on.textContent && c._w === c.clientWidth) return; c._on = on.textContent; c._w = c.clientWidth;
      if (c.scrollWidth <= c.clientWidth + 1) return;
      var want = on.offsetLeft - (c.clientWidth - on.offsetWidth) / 2; if (Math.abs(c.scrollLeft - want) > 2) c.scrollLeft = Math.max(0, want);
    });
  }
  new MutationObserver(function () { clearTimeout(t); t = setTimeout(fit, 60); }).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] });
  window.addEventListener('resize', function () { clearTimeout(t); t = setTimeout(fit, 80); });
})();
