// Draws every sprite in code at startup and packs them into one texture.
// Shapes are hard-edged at two pixels per game unit with a dark outline. That
// gives a 90s arcade look that is still sharp enough to read at speed.

const PX = 2; // art pixels per game unit
const UP = 2; // each art pixel becomes a 2x2 block, so it stays crisp in motion
const WIDTH = 2048;
const HEIGHT = 512;
const NAVY = [20, 26, 69];

const poly = (c, color, ...pts) => {
  c.fillStyle = color;
  c.beginPath();
  for (let i = 0; i < pts.length; i += 2) c.lineTo(pts[i], pts[i + 1]);
  c.fill();
};
const oval = (c, color, x, y, rx, ry = rx) => {
  c.fillStyle = color;
  c.beginPath();
  c.ellipse(x, y, rx, ry, 0, 0, 7);
  c.fill();
};
const box = (c, color, x, y, w, h) => { c.fillStyle = color; c.fillRect(x, y, w, h); };

function planeShape(c, p) {
  // Tail, then wings, engines and body.
  poly(c, p.dark, -10, 19, -9, 14, 9, 14, 10, 19, 0, 21);
  poly(c, p.light, -24, 4, -22, -2, -4, -7, 4, -7, 22, -2, 24, 4, 4, 6, -4, 6);
  poly(c, p.dark, -24, 4, -23.4, 2, 0, 3.4, 23.4, 2, 24, 4, 4, 6, -4, 6);
  for (const s of [-1, 1]) {
    poly(c, p.red, s * 24, 4, s * 22, -2, s * 17.5, -3.2, s * 18.5, 4.6);
    oval(c, p.grey, s * 11.5, -5, 3.6, 9);
    oval(c, p.red, s * 11.5, -10.5, 3.2, 3.4);
    box(c, p.light, s * 11.5 - 1.7, -7, 1.3, 9);
  }
  oval(c, p.light, 0, 0, 4.8, 20);
  oval(c, p.shade, 2.2, 3, 2.3, 15);
  poly(c, p.red, -3.4, -14, 0, -20, 3.4, -14);
  oval(c, p.glass, 0, -5, 2.6, 5.4);
  oval(c, p.shine, -0.8, -7, 0.9, 2.2);
  box(c, p.red, -1, 12, 2, 8);
}
const PLANE = { light: "#fffdf2", shade: "#cfd6e6", dark: "#97a3c4", grey: "#b9c3da", red: "#f0322f", glass: "#2a62d8", shine: "#bfe6ff" };
const SOLID = Object.fromEntries(Object.keys(PLANE).map((k) => [k, "#0b1440"]));

const orb = (rim, mid) => (c) => { oval(c, rim, 0, 0, 6); oval(c, mid, 0, 0, 4.6); oval(c, "#fff", 0, 0, 3); };

// [width, height, outline, draw]. The order must match the numbers in lib.rs.
const SPRITES = [
  [54, 48, 2, (c) => planeShape(c, PLANE)],
  [54, 48, 0, (c) => planeShape(c, SOLID)],
  [22, 6, 0, (c) => { oval(c, "#ffffff", 0, 0, 9, 1.6); oval(c, "#ffd52e", 0, 0, 2, 1.6); }],
  [18, 18, 3, orb("#ff1f7d", "#ff86bd")],
  [18, 18, 3, orb("#ff5a00", "#ffb13d")],
  [26, 14, 3, (c) => { oval(c, "#e000ff", 0, 0, 9, 4); oval(c, "#ffb3ff", 1, 0, 7, 2.8); oval(c, "#fff", 2, 0, 5, 1.7); }],
  [24, 24, 0, (c) => { oval(c, "#4a5078", 0, 0, 11); oval(c, "#7a81a8", -2, -2, 7); }],
  [24, 24, 0, (c) => { oval(c, "#ff4a1c", 0, 0, 11); oval(c, "#ffb01f", 0, 0, 8); oval(c, "#fff6c2", 0, 0, 4.5); }],
  [60, 60, 0, (c) => { c.strokeStyle = "#fff6c2"; c.lineWidth = 4; c.beginPath(); c.arc(0, 0, 26, 0, 7); c.stroke(); }],
  // Marks the only part of the plane that bullets can hit.
  [12, 12, 2, (c) => { oval(c, "#19e36b", 0, 0, 3.6); oval(c, "#eafff0", 0, 0, 2); }],
  // A bomb, and the small bullets it bursts into.
  [42, 42, 3, (c) => { oval(c, "#c46a00", 0, 0, 17); oval(c, "#ffb300", 0, 0, 14.5); oval(c, "#ffe25a", 0, 0, 10.5); oval(c, "#fff", 0, 0, 5.5); }],
  [14, 14, 3, (c) => { oval(c, "#ffb300", 0, 0, 4); oval(c, "#fff3b0", 0, 0, 2.6); }],
];

function render([w, h, outline, draw]) {
  const cw = w * PX, ch = h * PX;
  const cv = makeCanvas(cw, ch);
  const c = cv.getContext("2d", { willReadFrequently: true });
  c.translate(cw / 2, ch / 2);
  c.scale(PX, PX);
  draw(c);
  const img = c.getImageData(0, 0, cw, ch), d = img.data;
  for (let i = 3; i < d.length; i += 4) d[i] = d[i] > 127 ? 255 : 0;
  if (outline) {
    const solid = d.slice();
    for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) {
      const i = (y * cw + x) * 4;
      if (solid[i + 3]) continue;
      search: for (let oy = -outline; oy <= outline; oy++) for (let ox = -outline; ox <= outline; ox++) {
        const nx = x + ox, ny = y + oy;
        if (ox * ox + oy * oy > outline * outline + 1 || nx < 0 || ny < 0 || nx >= cw || ny >= ch) continue;
        if (solid[(ny * cw + nx) * 4 + 3]) { d.set(NAVY, i); d[i + 3] = 255; break search; }
      }
    }
  }
  c.putImageData(img, 0, 0);
  return cv;
}

function makeCanvas(w, h) {
  const cv = document.createElement("canvas");
  cv.width = w;
  cv.height = h;
  return cv;
}

export function buildAtlas() {
  const atlas = makeCanvas(WIDTH, HEIGHT);
  const c = atlas.getContext("2d");
  c.imageSmoothingEnabled = false;
  const uv = [], size = [];
  let x = 8, y = 8, row = 0;
  // Pack the tallest first so everything fits.
  const order = SPRITES.map((_, i) => i).sort((a, b) => SPRITES[b][1] - SPRITES[a][1]);
  for (const i of order) {
    const s = SPRITES[i], cv = render(s);
    const w = cv.width * UP, h = cv.height * UP;
    if (x + w + 8 > WIDTH) { x = 8; y += row + 16; row = 0; }
    if (y + h > HEIGHT) throw new Error("The sprites don't fit in the texture");
    c.drawImage(cv, x, y, w, h);
    [x / WIDTH, y / HEIGHT, w / WIDTH, h / HEIGHT].forEach((v, k) => { uv[i * 4 + k] = v; });
    [size[i * 2], size[i * 2 + 1]] = s;
    x += w + 16;
    row = Math.max(row, h);
  }
  return { atlas, uv: new Float32Array(uv), size: new Float32Array(size), count: SPRITES.length };
}
