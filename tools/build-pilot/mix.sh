#!/bin/sh
# build sounds (lead) + original score (bed) -> loudnorm -14
set -e; W=/tmp/claude-0/work
ffmpeg -y -loglevel error -i $W/bsfx.wav -i $W/bscore/score.wav -filter_complex "[0:a]volume=1.0[s];[1:a]volume=0.45,afade=t=in:d=0.3,afade=t=out:st=38.8:d=1.2[m];[s][m]amix=inputs=2:normalize=0:duration=first,atrim=0:40,loudnorm=I=-14:TP=-1.5:LRA=11[a]" -map "[a]" -ar 48000 $W/bmix.wav
