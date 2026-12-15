# CLAUDE.md: ghi nhớ cho mọi phiên Claude làm việc với repo này

Repo dựng video bằng code (Remotion, Blender, ffmpeg). File này gom những điều chủ repo đã
dặn để không phải nhắc lại. Chi tiết kỹ thuật nằm ở các tài liệu được liên kết, đừng chép lại.

## Cách làm việc

- **Trả lời bằng tiếng Việt**, ngắn gọn, thực tế.
- **Làm xong thì tự push và tự merge**, không cần hỏi lại.
- **Cài đặt nào chủ repo đã chọn thì lưu thành mặc định trong repo** (`opuscraft.config.json`,
  README mục "Cấu hình chất lượng mặc định"), để lần sau không phải dặn lại.
- **Video đầu ra phải đạt tối thiểu 8/10** theo [docs/output-rubric.md](docs/output-rubric.md);
  `node tools/qa-video.mjs` chấm tự động và báo lỗi khi một mục dưới 8.
- **Cần hình ảnh thì đưa prompt trước, render sau.** Khi video cần ảnh (tờ nhân vật, minh hoạ...),
  viết sẵn prompt để chủ repo dán vào app vẽ, chờ họ gửi ảnh về rồi mới render. Không render
  bằng hình thay thế vẽ bằng code. Với nhân vật rối giấy, chạy
  `python3 tools/comic-history/sheets.py <brief> <thư mục>` không có key để lấy `prompts.json`.
- **Không bao giờ để API key trong chat, trong repo hay trong log.** Key chỉ đọc từ biến môi
  trường hoặc secret của repo. Không xin key qua chat.

## Đầu ra mặc định của mỗi video

- Bản **không lời** `<tên>-no-voice.mp4`: chỉ nhạc và hiệu ứng kịch tính, nhạc hạ nhỏ đúng chỗ có
  lời. Chủ repo **tự thu giọng** theo file `.srt`. Đây là mặc định (`narration.noVoiceCut` trong
  `opuscraft.config.json`, PR #13); `NO_VOICE=0` để bỏ cho một lần chạy.
- Kèm `.srt`, `.kit.md` (tiêu đề, mô tả, tag) và 3 thumbnail chữ to (`tools/comic-history/kit.py`).
- Bản có giọng máy vẫn được dựng để căn nhịp; phụ đề in trên hình đi theo nhịp đó.

## Quy tắc nội dung

- Giữ chân người xem (rút từ OverSimplified và GeoGlobeTales) và bài học từ kênh Shorts của chủ
  repo: [docs/retention-rules.md](docs/retention-rules.md), máy đọc được ở
  `retention-rules.json`, kiểm bằng `tools/retention-rules.mjs` và `tools/series-check.mjs`.
  Tóm tắt: hook trong 3 giây, bản đồ chuyển động ngay, 4–6 nhịp leo thang, twist ở 60–75%,
  kết bằng câu chốt vòng về hook; mỗi nhịp một ý; mỗi con số lớn có phép so sánh đời thường;
  chữ to đọc được trên điện thoại, không để gì ở ~20% dưới cùng và cột nút bên phải;
  một khuôn hình cho mỗi dòng nội dung; xen kẽ trận đánh / biên giới / chuyện lạ;
  mỗi kênh một ngôn ngữ (kênh bản đồ tiếng Anh là chính, kênh chuyện lạ tiếng Việt riêng).
- Tài liệu gốc: [docs/references/](docs/references/) (hai bản phân tích kênh dạng HTML và
  `kenh-shorts-phan-tich.md`).

## Trạng thái pipeline

- **comic-history (bản đồ giấy):** `bash make-comic.sh <brief.json> [out.mp4]`. Chi tiết:
  [docs/comic-history.md](docs/comic-history.md). Ví dụ: `examples/comic-history/`
  (Waterloo, Cannae, Hastings, Midway, đều có nhân vật).
- **Nhân vật rối giấy:** mỗi phe một tờ ảnh nền `#00FF00`, đặt tên `A.png`, `B.png`, `C.png`
  theo mã phe trong brief, chạy với `PUPPET_SHEETS=<thư mục>`. Cách vẽ và prompt mẫu:
  [docs/puppet-sheet-guide.md](docs/puppet-sheet-guide.md). Mũ sắt hở mặt được hỗ trợ.
- **Bước Gemini:** `sheets.py` đọc `GEMINI_API_KEY` (hoặc `GOOGLE_API_KEY`) từ môi trường. Gói
  miễn phí có hạn mức 0 cho model vẽ ảnh (lỗi 429), cần bật billing; chủ repo đang chọn tự vẽ
  tờ nhân vật và gửi ảnh.
- **GitHub Action:** `.github/workflows/comic-history.yml` (chạy tay, input `brief` hoặc
  `brief_json`), dùng secret `GEMINI_API_KEY` của repo do chủ repo tự thêm. Gói tải về có mp4,
  bản không lời, `.srt`, kit, thumbnail và contact sheet.
- **Tiêu đề thành video và Blender:** [docs/title-to-video.md](docs/title-to-video.md),
  [docs/narration.md](docs/narration.md), README mục 1.
- **Môi trường cloud của Claude:** Remotion không render được (tải Chrome bị chặn); Blender và
  ffmpeg chạy được. Một lần chạy GitHub Action comic-history mất khoảng 5 phút.

## Lưu ý khi sửa code

- Đừng sửa `make-comic.sh` khi một lần render đang chạy: bash đọc script dần dần nên lần chạy
  đó sẽ hỏng.
- Không dùng hình người thật, cờ hay biểu tượng chính trị trong phim.
- `npm test` phải xanh trước khi push.
