# Agent chấm video (`video-reviewer`)

Chủ repo 18/12: "setting 1 con agent đánh giá cho tôi", rồi "chấm cả chất lượng hình ảnh". Đây là một Claude Code
subagent ([.claude/agents/video-reviewer.md](../.claude/agents/video-reviewer.md)) chấm độc lập một video, một
brief hoặc một bộ bản xem trước. Nó không dựng và không sửa gì: nó nhìn khung hình, chạy các công cụ đo của repo,
chấm 10 mục (mỗi mục đạt là ≥ 8/10), ghi bằng chứng và cách sửa cho từng điểm thấp, rồi kết luận **ĐĂNG** hay **SỬA**.

Nó khác các bước chấm có sẵn ở chỗ nó gom tất cả vào một bảng và chấm phần máy không đếm được:

| Đã có | Chấm gì | Agent thêm |
|---|---|---|
| `tools/retention-rules.mjs`, `tools/qa-video.mjs` | đếm hook, twist, arc, sáng, đứng hình, tiếng | hook có lộ đáp án không, lúc khó có phải khuôn chung không |
| `tools/review-script.mjs` | kịch bản (idea, hook, twist, ending) | đối chiếu kịch bản với hình thật |
| `tools/review-look.mjs` | từng khung có khớp dòng `see` không | chất lượng hình, lỗi render, chữ đè, nhất quán nhân vật |
| `tools/variety-check.mjs`, `tools/series-check.mjs` | trùng với video gần về bộ phận, âm thanh, khuôn, lời | trùng về tình huống, bối cảnh, khuôn hình trong cả loạt |
| `tools/policy-check.mjs` | kit, công bố AI, số có nguồn | rủi ro "sản xuất hàng loạt" khi nhìn cả loạt cạnh nhau |

## Mười mục

1. Hook và khung mở đầu · 2. Mạch truyện · 3. Nhịp và giữ chân · 4. **Chất lượng hình ảnh** · 5. Hình đúng mô tả ·
6. Âm thanh · 7. Sự thật và nguồn · 8. Khác biệt và lặp lại · 9. Chính sách YouTube · 10. Khớp brief và luật repo.

Mục 4 chấm: độ phân giải và độ nét, răng cưa/nhiễu/khối nén, ánh sáng và render, màu và tương phản, bố cục trên
điện thoại, nhất quán nhân vật và mô hình giữa các shot, chữ đọc được (không đè mặt, không che tiêu đề biểu đồ),
lỗi (xuyên hình, lưới vỡ, mặt cắt cháy trắng, khung trống). Agent mở PNG đủ cỡ, không chấm chỉ từ contact sheet.

Lỗi chặn và mẫu báo cáo nằm trong file agent.

## Đo chất lượng hình: `tools/frame-quality.py`

```bash
python3 tools/frame-quality.py out/100-days/work/jog-7-min/preview          # shot-NN.png của bản xem trước
python3 tools/frame-quality.py out/jog-7-min-100-days-no-voice.mp4 --fps 2   # lấy mẫu video
        [--json q.json] [--md q.md] [--width 1080 --height 1920]
```

Mỗi khung: kích thước, độ sáng, tương phản, % cháy sáng, % đen bệt, độ nét dải giữa (phương sai Laplacian),
nhiễu (Immerkaer), khối nén (đường ghép 8 px), độ khác với khung trước. Ngưỡng ở `LIMITS` đầu file. Cờ chỉ là
lý do để nhìn kỹ: thẻ lịch trắng cố ý sáng, cảnh tua lại cố ý có vạch quét. Agent quyết từ hình.

## Cách chạy

Trong Claude Code ở thư mục repo (file agent được nạp khi mở phiên):

```
> dùng video-reviewer chấm out/100-days: beat-lists.md, previews/*-sheet.jpg, work/*/preview, briefs/*.json
> dùng video-reviewer chấm bản cuối out/jog-7-min-100-days-no-voice.mp4 với brief examples/.../jog-7-min-100-days.json
```

Hoặc `/agents` để xem và chọn. Agent ghi báo cáo vào chỗ được giao (mặc định `<tên>.verdict.md` cạnh video,
hoặc `out/reviews/`). Khi chấm nhiều video một lần, báo cáo có thêm bảng tổng và mục "Lặp lại trong loạt".

## Sau khi chấm

Agent [`video-approver`](video-approver.md) đọc bảng chấm này, tự kiểm lại các cổng cứng và ghi DUYỆT hoặc TỪ CHỐI.

## Khi nào chạy

- Sau bản xem trước (`make-habit.sh` dừng ở bước look check), trước khi dựng bản đầy đủ: rẻ nhất để sửa.
- Sau bản cuối, trước khi đăng: chấm lại cả âm thanh và kit.
- Khi một loạt nhiều video sắp đăng: chấm cả loạt một lần để bắt chỗ lặp lại.

Lần chạy đầu (18/12): 5 bản xem trước video 100 ngày, báo cáo ở `out/reviews/100-days-previews.md`
trong thư mục project (không đưa lên git).
