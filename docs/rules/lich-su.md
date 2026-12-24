# Luật: Lịch sử và truyện dựng bằng make-comic.sh

Đọc khi genre là history hoặc story, hoặc dùng look paper, page, kinetic, 3d. Lời chủ repo giữ nguyên văn.

- **Vẽ lịch sử thì tra cứu trên mạng trước khi vẽ** (chủ repo 18/12: "mỗi lần vẽ về lịch sử thì phải tìm hiểu
  thông tin trên mạng trước khi vẽ"): tra người thật, trang phục, nơi chốn và sự kiện đúng năm, rồi ghi nguồn
  (`figures.json`, `tools/comic-history/outfit-sources.json`, `puppet.flat.sources` trong brief). Kiểm bằng
  `flatcast.py --check BRIEF`; `make-comic.sh` dừng nếu thiếu nguồn. Áp dụng cả video hằng ngày.
- **Nhân vật lịch sử đúng người, đúng thời (chủ repo 18/12: "vẽ nhân vật đẹp hơn ... dính liền với thực tế
  trong câu truyện"):** mỗi phe mặc đồ của thời và nơi trong câu chuyện, chọn trong `puppet.flat`:
  `outfit` (21 bộ: baroque-noble, tricorne-soldier, hessian-grenadier, napoleonic, roman, medieval, viking, king, queen,
  townsfolk-1518, townswoman-1518, ww1...; mũ thêm `mitre`, `veil`)
  hoặc `figure` cho người nổi tiếng đã mất từ lâu (`tools/comic-history/figures.json`: louis-xiv, philip-iv,
  napoleon, washington, lincoln, julius-caesar, queen-victoria, henry-viii), nhận ra qua trang phục, tóc, mũ,
  không vẽ chân dung. Khi viết brief lịch sử: câu chuyện có vua/tướng có thật thì dùng `figure`, còn lại
  dùng `outfit` của quân/dân phe đó năm đó. Xem tất cả: `python3 tools/comic-history/flatcast.py --gallery <thư mục>`.
- **Cảnh lịch sử đủ chi tiết, đúng thời (chủ repo 23/12: "Nâng cả ba loại"):** cảnh `scene` vẽ bằng
  `tools/comic-history/scenery.py` (`comic.detail: true`): trời nhiều lớp, núi và cây xa, vân tuyết, cỏ, đá lát, sàn gỗ,
  nước có bóng, nhà, thuyền, lều đúng thời. Brief mới có nhà, thuyền, lều, tường thì ghi `comic.setting.style` (bảng có nguồn ở
  `scene-styles.json`) hoặc tra mạng rồi ghi `comic.setting.sources`; `tools/brief-gate.mjs` chặn khi thiếu. Nền luôn nhạt
  hơn nhân vật, không vẽ người, cờ, chữ. Chi tiết docs/comic-history.md.
- **Lịch sử bớt bản đồ (chủ repo 18/12: "mỗi bản đồ và mũi tên không gây hứng thú giữ chân người xem"):** bản đồ
  chỉ là mỏ neo ngắn; phần lớn video ở cảnh vẽ (tường, tàu, trại...), một người sống trong hậu quả (puppet
  `close`), đồ vật cận cảnh (`prop`), số đếm chạy (`counter`), chia đôi thì xưa/nay (`split`), cắt mỗi 2–4 giây,
  âm thanh cho mỗi thứ mới. `checkStage` chặn brief quá 40% bản đồ trước khi dựng. Chi tiết docs/retention-rules.md
  (Sân khấu lịch sử) và docs/comic-history.md.
- **Look `collage` (cắt giấy dán 3D) là mặc định cho video lịch sử dọc** (chủ repo 23/12: "Thêm vào studio", "tôi muốn config chuyển qua full"; `comic.historyLook` trong opuscraft.config.json). `make-comic.sh` tự chuyển sang `make-collage.sh`. **Cần ảnh cho mỗi nhịp:** thiếu thì in prompt và dừng, đưa prompt cho chủ repo, không thay bằng hình vẽ code. Chi tiết [docs/collage.md](../collage.md). Muốn kiểu cũ thì ghi `"comic": {"look": "page"}`.
- **Góc máy và cỡ cảnh của phim vẽ (chủ repo 24/12: "góc cam các kiểu thì sao"):** `tools/stage-brief.mjs` tự cắt
  mỗi nhịp thành các cú máy (`camera.shots`, chọn trong `tools/shot-list.mjs`): toàn, trung, cận mặt, đặc tả, lia sang
  người kia, lia từ chân lên mặt, nghiêng máy ở cú ngoặt; cận mặt ngay sau thẻ mở đầu, không lặp một khung hai lần liền.
  `tools/comic-history/shots.py` tính khung để thẻ chữ và mặt người nói không bị cắt. Brief viết tay muốn có thì ghi
  `camera.shots`; không ghi thì giữ một khung như cũ. Phim vẽ là 2D nên không có góc từ trên xuống hay dưới lên: cần thì
  dựng cảnh 3D (docs/scene3d.md). Khuôn cắt giấy có góc máy riêng (docs/collage.md). Xem khung xem trước trước khi dựng đủ.
- Look `page` (mặc định từ 18/12 tới 23/12). Brief dùng look này nên có 2 nhân vật cãi nhau bằng `bubble` (1–3 từ, mỗi lúc một bong bóng) và cao trào `stack` khi đất đổi chủ nhiều lần. Muốn look cũ thì ghi `"look": "paper"`.
- Look `page` (18/12, chủ repo: "thử sử dụng lemo comic-history cho video lịch sử"): giống phim mẫu Lemo, nhân vật to 1,3×, cãi nhau bằng bong bóng thoại (`bubble`), cao trào đất chồng lớp (`stack`). Mẫu: `examples/comic-history/pheasant-island-page.json` (QA 12/12).
- Hình chọn bằng `comic.look`: `paper` (mặc định, bản đồ giấy) hoặc `kinetic` (chữ động + đồ hoạ thông tin trên nền màu phẳng, cho chủ đề khoa học/con số không cần bản đồ; `tools/comic-history/kinetic.py`, nhạc hợp là `pulse`). Chủ repo muốn thử style khác ngoài lịch sử (16/12); video đầu: `examples/comic-history/paper-fold-moon.json`.
- `comic.look` `3d`: cùng phim gấp giấy nhưng dựng cảnh 3D thật bằng Blender (`tools/comic-history/fold3d.py`), chữ và số ghép lên trên. Chậm: ~4 giây/khung trên CPU, một Short ~1,5 giờ. Chủ repo hỏi sao không làm 3D (16/12); ví dụ `examples/comic-history/paper-fold-moon-3d.json`. Mặc định vẫn là `paper`.
- **`history`** (mặc định, lịch sử và địa lý): kể theo kênh lịch sử (OverSimplified, GeoGlobeTales).
  Mở bằng một người đang gặp chuyện (cảnh vẽ, không phải bản đồ), chưa nói kết quả, 4–6 nhịp leo thang, twist ở 45–85%,
  kết bằng chi tiết mới ≤12 từ, 43–65 giây (130–200 từ). Sự thật trước hết; cảm xúc chỉ sau khi sự thật đã rõ.
- **`story`** (truyện hư cấu): kể theo phong cách "Ở cái làng này". Hook nói tiền đề như sự thật, tới giây 5 có một người vướng vào nó,
  một tiền đề mỗi video (`premise`), ví dụ nhỏ trước (`"story": "proof"`), rồi một con người chịu
  hậu quả (`"story": "human"`), hài trước cảm xúc sau, kết bằng câu cảm xúc ≤12 từ, dàn nhân vật
  quay lại, 43 giây đến 3 phút. Không sao chép làng, nhân vật hay luật của kênh khác.
- **Tờ nhân vật: cắt thẳng ở khớp** (vai, khuỷu, hông), không bo tròn hay vẽ thừa quá khớp, để nối vào
  tay không dài ra; prompt trong `sheets.py` và guide đã ghi rõ độ dài từng mảnh.
- **Cổng tay nghề (chủ repo 23/12: "chất lượng phim thế nào phải tốt hơn hiện tại chứ", "tại sao ban đầu tạo không
  chăm chút ngay từ đầu xiết chặt luôn"):** làm kỹ ngay từ bản đầu, không chờ chủ repo chê. `tools/brief-gate.mjs` chặn
  brief mới khi: có nhịp không gì chuyển động; cú lật chỉ có chữ đóng dấu mà không có hành động; dưới 3 lần nhân vật cỡ lớn
  (`size` >= 600 hoặc `close`); dấu đóng cỡ dưới 72, bong bóng dưới 68. Mức: retention-rules.json `craft`.
  Chuyển động có sẵn: `move` (đi, chạy), `then` (đổi động tác: `worry`, `run`, `shock`...), `surge` (sóng quét), `spray`
  (văng), `drip` (nhỏ giọt), `breach` (tường vỡ). Nhân vật tự chớp mắt, thở, mấp máy môi khi có bong bóng.
- **Có sẵn trong bộ dựng, brief không phải xin (chủ repo 23/12: "lần sau render phải tốt luôn từ khâu đầu"):** tay
  chân cong mềm, gối gập khi đi, đổi chân trụ, tay vung theo lời; sóng cuộn tiếp sau khi ập tới; cảnh phố ngoài trời
  (từ hai nhà) tự có người qua lại mặc đồ của hai phe (`comic.extras: false` để tắt, khi đó brief phải tự thêm người);
  cảnh đang có sóng, tường vỡ hay văng thì không có người qua lại; thẻ cũ biến mất khi thẻ mới chiếm chỗ.
- **So với video trước khi giao (cùng lời chủ repo):** ghép khung của video mới cạnh video lịch sử gần nhất (mặt, chuyển
  động, cỡ chữ); không hơn rõ thì sửa tiếp. Gửi kèm tấm so sánh và nói rõ còn yếu gì.
- **comic-history (bản đồ giấy):** `bash make-comic.sh <brief.json> [out.mp4]`. Chi tiết:
  [docs/comic-history.md](../comic-history.md). Ví dụ: `examples/comic-history/`
  (Waterloo, Cannae, Hastings, Midway, đều có nhân vật).
- **Nhân vật rối giấy:** mỗi phe một tờ ảnh nền `#00FF00`, đặt tên `A.png`, `B.png`, `C.png`
  theo mã phe trong brief, chạy với `PUPPET_SHEETS=<thư mục>`. Cách vẽ và prompt mẫu:
  [docs/puppet-sheet-guide.md](../puppet-sheet-guide.md). Mũ sắt hở mặt được hỗ trợ.
- **Bước Gemini:** `sheets.py` đọc `GEMINI_API_KEY` (hoặc `GOOGLE_API_KEY`) từ môi trường. Gói
  miễn phí có hạn mức 0 cho model vẽ ảnh (lỗi 429), cần bật billing; chủ repo đang chọn tự vẽ
  tờ nhân vật và gửi ảnh.
- **Phim vẽ từ đề tài dùng `node tools/write-drawn.mjs`** (chủ repo 24/12: model yếu cũng phải ra chất lượng): model chỉ viết truyện, code dàn cảnh. Kho hình không kể được truyện thì dừng, không dựng bản thiếu. Chi tiết docs/deepseek.md.
