# Opuscraft – tiêu chí chấm video output (mục tiêu: mỗi mục ≥ 8/10)

Chấm trên file giao (bản không lời, không nhạc), xem trên điện thoại (9:16, 1080×1920) hoặc 16:9 (1920×1080). Ngưỡng từng thể
loại nằm ở `shotcraft/retention-rules.json` và `opuscraft.config.json` → `qa`; bảng này nói ý nghĩa.

| Mục (`qa-video`) | 8/10 nghĩa là | Ai đo |
|---|---|---|
| âm thanh (`audio`) | chỉ ambience, foley, hard SFX, không giọng, không nhạc; −14 LUFS ±1; có tiếng từ 0 s, không lặng chết | `ebur128`; loại tiếng thì A7 và A10 nghe |
| sáng (`brightness`) | độ sáng trung bình trong dải của style (`qa.brightness`); không đoạn đen > 0,5 s | `signalstats`, `blackdetect` |
| nhịp (`pacing`) | không khung đứng yên ≥ 1,5 s; mỗi nhịp có chuyển động | `freezedetect` |
| mở đầu (`hook`, `opening`) | 3 s đầu không đứng hình; khung 0 sáng, đầy hình, chữ to; `.srt` từ 0 s | đo khung 0; 0,25; 1 s |
| truyện (`story`, `speech`, `length`) | đúng luật thể loại: hook ≤ 10 từ không lộ kết quả, twist đúng khoảng, độ dài, từ/phút theo lời trong brief | `checkBriefRetention` (`--script`) |
| mạch lạc (`coherence`) | một câu chuyện: có `spine`, nhịp nối bằng "vì thế" hoặc "nhưng", câu hỏi của hook được trả lời | `brief-gate` và `qa-video`; brief cũ không chấm |
| mạch vật lộn (`arc`: challenge, habit) | vật lộn ≥ 2 lần, lúc khó cuối từ 35%, chuyển biến ở 50–88%, cảnh bên trong đi sau cảnh nhân vật, tối đa 3 cảnh liền (khuôn `inside-out`: 5) | `checkArc` |
| hình đúng mô tả (`look`: habit) | mỗi shot có `see`; cận cảnh 3D có nhãn; ngày 100 cho thấy thay đổi có nguồn; khung xem trước khớp mô tả | `checkLook`, `review-look`, hoặc `video-approver` |
| bố cục và chữ (`layout`, `visual`) | chữ và nhân vật đọc được ở cỡ feed, tương phản ≥ 4,5:1, không bị hình đè; tránh 20% dưới và cột nút phải; một điểm nhìn mỗi khung | báo cáo `layout` trong timeline |
| bộ giao (`kit`) | `.srt`, kit, 3 thumbnail | `qa-video --kit`, `giao-check` |
| hình khớp nội dung, đẹp, đúng sự thật | hình minh hoạ đúng điều đang nói; không lỗi render; số có nguồn | `video-reviewer`, A10: máy không đo được |

Chạy `node tools/qa-video.mjs out/<video>.mp4` (thêm `--script <brief.json>`) để đo tự động; lệnh trả về lỗi khi một mục dưới 8.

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
