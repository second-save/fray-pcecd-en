#!/bin/sh
# Transcribe voice tracks with whisper.cpp (Japanese, timestamps). Usage: tools/asr.sh TRACK..  -> work/asr/NN.srt
# Drafts only: every line is checked against the picture and a second pass before it becomes a subtitle.
cd "$(dirname "$0")/../work/asr" || exit 1
for t in "$@"; do
  whisper-cli -m ggml-large-v3-q5_0.bin -l ja -f "wav/$t.wav" -osrt -of "$t" -np -mc 0 -sns >/dev/null 2>"$t.log" || echo "track $t failed"
done
