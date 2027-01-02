#!/bin/sh
# Reel: Turkish voice + one suspense cue + real NASA bed slice -> loudnorm -14, mux (usage: mix.sh VIDEO OUT)
set -e
D=/tmp/claude-0/work/moon
ffmpeg -y -loglevel error -i voice.wav -i $D/rscore/score.wav -ss 60 -i $D/bed.wav -filter_complex "\
[0:a]aformat=channel_layouts=stereo,volume=9dB,asplit=2[v][sc];\
[1:a]volume=1.5[m];[m][sc]sidechaincompress=threshold=0.06:ratio=2.5:attack=40:release=500[md];[2:a]volume=0.22[b];\
[v][md][b]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[a]" -map "[a]" -ar 48000 $D/reel_mix.wav
ffmpeg -y -loglevel error -i "$1" -i $D/reel_mix.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart "$2"
