# Luật: Cách làm việc

Bản đầy đủ của mục "Luật luôn áp dụng" trong AGENTS.md, có lời chủ repo và ngày. Đọc khi cần biết vì sao hoặc khi hai luật có vẻ trái nhau. Lời chủ repo giữ nguyên văn.

- **Trả lời bằng tiếng Việt**, ngắn gọn, thực tế.
- **Làm xong thì tự push và tự merge**, không cần hỏi lại.
- **Tự quyết, tự duyệt, tự dựng (chủ repo 18/12: "tự suy nghĩ cái nào hơn thay vì hỏi tôi", "tự duyệt chọn phương án
  tốt nhất trong đống và render không cần sự can thiệp của tôi"):** agent tự chọn hướng kể, nhân vật, phương án, cách
  sửa; duyệt qua `video-reviewer` + `video-approver`; dựng bản đầy đủ (kể cả 3D lâu) và merge vào main khi CI và
  approver qua, không hỏi chủ repo. Quá 3 vòng TỪ CHỐI thì đạo diễn tự chọn cách sửa tốt nhất và đi tiếp
  (`studio.afterMaxRounds: "director"`), không hạ ngưỡng chấm. **Vẫn hỏi chủ repo chỉ khi:** tải lên YouTube, việc tốn
  tiền (kể cả chạy GitHub Actions khi chưa bảo), đổi tài khoản hay bảo mật, xoá không lấy lại được. Báo chủ repo một
  dòng đã chọn gì và vì sao; gộp vào main khi test xanh và hai agent chấm đạt.
- **Mọi quy tắc, cài đặt và quyết định mới thì tự lưu vào git ngay** (chủ repo 18/12: "lưu hết vào git sau không cần
  nhắc lại"): luật luôn áp dụng ghi vào `AGENTS.md` (một dòng), luật của một thể loại hay một khâu ghi vào file
  tương ứng trong `docs/rules/`, chi tiết kỹ thuật vào tài liệu liên quan, config vào `opuscraft.config.json`, rồi push và merge
  trong cùng lượt làm, không chờ được nhắc. Video vẫn không bao giờ lên git.
- **Cài đặt nào chủ repo đã chọn thì lưu thành mặc định trong repo** (`opuscraft.config.json`,
  README mục "Cấu hình chất lượng mặc định"), để lần sau không phải dặn lại.
- **Video đầu ra phải đạt tối thiểu 8/10** theo [docs/output-rubric.md](../output-rubric.md);
  `node tools/qa-video.mjs` chấm tự động và báo lỗi khi một mục dưới 8.
- **Gợi ý nâng cấp: con gợi ý đề xuất, con chính tự quyết** (chủ repo 17/12 và 18/12: "sau sẽ là 1 con gợi ý nâng cấp
  và con chính sẽ quyết định thay tôi đẩy config này lên git ko đẩy video lên"): mỗi video chạy
  `node tools/suggest-upgrades.mjs <brief> --write <brief>.review.md`, tự làm các mục "Chọn", lưu thành config mặc định,
  test, push và merge không hỏi. **Không bao giờ đẩy video lên git** (`.gitignore` chặn `*.mp4`). Báo chủ repo một dòng
  đã chọn gì. Mục cần ảnh mới vẫn gửi prompt trước.
- **Luôn chia việc cho agent (chủ repo 18/12: "đọc và setting vào repo luôn luôn chia việc cho agent"; 21/12: "bất kì dùng model nào cũng phải qua bộ studio đó"):** bất kể model nào (Claude, WorkBuddy, Codex, model khác), mọi dự án video đi qua đạo diễn điều phối và được chia cho agent A0–A10, một agent một việc, cổng đạt/trượt giữa các khâu,
  báo 3 dòng sau mỗi cổng. Phiên chính là đạo diễn: mở sổ `node tools/studio.mjs intake <thư mục> --genre|--brief`,
  gọi agent `studio-a0-facts` … `studio-a10-qc` bằng công cụ Agent (A0 và A1 song song; công cụ không gọi được agent theo tên
  thì `node tools/studio.mjs prompt <thư mục> A2` in sẵn đề bài cho agent chung), ghi cổng bằng
  `tools/studio.mjs gate`. Cổng A8 và A10 dùng `video-reviewer` + `video-approver`. Không agent nào sửa bài của
  agent khác; trượt thì trả về đúng agent, quá 3 vòng thì đạo diễn tự chọn cách sửa tốt nhất và đi tiếp. Hồ sơ thể loại và chiều 2D/3D:
  `shotcraft/studio-profiles.json`. Chi tiết: [docs/studio-agents.md](../studio-agents.md).
- **Không bao giờ để API key trong chat, trong repo hay trong log.** Key chỉ đọc từ biến môi
  trường hoặc secret của repo. Không xin key qua chat.
- **Chạy được bằng DeepSeek lẫn Claude, nhanh hơn, tốt hơn, ít token hơn (chủ repo 23/12: "tối ưu hệ thông sao phù hợp với
  cả chạy deepseek", "Faster execution. Better quality. Fewer tokens. Lower cost."):** đo trước khi sửa, đo lại sau khi sửa,
  không có số thì không nói là nhanh hơn; không bớt phân tích, test hay bước chấm để tiết kiệm token; không viết lại cả hệ
  thống, không xoá file, không đổi cấu hình bảo mật khi chưa được duyệt. Cách chạy: [docs/deepseek.md](../deepseek.md).
