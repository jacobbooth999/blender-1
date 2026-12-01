#!/usr/bin/env node
// Renders a THE HITMAN scene: loads the KazChart engine page from the installed
// skill, injects ext.js, then draws frames with Playwright and encodes with ffmpeg.
//   node render.mjs scene.json out.mp4 [--scale 0.5] [--from s] [--to s] [--audio mix.wav]
//   node render.mjs scene.json sheet.png --contact        one still per shot, tiled
//   node render.mjs scene.json dir --at 1.5,7.2,...       stills at given times
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const { chromium } = createRequire(import.meta.url)('playwright');
const here = path.dirname(fileURLToPath(import.meta.url));
const skill = process.env.KAZCHART_DIR || path.join(here, '..', '.claude', 'skills', 'kazchart-skill');
const args = process.argv.slice(2);
const flag = (n, d) => { const i = args.indexOf('--' + n); return i < 0 ? d : (args[i + 1] && !args[i + 1].startsWith('--') ? args[i + 1] : true); };
const [specPath, outPath] = args;
if (!specPath || !outPath) { console.error('usage: render.mjs scene.json out.mp4|sheet.png|dir [--contact|--at t,..] [--scale s] [--from s] [--to s] [--audio f]'); process.exit(1); }
if (!fs.existsSync(path.join(skill, 'engine', 'index.html'))) { console.error('KazChart skill not found at ' + skill + ' (set KAZCHART_DIR)'); process.exit(1); }

const spec = JSON.parse(fs.readFileSync(specPath, 'utf8'));
const scale = +flag('scale', 1), fps = +flag('fps', spec.fps || 30);
const W = Math.round(1920 * scale / 2) * 2, H = Math.round(1080 * scale / 2) * 2;
spec.width = W; spec.height = H;
const total = spec.shots.at(-1).end;

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: W, height: H } });
await page.goto(pathToFileURL(path.join(skill, 'engine', 'index.html')).href);
await page.addScriptTag({ path: path.join(here, 'ext.js') });
await page.evaluate(() => document.fonts.ready);
await page.evaluate(s => { window.__spec = s; }, spec);
const shoot = async (t, type = 'jpeg') => { await page.evaluate(t => window.KZ.render(window.__spec, t), t); return page.screenshot(type === 'png' ? { type } : { type, quality: 92 }); };
const ff = (argv, feed) => new Promise((res, rej) => {
  const p = spawn('ffmpeg', ['-y', '-v', 'error', ...argv], { stdio: [feed ? 'pipe' : 'ignore', 'inherit', 'inherit'] });
  p.on('close', c => c ? rej(new Error('ffmpeg exit ' + c)) : res()); if (feed) feed(p.stdin);
});

if (flag('at', false)) {
  fs.mkdirSync(outPath, { recursive: true });
  for (const t of String(flag('at')).split(',').map(Number)) fs.writeFileSync(path.join(outPath, `t${t.toFixed(2).padStart(6, '0')}.png`), await shoot(t, 'png'));
} else if (flag('contact', false)) {
  const dir = fs.mkdtempSync(path.join(path.dirname(path.resolve(outPath)), '.kz-'));
  const pick = +flag('pick', 0.6);
  for (const [i, s] of spec.shots.entries()) fs.writeFileSync(path.join(dir, `f${String(i).padStart(3, '0')}.jpg`), await shoot(s.start + (s.end - s.start) * pick));
  const cols = Math.min(5, spec.shots.length), rows = Math.ceil(spec.shots.length / cols);
  await ff(['-i', path.join(dir, 'f%03d.jpg'), '-vf', `scale=384:-1,tile=${cols}x${rows}:padding=4`, '-frames:v', '1', outPath]);
  fs.rmSync(dir, { recursive: true });
} else {
  const from = +flag('from', 0), to = Math.min(+flag('to', total), total), frames = Math.round((to - from) * fps);
  const silent = outPath.replace(/\.mp4$/, '') + '.silent.mp4';
  await ff(['-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', silent], async stdin => {
    for (let f = 0; f < frames; f++) {
      const buf = await shoot(from + f / fps);
      if (!stdin.write(buf)) await new Promise(r => stdin.once('drain', r));
      if (f % (fps * 5) === 0) process.stdout.write(`frame ${f}/${frames}\n`);
    }
    stdin.end();
  });
  const audio = flag('audio', false);
  if (audio) {
    await ff(['-i', silent, '-ss', String(from), '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', outPath]);
    fs.rmSync(silent);
  } else fs.renameSync(silent, outPath);
}
await browser.close();
console.log('wrote', outPath);
