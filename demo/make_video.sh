#!/usr/bin/env bash
# Burn demo/out/demo.srt into demo/out/raw.webm → demo/out/demo.mp4 (H.264, plays everywhere).
# Later: add a voice track (e.g. ElevenLabs) with
#   ffmpeg -i demo/out/demo.mp4 -i voice.mp3 -c:v copy -c:a aac -shortest demo/out/demo-voice.mp4
set -euo pipefail
cd "$(dirname "$0")/out"

# White text on a dark, slightly see-through box, bottom centre.
STYLE="FontName=Adwaita Sans,Fontsize=10,Bold=0,PrimaryColour=&H00F4F1EA,OutlineColour=&H261A1A17,BackColour=&H261A1A17,BorderStyle=3,Outline=7,Shadow=0,MarginV=24,Alignment=2"

ffmpeg -y -loglevel error -i raw.webm \
  -vf "subtitles=demo.srt:force_style='${STYLE}'" \
  -c:v libopenh264 -b:v 4M -pix_fmt yuv420p -r 30 -movflags +faststart -an \
  demo.mp4

ffprobe -v error -show_entries format=duration,size -of default=nw=1 demo.mp4
