import React from 'react';
import { Composition } from 'remotion';
import { Film } from './Film.jsx';
import { Shazam } from './Shazam.jsx';
import { ShazamTeardown } from './Teardown.jsx';
import { ShazamCards } from './ShazamCards.jsx';
import { BriefFilm } from './BriefFilm.jsx';
import { getBriefMetadata } from './briefVideoUtils.js';

const BASE = { component: Film, durationInFrames: 300, fps: 30, width: 1280, height: 720 };

export const RemotionRoot = () => (
  <>
    {/* Default style uses the ffmpeg grade path so it works without a GPU. */}
    <Composition id="Opuscraft" {...BASE} defaultProps={{ fx: false, style: 'lowpoly-island' }} />
    {/* Cần GPU thật. Bật rồi thì bỏ phần bloom trong grade.sh. */}
    <Composition id="OpuscraftGPU" {...BASE} defaultProps={{ fx: true, style: 'lowpoly-island' }} />
    <Composition
      id="BriefVideo"
      component={BriefFilm}
      durationInFrames={135}
      fps={30}
      width={1280}
      height={720}
      defaultProps={{
        script: { name: 'Brief', brief: { subject: 'data', archetype: 'explainer', shot: 4.5 }, beats: [{ id: 'beat-01', title: 'Beat' }] },
        style: 'lowpoly-island',
        variant: 'LEMO',
        pickedStyle: 'lowpoly-island',
        renderMode: { mode: 'dom', scores: { dom: 0, three: 0 }, why: ['mặc định'] },
      }}
      calculateMetadata={({ props }) => {
        const { durationInFrames, fps: videoFps, width, height } = getBriefMetadata(props.script);
        return { durationInFrames, fps: videoFps, width, height };
      }}
    />
    {/* Short dọc 9:16: Shazam fingerprinting. */}
    <Composition
      id="Shazam"
      component={Shazam}
      durationInFrames={1350}
      fps={30}
      width={1080}
      height={1920}
    />
    {/* Bản 3D "exploded teardown" của cùng nội dung. */}
    <Composition
      id="ShazamTeardown"
      component={ShazamTeardown}
      durationInFrames={1200}
      fps={30}
      width={1080}
      height={1920}
    />
    {/* 8 shot theo card video-shotcraft trong shotcraft/picks/shazam-styles.md. */}
    <Composition
      id="ShazamCards"
      component={ShazamCards}
      durationInFrames={1290}
      fps={30}
      width={1080}
      height={1920}
    />
  </>
);
