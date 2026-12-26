'use strict';
(function () {
  let IX = null;
  const load = async () => IX || (IX = (await API.get('/api/admin/help')).tabs);
  const tab = () => S.adm === 'team' ? 'biz' : S.adm === 'products' && document.querySelector('#cpV-s') && document.querySelector('#cpV-s').offsetWidth ? 'src' : S.adm;
  const part = t => {
    if (S.adm === 'team') return { task: 'task', money: 'money' }[teamTab()] || 'share';
    if (t === 'biz') { const b = document.querySelector('#bizTabs .on'); return b && b.dataset.v; }
    if (t === 'cfg') { const p = document.querySelector('#adm-cfg .cfg-pane.on'), k = p && p.id.slice(5); return k; }
    if (t === 'marketing') { const b = document.querySelector('#mkTabs .on'), v = b && b.dataset.v; return v === 'gmail' ? 'gmail' : 'kho'; }
    return '';
  };
  const full = v => { const f = v.requestFullscreen || v.webkitRequestFullscreen || v.webkitEnterFullscreen; if (f) f.call(v); };
  window.helpOpen = async function (t, k) {
    let d; try { d = (await load())[t]; } catch (e) { toast(e.message || 'Chưa mở được video', 1); return; }
    if (!d) { toast('Chưa có video cho mục này', 1); return; }
    let m = document.getElementById('modalGuide'); if (!m) { document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="modalGuide" onclick="if(event.target===this)closeModal('modalGuide')"></div>`); m = document.getElementById('modalGuide'); }
    m.innerHTML = `<div class="modal gv-m k-video hp-m" role="dialog" aria-modal="true" aria-label="${esc(d.title)}"><div class="modal-hdr"><span>${esc(d.title)}</span><button type="button" class="icon-btn hp-f" aria-label="Toàn màn hình" data-tip="Toàn màn hình">${ic('maximize', 16)}</button>${kit.close("closeModal('modalGuide')")}</div><div class="modal-body gv-b"><video class="gv-v" src="/api/admin/help/${t}.mp4?v=${d.v}" controls playsinline preload="auto"></video>${d.parts.length > 1 ? `<div class="hp-l">${d.parts.map(p => `<button type="button" data-s="${p.s}"><span class="tnum">${Math.floor(p.s / 60)}:${String(Math.floor(p.s % 60)).padStart(2, '0')}</span>${esc(p.t)}</button>`).join('')}</div>` : ''}</div></div>`;
    openModal('modalGuide');
    const v = m.querySelector('video'), B = [...m.querySelectorAll('.hp-l button')], p = d.parts.find(x => x.k === k), jump = s => { v.currentTime = s + .05; const r = v.play(); r && r.catch(() => {}); };
    const mark = () => { let i = -1; B.forEach((b, n) => { if (v.currentTime >= +b.dataset.s) i = n; }); B.forEach((b, n) => b.classList.toggle('on', n === i)); };
    B.forEach(b => { b.onclick = () => jump(+b.dataset.s); }); v.addEventListener('timeupdate', mark); v.addEventListener('seeked', mark); m.querySelector('.hp-f').onclick = () => full(v); v.addEventListener('dblclick', () => { if (!document.fullscreenElement) full(v); });
    const s = p ? p.s : 0; B.forEach(b => b.classList.toggle('on', +b.dataset.s === s)); if (v.readyState) jump(s); else v.addEventListener('loadedmetadata', () => jump(s), { once: true });
  };
  document.addEventListener('click', e => {
    if (!window.S || S.tab !== 'admin' || !isAdmin()) return;
    const h = e.target.closest('.card-hdr h2, .cp-hdr h2'); if (h && h.closest('.adm-sub.active')) { const t = tab(); helpOpen(t, part(t)); }
  });
  document.addEventListener('click', e => {
    const b = e.target.closest('#rail .rl.on'); if (b && window.S && S.tab === 'admin' && isAdmin() && ['dash', 'sup', 'zalo'].includes(S.adm) && !e.target.closest('.nf-bell')) helpOpen(S.adm);
  }, true);
})();
