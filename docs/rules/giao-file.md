# Luật: File giao mặc định của mỗi video

A6, A7, A8, A9 đọc. Lời chủ repo giữ nguyên văn.

- **File giao (chủ repo 18/12: "video xuất ra gồm 1 bản video không có tiếng chỉ có âm thanh Ambience, Foley, Hard SFX
  và srt, tôi tự lồng tiếng sau"):** mỗi video một mp4 không lời, **không nhạc**, chỉ ambience (nền nơi chốn), foley (bước chân,
  giấy, hơi thở, tim) và hard SFX (cú đập, whoosh, riser), kèm `.srt`; chủ repo tự thu giọng. Mọi khuôn dựng đọc `delivery`
  trong `opuscraft.config.json`; khuôn mới cũng phải đọc.
- **File nào là file giao:** `<tên>-no-voice.mp4` nếu có (comic-history, khối, Blink), không thì file mp4 duy nhất (100 ngày, cắt giấy,
  Roblox). Khi có cả hai, bản không đuôi là giọng máy để căn nhịp, không giao, không đăng.
- Nhạc vẫn làm nhưng chỉ nằm riêng ở `<work>/music-stem.wav`. `DELIVER_MUSIC=1` đưa nhạc lại cho một lần chạy.
- Nhạc cho stem chọn bằng `comic.music`: `march` (mặc định, hành khúc vui), `mystery` (trầm, bí ẩn, cho chủ đề tò mò) hoặc `pulse` (nhạc điện tử sáng, cho look kinetic). Nhạc 100 ngày theo `habit.sound`.
- Kèm `.srt`, `.kit.md` (tiêu đề, mô tả, tag) và 3 thumbnail chữ to (`tools/comic-history/kit.py`).
- **Mỗi file giao dưới 100 MB** (chủ repo, 15/12). Phim dài giao cả bản đầy đủ và 2 phần (`parts`):
  phần 1 kết bằng câu nhử, phần 2 mở bằng thẻ "Part 2" + câu hook ≤12 từ.
