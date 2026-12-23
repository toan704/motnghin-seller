'use strict';
(function () {
  let AC = null, off = false, last = 0;
  try { off = localStorage.getItem('mn_mute') === '1'; } catch (e) { }
  const vol = () => { const n = (window.PUB && PUB.ops && PUB.ops.notif) || {}; return n.sound === false ? 0 : Math.max(0, Math.min(100, n.volume == null ? 60 : +n.volume)) / 100; };
  const ctx = () => { try { AC = AC || new (window.AudioContext || window.webkitAudioContext)(); if (AC.state === 'suspended') AC.resume().catch(() => { }); return AC; } catch (e) { return null; } };
  function note(f, at, len, amp, type, to) {
    const a = AC, t = a.currentTime + at, o = a.createOscillator(), g = a.createGain(); o.type = type || 'sine'; o.frequency.setValueAtTime(f, t); if (to) o.frequency.exponentialRampToValueAtTime(to, t + len);
    g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(Math.max(.0002, amp), t + .006); g.gain.exponentialRampToValueAtTime(.0001, t + len); o.connect(g); g.connect(a.destination); o.start(t); o.stop(t + len + .02);
  }
  const bell = (f, at, len, amp) => { note(f, at, len, amp); note(f * 2, at, len * .6, amp * .35); note(f * 3.01, at, len * .35, amp * .12); };
  const CUE = {
    tick: v => note(1850, 0, .035, .05 * v, 'triangle', 1400), tock: v => note(1320, 0, .04, .05 * v, 'triangle', 980),
    hurry: v => { note(2100, 0, .045, .09 * v, 'triangle', 1500); note(2100, .12, .045, .05 * v, 'triangle', 1500); },
    qr: v => { bell(784, 0, .28, .13 * v); bell(1175, .09, .42, .13 * v); },
    paid: v => { [523, 659, 784, 1047].forEach((f, i) => bell(f, i * .085, .5 + i * .16, .15 * v)); [2093, 2637, 3136].forEach((f, i) => note(f, .42 + i * .06, .5, .025 * v)); },
    buy: v => { note(300, 0, .09, .16 * v, 'sine', 620); bell(988, .1, .3, .13 * v); bell(1319, .2, .75, .15 * v); },
    hello: v => { bell(880, 0, .3, .09 * v); bell(1319, .11, .55, .1 * v); }, step: v => note(1100, 0, .05, .06 * v, 'sine', 1500),
    end: v => { bell(587, 0, .3, .1 * v); bell(440, .16, .5, .1 * v); }
  };
  window.sfx = k => { const v = vol(); if (off || !v || !CUE[k] || document.hidden && /tick|tock|hurry/.test(k)) return false; if (!ctx()) return false; try { CUE[k](v); window.__sfx = (window.__sfx || []).concat(k).slice(-40); } catch (e) { } return true; };
  window.sfxMuted = () => off;
  window.sfxMute = b => { off = b == null ? !off : !!b; try { localStorage.setItem('mn_mute', off ? '1' : '0'); } catch (e) { } return off; };
})();
