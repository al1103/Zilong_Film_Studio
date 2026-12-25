# AI chọn style cho chủ đề mới

Chủ repo 23/12: "với 1 chủ đề mới tôi muốn dùng ai vào để chọn style nào hợp lí để làm". Chạy trên máy cá nhân, bằng
DeepSeek hoặc Claude ([deepseek.md](deepseek.md)).

```bash
npm run style:suggest -- "Vì sao mèo kêu gừ gừ"              # AI xếp hạng 5 style, mỗi style một lý do
bash make-title.sh "Vì sao mèo kêu gừ gừ" --style 1          # dựng với style số 1, hoặc --style <id>
```

- `--top 3` đổi số gợi ý (1–10). Hỏi lại cùng chủ đề thì lấy câu trả lời cũ, không tốn token; `--fresh` để hỏi mới.
- Số `#NNN` là số của style trong video style reel ([style-reel.md](style-reel.md)), mở ra xem màu và chữ thật.
- Gợi ý lưu ở `out/styles/<chủ đề>.json`. `--style 1` đọc file đó nên tiêu đề phải giống hệt; thể loại (lịch sử, truyện,
  giải thích, thử thách) cũng lấy từ đó, trừ khi có `--genre`.
- Brief giữ style đã chọn ở trường `pickedStyle`, nên dựng lại vẫn ra style đó. Có trường này thì `make-brief.sh` chỉ dựng
  một bản thay vì hai bản để so, và chủ đề lịch sử không bị đổi sang cảnh diorama.
- Không ghi `--style` thì mọi thứ như cũ: code tự chấm điểm và dựng một bản Lemo, một bản shotcraft.

## AI được chọn trong những style nào

Chỉ những style repo dựng được với nội dung của chủ đề, 100 trên khoảng 250:

| Thư viện | Đưa cho AI | Vì sao |
|---|---|---|
| Lemo (99) | cả 99, gộp thành 73 hình khác nhau | nhiều style cùng một bảng màu và khung nên ra hình y hệt; kết quả ghi rõ "Cùng một hình" |
| Shotcraft (150) | `brace-expand` | 149 style kia chỉ có phim mẫu với chữ cố định; đưa vào brief thì rơi về 3 hình chung |

Một style ở đây quyết định nền, khung, kiểu chữ và màu quanh ảnh tư liệu và tiêu đề. Nó **không** vẽ chất liệu gốc trong
`STYLE.md` (phấn, rối, cảnh quay...), nên dòng "Trên hình" do code ghi, không phải AI hứa.

## Kiểu dựng riêng, ngoài danh sách trên

Các kiểu này tự vẽ nhân vật và bối cảnh, không đi qua `make-title.sh --style`:

| Kiểu | Hợp với | Xem |
|---|---|---|
| `anime3d`: 3D viền đen kiểu anime | đấu võ, rượt đuổi, người đá khổng lồ | [anime3d.md](anime3d.md) |
| `ink3d`: người vẽ mực 2D từng khung trên nền 3D | đấu võ, đuổi bắt nhiều nét vẽ tay, phim không lời | [ink3d.md](ink3d.md) |
| `world25`: nhân vật 2D trên map 3D | phim giả thuyết | [world25.md](world25.md) |
| `scene3d`: tờ rối trong cảnh có nắng và bóng | truyện kiểu TOI | [scene3d.md](scene3d.md) |

Chủ đề là truyện thì `style:suggest` nhắc thêm `anime3d` và `ink3d` ở cuối. Hai kiểu này chung một khuôn file cảnh: `anime3d` cài nhẹ hơn
(không cần Blender); `ink3d` cho nét vẽ tay và nền có ánh sáng thật, cần Blender một lần cho mỗi bối cảnh.

## Chi phí

Một lần hỏi gửi khoảng 3.070 token (đếm bằng o200k). Phần danh mục đứng trước và không đổi theo chủ đề, nên từ chủ đề thứ hai
nhà cung cấp có thể tính giá bộ nhớ đệm. Gửi mô tả của cả 249 style thì khoảng 29.600 token.

Chưa gọi model thật ở máy cloud này (không có key), nên chưa biết gu chọn của DeepSeek có hợp ý chủ repo không.
