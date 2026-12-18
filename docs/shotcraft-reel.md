# Shotcraft reel: dựng đủ 150 style shotcraft trên GitHub Actions

Chủ repo 18/12: "tôi muốn dựng hết", rồi chọn "Dùng code gốc" sau khi so bản tự viết (giống ~40%) với
repo gốc [video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft). Vì vậy 150 style dùng nguyên
code Remotion của repo gốc (giấy phép Apache 2.0), khung 1920×1080, 30 fps, như bản gốc.

## Chạy

1. GitHub → tab **Actions** → **shotcraft reel** → **Run workflow**.
2. Tuỳ chọn:
   - `styles`: `all` (mặc định) hoặc vài id cách nhau dấu phẩy (`flash-cut,blur-slide`), id trong
     `shotcraft/library.json`.
   - `shards`: số máy chạy song song (mặc định 10, mỗi máy ~15 style).
   - `compare`: chấm độ giống từng style so với video mẫu của repo gốc (mặc định bật, tải ~320 MB mỗi máy).
   - `log_preview`: in khung giây 1 và 3 của mỗi đoạn (192×108, base64) vào log, để Claude xem kết quả khi
     không tải được artifact về máy cloud.
3. Xong thì mở lần chạy, kéo xuống **Artifacts**:
   - `shotcraft-reel`: `shotcraft-reel.mp4` (hoặc `shotcraft-reel-part-NN.mp4`, mỗi file dưới 100 MB), `.srt`
     chương, `styles.md` (mục lục, style lỗi, bảng độ giống), ảnh contact.
   - `shotcraft-clips`: từng đoạn `NNN-<id>.mp4` (có nhãn `#NNN id` ở góc trên).
   - Bảng độ giống cũng hiện ở trang tóm tắt của lần chạy.

Dựng một style trên máy có Chrome: `npx remotion render shotcraft/remotion/index.jsx <id> out.mp4
--public-dir=shotcraft/remotion/public`.

## Độ giống bản gốc

`tools/shotcraft-reel/similarity.mjs` đo SSIM của ffmpeg giữa bản dựng và video mẫu cùng id (thu về 640×360,
30 fps), đổi ra %. Cùng một clip chỉ lệch độ sáng nhẹ được 99,8%. Điểm thấp thường do thiếu font (máy GitHub
không có SF Pro, Avenir Next, PingFang; workflow cài Inter, JetBrains Mono, URW, Noto CJK thay thế) hoặc lệch
khung đầu. Video mẫu chỉ tải về máy GitHub để chấm, không vào repo và không vào reel.

## Cấu trúc

- `shotcraft/remotion/demos`, `template`, `public/textures/live`: chép nguyên từ repo gốc (revision ghi trong
  `styles.json`), kèm `LICENSE` và `NOTICE.md`.
- `shotcraft/remotion/zilong/FlashCutSample.tsx`: style `flash-cut` không có demo riêng; video mẫu của nó là
  khung 452–494 của `template/src/aifl/Main.tsx`, file này dựng lại đoạn đó (không có âm thanh).
- `styles.json`, `Root.jsx`: sinh bởi `node tools/shotcraft-reel/import-original.mjs <bản clone repo gốc>`
  (cần thư mục `gallery/media` của repo gốc để đo số khung). Chạy lại lệnh này để cập nhật từ repo gốc.
- `tools/shotcraft-reel/reel.mjs` (`matrix|shard|join`), `render-shard.sh`: chia nhóm, dựng, ghép.
- Chữ thương hiệu trên hình là "video-shotcraft" (`demos/_fixtures/Brand.tsx`); đổi ở đó nếu muốn ZILONG.

## Giới hạn

- Máy cloud của Claude không dựng được (không có Chrome) và không tải được artifact; lần thử 11 style trên
  GitHub ngày 18/12 dựng đủ 11/11, giống bản gốc 90,6–99,6%.
- Reel là video tham khảo style: không nhạc, không giọng.
- 150 style × vài giây mỗi cái tốn phút GitHub Actions; thử vài style bằng ô `styles` trước.
