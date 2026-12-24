# Luật: Cách làm việc

Vì sao có các luật luôn áp dụng trong `AGENTS.md`, kèm lời chủ repo và ngày. Đọc khi hai luật có vẻ trái nhau, hoặc trước khi
thêm, sửa, bỏ luật. Lời chủ repo giữ nguyên văn.

## Khi hai luật trái nhau

1. Lời chủ repo trong lượt này, rồi lời chủ repo **mới nhất** có ngày, thắng.
2. Rồi `AGENTS.md` → `docs/rules/` → tài liệu ở `docs/`. `docs/references/` không bao giờ là luật.
3. Con số: file máy đọc thắng văn bản (`shotcraft/retention-rules.json`, `shotcraft/habit-formats.json`, `opuscraft.config.json`).
4. Không hạ mức chấm để hai luật khớp nhau. Thấy trái nhau thì sửa ngay chỗ cũ, đừng để model sau vấp lại.

## Thêm, sửa, bỏ luật

- **Luật mới lưu git ngay trong lượt** (chủ repo 18/12: "lưu hết vào git sau không cần nhắc lại"): luật chung một dòng ở
  `AGENTS.md`, luật thể loại ở `docs/rules/`, cài đặt ở `opuscraft.config.json`, cách dùng công cụ ở tài liệu của nó.
- **Mỗi luật một chỗ.** Nơi khác chỉ trỏ link, không chép lại.
- **Luật mới thay luật cũ thì xoá câu cũ trong cùng commit** (chủ repo 24/12: "loại bỏ luật cũ thừa thãi"), ở mọi nơi nhắc tới nó:
  `git grep` trong `docs`, `.claude/agents`, `shotcraft/studio-profiles.json`, thông báo của `tools/`. Không giữ câu "trước đây là...";
  git nhớ hộ. Rồi thêm cụm từ cũ vào `RETIRED` trong `test/luat.test.mjs` để nó không quay lại.
- Trong `docs/rules/` chỉ ghi điều phải làm. Số đo tốc độ, lịch sử sửa lỗi, tên hàm để ở tài liệu của công cụ.

## Tự quyết

- **Tự chọn, tự duyệt, tự dựng** (chủ repo 18/12: "tự suy nghĩ cái nào hơn thay vì hỏi tôi", "tự duyệt chọn phương án tốt nhất
  trong đống và render không cần sự can thiệp của tôi"): duyệt qua `video-reviewer` + `video-approver`, dựng cả bản 3D lâu, push
  và merge khi test xanh. Quá 3 vòng TỪ CHỐI thì đạo diễn chọn cách sửa tốt nhất và đi tiếp (`studio.afterMaxRounds`), không
  hạ ngưỡng. Việc vẫn phải hỏi: luật 2 trong `AGENTS.md`.
- **Gợi ý nâng cấp** (chủ repo 18/12: "sau sẽ là 1 con gợi ý nâng cấp và con chính sẽ quyết định thay tôi đẩy config này lên git ko
  đẩy video lên"): mỗi video chạy `node tools/suggest-upgrades.mjs <brief> --write <brief>.review.md`, làm các mục "Chọn", lưu
  thành mặc định, báo một dòng đã chọn gì.
- **Luôn chia việc cho agent** (chủ repo 18/12: "luôn luôn chia việc cho agent"; 21/12: "bất kì dùng model nào cũng phải qua bộ
  studio đó"). Cách chạy: [docs/studio-agents.md](../studio-agents.md).

## Tối ưu

Chủ repo 23/12: "tối ưu hệ thông sao phù hợp với cả chạy deepseek", "Faster execution. Better quality. Fewer tokens. Lower cost.":
đo trước và sau khi sửa, không có số thì không nói là nhanh hơn; không bớt phân tích, test hay bước chấm để tiết kiệm token;
không viết lại cả hệ thống, không xoá file, không đổi cấu hình bảo mật khi chưa được duyệt. Chạy bằng DeepSeek:
[docs/deepseek.md](../deepseek.md).
