// Helpers for hand-built Blender shots: each beat of a known script can map to a
// shot script that animates the camera and the action over the whole shot and
// renders a frame sequence. Beats without one get the generic renderer's
// continuous take (or three stills when scenes.motion is "stills").

export function shotScriptFor(shotConfig, scriptName, beatId) {
  return shotConfig?.scripts?.[scriptName]?.[beatId] || null;
}

const FRAME_FILE = /^frame-(\d+)\.png$/;

export function sequenceEntry(publicBeatDir, fileNames, fps) {
  const frames = fileNames
    .map((name) => [name, FRAME_FILE.exec(name)])
    .filter(([, match]) => match)
    .sort((a, b) => Number(a[1][1]) - Number(b[1][1]))
    .map(([name]) => `${publicBeatDir}/${name}`);
  if (frames.length === 0) throw new Error(`No rendered frames found for ${publicBeatDir}`);
  return { fps, frames };
}

// Which rendered frame to show at `localFrame` of a beat that lasts `beatFrames`
// video frames. A shot longer than its beat is played a little faster so the
// whole action is seen; a shorter one plays at its own speed and holds its last
// frame. fit 'stretch' (the generic continuous scenes) always spreads the whole
// take over the whole beat, so the picture keeps moving to the beat's end.
export function sequenceFrameIndex(frameCount, localFrame, beatFrames, sequenceFps, videoFps, fit = 'natural') {
  if (frameCount <= 1) return 0;
  if (fit === 'stretch') {
    const t = (localFrame / Math.max(1, beatFrames - 1)) * (frameCount - 1);
    return Math.max(0, Math.min(frameCount - 1, Math.round(t)));
  }
  const natural = (localFrame * sequenceFps) / videoFps;
  const naturalLength = (beatFrames * sequenceFps) / videoFps;
  const t = frameCount > naturalLength ? (localFrame / Math.max(1, beatFrames - 1)) * (frameCount - 1) : natural;
  return Math.max(0, Math.min(frameCount - 1, Math.round(t)));
}

// Three stills from a sequence (start, middle, end), for consumers that only read
// manifest.beats.
export function keyStills(frames) {
  const last = frames.length - 1;
  return [frames[0], frames[Math.round(last / 2)], frames[last]];
}
