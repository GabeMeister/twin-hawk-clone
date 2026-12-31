// Keeps the high scores. The game itself is at SITE, which passes score requests here.

const SITE = "https://bullethawk.pages.dev";

const MAX_NAME = 12;
const RUN_LIFETIME = 6 * 3600e3;
// Nobody survives this long, so a longer score is fake.
const MAX_SCORE = 20 * 60e3;
// The game starts before the server hears about it, so allow for a slow network.
const START_SLACK = 5e3;
const COOKIE_AGE = 400 * 24 * 3600;
const TOP = "SELECT name, best_ms AS ms FROM players ORDER BY best_ms DESC, best_at LIMIT 3";

/** An error whose text is safe to show the player. */
class ApiError extends Error {
  constructor(message, status = 400) {
    super(message);
    this.status = status;
  }
}

const hex = (bytes) => [...new Uint8Array(bytes)].map((b) => b.toString(16).padStart(2, "0")).join("");
const random = (n) => crypto.getRandomValues(new Uint8Array(n));

// ---------- Runs ----------

function signingKey(env) {
  // Without a secret, anyone could sign their own scores.
  if (!env.RUN_SECRET) throw new Error("RUN_SECRET isn't set");
  return crypto.subtle.importKey("raw", new TextEncoder().encode(env.RUN_SECRET), { name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"]);
}

/** Returns a signed note of when a game started. */
export async function newRun(env, now) {
  const run = new Uint8Array(24 + 32);
  run.set(random(16));
  new DataView(run.buffer).setBigUint64(16, BigInt(now));
  run.set(new Uint8Array(await crypto.subtle.sign("HMAC", await signingKey(env), run.slice(0, 24))), 24);
  return btoa(String.fromCharCode(...run)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

/** Makes sure a score isn't longer than the time since its game started. */
async function checkRun(env, token, ms, now) {
  let run = new Uint8Array();
  if (typeof token === "string" && /^[\w-]{75}$/.test(token)) {
    run = Uint8Array.from(atob(token.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
  }
  if (run.length !== 56 || !(await crypto.subtle.verify("HMAC", await signingKey(env), run.slice(24), run.slice(0, 24)))) {
    throw new ApiError("That game isn't valid");
  }
  const age = now - Number(new DataView(run.buffer).getBigUint64(16));
  if (age > RUN_LIFETIME) throw new ApiError("That game is too old to save");
  if (!Number.isInteger(ms) || ms <= 0 || ms > MAX_SCORE || ms > age + START_SLACK) throw new ApiError("That score isn't valid");
  return hex(run.slice(0, 16));
}

// ---------- Players ----------

function cleanName(raw) {
  const name = typeof raw === "string" ? raw.trim().replace(/\s+/g, " ") : "";
  if (!name) throw new ApiError("Enter a name");
  if ([...name].length > MAX_NAME) throw new ApiError("Names can be up to 12 characters");
  if (!/^[\p{L}\p{Nd} _\-.!]+$/u.test(name)) throw new ApiError("Use letters, numbers, spaces and _ - . !");
  return name;
}

function cookie(request, name) {
  for (const part of (request.headers.get("Cookie") || "").split(";")) {
    const [key, value] = part.trim().split("=");
    if (key !== name) continue;
    try { return decodeURIComponent(value || ""); } catch { return ""; }
  }
  return "";
}

const setCookie = (name, value) =>
  `${name}=${encodeURIComponent(value)}; Path=/; Max-Age=${COOKIE_AGE}; HttpOnly; Secure; SameSite=Lax`;

/** The name from the player's cookie, or "" if they need to enter one. */
function savedName(request) {
  try { return cleanName(cookie(request, "username")); } catch { return ""; }
}

const hashKey = async (key) => hex(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(key)));

// ---------- API ----------

async function readJSON(request) {
  if (!request.headers.get("Content-Type")?.startsWith("application/json")) throw new ApiError("Bad request");
  const parts = [];
  let size = 0;
  for await (const part of request.body ?? []) {
    if ((size += part.length) > 2048) throw new ApiError("Bad request");
    parts.push(part);
  }
  try {
    const body = JSON.parse(await new Blob(parts).text());
    if (body && typeof body === "object") return body;
  } catch {}
  throw new ApiError("Bad request");
}

const routes = {
  "GET /api/top": async (request, env) => ({ body: { top: (await env.DB.prepare(TOP).all()).results, name: savedName(request) } }),

  "POST /api/run": async (request, env) => {
    await readJSON(request);
    return { body: { token: await newRun(env, Date.now()) } };
  },

  "POST /api/score": async (request, env) => {
    const input = await readJSON(request);
    const name = cleanName(input.name || savedName(request));
    const { ms } = input, now = Date.now();
    const nonce = await checkRun(env, input.token, ms, now);
    let key = cookie(request, "player");
    if (key.length !== 32) key = hex(random(16));
    const hash = await hashKey(key);

    let results;
    try {
      // These all succeed or fail together.
      results = await env.DB.batch([
        env.DB.prepare("SELECT best_ms FROM players WHERE key_hash = ?").bind(hash),
        env.DB.prepare("DELETE FROM used_runs WHERE used_at < ?").bind(now - 2 * RUN_LIFETIME),
        env.DB.prepare("INSERT INTO used_runs VALUES (?, ?)").bind(nonce, now),
        env.DB.prepare(`
          INSERT INTO players (key_hash, name, best_ms, best_at, plays, first_played, last_played)
          VALUES (?1, ?2, ?3, ?4, 1, ?4, ?4)
          ON CONFLICT (key_hash) DO UPDATE SET
            name = ?2,
            best_at = CASE WHEN ?3 > best_ms THEN ?4 ELSE best_at END,
            best_ms = max(best_ms, ?3),
            plays = plays + 1,
            last_played = ?4`).bind(hash, name, ms, now),
        env.DB.prepare(`
          SELECT count(*) AS rank FROM players a, players b WHERE b.key_hash = ?
          AND (a.best_ms > b.best_ms OR (a.best_ms = b.best_ms AND a.best_at <= b.best_at))`).bind(hash),
        env.DB.prepare(TOP),
      ]);
    } catch (e) {
      if (/UNIQUE constraint failed: used_runs/.test(e.message)) throw new ApiError("That score is already saved");
      throw e;
    }
    const before = results[0].results[0]?.best_ms ?? 0;
    return {
      body: { name, best: Math.max(before, ms), newBest: ms > before, rank: results[4].results[0].rank, top: results[5].results },
      cookies: [setCookie("player", key), setCookie("username", name)],
    };
  },

  "POST /api/name": async (request, env) => {
    const name = cleanName((await readJSON(request)).name);
    const [, top] = await env.DB.batch([
      env.DB.prepare("UPDATE players SET name = ? WHERE key_hash = ?").bind(name, await hashKey(cookie(request, "player"))),
      env.DB.prepare(TOP),
    ]);
    return { body: { name, top: top.results }, cookies: [setCookie("username", name)] };
  },
};

export default {
  async fetch(request, env) {
    const headers = new Headers({
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
      "Referrer-Policy": "no-referrer",
      "Strict-Transport-Security": "max-age=31536000",
    });
    const { pathname, search } = new URL(request.url);
    // Old links to the game should still reach it.
    if (!pathname.startsWith("/api/")) {
      headers.set("Location", SITE + pathname + search);
      return new Response(null, { status: 301, headers });
    }
    const route = Object.hasOwn(routes, `${request.method} ${pathname}`) && routes[`${request.method} ${pathname}`];
    if (!route) return new Response("Not found", { status: 404, headers });
    try {
      const { success } = await env.LIMIT.limit({ key: request.headers.get("CF-Connecting-IP") || "local" });
      if (!success) throw new ApiError("Too many requests. Try again in a minute", 429);
      const { body, cookies = [] } = await route(request, env);
      for (const c of cookies) headers.append("Set-Cookie", c);
      return Response.json(body, { headers });
    } catch (e) {
      if (!(e instanceof ApiError)) console.error(pathname, e);
      const known = e instanceof ApiError;
      return Response.json({ error: known ? e.message : "Something went wrong" }, { status: known ? e.status : 500, headers });
    }
  },
};
