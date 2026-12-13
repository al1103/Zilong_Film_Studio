import React from 'react';
import {
  AbsoluteFill,
  useCurrentFrame,
  useVideoConfig,
  interpolate,
  Easing,
} from 'remotion';
import { CELLS, GRID } from './shazamData.js';

const C = {
  bg: '#06080c',
  panel: '#0b0f14',
  ink: '#f2f0ea',
  dim: 'rgba(242,240,234,0.62)',
  faint: 'rgba(242,240,234,0.28)',
  accent: '#ff6b3d',
  line: 'rgba(242,240,234,0.12)',
};

const SANS = '"Segoe UI", "Arial", sans-serif';
const MONO = '"Consolas", "Courier New", monospace';

const clamp01 = (v) => Math.max(0, Math.min(1, v));
const seg = (f, a, b) => clamp01((f - a) / (b - a));
const inOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
const outCubic = (t) => 1 - Math.pow(1 - t, 3);
const inCubic = (t) => t * t * t;

const rand01 = (n) => {
  const x = Math.sin(n * 127.1) * 43758.5453;
  return x - Math.floor(x);
};

const noise1D = (seed, x) => {
  const i = Math.floor(x);
  const f = x - i;
  const a = rand01(seed + i * 91.7);
  const b = rand01(seed + (i + 1) * 91.7);
  const u = f * f * (3 - 2 * f);
  return a + (b - a) * u;
};

// ---------- shared ----------

const Kicker = ({ children, style }) => (
  <div
    style={{
      fontFamily: MONO,
      fontSize: 18,
      letterSpacing: 6,
      textTransform: 'uppercase',
      color: C.accent,
      ...style,
    }}
  >
    {children}
  </div>
);

const Head = ({ children, size = 68, style }) => (
  <div
    style={{
      fontFamily: SANS,
      fontSize: size,
      fontWeight: 700,
      letterSpacing: -0.8,
      lineHeight: 1.1,
      color: C.ink,
      ...style,
    }}
  >
    {children}
  </div>
);

const Caption = ({ text, opacity = 1 }) => (
  <div
    style={{
      position: 'absolute',
      left: 80,
      right: 80,
      bottom: 120,
      textAlign: 'center',
      opacity,
    }}
  >
    <div
      style={{
        fontFamily: SANS,
        fontSize: 31,
        lineHeight: 1.4,
        color: C.ink,
        textShadow: '0 2px 18px rgba(0,0,0,0.9)',
      }}
    >
      {text}
    </div>
  </div>
);

const Scrim = () => (
  <div
    style={{
      position: 'absolute',
      left: 0,
      right: 0,
      bottom: 0,
      height: 260,
      background:
        'linear-gradient(to top, rgba(0,0,0,0.72) 0%, rgba(0,0,0,0.3) 45%, rgba(0,0,0,0) 100%)',
    }}
  />
);

const Ground = () => (
  <>
    <AbsoluteFill style={{ backgroundColor: C.bg }} />
    <AbsoluteFill
      style={{
        background:
          'radial-gradient(ellipse at 50% 30%, #141a22 0%, #0a0d12 45%, #06080c 80%)',
      }}
    />
    <AbsoluteFill
      style={{
        background:
          'repeating-linear-gradient(0deg, rgba(255,255,255,0.022) 0px, rgba(255,255,255,0.022) 1px, transparent 1px, transparent 4px)',
      }}
    />
  </>
);

// ---------- 01/02/03/07 — voice-waveform-live ----------

const TALK = [
  [14, 56],
  [80, 122],
];

const envelopeAt = (t) => {
  let e = 0;
  for (const [a, b] of TALK) {
    const rise = seg(t, a, a + 5);
    const fall = 1 - seg(t, b - 7, b);
    e = Math.max(e, Math.min(rise, fall));
  }
  return e;
};

const Bars = ({ local, count = 64, width, maxH, accentLast = true, submitAt = null }) => {
  const gap = 5;
  const barW = 4.8;
  const styleBars = [];
  for (let i = 0; i < count; i++) {
    const sample = local - (count - 1 - i) * 1.6;
    const env = envelopeAt(sample);
    const n = noise1D(7.3 + i, sample / 4.5);
    const weight = Math.pow(Math.sin((Math.PI * (i + 1)) / (count + 1)), 0.8);
    let h = env * (0.55 + 0.45 * n) * weight * maxH;
    const silent = env < 0.06;
    if (silent) h = 6;
    const collapse =
      submitAt === null ? 1 : 1 - 0.94 * inCubic(seg(local, submitAt, submitAt + 12));
    styleBars.push(
      <div
        key={i}
        style={{
          width: barW,
          height: Math.max(6, h * collapse),
          borderRadius: 3,
          background: silent ? 'rgba(242,240,234,0.34)' : C.ink,
          opacity: silent ? 0.7 : 0.92,
          boxShadow: silent ? 'none' : '0 0 8px rgba(242,240,234,0.25)',
        }}
      />
    );
  }
  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap,
        width,
        height: maxH,
      }}
    >
      {styleBars}
    </div>
  );
};

const Capsule = ({ children, width = 860, height = 240, style }) => (
  <div
    style={{
      width,
      height,
      borderRadius: 999,
      position: 'relative',
      background:
        'linear-gradient(180deg, rgba(255,255,255,0.055), rgba(255,255,255,0.015))',
      border: '1px solid transparent',
      backgroundImage:
        'linear-gradient(#0d1116,#0d1116), linear-gradient(120deg, rgba(255,107,61,0.55), rgba(242,240,234,0.12) 45%, rgba(242,240,234,0.05))',
      backgroundOrigin: 'border-box',
      backgroundClip: 'padding-box, border-box',
      boxShadow: '0 30px 80px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.06)',
      ...style,
    }}
  >
    {children}
  </div>
);

const Transcription = ({ words, local, size = 40 }) => (
  <div
    style={{
      display: 'flex',
      gap: 16,
      justifyContent: 'center',
      alignItems: 'baseline',
      fontFamily: SANS,
      fontSize: size,
      fontWeight: 700,
      letterSpacing: 1,
    }}
  >
    {words.map((w) => {
      const p = outCubic(seg(local, w.at, w.at + 8));
      const fresh = local >= w.at && local < w.at + 22;
      return (
        <span
          key={w.text}
          style={{
            opacity: p,
            color: fresh ? C.accent : C.ink,
            filter: `blur(${(1 - p) * 6}px)`,
            transform: `translateY(${(1 - p) * 12}px)`,
          }}
        >
          {w.text}
        </span>
      );
    })}
  </div>
);

const ShotVoice = ({ local }) => {
  const bubble = outCubic(seg(local, 146, 166));
  const submit = 122;
  return (
    <AbsoluteFill>
      <div style={{ position: 'absolute', left: 90, top: 250 }}>
        <Kicker>2 giây · quán ồn</Kicker>
        <Head size={64} style={{ marginTop: 14 }}>
          Nó đang nghe.
        </Head>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 700,
          display: 'flex',
          justifyContent: 'center',
        }}
      >
        <Capsule>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 26,
            }}
          >
            <Bars local={local} width={780} maxH={120} submitAt={submit} />
            <Transcription
              local={local}
              words={[
                { text: 'LY', at: 20 },
                { text: 'CỐC', at: 32 },
                { text: 'TIẾNG', at: 86 },
                { text: 'NGƯỜI', at: 98 },
              ]}
            />
          </div>
        </Capsule>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 560,
          display: 'flex',
          justifyContent: 'center',
          opacity: bubble,
          transform: `translateY(${(1 - bubble) * 40}px) scale(${0.9 + bubble * 0.1})`,
        }}
      >
        <div
          style={{
            fontFamily: MONO,
            fontSize: 22,
            letterSpacing: 4,
            color: C.accent,
            border: `1px solid rgba(255,107,61,0.5)`,
            borderRadius: 999,
            padding: '14px 28px',
            background: 'rgba(255,107,61,0.08)',
          }}
        >
          ĐANG TRA…
        </div>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 1010,
          textAlign: 'center',
          opacity: seg(local, 10, 24),
        }}
      >
        <div
          style={{
            fontFamily: MONO,
            fontSize: 46,
            letterSpacing: 4,
            color: C.ink,
            fontVariantNumeric: 'tabular-nums',
          }}
        >
          00:0{Math.min(2, Math.floor(local / 60))}.
          {Math.floor(((local % 60) / 60) * 10)}
        </div>
        <div
          style={{
            fontFamily: MONO,
            fontSize: 14,
            letterSpacing: 5,
            color: C.faint,
            marginTop: 10,
          }}
        >
          ĐANG GHI
        </div>
      </div>

      <Caption text="Hai giây giữa quán ồn — nó vẫn nghe." opacity={seg(local, 8, 24)} />
    </AbsoluteFill>
  );
};

const ShotHuman = ({ local }) => {
  const melody = [];
  for (let i = 0; i <= 120; i++) {
    const t = i / 120;
    const v =
      Math.sin(t * Math.PI * 2 * 2.4 + local * 0.05) * 0.55 +
      Math.sin(t * Math.PI * 2 * 5.1 + local * 0.03) * 0.22;
    melody.push(`${(80 + t * 760).toFixed(1)},${(150 + v * 46).toFixed(1)}`);
  }
  const breakAt = inOut(seg(local, 70, 120));
  const strike = inOut(seg(local, 96, 120));

  return (
    <AbsoluteFill>
      <div style={{ position: 'absolute', left: 90, top: 230 }}>
        <Kicker>Tai người</Kicker>
        <Head size={60} style={{ marginTop: 14 }}>
          Nghe giai điệu.
        </Head>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 90,
          right: 90,
          top: 560,
          fontFamily: MONO,
          fontSize: 16,
          letterSpacing: 5,
          color: C.faint,
        }}
      >
        TAI BẠN
      </div>
      <div
        style={{
          position: 'absolute',
          left: 90,
          right: 90,
          top: 600,
          height: 260,
          borderRadius: 24,
          background: 'rgba(255,255,255,0.02)',
          border: `1px solid ${C.line}`,
          overflow: 'hidden',
        }}
      >
        <svg width={900} height={260} style={{ position: 'absolute', inset: 0 }}>
          <polyline
            points={melody.join(' ')}
            fill="none"
            stroke={C.ink}
            strokeWidth={3}
            strokeLinecap="round"
            opacity={1 - breakAt * 0.55}
          />
          {breakAt > 0.01 && (
            <polyline
              points={melody.join(' ')}
              fill="none"
              stroke={C.ink}
              strokeWidth={3}
              strokeOpacity={0.25}
              transform={`translate(${Math.sin(local * 1.7) * breakAt * 6},0)`}
            />
          )}
        </svg>
        <div
          style={{
            position: 'absolute',
            left: 40,
            bottom: 26,
            fontFamily: MONO,
            fontSize: 15,
            letterSpacing: 3,
            color: C.faint,
          }}
        >
          CAO ĐỘ · NHỊP
        </div>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 90,
          right: 90,
          top: 930,
          fontFamily: MONO,
          fontSize: 16,
          letterSpacing: 5,
          color: C.accent,
        }}
      >
        SHAZAM
      </div>
      <div
        style={{
          position: 'absolute',
          left: 90,
          top: 970,
        }}
      >
        <Capsule width={900} height={220}>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <Bars local={local} width={800} maxH={96} />
          </div>
        </Capsule>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 100,
          top: 648,
          width: 310,
          height: 8,
          background: C.accent,
          borderRadius: 4,
          opacity: strike,
          transform: `scaleX(${strike})`,
          transformOrigin: 'left center',
        }}
      />
      <div
        style={{
          position: 'absolute',
          left: 100,
          top: 690,
          fontFamily: MONO,
          fontSize: 18,
          letterSpacing: 4,
          color: C.accent,
          opacity: strike,
        }}
      >
        GIAI ĐIỆU MẤT
      </div>

      <Caption text="Tai bạn nghe giai điệu. Máy nghe tín hiệu." opacity={seg(local, 8, 24)} />
    </AbsoluteFill>
  );
};

const ShotSpectrum = ({ local }) => {
  const cx = 540;
  const panelW = 900;
  const panelH = 700;
  const x0 = 90;
  const y0 = 520;
  const cw = panelW / GRID.cols;
  const ch = panelH / GRID.rows;
  const reveal = inOut(seg(local, 26, 96));
  const collapse = inOut(seg(local, 0, 22));

  return (
    <AbsoluteFill>
      <div style={{ position: 'absolute', left: 90, top: 230 }}>
        <Kicker>Bước 1 · phổ</Kicker>
        <Head size={62} style={{ marginTop: 14 }}>
          Nó vẽ phổ tần số.
        </Head>
      </div>

      {local < 26 && (
        <div
          style={{
            position: 'absolute',
            left: 90,
            top: 700,
            transform: `scaleY(${0.06 + collapse * 0.94})`,
            transformOrigin: 'center',
          }}
        >
          <Capsule width={900} height={220}>
            <div
              style={{
                position: 'absolute',
                inset: 0,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Bars local={local} width={800} maxH={96} />
            </div>
          </Capsule>
        </div>
      )}

      <svg width={1080} height={1920} style={{ position: 'absolute', inset: 0 }}>
        <g opacity={seg(local, 18, 34)}>
          <rect
            x={x0 - 6}
            y={y0 - 6}
            width={panelW + 12}
            height={panelH + 12}
            rx={18}
            fill={C.panel}
            stroke={C.line}
          />
          {CELLS.song.map((cell, i) => {
            const vis = Math.max(0, Math.min(1, (reveal * (GRID.cols + 5) - cell.c) / 5));
            if (vis <= 0.01) return null;
            const e = cell.e;
            return (
              <rect
                key={i}
                x={x0 + cell.c * cw}
                y={y0 + cell.r * ch}
                width={cw + 0.6}
                height={ch + 0.6}
                fill={
                  e > 0.75
                    ? '#fff6ef'
                    : e > 0.5
                      ? '#ffb894'
                      : e > 0.28
                        ? '#b8542f'
                        : '#3a2018'
                }
                opacity={Math.min(1, Math.max(0, e - 0.03) * 1.6) * vis}
              />
            );
          })}
        </g>
        <g opacity={seg(local, 70, 92)}>
          <text
            x={90}
            y={y0 + panelH + 54}
            fontFamily={MONO}
            fontSize={16}
            letterSpacing={5}
            fill={C.faint}
          >
            THỜI GIAN →
          </text>
          <text
            x={1080 - 90}
            y={y0 + panelH + 54}
            textAnchor="end"
            fontFamily={MONO}
            fontSize={16}
            letterSpacing={5}
            fill={C.faint}
          >
            {GRID.cols} × {GRID.rows} Ô
          </text>
        </g>
      </svg>

      <div
        style={{
          position: 'absolute',
          left: 90,
          top: 1290,
          opacity: seg(local, 80, 100),
          fontFamily: MONO,
          fontSize: 17,
          letterSpacing: 5,
          color: C.faint,
        }}
      >
        MỖI CỘT ≈ 43ms · 28 DẢI TẦN SỐ
      </div>

      <Caption text="64 thanh sóng → 46 × 28 ô phổ." opacity={seg(local, 10, 26)} />
    </AbsoluteFill>
  );
};

const ShotTwist = ({ local }) => {
  const stamp = inOut(seg(local, 86, 104));
  return (
    <AbsoluteFill>
      <div style={{ position: 'absolute', left: 90, top: 240 }}>
        <Kicker>Twist</Kicker>
        <Head size={58} style={{ marginTop: 14 }}>
          Bạn hát lại đúng bài.
        </Head>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 600,
          display: 'flex',
          justifyContent: 'center',
        }}
      >
        <Capsule width={880} height={230}>
          <div
            style={{
              position: 'absolute',
              inset: 0,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 22,
            }}
          >
            <Bars local={local} width={800} maxH={90} submitAt={120} />
            <div
              style={{
                fontFamily: MONO,
                fontSize: 20,
                letterSpacing: 6,
                color: C.dim,
              }}
            >
              LA — LA — LA
            </div>
          </div>
        </Capsule>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 1000,
          display: 'flex',
          justifyContent: 'center',
          opacity: stamp,
          transform: `scale(${1.14 - stamp * 0.14}) rotate(-3deg)`,
        }}
      >
        <div
          style={{
            border: `2px solid ${C.accent}`,
            background: 'rgba(255,107,61,0.09)',
            borderRadius: 10,
            padding: '18px 54px',
            fontFamily: MONO,
            fontSize: 46,
            letterSpacing: 10,
            color: C.accent,
          }}
        >
          0 KHỚP
        </div>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 1140,
          textAlign: 'center',
          opacity: seg(local, 100, 118),
          fontFamily: MONO,
          fontSize: 16,
          letterSpacing: 4,
          color: C.faint,
        }}
      >
        1 CAO ĐỘ · KHÔNG HÒA ÂM
      </div>

      <Caption text="Hát lại đúng bài: 0 khớp." opacity={seg(local, 8, 24)} />
    </AbsoluteFill>
  );
};

// ---------- 04 — chart-live-moves / oscilloscope-stream ----------

const ShotScope = ({ local }) => {
  const x0 = 90;
  const y0 = 470;
  const w = 900;
  const h = 720;
  const mid = y0 + h / 2;
  const brake = inOut(seg(local, 96, 120));
  const push = inOut(seg(local, 120, 136));
  const readout = (0.42 + brake * 0.4).toFixed(2);
  const offset = local * 8;

  const sx = 0.58 * w;
  const spikeAmp = 0.86;
  const points = [];
  for (let x = 0; x <= w; x += 4) {
    const t = (x + offset) / 120;
    let v =
      Math.sin(t * 2.1) * 0.18 +
      Math.sin(t * 5.3 + 1.2) * 0.1 +
      Math.sin(t * 11.7) * 0.05;
    v += Math.exp(-Math.pow((x - sx) / 26, 2)) * spikeAmp;
    points.push(`${x0 + x},${(mid - v * h * 0.42).toFixed(1)}`);
  }

  return (
    <AbsoluteFill>
      <div style={{ position: 'absolute', left: 90, top: 220 }}>
        <Kicker>Bước 2 · đỉnh</Kicker>
        <Head size={60} style={{ marginTop: 14 }}>
          Một đỉnh, một tần số.
        </Head>
      </div>

      <svg width={1080} height={1920} style={{ position: 'absolute', inset: 0 }}>
        <rect
          x={x0 - 8}
          y={y0 - 8}
          width={w + 16}
          height={h + 16}
          rx={16}
          fill={C.panel}
          stroke={C.line}
        />
        {[0, 1, 2, 3, 4].map((i) => (
          <line
            key={i}
            x1={x0}
            x2={x0 + w}
            y1={y0 + (h / 4) * i}
            y2={y0 + (h / 4) * i}
            stroke="rgba(242,240,234,0.07)"
          />
        ))}
        {[0, 1, 2, 3, 4, 5].map((i) => (
          <line
            key={`v${i}`}
            y1={y0}
            y2={y0 + h}
            x1={x0 + (w / 5) * i}
            x2={x0 + (w / 5) * i}
            stroke="rgba(242,240,234,0.05)"
          />
        ))}
        <g transform={`translate(0 ${push * -18})`}>
          <polyline points={points.join(' ')} fill="none" stroke={C.ink} strokeWidth={2.6} />
          <circle
            cx={x0 + sx}
            cy={mid - h * 0.42 * spikeAmp}
            r={7 + brake * 3}
            fill={C.accent}
            opacity={seg(local, 70, 84)}
          />
          <text
            x={x0 + sx + 18}
            y={mid - h * 0.42 * spikeAmp - 14}
            fontFamily={MONO}
            fontSize={17}
            letterSpacing={3}
            fill={C.accent}
            opacity={seg(local, 72, 86)}
          >
            ĐỈNH
          </text>
        </g>
        <text
          x={x0}
          y={y0 + h + 44}
          fontFamily={MONO}
          fontSize={15}
          letterSpacing={4}
          fill={C.faint}
        >
          THỜI GIAN →
        </text>
        <text
          x={x0 - 52}
          y={y0 + 14}
          fontFamily={MONO}
          fontSize={15}
          letterSpacing={4}
          fill={C.faint}
          transform={`rotate(-90 ${x0 - 52} ${y0 + 14})`}
        >
          TẦN SỐ
        </text>
      </svg>

      <div style={{ position: 'absolute', left: 90, top: y0 - 110 }}>
        <Kicker style={{ color: C.faint }}>READOUT · PEAK</Kicker>
        <div
          style={{
            fontFamily: MONO,
            fontSize: 92,
            color: C.accent,
            lineHeight: 1,
            marginTop: 6,
          }}
        >
          {readout}
        </div>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 90,
          top: 1300,
          opacity: seg(local, 84, 100),
        }}
      >
        <Head size={54}>22 đỉnh / 2 giây</Head>
        <div
          style={{
            fontFamily: MONO,
            fontSize: 16,
            letterSpacing: 4,
            color: C.faint,
            marginTop: 12,
          }}
        >
          GIỮ ĐIỂM MẠNH NHẤT TRONG VÙNG LÂN CẬN
        </div>
      </div>

      <Caption text="Một đỉnh = một tần số tại một thời điểm." opacity={seg(local, 8, 24)} />
    </AbsoluteFill>
  );
};

// ---------- 05 — countdown-arc-scatter ----------

const ARC_NUMS = [4200, 2800, 1600, 1200, 900, 820, 800, 64, 8];
const ARC_WIN = 6;

const ShotArc = ({ local }) => {
  const cx = 540;
  const cy = 1400;
  const R = 540;
  const springK = Math.min(1, seg(local, 6, 40));
  const settle = outCubic(springK);
  const rot = 96 * (1 - settle);
  const fly = inOut(seg(local, 40, 62));
  const rest = inOut(seg(local, 44, 62));

  return (
    <AbsoluteFill>
      <div style={{ position: 'absolute', left: 90, top: 220 }}>
        <Kicker>Bước 3 · hash</Kicker>
        <Head size={46} style={{ marginTop: 14, color: C.dim }}>
          Từ 4 200 ứng viên.
        </Head>
      </div>

      {ARC_NUMS.map((num, i) => {
        const ang = (i - 6) * 24 + rot;
        const pa = ang - rot;
        const op = clamp01((62 - Math.abs(pa)) / 22);
        if (op <= 0.01) return null;
        const rad = (ang * Math.PI) / 180;
        const x = cx + Math.sin(rad) * R;
        const y = cy - Math.cos(rad) * R;
        const isWinner = i === ARC_WIN;
        if (isWinner && fly > 0.01) return null;
        const fade = isWinner ? 1 : 1 - rest;
        return (
          <div
            key={num}
            style={{
              position: 'absolute',
              left: x,
              top: y,
              transform: `translate(-50%,-50%) rotate(${ang}deg)`,
              fontFamily: SANS,
              fontWeight: 700,
              fontSize: 86,
              color: C.ink,
              opacity: op * fade,
              filter: `blur(${(1 - fade) * 5}px)`,
              fontVariantNumeric: 'tabular-nums',
            }}
          >
            {num >= 1000 ? num.toLocaleString('en-US').replace(',', ' ') : num}
          </div>
        );
      })}

      <svg
        width={1080}
        height={1920}
        style={{ position: 'absolute', inset: 0, opacity: seg(local, 4, 18) }}
      >
        {Array.from({ length: 17 }, (_, i) => -64 + i * 8).map((a) => {
          const rad = (a * Math.PI) / 180;
          const r1 = R + 18;
          const r2 = R + (a % 24 === 0 ? 40 : 30);
          return (
            <line
              key={a}
              x1={cx + Math.sin(rad) * r1}
              y1={cy - Math.cos(rad) * r1}
              x2={cx + Math.sin(rad) * r2}
              y2={cy - Math.cos(rad) * r2}
              stroke="rgba(242,240,234,0.16)"
              strokeWidth={1.2}
            />
          );
        })}
        <path
          d={`M ${cx + Math.sin((-70 * Math.PI) / 180) * (R + 52)} ${
            cy - Math.cos((-70 * Math.PI) / 180) * (R + 52)
          } A ${R + 52} ${R + 52} 0 0 1 ${
            cx + Math.sin((70 * Math.PI) / 180) * (R + 52)
          } ${cy - Math.cos((70 * Math.PI) / 180) * (R + 52)}`}
          fill="none"
          stroke="rgba(242,240,234,0.10)"
          strokeWidth={1}
        />
      </svg>

      {fly > 0.01 && (
        <div
          style={{
            position: 'absolute',
            left: 0,
            right: 0,
            top: 860 - fly * 260,
            textAlign: 'center',
            opacity: 1 - seg(local, 58, 64),
          }}
        >
          <div
            style={{
              fontFamily: SANS,
              fontWeight: 700,
              fontSize: 86 + fly * 64,
              color: C.ink,
              lineHeight: 1,
              fontVariantNumeric: 'tabular-nums',
            }}
          >
            800
          </div>
        </div>
      )}

      <div style={{ position: 'absolute', left: 0, right: 0, top: 520, height: 260 }}>
        <div
          style={{
            position: 'absolute',
            inset: 0,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            opacity: fly > 0.01 ? 1 - seg(local, 58, 64) : 0,
          }}
        >
          <div
            style={{
              fontFamily: SANS,
              fontSize: 150,
              fontWeight: 700,
              color: C.ink,
              lineHeight: 1,
              fontVariantNumeric: 'tabular-nums',
            }}
          >
            800
          </div>
        </div>
        <div
          style={{
            position: 'absolute',
            inset: 0,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 20,
            opacity: seg(local, 56, 64),
            transform: `translateY(${(1 - seg(local, 56, 64)) * 12}px)`,
          }}
        >
          <span style={{ fontFamily: SANS, fontSize: 96, color: C.dim }}>≈</span>
          <span
            style={{
              fontFamily: SANS,
              fontSize: 150,
              fontWeight: 700,
              color: C.ink,
              lineHeight: 1,
              fontVariantNumeric: 'tabular-nums',
            }}
          >
            800
          </span>
        </div>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 800,
          textAlign: 'center',
          opacity: seg(local, 60, 70),
          fontFamily: MONO,
          fontSize: 20,
          letterSpacing: 6,
          color: C.accent,
        }}
      >
        HASH / BÀI
      </div>

      <Caption
        text="Từ 4 200 ứng viên còn 800 mã hash mỗi bài."
        opacity={seg(local, 6, 20)}
      />
    </AbsoluteFill>
  );
};

// ---------- 06 — row-embed ----------

const ROWS = [
  ['9F3A2C41', 'BÀI HÁT · 0:42'],
  ['A158BD65', 'BÀI HÁT · 1:07'],
  ['C41F9A03', 'TRACK · 12.48s'],
  ['634E66C2', 'BÀI HÁT · 2:15'],
  ['711CBC32', 'BÀI HÁT · 0:58'],
  ['57D841A5', 'BÀI HÁT · 1:31'],
  ['BC4631E4', 'BÀI HÁT · 3:04'],
];
const CUES = [10, 20, 29, 37, 44, 50, 56];

const ShotRows = ({ local }) => {
  const cam = inOut(seg(local, 0, 70));
  return (
    <AbsoluteFill>
      <div style={{ position: 'absolute', left: 90, top: 220 }}>
        <Kicker>Bước 4 · database</Kicker>
        <Head size={58} style={{ marginTop: 14 }}>
          Tra hàng triệu hash.
        </Head>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 470,
          transform: `translateY(${cam * 40}px) scale(${1 + cam * 0.06})`,
          transformOrigin: '50% 40%',
        }}
      >
        {ROWS.map(([code, meta], i) => {
          const p = seg(local, CUES[i], CUES[i] + 12);
          const k = outCubic(p);
          const air = 1 - k;
          const seam = seg(local, CUES[i] + 10, CUES[i] + 15) * (1 - seg(local, CUES[i] + 18, CUES[i] + 24));
          const match = i === 2;
          return (
            <div
              key={code}
              style={{
                width: 900,
                height: 104,
                margin: '0 auto 14px',
                borderRadius: 14,
                background: match ? 'rgba(255,107,61,0.10)' : 'rgba(255,255,255,0.035)',
                border: `1px solid ${match ? 'rgba(255,107,61,0.45)' : C.line}`,
                boxShadow: '0 18px 40px rgba(0,0,0,0.35)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '0 28px',
                transform: `perspective(900px) translateY(${-120 * air}px) rotateX(${16 * air}deg) scale(${1.06 - k * 0.065 + (seam > 0 ? 0.006 : 0)})`,
                opacity: p,
                position: 'relative',
              }}
            >
              <div
                style={{
                  fontFamily: MONO,
                  fontSize: 30,
                  letterSpacing: 2,
                  color: match ? C.accent : C.ink,
                }}
              >
                {code}
              </div>
              <div
                style={{
                  fontFamily: MONO,
                  fontSize: 15,
                  letterSpacing: 3,
                  color: C.faint,
                }}
              >
                {meta}
              </div>
              <div
                style={{
                  position: 'absolute',
                  left: '8%',
                  right: '8%',
                  bottom: -1,
                  height: 2,
                  background: `linear-gradient(90deg, rgba(255,107,61,0) 0%, ${C.accent} 50%, rgba(255,107,61,0) 100%)`,
                  opacity: seam,
                  boxShadow: '0 0 12px rgba(255,107,61,0.7)',
                }}
              />
            </div>
          );
        })}
      </div>

      <div
        style={{
          position: 'absolute',
          left: 90,
          top: 1420,
          opacity: seg(local, 56, 66),
          fontFamily: MONO,
          fontSize: 18,
          letterSpacing: 3,
          color: C.accent,
        }}
      >
        KHỚP 1 DÒNG · OFFSET 12.48s
      </div>

      <Caption text="Hash khớp hàng loạt, lệch cùng một nhịp." opacity={seg(local, 6, 20)} />
    </AbsoluteFill>
  );
};

// ---------- 07 — glitch-cycle ----------

const PHRASES = [
  'LOCKING FINGERPRINT',
  'MATCHING 800 HASHES',
  'NO MELODY MATCH',
  'FINGERPRINT LOCKED',
];
const SLOT = 34;
const MAXCH = Math.max(...PHRASES.map((p) => p.length));
const GLYPHS = 'ABCDEFGHJKLMNPQRSTUVWXYZ0123456789#%&*';
const KF = [1, 0, 0, 0.1, 0, 0, 1];
const KF_LAST = [1, 0, 0, 0.1, 0, 0, 0];

const probAt = (p, last) => {
  const kf = last ? KF_LAST : KF;
  const x = clamp01(p) * (kf.length - 1);
  const i = Math.min(kf.length - 2, Math.floor(x));
  return kf[i] + (kf[i + 1] - kf[i]) * (x - i);
};

const ShotGlitch = ({ local }) => {
  const slot = Math.min(PHRASES.length - 1, Math.floor(local / SLOT));
  const p = (local - slot * SLOT) / SLOT;
  const last = slot === PHRASES.length - 1;
  const g = probAt(clamp01(p), last);
  const phrase = PHRASES[slot];
  const bucket = Math.floor(local / 2);
  const shown = phrase.split('').map((ch, i) => {
    if (ch === ' ') return ' ';
    return rand01(i * 31 + bucket * 17 + slot * 97) < g
      ? GLYPHS[Math.floor(rand01(i * 7 + bucket * 3) * GLYPHS.length)]
      : ch;
  });
  const jitterX = Math.sin(local * 2.3) * g * 10;
  const jitterY = Math.cos(local * 1.9) * g * 4;
  const progress = clamp01(local / (SLOT * PHRASES.length - 10));
  const done = local > SLOT * PHRASES.length - 8;

  return (
    <AbsoluteFill>
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 300,
          textAlign: 'center',
          fontFamily: MONO,
          fontSize: 16,
          letterSpacing: 6,
          color: C.faint,
        }}
      >
        <span style={{ color: done ? C.accent : C.faint }}>●</span> SHAZAM · SYSTEM
      </div>

      <div
        style={{
          position: 'absolute',
          left: 70,
          right: 70,
          top: 760,
          height: 150,
          border: `1px solid ${C.line}`,
          borderRadius: 8,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          transform: `translate(${jitterX}px, ${jitterY}px)`,
          background: 'rgba(255,255,255,0.02)',
        }}
      >
        <div
          style={{
            fontFamily: MONO,
            fontSize: 58,
            letterSpacing: 3,
            color: C.ink,
            whiteSpace: 'pre',
            textShadow:
              g > 0.04
                ? `${-g * 6}px 0 rgba(255,80,60,0.7), ${g * 6}px 0 rgba(80,220,255,0.6)`
                : 'none',
          }}
        >
          {shown.join('')}
        </div>
        <div
          style={{
            position: 'absolute',
            left: 16,
            top: 12,
            fontFamily: MONO,
            fontSize: 13,
            letterSpacing: 3,
            color: C.faint,
          }}
        >
          {done ? 'LOCKED' : `STEP ${slot + 1}/4`}
        </div>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 90,
          right: 90,
          top: 1120,
          height: 4,
          background: 'rgba(242,240,234,0.10)',
          borderRadius: 2,
        }}
      >
        <div
          style={{
            width: `${progress * 100}%`,
            height: 4,
            background: C.accent,
            borderRadius: 2,
            boxShadow: '0 0 14px rgba(255,107,61,0.6)',
          }}
        />
        {[0.25, 0.5, 0.75].map((t) => (
          <div
            key={t}
            style={{
              position: 'absolute',
              left: `${t * 100}%`,
              top: -6,
              width: 2,
              height: 16,
              background: 'rgba(242,240,234,0.25)',
            }}
          />
        ))}
      </div>

      <div
        style={{
          position: 'absolute',
          left: 90,
          right: 90,
          top: 1150,
          display: 'flex',
          justifyContent: 'space-between',
          fontFamily: MONO,
          fontSize: 15,
          letterSpacing: 3,
          color: C.faint,
        }}
      >
        <span>{done ? 'RENDERED' : 'RENDERING'}</span>
        <span>{Math.round(progress * 100)}%</span>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 1290,
          textAlign: 'center',
          opacity: seg(local, 108, 124),
          fontFamily: MONO,
          fontSize: 18,
          letterSpacing: 6,
          color: C.accent,
        }}
      >
        SHAZAM · FINGERPRINT
      </div>

      <Caption text="Nó khớp vân tay, không khớp giai điệu." opacity={seg(local, 8, 24)} />
    </AbsoluteFill>
  );
};

// ---------- timeline ----------

const SHOTS = [
  { from: 0, to: 170, el: ShotVoice },
  { from: 170, to: 340, el: ShotHuman },
  { from: 340, to: 520, el: ShotSpectrum },
  { from: 520, to: 700, el: ShotScope },
  { from: 700, to: 830, el: ShotArc },
  { from: 830, to: 980, el: ShotRows },
  { from: 980, to: 1140, el: ShotTwist },
  { from: 1140, to: 1290, el: ShotGlitch },
];

export const ShazamCards = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const shot = SHOTS.find((s) => frame < s.to) || SHOTS[SHOTS.length - 1];
  const local = frame - shot.from;
  const fade = Math.min(
    interpolate(frame, [shot.from, shot.from + 8], [0, 1], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    }),
    interpolate(frame, [shot.to - 8, shot.to], [1, 0], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    })
  );

  return (
    <AbsoluteFill style={{ backgroundColor: C.bg, overflow: 'hidden' }}>
      <Ground />
      <AbsoluteFill style={{ opacity: fade }}>
        <shot.el local={local} />
      </AbsoluteFill>
      <Scrim />
      <div
        style={{
          position: 'absolute',
          left: 90,
          right: 90,
          bottom: 62,
          height: 2,
          background: 'rgba(242,240,234,0.12)',
        }}
      >
        <div
          style={{
            width: `${(frame / durationInFrames) * 100}%`,
            height: 2,
            background: C.accent,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};
