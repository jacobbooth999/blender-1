#!/usr/bin/env bash
# Combine the spinning-CD loop, a song and its timed captions into the final video.
# usage: ./make_video.sh <song audio or video> <lyrics.txt> <cd-video.mp4> <out.mp4>
#   PY=python-with-faster-whisper   (default python3)
#   CAP_ARGS="--offset -0.1"        extra args for make_captions.py
#   TIMINGS=path.timings.json       reuse edited timings instead of re-running the model
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
song="$1"; lyrics="$2"; cd_video="$3"; out="$4"
PY=${PY:-python3}
work="$(dirname "$out")/$(basename "${out%.*}")_work"; mkdir -p "$work"
ffmpeg -v error -y -i "$song" -vn -ac 2 -ar 48000 "$work/song.wav"
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$work/song.wav")
extra=(); [ -n "${TIMINGS:-}" ] && extra=(--timings "$TIMINGS")
"$PY" "$here/make_captions.py" --audio "$work/song.wav" --lyrics "$lyrics" --out "$work/lyrics.ass" ${CAP_ARGS:-} "${extra[@]}"
# loop the CD video as long as needed, burn captions, add the song
ffmpeg -v error -y -stream_loop -1 -i "$cd_video" -i "$work/song.wav" \
  -vf "ass=$work/lyrics.ass:fontsdir=$here/fonts,format=yuv420p" \
  -map 0:v -map 1:a -t "$dur" -c:v libx264 -crf 16 -preset medium -c:a aac -b:a 256k -movflags +faststart "$out"
echo "done: $out"
