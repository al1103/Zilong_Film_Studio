#!/usr/bin/env bash
# make-roblox.sh <spec.json> [out dir] — a Roblox-style (blocky R6) Short from a shot spec:
#   1. Blender preview (tools/roblox/obby_short.py), music + SFX made in code, no voice
#   2. captions burned in, .srt, kit and 3 thumbnails (tools/roblox/compose.py)
#   3. a Roblox Studio kit with the same shots to record in-engine (tools/roblox/studio-kit.mjs)
#   4. QA (tools/qa-video.mjs) and the YouTube policy check (tools/policy-check.mjs)
# Defaults: "roblox" in opuscraft.config.json (ROBLOX_RES="720 1280", ROBLOX_SAMPLES, ROBLOX_ENGINE override).
# Docs: docs/roblox-video.md
set -euo pipefail
SPEC=$1
NAME=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1])).name)' "$SPEC")
OUT=${2:-out/roblox/$NAME}
cfg() { node -e 'const c=JSON.parse(require("fs").readFileSync("opuscraft.config.json")).roblox||{};const v=c[process.argv[1]];console.log(Array.isArray(v)?v.join(" "):v??process.argv[2])' "$1" "$2"; }
RES=${ROBLOX_RES:-$(cfg res "720 1280")}
SAMPLES=${ROBLOX_SAMPLES:-$(cfg samples 32)}
ENGINE=${ROBLOX_ENGINE:-$(cfg engine EEVEE)}
WORK=$OUT/.work
mkdir -p "$WORK/frames"

python3 tools/roblox/faces.py "$WORK/faces"
# shellcheck disable=SC2086
blender -b --factory-startup --python tools/roblox/obby_short.py -- --spec "$SPEC" --faces "$WORK/faces" \
  --out "$WORK/frames" --res $RES --samples "$SAMPLES" --engine "$ENGINE" ${ROBLOX_FRAMES:+--frames $ROBLOX_FRAMES} \
  > "$WORK/blender.log" 2>&1
python3 tools/roblox/audio.py "$SPEC" "$WORK/mix.wav"
bash tools/comic-history/loudness.sh "$WORK/mix.wav" "$WORK/mix14.wav"
python3 tools/roblox/compose.py "$SPEC" "$WORK/frames" "$WORK/mix14.wav" "$OUT"
node tools/roblox/studio-kit.mjs "$SPEC" "$OUT/studio-kit" --faces "$WORK/faces"
node tools/qa-video.mjs --genre story --style roblox --kit "$OUT/$NAME" "$OUT/$NAME.mp4" | tee "$OUT/qa.txt"
node tools/policy-check.mjs --write "$OUT/$NAME.policy.md" "$OUT/$NAME.mp4"
echo "[make-roblox] $OUT"
