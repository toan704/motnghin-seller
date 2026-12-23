'use strict';
(function () {
  const IC = window.GD_IC = { text: ['book-open', 'Bài viết'], image: ['image', 'Ảnh'], video: ['circle-play', 'Video'], file: ['file-text', 'Tài liệu'], link: ['link', 'Liên kết'] }, C = new Map();
  window.gdSize = n => !n ? '' : n < 1048576 ? Math.max(1, Math.round(n / 1024)) + ' KB' : (n / 1048576).toFixed(1).replace('.', ',') + ' MB';
  window.gdMark = l => (l || []).length ? `<span class="gv-mk">${l.map(k => `<span data-tip="Có ${IC[k][1].toLowerCase()} hướng dẫn">${ic(IC[k][0], 14)}</span>`).join('')}</span>` : '';
  const ext = g => ((g.name || '').split('.').pop() || '').toUpperCase();
  const row = g => `<button type="button" class="gv-r" onclick="gdOpen(${g.id},this)">${ic(IC[g.kind][0], 18)}<span class="t">${esc(g.title)}</span><small>${g.lock ? 'Xem sau khi mua' : g.kind === 'file' ? ext(g) + ' ' + gdSize(g.size) : IC[g.kind][1]}</small>${ic(g.lock ? 'lock' : 'chevron-right', 15)}</button>`;
  const get = async (pid, fresh) => { const c = C.get(pid); if (c && !fresh) return c; const d = (await API.get('/api/products/' + pid + '/guides')).guides; C.set(pid, d); return d; };
  window.gdFill = async (el, pid, fresh) => { if (!el) return; try { const l = await get(pid, fresh); if (!el.isConnected) return; el.innerHTML = l.length ? `<h4>Hướng dẫn</h4><div class="gv-l">${l.map(row).join('')}</div>` : ''; el.hidden = !l.length; } catch (e) { el.hidden = true; } };
  const link = s => esc(s).replace(/https?:\/\/[^\s<]+/g, u => `<a href="${u}" target="_blank" rel="noopener">${u}</a>`);
  window.gdText = s => String(s || '').split(/\n{2,}/).map(b => { const l = b.split('\n'); return l.every(x => /^\s*[-*]\s+/.test(x)) ? `<ul>${l.map(x => `<li>${link(x.replace(/^\s*[-*]\s+/, ''))}</li>`).join('')}</ul>` : l.every(x => /^\s*\d+[.)]\s+/.test(x)) ? `<ol>${l.map(x => `<li>${link(x.replace(/^\s*\d+[.)]\s+/, ''))}</li>`).join('')}</ol>` : `<p>${l.map(link).join('<br>')}</p>`; }).join('');
  const yt = u => { const m = /(?:youtu\.be\/|v=|shorts\/|embed\/)([\w-]{11})/.exec(u); return m ? 'https://www.youtube-nocookie.com/embed/' + m[1] : ''; };
  window.gdBody = g => {
    const f = '/api/guides/' + g.id + '/file', txt = g.body ? `<div class="gv-tx">${gdText(g.body)}</div>` : '';
    if (g.kind === 'image') return `<img class="gv-im" src="${f}" alt="${esc(g.title)}">` + txt;
    if (g.kind === 'video') return (g.file ? `<video class="gv-v" src="${f}" controls playsinline preload="metadata"></video>` : yt(g.url) ? `<iframe class="gv-v" src="${yt(g.url)}" aria-label="${esc(g.title)}" allow="fullscreen; encrypted-media; picture-in-picture" allowfullscreen></iframe>` : `<a class="btn btn-primary" href="${esc(g.url)}" target="_blank" rel="noopener">${ic('circle-play', 16)}<span>Mở video</span></a>`) + txt;
    if (g.kind === 'link') return `<a class="btn btn-primary" href="${esc(g.url)}" target="_blank" rel="noopener">${ic('external-link', 16)}<span>Mở liên kết</span></a>` + txt;
    if (g.kind === 'file') return (/\.pdf$/i.test(g.name) && innerWidth > 900 ? `<iframe class="gv-pdf" src="${f}" aria-label="${esc(g.title)}"></iframe>` : `<div class="gv-fl">${ic('file-text', 30)}<b>${esc(g.name)}</b><small>${gdSize(g.size)}</small></div>`) + `<a class="btn btn-primary" href="${f}?dl=1" download>${ic('download', 16)}<span>Tải về</span></a>` + txt;
    return txt;
  };
  window.gdShow = g => {
    let m = document.getElementById('modalGuide'); if (!m) { document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="modalGuide" onclick="if(event.target===this)closeModal('modalGuide')"></div>`); m = document.getElementById('modalGuide'); }
    m.innerHTML = `<div class="modal gv-m k-${g.kind}" role="dialog" aria-modal="true"><div class="modal-hdr"><span>${esc(g.title)}</span>${kit.close("closeModal('modalGuide')")}</div><div class="modal-body gv-b">${gdBody(g)}</div></div>`; openModal('modalGuide');
  };
  window.gdOpen = id => { let g; C.forEach(l => { g = g || l.find(x => x.id === id); }); if (!g) return; if (g.lock) { toast('Mua sản phẩm này để xem hướng dẫn', 1); return; } gdShow(g); };
  const _c = closeModal; closeModal = window.closeModal = function (id) { const r = _c.apply(this, arguments); if (id === 'modalGuide') setTimeout(() => { const m = document.getElementById(id); if (m && !m.classList.contains('open')) m.innerHTML = ''; }, 200); return r; };
  const _o = openOrder; openOrder = window.openOrder = async function (id, admin) {
    const r = await _o.apply(this, arguments), adm = (admin === undefined ? isAdmin() : admin) && isAdmin(), o = ORD.find(x => x.id === id); if (adm || !o || !o.pid || !(o.delivered > 0)) return r;
    const b = document.querySelector('#drawer .dw-c1, #drawer .dw-body'); if (b && !b.querySelector('.gv-s')) { b.insertAdjacentHTML('beforeend', '<div class="dw-sec gv-s" hidden></div>'); gdFill(b.querySelector('.gv-s'), o.pid, 1); } return r;
  };
  const _d = window.gdDrop; window.gdDrop = pid => { C.delete(pid); _d && _d(pid); };
})();
