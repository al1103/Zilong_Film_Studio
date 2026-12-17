# Review kịch bản: Your Phone's GPS Only Works Because of Einstein

Review bằng tay (agent review cần thông tin đăng nhập Claude, không có ở môi trường này), theo 6 mục của
`tools/review-script.mjs` và checklist mục 11 của [explainer.md](../../docs/explainer.md).

| Mục | Điểm | Ghi chú |
|---|---|---|
| hook | 9 | Câu đầu cầm vật quen (điện thoại) đang làm việc lạ, 10 từ, không hứa hẹn; thẻ hook "How does it know?" trên khung 0, điện thoại nằm sau thẻ. |
| opening | 9 | Khung 0 sáng (xanh), điện thoại bật ra, nhạc và phụ đề từ 0 s, beat 1 vào bằng `punch`. |
| escalation | 9 | Chuỗi câu hỏi rộng dần: tìm bằng cách nào → thời gian thành vị trí thế nào → điểm nào → đồng hồ đúng là xong chưa → đồng hồ nào nhanh hơn → vài phần triệu giây có đáng kể không → vậy thứ gì trong túi bạn. |
| twist | 9 | Bước 3 ("trùm cuối") lật lại giả định của bước 1 ("mỗi vệ tinh phát giờ chính xác"): giờ trên quỹ đạo không phải giờ dưới đất. Người xem được đoán trước ở beat test. |
| ending | 9 | Câu chốt lặp "your phone knows where you stand" của hook, quay vòng về điện thoại. |
| clarity | 9 | Một ý mỗi beat, số lớn có so sánh đời thường (20.200 km = 50 lần độ cao ISS), mỗi con số có nguồn trong mô tả và `gps-einstein.facts.md`. |

## Chỗ đã sửa trước khi dựng

- Số viết bằng chữ trong lời đọc ("thirty eight", không gạch nối) để QA đếm đúng số từ.
- Beat test đặt ngay trước twist; thẻ "Which is ahead?" rơi đúng câu hỏi, panel trả lời bật đúng câu "The one in orbit".
- Vệ tinh và điện thoại phóng to sau bản xem trước đầu tiên (vệ tinh quá nhỏ trên điện thoại).
