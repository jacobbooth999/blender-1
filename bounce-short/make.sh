#!/bin/bash
# Render the full short: 4 parallel chunks -> concat -> mux audio.
set -e
cd "$(dirname "$0")"
SCALE=${SCALE:-1.0}
mkdir -p out/chunks
python3 audio.py
NF=$(python3 -c "import choreo; print(choreo.NFRAMES)")
J=${JOBS:-4}; STEP=$(( (NF + J - 1) / J ))
rm -f out/chunks/list.txt
for i in $(seq 0 $((J-1))); do
  A=$((i*STEP)); B=$(( (i+1)*STEP < NF ? (i+1)*STEP : NF ))
  python3 render.py chunk $A $B out/chunks/c$i.mp4 $SCALE &
  echo "file 'c$i.mp4'" >> out/chunks/list.txt
done
wait
ffmpeg -v error -y -f concat -safe 0 -i out/chunks/list.txt -i out/audio.wav -map 0:v -map 1:a \
  -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart out/resonance_plate.mp4
echo done: out/resonance_plate.mp4
