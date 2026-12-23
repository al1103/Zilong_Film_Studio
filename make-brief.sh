#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

SCRIPT=${1:?Usage: bash make-brief.sh <script.json>}
SELECTION=${2:-out/brief-style-selection.json}
# Story gate (owner 23/12: "cốt truyện phải hay mạch lạc"): stops a new brief with no spine or loose links.
node tools/brief-gate.mjs "$SCRIPT"
node tools/ensure-sim.mjs

# Voice first: beats stretch to fit their narration before anything is timed.
SCRIPT_NAME=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).name || "brief")' "$SCRIPT")
NARRATED="out/${SCRIPT_NAME}-narrated.json"
NARRATION=$(node tools/narrate-brief.mjs "$SCRIPT" "$NARRATED" "out/${SCRIPT_NAME}-narration")
AUDIO_TRACK=$(node -e 'console.log(JSON.parse(process.argv[1]).track || "")' "$NARRATION")
SCRIPT=$NARRATED
[ -n "$AUDIO_TRACK" ] && echo "[narrate] voice track: $AUDIO_TRACK" || echo "[narrate] no voice track; captions only"
node tools/analyze-brief.mjs "$SCRIPT" "$SELECTION"

mode_of() {
  node -e '
    const selection = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
    const choice = selection[process.argv[2]];
    const mode = choice && choice.renderMode && choice.renderMode.mode;
    if (mode !== "dom" && mode !== "3d") {
      console.error(`Missing or invalid renderMode for "${process.argv[2]}"; expected dom or 3d.`);
      process.exit(1);
    }
    console.log(mode);
  ' "$SELECTION" "$1"
}

NAME=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).scriptName)' "$SELECTION")
DURATION=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).video.durationInFrames)' "$SELECTION")
PAD=$(node -e 'console.log(String(Number(process.argv[1]) - 1).length)' "$DURATION")
RESEARCH="out/${NAME}-research.json"
LEMO_STYLE=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).lemo.id)' "$SELECTION")
LEMO_GRADE=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).lemo.gradeStyle)' "$SELECTION")
LEMO_MODE=$(mode_of lemo)
SHOTCRAFT_STYLE=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).shotcraft.id)' "$SELECTION")
SHOTCRAFT_ADAPTER=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).shotcraft.renderAdapter)' "$SELECTION")
SHOTCRAFT_GRADE=$(node -e 'const s=JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).shotcraft; console.log(s.gradeStyle || s.renderAdapter)' "$SELECTION")
SHOTCRAFT_MODE=$(mode_of shotcraft)
BLENDER_BIN=${BLENDER_BIN:-$(command -v blender || true)}
BACKEND_REQUEST=$(node tools/quality-config.mjs scenes.backend)
RENDERER_JSON=$(node tools/select-brief-renderer.mjs "$SELECTION" "$BACKEND_REQUEST" "$BLENDER_BIN")
RENDERER_BACKEND=$(node -e 'console.log(JSON.parse(process.argv[1]).backend)' "$RENDERER_JSON")
RENDERER_REASON=$(node -e 'console.log(JSON.parse(process.argv[1]).reason)' "$RENDERER_JSON")
node tools/record-brief-renderer.mjs "$SELECTION" "$RENDERER_BACKEND" "$RENDERER_REASON"

if ! node tools/research-brief.mjs "$SCRIPT" "$RESEARCH"; then
  echo "[research] failed; continuing without researched images (see warning above)." >&2
  RESEARCH=""
fi

VARIANTS=$(node -e 'console.log((JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).variants || ["lemo", "shotcraft"]).join(" "))' "$SELECTION")
OUTPUTS=()
for VARIANT in $VARIANTS; do
  if [ "$VARIANT" = lemo ]; then
    PICKED_STYLE=$LEMO_STYLE
  else
    PICKED_STYLE=$SHOTCRAFT_STYLE
  fi
  FRAMES="out/${NAME}-${VARIANT}-frames"
  OUTPUT="out/${NAME}-${VARIANT}-${PICKED_STYLE}.mp4"
  PROPS_ARGS=("$SELECTION" "$VARIANT" "$RESEARCH" "$RENDERER_BACKEND")
  if [ "$RENDERER_BACKEND" = blender ]; then
    BLENDER_MANIFEST="public/brief-blender-assets/${NAME}-${VARIANT}/manifest.json"
    echo "[$VARIANT] generating historical scene plates with Blender ($PICKED_STYLE)"
    node tools/render-blender-scenes.mjs "$SELECTION" "$VARIANT" "$BLENDER_BIN"
    PROPS_ARGS+=("$BLENDER_MANIFEST")
  fi
  PROPS="out/${NAME}-${VARIANT}-props.json"
  node tools/brief-props.mjs "${PROPS_ARGS[@]}" > "$PROPS"
  if [ "$VARIANT" = lemo ]; then
    RENDER_STYLE=$LEMO_STYLE
    GRADE_STYLE=$LEMO_GRADE
    MODE=$LEMO_MODE
  else
    RENDER_STYLE=$SHOTCRAFT_ADAPTER
    GRADE_STYLE=$SHOTCRAFT_GRADE
    MODE=$SHOTCRAFT_MODE
  fi

  echo "[$VARIANT] rendering $PICKED_STYLE using $RENDER_STYLE (mode: $MODE; backend: $RENDERER_BACKEND; grade: $GRADE_STYLE)"
  echo "[$VARIANT] renderer selection: $RENDERER_REASON"
  bash tools/render-composition.sh BriefVideo "$FRAMES" 94 "$RENDER_STYLE" "$PROPS"
  AUDIO="$AUDIO_TRACK" STYLE="$GRADE_STYLE" bash grade.sh "$FRAMES/element-%0${PAD}d.jpeg" "$OUTPUT"
  OUTPUTS+=("$OUTPUT")
done

# The finished file itself (owner 23/12): static, empty, looping or copied pictures and tiny text stop the delivery.
for OUTPUT in "${OUTPUTS[@]}"; do
  python3 tools/render-check.py "$OUTPUT" --write "${OUTPUT%.mp4}.render-check.md"
done

printf "\nĐã tạo:\n"
printf "  %s\n" "${OUTPUTS[@]}"
