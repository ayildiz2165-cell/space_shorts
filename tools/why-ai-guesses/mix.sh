#!/bin/sh
# Mix: voice + ducked music bed (~-20 dB under voice) + quiet sfx, loudnorm -14 LUFS, mux with rendered scenes.
set -e
OUT=$1
ffmpeg -y -loglevel error -i voice.wav -i music.wav -i sfx.wav -filter_complex "\
[0:a]aresample=44100,aformat=channel_layouts=stereo,asplit=2[v][vsc];\
[1:a]volume=-17dB[m];[m][vsc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[md];\
[2:a]volume=-16dB[s];\
[v][md][s]amix=inputs=3:normalize=0:duration=longest,loudnorm=I=-14:TP=-1.5:LRA=11[a]" -map "[a]" -ar 44100 mix.wav
ffmpeg -y -loglevel error -f concat -safe 0 -i scenes/list.txt -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart "$OUT"
