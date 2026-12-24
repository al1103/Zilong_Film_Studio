# Luật: Pipeline, GitHub Actions và lưu ý khi sửa code

Đọc khi sửa code hoặc cần biết công cụ nào làm gì. Lời chủ repo giữ nguyên văn.

- **GitHub Action:** `.github/workflows/comic-history.yml` (chạy tay, input `brief` hoặc
  `brief_json`), dùng secret `GEMINI_API_KEY` của repo do chủ repo tự thêm. Gói tải về có mp4,
  bản không lời, `.srt`, kit, thumbnail và contact sheet.
- **Tiêu đề thành video và Blender:** [docs/title-to-video.md](../title-to-video.md),
  [docs/narration.md](../narration.md), README mục 1.
- **Reel style trên GitHub (chạy tay, hỏi chủ repo trước):** `style-reel.yml` (99 style Lemo, preset của repo,
  [style-reel.md](../style-reel.md)), `shotcraft-reel.yml` (150 style, code gốc, [shotcraft-reel.md](../shotcraft-reel.md)),
  `lemo-reel.yml` (95 style, code demo gốc, [lemo-reel.md](../lemo-reel.md)). Code chép từ nguồn khác thì giữ giấy phép và ghi công.
- **Môi trường cloud của Claude:** Remotion không render được (tải Chrome bị chặn); Blender và
  ffmpeg chạy được. Một lần chạy GitHub Action comic-history mất khoảng 5 phút.
- Đừng sửa `make-comic.sh` khi một lần render đang chạy: bash đọc script dần dần nên lần chạy
  đó sẽ hỏng.
- `npm test` phải xanh trước khi push. Trên Windows, test Python cần `PYTHONUTF8=1` và `python3` có numpy, scipy, Pillow;
  `ffmpeg` phải có bộ lọc `flite` (bản WinGet có, bản scoop không), không thì `make-comic.sh` cũng không có giọng căn nhịp.
- **Một khung chỉ được phụ thuộc vào timeline và số khung**, không vào khung dựng trước đó trong cùng tiến trình: nhờ vậy mới chia
  tiến trình và dùng lại khung. Số đo tốc độ ghi ở tài liệu của khuôn dựng, không ghi ở đây.
- **Khung dựng khối theo mã (23/12):** `tools/render-cache.mjs` gắn khung Blender với brief, code cảnh và chất lượng. Bản xem
  trước không đổi thì không dựng lại sau khi duyệt; sửa shot, bối cảnh hay look thì khung cũ bị bỏ; dựng dở thì chạy lại lệnh cũ
  để đi tiếp. Đổi tiêu đề, phụ đề, kit không phải dựng lại khung.
- **Số đo dùng lại (23/12):** `qa-video.mjs` và `frame-quality.py` lưu số đo theo nội dung file trong `.cache/` (`--fresh` để đo
  lại); review AI của cùng một kịch bản hay cùng bộ khung lấy từ `.cache/llm` (`LLM_CACHE=0` để hỏi lại).
