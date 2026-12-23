#!/usr/bin/env bash
# make.sh — chạy một phát ra phim. 3 bước, không bước nào phụ thuộc mạng.
set -e
cd "$(dirname "$0")"

COMP=${COMP:-Opuscraft}
STYLE=${STYLE:-lowpoly-island}

node tools/resolve-style.mjs "$STYLE" >/dev/null
GRADE_STYLE=$(node tools/resolve-style.mjs --grade "$STYLE")

echo "[1/3] bake vật lý  ->  public/sim.json"
node bake.mjs

echo "[2/3] render [$STYLE] ->  out/frames/"
bash tools/render-composition.sh "$COMP" out/frames 94 "$STYLE"

echo "[3/3] grade + encode -> out/opuscraft.mp4"
STYLE="$GRADE_STYLE" bash grade.sh

echo
echo "xong: out/opuscraft.mp4"
# The finished file itself (owner 23/12): static, empty, looping or copied pictures and tiny text stop the delivery.
python3 tools/render-check.py out/opuscraft.mp4
