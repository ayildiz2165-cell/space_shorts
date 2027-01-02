#!/bin/sh
# v2 mix (Ayhan 2027-01-02: "ses ve konuşma aşırı yankı yapıp birbirine karışıyor"): DRY voice (no aecho), score lower + stronger ducking,
# echo-free NASA bed much lower -> loudnorm -14.  usage: mix_dry.sh VOICE SCORE OUT.wav [bed_offset_s]
set -e
D=/tmp/claude-0/work/moon
ffmpeg -y -loglevel error -i "$1" -i "$2" -ss "${4:-0}" -i $D/bed.wav -filter_complex "\
[0:a]aformat=channel_layouts=stereo,volume=9dB,asplit=2[v][sc];\
[1:a]volume=0.75,highpass=f=60[m];[m][sc]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=350[md];\
[2:a]volume=0.10,lowpass=f=1800[b];\
[v][md][b]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=9[a]" -map "[a]" -ar 48000 "$3"
