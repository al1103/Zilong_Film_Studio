# Từ tiêu đề đến video

`npm run make:title -- "<tiêu đề>" [--beats N]` chạy ba bước:

1. `tools/title-to-brief.mjs` gọi Claude (`claude-opus-5-5`, đổi bằng `OPUSCRAFT_MODEL`) hoặc DeepSeek ([deepseek.md](deepseek.md))
   với structured output theo schema lấy từ `shotcraft/catalog.json` và
   `shotcraft/library.json`. Tiêu đề tiếng Việt cho lời dẫn tiếng Việt. Brief được kiểm
   bằng `tools/analyze-brief.mjs` và luật truyện; nếu bị từ chối, tool hỏi lại tối đa hai lần kèm lỗi.
   Trước đó tool viết ba dàn ý rồi chọn một (`<brief>.outline.md`, tắt bằng `--no-plan`); hai dàn ý tốt nhất đều được viết
   thành kịch bản, `review-script` đọc lạnh 12 giây đầu và chấm, rồi một người đọc mù chỉ thấy lời chọn bản họ sẽ xem hết (`DUEL=0` để tắt).
   Request bật server-side fallback (`fallbacks: "default"`) để một lần từ chối an toàn
   không làm hỏng cả lượt chạy.
2. `make-brief.sh` dựng lồng tiếng (`docs/narration.md`), phụ đề, render hai bản và grade.
3. `tools/qa-video.mjs` chấm hai video; lệnh thoát mã khác 0 nếu tiêu chí nào dưới 8.

Thông tin đăng nhập: `ant auth login` hoặc biến `ANTHROPIC_API_KEY`, hoặc `DEEPSEEK_API_KEY`. Không lưu key trong repo.

Muốn AI gợi ý style trước rồi chỉ dựng style bạn chọn: [chon-style.md](chon-style.md) (`--style N|id`).

Chỉ tạo brief: `npm run brief:title -- "<tiêu đề>" out/briefs/x.json`.
