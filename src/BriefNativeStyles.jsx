import React from 'react';
import { AbsoluteFill, Img, staticFile } from 'remotion';
import { getBlueprintStage, getSceneOverlayText, getBraceExpandState, getBraceTitleFontSize } from './briefVideoUtils.js';

const BLUEPRINT = {
  deep: '#0b2144',
  mid: '#163b70',
  light: '#24568f',
  ink: '#e8f1fa',
  soft: 'rgba(232,241,250,0.58)',
  faint: 'rgba(232,241,250,0.2)',
  red: '#ce4a35',
};
const TECH = '"Anonymous Pro", "DejaVu Sans Mono", monospace';
const SANS = '"DM Sans", "DejaVu Sans", sans-serif';

const clamp01 = (value) => Math.min(1, Math.max(0, value));
const revealStyle = (amount) => ({
  pathLength: 1,
  strokeDasharray: '1 1',
  strokeDashoffset: 1 - clamp01(amount),
});

export const BlueprintFilm = ({
  script, active, beat, progress, enter, width, height,
}) => {
  const minDimension = Math.min(width, height);
  const stage = getBlueprintStage(active.index, script.beats.length, progress);
  const overlayText = getSceneOverlayText(beat);
  const cameraScale = 1.015 + stage.stage * 0.035;
  const panX = Math.sin(stage.stage * Math.PI * 2) * 10;
  const panY = -10 + stage.stage * 14;
  const mapTransform = `translate(${540 + panX} ${960 + panY}) scale(${cameraScale}) translate(-540 -960)`;
  const impactOpacity = active.index === 0 ? clamp01(stage.impact) : 0;
  const airSupply = active.index <= 2 ? clamp01(stage.fortress * 1.1 - stage.trenches * 0.6) : 0;
  const trenchReveal = [0, 1, 2, 3].map((index) => clamp01((stage.trenches - index * 0.16) / 0.52));
  const capture = active.index >= 5
    ? clamp01((progress - (active.index === 5 ? 0.15 : 0)) / 0.35)
    : 0;
  const markerColor = capture > 0.45 ? BLUEPRINT.red : BLUEPRINT.ink;
  const timelineOpacity = clamp01(stage.timeline * 2.5);
  const markerX = 160 + 620 * clamp01(stage.timeline);
  const genevaX = 780 + 150 * clamp01(stage.geneva);

  return (
    <AbsoluteFill style={{ backgroundColor: BLUEPRINT.deep, overflow: 'hidden' }}>
      <div style={{
        position: 'absolute', inset: 0,
        transform: `scale(${1 + stage.stage * 0.012}) translateY(${-stage.stage * 6}px)`,
        transformOrigin: '50% 48%',
      }}>
        <svg width="100%" height="100%" viewBox="0 0 1080 1920" preserveAspectRatio="xMidYMid slice">
          <defs>
            <linearGradient id="bp-paper" x1="0" y1="0" x2="0.9" y2="1">
              <stop offset="0" stopColor={BLUEPRINT.mid} />
              <stop offset="0.48" stopColor={BLUEPRINT.light} />
              <stop offset="1" stopColor={BLUEPRINT.deep} />
            </linearGradient>
            <radialGradient id="bp-light" cx="42%" cy="38%" r="70%">
              <stop offset="0" stopColor="#78a8d6" stopOpacity="0.3" />
              <stop offset="0.6" stopColor="#24558e" stopOpacity="0.08" />
              <stop offset="1" stopColor="#071a37" stopOpacity="0.35" />
            </radialGradient>
            <pattern id="bp-grid" width="40" height="40" patternUnits="userSpaceOnUse">
              <path d="M40 0H0V40" fill="none" stroke={BLUEPRINT.ink} strokeOpacity="0.1" strokeWidth="1" />
            </pattern>
            <pattern id="bp-specks" width="34" height="34" patternUnits="userSpaceOnUse">
              <circle cx="4" cy="7" r="0.9" fill={BLUEPRINT.ink} opacity="0.18" />
              <circle cx="27" cy="24" r="0.7" fill={BLUEPRINT.ink} opacity="0.13" />
            </pattern>
          </defs>

          <rect width="1080" height="1920" fill="url(#bp-paper)" />
          <rect width="1080" height="1920" fill="url(#bp-grid)" />
          <rect width="1080" height="1920" fill="url(#bp-specks)" />
          <rect width="1080" height="1920" fill="url(#bp-light)" />
          <rect x="54" y="54" width="972" height="1812" fill="none" stroke={BLUEPRINT.ink} strokeOpacity="0.5" strokeWidth="1.2" />
          <rect x="66" y="66" width="948" height="1788" fill="none" stroke={BLUEPRINT.ink} strokeOpacity="0.18" strokeWidth="0.8" />

          <g transform={mapTransform} strokeLinecap="round" strokeLinejoin="round">
            {/* Basin outline: abstract schematic, not a survey map. */}
            <path
              d="M176 1000 C185 825 278 680 435 615 C550 568 690 580 812 670 C918 750 946 900 912 1052 C875 1210 720 1325 540 1338 C345 1350 180 1190 176 1000 Z"
              fill="rgba(8,31,65,0.24)"
              stroke={BLUEPRINT.ink}
              strokeWidth="2.8"
              {...revealStyle(stage.outline)}
            />
            <path
              d="M176 1000 C300 1080 374 1170 540 1180 C706 1190 790 1090 912 1052"
              fill="none"
              stroke={BLUEPRINT.soft}
              strokeWidth="1.2"
              strokeDasharray="7 12"
              opacity={stage.outline}
            />

            {/* Fortified position: concentric rings around the valley centre. */}
            <g opacity={stage.fortress}>
              {[0, 1, 2].map((index) => (
                <ellipse
                  key={index}
                  cx="560"
                  cy="960"
                  rx={178 - index * 48}
                  ry={148 - index * 40}
                  fill="none"
                  stroke={index === 2 ? BLUEPRINT.ink : BLUEPRINT.soft}
                  strokeWidth={index === 2 ? 2.4 : 1.4}
                  strokeDasharray={index === 1 ? '9 10' : undefined}
                  {...revealStyle(clamp01((stage.fortress - index * 0.13) / 0.7))}
                />
              ))}
              <path
                d="M560 812v296M412 960h296"
                stroke={BLUEPRINT.ink}
                strokeOpacity="0.34"
                strokeWidth="1"
                strokeDasharray="4 12"
                {...revealStyle(stage.fortress)}
              />
              <circle cx="560" cy="960" r="8" fill={markerColor} />
            </g>

            {/* Air-supply arc, deliberately drawn as a schematic. */}
            <g opacity={airSupply}>
              <path
                d="M874 424 C842 538 790 670 690 812"
                fill="none"
                stroke={BLUEPRINT.ink}
                strokeOpacity="0.82"
                strokeWidth="2"
                strokeDasharray="10 12"
                {...revealStyle(airSupply)}
              />
              <path d="M690 812l26-16M690 812l-2-29" fill="none" stroke={BLUEPRINT.ink} strokeWidth="2" />
              <text x="790" y="420" fill={BLUEPRINT.soft} fontFamily={TECH} fontSize="18" letterSpacing="2" stroke={BLUEPRINT.deep} strokeWidth="5" paintOrder="stroke">TIẾP TẾ</text>
            </g>

            {/* Cumulative trench and encirclement strokes. */}
            {[
              'M248 1170 C380 1270 704 1280 856 1084',
              'M260 1088 C388 1178 664 1212 824 1044',
              'M300 1002 C422 1100 650 1112 792 976',
              'M344 920 C452 1008 622 1018 752 924',
            ].map((d, index) => (
              <path
                key={d}
                d={d}
                fill="none"
                stroke={index === 2 ? BLUEPRINT.ink : BLUEPRINT.soft}
                strokeWidth={index === 2 ? 3.2 : 2}
                {...revealStyle(trenchReveal[index])}
              />
            ))}
            <g opacity={clamp01(stage.trenches * 1.5)} fill={BLUEPRINT.soft} fontFamily={TECH} fontSize="17" letterSpacing="2">
              <text x="290" y="1248" stroke={BLUEPRINT.deep} strokeWidth="6" paintOrder="stroke">VÒNG VÂY</text>
              <path d="M382 1238l42-18" stroke={BLUEPRINT.soft} strokeWidth="1" />
            </g>

            {/* Command-post marker, with the one vermilion event marker at capture. */}
            <g opacity={stage.command}>
              <path d="M560 960L718 902" stroke={BLUEPRINT.soft} strokeWidth="1.2" {...revealStyle(stage.command)} />
              <circle cx="560" cy="960" r={26 + capture * 10} fill="none" stroke={markerColor} strokeWidth="2.4" />
              <circle cx="560" cy="960" r={46 + capture * 26} fill="none" stroke={markerColor} strokeOpacity={0.22 + capture * 0.18} strokeWidth="1" />
              <text x="720" y="892" fill={markerColor} fontFamily={TECH} fontSize="18" letterSpacing="2" stroke={BLUEPRINT.deep} strokeWidth="5" paintOrder="stroke">SỞ CHỈ HUY</text>
              {active.index >= 5 && (
                <g opacity={capture}>
                  <text x="596" y="1036" fill={BLUEPRINT.red} fontFamily={TECH} fontSize="25" letterSpacing="2" stroke={BLUEPRINT.deep} strokeWidth="6" paintOrder="stroke">17:30</text>
                  <path d="M578 1016l-14-30" stroke={BLUEPRINT.red} strokeWidth="2" />
                </g>
              )}
            </g>

            {/* Opening impact rings. */}
            {impactOpacity > 0 && [0, 1, 2, 3].map((index) => (
              <circle
                key={`impact-${index}`}
                cx="560"
                cy="960"
                r={72 + index * 92 + progress * 120}
                fill="none"
                stroke={BLUEPRINT.ink}
                strokeOpacity={impactOpacity * (0.44 - index * 0.08)}
                strokeWidth={index === 0 ? 2.4 : 1.2}
              />
            ))}
            <g opacity={impactOpacity}>
              {[0, 1, 2, 3, 4, 5, 6, 7].map((index) => {
                const angle = (index / 8) * Math.PI * 2;
                return (
                  <line
                    key={`ray-${index}`}
                    x1={560 + Math.cos(angle) * 34}
                    y1={960 + Math.sin(angle) * 34}
                    x2={560 + Math.cos(angle) * (170 + progress * 70)}
                    y2={960 + Math.sin(angle) * (170 + progress * 70)}
                    stroke={BLUEPRINT.ink}
                    strokeOpacity={impactOpacity * 0.5}
                    strokeWidth="1.4"
                  />
                );
              })}
            </g>

            <g opacity={stage.fortress} fill={BLUEPRINT.soft} fontFamily={TECH} fontSize="19" letterSpacing="2">
              <path d="M424 760l58 48" stroke={BLUEPRINT.soft} strokeWidth="1" />
              <text x="304" y="748" stroke={BLUEPRINT.deep} strokeWidth="6" paintOrder="stroke">MƯỜNG THANH</text>
            </g>
          </g>

          {/* Fixed sheet furniture, title and timeline. */}
          <line x1="90" y1="140" x2="990" y2="140" stroke={BLUEPRINT.ink} strokeOpacity="0.38" strokeWidth="1" />
          <line x1="90" y1="140" x2={90 + 900 * progress} y2="140" stroke={BLUEPRINT.ink} strokeWidth="2" />
          <text x="90" y="104" fill={BLUEPRINT.soft} fontFamily={TECH} fontSize="19" letterSpacing="3">SƠ ĐỒ MINH HOẠ</text>
          <text x="990" y="104" fill={BLUEPRINT.soft} textAnchor="end" fontFamily={TECH} fontSize="19" letterSpacing="2">
            {String(active.index + 1).padStart(2, '0')}/{String(script.beats.length).padStart(2, '0')}
          </text>

          <g opacity={clamp01(enter * 1.2)}>
            <text x="540" y="1468" fill={BLUEPRINT.ink} textAnchor="middle" fontFamily={TECH} fontSize="52" letterSpacing="1">
              {overlayText}
            </text>
            <text x="540" y="1512" fill={BLUEPRINT.soft} textAnchor="middle" fontFamily={TECH} fontSize="16" letterSpacing="3">
              ĐIỆN BIÊN PHỦ · 1954
            </text>
          </g>

          <g opacity={timelineOpacity}>
            <line x1="160" y1="1628" x2="930" y2="1628" stroke={BLUEPRINT.ink} strokeOpacity="0.28" strokeWidth="1.4" />
            <line x1="160" y1="1628" x2={markerX} y2="1628" stroke={BLUEPRINT.ink} strokeWidth="2.8" />
            <line x1="780" y1="1628" x2={genevaX} y2="1628" stroke={BLUEPRINT.ink} strokeWidth="2" strokeDasharray="7 8" />
            <circle cx={markerX} cy="1628" r="7" fill={markerColor} />
            <circle cx={genevaX} cy="1628" r="5" fill="none" stroke={BLUEPRINT.ink} strokeWidth="1.5" opacity={stage.geneva} />
            <g fill={BLUEPRINT.soft} fontFamily={TECH} fontSize="17" letterSpacing="1.5">
              <text x="160" y="1664" textAnchor="middle">13/3</text>
              <text x="780" y="1664" textAnchor="middle">7/5</text>
              <text x="930" y="1664" textAnchor="middle">GENEVA</text>
            </g>
            <text x="470" y="1664" fill={BLUEPRINT.soft} textAnchor="middle" fontFamily={TECH} fontSize="16" letterSpacing="2">
              {stage.timeline > 0.2 ? '56 NGÀY' : ''}
            </text>
          </g>

          <text x="990" y="1782" fill={BLUEPRINT.soft} textAnchor="end" fontFamily={TECH} fontSize="15" letterSpacing="1.5">
            TỜ 01
          </text>
        </svg>
      </div>
    </AbsoluteFill>
  );
};

export const BraceExpandFilm = ({
  script, active, progress, overlayText, researchImage, isGeneratedImage, width, height,
}) => {
  const minDimension = Math.min(width, height);
  const brace = getBraceExpandState(active.localFrame, 30);
  const direction = active.index % 2 === 0 ? 1 : -1;
  const kenScale = 1.06 + progress * 0.1;
  const kenX = direction * (progress - 0.5) * 22;
  const kenY = (((active.index % 3) - 1) * (progress - 0.5)) * 14;
  const titleSize = getBraceTitleFontSize(overlayText, width, minDimension);
  const braceSize = minDimension * 0.62;
  const rawAuthor = researchImage?.author || 'Unknown author';
  const creditAuthor = rawAuthor.replace(/^(Unknown author)(?:\s+\1)+$/i, '$1');
  const credit = isGeneratedImage
    ? 'Minh hoạ: Opuscraft'
    : researchImage
      ? `${creditAuthor.slice(0, 54)} · ${researchImage.license} · Wikimedia`
      : '';

  return (
    <AbsoluteFill style={{ backgroundColor: '#071018', overflow: 'hidden' }}>
      {researchImage && (
        <div style={{
          position: 'absolute', inset: -30,
          transform: `scale(${kenScale}) translate(${kenX}px, ${kenY}px)`,
          transformOrigin: '50% 50%',
        }}>
          <Img
            src={staticFile(researchImage.path)}
            alt={researchImage.alt || researchImage.title || 'Research image'}
            style={{
              width: '100%', height: '100%', objectFit: 'cover',
              filter: 'saturate(0.72) contrast(1.04) brightness(0.66)',
            }}
          />
        </div>
      )}
      <div style={{
        position: 'absolute', inset: 0,
        background: 'linear-gradient(180deg, rgba(4,10,17,0.44) 0%, rgba(4,10,17,0.2) 42%, rgba(4,10,17,0.72) 100%)',
      }} />
      <div style={{
        position: 'absolute', inset: 0,
        backgroundImage: 'repeating-linear-gradient(0deg, rgba(255,255,255,0.025) 0 1px, transparent 1px 4px)',
        opacity: 0.5,
      }} />

      <div style={{
        position: 'absolute', top: minDimension * 0.055, left: minDimension * 0.075,
        right: minDimension * 0.075, display: 'flex', alignItems: 'center',
        gap: minDimension * 0.025, color: '#e9eee9', fontFamily: TECH,
        fontSize: minDimension * 0.018, letterSpacing: 2,
      }}>
        <span style={{ opacity: 0.8 }}>{String(active.index + 1).padStart(2, '0')}/{String(script.beats.length).padStart(2, '0')}</span>
        <span style={{ flex: 1, height: 2, background: 'rgba(233,238,233,0.25)' }}>
          <span style={{ display: 'block', width: `${progress * 100}%`, height: '100%', background: '#e9eee9' }} />
        </span>
      </div>

      <div style={{ position: 'absolute', inset: 0 }}>
        {['{', '}'].map((glyph, index) => (
          <div
            key={glyph}
            style={{
              position: 'absolute',
              top: '50%',
              left: `${index === 0 ? brace.left : brace.right}%`,
              transform: `translate(-50%, -50%) scale(${brace.braceScale})`,
              color: '#f5f1e7',
              fontFamily: SANS,
              fontSize: braceSize,
              fontWeight: 200,
              lineHeight: 0.9,
              textShadow: '0 0 36px rgba(245,241,231,0.16)',
              opacity: 0.95,
            }}
          >
            {glyph}
          </div>
        ))}
        <div style={{
          position: 'absolute',
          top: '50%',
          left: `${brace.captionLeft}%`,
          width: `${brace.captionWidth}%`,
          transform: 'translateY(-50%)',
          overflow: 'hidden',
        }}>
          <div style={{
            display: 'flex', justifyContent: 'center', width: '100%',
            color: '#f5f1e7', fontFamily: SANS, fontWeight: 700,
            fontSize: titleSize, lineHeight: 1.12,
            letterSpacing: `${brace.tracking}px`, whiteSpace: 'nowrap',
            textShadow: '0 2px 22px rgba(0,0,0,0.55)',
          }}>{overlayText}</div>
        </div>
      </div>

      {credit && (
        <div style={{
          position: 'absolute', bottom: minDimension * 0.075, left: minDimension * 0.075,
          right: minDimension * 0.075, color: 'rgba(233,238,233,0.62)',
          fontFamily: TECH, fontSize: minDimension * 0.013, letterSpacing: 0.5,
          textAlign: 'center', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis',
        }}>{credit}</div>
      )}
    </AbsoluteFill>
  );
};
