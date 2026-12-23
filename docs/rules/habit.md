# Luật: Video 100 ngày (genre habit)
- **Không kết vòng (chủ repo 23/12: "Bỏ đoạn kết lặp"):** shot cuối khác shot 1 (cảnh, cơ quan hoặc ngày).
- **Không lặp hình (chủ repo 23/12: "không loop"):** `habit.place` = `shops` | `park` | `river` | `houses`, `habit.tracker` =
  `wall` | `path` | `ring` (bỏ trống thì chọn theo tên brief). `variety-check` chặn trùng khu phố của 2 video gần nhất và
  kiểu lịch của video trước. Tờ lịch thứ hai, thứ tư trong một video tự vào cận cảnh ngày hôm đó.

Đọc khi dựng bằng make-habit.sh. Lời chủ repo giữ nguyên văn.

- **Một phép thử lặp lại là cốt truyện (23/12, chủ repo "cái tôi muôn nhát là cốt truyện để giữ chân ngừoi xem"):** 15/20 brief cũ
  kết bằng "WORTH IT", 14/20 có "QUIT", ba video liền nhau có 5 giây đầu giống hệt. Từ nay: hai shot đầu gọi tên việc đang làm;
  trong 5 giây đầu bắt đầu một phép thử nhỏ mà ngày 1 làm hỏng (leo 5 tầng rồi nói một câu); thử lại ở ít nhất 3 ngày
  (`"test": true`), lần cuối ở ngày cuối; không lịch trong 5 giây đầu; không câu khuôn. `brief-gate` chặn.
- **Nền có chi tiết (23/12, chủ repo "Nâng cả ba loại" khi hỏi "chất lượng render ra đã chi tiêt hay chưa"):** `habit.detail: true`
  trong opuscraft.config.json là mặc định; `HABIT_DETAIL=0` vẽ lại nền phẳng cũ cho một lần chạy. Phố nhiều lớp, cầu thang có
  gạch, lịch treo tường trên bàn, biểu đồ trong phòng tối có sàn, cảnh 3D trong cơ thể có vân mô và không cháy trắng ở ngày
  100. Nền luôn nhạt hơn nhân vật, HUD và chữ; nhân vật giữ nguyên bản vẽ của chủ repo; biển hiệu không có chữ. Code:
  `tools/comic-history/backdrop.py`. Chỉ áp dụng cho video dựng sau, không dựng lại video cũ. Chi tiết docs/habit.md.
- **Video 100 ngày: 5 nâng cấp mặc định (18/12):** tiếng bước chân theo ngày, đồng hồ 11:00 đếm ngược, chia đôi màn
  hình ở đoạn kết, hạt sáng vàng vào ngực, trời đổi theo tiến độ. Tắt từng cái bằng `habit.upgrades`. Chi tiết docs/habit.md.
  Con chính tự chọn thêm 3 cái từ con gợi ý (18/12): hơi thở theo ngày (`breath`), ngắt nhạc một phách trước ngày 100
  (`drop`), bóng mờ ngày 1 đi sau nhân vật ngày 100 (`ghost`).
- **Mỗi video 100 ngày một âm thanh và một khuôn dựng riêng (chủ repo 18/12: "mỗi 1 video âm thanh khác nhau và format
  làm khác nhau của 100day"):** brief 100 ngày ghi `habit.sound` (drive, halftime, strings, clock, tribal, synthwave:
  nhạc, tiếng ngày mới, tiếng cắt cảnh, cách kết, tiếng tim, mặt đường bước chân, tempo) và `habit.format` (rewind,
  versus, checkpoints, inside-out, myth: cách mở, cấu trúc giữa, cách kết, HUD/chữ/chuyển cảnh), danh sách ở
  `shotcraft/habit-formats.json`. Chọn bằng `node tools/variety-check.mjs --pick`; variety-check chặn trước Blender khi
  âm thanh trùng 3 video gần nhất, khuôn trùng 2 video gần nhất hoặc shot list không theo khuôn. Không ghi `habit.bpm`
  (tempo theo bộ âm thanh). Video cũ không dựng lại (chủ repo 18/12: "config vào repo chứ không dựng lại video").
  Chi tiết docs/habit.md.
- **Hình 100 ngày không lặp (chủ repo 18/12: "100 day nó giống đang bị lặp lại về hình ảnh cơ và máu"):** cảnh 3D
  bên trong cơ thể theo đúng thói quen (`shotcraft/body-subjects.json`: chạy bộ = phổi, cầu thang = đầu gối, ngủ = não...),
  màu ngày 100 riêng cho mỗi loại, đường quay `path` đổi nhau; `tools/variety-check.mjs` chặn trước Blender brief giống
  6 video gần nhất. Chi tiết docs/habit.md.
- **Cho thấy thói quen tác động thế nào (chủ repo 18/12: "làm điều đó nó tác động kiểu gì tới bộ phận đó"):** mỗi
  cảnh 3D của video 100 ngày cho thấy cơ chế (tim đẩy nhiều máu hơn mỗi nhịp, phổi thở chậm sâu hơn, dịch khớp ép
  ra thấm vào sụn gối, tải chạy dọc xương) và có dòng `how` ngắn (≤ 6 từ) có nguồn trong `.facts.md`;
  `tools/variety-check.mjs` chặn trước Blender khi thiếu. Chi tiết docs/habit.md.
- **`habit`** (Short 20 giây "N ngày", chữ thay lời đọc; chủ repo 17/12 "sử dụng và làm 1 cái y hệt đươc
  không style khascd đi tí" kèm video mẫu 100 ngày): theo [docs/habit.md](../habit.md), dựng bằng
  `bash make-habit.sh <brief>`. 18–30 shot ~0,85 s cắt theo nhạc 140 BPM của mình, 1–4 chữ hoa tô màu theo nghĩa,
  HUD DAY x/N + đồng hồ, cảnh bên trong cơ thể (x-ray, mạch máu, cơ chân, não, biểu đồ) có chuyển động,
  lịch gạch X mỗi mốc, nhạc dừng gắt để lặp. Brief viết tay (shot list). Chủ repo hỏi 17/12 "dopamin thì lên
  não cơ thì tăng": cảnh bên trong phải sinh động, nhưng chữ chỉ ghi điều có nguồn (không ghi "dopamine",
  không hứa cơ to). Video đầu: `examples/comic-history/brisk-walk-11-min-100-days.json`. Tài liệu mẫu:
  `docs/references/ironpep-100-days-shorts/` (chỉ học khuôn; bỏ phần AI trả phí/quảng cáo trong skill đó).
- **Short habit:** `WALKER_SHEETS=/mnt/project-files/opuscraft/puppet-sheets/steps-walker bash make-habit.sh <brief>`
  (~1,5 phút cho 21 s). Không có giọng: mp4 chỉ có ambience, foley, hard SFX (không nhạc, chủ repo 18/12; nhạc ở `music-stem.wav`), .srt là chữ trên màn hình.
  Shot `"scene": "body3d"` là cận cảnh 3D Blender (tim, mạch máu, cơ chân; ngày 1 với ngày 100), xem docs/habit.md.
  Tối ưu 22/12: vẽ khung song song, nhạc chạy song song với khung, preview song song, `grade()` bằng ma trận
  float32, PNG mức 3 — `habit.py` 107 s → 77 s (711 khung, 12 luồng), preview 14 s → 5 s, ảnh ra như cũ (PSNR 50 dB).
- **Mô tả hình trước khi render (17/12, chủ repo):** mỗi shot habit có `"see"` (tả khung hình); `make-habit.sh` render một khung mỗi shot và `tools/review-look.mjs` chấm (code + agent Claude ≥8; không có khoá thì agent `video-approver` ghi `approval.md`, hoặc chủ repo `LOOK_APPROVED=1`) trước bản đầy đủ. Video 100 ngày mặc định 3D (≥3 shot `body3d`), đầu phải gây tò mò, cắt lớp 3D có nhãn bộ phận và so sánh ngày 1/ngày 100, cuối cho thấy cơ thể ngày 100 bằng `"change"` có nguồn (dáng, bước, thở, tim, mạch, sức bền cơ; không chân to). Chi tiết docs/habit.md. Mô tả hình do `video-reviewer` chấm và `video-approver` duyệt trước khi render (18/12), không chờ chủ repo.
- **Video 100 ngày 3D (17/12, chủ repo "dựng 3d", "tất", "lưu hết quy tắc"):** nhân vật 3D Blender theo bản vẽ
  của chủ repo, camera chuyển động mỗi shot, mở bằng tim ngày 100 rồi tua về ngày 1, một cú máy liền xuyên vào
  cơ thể, màu xám lạnh sang vàng ấm, tiếng tim theo ngày, khung cuối khớp khung đầu + câu hỏi. Chi tiết docs/habit.md.
  Code: `tools/comic-history/walker3d.py` (Blender) + `walker3dsprite.py`, `make-habit.sh` tự dựng; QA `checkCamera`.
  Dáng `gait` run/climb và cảnh cầu thang (18/12, video hằng ngày): `jogging-100-days`, `stairs-100-days`.
- **Mạch truyện (17/12, chủ repo "Thêm mục chấm truyện"):** Short challenge/habit qua QA mục `arc` (`checkArc`): nhân vật vật lộn ≥2 lần, lúc khó cuối từ 35%, twist 50–88%, mỗi chuỗi cảnh bên trong đi sau cảnh walker (≤3 liền). Viết beat list; `video-reviewer` chấm, `video-approver` duyệt mạch kể trước khi render 3D (18/12, thay bước chờ chủ repo). Mẫu: `examples/story-drafts/stairs-one-sentence-100-days.json`.
