# Luật: Pipeline, GitHub Actions và lưu ý khi sửa code

Đọc khi sửa code hoặc cần biết công cụ nào làm gì. Lời chủ repo giữ nguyên văn.

- **GitHub Action:** `.github/workflows/comic-history.yml` (chạy tay, input `brief` hoặc
  `brief_json`), dùng secret `GEMINI_API_KEY` của repo do chủ repo tự thêm. Gói tải về có mp4,
  bản không lời, `.srt`, kit, thumbnail và contact sheet.
- **Tiêu đề thành video và Blender:** [docs/title-to-video.md](../title-to-video.md),
  [docs/narration.md](../narration.md), README mục 1.
- **Style reel trên GitHub (18/12, chủ repo "dựng hết sau đó tôi chỉ cầm về trên máy cá nhân"):**
  `.github/workflows/style-reel.yml` (chạy tay) dựng mỗi style Lemo một đoạn 7 s trên máy GitHub, ghép thành
  `style-reel*.mp4` dưới 100 MB + `.srt` chương + `styles.md`, kèm từng đoạn riêng và 8 card shotcraft có code.
  Chi tiết: [docs/style-reel.md](../style-reel.md).
- **Shotcraft reel (18/12, chủ repo "tôi muốn dựng hết", chọn "Dùng code gốc"):** `.github/workflows/shotcraft-reel.yml`
  dựng đủ 150 style shotcraft bằng code Remotion gốc của video-shotcraft (Apache 2.0, chép vào `shotcraft/remotion/`,
  1920×1080), chấm % giống video mẫu gốc bằng SSIM. Chi tiết: [docs/shotcraft-reel.md](../shotcraft-reel.md).
- **Lemo reel (18/12, chủ repo "vậy còn lemomo thì sao"):** `.github/workflows/lemo-reel.yml` dựng 95 style Lemo-Opuscar
  bằng code demo gốc (MIT, chép vào `shotcraft/lemo-opuscar/original/`, ghi công `NOTICE.md`), chấm % giống phim demo gốc
  và chấm luôn bản preset của style reel. Không nhập `living-screencast`; 3 style cần ảnh Codex trả phí không dựng code gốc.
  Chi tiết: [docs/lemo-reel.md](../lemo-reel.md).
- **Môi trường cloud của Claude:** Remotion không render được (tải Chrome bị chặn); Blender và
  ffmpeg chạy được. Một lần chạy GitHub Action comic-history mất khoảng 5 phút.
- Đừng sửa `make-comic.sh` khi một lần render đang chạy: bash đọc script dần dần nên lần chạy
  đó sẽ hỏng.
- Không dùng hình người thật, cờ hay biểu tượng chính trị trong phim.
- `npm test` phải xanh trước khi push.
- **Dựng khối nhanh hơn (24/12, chủ repo "tối ưu quy trình tại làm lâu thế"):** một khung chỉ được phụ thuộc vào timeline
  và số khung, không vào khung dựng trước đó trong cùng tiến trình (nhờ vậy mới chia tiến trình và dùng lại được). Xem
  trước chạy `blocky.jobs` tiến trình; chỉ cảnh đổi mới dựng lại; `compose.py` chạy nhiều luồng (`COMPOSE_JOBS`).
  Đo trên máy cloud 4 nhân, tập 79 s: xem trước 36 cảnh 463 s xuống 261 s, sửa một cảnh 463 s xuống 25 s, ghép 240 khung
  88 s xuống 48 s. Dựng đầy đủ không nhanh hơn: 4 tiến trình (7,8 s/khung) đã là tốt nhất (1 tiến trình 13,8, 2 là 10,5).
  Giảm `blocky.samples` 8 xuống 4 còn 5,9 s/khung, chưa đổi, chờ chủ repo.
- **Khung dựng khối theo mã (23/12):** `tools/render-cache.mjs` gắn khung Blender với brief, code cảnh và chất lượng. Bản xem
  trước không đổi thì không dựng lại sau khi duyệt; sửa shot, bối cảnh hay look thì khung cũ bị bỏ; dựng dở thì chạy lại lệnh cũ
  để đi tiếp. Đổi tiêu đề, phụ đề, kit không phải dựng lại khung.
- **Số đo dùng lại (23/12):** `qa-video.mjs` và `frame-quality.py` lưu số đo theo nội dung file trong `.cache/` (`--fresh` để đo
  lại); review AI của cùng một kịch bản hay cùng bộ khung lấy từ `.cache/llm` (`LLM_CACHE=0` để hỏi lại).
