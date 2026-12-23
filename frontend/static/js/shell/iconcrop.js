(function () {
  const _ic = window.ic;
  window.ic = function (n, s, x) {
    if (typeof n === 'string' && /^\/uploads\//.test(n)) { s = s || 14; return `<img class="ic-img" src="${n}" width="${s}" height="${s}" alt="" style="width:${s}px;height:${s}px;object-fit:contain;border-radius:4px;flex:none">`; }
    return _ic(n, s, x);
  };
  const OUT = 256, VIEW = 280;
  let img = null, st = null, cbk = null;
  function html() {
    return `<div class="modal-bg" id="modalCrop" onclick="if(event.target===this)closeModal('modalCrop')"><div class="modal" style="max-width:420px">
      <div class="modal-hdr"><span>Cắt biểu tượng</span>${kit.close("closeModal('modalCrop')")}</div>
      <div class="modal-body"><div class="crop-stage"><canvas id="cpCv" width="${VIEW}" height="${VIEW}"></canvas></div>
      <div class="crop-ctl">
        <label>Thu phóng<input type="range" id="cpZ" min="20" max="400" value="100"></label>
        <label>Xoay<input type="range" id="cpR" min="-180" max="180" value="0"></label>
        <div class="crop-btns"><button type="button" class="icon-btn" id="cpR90" data-tip="Xoay 90 độ" aria-label="Xoay 90 độ">${ic('refresh-cw', 16)}</button><button type="button" class="icon-btn" id="cpFl" data-tip="Lật ngang" aria-label="Lật ngang">${ic('repeat', 16)}</button><button type="button" class="icon-btn" id="cpFit" data-tip="Vừa khung" aria-label="Vừa khung">${ic('image', 16)}</button><button type="button" class="icon-btn" id="cpRs" data-tip="Đặt lại" aria-label="Đặt lại">${ic('rotate-ccw', 16)}</button></div>
        <div class="crop-opt"><label data-tip="Bo tròn"><input type="checkbox" id="cpRound"> Bo tròn</label><label>Nền<select class="inp no-ico" id="cpBg"><option value="">Trong suốt</option><option value="#ffffff">Trắng</option><option value="#f1f3f5">Xám nhạt</option><option value="#111827">Đen</option></select></label></div>
      </div></div>
      <div class="modal-foot" style="display:flex;justify-content:flex-end;gap:8px;padding:12px 16px;border-top:1px solid var(--border)">${kit.actions("closeModal('modalCrop')", "cropDone()")}</div></div></div>`;
  }
  function draw(out) {
    const cv = $('#cpCv'); if (!cv || !img) return; const S = out ? OUT : VIEW, k = S / VIEW, c = out ? document.createElement('canvas') : cv;
    if (out) { c.width = c.height = OUT; }
    const g = c.getContext('2d'); g.clearRect(0, 0, S, S);
    g.save(); if ($('#cpRound').checked) { g.beginPath(); g.arc(S / 2, S / 2, S / 2, 0, 7); g.clip(); }
    const bg = $('#cpBg').value; if (bg) { g.fillStyle = bg; g.fillRect(0, 0, S, S); } else if (!out) { g.fillStyle = '#f8fafc'; g.fillRect(0, 0, S, S); }
    g.translate(S / 2 + st.x * k, S / 2 + st.y * k); g.rotate(st.r * Math.PI / 180); g.scale(st.z * k * (st.fl ? -1 : 1), st.z * k);
    g.drawImage(img, -img.width / 2, -img.height / 2); g.restore();
    if (!out) { g.strokeStyle = 'rgba(15,23,42,.25)'; g.setLineDash([4, 4]); g.strokeRect(.5, .5, S - 1, S - 1); }
    return c;
  }
  function fit() { st.z = Math.min(VIEW / img.width, VIEW / img.height); st.x = st.y = 0; st.r = 0; st.fl = false; sync(); }
  function sync() { $('#cpZ').value = Math.round(st.z / (VIEW / Math.max(img.width, img.height)) * 100); $('#cpR').value = st.r; draw(); }
  function bind() {
    const cv = $('#cpCv'); let dr = null;
    cv.onpointerdown = e => { dr = { x: e.clientX, y: e.clientY, sx: st.x, sy: st.y }; cv.setPointerCapture(e.pointerId); };
    cv.onpointermove = e => { if (!dr) return; st.x = dr.sx + e.clientX - dr.x; st.y = dr.sy + e.clientY - dr.y; draw(); };
    cv.onpointerup = () => { dr = null; };
    cv.onwheel = e => { e.preventDefault(); st.z *= e.deltaY < 0 ? 1.06 : 1 / 1.06; sync(); };
    $('#cpZ').oninput = e => { st.z = e.target.value / 100 * (VIEW / Math.max(img.width, img.height)); draw(); };
    $('#cpR').oninput = e => { st.r = +e.target.value; draw(); };
    $('#cpR90').onclick = () => { st.r = ((st.r + 90 + 180) % 360) - 180; sync(); };
    $('#cpFl').onclick = () => { st.fl = !st.fl; draw(); };
    $('#cpFit').onclick = () => { const r = st.r, f = st.fl; fit(); st.r = r; st.fl = f; sync(); };
    $('#cpRs').onclick = fit;
    $('#cpRound').onchange = draw; $('#cpBg').onchange = draw;
  }
  window.icUpload = function () {
    let f = $('#icFile'); if (!f) { document.body.insertAdjacentHTML('beforeend', '<input type="file" id="icFile" accept="image/png,image/jpeg,image/webp,image/svg+xml" style="display:none">'); f = $('#icFile'); }
    f.value = ''; f.onchange = () => {
      const file = f.files[0]; if (!file) return; if (file.size > 4e6) { toast('Ảnh tối đa 4 MB', 1); return; }
      const rd = new FileReader(); rd.onload = () => { const im = new Image(); im.onload = () => { img = im; open(); }; im.onerror = () => toast('Không đọc được ảnh', 1); im.src = rd.result; }; rd.readAsDataURL(file);
    }; f.click();
  };
  function open() {
    if (!$('#modalCrop')) document.body.insertAdjacentHTML('beforeend', html());
    st = { x: 0, y: 0, z: 1, r: 0, fl: false }; $('#cpRound').checked = false; $('#cpBg').value = ''; bind(); fit(); openModal('modalCrop');
  }
  window.cropDone = async function () {
    const c = draw(true); if (!c) return;
    try { const d = await API.post('/api/admin/upload', { data: c.toDataURL('image/png') }); closeModal('modalCrop'); $('#modalIcons').classList.remove('open'); iconCb && iconCb(d.url); }
    catch (e) { toast(e.message, 1); }
  };
})();
