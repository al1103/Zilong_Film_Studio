# Truyện "Ở thị trấn này..." (khối 3D, Blender)

Chủ repo 18/12 gửi bản phân tích kênh Gelo Stories ("In This Town") và nhắn "setup cho roblox", sau đó
"dùng blender để render chứ". Repo học **khuôn kể** của dạng này, làm bản tiếng Việt cho trẻ em với
thị trấn, nhân vật, luật và lời của riêng mình. Không chép nhân vật (vest đỏ, mũ phớt, kính tròn vàng),
câu chữ, tiêu đề hay luật của kênh mẫu; `shotcraft/town-bible.json` → `avoid` liệt kê những thứ phải tránh
và bộ kiểm chặn khi brief đụng vào. Không logo hay tên Roblox trong hình, tiêu đề, thumbnail.

Khuôn thứ hai dùng chung bộ dựng: [counter-stories.md](counter-stories.md).

## Dựng

```bash
bash make-blocky.sh examples/town/ghe-cua-ba.json          # dừng ở ảnh duyệt
LOOK_APPROVED=1 bash make-blocky.sh examples/town/ghe-cua-ba.json
```

1. `node tools/town/episode.mjs brief.json --write tl.json --beats beats.md`: kiểm và căn giờ.
2. Mặt (`tools/blocky/faces.py`), một khung xem trước mỗi shot, ảnh duyệt có nhãn (`tools/blocky/sheet.py`).
   **Gửi `beats.md` + `sheet.jpg` cho chủ repo duyệt trước khi dựng đủ.**
3. Dựng đủ trong Blender (`tools/town/town.py`, EEVEE), 540×960, "on twos" (mỗi khung giữ hai lần,
   15 hình/giây) ở 2 tiến trình song song. Trên máy cloud 4 nhân: tập 88 s mất khoảng 1,5–2 giờ.
4. Nhạc + tiếng động bằng code (`tools/blocky/audio.py`, nhạc `xom`/`nha`/`phieu`), −14 LUFS,
   ghép chữ (`tools/blocky/compose.py`), QA và kiểm chính sách YouTube.

Mặc định ở `opuscraft.config.json` → `blocky` (độ phân giải theo khuôn, samples, step, jobs) và `town`.

## Thế giới cố định

Thị trấn **Gạch Hồng** (`shotcraft/town-bible.json`): quảng trường lát gạch hồng, cây đa, cột loa phường,
bảng tin, nhà ống nhiều màu, tiệm tạp hoá, quán cà phê vỉa hè. Bốn nhân vật, mỗi người một món đồ nhận ra
ngay ở cỡ thumbnail:

| Nhân vật | Vai | Món đồ |
|---|---|---|
| Bi | người kể, mới chuyển tới | balo cam to có miếng vá ngôi sao |
| Na | bạn nhà bên, biết hết luật | áo mưa vàng có mũ trùm |
| bác Lâm | tổ trưởng | loa cầm tay trắng đỏ, tóc bạc |
| cô Tư | tiệm tạp hoá | nón lá |

Một giọng kể duy nhất (Bi, ngôi thứ nhất), giữ nguyên qua mọi tập.

## Brief

`examples/town/*.json`: `format: "town"`, `size: [1080,1920]`, `hook` (1–5 từ, thẻ chữ từ khung 0),
`premise`, khối `town` (luật, khung, cách lách, cái giá, ngoại lệ, lý do thật, cách giải, manh mối gieo
và trả, nhạc, câu hỏi bình luận), `lines` (mỗi câu một `beat`, `*từ*` để tô vàng) và `shots` dưới mỗi câu
(`see`, `cam` {on, size, az, move}, `actors`, `crowd`, `props`). Shot luôn có `see` tả khung hình.

### Ba câu hỏi luật (kiểm trước khi viết tiếp)

1. Luật nói được dưới 10 từ không? (`town.rule`)
2. Luật nhìn thấy được trong một khung không? (`town.frame` + `see` của khung đầu)
3. Nghĩ ra được ít nhất 5 cách cả thị trấn lách luật không? (`town.gags`)

### 7 nhịp (tỉ lệ là chỗ nhịp bắt đầu)

| Nhịp | `beat` | Bắt đầu |
|---|---|---|
| Luật + tour các cách lách | `luat` | 0% |
| Cái giá (lời đồn) | `canh-bao` | 8–26% |
| Đến nơi, lỡ phá luật | `den` | 14–34% |
| Gieo manh mối | `manh-moi` | 28–50% |
| Nạn nhân chứng minh cái giá | `cai-gia` | 38–60% |
| Lật: lý do thật | `lat` | 55–80% |
| Giải bằng chính điều bị cấm + vòng lặp | `chot` | 72–92% |

Câu đầu luôn mở bằng "Ở thị trấn này". Mỗi manh mối (`town.seeds`) gieo ở nửa đầu và trả ở cú lật.
Hài trước, ấm sau; không doạ, không bạo lực, không chê ngoại hình. Mỗi tập một luật mới.

## Nhịp và chữ

- Dài 60–100 s. Giọng kể ~4,4 âm tiết/giây; tiếng Việt đếm theo âm tiết (từ có gạch nối đếm từng phần,
  số đếm theo cách đọc: 64 = 3 âm tiết).
- Shot ≤ 3,2 s (cứng 4,6 s), cắt theo câu.
- Phụ đề hiện **từng chữ** đúng lúc đọc, cụm 2–4 âm tiết, chữ trắng viền đen, `*từ nhấn*` màu vàng,
  đặt trên 20% đáy và lệch trái khỏi cột nút bên phải. `.srt` một dòng mỗi câu để chủ repo tự thu giọng.
- Bản giao là bản không lời (nhạc + tiếng động), như mọi video khác của repo.

## Tập mẫu

`examples/town/ghe-cua-ba.json` "Ghế của bà": thị trấn cấm ngồi; 99 ghế đỏ chờ bà của Bi suốt 40 năm,
ghế thứ 100 nằm trong balo; Bi ngồi xuống thay bà, loa hát trọn bài và cả thị trấn được ngồi. 88 s, 45 shot.
