// story-timeline.mjs — what a brief says and when, estimated before any voice is recorded (185 words a minute, or the
// music's tempo for a video told in words on screen). The reviewer's cold read and youtube-stats.mjs both use it.
import { bpmOf } from './habit-format.mjs';
import { wordCount } from './retention-rules.mjs';

export const beatSeconds = (beat, wpm = 185) => Number(beat.narrationSeconds) || Math.max(2, (wordCount(beat.narration) / wpm) * 60 + 0.8);

// [{ at, says, beat, first }]: one row per spoken sentence, shot or line. "first" marks the start of a beat.
export function timeline(script) {
  const rows = [];
  let at = 0;
  if (script?.habit?.shots) {
    const unit = 60 / bpmOf(script);
    script.habit.shots.forEach((s, i) => { rows.push({ at, says: String(s.text || '').replace(/\s*\/\s*/g, ' '), beat: i, first: true, onScreen: true }); at += (Number(s.beats) || 2) * unit; });
    return rows;
  }
  const units = script?.beats || (script?.lines || []).map((l) => ({ narration: l.text }));
  units.forEach((b, i) => {
    const seconds = beatSeconds(b);
    const said = String(b.narration || '').split(/(?<=[.!?…])\s+/).filter(Boolean);
    const words = said.reduce((n, x) => n + wordCount(x), 0) || 1;
    let t = at;
    said.forEach((x, k) => { rows.push({ at: t, says: x, beat: i, first: !k }); t += (wordCount(x) / words) * seconds; });
    at += seconds;
  });
  return rows;
}
