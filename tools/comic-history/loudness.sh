#!/usr/bin/env bash
# loudness.sh IN.wav OUT.wav [target LUFS] [limit] — bring a full mix to the target
# loudness (default -14) with a gain and a peak limiter (default 0.84 of full scale), measured twice.
# (loudnorm alone falls back to its dynamic mode on a music bed and lands low.)
set -euo pipefail
IN=$1; OUT=$2; TARGET=${3:--14}; LIMIT=${4:-0.84}
measure() { ffmpeg -hide_banner -nostats -i "$1" -af ebur128=framelog=quiet -f null - 2>&1 | awk '/Integrated loudness/{f=1} f&&/I:/{print $2; exit}'; }
GAIN=0
for pass in 1 2 3 4 5 6; do
  ffmpeg -y -loglevel error -i "$IN" -af "volume=${GAIN}dB,alimiter=limit=${LIMIT}:attack=3:release=80:level=false" -ar 48000 -c:a pcm_s16le "$OUT"
  I=$(measure "$OUT")
  GAIN=$(awk -v g="$GAIN" -v i="$I" -v t="$TARGET" 'BEGIN{printf "%.2f", g + (t - i)}')
  awk -v i="$I" -v t="$TARGET" 'BEGIN{exit !((i - t) < 0.3 && (t - i) < 0.3)}' && break
done
echo "[loudness] $OUT at $I LUFS"
