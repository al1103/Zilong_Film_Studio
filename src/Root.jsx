import React from 'react';
import { Composition } from 'remotion';
import { Film } from './Film.jsx';
import { Shazam } from './Shazam.jsx';
import { ShazamTeardown } from './Teardown.jsx';
import { ShazamCards } from './ShazamCards.jsx';

const BASE = { component: Film, durationInFrames: 300, fps: 30, width: 1280, height: 720 };

export const RemotionRoot = () => (
  <>
    {/* Mặc định: scene thô, bloom/grade để ffmpeg lo. Chạy được ở mọi nơi. */}
    <Composition id="Opuscraft" {...BASE} defaultProps={{ fx: false }} />
    {/* Cần GPU thật. Bật rồi thì bỏ phần bloom trong grade.sh. */}
    <Composition id="OpuscraftGPU" {...BASE} defaultProps={{ fx: true }} />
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
