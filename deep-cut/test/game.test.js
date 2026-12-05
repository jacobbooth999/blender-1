import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { findAnswer, rarity, dailyPrompts, tierForOdds, PRIOR_WEIGHT } from "../lib/game.js";

const POOL = JSON.parse(readFileSync(new URL("../data/prompts.json", import.meta.url), "utf8"));
const P = Object.fromEntries(POOL.map((p) => [p.id, p]));
const name = (id, text) => { const m = findAnswer(P[id], text); return m.idx < 0 ? null : P[id].answers[m.idx][0]; };

test("exact and case-insensitive matches", () => {
  assert.equal(name("pixar", "toy story"), "Toy Story");
  assert.equal(name("pixar", "The Incredibles"), "The Incredibles");
});

test("autocorrect forgives spelling but not different titles", () => {
  assert.equal(name("pixar", "ratatoullie"), "Ratatouille");
  assert.equal(name("pixar", "wally"), "WALL-E");
  assert.equal(name("pixar", "Michael Jordan"), null);
  assert.equal(name("office", "Michael Jordan"), null);
  assert.equal(name("pixar", "zzzz"), null);
  assert.equal(name("pixar", ""), null);
});

test("numbers and sequels stay distinct", () => {
  const four = name("numbered-games", "Grand Theft Auto IV");
  const five = name("numbered-games", "Grand theft auto five");
  assert.ok(four && five && four !== five, four + " / " + five);
});

test("every answer finds itself", () => {
  for (const p of POOL) p.answers.forEach((a, i) => {
    assert.equal(findAnswer(p, a[0]).idx, i, p.id + ": " + a[0]);
  });
});

test("rarity starts from the estimate and real picks take over", () => {
  const p = P.pixar, idx = p.answers.reduce((b, a, i) => (a[1] < p.answers[b][1] ? i : b), 0);
  const seed = rarity(p, idx, {}, 0);
  const crowded = rarity(p, idx, { [idx]: 5000 }, 10000);
  assert.ok(seed.odds > crowded.odds, "lots of picks make it less rare");
  assert.ok(crowded.odds <= 3);
  assert.equal(PRIOR_WEIGHT, 500);
});

test("tiers by odds", () => {
  assert.equal(tierForOdds(1).k, "hit");
  assert.equal(tierForOdds(10).k, "crowd");
  assert.equal(tierForOdds(150).k, "cult");
  assert.equal(tierForOdds(2000).k, "gold");
  assert.equal(tierForOdds(20000).k, "holo");
});

test("daily set is stable per day and has 7 distinct prompts", () => {
  const a = dailyPrompts("2026-12-05", POOL), b = dailyPrompts("2026-12-05", POOL);
  assert.deepEqual(a, b);
  assert.equal(new Set(a).size, 7);
  assert.notDeepEqual(a, dailyPrompts("2026-12-06", POOL));
});
