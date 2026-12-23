#!/usr/bin/env bash
# One command from a title to graded, quality-checked videos:
#   npm run make:title -- "Chiến dịch Điện Biên Phủ"
# Needs Claude credentials (`ant auth login`, or ANTHROPIC_API_KEY) or DEEPSEEK_API_KEY for the brief.
set -euo pipefail
cd "$(dirname "$0")"

TITLE=${1:?Usage: bash make-title.sh "<title>" [--beats N]}
shift
BRIEF=$(node tools/title-to-brief.mjs "$TITLE" "$@")
echo "[title] brief: $BRIEF"

NAME=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).name)' "$BRIEF")
SELECTION="out/${NAME}-selection.json"
bash make-brief.sh "$BRIEF" "$SELECTION"

mapfile -t VIDEOS < <(node -e '
  const s = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8"));
  console.log(`out/${s.scriptName}-lemo-${s.lemo.id}.mp4`);
  console.log(`out/${s.scriptName}-shotcraft-${s.shotcraft.id}.mp4`);
' "$SELECTION")
# Fails (non-zero) when any rubric criterion scores below 8.
node tools/qa-video.mjs "${VIDEOS[@]}"
