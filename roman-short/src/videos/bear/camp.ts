// The campsite: a dirt clearing in a pine forest with a fire ring, an A-frame tent, a cooler, a log seat and a
// backpack; pine forest all round (the gap at EDGE is where the bear steps out); snowy mountains far off to +z.
// Everything is static and merges into one batch, except the fire's ember glow (bloom source).
import * as THREE from "three";
import { Batch, boxGeo, V, lam, quad, tri, prop, setSight, Ray } from "./build";
import { ctex, rep, rng, grassHD, jit } from "./paint";
import { FIRE, TENT, COOLER, LOGSEAT, PACK, EDGE, CAMPER } from "./story";

const TAU = Math.PI * 2;
const M4 = (x: number, y: number, z: number, ry = 0, s: [number, number, number] = [1, 1, 1], rx = 0, rz = 0) =>
  new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz, "YXZ")), V(...s));
const flatTex = (key: string, base: string, dots: string[], n = 900, rmax = 6) => ctex(key, 512, 512, (g, r) => {
  g.fillStyle = base; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < n; i++) { g.fillStyle = dots[i % dots.length]; g.beginPath(); g.ellipse(r() * 512, r() * 512, 1 + r() * rmax, 1 + r() * rmax * 0.7, r() * 3, 0, TAU); g.fill(); }
});
/** packed dirt with pine needles and pebbles; the edge fades to transparent so it blends into the grass */
const clearingTex = () => ctex("clearing", 1024, 1024, (g, r) => {
  const gr = g.createRadialGradient(512, 512, 0, 512, 512, 512);
  gr.addColorStop(0, "#b18a5c"); gr.addColorStop(0.72, "#a8845a"); gr.addColorStop(0.9, "rgba(150,130,80,0.55)"); gr.addColorStop(1, "rgba(140,130,80,0)");
  g.fillStyle = gr; g.fillRect(0, 0, 1024, 1024);
  for (let i = 0; i < 900; i++) {
    const a = r() * TAU, d = Math.sqrt(r()) * 470, x = 512 + Math.cos(a) * d, y = 512 + Math.sin(a) * d;
    if (r() < 0.6) { g.strokeStyle = r() < 0.5 ? "rgba(120,80,45,0.55)" : "rgba(200,160,100,0.5)"; g.lineWidth = 2.5; g.beginPath(); g.moveTo(x, y); const b = r() * TAU; g.lineTo(x + Math.cos(b) * 14, y + Math.sin(b) * 14); g.stroke(); }
    else { g.fillStyle = jit(r, "#9a9184", 0.12, 4, 0.1); g.beginPath(); g.ellipse(x, y, 3 + r() * 6, 2 + r() * 4, r() * 3, 0, TAU); g.fill(); }
  }
});
const tentTex = (key: string, col: string) => ctex(key, 256, 256, (g) => {
  g.fillStyle = col; g.fillRect(0, 0, 256, 256);
  g.strokeStyle = "rgba(60,30,20,0.28)"; g.lineWidth = 4;
  for (let y = 0; y < 256; y += 85) { g.beginPath(); g.moveTo(0, y); g.lineTo(256, y); g.stroke(); }
  g.fillStyle = "rgba(255,240,210,0.18)"; g.fillRect(0, 0, 256, 18);
});
const rockTex = () => ctex("mtnRock", 512, 512, (g, r) => {
  g.fillStyle = "#a3aec2"; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 160; i++) { g.strokeStyle = r() < 0.5 ? "rgba(70,78,100,0.35)" : "rgba(190,198,215,0.3)"; g.lineWidth = 3 + r() * 5; const x = r() * 512; g.beginPath(); g.moveTo(x, r() * 512); g.lineTo(x + (r() - 0.5) * 60, r() * 512); g.stroke(); }
});

/** A-frame tent with its door facing (dx, dz) */
const tent = (b: Batch, x: number, z: number, yaw: number) => {
  const fab = lam("tentFab", () => ({ map: tentTex("tentFab", "#e2783a"), side: THREE.DoubleSide }));
  const fly = lam("tentFly", () => ({ map: tentTex("tentFly", "#4f8a5b"), side: THREE.DoubleSide }));
  const W = 1.15, Hh = 1.45, L = 2.3;
  const R = (px: number, py: number, pz: number) => { const c = Math.cos(yaw), s = Math.sin(yaw); return V(x + px * c + pz * s, py, z - px * s + pz * c); };
  // roof halves (door end at +L/2 local z)
  b.add(quad(R(-W, 0, -L / 2), R(-W, 0, L / 2), R(0, Hh, L / 2), R(0, Hh, -L / 2), 2, 1), fab);
  b.add(quad(R(W, 0, L / 2), R(W, 0, -L / 2), R(0, Hh, -L / 2), R(0, Hh, L / 2), 2, 1), fab);
  // rain fly over the ridge, a little longer than the tent
  b.add(quad(R(-0.62, Hh * 0.46, -L / 2 - 0.15), R(-0.62, Hh * 0.46, L / 2 + 0.15), R(0, Hh + 0.05, L / 2 + 0.15), R(0, Hh + 0.05, -L / 2 - 0.15), 2, 1), fly);
  b.add(quad(R(0.62, Hh * 0.46, L / 2 + 0.15), R(0.62, Hh * 0.46, -L / 2 - 0.15), R(0, Hh + 0.05, -L / 2 - 0.15), R(0, Hh + 0.05, L / 2 + 0.15), 2, 1), fly);
  b.add(tri(R(W, 0, -L / 2), R(-W, 0, -L / 2), R(0, Hh, -L / 2)), fab);
  b.add(tri(R(-W, 0, L / 2), R(W, 0, L / 2), R(0, Hh, L / 2)), fab);
  // open door: a dark triangle just proud of the front face, flaps tied back
  b.add(tri(R(-0.55, 0, L / 2 + 0.01), R(0.55, 0, L / 2 + 0.01), R(0, Hh * 0.82, L / 2 + 0.01)), lam("tentDoor", () => ({ color: "#3a2a2a" })));
  b.add(tri(R(-0.6, 0, L / 2 + 0.02), R(-0.25, 0.05, L / 2 + 0.02), R(-0.42, 0.55, L / 2 + 0.02)), fab);
  b.add(tri(R(0.25, 0.05, L / 2 + 0.02), R(0.6, 0, L / 2 + 0.02), R(0.42, 0.55, L / 2 + 0.02)), fab);
  // guy lines' stakes
  for (const [px, pz] of [[-1.7, -1.4], [1.7, -1.4], [-1.7, 1.4], [1.7, 1.4]]) b.add(new THREE.CylinderGeometry(0.02, 0.02, 0.25, 5), lam("stake", () => ({ color: "#d9d2c0" })), M4(R(px, 0, pz).x, 0.12, R(px, 0, pz).z));
};

export const buildCampWorld = (root: THREE.Object3D, rays: Ray[]) => {
  setSight(rays);
  const b = new Batch(), r = rng(11);
  // ---- ground: meadow, darker forest floor further out, the dirt clearing ----
  const BIG = 6000;
  b.add(quad(V(-BIG, 0, BIG), V(BIG, 0, BIG), V(BIG, 0, -BIG), V(-BIG, 0, -BIG), (2 * BIG) / 4, (2 * BIG) / 4), lam("meadow", () => ({ map: grassHD(), color: "#c4cfa8" })));
  const clr = new THREE.CircleGeometry(7.5, 48).rotateX(-Math.PI / 2).translate(FIRE[0] - 0.6, 0.012, FIRE[2] + 0.8);
  b.add(clr, lam("clearing", () => ({ map: clearingTex(), transparent: true, depthWrite: false })));
  // a worn path from the clearing out to the treeline gap
  const pathM = lam("trail", () => ({ map: rep(flatTex("trail", "#a98a60", ["#9a7a52", "#bb9c70"], 600, 6), 1, 6) }));
  { const p0 = V(1.5, 0.016, 5.2), p1 = V(EDGE[0] + 0.6, 0.016, EDGE[2] + 6), dx = p1.x - p0.x, dz = p1.z - p0.z, L = Math.hypot(dx, dz), nx = (-dz / L) * 0.6, nz = (dx / L) * 0.6;
    b.add(quad(V(p0.x - nx, 0.016, p0.z - nz), V(p0.x + nx, 0.016, p0.z + nz), V(p1.x + nx, 0.016, p1.z + nz), V(p1.x - nx, 0.016, p1.z - nz), 1, L / 3), pathM); }

  // ---- fire ring: stones, a teepee of logs, ember glow ----
  const stoneM = lam("ringStone", () => ({ color: "#9a958c" })), charM = lam("charLog", () => ({ color: "#5a3a26" }));
  for (let i = 0; i < 11; i++) {
    const a = (i / 11) * TAU, s = 0.13 + r() * 0.05;
    b.add(new THREE.SphereGeometry(1, 14, 10), stoneM, M4(FIRE[0] + Math.cos(a) * 0.55, s * 0.45, FIRE[2] + Math.sin(a) * 0.55, a, [s * 1.3, s, s]));
  }
  for (let i = 0; i < 4; i++) {
    const a = (i / 4) * TAU + 0.4;
    b.add(new THREE.CylinderGeometry(0.05, 0.06, 0.75, 8), charM, M4(FIRE[0] + Math.cos(a) * 0.17, 0.27, FIRE[2] + Math.sin(a) * 0.17, -a, [1, 1, 1], 0, 0.55));
  }
  // ---- tent, cooler, log seat, backpack, firewood pile ----
  tent(b, TENT[0], TENT[2], 0.75);
  const cooler = lam("cooler", () => ({ color: "#3d7fc9" })), lid = lam("coolerLid", () => ({ color: "#f2efe6" }));
  b.add(boxGeo(V(COOLER[0] - 0.33, 0, COOLER[2] - 0.22), V(COOLER[0] + 0.33, 0.36, COOLER[2] + 0.22)), cooler);
  b.add(boxGeo(V(COOLER[0] - 0.35, 0.36, COOLER[2] - 0.24), V(COOLER[0] + 0.35, 0.44, COOLER[2] + 0.24)), lid);
  const bark = lam("logBark", () => ({ color: "#8a5a36" })), cut = lam("logCut", () => ({ color: "#e0bf8a" }));
  b.add(new THREE.CylinderGeometry(0.22, 0.24, 1.6, 14), bark, M4(LOGSEAT[0], 0.22, LOGSEAT[2], 0.6, [1, 1, 1], 0, Math.PI / 2));
  for (let k = 0; k < 5; k++) b.add(new THREE.CylinderGeometry(0.07, 0.07, 0.6, 8), k % 2 ? bark : cut, M4(2.4 + (k % 3) * 0.16, 0.07 + Math.floor(k / 3) * 0.13, 0.6, 0.2, [1, 1, 1], Math.PI / 2, 0));
  b.add(boxGeo(V(PACK[0] - 0.22, 0, PACK[2] - 0.15), V(PACK[0] + 0.22, 0.62, PACK[2] + 0.15)), lam("pack", () => ({ color: "#c2463a" })));
  b.add(new THREE.CylinderGeometry(0.11, 0.11, 0.5, 12), lam("bedroll", () => ({ color: "#3e5a7a" })), M4(PACK[0], 0.72, PACK[2], 0, [1, 1, 1], 0, Math.PI / 2));

  // ---- pine forest: a ring round the clearing (gap where the trail leaves), denser further out ----
  // open meadow from the clearing toward the mountains (+z, left of the bear's grove) so the sky and peaks show
  const grove = (x: number, z: number) => Math.hypot(x - EDGE[0] - 2.5, z - EDGE[2] - 4) < 7;
  const busy = (x: number, z: number) => Math.hypot(x - FIRE[0], z - FIRE[2]) < 16 || (z > 4 && Math.abs(x + 4) < 10 && !grove(x, z)) || (Math.abs(x - 3.6) < 2.4 && z > 5 && z < EDGE[2] + 1);
  for (let i = 0; i < 2600; i++) {
    const a = r() * TAU, d = 16 + Math.pow(r(), 1.6) * 260, x = FIRE[0] + Math.cos(a) * d, z = FIRE[2] + Math.sin(a) * d;
    if (busy(x, z)) continue;
    prop(b, {}, i % 9 === 0 ? "tree_cone" : "pine", x, 0, z, 8 + r() * 5 + Math.min(6, d / 30), r() * 6);
  }
  // the two pines that frame the bear's way in
  for (const [dx, dz, h] of [[-2.2, 1.4, 11], [2.4, 0.8, 10], [0.3, 4.2, 12.5], [4.6, 3.6, 11], [-1.6, 6.5, 12], [2.8, 7.4, 10.5]] as const) prop(b, {}, "pine", EDGE[0] + dx, 0, EDGE[2] + dz, h, dx);
  // a few bushes at the clearing edge
  for (let i = 0; i < 18; i++) { const a = r() * TAU, d = 12 + r() * 4; const x = Math.cos(a) * d, z = Math.sin(a) * d; if (z < 4 || Math.abs(x + 4) > 10) prop(b, {}, "plant_bush", x, 0, z, 0.9 + r() * 0.6, r() * 6); }

  // ---- mountains to +z, snow on top ----
  const rock = lam("mtnRock", () => ({ map: rep(rockTex(), 4, 2) })), snow = lam("mtnSnow", () => ({ color: "#f3f5fa" }));
  const peaks: [number, number, number, number][] = [[-560, 1150, 210, 380], [-160, 1350, 300, 470], [300, 1200, 240, 420], [700, 1450, 280, 460], [-1000, 1400, 250, 420], [1050, 1150, 190, 340], [60, 1700, 340, 560]];
  for (const [x, z, h, rad] of peaks) {
    b.add(new THREE.ConeGeometry(rad, h, 28, 1, true), rock, M4(x, h / 2 - 2, z, x));
    b.add(new THREE.ConeGeometry(rad * 0.3, h * 0.3, 28, 1, true), snow, M4(x, h - h * 0.15 - 1, z, x));
  }
  b.build(root);
  setSight([]);
  // ember glow (HDR -> bloom), separate so it never casts a shadow
  const glow = new THREE.Mesh(new THREE.SphereGeometry(0.2, 14, 10), new THREE.MeshBasicMaterial({ color: new THREE.Color(3.4, 1.5, 0.45) }));
  glow.position.set(FIRE[0], 0.1, FIRE[2]); glow.scale.set(1.2, 0.5, 1.2); root.add(glow);
  void CAMPER;
};
