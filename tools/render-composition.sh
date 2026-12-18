#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

COMP=${1:?composition id required}
FRAME_DIR=${2:?frame output directory required}
QUALITY=${3:?JPEG quality required}
STYLE=${4:-${STYLE:-lowpoly-island}}
PROPS=${5:-}
# CHROME=none lets Remotion use its own headless shell (GitHub Actions does this).
if [ "${CHROME:-}" = none ]; then
  CHROME=""
else
  CHROME=${CHROME:-$(command -v google-chrome-stable || command -v google-chrome || command -v chromium || true)}
fi
if [ -z "$CHROME" ] && [ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]; then
  CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
fi
RENDER_ARGS=(
  --sequence
  --image-format=jpeg
  "--jpeg-quality=$QUALITY"
  "--concurrency=${CONCURRENCY:-2}"
  --bundle-cache=false
)
[ -z "$CHROME" ] || RENDER_ARGS+=("--browser-executable=$CHROME")
# REMOTION_FRAMES=90-299 renders a range; REMOTION_ENTRY=<bundle dir> skips re-bundling.
[ -z "${REMOTION_FRAMES:-}" ] || RENDER_ARGS+=("--frames=$REMOTION_FRAMES")
ENTRY=${REMOTION_ENTRY:-src/index.js}
if [ "$COMP" = BriefVideo ]; then
  [ -n "$PROPS" ] || { echo "BriefVideo requires serialized script props" >&2; exit 1; }
  case "$STYLE" in
    brace-expand) ;;
    *) node tools/resolve-style.mjs "$STYLE" >/dev/null ;;
  esac
  # Large briefs overflow the argument limit, so props travel through a file.
  if [ -f "$PROPS" ]; then
    RENDER_ARGS+=("--props=$PROPS")
  else
    PROPS_FILE=$(mktemp "${TMPDIR:-/tmp}/opuscraft-props.XXXXXX.json")
    trap 'rm -f "$PROPS_FILE"' EXIT
    printf '%s' "$PROPS" > "$PROPS_FILE"
    RENDER_ARGS+=("--props=$PROPS_FILE")
  fi
elif [ "$COMP" = Opuscraft ] || [ "$COMP" = OpuscraftGPU ]; then
  STYLE_PROPS=$(node tools/resolve-style.mjs "$STYLE")
  RENDER_ARGS+=("--props=$STYLE_PROPS")
  echo "Applying Lemo-Opuscar style: $STYLE"
fi

rm -rf "$FRAME_DIR"
mkdir -p "$FRAME_DIR"
npx remotion render "$ENTRY" "$COMP" "$FRAME_DIR" "${RENDER_ARGS[@]}"
