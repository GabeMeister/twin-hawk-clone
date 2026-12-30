// Draws the place we're flying through, then all the sprites, with WebGL2.
import { buildAtlas } from "./sprites.js";
import { PLACES } from "./places.js";

const FLOATS = 7;
export const placeName = (i) => PLACES[i][1];

const fullVS = `#version 300 es
void main() { gl_Position = vec4(vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4. - 1., 0, 1); }`;

// Looking straight down at one tall picture that repeats every 1080 units.
const placeFS = `#version 300 es
precision highp float;
uniform vec2 view; // pixels per unit, canvas height
uniform float scroll, alpha;
uniform sampler2D tex;
out vec4 color;
void main() {
  vec2 p = vec2(gl_FragCoord.x, view.y - gl_FragCoord.y) / view.x;
  color = vec4(texture(tex, vec2(p.x / 360., (p.y - scroll) / 1080.)).rgb, 1) * alpha;
}`;

const spriteVS = (n) => `#version 300 es
layout(location=0) in vec4 a; // x, y, scale x, scale y
layout(location=1) in vec3 b; // rotation, sprite, alpha
uniform vec4 uv[${n}];
uniform vec2 size[${n}];
uniform vec2 shake;
out vec2 t;
out float alpha;
void main() {
  vec2 corner = vec2(gl_VertexID & 1, gl_VertexID >> 1);
  int id = int(b.y + .5);
  vec2 p = (corner - .5) * size[id] * a.zw;
  float s = sin(b.x), c = cos(b.x);
  p = vec2(p.x * c - p.y * s, p.x * s + p.y * c) + a.xy + shake;
  gl_Position = vec4(p.x / 180. - 1., 1. - p.y / 320., 0, 1);
  t = uv[id].xy + corner * uv[id].zw;
  alpha = b.z;
}`;
const spriteFS = `#version 300 es
precision mediump float;
uniform sampler2D tex;
in highp vec2 t;
in float alpha;
out vec4 color;
void main() { color = texture(tex, t) * alpha; }`;

function program(gl, vs, fs) {
  const p = gl.createProgram();
  for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    gl.attachShader(p, s);
  }
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) {
    throw new Error(gl.getProgramInfoLog(p) + gl.getAttachedShaders(p).map((s) => gl.getShaderInfoLog(s)).join());
  }
  return { p, at: (name) => gl.getUniformLocation(p, name) };
}

async function picture(name) {
  const res = await fetch(`/art/${name}.webp`);
  if (!res.ok) throw new Error(`Couldn't load ${name}`);
  return createImageBitmap(await res.blob());
}
const nextFrame = () => new Promise(requestAnimationFrame);

export function createRenderer(canvas) {
  const gl = canvas.getContext("webgl2", { alpha: false, antialias: false, depth: false, powerPreference: "high-performance" });
  if (!gl) return null;
  const art = buildAtlas();
  let place, sprites, at, textures;

  // A place shows this plain color until its picture loads.
  function plain([r, g, b]) {
    const t = gl.createTexture();
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([r, g, b, 255]));
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    return t;
  }

  // Copies the picture over in strips, one per frame, so the game never stutters.
  async function upload(image, mine) {
    const { width, height } = image, t = gl.createTexture(), strip = 256;
    const bind = () => { gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, t); };
    bind();
    gl.texStorage2D(gl.TEXTURE_2D, 4, gl.RGBA8, width, height);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    for (let y = 0; y < height; y += strip) {
      await nextFrame();
      if (textures !== mine) return null;
      bind();
      gl.pixelStorei(gl.UNPACK_SKIP_ROWS, y);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, y, width, Math.min(strip, height - y), gl.RGBA, gl.UNSIGNED_BYTE, image);
      gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0);
    }
    await nextFrame();
    if (textures !== mine) return null;
    bind();
    gl.generateMipmap(gl.TEXTURE_2D);
    return t;
  }

  // Keeps only the pictures we need soon, because all of them would fill a phone's memory.
  function keep(wanted) {
    for (const [i, t] of textures) {
      if (!wanted.includes(i)) { gl.deleteTexture(t); textures.delete(i); }
    }
    for (const i of wanted) if (!textures.has(i)) load(i);
  }

  async function load(i) {
    const mine = textures, color = plain(PLACES[i][2]);
    mine.set(i, color);
    try {
      const image = await picture(PLACES[i][0]);
      const t = await upload(image, mine);
      image.close();
      // Skip it if we moved on while it was loading.
      if (textures !== mine) return;
      if (mine.get(i) !== color) return gl.deleteTexture(t);
      gl.deleteTexture(color);
      mine.set(i, t);
    } catch (e) {
      console.error(e); // the plain color stays
    }
  }

  function setup() {
    place = program(gl, fullVS, placeFS);
    sprites = program(gl, spriteVS(art.count), spriteFS);
    at = { view: place.at("view"), scroll: place.at("scroll"), alpha: place.at("alpha"), shake: sprites.at("shake") };
    gl.useProgram(sprites.p);
    gl.uniform1i(sprites.at("tex"), 2);
    gl.uniform4fv(sprites.at("uv"), art.uv);
    gl.uniform2fv(sprites.at("size"), art.size);

    gl.activeTexture(gl.TEXTURE2);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, art.atlas);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAX_LEVEL, 3);

    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    for (const [slot, n, offset] of [[0, 4, 0], [1, 3, 16]]) {
      gl.enableVertexAttribArray(slot);
      gl.vertexAttribPointer(slot, n, gl.FLOAT, false, FLOATS * 4, offset);
      gl.vertexAttribDivisor(slot, 1);
    }
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    textures = new Map();
  }
  setup();
  // Phones can drop the graphics context in the background. Rebuild it when it comes back.
  canvas.addEventListener("webglcontextlost", (e) => e.preventDefault());
  canvas.addEventListener("webglcontextrestored", setup);

  function drawPlace(i, alpha) {
    gl.bindTexture(gl.TEXTURE_2D, textures.get(i));
    gl.uniform1f(at.alpha, alpha);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }

  return {
    resize(w, h) {
      canvas.width = w;
      canvas.height = h;
    },
    draw(data, count, scene, sx, sy) {
      gl.viewport(0, 0, canvas.width, canvas.height);
      const [now, old, mix, scroll, next] = scene;
      keep(mix < 1 ? [now, old, next] : [now, next]);
      gl.useProgram(place.p);
      gl.activeTexture(gl.TEXTURE0);
      gl.uniform2f(at.view, canvas.width / 360, canvas.height);
      gl.uniform1f(at.scroll, scroll);
      if (mix < 1) drawPlace(old, 1);
      drawPlace(now, mix);
      gl.useProgram(sprites.p);
      gl.uniform2f(at.shake, sx, sy);
      gl.bufferData(gl.ARRAY_BUFFER, data, gl.STREAM_DRAW, 0, count * FLOATS);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count);
    },
  };
}
