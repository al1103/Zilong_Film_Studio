# Thể loại `challenge`: thử thách N ngày

Chủ repo, 17/12: "học thêm 1 nghách làm video chủ đề 100 ngày", kèm bản phân tích kênh 100 ngày
(lưu ở `/mnt/project-files/opuscraft/references/ironpep1-100-ngay-phan-tich.md`, không đưa vào repo).
Đây là **tùy chọn**: brief phải ghi `"genre": "challenge"`. Thể loại khác và mặc định không đổi.

## Vì sao định dạng này giữ người xem

Trong bản phân tích, video có tiêu đề kiểu thử thách ("[việc nhỏ] mỗi ngày trong N ngày") có trung vị
view cao gấp khoảng 5 lần video cùng kênh không có con số thử thách. Người xem ở lại vì:

1. **Lời hứa nhỏ, đo được** ở câu đầu: một việc ai cũng làm được hôm nay, và số ngày.
2. **Bộ đếm luôn trên màn hình** (DAY x/N và tổng đang cộng dồn): mắt luôn có một con số đang chạy.
3. **Mốc ngày** (14/21/30 hoặc 30/60/100) như cột mốc trò chơi: cùng một cảnh, trạng thái mới.
4. **Tổng lớn cuối cùng** (một triệu bước, 1.500 lần) là phần thưởng của việc xem hết.
5. **Kết quay vòng** về ngày 1, nên video tự lặp.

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
ra, lợi ích có thật không, dừng tăng ở đâu). Kết kiểu "same X, new Y" hoặc chốt bằng tổng, câu cuối lặp từ
khoá của hook. `checkChallenge` trong `tools/retention-rules.mjs` kiểm các điều này.

## Hình (look kinetic, `tools/comic-history/kinetic.py`)

- **HUD** góc trên bên trái, tự bật khi brief có `challenge`: DAY x/N và tổng đang cộng (`per` x ngày).
  Số đếm lên tới `day` của mỗi beat (theo lịch nếu beat có `calendar`), nảy lên ở mỗi mốc, và quay về
  DAY 1 khi kéo lùi cuối video. Nằm ngoài 20% đáy và thanh nút bên phải.
- **`calendar`**: lưới N ô, gạch X đỏ lần lượt tới `day`; ô mốc viền vàng. Mỗi dấu X có một tiếng bút.
  `{"do": "calendar", "day": 30, "at": 0.2, "until": 3.2}`
- **`curve`**: biểu đồ đường mọc dần từng điểm, cho beat bằng chứng. `points` là `[x, y, "nhãn"]`,
  `xRange`, `yRange`, `ticks`, `xLabel`, `yLabel`; `bands` tô vùng (`from`, `to`, `text`, `at`). Beat sau
  muốn giữ biểu đồ thì lặp lại event với `"settled": true, "delay": 0, "grow": 0.01`.
- **`prop: "pedometer"`**: điện thoại hiện máy đếm bước, `count: {from, to, at, until, goal, unit}`.

## Không chép

Chỉ học định dạng. Không dùng nhân vật que, hình giải phẫu X-quang, nhạc hardtekk hay tiêu đề của kênh
mẫu; không hứa thay đổi cơ thể hay chữa bệnh; nói kết quả sức khoẻ là "liên quan" và ghi nghiên cứu ở mô
tả; không ghi số ngày mà video không cho thấy; không sản xuất hàng loạt video thử thách gần giống nhau
(nguy cơ bị coi là nội dung tái sử dụng, xem [view-jail.md](view-jail.md)).

## Ví dụ

`examples/comic-history/steps-100-days.json` ("10,000 Steps a Day for 100 Days"): máy đếm bước ở giây 0,
100 phút đi bộ mỗi ngày (pain), lịch ngày 30, lịch ngày 100 và một triệu bước ≈ 800 km (reward), twist
"10.000 là tên một máy đếm bước Nhật năm 1965", biểu đồ Lancet 2022 phẳng lại ở 6–8 nghìn (60+) và 8–10
nghìn (dưới 60), kết "Same ten thousand steps, new reason". Nguồn ở `steps-100-days.facts.md`.

Tạo brief mới: `node tools/title-to-brief.mjs "<tiêu đề>" --genre challenge`.
