#!/usr/bin/env bash
# make-blocky.sh <brief.json> [out dir] — a blocky 3D story from a brief, rendered in Blender.
# Two formats share one kit (tools/blocky): the brief's "format" picks the scene.
#   town     "Ở thị trấn này..." 9:16 Short, 60-100 s   (tools/town,    docs/town-stories.md)
#   counter  mechanic + counter story, 16:9 chapters     (tools/counter, docs/counter-stories.md)
# Steps:
#   1. check the brief and plan the timeline (word timing, shots), write beats.md
#   2. faces, one preview frame per shot, labelled look sheet (sheet.jpg)
#      -> stops here until the look is approved: the video-approver agent writes $OUT/approval.md
#         (DUYỆT + hash of the current preview, tools/approval-check.mjs) or the owner sets LOOK_APPROVED=1
#   3. full render at 30 fps (step 1) in BLOCKY_JOBS parallel Blender processes
#   4. sound in code at -14 LUFS: ambience + foley + hard SFX, no music and no voice (owner dubs from the .srt;
#      blocky.music in the config turns music back on), captions word by word, HUD, .srt, kit, 3 thumbnails
#      -> $OUT/<name>-no-voice.mp4 + <name>.srt
#   5. QA (tools/qa-video.mjs) and the YouTube policy check (tools/policy-check.mjs)
# Defaults live in opuscraft.config.json "blocky" (res per format, samples, step, jobs).
set -euo pipefail
BRIEF=$1
read -r NAME FMT < <(node -e 'const b=JSON.parse(require("fs").readFileSync(process.argv[1]));console.log(b.name, b.format||"town")' "$BRIEF")
OUT=${2:-out/blocky/$NAME}
cfg() { node -e 'const c=(JSON.parse(require("fs").readFileSync("opuscraft.config.json")).blocky||{});const f=c[process.argv[1]]||{};const v=f[process.argv[2]]??c[process.argv[2]];console.log(Array.isArray(v)?v.join(" "):v??process.argv[3])' "$FMT" "$1" "$2"; }
RES=${BLOCKY_RES:-$(cfg res "540 960")}
SAMPLES=${BLOCKY_SAMPLES:-$(cfg samples 8)}
STEP=${BLOCKY_STEP:-$(cfg step 2)}
JOBS=${BLOCKY_JOBS:-$(cfg jobs 2)}
# GitHub runners export BLOCKY_JOBS=4 on 4 shared cores with software GL: a town episode at 720x1280 and
# 30 fps would not finish inside the 340-minute job timeout, so there it renders at 540x960. A local run
# (BLOCKY_JOBS unset) keeps the configured 720x1280; BLOCKY_RES always wins.
if [ "$FMT" = town ] && [ -n "${BLOCKY_JOBS:-}" ] && [ -z "${BLOCKY_RES:-}" ]; then RES="540 960"; fi
case $FMT in
  town) SCENE=tools/town/town.py ;;
  counter) SCENE=tools/counter/house.py ;;
  *) echo "[make-blocky] format \"$FMT\" chưa có cảnh" >&2; exit 1 ;;
esac
WORK=$OUT/.work
mkdir -p "$WORK/frames" "$WORK/prev"

node "tools/$FMT/episode.mjs" "$BRIEF" --write "$WORK/tl.json" --beats "$OUT/beats.md"
python3 tools/blocky/faces.py "$WORK/faces"
blender -b --factory-startup --python "$SCENE" -- --timeline "$WORK/tl.json" --faces "$WORK/faces" \
  --out "$WORK/prev" --res $RES --samples "$SAMPLES" --preview > "$WORK/preview.log" 2>&1
python3 tools/blocky/sheet.py "$WORK/tl.json" "$WORK/prev" "$OUT/sheet.jpg"
mkdir -p "$OUT/preview" && cp "$WORK"/prev/shot-*.png "$OUT/sheet.jpg" "$OUT/preview/"
APPROVED=${LOOK_APPROVED:-0}
if [ "$APPROVED" != 1 ] && [ -f "$OUT/approval.md" ] && node tools/approval-check.mjs "$OUT/approval.md" "$OUT/preview"; then
  APPROVED=1
fi
if [ "$APPROVED" != 1 ]; then
  echo "[make-blocky] chạy video-reviewer rồi video-approver trên $OUT/preview (ghi $OUT/approval.md), hoặc LOOK_APPROVED=1"
  exit 0
fi

FRAMES=$(node -e 'const t=JSON.parse(require("fs").readFileSync(process.argv[1]));console.log(Math.round(t.duration*t.fps))' "$WORK/tl.json")
PER=$(( (FRAMES + JOBS - 1) / JOBS ))
pids=()
for ((j = 0; j < JOBS; j++)); do
  a=$(( j * PER )); b=$(( a + PER - 1 )); [ $b -ge "$FRAMES" ] && b=$(( FRAMES - 1 ))
  blender -b --factory-startup --python "$SCENE" -- --timeline "$WORK/tl.json" --faces "$WORK/faces" \
    --out "$WORK/frames" --res $RES --samples "$SAMPLES" --step "$STEP" --frames "$a-$b" > "$WORK/render-$j.log" 2>&1 &
  pids+=($!)
done
for p in "${pids[@]}"; do wait "$p"; done

python3 tools/blocky/audio.py "$WORK/tl.json" "$WORK/mix.wav"
bash tools/comic-history/loudness.sh "$WORK/mix.wav" "$WORK/mix14.wav" -14
python3 tools/blocky/compose.py "$WORK/tl.json" "$WORK/frames" "$WORK/mix14.wav" "$OUT" --step "$STEP"
node tools/qa-video.mjs --genre story --style roblox --kit "$OUT/$NAME" "$OUT/$NAME-no-voice.mp4" | tee "$OUT/qa.txt"
node tools/policy-check.mjs --write "$OUT/$NAME.policy.md" "$OUT/$NAME"
echo "[make-blocky] $OUT"
