'use strict';
(function () {
  const $id = i => document.getElementById(i), U = '/api/admin/team/room', touch = matchMedia('(pointer: coarse)'), SC = new Map();
  let ws = null, D = null, me = 0, want = { voice: false, mic: false }, hide = false, one = null, seen = '', ctl = false, tries = 0, tm = 0, talk = {}, who = '', busy = false, cast = null, cam = null, ask = false, run = 0;
  const on = () => window.S && S.tab === 'admin' && S.adm === 'team' && !!$id('rmA'), need = () => !dead && (on() || want.voice || !!cast), up = () => ws && ws.readyState === 1, tx = o => { if (up()) ws.send(JSON.stringify(o)); };

  const TAB = Math.random().toString(36).slice(2, 12);
  function link() {
    if (ws || !need()) return; clearTimeout(tm);
    ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}${U}?tab=${TAB}`); ws.binaryType = 'arraybuffer';
    ws.onopen = () => { rx = Date.now(); if (lost) { lost = 0; if (want.voice) toast('Đã nối lại'); } line(); tx({ t: 'voice', on: want.voice, mic: want.mic }); seen = ''; if (cast) { cast.old = null; cast.free = true; cast.want = false; tx({ t: 'cast', on: true }); } if (cam) { cam.free = true; cam.want = false; tx({ t: 'cam', on: true }); } sight(); };
    ws.onmessage = e => {
      rx = Date.now(); tries = 0;
      if (typeof e.data === 'string') { const m = JSON.parse(e.data); if (m.t === 'state') { D = m; admSet(m.people); me = m.seat || me; paint(); } else { const c = m.cam ? cam : cast; if (c && m.t === 'want') c.want = m.on; else if (c && m.t === 'fack') c.free = true; } return; }
      const v = new DataView(e.data), k = v.getUint8(0); if (k === 1) hear(v); else if (k === 3) cur(v); else if (k === 2) { const s = scr(v.getUint16(1, true)); s.q = s.q.then(() => tiles(s, v, e.data)); }
    };
    ws.onclose = e => { ws = null; seen = ''; line(); if (e.code === 4001 || e.code === 4003) { dead = true; quit(); if (e.code === 4003) toast('Địa chỉ web chưa khớp, không mở được phòng họp', 1); const m = $id('tmMain'); if (m && $id('rmA')) m.innerHTML = ''; return; } if (!need()) return; if (want.voice && !lost) lost = Date.now(); const w8 = Math.min(5000, 300 * 2 ** tries++) + Math.random() * 300; due = Date.now() + w8; tm = setTimeout(link, w8); if (tries === 3 && !D) sync(); };
  }
  let rx = 0, sent = 0, due = 0, dead = false, asked = false, back = false, lost = 0, wl = null;
  const redo = () => { const w = ws; if (w) { ws = null; w.onclose = w.onmessage = w.onopen = null; try { w.close(); } catch (e) { } if (want.voice && !lost) lost = Date.now(); } seen = ''; clearTimeout(tm); tries = 0; line(); link(); };
  const beat = () => { if (!need()) return; if (!ws) { if (Date.now() - due > 3000) link(); return; } if (up() && sent > rx && Date.now() - rx > 12000) { redo(); return; } if (up() && Date.now() - rx > 4000) { sent = Date.now(); tx({ t: 'ping' }); } };
  new Worker(URL.createObjectURL(new Blob(['setInterval(()=>postMessage(0),3000)']))).onmessage = beat;
  const wake2 = () => { if (!need()) return; if (!up()) { redo(); return; } const t = Date.now(); sent = t; tx({ t: 'ping' }); setTimeout(() => { if (need() && rx < t) redo(); }, 3500); };
  addEventListener('online', wake2); addEventListener('pageshow', e => { if (e.persisted) wake2(); });
  async function lit() { try { if (want.voice && !document.hidden && !wl && !asked && navigator.wakeLock) { asked = true; const l = await navigator.wakeLock.request('screen').finally(() => { asked = false; }); if (!want.voice) { l.release(); return; } wl = l; wl.onrelease = () => { wl = null; }; } else if (!want.voice && wl) { wl.release(); wl = null; } } catch (e) { wl = null; } }
  addEventListener('beforeunload', e => { if (cast) { e.preventDefault(); e.returnValue = ''; } });
  const drop = () => { if (need()) return; clearTimeout(tm); if (ws) { const w = ws; ws = null; w.onclose = null; w.close(); } };
  const KEEP = 'rm_call', keep = () => { if (back) return; try { want.voice ? sessionStorage.setItem(KEEP, JSON.stringify({ mic: want.mic, cam: !!cam, cast: !!cast, u: ME.id })) : sessionStorage.removeItem(KEEP); } catch (e) { } };
  const quit = () => { run++; want.voice = want.mic = false; hush(); uncast(true); camOff(true); if (ac) { ac.close().catch(() => { }); ac = null; } clearTimeout(tm); const w = ws; ws = null; if (w) { w.onclose = null; w.close(); } D = null; keep(); rail(); };
  window.roomQuit = quit;
  async function sync() { if (up() || !window.ME || ME.role !== 'admin') return; try { D = await API.get(U + '/state'); admSet(D.people); paint(); } catch (e) { } }
  let st0 = 0; window.roomSync = () => { if (up()) return; clearTimeout(st0); st0 = setTimeout(sync, 200); };
  const act = async (u, b, m) => { if (busy) return; busy = true; try { D = await API.post(U + u, b); paint(); if (m) toast(m); } catch (e) { toast(e.message, 1); } busy = false; };

  const src = () => D && D.src ? D.src : [], live = () => src().length > 0, list = () => src().filter(s => one === null || s.id === one), name = s => s.id ? `Màn hình của ${s.name}` : 'Màn hình máy chủ';
  const scr = i => { let s = SC.get(i); if (!s) { const c = document.createElement('canvas'); c.width = c.height = 0; s = { cv: c, w: 0, h: 0, q: Promise.resolve() }; SC.set(i, s); } return s; }, view = i => document.querySelector(`#rmS [data-s="${i}"]`), look = () => !want.voice && !!D && !!D.meet && D.people.some(p => p.voice), crew = () => !D ? [] : want.voice ? D.people.filter(p => p.voice || p.me) : look() ? D.people.filter(p => p.voice) : [], cams = () => !want.voice ? [] : crew().filter(p => p.cam && !p.me).map(p => p.cam);
  function sight() { const ids = on() && !document.hidden ? [...(live() && !hide ? list().map(s => s.id) : []), ...cams()] : [], k = ids.join(); if (k !== seen) { seen = k; tx({ t: 'view', ids }); } if (!ids.includes(0)) grip(false); }
  async function tiles(s, v, buf) {
    const id = v.getUint16(1, true), w = v.getUint16(7, true), h = v.getUint16(9, true), n = v.getUint16(11, true); let p = 13; const L = [];
    for (let i = 0; i < n; i++) { const x = v.getUint16(p, true), y = v.getUint16(p + 2, true), z = v.getUint32(p + 4, true); L.push([x, y, new Blob([new Uint8Array(buf, p + 8, z)], { type: 'image/jpeg' })]); p += 8 + z; }
    try { const B = await Promise.all(L.map(t => createImageBitmap(t[2]))); if (s.w !== w || s.h !== h) { s.cv.width = s.w = w; s.cv.height = s.h = h; const b = view(id); if (b) b.style.setProperty('--ar', w / h); } const g = s.cv.getContext('2d', { alpha: false }); B.forEach((b, i) => { g.drawImage(b, L[i][0], L[i][1]); b.close(); }); const b = view(id); if (b) b.parentNode.classList.add('ok'); } catch (e) { }
    tx({ t: 'ack', i: id });
  }
  const cur = v => { const c = $id('rmX'); if (c) { c.style.left = v.getUint16(1, true) / 655.35 + '%'; c.style.top = v.getUint16(3, true) / 655.35 + '%'; c.hidden = false; } };
  function stage() {
    const G = $id('rmG'), L = list(), k = L.map(s => s.id).join(); if (!G) return; G.style.setProperty('--c', L.length < 2 ? 1 : L.length < 5 ? 2 : 3); G.classList.toggle('many', L.length > 1);
    if (G.dataset.k !== k) {
      G.dataset.k = k; G.innerHTML = L.map(s => `<div class="rm-q"><div class="rm-v" data-s="${s.id}" tabindex="0">${s.id ? '' : `<i class="rm-x" id="rmX" hidden>${ic('mouse-pointer', 18)}</i><textarea id="rmK" class="rm-k" aria-label="Gõ vào máy chủ" autocapitalize="off" autocomplete="off" autocorrect="off" spellcheck="false" tabindex="-1"></textarea>`}<button type="button" class="rm-z" onclick="roomOne(${s.id})">${ic('maximize', 14)}${s.id ? `<span data-noi18n>${esc(s.name)}</span>` : '<span>Máy chủ</span>'}</button></div><div class="rm-e"></div></div>`).join('');
      L.forEach(s => { const b = view(s.id), c = scr(s.id); c.cv.setAttribute('role', 'img'); c.cv.setAttribute('aria-label', name(s)); b.prepend(c.cv); if (c.w) { b.style.setProperty('--ar', c.w / c.h); b.parentNode.classList.add('ok'); } if (!s.id) wire(b); });
    }
    [...SC.keys()].forEach(i => { if (i < 30000 && !src().some(s => s.id === i)) SC.delete(i); }); const z = view(0); if (z) { z.parentNode.classList.toggle('bad', !!D.err); kit.put(z.parentNode.querySelector('.rm-e'), D.err ? `${ic('monitor-off', 26)}<b>${esc(D.err)}</b>` : ''); }
  }

  const shot = (i, n) => `<img class="rm-sh" data-pk="${i}" alt="Xem trước ${esc(n)}" src="${U}/peek/${i}" onload="this.classList.add('ok')">`;
  setInterval(() => { if (document.hidden) return; document.querySelectorAll('img[data-pk]').forEach(e => { if (e._w || !e.offsetWidth) return; const n = new Image(); e._w = 1; n.onload = () => { e.src = n.src; e.classList.add('ok'); e._w = 0; }; n.onerror = () => { e._w = 0; }; n.src = `${U}/peek/${e.dataset.pk}?t=${Date.now()}`; }); }, 1500);
  function tiles2() {
    const F = $id('rmF'), L = crew(), k = L.map(p => p.id + ':' + (p.me ? cam ? 'v' : '' : p.cam)).join() + want.voice; if (!F) return; F.dataset.n = Math.min(L.length, 9);
    if (F.dataset.k !== k) {
      F.dataset.k = k; F.innerHTML = L.map(p => `<div class="rm-u" data-u="${p.id}"><div class="rm-uv" ${want.voice && !p.me && p.cam ? `data-s="${p.cam}"` : ''}>${!want.voice && p.cam ? shot(p.cam, p.name) : ''}${gav(p.pic || '', 72, p.name)}</div><button type="button" class="rm-un" onclick="roomWho(event,${p.id})"></button></div>`).join('');
      L.forEach((p, i) => { const b = F.children[i].firstElementChild; if (p.me && cam) { b.prepend(cam.v); cam.v.play().catch(() => { }); F.children[i].classList.add('ok'); } else if (want.voice && !p.me && p.cam) { const c = scr(p.cam); c.cv.setAttribute('role', 'img'); c.cv.setAttribute('aria-label', 'Camera của ' + p.name); b.prepend(c.cv); if (c.w) F.children[i].classList.add('ok'); } });
      [...SC.keys()].forEach(i => { if (i > 30000 && !L.some(p => p.cam === i)) SC.delete(i); });
    }
    L.forEach((p, i) => kit.put(F.children[i].lastElementChild, `${p.cast ? ic('screen-share', 13) : ''}${ic((p.me ? want.mic : p.mic) ? 'mic' : 'mic-off', 13)}<span data-noi18n>${esc(p.name)}</span>`));
  }
  async function camOn() {
    if (cam || ask) return; if (!window.isSecureContext || !navigator.mediaDevices) { toast('Mở web bằng địa chỉ https mới dùng được camera', 1); return; } ask = true; let st;
    try { st = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 640 }, height: { ideal: 360 }, frameRate: { ideal: 15, max: 20 }, facingMode: 'user' } }); } catch (e) { ask = false; toast(e.name === 'NotFoundError' ? 'Không tìm thấy camera' : e.name === 'NotReadableError' ? 'Camera đang được ứng dụng khác dùng' : 'Trình duyệt đang chặn camera, bấm biểu tượng ổ khóa cạnh địa chỉ web để cho phép', 1); return; }
    ask = false; if (!want.voice) { st.getTracks().forEach(t => t.stop()); return; }
    const v = document.createElement('video'); v.muted = true; v.playsInline = true; v.srcObject = st; v.className = 'me'; try { await v.play(); } catch (e) { }
    cam = { st, v, want: false, free: true, busy: false, cv: document.createElement('canvas'), w: new Worker(URL.createObjectURL(new Blob(['setInterval(()=>postMessage(0),80)']))) }; const c = cam; c.w.onmessage = () => face(c); st.getVideoTracks()[0].onended = () => camOff(); tx({ t: 'cam', on: true }); keep(); paint();
  }
  async function face(c) {
    if (cam === c && c.v.paused) c.v.play().catch(() => { });
    if (cam !== c || !c.want || !c.free || c.busy || !up() || ws.bufferedAmount > 65536 || !c.v.videoWidth) return; c.busy = true;
    const k = Math.min(1, 480 / Math.max(c.v.videoWidth, c.v.videoHeight)), w = Math.max(16, Math.round(c.v.videoWidth * k)), h = Math.max(16, Math.round(c.v.videoHeight * k)); if (c.cv.width !== w || c.cv.height !== h) { c.cv.width = w; c.cv.height = h; }
    c.cv.getContext('2d', { alpha: false }).drawImage(c.v, 0, 0, w, h);
    c.cv.toBlob(async q => { try { const b = new Uint8Array(await q.arrayBuffer()), o = new Uint8Array(15 + b.length), d = new DataView(o.buffer); d.setUint8(0, 5); d.setUint16(1, w, true); d.setUint16(3, h, true); d.setUint16(5, 1, true); d.setUint32(11, b.length, true); o.set(b, 15); if (cam === c && up()) { c.free = false; ws.send(o); } } catch (e) { } c.busy = false; }, 'image/jpeg', .6);
  }
  function camOff(mute) { const c = cam; if (!c) return; cam = null; c.w.terminate(); c.st.getTracks().forEach(t => t.stop()); c.v.srcObject = null; if (!mute) { tx({ t: 'cam', on: false }); keep(); paint(); } }
  window.roomCam = () => cam ? camOff() : camOn();

  const TICK = 'setInterval(()=>postMessage(0),160)', can = () => !!(navigator.mediaDevices && navigator.mediaDevices.getDisplayMedia);
  async function docast() {
    if (cast) return; let st; try { st = await navigator.mediaDevices.getDisplayMedia({ video: { frameRate: { ideal: 8, max: 12 } }, audio: false }); } catch (e) { if (e.name !== 'NotAllowedError') toast('Trình duyệt không chia sẻ được màn hình', 1); return; }
    const v = document.createElement('video'); v.muted = true; v.playsInline = true; v.srcObject = st; try { await v.play(); } catch (e) { }
    cast = { st, v, want: false, free: true, old: null, cv: document.createElement('canvas'), w: new Worker(URL.createObjectURL(new Blob([TICK]))), busy: false }; const c = cast, tr = st.getVideoTracks()[0];
    if (window.MediaStreamTrackProcessor) { const rd = new MediaStreamTrackProcessor({ track: tr }).readable.getReader(); (async () => { for (; ;) { const { done, value } = await rd.read(); if (done || cast !== c) { value && value.close(); break; } c.f && c.f.close(); c.f = value; } })().catch(() => { }); }
    tr.onended = () => uncast(); c.w.onmessage = () => shoot(c); if (!want.voice) await listen(true); if (cast !== c) return; link(); tx({ t: 'cast', on: true }); keep(); bar();
  }
  async function shoot(c) {
    if (cast !== c || !c.want || !c.free || c.busy || !up()) return; const im = c.f || c.v, W = c.f ? c.f.displayWidth : c.v.videoWidth, H = c.f ? c.f.displayHeight : c.v.videoHeight; if (!W) return; c.busy = true;
    try {
      const k = Math.min(1, 1440 / W, 1440 / H), w = Math.round(W * k), h = Math.round(H * k), T = 160; if (c.cv.width !== w || c.cv.height !== h) { c.cv.width = w; c.cv.height = h; c.old = null; }
      const g = c.cv.getContext('2d', { willReadFrequently: true, alpha: false }); g.drawImage(im, 0, 0, w, h); const now = new Uint32Array(g.getImageData(0, 0, w, h).data.buffer), old = c.old, L = [];
      for (let y = 0; y < h; y += T) for (let x = 0; x < w; x += T) { const x2 = Math.min(x + T, w), y2 = Math.min(y + T, h); let ch = !old; for (let j = y; j < y2 && !ch; j++) { const a = j * w; for (let i = x; i < x2; i++) if (now[a + i] !== old[a + i]) { ch = true; break; } } if (ch) L.push([x, y, x2 - x, y2 - y]); }
      if (L.length) {
        const B = await Promise.all(L.map(([x, y, a, b]) => new Promise(ok => { const t = document.createElement('canvas'); t.width = a; t.height = b; t.getContext('2d', { alpha: false }).drawImage(c.cv, x, y, a, b, 0, 0, a, b); t.toBlob(q => q.arrayBuffer().then(ok), 'image/jpeg', .62); })));
        const o = new Uint8Array(7 + B.reduce((s, b) => s + 8 + b.byteLength, 0)), d = new DataView(o.buffer); d.setUint8(0, 4); d.setUint16(1, w, true); d.setUint16(3, h, true); d.setUint16(5, L.length, true); let p = 7; B.forEach((b, i) => { d.setUint16(p, L[i][0], true); d.setUint16(p + 2, L[i][1], true); d.setUint32(p + 4, b.byteLength, true); o.set(new Uint8Array(b), p + 8); p += 8 + b.byteLength; });
        if (cast === c && up()) { c.free = false; ws.send(o); c.old = now; }
      }
    } catch (e) { } c.busy = false;
  }
  function uncast(mute) { const c = cast; if (!c) return; cast = null; c.w.terminate(); c.st.getTracks().forEach(t => t.stop()); c.v.srcObject = null; c.f && c.f.close(); if (!mute) { tx({ t: 'cast', on: false }); keep(); bar(); drop(); } }

  const inp = o => tx({ t: 'in', ...o }), at = e => { const r = scr(0).cv.getBoundingClientRect(), f = v => Math.max(0, Math.min(1, v)); return { x: +f((e.clientX - r.left) / r.width).toFixed(5), y: +f((e.clientY - r.top) / r.height).toFixed(5) }; };
  function grip(o) { if (ctl === o) return; ctl = o; if (!o) inp({ k: 'up' }); const s = $id('rmS'); if (s) { s.classList.toggle('ctl', o); bar(); } if (o) { const b = view(0); b && b.focus({ preventScroll: true }); } }
  let mt = 0, last = null, T = null;
  function wire(b) {
    b.addEventListener('contextmenu', e => { if (ctl) e.preventDefault(); });
    b.addEventListener('pointermove', e => { if (!ctl || e.pointerType === 'touch') return; last = at(e); if (!mt) mt = setTimeout(() => { mt = 0; if (last) inp({ k: 'm', ...last }); last = null; }, 25); });
    b.addEventListener('pointerdown', e => { if (!ctl) return; if (e.pointerType === 'touch') { T = { p: at(e), y: e.clientY, x: e.clientX, m: false, h: setTimeout(() => { if (T && !T.m) { T.done = true; inp({ k: 'd', b: 2, ...T.p }); inp({ k: 'u', b: 2, ...T.p }); } }, 500) }; return; } e.preventDefault(); b.focus({ preventScroll: true }); b.setPointerCapture(e.pointerId); last = null; inp({ k: 'd', b: e.button, ...at(e) }); });
    b.addEventListener('pointerup', e => { if (!ctl) return; if (e.pointerType === 'touch') { if (T) { clearTimeout(T.h); if (!T.m && !T.done) { inp({ k: 'd', b: 0, ...T.p }); inp({ k: 'u', b: 0, ...T.p }); } } T = null; return; } inp({ k: 'u', b: e.button, ...at(e) }); });
    b.addEventListener('pointercancel', () => { if (T) clearTimeout(T.h); T = null; });
    b.addEventListener('touchmove', e => { if (!ctl || !T) return; e.preventDefault(); const t = e.touches[0], dy = t.clientY - T.y, dx = t.clientX - T.x; if (T.m || Math.hypot(dx, dy) > 8) { if (!T.m) { T.m = true; inp({ k: 'm', ...T.p }); } T.y = t.clientY; T.x = t.clientX; inp({ k: 'w', dy: Math.round(dy * 5), dx: Math.round(-dx * 5) }); } }, { passive: false });
    b.addEventListener('wheel', e => { if (!ctl) return; e.preventDefault(); const m = e.deltaMode ? 40 : 1; inp({ k: 'w', dy: Math.round(-e.deltaY * m), dx: Math.round(e.deltaX * m) }); }, { passive: false });
    b.addEventListener('keydown', e => { if (!ctl || e.target.id === 'rmK') return; if (e.target !== b) return; e.preventDefault(); e.stopPropagation(); if (e.key.length === 1 && !e.ctrlKey && !e.altKey && !e.metaKey) inp({ k: 't', s: e.key }); else inp({ k: 'kd', c: e.code }); });
    b.addEventListener('keyup', e => { if (!ctl || e.target !== b) return; e.preventDefault(); inp({ k: 'ku', c: e.code }); });
    b.addEventListener('focusout', e => { if (ctl && !b.contains(e.relatedTarget)) inp({ k: 'up' }); });
    const K = $id('rmK'); K.value = ' '; K.addEventListener('input', () => { const v = K.value; if (v.length < 1) { inp({ k: 'kd', c: 'Backspace' }); inp({ k: 'ku', c: 'Backspace' }); } else if (v.length > 1) inp({ k: 't', s: v.slice(1) }); K.value = ' '; }); K.addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Enter') { e.preventDefault(); inp({ k: 'kd', c: 'Enter' }); inp({ k: 'ku', c: 'Enter' }); } });
  }

  let ac = null, mic = null, node = null, next = {};
  const ULAW = new Float32Array(256).map((_, i) => { const u = ~i & 255, s = (((u & 15) << 3) + 132 << (u >> 4 & 7)) - 132; return (u & 128 ? -s : s) / 32768; });
  function hear(v) {
    if (!ac || !want.voice) return; const id = v.getUint16(1, true), n = v.byteLength - 3, b = ac.createBuffer(1, n, 16000), c = b.getChannelData(0); for (let i = 0; i < n; i++) c[i] = ULAW[v.getUint8(i + 3)];
    const t = ac.currentTime; let w = next[id] || 0; if (w < t + 0.02) w = t + 0.09; else if (w > t + 0.6) return; const s = ac.createBufferSource(); s.buffer = b; s.connect(ac.destination); s.start(w); next[id] = w + n / 16000; tell(D && D.seats ? D.seats[id] : 0);
  }
  const crowd = () => D ? D.people.filter(p => p.voice) : [], say2 = u => { if (who === u) return; who = u; line(); };
  const label = () => { const p = who && D && D.people.find(x => x.id === who), n = crowd().length; return want.voice && !up() ? ['Đang nối lại', 'am'] : p ? [p.me ? 'Bạn đang nói' : `${p.name} đang nói`, 'on'] : [`${n} người`, '']; };
  const line = () => { const [t, c] = label(); document.querySelectorAll('.rcS').forEach(e => { if (e.textContent !== t) e.textContent = t; if (e.className !== 'rcS ' + c) e.className = 'rcS ' + c; }); };
  const clock = () => { if (!D || !D.meet) return ''; const s = Math.max(0, Math.floor(Date.now() / 1000 - D.meet.at)), h = Math.floor(s / 3600), z = n => String(n).padStart(2, '0'); return `${h ? h + ':' : ''}${z(Math.floor(s / 60) % 60)}:${z(s % 60)}`; };
  setInterval(() => { if (D && D.meet && !document.hidden) { const t = clock(); document.querySelectorAll('[data-rct]').forEach(e => { e.textContent = t; }); line(); } }, 1000);
  const tell = u => { if (!u) return; clearTimeout(talk[u]); const f = o => document.querySelectorAll(`[data-u="${u}"]:is(.rm-p, .rm-u)`).forEach(e => e.classList.toggle('talk', o)); f(true); say2(u); talk[u] = setTimeout(() => { f(false); if (who === u) say2(0); }, 700); };
  const wake = () => { const f = () => { if (ac) ac.resume().catch(() => { }); ['pointerdown', 'keydown'].forEach(n => removeEventListener(n, f, true)); }; if (ac && ac.state !== 'running') ['pointerdown', 'keydown'].forEach(n => addEventListener(n, f, true)); };
  async function listen(o) {
    if (o) { try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); wake(); await Promise.race([ac.resume(), new Promise(r => setTimeout(r, 400))]); } catch (e) { } want.voice = true; link(); }
    else { run++; camOff(true); uncast(); want.voice = want.mic = false; hush(); if (ac) { ac.close().catch(() => { }); ac = null; } next = {}; }
    tx({ t: 'voice', on: want.voice, mic: want.mic }); keep(); paint(); rail(); if (!o) drop();
  }
  const hush = () => { if (node) { node.port.onmessage = null; node.disconnect(); node = null; } if (mic) { mic.getTracks().forEach(t => t.stop()); mic = null; } };
  async function speak(o) {
    if (!o) { hush(); want.mic = false; tx({ t: 'voice', on: want.voice, mic: false }); keep(); paint(); rail(); return; }
    if (!window.isSecureContext || !navigator.mediaDevices) { toast('Mở web bằng địa chỉ https mới dùng được mic', 1); return; }
    if (ask || mic) return; ask = true; const r0 = run; window.dictStop && dictStop();
    try { mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } }); } catch (e) { toast(e.name === 'NotFoundError' ? 'Không tìm thấy mic' : 'Trình duyệt đang chặn mic, bấm biểu tượng ổ khóa cạnh địa chỉ web để cho phép', 1); ask = false; return; }
    ask = false; if (r0 !== run) { hush(); return; }
    if (!want.voice) await listen(true);
    try { await ac.audioWorklet.addModule('/static/js/core/miclet.js?v=1'); if (!mic) return; const src = ac.createMediaStreamSource(mic); node = new AudioWorkletNode(ac, 'mic', { numberOfOutputs: 0 }); src.connect(node); } catch (e) { hush(); toast('Chưa bật được mic, bấm lại lần nữa', 1); return; }
    node.port.onmessage = e => { if (up() && want.mic && ws.bufferedAmount < 32768) { ws.send(e.data); if (window.ME) tell(ME.id); } };
    mic.getAudioTracks()[0].onended = () => speak(false); want.mic = true; tx({ t: 'voice', on: true, mic: true }); keep(); paint(); rail();
  }
  let rs = ''; const rail = () => { lit(); if (window.teamOnAir) teamOnAir(crowd().length); const n = crowd().length, s = [want.voice, want.mic, D && D.meet ? D.meet.id : 0, n, on(), want.voice ? '' : src().map(x => x.id).join() + crowd().map(p => p.cam).join()].join('|'); if (s !== rs) { rs = s; if (window.chatPaint) chatPaint(); if (window.renderRail) renderRail(); line(); } }, live2 = () => D && D.meet && (want.voice || crowd().length) && !on();
  const faces = z => `<span class="rc-as">${crowd().slice(0, 3).map(x => gav(x.pic || '', z, x.name)).join('')}</span>`, info = () => `<span class="rc-tx"><b class="rcS"></b><small>${kit.wave}<i class="tnum" data-rct data-noi18n></i></small></span>`; window.roomFill = () => { line(); roomTick(); };
  const main = () => { const s = src()[0], p = crowd().find(x => x.cam && !x.me) || crowd().find(x => x.cam), i = s ? s.id : p ? p.cam : -1; return `<button type="button" class="rc-v" onclick="roomBack()" aria-label="Xem cuộc họp">${i >= 0 ? shot(i, s ? s.name || 'máy chủ' : p.name) : ''}${faces(34)}<em class="lv">LIVE</em></button>`; };
  const ib = (c, i, l, f) => `<button type="button" class="${c}" onclick="${f}" aria-label="${l}" data-tip="${l}">${ic(i, 17)}</button>`;
  window.roomDock = () => !live2() ? '' : `<div class="rc ${want.voice ? 'in' : ''}">${main()}<div class="rc-b"><button type="button" class="rc-g" onclick="roomBack()" aria-label="Mở cuộc họp">${info()}</button>${want.voice ? ib(`rc-m ${want.mic ? 'on' : ''}`, want.mic ? 'mic' : 'mic-off', want.mic ? 'Tắt mic' : 'Bật mic', 'roomTalk()') + ib('rc-q', 'phone-off', 'Rời cuộc họp', 'roomVoice(false)') : '<button type="button" class="btn btn-primary btn-sm" onclick="roomJoin()">Vào họp</button>'}</div></div>`;
  window.roomBack = () => { if (window.railToggle) railToggle(false); teamSub('chat'); };
  window.roomJoin = () => { roomBack(); if (!want.voice) roomVoice(true); };
  window.roomIn = () => want.voice; window.roomLive = () => !!(D && D.meet && crowd().length); window.roomTick = () => { const t = clock(); if (t) document.querySelectorAll('[data-rct]').forEach(e => { e.textContent = t; }); };
  window.roomTalk = () => speak(!want.mic);

  const say = p => p.cast ? 'đang chia sẻ màn hình' : p.voice ? 'đang họp' : p.look ? 'đang xem trước' : p.room ? 'trong phòng' : p.web ? 'đang mở web' : 'vắng mặt';
  const chip = p => `<button type="button" class="rm-p ${p.web || p.me ? '' : 'off'} ${p.voice || p.cast ? 'in' : ''}" data-u="${p.id}" onclick="roomWho(event,${p.id})" aria-label="${esc(p.name)}, ${say(p)}" data-tip="${esc(p.name)}, ${say(p)}"><span class="rm-a">${gav(p.pic || '', 30, p.name)}${p.voice || p.cast || p.look ? `<i class="${p.cast ? 's' : p.voice ? 'm' : ''}">${ic(p.cast ? 'screen-share' : p.voice ? 'video' : 'eye', 10)}</i>` : ''}</span></button>`;
  function bar() {
    if (!on() || !D) return; const w = want, L = src(), host = D.boss && D.can, shared = !!cast || host && D.share;
    const shareL = D.asking ? 'Chờ máy chủ' : shared ? 'Đang chia sẻ' : 'Chia sẻ màn hình', lk = look();
    kit.put($id('rmB'), w.voice ? '' : `${shared || D.asking ? `<button type="button" class="btn btn-sm btn-ghost no" onclick="roomCast(event)" ${D.asking ? 'disabled' : ''}>${ic('monitor-off', 15)}<span>${shareL}</span></button>` : ''}`);
    const nb = (i, l, f, c, x) => `<button type="button" class="rm-nb ${c}" onclick="${f}" aria-label="${l}" data-tip="${l}" ${x || ''}>${ic(i, 20)}</button>`;
    kit.put($id('rmN'), w.voice ? nb(w.mic ? 'mic' : 'mic-off', w.mic ? 'Tắt mic' : 'Bật mic', 'roomTalk()', w.mic ? 'on' : 'off', `aria-pressed="${w.mic}"`) + nb(cam ? 'video' : 'video-off', cam ? 'Tắt camera' : 'Bật camera', 'roomCam()', cam ? 'on' : 'off', `aria-pressed="${!!cam}"`) + (host || can() ? nb(shared ? 'monitor-off' : 'screen-share', shareL, 'roomCast(event)', shared ? 'sh' : '', D.asking ? 'disabled' : '') : '') + nb('phone-off', 'Rời cuộc họp', 'roomVoice(false)', 'end') : '');
    const s0 = one === null ? L.length === 1 ? L[0] : null : L.find(s => s.id === one), hostOn = !!s0 && !s0.id && !hide;
    const air = w.voice || lk, tt = s0 ? s0.id ? `Màn hình của <span data-noi18n>${esc(s0.name)}</span>` : 'Màn hình máy chủ' : L.length ? `${L.length} màn hình` : ''; kit.put($id('rmT'), `${air ? '<span class="rm-lt"><em class="lv">LIVE</em><i class="tnum" data-rct data-noi18n></i></span>' : ''}<span class="rm-h">${L.length > 1 && one !== null && !hide ? `<button type="button" class="icon-btn" onclick="roomOne(null)" aria-label="Xem tất cả màn hình" data-tip="Xem tất cả">${ic('layout-grid', 16)}</button>` : air ? '' : ic('monitor', 15)}<span>${L.length ? tt : `<span class="rcS">${label()[0]}</span>`}</span></span><span class="cp-fill"></span>${D.ctl && hostOn ? `<button type="button" class="btn btn-ghost btn-sm rm-c ${ctl ? 'on' : ''}" onclick="roomGrip()" aria-pressed="${ctl}">${ic('mouse-pointer', 15)}<span>${ctl ? 'Thôi điều khiển' : 'Điều khiển'}</span></button>${ctl && touch.matches ? `<button type="button" class="icon-btn" onclick="document.getElementById('rmK').focus()" aria-label="Bàn phím" data-tip="Bàn phím">${ic('keyboard', 16)}</button>` : ''}` : ''}${!L.length ? '' : `${hide ? '' : `<button type="button" class="icon-btn" onclick="roomFull()" aria-label="Toàn màn hình" data-tip="Toàn màn hình">${ic(document.fullscreenElement ? 'minimize' : 'maximize', 16)}</button>`}<button type="button" class="icon-btn" onclick="roomHide()" aria-label="${hide ? 'Hiện màn hình' : 'Ẩn màn hình'}" data-tip="${hide ? 'Hiện' : 'Ẩn'}">${ic(hide ? 'eye' : 'eye-off', 16)}</button>`}${lk ? `<button type="button" class="btn btn-primary btn-sm rm-go" onclick="roomVoice(true)">${ic('video', 15)}<span>Vào họp</span></button>` : ''}`);
  }
  window.roomFaces = () => { if (D && $id('rmL')) kit.put($id('rmL'), D.people.map(chip).join('')); };
  function paint() {
    roomFaces();
    if (!on() || !D) { rail(); return; } const A = $id('rmA'), l = live(); if (!l) hide = false; if (one !== null && !src().some(s => s.id === one)) one = null; if (!D.ctl || !D.share) grip(false);
const c = want.voice || look(), see = l && !hide; A.classList.toggle('sc', see || c); A.classList.toggle('sh', l || c); A.classList.toggle('call', c); A.classList.toggle('nos', !see); A.classList.toggle('non', !l); if (see) stage(); tiles2(); bar(); sight();
  }
  window.roomMount = m => {
    if ($id('rmA') && m.contains($id('rmA'))) { paint(); link(); return; }
    grip(false); m.innerHTML = `<div class="rm" id="rmA"><section class="rm-s" id="rmS" aria-label="Cuộc họp"><div class="rm-t" id="rmT"></div><div class="rm-g" id="rmG"></div><div class="rm-f" id="rmF"></div><div class="rm-nv" id="rmN" role="toolbar" aria-label="Điều khiển cuộc họp"></div></section><div class="rm-c0" id="rmC"></div></div>`;
    chatMount($id('rmC')); if (D) paint(); link(); sync(); if (up()) sight();
  };
  window.roomVoice = o => o ? speak(true).then(() => { if (!want.voice && !ask) listen(true); }) : listen(false);
  const share = o => o ? act('/share', { on: true }, 'Đang chia sẻ màn hình') : confirmBox({ title: 'Tắt chia sẻ màn hình máy chủ?', body: 'Mọi người thôi xem và thôi điều khiển máy chủ.', ok: 'Tắt chia sẻ', danger: true, onOk: () => act('/share', { on: false }, 'Đã tắt chia sẻ') });
  window.roomShare = share;
  window.roomCast = e => { if (!D) return; const mine = () => cast ? uncast() : docast(); if (!(D.boss && D.can)) { mine(); return; } rowMenu(e, [{ i: D.share ? 'monitor-off' : 'monitor', l: D.share ? 'Tắt màn hình máy chủ' : 'Màn hình máy chủ', d: D.share, f: () => share(!D.share) }, ...(can() ? [{ i: cast ? 'monitor-off' : 'screen-share', l: cast ? 'Tắt màn hình của tôi' : 'Màn hình của tôi', d: !!cast, f: mine }] : [])]); };
  window.roomCan = () => can() || !!(D && D.boss && D.can);
  window.roomGrip = () => grip(!ctl);
  window.roomOne = i => { one = i; paint(); };
  window.roomHide = () => { hide = !hide; paint(); };
  window.roomFull = () => { const s = $id('rmS'); if (document.fullscreenElement) document.exitFullscreen(); else if (s.requestFullscreen) s.requestFullscreen().catch(() => s.classList.toggle('full')); else { s.classList.toggle('full'); bar(); } };
  document.addEventListener('fullscreenchange', bar); document.addEventListener('visibilitychange', () => { if (up()) sight(); if (!document.hidden) { wake2(); if (ac && ac.state !== 'running') ac.resume().catch(() => { }); } lit(); });
  window.roomWho = (e, id) => { if (!D) return; const p = D.people.find(x => x.id === id); if (!p || !D.boss || p.boss || !D.can) return; rowMenu(e, [p.ctl ? { i: 'mouse-pointer', l: 'Thôi cho điều khiển', d: true, f: () => act('/allow', { id, on: false }, `${p.name} thôi điều khiển máy chủ`) } : { i: 'mouse-pointer', l: 'Cho điều khiển máy chủ', f: () => confirmBox({ title: `Cho ${p.name} điều khiển máy chủ?`, body: 'Người này dùng được chuột và bàn phím của máy như đang ngồi tại chỗ.', ok: 'Cho phép', onOk: () => act('/allow', { id, on: true }, `${p.name} điều khiển được máy chủ`) }) }]); };
    const again = n => { if (!window.ME) { if (n) setTimeout(() => again(n - 1), 300); return; } if (ME.role !== 'admin') return; sync(); let k = null; try { k = JSON.parse(sessionStorage.getItem(KEEP)); } catch (e) { } if (!k || k.u !== ME.id) return; (async () => { back = true; try { await listen(true); if (k.mic) await speak(true); if (k.cam) await camOn(); } finally { back = false; } keep(); if (k.cast && can()) confirmBox({ title: 'Chia sẻ tiếp màn hình?', body: 'Trang vừa tải lại nên màn hình tạm dừng.', ok: 'Chia sẻ', onOk: () => { docast(); } }); })(); };
  matchMedia('(max-width: 900px)').addEventListener('change', () => { if (window.renderRail) renderRail(); });
  again(30);
  setInterval(() => { if (!on() && ws) { if (seen) sight(); drop(); } }, 1500);
})();
