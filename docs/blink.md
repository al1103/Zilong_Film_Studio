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
| `tools/blink/faces.py` | mặt khối + mặt `blink` (mắt nhắm) |
| `tools/blink/compose.py` | thước tuổi, BLINK!, phụ đề, `.srt`, kit tiếng Anh, thumbnail; `--preview` cho ảnh duyệt |
| `tools/blink/audio.py` | âm thanh bằng code: ambience + foley + hard SFX, không nhạc, không lời; `--stems` tách 3 lớp |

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

Ghi chú âm thanh (18/12): mix hoàn chỉnh đi qua `loudness.sh ... -13.3 0.7` (true peak AAC dưới −1 dBTP), nên đo ra
khoảng −14,9 LUFS, chừa chỗ cho giọng chủ repo lồng sau. Ba stem trong `stems/` dùng chung một hệ số (không cắt đỉnh),
nên tổng của chúng nhỏ hơn mix khoảng 6–7 dB; khi trộn với giọng thì kéo cả ba lên cùng một mức.
