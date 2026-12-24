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

# Story gate (owner 23/12: "cốt truyện phải hay mạch lạc"): stops a new brief with no spine or loose links.
node tools/brief-gate.mjs "$BRIEF"
node "tools/$FMT/episode.mjs" "$BRIEF" --write "$WORK/tl.json" --beats "$OUT/beats.md"
python3 tools/blocky/faces.py "$WORK/faces"
# Frames belong to one brief + scene code + quality (tools/render-cache.mjs): an unchanged preview is not
# rendered again after approval, a changed one never keeps old frames, a stopped render goes on where it was.
KEY=$(node tools/render-cache.mjs key "$FMT" "$WORK/tl.json" "$RES" "$SAMPLES")
SHOTS=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1])).shots.length)' "$WORK/tl.json")
if node tools/render-cache.mjs ready "$WORK/prev" "$KEY" "$SHOTS"; then
  echo "[make-blocky] bản xem trước không đổi, dùng lại $SHOTS khung"
else
  node tools/render-cache.mjs begin "$WORK/prev" "$KEY" "$FMT" "$WORK/tl.json" "$RES" "$SAMPLES"
  rm -f "$OUT"/preview/shot-*.png
  # Only the shots with no picture of this version, dealt out to JOBS Blender processes (24/12).
  IFS=, read -r -a todo <<< "$(node tools/render-cache.mjs missing "$WORK/prev" "$SHOTS")"
  : > "$WORK/preview.log"
  pids=()
  for ((j = 0; j < JOBS && j < ${#todo[@]}; j++)); do
    pick=()
    for ((i = j; i < ${#todo[@]}; i += JOBS)); do pick+=("${todo[$i]}"); done
    blender -b --factory-startup --python "$SCENE" -- --timeline "$WORK/tl.json" --faces "$WORK/faces" \
      --out "$WORK/prev" --res $RES --samples "$SAMPLES" --preview --shots "$(IFS=,; echo "${pick[*]}")" >> "$WORK/preview.log" 2>&1 &
    pids+=($!)
  done
  for p in ${pids[@]+"${pids[@]}"}; do wait "$p"; done
  # Blender exits 0 on a Python error: a look sheet with holes must not reach the reviewer
  node tools/render-cache.mjs ready "$WORK/prev" "$KEY" "$SHOTS" || { echo "[make-blocky] Blender dựng thiếu khung xem trước, xem $WORK/preview.log" >&2; exit 1; }
fi
python3 tools/blocky/sheet.py "$WORK/tl.json" "$WORK/prev" "$OUT/sheet.jpg"
mkdir -p "$OUT/preview" && cp "$WORK"/prev/shot-*.png "$OUT/sheet.jpg" "$OUT/preview/"
# Picture gate (owner 23/12: "chất lượng phải tốt"): bare or burnt-out shots stop here, approved or not.
node tools/brief-gate.mjs "$BRIEF" --frames "$WORK/prev"
APPROVED=${LOOK_APPROVED:-0}
if [ "$APPROVED" != 1 ] && [ -f "$OUT/approval.md" ] && node tools/approval-check.mjs "$OUT/approval.md" "$OUT/preview"; then
  APPROVED=1
fi
if [ "$APPROVED" != 1 ]; then
  echo "[make-blocky] chạy video-reviewer rồi video-approver trên $OUT/preview (ghi $OUT/approval.md), hoặc LOOK_APPROVED=1"
  exit 0
fi

FRAMES=$(node -e 'const t=JSON.parse(require("fs").readFileSync(process.argv[1]));console.log(Math.round(t.duration*t.fps))' "$WORK/tl.json")
node tools/render-cache.mjs begin "$WORK/frames" "$KEY" "$FMT" "$WORK/tl.json" "$RES" "$SAMPLES"
pids=()
j=0
# equal shares of the frames still missing, so a resumed or partly changed film keeps all JOBS busy
for range in $(node tools/render-cache.mjs ranges "$WORK/frames" "$FRAMES" "$STEP" "$JOBS"); do
  a=${range%-*}; b=${range#*-}
  blender -b --factory-startup --python "$SCENE" -- --timeline "$WORK/tl.json" --faces "$WORK/faces" \
    --out "$WORK/frames" --res $RES --samples "$SAMPLES" --step "$STEP" --frames "$a-$b" > "$WORK/render-$j.log" 2>&1 &
  pids+=($!)
  j=$(( j + 1 ))
done
for p in ${pids[@]+"${pids[@]}"}; do wait "$p"; done
HAVE=$(find "$WORK/frames" -maxdepth 1 -name '[0-9][0-9][0-9][0-9][0-9].png' | wc -l)
if [ $(( HAVE + 1 )) -lt $(( (FRAMES + STEP - 1) / STEP )) ]; then
  echo "[make-blocky] mới có $HAVE khung trên $(( (FRAMES + STEP - 1) / STEP )), xem $WORK/render-*.log; chạy lại lệnh này để dựng tiếp phần thiếu" >&2
  exit 1
fi

python3 tools/blocky/audio.py "$WORK/tl.json" "$WORK/mix.wav"
bash tools/comic-history/loudness.sh "$WORK/mix.wav" "$WORK/mix14.wav" -14
python3 tools/blocky/compose.py "$WORK/tl.json" "$WORK/frames" "$WORK/mix14.wav" "$OUT" --step "$STEP"
node tools/qa-video.mjs --genre story --style roblox --kit "$OUT/$NAME" "$OUT/$NAME-no-voice.mp4" | tee "$OUT/qa.txt"
node tools/policy-check.mjs --write "$OUT/$NAME.policy.md" "$OUT/$NAME"
# The finished file itself (owner 23/12): static, empty, looping or copied pictures and tiny text stop the delivery.
python3 tools/render-check.py "$OUT/$NAME-no-voice.mp4" --brief "$BRIEF" --write "$OUT/$NAME.render-check.md"
# Delivery set complete (docs/quy-trinh.md): a missing file or a failed report stops here.
node tools/giao-check.mjs "$OUT/$NAME-no-voice.mp4" --brief "$BRIEF"
echo "[make-blocky] $OUT"
