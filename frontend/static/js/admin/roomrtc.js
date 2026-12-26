'use strict';
window.RoomRTC = function (x) {
  const M = new Map(), CAM = 30000, CFG = { iceServers: [{ urls: ['stun:stun.l.google.com:19302', 'stun:stun.cloudflare.com:3478'] }], bundlePolicy: 'max-bundle' }, RATE = [0, 1200000, 4000000]; let near = '', show = false, t0 = 0;
  const fresh = () => { clearTimeout(t0); t0 = setTimeout(() => { tellNear(); x.fresh(); }, 40); }, sig = (P, d) => x.send({ t: 'sig', to: P.seat, d: { n: P.n, ...d } }), ok = P => P.pc.connectionState === 'connected';
  function shut(P) { if (M.get(P.tab) === P) M.delete(P.tab); clearTimeout(P.bye); P.pc.onconnectionstatechange = P.pc.ontrack = P.pc.onicecandidate = null; P.pc.close(); P.au.srcObject = null; P.v.forEach(v => { if (v) v.srcObject = null; }); fresh(); }
  function peer(tab, seat) {
    let P = M.get(tab); if (P) { P.seat = seat; if (P.bye) { clearTimeout(P.bye); P.bye = 0; } return P; }
    const pc = new RTCPeerConnection(CFG), au = new Audio(); au.autoplay = true; P = { pc, tab, seat, au, n: Math.random().toString(36).slice(2, 9), rn: '', lead: x.tab < tab, v: [], ice: [], see: true, told: null, at: 0, heard: false }; M.set(tab, P);
    pc.onicecandidate = e => { if (e.candidate) sig(P, { c: e.candidate }); }; pc.onconnectionstatechange = () => { if (ok(P)) P.told = null; look(); fresh(); };
    pc.ontrack = e => {
      const i = pc.getTransceivers().indexOf(e.transceiver), t = e.track, s = new MediaStream([t]); t.onmute = fresh; t.onunmute = () => { if (!i) { P.heard = true; play(); } fresh(); };
      if (!i) { au.srcObject = s; play(); return; } const v = document.createElement('video'); v.muted = v.autoplay = v.playsInline = true; v.srcObject = s; v.onresize = fresh; P.v[i] = v; try { e.receiver.jitterBufferTarget = 0; } catch (z) { }
    };
    if (P.lead) { ['audio', 'video', 'video'].forEach(k => pc.addTransceiver(k)); offer(P); } else sig(P, { hi: 1 });
    return P;
  }
  const play = () => M.forEach(P => { if (P.au.srcObject && P.au.paused) P.au.play().catch(() => { }); });
  async function offer(P, again) { P.at = Date.now(); feed(P); try { await P.pc.setLocalDescription(await P.pc.createOffer({ iceRestart: !!again })); sig(P, { s: P.pc.localDescription }); } catch (e) { } }
  function feed(P) {
    const L = P.pc.getTransceivers(); if (L.length < 3 || P.pc.signalingState === 'closed') return; const T = x.tracks();
    T.forEach((t, i) => { const s = L[i].sender; t = i && !P.see ? null : t || null; if (s.track === t) return; s.replaceTrack(t).then(() => { if (!i || !t) return; const p = s.getParameters(); if (!p.encodings || !p.encodings.length) return; p.encodings[0].maxBitrate = RATE[i]; if (i === 1) p.encodings[0].maxFramerate = 30; return s.setParameters(p); }).catch(() => { }); });
  }
  const got = async (from, tab, d) => {
    if (!d || !tab) return; let P = peer(tab, from); if (P.rn && P.rn !== d.n) { shut(P); P = peer(tab, from); } P.rn = d.n; const pc = P.pc;
    try {
      if (d.s) { if (d.s.type === 'offer' ? P.lead : pc.signalingState !== 'have-local-offer') return; await pc.setRemoteDescription(d.s); if (d.s.type === 'offer') { pc.getTransceivers().forEach(t => { t.direction = 'sendrecv'; }); feed(P); await pc.setLocalDescription(await pc.createAnswer()); sig(P, { s: pc.localDescription }); } for (const c of P.ice.splice(0)) await pc.addIceCandidate(c).catch(() => { }); }
      else if (d.c) { if (pc.remoteDescription) await pc.addIceCandidate(d.c).catch(() => { }); else P.ice.push(d.c); } else if ('see' in d) { P.see = !!d.see; feed(P); } else if (d.hi && P.lead && !ok(P) && Date.now() - P.at > 1500) offer(P, true);
    } catch (e) { }
  };
  const look = () => M.forEach(P => { if (ok(P) && P.told !== show) { P.told = show; sig(P, { see: show }); } });
  const tellNear = f => { const L = [...M.values()].filter(P => ok(P) && P.heard).map(P => P.seat).sort(), k = L.join(); if (f || k !== near) { near = k; x.send({ t: 'near', ids: L }); } };
  function sync(D) {
    const C = D && D.call || {}, U = D && D.seats || {}, S = new Set(); if (!window.RTCPeerConnection) return; if (!C[D.seat]) return;
    for (const i in C) if (+i !== D.seat && U[i] !== U[D.seat] && C[i]) { S.add(C[i]); peer(C[i], +i); } M.forEach(P => { if (!S.has(P.tab) && !P.bye) P.bye = setTimeout(() => shut(P), ok(P) ? 8000 : 0); }); tellNear();
  }
  setInterval(() => M.forEach(P => { const s = P.pc.connectionState; if (P.lead && !P.bye && s !== 'connected' && Date.now() - P.at > (s === 'failed' ? 3000 : 9000)) offer(P, true); }), 1500);
  setInterval(() => M.forEach(P => { if (!ok(P)) return; const r = P.pc.getReceivers()[0], a = r && r.getSynchronizationSources ? r.getSynchronizationSources()[0] : null; if (a && a.audioLevel > .012 && Date.now() - performance.timeOrigin - a.timestamp < 400) x.tell(P.seat); }), 160);
  return { got, sync, play, feed: () => M.forEach(feed), stop: () => { [...M.values()].forEach(shut); near = ''; }, again: () => { near = ''; M.forEach(P => { P.told = null; }); }, see: o => { if (show !== o) { show = o; look(); } }, near: i => [...M.values()].some(P => P.seat === i && P.heard && ok(P)),
    vid: id => { const c = id > CAM, k = c ? id - CAM : id; for (const P of M.values()) if (P.seat === k && ok(P)) { const v = P.v[c ? 1 : 2], t = v && v.srcObject && v.srcObject.getTracks()[0]; if (t && !t.muted && v.videoWidth) return v; if (t && !t.muted) v.play().catch(() => { }); } return null; } };
};
