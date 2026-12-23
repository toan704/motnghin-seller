/* Nhịp 7 giây báo "đang xem" để máy chủ đồng bộ nguồn nhanh hơn khi chủ shop đang mở màn Sản phẩm hoặc Nguồn.
   Dữ liệu tự cập nhật qua luồng sự kiện (store.js), không cần F5. */
(function () {
  const EVERY = 7000;
  let tm = 0, ver = null, busy = false;
  window.LIVE_STATE = { beats: 0, refreshes: 0 };
  const watching = () => document.visibilityState === 'visible' && typeof S !== 'undefined' && S.tab === 'admin' && S.adm === 'products';
  async function beat() {
    if (busy || !watching()) return; busy = true;
    try { const d = await API.post('/api/admin/live', {}); LIVE_STATE.beats++; if (ver !== null && d.ver !== ver && window.CP) { LIVE_STATE.refreshes++; CP.kick(); } ver = d.ver; }
    catch (e) { } finally { busy = false; }
  }
  const start = () => { if (!tm) { tm = setInterval(beat, EVERY); beat(); } };
  const stop = () => { clearInterval(tm); tm = 0; ver = null; };
  const sync = () => watching() ? start() : stop();
  document.addEventListener('visibilitychange', sync);
  setInterval(sync, 1500);
})();
