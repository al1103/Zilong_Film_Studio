const invalid = (message) => {
  throw new Error(`Invalid simulation data: ${message}`);
};

export function validateSim(sim) {
  if (!sim || typeof sim !== 'object' || Array.isArray(sim)) invalid('expected an object');
  if (!Number.isInteger(sim.fps) || sim.fps <= 0) invalid('fps must be a positive integer');
  if (!Number.isInteger(sim.frames) || sim.frames <= 0) invalid('frames must be a positive integer');
  if (!Array.isArray(sim.objects) || sim.objects.length === 0) invalid('objects must be a non-empty array');
  if (!Array.isArray(sim.track) || sim.track.length !== sim.frames) {
    invalid(`track length must equal frames (${sim.frames})`);
  }

  sim.objects.forEach((object, index) => {
    if (!object || !['box', 'ball'].includes(object.kind)) invalid(`object ${index} has an unsupported kind`);
    if (!Number.isFinite(object.size) || object.size <= 0) invalid(`object ${index} size must be positive`);
    if (!Number.isFinite(object.hue)) invalid(`object ${index} hue must be finite`);
    if (!Number.isInteger(object.spawn) || object.spawn < 0 || object.spawn >= sim.frames) {
      invalid(`object ${index} spawn must be a frame within the track`);
    }
  });

  sim.track.forEach((poses, frame) => {
    if (!Array.isArray(poses) || poses.length !== sim.objects.length) {
      invalid(`frame ${frame} must contain ${sim.objects.length} poses`);
    }
    poses.forEach((pose, index) => {
      const shouldExist = frame >= sim.objects[index].spawn;
      if (!shouldExist && pose === null) return;
      if (!shouldExist || !Array.isArray(pose) || pose.length !== 7 || !pose.every(Number.isFinite)) {
        invalid(`frame ${frame}, object ${index} must have a finite 7-value transform${shouldExist ? '' : ' or be null before spawn'}`);
      }
    });
  });

  return sim;
}
