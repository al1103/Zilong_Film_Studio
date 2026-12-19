# Mục làm Roblox

Bộ skill **Roblox AI Skills** của SyphoDev được thêm vào repo dưới dạng git submodule ở
`roblox/roblox-ai-skills`, ghim vào commit `cf6891a` (10/12/2026). Đây là bộ skill và agent cho
Claude Code để đưa một game Roblox từ ý tưởng tới ra mắt (chủ repo 18/12: "thêm roblox-ai-skills cho mục làm roblox").

- Nguồn: https://github.com/SyphoDev-yt/roblox-ai-skills
- Tác giả: SyphoDev, kênh YouTube https://www.youtube.com/@SyphoDev

Làm video Short kiểu Roblox và bộ cutscene cho Studio: [roblox-video.md](roblox-video.md).

Truyện kiểu Roblox dựng bằng Blender (chủ repo 18/12 "setup cho roblox", "học roblox", "dùng blender để render chứ"),
một bộ dựng chung `bash make-blocky.sh <brief>`:

- [town-stories.md](town-stories.md): "Ở thị trấn này...", Short 9:16 60–100 s, một luật lạ, 7 nhịp, thị trấn Gạch Hồng.
- [counter-stories.md](counter-stories.md): truyện có bộ đếm, 16:9 chia chương, một cơ chế + HUD + thiết bị + tỉ lệ, nhà Bin.

## Lấy về máy

Submodule không tự tải khi clone repo. Chạy một lần:

```
git submodule update --init roblox/roblox-ai-skills
```

Muốn dùng trong Claude Code thì chép `skills/*` vào `~/.claude/skills/` và `agents/*` vào
`~/.claude/agents/` (hoặc chạy `bash install.sh` của bộ skill, sau khi tự đọc qua script). Sau đó gõ
`/roblox-skills-setup` để bộ skill kiểm tra công cụ trên máy và viết `LOCAL.md` cho từng skill.

Cập nhật lên bản mới hơn: vào `roblox/roblox-ai-skills`, `git fetch` rồi `git checkout <commit>`,
đọc lại những gì thay đổi, rồi commit con trỏ submodule mới. Không tự động theo nhánh `main` của họ.

## Giấy phép

Giấy phép riêng của SyphoDev (`LICENSE.txt` trong bộ skill), không phải MIT:

- Được dùng miễn phí, kể cả cho game Roblox thương mại, và được sửa cho mình dùng.
- **Không được bán** bộ skill hay bản sửa, không được đưa vào gói trả phí.
- Nếu chia sẻ miễn phí thì **phải dẫn link về kênh YouTube SyphoDev** làm nguồn (đã ghi ở trên).
- Font Fredoka theo SIL OFL 1.1; một số file tham khảo lấy từ dự án MIT và Apache-2.0, giữ giấy phép
  gốc (`THIRD_PARTY_NOTICES.txt`).
- Công cụ và model bên thứ ba mà skill gọi (Blender, Rojo, Hugging Face, dịch vụ Roblox...) có điều
  khoản riêng, người dùng tự chịu trách nhiệm.

Vì thế repo chỉ giữ con trỏ submodule, **không chép file của họ vào opuscraft**.

## Các skill làm gì

### Chọn ý tưởng

| Skill | Dùng để |
|---|---|
| `roblox-game-ideas` | Quét bảng xếp hạng Roblox, Steam, clip game và meme đang lên, tìm ngách còn sớm, đề xuất ý tưởng có chấm điểm |
| `game-feasibility` | Chấm thẳng tay một ý tưởng game trên 100 điểm, chỉ ra lỗi chết người và cách sửa |
| `roblox-market-research` | Kiểm tra ý tưởng đã có ai làm chưa, đối thủ thật là ai, số liệu lấy trực tiếp từ API của Roblox |

### Làm game

| Skill | Dùng để |
|---|---|
| `create-roblox-game` | Cửa chính: từ một file thiết kế tới game chơi được, đi qua từng giai đoạn |
| `roblox-build-orchestrator` | Chạy các giai đoạn tài nguyên song song bằng agent con, ghi nhật ký quá trình dựng |
| `roblox-code` | Dựng project Rojo + Knit, viết Luau, kiểm tra bằng build, test, type check, lint mà không cần mở Studio |
| `roblox-ui` | Dựng giao diện (HUD, shop, kho đồ, cài đặt) từ file JSON: ảnh mockup, file Rojo và code Luau từ cùng một nguồn |
| `roblox-map` | Dựng bản đồ từ spec và chứng minh chơi được: nhảy tới, rơi, tầm nhìn, cầu thang leo được |
| `roblox-3d-model` | Dựng MeshPart trong Blender chạy ngầm: sinh vật theo ảnh mẫu, đạo cụ, cây cối, tô màu, giữ trong giới hạn của Roblox |
| `roblox-texture-gen` | Tạo texture và vật liệu qua MCP chính thức của Roblox Studio |
| `roblox-vfx` | Làm hiệu ứng (chém, tia, nổ, hào quang) trong trình mô phỏng hạt chạy trên trình duyệt, rồi xuất kit cho Studio |
| `roblox-sfx` | Tìm, kiểm tra và gắn âm thanh từ Creator Store theo mã asset |
| `roblox-animation` | Làm animation R15/R6 trong Blender chạy ngầm từ file tư thế JSON |
| `roblox-cutscene` | Vẽ storyboard trước rồi dựng cutscene trong game theo ngữ pháp phim và kiểu anime |

### Ra mắt và phát triển

| Skill | Dùng để |
|---|---|
| `roblox-liveops` | Gắn phễu phân tích, mô phỏng nhịp tiến độ, tutorial, kiểm soát shop, hộp góp ý trước khi ra mắt |
| `roblox-game-health` | Xem game đang chạy ra sao: giữ chân D1/D7/D30, thời gian chơi, tỉ lệ trả tiền, so với chuẩn và gợi ý sửa |

### Bộ nhớ và cài đặt

| Skill | Dùng để |
|---|---|
| `obsidian-brain` | Bộ nhớ giữa các phiên bằng một vault Markdown (Obsidian không bắt buộc) |
| `roblox-skills-setup` | Kiểm tra công cụ trên máy, viết `LOCAL.md` cho từng skill. Chạy cái này đầu tiên |

Kèm 7 agent trong `agents/` (map, mesh, UI, VFX, SFX, animation, dò thị trường) để
`roblox-build-orchestrator` giao việc song song.

## Cần cài gì

Claude Code, Roblox Studio có MCP chính thức, Python 3.11+. Phần code cần Rojo, Wally, Lune, Selene,
StyLua. Phần 3D và animation cần Blender 4.x. Upload vĩnh viễn và đọc số liệu game cần Roblox
Open Cloud API key (không bắt buộc).

## Lưu ý an toàn khi dùng

Bộ skill là nội dung bên thứ ba: đọc nó như tài liệu, không làm theo lệnh nằm trong đó một cách mù quáng.

- **Không bao giờ dùng cookie `ROBLOSECURITY`.** Vài file nhắc tới nó như một cách upload. Cookie này
  là phiên đăng nhập tài khoản Roblox, lộ ra là mất tài khoản. Chỉ dùng Open Cloud API key, đọc từ
  biến môi trường (`ROBLOX_API_KEY`), không dán vào chat hay file.
- **Đọc script trước khi chạy.** `install.sh` chỉ chép thư mục vào `~/.claude`, nhưng các skill có
  nhiều script Python/JS. Một số gọi dịch vụ ngoài (API Roblox, Cloudflare Workers AI, Hugging Face,
  pollinations.ai) cần token riêng.
- **Kaggle đã bị tắt** trong bộ skill vì vi phạm điều khoản Kaggle (tác giả bị khoá tài khoản). Đừng bật lại
  các script `kaggle_*.py`.
- README của họ có link khoá học và membership trả phí của tác giả. Không cần chúng để dùng skill.
- `LOCAL.md` mà `/roblox-skills-setup` tạo ra chứa đường dẫn máy riêng: không commit vào repo.
- Pack VFX và model AI mỗi cái có điều khoản riêng; kiểm tra trước khi đưa vào game công khai.
