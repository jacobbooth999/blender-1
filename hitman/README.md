# THE HITMAN

A ~93 s animated chase short in the KazChart "ink" style: a young man is pursued by a hitman through an underground station, a train, an escalator, city streets and an alley.

## Files
- `scene.json`: every shot, timed to the script (edit this to change timing, captions, positions)
- `ext.js`: extension for the KazChart engine. It adds city sets (corridor, stairs, platform, train, tunnel, metro map, escalator, street, alley, loading bay, van), the runner and hitman rigs, and a per-shot camera (`cam`, `shake`). Any number can be keyframed as `[[t, value], ...]`.
- `render.mjs`: renders the scene with the installed KazChart skill plus `ext.js`
- `audio/build_audio.py`: synthesizes the score and sound effects and mixes in the voice lines (`narr1_ryan.wav`, `hitman_line.wav`, made with Piper TTS)

## Render
Needs the KazChart skill at `.claude/skills/kazchart-skill` (or set `KAZCHART_DIR`), Node with Playwright, ffmpeg, and Python with numpy.

```bash
python3 hitman/audio/build_audio.py                                   # -> hitman/audio/mix.wav
node hitman/render.mjs hitman/scene.json hitman/out/sheet.png --contact
node hitman/render.mjs hitman/scene.json hitman/out/the-hitman.mp4 --audio hitman/audio/mix.wav
```
