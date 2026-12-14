export function getBriefMetadata(script, fps = 30) {
  if (!script || !Array.isArray(script.beats) || script.beats.length === 0) {
    throw new Error('Brief video requires at least one beat.');
  }
  const defaultShot = Number(script.brief?.shot ?? 4.5);
  const beatFrames = script.beats.map((beat) => {
    const seconds = Number(beat.durationSeconds ?? beat.shotSeconds ?? defaultShot);
    if (!Number.isFinite(seconds) || seconds <= 0) {
      throw new Error(`Beat "${beat.id || beat.title || '?'}" must have a positive duration.`);
    }
    return Math.max(1, Math.round(seconds * fps));
  });
  const vertical = script.brief?.vertical ?? (script.brief?.format === '9:16');
  return {
    fps,
    durationInFrames: beatFrames.reduce((total, duration) => total + duration, 0),
    width: vertical ? 1080 : 1280,
    height: vertical ? 1920 : 720,
    beatFrames,
  };
}

export function findActiveBeat(script, frame, fps = 30) {
  const { beatFrames } = getBriefMetadata(script, fps);
  let start = 0;
  for (let index = 0; index < beatFrames.length; index++) {
    const end = start + beatFrames[index];
    if (frame < end || index === beatFrames.length - 1) {
      return { beat: script.beats[index], index, start, end, localFrame: frame - start };
    }
    start = end;
  }
  throw new Error('Could not find the active brief beat.');
}

// Maps a beat-local frame onto the baked simulation range. Endpoints are
// inclusive, so every beat replays the full sim once instead of freezing after
// the 10-second track.
export function mapBeatFrameToSceneFrame(localFrame, beatFrameCount, sceneFrameCount) {
  if (!Number.isFinite(localFrame)) {
    throw new Error('mapBeatFrameToSceneFrame requires a finite localFrame.');
  }
  if (!Number.isFinite(beatFrameCount) || beatFrameCount < 1) {
    throw new Error('mapBeatFrameToSceneFrame requires beatFrameCount >= 1.');
  }
  if (!Number.isFinite(sceneFrameCount) || sceneFrameCount < 1) {
    throw new Error('mapBeatFrameToSceneFrame requires sceneFrameCount >= 1.');
  }
  const lastBeatFrame = Math.max(0, Math.floor(beatFrameCount) - 1);
  const lastSceneFrame = Math.max(0, Math.floor(sceneFrameCount) - 1);
  if (lastBeatFrame === 0 || lastSceneFrame === 0) return 0;
  const clamped = Math.min(lastBeatFrame, Math.max(0, Math.floor(localFrame)));
  return Math.round((clamped / lastBeatFrame) * lastSceneFrame);
}
