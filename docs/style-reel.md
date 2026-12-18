# Style reel: dựng mọi style trên GitHub Actions

Chủ repo 18/12: "có cách nào dựng hết sau đó tôi chỉ cầm về trên máy cá nhân". Máy cloud của Claude không chạy
được Remotion (không tải được Chrome), nên workflow `.github/workflows/style-reel.yml` dựng trên máy GitHub.

## Chạy

1. GitHub → tab **Actions** → **style reel** → **Run workflow**.
2. Để mặc định là dựng cả 99 style Lemo. Tuỳ chọn:
   - `styles`: `all` hoặc vài id cách nhau dấu phẩy (`art-deco,neon-tubes`), xem `npm run style:list`.
   - `frames`: đoạn nào của cảnh 10 giây (mặc định `90-299` = ổn định, va chạm, tiêu đề, 7 giây mỗi style).
   - `shards`: số máy chạy song song (mặc định 12).
   - `shotcraft_cards`: dựng thêm 8 card shotcraft đã có code (composition `ShazamCards`, dọc 9:16).
3. Xong thì mở lần chạy, kéo xuống **Artifacts**:
   - `style-reel`: video ghép `style-reel.mp4` (hoặc `style-reel-part-NN.mp4`, mỗi file dưới 100 MB), `.srt` cùng
     tên là danh sách chương (số + tên style), `styles.md` là mục lục có giờ bắt đầu, `styles-contact.jpg`
     (một khung mỗi style để xem nhanh), `shotcraft-cards.mp4`.
   - `style-clips`: từng đoạn riêng `NNN-<style>.mp4` để tự ghép trên máy.

Muốn tự ghép trên máy: `node tools/style-reel/reel.mjs join <thư mục clip> <thư mục ra>` (cần ffmpeg), hoặc
kéo các đoạn vào phần mềm dựng phim theo thứ tự số.

## Cách dựng

- `tools/style-reel/reel.mjs`: danh sách style (thứ tự `src/stylePresets.js`), chia shard, ghép phần, `.srt`.
- `tools/style-reel/render-shard.sh`: mỗi style render composition `Opuscraft` với style đó (cùng cảnh vật lý
  `bake.mjs`), grade như `make.sh`, in `#NNN style-id` ở góc trên. Style lỗi, hoặc ra hình trống (`clip-stats.mjs` đo độ sáng), ghi vào `failed-*.txt` và
  `styles.md`; shard vẫn chạy tiếp. Ô `log_preview` in một khung nhỏ của mỗi đoạn vào log để kiểm lần chạy.
- `tools/render-composition.sh` nhận thêm `CHROME=none` (dùng headless shell của Remotion), `REMOTION_FRAMES`
  (khoảng khung) và `REMOTION_ENTRY` (bundle dựng sẵn để không bundle lại mỗi style).

## Giới hạn

- 150 style shotcraft (`shotcraft/library.json`) chỉ là mô tả để chọn style, repo chưa có code dựng từng cái;
  chỉ 8 card trong `ShazamCards` có code. Không tải video mẫu của thư viện shotcraft vào workflow.
- Reel là video tham khảo để xem style, không phải video đăng: không có nhạc, không có giọng.
- Mỗi lần chạy đủ 99 style tốn phút GitHub Actions của tài khoản (repo private có hạn mức phút miễn phí mỗi tháng).
  Thử trước vài style bằng ô `styles` nếu muốn xem tốc độ.
