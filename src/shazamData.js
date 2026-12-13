// Deterministic spectrogram / peak / hash data shared by the 2D Shazam cut
// and the 3D teardown cut, so both films show the same fingerprint.

export const GRID = { cols: 46, rows: 28 };

export const mulberry32 = (seed) => {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
};

export const buildGrid = (mode) => {
  const rnd = mulberry32(mode === 'song' ? 7 : 91);
  const cells = [];
  for (let r = 0; r < GRID.rows; r++) {
    const f = 1 - (r + 0.5) / GRID.rows;
    for (let c = 0; c < GRID.cols; c++) {
      const t = c / GRID.cols;
      let e = 0.03 + rnd() * 0.045;

      if (mode === 'song') {
        const beat = c % 4;
        e += Math.exp(-Math.pow((f - 0.07) / 0.05, 2)) * (beat === 0 ? 0.95 : 0.16);
        e +=
          Math.exp(-Math.pow((f - (0.19 + 0.03 * Math.sin(t * 9))) / 0.03, 2)) * 0.68;
        [0.34, 0.47, 0.59].forEach((center, i) => {
          const wob = 0.02 * Math.sin(t * (7 + i * 3) + i * 1.7);
          e += Math.exp(-Math.pow((f - center - wob) / 0.022, 2)) * (0.52 - i * 0.09);
        });
        e +=
          Math.exp(-Math.pow((f - (0.73 + 0.085 * Math.sin(t * 11))) / 0.018, 2)) * 0.85;
        if (c % 8 === 3) {
          e += Math.exp(-Math.pow((f - 0.88) / 0.05, 2)) * 0.55;
        }
      } else {
        const f0 = 0.38 + 0.035 * Math.sin(t * 6.2) + 0.012 * Math.sin(t * 17);
        e += Math.exp(-Math.pow((f - f0) / 0.028, 2)) * 0.92;
        e += Math.exp(-Math.pow((f - f0 * 1.5) / 0.03, 2)) * 0.16;
        e += Math.exp(-Math.pow((f - f0 * 2) / 0.03, 2)) * 0.07;
      }

      cells.push({ r, c, e: Math.min(1, e) });
    }
  }
  return cells;
};

export const CELLS = { song: buildGrid('song'), hum: buildGrid('hum') };

export const pickPeaks = (cells, max) => {
  const bands = 7;
  const perBand = Math.max(2, Math.round(max / bands));
  const picked = [];
  for (let b = 0; b < bands; b++) {
    const lo = Math.floor((b * GRID.rows) / bands);
    const hi = Math.floor(((b + 1) * GRID.rows) / bands);
    const inBand = cells.filter((c) => c.r >= lo && c.r < hi).sort((x, y) => y.e - x.e);
    let n = 0;
    for (const cell of inBand) {
      if (n >= perBand || cell.e < 0.3) break;
      if (picked.every((p) => Math.abs(p.c - cell.c) + Math.abs(p.r - cell.r) > 4)) {
        picked.push(cell);
        n++;
      }
    }
  }
  return picked.sort((a, b) => a.c - b.c);
};

export const PEAKS = { song: pickPeaks(CELLS.song, 22), hum: pickPeaks(CELLS.hum, 9) };

export const pairUp = (peaks, limit) => {
  const pairs = [];
  peaks.forEach((p, i) => {
    if (i % 2) return;
    const cands = peaks.filter((q) => q.c - p.c >= 2 && q.c - p.c <= 9 && q !== p);
    if (!cands.length) return;
    const score = (cur) => cur.e - Math.abs(cur.r - p.r) * 0.05;
    const q = cands.reduce((best, cur) => (score(cur) > score(best) ? cur : best));
    pairs.push({ a: p, b: q });
  });
  return pairs.slice(0, limit);
};

export const PAIRS = { song: pairUp(PEAKS.song, 8), hum: pairUp(PEAKS.hum, 4) };

export const hashOf = (a, b) => {
  let h = 2166136261;
  for (const v of [a.r, a.c, b.r, b.c, b.c - a.c]) {
    h ^= v + 0x9e3779b9 + (h << 6) + (h >>> 2);
    h = Math.imul(h, 16777619);
    h ^= h >>> 13;
  }
  return (h >>> 0).toString(16).toUpperCase().padStart(8, '0');
};

export const HASHES = {
  song: PAIRS.song.map((p) => hashOf(p.a, p.b)),
  hum: PAIRS.hum.map((p) => hashOf(p.a, p.b)),
};
