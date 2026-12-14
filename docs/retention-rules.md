# Quy tắc giữ chân người xem (mặc định cho mọi video)

Rút ra từ hai bản phân tích kênh GeoGlobeTales (Shorts bản đồ) và OverSimplified (hoạt hình lịch sử).
Các con số máy đọc được nằm trong `shotcraft/retention-rules.json`; `tools/title-to-brief.mjs`
đưa chúng vào prompt viết brief, `tools/retention-rules.mjs` kiểm brief, và `tools/qa-video.mjs` chấm video.

## Quy tắc

1. **Hook trong 3 giây:** câu đầu là một nghịch lý hoặc một câu hỏi, tối đa 10 từ. Hình đã chuyển động ngay từ khung đầu. Không chào, không intro, không "trong video này".
2. **Leo thang:** sau hook là 4–6 nhịp tiết lộ, mỗi nhịp 7–25 giây, nhịp sau tăng mức độ so với nhịp trước (nhân → leo thang → cao trào → hậu quả).
3. **Cú twist** (đảo ngược hoặc chướng ngại cuối) rơi vào khoảng 60–75% lời dẫn.
4. **Kết** bằng một câu chốt ngắn rồi một câu hỏi cho người xem.
5. **Một sân khấu:** mọi cảnh ở cùng một bản đồ/địa điểm, camera bay liên tục, cứ 2–5 giây lại có một thay đổi nhìn thấy được (zoom, màu tô, nhãn, đường vẽ thêm, vật thể mới).
6. **Số khổng lồ trên hình:** con số chính của nhịp nằm ngay trong tiêu đề trên màn hình ("300", "480 TCN", "2 ngày").
7. **Màu phe:** mỗi phe một màu phẳng, bão hòa; nhãn trắng đậm.
8. **Câu chuyện:** chủ đề người xem đã biết một nửa, mở bằng mặt có khuyết điểm hoặc bất ngờ, neo năm và nơi chốn trong hai nhịp đầu, chen joke giữa các sự kiện (không thay sự kiện).
9. **Phụ đề:** chữ trắng đậm, 2–4 từ một dòng, thấp giữa khung (trong vùng an toàn 9:16).
10. **Tốc độ đọc:** khoảng 180–200 từ/phút.

## Cách được áp dụng

| Bước | Áp dụng |
|---|---|
| `title-to-brief` | Prompt chứa quy tắc 1–8; mỗi beat có `role` (`hook`, `reveal`, `twist`, `payoff`). Brief vi phạm hook/twist/kết bị trả lại để viết lại một lần. |
| Phụ đề | `chunkCaption` tách tối đa 4 từ mỗi dòng. |
| `qa-video` | Thêm mục **hook**: giọng bắt đầu trong 1 giây và 3 giây đầu không đứng hình. Với `--script brief.json` thêm mục **story** (hook, twist 60–75%, câu hỏi kết) và **speech** (từ/phút). Mục **pacing** vẫn phạt mọi đoạn đứng hình ≥1.5 s. |
