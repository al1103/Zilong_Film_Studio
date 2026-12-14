import React from 'react';
import { AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, Easing } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { Scene } from './Scene.jsx';
import { beatAt, impactFlash } from './camera.js';
import { getStylePreset } from './stylePresets.js';

const DISPLAY = 'Anton, "Archivo Black", "DejaVu Sans Condensed", sans-serif';
const TEXT = '"DM Sans", "DejaVu Sans", sans-serif';
const MONO = '"Anonymous Pro", "DejaVu Sans Mono", monospace';

const tc = (f, fps) => {
  const s = Math.floor(f / fps), ff = f % fps;
  return `00:00:${String(s).padStart(2, '0')}:${String(ff).padStart(2, '0')}`;
};

// fade in / hold / fade out window
const win = (frame, a, b, fade = 10) =>
  interpolate(frame, [a, a + fade, b - fade, b], [0, 1, 1, 0], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
    easing: Easing.inOut(Easing.quad),
  });

const Caption = ({ frame, from, to, kicker, line, theme }) => {
  const o = win(frame, from, to);
  if (o <= 0.001) return null;
  const y = interpolate(frame, [from, from + 16], [16, 0], {
    extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic),
  });
  return (
    <div style={{
      position: 'absolute', left: 74, bottom: 104, opacity: o,
      transform: `translateY(${y}px)`,
    }}>
      <div style={{
        fontFamily: MONO, fontSize: 13, letterSpacing: 3.4,
        color: theme.colors.accent, marginBottom: 10, textTransform: 'uppercase',
      }}>{kicker}</div>
      <div style={{
        fontFamily: TEXT, fontSize: 25, lineHeight: 1.32, color: theme.colors.text,
        maxWidth: 560, fontWeight: 500, textShadow: '0 2px 18px rgba(0,0,0,.8)',
      }}>{line}</div>
    </div>
  );
};

export const Film = ({ fx = true, style = 'lowpoly-island', theme: themeProp }) => {
  const frame = useCurrentFrame();
  const { width, height, fps, durationInFrames } = useVideoConfig();
  const theme = themeProp || getStylePreset(style);
  const beat = beatAt(frame);
  const flash = impactFlash(frame);

  const titleO = win(frame, 249, durationInFrames + 10, 14);
  const titleSpread = interpolate(frame, [249, 290], [26, 13], {
    extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic),
  });
  const bars = interpolate(frame, [0, 24], [0, 56], {
    extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic),
  });
  const openFade = interpolate(frame, [0, 18], [1, 0], { extrapolateRight: 'clamp' });
  const endFade = interpolate(frame, [288, 300], [0, 1], { extrapolateLeft: 'clamp' });

  return (
    <AbsoluteFill style={{ backgroundColor: theme.colors.background }}>
      <ThreeCanvas width={width} height={height} orthographic={theme.orthographic}
        gl={{ antialias: true, powerPreference: 'high-performance' }}
        camera={{ fov: 42, zoom: theme.cameraZoom, near: 0.1, far: 220, position: [0, 3, 15] }}>
        <Scene fx={fx} style={style} theme={theme} />
      </ThreeCanvas>

      {/* impact flash */}
      <AbsoluteFill style={{
        backgroundColor: '#fff3df',
        opacity: flash * 0.17, mixBlendMode: 'screen', pointerEvents: 'none',
      }} />

      {/* shot card — top left */}
      <div style={{
        position: 'absolute', top: 92, left: 74, display: 'flex',
        alignItems: 'center', gap: 14, opacity: 0.92,
      }}>
        <div style={{ width: 3, height: 34, background: theme.colors.warm }} />
        <div>
          <div style={{ fontFamily: MONO, fontSize: 12, letterSpacing: 4, color: theme.colors.muted }}>
            SHOT {beat.id}
          </div>
          <div style={{ fontFamily: DISPLAY, fontSize: 22, letterSpacing: 3, color: theme.colors.text }}>
            {beat.label}
          </div>
        </div>
      </div>

      {/* timecode — bottom right */}
      <div style={{
        position: 'absolute', bottom: 104, right: 74, fontFamily: MONO,
        fontSize: 14, letterSpacing: 3, color: theme.colors.muted,
      }}>{tc(frame, fps)}</div>

      <Caption frame={frame} from={10} to={76} kicker="Shot A · Fall" theme={theme}
        line="83 rigid bodies. Không một keyframe nào." />
      <Caption frame={frame} from={84} to={170} kicker="Shot B · Settle" theme={theme}
        line="Rapier chạy headless trước, bake ra JSON — render lại bao nhiêu lần cũng y hệt." />
      <Caption frame={frame} from={180} to={245} kicker="Shot C · Impact" theme={theme}
        line="Three.js dựng hình, Remotion giữ timeline, bloom và grade ở pass cuối." />

      {/* title card */}
      <AbsoluteFill style={{
        justifyContent: 'center', alignItems: 'center', opacity: titleO,
      }}>
        <div style={{
          position: 'absolute', width: 1100, height: 440,
          background: 'radial-gradient(ellipse at center, rgba(3,6,10,.92) 0%, rgba(3,6,10,.72) 42%, rgba(3,6,10,0) 72%)',
        }} />
        <div style={{ textAlign: 'center', position: 'relative' }}>
          <div style={{
            fontFamily: DISPLAY, fontSize: 104, letterSpacing: titleSpread,
            color: theme.colors.title, lineHeight: 1,
            textShadow: `0 0 60px ${theme.colors.accent}73, 0 8px 40px rgba(0,0,0,.9)`,
          }}>OPUSCRAFT</div>
          <div style={{
            marginTop: 22, fontFamily: MONO, fontSize: 15, letterSpacing: 6,
            color: theme.colors.accent, textTransform: 'uppercase',
          }}>three · rapier · remotion · ffmpeg grade</div>
          <div style={{
            marginTop: 14, fontFamily: TEXT, fontSize: 19, color: theme.colors.muted,
          }}>một pipeline duy nhất · 10s · 1280×720 · 30fps</div>
        </div>
      </AbsoluteFill>

      {/* letterbox */}
      <div style={{ position: 'absolute', top: 0, left: 0, right: 0, height: bars, background: '#000' }} />
      <div style={{ position: 'absolute', bottom: 0, left: 0, right: 0, height: bars, background: '#000' }} />

      <AbsoluteFill style={{ background: '#000', opacity: Math.max(openFade, endFade) }} />
    </AbsoluteFill>
  );
};
