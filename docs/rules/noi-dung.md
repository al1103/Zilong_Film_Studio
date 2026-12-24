# Luật: Nội dung chung cho mọi thể loại

A2, A5 và video-reviewer đọc cùng file luật của thể loại. Cách làm chi tiết: [docs/retention-rules.md](../retention-rules.md).
Số máy đọc: `shotcraft/retention-rules.json` (số ở đây khác số trong JSON thì JSON đúng). Lời chủ repo giữ nguyên văn.

## Truyện

- **Cốt truyện giữ người xem là việc số một** (chủ repo 23/12: "cái tôi muôn nhát là cốt truyện để giữ chân ngừoi xem"):
  5 giây đầu có một người và chuyện sắp hỏng; không lộ kết quả; mỗi nhịp để lại một câu hỏi; leo thang, có một cú lật mạnh;
  kết bằng chi tiết mới, không đọc lại câu đầu. Mục "Cốt truyện giữ người xem" thắng mọi luật khác, trừ sự thật.
- **Viết hai bản rồi chọn:** 3 dàn ý, viết lời trọn hai bản từ hai góc kể, một người chỉ đọc lời chọn
  (`review-script.mjs --duel a.json b.json`). `title-to-brief` và `write-drawn` tự làm việc này.
- **Câu mở** chọn đúng một trong năm kiểu (đảo ngược, con số tưởng sai, cái giá trước, giữa hành động, lời thú nhận); hai bản viết
  thì hai kiểu mở khác nhau. **Lời không nói lại điều hình đã cho thấy** (chủ repo 24/12).
- **Mạch lạc** (chủ repo 23/12: "cốt truyện phải hay mạch lạc"): brief có `shape`, `spine`, mỗi nhịp có `link` (vì thế / nhưng) và
  `ask`. Habit và Roblox chữ ngắn chỉ cần `spine`.
- **Người lạ đọc kịch bản** (chủ repo 16/12): `node tools/review-script.mjs brief.json --fix out.json` đọc lạnh 12 giây đầu, chỉ
  đúng câu yếu, sửa rồi chấm lại. `REVIEW=0` chỉ dùng cho brief đã qua bước này.
- **Khác các kênh khác** ([docs/view-jail.md](../view-jail.md)): viết mới, không chép kịch bản viral; mỗi `.facts.md` có một dòng
  "khác ở đâu"; một kịch bản chỉ đăng một lần trên một kênh, kể cả khi đổi kiểu hình; đăng đều, không dồn.
- Có số YouTube mới thì nhập vào `tools/youtube-stats.mjs` ([so-lieu-youtube.md](../so-lieu-youtube.md)). Số của kênh là riêng tư,
  không đưa vào git.

## Hai cổng trước khi dựng

Chủ repo 23/12: "các video sau này cũng phải tuân theo nguyên tắc mà chất lượng phải tốt". Mọi `make-*.sh` tự gọi
`tools/brief-gate.mjs`:

1. **Truyện**, trước lời đọc và Blender: mạch lạc, giữ người xem, không trùng lời hay khuôn của video cũ.
2. **Hình**, trên khung xem trước: không mảng phẳng trống lớn, không cháy sáng ([output-rubric.md](../output-rubric.md), "Chi tiết hình").

Trượt thì sửa kịch bản hoặc cảnh. Brief trong `shotcraft/legacy-briefs.json` chỉ bị cảnh báo; không thêm brief mới vào đó.

## Hình

- **Khung mở đầu của Shorts** (chủ repo 16/12, sau khi 3 Short đầu chỉ giữ ~20% người xem): khung 0 sáng, đầy hình, thẻ hook 2–5
  từ chữ to, beat 1 vào bằng `punch`, tiếng và phụ đề từ 0 s, không fade-in.
- **Mỗi nhịp một ý, một trạng thái hình mới, một điểm nhìn;** không đứng hình quá 3 giây. Số lớn có so sánh đời thường.
- **Đọc được trên điện thoại:** chữ to, không để gì ở 20% dưới cùng và cột nút bên phải; thu về cỡ feed vẫn biết ai là ai.
- **Mỗi phe một màu cố định** cộng một màu trung lập; mỗi nhân vật một dấu hiệu cố định. **Nhân vật giữ nguyên thiết kế của chủ
  repo:** không đổi tờ nhân vật, mặt, tư thế. Học ký hiệu của OverSimplified, không mượn thiết kế của họ.
- **Ảnh và nhân vật mới** (chủ repo 18/12: "render không cần sự can thiệp của tôi"): dùng tờ có sẵn (`PUPPET_SHEETS`, ưu tiên) hoặc
  nhân vật vẽ bằng code (flat, walker, khối R6) và dựng luôn; để `prompts.json` trong thư mục dự án cho chủ repo thay khi
  muốn. **Chỉ khuôn cắt giấy phải dừng chờ ảnh:** thiếu ảnh thì đưa prompt cho chủ repo, không thay bằng hình vẽ code.

## Chấm và duyệt

- `video-reviewer` chấm 10 mục kể cả chất lượng hình (chủ repo 18/12: "setting 1 con agent đánh giá cho tôi"), rồi `video-approver`
  tự kiểm cổng cứng và ghi `approval.md` ("có 1 con agent nữa tự duyệt"). Chạy trên bản xem trước và trên bản cuối.
  TỪ CHỐI thì sửa, tối đa 3 vòng, rồi đạo diễn tự chọn cách sửa. Chi tiết: [video-reviewer.md](../video-reviewer.md),
  [video-approver.md](../video-approver.md).

## Tham khảo khi cần

- **Giọng mẫu ~185 từ/phút** cho Shorts (chủ repo 16/12: "giọng có nhanh quá không"; `narration.shortTempo`), để `.srt` vừa nhịp
  chủ repo tự thu.
- Luật theo `genre`: `history`, `story` ở [lich-su.md](lich-su.md); `explainer`, `challenge` ở
  [explainer-challenge.md](explainer-challenge.md); `habit` ở [habit.md](habit.md); phim dài ở [longform.md](longform.md); khối ở
  [khoi.md](khoi.md); phim giả thuyết ở [gia-thuyet.md](gia-thuyet.md).
- Bóc tách video mẫu: [reference-breakdown.md](../reference-breakdown.md). Bản phân tích gốc ở `docs/references/` và
  [hoc-tu-tinytroubledou.md](../hoc-tu-tinytroubledou.md) chỉ là tài liệu nền, không phải luật.
