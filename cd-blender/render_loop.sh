#!/usr/bin/env bash
# Render the 12 s loop with Cycles, encode it, and repeat it to 60 s.
# usage: BPY=/path/to/python-with-bpy ./render_loop.sh [extra cd_scene.py args, e.g. --cover cover.jpg --artist "Name"]
set -euo pipefail
cd "$(dirname "$0")"
PY=${BPY:-python3}
"$PY" cd_scene.py --out out/frames --samples 40 "$@"
ffmpeg -v error -y -framerate 30 -i out/frames/f_%04d.png -c:v libx264 -crf 14 -preset slow -pix_fmt yuv420p out/cd-loop-12s.mp4
ffmpeg -v error -y -stream_loop 4 -i out/cd-loop-12s.mp4 -c copy -movflags +faststart out/cd-hyperreal-60s.mp4
echo "done: out/cd-hyperreal-60s.mp4"
