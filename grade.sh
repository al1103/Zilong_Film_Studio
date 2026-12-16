#!/usr/bin/env bash
# grade.sh — style-specific ffmpeg grade and h264 encoding.
# Stands in for react-postprocessing's EffectComposer, which renders black under
# headless software WebGL here. Blurs run at 1/3 and 1/8 res, so it is cheap.
set -e
IN=${1:-out/frames/element-%03d.jpeg}
OUT=${2:-out/opuscraft.mp4}
STYLE=${STYLE:-lowpoly-island}
# Paper styles are a cream page by design: never pull them toward the dark band.
{ [ "$STYLE" = comic-history ] || [ "$STYLE" = kinetic ] || [ "$STYLE" = 3d ]; } && EXPOSURE=off
# Lift dark renders toward the rubric's brightness band (avg luma 35-90).
# EXPOSURE=off keeps the render as it is; EXPOSURE=<gamma> forces a value.
case "${EXPOSURE:-auto}" in
  off) GAMMA=1 ;;
  auto) GAMMA=$(node "$(dirname "$0")/tools/exposure.mjs" "$IN") ;;
  *) GAMMA=$EXPOSURE ;;
esac
LIFT="eq=gamma=${GAMMA},"
case "$STYLE" in
  lowpoly-island)
    FILTER="format=rgb24,${LIFT}eq=contrast=0.96:saturation=0.84:gamma=1.04,format=yuv420p[v]"
    ;;
  dark-keynote)
    FILTER="format=rgb24,${LIFT}eq=contrast=1.04:saturation=0.90:gamma=0.99,vignette=angle=PI/5,format=yuv420p[v]"
    ;;
  neon-tubes)
    FILTER="
format=rgb24,${LIFT}split=3[base][h1][h2];
[h1]format=rgb24,lutrgb=r='clip((val-132)*2.4,0,255)':g='clip((val-132)*2.4,0,255)':b='clip((val-132)*2.4,0,255)',gblur=sigma=7[g1];
[h2]format=rgb24,lutrgb=r='clip((val-108)*2.0,0,255)':g='clip((val-108)*2.0,0,255)':b='clip((val-108)*2.0,0,255)',gblur=sigma=9[g2];
[base][g1]blend=all_mode=screen:all_opacity=0.46,format=rgb24[t1];
[t1][g2]blend=all_mode=screen:all_opacity=0.30,format=rgb24[t2];
[t2]eq=contrast=1.07:saturation=1.12:gamma=0.98,
    vignette=angle=PI/4.4,
    noise=alls=5:allf=t+u,
    format=yuv420p[v]"
    ;;
  comic-history|kinetic|3d)
    # The paper texture (or the kinetic look's flat colour) is baked into every frame.
    FILTER="format=rgb24,eq=contrast=1.02:saturation=1.0,format=yuv420p[v]"
    ;;
  *)
    echo "Unsupported Lemo-Opuscar style: $STYLE" >&2
    exit 1
    ;;
esac
# GRADE_CRF (default 20): x264 quality; long films use 23 to stay under 100 MB a file.
# AUDIO (optional): a narration track that already matches the video length,
# e.g. from tools/narrate-brief.mjs (loudness-normalised to -14 LUFS there).
AUDIO_ARGS=()
if [ -n "${AUDIO:-}" ]; then
  [ -f "$AUDIO" ] || { echo "Audio track not found: $AUDIO" >&2; exit 1; }
  AUDIO_ARGS=(-i "$AUDIO" -map 1:a -c:a aac -b:a 192k -ar 48000 -shortest)
fi
ffmpeg -y -loglevel error -framerate 30 -i "$IN" "${AUDIO_ARGS[@]:0:2}" -filter_complex "$FILTER" \
  -map "[v]" "${AUDIO_ARGS[@]:2}" -c:v libx264 -preset ${GRADE_PRESET:-slow} -crf ${GRADE_CRF:-20} -pix_fmt yuv420p -movflags +faststart -r 30 "$OUT"
echo "wrote $OUT (exposure gamma $GAMMA)"
