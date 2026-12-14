import React from 'react';
import { AbsoluteFill, Img, staticFile, interpolate, useCurrentFrame, useVideoConfig, Easing } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { Scene } from './Scene.jsx';
import { SCENE_FRAME_COUNT } from './sceneConfig.js';
import { getStylePreset } from './stylePresets.js';
import { findActiveBeat, mapBeatFrameToSceneFrame } from './briefVideoUtils.js';

const MONO = '"Anonymous Pro", "DejaVu Sans Mono", monospace';
const SANS = '"DM Sans", "DejaVu Sans", sans-serif';
const DISPLAY = 'Anton, "Archivo Black", "DejaVu Sans Condensed", sans-serif';

const FAMILY_TYPE = {
  'flat-graphic': { display: DISPLAY, body: SANS, scale: 0.088, tracking: -1, transform: 'none' },
  'paper-hand': { display: 'Georgia, "Times New Roman", serif', body: 'Georgia, "Times New Roman", serif', scale: 0.086, tracking: 0, transform: 'none' },
  'print-ink': { display: DISPLAY, body: 'Georgia, "Times New Roman", serif', scale: 0.09, tracking: -1, transform: 'none' },
  'stage-3d': { display: DISPLAY, body: SANS, scale: 0.09, tracking: -1, transform: 'none' },
  'screen-type': { display: SANS, body: SANS, scale: 0.076, tracking: -0.5, transform: 'none', weight: 600 },
  'camera-real': { display: MONO, body: SANS, scale: 0.052, tracking: 1, transform: 'uppercase' },
  'toon-sprite': { display: DISPLAY, body: SANS, scale: 0.091, tracking: 0, transform: 'none' },
};

const FAMILY_BACKDROP = {
  'flat-graphic': (c) => `linear-gradient(160deg, ${c.background} 0%, ${c.stage} 100%)`,
  'paper-hand': (c) => `radial-gradient(ellipse at 50% 40%, ${c.stage} 0%, ${c.background} 78%)`,
  'print-ink': (c) => `linear-gradient(0deg, ${c.background} 0%, ${c.stage} 100%)`,
  'stage-3d': (c) => `radial-gradient(ellipse at 70% 35%, ${c.stage} 0%, ${c.background} 72%)`,
  'screen-type': (c) => `linear-gradient(180deg, ${c.background} 0%, ${c.stage} 100%)`,
  'camera-real': (c) => `radial-gradient(ellipse at 50% 45%, ${c.stage} 0%, ${c.background} 70%)`,
  'toon-sprite': (c) => `linear-gradient(180deg, ${c.background} 0%, ${c.stage} 100%)`,
};

const FamilyLayers = ({ family, theme, minDimension }) => {
  const c = theme.colors;
  const base = { position: 'absolute', inset: 0, pointerEvents: 'none' };
  const unit = Math.round(minDimension * 0.012);

  if (family === 'flat-graphic') {
    return (
      <>
        <div style={{ ...base, background: `linear-gradient(90deg, transparent 68%, ${c.accent}12 68%)` }} />
        <div style={{
          position: 'absolute', top: -minDimension * 0.18, right: -minDimension * 0.14,
          width: minDimension * 0.62, height: minDimension * 0.62, borderRadius: '50%',
          border: `${Math.max(2, minDimension * 0.006)}px solid ${c.accent}55`,
        }} />
        <div style={{
          position: 'absolute', left: -minDimension * 0.08, bottom: -minDimension * 0.12,
          width: minDimension * 0.34, height: minDimension * 0.34,
          background: `${c.warm}1f`, transform: 'rotate(12deg)',
        }} />
        <div style={{ ...base, borderTop: `1px solid ${c.text}22`, borderBottom: `1px solid ${c.text}22` }} />
      </>
    );
  }

  if (family === 'paper-hand') {
    return (
      <>
        <div style={{
          ...base, opacity: 0.55, mixBlendMode: 'multiply',
          backgroundImage: `repeating-linear-gradient(0deg, ${c.muted}14 0 1px, transparent 1px 4px), repeating-linear-gradient(90deg, ${c.muted}10 0 1px, transparent 1px 7px)`,
        }} />
        <div style={{ ...base, boxShadow: `inset 0 0 ${minDimension * 0.11}px ${c.muted}66` }} />
        <div style={{
          position: 'absolute', inset: minDimension * 0.03,
          border: `1px solid ${c.muted}44`, transform: 'rotate(-0.4deg)',
        }} />
      </>
    );
  }

  if (family === 'print-ink') {
    return (
      <>
        <div style={{
          ...base, opacity: 0.2,
          backgroundImage: `radial-gradient(${c.text} 1px, transparent 1.35px)`,
          backgroundSize: `${unit}px ${unit}px`,
        }} />
        <div style={{
          position: 'absolute', inset: minDimension * 0.035,
          border: `2px solid ${c.text}44`,
        }} />
        <div style={{
          position: 'absolute', inset: minDimension * 0.035,
          border: `1px solid ${c.accent}77`, transform: `translate(${unit * 0.4}px, ${unit * 0.4}px)`,
        }} />
      </>
    );
  }

  if (family === 'screen-type') {
    return (
      <>
        <div style={{ ...base, borderLeft: `1px solid ${c.accent}44`, borderRight: `1px solid ${c.grid}` }} />
        <div style={{
          position: 'absolute', left: 0, right: 0, top: '18%',
          height: 1, background: `${c.grid}cc`,
        }} />
      </>
    );
  }

  if (family === 'camera-real') {
    const gate = Math.max(2, minDimension * 0.004);
    const arm = minDimension * 0.055;
    const corner = (extra) => ({ position: 'absolute', width: arm, height: arm, borderColor: `${c.accent}88`, borderStyle: 'solid', ...extra });
    return (
      <>
        <div style={{ ...base, boxShadow: `inset 0 0 ${minDimension * 0.16}px #000000cc` }} />
        <div style={{ ...corner({ top: minDimension * 0.035, left: minDimension * 0.035 }), borderWidth: `${gate}px 0 0 ${gate}px` }} />
        <div style={{ ...corner({ top: minDimension * 0.035, right: minDimension * 0.035 }), borderWidth: `${gate}px ${gate}px 0 0` }} />
        <div style={{ ...corner({ bottom: minDimension * 0.035, left: minDimension * 0.035 }), borderWidth: `0 0 ${gate}px ${gate}px` }} />
        <div style={{ ...corner({ bottom: minDimension * 0.035, right: minDimension * 0.035 }), borderWidth: `0 ${gate}px ${gate}px 0` }} />
      </>
    );
  }

  if (family === 'toon-sprite') {
    return (
      <>
        <div style={{
          position: 'absolute', inset: minDimension * 0.022,
          border: `${Math.max(4, minDimension * 0.008)}px solid ${c.text}`,
          borderRadius: minDimension * 0.012,
        }} />
        <div style={{
          ...base, opacity: 0.25,
          backgroundImage: `radial-gradient(${c.accent} 2px, transparent 2.4px)`,
          backgroundSize: `${unit * 2}px ${unit * 2}px`,
          maskImage: 'linear-gradient(160deg, black, transparent 55%)',
        }} />
      </>
    );
  }

  return null;
};

export const BriefFilm = ({ script, style, variant, pickedStyle, theme: themeProp, renderMode, research }) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const theme = themeProp || getStylePreset(style);
  const family = theme.family || getStylePreset(style).family || 'stage-3d';
  const type = FAMILY_TYPE[family] || FAMILY_TYPE['stage-3d'];
  const mode = renderMode?.mode === '3d' ? '3d' : 'dom';
  const is3d = mode === '3d';
  const active = findActiveBeat(script, frame, fps);
  const beat = active.beat;
  const beatSeconds = (active.end - active.start) / fps;
  const sceneFrame = mapBeatFrameToSceneFrame(
    active.localFrame,
    active.end - active.start,
    SCENE_FRAME_COUNT
  );
  const enter = interpolate(active.localFrame, [0, Math.min(18, active.end - active.start)], [0, 1], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic),
  });
  const progress = interpolate(active.localFrame, [0, active.end - active.start], [0, 1], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp',
  });
  const title = beat.title || beat.id;
  const body = beat.summary || beat.narration || beat.description || beat.focus?.join(' · ') || script.brief?.description || '';
  const beatResearch = research?.beats?.[beat.id] || null;
  const researchImage = beatResearch?.image || null;
  const isGeneratedImage = researchImage?.kind === 'generated';
  const briefLanguage = script.brief?.language || script.language || 'vi';
  const curatedSupplement = beatResearch?.supplement || '';
  const verifiedContext = beatResearch?.context?.language === briefLanguage ? beatResearch.context : null;
  const contextText = curatedSupplement || verifiedContext?.excerpt || '';
  const contextSource = curatedSupplement ? null : verifiedContext;
  const contextPublisher = beatResearch?.sources?.[0] || null;
  const creditTitle = researchImage?.title
    ?.replace(/^Generated vector illustration:\s*/i, '')
    .replace(/^File:/i, '')
    .replace(/\.[a-z0-9]+$/i, '')
    .slice(0, 70);
  const creditHost = researchImage?.sourcePage
    ? (() => { try { return new URL(researchImage.sourcePage).hostname; } catch { return 'commons.wikimedia.org'; } })()
    : 'commons.wikimedia.org';
  const minDimension = Math.min(width, height);
  const padding = Math.round(minDimension * 0.075);
  const imageHeight = Math.round(minDimension * (height > width ? 0.3 : 0.26));

  return (
    <AbsoluteFill style={{
      background: is3d
        ? theme.colors.background
        : (FAMILY_BACKDROP[family] || FAMILY_BACKDROP['stage-3d'])(theme.colors),
      color: theme.colors.text,
      fontFamily: type.body,
      overflow: 'hidden',
    }}>
      {is3d && (
        <>
          <AbsoluteFill style={{ zIndex: 0 }}>
            <ThreeCanvas
              width={width}
              height={height}
              orthographic={theme.orthographic}
              gl={{ antialias: true, powerPreference: 'high-performance' }}
              camera={{ fov: 42, zoom: theme.cameraZoom, near: 0.1, far: 220, position: [0, 3, 15] }}
            >
              <Scene fx={false} style={style} theme={theme} sceneFrame={sceneFrame} />
            </ThreeCanvas>
          </AbsoluteFill>
          <div style={{
            position: 'absolute', inset: 0, zIndex: 1, pointerEvents: 'none',
            background: (FAMILY_BACKDROP[family] || FAMILY_BACKDROP['stage-3d'])(theme.colors),
            opacity: family === 'stage-3d' ? 0.1 : 0.18,
          }} />
        </>
      )}
      {theme.showGrid && <div style={{
        position: 'absolute', inset: 0, opacity: 0.18, zIndex: 1,
        backgroundImage: `linear-gradient(${theme.colors.grid} 1px, transparent 1px), linear-gradient(90deg, ${theme.colors.grid} 1px, transparent 1px)`,
        backgroundSize: `${Math.round(minDimension * 0.055)}px ${Math.round(minDimension * 0.055)}px`,
        maskImage: 'linear-gradient(to bottom, black, transparent 90%)',
      }} />}
      <FamilyLayers family={family} theme={theme} minDimension={minDimension} />
      {is3d && <div style={{
        position: 'absolute', inset: 0, zIndex: 2, pointerEvents: 'none',
        background: `radial-gradient(ellipse at 16% 50%, ${theme.colors.background}e8 0%, ${theme.colors.background}b3 38%, ${theme.colors.background}00 74%)`,
      }} />}
      <div style={{ position: 'absolute', inset: 0, zIndex: 3, padding, display: 'flex', flexDirection: 'column' }}>
        <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', gap: 24 }}>
          <div>
            <div style={{ color: theme.colors.accent, fontFamily: MONO, fontSize: minDimension * 0.018, letterSpacing: 3, textTransform: 'uppercase' }}>
              {variant} · {pickedStyle} · {family} · {mode.toUpperCase()}
            </div>
            <div style={{ marginTop: 12, fontFamily: type.display, fontSize: minDimension * 0.035, letterSpacing: 2, textTransform: type.transform }}>
              {script.title || script.name}
            </div>
          </div>
          <div style={{ color: theme.colors.muted, fontFamily: MONO, fontSize: minDimension * 0.016, textAlign: 'right' }}>
            {String(active.index + 1).padStart(2, '0')} / {String(script.beats.length).padStart(2, '0')}
          </div>
        </header>

        <main style={{
          flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center',
          maxWidth: width * 0.82, opacity: enter,
          transform: `translateY(${(1 - enter) * 28}px)`,
        }}>
          <div style={{ width: minDimension * 0.1, height: 5, marginBottom: minDimension * 0.035, background: theme.colors.accent }} />
          <div style={{ color: theme.colors.muted, fontFamily: MONO, fontSize: minDimension * 0.02, letterSpacing: 2, textTransform: 'uppercase' }}>
            {beat.id || `BEAT ${active.index + 1}`}
          </div>
          {researchImage && (
            <div style={{ width: '100%', margin: `${minDimension * 0.03}px 0`, flexShrink: 0 }}>
              <Img
                src={staticFile(researchImage.path)}
                alt={researchImage.alt || researchImage.title || 'Research image'}
                style={{
                  width: '100%',
                  height: imageHeight,
                  objectFit: isGeneratedImage ? 'contain' : 'cover',
                  display: 'block',
                  background: isGeneratedImage ? '#f8f1e4' : 'transparent',
                  border: family === 'flat-graphic' ? 'none' : `2px solid ${theme.colors.text}55`,
                  borderRadius: family === 'toon-sprite' ? 10 : 2,
                }}
              />
              <div style={{ marginTop: 8, color: theme.colors.muted, fontFamily: MONO, fontSize: minDimension * 0.012, lineHeight: 1.3 }}>
                <div style={{ color: theme.colors.text, opacity: 0.85 }}>{creditTitle}</div>
                <div>
                  {isGeneratedImage
                    ? 'Generated by Opuscraft'
                    : `${(researchImage.author || 'Unknown author').slice(0, 80)} · ${researchImage.license} · ${creditHost}`}
                </div>
              </div>
            </div>
          )}
          <h1 style={{
            margin: '0.28em 0', fontFamily: type.display, fontWeight: type.weight || 700,
            fontSize: minDimension * type.scale * (researchImage ? 0.58 : 1) * (height > width ? 0.98 : 1),
            lineHeight: type.display === MONO ? 1.1 : 0.98,
            letterSpacing: type.tracking,
            textTransform: type.transform,
            textShadow: family === 'toon-sprite' ? `3px 3px 0 ${theme.colors.accent}66` : undefined,
          }}>{title}</h1>
          {body && <p style={{
            maxWidth: width * 0.7, margin: 0, color: theme.colors.text,
            fontFamily: type.body,
            fontSize: minDimension * (researchImage ? 0.028 : 0.033), lineHeight: 1.35,
            whiteSpace: 'pre-line',
          }}>{body}</p>}
          {contextText && (
            <div style={{
              marginTop: minDimension * 0.025, paddingLeft: 14, maxWidth: width * 0.76,
              borderLeft: `3px solid ${theme.colors.accent}`,
            }}>
              <div style={{ color: theme.colors.accent, fontFamily: MONO, fontSize: minDimension * 0.014, letterSpacing: 2 }}>
                {curatedSupplement ? 'SOURCE NOTE' : 'SOURCE CONTEXT'}{contextSource?.language ? ` · ${contextSource.language.toUpperCase()}` : ''}
              </div>
              <div style={{
                marginTop: 6, color: theme.colors.text, fontFamily: type.body,
                fontSize: minDimension * 0.021, lineHeight: 1.3,
                display: '-webkit-box', WebkitLineClamp: 4, WebkitBoxOrient: 'vertical', overflow: 'hidden',
              }}>{contextText}</div>
              {(contextSource || contextPublisher) && (
                <div style={{ marginTop: 6, color: theme.colors.muted, fontFamily: MONO, fontSize: minDimension * 0.013 }}>
                  {contextSource?.title || contextPublisher?.title}
                  {contextPublisher ? ` · ${contextPublisher.publisher}` : ''}
                </div>
              )}
            </div>
          )}
          {!!beat.focus?.length && <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, marginTop: minDimension * 0.035 }}>
            {beat.focus.slice(0, 5).map((item) => <span key={item} style={{
              padding: '8px 13px', border: `1px solid ${theme.colors.accent}`,
              borderRadius: family === 'flat-graphic' ? 0 : family === 'toon-sprite' ? 8 : family === 'screen-type' ? 4 : 2,
              background: family === 'paper-hand' ? `${theme.colors.background}aa` : 'transparent',
              color: theme.colors.accent, fontFamily: MONO, fontSize: minDimension * 0.017,
            }}>{item}</span>)}
          </div>}
        </main>

        <footer style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', gap: 24 }}>
          <div style={{ color: theme.colors.muted, fontFamily: MONO, fontSize: minDimension * 0.015, letterSpacing: 1 }}>
            {script.brief?.subject} · {script.brief?.archetype} · {beatSeconds.toFixed(1)}s
          </div>
          <div style={{ width: '36%', height: 3, background: `${theme.colors.muted}55` }}>
            <div style={{ width: `${progress * 100}%`, height: '100%', background: theme.colors.accent }} />
          </div>
        </footer>
      </div>
    </AbsoluteFill>
  );
};
