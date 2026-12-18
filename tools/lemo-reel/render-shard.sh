#!/usr/bin/env bash
# Render one shard of the Lemo reel: for each style, the picture-only prep of its original
# demo (tools/lemo-reel/prep.mjs: fonts, small assets), then an 8 s window of the film from
# the original code, labelled "#NNN id". With REEL_FILMS=1 it fetches the upstream demo film
# and scores the render against it; with REEL_CURRENT=<dir of NNN-id.mp4> it also scores the
# repo's own style-reel clip (the preset render) against the same film.
# Usage: bash tools/lemo-reel/render-shard.sh <shard-index> <shards> <styles|all> <out-dir>
# Env: REEL_FILMS, REEL_CURRENT, REEL_LOG_PREVIEW, REEL_WORKERS (default 2), LEMO_ANGLE.
# See docs/lemo-reel.md.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
REPO=$PWD
LIB=$REPO/shotcraft/lemo-opuscar/original

INDEX=${1:?shard index}
SHARDS=${2:?shard count}
STYLES=${3:-all}
OUT=${4:-out/lemo-reel/clips}
FONT=${REEL_FONT:-/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf}
WORK=${REEL_WORK:-out/lemo-reel/work-$INDEX}
FILMS_URL=https://github.com/lemomo-ai/lemo-opuscar/releases/download/films
PY=${PY:-$LIB/.venv/bin/python}

mkdir -p "$OUT" "$WORK"
OUT=$(cd "$OUT" && pwd)
WORK=$(cd "$WORK" && pwd)
FAILED="$OUT/failed-$INDEX.txt"
SIMILAR="$OUT/similarity-$INDEX.txt"
: > "$FAILED"
: > "$SIMILAR"
LIST=$(node tools/lemo-reel/reel.mjs shard --index "$INDEX" --shards "$SHARDS" --styles "$STYLES") || exit 1
[ -n "$LIST" ] || { echo "shard $INDEX has no styles"; exit 0; }

label() { # label <in> <out> <text>
  ffmpeg -nostdin -y -loglevel error -i "$1" \
    -vf "scale=1280:720:flags=lanczos,fps=24,drawtext=fontfile=$FONT:text='$3':x=20:y=16:fontsize=24:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=8" \
    -an -c:v libx264 -preset medium -crf 21 -pix_fmt yuv420p -r 24 -video_track_timescale 12288 -movflags +faststart "$2"
}
still() { # still <video> <second> <out.jpg> <caption>
  ffmpeg -nostdin -y -loglevel error -ss "$2" -i "$1" -frames:v 1 \
    -vf "scale=480:270,drawtext=fontfile=$FONT:text='$4':x=8:y=8:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=4" "$3" 2>/dev/null
}
blank() { ffmpeg -nostdin -y -loglevel error -f lavfi -i "color=c=0x202020:s=480x270" -frames:v 1 \
  -vf "drawtext=fontfile=$FONT:text='$2':x=12:y=120:fontsize=18:fontcolor=white" "$1"; }

while read -r NUM ID T0 T1 KIND <&3; do
  [ -n "$ID" ] || continue
  echo "::group::#$NUM $ID ($KIND, $T0-$T1 s)"
  LEN=$(awk -v a="$T0" -v b="$T1" 'BEGIN{printf "%.3f", b-a}')
  START=$SECONDS
  DEMO=$LIB/styles/$ID/demo
  RAW="$WORK/raw-$ID.mp4"
  rm -f "$RAW"
  ok=1
  if [ "$KIND" = skip ]; then ok=0; echo "skipped: needs a paid image tool (see styles.json needs)"; fi

  # 1. prep: the start of the demo's build.sh, up to its first voice/music/render step
  if [ "$KIND" != skip ] && [ -f "$DEMO/build.sh" ]; then
    node tools/lemo-reel/prep.mjs "$DEMO/build.sh" > "$DEMO/.reel-prep.sh"
    # folders the upstream prep scripts expect but do not create
    case "$ID" in caption-news) mkdir -p "$DEMO/raw/report" ;; esac
    # "python3 tool.py" in the prep steps gets the venv (numpy, scipy, pillow, fonttools)
    ( cd "$LIB" && PATH="$(dirname "$PY"):$PATH" PYTHONPATH="$REPO/tools/lemo-reel/pyshim" LIB="$LIB" PY="$PY" timeout 1800 sh "$DEMO/.reel-prep.sh" ) > "$WORK/prep-$ID.log" 2>&1 \
      || echo "::warning::$ID prep stopped early (exit $?): $(tail -3 "$WORK/prep-$ID.log" | tr '\n' ' ' | cut -c1-300)"
    # a font a stylesheet names but the fetch did not write (Google Fonts answers CI runners unevenly):
    # the prep runs once more after a wait; its steps skip what is already there
    missing_fonts() { for c in "$DEMO"/*.css; do [ -f "$c" ] || continue
      grep -oE "url\((fonts/[^)\"']+)\)" "$c" | sed -E 's/url\((.*)\)/\1/' | sort -u | while read -r F; do [ -f "$DEMO/$F" ] || echo "$F"; done; done; }
    if [ -n "$(missing_fonts)" ]; then
      echo "fonts missing after prep ($(missing_fonts | head -3 | tr '\n' ' ')), prep again"
      sleep 60
      ( cd "$LIB" && PATH="$(dirname "$PY"):$PATH" PYTHONPATH="$REPO/tools/lemo-reel/pyshim" LIB="$LIB" PY="$PY" timeout 1800 sh "$DEMO/.reel-prep.sh" ) >> "$WORK/prep-$ID.log" 2>&1 || true
    fi
    # the first errors of every step (steps go on after a failure), then the end of the log
    grep -nE "Error|error:|Traceback|HTTP [0-9]{3}|timed out|refused|No such file" "$WORK/prep-$ID.log" | head -12 | cut -c1-240
    tail -5 "$WORK/prep-$ID.log"
  fi

  # voice durations the page reads but the TTS step writes: rebuilt from the style's .srt where the
  # voice lines and the .srt cues line up one to one (colored-pencil, newsreel, satellite-briefing)
  if [ "$KIND" = page ] && [ -f "$DEMO/voice/lines.json" ]; then
    for REL in $(grep -rhoE "[A-Za-z0-9_./-]*voice[A-Za-z0-9_./-]*dur\.json" "$DEMO" --include=*.js --include=*.html 2>/dev/null | sed 's#^\./##' | sort -u); do
      case "$REL" in /*|*..*) continue ;; esac
      [ -f "$DEMO/$REL" ] && continue
      python3 tools/lemo-reel/voice-stub.py --dur "$LIB/styles/$ID" "$DEMO/$(dirname "$REL")" || true
    done
  fi

  # 2. picture: the window from the original code
  case "$KIND" in
    page)
      # a page that times out with two browsers gets one more try alone (all the CPU for software WebGL);
      # a style alone in its shard (a rerun of a heavy 3D page) gets one browser and most of the job's time
      if [ "$(printf '%s\n' "$LIST" | grep -c .)" = 1 ]; then
        timeout 15000 node tools/lemo-reel/render-window.mjs "$DEMO" "$T0" "$T1" "$RAW" --fps 24 --workers 1 || ok=0
      else
      timeout 5400 node tools/lemo-reel/render-window.mjs "$DEMO" "$T0" "$T1" "$RAW" --fps 24 --workers "${REEL_WORKERS:-2}" \
        || { echo "retry $ID with one worker"; timeout 7200 node tools/lemo-reel/render-window.mjs "$DEMO" "$T0" "$T1" "$RAW" --fps 24 --workers 1; } || ok=0
      fi ;;
    python)
      if [ "$ID" = firefly-pointillism ]; then
        ( cd "$LIB" && WORKERS=${REEL_WORKERS:-2} timeout 2400 "$PY" "$DEMO/film.py" render "$T0" "$T1" "$RAW" ) || ok=0
      elif [ "$ID" = oscilloscope-math ]; then
        # its subtitles need the TTS word timings: rebuilt from the style's .srt (voice-stub.py)
        python3 tools/lemo-reel/voice-stub.py "$LIB/styles/$ID" "$WORK/voice-$ID" || ok=0
        ( cd "$DEMO" && rm -rf out/raw && mkdir -p out/raw \
          && XPM_VOICE="$WORK/voice-$ID" XPM_MEDIA="$DEMO/out/manim" timeout 2400 .venv/bin/python film.py render "$T0" "$T1" out/raw \
          && .venv/bin/python post.py "$T0" "$T1" out/raw "$RAW" ) || ok=0
      elif [ "$ID" = city-symphony ]; then
        # the prep steps run its tools/render.py, which writes the whole picture: the window is cut from it
        [ -s "$DEMO/out/picture.mp4" ] && ffmpeg -nostdin -y -loglevel error -ss "$T0" -i "$DEMO/out/picture.mp4" -t "$LEN" -an \
          -vf "fps=24,scale=1920:1080" -c:v libx264 -crf 14 -preset veryfast -pix_fmt yuv420p "$RAW" || ok=0
      else
        echo "no renderer for $ID"; ok=0
      fi ;;
    *) ok=0 ;;
  esac
  [ "$KIND" = skip ] && ok=0
  [ -s "$RAW" ] || ok=0

  # 3. the clip for the reel, checked for a blank picture
  if [ $ok = 1 ]; then
    label "$RAW" "$OUT/$NUM-$ID.mp4" "#$NUM  $ID  (code goc)" || ok=0
  fi
  if [ $ok = 1 ]; then
    STATS=$(node tools/style-reel/clip-stats.mjs "$OUT/$NUM-$ID.mp4" || echo "0 0 0 blank")
    read -r AVG SPAN MOVED VERDICT <<< "$STATS"
    echo "#$NUM $ID luma avg $AVG, contrast $SPAN, change $MOVED"
    [ "$VERDICT" = ok ] || echo "::warning::style $ID looks blank or still (kept, check it)"
  fi

  # 4. scores against the upstream demo film, and a film | original | current tile
  CUR=""
  [ -n "${REEL_CURRENT:-}" ] && CUR=$(ls "$REEL_CURRENT"/*-"$ID".mp4 2>/dev/null | head -1)
  if [ "${REEL_FILMS:-0}" = 1 ]; then
    FILM="$WORK/film-$ID.mp4"
    if curl -fsSL --retry 3 -o "$FILM" "$FILMS_URL/$ID.mp4"; then
      LEN=$(awk -v a="$T0" -v b="$T1" 'BEGIN{printf "%.3f", b-a}')
      MID=$(awk -v a="$T0" -v b="$T1" 'BEGIN{printf "%.3f", (a+b)/2}')
      A=- B=- C=-
      if [ $ok = 1 ]; then
        ffmpeg -nostdin -y -loglevel error -ss "$T0" -i "$FILM" -t "$LEN" -an -c:v libx264 -crf 14 -preset veryfast "$WORK/ref-$ID.mp4" \
          && A=$(node tools/shotcraft-reel/similarity.mjs "$RAW" "$WORK/ref-$ID.mp4") || A=-
        B=$("$PY" tools/lemo-reel/bestmatch.py "$RAW" "$FILM" 2>/dev/null) || B=-
      fi
      [ -n "$CUR" ] && { C=$("$PY" tools/lemo-reel/bestmatch.py "$CUR" "$FILM" 2>/dev/null) || C=-; }
      echo "#$NUM $ID similarity: original same-second $A%, original best-frame $B%, current preset best-frame $C%"
      echo "$ID $A $B $C" >> "$SIMILAR"
      T="$WORK/tile-$ID"; mkdir -p "$T"
      still "$FILM" "$MID" "$T/0.jpg" "#$NUM $ID  phim goc ${MID}s" || blank "$T/0.jpg" "phim goc: loi"
      if [ $ok = 1 ]; then still "$RAW" "$(awk -v a="$T0" -v b="$T1" 'BEGIN{printf "%.3f", (b-a)/2}')" "$T/1.jpg" "code goc  $A% / $B%"
      elif [ "$KIND" = skip ]; then blank "$T/1.jpg" "code goc: can anh AI tra phi"
      else blank "$T/1.jpg" "code goc: khong dung duoc"; fi
      if [ -n "$CUR" ]; then still "$CUR" 3.5 "$T/2.jpg" "preset hien tai  $C%"; else blank "$T/2.jpg" "preset: khong co clip"; fi
      ffmpeg -nostdin -y -loglevel error -i "$T/0.jpg" -i "$T/1.jpg" -i "$T/2.jpg" -filter_complex hstack=inputs=3 -q:v 4 "$OUT/compare-$ID.jpg" || true
      rm -rf "$T" "$FILM" "$WORK/ref-$ID.mp4"
    else
      echo "::warning::could not fetch the demo film of $ID"
    fi
  fi

  if [ $ok = 1 ] && [ "${REEL_LOG_PREVIEW:-0}" = 1 ]; then
    printf 'PREVIEW %s ' "$ID"
    ffmpeg -nostdin -loglevel error -ss 4 -i "$OUT/$NUM-$ID.mp4" -frames:v 1 -vf scale=320:180 -f image2 -c:v mjpeg -q:v 5 - | base64 -w0
    echo
  fi
  rm -f "$RAW" "$DEMO/.reel-prep.sh"
  if [ $ok = 1 ]; then
    echo "#$NUM $ID done in $((SECONDS - START)) s"
  elif [ "$KIND" = skip ]; then
    echo "$ID" >> "$OUT/skipped-$INDEX.txt"
  else
    echo "::warning::style $ID failed"
    echo "$ID" >> "$FAILED"
  fi
  echo "::endgroup::"
done 3<<< "$LIST"

DONE=$(ls "$OUT" | grep -c '\.mp4$' || true)
echo "shard $INDEX: $DONE clip(s), failed: $(tr '\n' ' ' < "$FAILED")"
[ "$DONE" -gt 0 ] || echo "::warning::no clip rendered in shard $INDEX"
