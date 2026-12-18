#!/usr/bin/env bash
# Render one shard of the shotcraft reel: each style's original demo (shotcraft/remotion),
# 1920x1080, with "#NNN style-id" burned in. With REEL_REFERENCE=<dir of <id>.mp4> it
# also scores each render against the gallery clip (writes similarity-<index>.txt).
# Usage: bash tools/shotcraft-reel/render-shard.sh <shard-index> <shards> <styles|all> <out-dir>
# Env: REMOTION_ENTRY (pre-built bundle), CONCURRENCY, REEL_REFERENCE, REEL_LOG_PREVIEW.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

INDEX=${1:?shard index}
SHARDS=${2:?shard count}
STYLES=${3:-all}
OUT=${4:-out/shotcraft-reel/clips}
ENTRY=${REMOTION_ENTRY:-shotcraft/remotion/index.jsx}
FONT=${REEL_FONT:-/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf}
WORK=${REEL_WORK:-out/shotcraft-reel/work-$INDEX}
REF=${REEL_REFERENCE:-}

mkdir -p "$OUT" "$WORK"
FAILED="$OUT/failed-$INDEX.txt"
SIMILAR="$OUT/similarity-$INDEX.txt"
: > "$FAILED"
: > "$SIMILAR"
LIST=$(node tools/shotcraft-reel/reel.mjs shard --index "$INDEX" --shards "$SHARDS" --styles "$STYLES") || exit 1
[ -n "$LIST" ] || { echo "shard $INDEX has no styles"; exit 0; }

ARGS=(--public-dir=shotcraft/remotion/public "--concurrency=${CONCURRENCY:-2}" --codec=h264 --crf=16 --muted --log=error)
[ -z "${CHROME:-}" ] || [ "${CHROME:-}" = none ] || ARGS+=("--browser-executable=$CHROME")

while read -r NUM ID <&3; do
  [ -n "$ID" ] || continue
  echo "::group::#$NUM $ID"
  START=$SECONDS
  RAW="$WORK/raw-$ID.mp4"
  rm -f "$RAW"
  ok=1
  npx remotion render "$ENTRY" "$ID" "$RAW" "${ARGS[@]}" || ok=0
  [ -s "$RAW" ] || ok=0
  if [ $ok = 1 ]; then
    # Same encoder settings for every clip, so the join can copy streams.
    ffmpeg -nostdin -y -loglevel error -i "$RAW" \
      -vf "drawtext=fontfile=$FONT:text='#$NUM  $ID':x=28:y=24:fontsize=34:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=12" \
      -an -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -r 30 -video_track_timescale 15360 \
      -movflags +faststart "$OUT/$NUM-$ID.mp4" || ok=0
  fi
  if [ $ok = 1 ]; then
    STATS=$(node tools/style-reel/clip-stats.mjs "$OUT/$NUM-$ID.mp4" || echo "0 0 0 blank")
    read -r AVG SPAN MOVED VERDICT <<< "$STATS"
    echo "#$NUM $ID luma avg $AVG, contrast $SPAN, change $MOVED"
    if [ "$VERDICT" != ok ]; then
      echo "::warning::style $ID looks blank"
      rm -f "$OUT/$NUM-$ID.mp4"
      ok=0
    fi
  fi
  if [ $ok = 1 ] && [ -n "$REF" ] && [ -f "$REF/$ID.mp4" ]; then
    # Scored on the raw render, before the label goes on.
    if SIM=$(node tools/shotcraft-reel/similarity.mjs "$RAW" "$REF/$ID.mp4"); then
      echo "#$NUM $ID similarity to the original: $SIM%"
      echo "$ID $SIM" >> "$SIMILAR"
    fi
  fi
  if [ $ok = 1 ] && [ "${REEL_LOG_PREVIEW:-0}" = 1 ]; then
    for T in 1 3; do
      printf 'PREVIEW %s %s ' "$ID" "$T"
      ffmpeg -nostdin -loglevel error -ss "$T" -i "$OUT/$NUM-$ID.mp4" -frames:v 1 -vf scale=192:108 -f rawvideo -pix_fmt rgb24 - | base64 -w0
      echo
    done
  fi
  rm -f "$RAW"
  if [ $ok = 1 ]; then
    echo "#$NUM $ID done in $((SECONDS - START)) s"
  else
    echo "::warning::style $ID failed"
    echo "$ID" >> "$FAILED"
  fi
  echo "::endgroup::"
done 3<<< "$LIST"

DONE=$(ls "$OUT" | grep -c '\.mp4$' || true)
[ "$DONE" -gt 0 ] || { echo "::error::no clip rendered in shard $INDEX"; exit 1; }
