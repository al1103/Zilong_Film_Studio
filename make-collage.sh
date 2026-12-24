#!/usr/bin/env bash
# make-collage.sh — brief lịch sử thành phim cắt giấy dán (comic.look "collage", docs/collage.md):
#   bash make-collage.sh examples/collage/mona-lisa-theft.json [out.mp4]
# Ra: mp4 không lời, không nhạc (ambience + foley + SFX), .srt, .kit.md, 3 thumbnail.
# Env: COLLAGE_SKILL_DIR, COLLAGE_ASSETS, COLLAGE_RENDERER=playwright|qt, QT_PYTHON, COLLAGE_WORKERS,
# COLLAGE_SAMPLES (12), COLLAGE_SCALE (1). STILLS="0.5 4 9" chỉ vẽ vài khung để xem rồi dừng.
set -euo pipefail
cd "$(dirname "$0")"

BRIEF=${1:?Usage: bash make-collage.sh <brief.json> [out.mp4]}
NAME=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).name)' "$BRIEF")
OUT=${2:-out/${NAME}-collage.mp4}
WORK=out/${NAME}-collage
mkdir -p "$WORK" "$(dirname "$OUT")"
export SCALE=${COLLAGE_SCALE:-1} SAMPLES=${COLLAGE_SAMPLES:-12} FPS=30

BRIEF_IN=${COLLAGE_BRIEF_IN:-$BRIEF}   # brief gốc: .facts.md và thư mục ảnh nằm cạnh nó (make-comic có thể đưa bản đã review)
BESIDE="$(dirname "$BRIEF_IN")/${NAME}-assets"
if [ -z "${COLLAGE_ASSETS:-}" ] && [ -d "$BESIDE" ]; then export COLLAGE_ASSETS=$BESIDE; fi
export GATE_LOOK=collage                                  # luật tay nghề cho phim vẽ con rối không áp ở đây
GATE_BRIEF_IN=$BRIEF_IN node tools/brief-gate.mjs "$BRIEF"  # cổng cốt truyện và .facts.md
python3 tools/collage/build.py prepare "$BRIEF" "$WORK"  # thiếu ảnh: in prompt rồi dừng
# Kiểm chính sách YouTube trước khi dựng (chữ, nguồn số liệu, AI, nhạc đã biết từ brief): trượt thì không mất giờ dựng.
PRE="$WORK/preflight/$(basename "${OUT%.mp4}")"
rm -rf "$WORK/preflight" && mkdir -p "$WORK/preflight"
python3 tools/comic-history/kit.py --text-only "$BRIEF" "$WORK/timeline.json" "$PRE.mp4" > /dev/null
PREFACTS="${BRIEF_IN%.json}.facts.md"; [ -f "$PREFACTS" ] || PREFACTS=""
node tools/policy-check.mjs ${PREFACTS:+--facts "$PREFACTS"} "$PRE"

RENDERER=${COLLAGE_RENDERER:-}
if [ -z "$RENDERER" ]; then
  if node -e 'import("playwright").catch(()=>process.exit(1))' 2>/dev/null; then RENDERER=playwright; else RENDERER=qt; fi
fi
QT_PYTHON=${QT_PYTHON:-$(for p in python3 /usr/bin/python3.12; do "$p" -c 'import PyQt6.QtWebEngineWidgets' 2>/dev/null && { echo "$p"; break; }; done)}
shoot() {  # shoot OUT_DIR seq FROM TO | still "t t"
  local dir=$1; shift
  if [ "$RENDERER" = playwright ]; then
    node tools/collage/capture.mjs "$WORK/web" "$dir" "$@"
  else
    [ -n "$QT_PYTHON" ] || { echo "[collage] cần Playwright (npm i --no-save playwright) hoặc PyQt6 QtWebEngine" >&2; exit 1; }
    local x=(); command -v xvfb-run >/dev/null && x=(xvfb-run -a)
    ${x[@]+"${x[@]}"} "$QT_PYTHON" tools/collage/render_qt.py "$WORK/web" "$dir" "$@"
  fi
}

END=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1], "utf8")).end)' "$WORK/timeline.json")
rm -rf "$WORK/look" "$WORK/frames"
if [ -n "${STILLS:-}" ]; then
  shoot "$WORK/look" still "$STILLS"
  echo "[collage] khung xem trước: $WORK/look"
  exit 0
fi
# Cổng hình: một khung mỗi 2,5 giây, đo trước khi dựng cả phim.
shoot "$WORK/look/frames" still "$(node -e 'const e=+process.argv[1];const t=[];for(let s=0.8;s<e;s+=2.5)t.push(s.toFixed(2));console.log(t.join(" "))' "$END")"
for f in "$WORK"/look/frames/*.jpg; do ffmpeg -v error -y -i "$f" "${f%.jpg}.png"; done   # frame-quality đọc PNG
node tools/brief-gate.mjs "$BRIEF" --frames "$WORK/look/frames"
# Như make-comic.sh: PREVIEW_ONLY=1 dừng ở khung xem trước, không dựng cả phim.
if [ "${PREVIEW_ONLY:-0}" = 1 ]; then echo "[collage] khung xem trước: $WORK/look/frames"; exit 0; fi

WORKERS=${COLLAGE_WORKERS:-$([ "$RENDERER" = qt ] && echo 4 || echo 2)}
echo "[collage] dựng ${END}s bằng $RENDERER, $WORKERS tiến trình"
PIDS=()
for k in $(seq 0 $((WORKERS - 1))); do
  STEP=$WORKERS OFF=$k shoot "$WORK/frames" seq 0 "$END" > "$WORK/render-$k.log" 2>&1 &
  PIDS+=($!)
done
for p in "${PIDS[@]}"; do wait "$p" || { echo "[collage] dựng lỗi, xem $WORK/render-*.log" >&2; exit 1; }; done

python3 tools/collage/build.py captions "$WORK"
python3 tools/collage/audio.py "$WORK/timeline.json" "$WORK/bed-raw.wav"
bash tools/comic-history/loudness.sh "$WORK/bed-raw.wav" "$WORK/bed.wav" -20
ffmpeg -v error -y -framerate 30 -i "$WORK/final/f%05d.jpg" -i "$WORK/bed.wav" \
  -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset medium -crf 20 -maxrate 20M -bufsize 40M \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k -shortest -movflags +faststart "$OUT"

python3 tools/comic-history/kit.py "$BRIEF" "$WORK/timeline.json" "$OUT" >&2
FACTS="${BRIEF_IN%.json}.facts.md"; [ -f "$FACTS" ] || FACTS=""
node tools/policy-check.mjs ${FACTS:+--facts "$FACTS"} --write "${OUT%.mp4}.policy.md" "$OUT"
python3 tools/render-check.py "$OUT" --brief "$BRIEF" --layout "$WORK/timeline.json" --write "${OUT%.mp4}.render-check.md"
node tools/giao-check.mjs "$OUT" --brief "$BRIEF_IN"
echo "[collage] xong: $OUT"
