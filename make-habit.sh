#!/usr/bin/env bash
# make-habit.sh BRIEF.json [OUT.mp4] — the 20-second "100 days" Short with words
# instead of a voice (docs/habit.md): tools/comic-history/habit.py draws the
# frames and the sound (ambience, foley, hard SFX; music kept apart) -> loudness.sh (-14 LUFS) -> grade.sh
# STYLE=kinetic -> kit.py (.srt from the shots' words, .kit.md, 3 thumbnails from
# clean frames) -> tools/qa-video.mjs --genre habit.
# WALKER_SHEETS=<dir with walker.png and walker_xray.png> draws the owner's walker;
# 100-day briefs draw it in 3D (WALKER3D, see below), x-ray shots stay on the sheet.
# Shots with "scene": "body3d" are 3D close-ups (heart, vessel, muscle) that Blender
# renders first with tools/comic-history/body3d.py into PLATES (default WORK/plates).
# Before any of it, the look check (review-look.mjs) must pass; PREVIEW_ONLY=1 stops after it.
set -euo pipefail
BRIEF=${1:?usage: make-habit.sh BRIEF.json [OUT.mp4]}
NAME=$(node -e 'console.log(JSON.parse(require("fs").readFileSync(process.argv[1],"utf8")).name)' "$BRIEF")
OUT=${2:-out/$NAME.mp4}
WORK=${WORK:-out/work/$NAME}
case "$WORK" in
  [A-Za-z]:*|/*) ;;
  *) WORK="$(pwd -W 2>/dev/null || pwd)/$WORK" ;;
esac
mkdir -p "$WORK" "$(dirname "$OUT")"
# Story gate (owner 23/12: "cốt truyện phải hay mạch lạc"): stops a new brief with no spine or loose links.
node tools/brief-gate.mjs "$BRIEF"
# Variety check (repo owner 18/12: "100 day nó giống đang bị lặp lại về hình ảnh cơ và máu"):
# the 3D close-ups show what this habit really trains (shotcraft/body-subjects.json) and must
# not repeat the last few 100-day videos (VARIETY_LOG). Runs before Blender; nothing is rendered on a FAIL.
# Stops before Blender on repeats: organs/opening (body-subjects), sound (last 3), format (last 2), and a shot list off its format (shotcraft/habit-formats.json).
node tools/variety-check.mjs "$BRIEF" ${RECENT_BRIEFS:+--recent "$RECENT_BRIEFS"}
# Look check first (docs/habit.md): one frame per shot, checked against each shot's
# "see" by tools/review-look.mjs (code checks, then an AI reviewer that sees pictures). The full
# render runs only when it passes; without Claude or DeepSeek credentials the video-approver
# agent writes $WORK/approval.md (or a person reruns with LOOK_APPROVED=1).
export PLATES=${PLATES:-$WORK/plates}
if grep -q '"body3d"' "$BRIEF"; then
  mkdir -p "$PLATES"
  blender -b --factory-startup --python tools/comic-history/body3d.py -- "$BRIEF" "$PLATES" \
    --only "$(python3 tools/comic-history/habit.py --frames "$BRIEF")" --samples "${SAMPLES:-12}" --skip-existing > "$PLATES/render-preview.log" 2>&1
fi
# The 3D walker (docs/habit.md): brief habit.walker "3d" — the default for 100-day
# briefs unless habit.walker is "2d" — renders the owner's character as a cel-shaded
# Blender model (tools/comic-history/walker3d.py) into WALKER3D once, then reuses it.
W3D=$(python3 -c 'import json,sys
b=json.load(open(sys.argv[1])); h=b.get("habit",{}); w=h.get("walker")
need=any(s.get("scene") in ("street","feet") or (s.get("scene")=="split" and not s.get("action")) for s in h.get("shots",[]))
print(1 if need and (w=="3d" or (w is None and h.get("days",0)>=100)) else 0)' "$BRIEF")
if [ "$W3D" = 1 ]; then
  export WALKER3D=${WALKER3D:-$WORK/walker3d}
  mkdir -p "$WALKER3D"
  # Only the sets this brief actually draws: full-body sprites for walk/run/climb, and feet sprites
  # only when a "feet" shot uses them (walking briefs that never show feet render 3 sets, not 7+).
  SETS=$(python3 -c 'import json,sys
h=json.load(open(sys.argv[1])).get("habit",{})
sh=h.get("shots",[])
gaits=sorted({s.get("gait") for s in sh} & {"run","climb"})
need_feet=any(s.get("scene")=="feet" for s in sh)
vs=("full","feet") if need_feet else ("full",)
sets=[f"{v}-{m}{("-"+x) if x else ""}" for x in ([None]+gaits) for v in vs for m in ("tired","steady","strong")]
print(",".join(sorted(set(sets))))' "$BRIEF")
  blender -b --factory-startup --python tools/comic-history/walker3d.py -- "$WALKER3D" \
    --sets "$SETS" --samples "${SAMPLES:-8}" --skip-existing > "$WALKER3D/render.log" 2>&1
fi
# The habit-action character (docs/habit.md): bike, swim, squat, eat and plank
# shots are rendered in 3D by Blender (tools/comic-history/action3d.py) into
# shared RGBA sprites (ACTION3D, default out/action3d); actions.py puts them over
# the 2D backgrounds and lighting. Existing sets are reused (--skip-existing).
ACTIONS=$(python3 -c 'import json,sys
h=json.load(open(sys.argv[1])).get("habit",{})
acts={"bike","swim","squat","eat","plank"}
ss=set()
for s in h.get("shots",[]):
  if s.get("scene")=="split" and s.get("action") in acts:
    ss.add(s["action"]+"-tired"); ss.add(s["action"]+"-strong")
  elif s.get("scene") in acts:
    ss.add(s["scene"]+"-"+s.get("mood","steady"))
print(",".join(sorted(ss)))' "$BRIEF")
if [ -n "$ACTIONS" ]; then
  export ACTION3D=${ACTION3D:-$(python3 -c "import os;print(os.path.abspath(os.path.join('out','action3d')))")}
  mkdir -p "$ACTION3D"
  blender -b --factory-startup --python tools/comic-history/action3d.py -- "$ACTION3D" \
    --sets "$ACTIONS" --samples "${ACTION_SPRITE_SAMPLES:-4}" --skip-existing > "$ACTION3D/render.log" 2>&1
fi
python3 tools/comic-history/habit.py --preview "$BRIEF" "$WORK/preview"
# Picture gate (owner 23/12: "chất lượng phải tốt"): bare or burnt-out shots stop here.
node tools/brief-gate.mjs "$BRIEF" --frames "$WORK/preview"
set +e
node tools/review-look.mjs "$BRIEF" "$WORK/preview" --report "$WORK/look.md" > /dev/null
LOOK=$?
set -e
if [ "$LOOK" = 1 ]; then echo "look check failed: see $WORK/look.md" >&2; exit 1; fi
# Without Claude or DeepSeek credentials the video-approver agent (docs/video-approver.md) looks
# instead of a person: its DUYỆT in $WORK/approval.md counts only for these exact frames.
if [ "$LOOK" != 0 ] && [ "${LOOK_APPROVED:-}" != 1 ] && [ -f "$WORK/approval.md" ] \
   && node tools/approval-check.mjs "$WORK/approval.md" "$WORK/preview"; then LOOK_APPROVED=1; fi
if [ "$LOOK" != 0 ] && [ "${LOOK_APPROVED:-}" != 1 ]; then
  echo "look check needs approval: run video-reviewer then video-approver on $WORK/preview (writes $WORK/approval.md), then rerun" >&2; exit 3
fi
[ "${PREVIEW_ONLY:-}" = 1 ] && exit 0
if grep -q '"body3d"' "$BRIEF"; then          # 3D close-ups: Blender plates first, two halves side by side
  mkdir -p "$PLATES"
  N=$(python3 -c 'import json,sys; sys.path.insert(0,"tools/comic-history"); import habitstyle as HS; b=json.load(open(sys.argv[1])); h=b["habit"]; print(round(sum(s.get("beats",2) for s in h["shots"])*60/HS.bpm(b)*30))' "$BRIEF")
  for half in "1 2" "2 2"; do
    set -- $half
    blender -b --factory-startup --python tools/comic-history/body3d.py -- "$BRIEF" "$PLATES" \
      --only "$(seq -s, "$1" "$2" "$N")" --samples "${SAMPLES:-12}" --skip-existing > "$PLATES/render-$1.log" 2>&1 &
  done
  wait
fi
python3 tools/comic-history/habit.py "$BRIEF" "$WORK"
# The delivered sound (owner 18/12, delivery.audio in opuscraft.config.json): no voice and, by
# default, no music: only ambience, foley and hard SFX (habit.py's sfx.wav). The music stays apart
# in $WORK/music-stem.wav; DELIVER_MUSIC=1 puts it back for one run (music.wav, the old mix).
if [ "$(node tools/quality-config.mjs delivery.music)" = true ]; then SOUND="$WORK/music.wav"; else SOUND="$WORK/sfx.wav"; fi
bash tools/comic-history/loudness.sh "$SOUND" "$WORK/mix.wav" -14
AUDIO="$WORK/mix.wav" STYLE=kinetic bash grade.sh "$WORK/frames/frame-%05d.png" "$OUT"
python3 tools/comic-history/kit.py "$WORK/kit-brief.json" "$WORK/timeline.json" "$OUT"
node tools/qa-video.mjs --script "$BRIEF" --genre habit --style habit --layout "$WORK/timeline.json" --kit auto "$OUT"
# YouTube policy check (docs/youtube-policy.md): AI-disclosure answer, music source, sourced health
# claims, honest thumbnails, context on screen, variety against recent videos. Fails the run on a FAIL.
FACTS="${BRIEF%.json}.facts.md"; [ -f "$FACTS" ] || FACTS=""
node tools/policy-check.mjs ${FACTS:+--facts "$FACTS"} --write "${OUT%.mp4}.policy.md" "$OUT"
# The finished file itself (owner 23/12): static, empty, looping or copied pictures and tiny text stop the delivery.
python3 tools/render-check.py "$OUT" --brief "$BRIEF" --layout "$WORK/timeline.json" --write "${OUT%.mp4}.render-check.md"
# Delivery set complete (docs/quy-trinh.md): a missing file or a failed report stops here.
node tools/giao-check.mjs "$OUT" --brief "$BRIEF"
# Remember this video so the next 100-day brief is checked against it (tools/variety-check.mjs).
node tools/variety-check.mjs --log "$BRIEF"
