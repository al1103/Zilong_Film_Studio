import React, { useMemo } from 'react';
import { AbsoluteFill, interpolate, Easing } from 'remotion';
import { ThreeCanvas } from '@remotion/three';
import { useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { getHistoricalScenePlan, getSceneOverlayText } from './briefVideoUtils.js';

const DISPLAY = 'Anton, "Archivo Black", "DejaVu Sans Condensed", sans-serif';
const MONO = '"Anonymous Pro", "DejaVu Sans Mono", monospace';

// Warm, earthy battlefield palette with muted blue altitude. No national
// colours, flags, uniforms, or insignia: the diorama stays schematic.
const C = {
  sky: '#6f8697',
  fog: '#7e8d90',
  soil: '#6f7157',
  ridge: '#565e52',
  farRidge: '#6b776e',
  rock: '#626a5d',
  earth: '#6a6149',
  earthDark: '#474333',
  wood: '#7c6040',
  woodDark: '#55422d',
  concrete: '#6d6a5e',
  trench: '#393326',
  accent: '#d99f56',
  hot: '#efd09a',
  cool: '#9fb3c0',
  plane: '#778792',
  canvas: '#cdb98e',
  room: '#38362f',
  roomWall: '#4b463b',
  roomTable: '#6a5236',
  roomChair: '#565a58',
  head: '#8b7d69',
  paper: '#ded7c4',
};

const clamp01 = (value) => Math.min(1, Math.max(0, value));
const smoothstep = (edge0, edge1, value) => {
  const t = clamp01((value - edge0) / (edge1 - edge0));
  return t * t * (3 - 2 * t);
};
const hash = (value) => {
  const x = Math.sin(value * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

const createTerrainGeometry = () => {
  const geometry = new THREE.PlaneGeometry(18, 14, 52, 44);
  geometry.rotateX(-Math.PI / 2);
  const position = geometry.attributes.position;
  const colors = new Float32Array(position.count * 3);
  const low = new THREE.Color(C.soil);
  const high = new THREE.Color(C.ridge);
  const rock = new THREE.Color(C.rock);
  const mixed = new THREE.Color();
  for (let index = 0; index < position.count; index += 1) {
    const x = position.getX(index);
    const z = position.getZ(index);
    const side = smoothstep(2.1, 6.4, Math.abs(x));
    const back = smoothstep(2.0, 6.2, -z);
    const front = smoothstep(4.4, 6.8, z) * 0.35;
    const ridge = side * (1.45 + 0.55 * Math.sin(z * 0.8 + (x > 0 ? 1.4 : 3.1)));
    const detail = side * (Math.sin(x * 2.3 + z * 1.7) * 0.12 + Math.sin(x * 5.1 - z * 2.9) * 0.05);
    const valley = Math.sin(x * 1.4) * 0.035 + Math.sin(z * 2.2) * 0.03;
    const y = valley + ridge + detail + back * 0.85 + front;
    position.setY(index, y);
    const t = clamp01(y / 3.1);
    mixed.copy(low).lerp(high, t).lerp(rock, smoothstep(2.2, 3.6, y) * 0.55);
    colors[index * 3] = mixed.r;
    colors[index * 3 + 1] = mixed.g;
    colors[index * 3 + 2] = mixed.b;
  }
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  geometry.computeVertexNormals();
  return geometry;
};

// Broad, rounded mounds sunk into the terrain: an atmospheric ridge backdrop
// that never floats and never towers over the valley.
const PEAKS = [
  ...Array.from({ length: 9 }, (_, index) => ({
    x: -6.4 + index * 1.6,
    z: -6.3 - (index % 2) * 0.4,
    radius: 1.9 + hash(index + 21) * 0.7,
    scaleY: 0.65 + hash(index + 31) * 0.3,
    rotation: hash(index + 41) * Math.PI,
    far: true,
  })),
  ...Array.from({ length: 7 }, (_, index) => ({
    x: -5.7 + index * 1.9,
    z: -5.1 - (index % 2) * 0.5,
    radius: 2.4 + hash(index + 51) * 0.8,
    scaleY: 0.48 + hash(index + 61) * 0.25,
    rotation: hash(index + 71) * Math.PI,
  })),
  ...Array.from({ length: 8 }, (_, index) => {
    const side = index % 2 === 0 ? -1 : 1;
    const band = Math.floor(index / 2);
    return {
      x: side * (4.5 + hash(index + 2) * 0.8),
      z: 1.4 - band * 1.7 - hash(index + 8) * 0.4,
      radius: 1.9 + hash(index + 5) * 0.7,
      scaleY: 0.5 + hash(index + 11) * 0.25,
      rotation: hash(index + 7) * Math.PI,
    };
  }),
];

const Terrain = () => {
  const geometry = useMemo(() => createTerrainGeometry(), []);
  return (
    <mesh geometry={geometry} receiveShadow>
      <meshStandardMaterial vertexColors flatShading roughness={0.98} metalness={0} />
    </mesh>
  );
};

const Ridges = () => (
  <group>
    {PEAKS.map((peak, index) => (
      <mesh
        key={`peak-${index}`}
        position={[peak.x, 0.15, peak.z]}
        rotation={[0, peak.rotation, 0]}
        scale={[1, peak.scaleY, 1]}
      >
        <sphereGeometry args={[peak.radius, 10, 6]} />
        <meshStandardMaterial
          color={peak.far ? C.farRidge : index % 3 === 0 ? C.rock : C.ridge}
          flatShading
          roughness={1}
          metalness={0}
        />
      </mesh>
    ))}
  </group>
);

const SandbagRing = ({ radius = 0.92, count = 22, y = 0.16 }) => (
  <group>
    {Array.from({ length: count }, (_, index) => {
      const angle = (index / count) * Math.PI * 2;
      return (
        <mesh
          key={`sandbag-${index}`}
          position={[Math.cos(angle) * radius, y + (index % 3) * 0.01, Math.sin(angle) * radius * 0.8]}
          rotation={[0, -angle, 0]}
        >
          <boxGeometry args={[0.17, 0.1, 0.13]} />
          <meshStandardMaterial color={index % 2 === 0 ? C.earth : C.earthDark} flatShading roughness={1} />
        </mesh>
      );
    })}
  </group>
);

const FortifiedCompound = ({ reveal = 1 }) => {
  const scale = 0.92 + reveal * 0.08;
  const wall = 1.32;
  return (
    <group scale={[scale, scale, scale]}>
      <mesh position={[0, 0.06, 0]}>
        <cylinderGeometry args={[2.0, 2.2, 0.14, 14]} />
        <meshStandardMaterial color={C.earthDark} flatShading roughness={1} />
      </mesh>
      {[0, 1, 2, 3].map((index) => {
        const angle = (index / 4) * Math.PI * 2 + Math.PI / 4;
        const x = Math.cos(angle) * wall;
        const z = Math.sin(angle) * wall * 0.82;
        return (
          <mesh key={`bastion-${index}`} position={[x, 0.3, z]} rotation={[0, -angle, 0]}>
            <boxGeometry args={[0.5, 0.5, 0.5]} />
            <meshStandardMaterial color={C.woodDark} flatShading roughness={0.95} />
          </mesh>
        );
      })}
      {[
        [0, wall * 0.82, 2.5, 0],
        [wall, 0, 2.2, Math.PI / 2],
        [-wall, 0, 2.2, Math.PI / 2],
        [0, -wall * 0.82, 2.5, 0],
      ].map(([x, z, length, rotation], index) => (
        <mesh key={`wall-${index}`} position={[x, 0.2, z]} rotation={[0, rotation, 0]}>
          <boxGeometry args={[length, 0.3, 0.13]} />
          <meshStandardMaterial color={C.wood} flatShading roughness={1} />
        </mesh>
      ))}
      <mesh position={[0, 0.4, -0.12]}>
        <boxGeometry args={[0.82, 0.52, 0.58]} />
        <meshStandardMaterial color={C.concrete} flatShading roughness={0.92} />
      </mesh>
      <mesh position={[0, 0.69, -0.12]}>
        <boxGeometry args={[0.96, 0.08, 0.72]} />
        <meshStandardMaterial color={C.earthDark} flatShading roughness={1} />
      </mesh>
      <mesh position={[0.42, 1.2, -0.26]}>
        <cylinderGeometry args={[0.016, 0.016, 1.1, 5]} />
        <meshStandardMaterial color={C.woodDark} roughness={0.9} />
      </mesh>
      <mesh position={[0.42, 1.74, -0.26]}>
        <boxGeometry args={[0.2, 0.02, 0.02]} />
        <meshStandardMaterial color={C.woodDark} roughness={0.9} />
      </mesh>
      <SandbagRing radius={1.02} count={24} />
      <SandbagRing radius={1.26} count={26} y={0.14} />
      {[
        [-1.7, 0.3, 0.5],
        [1.72, 0.3, -0.4],
        [-0.7, 0.28, 1.62],
        [1.0, 0.28, 1.5],
        [-1.5, 0.32, -1.05],
      ].map(([x, y, z], index) => (
        <mesh key={`outpost-${index}`} position={[x, y, z]} rotation={[0, index * 0.7, 0]}>
          <boxGeometry args={[0.34, 0.24, 0.3]} />
          <meshStandardMaterial color={index % 2 === 0 ? C.earth : C.woodDark} flatShading roughness={1} />
        </mesh>
      ))}
    </group>
  );
};

const createTrenchGeometry = (radius, from, to, wobble = 0.2) => {
  const points = [];
  for (let index = 0; index <= 48; index += 1) {
    const t = index / 48;
    const angle = from + (to - from) * t;
    const r = radius + Math.sin(index * 0.72) * wobble;
    points.push(new THREE.Vector3(Math.cos(angle) * r, 0.1, Math.sin(angle) * r * 0.85));
  }
  const curve = new THREE.CatmullRomCurve3(points);
  return new THREE.TubeGeometry(curve, 160, 0.072, 5, false);
};

const TrenchLine = ({ reveal, emphasise = false }) => {
  const outer = useMemo(() => createTrenchGeometry(2.55, 0.55, 5.55, 0.22), []);
  const inner = useMemo(() => createTrenchGeometry(1.95, 3.2, 6.1, 0.15), []);
  const amount = clamp01(reveal);
  if (outer.index) outer.setDrawRange(0, Math.max(0, Math.floor(outer.index.count * amount)));
  if (inner.index) inner.setDrawRange(0, Math.max(0, Math.floor(inner.index.count * amount)));
  return (
    <group>
      <mesh geometry={outer}>
        <meshStandardMaterial
          color={C.trench}
          emissive={emphasise ? C.accent : '#000000'}
          emissiveIntensity={emphasise ? 0.22 : 0}
          roughness={1}
        />
      </mesh>
      <mesh geometry={inner}>
        <meshStandardMaterial
          color={C.trench}
          emissive={emphasise ? C.accent : '#000000'}
          emissiveIntensity={emphasise ? 0.16 : 0}
          roughness={1}
        />
      </mesh>
    </group>
  );
};

const TrenchNetwork = ({ progress }) => {
  const paths = useMemo(() => {
    const ring = (radius, from, to, wobble, offset) => {
      const points = [];
      for (let index = 0; index <= 36; index += 1) {
        const t = index / 36;
        const angle = from + (to - from) * t;
        const r = radius + Math.sin(index * 0.8) * wobble;
        points.push(new THREE.Vector3(Math.cos(angle) * r, 0.1, Math.sin(angle) * r * 0.9));
      }
      return { points, offset };
    };
    const approach = (points, offset) => ({
      points: points.map(([x, z]) => new THREE.Vector3(x, 0.1, z)),
      offset,
    });
    return [
      ring(3.3, 0.25, 5.9, 0.28, 0),
      ring(2.5, 0.9, 6.4, 0.22, 0.1),
      ring(1.65, 2.4, 6.9, 0.16, 0.18),
      approach([[-3.4, 5.2], [-2.6, 3.6], [-1.8, 2.2], [-0.9, 1.0]], 0.04),
      approach([[3.2, 4.6], [2.2, 3.2], [1.2, 2.0], [0.5, 0.8]], 0.12),
      approach([[-2.9, -4.2], [-1.8, -3.0], [-0.9, -1.7], [-0.3, -0.7]], 0.2),
      approach([[2.7, -4.5], [1.7, -3.2], [0.8, -1.9], [0.2, -0.8]], 0.28),
    ].map(({ points, offset }) => ({
      geometry: new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points), 72, 0.14, 5, false),
      offset,
    }));
  }, []);
  return (
    <group>
      {paths.map(({ geometry, offset }, index) => {
        const amount = clamp01((progress - offset) / 0.6);
        if (geometry.index) geometry.setDrawRange(0, Math.max(0, Math.floor(geometry.index.count * amount)));
        return (
          <mesh key={`network-${index}`} geometry={geometry}>
            <meshStandardMaterial color={C.trench} emissive={C.accent} emissiveIntensity={0.26} roughness={1} />
          </mesh>
        );
      })}
      {Array.from({ length: 26 }, (_, index) => {
        const angle = 0.3 + (index / 26) * Math.PI * 2;
        return (
          <mesh key={`spoil-${index}`} position={[Math.cos(angle) * 3.45, 0.14, Math.sin(angle) * 3.1]} rotation={[0, -angle, 0]}>
            <boxGeometry args={[0.28, 0.14, 0.2]} />
            <meshStandardMaterial color={index % 2 === 0 ? C.earth : C.earthDark} flatShading roughness={1} />
          </mesh>
        );
      })}
      <mesh position={[0, 0.08, 0]}>
        <cylinderGeometry args={[0.9, 1.05, 0.16, 10]} />
        <meshStandardMaterial color={C.earthDark} flatShading roughness={1} />
      </mesh>
      <mesh position={[0, 0.3, -0.05]}>
        <boxGeometry args={[0.72, 0.36, 0.52]} />
        <meshStandardMaterial color={C.woodDark} flatShading roughness={0.95} />
      </mesh>
      <mesh position={[0, 0.5, -0.05]}>
        <boxGeometry args={[0.84, 0.06, 0.62]} />
        <meshStandardMaterial color={C.earth} flatShading roughness={1} />
      </mesh>
      {[[-0.8, 0.2, 0.5], [0.7, 0.18, 0.4], [-0.5, 0.18, -0.7], [0.6, 0.2, -0.6]].map(([x, y, z], index) => (
        <mesh key={`redoubt-${index}`} position={[x, y, z]} rotation={[0, index * 0.8, 0]}>
          <boxGeometry args={[0.26, 0.18, 0.22]} />
          <meshStandardMaterial color={C.earth} flatShading roughness={1} />
        </mesh>
      ))}
    </group>
  );
};

const Encirclement = ({ reveal = 1 }) => {
  const rings = useMemo(() => [2.9, 2.2].map((radius) => {
    const points = [];
    for (let index = 0; index <= 48; index += 1) {
      const angle = (index / 48) * Math.PI * 2;
      const r = radius + Math.sin(index * 0.65) * 0.16;
      points.push(new THREE.Vector3(Math.cos(angle) * r, 0.1, Math.sin(angle) * r * 0.9));
    }
    return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points), 120, 0.11, 5, false);
  }), []);
  return (
    <group>
      {rings.map((geometry, index) => {
        if (geometry.index) geometry.setDrawRange(0, Math.max(0, Math.floor(geometry.index.count * clamp01(reveal))));
        return (
          <mesh key={`encircle-${index}`} geometry={geometry}>
            <meshStandardMaterial color={C.trench} emissive={C.accent} emissiveIntensity={0.26} roughness={1} />
          </mesh>
        );
      })}
      {Array.from({ length: 20 }, (_, index) => {
        const angle = (index / 20) * Math.PI * 2;
        return (
          <mesh key={`encircle-bag-${index}`} position={[Math.cos(angle) * 3.05, 0.13, Math.sin(angle) * 2.75]} rotation={[0, -angle, 0]}>
            <boxGeometry args={[0.24, 0.12, 0.18]} />
            <meshStandardMaterial color={index % 2 === 0 ? C.earth : C.earthDark} flatShading roughness={1} />
          </mesh>
        );
      })}
    </group>
  );
};

const SupplyPlane = ({ progress, localFrame }) => {
  const t = (progress * 1.18) % 1;
  const x = -1.2 + t * 2.4;
  const y = 3.55 + Math.sin(progress * Math.PI * 2) * 0.18;
  const z = -0.6 + Math.sin(progress * Math.PI * 1.4) * 0.35;
  return (
    <group
      position={[x, y, z]}
      rotation={[0, 0, Math.sin(progress * Math.PI * 2) * 0.08]}
      scale={[1.65, 1.65, 1.65]}
    >
      <mesh>
        <boxGeometry args={[1.15, 0.18, 0.18]} />
        <meshStandardMaterial color={C.plane} flatShading roughness={0.6} metalness={0.15} />
      </mesh>
      <mesh position={[0.1, 0.02, 0]}>
        <boxGeometry args={[0.24, 0.05, 1.34]} />
        <meshStandardMaterial color={C.cool} flatShading roughness={0.65} metalness={0.1} />
      </mesh>
      <mesh position={[-0.46, 0.16, 0]}>
        <boxGeometry args={[0.2, 0.28, 0.04]} />
        <meshStandardMaterial color={C.plane} flatShading roughness={0.7} />
      </mesh>
      <mesh position={[-0.5, 0.1, 0]}>
        <boxGeometry args={[0.1, 0.02, 0.54]} />
        <meshStandardMaterial color={C.cool} flatShading roughness={0.7} />
      </mesh>
      <mesh position={[0.05, -0.12, 0]}>
        <boxGeometry args={[0.42, 0.06, 0.22]} />
        <meshStandardMaterial color={C.earthDark} flatShading roughness={0.85} />
      </mesh>
      <mesh position={[0.56, 0, 0]} rotation={[(localFrame / 30) * 18, 0, 0]}>
        <boxGeometry args={[0.03, 0.42, 0.06]} />
        <meshStandardMaterial color={C.earthDark} roughness={0.8} />
      </mesh>
      <pointLight position={[0, 0.1, 0]} intensity={2.2} distance={2.4} color={C.hot} />
    </group>
  );
};

const ParachuteDrop = ({ start, progress, x, z }) => {
  const t = clamp01((progress - start) / 0.42);
  if (progress < start) return null;
  const crateY = 3.3 - t * 2.85;
  const canopyY = crateY + 1.0;
  return (
    <group position={[x, 0, z]}>
      <mesh position={[0, canopyY, 0]}>
        <sphereGeometry args={[0.5, 10, 6, 0, Math.PI * 2, 0, Math.PI / 2]} />
        <meshStandardMaterial color={C.canvas} flatShading roughness={1} side={THREE.DoubleSide} />
      </mesh>
      <mesh position={[0, canopyY - 0.48, 0]}>
        <cylinderGeometry args={[0.008, 0.008, 0.92, 4]} />
        <meshStandardMaterial color={C.woodDark} roughness={1} />
      </mesh>
      <mesh position={[0, crateY, 0]}>
        <boxGeometry args={[0.27, 0.24, 0.27]} />
        <meshStandardMaterial color={C.wood} flatShading roughness={1} />
      </mesh>
    </group>
  );
};

const AirSupply = ({ progress, localFrame }) => (
  <group>
    <SupplyPlane progress={progress} localFrame={localFrame} />
    <ParachuteDrop start={0.05} progress={progress} x={-1.35} z={1.15} />
    <ParachuteDrop start={0.3} progress={progress} x={0.85} z={0.7} />
    <ParachuteDrop start={0.55} progress={progress} x={-0.2} z={1.95} />
    {[
      [-0.5, 0.16, 1.45],
      [0.62, 0.14, 1.1],
      [-1.2, 0.13, 0.9],
      [1.1, 0.15, 1.6],
      [0.1, 0.14, 1.95],
    ].map(([x, y, z], index) => (
      <mesh key={`crate-${index}`} position={[x, y, z]} rotation={[0, index * 0.9, 0]}>
        <boxGeometry args={[0.24, 0.2, 0.24]} />
        <meshStandardMaterial color={C.wood} flatShading roughness={1} />
      </mesh>
    ))}
  </group>
);

const GroundRings = ({ progress, color = C.accent, strength = 1 }) => (
  <group position={[0, 0.12, 0]}>
    {[0, 0.16, 0.32].map((offset, index) => {
      const phase = clamp01((progress - offset) / (1 - offset));
      const scale = 0.35 + phase * 2.3;
      return (
        <mesh key={`ring-${index}`} rotation={[-Math.PI / 2, 0, 0]} scale={[scale, scale, 1]}>
          <torusGeometry args={[0.62, 0.018, 4, 48]} />
          <meshBasicMaterial
            color={color}
            transparent
            opacity={Math.max(0, (1 - phase) * 0.85 * strength)}
            blending={THREE.AdditiveBlending}
            depthWrite={false}
          />
        </mesh>
      );
    })}
  </group>
);

const OpeningImpact = ({ progress }) => (
  <group>
    <GroundRings progress={progress} />
    <pointLight position={[0, 0.7, 0]} intensity={Math.max(0, 9 * (1 - progress))} distance={5} color={C.accent} />
    <mesh position={[0, 0.55, 0]}>
      <sphereGeometry args={[0.16 + (1 - progress) * 0.1, 10, 8]} />
      <meshBasicMaterial color={C.hot} transparent opacity={Math.max(0, 0.9 - progress * 0.9)} />
    </mesh>
  </group>
);

// A central 3D day-count prop: 56 ticks arranged as eight weeks of seven.
// The lit ticks climb as the beat plays, so the duration is the subject.
const DayCountTimeline = ({ progress }) => {
  const lit = Math.round(clamp01(progress) * 56);
  return (
    <group position={[0, 0.06, 0.55]}>
      <mesh position={[0, 0.02, 0]}>
        <boxGeometry args={[4.3, 0.09, 3.7]} />
        <meshStandardMaterial color={C.earthDark} flatShading roughness={1} />
      </mesh>
      {Array.from({ length: 8 }, (_, week) => (
        <mesh key={`week-rail-${week}`} position={[0, 0.07, -1.4 + week * 0.4]}>
          <boxGeometry args={[3.5, 0.012, 0.04]} />
          <meshBasicMaterial color={C.accent} transparent opacity={0.22} />
        </mesh>
      ))}
      {Array.from({ length: 56 }, (_, index) => {
        const day = index % 7;
        const week = Math.floor(index / 7);
        const active = index < lit;
        const x = -1.65 + day * 0.55;
        const z = -1.4 + week * 0.4;
        return (
          <mesh key={`tick-${index}`} position={[x, active ? 0.34 : 0.24, z]}>
            <boxGeometry args={[0.3, active ? 0.62 : 0.34, 0.16]} />
            <meshStandardMaterial
              color={active ? C.accent : C.earthDark}
              emissive={active ? C.hot : '#000000'}
              emissiveIntensity={active ? 0.6 : 0}
              roughness={0.75}
            />
          </mesh>
        );
      })}
      <mesh position={[0, 0.16, 1.72]}>
        <boxGeometry args={[3.6, 0.05, 0.08]} />
        <meshBasicMaterial color={C.accent} transparent opacity={0.5} />
      </mesh>
      <pointLight position={[0, 1.2, 0.2]} intensity={6} distance={4.5} color={C.accent} />
    </group>
  );
};

const CaptureBeacon = ({ localFrame }) => {
  const phase = localFrame / 46;
  return (
    <group>
      <mesh position={[0, 2.25, 0]}>
        <sphereGeometry args={[0.12, 10, 8]} />
        <meshBasicMaterial color={C.hot} />
      </mesh>
      <mesh position={[0, 1.25, 0]}>
        <cylinderGeometry args={[0.018, 0.025, 2.0, 5]} />
        <meshStandardMaterial color={C.woodDark} roughness={0.9} />
      </mesh>
      <mesh position={[0, 1.3, 0]}>
        <cylinderGeometry args={[0.07, 0.07, 2.2, 8]} />
        <meshBasicMaterial color={C.accent} transparent opacity={0.16} blending={THREE.AdditiveBlending} depthWrite={false} />
      </mesh>
      <pointLight position={[0, 2.25, 0]} intensity={7 + Math.sin(phase * Math.PI) * 5} distance={5} color={C.hot} />
      <mesh position={[0, 0.15, 0]} rotation={[-Math.PI / 2, 0, 0]} scale={[1 + Math.sin(phase * Math.PI) * 0.12, 1 + Math.sin(phase * Math.PI) * 0.12, 1]}>
        <torusGeometry args={[0.85, 0.035, 4, 48]} />
        <meshBasicMaterial color={C.hot} transparent opacity={0.85} blending={THREE.AdditiveBlending} depthWrite={false} />
      </mesh>
      {[0, 0.33, 0.66].map((offset, index) => {
        const ringPhase = (phase + offset) % 1;
        return (
          <mesh key={`capture-ring-${index}`} position={[0, 0.14, 0]} rotation={[-Math.PI / 2, 0, 0]} scale={[0.5 + ringPhase * 2.1, 0.5 + ringPhase * 2.1, 1]}>
            <torusGeometry args={[0.62, 0.02, 4, 44]} />
            <meshBasicMaterial
              color={C.accent}
              transparent
              opacity={(1 - ringPhase) * 0.65}
              blending={THREE.AdditiveBlending}
              depthWrite={false}
            />
          </mesh>
        );
      })}
    </group>
  );
};

// An isolated cutaway of the command bunker: one room, not the whole fort.
const CommandCutaway = ({ progress }) => {
  const reveal = 0.94 + clamp01(progress) * 0.06;
  return (
    <group scale={[reveal, reveal, reveal]}>
      <mesh position={[0, 0.24, 0]}>
        <boxGeometry args={[3.8, 0.48, 3.1]} />
        <meshStandardMaterial color={C.earthDark} flatShading roughness={1} />
      </mesh>
      <mesh position={[0, 0.51, 0.2]}>
        <boxGeometry args={[3.1, 0.06, 2.35]} />
        <meshStandardMaterial color={C.earth} flatShading roughness={1} />
      </mesh>
      <mesh position={[0, 1.12, -0.95]}>
        <boxGeometry args={[3.1, 1.24, 0.14]} />
        <meshStandardMaterial color={C.concrete} flatShading roughness={0.95} />
      </mesh>
      {[-1.5, 1.5].map((x) => (
        <mesh key={`side-wall-${x}`} position={[x, 1.0, 0.18]}>
          <boxGeometry args={[0.12, 1.0, 2.2]} />
          <meshStandardMaterial color={C.earthDark} flatShading roughness={1} />
        </mesh>
      ))}
      <mesh position={[0, 1.32, -0.86]}>
        <boxGeometry args={[1.55, 0.72, 0.03]} />
        <meshStandardMaterial color={C.paper} roughness={0.85} />
      </mesh>
      {[0.28, -0.16].map((rotation, index) => (
        <mesh key={`board-line-${index}`} position={[0, 1.34 - index * 0.2, -0.83]} rotation={[0, 0, rotation]}>
          <boxGeometry args={[1.15, 0.012, 0.012]} />
          <meshStandardMaterial color={C.earthDark} />
        </mesh>
      ))}
      <mesh position={[0, 0.94, 0.28]}>
        <boxGeometry args={[1.5, 0.08, 0.9]} />
        <meshStandardMaterial color={C.wood} flatShading roughness={0.8} />
      </mesh>
      {[[-0.66, -0.28], [0.66, -0.28], [-0.66, 0.84], [0.66, 0.84]].map(([x, z], index) => (
        <mesh key={`desk-leg-${index}`} position={[x, 0.68, z]}>
          <boxGeometry args={[0.07, 0.46, 0.07]} />
          <meshStandardMaterial color={C.woodDark} flatShading roughness={0.9} />
        </mesh>
      ))}
      <mesh position={[0, 0.985, 0.26]}>
        <boxGeometry args={[0.92, 0.012, 0.58]} />
        <meshStandardMaterial color={C.paper} roughness={0.85} />
      </mesh>
      {[[-0.24, 0.58], [0.12, 0.66], [0.3, 0.9]].map(([x, z], index) => (
        <mesh key={`map-block-${index}`} position={[x, 1.0, z]}>
          <boxGeometry args={[0.09, 0.05, 0.09]} />
          <meshStandardMaterial color={index === 0 ? C.accent : C.earthDark} flatShading roughness={0.9} />
        </mesh>
      ))}
      <mesh position={[1.05, 0.74, 0.42]}>
        <boxGeometry args={[0.46, 0.28, 0.34]} />
        <meshStandardMaterial color={C.earthDark} flatShading roughness={0.9} />
      </mesh>
      <mesh position={[1.05, 0.89, 0.42]}>
        <boxGeometry args={[0.4, 0.04, 0.28]} />
        <meshStandardMaterial color={C.woodDark} flatShading roughness={0.9} />
      </mesh>
      {[-0.12, 0.12].map((x) => (
        <mesh key={`radio-dial-${x}`} position={[1.05 + x, 0.73, 0.595]} rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[0.05, 0.05, 0.02, 8]} />
          <meshStandardMaterial color={C.hot} emissive={C.hot} emissiveIntensity={0.25} roughness={0.6} />
        </mesh>
      ))}
      <mesh position={[1.3, 1.6, 0.2]}>
        <cylinderGeometry args={[0.012, 0.018, 1.6, 5]} />
        <meshStandardMaterial color={C.woodDark} roughness={0.9} />
      </mesh>
      <mesh position={[1.3, 2.38, 0.2]}>
        <boxGeometry args={[0.26, 0.02, 0.02]} />
        <meshStandardMaterial color={C.woodDark} />
      </mesh>
      {[[-1.2, 0.7, 0.62, 0.44, 0.4, 0.38], [-1.16, 0.99, 0.6, 0.32, 0.28, 0.3]].map(([x, y, z, w, h, d], index) => (
        <mesh key={`crate-${index}`} position={[x, y, z]} rotation={[0, index * 0.35, 0]}>
          <boxGeometry args={[w, h, d]} />
          <meshStandardMaterial color={C.wood} flatShading roughness={1} />
        </mesh>
      ))}
      <mesh position={[-0.52, 0.76, -0.08]}>
        <boxGeometry args={[0.34, 0.08, 0.34]} />
        <meshStandardMaterial color={C.roomChair} flatShading roughness={0.9} />
      </mesh>
      <mesh position={[-0.52, 0.82, -0.02]} rotation={[0, 0.3, 0]}>
        <boxGeometry args={[0.28, 0.55, 0.22]} />
        <meshStandardMaterial color={C.roomChair} flatShading roughness={0.9} />
      </mesh>
      <mesh position={[-0.52, 1.16, -0.02]}>
        <sphereGeometry args={[0.105, 9, 7]} />
        <meshStandardMaterial color={C.earth} flatShading roughness={0.9} />
      </mesh>
      <mesh position={[0, 2.15, 0.2]}>
        <cylinderGeometry args={[0.006, 0.006, 0.7, 4]} />
        <meshStandardMaterial color={C.earthDark} />
      </mesh>
      <mesh position={[0, 1.76, 0.2]}>
        <coneGeometry args={[0.18, 0.12, 8]} />
        <meshStandardMaterial color={C.concrete} flatShading roughness={0.8} />
      </mesh>
      <mesh position={[0, 1.68, 0.2]}>
        <sphereGeometry args={[0.055, 8, 6]} />
        <meshBasicMaterial color={C.hot} />
      </mesh>
      <pointLight position={[0, 1.62, 0.2]} intensity={11} distance={4.5} color={C.hot} />
    </group>
  );
};

const NegotiationTable = ({ progress }) => {
  const reveal = 0.82 + progress * 0.18;
  return (
    <group>
      <mesh position={[0, -0.02, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[16, 16]} />
        <meshStandardMaterial color={C.room} roughness={0.95} />
      </mesh>
      <mesh position={[0, 2.3, -3.1]}>
        <boxGeometry args={[10, 4.6, 0.18]} />
        <meshStandardMaterial color={C.roomWall} roughness={0.95} />
      </mesh>
      <mesh position={[-3.4, 2.3, -0.2]} rotation={[0, Math.PI / 2, 0]}>
        <boxGeometry args={[6.4, 4.6, 0.18]} />
        <meshStandardMaterial color={C.roomWall} roughness={0.95} />
      </mesh>
      {[0, 1, 2].map((index) => (
        <mesh key={`window-${index}`} position={[-2.4 + index * 2.4, 2.5, -3.0]}>
          <boxGeometry args={[0.9, 1.6, 0.04]} />
          <meshStandardMaterial color={C.cool} emissive={C.cool} emissiveIntensity={0.28} roughness={0.7} />
        </mesh>
      ))}
      <group scale={[reveal, reveal, reveal]}>
        <mesh position={[0, 0.92, 0]}>
          <cylinderGeometry args={[1.02, 1.02, 0.08, 40]} />
          <meshStandardMaterial color={C.roomTable} flatShading roughness={0.72} />
        </mesh>
        <mesh position={[0, 0.45, 0]}>
          <boxGeometry args={[0.34, 0.86, 0.34]} />
          <meshStandardMaterial color={C.roomTable} flatShading roughness={0.8} />
        </mesh>
        <mesh position={[0, 0.975, 0]}>
          <boxGeometry args={[0.42, 0.012, 0.3]} />
          <meshStandardMaterial color={C.paper} roughness={0.85} />
        </mesh>
        <mesh position={[0.18, 0.978, 0.08]} rotation={[0, 0.4, 0]}>
          <boxGeometry args={[0.34, 0.012, 0.26]} />
          <meshStandardMaterial color={C.paper} roughness={0.85} />
        </mesh>
        {Array.from({ length: 8 }, (_, index) => {
          const angle = (index / 8) * Math.PI * 2;
          const radius = 1.42;
          const x = Math.cos(angle) * radius;
          const z = Math.sin(angle) * radius;
          return (
            <group key={`chair-${index}`} position={[x, 0, z]} rotation={[0, -angle, 0]}>
              <mesh position={[0, 0.5, 0]}>
                <boxGeometry args={[0.34, 0.06, 0.34]} />
                <meshStandardMaterial color={C.roomChair} flatShading roughness={0.9} />
              </mesh>
              <mesh position={[0.17, 0.72, 0]}>
                <boxGeometry args={[0.05, 0.44, 0.34]} />
                <meshStandardMaterial color={C.roomChair} flatShading roughness={0.9} />
              </mesh>
            </group>
          );
        })}
        {[0, 2, 3, 5, 6].map((chairIndex, index) => {
          const angle = (chairIndex / 8) * Math.PI * 2;
          const x = Math.cos(angle) * 1.42;
          const z = Math.sin(angle) * 1.42;
          const body = [C.roomChair, '#4f544c', '#5a5044', '#454c4d', '#555a52'][index];
          return (
            <group key={`person-${chairIndex}`} position={[x, 0, z]} rotation={[0, -angle, 0]}>
              <mesh position={[-0.06, 0.84, 0]}>
                <boxGeometry args={[0.32, 0.62, 0.26]} />
                <meshStandardMaterial color={body} flatShading roughness={0.9} />
              </mesh>
              <mesh position={[-0.06, 1.08, 0]}>
                <boxGeometry args={[0.42, 0.14, 0.28]} />
                <meshStandardMaterial color={body} flatShading roughness={0.9} />
              </mesh>
              <mesh position={[-0.06, 1.28, 0]}>
                <sphereGeometry args={[0.12, 10, 8]} />
                <meshStandardMaterial color={C.head} flatShading roughness={0.9} />
              </mesh>
            </group>
          );
        })}
      </group>
      <mesh position={[0, 2.05, 0]}>
        <sphereGeometry args={[0.09, 10, 8]} />
        <meshBasicMaterial color={C.hot} />
      </mesh>
      <pointLight position={[0, 2.0, 0]} intensity={18} distance={8} color={C.hot} />
      <pointLight position={[0, 2.6, 1.4]} intensity={6} distance={9} color={C.cool} />
      <mesh position={[0, 2.5, 0]}>
        <cylinderGeometry args={[0.006, 0.006, 1.1, 4]} />
        <meshStandardMaterial color={C.earthDark} />
      </mesh>
    </group>
  );
};

const CameraRig = ({ action, progress }) => {
  const { camera } = useThree();
  const p = clamp01(progress);
  const sway = Math.sin(p * Math.PI * 0.9) * 0.18;
  let position = [0.2, 2.6, 9.2 - p * 0.8];
  let look = [0, 1.0, -0.2];
  let fov = 40;
  if (action === 'negotiation') {
    const angle = 0.1 + p * 0.65;
    position = [Math.sin(angle) * 5.4, 2.95 - p * 0.2, Math.cos(angle) * 5.4];
    look = [0, 1.15, -0.2];
    fov = 40;
  } else if (action === 'capture') {
    position = [p * 0.8, 9.4, 8.4];
    look = [0, 0.3, 0];
    fov = 42;
  } else if (action === 'command-post') {
    position = [2.6 - p * 0.45, 3.0, 7.3 - p * 0.4];
    look = [0, 1.05, 0.1];
    fov = 40;
  } else if (action === 'trench-advance') {
    position = [0.6 + p * 1.0, 9.8, 11.4];
    look = [0, 0.2, 0];
    fov = 42;
  } else if (action === 'air-supply') {
    position = [-0.6 + p * 1.4, 4.8, 9.6];
    look = [0, 2.2, -0.2];
    fov = 46;
  } else if (action === 'duration') {
    position = [sway * 0.7, 8.6, 6.6];
    look = [0, 0.1, 0.5];
    fov = 42;
  } else if (action === 'campaign') {
    position = [-2.3 + p * 2.2, 5.0, 11.2];
    look = [0, 1.0, 0];
    fov = 40;
  }
  camera.position.set(position[0], position[1], position[2]);
  camera.lookAt(look[0], look[1], look[2]);
  if (camera.isPerspectiveCamera) camera.fov = fov;
  camera.updateProjectionMatrix();
  return null;
};

const BattlefieldWorld = ({ plan, progress, localFrame }) => {
  if (plan.action === 'command-post') {
    return (
      <group>
        <color attach="background" args={['#2f3532']} />
        <fog attach="fog" args={['#2f3532', 6, 18]} />
        <ambientLight intensity={0.55} color={C.cool} />
        <directionalLight position={[-2, 5, 4]} intensity={1.0} color="#f0dfc2" />
        <directionalLight position={[2, 2, 6]} intensity={0.45} color={C.cool} />
        <CameraRig action="command-post" progress={progress} />
        <mesh position={[0, -0.02, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <planeGeometry args={[18, 18]} />
          <meshStandardMaterial color="#3a3a2f" roughness={1} />
        </mesh>
        <CommandCutaway progress={progress} />
      </group>
    );
  }
  const trenchReveal = plan.action === 'opening' ? 0.5 + progress * 0.3 : 0.9;
  const showCompound = ['opening', 'air-supply', 'capture', 'campaign'].includes(plan.action);
  return (
    <group>
      <color attach="background" args={[C.sky]} />
      <fog attach="fog" args={[C.fog, 10, 30]} />
      <ambientLight intensity={0.52} color={C.cool} />
      <hemisphereLight args={[C.sky, C.earthDark, 0.6]} />
      <directionalLight position={[-5, 8, 6]} intensity={1.7} color="#f0dfc2" />
      <directionalLight position={[6, 4, -4]} intensity={0.4} color={C.cool} />
      <directionalLight position={[0, 2, 9]} intensity={0.35} color={C.cool} />
      <CameraRig action={plan.action} progress={progress} />
      <Terrain />
      <Ridges />
      {showCompound && (
        <group scale={plan.action === 'capture' ? 0.82 : 1}>
          <FortifiedCompound reveal={plan.action === 'opening' ? 0.9 + progress * 0.1 : 1} />
        </group>
      )}
      {(plan.action === 'opening' || plan.action === 'air-supply') && <TrenchLine reveal={trenchReveal} />}
      {plan.action === 'opening' && <OpeningImpact progress={progress} />}
      {plan.action === 'air-supply' && <AirSupply progress={progress} localFrame={localFrame} />}
      {plan.action === 'duration' && <DayCountTimeline progress={progress} />}
      {plan.action === 'trench-advance' && <TrenchNetwork progress={progress} />}
      {plan.action === 'capture' && (
        <>
          <Encirclement reveal={0.25 + progress * 0.75} />
          <CaptureBeacon localFrame={localFrame} />
        </>
      )}
      {plan.action === 'campaign' && <OpeningImpact progress={progress} />}
    </group>
  );
};

const NegotiationWorld = ({ progress }) => (
  <group>
    <color attach="background" args={[C.room]} />
    <fog attach="fog" args={[C.room, 9, 22]} />
    <ambientLight intensity={0.42} color={C.cool} />
    <directionalLight position={[2, 5, 4]} intensity={0.7} color={C.cool} />
    <directionalLight position={[0, 3, 5]} intensity={0.5} color="#e8d6b8" />
    <CameraRig action="negotiation" progress={progress} />
    <NegotiationTable progress={progress} />
  </group>
);

export const BriefHistoricalScene = ({ script, beat, active, progress, width, height }) => {
  const plan = getHistoricalScenePlan(script, beat);
  const overlayText = getSceneOverlayText(beat);
  const minDimension = Math.min(width, height);
  const padding = Math.round(minDimension * 0.055);
  const enter = interpolate(active?.localFrame ?? 0, [0, Math.min(18, (active?.end ?? 0) - (active?.start ?? 0))], [0, 1], {
    extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic),
  });
  const p = clamp01(progress);
  const isRoom = plan.action === 'negotiation';
  return (
    <AbsoluteFill style={{ backgroundColor: isRoom ? C.room : C.sky, overflow: 'hidden' }}>
      <AbsoluteFill style={{ zIndex: 0 }}>
        <ThreeCanvas
          width={width}
          height={height}
          gl={{ antialias: true, powerPreference: 'high-performance' }}
          camera={{ fov: 40, near: 0.1, far: 120, position: [0, 2.6, 9] }}
        >
          {isRoom
            ? <NegotiationWorld progress={p} />
            : <BattlefieldWorld plan={plan} progress={p} localFrame={active?.localFrame ?? 0} />}
        </ThreeCanvas>
      </AbsoluteFill>
      <div style={{
        position: 'absolute', inset: 0, zIndex: 1, pointerEvents: 'none',
        background: isRoom
          ? 'radial-gradient(ellipse at 50% 45%, transparent 32%, rgba(24,22,18,0.62) 100%)'
          : 'radial-gradient(ellipse at 50% 44%, transparent 42%, rgba(38,32,22,0.5) 100%)',
      }} />
      <div style={{
        position: 'absolute', inset: 0, zIndex: 1, pointerEvents: 'none',
        background: isRoom
          ? 'linear-gradient(180deg, rgba(20,22,24,0.55) 0%, transparent 34%, transparent 70%, rgba(16,14,11,0.55) 100%)'
          : 'linear-gradient(180deg, rgba(52,66,76,0.45) 0%, transparent 32%, transparent 68%, rgba(26,21,14,0.6) 100%)',
      }} />
      <div style={{
        position: 'absolute', inset: 0, zIndex: 2, pointerEvents: 'none',
        padding, display: 'flex', flexDirection: 'column', justifyContent: 'space-between',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: minDimension * 0.02 }}>
          <div style={{
            color: 'rgba(244,236,220,0.82)', fontFamily: MONO,
            fontSize: Math.max(12, minDimension * 0.017), letterSpacing: 1.2, whiteSpace: 'nowrap',
          }}>
            {String((active?.index ?? 0) + 1).padStart(2, '0')}/{String(script.beats.length).padStart(2, '0')}
          </div>
          <div style={{ flex: 1, height: 2, background: 'rgba(244,236,220,0.25)' }}>
            <div style={{ width: `${p * 100}%`, height: '100%', background: C.accent }} />
          </div>
        </div>
        <div style={{ opacity: enter, transform: `translateY(${(1 - enter) * 22}px)` }}>
          <span style={{
            display: 'inline-block', padding: `${Math.round(minDimension * 0.006)}px ${Math.round(minDimension * 0.012)}px`,
            border: `1px solid ${C.accent}aa`, borderRadius: 3,
            color: C.hot, fontFamily: MONO, fontSize: Math.max(10, minDimension * 0.014),
            letterSpacing: 1.6, whiteSpace: 'nowrap',
          }}>
            {plan.disclosure}
          </span>
          {overlayText && (
            <div style={{
              marginTop: minDimension * 0.018, maxWidth: width * 0.86,
              color: '#f6efe2', fontFamily: DISPLAY, fontWeight: 700,
              fontSize: minDimension * 0.054, lineHeight: 1.1, letterSpacing: -0.5,
              textShadow: '0 2px 18px rgba(0,0,0,0.55)',
              display: '-webkit-box', WebkitLineClamp: 2, WebkitBoxOrient: 'vertical',
              overflow: 'hidden', whiteSpace: 'pre-line',
            }}>{overlayText}</div>
          )}
        </div>
      </div>
    </AbsoluteFill>
  );
};
