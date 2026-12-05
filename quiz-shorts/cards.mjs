// Renders the illustrated "photo" cards for each option as PNGs (emoji scenes in Chromium).
// Usage: node cards.mjs <outDir>
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');
import fs from 'node:fs';
import path from 'node:path';

const W = 960, H = 560;
const out = process.argv[2] || 'build/cards';
fs.mkdirSync(out, { recursive: true });

// e(emoji, x%, y%, sizePx, rotateDeg, extra css)
const e = (ch, x, y, s, r = 0, css = '') => ({ ch, x, y, s, r, css });

const stars = (n, seed = 1) => {
  let t = seed, a = [];
  const rnd = () => ((t = (t * 9301 + 49297) % 233280) / 233280);
  for (let i = 0; i < n; i++) a.push(`radial-gradient(circle at ${rnd() * 100}% ${rnd() * 100}%, rgba(255,255,255,${0.5 + rnd() * 0.5}) 0 ${1 + rnd() * 2}px, transparent ${2 + rnd() * 2}px)`);
  return a.join(',');
};
const bubbles = (n, seed = 3) => {
  let t = seed, a = [];
  const rnd = () => ((t = (t * 9301 + 49297) % 233280) / 233280);
  for (let i = 0; i < n; i++) { const r = 4 + rnd() * 12; a.push(`radial-gradient(circle at ${rnd() * 100}% ${rnd() * 100}%, rgba(255,255,255,0) ${r - 2}px, rgba(255,255,255,.55) ${r - 1}px, rgba(255,255,255,0) ${r}px)`); }
  return a.join(',');
};

const cards = {
  doctor: {
    bg: 'linear-gradient(180deg,#e8fbff 0%,#bfeaf5 60%,#9fd8e6 100%)',
    deco: `<div style="position:absolute;left:0;right:0;bottom:0;height:22%;background:#e9f1f4;border-top:6px solid #c9dce3"></div>
           <div style="position:absolute;right:6%;top:9%;width:150px;height:150px;border-radius:24px;background:#fff;box-shadow:0 8px 24px #0002;display:flex;align-items:center;justify-content:center"><div style="width:96px;height:30px;background:#ff3b4f;position:absolute;border-radius:6px"></div><div style="width:30px;height:96px;background:#ff3b4f;position:absolute;border-radius:6px"></div></div>`,
    em: [e('🏥', 14, 30, 150, -4), e('🧑‍⚕️', 48, 58, 330), e('🩺', 78, 72, 140, 18), e('💊', 20, 80, 90, -25), e('💉', 86, 46, 80, 30)],
  },
  pilot: {
    bg: 'linear-gradient(180deg,#2f8cff 0%,#7cc4ff 55%,#cfeaff 100%)',
    deco: `<div style="position:absolute;inset:0;background:radial-gradient(ellipse 220px 60px at 18% 78%,#fff 60%,transparent 62%),radial-gradient(ellipse 160px 46px at 85% 85%,#fff 60%,transparent 62%),radial-gradient(ellipse 120px 34px at 70% 20%,#ffffffcc 60%,transparent 62%)"></div>
           <div style="position:absolute;right:-60px;top:-60px;width:220px;height:220px;border-radius:50%;background:radial-gradient(circle,#fff6b0 0,#ffd84a 45%,#ffd84a00 70%)"></div>`,
    em: [e('✈️', 76, 38, 230, -12), e('🧑‍✈️', 32, 60, 320), e('☁️', 12, 22, 110), e('☁️', 58, 82, 120)],
  },
  astronaut: {
    bg: `${stars(90, 7)}, radial-gradient(circle at 70% 30%, #3b2a8a 0%, #120a3a 55%, #05030f 100%)`,
    deco: `<div style="position:absolute;left:-120px;bottom:-260px;width:520px;height:520px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#d9d9e8,#8d8da6 60%,#55556d);box-shadow:inset -30px -20px 60px #0008"></div>`,
    em: [e('🧑‍🚀', 50, 52, 320, -10), e('🪐', 84, 24, 150, 10), e('🚀', 16, 26, 130, 35), e('🌍', 86, 78, 110), e('⭐', 62, 14, 50), e('🛰️', 30, 84, 80, -20)],
  },
  diver: {
    bg: `${bubbles(26, 11)}, linear-gradient(180deg,#1aa6d6 0%,#0b5f9e 55%,#062f5c 100%)`,
    deco: `<div style="position:absolute;inset:0;background:repeating-linear-gradient(100deg,rgba(255,255,255,.07) 0 30px,transparent 30px 90px);mask:linear-gradient(180deg,#000,transparent 70%);-webkit-mask:linear-gradient(180deg,#000,transparent 70%)"></div>
           <div style="position:absolute;left:0;right:0;bottom:0;height:16%;background:linear-gradient(180deg,#d8b46a,#a57f3b);border-radius:50% 50% 0 0/40% 40% 0 0"></div>`,
    em: [e('🤿', 46, 46, 280, -15), e('🦈', 82, 30, 170, 0, 'transform:scaleX(-1)'), e('🐠', 18, 30, 110), e('🐙', 22, 78, 130), e('🐡', 80, 76, 100), e('🫧', 58, 18, 70)],
  },
  chef: {
    bg: 'linear-gradient(180deg,#ffe8c2 0%,#ffcf8a 60%,#f2a95c 100%)',
    deco: `<div style="position:absolute;inset:0 0 34% 0;background:repeating-linear-gradient(0deg,#ffffff55 0 2px,transparent 2px 70px),repeating-linear-gradient(90deg,#ffffff55 0 2px,transparent 2px 70px)"></div>
           <div style="position:absolute;left:0;right:0;bottom:0;height:34%;background:linear-gradient(180deg,#9b6a3d,#6d4524);border-top:10px solid #c48b55"></div>`,
    em: [e('🧑‍🍳', 46, 50, 320), e('🍳', 16, 76, 140, -10), e('🍝', 82, 76, 130), e('🔥', 16, 56, 90), e('🥖', 84, 34, 110, 30), e('🧂', 66, 82, 70)],
  },
  firefighter: {
    bg: 'linear-gradient(180deg,#2b1408 0%,#8a2a0a 45%,#ff7b1c 100%)',
    deco: `<div style="position:absolute;left:0;right:0;bottom:0;height:40%;background:radial-gradient(ellipse at 50% 120%,#ffd24a 0,#ff7b1c 40%,transparent 70%)"></div>`,
    em: [e('🧑‍🚒', 40, 52, 320), e('🚒', 80, 74, 190, 0, 'transform:scaleX(-1)'), e('🔥', 82, 30, 140), e('🔥', 12, 74, 120), e('🧯', 14, 32, 100, -10), e('💦', 64, 22, 90)],
  },
  gamedev: {
    bg: 'linear-gradient(135deg,#1b0638 0%,#4b0f8a 50%,#0f3a8a 100%)',
    deco: `<div style="position:absolute;inset:0;background:repeating-linear-gradient(0deg,#ffffff0d 0 2px,transparent 2px 6px)"></div>
           <div style="position:absolute;left:0;right:0;bottom:0;height:30%;background:linear-gradient(transparent,#ff3df066),repeating-linear-gradient(90deg,#ff3df0aa 0 2px,transparent 2px 80px);"></div>`,
    em: [e('🧑‍💻', 46, 56, 310), e('🎮', 82, 70, 150, 15), e('👾', 16, 30, 120), e('🕹️', 16, 76, 110), e('💻', 82, 28, 110), e('⚡', 62, 16, 70)],
  },
  athlete: {
    bg: 'linear-gradient(180deg,#0b2a5c 0%,#1e5bb8 40%,#2a8a3a 40.5%,#1f6d2c 100%)',
    deco: `<div style="position:absolute;left:0;right:0;top:40%;bottom:0;background:repeating-linear-gradient(90deg,#ffffff10 0 80px,transparent 80px 160px)"></div>
           <div style="position:absolute;left:8%;top:8%;width:60px;height:60px;border-radius:50%;background:#fff;box-shadow:0 0 60px 30px #ffffff88"></div><div style="position:absolute;right:8%;top:8%;width:60px;height:60px;border-radius:50%;background:#fff;box-shadow:0 0 60px 30px #ffffff88"></div>`,
    em: [e('⛹️', 34, 54, 300), e('🏆', 80, 40, 170), e('⚽', 70, 82, 100), e('🏀', 14, 82, 90), e('🥇', 86, 80, 90)],
  },
  toilet: {
    bg: 'linear-gradient(180deg,#e8eef2 0%,#cfd9df 100%)',
    deco: `<div style="position:absolute;inset:0 0 25% 0;background:repeating-linear-gradient(0deg,#b7c4cc 0 3px,transparent 3px 90px),repeating-linear-gradient(90deg,#b7c4cc 0 3px,transparent 3px 90px);opacity:.6"></div>
           <div style="position:absolute;left:0;right:0;bottom:0;height:25%;background:repeating-conic-gradient(#d9e2e7 0 25%,#aebcc4 0 50%) 0 0/70px 70px"></div>`,
    em: [e('🚽', 50, 56, 300), e('🪠', 16, 50, 160, -15), e('🧻', 84, 62, 140), e('🤢', 82, 22, 110), e('🪳', 26, 86, 70, 30), e('🧽', 66, 86, 70)],
  },
  like: {
    bg: 'linear-gradient(180deg,#1576ea,#0f5fc4)',
    deco: `<div style="position:absolute;left:50%;top:48%;transform:translate(-50%,-50%);width:430px;height:330px;border-radius:70px;background:linear-gradient(180deg,#9b8cff,#6a4cf0);box-shadow:0 18px 0 #4a2fc4,0 30px 50px #0005"></div>
           <div style="position:absolute;left:50%;top:79%;transform:translate(-50%,-50%) rotate(45deg);width:80px;height:80px;background:#4a2fc4;border-radius:12px"></div>`,
    em: [e('👍', 50, 48, 240)],
  },
  teacher: {
    bg: 'linear-gradient(180deg,#f6e3c4 0%,#ecd2a6 100%)',
    deco: `<div style="position:absolute;left:6%;right:6%;top:8%;height:58%;background:#2f5d3a;border:16px solid #8a5a2b;border-radius:8px;box-shadow:0 10px 20px #0003"></div>
           <div style="position:absolute;left:14%;top:18%;font:700 54px 'Comic Sans MS',cursive;color:#ffffffdd">A + B = C</div><div style="position:absolute;left:56%;top:40%;font:700 44px 'Comic Sans MS',cursive;color:#ffffffaa">2 × 3 = 6</div>`,
    em: [e('🧑‍🏫', 50, 64, 300), e('📚', 14, 80, 130), e('🍎', 86, 82, 110), e('✏️', 84, 22, 90, 40), e('🎓', 80, 56, 90)],
  },
  police: {
    bg: 'linear-gradient(180deg,#0a1633 0%,#1c2f63 60%,#2b2b35 100%)',
    deco: `<div style="position:absolute;inset:0;background:radial-gradient(circle at 10% 20%,#ff2a2a88 0,transparent 35%),radial-gradient(circle at 90% 20%,#2a6bff99 0,transparent 35%)"></div>
           <div style="position:absolute;left:0;right:0;bottom:0;height:22%;background:#2b2b35;border-top:4px dashed #ffd84a99"></div>`,
    em: [e('👮', 40, 54, 320), e('🚓', 80, 76, 190), e('🚨', 82, 30, 120), e('🕵️', 14, 30, 90), e('🔦', 14, 78, 90, -20)],
  },
  artist: {
    bg: 'linear-gradient(135deg,#ffd6e8 0%,#fff1c9 50%,#c9f0ff 100%)',
    deco: `<div style="position:absolute;inset:0;background:radial-gradient(circle at 18% 22%,#ff5fa255 0 60px,transparent 62px),radial-gradient(circle at 80% 80%,#4fc3ff55 0 80px,transparent 82px),radial-gradient(circle at 70% 18%,#ffd84a66 0 50px,transparent 52px),radial-gradient(circle at 25% 85%,#7ee08a66 0 70px,transparent 72px)"></div>`,
    em: [e('🧑‍🎨', 44, 54, 320), e('🎨', 82, 70, 160, -10), e('🖼️', 82, 28, 140, 8), e('🖌️', 14, 30, 110, -30), e('✨', 16, 78, 80)],
  },
  scientist: {
    bg: 'linear-gradient(180deg,#dffbf6 0%,#a8ecdf 100%)',
    deco: `<div style="position:absolute;inset:0;background:repeating-linear-gradient(60deg,#00000008 0 2px,transparent 2px 40px),repeating-linear-gradient(-60deg,#00000008 0 2px,transparent 2px 40px)"></div>
           <div style="position:absolute;left:0;right:0;bottom:0;height:24%;background:linear-gradient(180deg,#f2f6f7,#cfd8db);border-top:8px solid #9fb0b5"></div>`,
    em: [e('🧑‍🔬', 46, 54, 320), e('🧪', 16, 72, 130, -10), e('🔬', 82, 66, 150), e('🧬', 84, 24, 110, 20), e('⚗️', 16, 30, 100), e('💥', 64, 18, 70)],
  },
  youtuber: {
    bg: 'linear-gradient(135deg,#ff2b2b 0%,#ff6a3d 100%)',
    deco: `<div style="position:absolute;right:6%;top:10%;padding:8px 22px;border-radius:12px;background:#fff;color:#ff2b2b;font:900 46px Inter,sans-serif;box-shadow:0 10px 24px #0004">● LIVE</div>
           <div style="position:absolute;left:6%;bottom:8%;padding:10px 26px;border-radius:40px;background:#000a;color:#fff;font:800 40px Inter,sans-serif">1.2M views</div>`,
    em: [e('🤳', 40, 52, 310), e('🎥', 82, 70, 150), e('👍', 16, 26, 100, -15), e('🔔', 86, 46, 70, 15), e('💰', 66, 86, 80)],
  },
  moviestar: {
    bg: 'radial-gradient(circle at 50% 30%,#ffe39a 0,#d4a017 35%,#5a1a1a 75%,#2a0808 100%)',
    deco: `<div style="position:absolute;left:0;right:0;bottom:0;height:20%;background:linear-gradient(180deg,#c0182a,#7a0c18)"></div>
           <div style="position:absolute;left:0;top:0;bottom:0;width:12%;background:repeating-linear-gradient(90deg,#8a0f1f 0 18px,#b0172b 18px 36px)"></div><div style="position:absolute;right:0;top:0;bottom:0;width:12%;background:repeating-linear-gradient(90deg,#8a0f1f 0 18px,#b0172b 18px 36px)"></div>`,
    em: [e('😎', 46, 48, 260), e('🎬', 22, 76, 130, -10), e('🏆', 76, 70, 150), e('📸', 24, 26, 100, -10), e('🌟', 76, 22, 110), e('🎞️', 52, 86, 80)],
  },
};

const html = (c) => `<!doctype html><html><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;background:transparent}
.card{position:relative;width:${W}px;height:${H}px;overflow:hidden;background:${c.bg};border-radius:0}
.em{position:absolute;font-family:'Noto Color Emoji';line-height:1;filter:drop-shadow(0 10px 10px rgba(0,0,0,.28))}
.vig{position:absolute;inset:0;box-shadow:inset 0 0 120px rgba(0,0,0,.25)}
</style></head><body><div class="card">${c.deco}
${c.em.map(m => `<div class="em" style="left:${m.x}%;top:${m.y}%;font-size:${m.s}px;transform:translate(-50%,-50%) rotate(${m.r}deg);${m.css ? '' : ''}"><span style="display:inline-block;${m.css}">${m.ch}</span></div>`).join('\n')}
<div class="vig"></div></div></body></html>`;

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
const only = process.argv[3];
for (const [name, c] of Object.entries(cards)) {
  if (only && name !== only) continue;
  await page.setContent(html(c));
  await page.waitForTimeout(80);
  await page.locator('.card').screenshot({ path: path.join(out, `${name}.png`) });
  console.log('card', name);
}
await browser.close();
