#!/bin/bash
set -e
cd "$(dirname "$0")"
mkdir -p out/chunks
python3 audio.py
NF=$(python3 -c "import timeline; print(timeline.NFRAMES)")
J=${JOBS:-4}; STEP=$(( (NF + J - 1) / J )); rm -f out/chunks/list.txt
for i in $(seq 0 $((J-1))); do
  A=$((i*STEP)); B=$(( (i+1)*STEP < NF ? (i+1)*STEP : NF ))
  python3 render.py chunk $A $B out/chunks/c$i.mp4 &
  echo "file 'c$i.mp4'" >> out/chunks/list.txt
done
wait
ffmpeg -v error -y -f concat -safe 0 -i out/chunks/list.txt -i out/audio.wav -map 0:v -map 1:a \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -af loudnorm=I=-15:TP=-1.0:LRA=11 -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart soap_cut.mp4
echo done
