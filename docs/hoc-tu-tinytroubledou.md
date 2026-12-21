# Học khuôn kể từ @tinytroubledou — áp vào "Ở thị trấn này…"

Tài liệu này chiết xuất **cơ chế làm video nổ view** từ bản phân tích video "chửi thề → có chó đi theo"
(ngày đo 21/12/2026), rồi dịch sang đúng thể thức `town` của xưởng. Nguồn gốc:
`/Users/tuanpa/Downloads/tinytroubledou-cho-chui-the-phan-tich.md`.

> Lưu ý về nguồn: bản phân tích nói rõ **chưa có transcript máy hoàn chỉnh**; cốt truyện dựng lại từ
> caption cháy trên hình và chữ trong thế giới. Vì thế ở đây chỉ tin dùng các con số và cấu trúc nhìn
> thấy được, không coi chi tiết thoại nhỏ là chính xác.

**Nguyên tắc đọc tài liệu này:** học *cách* kể, không chép *nội dung*. Không dùng chó, mốc 500,
trang trại, tên Si/Ngân, biển "LUẬT CỦA SI", cũng không dùng cụm của kênh khác nằm trong
`shotcraft/town-bible.json` → `avoid`. Mỗi tập của xưởng phải có luật mới, riêng, an toàn cho trẻ.

---

## 1. Con số đáng nhớ

| Chỉ số | Video mẫu | Ý nghĩa khi học theo |
|---|---|---|
| Thời lượng | 156,8 s, dọc 576×1024 | Dài hơn Shorts thường; xưởng dùng **30 s** (`town.duration [25,40]`) hoặc **60–100 s** (mặc định). Đừng nhồi mốc 500 vào 30 s. |
| View | 6.800.000 | Gấp ~4,25 lần video cao thứ hai cùng kênh trong mẫu (1,6 triệu). |
| Like | 490.600 = **7,2% view** | Tỷ lệ like cao; luật phải khiến người xem gật đầu "đúng là mình từng làm thế". |
| Bình luận | 6.495 (~0,1% view) | Thấp so với like/share: khán giả không tranh luận, họ **gửi video cho ai đó**. |
| Đăng lại | 168.500 = **2,5% view** | Tín hiệu thiết kế quan trọng nhất: làm nội dung "giống ai đó bạn biết". |

Kết luận: **thiết kế cho cú đăng lại**, không chỉ cho cú like. Câu hỏi cuối (`town.comment`) nên là
câu hỏi gắn với một người cụ thể, kiểu "Bạn muốn ai ngồi cạnh mình nhất?" thay vì câu hỏi chung chung.

---

## 2. Sáu cơ chế thực sự đáng học

### 2.1. Luật phải là hành vi đời thường, không phải điều trừu tượng

Video mẫu không chọn "cấm làm điều xấu" mà chọn **chửi thề** — cái gì đó ai cũng từng làm lúc đau,
lúc xem bóng đá, lúc họp phụ huynh. Người xem tự soi mình trước khi nhân vật lên màn hình.

Áp vào xưởng: chọn hành vi **nhỏ, quen, vô hại** (vấp ngã, chào, làm rơi, nói dối, quên, cười…), rồi
đặt luật bằng câu **dưới 10 từ**. Không dùng từ nằm trong `UNSAFE` của `tools/town/episode.mjs`
(chết, máu, giết, tự tử, súng, dao găm…). Vì thế **không thể** chép nguyên cơ chế "chửi thề" kèm
câu thoại "đau chết mẹ" của video mẫu: bộ kiểm sẽ từ chối.

Repo đã dùng 30 luật (xem `examples/town/*.json`). Ví dụ đã có: `Không ai được chạy`,
`Không ai được ngồi xuống`, `Không ai được khóc một mình`, `Cấm nuôi gà trống`,
`Mỗi sáng, cả thị trấn đếm đúng đến mười`, `Ai mới đến thị trấn đều phải được tặng quà`.
Muốn kiểm tra luật mới chưa trùng:

```bash
node -e 'const fs=require("fs"),p="examples/town";for(const f of fs.readdirSync(p).filter(x=>x.endsWith(".json"))){const b=JSON.parse(fs.readFileSync(p+"/"+f));console.log(b.name+"\t"+(b.town?.rule||""))}' | sort
```

### 2.2. Hậu quả phải nhìn thấy, đếm được, và là vật thể/sinh vật

Video mẫu: mỗi câu chửi = một con chó thật đi theo. Đàn chó dài kín phố — hậu quả không phải con số
trên giấy mà là **thứ có mặt trong khung hình**.

Áp vào xưởng: dùng `town.things` với `kind` có sẵn (`balloon`, `flowerpot`, `bell`, `letter`, `bucket`,
`crate`, `basket`, `ball`, `bottle`, `lantern`, `dog`, `cat`, `chicken`…) rồi cho chúng xuất hiện
qua `props.show`, `props.anim` (`sway`, `pop`, `bob`, `shake`), `props.move`, `props.hold`.
Đếm thì dùng bảng tin:

```json
"board": {
  "head": "HÔM NAY",
  "count": "0 QUẢ",
  "reveal": "BÁC LÂM ĐÃ …",
  "tick": ["0 QUẢ", "1 QUẢ"],
  "spin": { "from": 0, "to": 12, "suffix": " QUẢ" }
}
```

- Tập **30 s**: dùng `props.calendar_tick` ở 2 shot (đổi giữa `tick[0]` và `tick[1]`) — đủ để khán giả
  thấy số nhảy, không cần 500.
- Tập **60–100 s**: dùng `props.calendar_spin` để chạy `from → to`. Bộ kiểm bắt buộc phải có
  `town.board.spin` nếu dùng `calendar_spin`.
- Biển dưới loa (`town.sign`) và `town.frame` phải nói cùng một luật, để tắt tiếng vẫn hiểu.

### 2.3. Mốc số là HUD giữ chân, không phải chi tiết trang trí

Video mẫu có đồng hồ 306 → 499 → 500. Khán giả xem không phải để chờ kết thúc mà để chờ **chạm mốc**.

Áp vào xưởng: mốc nên xuất hiện ít nhất 3 lần trong tập — gieo (câu 5), nhắc (câu 8–10), trả
(cú lật câu 9–10). Đây chính là cơ chế `town.seeds`: `plant` ở nửa đầu, `pay` sau khi nhịp `lat` bắt đầu.
Ví dụ tập "Khóc một mình": bảng tin gieo câu 5, trả câu 10; biển KHĂN ĐÔI gieo 6, trả 10;
"bác chưa từng khóc" gieo 8, trả 9.

### 2.4. Leo thang bằng người thân và đời thường, không bằng quái vật

Video mẫu đẩy luật đi qua ông xem bóng đá, họp phụ huynh, chị gái, xe buýt — mỗi lần là một người
quen, một tình huống có thật. Xưởng đã có sẵn dàn như vậy: **Bi** (người kể, balo cam), **Na** (áo mưa
vàng), **bác Lâm** (tổ trưởng, loa cầm tay), **cô Tư** (nón lá, tạp hoá), cộng `extras` và `crowd`.

Mỗi tập cần **≥5 cách lách luật** (`town.gags`) và 3–4 người/đám đông phá luật trước khi nhân vật
chính phá. Nhớ `see` của từng shot phải mô tả được khung hình để người duyệt hình nhìn ra luật.

### 2.5. Twist quyền lực: người viết luật tự dính luật

Video mẫu: chính chủ tịch ký luật — rồi tự chửi và nhận chó của mình, khóc ôm chó. Luật không còn là
thứ áp lên "người khác" nữa.

Áp vào xưởng: dùng nhịp `cai-gia` để nạn nhân chứng minh cái giá, rồi nhịp `lat` để lộ lý do thật.
Trong "Khóc một mình", bác Lâm là tổ trưởng xin cả phố đặt luật — và cuối cùng chính bác là người
ngồi xuống khóc cùng Bi. Đây là mô hình nên học lại, nhưng đổi luật và chi tiết cho mới.

### 2.6. Kết ấm, loop mềm

Video mẫu kết bằng cảm giác được giải thoát và biết ơn, không phải giật mình. Xưởng bắt buộc câu cuối
phải **lặp một từ của câu đầu** để loop (bộ kiểm chặn nếu thiếu). Cách làm mềm: giữ nguyên cụm mở đầu
"Ở thị trấn này…" nhưng đổi vế sau thành lời mời — "Ở thị trấn này, muốn khóc thì gọi tôi nhé."

---

## 3. Công thức rút gọn cho xưởng

> "Ở thị trấn này, mỗi khi **[hành vi đời thường an toàn]** là **[vật thể đếm được có sẵn trong town.things]**
> xuất hiện và theo bạn. Đủ **[mốc nhỏ, 3–12 trong 30 s]** thì **[hậu quả lớn]**.
> Người xin luật là **[bác Lâm / cô Tư / Na]** — và cuối cùng chính người đó dính luật."

Ánh xạ sang 7 nhịp (tỷ lệ là **chỗ nhịp bắt đầu**, lấy từ `BEAT_WINDOWS`):

| Nhịp | `beat` | Bắt đầu | Việc cần làm |
|---|---|---|---|
| Luật + tour lách | `luat` | 0% | Hook ≤5 từ, biển luật trong khung, demo luật trong 3 s |
| Cái giá (lời đồn) | `canh-bao` | 8–26% | Cho người lạ/phụ thấy hậu quả trước |
| Đến nơi, lỡ phá luật | `den` | 14–34% | Bi phá luật, có `sfx` (thud/whoosh) |
| Gieo manh mối | `manh-moi` | 28–50% | Bảng tin + đồ vật mang chữ + mốc số |
| Nạn nhân chứng minh | `cai-gia` | 38–60% | Nhân vật thân thiết dính luật trước |
| Lật lý do thật | `lat` | 55–80% | Trả 3 `seeds`, số nhảy, bác Lâm kể chuyện cũ |
| Chốt + loop | `chot` | 72–92% | Dùng chính điều bị cấm để giải; câu cuối lặp từ câu đầu |

---

## 4. Không được học theo (đỏ)

- Chép **chửi thề**, mốc **500**, **trang trại chó**, tên **Si/Ngân**, biển **"LUẬT CỦA SI"** — đây là
  nhận diện của video mẫu, không phải khuôn chung.
- Dùng từ nằm trong `UNSAFE` hay cụm `avoid.phrases` (`In This Town`, `Except me`, `Except ME`).
- Dùng lại luật đã có trong 30 tập (chạy lệnh ở mục 2.1).
- Nhồi quá nhiều mốc số vào bản 30 s: 306 → 499 → 500 là nhịp của video 157 s; bản 30 s chỉ cần
  0 → 1 → vài, hoặc 0 → mốc nhỏ ở cú lật.
- Quên `see`: shot không có mô tả khung hình thì bị bộ kiểm từ chối.

---

## 5. Checklist trước khi viết brief mới

1. `town.rule` ≤10 từ, chưa từng dùng, không dính `UNSAFE`/`avoid`.
2. `town.frame` + `see` của shot đầu cho thấy luật **ngay trong khung**.
3. `town.gags` ≥5; `town.seeds` ≥3, gieo trước 55%, trả sau nhịp `lat`.
4. `hook` ≤5 từ; câu đầu mở "Ở thị trấn này"; câu cuối ≤12 từ và lặp một từ của câu đầu.
5. Có `town.sign` hoặc `town.board` (có `spin` nếu dùng `calendar_spin`).
6. 7 nhịp đúng cửa sổ (bản 30 s tham khảo 13 câu); shot ≤3,2 s (cứng 4,6 s); không shot nào <0,7 s.
7. Chạy: `node tools/town/episode.mjs examples/town/<tên>.json` — phải in dòng `✓`.
8. Xem preview (`bash make-blocky.sh <brief>`), soi `sheet.jpg`, rồi mới duyệt dựng đủ.

---

## 6. Gợi ý luật mới theo cơ chế trên (chưa kiểm trùng khi đọc đến đây)

Ba hướng thử nghiệm, đều đổi **hành vi** và **vật thể đếm được** so với video mẫu:

1. `Mỗi lần nói dối là thêm một quả bóng bay.` — đếm bằng `balloon`; twist: cô Tư bán bóng xin lỗi.
2. `Ai làm rơi đồ thì thêm một cái xô.` — đếm bằng `bucket`; twist: bác Lâm lau sàn cho cả phố.
3. `Mỗi lần chào ai là thêm một chiếc chuông.` — đếm bằng `bell`; twist: chuông reo khi ai đó nhớ chào người lạ.

Ba luật này **chưa chắc còn mới** khi bạn đọc tài liệu này (repo có thể đã thêm tập khác). Luôn chạy
lệnh ở mục 2.1 trước khi dùng, và tự viết lại `reveal` + `resolve` cho riêng từng luật.
