// Audio worklet for the capture app.
// On 'start' it plays one burst of white noise (cosine fade in, full level, cosine fade out) and records the input for the
// whole burst plus a tail. Playing and recording happen in the same process() call, so the two are locked sample for sample;
// the page then finds where the burst actually sits in the recording and keeps only the full-level part.

class CaptureProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.run = null;
    this.port.onmessage = (ev) => {
      const m = ev.data || {};
      if (m.type === 'start') {
        const total = m.fade * 2 + m.hold;
        this.run = { n: 0, fade: m.fade, hold: m.hold, total, volume: m.volume, rec: new Float32Array(total + m.tail) };
      } else if (m.type === 'cancel') {
        this.run = null;
      }
    };
  }

  process(inputs, outputs) {
    const out = outputs[0] && outputs[0][0];
    if (!out) return true;
    const run = this.run;
    if (!run) return true; // idle: the output buffer is already silent, and the input is never passed through
    const inp = inputs[0] && inputs[0][0];
    const { fade, hold, total, volume, rec } = run;
    for (let i = 0; i < out.length; i++) {
      const n = run.n + i;
      let g = 0;
      if (n < fade) g = 0.5 - 0.5 * Math.cos((Math.PI * n) / fade);
      else if (n < fade + hold) g = 1;
      else if (n < total) g = 0.5 + 0.5 * Math.cos((Math.PI * (n - fade - hold)) / fade);
      out[i] = g > 0 ? (Math.random() * 2 - 1) * g * volume : 0;
      if (n < rec.length) rec[n] = inp ? inp[i] : 0;
    }
    run.n += out.length;
    if (run.n >= rec.length) {
      this.run = null;
      this.port.postMessage({ type: 'done', buffer: rec.buffer }, [rec.buffer]);
    }
    return true;
  }
}

registerProcessor('capture-processor', CaptureProcessor);
