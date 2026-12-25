# Chạy studio bằng DeepSeek

Chủ repo 23/12: "tối ưu hệ thông sao phù hợp với cả chạy deepseek". Cả quy trình chạy được bằng DeepSeek; cách chạy bằng
Claude giữ nguyên. Số liệu về model lấy từ tài liệu chính thức của DeepSeek, xem ngày 23/12/2026.

## Bật trong 3 bước

1. Lấy key ở platform.deepseek.com, đặt trong terminal của máy bạn, không dán vào chat hay file trong repo:
   Git Bash `export DEEPSEEK_API_KEY=...`, PowerShell `setx DEEPSEEK_API_KEY "..."` rồi mở terminal mới.
2. Thử: `node tools/llm.mjs ping`. Dòng `JSON ok, pictures ok` là dùng được (tốn vài trăm token).
3. Mở repo bằng một trong các công cụ dưới đây và giao việc như thường.

| Công cụ | Cách chạy | Luật nạp từ | Agent A0–A10 |
|---|---|---|---|
| Claude Code + DeepSeek | `bash tools/claude-deepseek.sh` | `CLAUDE.md` → `AGENTS.md` | gọi theo tên như với Claude |
| WorkBuddy / CodeBuddy | chọn DeepSeek Flash (khai báo bên dưới) | `CODEBUDDY.md` → `AGENTS.md` | `node tools/studio.mjs prompt <thư mục> A2` |
| DeepSeek Harness | `npx @deepseek-ai/dsh web` ở thư mục repo, key nhập ở Settings → Models | tự nạp `AGENTS.md` | như trên |
| Codex hay công cụ khác đọc `AGENTS.md` | như thường | `AGENTS.md` | như trên |

`prompt` ghép vai, dự án, file luật cần đọc, checklist cổng và lần trượt gần nhất thành một đề bài, nên công cụ không gọi
được agent theo tên vẫn đi đủ 11 khâu và hai lượt chấm riêng.

**WorkBuddy / CodeBuddy:** thêm vào `.codebuddy/models.json` ở thư mục người dùng (lưu UTF-8 không BOM, rồi mở lại ứng dụng):

```json
{ "models": [{ "id": "deepseek-flash", "name": "DeepSeek Flash", "vendor": "DeepSeek",
  "url": "https://api.deepseek.com/v1/chat/completions", "apiKey": "${DEEPSEEK_API_KEY}",
  "maxInputTokens": 128000, "maxOutputTokens": 8192, "supportsToolCall": true, "supportsImages": true }] }
```

`supportsImages` phải là `true`, không thì người chấm không thấy khung hình.

## Các bước AI trong repo chọn model thế nào

`suggest-style` ([AI chọn style](chon-style.md)), `title-to-brief`, `review-script`, `review-look` và `look-at` đi qua `tools/llm.mjs`. Xem đang dùng gì: `node tools/llm.mjs which`.

- **Chủ repo 24/12: dùng DeepSeek-V4.1-Flash-1214 cho các bước này.** `llm.provider` đã đặt `deepseek`; tên model trên API
  là `deepseek-flash` (tài liệu chính thức ghi bản đang chạy là 1214, không có tên để khoá riêng bản đó).
- Muốn quay lại Claude: `llm.provider` `"claude"`, hoặc `"auto"` (có đăng nhập Claude thì dùng Claude).
- Ép một lần: `OPUSCRAFT_PROVIDER=deepseek` hoặc `claude`. Ép luôn: `llm.provider` trong `opuscraft.config.json`.
- Một tiêu đề gọi AI khoảng 9 đến 22 lần (dàn ý, viết hai kịch bản, đọc lạnh, chấm, sửa, chọn mù). Muốn rẻ hơn: `DUEL=0` (chỉ viết bản
  thứ hai khi bản đầu hỏng ở truyện), `PLAN=0`, `RETHINK=0`, `REVIEW_ROUNDS=1`.
- `node tools/llm.mjs usage` cho biết đã tốn bao nhiêu token và bao nhiêu lần lấy lại kết quả cũ.

## Làm phim lịch sử vẽ bằng code từ đề tài (`write-drawn`)

Model chỉ viết truyện (lời kể, ai, ở đâu, chuyện gì, thứ gì hiện lên); code tự dàn cảnh (`tools/stage-brief.mjs`):
vị trí, cỡ mặt, động tác, máy quay, thời điểm chữ. Vì vậy phần hình không phụ thuộc model giỏi hay yếu.

```bash
node tools/write-drawn.mjs "His Boss Said No Harm" --article "London Beer Flood"      # hoặc --source nguon.txt --url https://...
PREVIEW_ONLY=1 REVIEW=0 bash make-comic.sh out/briefs/his-boss-said-no-harm.json   # xem khung nháp trước
REVIEW=0 bash make-comic.sh out/briefs/his-boss-said-no-harm.json                  # dựng cả phim
```

Dừng ngay, không tốn lượt gọi nữa, khi: hình không kể được truyện (model ghi `missing`), thời đó chưa có bối cảnh đã tra
cứu, hoặc nhân vật chưa có trang phục (thầy tu không được mặc giáp). Trượt cổng khác thì gửi lỗi cho model sửa, tối đa 3 lần;
Tool viết hai truyện từ hai góc khác nhau rồi cho một người đọc mù chọn (`DUEL=0` để viết một);
lỗi vặt (nhãn quá dài, tên lạ trong `who`) code tự sửa. Số và tên phải có trong nguồn. Cổng không kiểm được một câu
nói đúng hay sai về con số đó, và không chấm được đẹp xấu: vẫn phải xem khung nháp.

**Kho hình** (bổ sung 24/12 sau khi ba đề tài thử bị thiếu hình): model viết một chữ, code vẽ.
`effect` có thêm `geese` (đàn ngỗng), `fire` (cháy dãy nhà), `fly` và `fall` (người đeo cánh bay, rơi);
`outfit` có thêm `monk-benedictine`, `townsman-1666`, `townswoman-1666`, `roman-civilian`; `setting` có
`london-1666` (phố hẹp, nhà khung gỗ nhô tầng). Thầy tu bắt buộc mặc áo dòng. Ba đề tài thử (người viết thay
DeepSeek, rồi sửa tay cho dùng hình mới) đã dàn được cảnh. Vẫn chưa có: nhà thờ lớn (St Paul), và những
thứ ngoài `PLACES`, `OUTFIT_YEARS`, `SETTING_YEARS` trong `tools/stage-brief.mjs`. Đề tài cần hình ngoài kho
thì dừng, vẽ thêm trước hoặc đổi đề tài.

Chưa chạy với key DeepSeek thật.

**Chạy thử qua deploy.com trên GitHub** (workflow `thu-viet-truyen`, chỉ chạy tay): chủ repo tự thêm secret
`DEPLOY_API_KEY` (Settings → Secrets and variables → Actions), không dán key vào chat hay file. Workflow viết một truyện
rồi in `story.json`, brief và facts trong log; repo công khai nên ai cũng đọc được log.

## Cảnh hành động anime 3D từ một câu tả (`write-anime3d`)

Cùng cách làm: model chỉ chọn người, động tác, lúc, góc máy trong danh sách có sẵn; code dàn cảnh và kiểm trước khi vẽ. `--look` cho
`deepseek-flash` đọc khung nháp rồi sửa. Thêm `--style ink3d` thì ra cảnh
người vẽ mực 2D trên nền 3D. Cách dùng: [anime3d.md](anime3d.md), [ink3d.md](ink3d.md). Chưa chạy với key DeepSeek thật.

## Chọn model nào

Mặc định mọi vai là **`deepseek-flash`**: đọc được ảnh, 1M token ngữ cảnh, và DeepSeek khuyên dùng cho việc mới.

| | `deepseek-flash` | `deepseek-v4-pro` |
|---|---|---|
| Đọc ảnh | có | không |
| Đầu vào chưa có trong bộ nhớ đệm, mỗi 1M token (giờ thấp / cao điểm) | $0.15 / $0.30 | $0.66 / $1.32 |
| Đầu vào đã có trong bộ nhớ đệm | $0.003 / $0.006 | $0.022 / $0.044 |
| Đầu ra | $0.60 / $1.20 | $1.98 / $3.96 |

Giờ cao điểm là 8–11 giờ và 13–17 giờ Việt Nam, thứ Hai đến thứ Sáu; việc không gấp chạy ngoài giờ đó rẻ một nửa.

## Chỗ DeepSeek kém hơn và repo xử lý ra sao

| DeepSeek | Repo làm |
|---|---|
| API không ép câu trả lời đúng khuôn JSON; có khi trả về trống | `llm.mjs` gửi khuôn trong đề bài, tự kiểm từng trường, trả lại lỗi cụ thể để sửa tối đa 2 lần; vẫn sai thì dừng, không cho qua cổng |
| `deepseek-v4-pro` không thấy ảnh, API lặng lẽ bỏ ảnh | ảnh luôn gửi tới `deepseek-flash`; agent không thấy ảnh dùng `node tools/look-at.mjs`; không chạy được thì ghi "không chấm được" và cổng không qua |
| Máy chủ đông có thể ngắt giữa chừng | tự thử lại tối đa 4 lần, chờ lâu dần; key sai hoặc hết tiền thì báo ngay |
| WorkBuddy khai báo 128K ngữ cảnh, đầu ra 8K | luật luôn nạp còn khoảng 1.300 token, mỗi agent chỉ đọc file luật của khâu mình; brief dài thì ghi từng phần |
| Bộ lọc nội dung có thể chặn chủ đề chiến tranh, chính trị | báo là lỗi "declined", không tính là điểm; đổi `OPUSCRAFT_PROVIDER=claude` cho bước đó |
| Không vẽ được ảnh | như cũ: nhân vật vẽ bằng code, hoặc prompt cho chủ repo |

Chưa đo được: chất lượng kịch bản và độ khắt khe khi chấm của DeepSeek so với Claude. Lần đầu nên cho cả hai chấm cùng
một brief đã biết điểm rồi so.

Nguồn: api-docs.deepseek.com (Models & Pricing, Vision, Anthropic API, JSON Output, Claude Code, WorkBuddy) và
github.com/deepseek-ai/deepseek-harness (`agent-instructions`).
