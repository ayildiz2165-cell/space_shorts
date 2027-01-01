#!/bin/sh
# voice (GERİLİM FX already applied) + original mystery_build→wonder score (sidechain-ducked) + collision rumble + Earth sfx (real NASA whistlers) -> loudnorm -14
set -e
W=/tmp/claude-0/work
ffmpeg -y -loglevel error -i voice.wav -i $W/score/score.wav -i $W/sfx.wav -filter_complex "\
[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[v][vsc];\
[1:a]aresample=48000,volume=0.38[m];[m][vsc]sidechaincompress=threshold=0.06:ratio=2.5:attack=40:release=500[md];\
[2:a]aresample=48000,volume=0.25[s];\
[v][md][s]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=9[a]" -map "[a]" -ar 48000 $W/mix.wav
