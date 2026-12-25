# Cảnh hành động kiểu anime 3D viền đen (`tools/anime3d/`)

Chủ repo 25/12, sau cảnh đánh nhau 5 giây: "Thêm style này vào repo". Nhân vật 3D tô hai mức sáng phẳng, nét mực đen, trăng (hoặc
mặt trời lặn) khổng lồ sau lưng, bụi và tia lửa vẽ tay, khung chớp hai màu ở cú đòn quyết định, quay chậm.

**Mỗi cảnh là một file JSON**, không phải viết code: ai, ở đâu, làm gì, lúc nào, máy nhìn ai. Code tự lo khoảng cách để đòn chạm,
góc máy đủ người, ánh sáng, bụi, rung máy và tiếng. Vẽ bằng CPU: không cần Blender, Remotion hay card đồ hoạ.

**Mới là công cụ dựng cảnh, chưa phải khuôn giao:** ra mp4 có tiếng động, chưa có lời, `.srt`, kit, thumbnail và chưa nối
`brief-gate`, `giao-check`. Muốn đăng thì cảnh này là một đoạn trong phim đi đủ [quy-trinh.md](quy-trinh.md).

## Cài một lần

`ffmpeg` trong PATH và Python 3 có năm thư viện:

```bash
python3 -m pip install numpy numba scipy scikit-image opencv-python-headless
```

Windows: nếu lệnh Python là `python` thì gõ `python` thay `python3`, và đặt biến `PYTHON=python` cho `write-anime3d`. numba thường ra
bản cho Python mới chậm vài tháng; `pip` báo không có bản hợp thì dùng Python cũ hơn một số.

Muốn người vẽ mực 2D trên nền 3D thay cho người 3D: cùng khuôn file cảnh, xem [ink3d.md](ink3d.md).

## Chạy

```bash
python3 tools/anime3d/run.py examples/anime3d/dau-kiem-rung-tre.json --check   # chỉ kiểm file cảnh, in giây từng đòn chạm
python3 tools/anime3d/run.py examples/anime3d/dau-kiem-rung-tre.json --beats   # một khung mỗi cảnh, mỗi cú đòn: sheet.jpg
python3 tools/anime3d/run.py examples/anime3d/dau-kiem-rung-tre.json --draft   # cả phim 270x480
python3 tools/anime3d/run.py examples/anime3d/dau-kiem-rung-tre.json           # 1080x1920, xong tự chạy render-check
python3 tools/anime3d/run.py examples/anime3d/danh-nhau-5s                     # phim mẫu viết tay; --music thêm trống và đàn
```

Ra `out/work/anime3d/<tên>/`. Cỡ khung, số tiến trình ở `opuscraft.config.json` → `anime3d`. Mặc định không nhạc, theo
[luật giao file](rules/giao-file.md).

Đo trên máy cloud 4 nhân CPU 2,1 GHz, không card đồ hoạ: phim mẫu 5 giây vẽ nháp 31 giây, bản đầy đủ 3 phút (gần 4 phút tính cả nén và
`render-check`); cảnh `dau-kiem-rung-tre` 10 giây nháp khoảng 40 giây, đầy đủ gần 5 phút (6 phút cả nén và kiểm). Mỗi tiến trình ở cỡ đầy
đủ ăn khoảng 0,8 GB RAM: máy ít RAM thì `--jobs 2`. Chưa đo trên Windows hay macOS.

## Để DeepSeek viết cảnh

```bash
node tools/write-anime3d.mjs "Cô gái nón lá bị kiếm khách chặn trong rừng tre, cô đỡ một đòn, né một đòn rồi hạ gục" --seconds 10
node tools/write-anime3d.mjs "<tả cảnh>" --look        # thêm bước đọc ảnh: dựng khung nháp, xem, sửa tối đa 2 vòng
node tools/write-anime3d.mjs --review <cảnh.json>      # chỉ xem khung của file cảnh có sẵn
```

1. Model (`llm.provider`, hiện là `deepseek-flash`) chọn trong bộ từ vựng `tools/anime3d/catalog.json`, trả về JSON.
2. `tools/anime3d/check.py` dàn cảnh thử, không vẽ. Sai thì lỗi kèm con số quay lại cho model sửa, tối đa 3 lần; vẫn sai thì dừng.
   Ví dụ: "cảnh 3, việc 1: kiem cách linh 3.4 m, đòn "strike" cần từ 0.8 đến 2.4 m: thêm việc "run" với "to": "linh" ngay trước".
3. Có `--look`: dựng một khung mỗi cảnh và mỗi cú đòn, `deepseek-flash` đọc ảnh, so với câu `see` của cảnh đó. Khung không khớp thì
   file cảnh được viết lại; giữ bản ít khung sai nhất.
4. Ý tưởng cần thứ chưa vẽ được (súng, thú, mưa, trong nhà) thì dừng ngay và nói thiếu gì.

**Chưa chạy với key DeepSeek thật:** các bước trên mới thử bằng câu trả lời giả trong `test/anime3d.test.mjs`.

## File cảnh

| Trường | Nghĩa |
|---|---|
| `name`, `title`, `format`, `seed` | tên (chữ thường, số, gạch nối); tiêu đề; `9:16` (mặc định) hoặc `16:9`; hạt giống cho bụi |
| `set`, `light` | `temple-yard` (sân đình), `bamboo-grove` (rừng tre); `night`, `dusk` |
| `actors[]` | `id`, `cast`, `at` (chỗ đứng), `face` (nhìn ai), `pose` (`guard` thủ thế, `stand` đứng thường). 1 đến 3 người, nhiều nhất 1 người đá |
| `shots[]` | `dur` giây, `see` câu tả khung hình, `speed` dưới 1 là quay chậm, `camera`, `acts` |
| `camera` | `type`, `on` (ai phải thấy), `side` (`front`, `left`, `right`, `back`), `move` (`still`, `push`, `pull`, `orbit`) |
| `acts[]` | `who`, `do`, `at` (giây tính từ đầu cảnh); tuỳ việc: `to`, `target`, `side`, `result`, `heavy` |

- **Người:** `wanderer` (nón lá, khăn đỏ, gậy tre), `swordsman` (áo chàm, kiếm), `stone-giant` (người đá 4 m).
- **Chỗ đứng:** `center`, `left`, `right`, `front`, `back`, `front-left`, `front-right`, `back-left`, `back-right`, hoặc `[x, y]` mét.
- **Việc của người:** `stand`, `guard`, `challenge` (chĩa vũ khí), `walk`, `run`, `leap`, `dodge`, `strike`, `sweep`, `thrust`,
  `leap-strike`, `block`, `kneel`, `tip-hat` (chỉ `wanderer`). **Của người đá:** `guard`, `walk`, `roar`, `smash`, `swipe`.
- **Kết quả đòn (`result`):** `hit`, `block`, `miss` (người kia phải né), `down` (người ngã hẳn), `shatter` (người đá vỡ tung).
  Người trúng đòn tự lùi, tự đỡ, tự ngã, không phải ghi thêm việc. `heavy: true` thêm khung chớp hai màu, tối đa 2 trong 1 giây.
- **Máy (`type`):** `wide`, `low`, `profile`, `over` (qua vai người thứ nhất), `medium`, `close`, `high`. `side` là ý muốn: máy tự xoay
  thêm tối đa 56 độ khi người bị che hay quá nhỏ.
- `run`, `walk` tới một người thì tự dừng đúng tầm đánh. Độ dài từng việc và lúc đòn chạm: `tools/anime3d/catalog.json`.

## Chưa làm được

- Chỉ hai dáng người, chung một khuôn mặt, và một người đá; hai `swordsman` trong một cảnh mặc giống hệt nhau.
- Không nói, không nhép miệng, không cầm nắm đồ vật, không vật nhau, không leo lên người đá (phim mẫu làm được vì viết tay).
- Hai bối cảnh, đều ngoài trời, không mưa, không đám đông.
- Trăng luôn đứng sau người được quay ở mọi góc máy: chủ ý cho đẹp, không đúng hướng thật.
- Tiếng tổng hợp bằng mã, mới đo, chưa ai nghe duyệt. Chưa chấm theo [output-rubric.md](output-rubric.md).

## Thêm người, động tác, bối cảnh

| Muốn thêm | Sửa ở | Ghi tên vào `catalog.json` |
|---|---|---|
| màu áo khác cho dáng người có sẵn | `SKINS` trong `director.py` | `cast` |
| động tác theo khoá | `HUMAN` hoặc `GIANT` trong `moves.py`, chỗ đứng cuối ở `END` | `moves`, có `hit` nếu là đòn |
| bối cảnh | hàm trả về (vật, đèn, vật cản) trong `stage.py`, thêm vào `SETS` | `sets` |
| màu trời | `SKIES` trong `shade.py`, `LIGHTS` trong `director.py` | `lights` |

`engine.py` lưới và máy quay, `shade.py` tô màu và nét mực, `human.py` và `giant.py` thân người, `rig.py` xương và vải, `fx.py` hiệu ứng,
`render.py` vẽ một khung, `sound.py` tiếng. Phim viết tay (`film.py` + `sound.py`) chỉ dùng khi file cảnh không tả nổi.
