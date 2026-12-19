# Duyệt: Bin chỉ còn 14 cm vì hai chữ NHANH LÊN (chương 1) (bản xem trước), vòng 2/3
Kết luận: DUYỆT
preview-sha256: bb4e0ced6247a3738d867bf19aa575a402a831ca42372a959df1056361d48493

Tôi chạy `node tools/approval-check.mjs --hash` lúc 19:31 UTC, ngay trước khi ghi file này, trên 25 khung `preview/`: shot 01, 13, 15, 22, 23 dựng lại lúc 19:28, các shot còn lại từ 19:21. Dựng lại bản xem trước thì phải duyệt lại.

| Cổng | Qua? | Bằng chứng bạn tự thấy |
|---|---|---|
| 1. Có bảng chấm video-reviewer cho đúng bản này | Qua | `preview-review.md` vòng 2 ghi cùng mã băm bb4e0ced…8493 và chấm 25 shot của brief hiện tại. |
| 2. Mười mục ≥ 8 | Qua | 9 mục có điểm, thấp nhất là 8 (mục 3, 4, 5, 8, 9). Âm thanh ghi "không chấm được", đúng lý do: bản xem trước chưa có tiếng, để dành cho bản cuối. Mục 4 lên 8 vì tôi tự thấy ba lỗi vòng 1 đã hết (cổng 4). |
| 3. Không còn lỗi chặn | Qua | Không lưới vỡ, không khung trống trong 25 PNG. Không có số cần nguồn. Hook "CÒN 14 CM?!" không lộ lý do. Lớp chữ chưa ghép nên không có chữ đè mặt. Không có logo hay chữ Roblox. |
| 4. Chất lượng hình trên khung đủ cỡ | Qua | Chạy lại `frame-quality.py`: 25 khung 1280×720, đúng `blocky.counter.res` 16:9; khung 0 luma 142,3. Mở đủ cỡ 01, 13, 15, 18, 22, 23, 25 và cắt phóng 01, 22. **Shot 22:** hai ống chân cam của Mít chạm sàn gạch dưới gầm bàn, không còn lơ lửng. **Shot 23:** mặt cười của Mít rõ, tay giơ vẫy, cửa sổ ngay sau lưng. **Shot 01 và 13:** Bin đứng tách khỏi cặp, thấy đủ hai tay và đồng hồ xanh. **Khung cửa shot 01 và 13:** chỉ còn tường và khung, hết chữ thập que. `git diff` cho thấy `house.py` ẩn mọi object `ins_*` ngoài shot `meter`. **Shot 15:** Bin quay 3/4 ra máy quay, miệng tròn hoảng. Shot 18 cháy sáng 12% là tủ lạnh và bảng trắng, chữ xanh "TỪ TỪ THÔI!" vẫn đọc rõ. |
| 5. Không lặp | Qua | `series-check.mjs` không báo trùng lời giữa bin-chuong-1 và ghe-cua-ba (chỉ báo thiếu `series.kind`, trường của kênh lịch sử). `variety-check.mjs` không áp dụng vì đây không phải video 100 ngày. Tình huống, bối cảnh và cú móc giữ nguyên như đã qua ở vòng 1. |
| 6. Nguồn | Qua | Truyện hư cấu. Chuỗi 112/56/28/14 chia đôi đúng, +1 cm khớp câu thoại. Dòng `different` đúng với brief. |
| 7. Luật máy của repo | Qua | `node tools/counter/episode.mjs` ✓: 66,4 s, 24 câu, 25 shot, cơ chế sớm, đồng hồ và góc thấp sau mỗi lần, đủ 4 cỡ cảnh, chữ vàng, an toàn trẻ em. `timeline.json` khớp từng trường với bản sinh lại từ brief. `checkVisual` và `checkOpening` không báo lỗi. `checkBriefRetention` và `checkArc` không áp dụng cho khuôn counter (`make-blocky.sh` không gọi), như ở vòng 1. |

## Việc còn lại (không chặn, người dựng tự quyết)

- `beats.md` trong thư mục giao còn dòng `see` cũ của shot 15 và 23. `make-blocky.sh` sẽ ghi lại khi dựng bản đầy đủ.
- Tuỳ chọn: shot 22 Mít `off` [0.6, −1.6] để ra khỏi sau cặp; shot 07 `cam.az` −45; đưa Bin tí hon vào khung ở shot 16 hoặc 17; tô trơn vân sọc áo Bố (shot 17, 20, 22) và vân trên vai váy Mít (shot 18). Làm việc nào thì phải dựng lại bản xem trước và duyệt lại.
- Bản cuối phải chấm Âm thanh (−14 LUFS ±1, còi xe rõ ở shot 05 và 22) và có đủ `-no-voice.mp4` không nhạc, `.srt`, kit, 3 thumbnail.
- Vẫn là việc của chủ repo: tải lên YouTube và chọn Made for kids.

## Chỗ không đồng ý với video-reviewer

Không có. Tôi thấy thêm một điều reviewer chưa ghi: shot 18 có vân sọc nhỏ trên vai váy Mít, giống moiré ở áo Bố. Đây là lỗi nhỏ, không chặn.
