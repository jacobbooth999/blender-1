// The camper and the grizzly as lit flat cards in the 3D world (same card system as the bridge and Rome shorts:
// a canvas pool keyed by drawing, yaw-only billboards shaded by cardShade(), contact blobs, unlit effect cards).
import * as THREE from "three";
import {
  Pen, bodyFront, bodySide, bearSide, bearFront, bearStand, BEAR_K, BearMood, fxBurst, fxPuff, fxShadow, fxContact, fxFlame, fxSteam, fxSweat, fxPop,
  Outfit, Expr, FrontOpts, SideOpts, Prop, SKINS,
} from "./toon";
import { FPS, SHOTS, clamp01, smooth, FIRE, CAMPER, EDGE, BEHIND, bearWalk, BEAR_DIR } from "./story";
import { NOINK } from "./ink";
import { cardShade, blobMaterial, CARD_K } from "./cardshade";
// ---------------- canvas pool ----------------
type Entry = { cv: HTMLCanvasElement; tex: THREE.CanvasTexture; w: number; h: number };
export type Req = { key: string; w: number; h: number; k: number; draw: (p: Pen) => void; tex?: THREE.CanvasTexture };
const makeEntry = (w: number, h: number): Entry => {
  const cv = document.createElement("canvas");
  cv.width = w; cv.height = h;
  const tex = new THREE.CanvasTexture(cv);
  tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  return { cv, tex, w, h };
};
export class Pool {
  private live = new Map<string, Entry>();
  private free: Entry[] = [];
  private reqs: Req[] = [];
  req(key: string, w: number, h: number, k: number, draw: (p: Pen) => void) {
    const r: Req = { key: `${w}x${h}|${key}`, w, h, k, draw };
    this.reqs.push(r);
    return r;
  }
  flush() {
    const want = new Map<string, Req[]>();
    for (const r of this.reqs) { const l = want.get(r.key); if (l) l.push(r); else want.set(r.key, [r]); }
    for (const [key, e] of this.live) if (!want.has(key)) { this.live.delete(key); this.free.push(e); }
    for (const [key, rs] of want) {
      let e = this.live.get(key);
      if (!e) {
        const r = rs[0], i = this.free.findIndex((x) => x.w === r.w && x.h === r.h);
        e = i >= 0 ? this.free.splice(i, 1)[0] : makeEntry(r.w, r.h);
        const g = e.cv.getContext("2d")!;
        g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, e.w, e.h); g.setTransform(r.k, 0, 0, r.k, 0, 0);
        r.draw(new Pen(g));
        e.tex.needsUpdate = true;
        this.live.set(key, e);
      }
      for (const r of rs) r.tex = e.tex;
    }
    this.reqs = [];
  }
}

// ---------------- sprite meshes ----------------
const blank = (() => { const c = document.createElement("canvas"); c.width = c.height = 2; return new THREE.CanvasTexture(c); })();
export const SU = 0.00216; // metres per design unit: 1000 units = 2.16 m
export const SU_SWING = 2.3 / 1830; // swing canvas: rope of 1830 units = 2.3 m
const BODY = (() => { const g = new THREE.PlaneGeometry(600 * SU, 1000 * SU); g.translate(0, (975 - 500) * SU, 0); return g; })();
const CARD = new THREE.PlaneGeometry(1, 1);
/** world roots that hold actors (to find the scene's sun when world.ts does not pass it) */
const ROOTS = new Set<THREE.Object3D>();

/** lit flat character: cardShade() material, receives shadows (dims to the bright floor only), casts its silhouette
 *  when world.ts says so (golden). Drawn after the contact blobs (renderOrder 1). */
export class Actor {
  mesh: THREE.Mesh; mat: THREE.MeshLambertMaterial; dmat: THREE.MeshDepthMaterial; r: Req | null = null;
  constructor(parent: THREE.Object3D, geo: THREE.BufferGeometry = BODY) {
    this.mat = cardShade(new THREE.MeshLambertMaterial({ map: blank, alphaTest: 0.5, side: THREE.DoubleSide }));
    this.mat.alphaToCoverage = false; // A2C + MSAA left 1 px sky-depth seams on blurred far cards (POST)
    this.dmat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: blank, alphaTest: 0.5, side: THREE.DoubleSide });
    this.mesh = new THREE.Mesh(geo, this.mat);
    this.mesh.customDepthMaterial = this.dmat;
    // rim width is in output pixels: tell the card shader the render height (1920 = 1080 x 1920 frame)
    this.mesh.onBeforeRender = (r) => { const rt = r.getRenderTarget(); CARD_K.uPx.value = (rt ? rt.height : r.domElement.height) / 1920; };
    this.mesh.castShadow = false; this.mesh.receiveShadow = true; this.mesh.visible = false;
    this.mesh.rotation.order = "YXZ"; this.mesh.renderOrder = 1; this.mesh.layers.set(NOINK);
    parent.add(this.mesh);
    ROOTS.add(parent);
  }
  bind() { const t = this.r?.tex; if (t) { this.mat.map = t; this.dmat.map = t; } }
}
/** unlit effect card: hard cut-out (ink drawings), soft see-through (dust, mist) or a multiply ground blob */
export class Fx {
  mesh: THREE.Mesh; mat: THREE.MeshBasicMaterial; soft: THREE.MeshBasicMaterial; blob: THREE.MeshBasicMaterial; r: Req | null = null;
  constructor(parent: THREE.Object3D) {
    this.mat = new THREE.MeshBasicMaterial({ map: blank, alphaTest: 0.5, side: THREE.DoubleSide });
    this.mat.alphaToCoverage = false; // A2C + MSAA left 1 px sky-depth seams on blurred far cards (POST)
    this.soft = new THREE.MeshBasicMaterial({ map: blank, transparent: true, depthWrite: false, side: THREE.DoubleSide });
    this.blob = blobMaterial(blank);
    this.mesh = new THREE.Mesh(CARD, this.mat);
    this.mesh.visible = false; this.mesh.layers.set(NOINK);
    parent.add(this.mesh);
  }
  use(soft: boolean) { this.mesh.material = soft ? this.soft : this.mat; }
  bind() {
    const t = this.r?.tex;
    if (!t) return;
    if (this.r!.key.includes("|blob|")) {
      // no mipmaps: at grazing views the mip chain averages the blob with its white surround and it fades out
      if (t.generateMipmaps) { t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.needsUpdate = true; }
      this.blob.map = t; this.mesh.material = this.blob; this.mesh.renderOrder = 0.5;
    }
    else { this.mat.map = t; this.soft.map = t; this.mesh.renderOrder = 0; }
  }
}

// ---------------- placements ----------------
export type Place = {
  key: string; draw: (p: Pen) => void; x: number; y: number; z: number;
  scale?: number; mirror?: boolean; yaw?: number; geo?: "body" | "swing"; roll?: number; size?: [number, number, number];
};
export type FxPlace = { key: string; cw: number; ch: number; draw: (p: Pen) => void; x: number; y: number; z: number; w: number; h: number; flat?: boolean; rot?: number; soft?: boolean };
/** sun = world direction TOWARD the sun (optional: when absent the scene's shadow-casting light is used) */
export type CamInfo = { pos: THREE.Vector3; right: THREE.Vector3; sun?: THREE.Vector3 };

const hh = (i: number, s = 0) => { const v = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return v - Math.floor(v); };
const q = (v: number, n = 120) => Math.round(v * n) / n;
/** head-shape seed: 7 shapes, so marching soldiers in step still share canvases */
const seedOf = (i: number) => ((i * 5 + 3) % 7) + 1;
/** drawing resolution by distance: [canvas w, h, scale from the 600 x 1000 design]; sized for the 1440 x 2560 final */
const tierFull = (d: number): [number, number, number] =>
  d < 3.2 ? [1800, 3000, 3.0] : d < 6.5 ? [1080, 1800, 1.8] : d < 16 ? [480, 800, 0.8] : [240, 400, 0.4];
/** preview mode (Rome.tsx post.fast): small canvases */
const tier = (d: number): [number, number, number] =>
  (globalThis as { ROME_FAST?: boolean }).ROME_FAST ? (d < 6.5 ? [360, 600, 0.6] : [180, 300, 0.3]) : tierFull(d);

// ---------------- light ----------------
const SUN = new THREE.Vector3(0.5, 0.75, -0.4).normalize();
const tmp = new THREE.Vector3();
let LNAME: "day" | "golden" = "day";
const sunOf = (root: THREE.Object3D) => {
  let s: THREE.DirectionalLight | null = null;
  root.traverse((o) => { if (!s && o instanceof THREE.DirectionalLight && o.castShadow) s = o; });
  return s as THREE.DirectionalLight | null;
};
/** the sun of the world that is calling: the attached root whose sun target sits on this camera's view axis */
const findSun = (cam: CamInfo, out: THREE.Vector3) => {
  if (cam.sun) return out.copy(cam.sun).normalize();
  let best: THREE.DirectionalLight | null = null, err = Infinity;
  for (const r of ROOTS) {
    if (!r.parent) continue;
    const s = sunOf(r);
    if (!s) continue;
    const d = tmp.copy(s.target.position).sub(cam.pos), e = Math.abs(d.dot(cam.right)) / (d.length() || 1);
    if (e < err) { err = e; best = s; }
  }
  return best ? out.copy(best.position).sub(best.target.position).normalize() : out;
};
/** canvas angle the sun comes FROM on an upright card facing the camera, in 45-degree steps (small texture cache) */
const light2D = (cam: CamInfo, mirror: boolean) => {
  const sx = SUN.dot(cam.right) * (mirror ? -1 : 1), sy = -SUN.y;
  return Math.round(Math.atan2(sy, sx) / (Math.PI / 4)) * (Math.PI / 4);
};

/** front / side view and mirroring for someone at (x, z) walking along (dx, dz); fs = foreshortening of the walk */
const viewOf = (cam: CamInfo, x: number, z: number, dx: number, dz: number) => {
  const tx = cam.pos.x - x, tz = cam.pos.z - z, tl = Math.hypot(tx, tz) || 1;
  const c = (tx * dx + tz * dz) / tl;
  return { side: c < 0.57, mirror: dx * cam.right.x + dz * cam.right.z < 0, fs: Math.round(Math.sqrt(Math.max(0, 1 - c * c)) * 20) / 20 };
};

// ---------------- life: blinks and reaction timing ----------------
/** reference expression and action changes land 0-3 f before the word onset */
const LEAD = 2 / FPS;
/** eyelid 0 open .. 1 shut. Reference: gaps 0.5-2.3 s, 4-frame blink half / shut / shut / half, plus a blink across
 *  every expression swap (the shut frames hide the swap) */
const LID = [0.5, 1, 1, 0.5];
const lidAt = (t: number, i: number, swaps: number[] = []) => {
  const f = Math.round(t * FPS);
  for (const ts of swaps) { const k = f - Math.round((ts - LEAD) * FPS) + 1; if (k >= 0 && k < 4) return LID[k]; }
  let s = Math.round(-60 * hh(i, 9));
  for (let n = 0; s <= f && n < 400; n++) {
    const k = f - s;
    if (k >= 0 && k < 4) return LID[k];
    s += Math.round(15 + 54 * hh(i * 31 + n, 13)); // next blink 0.5-2.3 s later
  }
  return 0;
};
const fkey = (o: object) => JSON.stringify(o, (_k, v) => (typeof v === "number" ? q(v) : v));

type Who = { i: number; o: Outfit; okey: string };
/** one character drawing in the 600 x 1000 design space, sized by distance, lit from the scene's sun */
const person = (cam: CamInfo, who: Who, x: number, y: number, z: number, view: { side: boolean; mirror: boolean }, fo: FrontOpts, so: SideOpts, scale = 1, flip = false): Place & { tierKey: string } => {
  const d = cam.pos.distanceTo(tmp.set(x, y + 1.2, z)) / scale;
  const [w, h, k] = tier(d);
  const mirror = (view.side && view.mirror) || flip, light = light2D(cam, mirror), seed = seedOf(who.i);
  const f2: FrontOpts = { ...fo, light, seed }, s2: SideOpts = { ...so, light, seed };
  const key = view.side ? `S|${who.okey}|${fkey(s2)}` : `F|${who.okey}|${fkey(f2)}`;
  return {
    key, x, y, z, scale, mirror, tierKey: `${w}`,
    draw: (p) => (view.side ? bodySide(p, who.o, s2) : bodyFront(p, who.o, f2)),
    size: [w, h, k],
  };
};

/** ground shadow under a standing / sitting card (review rounds 2-4), multiply, blue-violet: a TIGHT contact pool right under
 *  the feet (~.5 on screen at the core) so nobody floats, plus by day (cards cast no real shadow) a lighter soft tail
 *  stretched AWAY from the sun, length ~1.6 m / tan(sun elevation), capped. Golden: world.ts casts real card shadows. */
const CONTACT: Record<"day" | "golden", [number, number, number]> = { day: [0.2, 0.21, 0.33], golden: [0.24, 0.2, 0.33] };
const TAIL: [number, number, number] = [0.42, 0.44, 0.62];
const toSrgb = (v: number) => { const c = clamp01(v); return c <= 0.0031308 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055; };
const hexOf = (c: [number, number, number], k: number) => "#" + c.map((v) => Math.round(255 * toSrgb(1 - (1 - v) * k)).toString(16).padStart(2, "0")).join("");
const blob = (out: Stage, x: number, y: number, z: number, sc = 1, k = 1) => {
  const hl = Math.hypot(SUN.x, SUN.z) || 1, ox = -SUN.x / hl, oz = -SUN.z / hl, rot = Math.atan2(-ox, -oz);
  if (LNAME === "day") {
    const el = Math.asin(Math.min(0.99, Math.max(0.1, SUN.y)));
    const len = Math.min(2.4, Math.max(0.5, 1.6 / Math.tan(el))) * sc, h = len + 0.55 * sc, c = 0.3 * h; // feet at v = .2 of the card
    const tc = hexOf(TAIL, k);
    out.fx.push({ key: `blob|shadow|${tc}`, cw: 128, ch: 256, draw: (p) => fxShadow(p, tc), x: x + ox * c, y: y + 0.018, z: z + oz * c,
      w: 0.72 * sc, h, flat: true, rot });
  }
  const cc = hexOf(CONTACT[LNAME], k);
  out.fx.push({ key: `blob|contact|${cc}`, cw: 128, ch: 128, draw: (p) => fxContact(p, cc), x: x + ox * 0.03 * sc, y: y + 0.022, z: z + oz * 0.03 * sc,
    w: 0.52 * sc, h: 0.4 * sc, flat: true, rot });
};



export type Stage = { places: Place[]; fx: FxPlace[] };

// ---------------- generic person spec ----------------
type Mode = "march" | "stroll" | "stand" | "sit" | "fall";
type Spec = {
  i: number; o: Outfit; x: number; z: number; y?: number; expr?: Expr; mode?: Mode; prop?: Prop; phase?: number;
  /** walking direction (decides front / side view); omit = always front view */
  dir?: [number, number]; tilt?: number; look?: number; wave?: number; scale?: number; run?: boolean; stride?: number;
  lift?: number; blink?: boolean; noBlob?: boolean; headTilt?: number; flip?: boolean;
};
const okeyOf = (o: Outfit) => JSON.stringify(o);
const put = (out: Stage, cam: CamInfo, t: number, s: Spec) => {
  const y = s.y ?? 0, mode = s.mode ?? "stand";
  const view = s.dir ? viewOf(cam, s.x, s.z, s.dir[0], s.dir[1]) : { side: false, mirror: false, fs: 1 };
  const blink = s.blink === false ? 0 : lidAt(t, s.i);
  const fo: FrontOpts = { phase: s.phase ?? 0, expr: s.expr ?? "neutral", mode, look: s.look ?? 0, blink, prop: s.prop ?? null, tilt: s.tilt ?? 0, wave: s.wave,
    lift: s.lift ?? 50, headTilt: s.headTilt ?? 0 };
  const so: SideOpts = { phase: s.phase ?? 0, expr: s.expr ?? "neutral", mode: mode === "march" || mode === "stroll" ? "march" : "stand", blink, stomp: s.run ? 1.5 : 1,
    stride: (s.stride ?? 1) * view.fs, prop: s.prop ?? null, run: s.run };
  out.places.push(person(cam, { i: s.i, o: s.o, okey: okeyOf(s.o) }, s.x, y, s.z, view, fo, so, s.scale ?? 1, s.flip));
  if (!s.noBlob && mode !== "fall") blob(out, s.x, y, s.z, s.scale ?? 1);
};
/** marching phase for a walker at cadence hz (one cycle = two steps) */
const ph = (t: number, hz: number, off = 0) => q((((t * hz + off) % 1) + 1) % 1, 60);
/** expression switch on words: list of [time, expr]; the change lands LEAD before the word */
const ex = (t: number, first: Expr, steps: [number, Expr][]) => { let e = first; for (const [ts, x] of steps) if (t >= ts - LEAD) e = x; return e; };
const fxAt = (out: Stage, key: string, cw: number, ch: number, draw: (p: Pen) => void, x: number, y: number, z: number, w: number, h: number, extra: Partial<FxPlace> = {}) =>
  out.fx.push({ key, cw, ch, draw, x, y, z, w, h, ...extra });
const pop = (out: Stage, t: number, t0: number, x: number, y: number, z: number, size = 1.6) => {
  const u = (t - t0) / 0.4;
  if (u >= 0 && u < 1) fxAt(out, `pop${q(u, 20)}`, 500, 500, (p) => fxPop(p, q(u, 20)), x, y, z, size, size, { soft: true });
};
const burst = (out: Stage, t: number, t0: number, x: number, y: number, z: number, size = 1.2) => {
  const u = (t - t0) / 0.3;
  if (u >= 0 && u < 1) fxAt(out, `burst${q(u, 20)}`, 500, 500, (p) => fxBurst(p, q(u, 20)), x, y, z, size, size);
};
const puff = (out: Stage, t: number, t0: number, dur: number, x: number, y: number, z: number, size = 0.8) => {
  const u = (t - t0) / dur;
  if (u >= 0 && u < 1) fxAt(out, `puff${q(u, 20)}`, 400, 400, (p) => fxPuff(p, q(u, 20)), x, y, z, size, size, { soft: true });
};
const steam = (out: Stage, t: number, x: number, y: number, z: number, s = 0.5) =>
  fxAt(out, `steam${q((t * 0.8) % 1, 24)}`, 300, 400, (p) => fxSteam(p, q((t * 0.8) % 1, 24)), x, y, z, s * 0.75, s, { soft: true });
const flame = (out: Stage, t: number, i: number, x: number, y: number, z: number, s = 0.6) => {
  const u = q((t * 2.3 + hh(i, 3)) % 1, 12);
  fxAt(out, `flame${u}`, 300, 400, (p) => fxFlame(p, u), x, y + s * 0.5, z, s * 0.75, s);
};
/** a looping dig stroke 0..1 with a dirt toss at the top */
// ---------------- our cast ----------------
const CAMPER_O: Outfit = { jacket: "#c8473a", pants: "#4d5d72", boots: "#5a3b2a", hat: "cap", cap: "#e9a53c", skin: SKINS[1], plaid: "#3a2630" };
type BearPose = { kind: "side" | "front" | "stand"; mood: BearMood; x: number; z: number; phase?: number; dir?: [number, number]; tilt?: number };
const bear = (out: Stage, cam: CamInfo, t: number, b: BearPose) => {
  const sc = 1.12 / BEAR_K, d = cam.pos.distanceTo(tmp.set(b.x, 1.2, b.z)) / sc, [w, h, k] = tier(d);
  const view = b.dir ? viewOf(cam, b.x, b.z, b.dir[0], b.dir[1]) : { side: false, mirror: false, fs: 1 };
  const mirror = b.kind === "side" && view.mirror, light = light2D(cam, mirror), lid = lidAt(t, 900), ph2 = q(b.phase ?? 0, 30);
  const key = `bear|${b.kind}|${b.mood}|${ph2}|${lid}|${q(light, 10)}|${b.tilt ?? 0}`;
  const draw = (p: Pen) => b.kind === "side" ? bearSide(p, ph2, b.mood, lid, light) : b.kind === "front" ? bearFront(p, b.mood, lid, light, b.tilt ?? 0) : bearStand(p, b.mood, lid, light);
  out.places.push({ key, x: b.x, y: 0, z: b.z, scale: sc, mirror, yaw: Math.atan2(cam.pos.x - b.x, cam.pos.z - b.z), draw, size: [w, h, k] });
  blob(out, b.x, 0, b.z, b.kind === "side" ? 3.2 : 2.6);
};
const fire = (out: Stage, t: number) => { flame(out, t, 1, FIRE[0], 0.08, FIRE[2], 0.75); flame(out, t + 0.37, 2, FIRE[0] + 0.08, 0.05, FIRE[2] + 0.06, 0.5); };
/** the pan sits over the fire, a hand's width toward the fire from the cook */
const panAt = (): [number, number, number] => [CAMPER[0] + 0.42, 1.08, CAMPER[2] + 0.05];
const cook = (out: Stage, cam: CamInfo, t: number, expr: Expr, prop: Prop = "pan", extra: Partial<Parameters<typeof put>[3]> = {}) => {
  // unflipped, the pan hand is on the card's screen-left: flip when the fire is on screen-right
  const flip = (FIRE[0] - CAMPER[0]) * cam.right.x + (FIRE[2] - CAMPER[2]) * cam.right.z > 0;
  put(out, cam, t, { i: 1, o: CAMPER_O, x: CAMPER[0], z: CAMPER[2], expr, prop, flip, ...extra });
  if (prop === "pan") { const [px, py, pz] = panAt(); steam(out, t, px, py + 0.25, pz, 0.45); }
};
/** smell wisps drifting from the pan toward (x, z) */
const smell = (out: Stage, t: number, x: number, z: number, n = 5) => {
  const [px, py, pz] = panAt();
  for (let k = 0; k < n; k++) {
    const u = ((t * 0.25 + k / n) % 1 + 1) % 1, x2 = px + (x - px) * u, z2 = pz + (z - pz) * u, y2 = py + 0.4 + 0.9 * Math.sin(u * Math.PI) + u * 0.6;
    fxAt(out, `smell${q((t * 0.8 + k * 0.3) % 1, 24)}`, 300, 400, (p) => fxSteam(p, q((t * 0.8 + k * 0.3) % 1, 24)), x2, y2, z2, 0.9 + u * 0.8, 1.2 + u, { soft: true });
  }
};

// ---------------- shots ----------------
type ShotFn = (t: number, cam: CamInfo, out: Stage) => void;
const S: Record<string, ShotFn> = {};
S.camp = (t, cam, out) => { fire(out, t); cook(out, cam, t, "smile_closed"); };
S.sniff = (t, cam, out) => {
  fire(out, t); cook(out, cam, t, "whistle");
  bear(out, cam, t, { kind: "front", mood: "sniff", x: EDGE[0], z: EDGE[2] });
  smell(out, t, EDGE[0], EDGE[2] - 1);
};
S.approach = (t, cam, out) => {
  fire(out, t); cook(out, cam, t, "whistle");
  const b = bearWalk(t);
  bear(out, cam, t, { kind: "side", mood: "sniff", x: b[0], z: b[2], phase: ph(t, 0.75), dir: BEAR_DIR });
};
S.close = (t, cam, out) => {
  fire(out, t); cook(out, cam, t, "whistle");
  bear(out, cam, t, { kind: "front", mood: "sniff", x: BEHIND[0], z: BEHIND[2], tilt: -8 });
};
S.faceoff = (t, cam, out) => {
  fire(out, t);
  cook(out, cam, t, "shock", "panUp", { look: 1, tilt: -7 });
  const u = (t * 1.4) % 1; fxAt(out, "sweat", 120, 160, fxSweat, CAMPER[0] - 0.3, 1.78 - 0.18 * u, CAMPER[2] - 0.12, 0.07, 0.1);
  bear(out, cam, t, { kind: "stand", mood: "roar", x: BEHIND[0], z: BEHIND[2] });
};

/** everything with a face in shot `id` at time t */
export const stage = (id: number, t: number, cam: CamInfo): Stage => {
  const out: Stage = { places: [], fx: [] };
  const s = SHOTS[id - 1];
  LNAME = s.light;
  findSun(cam, SUN);
  S[s.name]?.(t, cam, out);
  return out;
};
void [fxShadow, fxContact, fxBurst, fxPuff, fxPop, bodyFront, bodySide, clamp01, smooth, FPS, NOINK, pop, burst, puff];
