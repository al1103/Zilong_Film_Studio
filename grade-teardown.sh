#!/usr/bin/env bash
# grade-teardown.sh — post pass cho bản 3D "exploded teardown":
# bloom rất nhẹ (chỉ để highlight bắt sáng), contrast, vignette, grain.
set -e
IN=${1:-out/td-frames/element-%04d.jpeg}
OUT=${2:-out/shazam-teardown.mp4}
ffmpeg -y -loglevel error -framerate 30 -i "$IN" -filter_complex "
format=rgb24,split=3[base][h1][h2];
[h1]scale=iw/3:ih/3,format=rgb24,lutrgb=r='clip((val-168)*2.2,0,255)':g='clip((val-168)*2.2,0,255)':b='clip((val-168)*2.2,0,255)',gblur=sigma=7,scale=1080:1920:flags=bilinear,format=rgb24[g1];
[h2]scale=iw/8:ih/8,format=rgb24,lutrgb=r='clip((val-150)*2.0,0,255)':g='clip((val-150)*2.0,0,255)':b='clip((val-150)*2.0,0,255)',gblur=sigma=9,scale=1080:1920:flags=bilinear,format=rgb24[g2];
[base][g1]blend=all_mode=screen:all_opacity=0.16,format=rgb24[t1];
[t1][g2]blend=all_mode=screen:all_opacity=0.10,format=rgb24[t2];
[t2]eq=contrast=1.06:saturation=1.08:gamma=1.02,
    vignette=angle=PI/4.8,
    noise=alls=4:allf=t+u,
    format=yuv420p[v]" \
  -map "[v]" -c:v libx264 -preset slow -crf 19 -pix_fmt yuv420p -movflags +faststart -r 30 "$OUT"
echo "wrote $OUT"
