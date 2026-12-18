#!/usr/bin/env bash
# Render one shard of the style reel: for each Lemo style a short clip of the
# Opuscraft scene in that style, graded like make.sh, with "#NNN style-id" on it.
# Usage: bash tools/style-reel/render-shard.sh <shard-index> <shards> <styles|all> <out-dir>
# Env: REEL_FRAMES (default 90-299), CONCURRENCY, REMOTION_ENTRY (pre-built bundle),
#      REEL_RENDER (default tools/render-composition.sh; tests swap it).
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

INDEX=${1:?shard index}
SHARDS=${2:?shard count}
STYLES=${3:-all}
OUT=${4:-out/style-reel/clips}
FRAMES=${REEL_FRAMES:-90-299}
RENDER=${REEL_RENDER:-tools/render-composition.sh}
FONT=${REEL_FONT:-/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf}
WORK=${REEL_WORK:-out/style-reel/work-$INDEX}

mkdir -p "$OUT" "$WORK"
FAILED="$OUT/failed-$INDEX.txt"
: > "$FAILED"
LIST=$(node tools/style-reel/reel.mjs shard --index "$INDEX" --shards "$SHARDS" --styles "$STYLES") || exit 1
[ -n "$LIST" ] || { echo "shard $INDEX has no styles"; exit 0; }

while read -r NUM ID <&3; do
  [ -n "$ID" ] || continue
  echo "::group::#$NUM $ID"
  START=$SECONDS
  RAW="$WORK/raw-$ID"
  SEQ="$WORK/seq-$ID"
  rm -rf "$RAW" "$SEQ"
  ok=1
  REMOTION_FRAMES="$FRAMES" bash "$RENDER" Opuscraft "$RAW" 90 "$ID" || ok=0
  if [ $ok = 1 ]; then
    # Remotion names frames by their number; renumber from 0 for ffmpeg.
    mkdir -p "$SEQ"
    i=0
    while read -r f; do
      ln "$RAW/$f" "$SEQ/$(printf 'f-%04d.jpeg' "$i")" 2>/dev/null || cp "$RAW/$f" "$SEQ/$(printf 'f-%04d.jpeg' "$i")"
      i=$((i + 1))
    done < <(ls "$RAW" | grep -E '\.jpe?g$' | sort -V)
    [ "$i" -gt 0 ] || ok=0
  fi
  if [ $ok = 1 ]; then
    GRADE=$(node tools/resolve-style.mjs --grade "$ID")
    STYLE="$GRADE" GRADE_PRESET=${GRADE_PRESET:-medium} bash grade.sh "$SEQ/f-%04d.jpeg" "$WORK/graded.mp4" || ok=0
  fi
  if [ $ok = 1 ]; then
    # Same encoder settings for every clip, so the join can copy streams.
    ffmpeg -nostdin -y -loglevel error -i "$WORK/graded.mp4" \
      -vf "drawtext=fontfile=$FONT:text='#$NUM  $ID':x=28:y=24:fontsize=34:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=12" \
      -an -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -r 30 -video_track_timescale 15360 \
      -movflags +faststart "$OUT/$NUM-$ID.mp4" || ok=0
  fi
  if [ $ok = 1 ]; then
    # A blank or flat render (e.g. WebGL failed) fails the style instead of joining a black clip.
    STATS=$(node tools/style-reel/clip-stats.mjs "$OUT/$NUM-$ID.mp4" || echo "0 0 0 blank")
    read -r AVG SPAN MOVED VERDICT <<< "$STATS"
    echo "#$NUM $ID luma avg $AVG, contrast $SPAN, change $MOVED"
    if [ "$VERDICT" != ok ]; then
      echo "::warning::style $ID looks blank"
      rm -f "$OUT/$NUM-$ID.mp4"
      ok=0
    fi
  fi
  if [ $ok = 1 ] && [ "${REEL_LOG_PREVIEW:-0}" = 1 ]; then
    # Tiny frame in the log (96x54 RGB, base64) for checking a run without downloading.
    for T in 1 5; do
      printf 'PREVIEW %s %s ' "$ID" "$T"
      ffmpeg -nostdin -loglevel error -ss "$T" -i "$OUT/$NUM-$ID.mp4" -frames:v 1 -vf scale=96:54 -f rawvideo -pix_fmt rgb24 - | base64 -w0
      echo
    done
  fi
  rm -rf "$RAW" "$SEQ" "$WORK/graded.mp4"
  if [ $ok = 1 ]; then
    echo "#$NUM $ID done in $((SECONDS - START)) s"
  else
    echo "::warning::style $ID failed"
    echo "$ID" >> "$FAILED"
  fi
  echo "::endgroup::"
done 3<<< "$LIST"

# A shard only fails when every style in it failed.
DONE=$(ls "$OUT" | grep -c '\.mp4$' || true)
[ "$DONE" -gt 0 ] || { echo "::error::no clip rendered in shard $INDEX"; exit 1; }
