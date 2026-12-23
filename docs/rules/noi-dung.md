# Luật: Nội dung chung cho mọi thể loại

A2, A5 và video-reviewer đọc cùng file luật của thể loại. Số liệu máy đọc ở shotcraft/retention-rules.json. Lời chủ repo giữ nguyên văn.

- **Cần hình ảnh thì đưa prompt trước, render sau.** Khi video cần ảnh (tờ nhân vật, minh hoạ...),
  viết sẵn prompt để chủ repo dán vào app vẽ, chờ họ gửi ảnh về rồi mới render. Không render
  bằng hình thay thế vẽ bằng code. Với nhân vật rối giấy, chạy
  `python3 tools/comic-history/sheets.py <brief> <thư mục>` không có key để lấy `prompts.json`.
  **Ngoại lệ kênh lịch sử (chủ repo 18/12, chọn "2D phẳng"):** nhân vật lịch sử được tự vẽ bằng code,
  kiểu 2D phẳng khớp bản đồ màu phẳng (`tools/comic-history/flatcast.py`, `comic.characters: "flat"`,
  mặc định trong `opuscraft.config.json`). Tờ nhân vật chủ repo tự vẽ (`PUPPET_SHEETS`) vẫn được ưu tiên.
  **Từ 18/12 (tự dựng không chờ):** không dừng chờ ảnh. Agent chọn tờ nhân vật có sẵn hoặc nhân vật vẽ bằng code
  (flatcast, walker, khối R6) cho bản giao, và để `prompts.json` trong thư mục dự án để chủ repo thay khi muốn.
  Không vẽ mặt người thật, cờ hay biểu tượng chính trị.
- **Cốt truyện giữ người xem là việc số một** (chủ repo 23/12: "cái tôi muôn nhát là cốt truyện để giữ chân ngừoi xem"):
  5 giây đầu có một người và chuyện sắp hỏng; không lộ kết quả; mỗi nhịp để lại một câu hỏi; kết bằng chi tiết mới. Viết 3 dàn ý,
  viết lời trọn hai bản từ hai góc kể, rồi để một người chỉ đọc lời chọn (`review-script.mjs --duel a.json b.json`). Đọc docs/retention-rules.md, "Cốt truyện giữ người xem". Có số YouTube mới thì nhập vào
  `tools/youtube-stats.mjs` (docs/so-lieu-youtube.md); số của kênh là riêng tư, không đưa vào git.
- **Hai cổng bắt buộc cho mọi video mới** (chủ repo 23/12: "nâng cấp cơ mà sau này các video sau này cũng phải tuân theo nguyên
  tắc mà chất lượng phải tốt. và cốt truyện phải hay mạch lạc"): `tools/brief-gate.mjs`, mọi `make-*.sh` dựng từ brief tự gọi.
  1. **Cốt truyện hay, mạch lạc**, trước lời đọc và Blender: brief có `shape`, `spine` (ai muốn gì, gì cản, thua thì mất gì, lật ra sao, đổi gì,
     câu hỏi của hook và câu trả lời), mỗi nhịp có `link` vì thế / nhưng và `ask`. Chi tiết: docs/retention-rules.md, "Xương sống và móc nối".
  2. **Hình đủ chi tiết**, trên khung xem trước, trước bản đầy đủ: không mảng phẳng trống lớn, không cháy sáng. Mức từng loại:
     docs/output-rubric.md, "Chi tiết hình".
  Trượt thì sửa kịch bản hoặc cảnh, không hạ mức. Video và brief trước 23/12 (`shotcraft/legacy-briefs.json`) chỉ cảnh báo.
- **Kể cuốn hút nhất, tò mò từ khung đầu, hình đẹp nhất** cho mọi video (chủ repo 17/12): mở bằng câu hỏi
  chưa lộ đáp án, leo thang, twist mạnh. Chi tiết docs/retention-rules.md.

Một bộ quy tắc duy nhất: [docs/retention-rules.md](../retention-rules.md), số liệu trong
`shotcraft/retention-rules.json`, kiểm bằng `tools/retention-rules.mjs`, `tools/qa-video.mjs`
và `tools/series-check.mjs`. Viết brief hay chấm video thì đọc file đó, đừng đọc bản phân tích gốc.

**Chia theo thể loại** (trường `genre` của brief, brief writer và QA chọn quy tắc theo nó): `history` và `story` ở
[lich-su.md](lich-su.md), `explainer` và `challenge` ở [explainer-challenge.md](explainer-challenge.md), `habit` ở
[habit.md](habit.md), phim dài ở [longform.md](longform.md), truyện khối ở [khoi.md](khoi.md). Dưới đây là phần chung:

- **Giọng mẫu Shorts ~185 từ/phút khi nói** (chủ repo, 16/12: "giọng có nhanh quá không", "lưu config đó lại"):
  `narration.shortTempo: 1.23` trong `opuscraft.config.json` (make-comic.sh đọc từ đó) (trước là 1.36, ~205 từ/phút). Thẻ hình và `.srt`
  canh theo nhịp này để chủ repo tự thu giọng thong thả.
- **Tầng chung cho cả hai:** một ý mỗi nhịp, số lớn có so sánh đời thường, chữ to, không để gì
  ở ~20% dưới cùng và cột nút bên phải, nhân vật dạng sticker viền dày, một khuôn hình mỗi làn,
  kit và 3 thumbnail, xen kẽ trận đánh / biên giới / chuyện lạ, mỗi kênh một ngôn ngữ (kênh bản đồ
  tiếng Anh là chính, kênh chuyện lạ tiếng Việt riêng).
- **Tầng hình ảnh cho cả hai** (học hệ ký hiệu của OverSimplified, không mượn thiết kế của họ):
  **nhân vật giữ nguyên thiết kế của chủ repo** (không đổi tờ nhân vật, mặt, tư thế; mỗi nhân vật
  giữ một dấu hiệu cố định); mỗi phe một màu cố định cộng một màu trung lập; bản đồ là bàn cờ (mũi
  tên dày mọc dần, đất đổi màu khi đổi chủ, số lớn chỉ ở bước ngoặt, nhãn ngắn ngoài đường mũi tên);
  twist phải đổi bản đồ; mỗi nhịp một trạng thái hình mới, không đứng hình quá 3 giây; một điểm nhìn
  mỗi khung; chuyển động giới hạn (trượt, xoay, phóng, đổi mặt, rung, đổi màu); thu nhỏ cỡ feed vẫn
  biết ai là ai; thumbnail vẽ riêng; cảnh mới dựng trong một khung (ở đâu, thời nào, phe nào) trên
  nền màu phẳng, cắt cứng theo nhịp, zoom cắt cho câu chốt. QA chấm mục **visual**.
- **Khung mở đầu của Shorts** (chủ repo, 16/12, sau khi 3 Short đầu chỉ giữ ~20% người xem): khung 0
  sáng và đầy hình, thẻ hook 2–5 từ chữ to giữa khung (`comic.hook`), beat 1 vào bằng `punch` chứ không
  lật trang, nhạc và tiếng đập từ 0 s, phụ đề và `.srt` từ 0 s, không fade-in (cả Remotion). QA mục
  **opening** chấm khung 0, 0,25 s và 1 s. Video cũ không dựng lại; chỉ video mới theo luật này.
- **Agent chấm video** (chủ repo 18/12: "setting 1 con agent đánh giá cho tôi", "chấm cả chất lượng hình ảnh"):
  subagent `video-reviewer` (`.claude/agents/video-reviewer.md`) chấm độc lập brief, bản xem trước hoặc mp4 theo 10
  mục (≥8 mỗi mục), kể cả chất lượng hình (`python3 tools/frame-quality.py`), ghi bằng chứng + cách sửa, kết luận
  ĐĂNG/SỬA. Chạy sau bản xem trước và trước khi đăng. Chi tiết: [docs/video-reviewer.md](../video-reviewer.md).
- **Agent tự duyệt** (chủ repo 18/12: "có 1 con agent nữa tự duyệt"): subagent `video-approver`
  (`.claude/agents/video-approver.md`) chạy sau `video-reviewer`, tự kiểm lại 8 cổng cứng (10 mục ≥8, không lỗi chặn,
  khung đủ cỡ, không lặp, nguồn, luật máy), ghi `approval.md` DUYỆT/TỪ CHỐI; TỪ CHỐI thì sửa và chạy lại, tối đa 3
  vòng rồi đạo diễn tự chọn cách sửa tốt nhất (18/12). Thay chủ repo ở bước duyệt mô tả hình, mạch kể và bản xem trước;
  `make-habit.sh` đọc `approval.md` qua `tools/approval-check.mjs` (mã băm khớp khung hiện tại). Vẫn là việc của chủ
  repo: tải lên YouTube, việc tốn tiền, tài khoản/bảo mật, xoá không lấy lại được. Chi tiết: [docs/video-approver.md](../video-approver.md).
- **Agent review kịch bản** (chủ repo, 16/12): `node tools/review-script.mjs brief.json --fix out.json`
  cho người lạ đọc 12 giây đầu, chấm kịch bản có giữ chân người xem không, chỉ đúng beat và câu yếu, sửa rồi chấm lại.
  Tự chạy sau `title-to-brief` và trong `make-comic.sh`; báo cáo `.review.md`; tắt bằng `REVIEW=0`.
- **Ba loại kẹt view** (chủ repo 17/12 "đọc và làm theo"): theo [docs/view-jail.md](../view-jail.md).
  Không chép kịch bản viral, không đăng cùng một kịch bản hai lần trên một kênh (bản 2D và 3D gấp giấy chỉ
  đăng một), giữ nhịp đăng đều; agent review chấm thêm mục `idea` (góc kể có khác các kênh khác không);
  `series-check` báo lời trùng ≥8 từ; mỗi `.facts.md` ghi một dòng "khác ở đâu"; khi view đứng một mức
  thì thử niche bending. Không đưa số liệu quảng cáo của video gốc vào repo.
- **Bóc tách video mẫu:** dùng rea-video trên máy chủ repo theo [docs/reference-breakdown.md](../reference-breakdown.md);
  kết quả (VIDEO.md, report) bỏ vào `docs/references/` làm tài liệu nền.
- Tạo brief truyện: `node tools/title-to-brief.mjs "<tiêu đề>" --genre story` (giải thích: `--genre explainer`; thử thách N ngày: `--genre challenge`).
- Bản phân tích gốc trong [docs/references/](../references/) (OverSimplified, GeoGlobeTales,
  `kenh-shorts-phan-tich.md`, `o-cai-lang-nay-kham-pha.md`, `oversimplified-cach-ve-tranh-chi-tiet.md`,
  `longform/` cho phim dài)
  chỉ là tài liệu nền.
