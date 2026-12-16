import React from 'react';
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { findActiveBeat, getSceneOverlayText } from './briefVideoUtils.js';
import { sequenceFrameIndex } from './blenderShots.js';

const DISPLAY = 'Anton, "Archivo Black", "DejaVu Sans Condensed", sans-serif';
const MONO = '"Anonymous Pro", "DejaVu Sans Mono", monospace';

export const BriefBlenderFilm = ({ script, blenderScenes }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const active = findActiveBeat(script, frame, fps);
  const { beat, index: beatIndex, localFrame, end, start } = active;
  const progress = Math.max(0, Math.min(1, localFrame / Math.max(1, end - start - 1)));
  const profile = blenderScenes.profile;
  const isBlueprint = blenderScenes.style === 'technical-cyanotype';
  const motionProgress = isBlueprint ? progress : progress * progress * (3 - 2 * progress);
  const samples = blenderScenes.beats[beatIndex];
  const samplePosition = motionProgress * (samples.length - 1);
  const sampleIndex = Math.min(samples.length - 1, Math.floor(samplePosition));
  const crossfadeWidth = profile.motion.crossfade;
  const withinSample = samplePosition - sampleIndex;
  const blendStart = (1 - crossfadeWidth) / 2;
  const sampleBlend = sampleIndex === samples.length - 1
    ? 0
    : Math.max(0, Math.min(1, (withinSample - blendStart) / crossfadeWidth));
  const zoom = 1.012 + profile.motion.gain * progress;
  const title = getSceneOverlayText(beat);
  const accent = isBlueprint ? '#ff7654' : '#e8b366';
  const color = isBlueprint ? '#d9f4fb' : '#f4eee2';
  const headingFont = profile.typography.family === 'mono' ? MONO : DISPLAY;
  const heading = profile.typography.transform === 'uppercase' ? title.toLocaleUpperCase('vi-VN') : title;
  // A hand-built shot is a rendered frame sequence with its own camera move, so
  // it plays as film: no fade in, no extra zoom or pan, cut straight to the next.
  const sequence = blenderScenes.sequences?.[beatIndex];
  // The first beat starts at full picture: a fade from black makes frame 0 dark in the feed.
  const localTransition = sequence || beatIndex === 0 || localFrame >= 8 ? 1 : interpolate(localFrame, [0, 8], [0, 1]);
  const plate = sequence
    ? (
      <Img
        src={staticFile(sequence.frames[sequenceFrameIndex(sequence.frames.length, localFrame, end - start, sequence.fps, fps, sequence.fit)])}
        style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover', filter: 'saturate(0.92) contrast(1.06)' }}
      />
    )
    : samples.map((asset, index) => (
      <Img
        key={asset}
        src={staticFile(asset)}
        style={{
          position: 'absolute', inset: 0, width: '100%', height: '100%', objectFit: 'cover',
          opacity: index === sampleIndex ? 1 - sampleBlend : index === sampleIndex + 1 ? sampleBlend : 0,
          transform: `scale(${zoom}) translate(${isBlueprint ? -0.35 + progress * 0.7 : Math.sin(progress * Math.PI * 2) * -0.7}%, ${isBlueprint ? Math.sin(progress * Math.PI) * -0.45 : Math.cos(progress * Math.PI * 2) * -0.55}%)`,
          filter: isBlueprint ? 'saturate(1.08) contrast(1.08)' : 'saturate(0.84) contrast(1.12)',
        }}
      />
    ));

  return (
    <AbsoluteFill style={{ background: isBlueprint ? '#062b3b' : '#10191f', overflow: 'hidden', opacity: localTransition }}>
      {plate}
      <AbsoluteFill style={{ background: isBlueprint
        ? 'linear-gradient(180deg, rgba(1,24,36,.32) 0%, transparent 30%, rgba(1,24,36,.18) 68%, rgba(1,24,36,.76) 100%)'
        : 'linear-gradient(180deg, rgba(7,13,17,.12) 0%, transparent 38%, rgba(7,13,17,.16) 62%, rgba(7,13,17,.9) 100%)' }} />
      {isBlueprint && <div style={{ position: 'absolute', inset: width * 0.045, border: '1px solid rgba(169,226,238,.46)', pointerEvents: 'none' }} />}
      <div style={{ position: 'absolute', top: height * (isBlueprint ? 0.075 : 0.055), left: width * 0.07, right: width * 0.07 }}>
        <div style={{ height: isBlueprint ? 2 : 4, background: isBlueprint ? 'rgba(169,226,238,.28)' : 'rgba(238,247,255,.25)' }}>
          <div style={{ width: `${((beatIndex + progress) / script.beats.length) * 100}%`, height: '100%', background: accent }} />
        </div>
        <div style={{ marginTop: 14, color: isBlueprint ? 'rgba(195,237,245,.9)' : 'rgba(245,241,232,.75)', font: `500 ${width * (isBlueprint ? 0.019 : 0.024)}px ${MONO}`, letterSpacing: isBlueprint ? '0.16em' : '0.12em' }}>
          {String(beatIndex + 1).padStart(2, '0')} / {String(script.beats.length).padStart(2, '0')}
        </div>
        {isBlueprint && <div style={{ marginTop: 7, color: 'rgba(195,237,245,.66)', font: `500 ${width * 0.015}px ${MONO}`, letterSpacing: '0.1em' }}>TỶ LỆ MINH HỌA · TUYẾN DIỄN TIẾN</div>}
      </div>
      <div style={{ position: 'absolute', left: width * 0.07, right: width * 0.07, bottom: height * 0.085 }}>
        <div style={{ display: 'inline-flex', padding: isBlueprint ? '5px 0' : '7px 11px', border: isBlueprint ? 'none' : `1px solid ${accent}88`, borderBottom: isBlueprint ? `1px solid ${accent}88` : undefined, color: accent, font: `600 ${width * (isBlueprint ? 0.017 : 0.021)}px ${MONO}`, letterSpacing: isBlueprint ? '0.13em' : '0.09em', marginBottom: 16, background: isBlueprint ? 'transparent' : 'rgba(8,14,17,.56)' }}>
          {isBlueprint ? 'BẢN ĐỒ CHIẾN DỊCH · MINH HỌA' : 'DIORAMA LỊCH SỬ · TÁI DỰNG 3D'}
        </div>
        <div style={{ color, font: `${isBlueprint ? 600 : 800} ${width * profile.typography.scale}px/${isBlueprint ? 1.15 : 1.02} ${headingFont}`, letterSpacing: profile.typography.tracking, maxWidth: width * 0.88, textShadow: isBlueprint ? '0 1px 10px rgba(0,20,31,.45)' : '0 4px 20px rgba(0,0,0,.55)' }}>
          {heading}
        </div>
      </div>
    </AbsoluteFill>
  );
};
