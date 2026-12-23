# Video Roblox (Short 6 s + bộ cutscene cho Studio)

Chủ repo 18/12: "làm 1 video 6s bằng roblox". Máy cloud không có Roblox Studio, nên mỗi video có hai phần
cùng một kịch bản:

1. **Bản xem trước**: Blender dựng cảnh khối vuông kiểu R6 (nhân vật và cảnh tự làm, không logo,
   không tài sản của Roblox, không chép game nào). Âm thanh làm bằng code, không giọng, không nhạc (chủ repo 18/12: chỉ ambience gió, foley bước chân/tim, hard SFX; nhạc ở `.work/music-stem.wav`), kèm `.srt`.
2. **Bộ cutscene cho Roblox Studio**: file `.rbxmx` kéo vào Studio, bấm Play là diễn lại đúng các shot
   (camera, động tác, chữ), rồi quay màn hình để có bản thật trong game.

Mẫu: `examples/roblox/last-jump.json` ("The Last Jump of the Lava Obby": sàn biến dung nham, nhảy cú
cuối, trượt mép, lộ ra mới là màn 1 trên 50).

## Chạy

```
bash make-roblox.sh examples/roblox/last-jump.json [thư mục ra]
```

Ra: `<name>.mp4` (1080×1920), `.srt`, `.kit.md` (tiêu đề, mô tả, tag, thumbnail), 3 thumbnail,
`studio-kit/` (`<name>-kit.rbxmx`, `HUONG-DAN.md`, script Luau rời, ảnh mặt), `qa.txt`, `.policy.md`.
EEVEE 720×1280 khoảng 10 s một khung (180 khung ≈ 30 phút), rồi phóng lên 1080×1920 khi ghép.
Mặc định ở khối `roblox` trong `opuscraft.config.json`; đổi một lần bằng `ROBLOX_RES="1080 1920"`,
`ROBLOX_SAMPLES`, `ROBLOX_ENGINE`, xem thử vài khung bằng `ROBLOX_FRAMES=1-30`.

## Chi tiết bề mặt (23/12, chủ repo "Nâng cả ba loại")

`obby_short.py` dùng chung `tools/blocky/detail.py` với truyện khối (docs/town-stories.md, "Chi tiết bề mặt"). Cùng nhân vật, cùng màu,
cùng khuôn mặt; thêm:

- **Nhân vật:** vân vải, quần denim, cổ áo, nút, thắt lưng, giày có đế, ngón tay, đường chỉ mũ, tóc dưới mũ.
- **Ô gạch và bệ:** viền, rãnh, bu lông, khe hông, giá đỡ; bệ đích lát đá, vạch vàng đen ở mép trượt, tấm ốp có đinh, cột xuống dung nham, đèn góc.
- **Dung nham:** vỏ nguội nứt nhỏ và muội từ `crust.png` (ô lát liền mạch 1024 px, `faces.py` vẽ mỗi lần dựng; ảnh rẻ hơn node
  nhiễu và không lấp lánh ở xa), vùng nóng nguội; đá bazan có chân phát sáng; tàn lửa bay (chỉ theo giờ hành động).
- **Chân trời:** núi lửa bằng cột khối (`volcano`: sườn lõm, bậc vỡ, miệng sáng, 3 dòng dung nham quay về đường chạy), khói và mây mềm (`puffs`), đảo vỡ, trời có dải mây. Sương ở compositor hạ tương phản để nhân vật rõ nhất;
  tàn lửa không bao giờ nằm giữa máy quay và nhân vật.

- **Ánh sáng:** nắng 3.2 → 2.5, đèn hắt từ dung nham 6000 → 3300, vì da và tay áo cháy trắng nên mất hình bàn tay, nếp vải.

Đo ở 720×1280, 32 mẫu: 16,3 → 22,0 giây CPU mỗi khung (+36%). Tắt: `LOOK_DETAIL=0`.
Bộ kit Studio chưa có phần trang trí này: nó chỉ ở bản xem trước Blender.

## Spec

Một file JSON là nguồn duy nhất cho cả Blender lẫn Studio:

- `hook`: chữ khung đầu (câu hỏi gây tò mò, có ngay khung 0).
- `set`: vị trí ô gạch, cú nhảy, mép, bệ đích, các màn phía xa.
- `shots`: mỗi shot có `t` (giây trên màn hình), `action` (khoảng thời gian hành động được chiếu,
  cho phép tua chậm hay nhảy cóc), `camera` (`hook`, `track`, `low`, `edge`, `reveal`), `caption`, `see` (tả khung hình).
- `sfx`, `thumbnails`.

Mọi tư thế và camera là hàm thuần của thời gian, nên Blender (`tools/roblox/obby_short.py`) và Luau
(`CutscenePlayer.client.lua`) cho cùng một cảnh. `test/roblox-kit.test.mjs` giữ hai bên khớp hằng số.

## Bộ kit Studio

`node tools/roblox/studio-kit.mjs <spec> <thư mục> [--faces DIR]`. Kit gồm:

- `ObbySet` (Script): dựng dung nham, ô gạch, bệ, các màn bằng Part; nhân vật R6 từ
  `HumanoidDescription` với màu tự chọn; cất Baseplate/SpawnLocation vào ServerStorage (không xoá).
- `CutscenePlayer` (LocalScript): camera Scriptable, khớp R6 qua `Motor6D.Transform`, chữ bằng ScreenGui.
- `ShotData` (ModuleScript): spec dịch sang Luau, trục Blender (x, y, z) thành Roblox (x, z, y).

Không dùng HttpService, không đăng nhập, không cookie `ROBLOSECURITY`. Cách dùng từng bước: `HUONG-DAN.md` trong kit.

Chưa kiểm chứng trong Studio thật (máy cloud không có Studio): chiều vung tay chân của R6 (đổi bằng
`forward = -1` trong ShotData) và góc nhìn (Blender và Roblox tính FOV khác nhau một chút).

## Quy tắc

- Không logo, tên hay hình của Roblox trên thumbnail và tiêu đề; mô tả ghi rõ không liên kết với Roblox.
- Nhân vật, màu, khuôn mặt, nhạc đều tự làm. Không chép game, map hay nhân vật có sẵn.
- Hook ngay khung đầu, đổi cảnh mỗi 1–1,5 s, twist ở cuối, video ≥8/10 QA, qua `policy-check`.
