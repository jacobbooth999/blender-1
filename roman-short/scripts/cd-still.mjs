// usage: node scripts/cd-still.mjs <out.png> [frame]
import { bundle } from "@remotion/bundler";
import { renderStill, selectComposition } from "@remotion/renderer";
import path from "node:path";
const [out, frame = "0"] = process.argv.slice(2);
const browserExecutable = "/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell";
const chromiumOptions = { gl: process.env.GL || "swangle" };
const serveUrl = await bundle({ entryPoint: path.resolve("src/index.ts"), publicDir: path.resolve("public") });
const composition = await selectComposition({ serveUrl, id: "SpinningCD", browserExecutable, chromiumOptions });
await renderStill({ composition, serveUrl, output: out, frame: Number(frame), browserExecutable, chromiumOptions, scale: 0.5 });
process.exit(0);
