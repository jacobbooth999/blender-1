#!/bin/bash
# Round plate that opens with the balls dropping in from the top, new bounce patterns.
set -e
cd "$(dirname "$0")"
export PROFILE=drop
SOUND=${SOUND:-droplet}
mkdir -p out/drop/chunks
NF=$(python3 -c "import choreo; print(choreo.NFRAMES)")
J=${JOBS:-4}; STEP=$(( (NF + J - 1) / J )); rm -f out/drop/chunks/list.txt
for i in $(seq 0 $((J-1))); do
  A=$((i*STEP)); B=$(( (i+1)*STEP < NF ? (i+1)*STEP : NF ))
  python3 render.py chunk $A $B out/drop/chunks/c$i.mp4 &
  echo "file 'c$i.mp4'" >> out/drop/chunks/list.txt
done
wait
ffmpeg -v error -y -f concat -safe 0 -i out/drop/chunks/list.txt -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p out/drop/video.mp4
for v in $SOUND; do
  SOUND=$v OUT=out/drop/$v.wav python3 audio.py
  ffmpeg -v error -y -i out/drop/video.mp4 -i out/drop/$v.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart plate_drop_$v.mp4
done
echo done
