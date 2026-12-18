# Loạt "Ở thị trấn này..." – dàn nhân vật và bảng tập

Bổ sung cho [town-stories.md](town-stories.md). Mục đích: một tên chỉ là một người, và không tập nào
lặp lý do thật, cơ chế, cái giá hay câu kết của tập khác. Viết tập mới thì đọc bảng (b) trước,
thêm một dòng vào bảng sau khi viết.

## (a) Dàn nhân vật cố định của thị trấn Gạch Hồng

Quy ước ngoại hình trong brief (`actors[].extra`):
- Preset `granny`, `old-man`, `cook`, `postman`, `guard` **chỉ dành cho người có tên ở bảng dưới**.
  Ông Tám dùng `old-man`; các ông bà khác dùng bộ màu riêng (`custom`).
- `boy`, `girl`, `young-woman`, `farmer` chỉ dùng cho người qua đường không tên.
- Người phụ chỉ có trong một tập thì đặt tên mới, chưa có trong bảng, và dùng bộ màu riêng.

| Tên (id trong brief) | Ngoại hình | Tính cách | Nghề / vai |
|---|---|---|---|
| Bi (`bi`) | mặc định của khuôn, balo cam có miếng vá vàng | tò mò, hay hỏi, phạm luật để tìm hiểu | người kể, mới chuyển tới ở với ông ngoại |
| Na (`na`) | mặc định, áo mưa vàng | lanh, thương người, giữ bí mật giỏi | bạn hàng xóm của Bi |
| bác Lâm (`bac-lam`) | mặc định, tóc bạc, loa trắng đỏ | nghiêm ngoài, mềm trong; giữ sổ sách | tổ trưởng, cầm loa phường |
| cô Tư (`co-tu`) | mặc định, nón lá | nói nhiều, hát hay mà ngại hát | chủ tiệm tạp hoá; con trai lái máy bay đêm; Tí là cháu |
| bà Sáu (`sau`) | preset `granny` | hiền, hay đan len, hay quên tên nhưng nhớ màu | về hưu, nhà có ghế đá; mẹ của bác tài |
| ông bán phở (`ong-pho`, `pho`, `pho-ong`, `chu-pho`, `ban-pho`) | preset `cook` | dậy sớm, ít kể chuyện mình | bán phở; tới thị trấn 20 năm trước |
| chú đưa thư (`chu-thu`, `buu-ta`, `dua-thu`) | preset `postman` | vội, vui tính | đưa thư; chủ nhật thả diều đỏ chở thư sang làng Đồi |
| bác bảo vệ (`bao-ve`) | preset `guard` | đứng mưa không than, thức khuya | bảo vệ trường, giữ cổng và trống |
| ông Tám (`ong-tam`) | preset `old-man` | hiếu thắng, từng chạy nhanh nhất | về hưu; chân yếu (chỉ tập Không chạy) |
| ông Ba (`ong-ba`) | áo xanh rêu [0.45,0.58,0.38], tóc bạc, kính | lặng lẽ, khéo tay | làm vườn; chủ chó Vàng; trồng hoa vào chai |
| bác tài (`bac-tai`) | áo xanh dương [0.2,0.45,0.82], quần xanh đen, mũ lưỡi trai | dễ cười lây, thương mẹ | lái xe buýt duy nhất |
| bà Hai (`ba-hai`) | áo xanh lá nhạt [0.45,0.62,0.5], tóc bạc búi | chậm rãi, hay pha trà | về hưu; 50 năm trước lỡ chuyến xe cuối |
| bà Chín (`ba-chin`) | áo xanh ngọc [0.3,0.6,0.62], tóc bạc búi, kính dày | kỹ tính, thương nghề | bưu điện; mắt kém, đọc thư tay bằng đầu ngón tay |
| chú Kéo (`chu-keo`) | áo đỏ cam [0.95,0.42,0.35], tạp dề | vui, không nỡ từ chối ai | thợ cắt tóc; thứ Ba sang làng chài |
| bé Mầm (`mam`) | trẻ, áo xanh lá [0.55,0.82,0.45], tóc mái | tin cây nghe được người chào | ươm cây đa con sau gốc đa |
| Tí (`ti`) | trẻ, áo xanh nhạt [0.45,0.65,0.92], tóc chỏm | nghịch | cháu cô Tư |
| Tun (`be-tun`) | trẻ, áo đỏ [0.9,0.32,0.3] | ồn ào | bạn cùng lớp Bi |
| Mai (`be-mai`) | trẻ, áo tím [0.72,0.56,0.92], tóc dài có mái | thích quà | bạn cùng lớp Bi |
| Cốm (`com`) | trẻ, áo hồng [0.98,0.52,0.62], tóc dài | chạy nhanh | bạn của Na |
| Bống (`bong`) | trẻ, áo cam nhạt [0.98,0.72,0.4], tóc búi | sợ tối sau một đêm mất điện | em nhỏ hàng xóm (chỉ tập Không tắt đèn) |
| ông ngoại Bi (`ong-ngoai`) | áo cam [0.85,0.55,0.3], tóc bạc | lỡ miệng | về hưu |
| mẹ Bi (`me-bi`) | áo cam hồng [0.95,0.55,0.45], tóc dài | | ở thành phố |
| bố Na (`bo-na`) | áo xanh [0.3,0.45,0.72] | | làm xa, về chuyến xe 5 giờ thứ Bảy |
| bà ngoại Na (`ba-ngoai`) | áo hồng tím [0.75,0.45,0.55], tóc bạc búi | | người đặt luật một trăm chữ |
| bà của Bi | chỉ ở tập Ghế của bà (`young-ba` hồi trẻ) | | |

Người phụ mỗi tập (tên riêng, chỉ một tập): Bống (Không tắt đèn), chú áo xanh `chu-kinh` (Không tắt đèn),
ngư dân `ngu-dan` + chú làng chài `chu-chai` (Thứ Ba cắt tóc), người lạ `nguoi-la`, chú áo cam `chu-cam-hem`
(Hẻm Mèo), thợ sơn `tho-son` (Cửa khác màu), anh Tú `anh-tu` (Nhìn trời), chú áo cam `chu-cam` (Kem con Vàng).
Không dùng lại các tên này cho người khác.

Tóc bạc: `wear: "greyhair"` có ria mép (ông, bác Lâm); bà cụ dùng `"greyhair-f"` (không ria) hoặc chỉ `"bun"` với màu tóc bạc.

## (b) Bảng 29 tập

Người phạm luật = người chịu cái giá ở nhịp `cai-gia`.

| Tập | Luật | Lý do thật | Cơ chế | Cái giá | Người phạm luật | Vật kỷ niệm | Câu kết |
|---|---|---|---|---|---|---|---|
| ghe-cua-ba | Không ai được ngồi | Cả thị trấn chờ bà của Bi về ngồi đầu tiên | 99 ghế đỏ quanh cây đa, ghế 100 trong balo | Loa hát, cả thị trấn nhảy | cô Tư | ghế nhựa xanh của bà | giờ ai cũng được ngồi |
| bong-bay-do | Cấm bán bóng đỏ | Bóng đỏ chỉ để báo tin em bé mới sinh | Treo bóng đỏ, cả thị trấn ôm quà tới mừng | Cả thị trấn ôm quà đi theo | cô Tư (bóng bay mất) | quả bóng đỏ | bóng đỏ bay là có em bé |
| buu-dien | Chỉ nhận thư viết tay | Bà Chín đọc thư bằng ngón tay | Nét bút hằn lên giấy | Loa đọc to thư in | cô Tư | phong bì viết tay | thư in cũng được, miễn thật to |
| cau-giat-lui | Qua cầu đi giật lùi | Bốn tổ én trên cổng cầu | Én mẹ chỉ thấy lưng người, không bay khỏi tổ | Chuông reo, cả thị trấn đứng yên | ông bán phở | tổ én, 12 quả trứng | mùa én bay thì qua cầu đi thẳng |
| chai-nhua | Không vứt chai | Ông Ba trồng hoa vào chai bị vứt | Chai "lăn về" cửa là chậu hoa | Chai tự về trước cửa | bác Lâm | chai có bông hoa | giờ chai nào cũng nở hoa |
| chao-cay-da | Qua cây đa phải chào | Bé Mầm ươm cây đa con | Cây con "nghe" tiếng chào thì lớn | Đứng dưới gốc đa chào hộ tới trưa | chú đưa thư | chậu cây đa con | đi qua cây đa là chào hai cây |
| cua-khac-mau | Mỗi cửa một màu | Bà Sáu hay quên nhưng nhớ màu | Màu cửa thay số nhà | Hai nhà trùng màu đổi nhà một tuần | nhà Bi | cửa màu của bà Sáu | chỉ có hai cửa cùng màu |
| cuoi-ben-xe | Cấm cười to ở bến | Bác tài bị cười lây | Cười lây thì không lái an toàn | Xe "giận", không chạy | bà Sáu | cuốn sổ gạch tiếng cười | có một ngày bến xe cười to nhất |
| dem-den-muoi | Mỗi sáng đếm đến mười | Mười dãy nhà điểm danh nhau | Thiếu một tiếng là cả thị trấn tới gõ cửa | Mặt trời mọc muộn | cô Tư | cuốn sổ của bác Lâm | giờ sáng nào cũng đếm đến mười một |
| dieu-chu-nhat | Chủ nhật cấm thả diều | Diều đỏ chở thư sang làng Đồi | Diều khác vướng dây làm rơi thư | Trời mưa giấy | Tí | hộp thư vàng | chủ nhật giờ là ngày của diều |
| dong-ho-cho | Đồng hồ chợ chậm 5 phút | Bà Hai từng lỡ chuyến xe cuối | Ai đi chậm nhất cũng kịp xe | Loa đọc giờ mỗi phút, một tuần | Bi chỉnh đồng hồ, bà Hai lỡ xe | đồng hồ chợ | ai cũng có thêm năm phút |
| ga-trong | Cấm nuôi gà trống | Gà trống Bông không biết gáy | Bác Lâm gáy thay mười năm | Bông trốn, bỏ ăn | Bi (Tía gáy) | gà Tía | giờ có hai con gà trống |
| hat-khi-mua | Cấm hát khi mưa | Cô Tư hát hay nhưng tưởng giọng mình khàn | Cả phố im để nghe cô hát dưới mưa | Cả phố buồn thiu mấy ngày | Bi (hát mừng sinh nhật Na) | rổ cam | trời mưa là cả phố cùng hát |
| hem-meo | Không đi một mình qua hẻm | Hẻm để người lạ quen tên nhau | Ba phút đi cùng = hỏi tên, ký sổ | Cả xóm tới nhà ngồi chơi tới khuya | bà Sáu, rồi Bi | sổ đầu hẻm | qua hẻm Mèo, chẳng ai một mình |
| hoa-vang | Cấm trồng hoa vàng | Na từng lạc trong ruộng hoa vàng | Áo vàng của Na luôn dễ thấy | Cả thị trấn bỏ việc đi tìm người | Bi | gói hạt hoa vàng | hoa vàng giờ mọc khắp phố |
| kem-con-vang | Cấm ăn kem trước chó Vàng | Chó ăn kem dễ đau bụng | Cả thị trấn giấu kem; sắp sinh nhật Vàng | Chó đi theo cả ngày, mắt buồn | cô Tư | sổ của chú thú y | ăn kem là phải mời con Vàng |
| khong-chay | Không ai được chạy | Ông Tám chân yếu | Cả thị trấn đi chậm để ông không về cuối | Chuông reo, đứng im như tượng | chú đưa thư | băng VẠCH ĐÍCH | giờ chạy là để về cùng nhau |
| khong-tat-den | Không tắt đèn ban đêm | Bé Bống sợ tối sau đêm mất điện | Cả thị trấn thức cùng Bống | Cả xóm đứng hát trước cửa tới sáng | bác Lâm | đèn lồng ở cổng | giờ chỉ cây đa thức cả đêm |
| ngu-trua | Ngủ trưa ≤ 20 phút | Tiếng rung là tiếng ngáy của bác Lâm | Luật chung để bác khỏi ngại | Cả thị trấn rung rinh | cả phố (chuông kẹt) | cái chuông | chỉ bác Lâm được ngủ quá 20 phút |
| nhin-troi | Tối thứ Bảy nhìn trời một phút | Máy bay đêm của con trai cô Tư | Ba lần nháy = "con chào mẹ" | Ngửa cổ nhìn trời thêm một tiếng | Bi | đèn pin của cô Tư | tối thứ bảy, trời cũng chào lại |
| o-mau-den | Không mang ô đen | Bác bảo vệ dắt trẻ qua đường lúc mưa | Xe chỉ thấy màu ô; ô đen lẫn vào mặt đường | Bác bảo vệ đứng ngoài đường tới tối | Bi | ô đen của ông ngoại | ô đen là để che bác bảo vệ |
| qua-nguoi-moi | Người mới phải được tặng quà | Ông bán phở từng đứng một mình ở trạm | Dậy 4 giờ đón người mới | Người mới không quà sẽ bỏ đi | chú chó lạc (người mới) | quà đầu tiên | người đến lâu nhất cũng được tặng quà |
| tam-biet | Không nói tạm biệt | Na tưởng tạm biệt là không về | Bố Na về chuyến 5 giờ mỗi thứ Bảy | Phải ở lại thêm một ngày | ông ngoại Bi | chuyến xe 5 giờ | nói tạm biệt là được ở lại |
| tay-trai | Nhặt đồ rơi bằng tay trái | Na thuận tay trái, từng bị cười | Cả thị trấn dùng tay trái | Ăn bằng tay trái nguyên tuần | ông bán phở | bánh sinh nhật | giờ nhặt bằng tay nào cũng được |
| thap-nuoc | Cấm chụp tháp nước | Gà Mào Đỏ trên nóc tháp gáy theo đèn | Đèn máy ảnh làm gà tưởng trời sáng | Cả thị trấn mất ngủ | cô du khách | máy ảnh của bố Bi | chỉ được chụp tháp lúc gà gáy |
| thu-ba-toc | Thứ Ba không cắt tóc | Chú Kéo sang làng chài cắt tóc | Ngư dân chỉ lên bờ thứ Ba | Cả phố xếp hàng khen tóc tới tối | Bi | giỏ cam | thứ Ba cắt tóc cho làng chài |
| tram-chu | Mỗi ngày ≤ 100 chữ | Giữ ba chữ cuối để chúc ngủ ngon | Dừng ở chữ thứ 97 | Hôm sau im lặng cả ngày | cô Tư | tờ giấy ghi chữ | chúc ngủ ngon không tính chữ |
| tram-so-7 | Xe không dừng ở trạm 7 | Trạm 7 là nhà mẹ bác tài | Bảy tiếng còi = "con vẫn khoẻ" | Cả thị trấn trễ giờ | bác tài | giỏ cơm | giờ xe buýt dừng ở trạm số 7 |
| trong-sau-nam-gio | Sau 5 giờ cấm đánh trống | Trống để xin lỗi, làm lành | Ba tiếng trống rồi xin lỗi trước cả phố | Cả thị trấn bỏ việc chạy ra đường | mèo Mướp, rồi Bi | bánh làm lành | trống sau năm giờ là để làm lành |

### Những gì còn cố ý lặp (đã xem, giữ)
- Na là lý do thật ở ba tập (hoa-vang, tay-trai, tam-biet), mỗi tập một chuyện khác nhau.
- Cảnh biển loa / bảng tin (sign card) giống nhau giữa các tập, vì đó là thẻ cố định của khuôn.
- `series.kind` của loạt: `do-vat`, `giao-tiep`, `di-lai`, `am-thanh`, `gio-giac`, `con-vat`;
  `node tools/series-check.mjs` đọc trường này để xen kẽ chủ đề.
