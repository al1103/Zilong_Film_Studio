# Bộ quy tắc video

Đây là nguồn quy tắc duy nhất. Brief writer (`tools/title-to-brief.mjs`), bộ kiểm brief
(`tools/retention-rules.mjs`), QA (`tools/qa-video.mjs`) và [AGENTS.md](../AGENTS.md) đều trỏ về đây.
Các con số máy đọc được nằm trong `shotcraft/retention-rules.json`.

## Sáu thể loại

Mỗi brief có trường `genre`. Brief writer và QA chọn bộ quy tắc theo trường này.

| `genre` | Dùng cho | Kể theo | Độ dài | Kết |
|---|---|---|---|---|
| `history` (mặc định) | Lịch sử, địa lý, trận đánh, biên giới | Kênh lịch sử: OverSimplified, GeoGlobeTales | 43–65 s | Trả lời câu hỏi của hook, câu cuối ≤14 từ là chi tiết mới |
| `story` | Truyện hư cấu | Phong cách truyện "Ở cái làng này" | 43 s–3 phút, chỉ dài khi hậu quả cần | Một câu cảm xúc ≤12 từ |
| `longform` | Phim lịch sử dài 16:9 | Bản đồ giải thích + rối giấy, cảnh T1–T8 ([longform.md](longform.md)) | 5–25 phút | Câu chốt |
| `explainer` | Khoa học, cơ chế ẩn, công nghệ | Vật cầm tay + chuỗi câu hỏi mở rộng, 3–5 bước đánh số, phép thử nhìn thấy ([explainer.md](explainer.md)) | 43–65 s | Quay về vật cầm tay, nhìn nó khác đi |
| `challenge` | Thử thách N ngày (một việc nhỏ mỗi ngày) | Lời hứa nhỏ có số, bộ đếm DAY x/N luôn trên hình, 2–4 mốc ngày có lịch gạch X, tổng cộng dồn, twist kiểm tra bằng chứng ([challenge.md](challenge.md)) | 30–60 s | Kết quả của phép thử, hoặc tổng tính ra đời thường |
| `habit` | Short "N ngày" bằng chữ, không lời | Một phép thử lặp lại, 18–30 shot, cảnh 3D trong cơ thể ([habit.md](habit.md)) | 15–25 s | Hình mới, không quay về shot 1 |

Brief không có `genre` được tính là `history`; bốn phim comic mẫu đều ghi rõ `"genre": "history"`.
Tạo brief truyện: `node tools/title-to-brief.mjs "<tiêu đề>" --genre story` (hoặc `GENRE=story bash make-title.sh ...`); brief giải thích: `--genre explainer`; thử thách N ngày: `--genre challenge`.

`history`, `story` và `explainer` dùng chung tầng điện thoại và đóng gói và tầng hình ảnh; `longform` dùng tầng hình ảnh với cỡ feed 1/2 và vùng an toàn 16:9 (`formats.long` trong file JSON). Các bản phân tích gốc trong
[`docs/references/`](references/) chỉ là tài liệu nền; khi chúng khác file này thì theo file này.

## Cốt truyện giữ người xem (mọi thể loại, đọc trước tiên)

Chủ repo 23/12: "cái tôi muôn nhát là cốt truyện để giữ chân ngừoi xem". Khi luật khác va với mục này, mục này thắng (trừ
sự thật). Bài học từ Short `zanzibar-38-minutes` đã đăng: người xem bỏ đi nhanh nhất ở giây 4–12, đúng lúc lời kể đã nói hết kết
quả rồi dừng lại giải thích năm và nơi trên bản đồ. Bản chấm cũ cho hook 9, opening 9. Nguồn nghiên cứu và mức tin cậy:
[references/giu-chan-nguoi-xem.md](references/giu-chan-nguoi-xem.md).

1. **5 giây đầu:** thấy một người, biết họ đang định làm gì và chuyện gì sắp hỏng. Không có câu nào chỉ nói năm, nơi, định nghĩa.
   Không mở bằng bản đồ, tờ lịch, bảng tỉ số.
2. **Giữ đáp án:** câu đầu mở một câu hỏi, không nói kết quả. "Cuộc chiến ngắn nhất lịch sử: 38 phút" là câu kết, không phải hook.
   Người lạ đoán được cái kết từ câu đầu thì viết lại câu đầu.
3. **Chuỗi câu hỏi:** mỗi nhịp để lại đúng một điều người xem đang chờ (`ask`), nhịp sau trả lời bằng cách mở điều tệ hơn.
4. **Một người có thứ để mất** (`stakes`), nói sớm. Sự kiện xảy ra với họ hoặc vì họ. Rắc rối tới chậm nhất ở nhịp 3 (`but`).
5. **Bối cảnh chỉ khi cần:** năm và nơi là vài chữ trong một câu có việc đang xảy ra. Không chèn chuyện cũ ngay trước khoảnh khắc
   người xem đang chờ.
6. **Kết trả bằng điều mới:** trả lời câu hỏi, dừng ở một chi tiết có thật, hiểu ngay, lớn ít nhất bằng câu hỏi. Không đọc lại câu đầu.
7. **Không câu khuôn:** "WORTH IT", "ALMOST QUIT", "SAME BODY", "ba điều lạ"... (danh sách `hold.stock`).
8. **Hai góc kể, một người đọc mù chọn.** Theo ai và mở ở khoảnh khắc nào quyết định nhiều hơn câu chữ: 25 cặp kịch bản cùng chủ đề, ba người
   chấm độc lập cùng chọn một bản ở 19 cặp. Nên viết trọn hai bản rồi chọn, đừng gọt một bản mãi.
9. **Không nói giảm để giữ bí mật:** đã nhắc thì gọi đúng tên ("rat poison", không phải "a medicine"); cú sốc đặt ở giữa truyện.
10. **Không khuôn:** tối đa một nửa số nhịp mở bằng "So"/"But" (máy chặn), không dòng "He is <tên>", không nhồi ngày, nơi, họ tên vào một câu.

Thêm ngày 24/12, từ việc viết lại bốn truyện phim vẽ (hai người đọc mù cùng chỉ ra):

11. **Gài gì thì trả đó:** người hay vật đã cho thấy trước cú lật phải quay lại cùng kết cục của nó (bé gái uống trà mà không ai
    nhắc lại là chỗ bị chê đầu tiên). Người viết và người chấm tự giữ.
12. **Không mở câu bằng ngày tháng** ("In 390 BCE, ...", "So on this Monday in 1814, ..."): thẻ trên hình đã ghi năm (máy chặn,
    `checkReaders`).
13. **Hai nhịp liền nhau không cùng mở bằng "So"/"But"** (máy chặn).
14. **Một số đo nói một lần**, bằng thứ người xem hình dung được; không câu bình luận, rào đón hay dẫn nguồn trong lời kể
    ("Roman tradition says" để vào mô tả); không hook bằng ẩn dụ khuôn ("time bomb"), nói vật thật.

**Năm kiểu câu mở** (chủ repo 24/12; học từ skill `hook-writing` của inReels). Chọn đúng một, nhắm ≤ 8 từ khi đọc (máy chặn trên 10):

| Kiểu | Làm gì |
|---|---|
| đảo ngược | nói điều người xem đang tin, rồi bẻ gãy |
| con số tưởng sai | số chính xác, có nguồn, nghe khó tin |
| cái giá trước, chủ đề sau | nói thứ sắp mất rồi mới nói đang kể chuyện gì |
| giữa hành động | vào thẳng khoảnh khắc, không dẫn |
| lời thú nhận | một người thừa nhận điều bất lợi cho mình, có nguồn |

- Không mở bằng câu hỏi mà người xem trả lời "không" là lướt được. Câu mở hứa gì thì đoạn kết trả đúng thứ đó.
- **Lời không nói lại hình:** hình cho thấy cánh cửa thì lời nói ai đã khoá nó. Câu chỉ tả lại khung hình thì cắt.
- Viết hai bản để chọn thì dùng hai kiểu mở khác nhau, không phải hai cách nói một câu.

Đã thử và **không** đưa vào luật (đo ở [references/hoc-kenh-lon.md](references/hoc-kenh-lon.md)): câu dài như kênh lớn, bắt buộc một vật gài sớm.

**Kiểu kể (`shape`)**, chọn một, hai video liền nhau không trùng: `trap` (người xem thấy nguy trước nhân vật), `impossible-job`,
`backfire` (càng chữa càng hỏng), `mystery`, `clock`, `bluff`, `same-test` (một phép thử lặp lại), `choice`.

**Máy làm gì:** `title-to-brief` viết 3 dàn ý khác nhau, viết lời cho hai dàn ý tốt nhất rồi cho người đọc mù chọn; `checkHold` (trong `brief-gate`) chặn hook
lộ kết quả, nhịp 2 chỉ giải thích, thiếu `ask`, thiếu rắc rối, câu cuối lặp câu đầu, câu khuôn, lời quá dài; `review-script` cho một
người lạ **đọc lạnh** 12 giây đầu (không tiêu đề, không dàn ý) và phải ở lại ở cả giây 5 và giây 12; trượt vì truyện thì viết hẳn
dàn ý thứ hai chứ không vá câu. Số YouTube thật của kênh được đưa vào prompt ([so-lieu-youtube.md](so-lieu-youtube.md)).

Mẫu: `examples/story-drafts/` (Zanzibar, dịch nhảy múa, Constantinople, cầu thang 100 ngày viết lại; mới là chữ, chưa có hình).

## Thứ tự ưu tiên khi va nhau

- **history:** sự thật, rồi đọc rõ trên điện thoại, rồi nhịp, rồi cách kể. Cảm xúc chỉ đến sau khi sự thật đã rõ.
- **longform:** sự thật, rồi nhịp, rồi cách kể. Gag dựng thêm phải lộ rõ là gag.
- **story:** đọc rõ trên điện thoại, rồi câu chuyện (tiền đề, hậu quả, cảm xúc), rồi nhịp. Nhịp phục vụ truyện, không cắt truyện cho vừa khung.
- **explainer:** sự thật, rồi đọc rõ trên điện thoại, rồi nhịp, rồi cách kể. Mỗi bước phải đúng và có nguồn trước khi được biến thành hình.
- **challenge:** sự thật, rồi đọc rõ trên điện thoại, rồi nhịp, rồi cách kể. Lời hứa sức khoẻ chỉ nói ở mức nghiên cứu cho phép.

## Tầng chung: điện thoại và đóng gói (cả hai thể loại)

1. **Một ý mỗi nhịp:** mỗi beat một sự kiện, tối đa 2 con số trong lời dẫn.
2. **So sánh đời thường cho số lớn:** mọi số từ 1.000 trở lên có một phép so sánh dễ hình dung ("about a full Wembley Stadium"). Trong comic-history ghi vào trường `compare` của event `number`.
3. **Đọc được trên điện thoại:** chữ to, khối quân to; mỗi phe một màu phẳng, bão hòa, cố định suốt video (có bảng chú thích màu), nhãn trắng đậm; không bản đồ tổng quan nhỏ xíu, nhãn không chồng nhau. Thẻ và nhân vật không nằm trong 20% đáy và mép phải từ 88% chiều ngang trong khoảng 45–85% chiều cao (cột nút).
4. **Phụ đề:** chữ trắng đậm, 2–4 từ một dòng, thấp giữa khung, trong vùng an toàn 9:16.
5. **Nhân vật dạng sticker:** nhân vật phẳng, viền sáng dày (viền thẻ giấy của puppet), mặt to, biểu cảm đơn giản, để tách khỏi nền trên màn hình nhỏ.
6. **Một khuôn hình mỗi làn:** cùng thẻ tiêu đề, bảng màu phe, khung phụ đề cho mọi tập.
7. **Bộ đăng bài:** mỗi video kèm tiêu đề, mô tả, tag, file `.srt` và 3 thumbnail chữ to 2–4 từ, bổ sung cho tiêu đề chứ không lặp lại.
8. **Trộn chủ đề:** xen kẽ trận đánh, biên giới, chuyện lạ; không hai video cùng loại và cùng thời kỳ liền nhau (ví dụ hai thảm họa La Mã); mỗi kênh một ngôn ngữ.

## Khung mở đầu (Shorts dọc, mọi thể loại)

Ba Short đầu tiên (Cannae, Thermopylae, "Why NO Country Wants This Land") chỉ giữ được khoảng 20%
người xem qua giây đầu. Khung 0 chính là ảnh người ta thấy khi lướt feed, nên nó phải tự kéo người xem lại.

1. **Khung 0 sáng, đầy hình:** không mở bằng màn tối, trang giấy trống hay fade-in. Độ sáng khung 0
   ≥ 100 (thang 0–255) và không thấp hơn 80% độ sáng ở giây 1.
2. **Thẻ hook to ngay khung 0:** 2–5 từ, chữ cao ≥ 96 px ở 1080 ngang, giữa vùng an toàn (cao ~40%).
   Trong brief comic là `comic.hook` (`{text, sub, until}`, chuỗi, hoặc `false` để tắt). Không ghi thì
   renderer tự lấy câu đầu của beat 1 (nếu ≤5 từ), hoặc chữ thumbnail 1, hoặc tiêu đề. Thẻ bay đi trước
   thẻ số đầu tiên (mặc định ở 1,8 s).
3. **Chuyển động và tiếng ngay từ khung đầu:** beat 1 vào bằng `punch` (đẩy máy quay vào trong
   0,45 s, kèm rung nhẹ), không lật trang. Nhạc vào từ 0 s, có một tiếng "đập" ở khung 0.
4. **Lời và phụ đề từ 0 s:** dòng phụ đề đầu và `.srt` bắt đầu ở 0 s; Remotion không fade beat đầu.
5. **QA mục `opening`:** đo khung 0, khung 0,25 s và khung 1 s của mọi video dọc. Trượt nếu khung 0 tối,
   có fade-in, chuyển động 0→0,25 s dưới 6 hoặc 0→1 s dưới 12, brief comic lật trang ở beat 1 hay thẻ hook
   quá 5 từ, `.srt` bắt đầu sau 0,1 s. Ngưỡng ở `opening` trong `shotcraft/retention-rules.json`.

## Tầng hình ảnh: bản đồ, chuyển động, khung (cả hai thể loại)

Học hệ ký hiệu của OverSimplified ("vẽ ít để kể nhiều"), không mượn thiết kế của họ. Nguồn nền:
[`references/oversimplified-cach-ve-tranh-chi-tiet.md`](references/oversimplified-cach-ve-tranh-chi-tiet.md), mục 10.

1. **Nhân vật giữ nguyên thiết kế của chủ repo.** Tờ nhân vật, mặt và tư thế hiện có không đổi;
   mỗi nhân vật giữ đúng một dấu hiệu nhận diện (mũ, râu, quân phục hay đạo cụ đã vẽ) suốt mọi cảnh.
   Nhân vật chỉ ra khi quyết định của một người gây hậu quả; phần còn lại để bản đồ kể.
2. **Màu phe cố định:** mỗi phe một màu (A–D, tối đa 4) cộng một màu trung lập. Mũi tên, đất,
   khối quân và cờ của cùng phe dùng cùng họ màu ở mọi cue; event không tự đặt màu riêng.
3. **Bản đồ là bàn cờ:** đường bờ đơn giản, mũi tên dày mọc dần theo hướng đánh, vòng vây khép dần,
   đất đổi màu khi đổi chủ, số lớn chỉ ở bước ngoặt (tối đa 2 thẻ số mỗi nhịp), nhãn địa danh ngắn
   đặt ngoài đường mũi tên. Ranh giới sơ đồ thì ghi là sơ đồ.
4. **Twist đổi bản đồ:** nhịp twist phải có một thay đổi trạng thái bản đồ (tô đất, mũi tên,
   dải, đường hành quân, vết rách); xem tắt tiếng vẫn thấy twist.
5. **Mỗi nhịp một trạng thái hình mới, luôn có thứ đang động;** không khung nào đứng yên quá 3 giây.
6. **Một điểm nhìn chính mỗi khung:** mặt nhân vật, mũi tên hoặc số lớn, không hai thứ cùng lúc.
   Hai thẻ lớn (số, tiêu đề, dấu đóng) cách nhau ít nhất 0,5 giây.
7. **Chuyển động giới hạn:** trượt, xoay, phóng, đổi mặt, rung lặp nhỏ, đổi màu hoặc mũi tên mọc.
   Chuyển động rơi đúng từ khoá của lời kể; cắt cứng theo nhịp.
8. **Thu nhỏ vẫn biết ai là ai:** ở cỡ feed (một phần ba bề ngang điện thoại), chữ thẻ còn ≥10 px
   và nhân vật còn ≥60 px chiều cao.
9. **Thumbnail vẽ riêng,** chi tiết hơn khung trong video, một từ chủ đề rất to, một hai mặt xung đột.
10. **Dựng cảnh trong một khung** (từ khung Pig War trong bản phân tích): trước khi lời kể giải thích,
    hình đã trả lời ở đâu, thời nào, phe nào, bằng cờ hoặc màu phe, quân phục và một đạo cụ bối cảnh.
11. **Nền là trường màu:** một mảng màu lớn cho trời hoặc nền, một dải đất, vài đạo cụ neo bối cảnh;
    không chi tiết nào tranh chú ý với nhân vật hay mũi tên. Chiều sâu bằng chồng lớp và kích thước.
12. **Cắt theo nhịp:** cắt cứng khi đổi nhịp (cảnh nhân vật sang bản đồ và ngược lại), zoom cắt vào
    mặt hoặc chi tiết cho câu chốt; không chuyển cảnh mềm trang trí.
13. **Không sao chép** khuôn mặt, mũ, quân phục, bố cục thumbnail, tên gọi hay gag của OverSimplified.

## Thể loại history: kể theo kênh lịch sử

Nguồn: phân tích OverSimplified và GeoGlobeTales, cùng bài học từ kênh Shorts của chủ repo.

1. **Hook trong 3 giây:** câu đầu tối đa 10 từ, là một người đang gặp chuyện hoặc sắp làm việc khó, chưa nói kết quả. Hình đã chuyển động ngay từ khung đầu. Không chào, không intro, không "trong video này".
2. **Leo thang:** sau hook là 4–6 nhịp tiết lộ, mỗi nhịp 7–25 giây, nhịp sau tăng mức độ so với nhịp trước (nhân → leo thang → cao trào → hậu quả).
3. **Twist** ở đúng chỗ câu chuyện này lật, trong khoảng 45–85% lời dẫn; hook không nhắc trước.
4. **Kết** trả lời câu hỏi của hook; câu cuối tối đa 14 từ là một chi tiết mới, có thật (ai phải trả giá, còn lại gì).
5. **Một sân khấu:** mọi cảnh ở cùng một trang giấy, camera bay liên tục, cứ 2–4 giây có một thay đổi nhìn thấy được (cắt cảnh, vật thể mới, phản ứng, zoom, màu tô). Bản đồ chỉ là mỏ neo ngắn, xem "Sân khấu lịch sử" bên dưới.
6. **Số lớn trên hình:** con số chính của nhịp nằm ngay trong tiêu đề trên màn hình ("300", "480 TCN", "2 ngày").
7. **Tốc độ đọc:** khoảng 180–200 từ/phút, câu ngắn; joke nhẹ chen giữa các sự kiện, không thay sự kiện.
8. **Câu chuyện:** chủ đề người xem đã biết một nửa, đi vào qua người có nhiều thứ để mất nhất hôm đó; năm và nơi nghe được trước hết nhịp 3.
9. **Tiền đề (`premise`)** dẫn đường cho người viết; lời kể không nói ra trước twist. Không dùng nhãn `story`.
10. **Độ dài:** 43–65 giây; rõ ràng quan trọng hơn độ dài cố định.

### Sân khấu lịch sử: bớt bản đồ (chủ repo 18/12)

Chủ repo: "phần lịch sử nâng cấp thêm vì mỗi bản đồ và mũi tên không gây hứng thú giữ chân người xem".
Bản đồ chỉ neo năm và nơi chốn (thường là hook và câu kết); phần lớn thời gian ở nơi chuyện xảy ra:

- **Cảnh vẽ ngoài bản đồ:** panel `kind: "scene"` với bộ dựng lịch sử (tường thành, tháp, tàu, thuyền, trại, nhà,
  làng trên đồi, băng, biển, xích cảng, gỗ lăn, đại bác, mặt trời, trăng, lửa), nhân vật 2D phẳng đứng trong đó.
- **Một người sống trong hậu quả:** puppet `close: true` lấp khung bằng đầu và ngực, dùng cho phản ứng (sốc, buồn, reo).
- **Đồ vật cận cảnh:** sự kiện `prop` (thư, đồng xu, đạn đại bác, lịch, đồng hồ, đồng hồ cát, thùng hàng, chìa khóa).
- **Số đếm chạy:** sự kiện `counter` (số tiền, số giờ, số người tăng dần, có tiếng tích tắc).
- **Chia đôi thì xưa và nay:** panel scene có `split` (ví dụ "Today | Tomorrow").
- **So sánh quy mô** bằng `compare` dưới số, **âm thanh** riêng cho mỗi thứ mới (đồ vật rơi, đồng xu leng keng, đạn rơi
  nặng, số đếm tích tắc), và **cắt cảnh mỗi 2–4 giây**.

Kiểm tra `checkStage` (tools/retention-rules.mjs, mức trong `stage` của shotcraft/retention-rules.json) chặn
make-comic.sh trước khi đọc và dựng, và trừ điểm QA mục `visual`, khi một Short lịch sử: quá 40% lời đọc nằm trên
bản đồ, ít hơn 3 nhịp ở cảnh vẽ, ít hơn 2 cận cảnh (`prop`, `counter` hoặc puppet `close`), hoặc có quãng quá 4 giây
không có gì mới. `STAGE_CHECK=0` bỏ qua cho một lần chạy. Ví dụ mẫu: `examples/comic-history/diomede-tomorrow-island.json`
(bản đồ ở hook, nhịp 2 và câu kết; phòng mua bán 1867, chia đôi Today | Tomorrow, đêm Ice Curtain, vượt biển 1987).
Các brief lịch sử cũ chỉ có bản đồ sẽ không qua bước này; viết lại khi dựng lại.

### Truyện bí ẩn, án thật (`shape: "mystery"`, chủ repo 24/12)

Vẫn là `genre: "history"`, mọi luật ở trên giữ nguyên. Học cách kể từ skill `scary-story-video` của inReels, không dùng dịch vụ của họ.

1. **Mở bằng một chi tiết sai, nói phẳng.** Không báo trước cảm giác, không giải thích. 2–8 giây sau là bối cảnh làm nó tệ hơn.
2. **Mỗi nhịp một manh mối**, làm manh mối trước đáng ngại hơn hoặc loại một cách giải thích.
3. **Kể lạnh:** sự việc tự nó đáng sợ. Không "terrifying", "chilling", "eerie", không "what really happened", không "some say" (máy chặn:
   `hold.stock.mystery`). Câu ngắn, rồi một câu dài hơn.
4. **Cho thấy quanh nó, không cho thấy nó:** phòng trống, đồ vật bỏ dở, thời tiết, bóng lưng. Không xác, máu, hành vi gây án, nhất là
   trong 7 giây đầu và thumbnail ([youtube-policy.md](youtube-policy.md), mục 4).
5. **Kết trung thực:** `spine.question` là câu mà bằng chứng trả lời được. Nguyên nhân còn bỏ ngỏ thì nói thẳng một lần rồi dừng ở
   manh mối chắc chắn cuối cùng; không đưa giả thuyết ra làm đáp án, không bài học.
6. **Người thật:** chỉ dùng điều đã công bố, có nguồn. Không bịa lời, ý nghĩ hay `bubble` cho nạn nhân; không gọi ai là thủ phạm hay nêu
   tên nghi phạm khi chưa bị kết án; bỏ vụ có người liên quan còn sống. `.facts.md` có mục "Còn tranh cãi / chưa biết".

Máy chỉ bắt được chữ ở mục 3; mục 4–6 do A0, A2 và người chấm giữ. Nhạc stem hợp là `mystery`.

## Thể loại story: kể theo phong cách truyện

Nguồn: phân tích series "Ở cái làng này" (`o-cai-lang-nay-kham-pha.md`).

1. **Hook là tiền đề:** câu đầu nói luật của thế giới như một sự thật ("Ở cái làng này, ..."), tối đa 10 từ, trong 3 giây; tới giây 5 đã có một người gặp rắc rối với luật đó. Không chào, không kể một loạt ví dụ trước.
2. **Một tiền đề mỗi video** (`premise`, tối đa 20 từ). Tiêu đề và hook nói nó; mọi nhịp chỉ kiểm chứng đúng tiền đề đó.
3. **Ví dụ nhỏ trước:** một nhịp sớm, trước twist, chứng minh tiền đề bằng một ví dụ nhỏ, cụ thể, buồn cười (`"story": "proof"`).
4. **Một con người chịu hậu quả:** một nhịp sau đó cho một người phải sống với hậu quả tới cuối video (`"story": "human"`). Hậu quả kéo dài theo thời gian, không dừng ở một cú twist.
5. **Hài trước, cảm xúc sau:** lạ → buồn cười → lo → thương. Một câu thoại ngắn làm việc mà nhạc buồn hay lời giảng không làm được.
6. **Twist** thường là một câu thoại đổi nghĩa của luật, rơi vào khoảng 45–85% lời dẫn. 4–8 nhịp sau hook.
7. **Kết** bằng một câu cảm xúc tối đa 12 từ, nhìn lại phần mở đầu và mời xem lại. Không bắt buộc quay về từ khóa của hook.
8. **Chi tiết đời thường là động cơ**, không phải đồ trang trí: người ta ăn gì, chơi gì, nói gì.
9. **Dàn nhân vật quay lại:** một người kể ngôi thứ nhất giọng bình thản (luật càng lạ, giọng càng tỉnh), một gương mặt cho mỗi phe, một nhân chứng, có thể quay lại qua nhiều tập.
10. **Tốc độ đọc:** khoảng 150–200 từ/phút.
11. **Độ dài:** 43 giây đến 3 phút, chỉ dài khi hậu quả cần.
12. **Là truyện hư cấu:** ghi rõ trong mô tả; không dùng người thật; không sao chép làng, nhân vật hay luật của kênh khác.

## Thể loại longform: phim dài 16:9

Chi tiết ở [longform.md](longform.md). Tóm tắt: khung 1920x1080 30 fps; mỗi beat có `scene` (T1–T8) và
`act`; bắt buộc có T2 (dẫn chuyện), T3 (bản đồ) và T7 (thẻ tiêu đề); hook ≤12 từ, 8–80 nhịp, twist ở
50–85%, 140–190 từ/phút, 5–25 phút, không lặng quá 3 s giữa hai câu (nhịp `hold` trừ ra); nhiều nhân vật mỗi phe qua `comic.cast` và `who`; tư liệu thật (T8)
chỉ từ file chủ repo đưa kèm giấy phép, không thì vẽ. `checkScenes` kiểm loại cảnh, số màn, giấy phép
tư liệu và `format: "long"`.

## Thể loại explainer: vật cầm tay + chuỗi câu hỏi

Chi tiết ở [explainer.md](explainer.md). Tóm tắt: câu đầu đặt một vật quen (`explainer.object`) và nghịch
lý của nó, beat 1 có event `prop`; mỗi beat trừ beat cuối có `ask` (câu hỏi lớn hơn, kết bằng "?"); cơ chế
chia 3–5 bước (`step`, tên ở `explainer.steps`), tăng tối đa 1 mỗi beat; bước cuối là twist, đảo hiểu lầm
ban đầu (twist ở 55–80%); một beat `test: true` biến nghi ngờ thành phép thử cạnh nhau (`versus`) trước
hoặc tại twist; kết quay về vật cầm tay. Nguồn ở mô tả và `.facts.md`; phụ đề cháy vẫn giữ. Chỉ học cấu
trúc, không sao chép nhân vật, thương hiệu hay câu chốt của kênh mẫu. `checkExplainer` kiểm các điều này.

## Thể loại challenge: thử thách N ngày

Chi tiết ở [challenge.md](challenge.md). Tóm tắt: hook hứa một việc nhỏ có số và số ngày
(`challenge.daily`, `challenge.days`); mỗi beat có `day` (chỉ tăng); 2–4 `milestone` tăng dần, mốc cuối là
ngày cuối, mỗi mốc có event `calendar`; một beat có `total`; `tone` tô màu phụ đề (pain đỏ, mechanism xanh
lơ, reward vàng); HUD DAY x/N luôn trên hình; 30–60 s; một phép thử nhỏ lặp lại qua các mốc, kết bằng kết quả của nó. `checkChallenge` kiểm các điều
này. Chỉ học định dạng, không chép nhân vật, nhạc hay tiêu đề kênh mẫu; không hứa thay đổi cơ thể.

## Xương sống và móc nối (mọi thể loại, bắt buộc từ 23/12)

Chủ repo 23/12: "nâng cấp cơ mà sau này các video sau này cũng phải tuân theo nguyên tắc mà chất lượng phải tốt. và cốt
truyện phải hay mạch lạc". Brief mới ghi truyện ra trước khi viết lời:

```json
"spine": {
  "who": "Washington's army",            "wants": "a win before the enlistments end",
  "against": "an icy river and a storm", "stakes": "the army goes home and the war is lost", "turn": "the Hessians were worn out, not drunk",
  "change": "men about to go home sign on again",
  "question": "why would a losing army attack on Christmas night?",
  "answer": "crossing the icy river kept the army alive"
},
"beats": [ { "role": "hook", ... },
  { "link": { "how": "but", "why": "the army that attacks has almost no men left" }, "ask": "Can so few men cross?", ... } ]
```

- `how`: `so` (vì thế), `but` (nhưng), `then` (và rồi). `then` tối đa 1 lần mỗi 10 nhịp, không dùng cho cú lật.
- `ask`: điều người xem đang chờ khi nhịp này hết, kết bằng "?"; mỗi nhịp một câu khác; nhịp cuối không có.
- `why` nhắc tới điều đã có ở nhịp trước, viết bằng ngôn ngữ của lời đọc. Town, counter, blink: ghi `link` và `ask` ở câu đầu của mỗi
  nhịp. Habit và roblox (chữ ngắn trên hình): chỉ cần `spine`; habit thêm `checkArc` ngay từ đây.

`checkCoherence` chặn khi: thiếu `spine` hoặc `link`; hook không mở ra `question`; đoạn kết không nói tới `answer`; nhân vật
chính không có ở nửa đầu; `turn` không có trong lời của nhịp twist; `why` không dính gì phần trước; tên riêng mới xuất hiện ở
đoạn kết; hai nhịp kể cùng một ý (≥ 70% từ trùng). Máy chỉ so từ, nên dùng lại từ khoá của lời; truyện có **hay** không là việc
của mục `coherence` trong `review-script` (≥ 8, chỉ ra chỗ nối yếu nhất), `video-reviewer` và `video-approver`.

Chạy: `node tools/brief-gate.mjs brief.json`. Mọi `make-*.sh` dựng từ brief gọi nó trước lời đọc và Blender; `studio.mjs gate`
không cho A2, A5 đạt khi trượt. Brief trước 23/12 (`shotcraft/legacy-briefs.json`) chỉ cảnh báo; không thêm brief mới vào đó.

## Mạch truyện (challenge và habit, QA mục `arc`)

Chủ repo 17/12: video 100 ngày đạt QA 10/10 mà "cách kể truyện có vẻ không hay", vì QA chỉ đếm hook,
nhịp, chữ và nguồn. Từ nay Short challenge và habit chấm thêm mục **arc** (`checkArc`); thiếu một ý là dưới 8:

1. **Vật lộn:** ít nhất 2 khoảnh khắc khó (`tone` pain), lúc khó cuối nằm từ 35% thời lượng trở đi. Lúc khó là của riêng thói quen
   này (nói không hết câu ở tầng 5), không phải "ALMOST QUIT" chung chung.
2. **Biến chuyển:** cảnh `mechanism` hoặc `reward` đầu tiên sau lúc khó cuối là twist, đặt ở 50–88%.
3. **Kết là kết quả của phép thử** đã chạy suốt video (`"test": true` ở ít nhất 3 ngày, lần cuối ở ngày cuối, sau 65%).
4. **Cảnh bên trong gắn với nhân vật (habit):** mỗi chuỗi cảnh bên trong cơ thể (x-ray, mạch máu, cơ, não,
   biểu đồ, body3d) đi ngay sau một cảnh walker (phố, bàn chân, split; thẻ lịch không tính), tối đa 3 cảnh liền.
   Cảnh tim đập nhanh đi sau cảnh nhân vật thở dốc, không đứng một mình để liệt kê bộ phận.

Ví dụ đạt: `examples/story-drafts/stairs-one-sentence-100-days.json`. Các brief 100 ngày cũ không đạt mục này
(giữ nguyên, không dựng lại video).

## Cuốn hút nhất, tò mò từ khung đầu (mọi video, chủ repo 17/12)

Chủ repo: "đổi style kể đi cho cuốn hút hơn siêu siêu cuốn hút ... đẹp nhất có thể ... gây tò mò ngay từ đầu",
rồi "lưu quy tắc này lại". Áp cho mọi thể loại, trên các quy tắc riêng:

1. **Khung đầu là một câu hỏi người xem muốn biết đáp án,** và đáp án chưa lộ (xem "Cốt truyện giữ người xem").
2. **Leo thang rõ:** mỗi nhịp sau phải lớn hơn hoặc khó hơn nhịp trước; một twist mạnh.
3. **Kết có điều mới**, không quay lại cảnh đầu hay câu đầu (chủ repo 23/12: "Bỏ đoạn kết lặp").
4. **Hình đẹp nhất có thể:** 3D khi chủ đề là cơ thể hay vật thể, camera luôn chuyển động có chủ đích, màu kể
   chuyện (xem [habit.md](habit.md)). Chữ không bao giờ chuyển động theo camera.
5. **Gợi ý nâng cấp mỗi video (bắt buộc):** chủ repo 17/12: "vậy tại sao không gợi ý mấy cái đó cho tôi đến khi
   tôi nói mới bảo", rồi 18/12: "sau sẽ là 1 con gợi ý nâng cấp và con chính sẽ quyết định thay tôi đẩy config này
   lên git ko đẩy video lên". Mỗi video chạy `tools/suggest-upgrades.mjs` (3–5 gợi ý chưa dùng, được gì và đánh đổi
   gì, ghi vào `<brief>.review.md` mục "Gợi ý nâng cấp"); con chính tự chọn, làm, lưu config vào git, không đẩy video
   (xem [habit.md](habit.md)).

## Ba loại kẹt view (mọi Short)

Chi tiết ở [view-jail.md](view-jail.md). Tóm tắt: (1) **không tái sử dụng**: kịch bản viết mới, không chép
video viral, không đăng cùng một kịch bản hai lần trên một kênh (kể cả đổi kiểu hình), giữ nhịp đăng đều,
không đăng dồn; `series-check` báo khi hai brief chung ≥8 từ liền nhau. (2) **qua vòng thử 1–10 nghìn**:
các quy tắc giữ chân ở trên, cộng mục `idea` của agent review (chủ đề và góc kể có đủ khiến người lạ dừng
lại và khác bản các kênh đã làm không). (3) **khác mọi người**: ghi một dòng "khác ở đâu" trong `.facts.md`;
khi view đứng một mức thì thử niche bending (mượn format đã chạy ở ngách khác).

## Cách được áp dụng

| Bước | Áp dụng |
|---|---|
| `title-to-brief` | `--genre history\|story\|explainer\|challenge` (mặc định history, hoặc biến `GENRE`). Prompt gồm tầng chung và quy tắc của thể loại; brief có `genre`, `premise`, mỗi beat có `role` (`hook`, `reveal`, `twist`, `payoff`) và `story` (`proof`, `human` hoặc không). Trước khi viết lời có bước 3 dàn ý (`<out>.outline.md`; tắt: `--no-plan` hoặc `PLAN=0`). Brief vi phạm bị trả lại, tối đa 2 lần. Hai dàn ý tốt nhất đều thành kịch bản; người đọc mù chọn (`DUEL=0`: chỉ viết bản hai khi review nói hỏng ở truyện; `RETHINK=0`: không bao giờ). |
| Kiểm brief | `checkBriefRetention` chọn quy tắc theo `genre`: hook, vị trí twist, số nhịp, một ý mỗi nhịp, so sánh cho số lớn. story kiểm tiền đề (có, ≤20 từ, nằm trong tiêu đề hoặc hook), nhịp `proof` trước nhịp `human` và trước twist, câu cuối ≤12 từ; explainer kiểm vật cầm tay, 3–5 bước, chuỗi `ask`, phép thử và twist ở bước cuối (`checkExplainer`); challenge kiểm lời hứa trong hook, `day` chỉ tăng, 2–4 mốc có lịch, tổng cộng dồn (`checkChallenge`). |
| Phụ đề | `chunkCaption` tách tối đa 4 từ mỗi dòng. |
| `tools/review-script.mjs` | **Agent review kịch bản** (chạy sau `title-to-brief` và trong `make-comic.sh`, trước khi dựng). Trước tiên một lượt **đọc lạnh** chỉ thấy lời và hình của giây 0–5 rồi 5–12. Sau đó một model thứ hai đọc cả kịch bản như người đang lướt, ghi người xem đang chờ gì sau mỗi nhịp, chấm 8 mục (idea, hook, opening, escalation, twist, ending, clarity, coherence, đạt từ 8/10), chỉ ra beat người xem dễ bỏ đi nhất và từng chỗ yếu (beat nào, trường nào, vì sao, câu thay thế). Với `--fix`, cho viết lại **chỉ đúng những chỗ đó** (lời đọc, tiêu đề beat, thẻ hook, premise, tiêu đề đăng, chữ thumbnail), giữ nguyên sự thật, rồi review lại (tối đa 2 vòng). Bản sửa nào làm hỏng kiểm tra tự động thì bỏ. Góp ý về phần hình (`events`) ghi vào báo cáo để sửa tay. Báo cáo: `<brief>.review.md` hoặc `out/<tên>.review.md`. Tắt: `REVIEW=0` hoặc `--no-review`; `REVIEW_STRICT=1` dừng dựng khi chưa đạt. Không có thông tin đăng nhập Claude thì bỏ qua và dùng brief gốc. |
| `qa-video` | Lấy thể loại từ `--script brief.json` (hoặc `--genre`). challenge và habit thêm **arc** (mạch truyện, `checkArc`). **hook**: giọng bắt đầu trong 1 giây, 3 giây đầu không đứng hình. `--script` thêm **story** (kết quả kiểm brief) và **speech** (từ/phút theo thể loại). **pacing** phạt đoạn đứng hình ≥1.5 s. Style có dải độ dài (comic-history) thêm **length** theo thể loại; `--layout timeline.json` thêm **layout**; `--kit <base>` thêm **kit** (srt, kit.md, 3 thumbnail). Brief comic hoặc `--layout` thêm **visual** (tầng hình ảnh): phe khai báo và màu cố định, mỗi nhịp có event, thẻ số, điểm nhìn, twist đổi bản đồ (`checkVisual`); cỡ feed của chữ và nhân vật (`checkFeedLegibility`, dùng `smallestPuppetPx` trong báo cáo layout); không đứng hình quá 3 s. |
| `make-comic.sh` | Phụ đề to ở 74,5% chiều cao; nhãn bản đồ có viền giấy; bảng màu phe ở góc trên phải; thẻ tự dịch khỏi vùng nút; `kit.py` xuất `.srt`, `.kit.md`, 3 thumbnail; QA đọc `genre` trong brief. |
| `tools/series-check.mjs` | Kiểm thứ tự đăng một loạt brief theo trường `series` (`kind`, `era`, `subject`, `lang`), và báo khi hai brief chung ≥8 từ lời đọc liền nhau (nội dung tái sử dụng). |
