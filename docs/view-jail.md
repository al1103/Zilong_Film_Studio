# Ba loại kẹt view trên Shorts và cách repo chống từng loại

Chủ repo (17/12) dán tóm tắt một video nói "view jail" trên YouTube Shorts có ba loại, mỗi loại một
nguyên nhân và một cách thoát, và dặn "đọc và làm theo". File này ghi lại bài học đó thành quy tắc cho
mọi video mới. Video gốc là video bán khoá học; các con số về học viên và thu nhập trong đó là lời tác giả,
không kiểm chứng được, nên không chép vào đây.

| Loại | Dấu hiệu | Nguyên nhân | Cách thoát |
|---|---|---|---|
| 1. Kẹt 0 view | Video mới chỉ vài chục view dù kênh từng lên đều | YouTube nghi spam hoặc nội dung tái sử dụng: đột ngột đăng dày, chất lượng tụt, chép gần nguyên văn một video viral | Nghỉ vài ngày, ngừng đăng dồn, nâng chất lượng, không chép nữa |
| 2. Kẹt 1–10 nghìn | Video nào cũng dừng ở vòng thử 1–10 nghìn view | Ý tưởng, hook hoặc giữ chân chưa đủ mạnh khi YouTube thử với nhóm nhỏ | Làm nội dung tốt hơn thật: ý tưởng mạnh hơn, kịch bản chặt hơn, dựng cuốn hơn, có người review |
| 3. Kẹt ~30 nghìn | Tỉ lệ lướt và giữ chân trông ổn nhưng không bứt lên | Format và cách trình bày giống mọi kênh trong một ngách đã bão hoà | "Niche bending": mang một format đã chứng minh ở ngách khác sang ngách mình lần đầu |

## Quy tắc cho mọi video mới

**Chống loại 1 (spam, tái sử dụng):**
- Kịch bản viết mới từ nguồn đã kiểm (`.facts.md`), không chép lời, cấu trúc câu chữ hay câu chốt của
  video viral nào. Học cấu trúc thì được, chép chữ thì không.
- Không đăng cùng một kịch bản hai lần trên một kênh, kể cả khi đổi kiểu hình. Ví dụ: bản 2D và bản 3D
  của "Fold Paper 42 Times" là cùng một lời đọc; chỉ đăng một bản trên một kênh.
- Giữ nhịp đăng đều. Không đổi đột ngột từ vài video một tuần sang nhiều video một ngày; làm xong một
  loạt thì xếp lịch rải ra, đừng đăng dồn.
- Mỗi video vẫn phải qua QA ≥8/10. Không đăng bản thử, bản lỗi hay bản "cho đủ số".
- `tools/series-check.mjs` báo khi hai brief trong một loạt có chung 8 từ liền nhau trở lên
  (`series.maxSharedWords` trong `shotcraft/retention-rules.json`).

**Chống loại 2 (thua vòng thử 1–10 nghìn):**
- Đây là chỗ các quy tắc giữ chân đang làm: khung mở đầu (`opening`), hook ≤10 từ, twist, câu kết là
  chi tiết mới, một ý mỗi nhịp ([retention-rules.md](retention-rules.md)).
- Agent review kịch bản (`tools/review-script.mjs`) chấm thêm mục **idea**: người lạ trong feed có dừng lại
  vì chủ đề và góc kể này không, và góc kể có khác bản mà các kênh khác đã làm không. Dưới 8 thì sửa
  trước khi dựng. Kịch bản chép từ video viral bị chấm 0.

**Chống loại 3 (giống mọi người):**
- Trước khi chọn chủ đề, ghi một dòng "khác ở đâu" trong `.facts.md`: góc kể mới, format mượn từ ngách
  khác, hoặc sự thật mà đa số bản khác bỏ qua.
- Điểm khác của kênh hiện có: nghịch lý địa lý (đảo đổi nước, điểm xa đất liền nhất) thay vì chỉ đánh
  trận; tiếng hiệu ứng rõ lực; thể loại explainer có vật cầm tay và phép thử nhìn thấy.
- Khi một làn đã chạy đều mà view đứng ở một mức, thử niche bending: chọn một format đang chạy tốt ở ngách
  khác và dựng lại cho chủ đề của mình, giữ nguyên mọi quy tắc sự thật.

## Ý niche bending cho kênh (gợi ý, chưa dựng)

1. **Bình luận bóng đá cho trận đánh:** kể Cannae như một trận cầu trực tiếp, có bảng tỉ số, % kiểm soát,
   phát lại chậm pha bọc lót. Format từ kênh bóng đá, mang sang lịch sử.
2. **Speedrun có đồng hồ chia chặng:** "Zanzibar 1896, any%, 38 phút": đồng hồ chạy ở góc, mỗi mốc là một
   chặng. Format từ kênh game.
3. **Bản tin thời tiết cho biên giới:** "Dự báo ngày 1/8 ở đảo Pheasant: 100% khả năng thành đất Pháp"
   (Tây Ban Nha giữ 1/2–31/7, Pháp giữ 1/8–31/1, theo `pheasant-island.facts.md`). Format từ bản tin TV, mang sang chuyện biên giới lạ.
4. **Patch notes cho lịch sử:** "Bản cập nhật lịch Anh 1752: xoá 11 ngày, sửa lỗi lệch mùa." Format từ
   game. Ngày 2/9/1752 nối thẳng sang 14/9/1752 ở Anh và các thuộc địa (cần ghi nguồn khi làm).
5. **Review sản phẩm cho khoa học:** chấm GPS như một món đồ công nghệ, "Newton cho 1 sao, Einstein cho 5
   sao". Format từ kênh review, mang sang explainer.

Mỗi ý vẫn đi qua brief, `.facts.md`, review và QA như mọi video; nhân vật mới thì dùng tờ có sẵn hoặc vẽ bằng code, để prompt sẵn.
