# STYLE GUIDE — Hoạt hình lịch sử kiểu "OverSimplified" (cutout 2D)
### Tài liệu tự-chứa để một AI agent khác học và dựng video cùng phong cách

> **Đọc tài liệu này như một bản spec.** Mọi thông số dưới đây được đo từ việc mổ ngược một video OverSimplified thật (dài ~38 phút, 1080p/30fps). Agent đọc xong phải: (1) nhận diện đúng phong cách, (2) dựng được video cùng chất, (3) tự kiểm tra output có "đúng chất" không. Không cần bất kỳ ngữ cảnh nào ngoài file này.
>
> **Phạm vi:** đây KHÔNG phải pipeline sinh video AI. Phong cách này là **hoạt hình cắt-ghép 2D thủ công (cutout/puppet animation)**. Agent hãy dựng bằng công cụ animation (After Effects / Toon Boom / Cartoon Animator), KHÔNG dùng model sinh hình cho phần thân.

---

## 1. PHONG CÁCH LÀ GÌ — "DNA" nhận diện

Một câu: **hoạt hình cutout phẳng, cử động tối giản, nền vẽ tay, kể một câu chuyện lịch sử có thật bằng giọng châm biếm tỉnh bơ, nhồi gag thời đại, và thỉnh thoảng chèn media thật để gây cười.**

7 đặc điểm bắt buộc (thiếu 1 là lệch chất):
1. **Nhân vật cutout phẳng**: đầu tròn to, mắt chấm đen, miệng nhỏ, thân hình cắt rời khớp nối. Không khối, không bóng đổ thực.
2. **Cử động giới hạn** ("limited animation"): nhún đầu, vung tay, trượt vị trí; đổi cảm xúc bằng **thay layer mặt**, KHÔNG lip-sync chi tiết.
3. **Nền vẽ tay phẳng**: màu bệt, phối cảnh đơn giản, không ánh sáng vật lý.
4. **Bản đồ là nhân vật chính của phần giải thích**: ảnh vệ tinh/bản đồ thật phủ khối màu lãnh thổ + mũi tên + nhãn.
5. **Giọng dẫn người thật, châm biếm, tỉnh bơ**; tác giả tự lồng mọi nhân vật bằng giọng méo/cao.
6. **Caption/joke đặt tay** (chữ trắng viền đen) + **title card** đồ họa bùng nổ.
7. **Lật phong cách bằng media thật** ở gag/epilogue (ảnh stock, footage, screenshot, chân dung).

Giọng điệu kịch bản: **"kể chuyện thật nhưng như đang đùa"** — dữ kiện lịch sử chính xác, nhưng narrator bình luận khô khốc, hay tự ngắt để chèn gag ("…tôi không bịa đâu").

---

## 2. THÔNG SỐ KỸ THUẬT CHUẨN

| Thông số | Giá trị | Ghi chú |
|---|---|---|
| Độ phân giải | 1920×1080 | 16:9 |
| Tốc độ khung | **30 fps** | |
| Nhịp animate | ~ "on twos" (vẽ/giữ 2 khung một) | cảm giác giật nhẹ đặc trưng |
| Thời lượng tập | 8–40 phút | event ngắn ~8–12', event lớn 20–40' |
| Độ dài 1 shot | 1–6s hội thoại; 0.3–1s cho cắt nhanh/epilogue | cắt bám **thoại** |
| Bảng màu | màu bệt, no-gradient trên nhân vật; nền có gradient nhẹ | |

---

## 3. HỆ THỐNG NHÂN VẬT (cutout)

**Giải phẫu 1 nhân vật** (vẽ layer rời để rig):
- `head` (đầu tròn to, ~40–50% chiều cao nhân vật) — chứa sub-layer: `face_neutral`, `face_happy`, `face_angry`, `face_shocked`, `face_crazy` (đổi cảm xúc = đổi layer này).
- `eyes` (2 chấm đen; tùy chọn layer `blink`).
- `brow` (lông mày — đòn bẩy biểu cảm chính).
- `body` (thân áo), `arm_L`, `arm_R` (khớp ở vai), `hand_L`, `hand_R`, `leg_L`, `leg_R` (thường ẩn/tĩnh).
- Phụ kiện định danh: `hat`, `beard`, `glasses`, `uniform` — giữ **đồng nhất xuyên suốt** để nhận ra cùng nhân vật.

**Quy tắc thiết kế:**
- Đầu to, cổ ngắn/ẩn, tỉ lệ "chibi" nhẹ.
- Màu phân biệt phe (vd quân xanh/đỏ), nhưng tạo hình đơn giản như nhau.
- **Một rig dùng lại**: nhân vật quần chúng = nhân bản 1 rig, đổi màu/mũ. Đám đông = tile nhiều bản.
- Biểu cảm cường điệu: cảnh gào → `face_shocked`/`face_crazy` miệng mở hết cỡ.

**Countryball/biến thể:** để nhân cách hóa quốc gia, dùng **quả cầu màu cờ có mặt chấm** (như "countryball") đặt trên bản đồ.

---

## 4. NỀN & BỐI CẢNH

- Vẽ phẳng, màu bệt; gradient nhẹ cho bầu trời/ánh sáng là tối đa.
- Phối cảnh chính diện hoặc 3/4 đơn giản; đường chân trời cao, nhiều mảng màu lớn (đồng cỏ xanh, gỗ nâu, trời xanh nhạt).
- **Không** đổ bóng vật lý; ánh sáng là minh hoạ, không phải "phương án quay".
- Bối cảnh lặp lại (lớp học, ngoại cảnh nhà gỗ, nội thất văn phòng, chiến trường) — dựng 1 lần, tái sử dụng.
- Hiệu ứng khí quyển dùng overlay: tia nắng xuyên rừng, vignette tối cho cảnh kịch tính.

---

## 5. THƯ VIỆN LOẠI CẢNH (scene-type library) — công thức dựng từng loại

| # | Loại cảnh | Khi nào dùng | Cách dựng |
|---|---|---|---|
| T1 | **Hội thoại nhân vật** | kể chuyện, gag | 1–3 nhân vật cutout trên nền vẽ; animate giới hạn; caption thoại trắng-viền-đen |
| T2 | **Lớp học / explainer** | thiết lập bối cảnh, giải thích khái niệm | 2 "giáo viên" cutout trước màn chiếu bản đồ; cờ + kệ sách khung hai bên |
| T3 | **Bản đồ động** | địa lý, di chuyển quân, lãnh thổ | ảnh vệ tinh/bản đồ scan làm nền → phủ fill màu lãnh thổ + mũi tên + nhãn (xem §6) |
| T4 | **Trận chiến "epic"** | leo thang, xung đột | cutout tàu/pháo/đội quân (nhân bản lính thành hàng); cận cảnh chỉ huy xen caption hài |
| T5 | **Cảnh mood** | lắng, lãng mạn, bi | **ảnh thật** (sao/phong cảnh) làm nền + cutout foreground; nhạc đổi tông |
| T6 | **Nhại phim** | khoảnh khắc kịch/điên | zoom mặt + swap `face_crazy` + gradient tối + vignette + chuyển cảnh stylized |
| T7 | **Title card** | chốt chương, đặt tên | đồ họa starburst/banner pop-in (scale bung + settle) |
| T8 | **Montage media thật** | epilogue, gag hiện đại | cắt nhanh 1–3s: ảnh stock/footage/screenshot/film clip/chân dung |

> Một tập điển hình xen kẽ **T2/T3 (giải thích)** ↔ **T1/T4 (kịch)**, chốt bằng **T7**, và kết bằng **T8**.

---

## 6. BẢN ĐỒ ĐỘNG — chi tiết (đặc sản của phong cách)

1. **Nền**: ảnh vệ tinh thật (NASA/Google Earth/stock) HOẶC bản đồ lịch sử scan thật (tạo uy tín rồi chọc cười).
2. **Lớp lãnh thổ**: khối màu bệt (đỏ/xanh/vàng) phủ lên vùng, **animate fill lan ra** khi lãnh thổ đổi.
3. **Đường biên**: vẽ nét trắng/cyan, animate vẽ dần theo thời gian.
4. **Nhãn & mũi tên**: text đặt tay ("Lake of the Woods", "Oregon Trail"); mũi tên "WAR"/"ARMY" quét vào.
5. **Infographic gag**: số liệu phóng to ("Population: 38tr vs 329.5tr", "10 rounds / bird").
6. **Camera**: pan/zoom chậm trên bản đồ, không rung.

---

## 7. NGUYÊN TẮC ANIMATION (limited animation)

- **Ít khung, giữ lâu**: nhân vật đứng yên phần lớn thời gian, chỉ cử động khi nói/nhấn.
- **Cử động gốc**: nhún đầu theo nhịp nói, vung/giơ tay 1–2 lần/câu, trượt vào/ra khung.
- **Biểu cảm = cắt layer mặt** (không morph). Cắt phựt sang `face_angry`/`face_shocked` đúng từ khóa.
- **Không lip-sync âm vị**; tối đa là há/ngậm miệng theo câu.
- **Cường điệu khi cao trào**: giật mạnh, phóng to mặt, rung khung.
- Nhịp cắt shot bám **VO** (câu nói kết thúc → cắt), không bám beat nhạc.

---

## 8. HIỆU ỨNG & CHUYỂN CẢNH

- **Hard cut** là mặc định (90%).
- **Nhại phim**: zoom-in + vignette tối + swap mặt điên + nhạc căng.
- **Wipe stylized**: vệt "lỏng" màu quét ngang; iris/spotlight thu vào 1 điểm.
- **Pop/scale**: title card và sticker bung ra rồi nảy nhẹ (overshoot).
- **Muzzle flash / impact**: vẽ tay, kèm SFX mạnh.

---

## 9. ÂM THANH

- **VO (lồng tiếng)**: **người thật**, 1 narrator châm biếm + tự diễn mọi nhân vật bằng **nhiều giọng** (đổi cao độ/nhịp). TUYỆT ĐỐI không TTS — đây là linh hồn phong cách.
- **Nhạc nền**: library điện ảnh/giao hưởng (~95–150 BPM), đổi track theo hồi: trầm hùng (trận chiến), nhẹ (mood), hài chùng (phản cao trào). Nguồn: Epidemic Sound / Artlist / YouTube Audio Library.
- **SFX**: đặt theo **sự kiện hình** (súng, kẹt đạn, pop chữ, vật rơi, màn trập). Từ thư viện SFX.
- Cắt cảnh bám thoại, không ép bám nhịp.

---

## 10. PACKAGING (lớp chữ — đắp SAU CÙNG)

- **Caption thoại/joke**: chữ trắng, viền đen đậm, đặt tay theo từng câu VO. Đây là **nguồn hài chính** (narrator nói một đằng, caption bồi một nẻo).
- **Font**: sans-serif đậm, bo nhẹ; kích thước lớn, đọc rõ ở mobile.
- **花字 (chữ nhấn)**: từ khóa phóng to, nghiêng, đôi khi màu.
- **Nhãn bản đồ / title / infographic**: đồ họa riêng.
- **Quy tắc vàng**: packaging KHÔNG dựng chung với animation — đắp cuối để chữ sắc nét và dễ đổi nội dung/đa ngôn ngữ.

---

## 11. CÔNG THỨC KỊCH BẢN (narrative formula)

Viết **VO trước**, hình bám VO. Khung 6 phần:
1. **Hook** (0–60s): bản đồ/câu dẫn phi lý kéo người xem vào.
2. **Thiết lập** (T2/T3): bối cảnh, tiền đề bằng lớp học + bản đồ.
3. **Nhân vật + mâu thuẫn** (T1): giới thiệu các bên, gieo gag thời đại.
4. **Leo thang → cao trào** (T4/T6): xung đột, nhại phim.
5. **Giải quyết** (T7): title card chốt.
6. **Epilogue** (T8): montage media thật, gag hiện đại, nút thắt cuối.

**Nguyên tắc viết:**
- Dữ kiện **chính xác** (tra cứu thật); hài đến từ **cách kể**, không phải bịa sử.
- 1–2 **running gag** xuyên tập (một nhân vật/vật thể lặp lại).
- Gag **anachronism** (vật dụng hiện đại trong bối cảnh xưa) là đặc sản.
- Narrator hay tự ngắt: "…và vì lý do nào đó, họ đồng ý."
- Có thể chèn **slot quảng cáo** giữa tập (đọc tài trợ, nền đồ họa).

---

## 12. MEDIA THẬT TRONG EPILOGUE (T8)

Mục đích: **cú lật phong cách** gây cười sau cả tập hoạt hình.
- Loại media: ảnh stock (reaction/meme), footage thiên nhiên/thành phố, ảnh báo cũ, **screenshot bình luận YouTube thật**, film clip, chân dung thật (có thể chỉnh "mắt phát sáng").
- Cắt **rất nhanh** (1–3s), nhịp dồn.
- **Chú ý bản quyền**: dùng stock có license; screenshot bình luận nên che tên.

---

## 13. PIPELINE SẢN XUẤT (workflow agent làm theo)

```
1. Nghiên cứu chủ đề      → tra dữ kiện chính xác, chọn "điểm phi lý" làm hook
2. Viết kịch bản (VO)     → theo khung §11, gieo running gag + anachronism
3. Thu âm VO              → người thật, nhiều giọng; dựng timeline theo VO
4. Thiết kế nhân vật      → character sheet, vẽ layer rời (§3)
5. Vẽ nền + đồ họa        → bối cảnh (§4), bản đồ (§6), title/infographic
6. Rig + animate          → limited animation (§7), bám VO
7. Hiệu ứng + chuyển cảnh → §8
8. Nhạc + SFX             → §9
9. Đắp caption            → SAU CÙNG (§10)
10. Epilogue media thật   → §12
11. Xuất 1080p/30fps
```

**Công cụ:** After Effects + RubberHose/DUIK/Joysticks'n Sliders (sát nhất) · hoặc Toon Boom Harmony · hoặc Cartoon Animator (dễ cho người mới). Vẽ: Illustrator/Photoshop/Procreate (xuất layer rời).

---

## 14. CHECKLIST KIỂM TRA CHẤT LƯỢNG ("có đúng chất không?")

Tự chấm từng mục; thiếu nhiều = chưa đúng phong cách:
- [ ] Nhân vật đầu tròn, mắt chấm, **phẳng**, không bóng khối?
- [ ] Cử động **giới hạn**, đổi cảm xúc bằng cắt layer mặt (không morph/lip-sync chi tiết)?
- [ ] Có ít nhất một **cảnh bản đồ động** (vệ tinh + fill lãnh thổ + mũi tên/nhãn)?
- [ ] Có **lớp học/explainer** để thiết lập?
- [ ] VO là **người thật**, giọng châm biếm, nhiều giọng nhân vật?
- [ ] Nhạc điện ảnh đổi tông theo hồi; cắt bám thoại?
- [ ] Caption trắng-viền-đen đặt tay, là nguồn hài?
- [ ] Có **running gag** + ít nhất một **gag anachronism**?
- [ ] Có **title card** chốt chương?
- [ ] Epilogue **lật sang media thật**?
- [ ] Dữ kiện lịch sử **chính xác** (hài từ cách kể, không bịa sử)?

---

## 15. TEMPLATE (agent điền trực tiếp)

### 15.1 Character spec
```yaml
id: meredith
name: "Thiếu tá Meredith"
role: "Chỉ huy chiến dịch"
voice: "nam, trầm, nghiêm trang giả tạo"
look:
  head: "tròn, da nhạt"
  hair/hat: "mũ sĩ quan"
  beard/glasses: "ria mép"
  outfit: "quân phục xanh đậm"
  distinguishing: "luôn nghiêm, hay phát biểu hùng hồn"
expressions: [neutral, determined, defeated, shocked]
layers: [head, face_x4, eyes, brow, body, arm_L, arm_R, hat]
reuse: false   # true nếu là nhân vật quần chúng nhân bản
```

### 15.2 Scene card
```yaml
scene_id: S6.2
act: "Hồi 6 — Trận đập nước"
duration_s: 25
type: T4+T6          # loại cảnh (xem §5)
background: "đập nước, đồng cỏ"
characters: [meredith, linh_x2, emu_crowd]
action: "súng nhả đạn → ~12 emu ngã → súng KẸT → đàn chạy thoát"
VO: "Súng khai hỏa. Khoảng mười hai con gục xuống… rồi súng kẹt."
caption: "~12 down · GUN JAMMED"
sfx: [machine_gun, jam_clunk, emu_call]
music: "căng → hụt hơi hài"
```

### 15.3 Shot list row
```
| shot | t_in | t_out | type | bối cảnh | nhân vật | action animate | VO | caption | sfx |
```

### 15.4 Hướng dẫn giọng VO (tone guide)
- Narrator: khô, châm biếm, tốc độ vừa, hay nhấn mạnh từ phi lý, ngắt để bồi gag.
- Nhân vật: cường điệu, méo giọng, cao hơn narrator; phản diện trầm/chậm.
- Không đọc như tài liệu; đọc như đang kể chuyện vui cho bạn nghe.

---

## 16. NHỮNG LỖI THƯỜNG GẶP (đừng làm)
- ❌ Dùng TTS cho VO → mất chất ngay.
- ❌ Animate quá mượt/đổ bóng 3D → không còn "cutout".
- ❌ Lip-sync chi tiết từng âm → sai phong cách (dùng swap mặt).
- ❌ Bịa dữ kiện lịch sử cho vui → phong cách này hài trên nền **sự thật**.
- ❌ Đắp caption trong lúc animate → phải đắp lớp cuối.
- ❌ Dùng AI sinh cả cảnh nhân vật → không ra chất cutout; AI chỉ hợp cho vài media/đồ họa phụ.
- ❌ Bỏ epilogue media thật → mất cú "lật phong cách" đặc trưng.

---

*Hết. Tài liệu này đủ để một agent dựng một video cùng phong cách từ đầu đến cuối. Kèm theo (nếu có): `SCRIPT_EmuWar_full.md` là ví dụ kịch bản hoàn chỉnh áp dụng đúng spec này.*
