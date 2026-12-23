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
npm test             # kiểm tra ghi dữ liệu mô phỏng và hợp đồng JSON
bash make.sh         # bake -> render theo style Lemo -> grade, ra out/opuscraft.mp4
```

Chọn style Lemo-Opuscar cho phim ngang chính:

```bash
npm run style:list                         # liệt kê đủ 99 style Lemo
STYLE=engraving bash make.sh                # bất kỳ id nào trong 99 style
STYLE=neon-tubes npm run render             # render frame với cùng preset
```

99 style được gom vào 7 family trình bày: `flat-graphic`, `paper-hand`, `print-ink`,
`stage-3d`, `screen-type`, `camera-real`, `toon-sprite` (xem `src/lemoFamilies.js`).
Preset của mỗi style điều khiển palette, vật liệu, ánh sáng, nền, camera và grade alias;
`BriefFilm` thêm treatment CSS riêng theo family (paper grain, halftone dots/frame, motif
flat, screen grid, archive gate/mono title card, stage, toon outline). Catalog
`tools/lemo-catalog.mjs` đọc trực tiếp 99 `STYLE.md`, lấy title/essence/native moves và
parse palette hex ở mục `## 3. Colour logic` khi có. Grade vẫn chỉ có ba profile ffmpeg,
nên mỗi family dùng một alias hợp lệ (`lowpoly-island`, `dark-keynote` hoặc `neon-tubes`)
trong khi style id được giữ nguyên.

Đây là adapter trình bày, **không** phải tái tạo native engine của guide. Các medium chưa
mô phỏng gồm footage/ảnh thật, shader/post (halftone, dither, CRT, X-ray, thermal, glass,
watercolour), stroke engine (viết/vẽ từng nét), particle/agent/field, character rig/sprite,
và model GLTF/CAD. Hướng dẫn gốc nằm ở `shotcraft/lemo-opuscar/styles/<style>/STYLE.md`.

### Chỉ cần tiêu đề

```bash
ant auth login            # hoặc export ANTHROPIC_API_KEY=..., hoặc DEEPSEEK_API_KEY=... (docs/deepseek.md)
npm run make:title -- "Chiến dịch Điện Biên Phủ"
```

Chưa biết chọn style nào: `npm run style:suggest -- "<chủ đề>"` để AI xếp hạng, rồi thêm `--style 1` vào lệnh trên
(`docs/chon-style.md`).

Claude hoặc DeepSeek viết brief (beat, lời dẫn, từ khoá tìm ảnh, ghi chú khung hình) vào
`out/briefs/<slug>.json`, rồi `make:brief` dựng lồng tiếng, phụ đề, render và grade.
Cuối cùng `npm run qa` chấm từng video theo `docs/output-rubric.md`; lệnh trả lỗi nếu
tiêu chí nào dưới 8/10. Chi tiết ở `docs/title-to-video.md`.

### Tạo hai bản video từ brief kịch bản

Brief dùng JSON như `shotcraft/scripts/shazam.json`, gồm `name`, `brief` và danh sách
`beats` có `title`, `focus`, `categories`; có thể thêm `summary`, `narration` và
`durationSeconds` cho từng beat. Beat chỉ nhận các field đã liệt kê (cùng override
`subject/archetype/energy/rhythm/shot`); category phải thuộc bộ Shotcraft, `focus` là
mảng chuỗi.

```bash
npm run make:brief -- shotcraft/scripts/shazam.json
```

Lệnh này chấm từng beat trên 150 style Shotcraft và 99 style Lemo, lấy
điểm trung bình theo beat để chọn một ứng viên cao nhất từ mỗi thư viện, ghi báo cáo vào
`out/shazam-style-selection.md`, rồi tạo hai video trong `out/`: một bản Lemo và một bản
Shotcraft. Mỗi beat thành một cảnh chữ/đồ họa; thời lượng lấy từ `durationSeconds` hoặc
`brief.shot` (mặc định 4,5 giây). Shotcraft là recipe cho từng shot chứ không phải plugin,
nên bản Shotcraft dùng adapter hình ảnh gần nhất theo category/subject và báo rõ adapter
đã ánh xạ trong báo cáo.

Với Lemo, scorer so khớp concept đa ngữ (Việt–Anh–Trung) và token/phrase có trọng số
trên `summary/use/description/label` của guide, trả `matchedTermCount` và lý do
`khớp "..."`. Điểm thô được giữ để sort; tie-break theo semantic match, category match,
lexical score rồi mới tới id. Nếu vẫn hoà, báo cáo ghi rõ danh sách tie thay vì trình bày
như một winner duy nhất.

Với từng winner, `src/renderMode.js` chấm điểm DOM và Three.js theo subject, category,
family và cue không gian/chữ trong beat. Nếu có ít nhất một cue cảnh 3D và renderer generic
khả dụng, chế độ ưu tiên `3d` kể cả khi điểm DOM cao hơn; brief chỉ text/data không có cue
3D vẫn giữ DOM, và brief không có cue nào hoà điểm thì mặc định DOM. Quyết định
`renderMode.mode` (`dom` hoặc `3d`), điểm và lý do được ghi vào JSON/báo cáo, truyền qua
`tools/brief-props.mjs`, và `BriefFilm` chỉ mount `ThreeCanvas` khi mode là `3d`. Native
`blueprint`/`brace-expand` không dùng Three.js nên được báo là DOM kèm lý do. DOM mode
dùng background family đầy đủ, bỏ canvas và vẫn giữ overlay chữ. Hai bản video vẫn giữ
nguyên.

`make:brief` chạy `tools/ensure-sim.mjs` trước khi render: nếu `public/sim.json` thiếu
hoặc không qua `validateSim`, nó gọi `bake.mjs` đúng một lần rồi validate lại. Điều này
bắt buộc kể cả ở DOM mode: `BriefFilm` import `Scene`, và Remotion/Webpack resolve JSON
import của `Scene` lúc bundle dù runtime DOM không mount canvas (đã kiểm chứng bằng
fixture không có `sim.json`; lazy import không cứu được bundle). `make.sh` bình thường
vẫn tự bake ở bước 1. Theme của
`resolveStyle`/`make.sh` lấy từ catalog (cùng palette parse với brief), riêng 3 built-in
giữ preset đã tinh chỉnh. Hiện chưa dựng hình riêng theo mọi recipe, chưa sinh voiceover
hoặc nhạc.

### Research ảnh và nguồn trước khi render

`make:brief` chạy `tools/research-brief.mjs` sau khi chọn style. Với mỗi beat, tool tìm
Commons bằng `imageQuery` (fallback `imageQueryVi`/`researchQuery`), chỉ tải khi giấy phép
thuộc CC0, CC BY, CC BY-SA hoặc public domain; NC/ND/không rõ bị loại. Ảnh chỉ được lấy từ
`upload.wikimedia.org`/`thumb.wikimedia.org`, có size limit, và chỉ khi title/description
khớp mạnh với query (2 token đặc trưng hoặc identifier C2PA/SynthID/TikTok/metadata). Ảnh
không liên quan bị bỏ thay vì dùng cho đẹp. Mỗi file Commons chỉ dùng cho một beat; nếu
candidate lặp lại hoặc không có ảnh phù hợp, tool sinh **SVG vector cục bộ deterministic**
(không phải AI sinh ảnh, không mang license CC): motif watermark/file/camera/wave/scan/
network/steps, label lấy từ title/focus và XML-escape. Ảnh lưu ở
`public/brief-assets/<script>/` (ignored); Commons credit author/license/source, generated
credit `Generated by Opuscraft` hiện trong frame và report.

`researchSources` trong script chỉ nhận URL https thuộc allowlist TikTok Help Center, C2PA,
Content Credentials, Google DeepMind, Bộ Quốc phòng (`mod.gov.vn`) và Báo Quân đội nhân dân
(`qdnd.vn`, `media.qdnd.vn`); note được giữ nguyên. Wikipedia chỉ được dùng làm
context khi title khớp mạnh; nếu beat có `supplement` curated thì frame hiển thị
`SOURCE NOTE` và **không** gắn context Wikipedia. SynthID là ví dụ watermark của Google,
không phải bằng chứng TikTok đọc mọi watermark; C2PA là provenance, không phải detector.
Mạng lỗi/không có ảnh: pipeline vẫn render, report ghi warning. Có thể chạy riêng:

```bash
node tools/research-brief.mjs shotcraft/scripts/tiktok-ai-label.json out/tiktok-ai-label-research.json
```

Kết quả và video là file sinh local, được `.gitignore` bỏ qua.

### Backend Blender cho brief lịch sử

`renderers/brief-rendering.json` cấu hình Blender làm backend ưu tiên cho brief lịch sử;
Three.js vẫn dùng cho sơ đồ/preview và là fallback nếu Blender chưa cài. `make:brief` tự
phát hiện `blender` và render mỗi beat thành một cảnh quay liên tục bằng EEVEE (xem
"Cấu hình chất lượng mặc định" bên dưới); Remotion phát chuỗi khung đó cùng tiêu đề, phụ
đề và tiến độ; FFmpeg tiếp tục mã hoá MP4. Beat nào có cảnh dựng tay trong
`renderers/blender-shots.json` (như 7 cảnh Điện Biên Phủ) thì dùng cảnh đó. Blueprint dùng
scene bản đồ nhìn thẳng từ trên xuống, contour/grid và ký hiệu tuyến; Brace Expand dùng
diorama địa hình sculpted nhìn phối cảnh thấp, công sự, ánh sáng định hướng và khói bụi.
Hai profile cũng cấu hình vật liệu, chuyển động, grade và typography riêng.
Brief Điện Biên Phủ lưu context hình ảnh có cấu trúc cho từng beat: chi tiết được nguồn
xác nhận, bố cục, hành động, camera, props cần có và điều phải tránh. Context này được
chuyển nguyên vào scene plan/manifest để Blender dựng đường băng và máy bay tiếp tế,
hào giao thông, hầm bốn khoang, cờ trên sở chỉ huy và cảnh Geneva theo mốc thời gian.
Các vị trí chiến hào/địa hình vẫn được ghi rõ là minh họa, không phải bản đồ tác chiến
đo đạc chính xác.
Ảnh trung gian sinh trong `public/brief-blender-assets/` và được git-ignore.

```bash
# Tự chọn Blender cho brief lịch sử khi executable có mặt; còn lại dùng Three.js.
npm run make:brief -- shotcraft/scripts/dien-bien-phu-short.json
# Buộc backend cụ thể.
BRIEF_RENDERER=blender npm run make:brief -- shotcraft/scripts/dien-bien-phu-short.json
BRIEF_RENDERER=three npm run make:brief -- shotcraft/scripts/dien-bien-phu-short.json
# Chỉ sinh scene plates bằng Blender.
npm run brief:blender -- out/brief-style-selection.json lemo
```

Có thể đặt `BLENDER_BIN=/path/to/blender` nếu Blender không nằm trong `PATH`. Blender
backend hiện chỉ áp dụng cho brief lịch sử; biểu đồ và nội dung không gian khác giữ Three.js.

### Cấu hình chất lượng mặc định

`opuscraft.config.json` giữ các mức chất lượng mà mọi tiêu đề mới dùng khi chạy
`make:title` hoặc `make:brief`, nên không cần dặn lại mỗi lần. Sửa file này để đổi mặc
định lâu dài; đặt biến môi trường để đổi cho một lần chạy.

| Cài đặt | Mặc định | Biến môi trường | Ý nghĩa |
|---|---|---|---|
| `scenes.backend` | `auto` | `BRIEF_RENDERER` | `auto` dùng Blender cho brief lịch sử khi có Blender; `blender` hoặc `three` để ép |
| `scenes.motion` | `continuous` | `OPUSCRAFT_SCENE_MOTION` | `continuous`: mỗi beat là một cảnh quay liên tục, hành động chạy từ đầu đến cuối beat; `stills`: ba ảnh tĩnh như cũ |
| `scenes.framesPerBeat` | `90` | `OPUSCRAFT_SCENE_FRAMES` | số khung render cho mỗi beat không có cảnh dựng tay; được dàn đều theo độ dài beat |
| `scenes.resolution` | `[1080, 1920]` | `BLENDER_SHOT_RES` (vd `360x640`) | khung dọc 9:16 |
| `scenes.samples` | `16` | `BLENDER_SHOT_SAMPLES` | số sample EEVEE |
| `scenes.figures` | `rigged` | `OPUSCRAFT_FIGURES` | `rigged`: người lính có khung xương (`tools/blender/dbp_figure.py`); `simple`: hình khối cũ |
| `grade.targetLuma` | `55` | `OPUSCRAFT_TARGET_LUMA` | độ sáng trung bình mà `grade.sh` nâng tới (`EXPOSURE=off` giữ nguyên ảnh render) |
| `narration.enabled` | `true` | `OPUSCRAFT_TTS` (`off`/`on`) | lồng tiếng; giọng đặt bằng `OPUSCRAFT_TTS_CMD` (xem `docs/narration.md`) |
| `narration.noVoiceCut` | `true` | `NO_VOICE` (`0`/`1`) | phim comic-history có thêm `<tên>-no-voice.mp4` (file giao, không lời) để tự thu giọng theo `.srt` |
| `delivery.audio` | `["ambience","foley","sfx"]` | `DELIVER_MUSIC` (`0`/`1`) | âm thanh của file giao ở mọi pipeline (comic, habit, roblox): không nhạc, chỉ nền, foley, hard SFX (chủ repo 18/12) |
| `delivery.musicStem` | `true` | | giữ nhạc riêng ở `<work>/music-stem.wav`, không bao giờ trong file giao |
| `narration.shortTempo` | `1.23` | `OPUSCRAFT_FLITE_TEMPO` | tốc độ giọng mẫu cho Shorts comic-history, ~185 từ/phút khi nói; thẻ hình và `.srt` canh theo nhịp này |
| `narration.longTempo` | `1.06` | `OPUSCRAFT_FLITE_TEMPO` | tốc độ giọng mẫu cho video dài, ~165–175 từ/phút |
| `qa.minScore` | `8` | `OPUSCRAFT_QA_MIN` | điểm tối thiểu mỗi tiêu chí; `make:title` báo lỗi nếu video dưới mức này |

Video luôn ra khung dọc 1080x1920, 30 fps, có phụ đề theo lời dẫn. `OPUSCRAFT_CONFIG=<file>`
dùng một file cấu hình khác. Xem giá trị đang áp dụng:

```bash
node tools/quality-config.mjs
# Bản xem nhanh: độ phân giải thấp, ít sample
BLENDER_SHOT_RES=360x640 BLENDER_SHOT_SAMPLES=8 npm run make:title -- "Trận Bạch Đằng 938"
```

Nhân vật người lính được dựng hoàn toàn bằng code trong repo (thân liền một khối có khung
xương, quân phục, mũ cối lưới lá, ba lô, súng, xẻng), không dùng mô hình bên ngoài nên không
có ràng buộc giấy phép riêng.

Muốn sửa rồi xem ngay trong trình duyệt:

```bash
npm run bake         # chạy 1 lần, sinh public/sim.json
npm run studio       # mở Remotion Studio, kéo timeline xem trực tiếp
```

Số liệu trên máy 2 nhân, không GPU: bake ~1s, render 300 frame **<60s**, grade **12s**.

---

### Quy tắc giữ chân người xem

Mọi video theo một bộ quy tắc duy nhất, [`docs/retention-rules.md`](docs/retention-rules.md) (số liệu trong `shotcraft/retention-rules.json`), chia theo trường `genre` của brief: `history` (mặc định) kể theo kênh lịch sử (mở bằng một người đang gặp chuyện, không lộ kết quả, 4–6 nhịp leo thang, kết bằng chi tiết mới), `story` kể theo phong cách truyện (một tiền đề, ví dụ nhỏ trước, một con người chịu hậu quả, kết bằng câu cảm xúc, tối đa 3 phút). Cả hai dùng chung tầng điện thoại và đóng gói (chữ to, vùng an toàn, kit và 3 thumbnail). Truyện: `node tools/title-to-brief.mjs "<tiêu đề>" --genre story`. Trước khi dựng, agent review kịch bản (`node tools/review-script.mjs brief.json --fix out.json`) chấm kịch bản có giữ chân người xem không, chỉ đúng beat và câu yếu rồi sửa đúng chỗ đó; tự chạy sau `title-to-brief` và trong `make-comic.sh` (tắt bằng `REVIEW=0`). Shorts mở bằng khung 0 sáng, thẻ hook to và chuyển động ngay (mục "Khung mở đầu").

- `make:title` viết brief theo các quy tắc này; brief vi phạm hook, twist hoặc câu hỏi kết bị trả lại để viết lại.
- `node tools/qa-video.mjs --script <brief.json> <video.mp4>` chấm thêm `hook`, `story` và `speech` (không có `--script` thì vẫn chấm `hook`).

### Phim comic-history (bản đồ giấy)

```bash
bash make-comic.sh examples/comic-history/midway.json out/midway.mp4
```

Brief có thêm mục `comic` (các ô bản đồ, sự kiện dán giấy, tem, số lớn). Pipeline chỉ cần
python3 (numpy, scipy, Pillow), node và ffmpeg; không dùng Remotion hay Blender. QA chấm độ
sáng theo dải riêng của giấy (120–190). Chi tiết định dạng: `docs/comic-history.md`.

Nhân vật con rối giấy: thêm `"puppet": {"look": "..."}` cho từng phe trong `comic.sides`,
rồi chạy với key Gemini đặt trong biến môi trường (không ghi key vào file):

```bash
export GEMINI_API_KEY=...        # hoặc GOOGLE_API_KEY; GEMINI_IMAGE_MODEL để đổi model
bash make-comic.sh examples/comic-history/cannae.json
```

Gemini vẽ một tờ nhân vật nền xanh `#00FF00` cho mỗi phe; pipeline tách nền, cắt thành đầu
(4 biểu cảm), mũ, thân, tay, chân, gắn khớp rồi cho nhân vật nhảy lên bản đồ và diễn theo sự
kiện `puppet`. Có tờ vẽ sẵn thì đặt `A.png`, `B.png` vào một thư mục và chạy với
`PUPPET_SHEETS=<thư mục>`. Không có key và không có tờ nào thì phim dựng như cũ, không có nhân vật.
Lưu ý: gói miễn phí của Gemini không cho dùng model vẽ ảnh (hạn mức 0, lỗi 429); cần bật billing
cho dự án Google của key, hoặc tự vẽ tờ nhân vật ở app khác.

Mặc định cho điện thoại (bài học kênh Shorts, `docs/retention-rules.md`, tầng chung): phụ đề to ở
74,5% chiều cao, chữ bản đồ to có viền giấy, bảng màu phe cố định, thẻ số tự tránh vùng nút, và mỗi
video kèm `<out>.srt`, `<out>.kit.md` (tiêu đề, mô tả, tag) cùng 3 thumbnail `<out>-thumb-N.png`.
QA chấm thêm độ dài (43–65 s), bố cục và bộ đăng bài. `node tools/series-check.mjs a.json b.json ...`
kiểm tra thứ tự đăng có xen kẽ chủ đề không.

Chạy trên GitHub Actions để key không rời GitHub: thêm secret `GEMINI_API_KEY` cho repo, rồi
`gh workflow run comic-history.yml -f brief=examples/comic-history/hastings.json` và tải video bằng
`gh run download <run-id>` (xem mục "On GitHub Actions" trong `docs/comic-history.md`).

## 2. Kiến trúc

```
bake.mjs       Rapier chạy headless, dt cố định, seed cố định
                 └─> public/sim.json   (83 body × 300 frame, ~1 MB)

src/camera.js  4 beat + rung lúc va chạm. Hàm thuần của frame, không state
src/Scene.jsx  three.js + R3F. Mỗi frame đọc 1 dòng trong sim.json rồi set transform
src/Film.jsx   Remotion timeline + overlay chữ (HTML/CSS đè lên canvas)
src/Fx.jsx     Đường postprocessing in-engine — opt-in, cần GPU (mục 5)
src/validateSim.js kiểm tra hợp đồng dữ liệu trước bake và render
src/stylePresets.js ánh xạ style Lemo sang thuộc tính three.js/Remotion
src/renderMode.js  chọn DOM hay Three.js cho từng brief/winner, có điểm + lý do

grade.sh       ffmpeg: pass grade phụ thuộc style -> h264
make.sh        gọi cả 3 bước; các script dùng tools/render-composition.sh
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

MIT. Font dùng từ hệ thống, trừ font của comic-history trong `tools/comic-history/fonts/` (SIL OFL 1.1, xem README trong thư mục đó).
