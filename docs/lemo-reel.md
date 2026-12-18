# Lemo reel: dựng 99 style Lemo-Opuscar bằng code gốc

Chủ repo 18/12 ("vậy còn lemomo thì sao", gửi link lemomo-ai): làm cho Lemo như đã làm cho shotcraft
([shotcraft-reel.md](shotcraft-reel.md)): dựng từng style bằng code demo gốc trên GitHub, đo xem giống
phim demo gốc bao nhiêu %, và đo luôn bản preset tự viết đang dùng ([style-reel.md](style-reel.md)).

## Code gốc nằm ở đâu, giấy phép gì

- `shotcraft/lemo-opuscar/original/`: code demo của lemomo-ai/lemo-opuscar, revision `439b98a`. Theo
  LICENSE upstream, code (`core/`, `tools/`, code từng demo, dữ liệu, config) là **MIT**; phim demo là
  CC BY 4.0; hướng dẫn `STYLE.md` và `demo/prompts/` là CC BY-NC 4.0 (đã có ở `../styles/`, không chép
  lại); font, dữ liệu bên thứ ba giữ giấy phép riêng (`REUSE.toml`, `LICENSES/`). Ghi công: `NOTICE.md`.
- Không nhập: `living-screencast` (vẽ Clawd và giao diện app Claude, upstream ghi là không cấp phép).
- Nhập nhưng không dựng code gốc: `comic-history`, `manga-panels`, `text-flash-cuts`. Ảnh của ba style
  này do Codex CLI (trả phí) vẽ và không có trong git upstream. Vẫn đo bản preset của repo với phim gốc.
- Nhập lại từ một bản clone upstream: `node tools/lemo-reel/import-original.mjs <thư mục clone>`
  (ghi `styles.json`: số thứ tự, độ dài phim, khung style, đoạn 8 giây quanh khung style, `needs`).

## Dựng thế nào

Workflow **lemo reel** (`.github/workflows/lemo-reel.yml`, chạy tay; input `styles`, `shards`,
`compare`, `log_preview`). Mỗi shard:

1. `npm ci` trong `original/` (playwright-core, three), cài Chromium headless của Playwright, venv Python
   theo `requirements.txt`.
2. Với mỗi style: chạy `build.sh` của demo nhưng bỏ từng bước giọng, nhạc, tiếng động, ảnh AI và dừng
   trước bước render phim (`tools/lemo-reel/prep.mjs`); giữ bước tải font, dữ liệu, sinh khung. Không cần
   key nào. Trang nào đọc độ dài câu thoại (`out/voice/dur.json`) thì lấy từ `.srt` của style
   (`tools/lemo-reel/voice-stub.py`). Python của bước prep gửi một user-agent chung
   và chờ rồi thử lại khi nguồn báo quá tải (429, 503) (`tools/lemo-reel/pyshim/`), vì vài nguồn dữ liệu
   công khai chặn user-agent mặc định của urllib và archive.org giới hạn máy CI.
3. Dựng đoạn 8 giây quanh khung style ở 1920×1080, 24 fps: trang HTML qua `window.render(t)`
   (`tools/lemo-reel/render-window.mjs`, dùng `core/render/page.mjs` gốc; mỗi khung chờ tối đa 15 phút vì
   WebGL chạy bằng CPU, trượt thì thử lại một trình duyệt); `firefly-pointillism` và
   `oscilloscope-math` qua `film.py` Python của chúng (Manim cho oscilloscope).
4. Tải phim demo gốc từ release `films` của upstream, chấm và ghép ô so sánh phim gốc | code gốc | preset.

Job `join` ghép các đoạn thành `lemo-reel*.mp4` dưới 100 MB (đoạn nào cũng có nhãn `#NNN id`),
`.srt` chương, contact sheet, `styles.md` (bảng điểm) và `compare-NN.jpg` (20 style một tờ).
Với `log_preview`, log in ảnh nhỏ từng đoạn và các tờ so sánh dạng base64, để đọc được kết quả từ
môi trường cloud của Claude (không tải được artifact).

## Ba cách chấm

- **Code gốc, cùng giây:** SSIM từng khung đoạn dựng với đúng đoạn đó trong phim gốc, 640×360
  (`tools/shotcraft-reel/similarity.mjs`, như shotcraft).
- **Code gốc, khung giống nhất** và **preset hiện tại, khung giống nhất:** mỗi khung của đoạn dựng
  (2 khung/giây, 192×108, xám) tìm khung giống nhất trong cả phim gốc, lấy trung bình
  (`tools/lemo-reel/bestmatch.py`). Dùng cho preset vì preset dựng cảnh khác, không cùng dòng thời gian.

Phim gốc có thêm phụ đề và lớp hậu kỳ trộn lúc master, nên code gốc khó đạt 100% cùng giây.

## Giới hạn

- Môi trường cloud của Claude không tải được Chrome, nên chỉ dựng được trên GitHub Actions.
- Bước prep tải font từ github.com/google/fonts và vài nguồn dữ liệu công khai; nguồn nào hỏng thì style
  đó có thể thiếu chữ hoặc nền, log ghi `optional file missing`.
- `demo/test.js` của 9 style được giữ vì `main.js` import nó (không phải file test); các thư mục `test/`
  khác của upstream không nhập. `npm test` chỉ chạy `test/` và `tools/` của repo, không chạy test của code gốc.
- Video không lên git; file chỉ nằm trong artifact của lần chạy.
