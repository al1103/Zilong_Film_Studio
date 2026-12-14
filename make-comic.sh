#!/usr/bin/env bash
# make-comic.sh — a brief with a "comic" section to a finished, quality-checked
# film in the Lemo-Opuscar comic-history style (docs/comic-history.md):
#   bash make-comic.sh examples/comic-history/cannae.json [out.mp4]
# Steps: narration (narrate-brief) -> captions (chunkCaption) -> map shapes
# (Natural Earth) -> frames (tools/comic-history/render.py) -> sound
# (tools/comic-history/audio.py, -14 LUFS) -> grade.sh STYLE=comic-history -> QA.
# Needs python3 with numpy, scipy and Pillow, and ffmpeg.
set -euo pipefail
cd "$(dirname "$0")"

BRIEF=${1:?Usage: bash make-comic.sh <brief.json> [out.mp4]}
NAME=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).name)' "$BRIEF")
OUT=${2:-out/${NAME}-comic-history.mp4}
WORK=out/${NAME}-comic
mkdir -p "$WORK"

# The built-in voice for this style: flite "rms", sped up to about 185 words a minute.
export OPUSCRAFT_FLITE_VOICE=${OPUSCRAFT_FLITE_VOICE:-rms}
export OPUSCRAFT_FLITE_TEMPO=${OPUSCRAFT_FLITE_TEMPO:-1.36}
NARRATED=$WORK/narrated.json
TRACK=$(node tools/narrate-brief.mjs "$BRIEF" "$NARRATED" "$WORK/narration" | node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>console.log(JSON.parse(s).track||""))')
[ -n "$TRACK" ] && [ -f "$TRACK" ] || { echo "[comic] no narration track; this style needs one" >&2; exit 1; }
echo "[comic] narration: $TRACK"

node --input-type=module -e '
  import fs from "node:fs";
  import { chunkCaption } from "./src/briefVideoUtils.js";
  const brief = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
  fs.writeFileSync(process.argv[2], JSON.stringify(brief.beats.map((b) => chunkCaption(b.narration || ""))));
' "$NARRATED" "$WORK/chunks.json"

python3 tools/comic-history/region.py "$NARRATED" "$WORK/region.json" ${NATURAL_EARTH:+"$NATURAL_EARTH"}
python3 tools/comic-history/render.py "$NARRATED" "$WORK/chunks.json" "$WORK/region.json" "$WORK"
python3 tools/comic-history/audio.py "$WORK/timeline.json" "$TRACK" "$WORK/mix-raw.wav"
bash tools/comic-history/loudness.sh "$WORK/mix-raw.wav" "$WORK/mix.wav" -14

AUDIO="$WORK/mix.wav" STYLE=comic-history bash grade.sh "$WORK/frames/frame-%05d.png" "$OUT"
node tools/qa-video.mjs --script "$NARRATED" --style comic-history "$OUT"
