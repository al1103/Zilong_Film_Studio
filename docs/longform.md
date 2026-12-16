# Video dài (long-form, 16:9)

Thể loại `longform`: phim lịch sử 5–25 phút kiểu giải thích bằng bản đồ và rối giấy, khung 1920x1080,
30 fps. Học từ bốn tài liệu trong [references/longform/](references/longform/) (style guide cut-out 2D,
remake plan, kịch bản Emu War đầy đủ và bản mẫu). Các tài liệu đó chỉ là nền; khi khác file này hoặc
[retention-rules.md](retention-rules.md) thì theo đây.

## Chạy

```
PUPPET_SHEETS=<thư mục tờ nhân vật> bash make-comic.sh examples/longform/emu-war.json out/emu-war.mp4
```

Brief có `"format": "long"` và `"genre": "longform"`. `make-comic.sh` đọc `format` và đặt
`COMIC_FORMAT=long` cho mọi bước (khung 16:9, vùng an toàn riêng, phụ đề ở 86% chiều cao). Phim
7 phút khoảng 12.600 khung, dựng mất chừng 30–40 phút trên 4 nhân (khung PNG chiếm ~2,5 MB mỗi khung,
cần ~35 GB đĩa trống). Video dài mã hoá ở `GRADE_CRF=23` để mỗi file dưới 100 MB.

## Lời đọc dẫn nhịp: không có khoảng lặng

- **Độ dài nhịp theo lời đọc:** với `longform` (hoặc brief có `"fitBeats": true`), mỗi nhịp dài đúng
  0,25 s + lời đọc + ~1 s đuôi (`"fitTail"` đổi đuôi), tối thiểu 4 s (`"minSeconds"` trên nhịp đổi).
  `durationSeconds` trong brief chỉ còn là thang thời gian để đặt sự kiện: mọi `at`, `until`,
  `then[].at` được co giãn cùng tỉ lệ, nên hình vẫn khớp chữ. `"fitBeats": false` giữ lưới cũ.
- **Nhịp dừng có chủ ý:** `"hold": true` giữ nguyên `durationSeconds` (vd. "Never forget" ở cuối).
- **Tốc độ giọng mẫu:** video dài đọc ~165–175 từ/phút khi nói (flite rms, `OPUSCRAFT_FLITE_TEMPO=1.06`),
  Shorts dùng 1.23 (~185 từ/phút khi nói). `.srt` theo đúng nhịp này để chủ repo tự thu giọng.
- **QA `silence`:** `qa-video` (khi có brief đã đọc) trượt nếu giữa hai câu thoại có khoảng lặng quá
  `narration.maxGapSeconds` (3 s), trừ nhịp `hold`; ghi chú báo luôn số từ/phút lúc đang nói.
- **Màn chiếu lớp học (T2) không để trống:** đặt thẻ `number`/`stamp` lên vùng màn (toạ độ panel) đúng
  lúc lời đọc nhắc tới.

## Chia phần (`parts`)

Phim dài có thể cắt làm hai video, mỗi phần tự đứng được:

```json
"parts": {"at": 14, "tease": {beat}, "opener": {beat}}
```

`at` là nhịp mở phần 2 (cắt đúng chỗ nghỉ giữa hai nhịp). `tease` là một nhịp thêm cuối phần 1: một câu
nhử sang phần 2. `opener` là nhịp thêm đầu phần 2 (~6 s, `role: "hook"`): thẻ "Part 2" + một câu tóm
tắt có hook ≤12 từ, để người chưa xem phần 1 không bị thả vào giữa chuyện. Phim đầy đủ không có hai nhịp
này. `make-comic.sh` gọi `tools/comic-history/parts.sh`, ra `<phim>-part1/2.mp4`,
`<phim>-no-voice-part1/2.mp4`, `.srt`, `.kit.md`, 3 ảnh bìa cho từng phần, và chạy QA từng phần.

## Các loại cảnh T1–T8

Mỗi beat ghi `scene` (T1–T8) và `act` (số màn). QA kiểm bằng `checkScenes`.

| Loại | Là gì | Dựng bằng |
|---|---|---|
| T1 | Cảnh nhân vật nói chuyện | panel `scene` (sân khấu phẳng hoặc ảnh nền) + rối giấy |
| T2 | Người dẫn chuyện / lớp học | panel `scene` `indoor` có `screen`, `shelf` |
| T3 | Bản đồ giải thích | panel `atlas`: mũi tên, tuyến hành quân, dải, số lớn |
| T4 | Hành động, gag | panel `scene` ngoài trời, nhân vật vào ra theo `until` |
| T5 | Chèn tư liệu (biểu đồ, giấy tờ) | thẻ `slip`, `number`, `stamp` trên cảnh |
| T6 | Zoom nhấn mạnh | `camera.zoom` + `focus` vào một nhân vật |
| T7 | Thẻ tiêu đề | panel `scene` tối + event `title` |
| T8 | Phần kết "tư liệu thật" | **vẽ theo phong cách phim**; tư liệu thật chỉ khi chủ repo đưa file có giấy phép |

Bắt buộc có T2, T3 và T7. Cắt cảnh theo câu thoại (`camera.enter: "cut"`); phụ đề đặt sau cùng, trên mọi lớp.

## Panel cảnh (`kind: "scene"`)

```json
{"id": "farm", "kind": "scene", "horizon": 0.52, "image": "emu-war-farm.png",
 "props": [{"kind": "fence", "at": [0.5, 0.6], "w": 0.95, "h": 0.07, "posts": 10}]}
```

- Toạ độ trong cảnh là phần của khung: `[x, y]` từ 0 đến 1, `y` là chân nhân vật.
- `image`: ảnh nền chủ repo vẽ, tìm trong `$BACKDROPS` (mặc định thư mục của brief). Không có ảnh thì
  dựng sân khấu phẳng: trời, đất dưới `horizon`, đạo cụ `hill`, `water`, `wheat`, `bush`, `fence`,
  `desk`, `screen`, `shelf`, `window`. `indoor: true` dùng tường thay trời; `sky`, `ground` đổi màu.
- `dark: true` cho thẻ tiêu đề và cảnh kịch tính (chấm màu tối riêng).
- Bảng màu phe chỉ hiện trên bản đồ, không hiện trên cảnh.

## Dàn nhân vật (`comic.cast`) và `who`

Phim dài cần nhiều nhân vật mỗi phe. Khai báo trong `comic.cast`, event `puppet` ghi `who`:

```json
"cast": {"meredith": {"side": "A", "name": "the artillery major in command",
                      "puppet": {"look": "..."}},
         "emu": {"side": "B", "kind": "bird", "puppet": {"look": "..."}}}
```

- Mỗi nhân vật một tờ `<tên>.png` trong `PUPPET_SHEETS` (ví dụ `meredith.png`, `emu.png`).
- `kind: "bird"`: tờ theo bố cục chim (đầu không cổ, mào, thân có cổ dài, cánh, chân ba ngón).
- Người thật chỉ vẽ thành nhân vật hoạt hình theo vai, không vẽ giống ảnh thật.
- Một tờ dùng lại cho cả đám đông (lính, emu, nông dân).
- Prompt vẽ: `python3 tools/comic-history/sheets.py <brief> <thư mục>` không có key, ra `prompts.json`.

## Quy tắc của chủ repo thắng tài liệu

- **Không giọng đọc**: giao bản `-no-voice.mp4` + `.srt`, chủ repo tự thu giọng. Giọng máy chỉ để căn nhịp.
- **Nhân vật giữ nguyên cách vẽ của chủ repo**; nhân vật mới thì đưa prompt trước, có tờ rồi mới dựng.
- **Sự thật trước**: kiểm từng chi tiết với nguồn, ghi chỗ đã sửa (ví dụ
  [examples/longform/emu-war.facts.md](../examples/longform/emu-war.facts.md)). Gag dựng thêm phải lộ rõ là gag;
  không bịa tiêu đề báo, ảnh chụp màn hình hay bình luận "thật".
- **Tư liệu thật (T8)**: chỉ dùng file chủ repo cung cấp kèm giấy phép (`media: [{file, licence}]`
  trên beat, QA đòi đủ hai trường). Không có thì vẽ phần kết theo phong cách phim.

## Quy tắc nhịp (`genre: "longform"`)

Hook ≤12 từ, giọng vào trong 1 giây; 8–80 nhịp lộ thông tin, mỗi nhịp 5–60 giây; twist ở 50–85%;
kết không cần câu hỏi hay quay vòng; 140–190 từ/phút; 5–25 phút; không lặng quá 3 s giữa hai câu. Vẫn một ý mỗi nhịp (tối đa 2 con số
trong lời), số từ 1.000 có so sánh đời thường. Thứ tự ưu tiên: sự thật, rồi nhịp, rồi cách kể.
