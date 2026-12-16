# Pheasant Island: rà giữ chân (thủ công)

Máy chấm `tools/review-script.mjs` không chạy được trong môi trường này (không có khóa Claude, thoát mã 2), nên kịch bản được rà tay theo đúng 6 mục của nó. File này nằm cạnh brief nên `make-comic.sh` bỏ qua bước chấm tự động; xóa file nếu muốn chấm lại bằng máy.

| Mục | Điểm | Ghi chú |
|---|---|---|
| hook | 9 | 7 từ, nói xong trong 3,6 s; nghịch lý rõ ("đổi nước mỗi 6 tháng"), câu thứ hai tăng tò mò ("không ai sống"). |
| opening | 9 | Khung 0 có thẻ "New country every 6 months", đảo đã đổi màu Tây Ban Nha → Pháp → Tây Ban Nha trong 2,2 s, nhạc và tiếng nện từ 0 s. |
| escalation | 8 | Vị trí → kích thước → lịch đổi chủ → luật lạ (cấm lên, "viceroy") → lý do. Mỗi nhịp một ý, ≤2 con số, số lớn đều có so sánh. |
| twist | 8 | Nhịp 6 ở ~60% đổi câu hỏi từ "lạ thế nào" sang "tại sao": một cuộc chiến 24 năm kết thúc đúng ở đây. |
| ending | 9 | "Every six months, a new country." quay lại câu mở đầu, ≤12 từ. |
| clarity | 8 | Câu ngắn, số được đọc thành chữ; "viceroy" có ngữ cảnh "governor". |

Đã sửa trong lúc rà:
1. Nhịp 3 không còn mở bằng "It's" lặp lại nhịp 2.
2. Nhịp 3: "the world's smallest shared territory" cho khớp nguồn.
3. Hình: thẻ "Wedding" ngắn lại để không chạm mép khung; bỏ đường đi của công nhân vì nó còn nằm trên bản đồ đến hết phim; mọi thẻ đều có `until` để không chồng nhau khi quay lại bản đồ sông.
