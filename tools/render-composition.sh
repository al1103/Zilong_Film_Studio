#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

COMP=${1:?composition id required}
FRAME_DIR=${2:?frame output directory required}
QUALITY=${3:?JPEG quality required}
STYLE=${4:-${STYLE:-lowpoly-island}}
PROPS=${5:-}
CHROME=${CHROME:-$(command -v google-chrome-stable || command -v google-chrome || command -v chromium || true)}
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
if [ "$COMP" = BriefVideo ]; then
  [ -n "$PROPS" ] || { echo "BriefVideo requires serialized script props" >&2; exit 1; }
  case "$STYLE" in
    brace-expand) ;;
    *) node tools/resolve-style.mjs "$STYLE" >/dev/null ;;
  esac
  RENDER_ARGS+=("--props=$PROPS")
elif [ "$COMP" = Opuscraft ] || [ "$COMP" = OpuscraftGPU ]; then
  STYLE_PROPS=$(node tools/resolve-style.mjs "$STYLE")
  RENDER_ARGS+=("--props=$STYLE_PROPS")
  echo "Applying Lemo-Opuscar style: $STYLE"
fi

rm -rf "$FRAME_DIR"
mkdir -p "$FRAME_DIR"
npx remotion render src/index.js "$COMP" "$FRAME_DIR" "${RENDER_ARGS[@]}"
