import React, { useMemo } from 'react';
import { useCurrentFrame } from 'remotion';
import { useThree } from '@react-three/fiber';
import * as THREE from 'three';
import rawSim from '../public/sim.json';
import { cameraAt, impactFlash } from './camera.js';
import { Fx } from './Fx.jsx';
import { validateSim } from './validateSim.js';
import { getStylePreset } from './stylePresets.js';
import { SCENE_FRAME_COUNT } from './sceneConfig.js';

const sim = validateSim(rawSim);
if (sim.frames !== SCENE_FRAME_COUNT || sim.track.length !== SCENE_FRAME_COUNT) {
  throw new Error(`Baked sim must contain ${SCENE_FRAME_COUNT} frames from sceneConfig; found ${sim.track.length}. Re-run bake.mjs.`);
}

const pick = (h) => (h < 0.56 ? 0 : h < 0.79 ? 1 : h < 0.92 ? 2 : 3);

function Rig({ theme, frame }) {
  const { camera } = useThree();
  const { pos, look, fov } = cameraAt(frame);
  camera.position.set(pos[0], pos[1], pos[2]);
  camera.lookAt(look[0], look[1], look[2]);
  if (camera.isOrthographicCamera) camera.zoom = theme.cameraZoom * (42 / fov);
  else camera.fov = fov;
  camera.updateProjectionMatrix();
  return null;
}

export { SCENE_FRAME_COUNT };

export function Scene({ fx = false, style = 'lowpoly-island', theme: themeProp, sceneFrame }) {
  const currentFrame = useCurrentFrame();
  const frame = sceneFrame ?? currentFrame;
  const theme = themeProp || getStylePreset(style);
  const track = sim.track[Math.min(Math.max(0, Math.round(frame)), SCENE_FRAME_COUNT - 1)];
  const flash = impactFlash(frame);

  const boxGeo = useMemo(() => new THREE.BoxGeometry(2, 2, 2), []);
  const ballGeo = useMemo(() => new THREE.SphereGeometry(1, 48, 32), []);
  const mats = useMemo(
    () => theme.palette.map((p) => new THREE.MeshStandardMaterial({
      color: p.col, emissive: p.emi, emissiveIntensity: p.ei,
      roughness: p.rough, metalness: p.metal, flatShading: theme.flatShading,
    })),
    [theme]
  );
  const heroMat = useMemo(() => new THREE.MeshStandardMaterial({
    ...theme.hero, flatShading: theme.flatShading,
  }), [theme]);

  const hero = track[sim.objects.length - 1];

  return (
    <>
      <color attach="background" args={[theme.colors.background]} />
      <fog attach="fog" args={[theme.colors.fog, 15, 44]} />

      <ambientLight intensity={theme.ambient.intensity} color={theme.ambient.color} />
      <directionalLight position={[-9, 16, 7]} intensity={theme.keyLight.intensity} color={theme.keyLight.color} />
      <pointLight position={[11, 3.5, -9]} intensity={theme.accentLight.intensity} distance={44} color={theme.colors.accent} />
      <pointLight position={[-10, 2, 9]} intensity={theme.accentLight.intensity * 0.45} distance={36} color={theme.colors.warm} />
      {hero && (
        <pointLight
          position={[hero[0], hero[1], hero[2]]}
          intensity={theme.heroLight.intensity + flash * theme.heroLight.flash}
          distance={theme.heroLight.distance}
          color={theme.colors.warm}
        />
      )}

      {/* stage */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 0]} receiveShadow>
        <planeGeometry args={[120, 120]} />
        <meshStandardMaterial color={theme.colors.stage} roughness={0.9} metalness={0} flatShading={theme.flatShading} />
      </mesh>
      {theme.showGrid && <gridHelper args={[70, 70, theme.colors.grid, theme.colors.grid]} position={[0, 0.01, 0]} />}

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
      <Rig theme={theme} frame={frame} />
    </>
  );
}
