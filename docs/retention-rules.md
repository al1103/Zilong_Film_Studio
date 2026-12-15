# Bộ quy tắc video (một bộ duy nhất, mặc định cho mọi video)

Đây là nguồn quy tắc duy nhất. Brief writer (`tools/title-to-brief.mjs`), bộ kiểm brief
(`tools/retention-rules.mjs`), QA (`tools/qa-video.mjs`) và [CLAUDE.md](../CLAUDE.md) đều trỏ về đây.
Các con số máy đọc được nằm trong `shotcraft/retention-rules.json`.

Bộ quy tắc gộp ba nguồn, mỗi nguồn lo một tầng. Các bản phân tích gốc trong
[`docs/references/`](references/) chỉ là tài liệu nền; khi chúng khác file này thì theo file này.

| Tầng | Lo việc gì | Nguồn |
|---|---|---|
| A. Nhịp | Hook, leo thang, twist, kết, một sân khấu | Phân tích OverSimplified và GeoGlobeTales |
| B. Điện thoại và đóng gói | Đọc rõ trên điện thoại, một khuôn hình mỗi làn, độ dài, kit, trộn chủ đề | Phân tích kênh Shorts của chủ repo (`kenh-shorts-phan-tich.md`) |
| C. Câu chuyện | Một tiền đề, ví dụ nhỏ trước, một con người chịu hậu quả | Phân tích series "Ở cái làng này" (`o-cai-lang-nay-kham-pha.md`) |

## Thứ tự ưu tiên khi các quy tắc va nhau

1. **Sự thật trước hết.** Ở làn lịch sử và địa lý, không quy tắc nào được đổi một sự kiện, con số hay ngày tháng đã kiểm chứng. Cảm xúc chỉ đến sau khi sự thật đã rõ.
2. **Đọc rõ trên điện thoại** (tầng B) thắng hiệu ứng nhịp và cảnh đẹp.
3. **Nhịp** (tầng A) thắng cách kể (tầng C): truyện phải vừa khung nhịp, không kéo dài khung để vừa truyện.
4. **Câu chuyện** (tầng C) lấp đầy khung đó.

Hai chỗ va nhau đã chốt (15/12):

- **Kết:** làn lịch sử và địa lý kết bằng câu chốt quay về hook (lặp một từ khóa của câu đầu), tối đa 12 từ. Câu đó có thể mang cảm xúc, nhưng chỉ sau khi sự thật đã rõ. Không bắt buộc câu hỏi mở.
- **Độ dài:** giữ 43–65 giây. Không kéo tới 3 phút như truyện làng.

## A. Nhịp

1. **Hook trong 3 giây:** câu đầu nói tiền đề dưới dạng nghịch lý, câu hỏi hoặc một câu khẳng định luật, tối đa 10 từ. Hình đã chuyển động ngay từ khung đầu. Không chào, không intro, không "trong video này".
2. **Leo thang:** sau hook là 4–6 nhịp tiết lộ, mỗi nhịp 7–25 giây, nhịp sau tăng mức độ so với nhịp trước (nhân → leo thang → cao trào → hậu quả).
3. **Twist** (đảo ngược hoặc chướng ngại cuối) rơi vào khoảng 60–75% lời dẫn.
4. **Kết** bằng câu chốt quay về hook, tối đa 12 từ (xem phần chốt ở trên).
5. **Một sân khấu:** mọi cảnh ở cùng một bản đồ hay địa điểm, camera bay liên tục, cứ 2–5 giây có một thay đổi nhìn thấy được (zoom, màu tô, nhãn, đường vẽ thêm, vật thể mới).
6. **Số lớn trên hình:** con số chính của nhịp nằm ngay trong tiêu đề trên màn hình ("300", "480 TCN", "2 ngày").
7. **Tốc độ đọc:** khoảng 180–200 từ/phút, câu ngắn; joke nhẹ chen giữa các sự kiện, không thay sự kiện.

## B. Điện thoại và đóng gói

8. **Một ý mỗi nhịp:** mỗi beat một sự kiện, tối đa 2 con số trong lời dẫn.
9. **So sánh đời thường cho số lớn:** mọi số từ 1.000 trở lên có một phép so sánh dễ hình dung ("about a full Wembley Stadium"). Trong comic-history ghi vào trường `compare` của event `number`.
10. **Đọc được trên điện thoại:** chữ to, khối quân to; mỗi phe một màu phẳng, bão hòa, cố định suốt video (có bảng chú thích màu), nhãn trắng đậm; không bản đồ tổng quan nhỏ xíu, nhãn không chồng nhau. Thẻ và nhân vật không nằm trong 20% đáy và mép phải từ 88% chiều ngang trong khoảng 45–85% chiều cao (cột nút).
11. **Phụ đề:** chữ trắng đậm, 2–4 từ một dòng, thấp giữa khung, trong vùng an toàn 9:16.
12. **Nhân vật dạng sticker:** nhân vật phẳng, viền sáng dày (viền thẻ giấy của puppet), mặt to, biểu cảm đơn giản, để tách khỏi nền trên màn hình nhỏ.
13. **Độ dài:** 43–65 giây; rõ ràng quan trọng hơn độ dài cố định.
14. **Một khuôn hình mỗi làn:** cùng thẻ tiêu đề, bảng màu phe, khung phụ đề cho mọi tập.
15. **Bộ đăng bài:** mỗi video kèm tiêu đề, mô tả, tag, file `.srt` và 3 thumbnail chữ to 2–4 từ, bổ sung cho tiêu đề chứ không lặp lại.
16. **Trộn chủ đề:** xen kẽ trận đánh, biên giới, chuyện lạ; không hai video cùng loại và cùng thời kỳ liền nhau (ví dụ hai thảm họa La Mã); mỗi kênh một ngôn ngữ.

## C. Câu chuyện

17. **Một tiền đề mỗi video:** một luật hoặc nghịch lý, nói như một sự thật trong một câu (trường `premise`, tối đa 20 từ). Tiêu đề và hook nói nó; mọi nhịp chỉ kiểm chứng đúng tiền đề đó. Chủ đề người xem đã biết một nửa, mở bằng mặt có khuyết điểm hoặc bất ngờ, neo năm và nơi chốn trong hai nhịp đầu.
18. **Ví dụ nhỏ trước:** một nhịp sớm (trước twist) chứng minh tiền đề bằng một ví dụ nhỏ, cụ thể, nhẹ nhàng (`"story": "proof"`).
19. **Một con người chịu hậu quả:** một nhịp sau đó cho một người hoặc một nhóm cụ thể phải sống với hậu quả tới cuối video (`"story": "human"`). Cảm xúc đi theo bậc: lạ → buồn cười → lo → thương.
20. **Chi tiết đời thường là động cơ**, không phải đồ trang trí: người ta ăn gì, mang gì, nói gì.
21. **Nhân vật quay lại:** một người kể, một gương mặt cho mỗi phe, một nhân chứng có thể quay lại qua nhiều tập.
22. **Không sao chép:** không lấy làng, nhân vật hay luật của kênh khác; chỉ học công thức.

## Cách được áp dụng

| Bước | Áp dụng |
|---|---|
| `title-to-brief` | Prompt chứa các quy tắc trong `promptRules`; brief có `premise`, mỗi beat có `role` (`hook`, `reveal`, `twist`, `payoff`) và `story` (`proof`, `human` hoặc không). Brief vi phạm bị trả lại để viết lại một lần. |
| Kiểm brief | `checkBriefRetention`: hook, twist 60–75%, kết vòng về hook, một ý mỗi nhịp, so sánh cho số lớn. Khi brief có `premise`, kiểm thêm tầng C: tiền đề ≤20 từ và có trong tiêu đề hoặc hook, có nhịp `proof` trước nhịp `human` và trước twist, câu cuối ≤12 từ. Brief cũ không có `premise` giữ nguyên điểm. |
| Phụ đề | `chunkCaption` tách tối đa 4 từ mỗi dòng. |
| `qa-video` | **hook**: giọng bắt đầu trong 1 giây, 3 giây đầu không đứng hình. `--script brief.json` thêm **story** (kết quả kiểm brief ở trên) và **speech** (từ/phút). **pacing** phạt đoạn đứng hình ≥1.5 s. Style có dải độ dài (comic-history) thêm **length** (43–65 s); `--layout timeline.json` thêm **layout** (vùng an toàn, thẻ chồng nhau, chữ nhỏ nhất); `--kit <base>` thêm **kit** (srt, kit.md, 3 thumbnail). |
| `make-comic.sh` | Phụ đề to ở 74,5% chiều cao; nhãn bản đồ có viền giấy; bảng màu phe ở góc trên phải; thẻ tự dịch khỏi vùng nút; `kit.py` xuất `.srt`, `.kit.md`, 3 thumbnail. |
| `tools/series-check.mjs` | Kiểm thứ tự đăng một loạt brief theo trường `series` (`kind`, `era`, `subject`, `lang`). |
