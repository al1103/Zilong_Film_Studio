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

Tối ưu tốc độ (22/12): khung hình vẽ song song theo `JOBS` (mặc định mọi CPU), nhạc tổng hợp ở tiến trình
riêng **trong lúc** vẽ khung (không còn cộng ~6–8 s sau khi vẽ xong), preview một khung mỗi shot cũng chạy
song song (look check nằm trên đường tới hạn), `grade()` gộp thành một phép nhân ma trận 3×3 float32
(nhanh gấp ~3 lần, lệch ≤1/255 so với bản cũ), PNG khung trung gian nén mức 3 (`PNG_LEVEL`, mất ~5% dung
lượng, ghi nhanh ~40%). Đo trên 12 luồng, phim 24 s (711 khung): 107 s → 77 s cho `habit.py` (frames + nhạc),
preview 14 s → 5 s; ảnh ra trùng khớp bản cũ (PSNR 50 dB với mp4 đã giao, QA vẫn 10/10 mọi mục).

Không có giọng đọc và không nhạc (chủ repo 18/12: "chỉ có âm thanh Ambience, Foley, Hard SFX và srt"): file mp4 chỉ có
ambience (gió phố, tiếng trong cơ thể, phòng), foley (bước chân, hơi thở, tim) và hard SFX (`sfx.wav` của `habit.py`);
nhạc theo `habit.sound` vẫn làm nhưng chỉ nằm ở `music-stem.wav` trong thư mục work (`DELIVER_MUSIC=1` đưa lại).
File .srt có đúng các chữ trên màn hình để chủ repo tự thu giọng sau.

## Nhạc khác nhau mỗi video (chính sách YouTube, 18/12)

Luật spam của YouTube lấy "kênh dùng đúng một bản nhạc nền trên nhiều video" làm ví dụ sản xuất hàng loạt
(docs/youtube-policy.md). Tempo theo bộ âm thanh `habit.sound` (mục dưới), và `habit.py` chọn giọng (A/B/C/D/E/G minor), vòng hợp âm
(`Am F C G`, `Am G F G`, `Am Dm F E`, `F G Am Am`), kiểu hi-hat (`offbeat`, `shuffle`, `sixteenths`) và tiếng
stab (`saw`, `square`, `pluck`) theo tên brief, ghi vào `timeline.json` và kit (`music.variant`). Ghim bằng
`"habit": {"music": {"key": "D minor", "loop": "Am G F G", "hats": "shuffle", "stab": "pluck"}}`;
`"music": "classic"` chơi lại bản cũ. Policy-check cảnh báo khi 2–3 video liền trước cùng bản.

## Âm thanh và khuôn dựng riêng cho mỗi video (chủ repo 18/12)

Chủ repo: "mỗi 1 video âm thanh khác nhau và format làm khác nhau của 100day". Sáu video 100 ngày đầu
cùng một khuôn (mở ngày 100, tua về ngày 1, các tờ lịch, chia đôi, câu hỏi cuối), cùng 140 BPM, cùng bộ
trống. Từ nay mỗi brief 100 ngày chọn **một bộ âm thanh** (`habit.sound`) và **một khuôn dựng**
(`habit.format`) trong `shotcraft/habit-formats.json`, khác với các video gần nhất.

Bộ âm thanh (nhạc, tiếng mỗi ngày mới, tiếng cắt cảnh, đoạn dâng vào ngày 100, cách kết, tiếng tim, mặt
đường của tiếng bước chân; giọng/vòng hợp âm ở mục trên vẫn đổi theo tên brief):

| `habit.sound` | BPM | Nhạc | Ngày mới | Cắt cảnh | Kết | Tim | Bước chân |
|---|---|---|---|---|---|---|---|
| `drive` | 140 | kick mỗi phách, clap, hat, stab (bản cũ) | sub drop | whoosh | dừng cứng | trầm | nhựa đường |
| `halftime` | 150 | half-time trap, 808 trượt, hat cuộn, chuông | 808 boom | tick | băng chậm dần | điện tử | đường chạy |
| `strings` | 136 | dây staccato, pizzicato, pad dây | timpani | swell | hợp âm lớn | đục | sỏi |
| `clock` | 128 | tiếng đồng hồ, kick nhẹ, piano rải | chuông | lật giấy | "ding" | trầm | sàn gỗ |
| `tribal` | 144 | trống tom, shaker, drone | gong | shaker | gong | đục | sỏi |
| `synthwave` | 124 | arpeggio, snare gated, pad | swell ngược | zap | swell ngược | điện tử | nhựa đường |

Không ghi `habit.bpm` để dùng tempo của bộ âm thanh (ghi thì brief thắng). Tempo chậm thì video dài hơn:
27 shot × 2 phách ở 124 BPM là 26 s, quá 25 s, nên bớt shot.

Khuôn dựng (cấu trúc, cách mở, cách kết, nhịp lịch, tỉ lệ cảnh trong người, và bố cục HUD/chữ/chuyển cảnh):

| `habit.format` | Mở | Giữa | Kết | HUD / chữ / cắt |
|---|---|---|---|---|
| `rewind` | bên trong ngày 100 + câu hỏi, shot 2 tua về ngày 1 | đếm ngày lên, 4–6 tờ lịch | chia đôi gần cuối, shot cuối quay lại cảnh shot 1 bằng câu hỏi | hộp / giữa / chớp trắng |
| `versus` | chia đôi ngày 1 và ngày 100, hỏi đâu là ngày 100 | từng cặp ngày 1 / ngày 100 (phố, chân, cơ quan), 0–2 tờ lịch | chia đôi trả lời, không hỏi | dải trên / trái / lia ngang |
| `checkpoints` | người đi ngày 1 hỏi "đến ngày 100 thì sao?" | mỗi tờ lịch là một trạm, ngay sau là cận cảnh 3D ở mốc đó | chia đôi gần cuối, câu chốt | vòng tròn / băng màu / nhiễu glitch |
| `inside-out` | lặn thẳng vào cơ quan ngày 1 | 45–70% shot ở bên trong, tối đa 5 cảnh trong liền nhau | bay ra khỏi ngực ra phố ngày 100 (`cam: emerge`) | dải trên / giữa / mở tròn |
| `myth` | nêu lời đồn thành câu hỏi ("10 MIN / DOES NOTHING?") | biểu đồ bằng chứng ở giữa video | phán quyết, tone `reward` | vòng tròn / trái / chớp trắng |

`habit.layout` ghi đè bố cục của khuôn: `{"hud": "boxes|strip|corner", "words": "center|left|band",
"cut": "flash|whip|glitch|iris"}`. Mọi khuôn vẫn giữ luật chung: hook trong 3 s có câu hỏi, không giọng đọc,
có `.srt`, nhạc và tiếng động tự làm, cận cảnh 3D theo đúng thói quen, cho thấy cơ thể ngày 100.

**Chặn trùng trước Blender:** `tools/variety-check.mjs` (make-habit.sh tự chạy) báo FAIL khi bộ âm thanh giống
1 trong 3 video 100 ngày gần nhất, khuôn giống 1 trong 2 video gần nhất, cặp âm thanh + khuôn giống 1 trong 6
video gần nhất, hoặc shot list không theo đúng khuôn đã chọn (`tools/habit-format.mjs`), hoặc độ dài ở tempo đó
ngoài 15–25 s. Video cũ trong log không ghi gì được tính là `drive` + `rewind`. Viết brief mới thì hỏi cặp kế
tiếp trước:

```
node tools/variety-check.mjs --pick
```

rồi ghi `"sound"` và `"format"` vào `habit`, viết shot list theo bảng trên. QA (`checkLook`, `checkHabit`,
`checkArc`) đọc khuôn: chỉ `rewind` bắt shot cuối quay lại shot 1 bằng câu hỏi; `versus` cho ngày 1 và ngày 100
xen nhau và lộ cơ thể ngày 100 sớm; `inside-out` cho ở trong người 5 cảnh liền.

## Brief

Viết tay (title-to-brief không sinh được loại này). Xem ví dụ `examples/comic-history/brisk-walk-11-min-100-days.json`.

- `habit.daily`, `habit.days`, `habit.session` (giây của một lần tập, cho đồng hồ), `habit.bpm` (140).
- `habit.shots`: 18–30 shot, mỗi shot:
  - `text`: 1–4 chữ hoa, `/` để xuống dòng.
  - `tone`: `neutral` trắng, `pain` đỏ (có rung), `mechanism` xanh, `reward` vàng.
  - `day`: ngày của shot, giữ nguyên nếu bỏ trống; chỉ được tăng dần và phải tới ngày cuối.
  - `beats`: số phách nhạc (mặc định 2, ≈0,86 s ở 140 BPM).
  - `scene` và các khóa của cảnh:
    - `street` (`sky` night/dusk/day hoặc 2 giá trị để chuyển, `rain`, `mood` tired/steady/strong, `walk`,
      `gait` walk/run/climb: `run` chạy bộ, `climb` leo cầu thang có vẽ bậc, tay vịn; `feet` và `split` cũng nhận `gait`)
    - `feet`, `xray` (`labels`: heart, thigh, calf), `split` (ngày 1 bên trái, ngày cuối bên phải)
    - `vessel` (`open` mạch nở ra, `wide`, `warm` 0–1)
    - `muscle` (`strength`, `grow`: thớ cơ chân phồng theo bước, thanh sức mạnh 10 vạch)
    - `brain` (`lift` 0–1: mạng nơ-ron sáng dần từ xanh sang vàng)
    - `calendar` (lịch 100 ô, gạch X từ ngày trước đến ngày của shot)
    - `bars` (`drop` %, `title`, `names`, `source`: hai cột, cột sau thấp xuống; luôn ghi `names` và `source`
      của đúng nghiên cứu, mặc định chỉ là WITHOUT / WITH THE HABIT và không có dòng nguồn;
      `rise` % thay cho `drop` khi thói quen làm tăng một con số: cột sau mọc lên, nhãn "+N%")
  - `label`: nhãn nhỏ dưới chữ to cho cảnh bên trong.
  - `flash`: chớp trắng khi cắt vào (dùng cho mỗi ngày mới).
  - `hud`: `{"total": [0, 1100], "unit": "MIN"}`: đồng hồ thành tổng cộng dồn.
  - `sfx`: `heart` (tiếng tim đập).
- `publish.thumbnails[].clean: true`: thumbnail lấy khung sạch (không chữ, không HUD) ở giây `at`.

## Mô tả hình trước khi render (bắt buộc, chủ repo 17/12)

Chủ repo: "miêu tả render hình ảnh như thế nào trước rồi thêm 1 con agent chấm điểm theo mô tả đó đã đạt chưa
rồi mới render, có sự khác biệt cơ thể thì biểu diễn vào hình ảnh sau 100 ngày và lưu quy tắc này vào render
100 ngày là dạng 3d", và "đoạn đầu thì tò mò, cắt lớp 3d thì dễ hiểu". Từ đó:

1. **Mỗi shot có `"see"`:** 4–30 từ tả khung hình sẽ thấy (nhân vật, góc máy, ánh sáng, thay đổi cơ thể).
   Viết xong cho `video-reviewer` chấm và `video-approver` duyệt mô tả (18/12, [video-approver.md](video-approver.md)).
2. **Chấm trước khi render đầy đủ:** `make-habit.sh` tự render một khung giữa mỗi shot (`habit.py --preview`,
   plate 3D dùng lại cho bản đầy đủ), rồi `node tools/review-look.mjs <brief> <preview>`:
   - code: `checkLook` + độ sáng từng khung + khung ngày 100 phải khác rõ khung ngày 1 cùng bộ phận;
   - agent: một Claude xem từng khung cạnh dòng `see`, chấm 0–10, mọi shot phải ≥8.
   Không có khoá Claude (máy cloud này): `video-reviewer` chấm bản xem trước, `video-approver` duyệt và ghi
   `approval.md` (mã băm khớp khung hiện tại), rồi chạy lại; chủ repo vẫn có thể tự duyệt bằng `LOOK_APPROVED=1`. `PREVIEW_ONLY=1` dừng sau bước chấm. Giữ `look.md` cạnh brief (`<brief>.look.md`).
3. **Thay đổi cơ thể vẽ ra ở cuối:** sau ngày cuối phải có shot cho thấy cơ thể ngày 100 (split hai dáng đi,
   body3d ở state 1 hoặc morph) với `"change"` chỉ lấy từ danh sách có nguồn: posture, stride, breathing,
   heart, vessel, muscle-endurance. Không vẽ hay ghi chân to, cơ to, sáu múi, giảm cân khi không có nguồn
   (đi bộ nhanh là bài sức bền: chân dai hơn, không to ra).
4. **100 ngày mặc định 3D:** brief ≥100 ngày cần ít nhất 3 shot `body3d`, trừ khi ghi `"habit": {"look": "2d"}`.
5. **Đầu tò mò:** một trong 2 shot đầu là câu hỏi hoặc bỏ lửng ("11 MINUTES?", "..."); bên trong cơ thể
   ở trạng thái ngày 100 chỉ lộ ra từ nửa sau video, trừ shot 1 "mở bằng kết quả" có shot 2 tua về ngày 1 (mục dưới).
6. **Cắt lớp 3D dễ hiểu:** mỗi cận cảnh có nhãn gọi tên bộ phận (≤5 chữ, kèm ngày), một ý một cảnh,
   mỗi bộ phận xuất hiện cả lúc đầu (state ≤0,35) và lúc cuối (≥0,8) để thấy so sánh.

QA mục `look` chấm 1–6 trên brief. Mẫu: `examples/comic-history/body-change-100-days.json`.

## Cận cảnh 3D trong cơ thể (`"scene": "body3d"`)

Chủ repo 17/12: "làm thử 3d tôi xem và mục đích video là sự thay đổi của cơ thể sau 100 ngày".
`tools/comic-history/body3d.py` (Blender EEVEE) vẽ 7 cảnh, mỗi cảnh có trạng thái ngày 1 (0) và ngày 100 (1):

- `heart`: tim đập nhanh, run ở ngày 1; đập chậm, mạnh, mạch vành sáng ở ngày 100.
- `vessel`: camera trong lòng mạch, hồng cầu trôi qua; ngày 1 hẹp và chậm, ngày 100 rộng và nhanh.
- `muscle`: bó sợi cơ chân; ngày 1 xỉn, ngày 100 có xung sáng chạy dọc sợi (không bao giờ to ra).
- `lung`: cây phế quản và túi khí; ngày 1 thở nhanh, nông; ngày 100 thở chậm, sâu (change `breathing`).
- `knee`: xương đùi, xương chày, sụn chêm, bánh chè, gân và cơ đùi trước; ngày 1 bánh chè lắc, gân đỏ căng;
  ngày 100 gập êm, cơ đùi phát xung mỗi bước (change `leg-strength`).
- `bone`: lát cắt xương với mạng bè xương; mỗi bước một xung tải chạy dọc xương, ngày 100 sáng hơn, bè xương
  không dày lên trên hình (change `bone-loading`).
- `brain`: mạng tế bào thần kinh; ngày 1 nhấp nháy lệch nhau, ngày 100 một sóng chậm quét đều (change `sleep-depth`).

### Bên trong cơ thể theo đúng thói quen (chủ repo 18/12)

Chủ repo: "100 day nó giống đang bị lặp lại về hình ảnh cơ và máu". Từ nay mỗi loại thói quen cho thấy đúng bộ
phận nó luyện, với màu riêng, theo `shotcraft/body-subjects.json`:

| Thói quen | Cảnh 3D (cảnh mở đầu in đậm) | Màu ngày 100 |
| --- | --- | --- |
| đi bộ, bước chân | **heart**, vessel, muscle | vàng |
| chạy bộ | **lung**, heart, bone | xanh ngọc |
| leo cầu thang | **knee**, muscle, bone | san hô |
| đạp xe | **knee**, lung, heart | xanh chanh |
| bơi | **lung**, heart, muscle | xanh nước |
| squat, chống đẩy, tạ | **muscle**, bone, knee | hồng tím |
| ngủ | **brain**, heart | tím |
| hít thở, thiền | **brain**, lung, heart | xanh dương |

- Thói quen tự nhận theo `habit.daily` và tên brief; `habit.kind` ghi đè, `habit.accent` đổi màu
  (gold, teal, coral, violet, lime, aqua, magenta, blue). Màu đi vào ánh viền, nền, xung sáng của cảnh 3D,
  màu grade ngày 100 và hạt sáng trong habit.py.
- Đường máy quay cho shot body3d: `"path"`: `orbit` (mặc định, dùng `orbit`/`push` như cũ), `spiral` (nửa vòng
  vừa quay vừa tiến, tính là vòng quanh bộ phận), `crane` (từ dưới lên), `top` (từ trên xuống), `slide` (lướt
  ngang), `through` (bay xuyên vào: mạch máu, khí quản). Các shot body3d dùng ít nhất 3 kiểu đường.
- Thay đổi ngày 100 của mỗi cảnh phải có nguồn thật trong `.facts.md` của brief ("linked"); không có nguồn cho
  thói quen đó thì bỏ cảnh đó, không bịa trích dẫn.
- `node tools/variety-check.mjs <brief>` (make-habit.sh tự chạy trước Blender, dừng khi FAIL): cảnh 3D phải nằm
  trong danh sách của thói quen; so với 6 video 100 ngày gần nhất (`variety-log.jsonl` cạnh thư mục daily, ghi sau
  mỗi lần render; `VARIETY_LOG` đổi chỗ) và các brief `RECENT_BRIEFS=a.json,b.json`, báo FAIL khi cùng cảnh mở
  đầu và cùng bộ cảnh, danh sách shot (cảnh, bộ phận, đường quay) giống từ 60%, cùng thay đổi ngày 100 trên cùng
  bộ phận, hoặc cùng loại thói quen mà cùng màu.

### Thói quen tác động thế nào lên bộ phận đó (chủ repo 18/12)

Chủ repo: "render lại video và làm điều đó nó tác động kiểu gì tới bộ phận đó". Cảnh 3D không chỉ sáng lên mà cho
thấy cơ chế, và mỗi cảnh nói cơ chế đó bằng một dòng ngắn:

- Mỗi shot body3d của video 100 ngày có `"how"`: thói quen làm gì với bộ phận đó, tối đa 6 từ và 32 ký tự, vẽ
  dưới nhãn (mũi tên màu của thói quen, chữ gõ dần trong 1/3 đầu shot). Câu `how` chép nguyên văn vào `.facts.md`
  của brief, ngay cạnh nguồn của nó.
- `tools/variety-check.mjs` (luật 3) báo FAIL trước Blender khi một shot 3D thiếu `how`, dòng quá dài, hoặc dòng
  không có trong `.facts.md`.
- Hình cơ chế đã có trong `body3d.py` (gợi ý cách làm, chi tiết ở `sets.<bộ phận>.how` trong
  `shotcraft/body-subjects.json`):
  - tim: động mạch chủ trong suốt, mỗi nhịp đẩy một khúc hồng cầu lên; ngày 100 bóp đầy hơn, đẩy xa hơn, nhịp chậm hơn.
  - phổi: cùng kích thước, ngày 1 thở nhanh nông, ngày 100 chậm sâu (không bao giờ vẽ phổi to ra).
  - gối: sụn không có mạch máu; mỗi lần gập dịch khớp bị ép ra, mỗi lần duỗi thấm vào lại; ngày 1 chỉ 1/3 hạt dịch chạy.
  - xương: tín hiệu tải chạy dọc xương mỗi bước; thanh xương chỉ dày lên rất nhẹ (xương đổi chậm, minh hoạ chứ
    không phải phim chụp).
  - cơ: ngày 100 nhiều sợi cơ bắn xung cùng lúc, cùng kích thước.
- Ví dụ: `examples/comic-history/jogging-100-days.json` (phổi, tim, xương) và `stairs-100-days.json` (gối, cơ
  đùi, xương), nguồn trong `.facts.md` của từng brief.

Một shot: `"scene": "body3d", "set": "heart"|"vessel"|"muscle"|"lung"|"knee"|"bone"|"brain", "state": 0|1` hoặc
`"morph": [0, 1]` (đổi trong lúc shot chạy), `"how"` (dòng cơ chế, bắt buộc với video 100 ngày), `"path"` (đường quay, xem trên), `"orbit"` (độ quay camera, mặc định 10), `"push"`
(tiến vào, âm là lùi ra), `"label"` (nhãn nhỏ, có tên bộ phận), nên đặt `"zoom": 1.0`. `make-habit.sh` tự render plate
trước (2 tiến trình, ~8 giây/khung ở 1080×1920, 12 sample) vào `PLATES` (mặc định `WORK/plates`).
Từ 17/12 video 100 ngày dùng cả nhân vật 3D (mục cuối file); cảnh x-ray vẫn dùng tờ vẽ của chủ repo.
Lời trên màn hình vẫn trung thực: "linked"/"có liên quan", không hứa thay đổi cơ thể chắc chắn.
Thử: `examples/body3d/body-100-days-3d-test.json` (8 shot, ~7 giây, chỉ là đoạn thử nên
không qua luật 18–30 shot).

## Nền có chi tiết (`habit.detail`, chủ repo 23/12: "Nâng cả ba loại")

Mặc định bật (`habit.detail: true` trong opuscraft.config.json); `HABIT_DETAIL=0` vẽ lại nền phẳng cũ cho một lần chạy, để so
trước/sau. Code: `tools/comic-history/backdrop.py`, `Scenes`/`stairs` trong figure.py, `surface`/`tissue_back` trong body3d.py.

- **Phố (street, feet, split, và đường đạp xe):** mây trôi, mặt trời, dãy nhà xa mờ, dãy nhà gần có bể nước, ăng ten, ban
  công, cửa sổ; hàng quán có mái hiên, cây, tường rào; vỉa hè lát gạch, bó vỉa, mặt đường có vạch và nắp cống, ghế, thùng
  rác, bồn hoa; cỏ mờ sát ống kính. Trời mưa: mặt đất ướt phản chiếu. Cận chân: hàng quán to và mờ hơn (tiêu cự).
- **Cầu thang:** tường gạch, song lan can, gờ chống trượt, lặp đúng theo chu kỳ bước nên không giật.
- **Lịch:** treo bằng dây trên tường có nắng cửa sổ, gáy lò xo, số ngày nhỏ trong ô, bàn có sách, cốc, bình nước, cây. Phòng ấm
  dần theo ngày. **Biểu đồ:** cột khối trên sàn bóng, lưới và trục không ghi số (số thật chỉ ở nhãn và `source`).
- **Cảnh 3D trong cơ thể:** vân mô, mạch nhỏ dưới bề mặt, xương có hạt, phía sau là mô mờ thay cho nền đen; độ phát sáng ngày
  100 bị chặn (`cap`, `GLOW_MAX`) nên không cháy trắng mà vẫn sáng hơn ngày 1.
- **Giữ khi sửa tiếp:** nền không có viền mực, nhạt dần về màu trời, luôn kém nổi hơn nhân vật, HUD và chữ; không chữ, logo hay cờ
  trên biển hiệu; mỗi lớp vẽ một lần từ hạt giống cố định rồi chỉ trượt ngang (dải khép vòng) nên không nhấp nháy. Nhân vật
  không đổi. `test/habit-detail.test.mjs` kiểm các điều này.
- **Tốc độ (đo 23/12, một nhân CPU, 50 khung mỗi brief):** khung 2D 0,24 → 0,29 s (slow-breathing) và 0,27 → 0,32 s (stairs),
  thêm khoảng 4 s dựng lớp một lần mỗi tiến trình. Plate 3D tốn thêm khoảng 20–40% CPU khi dựng bằng CPU. Bù lại `habit.py`
  đặt numpy một luồng mỗi tiến trình: trên máy cloud bó 2 nhân, `grade()` từ 0,47 s còn 0,02 s một khung.
- Plate cũ trong `WORK/plates` được giữ lại (`--skip-existing`): đổi `habit.detail` thì xoá thư mục đó để không lẫn hai kiểu hình.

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
- QA: 15–25 giây, không chấm lời đọc/khoảng lặng (không có giọng), chấm `story` bằng `checkHabit` và `arc` (mạch truyện: vật lộn, twist 50–88%, phép thử lặp lại, cảnh bên trong đi sau cảnh walker; xem docs/retention-rules.md).

## Video 100 ngày 3D: nhân vật, camera và năm kỹ thuật (chủ repo 17/12)

Chủ repo: "dựng 3d và chuyển sang 100day", "nếu đổi góc quay thì có gây tò mò thêm không kiểu di cam", chọn "tất"
cho năm kỹ thuật dưới đây, rồi "lưu hết quy tắc vừa nói chuyện". Mặc định cho mọi video 100 ngày:

1. **Nhân vật 3D:** walker dựng bằng Blender theo đúng bản vẽ của chủ repo (băng đô đỏ, áo kem, quần xanh đậm,
   giày cam, tất trắng), tô kiểu hoạt hình có viền mực. Ngày 1 lom khom bước ngắn, ngày 100 đứng thẳng bước dài,
   cùng cỡ người. `habit.walker` `"3d"` (mặc định khi `days` ≥ 100), `"2d"` để dùng tờ vẽ. Cảnh x-ray vẫn dùng tờ vẽ.
2. **Camera chuyển động (`"cam"`):** mỗi shot một chuyển động rõ, êm, không rung ngẫu nhiên: `push`, `pull`,
   `pan-left`/`pan-right`, `tilt-up`/`tilt-down`, `dive` (lao vào ngực nhân vật, khung chuyển đỏ), `emerge`
   (từ trong ngực kéo ra), `still`; cận cảnh 3D dùng `orbit` (độ xoay) và `push`. Không quá 2 shot liền cùng
   một kiểu, ít nhất 4 kiểu trong một video, ít nhất một lần xoay quanh bộ phận (orbit ≥25°). Chữ đứng yên.
3. **Mở bằng kết quả rồi tua về:** shot 1 là trái tim ngày 100 đang sáng với câu hỏi ("11 MIN. / THIS HEART?"),
   shot 2 `"rewind": true` tua ngược về ngày 1. Người xem ở lại để biết chuyện gì xảy ra.
4. **Một cú máy liền xuyên vào cơ thể:** cảnh phố → `dive` vào ngực → tim → mạch máu → cơ chân → `emerge` ra
   thấy nhân vật đi, nối bằng `"through": true` (cuối shot bay xuyên vào shot sau) thay vì cắt cứng.
5. **Màu kể chuyện:** ngày 1 xám lạnh và hơi tối, đổi dần sang vàng ấm, sáng hơn ở ngày 100 theo số ngày của shot (tự động), nên khung đầu mở bằng kết quả cũng sáng.
6. **Âm thanh nhịp tim theo ngày:** tiếng tim khớp nhạc 140 BPM: ngày 1 nhanh và yếu (mỗi phách), ngày 100
   chậm và mạnh (mỗi 2 phách), to hơn ở cảnh tim. Nghe được thay đổi kể cả khi không đọc chữ.
7. **Kết nối vòng:** shot cuối là đúng cảnh và góc máy của shot 1 (tim ngày 100, orbit ngược chiều để khung cuối
   trùng khung đầu) với câu hỏi kéo bình luận viết riêng cho video (chỉ khuôn `rewind`; "WHICH ... / IS YOURS?" đã dùng quá nhiều, bị chặn); nhạc dừng gắt để lặp liền.
8. **Gợi ý nâng cấp:** mỗi lần gửi duyệt kèm 3–5 gợi ý chưa dùng (docs/retention-rules.md).

QA mục `look` kiểm tra tự động (`checkCamera` trong tools/retention-rules.mjs): kiểu camera hợp lệ, `dive`
ngay trước cận cảnh 3D đầu tiên sau đoạn tua, ≥4 kiểu, không 3 shot liền cùng kiểu (trừ khi có lịch ngày xen giữa),
ít nhất một orbit; shot cuối cùng cảnh và set với shot 1, chữ cuối có "?". Mở bằng kết quả chỉ hợp lệ khi shot 2
có `"rewind": true`.

### Cách chạy

```bash
WALKER_SHEETS=/mnt/project-files/opuscraft/puppet-sheets/steps-walker \
  bash make-habit.sh examples/comic-history/body-change-100-days.json out/body-change-100-days.mp4
```

- `make-habit.sh` tự dựng sprite nhân vật 3D bằng Blender (`tools/comic-history/walker3d.py`, 7 bộ: toàn thân
  tired/steady/strong + đứng, cận giày tired/steady/strong, 32 khung mỗi bước) vào `$WORK/walker3d`; đặt
  `WALKER3D=<thư mục>` để dùng lại bộ đã dựng (`--skip-existing` bỏ qua bộ đã có `meta.json`).
- Dáng chạy và leo (18/12): `walker3d.py` dựng thêm bộ `full-<mood>-run`, `feet-<mood>-run`, `full-<mood>-climb`,
  `feet-<mood>-climb` (chạy: hai chân rời đất, tay gập; leo: nâng gối, người đổ về bậc, mắt cá đi đúng bậc 15 x 9).
  `make-habit.sh` tự dựng các bộ này khi brief có shot `"gait": "run"` hoặc `"climb"`. Mẫu:
  `examples/comic-history/jogging-100-days.json`, `examples/comic-history/stairs-100-days.json`.
- `tools/comic-history/walker3dsprite.py` thay `walker()` của figure.py bằng sprite 3D: mood theo ngày,
  khung theo nhịp bước, cỡ người `SIZE` 0,82 so với tờ vẽ, cảnh cận giày dùng bộ `feet-*`.
- Trường shot mới: `"cam"`, `"zoom"`, `"fx"`/`"fy"` (điểm tâm khung), `"at"` (điểm lao vào / kéo ra, [x, y] theo
  tỉ lệ khung), `"rewind"`, `"through"`. Màu theo ngày và tiếng tim theo ngày là tự động (habit.py `grade()`,
  `music()`).
- Mẫu: `examples/comic-history/body-change-100-days.json` (27 shot, ~23,6 giây).

## Năm nâng cấp mặc định (chủ repo 18/12)

Chủ repo chọn cả 5 gợi ý sau bản 3D đầu tiên. Mặc định bật cho mọi brief `days` ≥ 100; tắt từng cái bằng
`"habit": {"upgrades": {"steps": false}}` (khoá: `steps`, `countdown`, `spark`, `sky`, `split`, và `breath`, `drop`, `ghost` ở dưới).

1. **Tiếng bước chân theo ngày** (`steps`, habit.py `music()`): mỗi phách khi nhân vật đi (street, feet, split):
   ngày 1 tiếng lê dép trễ nhịp một chút, ngày 100 tiếng gót giày giòn kèm tiếng dậm trầm đúng phách; cảnh cận giày to hơn.
2. **Đồng hồ 11:00 đếm ngược** (`countdown`, `draw_hud`): đồng hồ phải đếm từ 11:00 về 0:00 trong mỗi buổi đi,
   chữ "LEFT", về 0:00 thì chuyển vàng. Thói quen kéo dài cả đêm (`session` ≥ 3600, vd. ngủ đúng giờ) thì tắt
   `countdown`: HUD đếm số giờ đã ngủ (0:00 → 8:00, chữ "HOURS", đủ giờ thì vàng).
3. **Chia đôi màn hình ở đoạn kết** (`split`, quy tắc brief, QA `look`): một shot `"scene": "split"` trong 4 shot
   ngay trước shot cuối: ngày 1 và ngày 100 cạnh nhau, cùng một góc máy, bước cùng nhịp.
4. **Hạt sáng vàng vào ngực** (`spark`, `sparks()`): ở shot `"cam": "dive"` của ngày 100, hạt vàng bay từ bước chân
   lên điểm `at` (ngực) trước khi máy lao vào.
5. **Trời đổi theo tiến độ** (`sky`, figure.py `_sky_at`): bầu trời cảnh phố, cận giày và chia đôi theo số ngày, từ
   sáng sớm (ngày 1) qua giữa trưa đến hoàng hôn vàng (ngày 100), thay cho `"sky"` của brief; cảnh mưa giữ mưa.

## Ba nâng cấp con chính tự chọn (18/12)

Con gợi ý đề xuất, con chính chọn (không hỏi chủ repo vì không thêm độ dài, không cần ảnh mới). Bật mặc định
như năm cái trên; khoá tắt: `breath`, `drop`, `ghost`.

6. **Hơi thở theo ngày** (`breath`, `music()`): khi nhân vật trên màn hình, ngày 1 thở dốc ngắn mỗi phách, ngày 100
   một hơi dài nhẹ mỗi 4 phách.
7. **Ngắt nhạc một phách** (`drop`, `music()`): gần như im một phách ngay trước khi ngày 100 hiện ra lần cuối.
8. **Bóng mờ ngày 1** (`ghost`, figure.py `ghost()`): ở cảnh phố ngày 100 (trừ shot lao vào), bóng mờ dáng mệt của
   ngày 1 đi lùi sau một bước, để so sánh ngay trong một khung.

## Gợi ý nâng cấp: con gợi ý đề xuất, con chính tự quyết (chủ repo 18/12)

Chủ repo: "sau sẽ là 1 con gợi ý nâng cấp và con chính sẽ quyết định thay tôi đẩy config này lên git ko đẩy video lên".

- `node tools/suggest-upgrades.mjs <brief> --write <brief>.review.md` liệt kê 3–5 nâng cấp brief chưa dùng (được gì,
  đánh đổi gì) và đánh dấu "Chọn" cho mục không thêm độ dài, không cần ảnh mới, không thêm số liệu mới.
- Con chính (Claude đang làm video) tự quyết thay chủ repo: làm các mục "Chọn", lưu thành config mặc định (code, docs,
  brief mẫu), chạy test rồi tự push và merge. Mục cần ảnh mới vẫn phải gửi prompt cho chủ repo trước; mục thêm thời
  lượng hay số liệu chỉ làm khi vẫn trong giới hạn và có nguồn.
- **Không bao giờ đẩy video lên git** (mp4, khung hình, plate): `.gitignore` chặn `*.mp4`. Video để ở thư mục project.
- Báo chủ repo một dòng: đã chọn gì, vì sao, PR số mấy.
