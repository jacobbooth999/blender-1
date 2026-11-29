#!/bin/bash
# Full render: 16 interleaved chunks on 4 cores (the 100-chop end is the slowest part).
set -e
cd "$(dirname "$0")"
mkdir -p out/chunks
python3 audio.py
NF=$(python3 -c "import timeline; print(timeline.NFRAMES)")
NC=16; STEP=$(( (NF + NC - 1) / NC )); rm -f out/chunks/*
for i in $(seq 0 $((NC-1))); do
  A=$((i*STEP)); B=$(( (i+1)*STEP < NF ? (i+1)*STEP : NF ))
  printf -v n "%02d" $i
  echo "$A $B out/chunks/c$n.mp4"
  echo "file 'c$n.mp4'" >> out/chunks/list.txt
done | xargs -P ${JOBS:-4} -L 1 sh -c 'python3 render.py chunk $0 $1 $2'
ffmpeg -v error -y -f concat -safe 0 -i out/chunks/list.txt -i out/audio.wav -map 0:v -map 1:a \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -af loudnorm=I=-15:TP=-1.0:LRA=11 -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart soap_cut.mp4
echo done
