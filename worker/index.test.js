// Runs the real site and Worker with a throwaway local database.
import { test, before, after } from "node:test";
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { newRun } from "./index.js";

const URL = "http://127.0.0.1:8798", WORKER = "http://127.0.0.1:8799", env = { RUN_SECRET: "test-secret" };
const cwd = import.meta.dirname, bin = join(cwd, "node_modules/.bin/wrangler");
const quiet = { ...process.env, WRANGLER_SEND_METRICS: "false", CI: "1" };
let dir;
const servers = [];

async function start(args, cwd, url) {
  servers.push(spawn(bin, args, { cwd, env: quiet, stdio: "ignore", detached: true }));
  for (let i = 0; i < 100; i++) {
    if (await fetch(url + "/api/top").then((r) => r.ok, () => false)) return;
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error(`wrangler ${args[0]} didn't start`);
}

before(async () => {
  dir = mkdtempSync(join(tmpdir(), "bullet-hawk-"));
  execFileSync(bin, ["d1", "migrations", "apply", "scores", "--local", "--persist-to", dir], { cwd, env: quiet });
  // One after the other, since the site has to find the Worker.
  await start(["dev", "--port", "8799", "--inspector-port", "9301", "--persist-to", dir, "--var", `RUN_SECRET:${env.RUN_SECRET}`], cwd, WORKER);
  await start(["pages", "dev", "--port", "8798", "--inspector-port", "9302", "--persist-to", dir], join(cwd, "../site"), URL);
});
after(() => {
  for (const s of servers) try { process.kill(-s.pid); } catch {} // One may have already stopped.
  rmSync(dir, { recursive: true, force: true });
});

let nextIP = 1;
function player() {
  const jar = new Map(), ip = `10.0.0.${nextIP++}`;
  return async (path, body, type = "application/json") => {
    const res = await fetch(URL + path, {
      method: body === undefined ? "GET" : "POST",
      headers: { "Content-Type": type, "CF-Connecting-IP": ip, Cookie: [...jar].map((c) => c.join("=")).join("; ") },
      body: body === undefined ? undefined : typeof body === "string" ? body : JSON.stringify(body),
    });
    for (const c of res.headers.getSetCookie()) {
      assert.match(c, /HttpOnly; Secure; SameSite=Lax/);
      jar.set(...c.split(";")[0].split("="));
    }
    return { status: res.status, headers: res.headers, ...(await res.json().catch(() => ({}))) };
  };
}
const run = (ago = 300e3) => newRun(env, Date.now() - ago);

test("scores, ranks and remembered names", async () => {
  for (const [i, name] of ["Ann", "Bob", "Cy", "Dee"].entries()) {
    assert.equal((await player()("/api/score", { token: await run(), ms: 10000 * (i + 1), name })).status, 200);
  }
  const gabe = player();
  await gabe("/api/score", { token: await run(), ms: 35000, name: " Gabe  J " });
  // The cookie remembers the name, and a worse score doesn't replace the best.
  const again = await gabe("/api/score", { token: await run(), ms: 5000 });
  assert.deepEqual([again.name, again.best, again.rank, again.newBest], ["Gabe J", 35000, 2, false]);
  assert.deepEqual(again.top, [{ name: "Dee", ms: 40000 }, { name: "Gabe J", ms: 35000 }, { name: "Cy", ms: 30000 }]);
  assert.equal((await gabe("/api/name", { name: "Zoë" })).top[1].name, "Zoë");
  assert.equal((await gabe("/api/top")).name, "Zoë");
  // A game the server started itself can be saved too.
  const { token } = await gabe("/api/run", {});
  assert.equal((await gabe("/api/score", { token, ms: 900 })).status, 200);
});

test("refuses bad scores", async () => {
  const c = player(), old = await run(60e3), fresh = await run(0);
  for (const [label, input] of Object.entries({
    "longer than the game": { token: fresh, ms: 60000, name: "x" },
    "forged token": { token: (old[0] === "A" ? "B" : "A") + old.slice(1), ms: 1000, name: "x" },
    "other secret": { token: await newRun({ RUN_SECRET: "other" }, Date.now() - 60e3), ms: 1000, name: "x" },
    "too old": { token: await run(7 * 3600e3), ms: 1000, name: "x" },
    "odd token": { token: { a: 1 }, ms: 1000, name: "x" },
    negative: { token: old, ms: -1, name: "x" },
    fraction: { token: old, ms: 1.5, name: "x" },
    "text score": { token: old, ms: "1000", name: "x" },
    "no name": { token: old, ms: 1000 },
    "markup in name": { token: old, ms: 1000, name: "<b>x" },
    "long name": { token: old, ms: 1000, name: "abcdefghijklm" },
    "huge body": { token: old, ms: 1000, name: "x", pad: "x".repeat(3000) },
    "not JSON": "{",
    null: "null",
  })) assert.equal((await c("/api/score", input)).status, 400, label);
  assert.equal((await c("/api/run", "{}", "text/plain")).status, 400);
  const good = { token: old, ms: 1000, name: "x" };
  assert.equal((await c("/api/score", good)).status, 200);
  assert.match((await c("/api/score", good)).error, /already saved/);
});

test("serves the game with safe headers, and nothing else", async () => {
  for (const [path, type] of [["/", "text/html"], ["/game.wasm", "application/wasm"], ["/render.js", "application/javascript"], ["/art/jungle.webp", "image/webp"]]) {
    const res = await fetch(URL + path);
    assert.equal(res.status, 200, path);
    assert.ok(res.headers.get("Content-Type").startsWith(type), path);
    assert.match(res.headers.get("Content-Security-Policy"), /default-src 'self'/, path);
  }
  for (const path of ["/api/nope", "/main.go", "/wrangler.jsonc"]) assert.equal((await fetch(URL + path)).status, 404, path);
});

test("old links lead to the new address", async () => {
  for (const path of ["/", "/art/jungle.webp?a=1", "//evil.example"]) {
    const res = await fetch(WORKER + path, { redirect: "manual" });
    assert.equal(res.status, 301);
    assert.equal(res.headers.get("Location"), "https://bullethawk.pages.dev" + path);
  }
});

test("limits how often one address can call", async () => {
  const c = player(), codes = [];
  for (let i = 0; i < 70; i++) codes.push((await c("/api/top")).status);
  assert.ok(codes.includes(429));
});
