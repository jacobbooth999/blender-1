// Core game rules for Deep Cut: answer matching, rarity and the daily prompt set.
// Pure functions only, so they can be unit tested without a server or database.

export const SLOTS = 7;            // prompts per daily dive
export const LIMIT_MS = 25_000;    // time per prompt
export const GRACE_MS = 2_500;     // network allowance after the clock hits zero
export const MAX_GUESSES = 30;     // per prompt, to stop brute forcing

// Rarity levels. `min` is the lowest "1 in N" odds for the level.
export const TIERS = [
  { k: "hit",   name: "Blockbuster",   min: 0,      pts: 10,  tickets: 1, em: "⬜" },
  { k: "crowd", name: "Crowd pleaser", min: 10,     pts: 30,  tickets: 2, em: "🟦" },
  { k: "cult",  name: "Cult classic",  min: 100,    pts: 60,  tickets: 4, em: "🟩" },
  { k: "gold",  name: "Golden reel",   min: 1000,   pts: 85,  tickets: 6, em: "🟨" },
  { k: "holo",  name: "Only you",      min: 10000,  pts: 100, tickets: 8, em: "🟪" },
];
export const OUT = { k: "out", name: "Out of time", pts: 0, tickets: 0, em: "⬛" };

export function tierForOdds(odds) {
  let t = TIERS[0];
  for (const x of TIERS) if (odds >= x.min) t = x;
  return t;
}

// ---------- text matching ----------

export const norm = (s) =>
  String(s).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "")
    .replace(/&/g, "and").replace(/[^a-z0-9 ]/g, " ").replace(/^the /, "")
    .replace(/\s+/g, " ").trim();

const NUMW = { one: "1", two: "2", three: "3", four: "4", five: "5", six: "6", seven: "7", eight: "8", nine: "9", ten: "10",
  ii: "2", iii: "3", iv: "4", v: "5", vi: "6", vii: "7", viii: "8", ix: "9", x: "10", xi: "11", xii: "12", xiv: "14", xv: "15", xvi: "16" };

// Sound-alike spelling: numbers as digits, ph=f, ck=k, z=s, y=i, no doubled letters or spaces.
export const canon = (s) =>
  norm(s).split(" ").map((w) => NUMW[w] || w).join(" ")
    .replace(/ph/g, "f").replace(/ck/g, "k").replace(/z/g, "s").replace(/y/g, "i")
    .replace(/ /g, "").replace(/(.)\1+/g, "$1");

export function lev(a, b, cap) {
  if (Math.abs(a.length - b.length) > cap) return 99;
  const d = Array.from({ length: b.length + 1 }, (_, j) => j);
  for (let i = 1; i <= a.length; i++) {
    let prev = d[0]; d[0] = i;
    for (let j = 1; j <= b.length; j++) {
      const t = d[j];
      d[j] = Math.min(d[j] + 1, d[j - 1] + 1, prev + (a[i - 1] === b[j - 1] ? 0 : 1));
      prev = t;
    }
  }
  return d[b.length];
}

const keysOf = (ans) => [ans[0]].concat(ans[2] || []);

// Returns { idx, fixed } where idx is the answer index or -1, and fixed says autocorrect was used.
export function findAnswer(prompt, input) {
  const A = prompt.answers;
  const n = norm(input);
  if (!n) return { idx: -1 };
  const exact = A.findIndex((x) => keysOf(x).some((k) => norm(k) === n));
  if (exact >= 0) return { idx: exact };
  const c = canon(input);
  if (c.length < 3) return { idx: -1 };
  const sound = A.findIndex((x) => keysOf(x).some((k) => canon(k) === c));
  if (sound >= 0) return { idx: sound, fixed: true };
  // close spelling: allowed typos grow with length; ties go to the more common answer
  const tol = c.length < 5 ? 0 : c.length < 8 ? 1 : c.length < 12 ? 2 : 3;
  let best = -1, bd = 99;
  A.forEach((x, k) => {
    for (const key of keysOf(x)) {
      const dd = lev(c, canon(key), tol);
      if (dd < bd || (dd === bd && best >= 0 && x[1] > A[best][1])) { bd = dd; best = k; }
    }
  });
  if (bd <= tol) return { idx: best, fixed: true };
  // one distinctive word, the start of a long title, or a full title with extra words
  if (c.length >= 4) {
    const one = !n.includes(" ");
    const hits = new Set();
    A.forEach((x, k) => {
      for (const key of keysOf(x)) {
        const ck = canon(key), words = norm(key).split(" ").map(canon);
        const word = one && words.some((w) => w.length >= 4 && !/^[0-9]+$/.test(w) && (w === c || (c.length >= 7 && lev(c, w, 1) <= 1)));
        if (word || (c.length >= 5 && ck.startsWith(c)) || (key === x[0] && ck.length >= 5 && c.includes(ck))) hits.add(k);
      }
    });
    if (hits.size === 1) return { idx: [...hits][0], fixed: true };
  }
  return { idx: -1 };
}

// ---------- rarity ----------

// Researched estimates are worth this many players. While real players are few the
// estimate decides; as real picks pile up they take over, so an answer that lots of
// people choose becomes less rare.
export const PRIOR_WEIGHT = 500;

export function rarity(prompt, idx, realCounts, realTotal) {
  const seedTotal = prompt.answers.reduce((t, a) => t + a[1], 0);
  const seedShare = prompt.answers[idx][1] / seedTotal;
  const share = (PRIOR_WEIGHT * seedShare + (realCounts[idx] || 0)) / (PRIOR_WEIGHT + realTotal);
  const odds = Math.max(1, Math.round(1 / share));
  return { share, odds, tier: tierForOdds(odds) };
}

// ---------- daily set ----------

export const dayKey = (d = new Date()) => d.toISOString().slice(0, 10); // UTC day, resets at 00:00 UTC

function seeded(str) {
  let h = 2166136261;
  for (const ch of str) h = Math.imul(h ^ ch.charCodeAt(0), 16777619);
  return () => ((h = Math.imul(h ^ (h >>> 15), 2246822507) ^ Math.imul(h ^ (h >>> 13), 3266489909)) >>> 0) / 4294967296;
}

export function dailyPrompts(day, pool, n = SLOTS) {
  const rnd = seeded("deep-cut:" + day);
  const ids = pool.map((p) => p.id);
  for (let i = ids.length - 1; i > 0; i--) {
    const j = Math.floor(rnd() * (i + 1));
    [ids[i], ids[j]] = [ids[j], ids[i]];
  }
  return ids.slice(0, Math.min(n, ids.length));
}

export const money = (pts) => "$" + (pts / 10).toFixed(2);
