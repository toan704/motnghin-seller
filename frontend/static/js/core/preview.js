'use strict';
(function () {
  const M = new Map(), W = new WeakMap(); let n = 0, box = null, urls = [];
  window.pv = f => { let i = W.get(f); if (!i) { i = 'p' + (++n); W.set(f, i); M.set(i, f); if (M.size > 300) M.delete(M.keys().next().value); } return `data-pv="${i}" role="button" tabindex="0" aria-label="Xem ${esc(f.name || 'tệp')}" data-tip="Bấm để xem"`; };
  const EXT = { png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', gif: 'image/gif', webp: 'image/webp', svg: 'text/plain', pdf: 'application/pdf', mp4: 'video/mp4', webm: 'video/webm', mov: 'video/quicktime', mp3: 'audio/mpeg', m4a: 'audio/mp4', wav: 'audio/wav', ogg: 'audio/ogg', txt: 'text/plain', csv: 'text/plain', log: 'text/plain', md: 'text/plain', json: 'text/plain' };
  const kind = f => EXT[String(f.name || '').split('.').pop().toLowerCase()] || '';
  async function blob(f) {
    const t = kind(f), raw = f instanceof Blob ? f : f.file instanceof Blob ? f.file : f.blob instanceof Blob ? f.blob : null; if (raw) return new Blob([raw], { type: t });
    if (f.data) { const s = atob(f.data), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return new Blob([a], { type: t }); }
    const u = f.src || f.url || f.u; if (u) { const r = await fetch(u); if (!r.ok) throw new Error('x'); return new Blob([await r.blob()], { type: t }); } throw new Error('x');
  }
  const shut = () => { if (!box) return; const b = box; box = null; b.classList.remove('open'); setTimeout(() => b.remove(), 180); urls.forEach(URL.revokeObjectURL); urls = []; };
  async function open(id) {
    const f = M.get(id); if (!f) return; shut(); const b = box = document.createElement('div'), sib = [...(document.querySelector(`[data-pv="${id}"]`)?.parentNode.querySelectorAll('[data-pv]') || [])].map(e => e.dataset.pv), at = sib.indexOf(id); b.className = 'sp-lb pv'; b.setAttribute('role', 'dialog'); b.setAttribute('aria-modal', 'true'); b.setAttribute('aria-label', 'Xem trước');
    const step = d => open(sib[(at + d + sib.length) % sib.length]); b._step = sib.length > 1 ? step : null;
    b.innerHTML = `<button type="button" class="sp-ib sp-lb-x" aria-label="Đóng">${ic('x', 18)}</button>${sib.length > 1 ? `<button type="button" class="sp-ib sp-lb-p" aria-label="Tệp trước">${ic('chevL', 18)}</button><button type="button" class="sp-ib sp-lb-n" aria-label="Tệp sau">${ic('chevR', 18)}</button>` : ''}<div class="pv-b"></div><div class="sp-lb-c"><span class="ellip" data-noi18n>${esc(f.name || '')}</span>${sib.length > 1 ? `<span class="tnum muted">${at + 1}/${sib.length}</span>` : ''}</div>`;
    b.addEventListener('click', e => { if (e.target === b || e.target.classList.contains('pv-b') || e.target.closest('.sp-lb-x')) shut(); else if (e.target.closest('.sp-lb-p')) step(-1); else if (e.target.closest('.sp-lb-n')) step(1); }); document.body.appendChild(b); requestAnimationFrame(() => b.classList.add('open')); b.querySelector('.sp-lb-x').focus({ preventScroll: true });
    const v = b.querySelector('.pv-b'), t = kind(f), no = `<div class="pv-n">${ic('file-text', 30)}<b>Không xem trước được loại tệp này</b></div>`;
    try {
      if (!t) { v.innerHTML = no; return; } const d = await blob(f); if (box !== b) return; if (t === 'text/plain') { const p = document.createElement('pre'); p.textContent = (await d.slice(0, 200000).text()); p.dataset.noi18n = ''; v.replaceChildren(p); return; }
      const u = URL.createObjectURL(d); urls.push(u); v.innerHTML = t.startsWith('image/') ? `<img src="${u}" alt="${esc(f.name || '')}">` : t.startsWith('video/') ? `<video src="${u}" controls autoplay playsinline></video>` : t.startsWith('audio/') ? `<audio src="${u}" controls autoplay></audio>` : `<iframe src="${u}#toolbar=0" aria-label="${esc(f.name || '')}"></iframe>`;
    } catch (e) { if (box === b) v.innerHTML = no.replace('Không xem trước được loại tệp này', 'Chưa mở được tệp này'); }
  }
  document.addEventListener('click', e => { const p = e.target.closest('[data-pv]'); if (!p || e.target.closest('button, a') && e.target.closest('button, a') !== p) return; e.preventDefault(); open(p.dataset.pv); });
  document.addEventListener('keydown', e => { if (box) { if (e.key === 'Escape') { e.stopPropagation(); e.preventDefault(); shut(); } else if (box._step && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) box._step(e.key === 'ArrowLeft' ? -1 : 1); return; } if ((e.key === 'Enter' || e.key === ' ') && e.target.matches && e.target.matches('[data-pv]')) { e.preventDefault(); open(e.target.dataset.pv); } }, true);

  const tools = p => [...p.children].filter(b => b.matches('button.sp-ib') && !b.hidden && !b.matches('.sp-pl, .dc-b, .sp-out'));
  document.addEventListener('click', e => {
    const b = e.target.closest('.sp-pl'); if (!b) return; e.stopPropagation(); const L = tools(b.parentNode); if (L.length === 1) { L[0].click(); return; }
    let m = document.getElementById('spPm'); if (m) { m.remove(); if (m._b === b) return; } m = document.createElement('div'); m.id = 'spPm'; m._b = b; m.className = 'sp-pm'; m.setAttribute('role', 'menu'); m.innerHTML = L.map((x, i) => `<button type="button" role="menuitem" data-i="${i}">${x.querySelector('svg').outerHTML}<span>${esc(x.getAttribute('aria-label') || '')}</span></button>`).join('');
    document.body.appendChild(m); const r = b.getBoundingClientRect(); m.style.left = Math.min(r.left, innerWidth - m.offsetWidth - 8) + 'px'; m.style.top = Math.max(8, r.top - m.offsetHeight - 8) + 'px'; b.setAttribute('aria-expanded', 'true'); requestAnimationFrame(() => m.classList.add('open'));
    const off = ev => { if (ev.type === 'keydown' && ev.key !== 'Escape') return; if (ev.type === 'pointerdown' && (m.contains(ev.target) || b.contains(ev.target))) return; bye(); }, bye = () => { m.remove(); b.setAttribute('aria-expanded', 'false'); removeEventListener('pointerdown', off, true); removeEventListener('keydown', off, true); };
    addEventListener('pointerdown', off, true); addEventListener('keydown', off, true); m.addEventListener('click', ev => { const x = ev.target.closest('[data-i]'); if (x) { bye(); L[+x.dataset.i].click(); } }); m.querySelector('button').focus({ preventScroll: true });
  }, true);
  const add = () => document.querySelectorAll('.sp-pt:not(:has(.sp-pl))').forEach(p => { if (tools(p).length) p.insertAdjacentHTML('afterbegin', `<button type="button" class="sp-ib sp-pl" aria-haspopup="menu" aria-expanded="false" aria-label="${tools(p).length > 1 ? 'Thêm' : tools(p)[0].getAttribute('aria-label')}" data-tip="${tools(p).length > 1 ? 'Thêm' : tools(p)[0].getAttribute('aria-label')}">${ic(tools(p).length > 1 ? 'plus' : 'paperclip', 18)}</button>`); });
  let q = 0; new MutationObserver(l => { if (!q && l.some(m => m.addedNodes.length || m.removedNodes.length)) q = requestAnimationFrame(() => { q = 0; add(); }); }).observe(document.body, { subtree: true, childList: true }); add();
})();
