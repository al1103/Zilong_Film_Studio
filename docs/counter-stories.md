# Truyện có bộ đếm (khối 3D, Blender)

Chủ repo 18/12 gửi hai bản phân tích kênh Skylox ("cách dùng hình ảnh" và một gói "1:1") với lời nhắn
"học roblox", rồi "dùng blender để render chứ". Repo học **cách dùng hình** của dạng này: một cơ chế,
mỗi lần cơ chế xảy ra thì một con số đổi và thế giới quanh nhân vật đổi theo. Truyện dài 16:9, chia chương.

Truyện, nhân vật, tên và lời là của mình. Không dùng tài sản, tiêu đề, kịch bản hay câu chữ của Skylox hay
Gelo; `shotcraft/counter-bible.json` → `avoid` liệt kê cụm từ và kiểu nhân vật phải tránh. Gói "1:1" chủ repo
gửi chỉ là tài liệu nền. Tiền đề "bị khen thì nhỏ đi" sát video gốc, nên 18/12 (chủ repo giao tự quyết) cơ chế đổi
thành **bị giục "nhanh lên" thì nhỏ đi**: chuyện buổi sáng đi học quen với trẻ Việt Nam, không còn trùng ý video nào.

Dùng chung bộ dựng với [town-stories.md](town-stories.md): `bash make-blocky.sh <brief>` đọc `format`. Dùng chung cả
Mượt hơn + khung khớp hơn (23/12): `house.py` dùng chung `camera_for(..., carry=...)` với `town.py` — camera liền mạch qua
điểm cắt và giữ trục máy khi hai shot liền nhau cùng nhìn một chủ thể (match cut); nhân vật đi được lái bằng quãng đường đã
đi nên chân không trượt; đám đông/nhân vật phụ giữ nhịp qua các shot; người đứng trên sàn có bóng chạm đất. Chi tiết ở
[town-stories.md](town-stories.md) mục "Mượt hơn + khung khớp hơn".

look (23/12): `house.py` gọi `configure_render` trong `tools/blocky/kit.py` (AgX High Contrast, exposure 1.2, saturation 1.3,
2 tia bóng, fast GI) và khung dựng qua `finish` trong `compose.py` (unsharp nhẹ, bloom, vignette) — xem mục "Look" ở
[town-stories.md](town-stories.md). Lớp "chân thực hơn" (23/12: ray tracing EEVEE, bump thạch cao trên tường, DOF theo ống
kính, hạt phim trong `finish`) cũng tự áp cho `counter` vì nằm chung `kit.py`/`compose.py`; riêng ánh sáng ban ngày kiểu
nắng chiếu ngang và độ phân giải 720×1280 chỉ có ở `town.py`.

## Bài học hình ảnh (Skylox) và chỗ nó nằm trong code

| Bài học | Trong repo |
|---|---|
| Trạng thái hiện 3 lớp: HUD, thiết bị trên người, môi trường | thước đo bên phải (`compose.py` → `hud`), đồng hồ ở cổ tay + shot cận `meter` có số chạy (`house.py`), shot `low` đồ vật cao vượt đầu |
| Tương phản tỉ lệ | `heights` trong timeline → Bin co theo log, khói "pụp"; camera khung theo cỡ lúc đầu shot nên thấy rõ Bin co lại |
| Màu cố định mỗi nhân vật | `cast.*.colors` trong bible, không đổi giữa các chương |
| Bộ mặt theo trạng thái | `tools/blocky/faces.py`: calm, happy, shock, scared, angry, sad, sleepy, cry, sly, blush, sweat |
| Một nhà, nhiều thế giới | một căn bếp (`house`), mỗi lần nhỏ đi là một thế giới mới trên cùng mặt bàn |
| 4 cỡ cảnh, ~3 s mỗi hình | bộ kiểm buộc đủ mặt / trung / toàn-thấp / đồ vật, trung bình 2–4 s, cứng 5,5 s |
| Phụ đề màu theo người nói | `speakers` trong bible: Bin xanh lá, Mẹ vàng, Bố xanh dương, Mít cam, đồng hồ trắng |
| Trò chữ vàng giấu | mỗi chương giấu một chữ của "BÌNH TĨNH" (`counter.letter`), trên hình ≥ 1,5 s |
| Thư viện tài sản trước, truyện sau | `tools/blocky/kit.py` (người khối, đồ mặc, tư thế), dùng chung với khuôn thị trấn |

## Thế giới cố định

**Nhà Bin** (`shotcraft/counter-bible.json`). Cơ chế: *Mỗi lần bị giục "nhanh lên", Bin bé đi một nửa.*
Thang: 112 → 56 → 28 → 14 → 7 cm (`danger` 14: từ đó số đo nháy đỏ). Đồng hồ ở cổ tay trái Bin kêu "Bíp! {n} xăng-ti-mét."

| Nhân vật | Món đồ |
|---|---|
| Bin (9 tuổi, người kể) | áo hoodie xanh lá có ngôi sao, đồng hồ đo ở cổ tay |
| Mẹ | áo vàng, tạp dề, tóc búi thấp |
| Bố | áo trắng sọc xanh ngọc, kính gọng vuông đen |
| Mít (em gái) | váy cam, chỏm tóc trên đỉnh đầu buộc nơ xanh |

## Brief

`examples/counter/*.json`: `format: "counter"`, `size: [1920,1080]`, `hook`, `premise`, khối `counter`
(`open`: cỡ ở khung đầu nếu mở bằng kết quả, `chapter`, `chapterTitle`, `letter` {char, place},
`comment`), `lines` (mỗi câu có `who` để tô màu phụ đề) và `shots` (`see`, `cam` {on, size, az, move},
`actors`, `props`, `shrink` {to, at} khi cơ chế xảy ra, `set` để đặt lại cỡ khi tua).

Luật bộ kiểm (`node tools/counter/episode.mjs brief.json`):

- Cơ chế xảy ra trong 15 s đầu (hoặc chương mở bằng kết quả `counter.open`); chương 1 xảy ra 3 lần trong 60 s đầu.
- Sau mỗi lần, trong 3 shot: cận đồng hồ + câu "Bíp!" và một shot cho thấy tỉ lệ (`low`).
- Mỗi chương đủ 4 cỡ cảnh; mỗi câu có người nói; chữ vàng giấu; lời an toàn cho trẻ em; không đụng `avoid`.
- Chương dài 35–150 s; giọng ~3,6 âm tiết/giây, nghỉ 0,5 s giữa các câu để tự thu giọng thong thả.

## Chữ và âm thanh

- Phụ đề từng chữ ở đáy khung, màu của người nói, `*từ nhấn*` trắng và to hơn. `.srt` có tên người nói ở đầu.
- HUD: thước log bên phải với thang cỡ, mũi tên màu Bin, nhãn "14 CM" (đỏ nhấp nháy khi ≤ `danger`), "CHƯƠNG n".
- Âm thanh (`tools/blocky/audio.py`): tiếng nền bếp (máy lạnh tủ, đồng hồ treo tường, chim ngoài sân, xe máy xa), tiếng động tay chân (bước, ghế, vải), hiệu ứng: khói "pụp" mỗi lần nhỏ đi, "bíp" mỗi câu của đồng hồ, "vút" khi tua, còi xe `honk`. Không nhạc (bản giao không lời, không nhạc). Mỗi cảnh cận đồng hồ trong một tập có góc máy riêng (4 góc xoay vòng).

## Chương mẫu

`examples/counter/bin-chuong-1.json` "Ba lần giục": mở bằng Bin chỉ còn 14 cm cạnh cái bánh bao lúc bảy giờ sáng, tua lại
năm phút; Mẹ, Bố, Mít mỗi người giục một lần (112 → 56 → 28 → 14); Mẹ gạch "NHANH LÊN!" trên bảng tủ lạnh (chữ vàng "B");
Bin hỏi ai đưa đi học, rồi bác xe ôm ngoài cổng bấm còi: "Bin ơi, nhanh lên!". 58 s, 26 shot, 1280×720 phóng lên 1920×1080.

## Kiểm tra trước khi đăng

- Tiền đề và tiêu đề không được trùng ý một video cụ thể của kênh khác ([view-jail.md](view-jail.md)).
- "Made for kids": truyện viết cho trẻ em nên YouTube (COPPA) có thể coi là nội dung cho trẻ em; kit ghi để
  chủ kênh tự chọn.
- Không logo, chữ hay tài sản Roblox trong hình, tiêu đề, thumbnail.
