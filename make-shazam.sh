#!/usr/bin/env bash
# make-shazam.sh — render short dọc 9:16 "Shazam fingerprint" ra out/shazam.mp4.
set -e
cd "$(dirname "$0")"

CHROME=${CHROME:-$(command -v google-chrome-stable || command -v google-chrome || command -v chromium || true)}
BROWSER_FLAG=""
[ -n "$CHROME" ] && BROWSER_FLAG="--browser-executable=$CHROME"

echo "[1/2] render frame -> out/shazam-frames/"
node bake.mjs
rm -rf out/shazam-frames && mkdir -p out/shazam-frames
npx remotion render src/index.js Shazam out/shazam-frames \
  --sequence --image-format=jpeg --jpeg-quality=94 \
  --concurrency="${CONCURRENCY:-2}" $BROWSER_FLAG --bundle-cache=false

echo "[2/2] grade + encode -> out/shazam.mp4"
./grade-shazam.sh
