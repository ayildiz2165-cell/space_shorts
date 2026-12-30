#!/bin/sh
# demo mix: voice stem +9 dB (~-18 dB mean), suspense score ~12-15 dB under, gentle ducking, loudnorm -14
ffmpeg -y -loglevel error -i voice.wav -i music.wav -filter_complex "[0:a]aformat=channel_layouts=stereo,volume=9dB,asplit=2[v][sc];[1:a]volume=0.4[m];[m][sc]sidechaincompress=threshold=0.06:ratio=2.5:attack=30:release=400[md];[v][md]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[a]" -map "[a]" -ar 48000 mix.wav
# video: tools/black-hole-tr/render.py with this folder's script.py/timing.json
