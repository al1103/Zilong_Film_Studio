# blink-ch11: sự thật và nguồn

Truyện hư cấu, không có sự thật về người, nơi hay sự kiện có thật cần kiểm. Không có số liệu sức khoẻ.

- Cơ chế (mỗi lần chớp mắt già thêm một tuổi), nhân vật và phòng khách từ bộ hồ sơ của chủ repo
  (`shotcraft/blink-bible.json`, `shotcraft/blink-sets/living.json`: chân máy ảnh có đèn hẹn giờ đỏ, đồng hồ tròn trên
  sofa, tường ảnh gia đình). Chương 11 theo kế hoạch mùa (`shotcraft/blink-season.json`): Toby 35 → 38 tuổi, một quả
  bóng bay nổ sau lưng cậu và ba lần chụp hẹn giờ, không đèn flash máy ảnh. Lời thoại viết mới; nối tiếp câu kết
  chương 10 ("Family photo time!").
- Không flash: ba cảnh hẹn giờ dùng `setfx` `timer-noflash` (đèn đỏ nháy nhanh dần, cuối cảnh chỉ có tiếng màn trập,
  không nháy trắng, không tiếng `flash_pop`). Không cú chớp nào do ánh sáng máy ảnh.
- Ngoại hình khớp bảng tuổi của bible: 35–38 tuổi Toby đã đeo kính (từ 25), tóc còn đen (tóc điểm bạc và râu lún phún
  từ 40), chiều cao không đổi nữa, nên cảnh so sánh dùng dấu hiệu tuổi chưa dùng ở chương 1–10 (càu nhàu kiểu người
  lớn "Who's cleaning that up?" với mặt `squint`, ngả vào ghế bành của Dad) cùng đồng hồ, ghế trống và ghế bành.
  Không dùng gag đau lưng (chương 8 giữ gag đó).
- Bóng bay là đạo cụ `balloon` trong `shotcraft/blink-props.json` (bóng đỏ trên dây, luôn đứng thẳng); `fx` `burst`
  làm nó nổ ở 20% cảnh thành vòng mảnh đỏ, kèm tiếng `balloon-pop`.
- Chữ vàng Y theo thứ tự YOUNG (chương 6 Y, 7 O, 8 U, 9 N, 10 G, 11 Y). Chương 6 và 7 giấu chữ trên mặt đồng hồ; chương
  này giấu ở chỗ mới `photos` (tấm thẻ xanh đậm ở khoảng trống tường ảnh), cảnh chèn cuối chương: chỗ tấm ảnh hôm nay
  sẽ được treo.

**Khác ở đâu:** mở bằng chính cả nhà chen nhau trên sofa cười gượng trước một máy ảnh không thấy (không phải người chụp
cúi sau máy như chương 5). Ba lần chớp đến từ ba lần hẹn giờ, mỗi lần một nguyên nhân: Toby cầm bóng bay của Pip, quả
bóng bay lên chạm đồng hồ sau đầu cậu và nổ (không ai làm nổ trước mặt cậu, khác pháo giấy chương 1 và bong bóng xà phòng
chương 10); Toby nhìn chằm chằm đèn hẹn giờ nháy nhanh dần rồi chớp theo, đến mức đứng ngoài khung ảnh; và cái chớp
thở phào sau khi chụp xong. Mẹ đổi cách: nhìn đồng hồ thay vì nhìn đèn (đồng hồ vừa làm nổ bóng nay lại cứu ảnh). Twist:
ảnh cuối ai cũng mở mắt, chỉ Dad nhắm mắt. Không bảng luật, không flash, không đo bằng tay, không so chiều cao với Mom.
Kết không phải cận mắt Toby gồng không chớp: Pip thách thi nhìn nhau "In my room!", hai anh em đi về phía cửa hành lang,
câu cuối "how hard can it be?" quay về câu mở "How hard is one family photo?", mở sang chương 12 (thi nhìn nhau trong
phòng ngủ).
