# Video dài (long-form, 16:9)

Thể loại `longform`: phim lịch sử 8–25 phút kiểu giải thích bằng bản đồ và rối giấy, khung 1920x1080,
30 fps. Học từ bốn tài liệu trong [references/longform/](references/longform/) (style guide cut-out 2D,
remake plan, kịch bản Emu War đầy đủ và bản mẫu). Các tài liệu đó chỉ là nền; khi khác file này hoặc
[retention-rules.md](retention-rules.md) thì theo đây.

## Chạy

```
PUPPET_SHEETS=<thư mục tờ nhân vật> bash make-comic.sh examples/longform/emu-war.json out/emu-war.mp4
```

Brief có `"format": "long"` và `"genre": "longform"`. `make-comic.sh` đọc `format` và đặt
`COMIC_FORMAT=long` cho mọi bước (khung 16:9, vùng an toàn riêng, phụ đề ở 86% chiều cao). Phim
9 phút khoảng 16.500 khung, dựng mất chừng một giờ trên 4 nhân.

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
kết không cần câu hỏi hay quay vòng; 140–190 từ/phút; 8–25 phút. Vẫn một ý mỗi nhịp (tối đa 2 con số
trong lời), số từ 1.000 có so sánh đời thường. Thứ tự ưu tiên: sự thật, rồi nhịp, rồi cách kể.
