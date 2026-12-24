# Phim "2D trên map 3D" (`tools/world25/`)

Nhân vật phẳng vẽ bằng code đứng trong cảnh Blender, đổ bóng thật. Mỗi phim là **một file JSON**, không phải viết code. Luật kể và
hình: [rules/gia-thuyet.md](rules/gia-thuyet.md).

**Mới là công cụ dựng hình, chưa phải khuôn giao:** ra mp4 không tiếng. Còn thiếu lời căn nhịp, tiếng động, `.srt`, kit, thumbnail
và nối vào `brief-gate`, `render-check`, `giao-check`. Chưa có những thứ đó thì chưa giao, chưa đăng.

## Chạy

```bash
python3 tools/world25/run.py examples/world25/lang-mai-rom.json --stills   # một khung mỗi giây, ra sheet.png
python3 tools/world25/run.py <cảnh.json> --beats    # một khung đủ nét mỗi cảnh, để duyệt trước khi dựng
python3 tools/world25/run.py <cảnh.json> --draft    # cả phim, nửa độ phân giải; cần "brief" đã qua cổng truyện
python3 tools/world25/run.py <cảnh.json>            # 1080x1920; như trên
```

Cần Python có `pillow`, `ffmpeg` và Blender (đã thử 5.3). Ra `out/work/world25/<tên>/`. Mức mặc định ở `opuscraft.config.json` →
`world25`. Thoát 1 khi file cảnh sai, thiếu khung, hoặc nhân vật bị cắt mép (gần mép hơn `edge` bề ngang
khung; lúc máy còn chạy chỉ xét người được bám).

## File cảnh

| Trường | Nghĩa |
|---|---|
| `brief` | đường dẫn (tính từ file cảnh) tới brief có `"look": "world25"`; thiếu hoặc trượt `brief-gate` thì không dựng phim |
| `name`, `set`, `light`, `seed` | tên; bối cảnh trong `tools/world25/sets/`; `day`, `dusk`, `night`; hạt giống cho cây, đá |
| `shots[].dur`, `see` | giây; tả khung hình để duyệt |
| `camera.from`, `to` | `eye`, `look` (mét, z lên trên) và `lens`; `move: [giây, giây]` là lúc máy chạy; `ease` dưới 1 là vào nhanh |
| `camera.follow`, `lead` | bám x của một nhân vật, đi trước họ `lead` mét; khi đó x của `eye`, `look` là độ lệch |
| `camera.settle` | `x`, `time`: thôi bám và dừng ở x đó |
| `actors[]` | `id`, `cast` (bỏ trống thì theo id), `height`, `at`, `to` + `walk: [giây, giây]`, `mood: [[giây, dáng], ...]`, `mayLeave` |

- Hình có sẵn: `hero`, `reeve`, `mother`, `child`, `elder`, `healer` (bà lang), `girl`, `girlcup` (cầm cốc), `cow` (`calm`, `look`,
  `tail` nhấc đuôi). `face: "left"` lật mặt sang trái; mặc định nhìn phải. Dáng: `calm`, `blink`, `talk`, `shock` (tự nhảy giật mình), `worry`,
  `happy`; người làng có `reach` (với tay); riêng `hero` có `point`, `rat`, `rat-talk` (cầm chuột chết) và `<dáng>-free` (không cầm điện thoại). Chỉ `hero` có dáng đi. Thêm người ở `cast.py`.
- Trong bối cảnh `village`, đường làng chạy theo x quanh y = 0, nhà ở y dương, biển ở y âm. Chỗ có sẵn: nồi thuốc
  (-4,4; 2,5), giếng (6,2; 2,8), song chuồng (-9,5; 4,9), suối quanh x = -15 chảy ra biển, bìa rừng từ x = 16.
- Bối cảnh mới: file `sets/<tên>.py` có `build(k)` trả về hàm `ground(x, y)` là độ cao mặt đất. Khung chỉ được phụ thuộc file cảnh và số
  khung.
