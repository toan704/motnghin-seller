'use strict';
(function () {
  let S = null;
  const first = s => (Array.isArray(s) ? s : [s]).map(q => [...document.querySelectorAll(q)].find(e => e.checkVisibility && e.checkVisibility() && e.getBoundingClientRect().width > 4)).find(Boolean);
  function stop(ok) { if (!S) return; const s = S; S = null; document.body.classList.remove('touring'); s.box.classList.remove('on'); s.ring.classList.remove('on'); setTimeout(() => { s.box.remove(); s.ring.remove(); }, 180); removeEventListener('resize', place); document.removeEventListener('scroll', place, true); s.end && s.end(!!ok); }
  function place() {
    if (!S) return; const e = S.at; if (!e || !e.isConnected) { stop(); return; } const r = e.getBoundingClientRect(), b = S.box, w = b.offsetWidth, h = b.offsetHeight, pad = r.width > innerWidth - 24 ? -3 : 3;
    const L = Math.max(4, r.left - pad), T = Math.max(4, r.top - pad); S.ring.style.cssText = `left:${L}px;top:${T}px;width:${Math.min(innerWidth - 4, r.right + pad) - L}px;height:${Math.min(innerHeight - 4, r.bottom + pad) - T}px`;
    const up = r.bottom + h + 26 > innerHeight && r.top > h + 26, side = !up && r.bottom + h + 26 > innerHeight && r.right + w + 30 < innerWidth, x = side ? Math.min(innerWidth - w - 12, r.right + 18) : Math.max(12, Math.min(innerWidth - w - 12, r.left + r.width / 2 - w / 2)), y = side ? Math.max(12, Math.min(innerHeight - h - 12, r.top + Math.min(r.height, 160) / 2 - h / 2)) : up ? r.top - h - 16 : r.bottom + 16;
    b.style.transform = `translate(${x}px,${y}px)`; b.dataset.side = side ? 'l' : up ? 'b' : 't'; b.style.setProperty('--ax', Math.max(18, Math.min(w - 18, r.left + r.width / 2 - x)) + 'px');
  }
  function step(i) {
    if (!S) return; let n = i, e = null; while (n < S.steps.length && !(e = first(S.steps[n].el))) n++; if (!e) { stop(true); return; }
    S.i = n; S.at = e; const s = S.steps[n], on = S.steps.map((x, k) => k).filter(k => k === n || first(S.steps[k].el)), last = on[on.length - 1] === n;
    e.scrollIntoView && e.getBoundingClientRect().bottom > innerHeight && e.scrollIntoView({ block: 'nearest' });
    S.box.innerHTML = `<b>${esc(s.t)}</b><p>${esc(s.d)}</p><div class="tr-f"><span class="tr-d" aria-label="Bước ${on.indexOf(n) + 1} trên ${on.length}">${on.map(k => `<i class="${k === n ? 'on' : ''}"></i>`).join('')}</span><button type="button" class="tr-s" data-s>${last ? 'Đóng' : 'Bỏ qua'}</button><button type="button" class="btn btn-primary btn-sm" data-n>${last ? esc(S.go || 'Xong') : 'Tiếp'}</button></div>`;
    S.box.querySelector('[data-s]').onclick = () => stop(); S.box.querySelector('[data-n]').onclick = () => { if (last) { const f = S.done; stop(true); f && f(); } else { window.sfx && sfx('step'); step(n + 1); } };
    place(); requestAnimationFrame(() => { if (S) { S.box.classList.add('on'); S.ring.classList.add('on'); } });
  }
  window.TOUR = (steps, o) => {
    stop(); if (window.RAIL_OPEN || document.querySelector('.rail.open')) railToggle(false); const box = document.createElement('div'), ring = document.createElement('i'); box.className = 'tour'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'Hướng dẫn'); ring.className = 'tour-r'; document.body.append(ring, box);
    S = { steps, i: 0, box, ring, ...(o || {}) }; document.body.classList.add('touring'); addEventListener('resize', place); document.addEventListener('scroll', place, true); step(0);
  };
  window.TOUR.stop = stop;
  document.addEventListener('keydown', e => { if (S && e.key === 'Escape') stop(); });
  const _g = go; go = window.go = function () { stop(); return _g.apply(this, arguments); };

  const guide = () => TOUR([
    { el: ['#spNewBtnU'], t: 'Gửi yêu cầu', d: 'Chọn đơn đang gặp vấn đề, mô tả ngắn, kèm ảnh nếu có.' },
    { el: ['#spListU .sp-i'], t: 'Theo dõi xử lý', d: 'Mỗi yêu cầu có trạng thái riêng. Bấm vào để xem và gửi thêm phản hồi.' },
    { el: ['#rail .rl[onclick*="support"]', '.rl-burger'], t: 'Xem lại bất cứ lúc nào', d: 'Có phản hồi mới, số lượng sẽ hiện ở đây.' }
  ], { go: 'Gửi yêu cầu', done: () => supNew(), end: () => { try { localStorage.setItem('rs_suptour', 1); } catch (e) { } } });
  let want = false;
  window.goSupport = force => {
    if (!ME) { want = true; openAuth('login'); return; } go('support'); let seen = 0; try { seen = localStorage.getItem('rs_suptour'); } catch (e) { }
    if (force || !seen) setTimeout(() => { if (S === null && window.supNew && document.querySelector('#view-support.active')) guide(); }, 420);
  };
  if (typeof afterAuth === 'function') { const _a = afterAuth; afterAuth = window.afterAuth = async function () { const r = await _a.apply(this, arguments); if (want) { want = false; if (ME && ME.role !== 'admin') goSupport(true); } return r; }; }
  const _c = closeModal; closeModal = window.closeModal = function (id) { if (id === 'modalAuth' && want) setTimeout(() => { if (!ME) want = false; }, 5000); return _c.apply(this, arguments); };
})();
