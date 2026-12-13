# Opuscraft

Gộp **three.js + Rapier + Remotion + ffmpeg** thành **một** pipeline làm video bằng code.
Không model sinh video, không stock footage. Mọi frame đều do code vẽ ra, và render lại
bao nhiêu lần cũng ra kết quả **y hệt từng pixel**.

Phim mẫu: `out/opuscraft.mp4` — 10s, 1280×720, 30fps, 83 rigid body, không một keyframe nào.

---

## 1. Chạy thử

Cần: Node 20+, ffmpeg 6+, và một bản Chrome/Chromium trên máy.

```bash
npm install
./make.sh            # bake -> render -> grade, ra out/opuscraft.mp4
```

Muốn sửa rồi xem ngay trong trình duyệt:

```bash
npm run bake         # chạy 1 lần, sinh public/sim.json
npm run studio       # mở Remotion Studio, kéo timeline xem trực tiếp
```

Số liệu trên máy 2 nhân, không GPU: bake ~1s, render 300 frame **<60s**, grade **12s**.

---

## 2. Kiến trúc

```
bake.mjs       Rapier chạy headless, dt cố định, seed cố định
                 └─> public/sim.json   (83 body × 300 frame, ~1 MB)

src/camera.js  4 beat + rung lúc va chạm. Hàm thuần của frame, không state
src/Scene.jsx  three.js + R3F. Mỗi frame đọc 1 dòng trong sim.json rồi set transform
src/Film.jsx   Remotion timeline + overlay chữ (HTML/CSS đè lên canvas)
src/Fx.jsx     Đường postprocessing in-engine — opt-in, cần GPU (mục 5)

grade.sh       ffmpeg: bloom 2 tầng, contrast, vignette, grain -> h264
make.sh        gọi cả 3 bước
```

Luồng dữ liệu đi **một chiều**: `frame number → transform → pixel`. Không có gì tích lũy
qua thời gian. Đó là toàn bộ lý do pipeline này deterministic.

---

## 3. Tại sao phải bake vật lý

Đây là phần quan trọng nhất, ai làm video bằng Remotion + physics cũng vấp.

Rapier là simulation **có state**: frame 300 là kết quả của 300 lần `world.step()` trước đó.
Nhưng Remotion render frame **song song và không theo thứ tự** — nó có thể nhảy thẳng vào
frame 250 ở một worker, frame 10 ở worker khác. Nếu để `react-three-rapier` chạy trong
component lúc render, mỗi worker thấy một thế giới khác nhau → video giật, và render lại
lần nữa lại ra khác.

Cách xử lý: tách simulation ra khỏi render.

```js
// bake.mjs — rút gọn
const world = new RAPIER.World({ x: 0, y: -16, z: 0 });
world.timestep = 1 / 60;

for (let f = 0; f < 300; f++) {
  world.step(); world.step();              // 60Hz vật lý cho 30fps hình
  frames.push(bodies.map(b => {
    const p = b.rb.translation(), q = b.rb.rotation();
    return [p.x, p.y, p.z, q.x, q.y, q.z, q.w];
  }));
}
fs.writeFileSync('public/sim.json', JSON.stringify({ track: frames, ... }));
```

Lúc render chỉ còn tra bảng:

```jsx
// src/Scene.jsx — rút gọn
const track = sim.track[useCurrentFrame()];
<mesh position={[t[0], t[1], t[2]]} rotation={euler} />
```

Ba thứ cần giữ để bake đúng:

- **dt cố định.** Đừng dùng `deltaTime` thật. `world.timestep = 1/60`, step số lần cố định.
- **PRNG có seed.** `Math.random()` làm mỗi lần bake ra một phim khác. Dùng mulberry32 như
  trong `bake.mjs`.
- **Làm tròn khi ghi.** `Math.round(v*1000)/1000` — file nhỏ đi ~40%, mắt không thấy khác.

`react-three-rapier` vẫn hữu ích, nhưng ở khâu **preview/chỉnh tay**, không phải lúc render.

### Kiểm chứng

```bash
npx remotion still src/index.js Opuscraft a.png --frame=150
npx remotion still src/index.js Opuscraft b.png --frame=150
md5sum a.png b.png     # hai dòng trùng khít
```

---

## 4. Timeline và shot

`src/camera.js` là nơi dàn cảnh. Mỗi beat là một đoạn frame với một đường camera riêng:

| Beat | Frame | Camera |
|---|---|---|
| A — FALL | 0–78 | thấp, rộng, đẩy chậm vào |
| B — SETTLE | 78–174 | vòng sang phải, nâng dần |
| C — IMPACT | 174–249 | lùi ra, cẩu lên đón quả cầu, rung lúc chạm |
| D — TITLE | 249–300 | về khuôn hình title |

Rung lúc va chạm cũng phải là hàm của frame, không phải random:

```js
const amp = 0.42 * Math.pow(1 - d / 22, 2.1);      // d = frame - IMPACT
pos[0] += Math.sin(d * 2.9) * amp;
```

Chữ nằm ở `src/Film.jsx`, là HTML/CSS thường đè lên canvas — không phải texture trong 3D.
Nhờ vậy chữ sắc nét tuyệt đối và sửa cực nhanh. Font dùng Anton (display), DM Sans (body),
Anonymous Pro (mono).

**Muốn đổi thành phim của bạn:** sửa 3 chỗ — `BEATS` + `cameraAt()` trong `camera.js`,
các `<Caption>` và title card trong `Film.jsx`, bảng `PALETTE` trong `Scene.jsx`.
Không cần đụng tới `bake.mjs` trừ khi muốn đổi vật thể.

---

## 5. Chuyện postprocessing — đọc trước khi mất 2 tiếng như tôi

`react-postprocessing` **ra frame đen hoàn toàn** khi render headless bằng software WebGL
(SwiftShader, máy không GPU). Không một dòng lỗi console nào.

Đã loại trừ từng khả năng:

| Giả thuyết | Kết quả |
|---|---|
| `useFrame` priority không chạy dưới `advance()` của Remotion | Sai — test bằng `gl.render` thủ công priority 1 → ra hình bình thường |
| Do effect cụ thể nào đó | Sai — chỉ mỗi `<Vignette>` cũng đen |
| Render target half-float | Đã thử `frameBufferType={THREE.UnsignedByteType}` → vẫn đen |
| MSAA | Đã thử `multisampling={0}` → vẫn đen |
| Backend GL | Đã thử `--gl=angle`, `swangle`, `egl` → cả ba đều đen |
| Lệch version | Sai — postprocessing 6.39 nhận `three >=0.168 <0.188`, đang dùng 0.187 |

Kết luận: chết ở tầng software WebGL, **không phải** lỗi tích hợp Remotion hay lỗi version.
Máy có GPU thật thì đường in-engine vẫn chạy được — tự kiểm chứng ở máy bạn trước khi tin.

**Có GPU:**
```bash
COMP=OpuscraftGPU ./make.sh      # bật src/Fx.jsx
```
rồi bỏ bớt phần bloom trong `grade.sh`, giữ lại vignette + grain.

**Không GPU:** mặc định đã là đường ffmpeg. Bloom làm bằng cách tách highlight, blur ở
1/3 và 1/8 độ phân giải rồi screen-blend ngược lại — nên 300 frame chỉ mất 12 giây.

```bash
[h1]scale=iw/3:ih/3,lutrgb=r='clip((val-132)*2.4,0,255)':...,gblur=sigma=7,scale=1280:720[g1];
[base][g1]blend=all_mode=screen:all_opacity=0.46[t1];
```

Đánh đổi: không có DOF hay SSAO theo depth buffer, và ffmpeg không biết vật nào phát sáng —
phải đẩy `emissiveIntensity` lên 2.6–4.2 trong `PALETTE` để có highlight cho nó bắt.

---

## 6. Những cái bẫy khác

**Remotion cache bundle rất lì.** Sửa file xong render vẫn ra bundle cũ. Mất mấy vòng debug
sai vì cái này. Đang sửa code thì luôn thêm `--bundle-cache=false`.

**`lutrgb` của ffmpeg đảo kênh màu.** Không ép format thì ra frame tím lòm. Chèn
`format=rgb24` trước và sau mỗi `lutrgb` / `blend`.

**Đặt tên frame.** Remotion xuất `element-000.jpeg` (3 chữ số). Pattern cho ffmpeg phải là
`element-%03d.jpeg`, không phải `%d`.

**`console.log` trong page không hiện ra khi chạy `remotion still`.** Debug bằng cách vẽ
giá trị ra DOM, hoặc dùng `remotion studio`, đừng trông chờ log.

---

## 7. Mở rộng

- **Nhạc + cắt theo beat:** phân tích BGM ra mảng mốc beat (librosa/aubio), ghi thành JSON,
  rồi cho `BEATS` trong `camera.js` đọc mốc đó thay vì số frame cứng. Đúng cách
  video-shotcraft làm.
- **Thuyết minh:** TTS ra wav, `ffmpeg -i video -i voice.wav -c:v copy -shortest`.
- **Dọc cho Shorts/TikTok:** đổi `width/height` trong `src/Root.jsx` thành 1080×1920 và
  chỉnh lại `cameraAt()` cho khuôn dọc.
- **Chèn render từ Blender:** xuất image sequence rồi đưa vào Remotion bằng `<Img>` /
  `<Series>` — chung timeline với scene three.js.

---

## Giấy phép

MIT. Font dùng từ hệ thống, không kèm trong repo.
