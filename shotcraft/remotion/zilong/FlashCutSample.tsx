// flash-cut: the original library has no demo of its own for this style. Its gallery
// clip is the table-to-detail cut of the template film (template/src/aifl/Main.tsx,
// frames 452-494): the end of SceneFlyIn, a 10-frame warm FlashCut straddling the
// hard cut at 465, then SceneDetail with its caption. Same pieces, same offsets,
// no sound effects (their licences are unverified upstream).
import React from 'react';
import { AbsoluteFill, Sequence } from 'remotion';
import { SceneFlyIn } from '../template/src/aifl/live/SceneFlyIn';
import { SceneDetail } from '../template/src/aifl/live/SceneDetail';
import { FlashCut } from '../template/src/aifl/FlashCut';
import { Caption } from '../template/src/aifl/Caption';

const START = 452; // first film frame shown
const TABLE = 275; // SceneFlyIn starts here in the film
const CUT = 465; // SceneDetail starts here
const CAPTION = { from: 477, duration: 68, text: 'EVERY QUESTION, TRACKED TO ITS EXPERIMENTS' };
export const FLASH_CUT_SAMPLE_DURATION = 43;

export const FlashCutSample: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: '#f2eee6' }}>
    <Sequence from={TABLE - START} durationInFrames={CUT - TABLE}>
      <SceneFlyIn />
    </Sequence>
    <Sequence from={CUT - START}>
      <SceneDetail />
    </Sequence>
    <Sequence from={CAPTION.from - START} durationInFrames={CAPTION.duration}>
      <Caption text={CAPTION.text} duration={CAPTION.duration} />
    </Sequence>
    <Sequence from={CUT - 5 - START} durationInFrames={10}>
      <FlashCut duration={10} />
    </Sequence>
  </AbsoluteFill>
);
