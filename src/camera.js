import { interpolate } from 'remotion';
const ease = (t) => (t < 0.5 ? 4*t*t*t : 1 - Math.pow(-2*t + 2, 3) / 2);
const lerp = (a, b, t) => a + (b - a) * t;

// Four beats. Shotcraft-style: each beat is a named recipe with its own
// camera move; opuscar-style: the move is what carries the "style".
export const BEATS = [
  { id: 'A', label: 'FALL',   from: 0,   to: 78  },
  { id: 'B', label: 'SETTLE', from: 78,  to: 174 },
  { id: 'C', label: 'IMPACT', from: 174, to: 249 },
  { id: 'D', label: 'TITLE',  from: 249, to: 300 },
];

export function beatAt(frame) {
  return BEATS.find((b) => frame >= b.from && frame < b.to) ?? BEATS[BEATS.length - 1];
}

const IMPACT = 213;

export function cameraAt(frame) {
  let pos, look = [0, 2.2, 0], fov = 42;

  if (frame < 78) {
    // A — low, wide, slow push in. Ground-level menace.
    const t = ease(frame / 78);
    pos = [lerp(-13.5, -9.6, t), lerp(1.3, 2.6, t), lerp(16.5, 12.4, t)];
    look = [0, lerp(5.2, 3.4, t), 0];
    fov = lerp(48, 42, t);
  } else if (frame < 174) {
    // B — orbit right and rise while the pile settles.
    const t = ease((frame - 78) / 96);
    const a = lerp(-0.62, 0.52, t);
    const r = lerp(15.6, 13.2, t);
    pos = [Math.sin(a) * r, lerp(2.6, 6.4, t), Math.cos(a) * r];
    look = [0, lerp(3.4, 2.4, t), 0];
    fov = lerp(42, 38, t);
  } else if (frame < 249) {
    // C — pull back and crane up to catch the sphere, then shake on landing.
    const t = ease((frame - 174) / 75);
    const a = lerp(0.52, 0.18, t);
    const r = lerp(13.2, 16.8, t);
    pos = [Math.sin(a) * r, lerp(6.4, 4.1, t), Math.cos(a) * r];
    look = [0, lerp(2.4, 3.0, t), 0];
    fov = lerp(38, 44, t);
  } else {
    // D — settle into the hero frame for the card.
    const t = ease((frame - 249) / 51);
    const a = lerp(0.18, -0.06, t);
    const r = lerp(16.8, 14.0, t);
    pos = [Math.sin(a) * r, lerp(4.1, 3.0, t), Math.cos(a) * r];
    look = [0, lerp(3.0, 2.3, t), 0];
    fov = lerp(44, 40, t);
  }

  // impact shake — decaying, deterministic
  if (frame >= IMPACT && frame < IMPACT + 22) {
    const d = frame - IMPACT;
    const amp = 0.42 * Math.pow(1 - d / 22, 2.1);
    pos = [
      pos[0] + Math.sin(d * 2.9) * amp,
      pos[1] + Math.sin(d * 4.3 + 1.1) * amp * 1.3,
      pos[2] + Math.sin(d * 3.4 + 2.2) * amp * 0.6,
    ];
  }
  return { pos, look, fov };
}

export const impactFlash = (frame) =>
  interpolate(frame, [IMPACT - 1, IMPACT + 1, IMPACT + 14], [0, 1, 0], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
  });
