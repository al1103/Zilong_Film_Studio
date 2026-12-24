#!/usr/bin/env bash
# make-blink.sh <brief.json> [out dir] — one chapter of "Every Time I BLINK, I Get 1 Year OLDER!" (docs/blink.md).
# English kids story channel, 16:9, rendered in Blender (owner 18/12: "3D Blender").
# Steps:
#   1. check the chapter (tools/blink/episode.mjs): timing, blinks, counter insert + scale shot, letters, beats.md
#   2. faces, one preview frame per shot, HUD + captions on top, labelled look sheet (sheet.jpg); probes:
#      the gold letter must read on screen >= 1.5 s (letters.json, else exit 1), close actors (overlap.json)
#      -> stops here until the look is approved: video-reviewer, then video-approver writes <out>/approval.md
#         (DUYỆT + hash of the current preview, tools/approval-check.mjs), or the owner sets LOOK_APPROVED=1
#   3. full render "on twos" in BLINK_JOBS parallel Blender processes
#   4. sound in code: ambience + foley + hard SFX, no music, no voice (owner 18/12: the owner dubs the voice
#      from the .srt), stems/ beside it; -14 LUFS +-0.5, true peak <= -1 dBTP (tools/blink/loudness.py, checked
#      again on the mp4); captions, age ruler, BLINK!, kit, 3 thumbnails
#   Delivered: <name>-no-voice.mp4 + <name>.srt
#   5. QA (tools/qa-video.mjs) and the YouTube policy check (tools/policy-check.mjs)
# Defaults: opuscraft.config.json "blocky" (samples, step, jobs; res under blocky.blink) and "blink".
set -euo pipefail
BRIEF=$1
NAME=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1])).name)' "$BRIEF")
OUT=${2:-out/blink/$NAME}
cfg() { node -e 'const c=(JSON.parse(require("fs").readFileSync("opuscraft.config.json")).blocky||{});const f=c.blink||{};const v=f[process.argv[1]]??c[process.argv[1]];console.log(Array.isArray(v)?v.join(" "):v??process.argv[2])' "$1" "$2"; }
RES=${BLINK_RES:-$(cfg res "960 540")}
SAMPLES=${BLINK_SAMPLES:-$(cfg samples 8)}
STEP=${BLINK_STEP:-$(cfg step 2)}
JOBS=${BLINK_JOBS:-$(cfg jobs 2)}
WORK=$OUT/.work
mkdir -p "$WORK/frames" "$WORK/prev" "$WORK/prevc"

# Story gate (owner 23/12: "cốt truyện phải hay mạch lạc"): stops a new brief with no spine or loose links.
node tools/brief-gate.mjs "$BRIEF"
node tools/blink/episode.mjs "$BRIEF" --write "$WORK/tl.json" --beats "$OUT/beats.md"
python3 tools/blink/faces.py "$WORK/faces"
rm -f "$WORK/letters.json" "$WORK/overlap.json"   # Blender exits 0 on a Python error: never read an old probe
blender -b --factory-startup --python tools/blink/kitchen.py -- --timeline "$WORK/tl.json" --faces "$WORK/faces" \
  --out "$WORK/prev" --res $RES --samples "$SAMPLES" --preview > "$WORK/preview.log" 2>&1
python3 tools/blink/compose.py "$WORK/tl.json" "$WORK/prev" --preview "$WORK/prevc"
python3 tools/blocky/sheet.py "$WORK/tl.json" "$WORK/prevc" "$OUT/sheet.jpg"
# the gold letter really on screen (letters.json) and actors standing inside each other (overlap.json, warnings);
# fails here when the letter reads < 1.5 s. LETTER_CHECK=0 only reports.
if ! python3 tools/blink/probe.py "$WORK" --min "$(node -e 'console.log((JSON.parse(require("fs").readFileSync("opuscraft.config.json")).blink||{}).letterMin??1.5)')"; then
  [ "${LETTER_CHECK:-1}" = 0 ] || { echo "[make-blink] gold letter check failed: $WORK/letters.json (sheet: $OUT/sheet.jpg)"; exit 1; }
fi
# Picture gate (owner 23/12: "chất lượng phải tốt")
node tools/brief-gate.mjs "$BRIEF" --frames "$WORK/prev"
rm -rf "$OUT/preview" && mkdir -p "$OUT/preview" && cp "$WORK"/prevc/shot-*.png "$OUT/sheet.jpg" "$OUT/preview/"
APPROVED=${LOOK_APPROVED:-0}
if [ "$APPROVED" != 1 ] && [ -f "$OUT/approval.md" ] && node tools/approval-check.mjs "$OUT/approval.md" "$OUT/preview"; then
  APPROVED=1
fi
if [ "$APPROVED" != 1 ]; then
  echo "[make-blink] chạy video-reviewer rồi video-approver trên $OUT/preview + $OUT/beats.md (ghi $OUT/approval.md), rồi chạy lại"
  exit 0
fi

FRAMES=$(node -e 'const t=JSON.parse(require("fs").readFileSync(process.argv[1]));console.log(Math.round((t.card?t.card.start:t.duration)*t.fps))' "$WORK/tl.json")
PER=$(( (FRAMES + JOBS - 1) / JOBS ))
pids=()
[ "${REUSE_FRAMES:-0}" = 1 ] && JOBS=0   # REUSE_FRAMES=1: frames already rendered, only redo sound, mux, QA
if [ "$JOBS" -gt 0 ]; then
  rm -rf "$WORK/probe"
  # frames of an older brief, set or quality are dropped, not kept (tools/render-cache.mjs)
  node tools/render-cache.mjs begin "$WORK/frames" "$(node tools/render-cache.mjs key blink "$WORK/tl.json" "$RES" "$SAMPLES")"
fi
for ((j = 0; j < JOBS; j++)); do
  a=$(( j * PER )); b=$(( a + PER - 1 )); [ $b -ge "$FRAMES" ] && b=$(( FRAMES - 1 ))
  blender -b --factory-startup --python tools/blink/kitchen.py -- --timeline "$WORK/tl.json" --faces "$WORK/faces" \
    --out "$WORK/frames" --res $RES --samples "$SAMPLES" --step "$STEP" --frames "$a-$b" > "$WORK/render-$j.log" 2>&1 &
  pids+=($!)
done
for p in "${pids[@]}"; do wait "$p"; done
python3 tools/blink/probe.py "$WORK" --full   # report only: the letter and overlaps over every rendered frame

python3 tools/blink/audio.py "$WORK/tl.json" "$WORK/mix.wav" --stems "$OUT/stems"
# -14 LUFS +-0.2 and true peak <= -1 dBTP measured on an AAC test encode (gain + limiter passes until it lands)
python3 tools/blink/loudness.py "$WORK/mix.wav" "$WORK/mix14.wav" --target -14 --tp -1.0
python3 tools/blink/compose.py "$WORK/tl.json" "$WORK/frames" "$WORK/mix14.wav" "$OUT" --step "$STEP"
python3 tools/blink/loudness.py --check "$OUT/$NAME-no-voice.mp4" --target -14 --tp -1.0 || echo "[make-blink] loudness off: see the line above"
node tools/qa-video.mjs --genre story --style roblox --kit "$OUT/$NAME" "$OUT/$NAME-no-voice.mp4" | tee "$OUT/qa.txt"
FACTS="${BRIEF%.json}.facts.md"; [ -f "$FACTS" ] || FACTS=
node tools/policy-check.mjs ${FACTS:+--facts "$FACTS"} --write "$OUT/$NAME.policy.md" "$OUT/$NAME"
# The finished file itself (owner 23/12): static, empty, looping or copied pictures and tiny text stop the delivery.
python3 tools/render-check.py "$OUT/$NAME-no-voice.mp4" --brief "$BRIEF" --write "$OUT/$NAME.render-check.md"
# Delivery set complete (docs/quy-trinh.md): a missing file or a failed report stops here.
node tools/giao-check.mjs "$OUT/$NAME-no-voice.mp4" --brief "$BRIEF"
echo "[make-blink] $OUT"
