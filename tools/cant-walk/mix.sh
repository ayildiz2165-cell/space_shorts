#!/bin/sh
# voice + ducked music bed (~-20 dB under voice) + sfx (<= -18 dB) -> loudnorm -14 LUFS, true peak -1.5 dB, mux with video
set -e
ffmpeg -y -loglevel error -i voice.wav -i music.wav -i sfx.wav -filter_complex "\
[0:a]aresample=44100,aformat=channel_layouts=stereo,asplit=2[v][vsc];\
[1:a]volume=0.22[m];[m][vsc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=250[md];\
[2:a]volume=0.16[s];\
[v][md][s]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=9[a]" -map "[a]" -ar 44100 mix.wav
ffmpeg -y -loglevel error -i video_only.mp4 -i mix.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart final.mp4
