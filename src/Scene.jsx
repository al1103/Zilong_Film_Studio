import React, { useMemo } from 'react';
import { useCurrentFrame } from 'remotion';
import { useThree } from '@react-three/fiber';
import * as THREE from 'three';
import sim from '../public/sim.json';
import { cameraAt, impactFlash } from './camera.js';
import { Fx } from './Fx.jsx';

const PALETTE = [
  { col: '#1b2735', emi: '#060b12', ei: 0.3,  rough: 0.5,  metal: 0.3  }, // slate
  { col: '#e6eef4', emi: '#35505f', ei: 0.3,  rough: 0.3,  metal: 0.2  }, // bone
  { col: '#0b3c42', emi: '#45fff0', ei: 2.6,  rough: 0.25, metal: 0.45 }, // cyan
  { col: '#4d2a0f', emi: '#ffb257', ei: 2.8,  rough: 0.25, metal: 0.45 }, // amber
];
const pick = (h) => (h < 0.56 ? 0 : h < 0.79 ? 1 : h < 0.92 ? 2 : 3);

function Rig() {
  const frame = useCurrentFrame();
  const { camera } = useThree();
  const { pos, look, fov } = cameraAt(frame);
  camera.position.set(pos[0], pos[1], pos[2]);
  camera.lookAt(look[0], look[1], look[2]);
  camera.fov = fov;
  camera.updateProjectionMatrix();
  return null;
}

export function Scene({ fx = false }) {
  const frame = useCurrentFrame();
  const track = sim.track[Math.min(frame, sim.track.length - 1)];
  const flash = impactFlash(frame);

  const boxGeo = useMemo(() => new THREE.BoxGeometry(2, 2, 2), []);
  const ballGeo = useMemo(() => new THREE.SphereGeometry(1, 48, 32), []);
  const mats = useMemo(
    () => PALETTE.map((p) => new THREE.MeshStandardMaterial({
      color: p.col, emissive: p.emi, emissiveIntensity: p.ei,
      roughness: p.rough, metalness: p.metal,
    })),
    []
  );
  const heroMat = useMemo(() => new THREE.MeshStandardMaterial({
    color: '#120a04', emissive: '#ffb257', emissiveIntensity: 4.2,
    roughness: 0.22, metalness: 0.55,
  }), []);

  const hero = track[sim.objects.length - 1];

  return (
    <>
      <color attach="background" args={['#05080c']} />
      <fog attach="fog" args={['#05080c', 15, 44]} />

      <ambientLight intensity={0.22} color="#8fb6cf" />
      <directionalLight position={[-9, 16, 7]} intensity={1.5} color="#cfe6ff" />
      <pointLight position={[11, 3.5, -9]} intensity={160} distance={44} color="#2fe6d2" />
      <pointLight position={[-10, 2, 9]} intensity={70} distance={36} color="#ff8a3c" />
      {hero && (
        <pointLight
          position={[hero[0], hero[1], hero[2]]}
          intensity={110 + flash * 260}
          distance={30}
          color="#ffb257"
        />
      )}

      {/* stage */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]} receiveShadow>
        <planeGeometry args={[120, 120]} />
        <meshStandardMaterial color="#070b10" roughness={0.75} metalness={0.5} />
      </mesh>
      <gridHelper args={[70, 70, '#16303a', '#0c1a21']} position={[0, 0.01, 0]} />

      {sim.objects.map((o, i) => {
        const t = track[i];
        if (!t) return null;
        const q = new THREE.Quaternion(t[3], t[4], t[5], t[6]);
        const e = new THREE.Euler().setFromQuaternion(q);
        if (o.kind === 'ball') {
          return (
            <mesh key={i} geometry={ballGeo} material={heroMat}
              position={[t[0], t[1], t[2]]} rotation={[e.x, e.y, e.z]}
              scale={o.size} />
          );
        }
        return (
          <mesh key={i} geometry={boxGeo} material={mats[pick(o.hue)]}
            position={[t[0], t[1], t[2]]} rotation={[e.x, e.y, e.z]}
            scale={o.size} />
        );
      })}

      {/* fx=false: bloom/vignette/grain chạy ở pass ffmpeg (grade.sh).
          fx=true : đường in-engine, cần GPU thật — xem src/Fx.jsx. */}
      {fx && <Fx flash={flash} />}
      <Rig />
    </>
  );
}
