#!/usr/bin/env bash
# make.sh — chạy một phát ra phim. 3 bước, không bước nào phụ thuộc mạng.
set -e
cd "$(dirname "$0")"

CHROME=${CHROME:-$(command -v google-chrome-stable || command -v google-chrome || command -v chromium || true)}
BROWSER_FLAG=""
[ -n "$CHROME" ] && BROWSER_FLAG="--browser-executable=$CHROME"
COMP=${COMP:-Opuscraft}

echo "[1/3] bake vật lý  ->  public/sim.json"
node bake.mjs

echo "[2/3] render frame ->  out/frames/"
rm -rf out/frames && mkdir -p out/frames
npx remotion render src/index.js "$COMP" out/frames \
  --sequence --image-format=jpeg --jpeg-quality=94 \
  --concurrency="${CONCURRENCY:-2}" $BROWSER_FLAG --bundle-cache=false

echo "[3/3] grade + encode -> out/opuscraft.mp4"
./grade.sh

echo
echo "xong: out/opuscraft.mp4"
