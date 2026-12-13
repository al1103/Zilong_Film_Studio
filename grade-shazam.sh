#!/usr/bin/env bash
# grade-shazam.sh — post pass cho bản dọc 1080x1920: bloom nhẹ, contrast, vignette, grain.
set -e
IN=${1:-out/shazam-frames/element-%04d.jpeg}
OUT=${2:-out/shazam.mp4}
ffmpeg -y -loglevel error -framerate 30 -i "$IN" -filter_complex "
format=rgb24,split=3[base][h1][h2];
[h1]scale=iw/3:ih/3,format=rgb24,lutrgb=r='clip((val-126)*1.9,0,255)':g='clip((val-126)*1.9,0,255)':b='clip((val-126)*1.9,0,255)',gblur=sigma=8,scale=1080:1920:flags=bilinear,format=rgb24[g1];
[h2]scale=iw/8:ih/8,format=rgb24,lutrgb=r='clip((val-104)*1.7,0,255)':g='clip((val-104)*1.7,0,255)':b='clip((val-104)*1.7,0,255)',gblur=sigma=10,scale=1080:1920:flags=bilinear,format=rgb24[g2];
[base][g1]blend=all_mode=screen:all_opacity=0.26,format=rgb24[t1];
[t1][g2]blend=all_mode=screen:all_opacity=0.18,format=rgb24[t2];
[t2]eq=contrast=1.05:saturation=1.10:gamma=1.0,
    vignette=angle=PI/4.6,
    noise=alls=4:allf=t+u,
    format=yuv420p[v]" \
  -map "[v]" -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p -movflags +faststart -r 30 "$OUT"
echo "wrote $OUT"
