import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { captionLayout, findActiveBeat, findActiveCaption, getCaptionCues } from './briefVideoUtils.js';

const SANS = '"DM Sans", "DejaVu Sans", sans-serif';

export const BriefCaptions = ({ script }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  if (script?.captions === false) return null;
  const active = findActiveBeat(script, frame, fps);
  const cues = getCaptionCues(active.beat, active.end - active.start, fps);
  // The film's first line is on screen from frame 0, without a fade in (Khung mở đầu).
  const opening = active.index === 0 && cues.length > 0;
  if (opening) cues[0] = { ...cues[0], startFrame: 0 };
  const cue = findActiveCaption(cues, active.localFrame);
  if (!cue) return null;
  const layout = captionLayout(width, height);
  const fade = Math.min(4, Math.max(1, Math.floor((cue.endFrame - cue.startFrame) / 3)));
  const opacity = opening && cue === cues[0]
    ? interpolate(active.localFrame, [cue.endFrame - fade, cue.endFrame], [1, 0], { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' })
    : interpolate(active.localFrame,
      [cue.startFrame, cue.startFrame + fade, cue.endFrame - fade, cue.endFrame], [0, 1, 1, 0],
      { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' });
  return (
    <div style={{
      position: 'absolute', left: layout.left, right: layout.right, bottom: layout.bottom,
      display: 'flex', justifyContent: 'center', zIndex: 20, pointerEvents: 'none', opacity,
    }}>
      <div style={{
        background: 'rgba(0, 0, 0, 0.62)', borderRadius: Math.round(layout.fontSize * 0.28),
        padding: `${Math.round(layout.fontSize * 0.18)}px ${Math.round(layout.fontSize * 0.42)}px`,
        color: '#ffffff', fontFamily: SANS, fontWeight: 700, fontSize: layout.fontSize,
        lineHeight: 1.22, textAlign: 'center', textShadow: '0 2px 6px rgba(0,0,0,0.85)',
        WebkitTextStroke: `${Math.max(1, Math.round(layout.fontSize * 0.02))}px rgba(0,0,0,0.55)`,
        paintOrder: 'stroke fill', maxWidth: '100%',
      }}>{cue.text}</div>
    </div>
  );
};
