// How close a render is to a reference clip: mean SSIM over all frames at 640x360,
// as a percent. Usage: node similarity.mjs <ours.mp4> <reference.mp4>  -> "93.4"
import { spawnSync } from 'node:child_process';

export function parseSsim(stderr) {
  const m = stderr.match(/SSIM [^\n]*All:([\d.]+)/);
  return m ? Number(m[1]) * 100 : null;
}

export function similarity(ours, ref) {
  const r = spawnSync('ffmpeg', ['-nostdin', '-hide_banner', '-i', ours, '-i', ref, '-lavfi',
    '[0:v]fps=30,scale=640:360,setsar=1[a];[1:v]fps=30,scale=640:360,setsar=1[b];[a][b]ssim=shortest=1', '-f', 'null', '-'],
  { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  const v = parseSsim(r.stderr || '');
  if (r.status !== 0 || v === null) throw new Error(`ssim failed for ${ours}`);
  return v;
}

if (process.argv[2] && process.argv[3]) {
  try {
    console.log(similarity(process.argv[2], process.argv[3]).toFixed(1));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
