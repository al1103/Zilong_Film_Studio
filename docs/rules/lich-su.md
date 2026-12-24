# Luật: Lịch sử và truyện dựng bằng make-comic.sh

Đọc khi genre là history hoặc story, hoặc dùng look collage, page, paper, kinetic, 3d. Lời chủ repo giữ nguyên văn.

## Chọn look

| Look | Khi nào | Tài liệu |
|---|---|---|
| `collage` | **mặc định cho lịch sử dọc** (chủ repo 23/12: "Thêm vào studio", "tôi muốn config chuyển qua full"; `comic.historyLook`). Cần ảnh cho mỗi nhịp: thiếu thì in prompt và dừng, đưa prompt cho chủ repo, không thay bằng hình vẽ code | [collage.md](../collage.md) |
| `page` | phim vẽ bằng code, không cần ảnh: `write-drawn` dùng look này, hoặc ghi `"comic": {"look": "page"}`. Hai nhân vật cãi nhau bằng `bubble` (1–3 từ, mỗi lúc một bong bóng), cao trào `stack` khi đất đổi chủ nhiều lần | [comic-history.md](../comic-history.md) |
| `paper` | bản đồ giấy; truyện (`story`) và phim dài không ghi look thì ra look này | như trên |
| `kinetic` | khoa học, con số, không cần bản đồ; nhạc hợp là `pulse` | như trên |
| `3d` | cảnh gấp giấy 3D thật bằng Blender; chậm (một Short ~1,5 giờ) | như trên |

Mọi look dựng bằng `bash make-comic.sh <brief.json> [out.mp4]`; look `collage` tự chuyển sang `make-collage.sh`.

## Tra cứu trước khi vẽ

- **Tra trên mạng trước** (chủ repo 18/12: "mỗi lần vẽ về lịch sử thì phải tìm hiểu thông tin trên mạng trước khi vẽ"): người thật,
  trang phục, nơi chốn, sự kiện đúng năm, rồi ghi nguồn (`puppet.flat.sources` trong brief, `figures.json`,
  `outfit-sources.json`). Kiểm: `python3 tools/comic-history/flatcast.py --check BRIEF`; `make-comic.sh` dừng khi thiếu.
- **Nhân vật đúng người, đúng thời** (chủ repo 18/12: "dính liền với thực tế trong câu truyện"): vua, tướng có thật thì dùng
  `figure`, quân và dân thì dùng `outfit` của phe đó năm đó. Nhận ra qua trang phục, tóc, mũ, không vẽ chân dung. Xem tất cả:
  `flatcast.py --gallery <thư mục>`.
- **Cảnh đúng thời:** cảnh có nhà, thuyền, lều, tường thì ghi `comic.setting.style` (`scene-styles.json`, có nguồn) hoặc tự tra rồi
  ghi `comic.setting.sources`; `brief-gate` chặn khi thiếu. Nền luôn nhạt hơn nhân vật, không vẽ người, cờ, chữ.
- **Phim vẽ từ đề tài:** `node tools/write-drawn.mjs` (chủ repo 24/12: model yếu cũng phải ra chất lượng): model chỉ viết truyện, code dàn
  cảnh. Kho hình không kể được truyện thì dừng. Chi tiết [deepseek.md](../deepseek.md).

## Kể

- **`history`:** mở bằng một người đang gặp chuyện (cảnh vẽ, không phải bản đồ), chưa nói kết quả, 4–6 nhịp leo thang, twist ở
  45–85%, kết bằng chi tiết mới ≤14 từ, 43–65 giây (130–200 từ). Sự thật trước hết; cảm xúc chỉ sau khi sự thật đã rõ.
- **Bí ẩn, án thật** (chủ repo 24/12; `history` với `"shape": "mystery"`): mở bằng một chi tiết sai nói phẳng, mỗi nhịp một manh mối, kể
  lạnh không chữ hù doạ, cho thấy quanh nó chứ không cho thấy xác hay máu. Không bịa lời nạn nhân, không nêu tên người chưa bị
  kết án, bỏ vụ có người liên quan còn sống. Chưa có lời giải thì nói thẳng, kết ở manh mối chắc chắn cuối. Chi tiết
  [retention-rules.md](../retention-rules.md), "Truyện bí ẩn, án thật".
- **`story`** (truyện hư cấu, phong cách "Ở cái làng này"): câu đầu nói tiền đề như sự thật, tới giây 5 có một người vướng vào nó; một
  tiền đề mỗi video (`premise`); ví dụ nhỏ trước (`"story": "proof"`), rồi một người chịu hậu quả (`"story": "human"`); hài trước
  cảm xúc sau; câu cuối ≤12 từ; 43 giây đến 3 phút. Không chép làng, nhân vật hay luật của kênh khác.
- **Bớt bản đồ** (chủ repo 18/12: "mỗi bản đồ và mũi tên không gây hứng thú giữ chân người xem"): bản đồ ≤ 40% lời đọc; còn lại là
  cảnh vẽ, một người sống trong hậu quả (`close`), đồ vật cận cảnh (`prop`), số chạy (`counter`), xưa/nay (`split`); mỗi 2–4 giây
  có thứ mới kèm tiếng. `checkStage` chặn trước khi dựng.

## Tay nghề phim vẽ

- **Làm kỹ từ bản đầu** (chủ repo 23/12: "tại sao ban đầu tạo không chăm chút ngay từ đầu xiết chặt luôn"). `brief-gate` chặn brief
  mới khi: có nhịp không gì chuyển động; cú lật chỉ có chữ đóng dấu; dưới 3 lần nhân vật cỡ lớn (`size` ≥ 600 hoặc `close`);
  dấu đóng dưới cỡ 72, bong bóng dưới 68. Mức ở `retention-rules.json` → `craft`.
- **Góc máy và cỡ cảnh** (chủ repo 24/12: "góc cam các kiểu thì sao"): `write-drawn` tự cắt mỗi nhịp thành nhiều cú máy; brief viết
  tay thì ghi `camera.shots` (chọn trong `tools/shot-list.mjs`), không ghi thì mỗi nhịp một khung. Phim vẽ là 2D: cần góc từ
  trên xuống hay dưới lên thì dựng cảnh 3D ([scene3d.md](../scene3d.md)).
- Bộ dựng tự có tay chân cong, sóng cuộn, người qua lại ngoài phố (`comic.extras: false` để tắt): brief không phải xin.
- **So với video trước khi giao** (chủ repo 23/12: "chất lượng phim thế nào phải tốt hơn hiện tại chứ"): ghép khung cạnh video lịch sử
  gần nhất (mặt, chuyển động, cỡ chữ); không hơn rõ thì sửa tiếp. Gửi kèm tấm so sánh và nói rõ còn yếu gì.

## Tờ nhân vật của chủ repo

Mỗi phe một ảnh nền `#00FF00` tên `A.png`, `B.png`, `C.png`, chạy với `PUPPET_SHEETS=<thư mục>`; có tờ thì dùng tờ. Cắt thẳng ở
khớp (vai, khuỷu, hông), không bo tròn hay vẽ thừa. Cách vẽ và prompt: [puppet-sheet-guide.md](../puppet-sheet-guide.md). Vẽ tờ
bằng Gemini cần bật billing (tốn tiền), nên hỏi chủ repo trước.
