'use strict';
(function () {
  const A = d => `<path d="${d}"/>`, B = d => `<path class="b" d="${d}"/>`, MK = {
    kho: B('M3.5 10.2 12 5.2l8.5 5V20h-17z') + A('M7 12.5h10V20H7z'), bolt: B('M5 13.5 14.5 3l-1.8 7.2z') + A('M9.8 13.8 19 10.5 9.5 21l1.7-7.2z'), orbit: `<circle cx="12" cy="12" r="4.6"/>` + `<path class="l" d="M4.2 16.5C2.5 14 7 9.8 12.3 7.1s9.3-3 7.9.4-7 7.3-11.5 9.1-7.4 1.9-4.5-.1z"/>`,
    wave: B('M3 8.5c3-3 6-3 9 0s6 3 9 0v4c-3 3-6 3-9 0s-6-3-9 0z') + A('M3 14.5c3-3 6-3 9 0s6 3 9 0V19H3z'), petal: B('M12 12C8 10.5 7.5 6 12 3c4.5 3 4 7.5 0 9zM12 12c4 1.5 4.5 6 0 9-4.5-3-4-7.5 0-9z') + A('M12 12c-1.5 4-6 4.5-9 0 3-4.5 7.5-4 9 0zM12 12c1.5-4 6-4.5 9 0-3 4.5-7.5 4-9 0z'),
    stack: B('M12 11.5 21 16l-9 4.5L3 16z') + A('M12 3.5 21 8l-9 4.5L3 8z'), peak: B('M13 19.5 17 9l5 10.5z') + A('M2 19.5 9.5 5 17 19.5z'), dawn: A('M4.5 16a7.5 7.5 0 0 1 15 0z') + B('M3 18h18v2.2H3zM11 3h2v3.2h-2zM4.3 7l1.5-1.4 2.1 2.3-1.5 1.4zM18.2 5.6 19.7 7l-2.1 2.3-1.5-1.4z'),
    moon: A('M14.5 3.5a8.7 8.7 0 1 0 6 13.2A8 8 0 0 1 14.5 3.5z') + B('m18.5 5 .9 2.1 2.1.9-2.1.9-.9 2.1-.9-2.1-2.1-.9 2.1-.9z'), drop: B('M15.5 8c2.7 3.3 4.5 5.7 4.5 8a4.5 4.5 0 0 1-9 0c0-2.3 1.8-4.7 4.5-8z') + A('M9.5 3c3.3 4 5.5 7 5.5 10a5.5 5.5 0 0 1-11 0c0-3 2.2-6 5.5-10z'),
    cube: A('M12 3 20 7.5l-8 4.5-8-4.5z') + B('M4 9l7.2 4.1V21L4 16.9z') + `<path class="c" d="M20 9l-7.2 4.1V21L20 16.9z"/>`, shield: A('M12 3 4.5 6v5.5c0 4.5 3 7.9 7.5 9.5z') + B('M12 3l7.5 3v5.5c0 4.5-3 7.9-7.5 9.5z'), crown: A('M3 8l4.5 3.5L12 5l4.5 6.5L21 8l-1.7 8.5H4.7z') + B('M4.7 18h14.6v2.2H4.7z'),
    comet: B('M4 4l9.5 5-4.5 4.5z') + A('M20 15a5 5 0 1 1-10 0 5 5 0 0 1 10 0z'), leaf: A('M5 19C3 9 10 4 20.5 4 20.5 14 15 21 5 19z') + `<path class="l" d="M4 21C7 15 11 11 16 8.5"/>`, hive: A('M12 2.8 20 7.4v9.2l-8 4.6-8-4.6V7.4z') + `<path class="h" d="M12 8.3l3.3 1.9v3.6L12 15.7l-3.3-1.9v-3.6z"/>`,
    dart: B('M3 12 9 5h5l-6 7 6 7H9z') + A('M10 12l6-7h5l-6 7 6 7h-5z'), spark: A('M10 4l1.9 5.6L17.5 11.5l-5.6 1.9L10 19l-1.9-5.6L2.5 11.5l5.6-1.9z') + B('M18.5 3l.9 2.6 2.6.9-2.6.9-.9 2.6-.9-2.6-2.6-.9 2.6-.9zM18.5 15l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7z'), fan: A('M12 12V3a6.5 6.5 0 0 1 0 9zM12 12v9a6.5 6.5 0 0 1 0-9z') + B('M12 12h9a6.5 6.5 0 0 1-9 0zM12 12H3a6.5 6.5 0 0 1 9 0z'),
    ring: `<path class="k" d="M9 6.5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11z"/><path class="k b" d="M15 6.5a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11z"/>`, arch: B('M3 19a9 9 0 0 1 18 0h-3.2a5.8 5.8 0 0 0-11.6 0z') + A('M7.7 19a4.3 4.3 0 0 1 8.6 0z'), quad: A('M4 4h7.3v7.3H4zM16.3 12.7a3.7 3.7 0 1 1 0 7.3 3.7 3.7 0 0 1 0-7.3z') + B('M16.3 4a3.7 3.7 0 1 1 0 7.3 3.7 3.7 0 0 1 0-7.3zM4 20l3.7-7.3L11.3 20z'),
    plane: A('M21 3 13.5 21l-2.8-7.7z') + B('M21 3 3 10.5l7.7 2.8z'), prism: A('M12 3.5 7 20H2.5z') + B('M12 3.5 21.5 20H9z'), sail: A('M11 3v13H4z') + B('M13 6.5 19.5 16H13z') + A('M3 17.8h18L18.5 21h-13z')
  };
  const IC = Object.keys(MK).filter(k => k !== 'kho');
  const N = 12, find = id => (window.SUPS || []).find(s => s.id === +id) || {};
  const look = (id, s) => { s = s || find(id); const [a, c] = String(s.logo || '').split(':'), i = +id || 0; return { i: a === 'abc' || MK[a] ? a : s.kind === 'local' ? 'kho' : IC[(i * 7 + 5 + (a ? a.length : 0)) % IC.length], c: c ? +c % N : s.kind === 'local' ? 11 : (i * 5) % N }; };
  const ini = n => { const w = String(n || '?').trim().split(/\s+/); return ((w[0] || '?')[0] + (w.length > 1 ? w[w.length - 1][0] : (w[0][1] || ''))).toUpperCase(); };
  const draw = (l, name, z) => `<span class="src-lg c${l.c}" style="--z:${z}px" aria-hidden="true">${l.i === 'abc' ? `<b>${esc(ini(name))}</b>` : `<svg viewBox="0 0 24 24">${MK[l.i] || MK.bolt}</svg>`}</span>`;
  kit.src = (id, z, s) => draw(look(id, s), (s || find(id)).name, z || 24);
  kit.srcColor = (id, s) => `var(--sl${look(id, s).c})`;
  const HUE = [255, 40, 158, 300, 75, 215, 350, 120, 278, 18, 188], far = (a, b) => { const d = Math.abs(HUE[a] - HUE[b]) % 360; return Math.min(d, 360 - d) > 38; };
  window.srcTones = l => { const used = []; return l.map(s => { const c0 = look(s.id, s).c % HUE.length; let c = c0; for (let k = 0; k < HUE.length && !used.every(u => far(u, c)); k++) c = (c0 + (k + 1) * 3) % HUE.length; used.push(c); return [s, `var(--sl${c})`]; }); };
  let P = null;
  window.srcPick = function (id) {
    const s = find(id); P = { id, name: s.name || '', ...look(id) }; let m = document.getElementById('modalSrcLg');
    if (!m) { document.body.insertAdjacentHTML('beforeend', `<div class="modal-bg" id="modalSrcLg" onclick="if(event.target===this)closeModal('modalSrcLg')"><div class="modal" style="max-width:560px"><div class="modal-hdr"><span>Logo nguồn</span>${kit.close("closeModal('modalSrcLg')")}</div><div class="modal-body"><div id="slB"></div><div class="fm-foot">${kit.actions("closeModal('modalSrcLg')", 'srcSave()')}</div></div></div></div>`); m = document.getElementById('modalSrcLg'); }
    paint(); openModal('modalSrcLg');
  };
  function paint() {
    document.getElementById('slB').innerHTML = `<div class="sl-hd">${draw(P, P.name, 52)}<b>${esc(P.name)}</b></div><div class="sl-cs" role="group" aria-label="Màu">${Array.from({ length: N }, (_, c) => `<button type="button" class="${c === P.c ? 'on' : ''}" aria-pressed="${c === P.c}" aria-label="Màu ${c + 1}" onclick="srcSet('c',${c})"><i class="src-lg c${c}" style="--z:22px"></i></button>`).join('')}</div>
      <div class="sl-is" role="group" aria-label="Hình">${['abc', 'kho', ...IC].map(i => `<button type="button" class="${i === P.i ? 'on' : ''}" aria-pressed="${i === P.i}" aria-label="${i === 'abc' ? 'Chữ cái đầu' : 'Hình ' + i}" onclick="srcSet('i','${i}')">${draw({ i, c: P.c }, P.name, 32)}</button>`).join('')}</div>`;
  }
  window.srcSet = (k, v) => { P[k] = v; paint(); };
  window.srcSave = async () => { try { await API.put('/api/admin/suppliers/' + P.id, { logo: P.i + ':' + P.c }); await loadSuppliers(); closeModal('modalSrcLg'); toast('Đã đổi logo'); if (window.bizReload) bizReload(); if (window.srcRedraw) srcRedraw(P.id); if (window.CP && CP.kick) CP.kick(); } catch (e) { toast(e.message, 1); } };
})();
