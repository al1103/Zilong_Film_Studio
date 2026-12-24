# Luật: Video 100 ngày (genre habit)

Đọc khi dựng bằng make-habit.sh. Cách viết brief, trường, lệnh, số đo: [docs/habit.md](../habit.md). Khuôn và âm thanh:
`shotcraft/habit-formats.json`. Lời chủ repo giữ nguyên văn.

## Truyện

- **Một phép thử lặp lại là cốt truyện** (chủ repo 23/12: "cái tôi muôn nhát là cốt truyện để giữ chân ngừoi xem"): hai shot đầu gọi
  tên việc đang làm; trong 5 giây đầu bắt đầu một phép thử nhỏ mà ngày 1 làm hỏng (leo 5 tầng rồi nói một câu); thử lại ở ít
  nhất 3 ngày (`"test": true`), lần cuối ở ngày cuối. Không tờ lịch trong 5 giây đầu. `brief-gate` chặn.
- **Không câu khuôn:** "WORTH IT", "QUIT?", "SAME BODY"... (`hold.stock`). Lúc khó là của riêng thói quen này.
- **Không kết vòng** (chủ repo 23/12: "Bỏ đoạn kết lặp"): shot cuối khác shot 1 về cảnh, cơ quan hoặc ngày, và có điều mới.
- **Mạch** (chủ repo 17/12: "Thêm mục chấm truyện"; `checkArc`): vật lộn ≥ 2 lần, lúc khó cuối từ 35%, chuyển biến ở 50–88%, mỗi chuỗi
  cảnh bên trong đi sau một cảnh nhân vật. Mẫu: `examples/story-drafts/stairs-one-sentence-100-days.json`.
- 18–30 shot trong 15–25 giây, 1–4 chữ hoa mỗi shot tô màu theo nghĩa, cắt theo phách của bộ âm thanh, HUD DAY x/N luôn trên hình.

## Mỗi video khác nhau

- **Âm thanh và khuôn riêng** (chủ repo 18/12: "mỗi 1 video âm thanh khác nhau và format làm khác nhau của 100day"): chọn
  `habit.sound` và `habit.format` bằng `node tools/variety-check.mjs --pick`. Khuôn quyết cách mở, giữa, kết: chỉ khuôn `rewind` mở
  bằng ngày 100 rồi tua về ngày 1. Không ghi `habit.bpm`.
- **Hình không lặp** (chủ repo 18/12: "100 day nó giống đang bị lặp lại về hình ảnh cơ và máu"; 23/12: "không loop"): cảnh trong cơ thể
  theo đúng thói quen (`shotcraft/body-subjects.json`), đường quay đổi nhau; `habit.place` và `habit.tracker` khác video trước.
- `variety-check` chặn trước Blender. Trượt thì đổi thật, không đổi vài chữ cho qua.

## Hình

- **3D là mặc định** (chủ repo 17/12: "dựng 3d"): nhân vật 3D theo bản vẽ của chủ repo, camera mỗi shot một chuyển động rõ, ít nhất 3
  shot `body3d`, màu xám lạnh sang vàng ấm theo ngày.
- **Cho thấy cơ chế** (chủ repo 18/12: "làm điều đó nó tác động kiểu gì tới bộ phận đó"): mỗi cảnh 3D có dòng `how` ≤ 6 từ, có nguồn
  trong `.facts.md`, có nhãn gọi tên bộ phận.
- **Thay đổi của cơ thể ở cuối** bằng `"change"` có nguồn (dáng, bước, thở, tim, mạch, sức bền). Không chân to, không hứa cơ to hay
  giảm cân, không ghi "dopamine"; chữ chỉ ghi điều có nguồn.
- **Nền có chi tiết** (chủ repo 23/12: "Nâng cả ba loại"; `habit.detail`): nền nhạt hơn nhân vật, HUD và chữ; biển hiệu không chữ; nhân
  vật giữ nguyên bản vẽ.
- Tám nâng cấp mặc định (bước chân, đồng hồ đếm ngược, hạt sáng, trời theo ngày, chia đôi gần cuối, hơi thở, ngắt nhạc, bóng mờ
  ngày 1); tắt từng cái bằng `habit.upgrades`.

## Duyệt trước khi dựng

Mỗi shot có `"see"` tả khung hình. `make-habit.sh` dựng một khung mỗi shot, `review-look.mjs` chấm (≥ 8). Không có key AI thì
`video-reviewer` chấm, `video-approver` ghi `approval.md`, rồi chạy lại lệnh. Khuôn học từ `docs/references/ironpep-100-days-shorts/`:
chỉ học khuôn, bỏ phần AI trả phí và quảng cáo.
