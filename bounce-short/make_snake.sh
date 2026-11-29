#!/bin/bash
# Hexagon snake: each ball lands just after the previous one along a hex spiral.
set -e
cd "$(dirname "$0")"
export PROFILE=snake
SOUND=${SOUND:-marimba}
mkdir -p out/snake/chunks
NF=$(python3 -c "import choreo; print(choreo.NFRAMES)")
J=${JOBS:-4}; STEP=$(( (NF + J - 1) / J )); rm -f out/snake/chunks/list.txt
for i in $(seq 0 $((J-1))); do
  A=$((i*STEP)); B=$(( (i+1)*STEP < NF ? (i+1)*STEP : NF ))
  python3 render.py chunk $A $B out/snake/chunks/c$i.mp4 &
  echo "file 'c$i.mp4'" >> out/snake/chunks/list.txt
done
wait
ffmpeg -v error -y -f concat -safe 0 -i out/snake/chunks/list.txt -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p out/snake/video.mp4
for v in $SOUND; do
  SOUND=$v OUT=out/snake/$v.wav python3 audio.py
  ffmpeg -v error -y -i out/snake/video.mp4 -i out/snake/$v.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart hex_snake_$v.mp4
done
echo done
