// bake.mjs — headless Rapier sim -> public/sim.json
// Deterministic: fixed dt, fixed seed, sequential stepping. No physics at render time.
import RAPIER from '@dimforge/rapier3d-compat';
import fs from 'fs';
import { validateSim } from './src/validateSim.js';
import { writeSim } from './tools/write-sim.mjs';
import { SCENE_FPS, SCENE_FRAME_COUNT } from './src/sceneConfig.js';

const FPS = SCENE_FPS, DURATION = SCENE_FRAME_COUNT / SCENE_FPS, FRAMES = SCENE_FRAME_COUNT;
const SUBSTEPS = 2;            // 60Hz physics, 30fps output

// deterministic PRNG (mulberry32)
function rng(seed) {
  return () => {
    seed |= 0; seed = (seed + 0x6D2B79F5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rand = rng(20261212);

await RAPIER.init();
const world = new RAPIER.World({ x: 0, y: -16.0, z: 0 });
world.timestep = 1 / 60;

// floor
const floor = world.createRigidBody(RAPIER.RigidBodyDesc.fixed());
world.createCollider(RAPIER.ColliderDesc.cuboid(30, 0.5, 30).setRestitution(0.25).setFriction(0.9),
  floor).setTranslation({ x: 0, y: -0.5, z: 0 });
// invisible walls keep the pile framed
for (const [x, z, hx, hz] of [[7.5,0,0.5,8],[-7.5,0,0.5,8],[0,7.5,8,0.5],[0,-7.5,8,0.5]]) {
  const w = world.createRigidBody(RAPIER.RigidBodyDesc.fixed().setTranslation(x, 4, z));
  world.createCollider(RAPIER.ColliderDesc.cuboid(hx, 5, hz).setRestitution(0.2), w);
}

const bodies = [];   // { rb, kind, size, wave, spawnFrame, hue }
const WAVES = [{ n: 34, f: 0, y: 11 }, { n: 26, f: 36, y: 15 }, { n: 22, f: 74, y: 19 }];

for (const wave of WAVES) {
  for (let i = 0; i < wave.n; i++) {
    const s = 0.34 + rand() * 0.5;
    const rb = world.createRigidBody(
      RAPIER.RigidBodyDesc.dynamic()
        .setTranslation((rand() - 0.5) * 9, wave.y + rand() * 5, (rand() - 0.5) * 9)
        .setRotation(quatFromEuler(rand() * 6.28, rand() * 6.28, rand() * 6.28))
        .setLinearDamping(0.05)
        .setAngularDamping(0.1)
        .setEnabled(false)
    );
    world.createCollider(
      RAPIER.ColliderDesc.cuboid(s, s, s).setRestitution(0.3).setFriction(0.8).setDensity(1.0), rb);
    bodies.push({ rb, kind: 'box', size: s, spawnFrame: wave.f, hue: rand() });
  }
}

// the hero sphere: parked, released at 6.0s for the impact beat
const HERO_RELEASE = 176;
const hero = world.createRigidBody(
  RAPIER.RigidBodyDesc.fixed().setTranslation(0.6, 17, -0.4));
world.createCollider(
  RAPIER.ColliderDesc.ball(1.75).setRestitution(0.35).setFriction(0.6).setDensity(3.4), hero);
bodies.push({ rb: hero, kind: 'ball', size: 1.75, spawnFrame: HERO_RELEASE, hue: -1 });

function quatFromEuler(x, y, z) {
  const c1 = Math.cos(x/2), s1 = Math.sin(x/2), c2 = Math.cos(y/2),
        s2 = Math.sin(y/2), c3 = Math.cos(z/2), s3 = Math.sin(z/2);
  return { x: s1*c2*c3 + c1*s2*s3, y: c1*s2*c3 - s1*c2*s3,
           z: c1*c2*s3 + s1*s2*c3, w: c1*c2*c3 - s1*s2*s3 };
}

const r3 = (n) => Math.round(n * 1000) / 1000;
const frames = [];

for (let f = 0; f < FRAMES; f++) {
  for (const b of bodies) {
    if (f === b.spawnFrame) {
      if (b.kind === 'ball') b.rb.setBodyType(RAPIER.RigidBodyType.Dynamic, true);
      else b.rb.setEnabled(true);
    }
  }
  for (let s = 0; s < SUBSTEPS; s++) world.step();

  frames.push(bodies.map((b) => {
    if (f < b.spawnFrame) return null;              // not on stage yet
    const p = b.rb.translation(), q = b.rb.rotation();
    return [r3(p.x), r3(p.y), r3(p.z), r3(q.x), r3(q.y), r3(q.z), r3(q.w)];
  }));
}

const out = {
  fps: FPS, frames: FRAMES,
  heroRelease: HERO_RELEASE,
  objects: bodies.map((b) => ({ kind: b.kind, size: r3(b.size), hue: r3(b.hue), spawn: b.spawnFrame })),
  track: frames,
};
validateSim(out);
writeSim('public/sim.json', out);
const mb = (fs.statSync('public/sim.json').size / 1e6).toFixed(2);
console.log(`baked ${bodies.length} bodies x ${FRAMES} frames -> public/sim.json (${mb} MB)`);
const last = frames[FRAMES - 1].filter(Boolean);
console.log('final y range:', Math.min(...last.map(o=>o[1])).toFixed(2), '->', Math.max(...last.map(o=>o[1])).toFixed(2));
