# Số liệu YouTube thật cho từng video

Mục đích: kịch bản sau học từ chỗ người xem thật sự bỏ đi, thay vì từ điểm tự chấm.

## Nhập một video (khoảng một phút)

YouTube Studio > video > **Analytics** > **Engagement**. Chép "Stayed to watch" và vài điểm trên đường giữ chân (giây:phần trăm):

```bash
node tools/youtube-stats.mjs add examples/comic-history/<tên>.json --stayed 45 --views 1200 --seconds 55 \
  --curve "0:100,2:95,4:88,6:70,8:60,12:48,20:35,30:28,55:18"
node tools/youtube-stats.mjs report
```

- Chỉ có tên, chưa có brief trong repo: `add <tên>`. Thêm `--brief đường/dẫn.json` thì báo cáo mới nói được câu nào đang đọc lúc người xem đi.
- Nhiều video một lần: xuất CSV từ Analytics > Advanced mode rồi `node tools/youtube-stats.mjs import file.csv` (không có đường giữ chân).
- Nhập lại cùng tên là cập nhật, số cũ vẫn giữ trong `history`.

## Dùng ở đâu

- `report`: mỗi video rơi nhanh nhất ở giây nào, lúc đó đang nói câu gì. Từ 3 video mỗi kiểu kể (`shape`) mới so kiểu nào giữ tốt hơn.
- `title-to-brief` (bước dàn ý) và `review-script` tự đọc file này và đưa vào prompt, luôn kèm số video đang có. Dưới 5 video thì
  prompt ghi rõ là chưa đủ để kết luận quy luật.

Hai con số khác nhau: **stayed to watch** là phần người không lướt đi ngay; **average percentage viewed** (`--avg`) là phần video mà
người ở lại đã xem. [Định nghĩa của YouTube](https://support.google.com/youtube/answer/12220281).

## Riêng tư

Repo công khai, số của kênh thì không. File mặc định `data/youtube-stats.json` nằm trong `.gitignore`; đổi chỗ bằng
`YOUTUBE_STATS=/đường/dẫn.json`. Không chép số vào tài liệu hay commit. Khi chạy AI, các dòng tóm tắt được gửi tới nhà cung cấp
model đang dùng (Claude hoặc DeepSeek); không muốn gửi thì trỏ `YOUTUBE_STATS` tới file không tồn tại.
