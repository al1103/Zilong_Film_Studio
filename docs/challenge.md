# Thể loại `challenge`: thử thách N ngày

Chủ repo, 17/12: "học thêm 1 nghách làm video chủ đề 100 ngày", kèm bản phân tích kênh 100 ngày
(lưu ở `/mnt/project-files/opuscraft/references/ironpep1-100-ngay-phan-tich.md`, không đưa vào repo).
Brief phải ghi `"genre": "challenge"`.

## Vì sao định dạng này giữ người xem

Trong bản phân tích, video có tiêu đề kiểu thử thách ("[việc nhỏ] mỗi ngày trong N ngày") có trung vị
view cao gấp khoảng 5 lần video cùng kênh không có con số thử thách. Người xem ở lại vì:

1. **Lời hứa nhỏ, đo được** ở câu đầu: một việc ai cũng làm được hôm nay, và số ngày.
2. **Bộ đếm luôn trên màn hình** (DAY x/N và tổng đang cộng dồn): mắt luôn có một con số đang chạy.
3. **Mốc ngày** (14/21/30 hoặc 30/60/100) như cột mốc trò chơi: cùng một cảnh, trạng thái mới.
4. **Tổng lớn cuối cùng** (một triệu bước, 1.500 lần) là phần thưởng của việc xem hết.
5. **Một phép thử nhỏ lặp lại** ở các mốc: người xem chờ xem ngày cuối có làm được không.

## Quy tắc (shotcraft/retention-rules.json, `genres.challenge`)

| Trường | Ý nghĩa |
|---|---|
| `challenge.daily` | Việc nhỏ mỗi ngày, có số ("10,000 steps"). Hook phải nói nó trong 2 câu đầu hoặc trên thẻ hook. |
| `challenge.days` | Số ngày (30, 100). Hook phải nêu số này. |
| `challenge.per`, `challenge.unit` | Lượng mỗi ngày và đơn vị, để HUD cộng dồn (10000, "steps"). Không bắt buộc. |
| `day` (mỗi beat) | Ngày beat đó đạt tới; chỉ tăng, không lùi. |
| `milestone` (mỗi beat) | 2–4 mốc, tăng dần, mốc cuối là ngày cuối. Có event thì mỗi mốc phải có `calendar`. |
| `total` (một beat) | Tổng cộng dồn ("1,000,000 steps"), kèm so sánh đời thường. |
| `tone` (mỗi beat) | `pain` (khó ở đâu), `mechanism` (vì sao có tác dụng, hoặc có thật không), `reward` (phần thưởng). Phụ đề beat đó đổi màu: đỏ, xanh lơ, vàng; không ghi là trắng. |

Thêm: 4–7 beat giữa hook và kết, 30–60 giây, twist kiểm tra lời hứa bằng bằng chứng thật (con số từ đâu
ra, lợi ích có thật không, dừng tăng ở đâu). Kết bằng kết quả của phép thử hoặc bằng
tổng tính ra đời thường, không kiểu "same X, new Y". `checkChallenge` trong `tools/retention-rules.mjs` kiểm các điều này.

## Hình (look kinetic, `tools/comic-history/kinetic.py`)

- **HUD** góc trên bên trái, tự bật khi brief có `challenge`: DAY x/N và tổng đang cộng (`per` x ngày).
  Số đếm lên tới `day` của mỗi beat (theo lịch nếu beat có `calendar`), nảy lên ở mỗi mốc và giữ ở ngày cuối
  (không quay về DAY 1, chủ repo 23/12: "Bỏ đoạn kết lặp"). Nằm ngoài 20% đáy và thanh nút bên phải.
- **`calendar`**: lưới N ô, gạch X đỏ lần lượt tới `day`; ô mốc viền vàng. Mỗi dấu X có một tiếng bút.
  `{"do": "calendar", "day": 30, "at": 0.2, "until": 3.2}`
- **`curve`**: biểu đồ đường mọc dần từng điểm, cho beat bằng chứng. `points` là `[x, y, "nhãn"]`,
  `xRange`, `yRange`, `ticks`, `xLabel`, `yLabel`; `bands` tô vùng (`from`, `to`, `text`, `at`). Beat sau
  muốn giữ biểu đồ thì lặp lại event với `"settled": true, "delay": 0, "grow": 0.01`.
- **`prop: "pedometer"`**: điện thoại hiện máy đếm bước, `count: {from, to, at, until, goal, unit}`.

## Cảnh động có nhân vật (`kinetic.shots`, `tools/comic-history/figure.py`)

Chủ repo 17/12: "dạng card này không sinh động không thu hút". Kênh mẫu giữ người xem bằng một nhân vật
làm đúng động tác thử thách, lớp nhìn xuyên cơ thể, và hình đổi mỗi ~0,4 s; bản card chỉ có chữ, lịch và
biểu đồ trên nền phẳng, đổi hình ~2–3 s. Nên thể loại `challenge` dùng cảnh động:

- Mỗi beat có `"kinetic": {"shots": [{"scene": "street", "at": 0}, {"scene": "feet", "at": 1.0}, ...]}`.
  Mỗi shot kéo tới shot sau (hoặc hết beat), máy quay đẩy vào chậm (`zoom`, mặc định 1.06, tâm `fx`/`fy`),
  mỗi lần cắt trong beat có cú dập + chớp trắng. Giữa hai beat có cảnh: chớp trắng thay cho lau màu.
- Nhân vật "walker" vẽ bằng code (thân kem, băng đô, giày cam, mặt cười), không cần ảnh. Tâm trạng
  `mood`: `tired` (cúi, mồ hôi), `steady`, `strong` (thẳng, sáng vàng).
- Cảnh: `street` (phố, `sky` night/dusk/day hoặc `["dusk","night"]` chuyển dần, `rain`, `dim` làm tối
  dưới lịch, `walk: false` đứng yên), `feet` (cận bàn chân, bụi), `xray` (nhìn xuyên: xương, tim đập, cơ
  đùi/bắp chân, nhãn `labels`), `route` (đường dài với `flags` cờ marathon trong `until` giây), `retro`
  (phim cũ nâu, `dial: true` hiện máy đếm 1965 từ `dialAt`), `split` (ngày 1 mệt dưới mưa | ngày cuối
  khoẻ), `flat` (nền màu cũ, cho biểu đồ).
- `count: {from, to, at, until}` trên shot: ô đếm bước sống cạnh nhân vật.
- Trên `curve`: `"walker": true` cho nhân vật đi theo đầu đường đang mọc; `"walkers": [{"to": 7000,
  "at": 0.4, "hair": "grey"}, ...]` cho từng người đi tới vùng của mình rồi dừng.
- **Nhân vật tự vẽ:** tờ `walker.png` (nhìn nghiêng, chân 3 mảnh) và `walker_xray.png`, prompt ở
  `steps-100-days-walk/prompts-nhan-vat.md`. `python3 tools/comic-history/sheetwalker.py cut <tờ.png> <thư mục>`
  tách mảnh, tìm khớp, ghi `rig.json` và `debug.png`; `SheetWalker(parts, xray_parts).use()` thay walker vẽ
  bằng code ở mọi cảnh, cùng dáng đi. Tờ X-quang vẽ ngực nhìn thẳng thì code ép hẹp lại cho giống nhìn nghiêng.
  Cách ghép khớp (để không lệch): gối, khuỷu, cổ chân nối ở hàng mà hai mảnh đủ bề ngang ngay trong vết cắt
  chéo; mảnh trên vẽ đè mảnh dưới. Cổ thân áo bị bỏ, đầu nằm dưới thân để cổ áo phủ lên cổ, góc sau của cổ nối
  vào mép sau cổ áo. Hai chân vẽ trước thân để vạt áo phủ cạp quần. Vai lấy theo mảng tròn xám trên tờ (sau đó
  tô lại màu áo). Mép xanh lá sót lại được gọt 2 px. Kiểm tra bằng ảnh đứng phóng to từng khớp và vài khung đi bộ.
  Xương X-quang không có dáng riêng: mỗi mảnh xương được vẽ lại lên đúng mảnh người tương ứng (chi theo
  khoảng khớp–khớp và bề ngang, thân theo hông–vai, bàn chân theo đế, sọ theo góc sau cổ và đầu mũi), rồi cắt
  gọn trong đường viền người. Nên cảnh X-quang và dải quét luôn trùng người ở mọi khung. Bàn chân xương nằm dưới
  ống chân, tay sau vẽ đè lên chân, vết cắt thân/đùi/ống chân/cánh tay được làm mềm; dải quét có mép mờ và vệt
  sáng. Kiểm tra bằng ảnh chồng người và xương 50% ở vài khung đi bộ.
  Dựng cả video với tờ vẽ: `WALKER_SHEETS=<thư mục có walker.png và walker_xray.png> bash make-comic.sh <brief>`
  (kinetic.py tự tách mảnh nếu chưa có `rig.json`). Ví dụ: `steps-100-days-sheet.json`, `walk-after-meals-100-days.json`.
- Card đặt `"slot": "top"` để không che nhân vật; hook card tự lên 0.26H khi beat đầu có cảnh.


## Không chép

Chỉ học định dạng và thủ pháp (nhân vật làm động tác, lớp nhìn xuyên, cắt nhanh). Nhân vật, cảnh và hình
nhìn xuyên là của mình (walker trong `figure.py`): không vẽ lại người que trắng, phòng tối hay hình giải phẫu
của kênh mẫu; không dùng nhạc hardtekk hay tiêu đề của họ. Không hứa thay đổi cơ thể hay chữa bệnh; nói kết
quả sức khoẻ là "liên quan" và ghi nghiên cứu ở mô tả; không ghi số ngày mà video không cho thấy; không sản
xuất hàng loạt video thử thách gần giống nhau (nguy cơ bị coi là nội dung tái sử dụng, xem
[view-jail.md](view-jail.md)).

## Ví dụ

`examples/comic-history/steps-100-days.json` ("10,000 Steps a Day for 100 Days"): máy đếm bước ở giây 0,
100 phút đi bộ mỗi ngày (pain), lịch ngày 30, lịch ngày 100 và một triệu bước ≈ 800 km (reward), twist
"10.000 là tên một máy đếm bước Nhật năm 1965", biểu đồ Lancet 2022 phẳng lại ở 6–8 nghìn (60+) và 8–10
nghìn (dưới 60). Câu kết của bản này có trước luật 23/12, đừng học theo. Nguồn ở `steps-100-days.facts.md`.

`examples/comic-history/steps-100-days-walk.json`: cùng lời, bản cảnh động có walker (phố đêm + ô đếm,
bàn chân, nhìn xuyên, mưa, đường marathon 19 cờ, phim 1965 + máy đếm, người đi trên biểu đồ, ngày 1 | ngày
100). Đây là mẫu cho video thử thách mới; bản card giữ lại để so sánh, chỉ đăng một trong hai trên một kênh.

Tạo brief mới: `node tools/title-to-brief.mjs "<tiêu đề>" --genre challenge`.
