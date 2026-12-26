#!/bin/sh
# Rebuild the film. Needs uv, ffmpeg and Manim Community 0.22 (uv tool install manim).
set -e
cd "$(dirname "$0")/.."
PY="$(uv tool dir)/manim/bin/python"
B=video/build
mkdir -p $B
uv run python video/data.py
manim -v ERROR -r 1080,1920 --fps 30 --media_dir video/media video/equation.py Equation
cp video/media/videos/equation/1920p30/Equation.mp4 $B/equation.mp4
"$PY" video/sound.py $B/score.wav &
# Four parts at a time, cut at scene changes.
"$PY" video/render.py 0 22 $B/p1.mp4 & "$PY" video/render.py 22 42 $B/p2.mp4 &   # p2 is the slow one
"$PY" video/render.py 42 64.2 $B/p3.mp4 & "$PY" video/render.py 64.2 84 $B/p4.mp4 &
wait
printf "file p1.mp4\nfile p2.mp4\nfile p3.mp4\nfile p4.mp4\n" > $B/list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i $B/list.txt -i $B/score.wav -c:v libx264 -crf 19 -maxrate 8M -bufsize 16M -preset medium -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 \
  -af "loudnorm=I=-16:TP=-1.5:LRA=11" -ar 48000 -c:a aac -b:a 192k -movflags +faststart -t 84 video/shadows-of-time.mp4
ffprobe -v error -show_entries format=duration,size -of csv=p=0 video/shadows-of-time.mp4
