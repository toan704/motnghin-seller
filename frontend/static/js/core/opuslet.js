class Pcm extends AudioWorkletProcessor {
  constructor(o) { super(); this.ch = o.processorOptions.ch; this.n = Math.round(sampleRate / 50); this.b = new Float32Array(this.n * this.ch); this.i = 0; }
  process(inp) {
    const c = inp[0]; if (!c.length) return true; const L = c[0], R = c[1] || c[0];
    for (let k = 0; k < L.length; k++) {
      if (this.ch === 2) { this.b[this.i] = L[k]; this.b[this.n + this.i] = R[k]; } else this.b[this.i] = c[1] ? (L[k] + R[k]) / 2 : L[k];
      if (++this.i === this.n) { let e = 0; for (const v of this.b) e += v * v; const o = this.b; this.b = new Float32Array(this.n * this.ch); this.i = 0; this.port.postMessage({ d: o, e: Math.sqrt(e / o.length) }, [o.buffer]); }
    }
    return true;
  }
}
registerProcessor('pcm', Pcm);
