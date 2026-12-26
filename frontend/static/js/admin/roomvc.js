'use strict';
window.RoomVC = function (x) {
  const VC = { enc: false, dec: false }, conf = (w, h, big, rate) => ({ codec: 'vp8', width: w, height: h, bitrate: rate, framerate: 30, latencyMode: 'realtime' });
  (async () => { try { VC.dec = (await VideoDecoder.isConfigSupported({ codec: 'vp8' })).supported; VC.enc = (await VideoEncoder.isConfigSupported(conf(640, 360, 0, 6e5))).supported; } catch (e) { } if (VC.dec) x.ready(); })();
  VC.make = big => {
    const MAX = big ? 3000000 : 900000, MIN = big ? 180000 : 90000, cv = document.createElement('canvas'); let e = null, w = 0, h = 0, rate = MAX * .6, key = true, kAt = 0, cut = 0, was = null, wAt = 0, lite = false;
    const set = () => { try { e.configure(conf(w, h, big, Math.round(rate))); } catch (z) { e = null; } };
    const out = c => { const o = new Uint8Array(7 + c.byteLength), d = new DataView(o.buffer); d.setUint8(0, 7); d.setUint8(1, big ? 0 : 1); d.setUint8(2, c.type === 'key' ? 1 : 0); d.setUint16(3, w, true); d.setUint16(5, h, true); c.copyTo(o.subarray(7)); x.push(o); };
    const slow = () => { const t = Date.now(); if (t - cut < 900) return; cut = t; rate = Math.max(MIN, rate * .7); if (e) set(); };
    return {
      key: () => { key = true; }, slow, stop: () => { try { e && e.close(); } catch (z) { } e = null; },
      put(im, W, H) {
        const t = Date.now(), wait = x.wait(); if (!W || !H) return; if (wait > 400000) slow(); if (wait > 150000 || e && e.encodeQueueSize > 2) return; if (big && im === was && !key && t - wAt < 1000) return;
        if (rate < MAX * .25) lite = true; else if (rate > MAX * .5) lite = false; if (lite && t - wAt < 60) return;
        const k = Math.min(1, (big ? lite ? 960 : 1600 : lite ? 320 : 640) / Math.max(W, H)), a = Math.max(16, Math.round(W * k / 2) * 2), b = Math.max(16, Math.round(H * k / 2) * 2);
        if (!e || e.state === 'closed') { e = new VideoEncoder({ output: out, error: () => { e = null; key = true; } }); w = 0; } if (a !== w || b !== h) { w = a; h = b; cv.width = w; cv.height = h; key = true; set(); if (!e) return; }
        if (t - cut > 5000 && rate < MAX) { cut = t; rate = Math.min(MAX, rate * 1.25); set(); if (!e) return; }
        cv.getContext('2d', { alpha: false }).drawImage(im, 0, 0, w, h); const f = new VideoFrame(cv, { timestamp: t * 1000 }), kf = key || t - kAt > 10000; was = im; wAt = t; if (kf) { kAt = t; key = false; } try { e.encode(f, { keyFrame: kf }); } catch (z) { e = null; key = true; } f.close();
      }
    };
  };
  VC.shut = s => { try { s.dec && s.dec.close(); } catch (e) { } s.dec = null; s.due = 0; };
  VC.show = (s, id, v, buf) => {
    const kf = v.getUint8(3) === 1; if (!s.dec && !kf) { x.ack(id); return; } if (!s.dec) { s.due = 0; const d = s.dec = new VideoDecoder({ output: f => { if (s.dec === d) { s.due--; x.ack(id); x.draw(s, id, f, f.displayWidth, f.displayHeight); } f.close(); }, error: () => { if (s.dec !== d) return; s.dec = null; while (s.due-- > 0) x.ack(id); x.lost(id); } }); d.configure({ codec: 'vp8', optimizeForLatency: true }); }
    s.due++; try { s.dec.decode(new EncodedVideoChunk({ type: kf ? 'key' : 'delta', timestamp: performance.now() * 1000, data: new Uint8Array(buf, 8) })); } catch (e) { const n = s.due; VC.shut(s); for (let i = 0; i < n; i++) x.ack(id); x.lost(id); }
  };
  return VC;
};
