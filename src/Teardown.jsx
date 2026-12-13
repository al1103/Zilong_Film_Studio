import React, { useMemo } from 'react';
import {
  AbsoluteFill,
  useCurrentFrame,
  useVideoConfig,
  interpolate,
  Easing,
} from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { CELLS, PEAKS, HASHES, GRID } from './shazamData.js';

const C = {
  ink: '#f1efe9',
  dim: 'rgba(241,239,233,0.62)',
  accent: '#ff6b3d',
  steel: '#1b1e22',
};

const SANS = '"Segoe UI", "Arial", sans-serif';
const MONO = '"Consolas", "Courier New", monospace';

// ---------- timing ----------

const DURATION = 1200;

const clamp01 = (v) => Math.max(0, Math.min(1, v));
const seg = (f, a, b) => clamp01((f - a) / (b - a));
const inOut = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);

const openAt = (f) => inOut(seg(f, 120, 320));
const explodeAt = (f) => openAt(f) * (1 - inOut(seg(f, 1080, 1170)));

// ---------- camera ----------

const CAM = [
  { f: 0, p: [0.8, 4.6, 10.8], t: [0, 2.0, 0], fov: 32 },
  { f: 120, p: [3.4, 5.6, 10.8], t: [0, 2.2, 0], fov: 32 },
  { f: 260, p: [6.4, 7.6, 13.2], t: [0, 3.2, 0], fov: 35 },
  { f: 400, p: [4.8, 7.2, 12.2], t: [0, 3.2, 0], fov: 35 },
  { f: 500, p: [1.9, 7.0, 7.4], t: [0, 3.9, 0], fov: 31 },
  { f: 590, p: [0.8, 6.2, 6.0], t: [0, 3.86, 0], fov: 30 },
  { f: 700, p: [-0.9, 5.3, 4.4], t: [0, 3.17, 0], fov: 30 },
  { f: 810, p: [-4.6, 6.8, 10.5], t: [0, 2.8, 0], fov: 32 },
  { f: 920, p: [2.8, 7.4, 12.4], t: [0.3, 3.4, 0], fov: 34 },
  { f: 1040, p: [3.2, 7.4, 12.8], t: [0, 3.2, 0], fov: 34 },
  { f: 1130, p: [1.7, 5.5, 10.2], t: [0, 2.7, 0], fov: 34 },
  { f: 1200, p: [0.7, 5.0, 9.6], t: [0, 2.1, 0], fov: 44 },
];

const camAt = (frame) => {
  let i = 0;
  while (i < CAM.length - 2 && frame > CAM[i + 1].f) i++;
  const a = CAM[i];
  const b = CAM[i + 1];
  const k = inOut(seg(frame, a.f, b.f));
  const mix = (u, v) => u + (v - u) * k;
  return {
    p: [mix(a.p[0], b.p[0]), mix(a.p[1], b.p[1]), mix(a.p[2], b.p[2])],
    t: [mix(a.t[0], b.t[0]), mix(a.t[1], b.t[1]), mix(a.t[2], b.t[2])],
    fov: mix(a.fov, b.fov),
  };
};

// ---------- layer stack ----------

const LAYERS = [
  { id: 'shell', no: '01', name: 'VỎ MÁY', spec: 'mô hình khái niệm' },
  { id: 'screen', no: '02', name: 'MÀN HÌNH', spec: 'đang nhận tín hiệu' },
  { id: 'audio', no: '03', name: 'ÂM THANH', spec: 'dạng sóng đã lấy mẫu' },
  { id: 'spectro', no: '04', name: 'PHỔ', spec: 'thời gian × tần số' },
  { id: 'peaks', no: '05', name: 'ĐỈNH', spec: 'các đỉnh nổi bật' },
  { id: 'hash', no: '06', name: 'HASH', spec: 'cặp tần số · Δt' },
  { id: 'db', no: '07', name: 'DATABASE', spec: 'đối chiếu vân tay' },
];

const CLOSED_Y = [2.21, 2.14, 2.07, 2.0, 1.93, 1.86, 1.79];
const GAP = 0.62;

const layerProgress = (i, f) => {
  const e = explodeAt(f);
  const delay = i * 0.035;
  return inOut(clamp01((e - delay) / (1 - 6 * 0.035)));
};

const layerY = (i, f) => CLOSED_Y[i] + (6 - i) * GAP * layerProgress(i, f);

// ---------- textures ----------

const canvasOf = (w, h) => {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return c;
};

const lerp = (a, b, t) => a + (b - a) * t;

const rampColor = (e) => {
  const stops = [
    [0.0, [22, 26, 32]],
    [0.3, [66, 72, 80]],
    [0.62, [148, 155, 163]],
    [1.0, [241, 239, 233]],
  ];
  let i = 0;
  while (i < stops.length - 2 && e > stops[i + 1][0]) i++;
  const [a, ca] = stops[i];
  const [b, cb] = stops[i + 1];
  const k = clamp01((e - a) / (b - a));
  return `rgb(${Math.round(lerp(ca[0], cb[0], k))},${Math.round(
    lerp(ca[1], cb[1], k)
  )},${Math.round(lerp(ca[2], cb[2], k))})`;
};

const spectroCanvas = (mode, dim, withPeaks) => {
  const W = 920;
  const H = 600;
  const c = canvasOf(W, H);
  const g = c.getContext('2d');
  g.fillStyle = '#171b20';
  g.fillRect(0, 0, W, H);
  const cw = W / GRID.cols;
  const ch = H / GRID.rows;
  for (const cell of CELLS[mode]) {
    g.fillStyle = rampColor(Math.min(1, cell.e * dim));
    g.fillRect(cell.c * cw, cell.r * ch, cw + 0.6, ch + 0.6);
  }
  g.strokeStyle = 'rgba(241,239,233,0.10)';
  g.lineWidth = 1;
  for (let cIdx = 0; cIdx <= GRID.cols; cIdx += 6) {
    g.beginPath();
    g.moveTo(cIdx * cw, 0);
    g.lineTo(cIdx * cw, H);
    g.stroke();
  }
  for (let rIdx = 0; rIdx <= GRID.rows; rIdx += 5) {
    g.beginPath();
    g.moveTo(0, rIdx * ch);
    g.lineTo(W, rIdx * ch);
    g.stroke();
  }
  if (withPeaks) {
    for (const p of PEAKS[mode]) {
      const x = (p.c + 0.5) * cw;
      const y = (p.r + 0.5) * ch;
      g.strokeStyle = 'rgba(255,107,61,0.55)';
      g.lineWidth = 2;
      g.beginPath();
      g.arc(x, y, 9, 0, Math.PI * 2);
      g.stroke();
      g.fillStyle = '#ff6b3d';
      g.beginPath();
      g.arc(x, y, 4, 0, Math.PI * 2);
      g.fill();
    }
  }
  return c;
};

const audioCanvas = () => {
  const W = 920;
  const H = 600;
  const c = canvasOf(W, H);
  const g = c.getContext('2d');
  g.fillStyle = '#171b20';
  g.fillRect(0, 0, W, H);
  g.strokeStyle = 'rgba(241,239,233,0.16)';
  g.lineWidth = 1;
  g.beginPath();
  g.moveTo(0, H / 2);
  g.lineTo(W, H / 2);
  g.stroke();
  g.strokeStyle = '#f1efe9';
  g.lineWidth = 2.4;
  g.shadowColor = 'rgba(241,239,233,0.55)';
  g.shadowBlur = 14;
  g.beginPath();
  for (let i = 0; i <= 300; i++) {
    const t = i / 300;
    const v =
      (Math.sin(t * Math.PI * 2 * 3) * 0.62 + Math.sin(t * Math.PI * 2 * 7.3) * 0.24) *
      0.62;
    const x = t * W;
    const y = H / 2 + v * H * 0.38;
    if (i === 0) g.moveTo(x, y);
    else g.lineTo(x, y);
  }
  g.stroke();
  return c;
};

const hashCanvas = () => {
  const W = 920;
  const H = 600;
  const c = canvasOf(W, H);
  const g = c.getContext('2d');
  g.fillStyle = '#171b20';
  g.fillRect(0, 0, W, H);
  g.font = '15px "Consolas", monospace';
  g.fillStyle = 'rgba(241,239,233,0.34)';
  g.fillText('HASH', 38, 44);
  g.font = '34px "Consolas", monospace';
  HASHES.song.slice(0, 10).forEach((h, i) => {
    const y = 112 + i * 49;
    g.fillStyle = 'rgba(241,239,233,0.28)';
    g.font = '18px "Consolas", monospace';
    g.fillText(String(i + 1).padStart(2, '0'), 38, y);
    g.fillStyle = i === 2 ? '#ff6b3d' : '#f1efe9';
    g.font = '34px "Consolas", monospace';
    g.fillText(h, 92, y);
  });
  return c;
};

const dbCanvas = () => {
  const W = 920;
  const H = 600;
  const c = canvasOf(W, H);
  const g = c.getContext('2d');
  g.fillStyle = '#171b20';
  g.fillRect(0, 0, W, H);
  const cols = 22;
  const rows = 14;
  const cw = W / cols;
  const ch = H / rows;
  for (let r = 0; r < rows; r++) {
    for (let col = 0; col < cols; col++) {
      const match = r === col - 3;
      g.fillStyle = match ? 'rgba(255,107,61,0.42)' : 'rgba(241,239,233,0.07)';
      g.fillRect(col * cw + 3, r * ch + 3, cw - 6, ch - 6);
    }
  }
  g.strokeStyle = '#ff6b3d';
  g.lineWidth = 2.4;
  g.beginPath();
  g.moveTo(3 * cw + cw / 2, 0.5 * ch);
  g.lineTo(15 * cw + cw / 2, 11.5 * ch);
  g.stroke();
  return c;
};

const screenCanvas = () => {
  const W = 920;
  const H = 600;
  const c = canvasOf(W, H);
  const g = c.getContext('2d');
  g.fillStyle = '#0a0c0f';
  g.fillRect(0, 0, W, H);
  const cx = W / 2;
  const cy = H / 2;
  g.strokeStyle = 'rgba(241,239,233,0.75)';
  g.lineWidth = 3;
  for (const r of [66, 92, 120]) {
    g.beginPath();
    g.arc(cx, cy, r, 0, Math.PI * 2);
    g.stroke();
  }
  for (let i = 0; i < 18; i++) {
    const h = 18 + Math.abs(Math.sin(i * 0.7)) * 64;
    g.fillStyle = i % 4 === 0 ? '#ff6b3d' : 'rgba(241,239,233,0.9)';
    g.fillRect(cx - 54 + i * 6.2, cy - h / 2, 3.4, h);
  }
  g.font = '17px "Consolas", monospace';
  g.fillStyle = 'rgba(241,239,233,0.55)';
  g.fillText('L I S T E N I N G', cx - 78, cy + 172);
  return c;
};

const shellCanvas = () => {
  const W = 920;
  const H = 600;
  const c = canvasOf(W, H);
  const g = c.getContext('2d');
  g.fillStyle = '#2b3036';
  g.fillRect(0, 0, W, H);
  g.strokeStyle = 'rgba(241,239,233,0.09)';
  for (let x = 0; x < W; x += 4) {
    g.beginPath();
    g.moveTo(x, 0);
    g.lineTo(x, H);
    g.stroke();
  }
  g.fillStyle = 'rgba(241,239,233,0.16)';
  g.fillRect(40, 40, W - 80, H - 80);
  g.fillStyle = '#15181c';
  g.fillRect(60, 60, W - 120, H - 120);
  return c;
};

const useTextures = () =>
  useMemo(() => {
    const make = (canvas) => {
      const t = new THREE.CanvasTexture(canvas);
      t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = 4;
      return t;
    };
    return {
      shell: make(shellCanvas()),
      screen: make(screenCanvas()),
      audio: make(audioCanvas()),
      spectro: make(spectroCanvas('song', 1, false)),
      peaks: make(spectroCanvas('song', 0.62, true)),
      hash: make(hashCanvas()),
      db: make(dbCanvas()),
      hum: make(spectroCanvas('hum', 1, false)),
      shadow: (() => {
        const s = canvasOf(256, 256);
        const g = s.getContext('2d');
        const grad = g.createRadialGradient(128, 128, 8, 128, 128, 128);
        grad.addColorStop(0, 'rgba(0,0,0,0.85)');
        grad.addColorStop(0.55, 'rgba(0,0,0,0.35)');
        grad.addColorStop(1, 'rgba(0,0,0,0)');
        g.fillStyle = grad;
        g.fillRect(0, 0, 256, 256);
        return new THREE.CanvasTexture(s);
      })(),
    };
  }, []);

// ---------- 3d ----------

const BOX = new THREE.BoxGeometry(3, 0.06, 2);
const PLANE = new THREE.PlaneGeometry(2.98, 1.98);
const EDGES = new THREE.EdgesGeometry(BOX);

const Rig = ({ cam }) => {
  const { camera } = useThree();
  camera.position.set(cam.p[0], cam.p[1], cam.p[2]);
  camera.lookAt(cam.t[0], cam.t[1], cam.t[2]);
  camera.fov = cam.fov;
  camera.updateProjectionMatrix();
  return null;
};

const Plate = ({ y, map, emissive = false, opacity = 1, tone = '#1b1e22' }) => (
  <group position={[0, y, 0]}>
    <mesh geometry={BOX}>
      <meshStandardMaterial color={tone} roughness={0.48} metalness={0.72} />
    </mesh>
    <mesh geometry={PLANE} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.032, 0]}>
      <meshPhysicalMaterial
        map={map}
        transparent={opacity < 1}
        opacity={opacity}
        roughness={0.5}
        metalness={0.15}
        clearcoat={0.35}
        clearcoatRoughness={0.4}
        emissive={emissive ? '#ffffff' : '#000000'}
        emissiveMap={emissive ? map : null}
        emissiveIntensity={emissive ? 0.28 : 0}
      />
    </mesh>
    <lineSegments geometry={EDGES}>
      <lineBasicMaterial color="#5f6a76" transparent opacity={0.28} />
    </lineSegments>
  </group>
);

const Scene = ({ f, cam }) => {
  const tex = useTextures();
  const ys = LAYERS.map((_, i) => layerY(i, f));
  const twistIn = inOut(seg(f, 880, 960));
  const twistOut = inOut(seg(f, 1040, 1100));
  const twist = Math.max(0, twistIn - twistOut);

  return (
    <>
      <Rig cam={cam} />
      <fog attach="fog" args={['#0d0e10', 22, 78]} />
      <ambientLight intensity={0.55} color="#9fb0c4" />
      <directionalLight position={[6, 10, 7]} intensity={3.1} color="#fff0dd" />
      <pointLight position={[-8, 6, -6]} intensity={320} distance={50} color="#9cc4ff" />
      <pointLight position={[7, 2.4, 6]} intensity={90} distance={32} color="#ffd9c2" />
      <pointLight position={[0, 6, 10]} intensity={55} distance={34} color="#cfe0ff" />

      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]}>
        <planeGeometry args={[400, 400]} />
        <meshStandardMaterial color="#101216" roughness={0.88} metalness={0.32} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, 0]}>
        <planeGeometry args={[15, 11]} />
        <meshBasicMaterial map={tex.shadow} transparent opacity={0.9} depthWrite={false} />
      </mesh>

      <Plate y={ys[0]} map={tex.shell} tone="#23262b" />
      <Plate y={ys[1]} map={tex.screen} emissive tone="#161a1f" />
      <Plate y={ys[2]} map={tex.audio} tone="#14171b" />
      <Plate y={ys[3]} map={tex.spectro} />
      <Plate y={ys[4]} map={tex.peaks} />
      <Plate y={ys[5]} map={tex.hash} />
      <Plate y={ys[6]} map={tex.db} />

      {twist > 0.01 && (
        <group
          position={[1.35 * twist, ys[4] + 1.0 * twist, 2.3 * twist]}
          rotation={[0, -0.5 * twist, 0]}
        >
          <mesh geometry={BOX} scale={[0.52, 1, 0.56]}>
            <meshStandardMaterial color="#1b1e22" roughness={0.5} metalness={0.7} />
          </mesh>
          <mesh
            geometry={PLANE}
            scale={[0.52, 0.56, 1]}
            rotation={[-Math.PI / 2, 0, 0]}
            position={[0, 0.032, 0]}
          >
            <meshPhysicalMaterial map={tex.hum} roughness={0.5} metalness={0.15} />
          </mesh>
        </group>
      )}
    </>
  );
};

// ---------- overlay ----------

const project = (camera, v, w, h) => {
  const p = new THREE.Vector3(v[0], v[1], v[2]).project(camera);
  return { x: (p.x * 0.5 + 0.5) * w, y: (-p.y * 0.5 + 0.5) * h, z: p.z };
};

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

const Label = ({ index, name, spec, anchor, side, opacity }) => {
  if (opacity <= 0.01) return null;
  return (
    <div
      style={{
        position: 'absolute',
        left: side === 'left' ? 56 : undefined,
        right: side === 'left' ? undefined : 56,
        top: anchor.y,
        width: 300,
        opacity,
        textAlign: side === 'left' ? 'left' : 'right',
      }}
    >
      <div style={{ fontFamily: MONO, fontSize: 15, color: C.accent, letterSpacing: 2 }}>
        {index}
      </div>
      <div
        style={{
          fontFamily: SANS,
          fontSize: 27,
          fontWeight: 600,
          color: C.ink,
          letterSpacing: 0.5,
          marginTop: 4,
        }}
      >
        {name}
      </div>
      <div
        style={{
          fontFamily: MONO,
          fontSize: 15,
          color: C.dim,
          letterSpacing: 1,
          marginTop: 6,
        }}
      >
        {spec}
      </div>
    </div>
  );
};

const SUBTITLES = [
  { from: 24, to: 148, text: 'Hai giây giữa quán ồn. Vẫn gọi đúng tên bài.' },
  { from: 160, to: 300, text: 'Tai bạn nghe giai điệu. Máy thì không.' },
  { from: 312, to: 452, text: 'Nó bóc âm thanh ra thành từng lớp.' },
  { from: 464, to: 596, text: 'Lớp đáy: phổ tần số — ngang thời gian, dọc tần số.' },
  { from: 608, to: 726, text: 'Lớp trên: chỉ giữ những đỉnh mạnh nhất.' },
  { from: 738, to: 862, text: 'Ghép cặp đỉnh thành mã hash.' },
  { from: 874, to: 990, text: 'Tra trong kho bài hát, khớp cùng độ lệch thời gian.' },
  { from: 1002, to: 1104, text: 'Hát lại đúng bài: vân tay khác, 0 khớp.' },
  { from: 1116, to: 1192, text: 'Nó khớp hình dạng phổ, không khớp giai điệu.' },
];

const Subtitle = ({ f }) => {
  const item = SUBTITLES.find((s) => f >= s.from && f <= s.to);
  if (!item) return null;
  const o = Math.min(inOut(seg(f, item.from, item.from + 14)), 1 - seg(f, item.to - 14, item.to));
  const y = interpolate(f, [item.from, item.from + 16], [14, 0], {
    extrapolateRight: 'clamp',
    easing: Easing.out(Easing.cubic),
  });
  return (
    <div
      style={{
        position: 'absolute',
        left: 90,
        right: 90,
        bottom: 132,
        textAlign: 'center',
        opacity: o,
        transform: `translateY(${y}px)`,
      }}
    >
      <div
        style={{
          fontFamily: SANS,
          fontSize: 32,
          lineHeight: 1.38,
          color: C.ink,
          textShadow: '0 2px 18px rgba(0,0,0,0.85)',
        }}
      >
        {item.text}
      </div>
    </div>
  );
};

const Overlay = ({ f, cam, ys }) => {
  const camera = useMemo(() => {
    const c = new THREE.PerspectiveCamera(cam.fov, 1080 / 1920, 0.1, 300);
    c.position.set(...cam.p);
    c.lookAt(new THREE.Vector3(...cam.t));
    c.updateMatrixWorld();
    return c;
  }, [cam.p[0], cam.p[1], cam.p[2], cam.t[0], cam.t[1], cam.t[2], cam.fov]);

  const labelsOn = Math.min(inOut(seg(f, 336, 386)), 1 - inOut(seg(f, 452, 500)));
  let prevY = 214;
  const labels = LAYERS.map((layer, i) => {
    const anchor = project(camera, [1.5, ys[i], 0.95], 1080, 1920);
    const y = Math.max(clamp(anchor.y - 34, 214, 1380), prevY + 98);
    prevY = y;
    return { layer, anchor, y };
  });

  const titleO = Math.min(inOut(seg(f, 10, 40)), 1 - inOut(seg(f, 150, 200)));
  const twistO = Math.min(inOut(seg(f, 930, 972)), 1 - inOut(seg(f, 1030, 1062)));
  const twistAnchor = project(camera, [1.35, ys[4] + 1.0, 2.3], 1080, 1920);

  return (
    <AbsoluteFill style={{ pointerEvents: 'none' }}>
      {labelsOn > 0.01 &&
        labels.map(({ layer, anchor, y: ly }, i) => {
          if (anchor.z > 1) return null;
          const side = anchor.x < 540 ? 'left' : 'right';
          const colX = side === 'left' ? 356 : 724;
          return (
            <React.Fragment key={layer.id}>
              <svg
                width={1080}
                height={1920}
                style={{ position: 'absolute', inset: 0, opacity: labelsOn }}
              >
                <polyline
                  points={`${anchor.x},${anchor.y} ${colX},${ly + 16}`}
                  fill="none"
                  stroke="rgba(255,107,61,0.55)"
                  strokeWidth={1.2}
                />
                <circle cx={anchor.x} cy={anchor.y} r={4.5} fill={C.accent} />
                <circle
                  cx={anchor.x}
                  cy={anchor.y}
                  r={9}
                  fill="none"
                  stroke="rgba(255,107,61,0.45)"
                  strokeWidth={1.2}
                />
              </svg>
              <Label
                index={layer.no}
                name={layer.name}
                spec={layer.spec}
                anchor={{ y: ly }}
                side={side}
                opacity={labelsOn}
              />
            </React.Fragment>
          );
        })}

      {titleO > 0.01 && (
        <div style={{ position: 'absolute', left: 64, top: 92, opacity: titleO }}>
          <div style={{ fontFamily: SANS, fontSize: 44, fontWeight: 700, color: C.ink }}>
            SHAZAM
          </div>
          <div
            style={{
              fontFamily: MONO,
              fontSize: 15,
              letterSpacing: 4,
              color: C.dim,
              marginTop: 8,
            }}
          >
            MÔ HÌNH KHÁI NIỆM · MỔ XẺ VÂN TAY ÂM THANH
          </div>
        </div>
      )}

      {twistO > 0.01 && (
        <>
          <svg width={1080} height={1920} style={{ position: 'absolute', inset: 0, opacity: twistO }}>
            <line
              x1={twistAnchor.x}
              y1={twistAnchor.y}
              x2={Math.min(twistAnchor.x + 120, 900)}
              y2={twistAnchor.y - 70}
              stroke="rgba(255,107,61,0.7)"
              strokeWidth={1.3}
            />
            <circle cx={twistAnchor.x} cy={twistAnchor.y} r={4.5} fill={C.accent} />
          </svg>
          <div
            style={{
              position: 'absolute',
              left: clamp(twistAnchor.x + 128, 60, 760),
              top: twistAnchor.y - 96,
              opacity: twistO,
              width: 260,
              background: 'rgba(9,11,13,0.92)',
              padding: '10px 14px',
            }}
          >
            <div style={{ fontFamily: MONO, fontSize: 15, letterSpacing: 2, color: C.accent }}>
              GIỌNG BẠN
            </div>
            <div
              style={{
                fontFamily: SANS,
                fontSize: 27,
                fontWeight: 600,
                color: C.ink,
                marginTop: 4,
              }}
            >
              0 khớp
            </div>
            <div style={{ fontFamily: MONO, fontSize: 15, color: C.dim, marginTop: 6 }}>
              1 cao độ · không hòa âm
            </div>
          </div>
        </>
      )}

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          bottom: 0,
          height: 300,
          background:
            'linear-gradient(to top, rgba(0,0,0,0.62) 0%, rgba(0,0,0,0.28) 45%, rgba(0,0,0,0) 100%)',
        }}
      />
      <Subtitle f={f} />
    </AbsoluteFill>
  );
};

export const ShazamTeardown = () => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();
  const cam = camAt(frame);
  const ys = LAYERS.map((_, i) => layerY(i, frame));

  return (
    <AbsoluteFill style={{ backgroundColor: '#0d0e10', overflow: 'hidden' }}>
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(ellipse at 50% 32%, #34363a 0%, #1a1c20 42%, #0d0e10 78%)',
        }}
      />
      <ThreeCanvas
        width={width}
        height={height}
        camera={{ fov: cam.fov, near: 0.1, far: 200, position: cam.p }}
        gl={{ antialias: true, alpha: true }}
        style={{ background: 'transparent' }}
      >
        <Scene f={frame} cam={cam} />
      </ThreeCanvas>
      <Overlay f={frame} cam={cam} ys={ys} />
      <div
        style={{
          position: 'absolute',
          inset: 0,
          background:
            'radial-gradient(ellipse at center, rgba(0,0,0,0) 42%, rgba(0,0,0,0.42) 100%)',
        }}
      />
    </AbsoluteFill>
  );
};
