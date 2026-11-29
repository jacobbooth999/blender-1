#!/bin/bash
# Square plate, real physics simulation. Re-runs the sim if out/square_sim.npz is missing.
set -e
cd "$(dirname "$0")"
mkdir -p out/square/chunks
python3 square.py > /dev/null || true
python3 square_audio.py
NF=$(python3 -c "import square; print(square.NFRAMES)")
NC=8; STEP=$(( (NF + NC - 1) / NC )); rm -f out/square/chunks/*
for i in $(seq 0 $((NC-1))); do
  A=$((i*STEP)); B=$(( (i+1)*STEP < NF ? (i+1)*STEP : NF ))
  echo "$A $B out/square/chunks/c$i.mp4"; echo "file 'c$i.mp4'" >> out/square/chunks/list.txt
done | xargs -P ${JOBS:-4} -L 1 sh -c 'python3 square_render.py chunk $0 $1 $2'
ffmpeg -v error -y -f concat -safe 0 -i out/square/chunks/list.txt -i out/square_audio.wav -map 0:v -map 1:a \
  -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart square_physics.mp4
echo done
