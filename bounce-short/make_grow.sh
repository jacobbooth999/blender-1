#!/bin/bash
# Growing hexagonal hive: a new ring joins after every full hit. SOUND picks the voice.
set -e
cd "$(dirname "$0")"
export PROFILE=grow
SOUND=${SOUND:-droplet}
mkdir -p out/grow/chunks
NF=$(python3 -c "import choreo; print(choreo.NFRAMES)")
J=${JOBS:-4}; STEP=$(( (NF + J - 1) / J )); rm -f out/grow/chunks/list.txt
for i in $(seq 0 $((J-1))); do
  A=$((i*STEP)); B=$(( (i+1)*STEP < NF ? (i+1)*STEP : NF ))
  python3 render.py chunk $A $B out/grow/chunks/c$i.mp4 &
  echo "file 'c$i.mp4'" >> out/grow/chunks/list.txt
done
wait
ffmpeg -v error -y -f concat -safe 0 -i out/grow/chunks/list.txt -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p out/grow/video.mp4
for v in $SOUND; do
  SOUND=$v OUT=out/grow/$v.wav python3 audio.py
  ffmpeg -v error -y -i out/grow/video.mp4 -i out/grow/$v.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart hex_hive_$v.mp4
done
echo done
