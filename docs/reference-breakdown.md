# Bóc tách một video mẫu bằng rea-video

[rea-video](https://github.com/JuneYaooo/rea-video) (Apache-2.0) không dựng video. Nó cắt một video
có sẵn thành từng shot và cho biết mỗi shot được làm thế nào (quay thật, AI, 3D, 2D, code/template,
ảnh tĩnh đẩy kéo), nhịp cắt, chuyển cảnh, chuyển động máy, chữ trên hình (xuất SRT/ASS kèm màu, viền,
cách hiện), sticker, và âm thanh (giọng, nhạc, BPM, chỗ hiệu ứng rơi). Kết quả là `report.html` cho
người đọc và `VIDEO.md` cho agent đọc từng lớp.

Dùng nó để học cấu trúc và nhịp của một video mẫu, rồi ghi phần hợp vào
[`retention-rules.md`](retention-rules.md). Không dùng lại hình, nhạc, nhân vật hay giọng của video mẫu.

## Chạy trên máy của bạn

Cần Python 3.10+ và ffmpeg. Video mẫu phải là file bạn có quyền dùng để phân tích.

```bash
git clone https://github.com/JuneYaooo/rea-video && cd rea-video
pip install -e ".[ocr]"
rea-video prefs lang en
rea-video decompose /đường/dẫn/video-mau.mp4 -o out/ref
```

Lần đầu nó tải khoảng 67 MB mô hình tách giọng (và khoảng 149 MB mô hình tách hiệu ứng khi cần).
Không cần key; muốn phân loại shot chính xác hơn thì thêm `--vlm` với key Gemini đặt trong biến môi
trường trên máy bạn, không dán vào chat hay repo.

## Đưa kết quả vào opuscraft

1. Chép `out/ref/VIDEO.md` (và `report.html` nếu muốn) vào `docs/references/<tên-video>/`.
2. Ghi những gì đo được và hợp với kênh (nhịp cắt, số giây mỗi trạng thái hình, kiểu chữ, chỗ hiệu ứng
   rơi) vào `docs/retention-rules.md` và số liệu vào `shotcraft/retention-rules.json`.
3. Thứ tự ưu tiên vẫn giữ: sự thật, rồi đọc rõ trên điện thoại, rồi nhịp, rồi cách kể. Nhân vật giữ
   nguyên tờ bạn đã vẽ.

## Chạy trong môi trường cloud của Claude

Môi trường cloud không mở được YouTube, nên Claude không tự tải được video mẫu từ đó. Gửi file video
(hoặc `VIDEO.md` đã bóc trên máy bạn) vào thread thì Claude chạy hoặc đọc tiếp.
