# Opuscraft – tiêu chí chấm video output (mục tiêu: mỗi mục ≥ 8/10)

Chấm trên file .mp4 cuối cùng, xem trên điện thoại (9:16, 1080×1920) hoặc 16:9 (1280×720).

| # | Tiêu chí | 8/10 nghĩa là | Cách đo tự động |
|---|---|---|---|
| 1 | Âm thanh & lời dẫn | Có giọng đọc theo `narration` + nhạc nền nhỏ, khớp hình; loudness −14 LUFS (±1) | ffprobe có audio stream; ffmpeg `ebur128` |
| 2 | Chữ dễ đọc | Tiêu đề ≥ 6% chiều rộng, phụ đề ≥ 4.5%; tương phản ≥ 4.5:1; không bị hình đè | đo font trong code + kiểm tra khung hình |
| 3 | Sáng & rõ | Độ sáng TB (Y) 35–90/255; không đoạn đen > 0.5s ngoài fade; không vật thể bị cắt mép vô lý | `signalstats`, `blackdetect` |
| 4 | Bố cục 9:16 | Dùng ≥ 70% khung; chữ nằm trong vùng an toàn (tránh 8% trên, 20% dưới, 12% phải) | đo vị trí chữ trong code |
| 5 | Nhịp & chuyển động | Hook trong 2s đầu; không khung đứng yên > 1.5s; mỗi beat có chuyển động | `freezedetect` |
| 6 | Nội dung khớp chủ đề | Hình minh hoạ đúng nội dung từng beat, có thông tin ngoài tiêu đề | review người + kiểm tra research/beat |
| 5b | Giữ chân (docs/retention-rules.md) | Giọng bắt đầu trong 1s, 3s đầu không đứng hình; brief có hook ≤10 từ, twist ở 60–75%, câu hỏi kết; 180–200 từ/phút | `silencedetect`, `freezedetect`, `--script` |
| 5c | Mạch truyện (`arc`, challenge và habit) | Nhân vật vật lộn ≥2 lần, có một lúc suýt bỏ từ 35% trở đi; một biến chuyển rõ (cảnh mechanism/reward đầu tiên sau lúc khó cuối) ở 55–78%; câu cuối lặp một từ của hook; mỗi chuỗi cảnh bên trong cơ thể đi ngay sau một cảnh walker, tối đa 3 cảnh liền | `checkArc` trên brief (`--script`); thiếu một ý là dưới 8 |
| 5e | Mạch lạc (`coherence`, mọi thể loại, chủ repo 23/12) | Một câu chuyện: có `spine`, mỗi nhịp nối với nhịp trước bằng "vì thế" hoặc "nhưng", câu hỏi của hook được trả lời ở cuối | `tools/brief-gate.mjs` trước khi dựng; `qa-video` trên mp4; brief cũ không chấm |
| 5d | Hình đúng mô tả (`look`, habit) | Mỗi shot có `see`; đầu gây tò mò; cắt lớp 3D có nhãn và so sánh ngày 1/100; cơ thể ngày 100 hiện ra với thay đổi có nguồn; 100 ngày dùng 3D; khung xem trước khớp mô tả (agent ≥8, hoặc `video-approver` DUYỆT, hoặc chủ repo duyệt) | `checkLook` + `tools/review-look.mjs` trước render |
| 7 | Render ổn định | `make:brief` chạy hết không lỗi trên máy sạch; test pass; có smoke test render | CI + test |

Chạy `node tools/qa-video.mjs out/<video>.mp4` (thêm `--script <brief.json>`) để đo các mục 1, 3, 5, 5b tự động; lệnh trả về lỗi khi một mục dưới 8.

## Kiểm file đã dựng (bắt buộc trước khi giao, chủ repo 23/12)

`tools/render-check.py` đọc chính file mp4; mọi `make-*.sh` gọi ở bước cuối và ghi `<tên>.render-check.md`. Lời chủ repo:
"cải thiện workflow để sau render video không bị", "cải thiện workflow và hình ảnh để không loop".

| Mục | Trượt khi (`retention-rules.json` → `render`) |
|---|---|
| đứng yên | một đoạn hơn 3 giây không đổi, hoặc tổng hơn 25% |
| trống | mức "picture" của thể loại cộng 5 (mp4 nén làm cảnh đọc ra trống hơn), hoặc quá 1/4 khung trống |
| lặp trong video | hơn 20% khung chiếu lại hình đã hiện ít nhất 4 giây trước |
| bản sao | hơn 35% khung gần trùng một video đã làm (thư viện: `VIDEO_LIBRARY`, `/mnt/project-files/opuscraft`, `out/`) |
| chữ nhỏ | cỡ chữ bộ dựng ghi trong timeline dưới 30px; không có timeline thì không đo |

Trượt thì sửa brief hoặc cảnh rồi dựng lại, không giao file đó, không hạ mức. Nó không đọc được chữ trên hình và không
chấm đẹp xấu: người xem khung thật vẫn cần.

## Chi tiết hình (bắt buộc trước khi dựng đủ, chủ repo 23/12)

`node tools/brief-gate.mjs brief.json --frames <khung xem trước>` đo bằng `tools/frame-quality.py`:

- **trống:** % khung là mảng phẳng lớn (từ 2% khung trở lên; trời chuyển màu trơn cũng tính là trống);
- **cháy:** % khung phẳng vì quá sáng.

| Loại | Trống, hình cũ | Trống, hình mới | Mức trung bình tối đa |
|---|---|---|---|
| 100 ngày (`habit`) | 38 (preview), 41–45 (mp4 18/12) | 17 | 30 |
| Roblox | 50 (cháy 20) | 24 (cháy 5) | 35 (cháy 12) |
| Thị trấn (`town`) | 21 | 8 | 15 |
| Đếm số (`counter`) | 45 | 21 | 32 |
| Blink | 35 | 24 | 30, chỉ cảnh báo (2 khung mẫu) |
| Lịch sử, truyện giấy (`comic`) | 63–69 (preview) | 31–36 (2 phim, 41 khung) | 45 |
| Kinetic, gấp giấy 3D | chưa đo | chưa đo | chỉ in số đo |

Mức ở `shotcraft/retention-rules.json` → `picture`; `warnOnly: true` là chỉ báo. Số "trống" nói cảnh có nhiều chi tiết hay không,
không nói cảnh đẹp hay không: nền nhiễu hạt cũng qua, nên `video-reviewer` vẫn phải nhìn khung thật. Đo trên khung PNG xem trước;
mp4 nén làm mờ vân nên ra số cao hơn.
