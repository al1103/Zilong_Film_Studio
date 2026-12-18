# Nguồn và giấy phép

Code trong thư mục này (trừ `zilong/`, `Root.jsx`, `index.jsx`, `styles.json`) chép nguyên văn từ
[Vincentwei1021/video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft), giấy phép
Apache License 2.0 (`LICENSE` bên cạnh). Bản gốc: commit ghi ở trường `revision` của `styles.json`.

- `demos/`: các demo Remotion của 150 style trong thư viện shotcraft, cùng `_fixtures/` và `_textures/live-layout.json`.
- `template/src/aifl/` và `template/src/themes/`: các cảnh của film mẫu, chỉ dùng cho style `flash-cut`.
- `public/textures/live/`: ảnh nền mà các demo và cảnh trên nạp bằng `staticFile`.

Phần do Zilong Film Studio viết thêm, không có trong bản gốc:

- `zilong/FlashCutSample.tsx`: dựng lại đoạn cắt có flash trong film mẫu (bản gốc không có demo riêng cho `flash-cut`), không có âm thanh.
- `Root.jsx`, `index.jsx`, `styles.json`: đăng ký mỗi style thành một Composition 1920x1080, 30 fps, sinh bởi
  `tools/shotcraft-reel/import-original.mjs`.

Logo và chữ "video-shotcraft" trên hình là của bản gốc (`demos/_fixtures/Brand.tsx`). Muốn đổi sang thương hiệu khác thì
sửa file đó, không sửa từng demo.

Chép lại từ bản gốc mới hơn: `node tools/shotcraft-reel/import-original.mjs <đường dẫn clone video-shotcraft>`
(cần `gallery/media/*.mp4` của bản gốc để lấy số khung tham chiếu, xem `docs/shotcraft-reel.md`).
