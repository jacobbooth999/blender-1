# Resonance Plate — satisfying bouncing-balls short

A speaker plate launches about 2,000 balls. Each launch, the balls stay up for slightly different times (`T = Tmax·(1 − s·f)`), so they draw a shape in the air: dome, funnel, ripples, donut wave, volcano, alternating rings — all perfectly round. The landings fan out into a ticking arpeggio that builds up to one big synced hit. The last frame is the same as the first, so the video loops cleanly.

What it borrows from the viral format: one hypnotic object on black, color that follows height (violet → pink → orange → yellow),
a reflective floor, every landing you see is a sound you hear, and it builds steadily to a finale.

What's different from the original: patterns besides rings, landing order mapped to chord tones (Cmaj9 → Am9 → Fmaj9 → G6/9), so the ticks are a melody, sounds panned by each ball's position, a glow pulse along the plate's ridges, slow camera drift, and a soft pad.

- `choreo.py` – layout + schedule (edit `SCHEDULE` to change patterns/spread/timing)
- `render.py` – numba software renderer (`python3 render.py still <frame> out.png 0.5` for a test still)
- `audio.py` – synthesizes the soundtrack from the same timeline
- `make.sh` – full render (~8 min on 4 CPUs) → `out/resonance_plate.mp4`

Needs: `pip install numpy scipy opencv-python-headless numba`, plus ffmpeg.
