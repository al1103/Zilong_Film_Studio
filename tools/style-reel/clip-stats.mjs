// Brightness stats of a clip, to catch blank renders (e.g. WebGL failed).
// Prints "avg contrast change": mean luma, mean (YMAX - YMIN) per frame, and how
// much the mean luma moves over the clip. Usage: node clip-stats.mjs <clip.mp4>
import { spawnSync } from 'node:child_process';

export function clipStats(file) {
  const r = spawnSync('ffmpeg', ['-nostdin', '-hide_banner', '-i', file, '-vf',
    'fps=2,scale=320:-2,signalstats,metadata=print', '-f', 'null', '-'], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
  if (r.status !== 0) throw new Error(`ffmpeg could not read ${file}`);
  const get = (k) => [...r.stderr.matchAll(new RegExp(`signalstats\\.${k}=([\\d.]+)`, 'g'))].map((m) => Number(m[1]));
  const avg = get('YAVG');
  const lo = get('YMIN');
  const hi = get('YMAX');
  if (!avg.length) throw new Error(`no frames measured in ${file}`);
  const mean = (xs) => xs.reduce((a, b) => a + b, 0) / xs.length;
  return {
    avg: mean(avg),
    contrast: mean(hi.map((h, i) => h - lo[i])),
    change: Math.max(...avg) - Math.min(...avg),
  };
}

export const looksBlank = (s) => s.avg < 6 || s.contrast < 12;

if (process.argv[2]) {
  try {
    const s = clipStats(process.argv[2]);
    console.log(`${s.avg.toFixed(1)} ${s.contrast.toFixed(1)} ${s.change.toFixed(1)} ${looksBlank(s) ? 'blank' : 'ok'}`);
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
