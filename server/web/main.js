import { createRenderer, placeName } from "./render.js";
import * as sound from "./sound.js";

const $ = (id) => document.getElementById(id);
const stage = $("stage");
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const seconds = (ms) => (ms / 1000).toFixed(1);

let game, view, screen, scene;
let playing = false, paused = false;
let last = 0, shownTenth = -1;
let me = "", run = null, result = null;

// ---------- Server ----------

async function api(path, body) {
  const res = await fetch(path, body && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Couldn't reach the server");
  return data;
}

function showScores(top) {
  $("top").textContent = top.length ? seconds(top[0].ms) : "–";
  for (const list of document.querySelectorAll(".scores")) {
    list.replaceChildren(...top.map((s, i) => {
      const li = document.createElement("li"), who = document.createElement("span");
      who.className = "who";
      who.textContent = s.name;
      li.append(`${i + 1}`, who, `${seconds(s.ms)}s`);
      return li;
    }));
  }
}

async function saveScore(name) {
  const mine = result;
  $("note").textContent = "Saving…";
  try {
    const token = await mine.run;
    if (!token) throw new Error("Couldn't reach the server, so this score can't be saved");
    const saved = await api("/api/score", { token, ms: mine.ms, name });
    me = saved.name;
    showScores(saved.top);
    if (result !== mine) return;
    $("nameform").hidden = true;
    $("rename").hidden = false;
    $("note").textContent = saved.rank <= 3 && saved.newBest ? `${me}, you're #${saved.rank}!`
      : saved.newBest ? `New personal best, ${me}!` : `${me}, your best is ${seconds(saved.best)}s`;
  } catch (e) {
    if (result === mine) $("note").textContent = e.message;
  }
}

// ---------- Game flow ----------

function startGame() {
  if (!game || playing) return;
  sound.unlock();
  sound.startSound();
  document.activeElement?.blur();
  // Don't wait for the server: the game starts right away.
  run = api("/api/run", {}).then((r) => r.token, () => null);
  result = null;
  shownTenth = -1;
  $("menu").hidden = $("over").hidden = true;
  $("mute").hidden = true; // it would cover bullets
  $("hud").hidden = false;
  game.start();
  playing = true;
  document.body.classList.add("flying");
  aimAtMouse();
  announce();
}

function gameOver() {
  playing = false;
  document.body.classList.remove("flying");
  drags.clear();
  result = { ms: game.survived_ms(), run };
  const mine = result;
  sound.boomSound();
  navigator.vibrate?.(120);
  $("time").textContent = $("final").textContent = seconds(result.ms);
  $("note").textContent = "";
  if (me) saveScore();
  // Let the explosion play out first. This also stops a stray tap from restarting.
  setTimeout(() => {
    if (result !== mine) return;
    $("over").hidden = $("mute").hidden = false;
    $("nameform").hidden = !!me;
    $("rename").hidden = !me;
    if (!me) $("name").focus({ preventScroll: true });
  }, 850);
}

function pause(on) {
  if (!playing || paused === on) return;
  paused = on;
  $("paused").hidden = !on;
  drags.clear();
  document.body.classList.toggle("flying", !on);
  game.hold();
  aimAtMouse();
}

const announce = () => pop($("banner"), `Wave ${game.wave()}`, placeName(game.place()));

function pop(b, title, detail) {
  const small = document.createElement("small");
  small.textContent = detail || "";
  b.replaceChildren(title, small);
  b.classList.remove("show");
  void b.offsetWidth; // restarts the animation
  b.classList.add("show");
}

function frame(now) {
  requestAnimationFrame(frame);
  const dt = paused ? 0 : (now - last) / 1000;
  last = now;
  const count = game.frame(dt);
  const events = game.take_events();
  if (events & 2) { announce(); $("wave").textContent = game.wave(); sound.waveSound(); }
  if (events & 1) gameOver();
  if (playing) {
    const tenth = Math.floor(game.survived_ms() / 100);
    if (tenth !== shownTenth) {
      if (shownTenth < 0) $("wave").textContent = "1";
      shownTenth = tenth;
      $("time").textContent = (tenth / 10).toFixed(1);
    }
  }
  const s = calm.matches ? 0 : scene[5] ** 2 * 9;
  view.draw(screen, count, scene, s * Math.sin(now * 0.09), s * Math.cos(now * 0.11));
}

// ---------- Controls ----------

// Where the mouse is, or null when the player is using touch.
let mouse = null;
function aimAtMouse() {
  if (!playing || paused || !mouse) return;
  const r = stage.getBoundingClientRect(), k = 360 / r.width;
  game.aim((mouse.x - r.left) * k, (mouse.y - r.top) * k);
}
function trackMouse(e) {
  mouse = e.pointerType === "touch" ? null : { x: e.clientX, y: e.clientY };
  aimAtMouse();
}

addEventListener("keydown", (e) => {
  if (e.target === $("name") || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.repeat) return;
  if (e.code === "Escape" || e.code === "KeyP") return pause(!paused);
  // Let a focused button handle its own Enter or Space.
  if ((e.code === "Enter" || e.code === "Space") && e.target.tagName !== "BUTTON") {
    e.preventDefault();
    if (paused) pause(false);
    else if (!$("menu").hidden || (!$("over").hidden && $("nameform").hidden)) startGame();
  }
});
document.addEventListener("visibilitychange", () => { if (document.hidden) pause(true); });

const drags = new Map();
addEventListener("pointerdown", (e) => {
  trackMouse(e);
  if (mouse || !playing || paused || e.target.closest("button") || drags.size) return;
  drags.set(e.pointerId, [e.clientX, e.clientY]);
  game.hold();
});
addEventListener("pointermove", (e) => {
  if (e.pointerType !== "touch") return trackMouse(e);
  const from = drags.get(e.pointerId);
  if (!from) return;
  const k = 1.15 * 360 / stage.clientWidth;
  game.drag((e.clientX - from[0]) * k, (e.clientY - from[1]) * k);
  from[0] = e.clientX;
  from[1] = e.clientY;
});
const lift = (e) => { if (drags.delete(e.pointerId)) game.hold(); };
addEventListener("pointerup", lift);
addEventListener("pointercancel", lift);
addEventListener("touchmove", (e) => e.preventDefault(), { passive: false });
addEventListener("contextmenu", (e) => { if (playing) e.preventDefault(); });

$("start").onclick = $("again").onclick = startGame;
$("resume").onclick = () => pause(false);
$("mute").setAttribute("aria-pressed", sound.isOn());
$("mute").onclick = (e) => { e.currentTarget.setAttribute("aria-pressed", sound.toggle()); e.currentTarget.blur(); };
$("rename").onclick = () => { $("rename").hidden = true; $("nameform").hidden = false; $("name").value = me; $("name").focus(); };
$("nameform").onsubmit = async (e) => {
  e.preventDefault();
  const name = $("name").value.trim();
  if (!name) return;
  if (!me) return saveScore(name);
  try {
    const saved = await api("/api/name", { name });
    me = saved.name;
    showScores(saved.top);
    $("nameform").hidden = true;
    $("rename").hidden = false;
    $("note").textContent = `You're now ${me}`;
  } catch (err) { $("note").textContent = err.message; }
};

// ---------- Startup ----------

function resize() {
  const touch = matchMedia("(pointer: coarse)").matches;
  const margin = touch ? 0 : 16;
  const scale = Math.min(innerWidth / 360, (innerHeight - margin) / 640);
  stage.style.width = `${360 * scale}px`;
  stage.style.height = `${640 * scale}px`;
  // Above 3x, extra pixels cost battery and nobody can see them.
  const px = scale * Math.min(devicePixelRatio || 1, 3);
  view.resize(Math.round(360 * px), Math.round(640 * px));
}

async function loadWasm() {
  const res = await fetch("/game.wasm");
  if (!res.ok) throw new Error("Couldn't load the game");
  return (await WebAssembly.instantiate(await res.arrayBuffer())).instance.exports;
}

api("/api/top").then((r) => { me = r.name; showScores(r.top); }, () => {});
try {
  game = await loadWasm();
  view = createRenderer($("screen"));
  if (!view) throw new Error("This browser doesn't support WebGL2");
  game.init(crypto.getRandomValues(new Uint32Array(1))[0]);
  screen = new Float32Array(game.memory.buffer, game.sprites());
  scene = new Float32Array(game.memory.buffer, game.scene(), 6);
  resize();
  addEventListener("resize", resize);
  $("start").disabled = false;
  last = performance.now();
  requestAnimationFrame(frame);
} catch (e) {
  console.error(e);
  $("start").textContent = "Can't start";
  document.querySelectorAll(".hint").forEach((h) => { h.textContent = e.message; });
}
