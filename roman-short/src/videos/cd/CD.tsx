// Realistic spinning CD in a clear mini jewel case, on the right of a pure black frame.
// Props: cover (file in public/, optional), artist (printed curved on the disc), credit (under the case).
import React, { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { EffectComposer } from "@react-three/postprocessing";
import { BlendFunction, BloomEffect, ToneMappingEffect, ToneMappingMode } from "postprocessing";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";

export type CDProps = { cover?: string; artist: string; credit: string; secondsPerTurn: number };
export const LOOP = 12; // seconds; the clip is one seamless loop
export const CD_FRAMES = 30 * LOOP;

const TEX = 1024;
// Real CD proportions, as a fraction of the outer radius (60 mm).
const HOLE = 0.125, HUB = 0.38, DATA_OUT = 0.97;
const R = 1.38; // disc radius in scene units
const DISC_T = 0.028; // 1.2 mm thick

// ---------- textures ----------

function drawPlaceholder(g: CanvasRenderingContext2D) {
  const grd = g.createLinearGradient(0, 0, TEX, TEX);
  grd.addColorStop(0, "#e0e0e0"); grd.addColorStop(0.5, "#505050"); grd.addColorStop(1, "#f2f2f2");
  g.fillStyle = grd; g.fillRect(0, 0, TEX, TEX);
  for (let i = 0; i < 9; i++) {
    const v = i % 2 ? 20 : 250;
    g.fillStyle = `rgba(${v},${v},${v},0.45)`;
    g.beginPath();
    g.ellipse(TEX * ((i * 0.37) % 1), TEX * ((i * 0.61) % 1), TEX * 0.25, TEX * 0.12, i, 0, Math.PI * 2);
    g.fill();
  }
}

// Label print baked into the disc surface. Dark parts of the art become matte ink, light parts stay bare mirror.
// Textures map onto the data ring, whose UV box spans the ring's outer radius (DATA_OUT).
function makeSurfaceTextures(cover: HTMLImageElement | null, artist: string) {
  const C = TEX / 2, U = C / DATA_OUT; // U = canvas pixels per disc radius
  const art = document.createElement("canvas"); art.width = art.height = TEX;
  const ag = art.getContext("2d")!;
  ag.filter = "grayscale(1) contrast(1.3)";
  const o = C - U; // art covers the full disc
  if (cover) ag.drawImage(cover, o, o, 2 * U, 2 * U); else { ag.translate(o, o); ag.scale((2 * U) / TEX, (2 * U) / TEX); drawPlaceholder(ag); ag.setTransform(1, 0, 0, 1, 0, 0); }
  ag.filter = "none";
  // artist name in red, printed solid
  const text = artist.toUpperCase();
  ag.fillStyle = "#a8282f"; ag.font = `900 ${U * 0.16}px Arial Black, Arial, sans-serif`; ag.textAlign = "center"; ag.textBaseline = "middle";
  const rr = U * 0.78, step = 0.13, span = step * text.length;
  for (let i = 0; i < text.length; i++) {
    const an = -Math.PI / 2 - span / 2 + step * (i + 0.5);
    ag.save(); ag.translate(C + Math.cos(an) * rr, C + Math.sin(an) * rr); ag.rotate(an + Math.PI / 2); ag.fillText(text[i], 0, 0); ag.restore();
  }
  const src = ag.getImageData(0, 0, TEX, TEX).data;
  const col = document.createElement("canvas"); col.width = col.height = TEX;
  const orm = document.createElement("canvas"); orm.width = orm.height = TEX;
  const cg = col.getContext("2d")!, og = orm.getContext("2d")!;
  const ci = cg.createImageData(TEX, TEX), oi = og.createImageData(TEX, TEX);
  const cd = ci.data, od = oi.data;
  for (let y = 0; y < TEX; y++) for (let x = 0; x < TEX; x++) {
    const i = (y * TEX + x) * 4;
    const r = src[i], g = src[i + 1], b = src[i + 2];
    const red = r > 120 && g < 90; // the artist text
    const lum = (r + g + b) / 765;
    const ink = red ? 1 : Math.pow(1 - lum, 1.5) * 0.75; // 0 = bare mirror, 1 = full ink
    const silver = 222;
    const ir = red ? r : 20, ig = red ? g : 20, ib = red ? b : 22;
    cd[i] = silver + (ir - silver) * ink; cd[i + 1] = silver + (ig - silver) * ink; cd[i + 2] = silver + (ib - silver) * ink; cd[i + 3] = 255;
    // groove roughness on the mirror, matte on ink
    const rad = Math.hypot(x - C, y - C);
    const groove = 0.09 + 0.02 * Math.sin(rad * 0.9);
    od[i] = 255; od[i + 1] = (groove + (0.5 - groove) * ink) * 255; od[i + 2] = (1 - ink) * 255; od[i + 3] = 255;
  }
  cg.putImageData(ci, 0, 0); og.putImageData(oi, 0, 0);
  const color = new THREE.CanvasTexture(col); color.colorSpace = THREE.SRGBColorSpace; color.anisotropy = 8;
  const ormT = new THREE.CanvasTexture(orm); ormT.colorSpace = THREE.NoColorSpace; ormT.anisotropy = 8;
  return { color, orm: ormT };
}

// Anisotropy direction map: the pits run in circles, so highlights stretch into a radial streak.
function makeAnisoTexture() {
  const N = 512;
  const c = document.createElement("canvas"); c.width = c.height = N;
  const g = c.getContext("2d")!;
  const img = g.createImageData(N, N); const d = img.data;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const u = (x + 0.5) / N - 0.5, v = 0.5 - (y + 0.5) / N; // texture is flipped on upload
    const th = Math.atan2(v, u);
    const i = (y * N + x) * 4;
    d[i] = (-Math.sin(th) * 0.5 + 0.5) * 255;
    d[i + 1] = (Math.cos(th) * 0.5 + 0.5) * 255;
    d[i + 2] = 255; d[i + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.NoColorSpace;
  return t;
}

// ---------- studio environment (softboxes on black) ----------

const Studio: React.FC = () => {
  const { gl, scene } = useThree();
  useEffect(() => {
    const env = new THREE.Scene();
    env.background = new THREE.Color(0, 0, 0);
    const box = (w: number, h: number, pos: [number, number, number], lum: number, roll = 0) => {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(lum, lum, lum), side: THREE.DoubleSide }));
      m.position.set(...pos); m.lookAt(0, 0, 0); m.rotateZ(roll); env.add(m);
    };
    box(2.6, 2.6, [-3.4, 4.2, 10], 14);   // small hot key: a spot on the glass, a long radial streak on the disc
    box(1.5, 2, [5, -3, 10], 9);   // second small key, lower right
    box(16, 12, [1, 0, 13], 0.35);  // broad soft front fill (gives the mirror its base brightness)
    box(1.5, 12, [10, 0, 1], 6);    // tall strip, right (edge highlights)
    box(14, 1.2, [0, 10, 0.5], 6);   // grazing strips in the case's plane: bevelled edges glint
    box(14, 1.2, [0, -10, 0.5], 3);
    box(1.2, 14, [-10, 0, 0.5], 5);
    box(0.5, 16, [-3.6, -1.2, 11.4], 1.6, 0.5); // faint diagonal sheen across the lid
    box(4, 4, [4, 5, -8], 3);      // rim from behind
    box(40, 40, [0, 0, -16], 0.06);
    const pm = new THREE.PMREMGenerator(gl);
    const tex = pm.fromScene(env, 0.02).texture;
    scene.environment = tex; scene.background = new THREE.Color("#000");
    return () => { tex.dispose(); pm.dispose(); };
  }, [gl, scene]);
  return null;
};

// ---------- materials ----------

function useMaterials(surf: { color: THREE.Texture; orm: THREE.Texture }) {
  return useMemo(() => {
    const plastic = new THREE.MeshPhysicalMaterial({
      color: "#ffffff", metalness: 0, roughness: 0.04, transmission: 1, thickness: 0.08, ior: 1.57,
      specularIntensity: 1, envMapIntensity: 1.4, attenuationColor: new THREE.Color("#e8f2f2"), attenuationDistance: 2,
    });
    const poly = new THREE.MeshPhysicalMaterial({ // clear polycarbonate of the disc hub and rim
      color: "#ffffff", metalness: 0, roughness: 0.06, transmission: 1, thickness: DISC_T, ior: 1.58, envMapIntensity: 1.2, side: THREE.DoubleSide,
    });
    const mirror = new THREE.MeshPhysicalMaterial({
      map: surf.color, metalness: 1, roughness: 1, metalnessMap: surf.orm, roughnessMap: surf.orm,
      anisotropy: 0.85, anisotropyMap: makeAnisoTexture(),
      iridescence: 1, iridescenceIOR: 1.8, iridescenceThicknessRange: [380, 1100],
      envMapIntensity: 1.5, side: THREE.DoubleSide,
    });
    const ring = new THREE.MeshPhysicalMaterial({ color: "#d9dadc", metalness: 1, roughness: 0.2, envMapIntensity: 1.5 });
    return { plastic, poly, mirror, ring };
  }, [surf]);
}

// ---------- disc ----------

const Disc: React.FC<{ m: ReturnType<typeof useMaterials>; angle: number }> = ({ m, angle }) => {
  const top = DISC_T / 2;
  return (
    <group rotation={[Math.PI / 2, 0, 0]}>
      <group rotation={[0, angle, 0]}>
        {/* data area: mirror with the label printed on it */}
        <mesh position={[0, top - 0.004, 0]} rotation={[-Math.PI / 2, 0, 0]} material={m.mirror}>
          <ringGeometry args={[R * HUB, R * DATA_OUT, 256, 1]} />
        </mesh>
        {/* clear polycarbonate body: hub, rim, edges */}
        <mesh material={m.poly}>
          <cylinderGeometry args={[R, R, DISC_T, 256, 1, true]} />
        </mesh>
        <mesh material={m.poly}>
          <cylinderGeometry args={[R * HOLE, R * HOLE, DISC_T, 96, 1, true]} />
        </mesh>
        {[top, -top].map((y) => (
          <mesh key={y} position={[0, y, 0]} rotation={[-Math.PI / 2, 0, 0]} material={m.poly}>
            <ringGeometry args={[R * HOLE, R, 256, 1]} />
          </mesh>
        ))}
        {/* molded stacking ring */}
        <mesh position={[0, top, 0]} rotation={[Math.PI / 2, 0, 0]} material={m.poly}>
          <torusGeometry args={[R * 0.27, 0.008, 12, 128]} />
        </mesh>
        <mesh position={[0, top - 0.002, 0]} rotation={[-Math.PI / 2, 0, 0]} material={m.ring}>
          <ringGeometry args={[R * 0.3, R * 0.315, 128, 1]} />
        </mesh>
      </group>
    </group>
  );
};

// ---------- case ----------

const RBox: React.FC<{ s: [number, number, number]; p?: [number, number, number]; r?: number; mat: THREE.Material }> = ({ s, p = [0, 0, 0], r = 0.024, mat }) => {
  const geo = useMemo(() => new RoundedBoxGeometry(s[0], s[1], s[2], 4, Math.min(r, Math.min(...s) / 2 - 0.001)), [s[0], s[1], s[2], r]);
  return <mesh geometry={geo} position={p} material={mat} />;
};

const Case: React.FC<{ mat: THREE.Material }> = ({ mat }) => {
  const W = 3.3, H = 3.3, D = 0.3, wall = 0.05;
  const zBack = -D / 2, zFront = D / 2;
  const teeth = Array.from({ length: 12 }, (_, i) => (i / 12) * Math.PI * 2);
  return (
    <group>
      {/* tray (back) */}
      <RBox s={[W, H, 0.045]} p={[0, 0, zBack]} r={0.03} mat={mat} />
      {/* tray walls */}
      <RBox s={[wall, H, D * 0.75]} p={[W / 2 - wall / 2, 0, zBack + D * 0.37]} mat={mat} />
      <RBox s={[W, wall, D * 0.75]} p={[0, H / 2 - wall / 2, zBack + D * 0.37]} mat={mat} />
      <RBox s={[W, wall, D * 0.75]} p={[0, -H / 2 + wall / 2, zBack + D * 0.37]} mat={mat} />
      {/* left spine with hinge knuckles */}
      <RBox s={[0.12, H, D]} p={[-W / 2 + 0.06, 0, 0]} r={0.04} mat={mat} />
      {[H * 0.36, -H * 0.36].map((y) => (
        <mesh key={y} position={[-W / 2 + 0.06, y, zFront - 0.02]} rotation={[0, 0, 0]} material={mat}>
          <cylinderGeometry args={[0.06, 0.06, 0.42, 32]} />
        </mesh>
      ))}
      <RBox s={[0.035, H * 0.92, D * 0.7]} p={[-W / 2 + 0.24, 0, zBack + D * 0.37]} r={0.012} mat={mat} />
      {/* corner tabs */}
      {[[1, 1], [1, -1]].map(([sx, sy]) => (
        <RBox key={`${sx}${sy}`} s={[0.2, 0.2, 0.05]} p={[sx * (W / 2 - 0.13), sy * (H / 2 - 0.13), zFront - 0.04]} r={0.02} mat={mat} />
      ))}
      {/* spindle rosette that holds the disc */}
      <group position={[0.06, 0, zBack + 0.05]}>
        <mesh rotation={[Math.PI / 2, 0, 0]} material={mat}>
          <cylinderGeometry args={[R * 0.36, R * 0.38, 0.03, 96]} />
        </mesh>
        {teeth.map((a) => (
          <group key={a} rotation={[0, 0, a]}>
            <RBox s={[0.06, 0.13, 0.11]} p={[0, R * HOLE * 0.82, 0.06]} r={0.015} mat={mat} />
          </group>
        ))}
      </group>
      {/* front lid */}
      <RBox s={[W - 0.02, H - 0.02, 0.06]} p={[0, 0, zFront]} r={0.029} mat={mat} />
      <RBox s={[W - 0.2, 0.05, 0.08]} p={[0.06, H / 2 - 0.03, zFront - 0.05]} r={0.02} mat={mat} />
      <RBox s={[W - 0.2, 0.05, 0.08]} p={[0.06, -H / 2 + 0.03, zFront - 0.05]} r={0.02} mat={mat} />
    </group>
  );
};

// ---------- post ----------

const Post: React.FC = () => {
  const fx = useMemo(() => ({
    bloom: new BloomEffect({ blendFunction: BlendFunction.ADD, intensity: 0.4, luminanceThreshold: 0.9, luminanceSmoothing: 0.25, mipmapBlur: true, radius: 0.55 }),
    tone: new ToneMappingEffect({ mode: ToneMappingMode.NEUTRAL }),
  }), []);
  return (
    <EffectComposer multisampling={4}>
      <primitive object={fx.bloom} dispose={null} />
      <primitive object={fx.tone} dispose={null} />
    </EffectComposer>
  );
};

// ---------- video ----------

const Scene: React.FC<{ surf: { color: THREE.Texture; orm: THREE.Texture }; t: number; secondsPerTurn: number }> = ({ surf, t, secondsPerTurn }) => {
  const m = useMaterials(surf);
  // Every motion completes whole cycles in LOOP seconds, so the clip loops seamlessly.
  const w = (Math.PI * 2) / LOOP;
  const turns = Math.max(1, Math.round(LOOP / secondsPerTurn));
  const angle = -t * w * turns;
  const tiltY = -0.34 + Math.sin(t * w * 1) * 0.1;
  const tiltX = 0.05 + Math.sin(t * w * 1 + 1.3) * 0.06;
  const bob = Math.sin(t * w * 2) * 0.04;
  return (
    <group position={[2.55, bob, 0]} rotation={[tiltX, tiltY, 0]}>
      <Case mat={m.plastic} />
      <group position={[0.06, 0, -0.05]}>
        <Disc m={m} angle={angle} />
      </group>
    </group>
  );
};

export const CDVideo: React.FC<CDProps> = ({ cover, artist, credit, secondsPerTurn }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const [img, setImg] = useState<HTMLImageElement | null>(null);
  const [handle] = useState(() => (cover ? delayRender("cover") : null));
  useEffect(() => {
    if (!cover || handle === null) return;
    const im = new Image();
    im.onload = () => { setImg(im); continueRender(handle); };
    im.onerror = () => continueRender(handle);
    im.src = staticFile(cover);
  }, [cover, handle]);
  const surf = useMemo(() => makeSurfaceTextures(img, artist), [img, artist]);

  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <ThreeCanvas width={width} height={height} camera={{ position: [0, 0, 10], fov: 30 }} gl={{ antialias: false, toneMapping: THREE.NoToneMapping }}>
        <Studio />
        <directionalLight position={[-4, 5, 6]} intensity={1.2} />
        <Scene surf={surf} t={frame / fps} secondsPerTurn={secondsPerTurn} />
        <Post />
      </ThreeCanvas>
      <div style={{ position: "absolute", left: width * 0.768, top: height * 0.845, transform: "translateX(-50%)", color: "#d8d8d8", fontFamily: "Georgia, serif", fontStyle: "italic", fontWeight: 700, fontSize: height * 0.028 }}>{credit}</div>
    </AbsoluteFill>
  );
};
