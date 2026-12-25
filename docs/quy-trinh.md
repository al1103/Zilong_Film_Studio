# Quy trình làm một video: đi đúng thứ tự, không bỏ bước

Chủ repo 24/12: "xong tất cả task thì push lên git để model khác đọc là hiểu phải qua các bước như thế". Model nào (Claude,
DeepSeek, Codex, WorkBuddy) cũng làm theo trang này. Trượt bước nào thì sửa rồi chạy lại bước đó; không hạ mức, không
thêm vào `shotcraft/legacy-briefs.json`, không dùng `STAGE_CHECK=0` hay `LOOK_APPROVED=1` để vượt cổng.

**MÁY** = script tự dừng khi trượt. **BẠN** = không có gì chặn, model phải tự làm và ghi vào báo cáo.

## Chọn khuôn dựng

| Loại video | Lệnh dựng | Luật đọc thêm |
|---|---|---|
| lịch sử dọc (mặc định cắt giấy) | `bash make-comic.sh <brief>` (tự sang `make-collage.sh`) | `docs/rules/lich-su.md`, `docs/collage.md` |
| phim vẽ, truyện, explainer, challenge, phim dài | `bash make-comic.sh <brief>` | `docs/rules/` theo thể loại |
| 100 ngày | `bash make-habit.sh <brief>` | `docs/rules/habit.md` |
| cảnh 3D, bóng thật, nhân vật tờ rối (mới có công cụ dựng cảnh, chưa đủ bộ giao) | `python3 tools/scene3d/run.py <thư mục phim> --sheet <png>` | `docs/scene3d.md` |
| cảnh hành động anime 3D viền đen (mới có công cụ dựng cảnh, chưa đủ bộ giao) | `python3 tools/anime3d/run.py <cảnh.json>` | `docs/anime3d.md` |
| cảnh hành động, người vẽ mực 2D trên nền 3D (mới có công cụ dựng cảnh, chưa đủ bộ giao) | `python3 tools/ink3d/run.py <cảnh.json hoặc thư mục phim>` | `docs/ink3d.md` |
| phim giả thuyết, 2D trên map 3D (mới có công cụ dựng hình, chưa đủ bộ giao) | `python3 tools/world25/run.py <cảnh.json>` | `docs/rules/gia-thuyet.md`, `docs/world25.md` |
| truyện khối, Blink, Roblox | `make-blocky.sh`, `make-blink.sh`, `make-roblox.sh` | `docs/rules/khoi.md` |

Mọi loại đọc thêm `docs/rules/noi-dung.md`. `make-title.sh` và `make-brief.sh` không ra `.srt`, kit, thumbnail nên
không dùng để giao.

## Các bước

| # | Việc | Lệnh | Đạt khi | Ai giữ |
|---|---|---|---|---|
| 1 | Mở sổ studio, chia việc A0–A10 | `node tools/studio.mjs intake <thư mục> --genre G`, rồi `next` | có `studio.json`; mỗi cổng ghi bằng `gate` | BẠN |
| 2 | Tra cứu trên mạng, ghi nguồn | viết `<tên>.facts.md` cạnh brief | mọi số, tên, sự kiện có nguồn | MÁY chỉ kiểm có file; đúng sai là BẠN, kể cả file do `write-drawn` tự ghi |
| 3 | Viết brief | viết tay, `node tools/title-to-brief.mjs "<tiêu đề>"`, hoặc `node tools/write-drawn.mjs` (`docs/deepseek.md`) | có `shape`, `spine`, `link`, `ask`; `publish.description` có "Sources:". Viết tay thì viết **hai bản từ hai góc kể**, rồi `node tools/review-script.mjs --duel a.json b.json` chọn (không có key thì nhờ một agent khác chỉ đọc lời) | MÁY (bước 4); chọn bản: hai tool tự làm, viết tay là BẠN |
| 4 | Cổng cốt truyện và chống lặp | `node tools/brief-gate.mjs <brief>` (100 ngày thêm `node tools/variety-check.mjs <brief>`) | thoát 0 | MÁY |
| 5 | Người lạ đọc 12 giây đầu | `node tools/review-script.mjs <brief> --fix <out>` | thoát 0 | BẠN: `make-comic.sh` chạy hộ nhưng vẫn dựng khi còn góp ý hoặc thiếu key |
| 6 | Đủ ảnh và nhân vật | cắt giấy: `python3 tools/collage/build.py assets <brief>`; phim vẽ: `write-drawn` tự kiểm kho hình | cắt giấy thiếu ảnh thì đưa prompt cho chủ repo và chờ; phim vẽ thiếu hình thì vẽ thêm hoặc đổi đề tài | MÁY dừng khi thiếu ảnh, nguồn trang phục hoặc hình |
| 7 | Dựng xem trước | `PREVIEW_ONLY=1 bash make-comic.sh <brief>` (hoặc `make-habit.sh`) | cổng hình đạt; phim vẽ: dòng `preflight ... PASS` và policy đạt (kiểm sớm những gì không cần video) | MÁY |
| 8 | **Nhìn** khung xem trước | agent `video-reviewer` rồi `video-approver`; model không đọc ảnh: `node tools/look-at.mjs <ảnh...>` | mỗi câu có hình khớp; `approval.md` DUYỆT | 100 ngày, khối, Blink: MÁY. Phim vẽ, cắt giấy: BẠN |
| 9 | Dựng đầy đủ | lệnh ở bảng trên | `qa-video`, `policy-check`, `render-check`, `giao-check` đạt | MÁY (cắt giấy không chạy `qa-video`) |
| 10 | Chấm bản cuối, so với video trước | `docs/output-rubric.md`; ghép khung hai video | mỗi mục ≥ 8, hơn video trước; không chấm được thì ghi rõ | BẠN |
| 11 | Giao | mp4 không lời + `.srt` + kit + 3 thumbnail, dưới 100 MB | `node tools/giao-check.mjs <mp4> --brief <brief>` thoát 0 | MÁY (bước 9 đã gọi) |
| 12 | Gợi ý nâng cấp, lưu nguồn và luật mới | `node tools/suggest-upgrades.mjs <brief> --write <brief>.review.md`; chép brief hoặc `.story.json` kèm `.facts.md` vào `examples/`, commit cả `channel-log/` (`giao-check` tự ghi) | phim đã giao có nguồn trong repo; `npm test` xanh, push và merge; không đưa video lên git | BẠN |
| 13 | Tải lên YouTube | | chủ repo tự thu giọng, thêm ý kiến hoặc trải nghiệm riêng (`publish.take`, model không viết hộ), rồi đăng | chủ repo |

## Đỡ mất công khi phải chạy lại

- Phim vẽ (`make-comic.sh`) kiểm sớm trước khi dựng đủ: cốt truyện, tốc độ đọc, độ dài, bố cục, chữ trong kit và
  chính sách YouTube. Trượt thì sửa ngay ở bước đó. Cắt giấy (`make-collage.sh`) kiểm sớm chính sách.
- Phim vẽ giữ khung đã vẽ nếu hình không đổi: chạy lại sau khi bị ngắt, hoặc chỉ sửa tiêu đề, mô tả, tags, thì không
  vẽ lại (`tools/frame-key.mjs`). Muốn vẽ lại hết: `FRESH_FRAMES=1`.
- Truyện khối (`make-blocky.sh`): sửa một cảnh mà **không đổi độ dài câu** thì chỉ cảnh đó (và cảnh ngay sau, vì máy quay
  nối tiếp) dựng lại, cả ở bản xem trước lẫn bản đầy đủ. Đổi lời làm câu dài ngắn đi thì mọi cảnh từ đó về sau dựng lại.
  Gom hết góp ý rồi sửa một lượt, sửa hình trước khi sửa lời.
- Lần đầu trên máy mới, so bản sao phải đo mọi video cũ (vài phút); kết quả được lưu cạnh thư viện video cho lần sau.

## Chỗ dễ nhầm

- Brief từ `title-to-brief` chưa có `.facts.md` và "Sources:": tự tra cứu và thêm, không thì bước 4 chặn.
- Brief từ `write-drawn`: bước 5 chỉ chấm, không `--fix` (viết lại thì mất bước so số và tên với nguồn); xem trước và
  dựng đều thêm `REVIEW=0`. Kho hình ở `tools/stage-brief.mjs` (chưa có nhà thờ lớn như St Paul): xem khung, câu nào ra
  sai hình thì đổi câu hoặc vẽ thêm.

- `make-blocky.sh` và `make-blink.sh` chưa được duyệt thì dừng nhưng vẫn **thoát 0**: đọc dòng in ra, đừng tưởng đã dựng xong.
  Có `<out>/approval.md` DUYỆT khớp mã băm thì chạy lại đúng lệnh đó.
- `make-habit.sh` thoát 3 nghĩa là chờ duyệt ở bước 8.
- `make-roblox.sh` không dừng chờ duyệt: tự xem khung trong thư mục work trước khi giao.
- File nào là file giao: `docs/rules/giao-file.md`.
- Chạy bằng DeepSeek: thử `node tools/llm.mjs ping` trước; không có key thì bước 3, 5, 8 không chạy được, ghi rõ, đừng coi là đạt.
