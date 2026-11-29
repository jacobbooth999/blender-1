#!/bin/bash
# Beat-synced render. Usage: ./make_song.sh <song recording (audio or video)>
# Timing comes from song/song_config.json (bar grid + clip start/end in that recording).
set -e
cd "$(dirname "$0")"
export PROFILE=song
SRC="$1"
mkdir -p out/song/chunks
read TS TE < <(python3 -c "import json;c=json.load(open('song/song_config.json'));print(c['t_start'],c['t_end'])")
ffmpeg -v error -y -ss $TS -to $TE -i "$SRC" -vn -ac 2 -ar 44100 out/song/excerpt.wav
OUT=out/song/ticks.wav python3 audio.py
SONG_WAV=out/song/excerpt.wav OUT=out/song/with_song.wav python3 audio.py
NF=$(python3 -c "import choreo; print(choreo.NFRAMES)")
J=${JOBS:-4}; STEP=$(( (NF + J - 1) / J )); rm -f out/song/chunks/list.txt
for i in $(seq 0 $((J-1))); do
  A=$((i*STEP)); B=$(( (i+1)*STEP < NF ? (i+1)*STEP : NF ))
  python3 render.py chunk $A $B out/song/chunks/c$i.mp4 &
  echo "file 'c$i.mp4'" >> out/song/chunks/list.txt
done
wait
ffmpeg -v error -y -f concat -safe 0 -i out/song/chunks/list.txt -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p out/song/video.mp4
for v in with_song ticks; do
  ffmpeg -v error -y -i out/song/video.mp4 -i out/song/$v.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart out/song/plate_$v.mp4
done
echo done
