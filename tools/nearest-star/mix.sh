#!/bin/sh
# voice + ducked music (~-20 dB under voice) + sfx (<= -18 dB) -> loudnorm -14 LUFS / TP -1.5, mux AAC 320k 48 kHz
set -e
V=${1:-/home/claude/work/video_only.mp4}; OUT=${2:-/home/claude/work/final.mp4}
ffmpeg -y -loglevel error -i voice.wav -i music.wav -i sfx.wav -filter_complex "\
[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[v][vsc];\
[1:a]aresample=48000,volume=0.20[m];[m][vsc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=300[md];\
[2:a]aresample=48000,volume=0.14[s];\
[v][md][s]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=9[a]" -map "[a]" -ar 48000 mix.wav
ffmpeg -y -loglevel error -i "$V" -i mix.wav -c:v copy -c:a aac -b:a 320k -ar 48000 -shortest -movflags +faststart "$OUT"
