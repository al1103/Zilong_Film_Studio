# CLAUDE.md: ghi nhớ cho mọi phiên Claude làm việc với repo này

Repo dựng video bằng code (Remotion, Blender, ffmpeg). File này gom những điều chủ repo đã
dặn để không phải nhắc lại. Chi tiết kỹ thuật nằm ở các tài liệu được liên kết, đừng chép lại.

## Cách làm việc

- **Trả lời bằng tiếng Việt**, ngắn gọn, thực tế.
- **Làm xong thì tự push và tự merge**, không cần hỏi lại.
- **Tự quyết, tự duyệt, tự dựng (chủ repo 18/12: "tự suy nghĩ cái nào hơn thay vì hỏi tôi", "tự duyệt chọn phương án
  tốt nhất trong đống và render không cần sự can thiệp của tôi"):** agent tự chọn hướng kể, nhân vật, phương án, cách
  sửa; duyệt qua `video-reviewer` + `video-approver`; dựng bản đầy đủ (kể cả 3D lâu) và merge vào main khi CI và
  approver qua, không hỏi chủ repo. Quá 3 vòng TỪ CHỐI thì đạo diễn tự chọn cách sửa tốt nhất và đi tiếp
  (`studio.afterMaxRounds: "director"`), không hạ ngưỡng chấm. **Vẫn hỏi chủ repo chỉ khi:** tải lên YouTube, việc tốn
  tiền (kể cả chạy GitHub Actions khi chưa bảo), đổi tài khoản hay bảo mật, xoá không lấy lại được.
- **Mọi quy tắc, cài đặt và quyết định mới thì tự lưu vào git ngay** (chủ repo 18/12: "lưu hết vào git sau không cần
  nhắc lại"): ghi vào file này hoặc tài liệu liên quan, config vào `opuscraft.config.json`, rồi push và merge
  trong cùng lượt làm, không chờ được nhắc. Video vẫn không bao giờ lên git.
- **Vẽ lịch sử thì tra cứu trên mạng trước khi vẽ** (chủ repo 18/12: "mỗi lần vẽ về lịch sử thì phải tìm hiểu
  thông tin trên mạng trước khi vẽ"): tra người thật, trang phục, nơi chốn và sự kiện đúng năm, rồi ghi nguồn
  (`figures.json`, `tools/comic-history/outfit-sources.json`, `puppet.flat.sources` trong brief). Kiểm bằng
  `flatcast.py --check BRIEF`; `make-comic.sh` dừng nếu thiếu nguồn. Áp dụng cả video hằng ngày.
- **Cài đặt nào chủ repo đã chọn thì lưu thành mặc định trong repo** (`opuscraft.config.json`,
  README mục "Cấu hình chất lượng mặc định"), để lần sau không phải dặn lại.
- **Video đầu ra phải đạt tối thiểu 8/10** theo [docs/output-rubric.md](docs/output-rubric.md);
  `node tools/qa-video.mjs` chấm tự động và báo lỗi khi một mục dưới 8.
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
- **Nhân vật lịch sử đúng người, đúng thời (chủ repo 18/12: "vẽ nhân vật đẹp hơn ... dính liền với thực tế
  trong câu truyện"):** mỗi phe mặc đồ của thời và nơi trong câu chuyện, chọn trong `puppet.flat`:
  `outfit` (21 bộ: baroque-noble, tricorne-soldier, hessian-grenadier, napoleonic, roman, medieval, viking, king, queen,
  townsfolk-1518, townswoman-1518, ww1...; mũ thêm `mitre`, `veil`)
  hoặc `figure` cho người nổi tiếng đã mất từ lâu (`tools/comic-history/figures.json`: louis-xiv, philip-iv,
  napoleon, washington, lincoln, julius-caesar, queen-victoria, henry-viii), nhận ra qua trang phục, tóc, mũ,
  không vẽ chân dung. Khi viết brief lịch sử: câu chuyện có vua/tướng có thật thì dùng `figure`, còn lại
  dùng `outfit` của quân/dân phe đó năm đó. Xem tất cả: `python3 tools/comic-history/flatcast.py --gallery <thư mục>`.
- **Lịch sử bớt bản đồ (chủ repo 18/12: "mỗi bản đồ và mũi tên không gây hứng thú giữ chân người xem"):** bản đồ
  chỉ là mỏ neo ngắn; phần lớn video ở cảnh vẽ (tường, tàu, trại...), một người sống trong hậu quả (puppet
  `close`), đồ vật cận cảnh (`prop`), số đếm chạy (`counter`), chia đôi thì xưa/nay (`split`), cắt mỗi 2–4 giây,
  âm thanh cho mỗi thứ mới. `checkStage` chặn brief quá 40% bản đồ trước khi dựng. Chi tiết docs/retention-rules.md
  (Sân khấu lịch sử) và docs/comic-history.md.
- **Kể cuốn hút nhất, tò mò từ khung đầu, hình đẹp nhất** cho mọi video (chủ repo 17/12): mở bằng câu hỏi
  hoặc kết quả, leo thang, twist mạnh, khung cuối khớp khung đầu. Chi tiết docs/retention-rules.md.
- **Gợi ý nâng cấp: con gợi ý đề xuất, con chính tự quyết** (chủ repo 17/12 và 18/12: "sau sẽ là 1 con gợi ý nâng cấp
  và con chính sẽ quyết định thay tôi đẩy config này lên git ko đẩy video lên"): mỗi video chạy
  `node tools/suggest-upgrades.mjs <brief> --write <brief>.review.md`, tự làm các mục "Chọn", lưu thành config mặc định,
  test, push và merge không hỏi. **Không bao giờ đẩy video lên git** (`.gitignore` chặn `*.mp4`). Báo chủ repo một dòng
  đã chọn gì. Mục cần ảnh mới vẫn gửi prompt trước.
- **Video 100 ngày: 5 nâng cấp mặc định (18/12):** tiếng bước chân theo ngày, đồng hồ 11:00 đếm ngược, chia đôi màn
  hình ở đoạn kết, hạt sáng vàng vào ngực, trời đổi theo tiến độ. Tắt từng cái bằng `habit.upgrades`. Chi tiết docs/habit.md.
  Con chính tự chọn thêm 3 cái từ con gợi ý (18/12): hơi thở theo ngày (`breath`), ngắt nhạc một phách trước ngày 100
  (`drop`), bóng mờ ngày 1 đi sau nhân vật ngày 100 (`ghost`).
- **Mỗi video 100 ngày một âm thanh và một khuôn dựng riêng (chủ repo 18/12: "mỗi 1 video âm thanh khác nhau và format
  làm khác nhau của 100day"):** brief 100 ngày ghi `habit.sound` (drive, halftime, strings, clock, tribal, synthwave:
  nhạc, tiếng ngày mới, tiếng cắt cảnh, cách kết, tiếng tim, mặt đường bước chân, tempo) và `habit.format` (rewind,
  versus, checkpoints, inside-out, myth: cách mở, cấu trúc giữa, cách kết, HUD/chữ/chuyển cảnh), danh sách ở
  `shotcraft/habit-formats.json`. Chọn bằng `node tools/variety-check.mjs --pick`; variety-check chặn trước Blender khi
  âm thanh trùng 3 video gần nhất, khuôn trùng 2 video gần nhất hoặc shot list không theo khuôn. Không ghi `habit.bpm`
  (tempo theo bộ âm thanh). Video cũ không dựng lại (chủ repo 18/12: "config vào repo chứ không dựng lại video").
  Chi tiết docs/habit.md.
- **Luôn chia việc cho agent (chủ repo 18/12: "đọc và setting vào repo luôn luôn chia việc cho agent"; 21/12: "bất kì dùng model nào cũng phải qua bộ studio đó"):** bất kể model nào (Claude, WorkBuddy, Codex, model khác), mọi dự án video đi qua đạo diễn điều phối và được chia cho agent A0–A10, một agent một việc, cổng đạt/trượt giữa các khâu,
  báo 3 dòng sau mỗi cổng. Phiên chính là đạo diễn: mở sổ `node tools/studio.mjs intake <thư mục> --genre|--brief`,
  gọi agent `studio-a0-facts` … `studio-a10-qc` bằng công cụ Agent (A0 và A1 song song), ghi cổng bằng
  `tools/studio.mjs gate`. Cổng A8 và A10 dùng `video-reviewer` + `video-approver`. Không agent nào sửa bài của
  agent khác; trượt thì trả về đúng agent, quá 3 vòng thì đạo diễn tự chọn cách sửa tốt nhất và đi tiếp. Hồ sơ thể loại và chiều 2D/3D:
  `shotcraft/studio-profiles.json`. Chi tiết: [docs/studio-agents.md](docs/studio-agents.md).
- **Tự quyết, tự duyệt, tự dựng (chủ repo 18/12: "tự suy nghĩ cái nào hơn thay vì hỏi tôi", "tự duyệt chọn phương án
  tốt nhất trong đống và render không cần sự can thiệp của tôi"):** tự chọn phương án tốt hơn (mạch truyện, nhân vật,
  cách dựng, dựng đủ), báo chủ repo một dòng đã chọn gì và vì sao; ảnh duyệt do `video-reviewer` chấm và `video-approver`
  duyệt, không chờ chủ repo; gộp vào main khi test xanh và hai agent đạt. Vẫn hỏi chủ repo trước khi tải lên YouTube, việc
  tốn tiền, đổi tài khoản/bảo mật và xoá không lấy lại được.
- **Bản giao truyện khối (Roblox) (chủ repo 18/12):** mỗi video một bản `<tên>-no-voice.mp4` **không lời và không nhạc**,
  âm thanh chỉ gồm tiếng nền (ambience), tiếng động tay chân (foley) và hiệu ứng (hard SFX), kèm `.srt`; chủ repo tự lồng
  tiếng sau. Mặc định `blocky.music: false` trong `opuscraft.config.json` (`--music` để bật lại cho một lần).
- **Không bao giờ để API key trong chat, trong repo hay trong log.** Key chỉ đọc từ biến môi
  trường hoặc secret của repo. Không xin key qua chat.

## Chính sách YouTube (chủ repo 18/12: "đọc chính sách của youtube để sau không bị dính")

Chi tiết và checklist: [docs/youtube-policy.md](docs/youtube-policy.md). `node tools/policy-check.mjs <video.mp4>`
chấm kit (make-habit.sh, make-comic.sh tự chạy, ghi `<tên>.policy.md`, dừng khi FAIL). Những điều phải giữ:
- **Không sản xuất hàng loạt:** mỗi video một ý, góc kể, cảnh mở, twist riêng; không lặp mạch "suýt bỏ ngày 40"
  ở mọi video 100 ngày; nhạc khác nhau giữa các video (`habit.music` tự chọn theo tên brief, xen kẽ `comic.music`).
- **Hình 100 ngày không lặp (chủ repo 18/12: "100 day nó giống đang bị lặp lại về hình ảnh cơ và máu"):** cảnh 3D
  bên trong cơ thể theo đúng thói quen (`shotcraft/body-subjects.json`: chạy bộ = phổi, cầu thang = đầu gối, ngủ = não...),
  màu ngày 100 riêng cho mỗi loại, đường quay `path` đổi nhau; `tools/variety-check.mjs` chặn trước Blender brief giống
  6 video gần nhất. Chi tiết docs/habit.md.
- **Cho thấy thói quen tác động thế nào (chủ repo 18/12: "làm điều đó nó tác động kiểu gì tới bộ phận đó"):** mỗi
  cảnh 3D của video 100 ngày cho thấy cơ chế (tim đẩy nhiều máu hơn mỗi nhịp, phổi thở chậm sâu hơn, dịch khớp ép
  ra thấm vào sụn gối, tải chạy dọc xương) và có dòng `how` ngắn (≤ 6 từ) có nguồn trong `.facts.md`;
  `tools/variety-check.mjs` chặn trước Blender khi thiếu. Chi tiết docs/habit.md.
- **Công bố AI:** kit ghi câu trả lời cho mục AI use (hoạt hình vẽ bằng code: No). Có ảnh/video AI trông thật về
  người, nơi, sự kiện thật thì đặt `publish.realistic: true` để kit ghi Yes.
- **Sức khoẻ:** mọi số có trong `.facts.md` (kể cả số tự tính), không hứa chữa/bảo đảm, không xưng bác sĩ,
  mô tả có "not medical advice", cận cảnh cơ thể không máu me.
- **Lịch sử:** năm và nơi nằm trên màn hình; không cảnh máu, xác, tra tấn; thumbnail không chữ bạo lực.
- **Tiêu đề/thumbnail đúng với phim**, không clickbait; nhạc và tiếng động tự làm bằng code, không nhạc thương mại.
- Không đăng bản giọng máy (`-narrated-reference.mp4`); chủ repo tự chọn AI use, Made for kids: No khi tải lên.

## Đầu ra mặc định của mỗi video

- **File giao (chủ repo 18/12: "video xuất ra gồm 1 bản video không có tiếng chỉ có âm thanh Ambience, Foley, Hard SFX
  và srt, tôi tự lồng tiếng sau"):** mỗi video giao **một** bản không lời, âm thanh chỉ có ambience (nền nơi chốn),
  foley (bước chân, giấy, hơi thở, tim) và hard SFX (cú đập, whoosh, riser), **không nhạc**, kèm `.srt`. Chủ repo
  **tự thu giọng** theo `.srt`. Config: `delivery` trong `opuscraft.config.json` (`audio: ["ambience","foley","sfx"]`,
  đọc qua `node tools/quality-config.mjs delivery.music`); `make-comic.sh` (bản `<tên>-no-voice.mp4`, `parts.sh`),
  `make-habit.sh` (`sfx.wav` của `habit.py`) và `make-roblox.sh` (`audio.py --no-music`) đều đọc nó. Nhạc vẫn làm
  (`comic.music`, `habit.sound`) nhưng chỉ nằm riêng ở `<work>/music-stem.wav` (`delivery.musicStem`), không bao giờ
  trong file giao. `DELIVER_MUSIC=1` đưa nhạc lại cho một lần chạy; `NO_VOICE=0` bỏ bản không lời của comic-history.
  Pipeline mới (blocky, blink...) cũng đọc `delivery.music` khi trộn.
- Nhạc nền chọn bằng `comic.music`: `march` (mặc định, hành khúc vui), `mystery` (trầm, bí ẩn, cho chủ đề tò mò) hoặc `pulse` (nhạc điện tử sáng, cho look kinetic). User chọn làm kiểu nhạc mới bằng code (16/12); đổi nhạc chỉ cần trộn lại âm thanh, không dựng lại hình.
- **Look `page` là mặc định cho video lịch sử** (18/12, chủ repo chọn "Dùng page mặc định"; `comic.historyLook` trong opuscraft.config.json). Brief lịch sử mới nên có 2 nhân vật cãi nhau bằng `bubble` (1–3 từ, mỗi lúc một bong bóng) và cao trào `stack` khi đất đổi chủ nhiều lần. Muốn look cũ thì ghi `"look": "paper"`.
- Look `page` (18/12, chủ repo: "thử sử dụng lemo comic-history cho video lịch sử"): giống phim mẫu Lemo, nhân vật to 1,3×, cãi nhau bằng bong bóng thoại (`bubble`), cao trào đất chồng lớp (`stack`). Mẫu: `examples/comic-history/pheasant-island-page.json` (QA 12/12).
- Hình chọn bằng `comic.look`: `paper` (mặc định, bản đồ giấy) hoặc `kinetic` (chữ động + đồ hoạ thông tin trên nền màu phẳng, cho chủ đề khoa học/con số không cần bản đồ; `tools/comic-history/kinetic.py`, nhạc hợp là `pulse`). Chủ repo muốn thử style khác ngoài lịch sử (16/12); video đầu: `examples/comic-history/paper-fold-moon.json`.
- `comic.look` `3d`: cùng phim gấp giấy nhưng dựng cảnh 3D thật bằng Blender (`tools/comic-history/fold3d.py`), chữ và số ghép lên trên. Chậm: ~4 giây/khung trên CPU, một Short ~1,5 giờ. Chủ repo hỏi sao không làm 3D (16/12); ví dụ `examples/comic-history/paper-fold-moon-3d.json`. Mặc định vẫn là `paper`.
- Kèm `.srt`, `.kit.md` (tiêu đề, mô tả, tag) và 3 thumbnail chữ to (`tools/comic-history/kit.py`).
- Bản có giọng máy vẫn được dựng để căn nhịp; phụ đề in trên hình đi theo nhịp đó.

## Quy tắc nội dung

Một bộ quy tắc duy nhất: [docs/retention-rules.md](docs/retention-rules.md), số liệu trong
`shotcraft/retention-rules.json`, kiểm bằng `tools/retention-rules.mjs`, `tools/qa-video.mjs`
và `tools/series-check.mjs`. Viết brief hay chấm video thì đọc file đó, đừng đọc bản phân tích gốc.

**Chia theo thể loại** (trường `genre` của brief, brief writer và QA chọn quy tắc theo nó):

- **`history`** (mặc định, lịch sử và địa lý): kể theo kênh lịch sử (OverSimplified, GeoGlobeTales).
  Hook trong 3 giây, bản đồ chuyển động ngay, 4–6 nhịp leo thang, twist ở 60–75%, kết bằng câu
  chốt ≤12 từ quay về hook, 43–65 giây. Sự thật trước hết; cảm xúc chỉ sau khi sự thật đã rõ.
- **`story`** (truyện hư cấu): kể theo phong cách "Ở cái làng này". Hook nói tiền đề như sự thật,
  một tiền đề mỗi video (`premise`), ví dụ nhỏ trước (`"story": "proof"`), rồi một con người chịu
  hậu quả (`"story": "human"`), hài trước cảm xúc sau, kết bằng câu cảm xúc ≤12 từ, dàn nhân vật
  quay lại, 43 giây đến 3 phút. Không sao chép làng, nhân vật hay luật của kênh khác.
- **`longform`** (phim lịch sử dài 16:9, 5–25 phút): theo [docs/longform.md](docs/longform.md). Brief có
  `"format": "long"`, mỗi beat có `scene` T1–T8 và `act`, dàn nhân vật qua `comic.cast` + `who`, cảnh sân
  khấu (`kind: "scene"`, ảnh nền tuỳ chọn). Vẫn giao bản không lời + `.srt`; nhân vật mới đưa prompt trước;
  kiểm sự thật và ghi chỗ sửa; tư liệu thật chỉ từ file chủ repo đưa kèm giấy phép, không thì vẽ.
  Phim đầu: `examples/longform/emu-war.json` (sự thật đã kiểm: `emu-war.facts.md`).
- **Video dài không có khoảng lặng** (chủ repo, 15/12): mỗi nhịp dài theo lời đọc + ~1 s, giọng mẫu
  ~165–175 từ/phút (chậm hơn Shorts) để tự thu giọng theo `.srt`; màn chiếu lớp học luôn có nội dung;
  QA `silence` trượt nếu lặng quá 3 s giữa hai câu (trừ nhịp `hold`). Chi tiết: docs/longform.md.
- **Giọng mẫu Shorts ~185 từ/phút khi nói** (chủ repo, 16/12: "giọng có nhanh quá không", "lưu config đó lại"):
  `narration.shortTempo: 1.23` trong `opuscraft.config.json` (make-comic.sh đọc từ đó) (trước là 1.36, ~205 từ/phút). Thẻ hình và `.srt`
  canh theo nhịp này để chủ repo tự thu giọng thong thả.
- **Mỗi file giao dưới 100 MB** (chủ repo, 15/12). Phim dài giao cả bản đầy đủ và 2 phần (`parts`):
  phần 1 kết bằng câu nhử, phần 2 mở bằng thẻ "Part 2" + câu hook ≤12 từ.
- **Tờ nhân vật: cắt thẳng ở khớp** (vai, khuỷu, hông), không bo tròn hay vẽ thừa quá khớp, để nối vào
  tay không dài ra; prompt trong `sheets.py` và guide đã ghi rõ độ dài từng mảnh.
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
  ĐĂNG/SỬA. Chạy sau bản xem trước và trước khi đăng. Chi tiết: [docs/video-reviewer.md](docs/video-reviewer.md).
- **Agent tự duyệt** (chủ repo 18/12: "có 1 con agent nữa tự duyệt"): subagent `video-approver`
  (`.claude/agents/video-approver.md`) chạy sau `video-reviewer`, tự kiểm lại 7 cổng cứng (10 mục ≥8, không lỗi chặn,
  khung đủ cỡ, không lặp, nguồn, luật máy), ghi `approval.md` DUYỆT/TỪ CHỐI; TỪ CHỐI thì sửa và chạy lại, tối đa 3
  vòng rồi đạo diễn tự chọn cách sửa tốt nhất (18/12). Thay chủ repo ở bước duyệt mô tả hình, mạch kể và bản xem trước;
  `make-habit.sh` đọc `approval.md` qua `tools/approval-check.mjs` (mã băm khớp khung hiện tại). Vẫn là việc của chủ
  repo: tải lên YouTube, việc tốn tiền, tài khoản/bảo mật, xoá không lấy lại được. Chi tiết: [docs/video-approver.md](docs/video-approver.md).
- **Agent review kịch bản** (chủ repo, 16/12): `node tools/review-script.mjs brief.json --fix out.json`
  chấm kịch bản có giữ chân người xem không, chỉ đúng beat và câu yếu, rồi sửa đúng chỗ đó và chấm lại.
  Tự chạy sau `title-to-brief` và trong `make-comic.sh`; báo cáo `.review.md`; tắt bằng `REVIEW=0`.
- **`explainer`** (khoa học, cơ chế ẩn; chủ repo 17/12 "HỌC HỎI CHO 1 CHỦ ĐỀ KHÁC" kèm bản phân tích
  video thịt gà nuôi cấy): theo [docs/explainer.md](docs/explainer.md). Vật cầm tay ở giây 0
  (`explainer.object`, event `prop`), mỗi beat mở câu hỏi lớn hơn (`ask`), 3–5 bước đánh số (`step`,
  thanh bước trên hình), bước cuối là twist, một phép thử cạnh nhau (`test`, event `versus`), kết quay về
  vật. Chỉ học cấu trúc, không chép nhân vật/thương hiệu/câu chốt kênh mẫu; phụ đề cháy vẫn giữ. Mặc định
  khác không đổi. Video đầu: `examples/comic-history/gps-einstein.json` (look kinetic, nhạc pulse).
- **`challenge`** (thử thách N ngày; chủ repo 17/12 "học thêm 1 nghách làm video chủ đề 100 ngày" kèm
  bản phân tích kênh 100 ngày): theo [docs/challenge.md](docs/challenge.md). Tùy chọn, mặc định không đổi.
  Hook hứa việc nhỏ có số + số ngày (`challenge.daily`, `days`), HUD DAY x/N và tổng cộng dồn luôn trên
  hình, 2–4 mốc ngày (`milestone`, event `calendar` gạch X), một beat `total`, `tone` tô màu phụ đề,
  twist kiểm tra bằng chứng (event `curve`), kết quay về ngày 1, 30–60 s. Không chép nhân vật que, nhạc,
  tiêu đề kênh mẫu; không hứa thay đổi cơ thể; không làm hàng loạt video thử thách gần giống nhau.
  Video đầu: `examples/comic-history/steps-100-days.json` (look kinetic, nhạc pulse).
  Chủ repo 17/12 "dạng card này không sinh động không thu hút": video thử thách mới dùng cảnh động
  `kinetic.shots` với nhân vật walker vẽ bằng code (`tools/comic-history/figure.py`: phố, bàn chân, nhìn
  xuyên, đường dài, phim cũ, ngày 1 | ngày N), cắt mỗi 1–2 s, card ở slot top. Mẫu:
  `examples/comic-history/steps-100-days-walk.json`. Chỉ đăng một trong hai bản 10,000 steps trên một kênh.
- **Ba loại kẹt view** (chủ repo 17/12 "đọc và làm theo"): theo [docs/view-jail.md](docs/view-jail.md).
  Không chép kịch bản viral, không đăng cùng một kịch bản hai lần trên một kênh (bản 2D và 3D gấp giấy chỉ
  đăng một), giữ nhịp đăng đều; agent review chấm thêm mục `idea` (góc kể có khác các kênh khác không);
  `series-check` báo lời trùng ≥8 từ; mỗi `.facts.md` ghi một dòng "khác ở đâu"; khi view đứng một mức
  thì thử niche bending. Không đưa số liệu quảng cáo của video gốc vào repo.
- **`habit`** (Short 20 giây "N ngày", chữ thay lời đọc; chủ repo 17/12 "sử dụng và làm 1 cái y hệt đươc
  không style khascd đi tí" kèm video mẫu 100 ngày): theo [docs/habit.md](docs/habit.md), dựng bằng
  `bash make-habit.sh <brief>`. 18–30 shot ~0,85 s cắt theo nhạc 140 BPM của mình, 1–4 chữ hoa tô màu theo nghĩa,
  HUD DAY x/N + đồng hồ, cảnh bên trong cơ thể (x-ray, mạch máu, cơ chân, não, biểu đồ) có chuyển động,
  lịch gạch X mỗi mốc, nhạc dừng gắt để lặp. Brief viết tay (shot list). Chủ repo hỏi 17/12 "dopamin thì lên
  não cơ thì tăng": cảnh bên trong phải sinh động, nhưng chữ chỉ ghi điều có nguồn (không ghi "dopamine",
  không hứa cơ to). Video đầu: `examples/comic-history/brisk-walk-11-min-100-days.json`. Tài liệu mẫu:
  `docs/references/ironpep-100-days-shorts/` (chỉ học khuôn; bỏ phần AI trả phí/quảng cáo trong skill đó).
- **Bóc tách video mẫu:** dùng rea-video trên máy chủ repo theo [docs/reference-breakdown.md](docs/reference-breakdown.md);
  kết quả (VIDEO.md, report) bỏ vào `docs/references/` làm tài liệu nền.
- Tạo brief truyện: `node tools/title-to-brief.mjs "<tiêu đề>" --genre story` (giải thích: `--genre explainer`; thử thách N ngày: `--genre challenge`).
- Bản phân tích gốc trong [docs/references/](docs/references/) (OverSimplified, GeoGlobeTales,
  `kenh-shorts-phan-tich.md`, `o-cai-lang-nay-kham-pha.md`, `oversimplified-cach-ve-tranh-chi-tiet.md`,
  `longform/` cho phim dài)
  chỉ là tài liệu nền.

## Trạng thái pipeline

- **comic-history (bản đồ giấy):** `bash make-comic.sh <brief.json> [out.mp4]`. Chi tiết:
  [docs/comic-history.md](docs/comic-history.md). Ví dụ: `examples/comic-history/`
  (Waterloo, Cannae, Hastings, Midway, đều có nhân vật).
- **Nhân vật rối giấy:** mỗi phe một tờ ảnh nền `#00FF00`, đặt tên `A.png`, `B.png`, `C.png`
  theo mã phe trong brief, chạy với `PUPPET_SHEETS=<thư mục>`. Cách vẽ và prompt mẫu:
  [docs/puppet-sheet-guide.md](docs/puppet-sheet-guide.md). Mũ sắt hở mặt được hỗ trợ.
- **Nhân vật đi bộ tự vẽ (challenge):** `WALKER_SHEETS=/mnt/project-files/opuscraft/puppet-sheets/steps-walker`
  khi dựng brief `look: kinetic` có `kinetic.shots`. Xem [docs/challenge.md](docs/challenge.md).
- **Short habit:** `WALKER_SHEETS=/mnt/project-files/opuscraft/puppet-sheets/steps-walker bash make-habit.sh <brief>`
  (~1,5 phút cho 21 s). Không có giọng: mp4 chỉ có ambience, foley, hard SFX (không nhạc, chủ repo 18/12; nhạc ở `music-stem.wav`), .srt là chữ trên màn hình.
  Shot `"scene": "body3d"` là cận cảnh 3D Blender (tim, mạch máu, cơ chân; ngày 1 với ngày 100), xem docs/habit.md.
  Tối ưu 22/12: vẽ khung song song, nhạc chạy song song với khung, preview song song, `grade()` bằng ma trận
  float32, PNG mức 3 — `habit.py` 107 s → 77 s (711 khung, 12 luồng), preview 14 s → 5 s, ảnh ra như cũ (PSNR 50 dB).
- **Mô tả hình trước khi render (17/12, chủ repo):** mỗi shot habit có `"see"` (tả khung hình); `make-habit.sh` render một khung mỗi shot và `tools/review-look.mjs` chấm (code + agent Claude ≥8; không có khoá thì agent `video-approver` ghi `approval.md`, hoặc chủ repo `LOOK_APPROVED=1`) trước bản đầy đủ. Video 100 ngày mặc định 3D (≥3 shot `body3d`), đầu phải gây tò mò, cắt lớp 3D có nhãn bộ phận và so sánh ngày 1/ngày 100, cuối cho thấy cơ thể ngày 100 bằng `"change"` có nguồn (dáng, bước, thở, tim, mạch, sức bền cơ; không chân to). Chi tiết docs/habit.md. Mô tả hình do `video-reviewer` chấm và `video-approver` duyệt trước khi render (18/12), không chờ chủ repo.
- **Video 100 ngày 3D (17/12, chủ repo "dựng 3d", "tất", "lưu hết quy tắc"):** nhân vật 3D Blender theo bản vẽ
  của chủ repo, camera chuyển động mỗi shot, mở bằng tim ngày 100 rồi tua về ngày 1, một cú máy liền xuyên vào
  cơ thể, màu xám lạnh sang vàng ấm, tiếng tim theo ngày, khung cuối khớp khung đầu + câu hỏi. Chi tiết docs/habit.md.
  Code: `tools/comic-history/walker3d.py` (Blender) + `walker3dsprite.py`, `make-habit.sh` tự dựng; QA `checkCamera`.
  Dáng `gait` run/climb và cảnh cầu thang (18/12, video hằng ngày): `jogging-100-days`, `stairs-100-days`.
- **Mạch truyện (17/12, chủ repo "Thêm mục chấm truyện"):** Short challenge/habit qua QA mục `arc` (`checkArc`): nhân vật vật lộn ≥2 lần với một lúc suýt bỏ từ 35%, twist 55–78%, câu cuối lặp từ của hook, mỗi chuỗi cảnh bên trong đi sau cảnh walker (≤3 liền). Viết beat list; `video-reviewer` chấm, `video-approver` duyệt mạch kể trước khi render 3D (18/12, thay bước chờ chủ repo). Mẫu: `examples/comic-history/body-change-100-days.json`.
- **Bước Gemini:** `sheets.py` đọc `GEMINI_API_KEY` (hoặc `GOOGLE_API_KEY`) từ môi trường. Gói
  miễn phí có hạn mức 0 cho model vẽ ảnh (lỗi 429), cần bật billing; chủ repo đang chọn tự vẽ
  tờ nhân vật và gửi ảnh.
- **GitHub Action:** `.github/workflows/comic-history.yml` (chạy tay, input `brief` hoặc
  `brief_json`), dùng secret `GEMINI_API_KEY` của repo do chủ repo tự thêm. Gói tải về có mp4,
  bản không lời, `.srt`, kit, thumbnail và contact sheet.
- **Tiêu đề thành video và Blender:** [docs/title-to-video.md](docs/title-to-video.md),
  [docs/narration.md](docs/narration.md), README mục 1.
- **Làm Roblox (18/12, chủ repo "thêm roblox-ai-skills cho mục làm roblox"):** bộ skill của SyphoDev là git submodule
  ở `roblox/roblox-ai-skills`, ghim một commit; lấy về bằng `git submodule update --init roblox/roblox-ai-skills`.
  Giấy phép riêng: dùng miễn phí, không được bán, chia sẻ phải dẫn link kênh SyphoDev, nên không chép file của họ vào repo.
  Không dùng cookie `ROBLOSECURITY`, chỉ Open Cloud key từ biến môi trường. Chi tiết và việc từng skill làm:
  [docs/roblox.md](docs/roblox.md).
- **Kênh "Every Time I BLINK" (18/12, chủ repo "thêm 1 kênh nũa", chọn "3D Blender"):** kênh truyện thiếu nhi tiếng
  Anh, 16:9, chương 45–90 s, mỗi lần chớp mắt Toby già thêm một tuổi. `bash make-blink.sh examples/blink/blink-ch1.json`
  (dừng ở sheet.jpg chờ duyệt). Nhân vật, tuổi, chỗ đứng: `shotcraft/blink-bible.json`; bộ kiểm `tools/blink/episode.mjs`;
  hồ sơ studio `blink`. Chi tiết: [docs/blink.md](docs/blink.md). Giao (chủ repo 18/12): `<tên>-no-voice.mp4` chỉ có
  ambience + foley + hard SFX, không nhạc, không lời, kèm `<tên>.srt` để chủ repo tự lồng tiếng (`blink.audio` trong
  opuscraft.config.json; `stems/` có 3 lớp tách riêng). Chương 1 là sinh nhật 9 tuổi (đèn flash, pháo giấy, ước nến),
  không dùng mạch bữa sáng + bảng luật để khác truyện Nhà Bin; bố áo len cam gỉ, mũ lưỡi trai xanh than, không kính.
- **Video Roblox 6 s (18/12, chủ repo "làm 1 video 6s bằng roblox"):** `bash make-roblox.sh examples/roblox/last-jump.json`.
  Blender dựng bản xem trước kiểu khối R6 (EEVEE 720p ~10 s/khung, phóng lên 1080×1920), nhạc + SFX bằng code, `.srt`,
  kit, 3 thumbnail; kèm bộ cutscene `.rbxmx` cho Roblox Studio từ cùng spec để quay bản thật. Không logo/tài sản Roblox.
  Chi tiết: [docs/roblox-video.md](docs/roblox-video.md).
- **Truyện kiểu Roblox dựng bằng Blender (18/12, chủ repo "setup cho roblox", "học roblox", "dùng blender để render chứ"):**
  `bash make-blocky.sh <brief>`, dừng ở ảnh duyệt (`preview/` + `sheet.jpg`) tới khi `video-approver` ghi `approval.md` DUYỆT
  (hoặc `LOOK_APPROVED=1`). Hai khuôn dùng chung `tools/blocky` (người khối, mặt, nhịp chữ tiếng Việt theo âm tiết, tiếng nền +
  tiếng động + hiệu ứng, không nhạc, phụ đề từng chữ, kit):
  `format: "town"` "Ở thị trấn này..." Short 9:16 ([docs/town-stories.md](docs/town-stories.md), thị trấn Gạch Hồng, 3 câu hỏi
  luật, 7 nhịp) và `format: "counter"` truyện có bộ đếm 16:9 chia chương ([docs/counter-stories.md](docs/counter-stories.md),
  nhà Bin, HUD + đồng hồ + góc thấp sau mỗi lần cơ chế xảy ra, phụ đề màu theo người nói, chữ vàng giấu). Không chép nhân vật,
  lời, tiêu đề của Gelo hay Skylox (`avoid` trong bible); không logo hay chữ Roblox trong hình, tiêu đề, thumbnail.
  Kit để chủ kênh tự chọn "Made for kids" (COPPA). Mặc định ở `opuscraft.config.json` → `blocky`, `town`, `counter`.
- **Look truyện khối (23/12, chủ repo "render sao cho video sau mạch truyện nào cũng đẹp hơn"):** một chỗ trong
  `tools/blocky/kit.py` → `configure_render` cho cả `town.py` và `house.py`: AgX + `AgX - High Contrast`, exposure 1.2,
  saturation 1.3 (`kit.SAT`), 2 tia bóng + 8 bước, fast GI 0.5, dithering (bản không có AgX tự lùi về Standard 0.75/1.18).
  `town.py` → `set_light` chỉnh lại nắng/chiều/đêm, hồi tưởng `flash` hạ đèn còn 55% cho sepia đọc rõ; `apply` đặt bóng
  chạm đất `contact_shadow` dưới chân người đứng; mặt đường phố được `transform_apply(scale=True)` để có vân gạch.
  `tools/blocky/compose.py` → `finish` chạy trước khi vẽ chữ: unsharp nhẹ + bloom vùng sáng + vignette nhẹ. Chi tiết
  docs/town-stories.md mục "Look".
- **Look chân thực hơn (23/12, chủ repo "render chất lượng chân thực hơn"):** `town` dựng ở 720×1280 (`blocky.town.res`); nắng ngày chiếu ngang (48°,16°,-62°), energy 4.4, lấp 0.45, `sun.angle 4°`
  để có bóng đổ dài và mặt nắng/mặt khuất; `kit.configure_render` bật ray tracing EEVEE Next (SCREEN, nửa phân giải, khử
  nhiễu) + fast GI `GLOBAL_ILLUMINATION` + overscan; kính bóng tối phản chiếu, cột thép metallic, gạch có bump mạch +
  loang cũ, tường `rough>=0.8` có bump thạch cao; `kit.look_at` bật DOF f/1.2 lấy nét vào điểm ngắm; `compose.finish` thêm
  hạt phim 2.8 (trước chữ). Tắt từng phần bằng `LOOK_RT=0`, `LOOK_MAT=0`, `LOOK_DOF=0`, `LOOK_GRAIN=0`. Chi tiết
  docs/town-stories.md mục "Chân thực hơn".
- **Chuyển động mượt + khung khớp nhau (23/12, chủ repo "hành động mượt mà hơn các khung hình khớp nhau hơn"):** dùng chung
  cho `town.py` và `house.py`, nằm trong code dùng chung nên **mọi tập dựng sau đều nhận** (không sửa video nào).
  `blocky.step` 2 → 1 (30 fps, `jobs` 4); `camera_for(..., carry=...)` + `end_state` giữ trạng thái camera cuối của shot trước
  rồi mờ dần trong 1/3 đầu shot → không còn giật về điểm gốc ở điểm cắt; hai shot liền nhau cùng chủ thể giữ trục máy
  (`az`, trừ khi lệch >55°) → match cut; `kit.act` lái bước chân bằng quãng đường đã đi (chân không trượt, dừng mềm), tự quay
  mặt theo hướng đi, dùng đồng hồ tuyệt đối để nhịp không bị bật lại khi cắt; `actor_phase` theo id; đám đông không khai
  báo `look` thì nhìn nhân vật đầu shot. `house.py` cũng có bóng chạm đất. Chi tiết docs/town-stories.md mục "Mượt hơn +
  khung khớp hơn".
- **Truyện khối dựng trên GitHub (18/12, tự quyết vì 30 tập mỗi dạng):** `.github/workflows/blocky-render.yml` dựng song song
  mỗi brief một máy (repo công khai, miễn phí). Chỉ brief có `<brief>.approval.md` ghi "Kết luận: DUYỆT" mới dựng
  (`tools/blocky/queue.mjs`); thêm brief vào `render-queue/blocky.txt` rồi push. Chi tiết docs/town-stories.md.
- **Style reel trên GitHub (18/12, chủ repo "dựng hết sau đó tôi chỉ cầm về trên máy cá nhân"):**
  `.github/workflows/style-reel.yml` (chạy tay) dựng mỗi style Lemo một đoạn 7 s trên máy GitHub, ghép thành
  `style-reel*.mp4` dưới 100 MB + `.srt` chương + `styles.md`, kèm từng đoạn riêng và 8 card shotcraft có code.
  Chi tiết: [docs/style-reel.md](docs/style-reel.md).
- **Shotcraft reel (18/12, chủ repo "tôi muốn dựng hết", chọn "Dùng code gốc"):** `.github/workflows/shotcraft-reel.yml`
  dựng đủ 150 style shotcraft bằng code Remotion gốc của video-shotcraft (Apache 2.0, chép vào `shotcraft/remotion/`,
  1920×1080), chấm % giống video mẫu gốc bằng SSIM. Chi tiết: [docs/shotcraft-reel.md](docs/shotcraft-reel.md).
- **Lemo reel (18/12, chủ repo "vậy còn lemomo thì sao"):** `.github/workflows/lemo-reel.yml` dựng 95 style Lemo-Opuscar
  bằng code demo gốc (MIT, chép vào `shotcraft/lemo-opuscar/original/`, ghi công `NOTICE.md`), chấm % giống phim demo gốc
  và chấm luôn bản preset của style reel. Không nhập `living-screencast`; 3 style cần ảnh Codex trả phí không dựng code gốc.
  Chi tiết: [docs/lemo-reel.md](docs/lemo-reel.md).
- **Môi trường cloud của Claude:** Remotion không render được (tải Chrome bị chặn); Blender và
  ffmpeg chạy được. Một lần chạy GitHub Action comic-history mất khoảng 5 phút.

## Lưu ý khi sửa code

- Đừng sửa `make-comic.sh` khi một lần render đang chạy: bash đọc script dần dần nên lần chạy
  đó sẽ hỏng.
- Không dùng hình người thật, cờ hay biểu tượng chính trị trong phim.
- `npm test` phải xanh trước khi push.
