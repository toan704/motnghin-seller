'use strict';
window.GLASS = {
  vars: n => { const v = Math.max(0, Math.min(100, +n || 0)); return { '--gl-a': Math.round(54 + v * .4) + '%', '--gl-b': Math.round(12 + v * .16) + 'px' }; },
  set(on, n) {
    const r = document.documentElement; r.classList.toggle('glass', !!on);
    Object.entries(GLASS.vars(n)).forEach(([k, v]) => on ? r.style.setProperty(k, v) : r.style.removeProperty(k));
    try { on ? localStorage.setItem('rs_glass', String(+n)) : localStorage.removeItem('rs_glass'); } catch (e) { }
  },
  pane: () => {
    const on = !!DR.shop.glassOn, v = DR.shop.glass, st = Object.entries(GLASS.vars(v)).map(x => x.join(':')).join(';');
    const it = (i, t) => `<span>${ic(i, 16)}${t}</span>`;
    return `<div class="gl-set">${SW('shop.glassOn', 'Bật gương mờ', 'layers')}<div class="gl-pv ${on ? 'glass-on' : ''}" id="glPv" style="${st}" aria-hidden="true"><div class="gl-bg"><b>Canva Pro 1 năm</b><i></i><i></i><i></i><b>CapCut Pro 30 ngày</b><i></i><i></i></div><div class="gl-m">${it('eye', 'Xem đơn')}${it('shopping-cart', 'Mua lại')}${it('headset', 'Hỗ trợ')}</div><div class="gl-s">${ic('search', 16)}Tìm sản phẩm</div></div>
      <div class="gl-r ${on ? '' : 'off'}" id="glR"><span>Trong</span><input type="range" min="0" max="100" step="5" value="${v}" style="--p:${v}%" aria-label="Độ mờ của gương" ${on ? '' : 'disabled'} oninput="GLASS.drag(this)"><span>Mờ</span></div></div>`;
  },
  drag(e) { DR.shop.glass = +e.value; e.style.setProperty('--p', e.value + '%'); const p = document.getElementById('glPv'); Object.entries(GLASS.vars(e.value)).forEach(([k, v]) => p.style.setProperty(k, v)); cfgChanged(); }
};
document.addEventListener('click', e => {
  if (!e.target.closest('[data-sw="shop.glassOn"]')) return;
  setTimeout(() => { const on = !!DR.shop.glassOn, p = document.getElementById('glPv'), r = document.getElementById('glR'); if (!p) return; p.classList.toggle('glass-on', on); r.classList.toggle('off', !on); r.querySelector('input').disabled = !on; });
});
