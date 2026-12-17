#!/usr/bin/env bash
# make-habit.sh BRIEF.json [OUT.mp4] — the 20-second "100 days" Short with words
# instead of a voice (docs/habit.md): tools/comic-history/habit.py draws the
# frames and our own 140 BPM track -> loudness.sh (-14 LUFS) -> grade.sh
# STYLE=kinetic -> kit.py (.srt from the shots' words, .kit.md, 3 thumbnails from
# clean frames) -> tools/qa-video.mjs --genre habit.
# WALKER_SHEETS=<dir with walker.png and walker_xray.png> draws the owner's walker.
# Shots with "scene": "body3d" are 3D close-ups (heart, vessel, muscle) that Blender
# renders first with tools/comic-history/body3d.py into PLATES (default WORK/plates).
set -euo pipefail
BRIEF=${1:?usage: make-habit.sh BRIEF.json [OUT.mp4]}
NAME=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1],"utf8")).name)' "$BRIEF")
OUT=${2:-out/$NAME.mp4}
WORK=${WORK:-out/work/$NAME}
mkdir -p "$WORK" "$(dirname "$OUT")"
if grep -q '"body3d"' "$BRIEF"; then          # 3D close-ups: Blender plates first, two halves side by side
  export PLATES=${PLATES:-$WORK/plates}
  mkdir -p "$PLATES"
  N=$(python3 -c 'import json,sys; h=json.load(open(sys.argv[1]))["habit"]; print(round(sum(s.get("beats",2) for s in h["shots"])*60/h.get("bpm",140)*30))' "$BRIEF")
  for half in "1 2" "2 2"; do
    set -- $half
    blender -b --factory-startup --python tools/comic-history/body3d.py -- "$BRIEF" "$PLATES" \
      --only "$(seq -s, "$1" "$2" "$N")" --samples "${SAMPLES:-12}" --skip-existing > "$PLATES/render-$1.log" 2>&1 &
  done
  wait
fi
python3 tools/comic-history/habit.py "$BRIEF" "$WORK"
bash tools/comic-history/loudness.sh "$WORK/music.wav" "$WORK/mix.wav" -14
AUDIO="$WORK/mix.wav" STYLE=kinetic bash grade.sh "$WORK/frames/frame-%05d.png" "$OUT"
python3 tools/comic-history/kit.py "$WORK/kit-brief.json" "$WORK/timeline.json" "$OUT"
node tools/qa-video.mjs --script "$BRIEF" --genre habit --style habit --layout "$WORK/timeline.json" --kit auto "$OUT"
