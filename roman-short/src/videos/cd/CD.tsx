// Spinning CD in a clear mini jewel case, on the right of a pure black frame.
// Props: cover (file in public/, optional), artist (curved on the disc), credit (under the case).
import React, { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";

export type CDProps = { cover?: string; artist: string; credit: string; secondsPerTurn: number };
export const CD_FRAMES = 30 * 12;

const TEX = 1024;

// Placeholder cover when no image is given: soft abstract shapes.
function drawPlaceholder(g: CanvasRenderingContext2D) {
  const grd = g.createLinearGradient(0, 0, TEX, TEX);
  grd.addColorStop(0, "#d9d9d9"); grd.addColorStop(0.5, "#6b6b6b"); grd.addColorStop(1, "#f2f2f2");
  g.fillStyle = grd; g.fillRect(0, 0, TEX, TEX);
  for (let i = 0; i < 9; i++) {
    g.fillStyle = `rgba(${i % 2 ? 30 : 255},${i % 2 ? 30 : 255},${i % 2 ? 30 : 255},0.35)`;
    g.beginPath();
    g.ellipse(TEX * ((i * 0.37) % 1), TEX * ((i * 0.61) % 1), TEX * 0.25, TEX * 0.12, i, 0, Math.PI * 2);
    g.fill();
  }
}

function makeDiscTexture(cover: HTMLImageElement | null, artist: string) {
  const c = document.createElement("canvas"); c.width = c.height = TEX;
  const g = c.getContext("2d")!;
  const R = TEX / 2;
  g.save(); g.beginPath(); g.arc(R, R, R, 0, Math.PI * 2); g.clip();
  // chrome base: conic greys
  const con = g.createConicGradient(0.4, R, R);
  ["#f4f4f4", "#8a8a8a", "#ffffff", "#5c5c5c", "#e8e8e8", "#9a9a9a", "#ffffff", "#707070", "#f4f4f4"].forEach((col, i, a) => con.addColorStop(i / (a.length - 1), col));
  g.fillStyle = con; g.fillRect(0, 0, TEX, TEX);
  // cover art, desaturated, mixed in like a reflection
  g.globalAlpha = 0.75; g.filter = "grayscale(1) contrast(1.4)";
  if (cover) g.drawImage(cover, 0, 0, TEX, TEX); else drawPlaceholder(g);
  g.filter = "none"; g.globalAlpha = 1;
  // faint grooves
  for (let r = R * 0.3; r < R; r += 3) { g.strokeStyle = `rgba(255,255,255,${0.03 + 0.03 * Math.sin(r)})`; g.beginPath(); g.arc(R, R, r, 0, Math.PI * 2); g.stroke(); }
  // curved artist name in red
  const text = artist.toUpperCase();
  g.fillStyle = "#b8343a"; g.font = `900 ${TEX * 0.085}px Arial Black, Arial, sans-serif`; g.textAlign = "center"; g.textBaseline = "middle";
  const rr = R * 0.7, span = Math.min(Math.PI * 1.1, text.length * 0.13);
  for (let i = 0; i < text.length; i++) {
    const a = -Math.PI / 2 - span / 2 + (span * (i + 0.5)) / text.length;
    g.save(); g.translate(R + Math.cos(a) * rr, R + Math.sin(a) * rr); g.rotate(a + Math.PI / 2); g.fillText(text[i], 0, 0); g.restore();
  }
  // clear hub ring + hole
  g.fillStyle = "rgba(200,200,200,0.6)"; g.beginPath(); g.arc(R, R, R * 0.3, 0, Math.PI * 2); g.fill();
  g.strokeStyle = "rgba(255,255,255,0.8)"; g.lineWidth = 4;
  [0.3, 0.22].forEach((k) => { g.beginPath(); g.arc(R, R, R * k, 0, Math.PI * 2); g.stroke(); });
  g.globalCompositeOperation = "destination-out"; g.beginPath(); g.arc(R, R, R * 0.15, 0, Math.PI * 2); g.fill();
  g.restore();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return t;
}

const Env: React.FC = () => {
  const { gl, scene } = useThree();
  useEffect(() => {
    const pm = new THREE.PMREMGenerator(gl);
    const env = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environment = env; scene.background = new THREE.Color("#000");
    return () => { env.dispose(); pm.dispose(); };
  }, [gl, scene]);
  return null;
};

// One bar of the clear case frame.
const Bar: React.FC<{ p: [number, number, number]; s: [number, number, number] }> = ({ p, s }) => (
  <mesh position={p}>
    <boxGeometry args={s} />
    <meshPhysicalMaterial color="#ffffff" metalness={0} roughness={0.05} emissive="#9a9a9a" transparent opacity={0.7} clearcoat={1} envMapIntensity={3} />
  </mesh>
);

const Case: React.FC = () => {
  const W = 3.2, H = 3.2, D = 0.28, t = 0.07;
  const edges = useMemo(() => new THREE.EdgesGeometry(new THREE.BoxGeometry(W, H, D)), []);
  return (
    <group>
      {/* front + back panels */}
      {[D / 2, -D / 2].map((z) => (
        <mesh key={z} position={[0, 0, z]}>
          <boxGeometry args={[W, H, 0.02]} />
          <meshPhysicalMaterial color="#ffffff" roughness={0.02} metalness={0} transparent opacity={0.025} clearcoat={1} envMapIntensity={0.4} depthWrite={false} />
        </mesh>
      ))}
      {/* side walls and inner ridges */}
      <Bar p={[-W / 2 + t / 2, 0, 0]} s={[t, H, D]} />
      <Bar p={[W / 2 - t / 2, 0, 0]} s={[t, H, D]} />
      <Bar p={[0, H / 2 - t / 2, 0]} s={[W, t, D]} />
      <Bar p={[0, -H / 2 + t / 2, 0]} s={[W, t, D]} />
      <Bar p={[-W / 2 + 0.22, 0, 0]} s={[0.04, H * 0.9, D * 0.8]} />
      <Bar p={[-W / 2 + 0.12, H * 0.28, D / 2]} s={[0.12, 0.35, 0.03]} />
      <Bar p={[-W / 2 + 0.12, -H * 0.28, D / 2]} s={[0.12, 0.35, 0.03]} />
      <Bar p={[W / 2 - 0.1, H / 2 - 0.1, D / 2]} s={[0.16, 0.16, 0.03]} />
      <Bar p={[W / 2 - 0.1, -H / 2 + 0.1, D / 2]} s={[0.16, 0.16, 0.03]} />
      {/* bright edge highlights */}
      <lineSegments geometry={edges}>
        <lineBasicMaterial color="#ffffff" transparent opacity={0.9} />
      </lineSegments>
    </group>
  );
};

const Disc: React.FC<{ tex: THREE.Texture; angle: number }> = ({ tex, angle }) => {
  const r = 1.38;
  return (
    <group position={[0.12, 0, 0]} rotation={[Math.PI / 2, 0, 0]}>
      <group rotation={[0, angle, 0]}>
        <mesh>
          <cylinderGeometry args={[r, r, 0.025, 128, 1, true]} />
          <meshStandardMaterial color="#cccccc" metalness={1} roughness={0.2} />
        </mesh>
        {/* top face: front of the disc */}
        <mesh position={[0, 0.013, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry args={[r * 0.15, r, 128, 1]} />
          <meshStandardMaterial map={tex} metalness={0.85} roughness={0.18} envMapIntensity={1.6} transparent side={THREE.DoubleSide} />
        </mesh>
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
  const tex = useMemo(() => makeDiscTexture(img, artist), [img, artist]);

  const t = frame / fps;
  const angle = -(t / secondsPerTurn) * Math.PI * 2;
  const tiltY = -0.32 + Math.sin(t * 0.9) * 0.08; // turned slightly toward the centre of the frame
  const tiltX = Math.sin(t * 0.7) * 0.06;
  const bob = Math.sin(t * 1.1) * 0.04;

  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <ThreeCanvas width={width} height={height} camera={{ position: [0, 0, 10], fov: 30 }} gl={{ antialias: true, toneMapping: THREE.ACESFilmicToneMapping }}>
        <Env />
        <ambientLight intensity={0.15} />
        <directionalLight position={[-4, 5, 6]} intensity={2.2} />
        <pointLight position={[6, -2, 4]} intensity={20} />
        <group position={[2.55, bob, 0]} rotation={[tiltX, tiltY, 0]}>
          <Case />
          <Disc tex={tex} angle={angle} />
        </group>
      </ThreeCanvas>
      <div style={{ position: "absolute", left: width * 0.768, top: height * 0.835, transform: "translateX(-50%)", color: "#ddd", fontFamily: "Georgia, serif", fontStyle: "italic", fontWeight: 700, fontSize: height * 0.028 }}>{credit}</div>
    </AbsoluteFill>
  );
};
