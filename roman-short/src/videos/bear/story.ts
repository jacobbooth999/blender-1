// Timeline of the bear-at-camp short (still-approval stage): 5 shots of 3 s each on a fixed clock. Once the script
// and narration exist, the shot starts move onto word anchors (as in the Rome short) and nothing else changes.
// Camera grammar from the skill: cuts between shots, every hold creeps (push-in), rolls of 4-5 deg on emphasis,
// impact kicks that flip sign every frame and decay over 7 f.
export const FPS = 30;
export const D0 = 0; // ground height (build.ts reads it)
export type V3 = [number, number, number];

export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const smooth = (x: number) => { const u = clamp01(x); return u * u * (3 - 2 * u); };
export const easeOut = (u: number) => 1 - (1 - clamp01(u)) ** 3;
export const lerp = (a: number, b: number, k: number) => a + (b - a) * k;

// ---------------- places (ground at y = 0, the clearing opens toward +z where the mountains are) ----------------
export const FIRE: V3 = [0, 0, 0];
export const CAMPER: V3 = [-0.85, 0, -0.2];
export const TENT: V3 = [-4.6, 0, 3.4];
export const COOLER: V3 = [1.7, 0, -1.3];
export const LOGSEAT: V3 = [-1.9, 0, 1.6];
export const PACK: V3 = [-3.0, 0, 1.4];
/** where the bear steps out of the pines */
export const EDGE: V3 = [4.6, 0, 14.5];
/** where it ends up: right behind the cook's shoulder */
export const BEHIND: V3 = [-0.25, 0, 1.3];

// ---------------- shots ----------------
export type Light = "day" | "golden";
export type ShotDef = { id: number; a: number; b: number; light: Light; name: string; fogFar?: number; sunAz?: number; sunEl?: number };
const LEN = 90;
const SEEDS: Omit<ShotDef, "id" | "a" | "b">[] = [
  { name: "camp", light: "day", fogFar: 1900, sunAz: 140, sunEl: 50 },
  { name: "sniff", light: "day", fogFar: 1900, sunAz: 150, sunEl: 50 },
  { name: "approach", light: "day", fogFar: 900, sunAz: 120, sunEl: 50 },
  { name: "close", light: "day", fogFar: 900, sunAz: 155, sunEl: 50 },
  { name: "faceoff", light: "day", fogFar: 900, sunAz: 160, sunEl: 50 },
];
export const SHOTS: ShotDef[] = SEEDS.map((s, i) => ({ ...s, id: i + 1, a: i * LEN, b: (i + 1) * LEN }));
export const TOTAL = SHOTS[SHOTS.length - 1].b;
export const SID: Record<string, number> = Object.fromEntries(SHOTS.map((s) => [s.name, s.id]));
export const XFADE: Record<number, number> = {};
export const FLASH_AT = -100; // no flash in the stills cut
/** the still frame shown for approval in each shot */
export const STILL = (name: string) => SHOTS[SID[name] - 1].a + 54;

export const shotAt = (f: number) => SHOTS.find((s) => f >= s.a && f < s.b) ?? SHOTS[SHOTS.length - 1];
export const layersAt = (f: number): { id: number; alpha: number }[] => [{ id: shotAt(f).id, alpha: 1 }];
const T0 = (name: string) => SHOTS[SID[name] - 1].a / FPS;

// ---------------- moving subjects (cast.ts uses the same paths) ----------------
/** the bear's walk in "approach": from the tent side of the clearing toward the cook (m, ground) */
export const bearWalk = (t: number): V3 => {
  const u = clamp01((t - T0("approach")) / 3);
  return [lerp(2.9, 1.5, u), 0, lerp(7.6, 4.4, u)];
};
export const BEAR_DIR: [number, number] = (() => { const dx = 1.5 - 2.9, dz = 4.4 - 7.6, n = Math.hypot(dx, dz); return [dx / n, dz / n]; })();

// ---------------- camera ----------------
export type Cam = { pos: V3; look: V3; fov: number; roll: number };
type Shot = Partial<Cam> & { pos: V3; look: V3 };
type Key = { f: number; dur?: number; cut?: boolean; s: (f: number) => Shot };
export const glide = (u: number) => { const x = clamp01(u); return x * x * x * (x * (6 * x - 15) + 10); };
const mixCam = (a: Cam, b: Cam, k: number): Cam => ({
  pos: a.pos.map((v, i) => v + (b.pos[i] - v) * k) as V3, look: a.look.map((v, i) => v + (b.look[i] - v) * k) as V3,
  fov: a.fov + (b.fov - a.fov) * k, roll: a.roll + (b.roll - a.roll) * k,
});
const full = (c: Shot): Cam => ({ fov: 40, roll: 0, ...c });
const run = (keys: Key[], f: number) => {
  let cur = full(keys[0].s(f));
  for (let i = 1; i < keys.length; i++) {
    const k = keys[i];
    if (f < k.f) break;
    cur = k.cut ? full(k.s(f)) : mixCam(cur, full(k.s(f)), glide((f - k.f) / (k.dur ?? 24)));
  }
  return cur;
};
const pushK = (f: number, f0: number, rate: number) => Math.exp(-rate * Math.max(0, f - f0));
const dolly = (pos: V3, look: V3, k: number, rest: Partial<Cam> = {}): Shot =>
  ({ pos: [look[0] + (pos[0] - look[0]) * k, look[1] + (pos[1] - look[1]) * k, look[2] + (pos[2] - look[2]) * k], look, ...rest });
const A = (name: string) => SHOTS[SID[name] - 1].a;

const CAMS: Record<string, Key[]> = {
  camp: [{ f: A("camp"), s: (f) => dolly([0.2, 2.0, -6.6], [-1.5, 1.7, 4.0], pushK(f, A("camp"), 0.0018), { fov: 44 }) }],
  sniff: [{ f: A("sniff"), s: (f) => dolly([-1.49, 1.6, -5.08], [1.73, 1.3, 9.57], pushK(f, A("sniff"), 0.0015), { fov: 40, roll: -0.02 }) }],
  approach: [{ f: A("approach"), s: (f) => { const b = bearWalk(f / FPS); return { pos: [9.1, 1.05, 8.1], look: [b[0] - 0.3, 0.9, b[2] - 0.2], fov: 42 }; } }],
  close: [{ f: A("close"), s: (f) => dolly([-0.15, 1.25, -3.7], [-0.55, 1.42, 0.6], pushK(f, A("close"), 0.0025), { fov: 40 }) }],
  faceoff: [{ f: A("faceoff"), s: (f) => dolly([1.55, 0.7, -3.9], [-0.45, 1.75, 0.6], pushK(f, A("faceoff"), 0.003), { fov: 48, roll: 0.06 }) }],
};

const KICKS: [number, number][] = [[T0("faceoff") + 0.3, 0.8]];
export const kickAt = (t: number) => {
  let a = 0;
  for (const [t0, g] of KICKS) {
    const n = Math.floor((t - t0) * FPS + 1e-6);
    if (n >= 0 && n < 7) a += g * (n % 2 ? -1 : 1) * (1 - n / 7) ** 1.5;
  }
  return a;
};
export const camAt = (id: number, f: number): Cam => {
  const c = run(CAMS[SHOTS[id - 1].name], f), a = kickAt(f / FPS);
  if (!a) return c;
  const d: V3 = [c.look[0] - c.pos[0], c.look[1] - c.pos[1], c.look[2] - c.pos[2]];
  const L = Math.hypot(...d), h = Math.hypot(d[0], d[2]) || 1;
  const m = (3 / 640) * Math.tan((c.fov * Math.PI) / 360) * L * a;
  return { ...c, look: [c.look[0] - (d[2] / h) * m, c.look[1] + 0.6 * m, c.look[2] + (d[0] / h) * m], roll: c.roll + a * 0.004 };
};

// ---------------- lens ----------------
export type Dof = { f: number; dur?: number; cInf: number; focus?: (f: number) => V3 };
export const DOF: Dof[] = [
  { f: A("camp"), cInf: 0 },
  { f: A("sniff"), cInf: 6, focus: () => [CAMPER[0], 1.5, CAMPER[2]] },
  { f: A("approach"), cInf: 9, focus: (f) => { const b = bearWalk(f / FPS); return [b[0], 1.0, b[2]]; } },
  { f: A("close"), cInf: 7, focus: () => [CAMPER[0], 1.55, CAMPER[2]] },
  { f: A("faceoff"), cInf: 7, focus: () => [BEHIND[0], 2.0, BEHIND[2]] },
];
export const dofAt = (f: number) => {
  let i = 0; while (i + 1 < DOF.length && f >= DOF[i + 1].f) i++;
  return { cInf: DOF[i].cInf, focus: DOF[i].focus };
};
