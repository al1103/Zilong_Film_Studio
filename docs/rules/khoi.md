# Luật: Truyện khối, Roblox và Blink

Đọc khi dựng bằng make-blocky.sh, make-roblox.sh hoặc make-blink.sh. Lời chủ repo giữ nguyên văn.

- **Cốt truyện giữ người xem** (chủ repo 23/12): mở bằng một người đang vướng luật, không liệt kê ví dụ; câu đầu mỗi nhịp có `link` và
  `ask`; không câu khuôn. docs/retention-rules.md, "Cốt truyện giữ người xem".
- **Bản giao truyện khối (Roblox) (chủ repo 18/12):** mỗi video một bản `<tên>-no-voice.mp4` **không lời và không nhạc**,
  âm thanh chỉ gồm tiếng nền (ambience), tiếng động tay chân (foley) và hiệu ứng (hard SFX), kèm `.srt`; chủ repo tự lồng
  tiếng sau. Mặc định `blocky.music: false` trong `opuscraft.config.json` (`--music` để bật lại cho một lần).
- **Làm Roblox (18/12, chủ repo "thêm roblox-ai-skills cho mục làm roblox"):** bộ skill của SyphoDev là git submodule
  ở `roblox/roblox-ai-skills`, ghim một commit; lấy về bằng `git submodule update --init roblox/roblox-ai-skills`.
  Giấy phép riêng: dùng miễn phí, không được bán, chia sẻ phải dẫn link kênh SyphoDev, nên không chép file của họ vào repo.
  Không dùng cookie `ROBLOSECURITY`, chỉ Open Cloud key từ biến môi trường. Chi tiết và việc từng skill làm:
  [docs/roblox.md](../roblox.md).
- **Kênh "Every Time I BLINK" (18/12, chủ repo "thêm 1 kênh nũa", chọn "3D Blender"):** kênh truyện thiếu nhi tiếng
  Anh, 16:9, chương 45–90 s, mỗi lần chớp mắt Toby già thêm một tuổi. `bash make-blink.sh examples/blink/blink-ch1.json`
  (dừng ở sheet.jpg chờ duyệt). Nhân vật, tuổi, chỗ đứng: `shotcraft/blink-bible.json`; bộ kiểm `tools/blink/episode.mjs`;
  hồ sơ studio `blink`. Chi tiết: [docs/blink.md](../blink.md). Giao (chủ repo 18/12): `<tên>-no-voice.mp4` chỉ có
  ambience + foley + hard SFX, không nhạc, không lời, kèm `<tên>.srt` để chủ repo tự lồng tiếng (`blink.audio` trong
  opuscraft.config.json; `stems/` có 3 lớp tách riêng). Chương 1 là sinh nhật 9 tuổi (đèn flash, pháo giấy, ước nến),
  không dùng mạch bữa sáng + bảng luật để khác truyện Nhà Bin; bố áo len cam gỉ, mũ lưỡi trai xanh than, không kính.
- **Video Roblox 6 s (18/12, chủ repo "làm 1 video 6s bằng roblox"):** `bash make-roblox.sh examples/roblox/last-jump.json`.
  Blender dựng bản xem trước kiểu khối R6 (EEVEE 720p ~10 s/khung, phóng lên 1080×1920), nhạc + SFX bằng code, `.srt`,
  kit, 3 thumbnail; kèm bộ cutscene `.rbxmx` cho Roblox Studio từ cùng spec để quay bản thật. Không logo/tài sản Roblox.
  Chi tiết: [docs/roblox-video.md](../roblox-video.md).
- **Truyện kiểu Roblox dựng bằng Blender (18/12, chủ repo "setup cho roblox", "học roblox", "dùng blender để render chứ"):**
  `bash make-blocky.sh <brief>`, dừng ở ảnh duyệt (`preview/` + `sheet.jpg`) tới khi `video-approver` ghi `approval.md` DUYỆT
  (hoặc `LOOK_APPROVED=1`). Hai khuôn dùng chung `tools/blocky` (người khối, mặt, nhịp chữ tiếng Việt theo âm tiết, tiếng nền +
  tiếng động + hiệu ứng, không nhạc, phụ đề từng chữ, kit):
  `format: "town"` "Ở thị trấn này..." Short 9:16 ([docs/town-stories.md](../town-stories.md), thị trấn Gạch Hồng, 3 câu hỏi
  luật, 7 nhịp) và `format: "counter"` truyện có bộ đếm 16:9 chia chương ([docs/counter-stories.md](../counter-stories.md),
  nhà Bin, HUD + đồng hồ + góc thấp sau mỗi lần cơ chế xảy ra, phụ đề màu theo người nói, chữ vàng giấu). Không chép nhân vật,
  lời, tiêu đề của Gelo hay Skylox (`avoid` trong bible); không logo hay chữ Roblox trong hình, tiêu đề, thumbnail.
  Kit để chủ kênh tự chọn "Made for kids" (COPPA). Mặc định ở `opuscraft.config.json` → `blocky`, `town`, `counter`.
- **Look truyện khối (23/12, chủ repo "render sao cho video sau mạch truyện nào cũng đẹp hơn"):** một chỗ trong
  `tools/blocky/kit.py` → `configure_render` cho cả `town.py` và `house.py`: AgX + `AgX - High Contrast`, exposure 1.2,
  saturation 1.3 (`kit.SAT`), 2 tia bóng + 8 bước, fast GI 0.5, dithering (bản không có AgX tự lùi về Standard 0.75/1.18).
  `town.py` → `set_light` chỉnh lại nắng/chiều/đêm, hồi tưởng `flash` hạ đèn còn 55% cho sepia đọc rõ; `apply` đặt bóng
  chạm đất `contact_shadow` dưới chân người đứng; mặt đường phố được `transform_apply(scale=True)` để có vân gạch.
  `tools/blocky/compose.py` → `finish` chạy trước khi vẽ chữ: unsharp nhẹ + bloom vùng sáng + vignette nhẹ. Chi tiết
  docs/town-stories.md mục "Look".
- **Look chân thực hơn (23/12, chủ repo "render chất lượng chân thực hơn"):** `town` dựng ở 720×1280 (`blocky.town.res`); nắng ngày chiếu ngang (48°,16°,-62°), energy 4.4, lấp 0.45, `sun.angle 4°`
  để có bóng đổ dài và mặt nắng/mặt khuất; `kit.configure_render` bật ray tracing EEVEE Next (SCREEN, nửa phân giải, khử
  nhiễu) + fast GI `GLOBAL_ILLUMINATION` + overscan; kính bóng tối phản chiếu, cột thép metallic, gạch có bump mạch +
  loang cũ, tường `rough>=0.8` có bump thạch cao; `kit.look_at` bật DOF f/1.2 lấy nét vào điểm ngắm; `compose.finish` thêm
  hạt phim 2.8 (trước chữ). Tắt từng phần bằng `LOOK_RT=0`, `LOOK_MAT=0`, `LOOK_DOF=0`, `LOOK_GRAIN=0`. Chi tiết
  docs/town-stories.md mục "Chân thực hơn".
- **Chuyển động mượt + khung khớp nhau (23/12, chủ repo "hành động mượt mà hơn các khung hình khớp nhau hơn"):** dùng chung
  cho `town.py` và `house.py`, nằm trong code dùng chung nên **mọi tập dựng sau đều nhận** (không sửa video nào).
  `blocky.step` 2 → 1 (30 fps, `jobs` 4); `camera_for(..., carry=...)` + `end_state` giữ trạng thái camera cuối của shot trước
  rồi mờ dần trong 1/3 đầu shot → không còn giật về điểm gốc ở điểm cắt; hai shot liền nhau cùng chủ thể giữ trục máy
  (`az`, trừ khi lệch >55°) → match cut; `kit.act` lái bước chân bằng quãng đường đã đi (chân không trượt, dừng mềm), tự quay
  mặt theo hướng đi, dùng đồng hồ tuyệt đối để nhịp không bị bật lại khi cắt; `actor_phase` theo id; đám đông không khai
  báo `look` thì nhìn nhân vật đầu shot. `house.py` cũng có bóng chạm đất. Chi tiết docs/town-stories.md mục "Mượt hơn +
  khung khớp hơn".
- **Chi tiết bề mặt và cảnh (23/12, chủ repo "Nâng cả ba loại"):** `tools/blocky/detail.py` dùng chung cho `town`, `counter`,
  Blink và `make-roblox.sh`: vải, tóc, vân gỗ, ngói, lá, tường, kim loại (vật liệu trong `kit.py` nhận theo **tên**, bảng
  `FINISHES`); giày, cổ áo, nút, túi, đường may, ngón tay (`DT.dress`, không đụng khuôn mặt và màu trong bible); nhà có cửa chớp,
  chậu hoa, máy lạnh, dây điện; bếp nhà Bin có gạch men, tủ, rèm, tranh; dung nham có vỏ nứt, núi lửa, đảo vỡ. Quy tắc khi thêm:
  gom nhiều khối nhỏ vào **một** lưới (`DT.multibox`), seed cố định, hoa văn mịn phải mờ dần theo khoảng cách
  (`Tree.near`), không đặt gì giữa máy quay và nhân vật, chi tiết mảnh không đổ bóng (`DT.no_shadow`). Tắt để so sánh:
  `LOOK_DETAIL=0`. Chi tiết và số đo: docs/town-stories.md mục "Chi tiết bề mặt", docs/roblox-video.md.
- **Truyện khối dựng trên GitHub (18/12, tự quyết vì 30 tập mỗi dạng):** `.github/workflows/blocky-render.yml` dựng song song
  mỗi brief một máy (repo công khai, miễn phí). Chỉ brief có `<brief>.approval.md` ghi "Kết luận: DUYỆT" mới dựng
  (`tools/blocky/queue.mjs`); thêm brief vào `render-queue/blocky.txt` rồi push. Chi tiết docs/town-stories.md.
