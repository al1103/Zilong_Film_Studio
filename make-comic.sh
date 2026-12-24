#!/usr/bin/env bash
# make-comic.sh — a brief with a "comic" section to a finished, quality-checked
# film in the Lemo-Opuscar comic-history style (docs/comic-history.md):
#   bash make-comic.sh examples/comic-history/cannae.json [out.mp4]
# Steps: narration (narrate-brief) -> captions (chunkCaption) -> map shapes
# (Natural Earth) -> frames (tools/comic-history/render.py) -> sound
# (tools/comic-history/audio.py, -14 LUFS) -> grade.sh STYLE=comic-history ->
# publishing kit (tools/comic-history/kit.py: .srt, .kit.md, 3 thumbnails) -> QA
# (also the phone layout from timeline.json and the kit).
# Paper-puppet characters (optional): sides (and comic.cast members) with "puppet":
# {"look": ...} get a character sheet from Gemini when GEMINI_API_KEY is set
# (tools/comic-history/sheets.py), or from PUPPET_SHEETS=<dir with A.png, B.png,
# meredith.png, ...>; each sheet is
# keyed, cut into parts and rigged (extract.py, puppet.py). With neither, the
# film renders without puppets, as before.
# It also writes <out>-no-voice.mp4, the file to deliver: the same picture with no
# voice and, by default, only ambience, foley and hard SFX (no music; delivery.audio
# in opuscraft.config.json, owner 18/12), ducked where the lines go, -20 LUFS, for a
# voice you record yourself to the .srt. The score is kept apart as
# $WORK/music-stem.wav (delivery.musicStem). On by default (narration.noVoiceCut);
# NO_VOICE=0 skips it for one run, DELIVER_MUSIC=1 puts the music back in it.
# Before the full render, "preflight" runs every end-of-run check that needs no video (QA on story, speech rate,
# length, layout and kit words; the YouTube policy check), so those fail in the first minute or two.
# Drawn frames are kept between runs while nothing on screen changes (tools/frame-key.mjs): a rerun after a
# stop, or after changing only title / description / tags, draws none again. FRESH_FRAMES=1 draws all.
# Needs python3 with numpy, scipy and Pillow, and ffmpeg.
set -euo pipefail
cd "$(dirname "$0")"

BRIEF=${1:?Usage: bash make-comic.sh <brief.json> [out.mp4]}
BRIEF_IN=$BRIEF   # the brief as given (its .facts.md sits beside it)
NAME=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).name)' "$BRIEF")
OUT=${2:-out/${NAME}-comic-history.mp4}
WORK=out/${NAME}-comic
mkdir -p "$WORK"
# Frame shape from the brief's "format": short (1080x1920, default) or long (1920x1080,
# long-form films, docs/longform.md). Scene backdrops ("image" on a scene panel) are
# looked up in $BACKDROPS, by default the brief's own folder.
export COMIC_FORMAT=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).format || "short")' "$BRIEF")
export BACKDROPS=${BACKDROPS:-$(cd "$(dirname "$BRIEF")" && pwd)}
echo "[comic] format: $COMIC_FORMAT"

# Which renderer builds this brief (tools/collage/look.mjs). Collage films have their own picture gates, so the
# drawn-puppet craft rules of the story gate are told to step aside.
WANT_LOOK=$(node tools/collage/look.mjs "$BRIEF")
if [ "$WANT_LOOK" = collage ]; then export GATE_LOOK=collage; fi

# Story gate (owner 23/12: "cốt truyện phải hay mạch lạc"): stops a new brief with no spine or loose links.
node tools/brief-gate.mjs "$BRIEF"

# Retention review (tools/review-script.mjs): a second model reads the script as a
# scrolling viewer would, names the beat and line that lose them, and rewrites only
# those lines. Feedback lands in out/<name>.review.md. Skipped with REVIEW=0, when the
# brief already has a newer <brief>.review.md beside it (title-to-brief reviewed it), or
# when no Claude or DeepSeek credentials are set (the original brief is used, with a warning).
REVIEW_NOTE="${BRIEF%.json}.review.md"
if [ "${REVIEW:-1}" != 0 ] && ! { [ -f "$REVIEW_NOTE" ] && [ "$REVIEW_NOTE" -nt "$BRIEF" ]; }; then
  set +e
  node tools/review-script.mjs "$BRIEF" --fix "$WORK/brief.reviewed.json" --report "out/${NAME}.review.md" --rounds "${REVIEW_ROUNDS:-2}"
  STATUS=$?
  set -e
  if [ "$STATUS" = 2 ]; then
    echo "[comic] script review could not run (no Claude or DeepSeek credentials?); using the brief as written" >&2
  else
    [ "$STATUS" = 1 ] && echo "[comic] the reviewer still has notes; see out/${NAME}.review.md" >&2
    if [ "$STATUS" = 1 ] && [ "${REVIEW_STRICT:-0}" = 1 ]; then exit 1; fi
    BRIEF=$WORK/brief.reviewed.json
  fi
fi

# Collage look (owner 23/12: "Thêm vào studio", "config chuyển qua full"): a vertical history brief with no
# look of its own, or with comic.look "collage", is built by make-collage.sh (paper cut-outs in 3D, docs/collage.md).
if [ "$WANT_LOOK" = collage ]; then
  export COLLAGE_BRIEF_IN=$BRIEF_IN
  exec bash make-collage.sh "$BRIEF" ${2:+"$2"}
fi

# History stage (owner, Dec 18: "mỗi bản đồ và mũi tên không gây hứng thú giữ chân người xem"):
# a history Short that is mostly map, has too few drawn scenes or close-ups, or goes more than
# 4 s with nothing new stops here, before any narration or render (checkStage in
# tools/retention-rules.mjs, limits in shotcraft/retention-rules.json "stage"). STAGE_CHECK=0 skips it.
if [ "${STAGE_CHECK:-1}" != 0 ]; then
  node --input-type=module -e '
    import fs from "node:fs";
    import { checkStage } from "./tools/retention-rules.mjs";
    const problems = checkStage(JSON.parse(fs.readFileSync(process.argv[1], "utf8")));
    for (const p of problems) console.error("[comic] stage: " + p);
    process.exit(problems.length ? 1 : 0);
  ' "$BRIEF" || { echo "[comic] the brief is mostly map: fix the stage notes above (docs/retention-rules.md, Sân khấu lịch sử)" >&2; exit 1; }
fi

# The built-in voice for this style: flite "rms", at the speed in opuscraft.config.json:
# narration.shortTempo 1.23 (Shorts, about 185 words a minute while talking; the user's
# choice on Dec 16, 1.36 read too fast) and narration.longTempo 1.06 (long-form, about 165),
# so the user's own read can follow the .srt. OPUSCRAFT_FLITE_TEMPO overrides both.
export OPUSCRAFT_FLITE_VOICE=${OPUSCRAFT_FLITE_VOICE:-rms}
if [ "$COMIC_FORMAT" = long ]; then
  export OPUSCRAFT_FLITE_TEMPO=${OPUSCRAFT_FLITE_TEMPO:-$(node tools/quality-config.mjs narration.longTempo)}
  # Long films: a lighter encode so a 7-10 minute file stays under 100 MB.
  export GRADE_CRF=${GRADE_CRF:-23}
else
  export OPUSCRAFT_FLITE_TEMPO=${OPUSCRAFT_FLITE_TEMPO:-$(node tools/quality-config.mjs narration.shortTempo)}
fi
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

# The look (comic.look): "paper" (the paper map and puppets), "page" (the paper look with
# speech bubbles and bigger puppets: the default for history briefs), "kinetic"
# (big moving type and a live infographic, tools/comic-history/kinetic.py: no map, no puppets)
# or "3d" (the kinetic film rendered as a real 3D scene in Blender, tools/comic-history/fold3d.py,
# with the captions and readouts composited on top; slow: ~4 s a frame on CPU).
# A history brief with no look of its own takes comic.historyLook from opuscraft.config.json
# ("page" since 18/12, owner's choice: the Lemo demo film's bubbles, land stack, big puppets).
node -e '
  const fs = require("fs");
  const b = JSON.parse(fs.readFileSync(process.argv[1], "utf8"));
  const c = JSON.parse(fs.readFileSync("opuscraft.config.json", "utf8")).comic || {};
  if (b.comic && !b.comic.look && (b.genre || "history") === "history" && c.historyLook) {
    b.comic.look = c.historyLook === "collage" ? "page" : c.historyLook;   // only drawn films get here
    fs.writeFileSync(process.argv[1], JSON.stringify(b, null, 1));
  }' "$NARRATED"
LOOK=$(node -e 'console.log((JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).comic || {}).look || "paper")' "$NARRATED")
echo "[comic] look: $LOOK"
GRADE_STYLE=comic-history
# Picture gate (owner 23/12: "chất lượng phải tốt"): a frame every 2.5 s is drawn and measured first;
# bare scenes stop here, before the full render (tools/brief-gate.mjs --frames, limits in retention-rules.json "picture").
look_gate() {   # the renderer and its arguments, output folder left as "$WORK/look"
  rm -rf "$WORK/look" && mkdir -p "$WORK/look"
  "$@" --every 75
  node tools/brief-gate.mjs "$BRIEF" --frames "$WORK/look/frames"
}
# Everything the end-of-run checks can already tell from the brief and the timeline (story, speech rate, length,
# phone layout, kit words, YouTube policy) is checked here, before minutes of rendering and encoding.
preflight() {   # timeline.json of the look frames
  local base
  base="$WORK/preflight/$(basename "${OUT%.mp4}")"
  rm -rf "$WORK/preflight" && mkdir -p "$WORK/preflight"
  python3 tools/comic-history/kit.py --text-only "$NARRATED" "$1" "$base.mp4" > /dev/null
  node tools/qa-video.mjs --preflight --script "$NARRATED" --style "$GRADE_STYLE" --layout "$1" --kit "$base"
  local facts="${BRIEF_IN%.json}.facts.md"; [ -f "$facts" ] || facts=""
  node tools/policy-check.mjs ${facts:+--facts "$facts"} "$base"
}
if [ "$LOOK" = kinetic ]; then
  look_gate python3 tools/comic-history/kinetic.py "$NARRATED" "$WORK/chunks.json" "$WORK/look"
  python3 tools/comic-history/kinetic.py "$NARRATED" "$WORK/chunks.json" "$WORK"
  GRADE_STYLE=kinetic
elif [ "$LOOK" = 3d ]; then
  # 1) per-frame plan, 2) Blender plates (BLENDER_JOBS processes in parallel, plates already
  # rendered are kept unless PLATES_FRESH=1), 3) captions and readouts composited on top.
  python3 tools/comic-history/kinetic.py "$NARRATED" "$WORK/chunks.json" "$WORK" --plan
  PLATES=$WORK/plate
  [ "${PLATES_FRESH:-0}" = 1 ] && rm -rf "$PLATES"
  mkdir -p "$PLATES"
  N3=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).frames.length)' "$WORK/plan3d.json")
  if [ "$(ls "$PLATES" | grep -c '^plate-')" -lt "$N3" ]; then
    JOBS=${BLENDER_JOBS:-2}
    STEP=$(( (N3 + JOBS - 1) / JOBS ))
    PIDS=()
    for j in $(seq 0 $((JOBS - 1))); do
      A=$((j * STEP + 1)); B=$(( (j + 1) * STEP )); [ "$B" -gt "$N3" ] && B=$N3
      [ "$A" -gt "$B" ] && continue
      ${BLENDER:-blender} -b --factory-startup --python tools/comic-history/fold3d.py -- \
        "$WORK/plan3d.json" "$PLATES" --range "$A-$B" --scale "${PLATE_SCALE:-0.75}" \
        --samples "${PLATE_SAMPLES:-10}" --skip-existing > "$WORK/blender-$j.log" 2>&1 &
      PIDS+=($!)
    done
    for p in "${PIDS[@]}"; do wait "$p" || { echo "[comic] Blender failed, see $WORK/blender-*.log" >&2; exit 1; }; done
  fi
  python3 tools/comic-history/kinetic.py "$NARRATED" "$WORK/chunks.json" "$WORK" --plate "$PLATES"
  GRADE_STYLE=3d
else
python3 tools/comic-history/region.py "$NARRATED" "$WORK/region.json" ${NATURAL_EARTH:+"$NATURAL_EARTH"}

# Puppets: sheets you supply win, then Gemini fills in the rest; no sheet, no puppet.
SHEETS=$WORK/sheets
mkdir -p "$SHEETS"
if [ -n "${PUPPET_SHEETS:-}" ]; then
  for f in "$PUPPET_SHEETS"/*.png "$PUPPET_SHEETS"/*.roles.json; do
    [ -e "$f" ] && cp "$f" "$SHEETS/"
  done
fi
python3 tools/comic-history/sheets.py "$NARRATED" "$SHEETS" >&2 || echo "[comic] puppet sheets failed; going on without the missing ones" >&2
PUPPET_ARGS=()
FROM_SHEETS=""
for sheet in "$SHEETS"/*.png; do
  [ -e "$sheet" ] || continue
  side=$(basename "$sheet" .png)
  if python3 tools/comic-history/extract.py "$sheet" "$WORK/puppets/$side" >&2; then
    PUPPET_ARGS=(--puppets "$WORK/puppets")
    FROM_SHEETS="$FROM_SHEETS$side,"
  else
    echo "[comic] could not cut puppet $side; it is left out" >&2
  fi
done
# Flat 2D characters drawn in code (comic.characters "flat", the default in opuscraft.config.json;
# "none" keeps the old rule): every side or cast member with a "puppet" but no rig from a sheet
# gets one from tools/comic-history/flatcast.py, so history videos never wait for drawings.
CHARACTERS=$(python3 -c 'import json,sys
b=json.load(open(sys.argv[1])); c=json.load(open("opuscraft.config.json"))
print(b.get("comic",{}).get("characters") or c.get("comic",{}).get("characters","none"))' "$NARRATED")
if [ "$CHARACTERS" = "flat" ]; then
  # Only rigs cut from a sheet in this run are kept; flat rigs are drawn again every run, so a
  # look changed in the brief is never hidden by a rig left over from an earlier run.
  # Owner 18/12: research before drawing. flatcast exits 3 when a look has no web sources
  # (figures.json, outfit-sources.json or puppet.flat.sources); the run stops then.
  FLAT_RC=0
  python3 tools/comic-history/flatcast.py "$NARRATED" "$WORK/puppets" --skip "$FROM_SHEETS" --sheet >&2 || FLAT_RC=$?
  if [ "$FLAT_RC" = 3 ]; then
    echo "[comic] stop: research the characters on the web first (docs/comic-history.md, Research before drawing)" >&2
    exit 1
  elif [ "$FLAT_RC" = 0 ]; then
    [ -n "$(ls "$WORK/puppets" 2>/dev/null)" ] && PUPPET_ARGS=(--puppets "$WORK/puppets")
  else
    echo "[comic] flat characters failed; going on without them" >&2
  fi
fi
look_gate python3 tools/comic-history/render.py "$NARRATED" "$WORK/chunks.json" "$WORK/region.json" "$WORK/look" ${PUPPET_ARGS[@]+"${PUPPET_ARGS[@]}"}
preflight "$WORK/look/timeline.json"
# A draft to look at before paying for the full render: a frame every 2.5 s, then stop.
if [ "${PREVIEW_ONLY:-0}" = 1 ]; then echo "[comic] preview: $WORK/look/frames"; exit 0; fi
# Frames from an earlier run of the same film are kept (tools/frame-key.mjs); anything that changes the
# picture changes the key and draws them all again.
KEY=$(node tools/frame-key.mjs "$NARRATED" "$WORK/chunks.json" "$WORK/region.json" "$WORK/puppets")
if [ "${FRESH_FRAMES:-0}" = 1 ] || [ "$(cat "$WORK/frames.key" 2>/dev/null)" != "$KEY" ]; then
  rm -rf "$WORK/frames" && mkdir -p "$WORK/frames"
  echo "$KEY" > "$WORK/frames.key"
fi
python3 tools/comic-history/render.py "$NARRATED" "$WORK/chunks.json" "$WORK/region.json" "$WORK" --missing ${PUPPET_ARGS[@]+"${PUPPET_ARGS[@]}"}
fi
python3 tools/comic-history/audio.py "$WORK/timeline.json" "$TRACK" "$WORK/mix-raw.wav"
bash tools/comic-history/loudness.sh "$WORK/mix-raw.wav" "$WORK/mix.wav" -14

AUDIO="$WORK/mix.wav" STYLE=$GRADE_STYLE bash grade.sh "$WORK/frames/frame-%05d.png" "$OUT"
# Publishing kit beside the video: .srt, .kit.md (title, description, tags), 3 thumbnails.
python3 tools/comic-history/kit.py "$NARRATED" "$WORK/timeline.json" "$OUT" >&2
node tools/qa-video.mjs --script "$NARRATED" --style "$GRADE_STYLE" --layout "$WORK/timeline.json" --kit auto "$OUT"
# YouTube policy check (docs/youtube-policy.md): AI-disclosure answer, music source, sourced health
# claims, honest thumbnails, context on screen, variety against recent videos. Fails the run on a FAIL.
FACTS="${BRIEF_IN%.json}.facts.md"; [ -f "$FACTS" ] || FACTS=""
node tools/policy-check.mjs ${FACTS:+--facts "$FACTS"} --write "${OUT%.mp4}.policy.md" "$OUT"
if [ "$(node tools/quality-config.mjs narration.noVoiceCut)" = true ]; then
  DELIVER_FLAGS=(--no-voice)
  [ "$(node tools/quality-config.mjs delivery.music)" = true ] || DELIVER_FLAGS+=(--no-music)
  [ "$(node tools/quality-config.mjs delivery.musicStem)" = true ] && DELIVER_FLAGS+=("--music-stem=$WORK/music-stem.wav")
  python3 tools/comic-history/audio.py "${DELIVER_FLAGS[@]}" "$WORK/timeline.json" "$TRACK" "$WORK/bed-raw.wav"
  bash tools/comic-history/loudness.sh "$WORK/bed-raw.wav" "$WORK/bed.wav" -20
  ffmpeg -v error -y -i "$OUT" -i "$WORK/bed.wav" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest "${OUT%.mp4}-no-voice.mp4"
  echo "[comic] no-voice cut: ${OUT%.mp4}-no-voice.mp4"
fi
# Two hooked parts when the brief asks for them ("parts", docs/longform.md).
if node -e 'process.exit(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).parts ? 0 : 1)' "$BRIEF"; then
  bash tools/comic-history/parts.sh "$BRIEF" "$WORK" "$OUT"
fi
# The finished file itself (owner 23/12): static, empty, looping or copied pictures and tiny text stop the delivery.
FINAL="$OUT"; [ -f "${OUT%.mp4}-no-voice.mp4" ] && FINAL="${OUT%.mp4}-no-voice.mp4"
python3 tools/render-check.py "$FINAL" --brief "$BRIEF" --layout "$WORK/timeline.json" --write "${OUT%.mp4}.render-check.md"
# Delivery set complete (docs/quy-trinh.md): a missing file or a failed report stops here.
node tools/giao-check.mjs "$FINAL" --brief "$BRIEF_IN"
