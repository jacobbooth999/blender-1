#!/bin/bash
# Für Elise version: each ring is a note; it lands exactly when its note plays.
set -e
cd "$(dirname "$0")"
export PROFILE=elise
mkdir -p out/elise/chunks
python3 elise.py out/elise/audio.wav
NF=$(python3 -c "import choreo; print(choreo.NFRAMES)")
J=${JOBS:-4}; STEP=$(( (NF + J - 1) / J )); rm -f out/elise/chunks/list.txt
for i in $(seq 0 $((J-1))); do
  A=$((i*STEP)); B=$(( (i+1)*STEP < NF ? (i+1)*STEP : NF ))
  python3 render.py chunk $A $B out/elise/chunks/c$i.mp4 &
  echo "file 'c$i.mp4'" >> out/elise/chunks/list.txt
done
wait
ffmpeg -v error -y -f concat -safe 0 -i out/elise/chunks/list.txt -i out/elise/audio.wav -map 0:v -map 1:a \
  -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart fur_elise_plate.mp4
echo done: fur_elise_plate.mp4
