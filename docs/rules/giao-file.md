# Luật: File giao mặc định của mỗi video

A6, A7, A8, A9 đọc. Lời chủ repo giữ nguyên văn.

- **File giao (chủ repo 18/12: "video xuất ra gồm 1 bản video không có tiếng chỉ có âm thanh Ambience, Foley, Hard SFX
  và srt, tôi tự lồng tiếng sau"):** mỗi video giao **một** bản không lời, âm thanh chỉ có ambience (nền nơi chốn),
  foley (bước chân, giấy, hơi thở, tim) và hard SFX (cú đập, whoosh, riser), **không nhạc**, kèm `.srt`. Chủ repo
  **tự thu giọng** theo `.srt`. Config: `delivery` trong `opuscraft.config.json` (`audio: ["ambience","foley","sfx"]`,
  đọc qua `node tools/quality-config.mjs delivery.music`); `make-comic.sh` (bản `<tên>-no-voice.mp4`, `parts.sh`),
  `make-habit.sh` (`sfx.wav` của `habit.py`) và `make-roblox.sh` (`audio.py --no-music`) đều đọc nó. Nhạc vẫn làm
  (`comic.music`, `habit.sound`) nhưng chỉ nằm riêng ở `<work>/music-stem.wav` (`delivery.musicStem`), không bao giờ
  trong file giao. `DELIVER_MUSIC=1` đưa nhạc lại cho một lần chạy; `NO_VOICE=0` bỏ bản không lời của comic-history.
  Pipeline mới (blocky, blink...) cũng đọc `delivery.music` khi trộn.
- Nhạc nền chọn bằng `comic.music`: `march` (mặc định, hành khúc vui), `mystery` (trầm, bí ẩn, cho chủ đề tò mò) hoặc `pulse` (nhạc điện tử sáng, cho look kinetic). User chọn làm kiểu nhạc mới bằng code (16/12); đổi nhạc chỉ cần trộn lại âm thanh, không dựng lại hình.
- Kèm `.srt`, `.kit.md` (tiêu đề, mô tả, tag) và 3 thumbnail chữ to (`tools/comic-history/kit.py`).
- Bản có giọng máy vẫn được dựng để căn nhịp; phụ đề in trên hình đi theo nhịp đó.
- **Mỗi file giao dưới 100 MB** (chủ repo, 15/12). Phim dài giao cả bản đầy đủ và 2 phần (`parts`):
  phần 1 kết bằng câu nhử, phần 2 mở bằng thẻ "Part 2" + câu hook ≤12 từ.
