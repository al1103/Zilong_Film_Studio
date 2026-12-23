#!/usr/bin/env bash
# make-shazam.sh — render short dọc 9:16 "Shazam fingerprint" ra out/shazam.mp4.
set -e
cd "$(dirname "$0")"

echo "[1/2] render frame -> out/shazam-frames/"
node bake.mjs
bash tools/render-composition.sh Shazam out/shazam-frames 94

echo "[2/2] grade + encode -> out/shazam.mp4"
./grade-shazam.sh
# The finished file itself (owner 23/12): static, empty, looping or copied pictures and tiny text stop the delivery.
python3 tools/render-check.py out/shazam.mp4
