# Review kịch bản: 10,000 Steps a Day for 100 Days (bản nhân vật tự vẽ)

Cùng kịch bản với `steps-100-days-walk`; chỉ đổi walker sang tờ vẽ của chủ kênh (`WALKER_SHEETS`). Chỉ đăng một trong hai bản.

Review bằng tay (agent review cần thông tin đăng nhập Claude, không có ở môi trường này), theo 7 mục của
`tools/review-script.mjs` và checklist của [challenge.md](../../docs/challenge.md).

| Mục | Điểm | Ghi chú |
|---|---|---|
| idea | 8 | Ngách mới cho kênh: thử thách 100 ngày, nhưng thay vì "tôi tập bụng" thì đếm một thói quen ai cũng biết và kiểm tra lại con số. Không dùng lại câu chữ của video nào trong repo. |
| hook | 9 | Câu đầu 9 từ hứa hẹn việc nhỏ mỗi ngày và số ngày; thẻ hook "10,000 steps. 100 days." trên khung 0, máy đếm bước đếm từ 0. |
| opening | 9 | Khung 0 sáng (xanh), bộ đếm DAY 1/100 đã hiện, nhạc và phụ đề từ 0 s, beat 1 vào bằng `punch`. |
| escalation | 9 | Khó (100 phút mỗi ngày) → ngày 30 (lịch gạch đỏ, câu đùa "không ai trao huy chương") → ngày 100 (một triệu bước, 800 km) → con số đến từ đâu → khoa học nói gì → chỗ đường cong phẳng lại. |
| twist | 9 | Lật lại giả định của hook: 10.000 không phải lời bác sĩ mà là tên một máy đếm bước năm 1965; beat sau kiểm tra lại bằng nghiên cứu thật. |
| ending | 8 | "Same ten thousand steps, new reason" lặp từ khoá của hook; bộ đếm quay về DAY 1 khi kéo lùi, video lặp lại. |
| clarity | 9 | Một ý mỗi beat, tối đa 2 số (viết bằng chữ), số lớn có so sánh đời thường (800 km, 19 marathon), nguồn trong mô tả và `steps-100-days-walk.facts.md`. Kết quả nói là "liên quan", không hứa thay đổi cơ thể. |

## Chỗ đã sửa trước khi dựng

- Cắt lời ở beat 2, 3, 5, 7 để video dưới 60 giây (thể loại challenge: 30–60 s).
- Thẻ cuối "Same steps. New reason." rộng quá khung: tách thành hai thẻ.
- Nhãn hai vùng trên biểu đồ ("60+", "Under 60") đè nhau: xếp mỗi nhãn một hàng.

## Look (walk version)
- Same script as steps-100-days; only the picture changes. A code-drawn walker does the challenge on screen (street, feet, X-ray, marathon route, 1965 film, day 1 vs day 100), with a cut or punch-in every 1-2 s, as references/ironpep1-100-ngay-phan-tich.md describes. Cards sit in the top slot so the walker stays visible.
