#!/bin/sh
# Reel: Turkish voice + slice of the long video's music bed (ducked) -> loudnorm -14 LUFS, mux
set -e
ffmpeg -y -loglevel error -i voice.wav -ss 40 -i ../black-hole-tr/music.wav -filter_complex "\
[0:a]aresample=48000,aformat=channel_layouts=stereo,asplit=2[v][vsc];\
[1:a]aresample=48000,volume=0.35[m];[m][vsc]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=250[md];\
[v][md]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=9[a]" -map "[a]" -ar 48000 reel_mix.wav
ffmpeg -y -loglevel error -i "$1" -i reel_mix.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart "$2"
