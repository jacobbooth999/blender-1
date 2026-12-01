#!/bin/bash
# usage: compose.sh v1 out.mp4
set -e
cd "$(dirname "$0")"
V=$1; OUT=$2
ffmpeg -loglevel error -y -framerate 12 -pattern_type glob -i "frames/$V/f_*.png" -i audio/$V.wav \
 -filter_complex "\
[0:v]fps=24,scale=1080:1080:flags=lanczos,split=3[m][b][g];\
[g]gblur=sigma=14,curves=all='0/0 0.55/0.04 1/0.55'[gl];\
[m][gl]blend=all_mode=screen[mg];\
[b]scale=1920:1920,crop=1080:1920,gblur=sigma=40,eq=brightness=-0.10:saturation=1.15[bg];\
[bg][mg]overlay=0:420,format=yuv420p[v]" \
 -map "[v]" -map 1:a -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 160k -shortest -movflags +faststart "$OUT"
echo "made $OUT"
