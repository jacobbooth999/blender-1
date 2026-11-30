#!/bin/bash
# Square plate, choreographed: grid falls in from above, then symmetric square patterns.
set -e
cd "$(dirname "$0")"
export PROFILE=sqgrid
SOUND=${SOUND:-droplet}
mkdir -p out/sqgrid/chunks
SOUND=$SOUND OUT=out/sqgrid/audio.wav python3 audio.py
NF=$(python3 -c "import choreo, sqgrid; print(sqgrid.NFRAMES)")
NC=8; STEP=$(( (NF + NC - 1) / NC )); rm -f out/sqgrid/chunks/*
for i in $(seq 0 $((NC-1))); do
  A=$((i*STEP)); B=$(( (i+1)*STEP < NF ? (i+1)*STEP : NF ))
  echo "$A $B out/sqgrid/chunks/c$i.mp4"; echo "file 'c$i.mp4'" >> out/sqgrid/chunks/list.txt
done | xargs -P ${JOBS:-4} -L 1 sh -c 'python3 square_render.py chunk $0 $1 $2'
ffmpeg -v error -y -f concat -safe 0 -i out/sqgrid/chunks/list.txt -i out/sqgrid/audio.wav -map 0:v -map 1:a \
  -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart square_bounce_$SOUND.mp4
echo done
