#!/usr/bin/env bash
# parts.sh — cut a finished comic film into two hooked parts (docs/longform.md, "Parts").
#   bash tools/comic-history/parts.sh <brief.json> <work-dir of the film> <film.mp4>
# The brief's "parts" gives the beat that opens part 2, a "tease" beat that closes
# part 1 and an "opener" beat that opens part 2. Each extra beat is rendered on
# its own (same voice, puppets and map), then tools/comic-history/parts.py cuts the
# film at that beat and joins: part 1 = film up to the cut + tease, part 2 =
# opener + the rest. Writes <film>-part1/2.mp4, <film>-no-voice-part1/2.mp4 (when
# the no-voice cut exists), each part's .srt, .kit.md and thumbnails, and checks
# every part with qa-video.
set -euo pipefail
cd "$(dirname "$0")/../.."

BRIEF=${1:?Usage: bash tools/comic-history/parts.sh <brief.json> <work-dir> <film.mp4>}
WORK=${2:?work dir of the film (narrated.json, timeline.json, puppets/)}
FILM=${3:?the finished film}
BASE=${FILM%.mp4}
PARTS=$WORK/parts
python3 tools/comic-history/parts.py briefs "$BRIEF" "$PARTS"

PUPPET_ARGS=()
[ -d "$WORK/puppets" ] && PUPPET_ARGS=(--puppets "$WORK/puppets")
for key in tease opener; do
  W=$PARTS/$key
  mkdir -p "$W"
  TRACK=$(node tools/narrate-brief.mjs "$PARTS/$key.json" "$W/narrated.json" "$W/narration" \
    | node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>console.log(JSON.parse(s).track||""))')
  [ -n "$TRACK" ] && [ -f "$TRACK" ] || { echo "[parts] no narration for the $key beat" >&2; exit 1; }
  node --input-type=module -e '
    import fs from "node:fs";
    import { chunkCaption } from "./src/briefVideoUtils.js";
    const brief = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
    fs.writeFileSync(process.argv[2], JSON.stringify(brief.beats.map((b) => chunkCaption(b.narration || ""))));
  ' "$W/narrated.json" "$W/chunks.json"
  if [ -f "$WORK/region.json" ]; then cp "$WORK/region.json" "$W/region.json"
  else python3 tools/comic-history/region.py "$W/narrated.json" "$W/region.json" ${NATURAL_EARTH:+"$NATURAL_EARTH"}; fi
  python3 tools/comic-history/render.py "$W/narrated.json" "$W/chunks.json" "$W/region.json" "$W" ${PUPPET_ARGS[@]+"${PUPPET_ARGS[@]}"}
  python3 tools/comic-history/audio.py "$W/timeline.json" "$TRACK" "$W/mix-raw.wav"
  bash tools/comic-history/loudness.sh "$W/mix-raw.wav" "$W/mix.wav" -14
  DELIVER_FLAGS=(--no-voice)                    # the delivered cut: delivery.audio (owner 18/12)
  [ "$(node tools/quality-config.mjs delivery.music)" = true ] || DELIVER_FLAGS+=(--no-music)
  python3 tools/comic-history/audio.py "${DELIVER_FLAGS[@]}" "$W/timeline.json" "$TRACK" "$W/bed-raw.wav"
  bash tools/comic-history/loudness.sh "$W/bed-raw.wav" "$W/bed.wav" -20
  AUDIO="$W/mix.wav" STYLE=comic-history GRADE_PRESET=${GRADE_PRESET:-medium} bash grade.sh "$W/frames/frame-%05d.png" "$W/clip.mp4"
  ffmpeg -v error -y -i "$W/clip.mp4" -i "$W/bed.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest "$W/clip-no-voice.mp4"
done

python3 tools/comic-history/parts.py join "$BRIEF" "$WORK" "$PARTS/tease" "$PARTS/opener" "$FILM" "$BASE"
for n in 1 2; do
  python3 tools/comic-history/kit.py "$BASE-part$n.narrated.json" "$BASE-part$n.timeline.json" "$BASE-part$n.mp4" >&2
  node tools/qa-video.mjs --script "$BASE-part$n.narrated.json" --style comic-history --layout "$BASE-part$n.timeline.json" --kit auto "$BASE-part$n.mp4"
done
ls -l "$BASE"*-part?.mp4
