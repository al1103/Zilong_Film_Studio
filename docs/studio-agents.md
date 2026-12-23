# Studio nhiều agent: một agent, một việc

Chủ repo 18/12: "đọc và setting vào repo luôn luôn chia việc cho agent", kèm bản prompt studio nhiều agent
(một đạo diễn điều phối, agent A0–A10, cổng đạt/trượt, hồ sơ theo thể loại, dòng 2D và 3D). Trang này là cách
bản prompt đó chạy trong repo: agent nào làm gì, dùng công cụ nào của repo, giao file gì cho ai, và chỗ nào luật
repo thắng bản prompt.

Mọi dự án video đi qua đạo diễn và được chia cho agent. Không phiên nào tự làm trọn một video một mình.

## Ai làm gì

| Cổng | Agent (`.claude/agents/`) | Đầu vào | Đầu ra trong thư mục dự án | Công cụ repo chính |
|---|---|---|---|---|
| nhận dự án | `studio-director` | đề tài hoặc brief | `studio.json`, `studio.md` | `tools/studio.mjs` |
| A0 | `studio-a0-facts` | đề tài | `<tên>.facts.md` | web, `flatcast.py --check` |
| A1 | `studio-a1-reference` | hồ sơ, video mẫu | `reference.md` | `retention-rules.json`, `docs/references/`, ffprobe, ebur128 |
| A2 | `studio-a2-script` | A0, A1 | `<tên>.json` (brief) | `title-to-brief`, `retention-rules.mjs`, `series-check`, `review-script`, `variety-check --pick` |
| A3 | `studio-a3-characters` | brief | `characters.md` + trường nhân vật | `flatcast.py`, `sheets.py` (prompt), `figure.py`, `walker3d.py`, R6 |
| A4 | `studio-a4-sets` | brief, A3 | `sets.md` + trường cảnh | `checkStage`, `body-subjects.json` |
| A5 | `studio-a5-storyboard` | brief, A3, A4 | `storyboard.md` + `see`, camera, sự kiện | `checkVisual`, `checkOpening`, `checkLook`, `checkCamera` |
| A6 | `studio-a6-captions` | A5 | `captions.md` | `narration.*` trong config, `narrate-brief.mjs` (chỉ căn nhịp) |
| A7 | `studio-a7-sound` | A5, A6 | `sound.md` | `comic.music`, `habit.sound`, ebur128, `qa-video` |
| A8 | `studio-a8-render` | A3–A7 | video + `render.md` | `make-comic.sh`, `make-habit.sh`, `make-roblox.sh`, `frame-quality.py`, `qa-video` |
| A9 | `studio-a9-packaging` | A8 | `<tên>.kit.md`, 3 thumbnail, `.policy.md` | `kit.py`, `policy-check.mjs` |
| A10 | `studio-a10-qc` | A8, A9, A0 | `qc.md` | đọc `video-reviewer` + `video-approver`, so số với facts |

Hai agent chấm có từ PR #67 được dùng lại ở cổng, không nhân bản: `video-reviewer` chấm 10 mục (≥ 8 mỗi mục),
`video-approver` kiểm 7 cổng cứng và ghi `approval.md`. Cổng A8: cả hai DUYỆT bản xem trước rồi mới dựng bản đầy
đủ (`approval-check.mjs` khớp mã băm). Cổng A10: cả hai trên bản cuối, cộng A10 ký.

```
nhận dự án ─┬─ A0 sự thật ─┐
            └─ A1 đo mẫu ──┴─ A2 brief ─ A3 nhân vật ─ A4 bối cảnh ─ A5 storyboard ─ A6 chữ/.srt ─ A7 âm thanh
                                                                                                        │
     A10 ký ◄─ A9 kit ◄─ A8 bản đầy đủ ◄─ video-approver DUYỆT ◄─ video-reviewer ◄─ A8 bản xem trước ◄──┘
```

A0 và A1 chạy song song. A2 chờ cả hai (lịch sử: A2 không viết khi A0 chưa đạt).

## Cách chạy

Phiên chính là đạo diễn: nó mở sổ, gọi agent bằng công cụ Agent (`subagent_type` là tên agent), soát cổng
và ghi sổ. Subagent không gọi được subagent, nên agent `studio-director` chỉ dùng khi muốn một lượt soát cổng độc
lập (nhận dự án, hoặc kết luận một cổng), còn việc gọi agent luôn do phiên chính.

```bash
node tools/studio.mjs profiles                                    # các hồ sơ thể loại
node tools/studio.mjs intake /mnt/project-files/out/studio/<tên> --genre history --title "..."
node tools/studio.mjs next  /mnt/project-files/out/studio/<tên>   # agent chạy được ngay + checklist
node tools/studio.mjs prompt /mnt/project-files/out/studio/<tên> A1  # đề bài trọn vẹn, khi công cụ không gọi agent theo tên
node tools/studio.mjs gate  /mnt/project-files/out/studio/<tên> A1 pass \
  --done "..." --measure "..." --blocked "không"
node tools/studio.mjs gate  ... A10 fail --to A5 --done "..." --measure "..." --blocked "..."
node tools/studio.mjs decide ... "Chủ repo chọn số 38 phút"      # quyết định không bàn lại
```

Thư mục dự án mặc định `/mnt/project-files/out/studio/<tên>/` (còn qua các phiên); máy khác thì
`out/studio/<tên>/` (không lên git). `studio.json` là sổ máy đọc, `studio.md` là bản người đọc: hồ sơ, chiều
hình, cổng nào đạt, báo cáo 3 dòng sau mỗi cổng, quyết định của chủ repo.

## Cổng: đạt hay trượt

Checklist chung của mỗi cổng ở `gates` trong `shotcraft/studio-profiles.json`, checklist riêng của thể loại ở
`profiles.<id>.checks`. `node tools/studio.mjs next` in cả hai. Một dòng trượt là TRƯỢT.

- **Báo cáo 3 dòng** sau mỗi cổng: Xong / Số đo / Vướng. Sổ từ chối báo cáo thiếu dòng.
- **Trượt thì trả về đúng agent** (`--to`). Agent đó và mọi agent sau nó mở lại, vì đầu vào của họ đổi.
- **Không ai sửa bài của người khác.** Đạo diễn, `video-reviewer`, `video-approver` và A10 chỉ viết báo cáo; agent
  chịu lỗi sửa file của chính nó. Vòng sửa 3 lần của `video-approver` cũng theo luật này: người duyệt ghi lỗi,
  agent sở hữu sửa, rồi chấm lại.
- **Quá 3 vòng ở một agent** (`studio.maxFixRounds`) thì đạo diễn tự quyết (chủ repo 18/12: "tự suy nghĩ cái nào
  hơn thay vì hỏi tôi"; `studio.afterMaxRounds: "director"`): sổ ghi "Đạo diễn tự quyết", đạo diễn chọn cách sửa tốt
  nhất (đổi hướng, đổi phương án, bỏ chi tiết gây lỗi), ghi bằng `node tools/studio.mjs decide <thư mục> "..."` rồi
  chạy lại agent đó. Không hạ ngưỡng chấm để qua. Đặt `afterMaxRounds: "owner"` thì quay về hỏi chủ repo.
- **Tự dựng không chờ** (chủ repo 18/12: "tự duyệt chọn phương án tốt nhất trong đống và render không cần sự can
  thiệp của tôi"): khi `video-approver` DUYỆT, A8 dựng bản đầy đủ ngay (kể cả 3D lâu), A10 kiểm, rồi đạo diễn push và
  merge khi CI qua.

## Ai sở hữu trường nào trong brief

Brief JSON là một file chung, nên mỗi agent chỉ viết các trường của mình:

| Agent | Trường |
|---|---|
| A2 | `name`, `title`, `genre`, lời/chữ của beat hoặc shot, hook, tiền đề, vai beat, `day`/`milestone`/`step`/`ask`/`tone`, `habit.format` |
| A3 | `comic.characters`, `comic.sides.*.puppet`, `comic.cast`, nhân vật và `gait` |
| A4 | `comic.panels`, cảnh kinetic, `scene`/`subject` của shot, `set` (Roblox) |
| A5 | `see`, camera/`path`, thời điểm và thứ tự shot, sự kiện hình, `comic.hook`, HUD |
| A7 | `comic.music`, `habit.sound`, sự kiện tiếng |
| A9 | `publish.*` |

A6 không sửa brief (lời là của A2); nó soát `.srt` khớp nhịp. A8 không sửa brief; nó chỉ đặt tham số dựng.

## Hồ sơ thể loại

Một dự án nạp đúng một hồ sơ; không trộn luật của thể loại này vào thể loại khác. Bản prompt có 6 thể loại; repo
khớp chúng vào khuôn dựng có sẵn và thêm hai thể loại riêng của repo.

| Hồ sơ | Prompt | `genre` brief | Chiều mặc định / cho phép | Khuôn dựng | A0 |
|---|---|---|---|---|---|
| `history` | 4.2 Short bản đồ | history | 2D / 2D, 3D | `make-comic.sh` (look page) | bắt buộc |
| `story` | 4.1 truyện có cơ chế | story | 2D / 2D, 3D | `make-comic.sh` | khi có sự thật thật |
| `explainer` | 4.3 cơ chế ẩn | explainer | 2D / 2D, 3D | `make-comic.sh` (kinetic) | bắt buộc |
| `longform` | 4.4 phim tài liệu dài | longform | 2D / 2D | `make-comic.sh` | bắt buộc |
| `challenge` | riêng repo | challenge | 2D / 2D | `make-comic.sh` (kinetic.shots) | bắt buộc |
| `habit` | riêng repo (100 ngày) | habit | 3D / 3D | `make-habit.sh` | bắt buộc (số sức khoẻ) |
| `roblox` | 4.5 trailer game | story + `look: roblox` | 3D / 3D | `make-roblox.sh` | khi có sự thật thật |
| `town` | riêng repo ("Ở thị trấn này...") | story + `format: town` | 3D / 3D | `make-blocky.sh` | khi có sự thật thật |
| `counter` | riêng repo (truyện có bộ đếm) | story + `format: counter` | 3D / 3D | `make-blocky.sh` | khi có sự thật thật |
| `product-ad` | 4.6 quảng cáo | chưa có | 2D / 2D, 3D | chưa có | khi có sự thật thật |

Chi tiết từng hồ sơ (khung, độ dài, nhịp, giọng, cấu trúc, đóng gói) ở `shotcraft/studio-profiles.json`; số đo
gốc ở `shotcraft/retention-rules.json` và tài liệu của từng thể loại. `product-ad` chưa có khuôn dựng: nhận dự án
thì sổ ghi ngay "Cần chủ repo quyết".

**Thể loại mới** (4.7): A1 đo ít nhất 3 video mẫu, viết hồ sơ mới cùng khuôn vào `studio-profiles.json`, đạo diễn
soát, rồi mới nhận dự án. Không mượn hồ sơ khác.

## Hai dòng: 2D và 3D

Chọn ở lúc nhận dự án, ghi vào sổ, giữ nguyên cả phim. Không trộn hai chiều trong một cảnh (chữ, HUD và phụ đề
ghép trên cảnh 3D không tính là trộn). Đổi chiều giữa chừng tốn công làm lại thư viện nhân vật
và bối cảnh, nên đạo diễn chỉ đổi khi chiều cũ không thể đạt cổng, và ghi lý do bằng `decide`.

- **2D:** flat vector viền dày (`flatcast.py`), rối giấy, kinetic. Mạnh ở biểu cảm, chữ trong khung, HUD, sửa
  nhanh, dựng rẻ. Cổng riêng: nhân vật nhận ra ở cỡ nhỏ, không nền trống, phụ đề không che mặt.
- **3D:** Blender (walker3d + body3d, fold3d, khối R6). Mạnh ở tỉ lệ, không gian, máy quay. Cổng riêng: tài sản
  nhất quán giữa cảnh, màu phe/nhân vật không lẫn, không đưa ảnh tĩnh đẩy kéo ra làm chuyển động 3D.
- Chủ repo 18/12: truyện kiểu Roblox dựng 3D bằng Blender.

## Chỗ luật repo thắng bản prompt

| Bản prompt | Repo làm | Vì sao |
|---|---|---|
| A6 thu giọng / TTS từng vai | giao bản không lời + `.srt`, giọng máy chỉ căn nhịp | chủ repo tự thu giọng (`narration.noVoiceCut`) |
| A7 trộn nhạc + tiếng động vào bản giao | file giao chỉ có ambience, foley, hard SFX; nhạc là stem riêng `music-stem.wav` | chủ repo 18/12, `delivery` trong `opuscraft.config.json` |
| giọng nam tài liệu tiếng Anh cho Short bản đồ | `.srt` tiếng Anh, chủ repo thu | như trên |
| thumbnail clickbait | thumbnail đúng phim, chữ không lặp tiêu đề | `docs/youtube-policy.md` |
| nhạc có giấy phép cho trailer game | nhạc và tiếng động tự làm bằng code | `docs/rules/youtube.md` |
| A3 vẽ nhân vật | tờ có sẵn hoặc vẽ bằng code (flat, walker, khối R6) cho bản giao; prompt để sẵn trong thư mục dự án | chủ repo 18/12: dựng không chờ chủ repo |
| A8 giấu 5 chữ vàng, A9 trò chơi chữ | chỉ cho hồ sơ truyện trẻ em khi brief muốn | không phải luật chung của kênh |
| A1 tải video mẫu | hồ sơ đã đo thì dùng số đã lưu; video mới chỉ từ file chủ repo đưa | không tải lại, tôn trọng quyền |
| ~3 s mỗi đổi hình | theo hồ sơ: habit ~0,85 s, challenge 1–2 s, lịch sử 2–4 s | đo từ video mẫu của từng thể loại |

Luật nội dung chung vẫn ở `docs/retention-rules.md`, chính sách ở `docs/youtube-policy.md`, ngưỡng chấm ở
`docs/output-rubric.md`.

## Việc vẫn là của chủ repo

Chỉ những việc này (chủ repo 18/12): tải lên YouTube (kể cả chọn AI use và Made for kids), mọi việc tốn tiền (kể cả
chạy GitHub Actions khi chủ repo chưa bảo), đổi tài khoản hay bảo mật, và xoá không lấy lại được. Mọi lựa chọn sáng
tạo và kỹ thuật khác, kể cả sau 3 vòng sửa, đạo diễn tự quyết.

## Chi phí

Dựng 3D Blender chậm (fold3d ~4 s/khung, một Short ~1,5 giờ; Roblox ~10 s/khung ở 720p). Vì vậy: bản xem trước
một khung mỗi shot, chỉ dựng đầy đủ sau `video-approver` DUYỆT, một video 3D đầy đủ một lúc mỗi phiên, A8 ghi
thời gian dựng vào `render.md`.

## Chạy thử 18/12

Dự án nhỏ "80 Went to War. Did 81 Come Back?" (Liechtenstein 1866, hồ sơ history, 2D) qua nhận dự án, A0 và A1
song song, rồi A2. A0 mở 15 nguồn, ghi chuyện "81 người về" là truyền thuyết và cấm nói tên người thứ 81; A1 lấy số
từ hồ sơ đã đo, không tải video, và báo ba phim page gần nhất đều mở bằng puppet + bubble và cao trào `stack`; A2 vì
vậy mở bằng `counter` và đổi khuôn tiêu đề. Luật máy (`checkBriefRetention`, `checkStage`, `checkVisual`,
`checkOpening`, `flatcast.py --check`, `series-check`) đều qua. Bài học đã ghi vào luồng: A2 điền trường hình dạng
giữ chỗ để luật máy chạy được và ghi rõ trường nào A3/A4/A5 phải thay.
