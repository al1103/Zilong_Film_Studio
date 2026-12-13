#!/usr/bin/env bash
# make-teardown.sh — render bản 3D "exploded teardown" ra out/shazam-teardown.mp4.
set -e
cd "$(dirname "$0")"

CHROME=${CHROME:-$(command -v google-chrome-stable || command -v google-chrome || command -v chromium || true)}
BROWSER_FLAG=""
[ -n "$CHROME" ] && BROWSER_FLAG="--browser-executable=$CHROME"

echo "[1/2] render frame -> out/td-frames/"
node bake.mjs
rm -rf out/td-frames && mkdir -p out/td-frames
npx remotion render src/index.js ShazamTeardown out/td-frames \
  --sequence --image-format=jpeg --jpeg-quality=92 \
  --concurrency="${CONCURRENCY:-2}" $BROWSER_FLAG --bundle-cache=false

echo "[2/2] grade + encode -> out/shazam-teardown.mp4"
./grade-teardown.sh
