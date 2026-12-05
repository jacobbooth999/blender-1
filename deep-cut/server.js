// Deep Cut server: serves the site and the game API. No npm packages needed (Node 22.13+).
// Start with: npm start   (PORT and DB_PATH can be set in the environment)
import http from "node:http";
import { readFileSync, existsSync, mkdirSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { join, extname, dirname, normalize } from "node:path";
import { randomUUID } from "node:crypto";
import { DatabaseSync } from "node:sqlite";
import {
  SLOTS, LIMIT_MS, GRACE_MS, MAX_GUESSES, OUT, TIERS,
  findAnswer, rarity, dailyPrompts, dayKey,
} from "./lib/game.js";

const ROOT = dirname(new URL(import.meta.url).pathname);
const PUBLIC = join(ROOT, "public");
const PORT = Number(process.env.PORT) || 3000;
const DB_PATH = process.env.DB_PATH || join(ROOT, "data", "deepcut.sqlite");

// ---------- data ----------
const POOL = JSON.parse(readFileSync(join(ROOT, "data", "prompts.json"), "utf8"));
const BY_ID = Object.fromEntries(POOL.map((p) => [p.id, p]));

if (DB_PATH !== ":memory:") mkdirSync(dirname(DB_PATH), { recursive: true });
const db = new DatabaseSync(DB_PATH);
db.exec(`
  PRAGMA journal_mode = WAL;
  CREATE TABLE IF NOT EXISTS picks (
    prompt TEXT NOT NULL, answer INTEGER NOT NULL, player TEXT NOT NULL, day TEXT NOT NULL, at INTEGER NOT NULL,
    PRIMARY KEY (day, prompt, player));
  CREATE INDEX IF NOT EXISTS picks_prompt ON picks (prompt, answer);
  CREATE TABLE IF NOT EXISTS rounds (
    day TEXT NOT NULL, slot INTEGER NOT NULL, player TEXT NOT NULL, prompt TEXT NOT NULL,
    started INTEGER NOT NULL, guesses INTEGER NOT NULL DEFAULT 0, result TEXT,
    PRIMARY KEY (day, slot, player));
  CREATE TABLE IF NOT EXISTS scores (
    day TEXT NOT NULL, player TEXT NOT NULL, name TEXT, score INTEGER NOT NULL, rarest TEXT, rarest_odds INTEGER,
    PRIMARY KEY (day, player));
`);
const q = {
  counts: db.prepare("SELECT answer, COUNT(*) AS n FROM picks WHERE prompt = ? AND player <> ? GROUP BY answer"),
  addPick: db.prepare("INSERT OR IGNORE INTO picks (prompt, answer, player, day, at) VALUES (?, ?, ?, ?, ?)"),
  rounds: db.prepare("SELECT * FROM rounds WHERE day = ? AND player = ? ORDER BY slot"),
  round: db.prepare("SELECT * FROM rounds WHERE day = ? AND slot = ? AND player = ?"),
  startRound: db.prepare("INSERT INTO rounds (day, slot, player, prompt, started) VALUES (?, ?, ?, ?, ?)"),
  bumpGuess: db.prepare("UPDATE rounds SET guesses = guesses + 1 WHERE day = ? AND slot = ? AND player = ?"),
  finish: db.prepare("UPDATE rounds SET result = ? WHERE day = ? AND slot = ? AND player = ? AND result IS NULL"),
  saveScore: db.prepare(`INSERT INTO scores (day, player, score, rarest, rarest_odds) VALUES (?, ?, ?, ?, ?)
    ON CONFLICT (day, player) DO UPDATE SET score = excluded.score, rarest = excluded.rarest, rarest_odds = excluded.rarest_odds`),
  setName: db.prepare("UPDATE scores SET name = ? WHERE day = ? AND player = ?"),
  top: db.prepare("SELECT name, score, rarest FROM scores WHERE day = ? ORDER BY score DESC, rarest_odds DESC LIMIT 10"),
  myScore: db.prepare("SELECT name, score FROM scores WHERE day = ? AND player = ?"),
};

// ---------- game helpers ----------
const publicPrompt = (p) => ({ id: p.id, cat: p.cat, q: p.q });

function judge(prompt, text, player) {
  const m = findAnswer(prompt, text);
  if (m.idx < 0) return null;
  const real = {}; let total = 0;
  for (const r of q.counts.all(prompt.id, player)) { real[r.answer] = r.n; total += r.n; }
  const r = rarity(prompt, m.idx, real, total); // rarity among everyone except this player
  return {
    idx: m.idx, name: prompt.answers[m.idx][0], typed: String(text).slice(0, 80), fixed: !!m.fixed,
    odds: r.odds, pct: Math.round(r.share * 10000) / 100, tier: r.tier.k, tierName: r.tier.name, pts: r.tier.pts, tickets: r.tier.tickets,
  };
}

function shapeRound(row) {
  const p = BY_ID[row.prompt];
  const res = row.result ? JSON.parse(row.result) : null;
  return { slot: row.slot, prompt: publicPrompt(p), started: row.started, deadline: row.started + LIMIT_MS, result: res };
}

function saveDailyScore(day, player) {
  const rows = q.rounds.all(day, player);
  if (rows.length < SLOTS || rows.some((r) => !r.result)) return;
  let score = 0, rarest = null, rarestOdds = 0;
  for (const r of rows) {
    const res = JSON.parse(r.result);
    score += res.pts;
    if (!res.out && res.odds > rarestOdds) { rarestOdds = res.odds; rarest = res.name; }
  }
  q.saveScore.run(day, player, score, rarest, rarestOdds);
}

function finishRound(day, slot, player, prompt, text, auto) {
  const verdict = text ? judge(prompt, text, player) : null;
  let result;
  if (verdict) {
    result = { ...verdict, auto: !!auto };
    q.addPick.run(prompt.id, verdict.idx, player, day, Date.now());
  } else {
    result = { out: true, tier: OUT.k, tierName: OUT.name, pts: 0, tickets: 0, typed: text ? String(text).slice(0, 80) : "" };
  }
  delete result.idx;
  q.finish.run(JSON.stringify(result), day, slot, player);
  saveDailyScore(day, player);
  return result;
}

// Practice prompts are judged against the same data but never recorded.
const practice = new Map(); // token -> { id, started }
function prunePractice() {
  const cutoff = Date.now() - 10 * 60_000;
  for (const [k, v] of practice) if (v.started < cutoff) practice.delete(k);
}

// ---------- API ----------
async function api(req, res, url, player) {
  const day = dayKey();
  const body = req.method === "POST" ? await readJson(req) : {};
  const slotOk = (s) => Number.isInteger(s) && s >= 0 && s < SLOTS;
  const ids = dailyPrompts(day, POOL);

  if (url.pathname === "/api/today" && req.method === "GET") {
    const rounds = q.rounds.all(day, player).map(shapeRound);
    const me = q.myScore.get(day, player);
    const next = new Date(day + "T00:00:00Z"); next.setUTCDate(next.getUTCDate() + 1);
    return send(res, 200, { day, slots: ids.length, now: Date.now(), resetsAt: next.getTime(), limitMs: LIMIT_MS, rounds, name: me?.name || null, tiers: TIERS });
  }

  if (url.pathname === "/api/start" && req.method === "POST") {
    const slot = body.slot;
    if (!slotOk(slot)) return send(res, 400, { error: "Bad slot" });
    const existing = q.round.get(day, slot, player);
    if (existing) return send(res, 200, { now: Date.now(), round: shapeRound(existing) });
    const done = q.rounds.all(day, player);
    if (done.length !== slot || done.some((r) => !r.result)) return send(res, 409, { error: "Play the prompts in order" });
    q.startRound.run(day, slot, player, ids[slot], Date.now());
    return send(res, 200, { now: Date.now(), round: shapeRound(q.round.get(day, slot, player)) });
  }

  if ((url.pathname === "/api/guess" || url.pathname === "/api/timeout") && req.method === "POST") {
    const slot = body.slot, text = typeof body.text === "string" ? body.text.slice(0, 80) : "";
    if (!slotOk(slot)) return send(res, 400, { error: "Bad slot" });
    const row = q.round.get(day, slot, player);
    if (!row) return send(res, 409, { error: "Start the prompt first" });
    if (row.result) return send(res, 200, { ok: true, result: JSON.parse(row.result) });
    const prompt = BY_ID[row.prompt];
    const late = Date.now() > row.started + LIMIT_MS + GRACE_MS;
    if (url.pathname === "/api/timeout" || late) {
      if (Date.now() < row.started + LIMIT_MS - 1500) return send(res, 409, { error: "Time is not up yet" });
      return send(res, 200, { ok: true, result: finishRound(day, slot, player, prompt, late ? "" : text, true) });
    }
    if (row.guesses >= MAX_GUESSES) return send(res, 429, { error: "Too many guesses" });
    q.bumpGuess.run(day, slot, player);
    if (findAnswer(prompt, text).idx < 0) return send(res, 200, { ok: false });
    return send(res, 200, { ok: true, result: finishRound(day, slot, player, prompt, text, false) });
  }

  if (url.pathname === "/api/name" && req.method === "POST") {
    const name = String(body.name || "").replace(/[\u0000-\u001f<>]/g, "").trim().slice(0, 18);
    if (!name) return send(res, 400, { error: "Enter a name" });
    if (!q.myScore.get(day, player)) return send(res, 409, { error: "Finish today's dive first" });
    q.setName.run(name, day, player);
    return send(res, 200, { ok: true, name });
  }

  if (url.pathname === "/api/leaderboard" && req.method === "GET") {
    const y = new Date(day + "T00:00:00Z"); y.setUTCDate(y.getUTCDate() - 1);
    return send(res, 200, { today: q.top.all(day), yesterday: q.top.all(dayKey(y)) });
  }

  if (url.pathname === "/api/practice/start" && req.method === "POST") {
    prunePractice();
    const avoid = new Set(Array.isArray(body.avoid) ? body.avoid : []);
    const options = POOL.filter((p) => !avoid.has(p.id));
    const p = (options.length ? options : POOL)[Math.floor(Math.random() * (options.length || POOL.length))];
    const token = randomUUID();
    practice.set(token, { id: p.id, started: Date.now() });
    return send(res, 200, { token, now: Date.now(), prompt: publicPrompt(p), deadline: Date.now() + LIMIT_MS });
  }

  if (url.pathname === "/api/practice/guess" && req.method === "POST") {
    const t = practice.get(body.token);
    if (!t) return send(res, 410, { error: "Practice prompt expired" });
    const text = typeof body.text === "string" ? body.text.slice(0, 80) : "";
    const verdict = text ? judge(BY_ID[t.id], text, player) : null;
    if (!verdict && !body.final) return send(res, 200, { ok: false });
    practice.delete(body.token);
    const result = verdict ? { ...verdict, auto: !!body.final } : { out: true, tier: OUT.k, tierName: OUT.name, pts: 0, tickets: 0, typed: text };
    delete result.idx;
    return send(res, 200, { ok: true, result });
  }

  return send(res, 404, { error: "Not found" });
}

// ---------- http plumbing ----------
function send(res, status, obj) {
  const data = JSON.stringify(obj);
  res.writeHead(status, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" });
  res.end(data);
}

function readJson(req) {
  return new Promise((resolve) => {
    let raw = "";
    req.on("data", (c) => { raw += c; if (raw.length > 4096) req.destroy(); });
    req.on("end", () => { try { resolve(JSON.parse(raw || "{}")); } catch { resolve({}); } });
    req.on("error", () => resolve({}));
  });
}

function playerId(req, res) {
  const m = /(?:^|;\s*)dc_pid=([0-9a-f-]{36})/.exec(req.headers.cookie || "");
  if (m) return m[1];
  const id = randomUUID();
  const secure = req.headers["x-forwarded-proto"] === "https" ? "; Secure" : "";
  res.setHeader("set-cookie", `dc_pid=${id}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Lax${secure}`);
  return id;
}

const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon", ".json": "application/json" };

async function staticFile(res, pathname) {
  const rel = normalize(pathname === "/" ? "/index.html" : pathname).replace(/^(\.\.[/\\])+/, "");
  const file = join(PUBLIC, rel);
  if (!file.startsWith(PUBLIC) || !existsSync(file)) { res.writeHead(404); return res.end("Not found"); }
  const data = await readFile(file);
  res.writeHead(200, { "content-type": TYPES[extname(file)] || "application/octet-stream", "cache-control": "no-cache" });
  res.end(data);
}

export const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, "http://localhost");
    res.setHeader("x-content-type-options", "nosniff");
    if (url.pathname.startsWith("/api/")) return await api(req, res, url, playerId(req, res));
    if (req.method !== "GET" && req.method !== "HEAD") { res.writeHead(405); return res.end(); }
    return await staticFile(res, url.pathname);
  } catch (err) {
    console.error(err);
    if (!res.headersSent) send(res, 500, { error: "Server error" });
  }
});

if (process.argv[1] === new URL(import.meta.url).pathname) {
  server.listen(PORT, () => console.log(`Deep Cut running at http://localhost:${PORT}`));
}
