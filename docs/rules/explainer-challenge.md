# Luật: Explainer và challenge

Đọc khi genre là explainer hoặc challenge. Lời chủ repo giữ nguyên văn.

- **`explainer`** (khoa học, cơ chế ẩn; chủ repo 17/12 "HỌC HỎI CHO 1 CHỦ ĐỀ KHÁC" kèm bản phân tích
  video thịt gà nuôi cấy): theo [docs/explainer.md](../explainer.md). Vật cầm tay ở giây 0
  (`explainer.object`, event `prop`), mỗi beat mở câu hỏi lớn hơn (`ask`), 3–5 bước đánh số (`step`,
  thanh bước trên hình), bước cuối là twist, một phép thử cạnh nhau (`test`, event `versus`), kết quay về
  vật. Chỉ học cấu trúc, không chép nhân vật/thương hiệu/câu chốt kênh mẫu; phụ đề cháy vẫn giữ. Mặc định
  khác không đổi. Video đầu: `examples/comic-history/gps-einstein.json` (look kinetic, nhạc pulse).
- **`challenge`** (thử thách N ngày; chủ repo 17/12 "học thêm 1 nghách làm video chủ đề 100 ngày" kèm
  bản phân tích kênh 100 ngày): theo [docs/challenge.md](../challenge.md). Tùy chọn, mặc định không đổi.
  Hook hứa việc nhỏ có số + số ngày (`challenge.daily`, `days`), HUD DAY x/N và tổng cộng dồn luôn trên
  hình, 2–4 mốc ngày (`milestone`, event `calendar` gạch X), một beat `total`, `tone` tô màu phụ đề,
  twist kiểm tra bằng chứng (event `curve`), kết ở ngày cuối (không quay về ngày 1, chủ repo 23/12), 30–60 s. Không chép nhân vật que, nhạc,
  tiêu đề kênh mẫu; không hứa thay đổi cơ thể; không làm hàng loạt video thử thách gần giống nhau.
  Video đầu: `examples/comic-history/steps-100-days.json` (look kinetic, nhạc pulse).
  Chủ repo 17/12 "dạng card này không sinh động không thu hút": video thử thách mới dùng cảnh động
  `kinetic.shots` với nhân vật walker vẽ bằng code (`tools/comic-history/figure.py`: phố, bàn chân, nhìn
  xuyên, đường dài, phim cũ, ngày 1 | ngày N), cắt mỗi 1–2 s, card ở slot top. Mẫu:
  `examples/comic-history/steps-100-days-walk.json`. Chỉ đăng một trong hai bản 10,000 steps trên một kênh.
- **Nhân vật đi bộ tự vẽ (challenge):** `WALKER_SHEETS=/mnt/project-files/opuscraft/puppet-sheets/steps-walker`
  khi dựng brief `look: kinetic` có `kinetic.shots`. Xem [docs/challenge.md](../challenge.md).
