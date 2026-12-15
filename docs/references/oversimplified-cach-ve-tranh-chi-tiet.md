# OverSimplified — phân tích chi tiết cách vẽ tranh và animate
## Hệ thống nhân vật, biểu cảm, nền, bản đồ, bố cục, chuyển động, pipeline và bản spec áp dụng

_Kiểm tra 15/12/2026. Báo cáo này tập trung vào **cách vẽ**, không lặp lại số liệu
kênh. Nền tảng: `oversimplified-phan-tich-chi-tiet.md`,
`oversimplified-ngan-dai-phan-tich.md`,
`tong-hop-phan-tich-kenh-va-cong-thuc-giu-chan.md` và research notes 10/12/2026._

**Bằng chứng hình ảnh đã soi trực tiếp trong lần này:** thumbnail độ phân giải cao
và 15 khung hq1/hq2/hq3 (khung YouTube tự trích ở đầu/giữa/cuối video) của 5 video
có ID kiểm chứng được từ nguồn công khai:

| Video | ID | Thời kỳ |
|---|---|---|
| WW1 Part 1 | `dHSQAEam2yc` | 2016, mở lạnh |
| WW2 Part 1 | `_uk_6vfqwTA` | 2018, tentpole |
| The Cold War Part 1 | `I79TpDe3t2g` | 2019, tentpole |
| The Pig War | `QLq6GEiHqR8` | 2021, Mini-War dài |
| Second Punic War Part 3 | `1BVJzaXv3rk` | 2025, cổ đại dài |

**Giới hạn bằng chứng:** không có file nguồn, không có bài phỏng vấn kỹ thuật từng
bước của Stuart Webster trong nguồn truy cập được. Công cụ Photoshop + After
Effects được kênh ghi trong mô tả video (thấy ở Cold War Part 1 và WW2) — đó là
fact. Mọi suy luận về layer, rig, keyframe, thư viện tài sản đều được ghi là
*suy ra từ hình và công cụ*, không phải lời xác nhận của kênh. Thời gian sản xuất
từng video, số cảnh/phút và joke/phút thật **chưa kiểm chứng được**; không bịa
con số. Thumbnail thường được vẽ chi tiết hơn khung trong video — báo cáo tách rõ
hai thứ này.

---

## 0. Kết luận về cách vẽ trong một trang

OverSimplified không vẽ “đơn giản vì không biết vẽ”. Họ vận hành một **hệ ký hiệu
thị giác** gồm bốn lớp, mỗi lớp chỉ làm một việc:

1. **Nhân vật = một đầu tròn + một dấu hiệu.** Mũ, râu, quân phục hoặc đạo cụ nói
   ngay đây là ai; phần còn lại của cơ thể gần như giống hệt nhau ở mọi nhân vật.
2. **Cảm xúc = lông mày + miệng + tư thế.** Không cần cơ mặt thật; ba biến số này
   đủ diễn giận, sốc, thì thầm, khinh, hoảng, tự mãn ở kích thước điện thoại.
3. **Bản đồ = bàn cờ quan hệ.** Khối quốc gia có mắt, màu phe cố định, mũi tên
   dày, cờ và số lớn. Bản đồ không chính xác khảo sát; nó chính xác về *ai ở đâu,
   ai tiến về phía nào, ai bị kẹt*.
4. **Chuyển động = thay đổi trạng thái, không phải diễn xuất mượt.** Trượt, xoay,
   phóng, đổi miệng/mắt, mũi tên vẽ tiếp, màu lãnh thổ đổi. Mỗi giây có ít nhất
   một thứ động, nhưng gần như không có chuyển động khung-hình-một kiểu hoạt hình
   truyền thống.

Hệ này rẻ ở nét vẽ nhưng đắt ở **mật độ quyết định**: mỗi khung phải chọn đúng
dấu hiệu, đúng tư thế, đúng trạng thái bản đồ cho câu thoại đang chạy. Đó là lý
do video tốn nhiều tháng dù hình trông đơn giản — thời gian nằm ở nghiên cứu,
viết gag và đồng bộ hàng nghìn beat hình với lời kể, không nằm ở độ phức tạp của
một khung.

---

## 1. Cấu tạo nhân vật

### 1.1. Tỷ lệ và hình khối gốc

Nhân vật chuẩn gồm:

- **Đầu tròn hoặc oval rất lớn**, chiếm khoảng một phần ba tới gần một nửa chiều
  cao nhân vật trong cảnh thoại; trong thumbnail đầu còn lớn hơn nữa để đọc ở
  kích thước feed.
- **Mắt chấm** hai điểm đen, không tròng trắng trong cảnh thường; mắt mở to, mắt
  xoắn, mắt X chỉ xuất hiện khi gag cần.
- **Không mũi, không tai** trong thiết kế gốc. Khi cần chân dung lãnh đạo nổi
  tiếng, mũi và nếp nhăn được thêm như lớp chi tiết riêng (Churchill, Hannibal,
  Scipio trong thumbnail), nhưng khung trong video thường quay về mặt tối giản.
- **Thân ống/blocky**: một khối chữ nhật bo góc làm áo/quân phục, vai hẹp, gần
  như không có cổ.
- **Tay chân que linh hoạt**: đường cong mảnh, khớp không cố định, tay có thể dài
  ra, cong vòng, chỉ, vung, ôm, cầm đạo cụ mà không cần giải phẫu.
- **Chân ngắn hoặc bị thân che**: nhân vật thường đứng như một quân cờ; khi chạy,
  chân que và độ nghiêng thân tạo cảm giác chuyển động thay cho chu trình chạy thật.

Tỷ lệ này có ba tác dụng: mặt đủ lớn để biểu cảm đọc được trên điện thoại; thân
đủ đơn giản để thay quân phục là đổi vai; tay que đủ tự do để diễn mọi tư thế mà
không phải vẽ lại cơ thể.

### 1.2. Nét và màu

- **Viền đen rõ, tương đối đều**, bao quanh đầu, thân, mũ và đạo cụ. Viền là thứ
  tách nhân vật khỏi nền bản đồ nhiều màu.
- **Tô màu phẳng** là mặc định: một màu da kem/trắng, một màu áo, một màu mũ.
  Bóng đổ và gradient xuất hiện chọn lọc — mạnh hơn ở thumbnail, nền trời, mặt
  lãnh đạo cận cảnh — nhưng không phá mặt phẳng chung.
- **Màu phe là mã thông tin**, không phải trang trí: quân phục, cờ, khối lãnh thổ
  và mũi tên của cùng một phe dùng họ màu nhất quán trong một video.
- Da nhân vật thường giữ một tông kem cố định để mọi khuôn mặt thuộc cùng một thế
  giới; khác biệt nằm ở tóc, râu, mũ và áo.

### 1.3. Một dấu hiệu nhận diện

Đây là luật quan trọng nhất của hệ nhân vật: **mỗi nhân vật chỉ cần một dấu hiệu
không đổi**.

| Loại dấu hiệu | Ví dụ quan sát được | Chức năng |
|---|---|---|
| Mũ/mũ bảo hiểm | Mũ cối lính WW1, mũ cao bồi/nón rộng Pig War, mũ giáp Hannibal | Nghề, thời đại, phe |
| Râu/tóc | Râu Hannibal, tóc mái Hitler, đầu hói Churchill/Scipio | Chân dung rút gọn |
| Quân phục | Áo nâu lính WW1, áo khoác đỏ La Mã, quân phục xanh/đen | Phe và cấp bậc |
| Đạo cụ | Xì gà Churchill, kiếm Hannibal/Scipio, súng trường, bia, giấy lệnh | Tính cách hoặc gag |
| Bịt mắt/thương tích | Hannibal một mắt | Tiểu sử nén thành hình |

Khán giả không đọc tên mỗi lần nhân vật xuất hiện; họ nhận dấu hiệu. Vì vậy dấu
hiệu **không được đổi** giữa các cảnh. Nếu đổi mũ, nhân vật coi như đổi người.

### 1.4. Khối quốc gia có mắt

Quốc gia được vẽ như **khối bản đồ có mắt**, đôi khi có tay, miệng hoặc cờ cắm
trên lãnh thổ. Khối nước có thể nhìn, sợ, giận, tham, bị ép, bị cắt, đổi màu.
Kỹ thuật này biến quan hệ quốc tế — thứ trừu tượng nhất trong lịch sử — thành
diễn xuất: hai khối nước đối mặt nhau là hai nhân vật đang cãi nhau.

Trong khung Cold War đã soi, mặt lãnh đạo được phóng lớn như chân dung cắt dán
trên nền lửa, trong khi bản đồ và nhân vật que giữ vai trò kể chuyện. Sự pha trộn
này cho thấy kênh không bị khóa vào một chất liệu: **ký hiệu nào đọc nhanh nhất
thì dùng ký hiệu đó**, kể cả ảnh thật cắt dán cho gag sponsor/merch.

### 1.5. Đám đông và quân đội

Quân đội không vẽ từng người khác nhau. Cách vẽ quan sát được:

- **Lặp một mẫu lính** thành hàng/cụm, đổi hướng đầu và góc tay rất nhẹ.
- **Chồng lớp** để tạo cảm giác đông: hàng sau cao hơn, nhỏ hơn hoặc bị che một phần.
- **Đống quân ngã** thành một khối hài: nhiều đầu/mũ chồng lên nhau, một nhân vật
  đứng trên đống đó tuyên bố chiến thắng (khung Second Punic Part 3).
- **Cờ thay cho quân** trên bản đồ chiến dịch: mỗi lá cờ nhỏ là một đạo quân,
  như khung Battle of the Marne với cờ Pháp/Anh/Đức và nhãn “GAP”.
- **Tỷ lệ bị bóp méo có chủ đích:** tướng cao lớn hơn lính, voi và pháo lớn hơn
  người khi chúng là điểm của câu chuyện; ngược lại quân đông bị nén thành khối.

Nguyên tắc: đám đông là **mật độ và hướng**, không phải chân dung. Khán giả cần
thấy bên nào đông hơn, bên nào đang vỡ, không cần đếm từng lính.

### 1.6. Tay, đạo cụ, vũ khí

Tay que thường kết thúc bằng một đường cong hoặc nắm tay đơn giản; khi cầm vật,
đạo cụ được vẽ lớn hơn thực tế và đặt đúng hướng đọc. Kiếm, súng, cờ, giấy lệnh,
cốc bia, xì gà đều là **biểu tượng một nét**: nhìn hình dáng là biết vật gì.
Vũ khí hiếm khi chi tiết cơ khí; nó chỉ cần nói “đây là phía đang tấn công”.

---

## 2. Biểu cảm và diễn xuất bằng tư thế

### 2.1. Ba biến số cảm xúc

| Biến số | Các trạng thái chính | Cảm xúc tạo ra |
|---|---|---|
| Lông mày | Phẳng, xếch lên, chúc xuống, một bên nhướng | Bình thản, ngạc nhiên, giận, khinh/nghi ngờ |
| Miệng | Đường thẳng, cong xuống, mở O, răng nghiến, cười lệch | Khô khan, buồn, sốc, giận, tự mãn |
| Mắt | Chấm, nheo, mở to, nhìn lệch, X, xoắn | Trung tính, nghi ngờ, hoảng, chết/ngất, say |

Chỉ ba biến số này, kết hợp với giọng kể, đủ cho gần như mọi beat. Mặt càng ít
chi tiết, thay đổi nhỏ càng nổi: một lông mày xếch trên mặt trống đọc rõ hơn một
khuôn mặt thật nhăn mày.

### 2.2. Tư thế là diễn xuất chính

Nguồn phân tích phong cách ghi nhận nhất quán: nhân vật **vung tay, gật/lắc đầu,
nheo mắt, thì thầm, đổi hướng**; không cảnh nào đứng yên kể cả cảnh hai người nói
chuyện. Các tư thế cốt lõi:

- **Nghiêng đầu/thân về phía trước:** đe dọa, tò mò, thì thầm âm mưu.
- **Ngả ra sau:** sốc, né tránh, bị át vía.
- **Tay chỉ thẳng:** ra lệnh, buộc tội, chỉ vào bản đồ.
- **Hai tay giơ lên:** đầu hàng, ăn mừng, hoảng loạn, “tôi không biết”.
- **Quay lưng/bước đi:** khinh thường, bỏ rơi, rút lui.
- **Rung/lắc nhỏ liên tục:** giận, lạnh, sợ, cười — chuyển động lặp rẻ nhưng
  giữ khung sống.
- **Đứng trên đống quân/bàn/bản đồ:** quyền lực và tự mãn được vẽ thành chiều cao.

Diễn xuất này giống sân khấu hài hơn hoạt hình điện ảnh: tư thế phải đọc được
trong một khung tĩnh, vì khán giả có thể chỉ nhìn lướt khi nghe lời kể.

### 2.3. Vì sao đọc được ở kích thước điện thoại

Đầu lớn, mặt trống, viền đen, nền ít chi tiết, một dấu hiệu duy nhất. Bốn yếu tố
đó tạo **tương phản hình–nền** rất cao. Khi thu nhỏ, khán giả vẫn phân biệt được
ai đang giận, ai đang sợ, phe nào đang tiến. Đây là tiêu chuẩn bạn nên áp cho
mọi khung map-story: thu nhỏ xuống kích thước feed, nếu không còn biết ai là ai
thì khung đó hỏng, dù xem full màn hình rất đẹp.

---

## 3. Nền và bối cảnh

### 3.1. Nền là trường màu, không phải tranh phong cảnh

Nền thường gồm:

- Một **mặt phẳng màu lớn** cho trời/tường/sân khấu.
- Một **dải đất/sàn** ở phần dưới để nhân vật đứng.
- Vài **đạo cụ neo bối cảnh**: cây, nhà, lều, bàn, cửa sổ, pháo đài, tàu.
- Gradient nhẹ ở trời hoặc cảnh đêm khi cần cảm xúc; còn lại màu phẳng.

Khung Pig War đã soi cho thấy đúng công thức: trời xanh, đồi xa, mặt nước, cỏ
xanh, nhà kho, xe ngựa, cờ hai phe — đủ để biết “biên giới Mỹ–Anh, thế kỷ 19”
trong một giây, nhưng không chi tiết nào tranh chú ý với nhân vật.

### 3.2. Thiết lập cảnh trong một khung

Mỗi cảnh mới trả lời ba câu bằng hình trước khi lời kể giải thích: **ở đâu, thời
đại nào, phe nào đang có mặt**. Cờ, quân phục và một đạo cụ bối cảnh làm việc đó.
Nhờ vậy chuyển cảnh không cần dòng chữ “năm 1859, đảo San Juan” kéo dài; bản đồ
và cờ đã nói trước.

### 3.3. Chiều sâu tối thiểu

Chiều sâu được tạo bằng chồng lớp và kích thước, không bằng phối cảnh phức tạp:
nhân vật chính lớn ở tiền cảnh, quân/đạo cụ nhỏ ở hậu cảnh, đồi/trời phẳng phía
sau. Thumbnail Hannibal Part 3 đi xa hơn — chiến trường có phối cảnh, voi, pháo,
sét — nhưng đó là **tranh quảng cáo**, không phải nhịp vẽ của mọi khung trong
video. Trong video, chiều sâu sâu hơn sẽ làm chậm sản xuất và rối bản đồ.

### 3.4. Gag nền

Gag ẩn ở nền — vịt giấu trong Henry VIII, cửa hàng mũ lông, khoai tây biết nói
cạnh cừu trong thumbnail Pig War, chữ trên giấy lệnh “Do drills and stuff” trong
khung WW1 — thưởng người xem tinh mắt và tạo khung hình chia sẻ được. Nhưng gag
nền luôn **nhỏ hơn gag chính** và không chứa thông tin bắt buộc. Nếu khán giả bỏ
lỡ gag nền, câu chuyện vẫn hiểu trọn.

---

## 4. Ngữ pháp vẽ bản đồ

### 4.1. Bản đồ là bàn cờ, không phải atlas

Bản đồ OverSimplified giữ đúng quan hệ không gian cần cho câu chuyện và bỏ mọi
chi tiết không phục vụ beat: đường bờ biển được đơn giản hóa, lãnh thổ tô một màu
phe, biển là trường xanh đậm, nước trung lập xám/nhạt. Khung bản đồ thế giới
trong WW2 đã soi: đất đỏ trên biển xanh đen — một màu kể toàn bộ tham vọng lãnh
thổ, không cần nhãn từng nước.

### 4.2. Các yếu tố bản đồ và chức năng

| Yếu tố | Cách vẽ | Chức năng kể chuyện |
|---|---|---|
| Khối quốc gia | Hình lãnh thổ đơn giản, tô màu phe, có mắt khi cần diễn | Quốc gia thành nhân vật |
| Biên giới | Đường viền rõ; đổi màu khi bị chiếm | Hệ quả lãnh thổ nhìn thấy ngay |
| Mũi tên dày | Cong hoặc thẳng, đầu mũi tên lớn, thường đỏ | Động từ: tấn công, vòng vây, rút lui |
| Cờ nhỏ | Cờ quốc gia cắm theo cụm | Đạo quân/vị trí mà không vẽ lính |
| Khối quân/chấm | Cụm nhân vật lặp hoặc khối màu | Mật độ và hướng vỡ trận |
| Số lớn | Quân số/năm/thương vong đặt giữa bản đồ | Đóng dấu quy mô ở bước ngoặt |
| Nhãn ngắn | Tên nơi, “GAP”, “Battle of the Marne” | Định hướng, không chép lời kể |
| Dấu X | X đỏ trên mũ/giày/quân phục | Thiếu thốn, sai lầm, bị loại |
| Vòng vây/tường | Đường bao khép dần quanh khối quân | Bẫy đóng lại nhìn thấy được |

### 4.3. Màu phe và đổi màu

Mỗi phe một họ màu cố định trong video. Khi lãnh thổ đổi chủ, màu đổi theo —
khán giả thấy hậu quả trước khi lời kể gọi tên nó. Khi hai phe cùng xuất hiện
trên một lãnh thổ, cờ hoặc khối quân nhỏ đặt trên màu nền cho biết ai đang chiếm
giữ. Đây là bài học trực tiếp cho Bir Tawil: hai đường biên 1899/1902 phải giữ
hai màu không đổi, đường nào được nhắc thì đường đó sáng lên.

### 4.4. Zoom, pan và trạng thái bàn cờ

Máy quay bản đồ thường làm ba việc: **zoom ra** để đặt bối cảnh, **zoom vào**
điểm xung đột, **pan theo mũi tên** khi mặt trận di chuyển. Sau mỗi beat lớn,
bản đồ dừng ở một **trạng thái bàn cờ mới** — biên giới đã đổi, quân đã bị kẹt,
vòng vây đã khép — và trạng thái đó là open loop hình ảnh cho beat sau. Part 1
kết thúc bằng bàn cờ dở dang, không cần câu teaser.

### 4.5. Chữ trên bản đồ

Chữ trên màn hình không chép lời kể. Nó làm ba việc: punchline, sửa joke, đóng
dấu số liệu. Nhãn địa danh giữ ngắn và đặt ngoài vùng quân di chuyển. Trong
Shorts dọc của bạn, nguyên tắc này càng chặt: một nhãn lớn đọc được ở kích thước
feed tốt hơn năm nhãn nhỏ đúng khảo sát.

---

## 5. Bố cục và khung hình

### 5.1. Trong video

- **Nhân vật chính lệch trái/phải, đối thủ đối diện**, khoảng trống giữa họ là nơi
  thoại và xung đột diễn ra.
- **Bản đồ chiếm toàn khung** khi câu chuyện là không gian; nhân vật thu nhỏ hoặc
  đứng trên bản đồ khi quyết định cá nhân gây hậu quả địa lý.
- **Khoảng trống âm** quanh đầu nhân vật để biểu cảm và dấu hiệu không bị nền nuốt.
- **Chữ thoại/punchline** đặt gần nhân vật nói hoặc phía trên, ngắn, tương phản cao.
- **Một điểm nhìn chính mỗi khung:** hoặc mặt nhân vật, hoặc mũi tên bản đồ, hoặc
  số lớn. Hai điểm nhìn bằng nhau sẽ chia chú ý.

Bố cục giống sân khấu: khán giả luôn biết nhìn vào đâu vì chỉ có một thứ đang
thay đổi trạng thái tại một thời điểm.

### 5.2. Thumbnail khác khung trong video thế nào

Thumbnail là **tranh quảng cáo**, vẽ chi tiết hơn hẳn:

- WW2 Part 1: Churchill và Hitler đầu khổng lồ hai bên, bản đồ châu Âu đỏ/xanh ở
  giữa, chữ “OVERSIMPLIFIED” trên, “WW2” trắng khổng lồ dưới, số “1” ở góc.
- Pig War: nhại poster Star Wars — cờ hai phe như kiếm ánh sáng, dàn nhân vật
  xếp kim tự tháp, lợn ma phía sau, chữ vàng “THE PIG WAR”.
- Hannibal Part 3: Hannibal và Scipio cận cảnh hai bên, kiếm chéo ở giữa, chiến
  trường có phối cảnh, sét, voi và quân nhỏ phía sau, chữ “HANNIBAL” xanh ngọc.

Công thức thumbnail: **một từ chủ đề rất lớn + một hoặc hai khuôn mặt xung đột +
bản đồ/cờ + thương hiệu**. Tiêu đề bán tìm kiếm (“[Chủ đề] – OverSimplified
(Part N)”), thumbnail bán xung đột. Đừng đánh giá độ chi tiết trong video bằng
thumbnail, và đừng vẽ mọi khung trong video như thumbnail — chi phí sẽ nổ tung.

---

## 6. Phương pháp animate

### 6.1. Limited animation, không phải hoạt hình khung-một

Chuyển động quan sát được thuộc họ **limited animation / motion graphics**:
tài sản vẽ sẵn được trượt, xoay, phóng, đổi tư thế, đổi miệng/mắt, trong khi nền
và bản đồ pan/zoom. Một nguồn thứ cấp mô tả “frame-by-frame” nhưng không có
bằng chứng kỹ thuật đủ mạnh; hình ảnh thực tế cho thấy phần lớn chuyển động là
biến đổi tài sản (transform) và thay thế bộ phận (swap), không phải vẽ lại từng
khung như hoạt hình truyền thống. Ghi rõ: đây là suy luận từ hình và công cụ
Photoshop + After Effects, không phải xác nhận của kênh.

### 6.2. Bảng chuyển động cốt lõi

| Kỹ thuật | Cách dùng | Hiệu quả |
|---|---|---|
| Trượt ngang/dọc | Nhân vật bước vào, quân tiến, cờ di chuyển | Di chuyển không cần chu trình đi |
| Xoay nhẹ | Đầu gật/lắc, thân nghiêng, tay vung | Diễn xuất và nhịp hài |
| Phóng/thu | Nhân vật lao tới máy quay, số lớn nảy ra, bản đồ zoom | Nhấn mạnh, sốc, bước ngoặt |
| Đổi miệng/mắt/lông mày | Swap tài sản mặt theo thoại | Cảm xúc đổi tức thì |
| Rung/lắc lặp | Giận, lạnh, cười, hoảng | Khung sống với chi phí gần như bằng không |
| Mũi tên vẽ tiếp | Đường tấn công mọc dần trên bản đồ | Khán giả đi theo hướng đánh |
| Đổi màu lãnh thổ | Màu phe tràn qua biên giới | Hậu quả nhìn thấy ngay |
| Cắt cảnh cứng | Nhảy sang skit/bản đồ/nhân vật mới | Nhịp gag, không chuyển cảnh mềm |
| Zoom cut | Cắt vào mặt hoặc chi tiết gag | Punchline thị giác |
| Ảnh thật cắt dán | Sponsor, merch, meme, chân dung | Tương phản hài với thế giới que |

### 6.3. Đồng bộ gag với lời kể

Hình không minh họa sau lời; hình **đánh đúng nhịp** lời. Câu đùa được viết trước,
khung vẽ đúng nghĩa đen của câu đùa, chuyển động rơi vào từ khóa. Khi lời kể nói
một quyết định, tay nhân vật chỉ; khi hậu quả rơi, bản đồ đổi màu; khi punchline
đến, mặt đổi biểu cảm hoặc cắt zoom. Vì vậy tắt tiếng vẫn hiểu phần lớn beat, và
nghe không nhìn vẫn hiểu câu chuyện — hai kênh thông tin dự phòng cho nhau.

### 6.4. Mật độ chuyển động

Không có số cảnh/phút công khai đáng tin. Điều khẳng định được: **không khung
tĩnh kéo dài**. Ngay cả cảnh thoại, đầu/tay/mắt vẫn động; cảnh bản đồ, mũi tên
hoặc màu vẫn đổi; cảnh giải thích, chữ hoặc số vẫn xuất hiện. Cho Shorts 43–54
giây của bạn, tương đương thực tế là mỗi cue 4–5 giây phải có một trạng thái
hình mới và trong cue luôn có một lớp đang động.

### 6.5. Chuyển cảnh

Chuyển cảnh chủ yếu là cắt cứng theo beat: skit → bản đồ → skit → bản đồ. Thiết
bị định hướng bằng lời (“Let's rewind”, “So, here's the situation”) đi kèm thay
đổi hình rõ rệt để khán giả biết mình đang ở tuyến nào. Không dùng chuyển cảnh
mềm trang trí; mỗi lần cắt là một quyết định kể chuyện.

---

## 7. Pipeline sản xuất

### 7.1. Điều đã kiểm chứng

- **Công cụ:** Adobe Photoshop + Adobe After Effects, kênh ghi trong mô tả video.
- **Nhóm nhỏ:** Stuart Webster là creator — viết, kể, đóng mọi vai, animate theo
  các nguồn thứ cấp; Ian Webster là producer. Webby credits ghi Stuart Creator,
  Ian Producer.
- **Stuart tự học animation**, học film ở Queen's University Belfast theo research
  notes; hai anh em làm toàn thời gian sau WW2 năm 2018 theo phỏng vấn Belfast
  Live 2025 được nguồn thứ cấp trích lại.
- **Nhạc:** Kevin MacLeod Creative Commons thời đầu, sau thêm thư viện nhạc cấp
  phép theo báo cáo trước.

### 7.2. Pipeline suy ra từ công cụ và hình

1. **Nghiên cứu và viết trước.** Chuỗi nhân–quả, gag và thoại được chốt trên giấy;
   hình vẽ sau để minh họa đúng nghĩa đen câu đùa.
2. **Thu giọng.** Một người đóng mọi vai; nhịp thoại quyết định độ dài beat hình.
3. **Vẽ tài sản trong Photoshop:** nhân vật theo lớp (đầu, mắt, miệng, lông mày,
   thân, tay, mũ, đạo cụ), nền, bản đồ, cờ, mũi tên, chữ.
4. **Animate trong After Effects:** keyframe vị trí/xoay/tỷ lệ, swap mặt, pan/zoom
   bản đồ, mũi tên mọc, màu lãnh thổ đổi, cắt theo nhịp thoại.
5. **Âm thanh và gag nền:** hiệu ứng pop, nhạc đóng dấu chuyển cảnh, chi tiết nền
   giấu cho người xem tinh mắt.
6. **Thumbnail riêng:** vẽ lại ở độ chi tiết cao hơn, bố cục quảng cáo, không lấy
   nguyên một khung trong video.

Thứ tự này giải thích vì sao hình đơn giản mà video vẫn lâu: **số beat** mới là
chi phí. Một video 17 phút với beat hình đổi liên tục chứa hàng nghìn quyết định
nhỏ; mỗi quyết định rẻ, tổng số quyết định thì không.

### 7.3. Thư viện tài sản và tái sử dụng

Nhân vật đổi mũ thành vai khác; bản đồ đổi màu thành mặt trận khác; gag cũ thành
callback; tư thế cũ dùng lại cho cảm xúc mới. Sau 33 video, kênh có một thư viện
nhân vật, quân phục, cờ, bản đồ và gag mà video mới chỉ cần bổ sung phần riêng
của chủ đề. Đây là lợi thế tích lũy mà kênh nhỏ chưa có — vì vậy spec ở mục 10
ưu tiên xây thư viện ngay từ tập đầu.

### 7.4. Thời gian thật sự nằm ở đâu

Không có con số tháng/video được xác nhận từ nguồn gốc. Khoảng cách đăng cho
thấy mỗi video tốn nhiều tháng ở giai đoạn sau, nhưng không được biến khoảng
cách đăng thành thời gian sản xuất thuần túy. Phần việc hợp lý nhất, suy từ sản
phẩm: nghiên cứu và kiểm chứng, viết chuỗi nhân–quả, viết gag, thu và dựng giọng,
vẽ tài sản mới, animate mật độ beat cao, sửa nhịp. Nét vẽ một khung là phần rẻ
nhất trong toàn bộ quy trình.

---

## 8. Tiến hóa phong cách theo thời kỳ

| Thời kỳ | Hình ảnh quan sát được | Nhịp thị giác | Nhận xét |
|---|---|---|---|
| 2016–2017: mở lạnh | Nền trắng/trống nhiều, người que trên sân khấu trống, bản đồ cờ và nhãn “No Helmet/No Boots”, ảnh thật cắt dán | Nhanh, thô, gag trực tiếp | “Dự án trường học hàng đầu” — hệ ký hiệu đã có, độ hoàn thiện thấp |
| 2018–2021: tentpole | Màu phe đậm, bản đồ toàn khung, thumbnail chân dung lớn, gag nền dày, ảnh sponsor/merch | Dày nhất, beat đổi liên tục | Hệ thống trưởng thành; nhận diện thương hiệu khóa chặt |
| 2022–2025: cổ đại dài | Thumbnail painterly hơn, chiến trường phối cảnh, mặt lãnh đạo chi tiết hơn, callback thị giác dày | Chậm hơn, nhiều cảnh bản đồ dài | Đẹp hơn từng khung nhưng cửa vào hẹp hơn; chi tiết tăng không cứu trần chủ đề |

Điểm không đổi qua mọi thời kỳ: đầu tròn, mắt chấm, một dấu hiệu, màu phe cố
định, bản đồ bàn cờ, không khung tĩnh. Tiến hóa nằm ở **độ hoàn thiện và mật độ**,
không nằm ở việc bỏ hệ ký hiệu. Đó là dấu hiệu của thương hiệu trưởng thành: họ
không vẽ lại phong cách mỗi năm, họ đào sâu cùng một ngôn ngữ.

Cảnh báo khi sao chép: thumbnail Hannibal Part 3 đẹp hơn hẳn khung trong video
thường ngày. Nếu bạn lấy thumbnail làm chuẩn cho mọi khung, chi phí sản xuất sẽ
tăng gấp nhiều lần mà retention không tăng tương ứng.

---

## 9. Vì sao cách vẽ này giữ chân người xem

1. **Đọc trong dưới một giây.** Đầu lớn, viền đen, một dấu hiệu, màu phe cố định:
   khán giả biết ai là ai trước khi lời kể gọi tên.
2. **Chú ý dồn vào câu chuyện.** Hình không tranh với lời; nó chỉ tay vào đúng
   thứ lời đang nói. Não khán giả tiêu ngân sách vào chuỗi nhân–quả, không vào
   việc giải mã tranh.
3. **Mỗi thay đổi hình là một thông tin.** Mũi tên mọc, màu đổi, mặt đổi, số nảy
   ra — chuyển động luôn mang nghĩa, nên khán giả học cách nhìn vào màn hình
   liên tục vì bỏ lỡ một giây là bỏ lỡ một hậu quả.
4. **Khung hình thành meme.** Tư thế phóng đại và punchline chữ tạo khung chụp
   màn hình chia sẻ được; gag nền tạo lý do xem lại.
5. **Ít mỏi thị giác.** Màu phẳng, nền ít chi tiết, chuyển động vừa phải giúp xem
   17–49 phút không mệt mắt như hoạt hình dày đặc hoặc footage thật cắt nhanh.
6. **Nhận diện thương hiệu tức thì.** Một khung bất kỳ cũng biết là OverSimplified.
   Trong feed và kết quả tìm kiếm, nhận diện đó là lời hứa chất lượng đã được
   chứng minh qua 33 video.
7. **Hài và nghiêm túc dùng cùng một ngôn ngữ.** Khi phanh hài ở thương vong, hình
   vẫn là người que nhưng tư thế và màu tối lại; khán giả cảm được ranh giới mà
   không cần đổi phong cách.

---

## 10. Chuyển giao cho sản xuất của bạn

### 10.1. Nguyên tắc lấy và không lấy

**Lấy:** một dấu hiệu cho mỗi phe/chỉ huy; màu phe cố định; diễn xuất tư thế cho
nhân vật đứng trên bản đồ; bản đồ đổi trạng thái ở mọi twist; gag viết trước,
hình vẽ đúng nghĩa đen; thumbnail vẽ riêng chi tiết hơn khung trong video;
thư viện tài sản tái sử dụng.

**Không lấy:** khuôn mặt, mũ, quân phục hoặc bố cục thumbnail sao chép trực tiếp
từ OverSimplified; tên gọi/gag ký hiệu của họ; mật độ callback của kênh 9 năm
tuổi; độ chi tiết thumbnail cho mọi khung; nhịp đăng thưa. Học hệ thống, không
mượn trade dress.

### 10.2. Áp vào map engine hiện tại

- Thêm **lớp nhân vật cố định** lên bản đồ: Hannibal một dấu hiệu (mũ giáp + bịt
  mắt theo cách vẽ của riêng bạn), Rome một biểu tượng đại bàng, Arminius một dấu
  hiệu hai mặt đổi màu ở twist, Caesar một vòng nguyệt quế. Nhân vật chỉ xuất
  hiện khi quyết định cá nhân gây hậu quả; còn lại để bản đồ kể.
- Mỗi cue một **trạng thái bản đồ** và một **tư thế**: chỉ tay ra lệnh, ngả ra sau
  khi bị vây, quay lưng bỏ rơi đồng minh. Tư thế phải đọc được khi thu nhỏ.
- Giữ **hai màu phe + một màu trung lập**; đường biên, mũi tên và khối quân của
  cùng phe dùng cùng họ màu mọi cue.
- Gag thị giác tối đa **một mỗi beat** trong Short; gag nền chỉ khi đọc được ở
  kích thước feed.

### 10.3. Áp vào sticker-character

Pipeline sticker của “Ở cái làng này” và hệ nhân vật OverSimplified gặp nhau ở
một điểm: **tài sản cố định + tư thế + nền tái sử dụng**. Khác biệt là OverSimplified
đặt nhân vật trên sân khấu phẳng/bản đồ, còn sticker đặt nhân vật viền trắng trên
nền 3D mềm. Với kênh của bạn, kết hợp tốt nhất là: nhân vật sticker cố định cho
người kể/nhân chứng, bản đồ phẳng cho cơ chế không gian, và không trộn hai hệ
trong cùng một khung nếu chúng tranh chú ý.

### 10.4. Bản spec vẽ thực tế

Spec dưới đây là **đề xuất sản xuất cho kênh của bạn**, suy từ hệ OverSimplified
nhưng không sao chép thiết kế của họ. Đưa cho họa sĩ hoặc dùng trong
code/PIL/After Effects đều được.

**Canvas và xuất bản**

- Video dài: 1920×1080, 30fps; Shorts: 1080×1920, 30fps.
- Vẽ tài sản ở gấp đôi kích thước hiển thị để zoom 1,5–2× không vỡ.
- Vùng an toàn Shorts: không đặt mặt, số quan trọng hoặc nhãn ở 20% dưới cùng và
  mép phải nơi UI che.

**Nhân vật mẫu**

- Đầu oval chiếm 35–45% chiều cao nhân vật trong cảnh thoại; mắt chấm đường kính
  khoảng 3–4% chiều rộng đầu; không mũi/tai ở bản gốc.
- Thân ống bo góc; tay que cong được, độ dày nét tay khoảng 1/3 nét viền thân.
- Viền đen đều, đủ dày để tách khỏi nền ở kích thước feed; tô màu phẳng, một
  lớp bóng mềm tùy chọn chỉ ở thumbnail/cận cảnh.
- Mỗi nhân vật: 1 dấu hiệu cố định + 6 mặt (trung tính, giận, sốc, buồn, tự mãn,
  thì thầm/nghi ngờ) + 8 tư thế (đứng, chỉ tay, giơ tay, ngả sau, nghiêng tới,
  quay lưng, chạy, ngã).
- File theo lớp: `head / brows / eyes / mouth / body / arm_L / arm_R / legs /
  symbol / prop`, điểm neo ở cổ và vai để xoay không lệch.

**Bản đồ mẫu**

- Biển một màu đậm, đất trung lập xám nhạt, mỗi phe một màu bão hòa cố định;
  biên giới viền rõ, lãnh thổ đổi màu theo trạng thái.
- Mũi tên dày, đầu mũi tên lớn, mọc dần theo hướng tấn công; vòng vây khép dần;
  cờ nhỏ thay đạo quân trên bản đồ rộng, khối chấm/lính lặp trên bản đồ zoom.
- Số lớn chỉ xuất hiện ở bước ngoặt; nhãn địa danh ngắn, đặt ngoài đường mũi tên.
- Ghi `SCHEMATIC MAP` khi ranh giới là sơ đồ, không phải khảo sát thật.

**Animate**

- Chỉ dùng 6 chuyển động chính: trượt, xoay, phóng, swap mặt, rung lặp, đổi màu/
  mũi tên mọc. Không vẽ lại khung-một trừ gag đặc biệt.
- Mỗi cue/beat: một trạng thái hình mới; trong cue luôn có một lớp đang động.
- Chuyển động rơi đúng từ khóa của lời kể; cắt cứng theo beat, zoom cut cho punchline.
- Thumbnail vẽ riêng: một từ chủ đề rất lớn, một–hai mặt xung đột, bản đồ/cờ,
  thương hiệu kênh; kiểm tra đọc được khi thu nhỏ.

**Thư viện tài sản**

- Thư mục dùng lại: nhân vật theo phe, mặt, tư thế, mũ/quân phục, cờ, mũi tên,
  bản đồ nền, đạo cụ, gag ký hiệu riêng của kênh.
- Đặt tên file theo phe + dấu hiệu + tư thế để tập sau tìm lại trong vài giây.
- Mỗi tập chỉ vẽ mới phần riêng của chủ đề; phần còn lại lấy từ thư viện.

### 10.5. Kiểm tra trước khi xuất

- Thu nhỏ khung xuống kích thước feed: còn biết ai là ai, phe nào đang thắng không?
- Tắt tiếng xem một lượt: twist có nhìn thấy bằng hình không?
- Bật tiếng không nhìn: câu chuyện có hiểu trọn không?
- Màu phe và dấu hiệu nhân vật có đổi giữa các cue không?
- Có khung nào đứng yên quá vài giây không?
- Thumbnail có hứa đúng thứ video giao không, và có khác chữ với tiêu đề không?

---

## 11. Nguồn và giới hạn

**Nguồn chính**

- Báo cáo tiền thân: `oversimplified-phan-tich-chi-tiet.md`,
  `oversimplified-ngan-dai-phan-tich.md`,
  `tong-hop-phan-tich-kenh-va-cong-thuc-giu-chan.md` (15/12/2026).
- Research notes 10/12/2026: production/style và gags/visuals, gồm Creator
  Handbook https://www.creatorhandbook.net/oversimplified-a-youtube-empire/ và
  Async https://async.com/blog/who-is-oversimplified/ .
- Công cụ Photoshop + After Effects: mô tả video của kênh, ghi trong research
  notes; Fangea trích lại mô tả WW2 https://fangea.com/oversimplified .
- Hình ảnh soi trực tiếp 15/12/2026: thumbnail và khung hq1/hq2/hq3 của WW1 Part 1
  `dHSQAEam2yc`, WW2 Part 1 `_uk_6vfqwTA`, Cold War Part 1 `I79TpDe3t2g`,
  Pig War `QLq6GEiHqR8`, Second Punic War Part 3 `1BVJzaXv3rk` qua
  `i.ytimg.com/vi/<id>/`.

**Chưa kiểm chứng được**

- File nguồn, cấu trúc layer/rig thật, phần mềm bổ trợ ngoài Photoshop/After Effects.
- Thời gian sản xuất từng video và phân bổ giờ giữa nghiên cứu, viết, vẽ, animate.
- Số cảnh/phút, joke/phút, retention/CTR thật.
- Nhân sự ngoài Stuart + Ian Webster; vai trò chi tiết của từng người trong khâu vẽ.
- Khẳng định “frame-by-frame” từ một số nguồn thứ cấp — hình ảnh quan sát được
  phù hợp hơn với limited animation bằng transform và swap tài sản, nhưng kênh
  chưa xác nhận kỹ thuật từng cảnh.

Kết luận giữ nguyên sau khi soi hình: **OverSimplified vẽ ít để kể nhiều.** Mỗi
nét đều là ký hiệu, mỗi chuyển động đều là thông tin, và toàn bộ hệ thống tồn tại
để khán giả không bao giờ phải hỏi “đây là ai, đang ở đâu, chuyện gì vừa đổi”.
