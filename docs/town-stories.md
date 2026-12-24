# Truyện "Ở thị trấn này..." (khối 3D, Blender)

Chủ repo 18/12 gửi bản phân tích kênh Gelo Stories ("In This Town") và nhắn "setup cho roblox", sau đó
"dùng blender để render chứ". Repo học **khuôn kể** của dạng này, làm bản tiếng Việt cho trẻ em với
thị trấn, nhân vật, luật và lời của riêng mình. Không chép nhân vật (vest đỏ, mũ phớt, kính tròn vàng),
câu chữ, tiêu đề hay luật của kênh mẫu; `shotcraft/town-bible.json` → `avoid` liệt kê những thứ phải tránh
và bộ kiểm chặn khi brief đụng vào. Không logo hay tên Roblox trong hình, tiêu đề, thumbnail.

**Cốt truyện (23/12, chủ repo "cái tôi muôn nhát là cốt truyện để giữ chân ngừoi xem"):** 23/31 tập cũ mở bằng "ba điều lạ", người đầu tiên
chỉ xuất hiện ở khoảng 18% video. Tập mới: nhịp `canh-bao` cho thấy **ngay một người đang vướng luật** (tới giây 5 biết họ định làm gì và
sắp hỏng chuyện gì), không liệt kê ví dụ; câu đầu của mỗi nhịp có `link` và `ask`; không dùng câu khuôn (`hold.stock.town` trong
`shotcraft/retention-rules.json`). Bảy nhịp và khung thời gian giữ nguyên.

Khuôn thứ hai dùng chung bộ dựng: [counter-stories.md](counter-stories.md).

## Dựng

```bash
bash make-blocky.sh examples/town/ghe-cua-ba.json          # dừng ở ảnh duyệt
bash make-blocky.sh examples/town/ghe-cua-ba.json   # chạy lại sau khi có approval.md DUYỆT: dựng đủ
```

1. `node tools/town/episode.mjs brief.json --write tl.json --beats beats.md`: kiểm và căn giờ.
2. Mặt (`tools/blocky/faces.py`), một khung xem trước mỗi shot, ảnh duyệt có nhãn (`tools/blocky/sheet.py`).
   Ảnh xem trước chép vào `<out>/preview/`; `video-reviewer` chấm, `video-approver` ghi `<out>/approval.md` (DUYỆT + mã băm
   của bản xem trước, kiểm bằng `tools/approval-check.mjs`) thì `make-blocky.sh` dựng đủ, không chờ chủ repo (18/12).
3. Dựng đủ trong Blender (`tools/town/town.py`, EEVEE), 540×960, "on twos" (mỗi khung giữ hai lần,
   15 hình/giây) ở 2 tiến trình song song. Trên máy cloud 4 nhân: tập 88 s mất khoảng 1,5–2 giờ.
4. Âm thanh bằng code (`tools/blocky/audio.py`): tiếng nền, tiếng động tay chân, hiệu ứng, bài loa phường có trên hình
   (hạ nhỏ chỗ có lời); không nhạc nền trừ khi `--music`. −14 LUFS,
   ghép chữ (`tools/blocky/compose.py`), QA và kiểm chính sách YouTube.

Mặc định ở `opuscraft.config.json` → `blocky` (độ phân giải theo khuôn, samples, step, jobs) và `town`.

## Look (23/12, chủ repo "render sao cho video sau mạch truyện nào cũng đẹp hơn")

Một chỗ duy nhất trong `tools/blocky/kit.py` → `configure_render(sc, samples)` cho cả hai khuôn (`town.py`, `house.py`):

- **Màu và tương phản:** `AgX` + look `AgX - High Contrast`, exposure `1.2`, saturation `1.3` (thay `Standard` cũ). Màu tường,
  da không còn cháy thành neon, vùng tối giữ màu, ảnh có đường cong tương phản nhẹ. Bản Blender không có AgX (≤ 3.x) tự
  lùi về `Standard`, exposure `0.75`, saturation `1.18` như cũ. Hệ số saturation nằm ở `kit.SAT` để `set_grade` đọc.
- **Chất lượng EEVEE:** 2 tia bóng + 8 bước (`shadow_ray_count`, `shadow_step_count`), fast GI `0.5`, dithering bật
  (hết dải màu ở trời chuyển sắc). Trên Blender ≤ 4.1 vẫn bật AO/bloom cũ qua `hasattr`. Thời gian dựng gần như không đổi.
- **Ánh sáng (`town.py` → `set_light`):** đèn trời mềm hơn (`angle 9°`), nắng ngày 3.2 / chiều 3.4 / đêm 0.55, đèn lấp
  sáng hơn, nền trời sáng hơn một chút. Cảnh hồi tưởng `flash` hạ đèn còn 55% để lớp sepia (0.62, 0.38, 0.18 × 0.85,
  saturation 0.38) rơi vào vùng trung gian, đọc ra ảnh cũ ngay dưới AgX.
- **Bóng chạm đất:** `kit.contact_shadow()` là một đĩa mềm tối (ảnh 32×32, alpha blended) đặt dưới chân mỗi người đang
  đứng trên đất (`town.py` → `apply`, tối đa 110 cùng lúc, bỏ qua người ngồi trên cao/bus). Bóng đổ của trời không tới
  chỗ người đứng trong bóng nhà hay sau lưng camera; đĩa này giữ nhân vật dính xuống mặt đường. Người ngồi (gốc toạ độ
  âm) dùng đĩa rộng hơn (1.12 lần thay vì 0.82) để vẫn thấy quanh thân.
- **Sửa nền đường:** mặt đường phố trước đây là một viên gạch khổng lồ (màu hồng phẳng) vì `brick_mat` đọc toạ độ Object
  trên mặt phẳng 1×1 chưa áp scale; đã `transform_apply(scale=True)` trước khi gán vật liệu → có vân gạch đúng.
- **Hậu kỳ (`tools/blocky/compose.py` → `finish`):** chạy một lần cho mỗi khung sau khi phóng lên cỡ brief và **trước**
  khi vẽ chữ (phụ đề, thẻ hook vẫn sắc): unsharp mask nhẹ (`radius 2.2, 65%, threshold 2`) trả lại độ nét mất khi phóng
  2× từ 540×960; bloom mềm cho vùng sáng > 190 (đèn đêm, tường có nắng) `0.32`; vignette nhẹ `0.26` hút mắt vào giữa.
  Thumbnail cũng qua `finish`. Mỗi khung 1080×1920 thêm ~0.3 s.

Đo trên 13 khung 540×960, 8 samples: look cũ 25.5 s, look mới 26.3 s; nhiễu bóng (lệch chuẩn tần số cao) 3.63 / 2.31
→ 2.54 / 1.26. Không đổi thời lượng dựng, không cần duyệt lại brief.

### Chân thực hơn (23/12, chủ repo "render chất lượng chân thực hơn")

Thêm một lớp "ảnh chụp mô hình thật" lên trên look ở trên. Bật/tắt từng phần để so sánh bằng biến môi trường
`LOOK_RT=0`, `LOOK_MAT=0`, `LOOK_DOF=0`, `LOOK_GRAIN=0` (mặc định đều bật).

- **Độ phân giải:** `blocky.town.res` 540×960 → **720×1280** (compose phóng 1,5× thay vì 2×, khung sắc hơn rõ ở mặt,
  mắt, mạch gạch). `counter` giữ 1280×720. Thời gian dựng trên GitHub của một tập town ở 540×960 là 1h27m; timeout `blocky-render.yml` giữ 340 phút,
  ước tính 720×1280 + các pass mới mất ~2,5–3,5 h nên vẫn còn lề (token push hiện tại không có quyền `workflow` để sửa file workflow).
- **Nắng chiếu ngang (`town.py` → `set_light`, ban ngày):** hướng nắng `(48°, 16°, -62°)` thay vì gần sau lưng camera,
  năng lượng 4.4, đèn lấp 0.45, nền trời 0.5, `sun.angle = 4°` (bóng gọn thay vì nhoè). Mỗi bức tường và nhân vật có
  mặt nắng / mặt khuất, bóng đổ dài trên đường → khối đọc rõ 3D. Chiều/đêm giữ nguyên; `flash` vẫn hạ đèn ×0.55.
- **Ray tracing EEVEE Next (`kit.configure_render`, chỉ khi build có `use_raytracing`):** `SCREEN`, nửa phân giải
  (`resolution_scale 2`), chất lượng 0.5, `trace_max_roughness 0.6`, khử nhiễu; fast GI `GLOBAL_ILLUMINATION` nửa phân giải
  chất lượng 0.5; `use_overscan` 3% (DOF/RT không nhoè mép khung). Kính cửa sổ và cột đèn thép phản chiếu trời/thành phố.
- **Vật liệu:**
  - `glass`: xanh đen bóng (`(0.10, 0.16, 0.26)`, rough 0.06, spec 0.9, `plain=True`) — kính thật, phản chiếu, thay vì ô xanh phẳng.
  - `pole`: thép mạ kẽm (`metal 0.85`, rough 0.32).
  - `brick_mat`: mạch vữa dịu hơn (đường (0.90, 0.82, 0.78), quảng trường (0.90, 0.80, 0.77)), bump theo mặt nạ mạch
    (`strength 1.0`, `distance 0.10`), phủ lớp loang cũ (nhân 0.80–1.04, noise scale 0.55).
  - `mat()`: mặt phẳng mờ lớn (`rough >= 0.8`: tường vôi, cỏ, trần) có noise bump thạch cao (scale 4.2, detail 2,
    `strength 0.28`, `distance 0.035`) và roughness dao động ±0.10; đồ chơi/quần áo/nhân vật giữ sạch (và rẻ khi tô).
- **Độ sâu trường ảnh (`kit.look_at`):** bật DOF, lấy nét đúng khoảng cách tới điểm ngắm, khẩu `f/1.2`. Ống dài (cận/hook)
  mới thấy nền mờ nhẹ; toàn cảnh gần như không đổi — cảm giác ảnh macro mô hình thu nhỏ.
- **Hạt phim (`compose.finish`):** grain luma 2.8 (mạnh hơn trong tối: `1.18 - 0.5·luma/255`), tất định theo số khung
  (`seed = k`), chạy **trước** khi vẽ chữ nên phụ đề vẫn sạch. Cùng chỗ với unsharp/bloom/vignette.
- **Đo tại máy 12 nhân (có GPU), 6 khung liền nhau 720×1280, 8 samples:** tắt các pass 16.4 s → bật 16.9 s (2.2 → 2.3 s/khung,
  ~+7%); 5 khung xem trước: 540×960 13.6 s → 720×1280 14.6 s. `counter` (1280×720) dựng thử 3 khung: sáng, ấm, không lỗi.

### Mượt hơn + khung khớp hơn (23/12, chủ repo "hành động mượt mà hơn các khung hình khớp nhau hơn")

Các thay đổi này nằm trong **code dùng chung**, không phải sửa video nào: mọi tập dựng sau (kể cả tập cũ dựng lại) đều
nhận. Bỏ qua tệp brief nào cũng không tắt được.

- **30 fps thay vì 15 (`opuscraft.config.json` → `blocky.step` 2 → 1, `jobs` 2 → 4):** khung hình không còn bị giữ 2 lần
  (trước đó chuyển động đứt quãng). `make-blocky.sh` truyền `--step "$STEP"` cho cả Blender lẫn `compose.py`.
- **Camera liền mạch qua mỗi lần cắt (`town.py`/`house.py` → `camera_for(..., carry=...)` + `end_state`):** trước đây mỗi shot
  bắt đầu lại từ tư thế camera trung tính nên ở điểm cắt camera **giật về điểm gốc**. Nay shot sau bắt đầu đúng từ trạng thái
  cuối của shot trước (lệch góc + hệ số khoảng cách) rồi **mờ dần trong 1/3 đầu shot** (`smooth(u/0.34)`), nên chuyển động
  camera đọc như một cày quét liên tục qua điểm cắt, không bị "reset".
- **Sửa 24/12:** trạng thái camera trước đây bị cộng dồn qua từng khung trong cùng một shot (không phải lấy từ shot
  trước), nên 1/3 đầu shot `still`/`drift`/`orbit` bị quay lệch dần, và chỗ chia tiến trình bị giật. Nay `link_shots` tính
  một lần từ timeline. Đoạn "match cut giữ trục máy" trước đây ghi ở đây chưa từng có tác dụng, đã bỏ khỏi code.
- **Sửa 24/12:** cảnh đêm và hoàng hôn từng dùng lại góc đèn phụ của cảnh ngày dựng trước đó trong cùng tiến trình, nên
  cùng một cảnh có thể ra hai độ sáng. Nay mọi cảnh dùng một góc đèn phụ (góc của cảnh ngày).
- **Bước chân không trượt và không giật (`kit.act` + `actor_phase`):**
  - Nhân vật đi được lái bằng **quãng đường đã đi** (`walk_phase`), không phải thời gian → chân không trượt trên mặt đường;
    biên độ đi giảm dần về 0 ở hai đầu (`amp = 6x(1-x)/1.5`) nên khởi động và dừng mềm, không bật lại tư thế.
  - Nhân vật đi không có `yaw` sẽ **tự quay mặt theo hướng đi** (`atan2`), không còn đi ngang hướng camera.
  - Chu kỳ đứng/thở dùng **đồng hồ tuyệt đối của video** (`clock = t_abs`) thay vì thời gian trong shot → khi cắt sang góc
    máy khác, nhân vật tiếp tục đúng nhịp cũ, không bị "bật lại" một cái.
  - `actor_phase(id)` cố định theo **id** (không theo thứ tự shot) → đám đông và các nhân vật phụ không đổi nhịp giữa
    các shot.
  - Đám đông mà không khai báo `look` sẽ **nhìn nhân vật đầu tiên trong shot** thay vì nhìn ống kính → ít nhảy hướng khi
    cắt góc.
- **Bóng chạm đất cho cả khuôn `counter`:** `house.py` cũng tạo đĩa bóng dưới chân người đứng trên sàn (bỏ qua người đứng
  trên quầy/ghế), như `town.py`.
- **Đo:** 60 khung 720×1280 liền nhau (2 s, 30 fps) dựng 3 min 2 s (~3,1 s/kung) — chậm hơn khi "trên hai" (một ảnh dùng
  cho 2 khung) nhưng chuyển động mượt. Sai khác giữa các khung liên tiếp trong một shot tăng đều và không có đột biến; điểm
  cắt đúng là bước nhảy duy nhất. Với `step 1` ở 720×1280 trên GitHub, timeout 340 phút có thể không đủ cho tập dài →
  `make-blocky.sh` tự dùng 540×960 khi `BLOCKY_JOBS` được set (chạy trên GitHub), còn chạy tay thì giữ 720×1280.

### Chi tiết bề mặt (23/12, chủ repo "Nâng cả ba loại")

Trước đó nhân vật, tường, cửa đều là khối một màu. Look ở trên giữ nguyên; lớp này chỉ thêm bề mặt và đồ nhỏ, nằm trong
`tools/blocky/detail.py` nên `town`, `counter`, Blink và video Roblox cùng nhận. Tắt bằng `LOOK_DETAIL=0`.

- **Vật liệu theo tên (`kit.py` → `FINISHES`):** áo cotton, quần denim, tóc sợi, da, balo nylon, nón lá, gỗ (vân chạy theo cạnh dài
  nhất của tấm: `DT.along_grain`), ngói, tán lá, tường vôi có vệt mưa và chân tường sẫm, kim loại, đá. Tên không có trong bảng thì
  giữ nhựa trơn: màn hình, giấy, biển chữ, đèn, khuôn mặt. Vật liệu mới muốn có vân thì thêm tên vào bảng.
- **Người (`DT.dress`):** giày có đế, gấu quần, đường may, túi, thắt lưng, cổ áo, nút, ngón tay. Đế giày luôn là cao su sẫm:
  người ngồi duỗi chân thì đế quay về máy, đế sáng sẽ thành mảng lớn át khuôn mặt. Màu suy từ `colors` trong bible,
  mặt và món đồ nhận diện không đổi. Ai mặc tạp dề, hoodie, áo mưa, váy thì bỏ phần bị che.
- **Thị trấn (`house_detail`, `street_detail`, `leaf_clumps`):** chân tường, gờ tầng, song và bậu cửa, cửa chớp, rèm, chậu hoa, cửa
  pa-nô, máy lạnh, ống nước, nóc ngói, ăng-ten, bó vỉa, nắp cống, lá rụng, dây điện giữa các cột đèn;
  lan can có tay vịn, trụ, pa-nô; xe phở có mặt tôn, vách, bánh, tủ rau, chồng bát (`cart_detail`); gạch đường sứt, ố (`paving`). Seed riêng theo tên nhà nên
  bố cục thị trấn (rng cũ) không đổi.
- **Bếp nhà Bin (`kitchen_detail`):** ốp tường, tủ có cánh và tay nắm, gạch men, đồ bếp treo, rèm, tranh, mạch gạch sàn.
- **Không nhấp nháy, không moiré:** hoa văn tính theo toạ độ vật thể và seed cố định; sợi vải mờ dần theo khoảng cách máy quay.
  Đo 10 khung liền ở 360×640: độ sáng từng ô 16 px lệch khỏi trung bình hai khung kề 0,15 → 0,24 (town), 2,5 → 3,2 (Roblox, máy đang chạy theo).
- **Sửa lỗi:** `build_grade` rẽ nhầm sang nhánh Blender 5.x trên Blender 4.x (`scene.node_tree` là `None` tới khi bật
  `use_nodes`), nên town/counter dừng với `AttributeError` trên Ubuntu 24.04 (Blender 4.0.2, cũng là máy GitHub). Nay kiểm bằng
  `compositing_node_group`.
- **Đo (máy cloud 4 nhân, Blender 4.0.2, không GPU, giây CPU mỗi khung, 720×1280, 8 mẫu):** town 13,6 → 16,4 (+20%), counter 1280×720
  12,7 → 14,3 (+13%). Town ở 540×960: khoảng 14,9.
  GitHub vẫn giữ 540×960: tập 88 s (2.655 khung) ước tính 2,7 giờ ở 540×960 và 3,2 giờ ở 720×1280 nếu 4 nhân chạy trọn vẹn và
  nhanh bằng máy đã đo; máy GitHub chưa đo nên chưa đủ chắc để tăng dưới hạn 340 phút.

### Tốc độ (24/12, chủ repo "tối ưu quy trình tại làm lâu thế")

Xem trước chạy `blocky.jobs` tiến trình, chỉ cảnh đổi mới dựng lại, `compose.py` chạy nhiều luồng (`COMPOSE_JOBS`). Đo trên máy
cloud 4 nhân, tập 79 s: xem trước 36 cảnh 463 s xuống 261 s, sửa một cảnh 463 s xuống 25 s, ghép 240 khung 88 s xuống 48 s.
Dựng đầy đủ không nhanh hơn: 4 tiến trình (7,8 s/khung) đã là tốt nhất (1 tiến trình 13,8, 2 là 10,5). Giảm `blocky.samples`
8 xuống 4 còn 5,9 s/khung: chưa đổi, chờ chủ repo.

## Dựng trên GitHub (18/12, tự quyết)

Máy cloud của Claude chỉ có 4 nhân, 30 tập × 1,5 giờ là gần hai ngày liền. Repo công khai nên máy chạy GitHub miễn phí,
và `.github/workflows/blocky-render.yml` dựng mỗi brief một máy, song song (tối đa 20).

1. Dựng bản xem trước: máy cloud mất ~8 phút một tập, nên tập mới thêm vào `render-queue/blocky-preview.txt` rồi push;
   `.github/workflows/blocky-preview.yml` dựng song song, mỗi brief một artifact `preview-<name>` (khung từng shot,
   `sheet.jpg`, `beats.md`, `timeline.json`). Tải về, `video-reviewer` chấm, `video-approver` duyệt như trên.
   Sửa lại vài shot thì dựng ở máy cloud (`--preview --shots ...`).
2. Chép `approval.md` của người duyệt thành `<brief bỏ .json>.approval.md` cạnh brief và commit cùng brief.
3. Thêm đường dẫn brief vào `render-queue/blocky.txt` rồi push: workflow tự chạy. Hoặc chạy tay với danh sách brief.
4. `node tools/blocky/queue.mjs check` cho biết brief nào sẽ dựng; brief chưa có file duyệt ghi "Kết luận: DUYỆT" bị bỏ qua.
5. Mỗi máy tải lên artifact `blocky-<name>`: `<name>-no-voice.mp4`, `.srt`, kit, thumbnail, QA, kiểm chính sách.
   Giữ 30 ngày. Video không vào git.

## Thế giới cố định

Thị trấn **Gạch Hồng** (`shotcraft/town-bible.json`): quảng trường lát gạch hồng, cây đa, cột loa phường,
bảng tin, nhà ống nhiều màu, tiệm tạp hoá, quán cà phê vỉa hè. Bốn nhân vật, mỗi người một món đồ nhận ra
ngay ở cỡ thumbnail:

| Nhân vật | Vai | Món đồ |
|---|---|---|
| Bi | người kể, mới chuyển tới | balo cam to có miếng vá vàng hình thoi |
| Na | bạn nhà bên, biết hết luật | áo mưa vàng có mũ trùm |
| bác Lâm | tổ trưởng | loa cầm tay trắng đỏ, tóc bạc |
| cô Tư | tiệm tạp hoá | nón lá |

Một giọng kể duy nhất (Bi, ngôi thứ nhất), giữ nguyên qua mọi tập.

## Brief

`examples/town/*.json`: `format: "town"`, `size: [1080,1920]`, `hook` (1–5 từ, thẻ chữ từ khung 0),
`premise`, khối `town` (luật, khung, cách lách, cái giá, ngoại lệ, lý do thật, cách giải, manh mối gieo
và trả, câu hỏi bình luận), `lines` (mỗi câu một `beat`, `*từ*` để tô vàng) và `shots` dưới mỗi câu
(`see`, `cam` {on, size, az, move}, `actors`, `crowd`, `props`). Shot luôn có `see` tả khung hình.
Đám đông `do: "carry"` tự ôm hộp quà đỏ buộc nơ vàng (tắt bằng `crowd.gift: false`); một nhân vật muốn ôm quà thì ghi `actors[x].gift: true` cùng `do: "carry"`.

### Ba câu hỏi luật (kiểm trước khi viết tiếp)

1. Luật nói được dưới 10 từ không? (`town.rule`)
2. Luật nhìn thấy được trong một khung không? (`town.frame` + `see` của khung đầu)
3. Nghĩ ra được ít nhất 5 cách cả thị trấn lách luật không? (`town.gags`)

### 7 nhịp (tỉ lệ là chỗ nhịp bắt đầu)

| Nhịp | `beat` | Bắt đầu |
|---|---|---|
| Luật + tour các cách lách | `luat` | 0% |
| Cái giá (lời đồn) | `canh-bao` | 8–26% |
| Đến nơi, lỡ phá luật | `den` | 14–34% |
| Gieo manh mối | `manh-moi` | 28–50% |
| Nạn nhân chứng minh cái giá | `cai-gia` | 38–60% |
| Lật: lý do thật | `lat` | 55–80% |
| Giải bằng chính điều bị cấm + vòng lặp | `chot` | 72–92% |

Câu đầu luôn mở bằng "Ở thị trấn này". Mỗi manh mối (`town.seeds`) gieo ở nửa đầu và trả ở cú lật.
Hài trước, ấm sau; không doạ, không bạo lực, không chê ngoại hình. Mỗi tập một luật mới.

### Dựng cho từng tập: biển, bảng, ghế, đồ vật (18/12)

Thị trấn giữ nguyên qua mọi tập (cùng cây đa, loa, bảng tin, nhà Bi, tiệm cô Tư...). Mỗi tập đổi phần sau trong khối `town`
(mặc định là tập "Ghế của bà"):

- `sign`: chữ trên biển dưới loa phường, viết hoa, ngắn (vd `"CẤM CHẠY"`). Một shot đổi được bằng `props.sign`.
- `board`: bảng tin vàng `{ "head": "...", "count": "...", "reveal": "...", "tick": ["...", "..."], "spin": {"from": 0, "to": 365, "suffix": " NGÀY"} }`.
  Shot dùng `props.board_reveal` (đổi `head` thành `reveal`), `props.calendar_spin`, `props.calendar_tick`, hoặc `props.board` để ghi đè.
- `stools`: `false` thì quảng trường không có 100 ghế, xích, ghế xanh (mọi tập mới trừ khi luật cần ghế).
- `things`: đồ vật của tập, dựng bằng khối trong `tools/town/things.py`:
  `{ "id": "dieu", "kind": "kite", "at": "square", "off": [3, 2], "z": 9, "color": [0.95, 0.3, 0.3], "scale": 1, "yaw": 0, "text": "...", "hidden": true }`.
  Loại có sẵn (`kind`): kite, umbrella, balloon, lantern, clock, flowerpot, flower, tree, chicken, dog, cat, bicycle, bucket,
  crate, bell, drum, letterbox, letter, icecream, book, camera, phone, signpost, banner, ladder, cake, basket, ball, paintcan,
  bottle, door, watertower, table, pile, tv. Đồ có chữ: signpost, banner, crate, watertower.
  Máy quay nhắm được vào đồ vật: `cam.on: "<id>"`.
- Mỗi shot dàn đồ vật bằng `props`: `show`/`hide` (danh sách id), `anim` `{id: spin|bob|sway|fall|rise|pop|shake|roll|pulse}`
  (đồng hồ `spin` quay kim, chuông `sway` đung đưa), `move` `{id: [dx, dy]}` trượt trong shot, `hold` `{actor: id}` cầm tay phải,
  `text` `{id: "chữ mới"}`.
- Dáng người (`do`): walk, run, stand, sit, wave, point, shout, laugh, cry, cover, nod, shock, dance, freeze, pull, knit, drink,
  chin, hang, phone, hold, hold-high, walk-hold, tiptoe, walk-back, bow, clap, look-up, think, sleep-lean, rub-back...
  (`node -e "import('./tools/town/episode.mjs').then(m=>console.log(m.DOS))"`).
- Vai phụ: `extra` là cook, granny, young-woman, boy, girl, old-man, postman, farmer, guard, hoặc tự chọn màu
  `{ "shirt": [r,g,b], "pants": [...], "hair": [...], "wear": ["hair"], "kid": true }`.

`episode.mjs` kiểm hết các tên trên trước khi dựng.

## Nhịp và chữ

- Dài 60–100 s. Giọng kể ~4,4 âm tiết/giây; tiếng Việt đếm theo âm tiết (từ có gạch nối đếm từng phần,
  số đếm theo cách đọc: 64 = 3 âm tiết).
- Tập ngắn đặc biệt tự khai báo khung dài riêng trong brief: `town.duration`, vd `[25, 40]` cho bản 30 s
  (`examples/town/khoc-mot-minh.json`); thiếu trường này thì bộ kiểm dùng 60–100 s như cũ.
- Shot ≤ 3,2 s (cứng 4,6 s), cắt theo câu.
- Phụ đề hiện **từng chữ** đúng lúc đọc, cụm 2–4 âm tiết, chữ trắng viền đen, `*từ nhấn*` màu vàng,
  đặt trên 20% đáy và lệch trái khỏi cột nút bên phải. `.srt` một dòng mỗi câu để chủ repo tự thu giọng.
- Bản giao: `<tên>-no-voice.mp4` không lời, không nhạc (tiếng nền + tiếng động + hiệu ứng) và `.srt` (chủ repo 18/12).

## Tập mẫu

`examples/town/ghe-cua-ba.json` "Ghế của bà": thị trấn cấm ngồi; 99 ghế đỏ chờ bà của Bi suốt 40 năm,
ghế thứ 100 nằm trong balo; Bi ngồi xuống thay bà, loa hát trọn bài và cả thị trấn được ngồi. 88 s, 45 shot.

`examples/town/khoc-mot-minh.json` "Khóc một mình": bản ngắn 30 s, 13 câu, 18 shot — thị trấn cấm khóc một mình,
Bi mới tới ngồi khóc một mình trên bậc thềm, và lần đầu bác Lâm khóc cùng cả phố.
