# Quy tắc giữ chân người xem (mặc định cho mọi video)

Rút ra từ hai bản phân tích kênh GeoGlobeTales (Shorts bản đồ) và OverSimplified (hoạt hình lịch sử).
Các con số máy đọc được nằm trong `shotcraft/retention-rules.json`; `tools/title-to-brief.mjs`
đưa chúng vào prompt viết brief, `tools/retention-rules.mjs` kiểm brief, và `tools/qa-video.mjs` chấm video.

## Quy tắc

1. **Hook trong 3 giây:** câu đầu là một nghịch lý hoặc một câu hỏi, tối đa 10 từ. Hình đã chuyển động ngay từ khung đầu. Không chào, không intro, không "trong video này".
2. **Leo thang:** sau hook là 4–6 nhịp tiết lộ, mỗi nhịp 7–25 giây, nhịp sau tăng mức độ so với nhịp trước (nhân → leo thang → cao trào → hậu quả).
3. **Cú twist** (đảo ngược hoặc chướng ngại cuối) rơi vào khoảng 60–75% lời dẫn.
4. **Kết** bằng một câu chốt (punchline) lặp lại một từ khóa của hook, để video vòng lại đầu khi phát lặp. Không bắt buộc kết bằng câu hỏi.
5. **Một sân khấu:** mọi cảnh ở cùng một bản đồ/địa điểm, camera bay liên tục, cứ 2–5 giây lại có một thay đổi nhìn thấy được (zoom, màu tô, nhãn, đường vẽ thêm, vật thể mới).
6. **Số khổng lồ trên hình:** con số chính của nhịp nằm ngay trong tiêu đề trên màn hình ("300", "480 TCN", "2 ngày").
7. **Màu phe:** mỗi phe một màu phẳng, bão hòa; nhãn trắng đậm.
8. **Câu chuyện:** chủ đề người xem đã biết một nửa, mở bằng mặt có khuyết điểm hoặc bất ngờ, neo năm và nơi chốn trong hai nhịp đầu, chen joke giữa các sự kiện (không thay sự kiện).
9. **Phụ đề:** chữ trắng đậm, 2–4 từ một dòng, thấp giữa khung (trong vùng an toàn 9:16).
10. **Tốc độ đọc:** khoảng 180–200 từ/phút.

## Bài học từ kênh Shorts (15/12)

Từ bản phân tích kênh Shorts của bạn ([`docs/references/kenh-shorts-phan-tich.md`](references/kenh-shorts-phan-tich.md)):

11. **Một ý mỗi nhịp:** mỗi beat một sự kiện, tối đa 2 con số trong lời dẫn.
12. **So sánh đời thường cho số lớn:** mọi số từ 1.000 trở lên có một phép so sánh dễ hình dung ("about a full Wembley Stadium"). Trong comic-history ghi vào trường `compare` của event `number`; nó hiện dưới con số.
13. **Đọc được trên điện thoại:** chữ to, mỗi phe một màu cố định suốt video (có bảng chú thích màu), không bản đồ tổng quan nhỏ xíu, nhãn không chồng nhau. Thẻ và nhân vật không nằm trong 20% đáy (tiêu đề, nút) và mép phải từ 88% chiều ngang trong khoảng 45–85% chiều cao (nút like, bình luận).
14. **Độ dài:** 43–65 giây là ổn; rõ ràng quan trọng hơn độ dài cố định.
15. **Bộ đăng bài:** mỗi video kèm tiêu đề, mô tả, tag, file phụ đề `.srt` và 3 thumbnail chữ to 2–4 từ, bổ sung cho tiêu đề chứ không lặp lại.
16. **Trộn chủ đề:** xen kẽ trận đánh, biên giới, chuyện lạ; không hai video cùng chủ đề hay cùng thời kỳ và loại liền nhau (ví dụ hai thảm họa La Mã); mỗi kênh một ngôn ngữ.
17. **Một khuôn hình mỗi dòng video:** cùng thẻ tiêu đề, bảng màu phe, khung phụ đề cho mọi tập.

## Cách được áp dụng

| Bước | Áp dụng |
|---|---|
| `title-to-brief` | Prompt chứa quy tắc 1–8; mỗi beat có `role` (`hook`, `reveal`, `twist`, `payoff`). Brief vi phạm hook/twist/kết bị trả lại để viết lại một lần. |
| Phụ đề | `chunkCaption` tách tối đa 4 từ mỗi dòng. |
| `qa-video` | Thêm mục **hook**: giọng bắt đầu trong 1 giây và 3 giây đầu không đứng hình. Với `--script brief.json` thêm mục **story** (hook, twist 60–75%, kết vòng về hook, một ý mỗi nhịp, so sánh cho số lớn) và **speech** (từ/phút). Mục **pacing** vẫn phạt mọi đoạn đứng hình ≥1.5 s. Với style có dải độ dài (comic-history) thêm **length** (43–65 s); `--layout timeline.json` thêm **layout** (vùng an toàn, thẻ chồng nhau, chữ nhỏ nhất); `--kit <base>` thêm **kit** (srt, kit.md, 3 thumbnail). |
| `title-to-brief` (bộ đăng bài) | Model viết luôn `publish`: tiêu đề, mô tả, tag, 3 chữ thumbnail. |
| `make-comic.sh` | Phụ đề to hơn, đặt ở 74,5% chiều cao; nhãn bản đồ to hơn có viền giấy; bảng màu phe ở góc trên phải; thẻ số, stamp, tiêu đề cuối tự dịch ra khỏi vùng nút; ghim tự lật nhãn sang trái khi chạm cột nút; `kit.py` xuất `.srt`, `.kit.md`, 3 thumbnail. |
| `tools/series-check.mjs` | Kiểm tra thứ tự đăng một loạt brief theo trường `series` (`kind`, `era`, `subject`, `lang`). |
