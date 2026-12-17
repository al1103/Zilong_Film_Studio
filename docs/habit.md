# Habit: Short 20 giây "N ngày", chữ thay lời đọc

Chế độ tùy chọn (`"genre": "habit"`), chủ repo yêu cầu ngày 17/12: "sử dụng và làm 1 cái y hệt đươc
không style khascd đi tí", kèm một video 100 ngày làm mẫu. Chỉ học khuôn của video mẫu
([docs/references/ironpep-100-days-shorts](references/ironpep-100-days-shorts/README.md)); nhân vật, màu,
cảnh và nhạc là của mình.

## Dựng

```bash
WALKER_SHEETS=/mnt/project-files/opuscraft/puppet-sheets/steps-walker \
  bash make-habit.sh examples/comic-history/brisk-walk-11-min-100-days.json out/brisk-walk-11-min-100-days.mp4
```

`tools/comic-history/habit.py` vẽ khung hình và tự làm nhạc 140 BPM, rồi `loudness.sh` (-14 LUFS),
`grade.sh STYLE=kinetic`, `kit.py` (.srt từ chữ của các shot, .kit.md, 3 thumbnail từ khung sạch) và
`tools/qa-video.mjs --genre habit`. Khoảng 1,5 phút cho 21 giây trên 4 CPU.
Không có `WALKER_SHEETS` thì dùng nhân vật vẽ bằng code (figure.py).

Không có giọng đọc: file mp4 chỉ có nhạc và tiếng động, file .srt có đúng các chữ trên màn hình
nếu muốn thu giọng sau.

## Brief

Viết tay (title-to-brief không sinh được loại này). Xem ví dụ `examples/comic-history/brisk-walk-11-min-100-days.json`.

- `habit.daily`, `habit.days`, `habit.session` (giây của một lần tập, cho đồng hồ), `habit.bpm` (140).
- `habit.shots`: 18–30 shot, mỗi shot:
  - `text`: 1–4 chữ hoa, `/` để xuống dòng.
  - `tone`: `neutral` trắng, `pain` đỏ (có rung), `mechanism` xanh, `reward` vàng.
  - `day`: ngày của shot, giữ nguyên nếu bỏ trống; chỉ được tăng dần và phải tới ngày cuối.
  - `beats`: số phách nhạc (mặc định 2, ≈0,86 s ở 140 BPM).
  - `scene` và các khóa của cảnh:
    - `street` (`sky` night/dusk/day hoặc 2 giá trị để chuyển, `rain`, `mood` tired/steady/strong, `walk`)
    - `feet`, `xray` (`labels`: heart, thigh, calf), `split` (ngày 1 bên trái, ngày cuối bên phải)
    - `vessel` (`open` mạch nở ra, `wide`, `warm` 0–1)
    - `muscle` (`strength`, `grow`: thớ cơ chân phồng theo bước, thanh sức mạnh 10 vạch)
    - `brain` (`lift` 0–1: mạng nơ-ron sáng dần từ xanh sang vàng)
    - `calendar` (lịch 100 ô, gạch X từ ngày trước đến ngày của shot)
    - `bars` (`drop` %, `title`, `names`, `source`: hai cột, cột sau thấp xuống)
  - `label`: nhãn nhỏ dưới chữ to cho cảnh bên trong.
  - `flash`: chớp trắng khi cắt vào (dùng cho mỗi ngày mới).
  - `hud`: `{"total": [0, 1100], "unit": "MIN"}`: đồng hồ thành tổng cộng dồn.
  - `sfx`: `heart` (tiếng tim đập).
- `publish.thumbnails[].clean: true`: thumbnail lấy khung sạch (không chữ, không HUD) ở giây `at`.

## Cận cảnh 3D trong cơ thể (`"scene": "body3d"`)

Chủ repo 17/12: "làm thử 3d tôi xem và mục đích video là sự thay đổi của cơ thể sau 100 ngày".
`tools/comic-history/body3d.py` (Blender EEVEE) vẽ 3 cảnh, mỗi cảnh có trạng thái ngày 1 (0) và ngày 100 (1):

- `heart`: tim đập nhanh, run ở ngày 1; đập chậm, mạnh, mạch vành sáng vàng ở ngày 100.
- `vessel`: camera trong lòng mạch, hồng cầu trôi qua; ngày 1 hẹp và chậm, ngày 100 rộng và nhanh.
- `muscle`: bó sợi cơ chân; ngày 1 xỉn, ngày 100 có xung vàng chạy dọc sợi.

Một shot: `"scene": "body3d", "set": "heart"|"vessel"|"muscle", "state": 0|1` hoặc
`"morph": [0, 1]` (đổi trong lúc shot chạy), `"orbit"` (độ quay camera, mặc định 10), `"push"`
(tiến vào, âm là lùi ra), `"label"` (nhãn nhỏ), nên đặt `"zoom": 1.0`. `make-habit.sh` tự render plate
trước (2 tiến trình, ~8 giây/khung ở 1080×1920, 12 sample) vào `PLATES` (mặc định `WORK/plates`).
Nhân vật walker vẫn là 2D của chủ repo; 3D chỉ dùng cho cận cảnh bên trong cơ thể.
Lời trên màn hình vẫn trung thực: "linked"/"có liên quan", không hứa thay đổi cơ thể chắc chắn.
Thử: `examples/body3d/body-100-days-3d-test.json` (8 shot, ~7 giây, chỉ là đoạn thử nên
không qua luật 18–30 shot).

## Luật (shotcraft/retention-rules.json, genre `habit`)

- Hook trong 2 shot đầu: việc nhỏ có số và số ngày, tối đa 8 chữ, khung 0 sáng.
- Khung truyện: HOOK → SHOCK (cái khó ngày 1) → GRIND (mốc ngày 1, 7, 30, 60 bằng lịch gạch X, xen
  cảnh bỏ cuộc rồi quay lại) → PAYOFF (bằng chứng, tổng, "SAME X." / "NEW YOU.") → nhạc dừng gắt để lặp về ngày 1.
- Ít nhất 3 cảnh bên trong cơ thể (x-ray, vessel, muscle, brain, bars), có cả tone `pain` và `reward`,
  một shot tổng cộng dồn.
- HUD luôn ở trên cùng (DAY x/N + thanh ngày bên trái, đồng hồ bên phải); chữ to ngay dưới HUD,
  nhãn ở 0,405H; không có chữ nào dưới 80% chiều cao.
- Khoa học trung thực: biểu đồ ghi "linked", tên nghiên cứu ở mô tả, không hứa chữa bệnh hay thay đổi
  cơ thể; bảng nguồn ở `<brief>.facts.md`.
- QA: 15–25 giây, không chấm lời đọc/khoảng lặng (không có giọng), chấm `story` bằng `checkHabit` và `arc` (mạch truyện: vật lộn, lúc suýt bỏ, twist 55–78%, kết quay lại hook, cảnh bên trong đi sau cảnh walker; xem docs/retention-rules.md).
