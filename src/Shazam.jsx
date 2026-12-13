import React from 'react';
import {
  AbsoluteFill,
  useCurrentFrame,
  useVideoConfig,
  interpolate,
  Easing,
} from 'remotion';
import { CELLS, PEAKS, PAIRS, HASHES, GRID } from './shazamData.js';

const C = {
  bg: '#05080c',
  panel: '#071018',
  ink: '#eef4f7',
  dim: '#96acba',
  muted: '#607888',
  cyan: '#2fe6d2',
  deep: '#0e7f84',
  amber: '#ffb03a',
  red: '#ff4d5e',
  line: 'rgba(126,170,188,0.18)',
};

const DISPLAY = '"Segoe UI", "Arial", sans-serif';
const MONO = '"Consolas", "Courier New", monospace';

const clampOpt = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' };
const EASE = Easing.bezier(0.22, 1, 0.36, 1);

const ramp = (f, a, b, easing = EASE) =>
  interpolate(f, [a, b], [0, 1], { ...clampOpt, easing });

const fadeWin = (f, a, b, d = 14) =>
  interpolate(f, [a, a + d, b - d, b], [0, 1, 1, 0], {
    ...clampOpt,
    easing: Easing.inOut(Easing.quad),
  });

const Kicker = ({ children, color = C.cyan, size = 20, style }) => (
  <div
    style={{
      fontFamily: MONO,
      fontSize: size,
      letterSpacing: 7,
      textTransform: 'uppercase',
      color,
      ...style,
    }}
  >
    {children}
  </div>
);

const Head = ({ children, size = 84, color = C.ink, style }) => (
  <div
    style={{
      fontFamily: DISPLAY,
      fontSize: size,
      lineHeight: 1.08,
      fontWeight: 800,
      letterSpacing: -1.2,
      color,
      ...style,
    }}
  >
    {children}
  </div>
);

const Body = ({ children, size = 30, color = C.dim, style }) => (
  <div
    style={{
      fontFamily: DISPLAY,
      fontSize: size,
      lineHeight: 1.5,
      fontWeight: 400,
      color,
      ...style,
    }}
  >
    {children}
  </div>
);

// ---------- shared visuals ----------

const Wave = ({ frame, x, y, w, h, amp = 1, noise = 0, color = C.cyan, speed = 1 }) => {
  const pts = [];
  const N = 150;
  for (let i = 0; i <= N; i++) {
    const t = i / N;
    const tone =
      Math.sin(t * Math.PI * 2 * 3 + frame * 0.07 * speed) * 0.62 +
      Math.sin(t * Math.PI * 2 * 7.3 + frame * 0.045) * 0.24;
    const grit =
      (Math.sin(t * 91.7 + frame * 1.7) + Math.sin(t * 57.1 - frame * 2.3)) * 0.5;
    const v = Math.tanh(tone * amp + grit * noise);
    pts.push(`${(x + t * w).toFixed(1)},${(y + h / 2 + v * h * 0.46).toFixed(1)}`);
  }
  return (
    <polyline
      points={pts.join(' ')}
      fill="none"
      stroke={color}
      strokeWidth={3.2}
      strokeLinecap="round"
      strokeLinejoin="round"
    />
  );
};

const Spectro = ({
  frame,
  x,
  y,
  w,
  h,
  mode = 'song',
  revealAt = null,
  dim = 1,
  peaks = false,
  peakStart = 0,
  pairs = false,
  pairStart = 0,
  pairCount = 8,
}) => {
  const cells = CELLS[mode];
  const cw = w / GRID.cols;
  const ch = h / GRID.rows;
  const reveal = revealAt === null ? 1 : ramp(frame, revealAt, revealAt + 62);

  return (
    <g>
      <rect
        x={x - 8}
        y={y - 8}
        width={w + 16}
        height={h + 16}
        rx={12}
        fill={C.panel}
        stroke={C.line}
      />
      {cells.map((c, i) => {
        const vis =
          revealAt === null
            ? 1
            : Math.max(0, Math.min(1, (reveal * (GRID.cols + 4) - c.c) / 4));
        if (vis <= 0.01) return null;
        const e = c.e * dim;
        return (
          <rect
            key={i}
            x={x + c.c * cw}
            y={y + c.r * ch}
            width={cw + 0.6}
            height={ch + 0.6}
            fill={
              e > 0.75
                ? '#effffc'
                : e > 0.5
                  ? '#8ef7e8'
                  : e > 0.28
                    ? '#33e2d0'
                    : '#1a7c83'
            }
            opacity={Math.min(1, Math.max(0, e - 0.03) * 1.6) * vis}
          />
        );
      })}

      {peaks &&
        PEAKS[mode].map((p, i) => {
          const k = ramp(frame, peakStart + i * 3, peakStart + i * 3 + 16);
          if (k <= 0.01) return null;
          const px = x + (p.c + 0.5) * cw;
          const py = y + (p.r + 0.5) * ch;
          const s = 1 - Math.pow(1 - k, 3);
          return (
            <g key={i} opacity={k}>
              <circle
                cx={px}
                cy={py}
                r={5 + 11 * s}
                fill="none"
                stroke={C.amber}
                strokeWidth={1.6}
                opacity={0.5 * (1 - s * 0.55)}
              />
              <circle cx={px} cy={py} r={2.4 + 2.6 * s} fill={C.amber} />
            </g>
          );
        })}

      {pairs &&
        PAIRS[mode].slice(0, pairCount).map((pair, i) => {
          const k = ramp(frame, pairStart + i * 4, pairStart + i * 4 + 18);
          if (k <= 0.01) return null;
          const x1 = x + (pair.a.c + 0.5) * cw;
          const y1 = y + (pair.a.r + 0.5) * ch;
          const x2 = x + (pair.b.c + 0.5) * cw;
          const y2 = y + (pair.b.r + 0.5) * ch;
          const len = Math.hypot(x2 - x1, y2 - y1);
          return (
            <g key={i}>
              <line
                x1={x1}
                y1={y1}
                x2={x2}
                y2={y2}
                stroke={C.amber}
                strokeWidth={1.7}
                strokeDasharray={len}
                strokeDashoffset={len * (1 - k)}
                opacity={0.85 * k}
              />
              <circle cx={x1} cy={y1} r={3} fill={C.amber} opacity={k} />
              <circle cx={x2} cy={y2} r={3} fill="#ffe3ad" opacity={k} />
            </g>
          );
        })}
    </g>
  );
};

const Phone = ({ frame, x, y, w = 300, h = 520 }) => {
  const pulse = 0.5 + 0.5 * Math.sin(frame * 0.13);
  const cx = x + w / 2;
  const cy = y + h * 0.46;
  const bars = Array.from({ length: 18 }, (_, i) => {
    const v = Math.abs(Math.sin(frame * 0.11 + i * 0.72));
    return 0.18 + v * 0.82;
  });
  return (
    <g>
      <rect
        x={x}
        y={y}
        width={w}
        height={h}
        rx={42}
        fill="#080f16"
        stroke="rgba(47,230,210,0.34)"
        strokeWidth={2.4}
      />
      <rect
        x={x + 16}
        y={y + 16}
        width={w - 32}
        height={h - 32}
        rx={30}
        fill="none"
        stroke="rgba(126,170,188,0.12)"
      />
      {[0, 1, 2].map((i) => (
        <circle
          key={i}
          cx={cx}
          cy={cy}
          r={96 + i * 26 + pulse * (6 + i * 5)}
          fill="none"
          stroke={C.cyan}
          strokeWidth={1.4}
          opacity={(0.34 - i * 0.09) * (0.55 + pulse * 0.45)}
        />
      ))}
      <circle cx={cx} cy={cy} r={86} fill="rgba(47,230,210,0.08)" stroke={C.cyan} strokeWidth={2} />
      {bars.map((v, i) => {
        const bh = 26 + v * 62;
        const bx = cx - 54 + i * 6.2;
        return (
          <rect
            key={i}
            x={bx}
            y={cy - bh / 2}
            width={3.4}
            height={bh}
            rx={1.7}
            fill={i % 4 === 0 ? '#dbfff8' : C.cyan}
            opacity={0.85}
          />
        );
      })}
      <text
        x={cx}
        y={cy + 148}
        textAnchor="middle"
        fontFamily={MONO}
        fontSize={15}
        letterSpacing={5}
        fill={C.dim}
      >
        LISTENING
      </text>
      <text
        x={cx}
        y={cy + 182}
        textAnchor="middle"
        fontFamily={MONO}
        fontSize={26}
        fill={C.cyan}
      >
        00:0{Math.min(9, Math.floor((frame / 30) % 9))}
      </text>
    </g>
  );
};

const NoiseTicks = ({ frame, x, y, w, h, n = 14, side = 1 }) => (
  <g opacity={0.5}>
    {Array.from({ length: n }, (_, i) => {
      const v = Math.abs(Math.sin(frame * 0.17 + i * 1.9));
      const bh = 12 + v * 74;
      return (
        <rect
          key={i}
          x={x + side * (i * 22)}
          y={y + (h - bh) / 2}
          width={4}
          height={bh}
          rx={2}
          fill={C.muted}
          opacity={0.25 + v * 0.45}
        />
      );
    })}
  </g>
);

const HashChip = ({ x, y, w, h, text, k, glow = false, size = 19 }) => (
  <g opacity={k} transform={`translate(0 ${(1 - k) * 14})`}>
    <rect
      x={x}
      y={y}
      width={w}
      height={h}
      rx={6}
      fill={glow ? 'rgba(47,230,210,0.14)' : 'rgba(126,170,188,0.06)'}
      stroke={glow ? 'rgba(47,230,210,0.55)' : 'rgba(126,170,188,0.16)'}
    />
    <text
      x={x + 12}
      y={y + h / 2 + 6.5}
      fontFamily={MONO}
      fontSize={size}
      letterSpacing={1.6}
      fill={glow ? '#c9fff6' : C.dim}
    >
      {text}
    </text>
  </g>
);

// ---------- scenes ----------

const Hook = ({ f }) => (
  <>
    <div style={{ position: 'absolute', left: 84, top: 236 }}>
      <Kicker>2 giây · giữa quán ồn</Kicker>
      <Head size={84} style={{ marginTop: 20, maxWidth: 900 }}>
        2 giây giữa quán ồn.
      </Head>
      <Head size={84} color={C.cyan} style={{ marginTop: 6 }}>
        Sao biết đúng bài?
      </Head>
    </div>
    <svg width={1080} height={1920} style={{ position: 'absolute', inset: 0 }}>
      <NoiseTicks frame={f} x={20} y={700} w={260} h={190} side={1} />
      <NoiseTicks frame={f} x={1000} y={700} w={260} h={190} side={-1} />
      <Phone frame={f} x={390} y={640} />
      <text
        x={540}
        y={1268}
        textAnchor="middle"
        fontFamily={MONO}
        fontSize={19}
        letterSpacing={5}
        fill={C.muted}
      >
        90 dB · LY CỐC · TIẾNG NGƯỜI
      </text>
    </svg>
  </>
);

const Problem = ({ f }) => {
  const strike = ramp(f, 44, 62);
  const noise = ramp(f, 34, 74);
  return (
    <>
      <div style={{ position: 'absolute', left: 84, top: 300 }}>
        <Kicker>Tai người</Kicker>
        <Head size={82} style={{ marginTop: 18 }}>
          Tai bạn nghe
        </Head>
        <div style={{ position: 'relative', display: 'inline-block' }}>
          <Head size={82} color={C.cyan}>giai điệu.</Head>
          <div
            style={{
              position: 'absolute',
              left: -8,
              top: '56%',
              height: 8,
              width: `${strike * 104}%`,
              background: C.amber,
              borderRadius: 4,
              opacity: strike,
            }}
          />
        </div>
      </div>
      <svg width={1080} height={1920} style={{ position: 'absolute', inset: 0 }}>
        <Wave frame={f} x={84} y={760} w={912} h={320} amp={0.9} noise={noise * 1.4} />
        <line x1={84} y1={920} x2={996} y2={920} stroke={C.line} />
        <text x={84} y={1170} fontFamily={MONO} fontSize={18} letterSpacing={5} fill={C.muted}>
          CAO ĐỘ · NHỊP · HÒA ÂM
        </text>
      </svg>
      <div
        style={{
          position: 'absolute',
          left: 84,
          top: 1215,
          opacity: ramp(f, 62, 82),
        }}
      >
        <Head size={62} color={C.ink}>
          Shazam thì không.
        </Head>
      </div>
    </>
  );
};

const SpecScene = ({ f }) => {
  const cw = 872 / GRID.cols;
  const ch = 640 / GRID.rows;
  const p = PEAKS.song[5];
  const px = 104 + (p.c + 0.5) * cw;
  const py = 500 + (p.r + 0.5) * ch;
  return (
    <>
      <div style={{ position: 'absolute', left: 84, top: 246 }}>
        <Kicker>Bước 1</Kicker>
        <Head size={76} style={{ marginTop: 16 }}>
          Nó vẽ phổ tần số.
        </Head>
      </div>
      <svg width={1080} height={1920} style={{ position: 'absolute', inset: 0 }}>
        <Spectro frame={f} x={104} y={500} w={872} h={640} revealAt={10} />
        <text
          x={80}
          y={820}
          transform="rotate(-90 80 820)"
          textAnchor="middle"
          fontFamily={MONO}
          fontSize={18}
          letterSpacing={6}
          fill={C.muted}
        >
          TẦN SỐ
        </text>
        <text
          x={540}
          y={1196}
          textAnchor="middle"
          fontFamily={MONO}
          fontSize={18}
          letterSpacing={6}
          fill={C.muted}
        >
          THỜI GIAN
        </text>
        <text x={84} y={1280} fontFamily={MONO} fontSize={17} letterSpacing={5} fill={C.muted}>
          MỖI CỘT ≈ 43ms · 28 DẢI TẦN SỐ
        </text>
        <g opacity={ramp(f, 76, 96)}>
          <circle cx={px} cy={py} r={14} fill="none" stroke={C.amber} strokeWidth={2} />
          <line x1={px + 10} y1={py - 10} x2={880} y2={452} stroke={C.amber} strokeWidth={1.3} opacity={0.65} />
          <text x={996} y={446} textAnchor="end" fontFamily={MONO} fontSize={17} letterSpacing={3} fill={C.amber}>
            1 ĐỈNH = 1 TẦN SỐ
          </text>
        </g>
      </svg>
    </>
  );
};

const PeaksScene = ({ f }) => (
  <>
    <div style={{ position: 'absolute', left: 84, top: 246 }}>
      <Kicker>Bước 2</Kicker>
      <Head size={76} style={{ marginTop: 16 }}>
        Chỉ giữ các đỉnh.
      </Head>
    </div>
    <svg width={1080} height={1920} style={{ position: 'absolute', inset: 0 }}>
      <Spectro frame={f} x={104} y={500} w={872} h={640} dim={0.5} peaks peakStart={20} />
      <text x={996} y={474} textAnchor="end" fontFamily={MONO} fontSize={18} letterSpacing={5} fill={C.amber} opacity={ramp(f, 60, 80)}>
        22 ĐỈNH / 2 GIÂY
      </text>
      <text x={104} y={1196} fontFamily={MONO} fontSize={18} letterSpacing={5} fill={C.muted}>
        ĐIỂM MẠNH NHẤT TRONG VÙNG LÂN CẬN
      </text>
      <g opacity={ramp(f, 86, 108)}>
        <text x={84} y={1330} fontFamily={MONO} fontSize={17} letterSpacing={5} fill={C.amber}>
          SAU KHI LỌC
        </text>
        <text x={84} y={1470} fontFamily={DISPLAY} fontWeight={800} fontSize={100} fill={C.cyan}>
          22
        </text>
        <text x={252} y={1424} fontFamily={DISPLAY} fontSize={27} fill={C.dim}>
          đỉnh giữ lại
        </text>
        <text x={252} y={1468} fontFamily={DISPLAY} fontSize={27} fill={C.muted}>
          trên 1 288 ô phổ
        </text>
      </g>
    </svg>
  </>
);

const PairsScene = ({ f }) => (
  <>
    <div style={{ position: 'absolute', left: 84, top: 240 }}>
      <Kicker>Bước 3</Kicker>
      <Head size={70} style={{ marginTop: 14 }}>
        Ghép đỉnh thành cặp.
      </Head>
    </div>
    <svg width={1080} height={1920} style={{ position: 'absolute', inset: 0 }}>
      <Spectro
        frame={f}
        x={84}
        y={400}
        w={600}
        h={600}
        dim={0.62}
        peaks
        peakStart={0}
        pairs
        pairStart={18}
        pairCount={7}
      />
      <text x={742} y={424} fontFamily={MONO} fontSize={17} letterSpacing={5} fill={C.cyan}>
        VÂN TAY
      </text>
      {HASHES.song.slice(0, 8).map((h, i) => (
        <HashChip
          key={h + i}
          x={742}
          y={446 + i * 62}
          w={252}
          h={48}
          text={h}
          k={ramp(f, 30 + i * 6, 46 + i * 6)}
          glow={i === 2}
        />
      ))}
      <g opacity={ramp(f, 96, 118)}>
        <text x={84} y={1100} fontFamily={MONO} fontSize={22} letterSpacing={2} fill={C.dim}>
          (f₁, f₂, Δt)
        </text>
        <text x={300} y={1100} fontFamily={MONO} fontSize={22} letterSpacing={2} fill={C.amber}>
          →
        </text>
        <text x={350} y={1100} fontFamily={MONO} fontSize={22} letterSpacing={2} fill={C.cyan}>
          0x9F3A2C41
        </text>
      </g>
      <g opacity={ramp(f, 120, 142)}>
        <text x={84} y={1340} fontFamily={DISPLAY} fontWeight={800} fontSize={92} fill={C.cyan}>
          ≈ 800
        </text>
        <text x={372} y={1332} fontFamily={DISPLAY} fontSize={27} fill={C.dim}>
          hash / bài
        </text>
      </g>
    </svg>
  </>
);

const DbScene = ({ f }) => {
  const cols = 11;
  const rows = 14;
  const px = 470;
  const py = 476;
  const pw = 470;
  const ph = 510;
  const cw = pw / cols;
  const ch = ph / rows;
  const lineK = ramp(f, 84, 120);
  const offset = (12.48 * ramp(f, 86, 126)).toFixed(2);

  return (
    <>
      <div style={{ position: 'absolute', left: 84, top: 246 }}>
        <Kicker>Bước 4</Kicker>
        <Head size={72} style={{ marginTop: 14 }}>
          Tra hàng triệu hash.
        </Head>
      </div>
      <svg width={1080} height={1920} style={{ position: 'absolute', inset: 0 }}>
        <text x={84} y={456} fontFamily={MONO} fontSize={17} letterSpacing={5} fill={C.cyan}>
          TRUY VẤN
        </text>
        {HASHES.song.slice(0, 8).map((h, i) => (
          <HashChip
            key={h + i}
            x={84}
            y={474 + i * 58}
            w={296}
            h={46}
            text={h}
            k={ramp(f, 6 + i * 4, 20 + i * 4)}
            glow={i < 6}
          />
        ))}

        <text x={470} y={456} fontFamily={MONO} fontSize={17} letterSpacing={5} fill={C.cyan}>
          DATABASE
        </text>
        <rect x={px - 8} y={py - 8} width={pw + 16} height={ph + 16} rx={10} fill={C.panel} stroke={C.line} />
        {Array.from({ length: rows * cols }, (_, i) => {
          const r = Math.floor(i / cols);
          const c = i % cols;
          const match = r === c + 2;
          const k = ramp(f, 12 + ((i * 7) % 30) * 0.9, 26 + ((i * 7) % 30) * 0.9);
          return (
            <rect
              key={i}
              x={px + c * cw + 2}
              y={py + r * ch + 2}
              width={cw - 4}
              height={ch - 4}
              rx={2}
              fill={match ? 'rgba(47,230,210,0.30)' : 'rgba(126,170,188,0.09)'}
              opacity={(match ? 0.35 + 0.65 * lineK : 1) * k}
            />
          );
        })}
        <line
          x1={px + 1.5 * cw}
          y1={py + 3.5 * ch}
          x2={px + 7.5 * cw}
          y2={py + 9.5 * ch}
          stroke="#dbfff8"
          strokeWidth={2.4}
          strokeDasharray={900}
          strokeDashoffset={900 * (1 - lineK)}
          opacity={0.9}
        />
        <g opacity={ramp(f, 96, 116)}>
          <text x={470} y={1062} fontFamily={MONO} fontSize={21} letterSpacing={2} fill={C.cyan}>
            KHỚP 06/08 · OFFSET {offset}s
          </text>
          <text x={470} y={1108} fontFamily={MONO} fontSize={17} letterSpacing={4} fill={C.muted}>
            CÙNG ĐỘ LỆCH → ĐÚNG BÀI
          </text>
        </g>
        <g opacity={ramp(f, 110, 132)}>
          <text x={84} y={1300} fontFamily={DISPLAY} fontWeight={800} fontSize={64} fill={C.cyan}>
            ĐÚNG BÀI
          </text>
          <text x={84} y={1348} fontFamily={MONO} fontSize={17} letterSpacing={4} fill={C.muted}>
            1 TRONG HÀNG TRIỆU · 12.48s
          </text>
        </g>
      </svg>
    </>
  );
};

const TwistScene = ({ f }) => {
  const stamp = ramp(f, 62, 78);
  return (
    <>
      <div style={{ position: 'absolute', left: 84, top: 240 }}>
        <Kicker color={C.amber}>Twist</Kicker>
        <Head size={68} style={{ marginTop: 14 }}>
          Bạn hát lại đúng bài.
        </Head>
      </div>
      <svg width={1080} height={1920} style={{ position: 'absolute', inset: 0 }}>
        <text x={84} y={452} fontFamily={MONO} fontSize={16} letterSpacing={5} fill={C.cyan}>
          BẢN GỐC
        </text>
        <Spectro frame={f} x={84} y={470} w={430} h={300} dim={0.8} />
        <text x={566} y={452} fontFamily={MONO} fontSize={16} letterSpacing={5} fill={C.amber}>
          GIỌNG BẠN
        </text>
        <Spectro frame={f} x={566} y={470} w={430} h={300} mode="hum" dim={0.9} />
        <text x={84} y={826} fontFamily={MONO} fontSize={19} letterSpacing={3} fill={C.cyan}>
          6/8 KHỚP
        </text>
        <text x={566} y={826} fontFamily={MONO} fontSize={19} letterSpacing={3} fill={C.red}>
          0/8 KHỚP
        </text>
        <text x={84} y={876} fontFamily={MONO} fontSize={15} letterSpacing={4} fill={C.muted}>
          HÒA ÂM · TRỐNG · ĐÚNG CAO ĐỘ
        </text>
        <text x={566} y={876} fontFamily={MONO} fontSize={15} letterSpacing={4} fill={C.muted}>
          1 CAO ĐỘ · KHÔNG HÒA ÂM
        </text>
        <g opacity={stamp} transform={`translate(540 1010) scale(${1.15 - stamp * 0.15}) rotate(-3)`}>
          <rect x={-260} y={-52} width={520} height={104} rx={8} fill="rgba(255,77,94,0.10)" stroke={C.red} strokeWidth={3} />
          <text x={0} y={14} textAnchor="middle" fontFamily={MONO} fontSize={44} letterSpacing={8} fill={C.red}>
            0 KHỚP
          </text>
        </g>
        <g opacity={ramp(f, 84, 104)}>
          <text x={540} y={1126} textAnchor="middle" fontFamily={MONO} fontSize={18} letterSpacing={5} fill={C.muted}>
            10 HASH · 0 KẾT QUẢ
          </text>
          <text x={540} y={1226} textAnchor="middle" fontFamily={DISPLAY} fontWeight={800} fontSize={52} fill={C.ink}>
            Không phải cùng một vân tay.
          </text>
        </g>
      </svg>
    </>
  );
};

const Payoff = ({ f }) => {
  const card = ramp(f, 78, 104);
  return (
    <>
      <div style={{ position: 'absolute', left: 84, top: 560, opacity: 1 - card }}>
        <Head size={64} color={C.dim}>
          Nó không nhận ra bài hát.
        </Head>
        <Head size={72} color={C.cyan} style={{ marginTop: 18 }}>
          Nó nhận ra bản thu.
        </Head>
        <Body size={28} style={{ marginTop: 26, maxWidth: 760 }}>
          Cùng một bài, khác bản ghi — khác vân tay.
        </Body>
      </div>
      <svg
        width={1080}
        height={1920}
        style={{ position: 'absolute', inset: 0, opacity: card * 0.14 }}
      >
        <Spectro frame={f} x={-40} y={430} w={1160} h={980} dim={0.95} />
      </svg>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          opacity: card,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          transform: `translateY(${(1 - card) * 20}px)`,
        }}
      >
        <Kicker>Tần số · đỉnh · cặp · hash</Kicker>
        <div
          style={{
            fontFamily: DISPLAY,
            fontWeight: 800,
            fontSize: 132,
            letterSpacing: 4,
            color: C.ink,
            marginTop: 26,
            textShadow: '0 0 70px rgba(47,230,210,0.35)',
          }}
        >
          SHAZAM
        </div>
        <div
          style={{
            width: 160,
            height: 3,
            background: C.cyan,
            marginTop: 26,
            opacity: 0.8,
          }}
        />
        <Body size={32} color={C.dim} style={{ marginTop: 30, textAlign: 'center' }}>
          2 giây. 1 vân tay. 0 giai điệu.
        </Body>
      </div>
    </>
  );
};

// ---------- frame ----------

const SCENES = [
  { from: 0, to: 105, no: '01', label: 'HOOK' },
  { from: 105, to: 225, no: '02', label: 'TAI NGƯỜI' },
  { from: 225, to: 405, no: '03', label: 'PHỔ' },
  { from: 405, to: 585, no: '04', label: 'ĐỈNH' },
  { from: 585, to: 795, no: '05', label: 'HASH' },
  { from: 795, to: 1005, no: '06', label: 'TRA CỨU' },
  { from: 1005, to: 1185, no: '07', label: 'TWIST' },
  { from: 1185, to: 1350, no: '08', label: 'KẾT' },
];

const CAPTIONS = [
  { from: 12, to: 100, kicker: 'Shazam', line: '2 giây giữa quán ồn 90 dB — vẫn gọi đúng tên bài.' },
  { from: 114, to: 220, kicker: 'Vì sao khó', line: 'Tai bạn bám vào giai điệu. Giai điệu là thứ đầu tiên bị tiếng ồn nuốt mất.' },
  { from: 238, to: 400, kicker: 'Bước 1', line: '2 giây audio thành một tấm ảnh phổ: ngang là thời gian, dọc là tần số, sáng là năng lượng.' },
  { from: 418, to: 580, kicker: 'Bước 2', line: 'Mỗi giây giữ vài chục đỉnh — điểm mạnh nhất quanh nó. Tiếng ồn không tạo được đỉnh bền.' },
  { from: 598, to: 790, kicker: 'Bước 3', line: '(tần số 1, tần số 2, Δt) → một mã hash. Một bài hát = hàng trăm hash.' },
  { from: 808, to: 1000, kicker: 'Bước 4', line: 'Khớp nhiều hash và lệch cùng một khoảng thời gian → đúng bài. Khớp lẻ tẻ thì loại.' },
  { from: 1018, to: 1180, kicker: 'Twist', line: 'Không trống, không hòa âm, cao độ lệch — phổ của bạn là một hình khác.' },
  { from: 1198, to: 1344, kicker: 'Kết', line: 'Shazam không hiểu bài hát. Nó khớp hình dạng phổ của bản thu.' },
];

const Progress = ({ frame, total }) => (
  <div style={{ position: 'absolute', left: 84, right: 84, bottom: 92 }}>
    <div style={{ height: 3, background: 'rgba(126,170,188,0.16)', position: 'relative' }}>
      <div
        style={{
          position: 'absolute',
          left: 0,
          top: 0,
          height: 3,
          width: `${(frame / total) * 100}%`,
          background: C.cyan,
        }}
      />
    </div>
  </div>
);

const Caption = ({ frame, item }) => {
  const o = fadeWin(frame, item.from, item.to, 10);
  if (o <= 0.001) return null;
  const y = interpolate(frame, [item.from, item.from + 18], [18, 0], {
    ...clampOpt,
    easing: Easing.out(Easing.cubic),
  });
  return (
    <div
      style={{
        position: 'absolute',
        left: 84,
        bottom: 150,
        width: 912,
        opacity: o,
        transform: `translateY(${y}px)`,
      }}
    >
      <div
        style={{
          fontFamily: MONO,
          fontSize: 17,
          letterSpacing: 6,
          textTransform: 'uppercase',
          color: C.cyan,
          marginBottom: 12,
        }}
      >
        {item.kicker}
      </div>
      <div
        style={{
          fontFamily: DISPLAY,
          fontSize: 31,
          lineHeight: 1.42,
          color: C.ink,
          fontWeight: 400,
          maxWidth: 912,
        }}
      >
        {item.line}
      </div>
    </div>
  );
};

export const Shazam = () => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const scene = SCENES.find((s) => frame < s.to) || SCENES[SCENES.length - 1];
  const sec = Math.floor(frame / fps);
  const ff = frame % fps;

  return (
    <AbsoluteFill style={{ backgroundColor: C.bg, overflow: 'hidden' }}>
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(ellipse at 50% 38%, rgba(18,52,60,0.55) 0%, rgba(5,8,12,0) 62%)',
        }}
      />
      <AbsoluteFill
        style={{
          background:
            'repeating-linear-gradient(0deg, rgba(126,170,188,0.035) 0px, rgba(126,170,188,0.035) 1px, transparent 1px, transparent 4px)',
        }}
      />

      {/* header */}
      <div
        style={{
          position: 'absolute',
          left: 84,
          right: 84,
          top: 92,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
          <div style={{ width: 3, height: 38, background: C.cyan }} />
          <div>
            <Kicker size={16} color={C.muted}>
              SHAZAM · FINGERPRINT
            </Kicker>
            <div
              style={{
                fontFamily: MONO,
                fontSize: 15,
                letterSpacing: 4,
                color: C.dim,
                marginTop: 6,
              }}
            >
              {scene.no} / 08 · {scene.label}
            </div>
          </div>
        </div>
        <div style={{ fontFamily: MONO, fontSize: 15, letterSpacing: 3, color: C.muted }}>
          00:{String(sec).padStart(2, '0')}:{String(ff).padStart(2, '0')}
        </div>
      </div>
      <div
        style={{
          position: 'absolute',
          left: 84,
          right: 84,
          top: 166,
          height: 1,
          background: C.line,
        }}
      />

      <div style={{ position: 'absolute', inset: 0, opacity: fadeWin(frame, 0, 105) }}>
        <Hook f={frame} />
      </div>
      <div style={{ position: 'absolute', inset: 0, opacity: fadeWin(frame, 105, 225) }}>
        <Problem f={frame - 105} />
      </div>
      <div style={{ position: 'absolute', inset: 0, opacity: fadeWin(frame, 225, 405) }}>
        <SpecScene f={frame - 225} />
      </div>
      <div style={{ position: 'absolute', inset: 0, opacity: fadeWin(frame, 405, 585) }}>
        <PeaksScene f={frame - 405} />
      </div>
      <div style={{ position: 'absolute', inset: 0, opacity: fadeWin(frame, 585, 795) }}>
        <PairsScene f={frame - 585} />
      </div>
      <div style={{ position: 'absolute', inset: 0, opacity: fadeWin(frame, 795, 1005) }}>
        <DbScene f={frame - 795} />
      </div>
      <div style={{ position: 'absolute', inset: 0, opacity: fadeWin(frame, 1005, 1185) }}>
        <TwistScene f={frame - 1005} />
      </div>
      <div style={{ position: 'absolute', inset: 0, opacity: fadeWin(frame, 1185, 1350) }}>
        <Payoff f={frame - 1185} />
      </div>

      {CAPTIONS.map((item, i) => (
        <Caption key={i} frame={frame} item={item} />
      ))}

      <Progress frame={frame} total={durationInFrames} />
    </AbsoluteFill>
  );
};
