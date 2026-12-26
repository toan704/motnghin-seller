'use strict';
window.RoomAU = function (x) {
  const AU = { ok: false }, IN = new Map(); let mods = null;
  (async () => { try { const c = { codec: 'opus', sampleRate: 48000, numberOfChannels: 2 }; AU.ok = (await AudioDecoder.isConfigSupported(c)).supported && (await AudioEncoder.isConfigSupported({ ...c, bitrate: 128000 })).supported; } catch (e) { } if (AU.ok) x.ready(); })();
  AU.send = async (ac, track, kind, heard) => {
    if (!AU.ok) return null; mods = mods && mods.ac === ac ? mods : { ac, p: ac.audioWorklet.addModule('/static/js/core/opuslet.js?v=1') }; await mods.p; const ch = kind ? 2 : 1; let quiet = 0, at = 0, live = true;
    const enc = new AudioEncoder({ output: c => { if (!live) return; const o = new Uint8Array(2 + c.byteLength); o[0] = 8; o[1] = kind; c.copyTo(o.subarray(2)); x.push(o); }, error: () => { } }); enc.configure({ codec: 'opus', sampleRate: ac.sampleRate, numberOfChannels: ch, bitrate: kind ? 128000 : 40000 });
    const src = ac.createMediaStreamSource(new MediaStream([track])), n = new AudioWorkletNode(ac, 'pcm', { numberOfOutputs: 0, channelCount: 2, channelCountMode: 'explicit', processorOptions: { ch } }); src.connect(n);
    n.port.onmessage = e => { const { d, e: lv } = e.data, frames = d.length / ch; at += frames; if (lv > (kind ? .0004 : .008)) { quiet = 0; if (heard) heard(); } else quiet++; if (quiet > 15 || !live || !x.want() || enc.state !== 'configured' || enc.encodeQueueSize > 8) return; const a = new AudioData({ format: 'f32-planar', sampleRate: ac.sampleRate, numberOfFrames: frames, numberOfChannels: ch, timestamp: Math.round(at / ac.sampleRate * 1e6), data: d }); enc.encode(a); a.close(); };
    return { stop() { live = false; n.port.onmessage = null; try { src.disconnect(); n.disconnect(); enc.close(); } catch (e) { } } };
  };
  AU.hear = (ac, id, sys, data) => {
    let q = IN.get(id); if (!q || q.ac !== ac || q.d.state === 'closed') {
      q = { ac, at: 0, buf: sys ? .16 : .07, late: 0, n: 0 }; const g = ac.createGain(); g.connect(ac.destination); q.g = g; IN.set(id, q);
      q.d = new AudioDecoder({ output: a => {
        const N = a.numberOfFrames, C = a.numberOfChannels, b = ac.createBuffer(C, N, a.sampleRate); for (let i = 0; i < C; i++) a.copyTo(b.getChannelData(i), { planeIndex: i, format: 'f32-planar' }); a.close();
        const t = ac.currentTime, L = N / b.sampleRate; if (q.at < t + .004) { if (q.at && t - q.at < .4) q.buf = Math.min(.45, q.buf * 1.4); q.at = t + q.buf; g.gain.setValueAtTime(0, q.at); g.gain.linearRampToValueAtTime(1, q.at + .008); } else if (q.at > t + q.buf + .3) return; else if (++q.n % 500 === 0) q.buf = Math.max(sys ? .16 : .07, q.buf * .9);
        const s = ac.createBufferSource(); s.buffer = b; s.connect(g); s.start(q.at); q.at += L;
      }, error: () => { IN.delete(id); } }); q.d.configure({ codec: 'opus', sampleRate: 48000, numberOfChannels: sys ? 2 : 1 });
    }
    try { q.d.decode(new EncodedAudioChunk({ type: 'key', timestamp: q.ts = (q.ts || 0) + 20000, data })); } catch (e) { IN.delete(id); }
  };
  AU.stop = () => { IN.forEach(q => { try { q.d.close(); } catch (e) { } }); IN.clear(); };
  return AU;
};
