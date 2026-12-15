# Phân tích kênh Shorts — kiểm tra toàn bộ video đã hoàn thành

Ngày kiểm tra: 15/12/2026. Phương pháp: ffprobe từng file, trích khung hình hook (~1,5 giây), twist và payoff để xem trực tiếp, đọc SRT và publishing kit đi kèm.

**Giới hạn quan trọng:** đây là phân tích nội dung/danh mục, không phải phân tích số liệu. Không có dữ liệu view, subscriber, retention hay CTR được cung cấp; trạng thái đăng bài phần lớn chưa rõ, ngoại trừ Bir Tawil đang được đăng ngày 14/12/2026. Mọi nhận định dưới đây dựa trên chính các file video.

Tổng số: **11 file Short hoàn thành** thuộc 3 làn — 5 file map-story tiếng Anh (trong đó Cannae có 2 bản), 1 video Thermopylae 3D tiếng Anh do người dùng tải lên, 2 video tò mò tiếng Việt, 3 video attention-science tiếng Anh cũ. Alesia mới có gói kịch bản, chưa render. Tất cả đều dọc 1080×1920, 30fps.

---

## 1. Bảng kiểm kê

| Tập | Làn / ngôn ngữ | Thời lượng | Hook | Twist | Kết / loop | Kit / thumbnail |
|---|---|---|---|---|---|---|
| Cannae (bản 216 BC) `cannae-216bc-en-expressive.mp4` | Map-story EN | 45,6s | "The smaller army surrounded the bigger one. How?" | ~28s: hai cánh châu Phi quay vào, kỵ binh đóng cửa sau lưng | Câu hỏi mở: "So why did Hannibal never take Rome?" | Kit EN + 3 thumbnail |
| Cannae (bản final 52s) `cannae-52s-mapstory-en-final.mp4` | Map-story EN | 52,0s | "More than eighty thousand Romans. Hannibal has only about fifty thousand." | ~30s: kỵ binh vòng ra sau, hai cánh khép lại | Loop: "Rome outnumbered them. That is exactly what trapped them." | Kit tiếng Việt cũ (cho bản v4), không thumbnail |
| Teutoburg `teutoburg-mapstory-en.mp4` | Map-story EN | 53,7s | "Three Roman legions marched into a forest. None of them came out." | ~33s: người dẫn đường đáng tin là người giăng bẫy | Câu Augustus: "Varus, give me back my legions!" — loop cảm xúc về hook | Kit EN, không thumbnail |
| Bir Tawil `bir-tawil-43s-en-expressive.mp4` | Map-story EN | 43,1s | "This land belongs to no country on Earth." | ~29s: cả hai nước cùng từ chối Bir Tawil | Một cú chốt: "The land nobody wants is the price of the land both want." | Kit EN + 3 thumbnail |
| Baarle `baarle-mapstory-en.mp4` | Map-story EN | 43,2s | "This border runs through a café table." | ~33s: dời cửa để chọn nước sống (sau khi giải thích hai bộ luật) | Gộp kết + loop: "Nobody redrew the line. It still runs through the table." | Kit EN, không thumbnail |
| Thermopylae (người dùng tải lên) | 3D battle EN | 46,9s | "How did just 300 men stop the world's biggest army?" | Ephialtes bán đường mòn bí mật, quân Ba Tư vòng ra sau | Câu hỏi khán giả: "Would you have stayed?" | Kit EN + 3 thumbnail |
| Shazam `shazam-nghe-the-nao.mp4` | Tò mò VN | 44,7s | "2 giây giữa quán ồn 90 dB — vẫn gọi đúng tên bài." | Tiếng ồn không tạo được đỉnh phổ bền; khớp hash theo cùng khoảng thời gian | "Shazam không hiểu bài hát. Nó khớp hình dạng phổ của bản thu." | Không kit, không thumbnail |
| TikTok AI `tiktok-biet-anh-ai.mp4` | Tò mò VN | 52,3s | "Bạn không khai báo, TikTok vẫn gắn nhãn AI." | Lớp ba: mô hình phát hiện chỉ là ước lượng, không có nhãn ≠ ảnh thật | "Nó chỉ đọc dấu vết file mang theo — và gắn nhãn khi đủ chắc." | Kit VN + 3 thumbnail |
| Regain Focus `regain-focus-short-en.mp4` | Attention EN | 54,8s | "You don't have a focus problem." | Attention residue; bỏ cám dỗ thay vì chống bằng ý chí | Loop về bảo vệ sự chú ý | Kit chung batch attention, không thumbnail |
| Why You Don't Have a Focus Problem (fixed) | Attention EN | 55,7s | "You don't have a focus problem. You have an attention residue problem." | Thuế chuyển việc; "the return is the rep" | Loop | Kit chung, không thumbnail |
| 10s Attention Test (fixed) | Attention EN | 10,1s | "Every time you check your phone, your brain pays a focus tax." | Không có twist — một ý duy nhất | "One task. One tab. Protect your attention." | Kit chung, không thumbnail |

Alesia: có gói tập + SRT tiếng Anh, chưa render.

---

## 2. Định vị kênh: một kênh hay ba làn?

Lời hứa mạnh nhất trong 3 giây đầu thuộc về làn map-story tiếng Anh: một nghịch lý nhìn thấy trên bản đồ — quân ít hơn bao vây quân đông hơn, mảnh đất không nước nào muốn, biên giới cắt qua bàn cà phê. Khán giả mới hiểu ngay kênh này bán cái gì: **bản đồ + nghịch lý + một cú lật**.

Vấn đề là hiện tại có ba lời hứa khác nhau cùng tồn tại:

1. **Map-story EN** (Cannae, Teutoburg, Bir Tawil, Baarle, Alesia sắp tới) — khán giả quốc tế, lịch sử/địa lý.
2. **Tò mò VN** (Shazam, TikTok AI) — khán giả Việt, cơ chế ẩn sau công nghệ.
3. **Attention-science EN** (3 video focus cũ) — khán giả self-improvement/Stoicism, phong cách whiteboard.

Ba làn này khác nhau cả ngôn ngữ, chủ đề lẫn phong cách hình. Nếu đăng chung một kênh, thuật toán khó xác định khán giả lõi: người xem Bir Tawil tiếng Anh sẽ bị đề xuất Shazam tiếng Việt và ngược lại; tỷ lệ xem hết của video "lạc làn" sẽ kéo tín hiệu kênh xuống. Playlist không giải quyết được chuyện này, vì Shorts được phân phối theo từng video tới khán giả lạnh, không theo playlist.

Thermopylae là trường hợp riêng: cùng chủ đề trận chiến cổ đại và tiếng Anh với làn map-story, nhưng hình 3D hoàn toàn khác bản đồ giấy/sơ đồ. Nó có thể đóng vai tập thử nghiệm phong cách, nhưng nếu đăng xen kẽ thường xuyên, khán giả sẽ không nhận ra "mặt" của kênh trong feed.

---

## 3. So với chuẩn GeoGlobeTales (nghiên cứu 10/12/2026)

GeoGlobeTales: hook nghịch lý 2–3 giây đầu, so sánh quy mô quen thuộc, 4–6 nhịp leo thang, twist ở 60–75%, payoff loop, không CTA nói; thời lượng trung vị khoảng 82 giây.

**Điểm khớp tốt:**
- Hook nghịch lý: cả 5 tập map-story đều mở bằng nghịch lý trong 4 giây đầu, đúng công thức.
- Nhịp leo thang: mỗi cue là một trạng thái bản đồ mới, không khung hình đứng yên quá vài giây ở các bản sơ đồ tối (Teutoburg, Baarle).
- Twist đúng vùng: Cannae 216 ở ~62%, Teutoburg ~61%, Bir Tawil ~67%, Baarle ~76% (hơi muộn nhưng là hệ quả nhân–quả nên chấp nhận được).
- Kết một cú chốt gộp loop (Baarle, Bir Tawil) — kỷ luật này còn chặt hơn nhiều video tham chiếu.

**Điểm khác biệt — ngắn hơn và nhanh hơn:**
- Các tập này dài 43–54 giây so với trung vị ~82 giây của GeoGlobeTales. Ngắn hơn giúp tỷ lệ xem hết và loop dễ hơn, nhưng cái giá là ít đất cho so sánh quy mô quen thuộc (kiểu "bằng một sân bóng", "dài hơn London–Moscow") — thứ GeoGlobeTales dùng để khán giả *cảm* được con số. Hiện tại các con số 86.000 vs 50.000, 2.060 km² đứng một mình, chưa có mốc so sánh đời thường.
- Vì ngắn, mật độ thông tin cao: Bir Tawil cue 3–6 dồn hai năm, hai đường biên, hai mảnh đất, hai quốc gia trong 20 giây. Kịch bản đã đúng nhân–quả, nhưng khán giả xem một lần trên điện thoại vẫn có thể lạc nếu màu đường biên không giữ cố định.
- Độ dài hiện tại không phải vấn đề — tiêu chí người dùng đã chốt là truyền đạt cho người xem hiểu, không ép 52 giây. Nhưng nếu một tập cần thêm một cue so sánh quy mô, cứ để nó dài 55–65 giây.

---

## 4. Điểm yếu và rủi ro (có bằng chứng từ khung hình)

**a) Hai bản Cannae — chỉ đăng một bản.**
Khung hình cho thấy rõ: bản 216 BC có khối quân xanh dương La Mã và khối xám Hannibal to, mũi tên lớn, hình "cái cung" cong lại đọc được ngay ở cỡ điện thoại. Bản final 52s là bản đồ giấy toàn cảnh Italy, cụm quân rất nhỏ ở giữa khung, nhãn "ADRIATIC SEA" đè lên chữ Italy, nhân vật Hannibal/Roman Legions ở sát đáy — vùng giao diện TikTok/Shorts che. **Bản đăng là `cannae-216bc-en-expressive.mp4`**; bản final giữ làm lưu trữ, không đăng cả hai (trùng chủ đề, tự cạnh tranh, khán giả thấy lặp).

**b) Nhận diện hình ảnh chưa thống nhất trong cùng một làn.**
Ba phong cách đang cùng tồn tại: bản đồ giấy nhạt (Cannae final, Bir Tawil — chữ và đường biên mảnh, độ tương phản thấp), sơ đồ tối có thẻ tiêu đề và phụ đề hộp (Teutoburg, Baarle — rõ nhất trên điện thoại), và bản đồ giấy màu có khối quân lớn (Cannae 216). Giọng đọc nam Anh trầm đã thống nhất, nhưng "mặt" hình thì chưa. Khán giả lướt feed chưa nhận ra kênh chỉ bằng một khung hình. Cần chốt một mẫu: đề xuất mẫu sơ đồ tối của Teutoburg/Baarle (thẻ tiêu đề lớn, chú giải màu cố định, phụ đề hộp ở dưới) hoặc mẫu khối quân lớn của Cannae 216 cho trận chiến — và dùng nhất quán.

**c) Chủ đề nặng về La Mã/trận chiến.**
Trong 6 tập EN lịch sử: Cannae, Teutoburg, Thermopylae đều là trận chiến cổ đại, hai tập là thảm họa của La Mã; Alesia sắp tới cũng La Mã. Chỉ Bir Tawil và Baarle là biên giới/địa lý. Nếu đăng liên tiếp các trận La Mã, kênh dễ bị đóng khung "kênh trận chiến La Mã" và khán giả địa lý của Bir Tawil/Baarle không ở lại. Cần xen kẽ trận chiến/biên giới và mở sang thời đại khác.

**d) Thumbnail/title chưa đồng đều.**
Cannae 216, Bir Tawil, Thermopylae, TikTok AI có đủ kit + 3 thumbnail với cặp title/thumbnail bổ sung nhau. Teutoburg và Baarle có kit nhưng chưa có thumbnail. Shazam không có kit lẫn thumbnail. Làn attention chỉ có kit chung của batch, không thumbnail. Trước khi đăng Teutoburg/Baarle/Shazam cần bổ sung thumbnail theo cùng hệ: chữ lớn đọc được khi thu nhỏ, không lặp lại title.

**e) Nhãn nhỏ và vùng giao diện.**
Ở các bản bản đồ giấy (Cannae final, Bir Tawil), nhãn địa danh nhỏ và đường biên mảnh khó đọc trên điện thoại; nhân vật ở đáy khung Cannae final nằm trong vùng nút bấm/phụ đề của nền tảng. Các bản sơ đồ tối đã tránh được lỗi này nhờ thẻ tiêu đề và phụ đề hộp.

**f) Trộn ngôn ngữ.**
Hai video tiếng Việt nằm giữa danh mục tiếng Anh là rủi ro định vị lớn nhất nếu đăng chung kênh (xem mục 2 và 6).

---

## 5. Bảng điểm từng tập (1–5)

| Tập | Hook | Rõ ràng | Twist | Loop/kết | Sẵn sàng đăng | Nhận xét một dòng |
|---|---|---|---|---|---|---|
| Cannae 216 BC | 5 | 5 | 4 | 4 | 5 | Khối quân lớn, cái cung cong lại nhìn là hiểu; kết bằng câu hỏi mở thay vì loop. |
| Cannae final 52s | 4 | 2 | 4 | 5 | 2 | Kịch bản loop tốt nhưng hình toàn cảnh quá nhỏ, nhãn đè chữ — không đăng bản này. |
| Teutoburg | 5 | 4 | 5 | 5 | 3 | Hook mất tích + twist phản bội + câu Augustus là bộ ba mạnh nhất; thiếu thumbnail. |
| Bir Tawil | 5 | 3 | 4 | 5 | 5 | Nghịch lý và câu chốt xuất sắc; đoạn hai đường biên dày thông tin, hình giấy nhạt. |
| Baarle | 5 | 4 | 3 | 5 | 3 | Hook bàn cà phê hiểu trong một giây; twist nhẹ vì là hệ quả đời sống, không phải cú lật. Thiếu thumbnail. |
| Thermopylae | 5 | 4 | 4 | 3 | 5 | Số 300 vs đế chế rất hút; phong cách 3D lạc với làn bản đồ, kết bằng câu hỏi. |
| Shazam | 4 | 4 | 4 | 4 | 2 | Cơ chế hash kể rõ bằng hình; chưa có kit/thumbnail. |
| TikTok AI | 5 | 4 | 4 | 5 | 5 | Hook nghịch lý + giới hạn trung thực ở cuối; sẵn sàng đăng nhất ở làn VN. |
| Regain Focus | 3 | 3 | 3 | 4 | 3 | Whiteboard chữ nhỏ, nhiều khoảng trống; thuộc làn cũ. |
| Why You Don't Have a Focus Problem | 3 | 3 | 3 | 4 | 3 | Trùng ý với Regain Focus, đăng cách nhau nếu còn dùng. |
| 10s Attention Test | 3 | 4 | 1 | 3 | 3 | Một ý duy nhất, hợp làm mồi dẫn sang video dài hơn cùng làn. |

---

## 6. Bước tiếp theo cụ thể

**Thứ tự đăng đề xuất (làn EN map-story, xen kẽ trận chiến/biên giới):**
Bir Tawil (đang đăng) → Baarle → Cannae 216 BC → Teutoburg → Alesia (sau khi render) → Thermopylae như tập thử phong cách 3D. Lý do: sau Bir Tawil là một tập biên giới nhẹ (Baarle) để khán giả địa lý ở lại, rồi mới tới trận chiến mạnh nhất (Cannae 216), tránh hai thảm họa La Mã liên tiếp.

**Sửa trước khi đăng:**
1. Làm thumbnail cho Teutoburg và Baarle theo hệ hiện có (chữ lớn, bổ sung title, không lặp).
2. Chốt một mẫu hình cho làn map-story và áp cho mọi tập mới; không đăng bản Cannae final 52s.
3. Thêm một mốc so sánh quy mô đời thường cho mỗi tập mới (diện tích, khoảng cách, quân số) — vay đúng chiêu mạnh nhất của GeoGlobeTales.
4. Shazam: làm kit + thumbnail nếu đăng ở kênh tiếng Việt.

**5 đề tài tiếp theo hợp map engine, xen kẽ trận chiến/biên giới/tò mò:**
1. **Alesia, 52 BC** (trận chiến — đã có gói kịch bản): hai vòng tường, vây người rồi bị vây.
2. **Diomede** (biên giới): hai đảo Nga–Mỹ cách nhau ~4 km nhưng chênh nhau gần một ngày.
3. **Agincourt, 1415** (trận chiến): bùn và cọc gỗ nhốt kỵ binh Pháp đông hơn — đổi thời đại khỏi La Mã.
4. **Pháp giáp Brazil** (biên giới): biên giới dài nhất của Pháp là với Brazil nhờ Guyane.
5. **Hattin, 1187** (trận chiến): đạo quân đi xa khỏi nước, đối thủ chỉ cần chờ — cần hiệu ứng khát/nắng.

**Khuyến nghị định dạng kênh — quan trọng nhất:**
**Tách hai kênh: một kênh tiếng Anh map-story (lịch sử/địa lý) làm kênh chính, một kênh tiếng Việt tò mò/cơ chế ẩn.** Làn attention-science tiếng Anh tạm dừng hoặc để riêng, không trộn vào kênh map-story. Lý do: ba làn khác ngôn ngữ, khác lời hứa, khác khán giả lạnh mà thuật toán phân phối tới; trộn chung làm loãng tín hiệu và khán giả của làn mạnh nhất (map-story EN, nơi đã có 4 tập sẵn sàng + Alesia) sẽ bị pha bởi video lạc làn. Nếu chỉ giữ một tài khoản, hãy chọn map-story EN làm định vị duy nhất của kênh đó và đăng video tiếng Việt ở nơi khác.
