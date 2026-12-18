# Every Time I BLINK, I Get 1 Year OLDER! (kênh truyện tiếng Anh)

Kênh thứ hai dựng bằng bộ khối 3D (tools/blocky), lần này bằng tiếng Anh cho trẻ em. Chủ repo gửi bộ hồ sơ sản
xuất ngày 18/12 ("thêm 1 kênh nũa") và chọn **3D Blender** thay cho 2D vector ghi trong hồ sơ.

## Luật của kênh

- **Một luật:** mỗi lần Toby chớp mắt, cậu già thêm một tuổi. Bắt đầu 9 tuổi.
- **16:9, chương 45–90 s**, 14 chương = 12–16 phút. Chương 1 chạy 45 s.
- **Lần chớp đầu trước 15 s**, chương 1 có 3 lần chớp trong phút đầu.
- **Sau mỗi lần chớp** (bộ kiểm chặn nếu thiếu): cận cảnh đồng hồ cổ tay + câu "Age: ten." (số viết bằng chữ),
  và một cảnh so sánh cỡ (`low` hoặc `compare`) trong 3 cảnh tiếp theo.
- **HUD:** thước tuổi bên phải 9 / 16 / 25 / 40 / 70 / 100, mũi tên đỏ leo theo tuổi, nhãn AGE dưới thước,
  chữ BLINK! bật lên ở mỗi lần chớp, nhãn CHAPTER góc trái.
- **Phụ đề tiếng Anh 1–5 từ**, mỗi người nói một màu (`speakers` trong bible). `.srt` có tên người nói ở đầu để thu giọng.
- **Chữ vàng YOUNG:** mỗi chương giấu một chữ, trên màn hình ≥ 1,5 s (chương 1: Y trên hũ bánh quy).
- Chương kết bằng câu nhử sang chương sau (`blink.next`), trừ chương 14.
- Câu chữ an toàn cho trẻ em; không chữ số trong lời thoại.

## Nhân vật và tuổi (`shotcraft/blink-bible.json`)

Toby (áo hoodie xanh lá ngôi sao vàng, quần xanh dương, đồng hồ cổ tay vàng), Mom (áo vàng, búi tóc thấp),
Dad (áo len cam gỉ, mũ lưỡi trai xanh than, không kính; luôn cầm máy ảnh), Pip (em gái 6 tuổi, yếm xanh ngọc, đuôi ngựa lệch có nơ đỏ).
Dấu hiệu tuổi đi theo `ages.keys`: chiều cao (cm → tỉ lệ), màu tóc (đen → xám → trắng), kính từ 25, râu từ 40,
lưng còng và gậy từ 70. Bảng màu cảnh nguội và tối dần theo tuổi (`ages.palette`). Ảnh mẫu: `--lineup`.

**Khác kênh mẫu:** không dùng gia đình nhiều màu, em gái váy hồng hai bím, hay câu "Every cute / good night" của
kênh mẫu (danh sách `avoid` trong bible, bộ kiểm chặn). Không logo hay chữ Roblox.

## Dựng

```bash
bash make-blink.sh examples/blink/blink-ch1.json            # kiểm, bản xem trước, sheet.jpg rồi dừng
LOOK_APPROVED=1 bash make-blink.sh examples/blink/blink-ch1.json   # dựng đủ, nhạc, phụ đề, kit
blender -b --factory-startup --python tools/blink/kitchen.py -- --timeline tl.json --faces F --out D --lineup
```

| File | Việc |
|---|---|
| `tools/blink/episode.mjs` | kế hoạch thời gian, sự kiện tuổi, bộ kiểm chương, bảng beat |
| `tools/blink/kitchen.py` | bếp 3D, dàn nhân vật, Toby theo tuổi, đồng hồ cổ tay, lấp lánh khi chớp, bụi hắt hơi, bảng luật |
| `tools/blink/faces.py` | mặt khối + mặt `blink` (mắt nhắm), `yawn` (ngáp: mắt híp, miệng mở cao, nước mắt), `squint` (nheo mắt nhìn: khe mắt hẹp còn thấy con ngươi, mày cau, miệng mím) |
| `tools/blink/compose.py` | thước tuổi, BLINK!, phụ đề, `.srt`, kit tiếng Anh, thumbnail; `--preview` cho ảnh duyệt |
| `tools/blink/audio.py` | âm thanh bằng code: ambience + foley + hard SFX, không nhạc, không lời; `--stems` tách 3 lớp |
| `tools/blink/loudness.py` | đưa mix về −14 LUFS ±0,2 (đo trên bản AAC thử), true peak ≤ −1 dBTP; `--check` đo lại mp4 giao |
| `tools/blink/probe.py` | đọc `letters.json` / `overlap.json`, in cảnh hỏng; `--full` gộp số đo của bản đầy đủ |

### Kiểm thư vàng trên màn hình (`letters.json`)

Bản xem trước chiếu thư vàng (`gold-letter`, `W['letter']`) lên camera bằng `world_to_camera_view` mỗi 0,1 s của
mọi cảnh có thư, cho cả chương (kể cả khi chỉ dựng lại vài cảnh). Thư "thấy được" khi nằm trước camera, ≥ 50% khung
bao trong hình, cao ≥ 40 px ở 1080p, và ≤ 50% bị che (bắn tia từ camera, bỏ vật ẩn). Giây "đọc được" (`visibleSec`) chỉ đếm mẫu đạt
**cả ba** điều kiện (trong khung, ≥ 40 px, ≤ 50% bị che; 18/12: trước đó chữ bị tay che hết vẫn được tính).
`letters.json` giữ từng mẫu (`rows`), `probe.py` đếm lại theo đúng luật này (`readable()`), bản đầy đủ cũng vậy. Kết quả ở `<work>/letters.json`
(mỗi cảnh: `visibleSec`, `offscreenSec`, `smallSec`, `occludedSec`, `maxHeightPx`; tổng `visibleTotal`).
`make-blink.sh` chạy `python3 tools/blink/probe.py <work> --min 1.5` sau sheet và **dừng khi tổng dưới 1,5 s**
(`blink.letterMin` trong `opuscraft.config.json` nếu có), in cảnh nào ngoài khung, nhỏ dưới 40 px hay bị che.
`LETTER_CHECK=0` bỏ qua cho một lần chạy. Bản đầy đủ ghi số đo từng khung vào `<work>/probe/render-*.json`;
`probe.py <work> --full` gộp thành `letters-full.json` (chỉ báo, không dừng). Chỉ đo, không dựng lại:
`kitchen.py ... --preview --probe-only`.

### Dòng thêm cho mô tả kit (`kit.notes`)

Brief có thể ghi `"kit": { "notes": ["..."] }`: tối đa 3 dòng, mỗi dòng ≤ 160 ký tự, không link, qua bộ kiểm chữ an
toàn cho trẻ. `compose.py` (`write_kit`) chèn chúng ngay dưới `premise` trong mục Description của `.kit.md`. Dùng cho
câu an toàn dưới một trò đùa trẻ có thể bắt chước, ví dụ chương 2:
`"kit": { "notes": ["Cartoon gag: never tape your eyes open, this is just a cartoon. Blinking keeps eyes safe."] }`.

### Tư thế riêng của kênh (`do`)

Ngoài các tư thế của bộ khối (`act()` trong tools/blocky/kit.py), `kitchen.py` `stage_person` có thêm: `photo`,
`look-hands`, `measure`, `crouch` (cúi rạp người núp: hông hạ, đùi ra trước, người gập trên gối, mặt vẫn ngẩng lên),
`point-self` ("tớ á?": tay phải đặt lên ngực mình, tay trái buông).

### Diễn viên chồng lên nhau (`overlap.json`)

Cùng lúc, mỗi cảnh đo ở 10%, 50%, 90% thời lượng: mỗi diễn viên là một hình chữ nhật xoay (thân 0,5 × 1,0; tay
0,6 × 2,0) trên mặt sàn, kiểm cắt nhau bằng trục phân tách. `inside` = thân lún vào nhau > 0,05 (thấy rõ người nọ
trong người kia), `tight` = tay có thể chạm. Ghi `<work>/overlap.json`, **chỉ cảnh báo**, không chặn. Khoảng cách an
toàn khi đứng cạnh nhau: lệch ngang **±2,4** (an toàn); **±1,7 là quá gần** (vai và tay xuyên nhau). Đứng trước sau
thì lệch sâu ≥ 1,2. Bỏ qua người ngoài khung hoặc khác tầng (z lệch > 3).

### Tiếng theo cảnh (`sfx` trong shot)

Shot có thể ghi `"sfx"`: một tên, một `{ "kind": tên, "at": giây trong cảnh, "gain": 0–2 }`, hoặc danh sách các
thứ đó. `episode.mjs` kiểm tên có trong `SHOT_SFX` của `tools/blink/audio.py`, `at` ≥ 0 và không quá độ dài cảnh,
`gain` trong (0, 2]. Tên hợp lệ: `pop poof whoosh sparkle flash flash-pop shutter clink step thud ding chop latch
drip click lamp whistle boing kick tink sneeze tv-on ring chime glitch beep shake snap scrape cloth popper`.
Bộ kiểm chữ an toàn cho trẻ cho phép "date" (Save the date); "dating" và các từ yêu đương vẫn bị chặn.

### Hiệu ứng theo bối cảnh (`setfx`)

| Bối cảnh | setfx | Việc |
|---|---|---|
| kitchen (`shotcraft/blink-sets/kitchen.json`) | `steam` | hơi bốc từ ấm trên bếp và từ cốc đang cầm (`mug`) |
| | `toaster-pop` | cần gạt hạ, bánh mì bật lên ở 40% cảnh, tiếng `latch` + `pop` + `tink` |
| | `lights-dim` | đèn bếp tối dần còn ~35% trong 40% đầu cảnh, tiếng công tắc |
| living | `tv-call` | TV sáng (emission 1,3) hiện Bà đang vẫy tay, ảnh dựng sẵn `<work>/tv-call.png`, đẩy chậm 4% |
| | `call-blur` | cùng ảnh nhưng mờ; ở cảnh gọi toàn màn hình thì camera lấy nét sâu (DOF) làm phòng nhoè |
| school | `photo-light` / `flash-off` | đèn máy ảnh nháy; `flash-off`: đèn và mặt đèn máy ảnh cầm tay tắt hẳn, tiếng click |
| bedroom | (biến thể `night`) | đèn đầy 500, nền 0,2: tối nhưng vẫn thấy mặt |
| | (nằm ở `bedroom-bed-lie`) | nằm ngửa, đầu trên gối quay ra máy, chăn phẳng bo tròn phủ từ chân tới cổ (tay giấu dưới chăn) |
| school | `bell` | chuông reo 1,5 s rồi búa dừng, chuông ngân tắt dần ~1 s (âm thanh và hình cùng nhịp) |

Đồ cầm tay mới: `photo-print` (ảnh in ba đứa trẻ, quay ra camera khi `do` là `phone` hoặc `point`). `tape-eyes`
là hai dải băng trong dán đúng mí mắt mọi cỡ tuổi (Toby 9–34, Pip), đầu băng màu vàng nằm trước tóc mái.

Máy cloud: xem trước 16 cảnh ~35 s; bản đầy đủ 45 s ở 960×540, 8 mẫu, vẽ cách khung ~10–15 phút với 2 tiến trình.
Hỏi chủ repo trước khi dựng bản đầy đủ. Video không lên git.

## Studio

Hồ sơ `blink` trong `shotcraft/studio-profiles.json` (3D, 1920×1080). Cổng A2: `node tools/blink/episode.mjs <brief>`.

## Đầu ra giao (chủ repo 18/12)

Mỗi chương giao đúng hai file: `<tên>-no-voice.mp4` (không lời, không nhạc; tiếng chỉ có ambience, foley, hard SFX)
và `<tên>.srt` để chủ repo tự lồng tiếng. `stems/ambience.wav`, `foley.wav`, `sfx.wav` nằm cạnh để trộn lại dưới
giọng. Kit và thumbnail vẫn được ghi kèm.

## Chương 1: sinh nhật 9 tuổi

Mạch chương 1 không theo bản nháp bữa sáng + bảng luật của bộ hồ sơ, vì quá giống chương 1 truyện Nhà Bin (cùng bộ
dựng 3D). Ba lần chớp đến từ chính truyền thống sinh nhật: đèn flash máy ảnh của bố, pháo giấy của Pip, mẹ bảo
"nhắm mắt ước đi". Kết: mắt Toby khô dần, sắp phải chớp, mở sang chương 2 "Tape my eyes open".

Ghi chú âm thanh (18/12): chương 1 giao qua `loudness.sh ... -13.3 0.7` và đo ra −14,9 LUFS (bộ giới hạn ăn mất
phần tăng, 3 vòng không đủ). Từ chương 2, `make-blink.sh` dùng `tools/blink/loudness.py`: tăng + giới hạn đỉnh lặp
tới khi mix nằm trong −14 ±0,2 LUFS, đo trên bản AAC 192k thử (true peak ≤ −1 dBTP), rồi đo lại mp4 giao
(`--check`, báo nếu lệch quá ±0,5). Chương 1 không dựng lại. Ba stem trong `stems/` dùng chung một hệ số (không cắt đỉnh),
nên tổng của chúng nhỏ hơn mix khoảng 6–7 dB; khi trộn với giọng thì kéo cả ba lên cùng một mức.
