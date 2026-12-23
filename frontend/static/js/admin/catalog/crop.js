'use strict';
(function () {
  const CP = window.CP, $ = CP.$, ic = CP.ic;
  const ASPECTS = [['1', 'Vuông', 1], ['4:3', '4:3', 4 / 3], ['16:9', '16:9', 16 / 9], ['free', 'Tự do', 0]];
  const OUT = 1024, MAXB = 1400000;

  CP.readImage = file => new Promise((ok, no) => {
    if (!file || !/^image\/(png|jpeg|webp)$/.test(file.type)) { no(new Error('Chỉ nhận ảnh PNG, JPG, WEBP')); return; }
    if (file.size > 12e6) { no(new Error('Ảnh tối đa 12 MB')); return; }
    const rd = new FileReader();
    rd.onload = () => { const im = new Image(); im.onload = () => ok({ im, png: file.type !== 'image/jpeg' }); im.onerror = () => no(new Error('Không đọc được ảnh')); im.src = rd.result; };
    rd.onerror = () => no(new Error('Không đọc được ảnh')); rd.readAsDataURL(file);
  });
  CP.loadImage = url => new Promise((ok, no) => { const im = new Image(); im.onload = () => ok({ im, png: /\.png($|\?)/i.test(url) }); im.onerror = () => no(new Error('Không mở được ảnh')); im.src = url; });

  CP.crop = (src, done) => {
    const { im, png } = src;
    const m = CP.modal('crop', CP.mhdr('<span>Chỉnh ảnh</span>') + `<div class="cr-stage" id="crSt"><canvas id="crCv" aria-label="Kéo để di chuyển ảnh"></canvas><span class="cr-hint">Kéo để di chuyển, cuộn để phóng to</span></div>
<div class="cr-tools"><div class="cp-seg" role="group" aria-label="Tỉ lệ khung">${ASPECTS.map(([k, t]) => `<button type="button" data-asp="${k}" class="${k === '1' ? 'on' : ''}" aria-pressed="${k === '1'}">${t}</button>`).join('')}</div><span class="cp-fill"></span>
<button type="button" class="cp-act cr-b" data-rot="-90" aria-label="Xoay trái" data-tip="Xoay trái">${ic('rotate-ccw', 16)}</button><button type="button" class="cp-act cr-b" data-rot="90" aria-label="Xoay phải" data-tip="Xoay phải">${ic('rotate-cw', 16)}</button><button type="button" class="cp-act cr-b" data-flip aria-label="Lật ngang" data-tip="Lật ngang">${ic('flip-horizontal-2', 16)}</button><span class="cr-sep"></span><button type="button" class="btn btn-ghost cr-rs" data-reset>Đặt lại</button></div>
<div class="cr-zoom"><button type="button" class="cp-act" data-zm="-1" aria-label="Thu nhỏ">${ic('zoom-out', 16)}</button><input type="range" id="crZ" min="0" max="100" value="0" aria-label="Phóng to"><button type="button" class="cp-act" data-zm="1" aria-label="Phóng to">${ic('zoom-in', 16)}</button><span class="cr-pct" id="crP">100%</span></div>
<div class="cp-mf"><button type="button" class="btn btn-ghost" data-other>${ic('image', 16)}<span>Đổi ảnh</span></button><span class="muted"></span><button type="button" class="btn btn-ghost no" data-x>${ic('x', 16)}<span>Hủy</span></button><button type="button" class="btn btn-primary" id="crOk">${ic('check', 16)}<span>Dùng ảnh</span></button></div>`);
    const cv = $('#crCv', m.el), st = $('#crSt', m.el), g = cv.getContext('2d');
    let asp = 1, rot = 0, flip = false, z = 1, ox = 0, oy = 0, W = 0, H = 0, fw = 0, fh = 0, dpr = Math.min(2, devicePixelRatio || 1);
    const iw = () => (rot % 180 ? im.height : im.width), ih = () => (rot % 180 ? im.width : im.height);
    const base = () => Math.max(fw / iw(), fh / ih());
    function frame() {
      W = st.clientWidth; H = st.clientHeight; const pad = 28, a = asp || (iw() / ih());
      fw = Math.min(W - pad * 2, (H - pad * 2) * a); fh = fw / a;
      cv.width = W * dpr; cv.height = H * dpr; cv.style.width = W + 'px'; cv.style.height = H + 'px';
    }
    function clamp() {
      const s = base() * z, w = iw() * s, h = ih() * s, mx = Math.max(0, (w - fw) / 2), my = Math.max(0, (h - fh) / 2);
      ox = Math.max(-mx, Math.min(mx, ox)); oy = Math.max(-my, Math.min(my, oy));
    }
    function paint(c, cw, ch, k, out) {
      const s = base() * z * k; c.save(); c.clearRect(0, 0, cw, ch);
      if (!out) { c.fillStyle = getComputedStyle(st).backgroundColor; c.fillRect(0, 0, cw, ch); }
      else if (!png) { c.fillStyle = '#fff'; c.fillRect(0, 0, cw, ch); }
      c.translate(cw / 2 + ox * k, ch / 2 + oy * k); c.rotate(rot * Math.PI / 180); c.scale(flip ? -s : s, s);
      c.imageSmoothingQuality = 'high'; c.drawImage(im, -im.width / 2, -im.height / 2); c.restore();
    }
    function draw() {
      clamp(); g.setTransform(dpr, 0, 0, dpr, 0, 0); paint(g, W, H, 1, false);
      const x = (W - fw) / 2, y = (H - fh) / 2;
      g.fillStyle = 'rgba(12,10,9,.55)'; g.beginPath(); g.rect(0, 0, W, H); g.rect(x, y, fw, fh); g.fill('evenodd');
      g.strokeStyle = 'rgba(255,255,255,.95)'; g.lineWidth = 1.5; g.strokeRect(x, y, fw, fh);
      g.strokeStyle = 'rgba(255,255,255,.35)'; g.lineWidth = 1; g.beginPath();
      for (let i = 1; i < 3; i++) { g.moveTo(x + fw * i / 3, y); g.lineTo(x + fw * i / 3, y + fh); g.moveTo(x, y + fh * i / 3); g.lineTo(x + fw, y + fh * i / 3); }
      g.stroke(); $('#crP', m.el).textContent = Math.round(z * 100) + '%';
    }
    const setZ = (nz, keep) => { z = Math.max(1, Math.min(5, nz)); if (!keep) $('#crZ', m.el).value = Math.round((z - 1) / 4 * 100); draw(); };
    const reset = () => { rot = 0; flip = false; ox = oy = 0; frame(); setZ(1); };
    requestAnimationFrame(() => { frame(); draw(); });
    const ro = new ResizeObserver(() => { frame(); draw(); }); ro.observe(st);
    let d = null;
    cv.addEventListener('pointerdown', e => { d = { x: e.clientX, y: e.clientY, ox, oy }; cv.setPointerCapture(e.pointerId); cv.classList.add('drag'); });
    cv.addEventListener('pointermove', e => { if (!d) return; ox = d.ox + e.clientX - d.x; oy = d.oy + e.clientY - d.y; draw(); });
    const up = () => { d = null; cv.classList.remove('drag'); }; cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
    cv.addEventListener('wheel', e => { e.preventDefault(); setZ(z * (e.deltaY < 0 ? 1.08 : 1 / 1.08)); }, { passive: false });
    $('#crZ', m.el).addEventListener('input', e => setZ(1 + e.target.value / 100 * 4, true));
    m.el.addEventListener('click', async e => {
      const t = e.target, a = t.closest('[data-asp]'), r = t.closest('[data-rot]'), zm = t.closest('[data-zm]');
      if (a) { asp = (ASPECTS.find(x => x[0] === a.dataset.asp) || [0, 0, 1])[2]; m.el.querySelectorAll('[data-asp]').forEach(b => { b.classList.toggle('on', b === a); b.setAttribute('aria-pressed', b === a); }); ox = oy = 0; frame(); draw(); return; }
      if (r) { rot = (rot + +r.dataset.rot + 360) % 360; ox = oy = 0; frame(); draw(); return; }
      if (t.closest('[data-flip]')) { flip = !flip; draw(); return; }
      if (zm) { setZ(z + +zm.dataset.zm * .25); return; }
      if (t.closest('[data-reset]')) { reset(); return; }
      if (t.closest('[data-other]')) { CP.pickFile(f => CP.readImage(f).then(s => { m.close(true); CP.crop(s, done); }).catch(CP.fail)); return; }
      if (t.closest('#crOk')) {
        const k = Math.min(OUT / Math.max(fw, fh), 1 / (base() * z));
        const o = document.createElement('canvas'); o.width = Math.round(fw * k); o.height = Math.round(fh * k);
        const c = o.getContext('2d'), sx = (W - fw) / 2, sy = (H - fh) / 2;
        c.translate(-sx * k, -sy * k); paint(c, W * k, H * k, k, true);
        let data = png ? o.toDataURL('image/png') : o.toDataURL('image/jpeg', .9), q = .9;
        if (data.length * .75 > MAXB) { data = o.toDataURL('image/webp', .9); while (data.length * .75 > MAXB && q > .5) { q -= .1; data = o.toDataURL('image/jpeg', q); } }
        t.disabled = true;
        try { const res = await API.post('/api/admin/upload', { data }); ro.disconnect(); m.close(true); done(res.url); }
        catch (er) { CP.fail(er); } finally { t.disabled = false; }
      }
    });
    m.onClose = () => ro.disconnect();
    return m;
  };

  CP.pickFile = cb => {
    const f = document.createElement('input'); f.type = 'file'; f.accept = 'image/png,image/jpeg,image/webp'; f.hidden = true; document.body.appendChild(f);
    f.onchange = () => { const x = f.files && f.files[0]; f.remove(); if (x) cb(x); }; f.click(); setTimeout(() => f.isConnected && !f.files.length && f.remove(), 60000);
  };
})();
