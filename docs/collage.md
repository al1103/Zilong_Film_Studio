# Look `collage`: phim cắt giấy dán 3D

Mặc định cho video lịch sử dọc từ 23/12 (chủ repo: "Thêm vào studio", "tôi muốn config chuyển qua full").
Giấy in chấm, mép xé, đổ bóng thật, một cú xé hình chính rồi chui qua lỗ, chữ cắt dán. Truyện 100 ngày không đổi.

```bash
python3 tools/collage/build.py assets  examples/collage/mona-lisa-theft.json   # ảnh còn thiếu + prompt
bash make-collage.sh examples/collage/mona-lisa-theft.json                     # hoặc make-comic.sh, tự chuyển sang
STILLS="1 8 20" bash make-collage.sh <brief>                                    # chỉ vẽ vài khung để xem
```

Ra: `<tên>-collage.mp4` (không lời, không nhạc: ambience, foley, SFX), `.srt`, `.kit.md`, 3 thumbnail, `.render-check.md`.

## Cài một lần

1. **Skill paper-collage-film** của @Aygramm_ (engine giấy và bộ cắt ảnh). Không nằm trong repo vì repo công khai và tác giả
   đề nghị không bán lại: giải nén `paper-collage-film.zip` vào `~/.claude/skills/paper-collage-film`, hoặc đặt
   `COLLAGE_SKILL_DIR`. Phiên cloud dùng bản ở `/mnt/project-files/opuscraft/skills/paper-collage-film`.
2. Python: `numpy scipy opencv-python pillow`. ffmpeg. Node.
3. Trình dựng hình, một trong hai: `npm i --no-save playwright` (dùng Chrome hoặc Edge đã cài), hoặc PyQt6 QtWebEngine
   (`COLLAGE_RENDERER=qt`, máy cloud dùng cách này). Đường Playwright chưa chạy thử trên máy thật.

## Ảnh

Thiếu ảnh thì lệnh dựng in prompt (ghi cả vào `out/<tên>-collage/prompts.md`) rồi dừng. Ảnh đặt ở thư mục
`<tên>-assets` cạnh brief, hoặc `/mnt/project-files/opuscraft/collage-assets/<tên>`, hoặc `COLLAGE_ASSETS`.

- Ưu tiên ảnh tư liệu thật có giấy phép; ghi `source`, `licence` vào `collage.images`, CC BY thì ghi công trong mô tả.
- Ảnh tạo bằng AI: mặt bịa, không giống ai; không đặt người thật vào chỗ họ không ở.
- PNG nền trong suốt được cắt thành hình người viền kéo; ảnh thường thành tấm in cắt thẳng.

## Cổng chất lượng (tốt từ lần dựng đầu, chủ repo 23/12)

Chạy theo thứ tự, trượt là dừng, sửa rồi mới đi tiếp:

1. **Cốt truyện** (`tools/brief-gate.mjs`), trước mọi thứ.
2. **Dàn cảnh** (`build.py`, chạy được khi chưa có ảnh): dài 43–65s; không quá 3s mà không có gì mới; nhịp ≤ 30 từ;
   khung đầu có chữ to; mỗi nhịp một hình chính riêng.
3. **Ảnh nguồn**: cạnh dài ≥ 900px, không mờ hay phẳng. (`COLLAGE_ALLOW_SMALL=1` chỉ để chạy thử, không để giao.)
4. **Chi tiết hình** trên khung xem trước (`brief-gate.mjs --frames`).
5. **File đã dựng** (`tools/render-check.py`) và `tools/policy-check.mjs`.

Đoạn nào lâu không có gì mới, code tự chèn một cú cắt cận vào hình. Cổng máy không chấm được đẹp hay xấu: agent giao bài
phải xem khung xem trước (`STILLS=...`) bằng mắt trước khi giao.

## Góc máy (chủ repo 24/12: "góc cam các kiểu thì sao", "Làm tiếp")

Cảnh cắt giấy là cảnh 3D, nên máy quay đổi góc thật, mỗi nhịp một kiểu, tự chọn: nhìn từ dưới lên (`low`), từ trên
xuống (`high`), chếch trái, chếch phải (`left`, `right`, hai cái này lượn sang nhau), ngang tầm (`level`); đẩy vào sát
hoặc lùi ra; cú cắt cận nhìn từ góc khác với cú đang chạy; nhịp `role: "twist"` nghiêng 3 độ. Nhịp xé hình và nhịp ngay
sau cú xé giữ ngang tầm để máy bay thẳng qua lỗ. Muốn chỉ định thì ghi `collage.angle`: một tên, hoặc `["left", "level"]`.

## Viết brief (mọi model, cả DeepSeek)

Brief lịch sử bình thường là đủ: model chỉ viết JSON, code tự dàn cảnh, không model nào phải viết code hay chấm hình.
Mỗi nhịp mặc định cần một ảnh `beat-N.png`, prompt lấy từ `visualContext`. Muốn chỉnh thì thêm vào nhịp:

| Trường | Nghĩa |
|---|---|
| `collage.word` | chữ cắt dán (ngắn, ≤ 14 ký tự); bỏ trống thì lấy stamp, số hoặc tiêu đề nhịp; `""` là không có chữ |
| `collage.pieces` | `[{"image": "door"}, {"image": "guard", "as": "cutout"}]`, tối đa 3; `as`: panel, cutout, torn |
| `collage.tear` | tên ảnh bị xé khỏi tường (cần thêm mặt nạ `<tên>.mask.png`); chỉ một nhịp trong phim |
| `collage.crowd` | `true`: đám đông nhìn từ sau (hình kèm skill, trang phục 1900–1915, chỉ dùng cho thời đó) |

Ở gốc brief: `collage.when` ("Paris, 1911", ghép vào prompt), `collage.images.<tên>` (`file`, `mask`, `prompt`, `source`, `licence`).
Hai cổng vẫn áp dụng (cốt truyện, chi tiết hình) và `tools/render-check.py` ở cuối. Phụ đề in trên hình, 185 từ/phút.

## Giới hạn

- Chỉ khổ dọc; phim dài 16:9 vẫn dùng look cũ.
- Chậm khi không có GPU: trên máy cloud 4 nhân, 9 giây ở 1080x1920 mất khoảng 12 phút.
- `tools/collage/*` là code của repo; engine, bộ cắt ảnh và hình người là của skill, không chép vào git.
