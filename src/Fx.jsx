// Fx.jsx — đường in-engine, CHỈ bật khi máy có GPU thật.
//
// Trên môi trường headless software WebGL (SwiftShader) composer này ra frame
// ĐEN hoàn toàn, không một dòng lỗi console. Đã loại trừ: useFrame priority vẫn
// chạy bình thường dưới advance() của Remotion; chỉ cần gắn EffectComposer vào
// là đen, kể cả khi bên trong chỉ có mỗi <Vignette>; đã thử frameBufferType
// UnsignedByteType, multisampling 0, và cả 3 backend angle/swangle/egl.
// Version hợp lệ (postprocessing 6.39 nhận three >=0.168 <0.188).
//
// Có GPU thì render composition "OpuscraftGPU" và bỏ bớt phần bloom trong
// grade.sh (giữ lại vignette + grain là đủ).
import React from 'react';
import { EffectComposer, Bloom, Vignette, ChromaticAberration } from '@react-three/postprocessing';

export function Fx({ flash = 0 }) {
  return (
    <EffectComposer disableNormalPass multisampling={2}>
      <Bloom intensity={1.15 + flash * 1.6} luminanceThreshold={0.3}
        luminanceSmoothing={0.5} mipmapBlur radius={0.72} />
      <ChromaticAberration offset={[0.0005 + flash * 0.004, 0.0007 + flash * 0.004]} />
      <Vignette eskil={false} offset={0.22} darkness={0.95} />
    </EffectComposer>
  );
}
