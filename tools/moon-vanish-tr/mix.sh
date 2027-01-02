#!/bin/sh
# voice (~-18 dB mean) + score ~-24..-26 dB under speech (gentle sidechain) + real NASA bed ~6 dB under the score -> loudnorm -14
set -e
D=/tmp/claude-0/work/moon
ffmpeg -y -loglevel error -i voice.wav -i $D/score/score.wav -i $D/bed.wav -filter_complex "\
[0:a]aformat=channel_layouts=stereo,volume=9dB,asplit=2[v][sc];\
[1:a]volume=1.5[m];[m][sc]sidechaincompress=threshold=0.06:ratio=2.5:attack=40:release=500[md];\
[2:a]volume=0.25[b];\
[v][md][b]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[a]" -map "[a]" -ar 48000 $D/mix.wav
