// Deep Cut client. The server decides prompts, validates answers, times rounds and
// scores rarity; this file draws the arcade cabinet and talks to /api.

const $ = (id) => document.getElementById(id);
const RM = matchMedia("(prefers-reduced-motion:reduce)");
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmt = (n) => Number(n).toLocaleString("en-US");
const money = (pts) => "$" + (pts / 10).toFixed(2);
const N = 7, MAX = 700;

const TIERS = [
  { k: "hit", name: "Blockbuster", pts: 10, n: 1, em: "⬜", odd: "More than 1 in 10" },
  { k: "crowd", name: "Crowd pleaser", pts: 30, n: 2, em: "🟦", odd: "1 in 10 to 100" },
  { k: "cult", name: "Cult classic", pts: 60, n: 4, em: "🟩", odd: "1 in 100 to 1,000" },
  { k: "gold", name: "Golden reel", pts: 85, n: 6, em: "🟨", odd: "1 in 1,000 to 10,000" },
  { k: "holo", name: "Only you", pts: 100, n: 8, em: "🟪", odd: "Rarer than 1 in 10,000" },
];
const TIER = Object.fromEntries(TIERS.map((t) => [t.k, t]));
const EMOJI = (r) => (r.out ? "⬛" : TIER[r.tier].em);
const STEP = [0, 0, 1, 2, 2, 3, 3, 4, 4];
const LAND = [[0, "Bargain matinee"], [100, "Standard seat"], [250, "3D screening"], [400, "IMAX"], [550, "VIP recliner"], [700, "Golden ticket"]];
const landAt = (pts) => { let l = LAND[0][1]; for (const x of LAND) if (pts >= x[0]) l = x[1]; return l; };

// ---------- state ----------
const G = {
  day: "", offset: 0, resetsAt: 0, limitMs: 25000, name: null,
  mode: "daily",           // "daily" or "practice"
  rounds: [],              // daily rounds from the server: {slot,prompt,deadline,result}
  practice: { list: [], ids: [] },
  cur: null,               // the prompt on screen: {slot, prompt, deadline, token?, result}
  view: "intro",           // intro | play | reveal | done
  tries: [], busy: false,
};
const now = () => Date.now() + G.offset;

async function api(path, body) {
  const res = await fetch(path, {
    method: body ? "POST" : "GET",
    headers: body ? { "content-type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
    credentials: "same-origin",
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(data.error || "Request failed"), { status: res.status });
  return data;
}

// ---------- stats (this browser only) ----------
const dkey = (d) => d.toISOString().slice(0, 10);
function loadStats() {
  try { const j = JSON.parse(localStorage.getItem("deepcut-stats") || "null"); if (j && typeof j.played === "number") return j; } catch {}
  return { played: 0, streak: 0, best: 0, bestScore: 0, lastDay: "" };
}
let ST = loadStats();
function recordDaily(sum) {
  if (ST.lastDay === G.day) return;
  const y = new Date(G.day + "T00:00:00Z"); y.setUTCDate(y.getUTCDate() - 1);
  ST.streak = ST.lastDay === dkey(y) ? ST.streak + 1 : 1;
  ST.played++; ST.best = Math.max(ST.best, ST.streak); ST.bestScore = Math.max(ST.bestScore, sum); ST.lastDay = G.day;
  try { localStorage.setItem("deepcut-stats", JSON.stringify(ST)); } catch {}
}

// ---------- sound ----------
let AC = null, muted = false, lastSec = 0;
try { muted = localStorage.getItem("deepcut-mute") === "1"; } catch {}
function audio() {
  if (muted) return null;
  try { if (!AC) AC = new (window.AudioContext || window.webkitAudioContext)(); if (AC.state === "suspended") AC.resume().catch(() => {}); } catch { return null; }
  return AC;
}
function tone(f, dur, o = {}) {
  const a = audio(); if (!a || a.state !== "running") return;
  const t = a.currentTime + (o.at || 0), os = a.createOscillator(), g = a.createGain();
  os.type = o.type || "square"; os.frequency.setValueAtTime(f, t);
  if (o.slide) os.frequency.exponentialRampToValueAtTime(Math.max(30, f + o.slide), t + dur);
  g.gain.setValueAtTime(o.vol || 0.06, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
  os.connect(g); g.connect(a.destination); os.start(t); os.stop(t + dur + 0.03);
}
function noise(dur, o = {}) {
  const a = audio(); if (!a || a.state !== "running") return;
  const t = a.currentTime + (o.at || 0), n = Math.floor(a.sampleRate * dur), buf = a.createBuffer(1, n, a.sampleRate), d = buf.getChannelData(0);
  for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / n);
  const src = a.createBufferSource(), g = a.createGain(), f = a.createBiquadFilter();
  f.type = "bandpass"; f.frequency.value = o.f || 1200; g.gain.value = o.vol || 0.08;
  src.buffer = buf; src.connect(f); f.connect(g); g.connect(a.destination); src.start(t);
}
const sfx = {
  tick(sec) { if (sec > 3) tone(520 + (8 - sec) * 70, 0.08, { vol: 0.05 }); else { tone(1046, 0.07, { vol: 0.07 }); tone(1046, 0.07, { vol: 0.07, at: 0.13 }); } },
  buzzer() { tone(150, 0.7, { type: "sawtooth", vol: 0.09, slide: -70 }); tone(155, 0.7, { type: "sawtooth", vol: 0.07, slide: -70 }); },
  lock() { tone(988, 0.08, { vol: 0.07 }); tone(1319, 0.3, { vol: 0.07, at: 0.08 }); [523, 659, 784, 1046].forEach((f, i) => tone(f, 0.12, { type: "triangle", vol: 0.08, at: 0.3 + i * 0.07 })); },
  bonk() { tone(220, 0.18, { vol: 0.07, slide: -90 }); noise(0.08, { f: 300, vol: 0.05 }); },
  roll() { tone(1700 + Math.random() * 500, 0.025, { vol: 0.025 }); },
  print(i) { noise(0.07, { f: 2500, vol: 0.05 }); tone(320 + i * 40, 0.05, { vol: 0.03, at: 0.02 }); },
  reveal(k) {
    const runs = { hit: [523, 659], crowd: [523, 659, 784], cult: [523, 659, 784, 1046], gold: [523, 659, 784, 1046, 1319], holo: [523, 659, 784, 1046, 1319, 1568, 2093] }[k] || [392, 330];
    runs.forEach((f, i) => tone(f, 0.16, { type: "triangle", vol: 0.08, at: i * 0.08 }));
    if (k === "gold" || k === "holo") runs.forEach((f, i) => tone(f * 2, 0.1, { vol: 0.03, at: i * 0.08 + 0.04 }));
  },
};
function setMute(v) {
  muted = v; try { localStorage.setItem("deepcut-mute", v ? "1" : "0"); } catch {}
  $("snd").textContent = v ? "Sound off" : "Sound on"; $("snd").setAttribute("aria-pressed", String(!v));
  if (!v) { audio(); tone(880, 0.08, { vol: 0.05 }); }
}
document.addEventListener("pointerdown", () => audio(), { passive: true });
document.addEventListener("keydown", () => audio());

// ---------- rendering ----------
function list() { return G.mode === "daily" ? G.rounds : G.practice.list; }
function shownSum() { return list().reduce((t, r) => t + (r && r.result && (G.view === "done" || r !== G.cur) ? r.result.pts : 0), 0); }
function slotLabel(i) { return "Round " + (i + 1); }

function setView(v) {
  G.view = v;
  $("cab").dataset.view = v === "intro" ? "intro" : "play";
  $("res").classList.toggle("on", v === "done");
}

function renderTop() {
  const cur = G.cur;
  const md = G.mode === "daily" ? "Daily dive · " + new Date(G.day + "T12:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" }) : "Practice dive";
  $("pmode").textContent = md;
  $("pinfo").innerHTML = cur ? "Prompt <b>" + (cur.slot + 1) + "</b> of " + N + " · <span class=\"cat\">" + esc(cur.prompt.cat) + "</span>" : "7 prompts · 25 seconds each";
  if (cur) $("prompt").textContent = cur.prompt.q;
}

function renderSide() {
  const L = list(), sum = shownSum(), pct = (sum / MAX * 100).toFixed(2) + "%";
  $("stubs").innerHTML = Array.from({ length: N }, (_, k) => {
    const r = L[k], isCur = G.cur && G.cur.slot === k && G.view !== "done" && G.view !== "intro";
    const res = r && r.result && !isCur ? r.result : null;
    let cls = "todo", ans = "Locked", sub = "Not played yet", sc = "–";
    if (isCur) { cls = G.view === "play" ? "now" : ""; ans = r.prompt.q.replace(/^Name an? /, ""); sub = G.view === "play" ? "Your turn" : "Checking…"; sc = "?"; }
    else if (res) { cls = res.out ? "miss" : res.tier === "gold" || res.tier === "holo" ? res.tier : ""; ans = res.out ? "No answer" : res.name; sub = res.tierName; sc = res.pts; }
    return '<div class="stub ' + cls + '"><span class="n">' + (k + 1) + '</span><span class="q"><b>' + esc(ans) + "</b>" + esc(sub) + '</span><span class="s">' + sc + "</span></div>";
  }).join("");
  $("tot").textContent = sum + " / " + MAX;
  $("depth").textContent = money(sum);
  $("land").textContent = landAt(sum);
  $("fill").style.height = pct; $("diver").style.bottom = pct;
  [...$("marks").children].forEach((m, k) => m.classList.toggle("on", sum >= LAND[k][0]));
  $("stats").innerHTML = "<div><b>" + ST.streak + "</b>Day streak</div><div><b>" + ST.played + "</b>Dives</div><div><b>" + ST.best + "</b>Best streak</div><div><b>" + ST.bestScore + "</b>Best score</div>";
  hudTo(sum);
}

let hudV = 0, hudRaf = 0;
function hudTo(v) {
  const show = (x) => { $("hudtot").textContent = String(x).padStart(3, "0"); $("huddep").textContent = money(x); };
  cancelAnimationFrame(hudRaf);
  if (v <= hudV || RM.matches) { hudV = v; show(v); return; }
  const from = hudV, t0 = performance.now(), d = 900; hudV = v;
  $("hudtot").parentNode.classList.add("up");
  const f = (t) => { const k = Math.min(1, (t - t0) / d); show(Math.round(from + (v - from) * k)); if (k < 1) hudRaf = requestAnimationFrame(f); else $("hudtot").parentNode.classList.remove("up"); };
  hudRaf = requestAnimationFrame(f);
}

function hint(text, err) { const h = $("hint"); h.textContent = text; h.className = "hint" + (err ? " err" : ""); }
function showTries() {
  $("tries").hidden = !G.tries.length || G.view !== "play";
  $("tries").innerHTML = "Didn't register: " + G.tries.map((x) => "<s>" + esc(x) + "</s>").join(" ");
}

function intro() {
  setView("intro"); G.cur = null; renderTop(); renderSide();
  const L = G.rounds, done = L.filter((r) => r.result).length, b = $("startBtn");
  b.disabled = false;
  if (G.mode === "daily" && done >= N) {
    const sum = L.reduce((t, r) => t + r.result.pts, 0);
    $("introH").textContent = "Today's dive is done";
    $("introP").innerHTML = 'You scored <b class="score-line">' + sum + " / " + MAX + "</b>, a " + esc(landAt(sum).toLowerCase()) + " ticket. New prompts at midnight UTC. Until then, practice dives don't affect your score.";
    $("introActs").innerHTML = '<button class="btn" id="seesum" type="button">See my dive</button><button class="btn ghost" id="practice2" type="button">Practice dive</button>';
  } else if (G.mode === "daily" && done > 0) {
    $("introH").textContent = "Prompt " + (done + 1) + " of " + N + " is ready";
    $("introP").textContent = "The clock starts when you press go. You have 25 seconds.";
    $("introActs").innerHTML = '<button class="btn" id="startBtn" type="button">Start prompt ' + (done + 1) + "</button>";
  } else {
    $("introH").textContent = "Seven prompts. 25 seconds each.";
    $("introP").textContent = "Name something from movies, TV or games that fits the prompt, but that almost nobody else would think of. The rarer your answer, the more you score. If an answer doesn't register, keep guessing until time runs out.";
    $("introActs").innerHTML = '<button class="btn" id="startBtn" type="button">Start today\'s dive</button>';
  }
  setScreen("Ready", "Insert answer to play");
}

// ---------- the round ----------
async function startNext() {
  if (G.busy) return; G.busy = true;
  try {
    const slot = G.mode === "daily" ? G.rounds.filter((r) => r.result).length : G.practice.list.length;
    if (slot >= N) { G.busy = false; return G.mode === "daily" ? intro() : openSum(); }
    let round;
    if (G.mode === "daily") {
      const d = await api("/api/start", { slot });
      G.offset = d.now - Date.now();
      round = d.round; G.rounds[slot] = round;
    } else {
      const d = await api("/api/practice/start", { avoid: G.practice.ids });
      G.offset = d.now - Date.now();
      round = { slot, prompt: d.prompt, deadline: d.deadline, token: d.token, result: null };
      G.practice.list[slot] = round; G.practice.ids.push(d.prompt.id);
    }
    beginRound(round);
  } catch (e) {
    hint(e.status ? e.message : "Can't reach the server. Check your connection and try again.", true);
    if (G.view === "intro") { $("introP").textContent = "Can't reach the server. Check your connection and try again."; }
  }
  G.busy = false;
}

function beginRound(round) {
  G.cur = round; G.tries = [];
  $("ans").value = ""; $("ans").disabled = $("go").disabled = false;
  $("pre").hidden = true; setScreen("Ready", "Waiting for your answer");
  setView("play"); renderTop(); renderSide();
  hint("25 seconds. Find an answer that's correct but that almost nobody else gave.");
  showTries(); startClock();
  $("play").scrollIntoView({ behavior: RM.matches ? "auto" : "smooth", block: "start" });
  $("ans").focus({ preventScroll: true });
}

let clockT = 0;
function startClock() { $("clock").hidden = false; clearInterval(clockT); lastSec = 0; clockT = setInterval(tickClock, 100); tickClock(); }
function stopClock() { clearInterval(clockT); clockT = 0; $("clock").hidden = true; $("cab").classList.remove("hurry"); }
function tickClock() {
  if (G.view !== "play" || !G.cur) return stopClock();
  const ms = Math.max(0, G.cur.deadline - now()), sec = Math.ceil(ms / 1000);
  $("secs").innerHTML = sec + "<small>s</small>";
  $("fuse").style.transform = "scaleX(" + (ms / G.limitMs).toFixed(4) + ")";
  $("clock").classList.toggle("low", sec <= 8);
  $("cab").classList.toggle("hurry", sec <= 8 && ms > 0);
  if (sec !== lastSec) {
    lastSec = sec;
    if (sec <= 8 && sec > 0) { sfx.tick(sec); if (!RM.matches) $("secs").animate([{ transform: "scale(1.6)" }, { transform: "scale(1)" }], { duration: 300, easing: "steps(4)" }); }
  }
  if (ms <= 0) { stopClock(); sfx.buzzer(); timeUp(); }
}

async function submit(text) {
  if (G.view !== "play" || G.busy) return;
  G.busy = true; $("go").disabled = true;
  try {
    const d = G.mode === "daily"
      ? await api("/api/guess", { slot: G.cur.slot, text })
      : await api("/api/practice/guess", { token: G.cur.token, text });
    if (!d.ok) miss(text);
    else { lockFx(); reveal(d.result); }
  } catch (e) {
    hint(e.status === 429 ? "That's the guess limit for this prompt." : e.status ? e.message : "Can't reach the server. Try again.", true);
  }
  G.busy = false; if (G.view === "play") $("go").disabled = false;
}

async function timeUp() {
  const text = $("ans").value.trim();
  $("ans").disabled = $("go").disabled = true;
  try {
    const d = G.mode === "daily"
      ? await api("/api/timeout", { slot: G.cur.slot, text })
      : await api("/api/practice/guess", { token: G.cur.token, text, final: true });
    reveal(d.result);
  } catch {
    // The server settles a late round on the next request, so retry once.
    setTimeout(async () => { try { const d = await api("/api/timeout", { slot: G.cur.slot, text }); reveal(d.result); } catch { hint("Can't reach the server. Reload the page to continue.", true); } }, 1500);
  }
}

function miss(v) {
  G.tries.push(v);
  hint("“" + v + "” didn't register. Keep going, the clock is still running.", true);
  showTries(); sfx.bonk();
  const a = $("ans"); a.select();
  if (!RM.matches) a.animate([{ transform: "translateX(0)" }, { transform: "translateX(-10px)" }, { transform: "translateX(10px)" }, { transform: "translateX(-6px)" }, { transform: "translateX(0)" }], { duration: 320, easing: "steps(5)" });
  $("scr").innerHTML = "Try again<small>" + G.tries.length + " miss" + (G.tries.length > 1 ? "es" : "") + " so far</small>";
}

function reveal(result) {
  stopClock();
  const cur = G.cur; cur.result = result;
  setView("reveal"); renderSide();
  $("ans").disabled = $("go").disabled = true; showTries();
  const finish = () => {
    setView("done"); renderResult(cur, true); renderSide();
    if (!result.out) sfx.reveal(result.tier);
    document.querySelector("#res .verdict").scrollIntoView({ behavior: RM.matches ? "auto" : "smooth", block: "nearest" });
    if (cur.slot === N - 1) setTimeout(openSum, result.out ? 1200 : 3200);
    if (G.mode === "daily") loadLeaderboard();
  };
  if (result.out) { hint("Out of time. That prompt scores 0.", true); setScreen("Out of time", "No tickets printed"); setTimeout(finish, RM.matches ? 0 : 700); return; }
  hint(result.auto ? "Time's up, so we locked in what you'd typed." : "Locked in. Checking…");
  preAnim(() => { finish(); printTickets(result.name, result.tier, result.pts, { quick: true, label: slotLabel(cur.slot), odds: "1 in " + fmt(result.odds) }); });
}

function countUp(n) {
  const el = $("odds");
  if (RM.matches) { el.textContent = "1 in " + fmt(n); return; }
  const t0 = performance.now(), d = 1200;
  const f = (t) => { const k = Math.min(1, (t - t0) / d), e = 1 - (1 - k) ** 3; el.textContent = "1 in " + fmt(Math.max(1, Math.round(1 + (n - 1) * e))); if (k < 1) requestAnimationFrame(f); };
  requestAnimationFrame(f);
}

function renderResult(cur, animate) {
  const r = cur.result;
  $("tier").textContent = r.tierName;
  if (r.out) {
    $("odds").textContent = "Time's up";
    $("vtext").innerHTML = (G.tries.length ? "None of your " + G.tries.length + " guess" + (G.tries.length > 1 ? "es" : "") + " registered before the clock hit zero. " : "The clock hit zero before you locked anything in. ") + "<b>0 points, no tickets.</b>";
  } else {
    if (animate) countUp(r.odds); else $("odds").textContent = "1 in " + fmt(r.odds);
    const pct = r.pct >= 10 ? Math.round(r.pct) + "%" : r.pct >= 0.1 ? r.pct.toFixed(1) + "%" : "under 0.1%";
    $("vtext").innerHTML = "<b>" + esc(r.name) + "</b> was given by " + pct + " of players." + (r.fixed ? ' <span class="note">Autocorrected from “' + esc(r.typed) + "”.</span>" : "");
  }
  $("pts").innerHTML = "+" + r.pts + "<small>points · +" + money(r.pts) + "</small>";
  hint(r.out ? "Out of time. That prompt scores 0." : "Round complete. Your points have been added to your score.");
  $("acts").innerHTML = cur.slot === N - 1 ? '<button class="btn" id="seesum" type="button">See my dive</button>' : '<button class="btn" id="next" type="button">Next prompt</button>';
}

// ---------- ticket machine ----------
let runId = 0, preT = [];
function setScreen(a, b) { runId++; $("tray").innerHTML = ""; $("mach").classList.remove("busy"); $("scr").innerHTML = esc(a) + "<small>" + esc(b) + "</small>"; }
function ticketEl(name, label, k, pts) {
  const d = document.createElement("div");
  d.className = "tk" + (k === "gold" ? " gold" : k === "holo" ? " holo" : "");
  d.innerHTML = '<span class="side">' + esc(label) + '</span><span class="body"><b>+' + pts + " pts</b><span>" + money(pts) + " · " + esc(name) + "</span></span>";
  return d;
}
function printTickets(name, tierKey, pts, o = {}) {
  const id = ++runId, t = TIER[tierKey], tray = $("tray"), mach = $("mach"), scr = $("scr");
  tray.innerHTML = "";
  const W = tray.clientWidth, span = Math.max(0, W / 2 - 100), els = [], still = o.instant || RM.matches;
  let seed = (name.length * 7919 + pts) % 2147483647 || 1; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const place = (i) => {
    const lv = TIERS[STEP[i + 1]], el = ticketEl(name, o.label || "", lv.k, pts); tray.appendChild(el); els.push(el);
    if (!still) sfx.print(i);
    if (lv.k === "gold" || lv.k === "holo") els.forEach((e) => { if (!e.classList.contains(lv.k)) { e.classList.remove("gold", "holo"); e.classList.add(lv.k); if (!still) e.animate([{ filter: "brightness(1.9)" }, { filter: "none" }], { duration: 600 }); } });
    const dx = (rnd() * 2 - 1) * span * (t.n > 1 ? 1 : 0), py = 130 - i * 4, r = (rnd() * 2 - 1) * (t.n > 1 ? 14 : 4);
    const end = "translate(" + dx.toFixed(0) + "px," + py + "px) rotate(" + r.toFixed(1) + "deg)";
    if (still) el.style.transform = end;
    else el.animate([{ transform: "translate(0,-40px)" }, { transform: "translate(0,34px)", offset: 0.45 }, { transform: "translate(0,40px)", offset: 0.62 }, { transform: end }], { duration: 1000, easing: "cubic-bezier(.3,.7,.4,1)", fill: "both" });
    return lv;
  };
  const final = () => { mach.classList.remove("busy"); scr.innerHTML = esc(t.name) + "<small>" + esc(o.odds || "") + " · " + esc(name) + "</small>"; };
  if (o.instant) { for (let i = 0; i < t.n; i++) place(i); final(); return; }
  mach.classList.add("busy");
  scr.innerHTML = "Printing<small>Here they come…</small>";
  let at = RM.matches ? 300 : 250;
  for (let i = 0; i < t.n; i++) {
    const k = i;
    setTimeout(() => { if (id !== runId) return; const lv = place(k); scr.innerHTML = esc(lv.name) + "<small>Ticket " + (k + 1) + " of " + t.n + "</small>"; }, at);
    at += RM.matches ? 150 : 420 + i * 70;
  }
  at += RM.matches ? 0 : 600;
  setTimeout(() => { if (id !== runId) return; final(); if (t.k === "holo" && !RM.matches) burst(name, o.label || "", t, pts); }, at);
}
function burst(name, label, t, pts) {
  const sky = document.createElement("div"); sky.className = "sky"; document.body.appendChild(sky);
  const m = $("mach").getBoundingClientRect(), x0 = m.left + m.width / 2 - 92, y0 = m.bottom - 40, VW = innerWidth, VH = innerHeight;
  let longest = 0;
  for (let i = 0; i < 40; i++) {
    const el = ticketEl(name, label, t.k, pts); sky.appendChild(el);
    const a = -Math.PI / 2 + (Math.random() * 2 - 1) * 1.25, v = 0.45 + Math.random() * 0.55;
    const px = x0 + Math.cos(a) * VW * 0.7 * v, py = y0 + Math.sin(a) * VH * 0.85 * v;
    const fx = px + (Math.random() * 2 - 1) * 160, spin = (Math.random() < 0.5 ? -1 : 1) * (360 + Math.random() * 900);
    const dur = 2400 + Math.random() * 1400, delay = i * 45; longest = Math.max(longest, dur + delay);
    el.animate([
      { transform: "translate(" + x0 + "px," + y0 + "px) rotate(0) scale(.6)" },
      { transform: "translate(" + px.toFixed(0) + "px," + py.toFixed(0) + "px) rotate(" + (spin * 0.45).toFixed(0) + "deg) rotateX(180deg) scale(1)", offset: 0.35 },
      { transform: "translate(" + fx.toFixed(0) + "px," + (VH + 120) + "px) rotate(" + spin.toFixed(0) + "deg) rotateX(720deg) scale(1)" },
    ], { duration: dur, delay, easing: "cubic-bezier(.2,.6,.4,1)", fill: "both" });
  }
  setTimeout(() => sky.remove(), longest + 100);
}
function preAnim(done) {
  const pre = $("pre"), roll = $("roll"), load = $("load");
  preT.forEach(clearTimeout); preT = [];
  runId++; $("tray").innerHTML = ""; $("mach").classList.add("busy"); $("scr").innerHTML = "Locked in<small>Checking your answer…</small>";
  load.innerHTML = "<i></i>".repeat(12);
  const segs = [...load.children];
  pre.hidden = false; pre.className = "pre go";
  if (RM.matches) { segs.forEach((x) => x.classList.add("on")); preT.push(setTimeout(() => { pre.hidden = true; done(); }, 700)); return; }
  const D = 1100, t0 = performance.now();
  const iv = setInterval(() => {
    const k = Math.min(1, (performance.now() - t0) / D);
    roll.textContent = "1 in " + String(Math.floor(Math.random() * 9000 + 1000));
    if (Math.random() < 0.5) sfx.roll();
    segs.forEach((x, j) => x.classList.toggle("on", j < Math.round(k * 12)));
  }, 60);
  preT.push(setTimeout(() => { clearInterval(iv); roll.textContent = "1 in ????"; pre.className = "pre flash"; }, D));
  preT.push(setTimeout(() => { pre.hidden = true; pre.className = "pre"; done(); }, D + 400));
}
function burstAt(el) {
  if (RM.matches) return;
  const r = el.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
  const sky = document.createElement("div"); sky.className = "sky"; document.body.appendChild(sky);
  const cols = ["var(--bulb)", "var(--teal)", "var(--mag)", "#fff"];
  for (let i = 0; i < 22; i++) {
    const d = document.createElement("i"); d.className = "px"; d.style.background = cols[i % 4]; sky.appendChild(d);
    const a = i / 22 * Math.PI * 2, dist = 70 + Math.random() * 90;
    d.animate([{ transform: "translate(" + cx + "px," + cy + "px) scale(1)", opacity: 1 }, { transform: "translate(" + (cx + Math.cos(a) * dist).toFixed(0) + "px," + (cy + Math.sin(a) * dist).toFixed(0) + "px) scale(.4)", opacity: 0 }], { duration: 650, easing: "steps(8)", fill: "forwards" });
  }
  setTimeout(() => sky.remove(), 800);
}
function lockFx() {
  sfx.lock();
  const m = $("cab"); m.classList.remove("locked", "hurry"); void m.offsetWidth; m.classList.add("locked");
  setTimeout(() => m.classList.remove("locked"), 1500);
  burstAt($("go"));
  const g = $("go"); g.textContent = "Locked!"; setTimeout(() => { g.textContent = "Lock it in"; }, 1500);
}

// ---------- summary ----------
function shareText() {
  const L = list(), sum = L.reduce((t, r) => t + (r && r.result ? r.result.pts : 0), 0);
  const head = G.mode === "daily" ? "Deep Cut daily dive · " + G.day : "Deep Cut practice dive";
  return head + "\n" + L.map((r) => (r && r.result ? EMOJI(r.result) : "⬛")).join("") + "\n" + sum + "/" + MAX + " · " + money(sum) + " " + landAt(sum).toLowerCase() + "\n" + location.origin;
}
let nextT = 0;
function tickNext() {
  const s = Math.max(0, Math.floor((G.resetsAt - now()) / 1000)), hh = Math.floor(s / 3600), mm = Math.floor(s % 3600 / 60), ss = s % 60;
  $("snext").textContent = hh + ":" + String(mm).padStart(2, "0") + ":" + String(ss).padStart(2, "0");
}
function openSum() {
  const L = list();
  if (L.filter((r) => r && r.result).length < N) return;
  const sum = L.reduce((t, r) => t + r.result.pts, 0);
  if (G.mode === "daily") recordDaily(sum);
  $("sumh").textContent = G.mode === "daily" ? "Daily dive complete" : "Practice dive complete";
  $("sdepth").textContent = money(sum);
  $("sland").textContent = "You earned a " + landAt(sum).toLowerCase() + " ticket";
  $("sscore").textContent = sum + " of " + MAX + " points";
  $("sgrid").innerHTML = L.map((r, k) => { const x = r.result, cls = x.out ? "out" : x.tier; return '<div class="cell c-' + cls + '"><b>' + (k + 1) + "</b><span>" + esc(x.tierName) + "</span><i>" + x.pts + "</i></div>"; }).join("");
  $("sshare").textContent = shareText();
  $("sstreak").textContent = G.mode === "daily" ? ST.streak + " day streak" : "Practice dives don't count toward your streak";
  $("nameform").hidden = G.mode !== "daily";
  if (G.name) { $("nick").value = G.name; $("namemsg").textContent = "On the leaderboard as " + G.name + "."; }
  renderSide();
  $("sum").hidden = false; $("share").focus();
  tickNext(); clearInterval(nextT); nextT = setInterval(tickNext, 1000);
}
function closeSum() { $("sum").hidden = true; clearInterval(nextT); }

function startPractice() {
  closeSum(); preT.forEach(clearTimeout);
  G.mode = "practice"; G.practice = { list: [], ids: [] };
  hudV = 0; startNext();
}

// ---------- leaderboard ----------
async function loadLeaderboard() {
  try {
    const d = await api("/api/leaderboard");
    const rows = (L) => L.length ? L.map((r, k) => "<tr><td class=\"r\">" + (k + 1) + "</td><td>" + esc(r.name || "Anonymous player") + "</td><td>" + esc(r.rarest || "–") + "</td><td class=\"r dp\">" + money(r.score) + "</td><td class=\"r\">" + r.score + "</td></tr>").join("") : null;
    $("lbToday").innerHTML = rows(d.today) || '<tr><td class="empty" colspan="5">No finished dives yet today. Be the first.</td></tr>';
    $("lbYesterday").innerHTML = rows(d.yesterday) || '<tr><td class="empty" colspan="5">Nobody finished a dive yesterday.</td></tr>';
  } catch {
    $("lbToday").innerHTML = '<tr><td class="empty" colspan="5">Leaderboard unavailable right now.</td></tr>';
  }
}

// ---------- events ----------
$("f").addEventListener("submit", (e) => {
  e.preventDefault();
  const v = $("ans").value.trim();
  if (!v) return hint("Type an answer first.", true);
  submit(v);
});
$("nameform").addEventListener("submit", async (e) => {
  e.preventDefault();
  const name = $("nick").value.trim();
  if (!name) { $("namemsg").textContent = "Enter a name first."; return; }
  try { const d = await api("/api/name", { name }); G.name = d.name; $("namemsg").textContent = "Saved. You're on the leaderboard as " + d.name + "."; loadLeaderboard(); }
  catch (err) { $("namemsg").textContent = err.message || "Couldn't save your name."; }
});
$("snd").addEventListener("click", () => setMute(!muted));
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("sum").hidden) closeSum(); });
document.addEventListener("click", (e) => {
  if (e.target.id === "sum") return closeSum();
  const t = e.target.closest("button"); if (!t) return;
  if (t.id === "startBtn" || t.id === "next") startNext();
  if (t.id === "seesum") openSum();
  if (t.id === "closeSum") { closeSum(); if (G.mode === "practice" || G.rounds.filter((r) => r.result).length >= N) { G.mode = "daily"; hudV = 0; intro(); } }
  if (t.id === "practice" || t.id === "practice2") startPractice();
  if (t.id === "share") navigator.clipboard?.writeText(shareText()).then(() => { t.textContent = "Copied"; }, () => { t.textContent = "Copy blocked"; });
});

// ---------- boot ----------
$("snd").textContent = muted ? "Sound off" : "Sound on"; $("snd").setAttribute("aria-pressed", String(!muted));
$("marks").innerHTML = LAND.map((x) => '<span style="top:' + (100 - x[0] / MAX * 100) + '%">' + esc(x[1]) + " <em>" + money(x[0]) + "</em></span>").join("");
$("tiers").innerHTML = TIERS.map((t) => '<div class="tier"><b>' + t.name + '</b><span class="odd">' + t.odd + '</span><span class="tp">' + t.pts + ' pts</span><div class="mini ' + (t.k === "gold" ? "g" : t.k === "holo" ? "h" : "") + '">' + "<i></i>".repeat(t.n) + (t.k === "holo" ? ' <span class="fly">+ they fly</span>' : "") + "</div></div>").join("") + '<div class="tier miss"><b>Out of time</b><span class="odd">No valid answer before the buzzer</span><span class="tp">0 pts</span></div>';

async function boot() {
  try {
    const d = await api("/api/today");
    Object.assign(G, { day: d.day, offset: d.now - Date.now(), resetsAt: d.resetsAt, limitMs: d.limitMs, name: d.name, rounds: d.rounds });
    const open = G.rounds.find((r) => !r.result);
    if (open) {
      if (open.deadline + 2000 > now()) return beginRound(open);           // resume a prompt in progress
      const t = await api("/api/timeout", { slot: open.slot, text: "" });   // settle one that ran out while away
      open.result = t.result;
    }
    intro();
  } catch {
    $("introH").textContent = "Can't reach the server";
    $("introP").textContent = "Deep Cut needs a connection to load today's prompts. Check your connection and reload the page.";
    $("introActs").innerHTML = '<button class="btn" type="button" onclick="location.reload()">Reload</button>';
  }
  loadLeaderboard();
}
boot();
