class Mic extends AudioWorkletProcessor {
  constructor() { super(); this.r = sampleRate / 16000; this.at = 0; this.sum = 0; this.n = 0; this.b = new Int16Array(640); this.i = 0; this.quiet = 0; }
  process(inp) {
    const c = inp[0][0]; if (!c) return true;
    for (let k = 0; k < c.length; k++) {
      this.sum += c[k]; this.n++; this.at++;
      if (this.at >= this.r) { this.at -= this.r; const v = Math.max(-1, Math.min(1, this.sum / this.n)); this.sum = this.n = 0; this.b[this.i++] = v * 32767; if (this.i === 640) this.out(); }
    }
    return true;
  }
  out() {
    let e = 0; for (const v of this.b) e += v * v; const loud = Math.sqrt(e / 640) > 260; this.quiet = loud ? 0 : this.quiet + 1; this.i = 0;
    if (this.quiet > 12) return;
    const o = new Uint8Array(641); o[0] = 1;
    for (let k = 0; k < 640; k++) { let s = this.b[k], g = 0; if (s < 0) { s = -s; g = 0x80; } if (s > 32635) s = 32635; s += 132; let x = 7; for (let m = 0x4000; !(s & m) && x > 0; m >>= 1) x--; o[k + 1] = ~(g | x << 4 | s >> x + 3 & 15); }
    this.port.postMessage(o, [o.buffer]);
  }
}
registerProcessor('mic', Mic);
