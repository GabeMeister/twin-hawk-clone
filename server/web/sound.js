// Small synth sound effects, so there are no audio files to download.
let ctx, out, noise;
let on = true;
try { on = localStorage.getItem("sound") !== "off"; } catch {}

export const isOn = () => on;
export function toggle() {
  on = !on;
  try { localStorage.setItem("sound", on ? "on" : "off"); } catch {}
  return on;
}

// Browsers only allow sound after a tap or key press, so call this from one.
export function unlock() {
  const Audio = window.AudioContext || window.webkitAudioContext;
  if (!Audio) return;
  if (!ctx) {
    ctx = new Audio();
    out = ctx.createGain();
    out.gain.value = 0.22;
    out.connect(ctx.destination);
    noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const d = noise.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  }
  ctx.resume();
}

function note(freq, at, len, type = "square", vol = 0.35) {
  const t = ctx.currentTime + at, o = ctx.createOscillator(), g = ctx.createGain();
  o.type = type;
  o.frequency.value = freq;
  g.gain.setValueAtTime(vol, t);
  g.gain.exponentialRampToValueAtTime(0.001, t + len);
  o.connect(g).connect(out);
  o.start(t);
  o.stop(t + len);
}

const play = (f) => () => { if (on && ctx) f(); };
export const startSound = play(() => [392, 523, 659, 784].forEach((f, i) => note(f, i * 0.07, 0.16)));
export const waveSound = play(() => [659, 784, 1047].forEach((f, i) => note(f, i * 0.09, 0.2, "triangle", 0.7)));
export const boomSound = play(() => {
  const t = ctx.currentTime, s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  s.buffer = noise;
  f.type = "lowpass";
  f.frequency.setValueAtTime(3500, t);
  f.frequency.exponentialRampToValueAtTime(80, t + 0.9);
  g.gain.setValueAtTime(1.6, t);
  g.gain.exponentialRampToValueAtTime(0.001, t + 0.95);
  s.connect(f).connect(g).connect(out);
  s.start(t);
  s.stop(t + 1);
});
