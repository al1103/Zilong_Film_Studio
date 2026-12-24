# Luật: Truyện khối, Roblox và Blink

Đọc khi dựng bằng make-blocky.sh, make-roblox.sh hoặc make-blink.sh. Lời chủ repo giữ nguyên văn.

| Dòng | Lệnh | Khung | Tài liệu |
|---|---|---|---|
| `town` "Ở thị trấn này..." | `bash make-blocky.sh <brief>` | 9:16, 60–100 s, tiếng Việt | [town-stories.md](../town-stories.md), bảng tập và dàn nhân vật: [town-series.md](../town-series.md) |
| `counter` truyện có bộ đếm (nhà Bin) | `bash make-blocky.sh <brief>` | 16:9, chia chương, tiếng Việt | [counter-stories.md](../counter-stories.md) |
| Blink "Every Time I BLINK" | `bash make-blink.sh <brief>` | 16:9, chương 45–90 s, tiếng Anh | [blink.md](../blink.md), `shotcraft/blink-bible.json` |
| Roblox ngắn | `bash make-roblox.sh <spec>` | 9:16, 6–30 s | [roblox-video.md](../roblox-video.md) |

Dựng 3D bằng Blender (chủ repo 18/12: "dùng blender để render chứ"). Mặc định ở `opuscraft.config.json`: `blocky`, `town`, `counter`,
`blink`, `roblox`.

## Truyện

- Mở bằng một người đang vướng luật, không liệt kê ví dụ; câu đầu mỗi nhịp có `link` và `ask`; không câu khuôn
  ([retention-rules.md](../retention-rules.md), "Cốt truyện giữ người xem").
- Không chép nhân vật, lời, tiêu đề của Gelo, Skylox hay kênh mẫu của Blink (`avoid` trong từng bible, bộ kiểm chặn).
- **Truyện `town`, `counter`, Blink viết cho trẻ em:** nội dung an toàn; kit để chủ kênh tự chọn "Made for kids" (COPPA), không điền
  sẵn No.
- Không logo, tài sản hay chữ Roblox trong hình, tiêu đề, thumbnail.

## Duyệt và giao

- `make-blocky.sh` và `make-blink.sh` dừng ở `<out>/preview` tới khi `video-approver` ghi `<out>/approval.md` DUYỆT khớp mã băm.
  `make-roblox.sh` không dừng: tự xem khung trước khi giao.
- Giao như mọi video ([giao-file.md](giao-file.md)): bản không lời, không nhạc, kèm `.srt`. `blocky.music: false` là mặc định.
- **Dựng trên GitHub** (repo công khai, miễn phí, vẫn hỏi chủ repo trước khi chạy): `render-queue/blocky.txt` chỉ dựng brief có
  `<brief>.approval.md` ghi "Kết luận: DUYỆT".

## Hình

Look, chuyển động và chi tiết bề mặt nằm trong code dùng chung (`tools/blocky/kit.py`, `detail.py`, `compose.py`), nên **mọi tập dựng sau
tự nhận** (chủ repo 23/12: "render sao cho video sau mạch truyện nào cũng đẹp hơn", "render chất lượng chân thực hơn", "hành động mượt mà hơn
các khung hình khớp nhau hơn", "Nâng cả ba loại"). Brief không phải xin và không chỉnh riêng từng tập. Khi sửa code hình:

- Gom nhiều khối nhỏ vào một lưới (`DT.multibox`), seed cố định, hoa văn mịn mờ dần theo khoảng cách, chi tiết mảnh không đổ bóng.
- Không đặt gì giữa máy quay và nhân vật; không đụng khuôn mặt và màu trong bible.
- Khung chỉ phụ thuộc timeline và số khung, không phụ thuộc khung dựng trước (để chia tiến trình và dùng lại khung).
- Tắt từng lớp để so sánh: `LOOK_DETAIL=0`, `LOOK_RT=0`, `LOOK_MAT=0`, `LOOK_DOF=0`, `LOOK_GRAIN=0`. Số đo ghi vào `town-stories.md`.

## Bộ skill Roblox

`roblox/roblox-ai-skills` là submodule của SyphoDev (chủ repo 18/12: "thêm roblox-ai-skills cho mục làm roblox"): dùng miễn phí, không
bán, chia sẻ phải dẫn link kênh, nên không chép file của họ vào repo. Không dùng cookie `ROBLOSECURITY`, chỉ Open Cloud key từ
biến môi trường. Chi tiết: [roblox.md](../roblox.md).
