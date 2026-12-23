#!/usr/bin/env bash
# make-roblox.sh <spec.json> [out dir] — a Roblox-style (blocky R6) Short from a shot spec:
#   1. Blender preview (tools/roblox/obby_short.py), sound made in code: no voice, and by default no
#      music (ambience, foley, hard SFX only; delivery.audio in opuscraft.config.json)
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

# Story gate (owner 23/12: "cốt truyện phải hay mạch lạc"): stops a new brief with no spine or loose links.
node tools/brief-gate.mjs "$SPEC"
python3 tools/roblox/faces.py "$WORK/faces"
# Picture gate (owner 23/12: "chất lượng phải tốt"): the middle frame of every shot first; bare or burnt-out
# shots stop here, before the full render.
rm -rf "$WORK/prev" && mkdir -p "$WORK/prev"
for f in $(node -e 'const s=JSON.parse(require("fs").readFileSync(process.argv[1]));for(const x of s.shots)console.log(Math.floor((x.start+x.end)/2*(s.fps||30)))' "$SPEC"); do
  # shellcheck disable=SC2086
  blender -b --factory-startup --python tools/roblox/obby_short.py -- --spec "$SPEC" --faces "$WORK/faces" \
    --out "$WORK/prev" --res $RES --samples "$SAMPLES" --engine "$ENGINE" --frames "$f-$f" > "$WORK/preview.log" 2>&1
done
node tools/brief-gate.mjs "$SPEC" --frames "$WORK/prev"
# shellcheck disable=SC2086
blender -b --factory-startup --python tools/roblox/obby_short.py -- --spec "$SPEC" --faces "$WORK/faces" \
  --out "$WORK/frames" --res $RES --samples "$SAMPLES" --engine "$ENGINE" ${ROBLOX_FRAMES:+--frames $ROBLOX_FRAMES} \
  > "$WORK/blender.log" 2>&1
# The delivered sound (owner 18/12, delivery.audio): no voice, no music, only ambience, foley and
# hard SFX; the music is kept apart in $WORK/music-stem.wav. DELIVER_MUSIC=1 puts it back for one run.
AUDIO_FLAGS=()
[ "$(node tools/quality-config.mjs delivery.music)" = true ] || AUDIO_FLAGS+=(--no-music)
[ "$(node tools/quality-config.mjs delivery.musicStem)" = true ] && AUDIO_FLAGS+=("--music-stem=$WORK/music-stem.wav")
python3 tools/roblox/audio.py "$SPEC" "$WORK/mix.wav" ${AUDIO_FLAGS[@]+"${AUDIO_FLAGS[@]}"}
bash tools/comic-history/loudness.sh "$WORK/mix.wav" "$WORK/mix14.wav"
python3 tools/roblox/compose.py "$SPEC" "$WORK/frames" "$WORK/mix14.wav" "$OUT"
node tools/roblox/studio-kit.mjs "$SPEC" "$OUT/studio-kit" --faces "$WORK/faces"
node tools/qa-video.mjs --genre story --style roblox --kit "$OUT/$NAME" "$OUT/$NAME.mp4" | tee "$OUT/qa.txt"
node tools/policy-check.mjs --write "$OUT/$NAME.policy.md" "$OUT/$NAME.mp4"
# The finished file itself (owner 23/12): static, empty, looping or copied pictures and tiny text stop the delivery.
python3 tools/render-check.py "$OUT/$NAME.mp4" --brief "$SPEC" --write "$OUT/$NAME.render-check.md"
# Delivery set complete (docs/quy-trinh.md): a missing file or a failed report stops here.
node tools/giao-check.mjs "$OUT/$NAME.mp4" --brief "$SPEC"
echo "[make-roblox] $OUT"
