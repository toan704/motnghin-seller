'use strict';
(function () {
  const IC = ['rocket', 'cat', 'flame', 'gem', 'leaf', 'crown', 'fish', 'sun', 'anchor', 'cherry', 'mountain', 'dog', 'star', 'coffee', 'bird', 'moon', 'puzzle', 'rabbit', 'pizza', 'snowflake', 'guitar', 'apple', 'plane', 'turtle', 'heart', 'umbrella', 'squirrel', 'clover', 'ghost', 'bike', 'grape', 'sailboat', 'snail', 'banana', 'flower', 'gamepad-2', 'shell', 'carrot', 'tree-palm', 'feather'];
  const N = 12, find = id => (window.SUPS || []).find(s => s.id === +id) || {};
  const look = (id, s) => { s = s || find(id); const [a, c] = String(s.logo || '').split(':'), i = +id || 0; return { i: a || (s.kind === 'local' ? 'warehouse' : IC[(i * 7 + 26) % IC.length]), c: c ? +c % N : s.kind === 'local' ? 11 : (i * 5) % N }; };
  const ini = n => { const w = String(n || '?').trim().split(/\s+/); return ((w[0] || '?')[0] + (w.length > 1 ? w[w.length - 1][0] : (w[0][1] || ''))).toUpperCase(); };
  const draw = (l, name, z) => `<span class="src-lg c${l.c}" style="--z:${z}px" aria-hidden="true">${l.i === 'abc' ? `<b>${esc(ini(name))}</b>` : ic(l.i, Math.round(z * .6))}</span>`;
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
      <div class="sl-is" role="group" aria-label="Hình">${['abc', ...IC].map(i => `<button type="button" class="${i === P.i ? 'on' : ''}" aria-pressed="${i === P.i}" aria-label="${i === 'abc' ? 'Chữ cái đầu' : 'Hình ' + i}" onclick="srcSet('i','${i}')">${draw({ i, c: P.c }, P.name, 32)}</button>`).join('')}</div>`;
  }
  window.srcSet = (k, v) => { P[k] = v; paint(); };
  window.srcSave = async () => { try { await API.put('/api/admin/suppliers/' + P.id, { logo: P.i + ':' + P.c }); await loadSuppliers(); closeModal('modalSrcLg'); toast('Đã đổi logo'); if (window.bizReload) bizReload(); if (window.srcRedraw) srcRedraw(P.id); if (window.CP && CP.kick) CP.kick(); } catch (e) { toast(e.message, 1); } };
})();
