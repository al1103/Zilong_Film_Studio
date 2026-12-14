#!/usr/bin/env bash
# make-teardown.sh — render bản 3D "exploded teardown" ra out/shazam-teardown.mp4.
set -e
cd "$(dirname "$0")"

echo "[1/2] render frame -> out/td-frames/"
node bake.mjs
bash tools/render-composition.sh ShazamTeardown out/td-frames 92

echo "[2/2] grade + encode -> out/shazam-teardown.mp4"
./grade-teardown.sh
