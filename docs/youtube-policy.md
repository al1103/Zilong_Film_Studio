# Chính sách YouTube cho các kênh opuscraft

Chủ repo 18/12: "đọc chính sách của youtube để sau không bị dính". File này tóm các luật YouTube áp vào
đúng loại video repo làm (Short 100 ngày 3D, Short lịch sử/địa lý bản đồ, phim dài), chỉ ra chỗ dễ bị dính
và cách repo tự kiểm. Kiểm bằng `node tools/policy-check.mjs <video.mp4>` (`make-habit.sh` và
`make-comic.sh` tự chạy, ghi `<tên>.policy.md`, dừng khi có FAIL).

Đọc ngày 18/12/2026 trên chính trang trợ giúp YouTube (bản lưu ngày 16–17/12/2026). Luật đổi thường xuyên:
đọc lại các trang dưới đây mỗi quý hoặc khi YouTube gửi email đổi chính sách.

| Trang | Ngày trên trang |
| --- | --- |
| [Chính sách kiếm tiền của kênh (YPP)](https://support.google.com/youtube/answer/1311392) | cập nhật 15/7/2025 |
| [Công bố nội dung GenAI / bị thay đổi](https://support.google.com/youtube/answer/14328491) | không ghi |
| [Chính sách spam](https://support.google.com/youtube/answer/2801973) | không ghi |
| [Thông tin sai lệch y tế](https://support.google.com/youtube/answer/13813322) | không ghi |
| [Nội dung bạo lực, phản cảm](https://support.google.com/youtube/answer/2802008) | không ghi |
| [Chính sách thumbnail](https://support.google.com/youtube/answer/9229980) | không ghi |
| [Nội dung thân thiện với nhà quảng cáo](https://support.google.com/youtube/answer/6162278) | không ghi |
| [Kiếm tiền từ Shorts](https://support.google.com/youtube/answer/12504220) | mốc 1/2/2027 |
| [Audio Library](https://support.google.com/youtube/answer/3376882) | không ghi |

## 1. Nội dung "không chân thực" và sản xuất hàng loạt (rủi ro lớn nhất)

**Luật (YPP, đổi tên từ "repetitious content" ngày 15/7/2025):** không kiếm tiền với nội dung "trông như làm
bằng khuôn" hoặc lặp lại khi xem vài video liền nhau trên một kênh. Cấm cụ thể: video giống nhau ít biến đổi,
**nhân vật lặp lại cùng tình huống với cùng kết cục**, cốt truyện theo khuôn, và nội dung AI dùng khuôn chung
cho thấy sản xuất hàng loạt mà không có góc nhìn riêng của người làm. Được phép: dùng lại intro/outro, làm
series nếu **mỗi video có cốt truyện, trọng tâm hoặc ý riêng**. Công cụ tự động/AI được dùng nếu video cuối có
"tầm nhìn sáng tạo và giá trị".

**Luật spam (Community Guidelines, có thể bị gậy):** "Dùng công cụ tự động hoặc AI để tuôn ra số lượng lớn nội
dung giống nhau, thay đổi rất ít". Ví dụ YouTube tự nêu: **kênh dùng đúng một bản nhạc nền và hình AI lặp lại
trên nhiều video, mỗi video đọc một kịch bản AI.**

**Chỗ pipeline dễ dính:**
- Routine từng làm 4 video/ngày, render không duyệt, cùng khuôn "100 Days of X" (23/12: còn 1 video/ngày).
- Nhạc habit trước đây là **một bản 140 BPM giống hệt nhau** ở mọi video 100 ngày (đúng ví dụ của luật spam).
  Đã sửa: `habit.py` chọn giọng, vòng hợp âm, kiểu hi-hat và tiếng stab theo tên brief (`habit.music`).
- Mạch truyện 100 ngày giống nhau: walker vật lộn, suýt bỏ ngày ~40, ngày 100 khoẻ ("cùng tình huống, cùng kết cục").
- Nhạc lịch sử chỉ có 3 bản (`march`, `mystery`, `pulse`).

**Cách làm:**
- Mỗi video một ý riêng: khác thói quen chưa đủ, phải khác góc kể, khác cảnh mở, khác twist, khác câu chốt.
  `.facts.md` giữ dòng "Khác ở đâu" (docs/view-jail.md).
- Mạch 100 ngày: lúc khó là của riêng thói quen đó, không "suýt bỏ ngày 40" chung chung; thay chỗ khó (trời mưa, chấn thương nhẹ,
  bận việc, ngày nghỉ), thay kết (bất ngờ ở chỗ khác ngoài tim).
- Xen kẽ `comic.music` giữa các video lịch sử; không để ba video liền nhau cùng một bản.
- Giọng là của chủ repo (thu theo `.srt`): đây là "góc nhìn riêng" mà YPP cần. **Không đăng bản giọng máy**
  (file `.mp4` không có đuôi `-no-voice` của `make-comic.sh`).
- Nhịp dựng: 1 video/ngày (chủ repo 23/12), xen kẽ lịch sử và 100 ngày. Nên chia theo kênh (100 ngày một kênh,
  lịch sử một kênh) và ưu tiên chất lượng hơn số lượng.

### Đọc lại 23/12 và cổng chặn "làm bằng khuôn"

Chủ repo 23/12: "sao dể không bị ai slop , low effort , low trust score", "cải thiện để khong bị dính". YouTube không công bố
"điểm tin cậy" nào; thứ có thật là các chính sách ở trang này. Trang YPP hiện gom hai nhóm không được kiếm tiền liên quan:
**nội dung chung chung/lặp lại** (khuôn, nhân vật cùng tình huống cùng kết cục, slideshow ít lời kể) và **nội dung gây khó chịu,
không mạch truyện**. Được phép: intro/outro giống nhau nếu phần thân khác hẳn.

Đối chiếu video đã làm: các bản 100 ngày đi bộ, chạy, cầu thang 18/12 giống nhau 89–96% về thứ tự cảnh và 10–12/27 câu chữ
trùng nguyên văn; `variety-check` cũ không bắt được vì so cả cơ quan và góc máy. Từ 23/12, trước khi dựng:

- `tools/sameness.mjs` (trong `brief-gate.mjs`): trượt khi quá 15% số câu trùng một video đã có, khi một câu đã nằm trong
  3 video, hoặc một cụm 5 từ đã nằm trong 3 video. Câu chào cố định của loạt khai ở `retention-rules.json` "sameness".
- `variety-check.mjs`: trượt khi thứ tự cảnh (bỏ qua cơ quan, góc máy) giống từ 75% một trong 4 video 100 ngày gần nhất.
- `brief-gate.mjs`: video về sự kiện thật hoặc sức khoẻ phải có "Sources:" trong mô tả.
- Số đếm chạy trên hình tới đích trong dưới 1 giây (trước đó hiện số sai như "$3.0 million" khá lâu).

### Thêm 24/12: chống lặp giữa các video

Chủ repo 24/12: "viết config sau không bị lặp và không bị đánh giá là nội dung ai". Mức ở `opuscraft.config.json`
"originality", chạy trong `brief-gate.mjs` trước khi dựng:

| Mục | Trượt khi |
| --- | --- |
| kho so sánh | nay gồm cả `examples/drawn-stories` và `examples/collage` (trước 24/12 chép lại đổi tên vẫn qua) |
| `opener` | từ đầu câu mở đã mở từ 3 video và từ 10% số video (24/12: "This") |
| `layout` | phim vẽ: thứ tự nơi chốn từng nhịp giống một video đã có từ 80% |
| `stockPhrases` | có câu video nào cũng nói được ("you won't believe", "bạn có biết"...) |
| `ownerTake` | `remind`: `giao-check` nhắc thêm ý kiến của chủ kênh; `require`: thiếu `publish.take` thì không dựng |

**Làm nhiều video** (chủ repo 24/12: "config để sau này tạo video nhiều không bị"):

- `giao-check` đạt thì brief tự vào `channel-log/`; video sau so với cả sổ này, không chỉ `examples/`. Commit sổ cùng
  nguồn (bước 12). Bỏ một video thì xoá file của nó trong sổ.
- `rotate`: không dùng lại `shape` của 2 video giao gần nhất, không dùng lại bối cảnh vẽ của video ngay trước.
- `pace`: `giao-check` in ngày đăng sớm nhất (mặc định 1 video/ngày, theo chủ repo 23/12). Đây là mức thận trọng của
  repo, YouTube không công bố con số. Dựng bao nhiêu cũng được, đăng thì giãn ra.
- Chỗ cổng chưa giải được: phim vẽ chỉ có 8 cảnh nền, làm nhiều sẽ nhìn giống nhau. Lịch sử nên để cắt giấy (mặc định,
  mỗi nhịp một ảnh riêng).

Các cổng này làm video khác nhau thật hơn. Chúng **không che việc dùng AI**: câu trả lời AI use vẫn khai đúng (mục 2),
và không ai hứa được YouTube sẽ chấm đạt.

Cổng không thay được phần chỉ chủ repo làm: thu giọng của mình, thêm ý kiến hoặc trải nghiệm riêng, và không đăng hai video
trông như một.

## 2. Công bố AI (altered or synthetic content)

**Luật:** phải chọn "Có" ở mục **AI use** khi tải lên nếu nội dung **trông thật** và: làm người thật nói/làm
điều họ không làm, sửa cảnh quay sự kiện hay địa điểm thật, tạo cảnh thật như thật mà không xảy ra, hoặc
**nhạc do AI tạo là trọng tâm video**. Không cần công bố: nội dung rõ ràng không thật (hoạt hình, cảnh tưởng
tượng, "hoạt hình tên lửa do AI tạo trong video hoạt hình hoàn toàn"), chỉnh màu, phụ đề, kịch bản, tiêu đề,
thumbnail, ý tưởng, nhân bản giọng của chính mình để lồng tiếng. Không công bố nhiều lần có thể bị gắn nhãn,
gỡ video hoặc **đình chỉ YPP**. Gắn nhãn tự nó không giảm view hay tiền.

**Với opuscraft:** bản đồ giấy, chữ động, walker 3D cel-shaded, cận cảnh tim/mạch kiểu minh hoạ đều **rõ là
hoạt hình**, nhạc làm bằng code (không phải AI) → chọn **No**. Phải chọn **Yes** nếu: dùng ảnh/video AI
chân thực về địa điểm, trận đánh hay người thật; giọng AI giả người thật; nhạc AI làm trọng tâm. Đánh dấu
brief bằng `publish.realistic: true` (hoặc `publish.aiDisclosure: "yes"`) để kit ghi Yes.

`kit.py` ghi câu trả lời vào mục `## YouTube upload` của `.kit.md`; policy-check FAIL nếu thiếu.

## 3. Sức khoẻ (video 100 ngày)

**Luật thông tin sai lệch y tế:** cấm nội dung trái hướng dẫn của cơ quan y tế về phòng, chữa bệnh cụ thể; cấm
hứa chữa khỏi; cấm khuyên bỏ điều trị đã được duyệt (kể cả "tập thể dục thay cho điều trị ung thư"). Được phép
nếu có bối cảnh giáo dục, nói kết quả một nghiên cứu cụ thể, kể trải nghiệm. Luật áp cả cho nội dung AI;
công bố AI không miễn trừ. Vi phạm lần đầu: cảnh cáo; lặp lại trong 90 ngày: gậy.

**YPP:** **nhân vật AI giả làm chuyên gia y tế** (hay luật, tài chính, chính trị) không được kiếm tiền.

**Quảng cáo:** cảnh nội tạng, máu, phẫu thuật "ghê" chiếm nhiều thời lượng → hạn chế hoặc không quảng cáo.

**Cách làm (đã có sẵn, giữ nguyên):** mỗi số trong tiêu đề, mô tả, thumbnail phải có trong `.facts.md`
(kể cả số tự tính như 1,100 phút = 11 × 100: ghi phép tính vào facts); viết "linked/liên quan", không "cures",
"guaranteed", "reverses", "detox", "melt fat"; mô tả luôn có "not medical advice"; không xưng bác sĩ; cận cảnh
cơ thể giữ kiểu minh hoạ sạch, không máu me.

## 4. Bạo lực trong video lịch sử

**Luật:** cấm cảnh bạo lực nhằm gây sốc. Ngoại lệ giáo dục/tài liệu/lịch sử (EDSA) chỉ tính khi **bối cảnh nằm
trong hình hoặc tiếng của video**, tiêu đề/mô tả không đủ. Hoạt hình rõ là hư cấu thường không bị gỡ.
**Quảng cáo:** bạo lực nhẹ, ít máu, xác chết che hoặc không chi tiết trong nội dung lịch sử giáo dục → được
quảng cáo đầy đủ; bạo lực trong thumbnail hoặc 7 giây đầu → hạn chế.

**Cách làm:** nói rõ năm và nơi trên màn hình (luật kể chuyện đã có: neo thời gian/địa điểm sớm); trận đánh
kể bằng mũi tên, đất đổi màu, con số, không cảnh máu, xác, tra tấn; thumbnail không chữ "BLOOD", "MASSACRE",
"BEHEADED"; không cờ hay biểu tượng chính trị (AGENTS.md).

## 5. Tiêu đề và thumbnail

**Luật:** cấm "clickbait độc hại": tiêu đề, thumbnail, mô tả hứa điều video không có. Thumbnail cấm hình bạo lực
gây sốc, máu me, chữ tục, hay khiến người xem nghĩ sẽ thấy điều không có trong video (có thể bị gỡ thumbnail
hoặc giới hạn độ tuổi). Chữ tục vừa trong tiêu đề/thumbnail → hạn chế quảng cáo.

**Cách làm:** `kit.py` lấy khung thumbnail từ chính video và chữ từ thẻ trong phim (giữ nguyên). Chữ thumbnail
phải là điều video cho thấy; không "You won't believe", "GONE WRONG", "FULL ...", không viết hoa cả tiêu đề.

## 6. Nhạc, tiếng động và nội dung dùng lại

**Luật:** nội dung dùng lại (clip người khác, đọc lại bài báo, bài hát chỉ đổi tốc độ) không kiếm tiền, kể cả
khi được phép. Nhạc Audio Library dùng được trong video kiếm tiền, không bị Content ID; bản Creative Commons
phải ghi công trong mô tả.

**Với opuscraft:** nhạc và tiếng động đều **tự tạo bằng code** (`audio.py`, `habit.py`) → không cần giấy phép,
không bị claim. Không chèn nhạc thương mại hay nhạc trend. Nếu muốn dùng bản Audio Library, ghi vào
`publish.music` (`source`, `licence`, `credit`) để kit chép lời ghi công. Video mẫu của kênh khác chỉ học
khuôn, không dùng hình hay tiếng của họ (docs/view-jail.md).

## 7. Shorts: mốc tiền mới

Từ **1/2/2027**, muốn nhận phần doanh thu quảng cáo Shorts từ Creator Pool, kênh cần **ít nhất 10 triệu lượt
xem Shorts đủ điều kiện trong 90 ngày** gần nhất. Shorts không nguyên bản (clip lại, compilation) và view giả
không được tính. Shorts không có nhạc của đối tác âm nhạc giữ toàn bộ phần doanh thu vào pool (nhạc tự làm
không bị chia). Hệ quả: dồn view vào ít kênh hơn thay vì rải nhiều kênh nhỏ, và cân nhắc phim dài để có tiền
quảng cáo thường.

## 8. Việc chủ repo tự làm trên YouTube

- Khi tải lên: mục **AI use** chọn theo dòng đầu của `## YouTube upload` trong `.kit.md` (hiện tại: No);
  **Made for kids: No** (trừ truyện `town`, `counter`, Blink viết cho trẻ em: chủ kênh tự chọn theo kit); **Paid promotion: No**.
- Dán mô tả nguyên văn từ kit (giữ "not medical advice" và nguồn).
- Thu giọng của mình lên bản không lời; không đăng bản giọng máy.
- Nếu nhận cảnh cáo: làm khoá đào tạo chính sách để cảnh cáo hết sau 90 ngày.
- Đọc email "policy update" của YouTube; báo Claude để cập nhật file này.

## Checklist mỗi video (policy-check chấm)

| Mục | FAIL khi | WARN khi |
| --- | --- | --- |
| `disclosure` | kit thiếu dòng AI use Yes/No; kit nói cảnh thật/AI mà trả lời No | |
| `music` | thiếu nguồn nhạc; nhạc CC mà mô tả không ghi công | nguồn không nêu giấy phép |
| `health` | hứa chữa/bảo đảm; xưng bác sĩ; thiếu `.facts.md`; số không có trong facts; thiếu "not medical advice" | |
| `clickbait` | cụm clickbait; chữ máu me trong thumbnail | tiêu đề viết hoa hết; chữ bạo lực trong tiêu đề; chữ thumbnail không có trong phim |
| `context` (lịch sử) | | phụ đề không có năm/thời kỳ; phụ đề có chữ máu me |
| `variety` | trùng tiêu đề hoặc câu mở với video gần đây | tiêu đề gần giống; cùng nhạc với 2–3 video liền trước cùng làn |

Video gần đây lấy từ `/mnt/project-files/opuscraft/daily` (đổi bằng `POLICY_RECENT` hoặc `--recent DIR`).
Video cũ làm trước 18/12 không có mục `## YouTube upload` nên sẽ FAIL `disclosure`/`music`; không dựng lại,
khi đăng thì chọn AI use: No và nhạc tự làm.
