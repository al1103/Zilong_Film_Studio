# Phương án remake — Video same-style OverSimplified (cutout 2D thủ công)

> Mục tiêu: làm 1 video **cùng công thức OverSimplified** cho **chủ đề của bạn**, dựng **hoạt hình cutout 2D bằng tay** (không dùng AI sinh hình).
> Cơ sở: đo từ "The Pig War – OverSimplified" (38:43, 1080p/30fps) qua 5 đoạn mẫu đã mổ.

---

## 0. Thông số kỹ thuật gốc (bám theo cho đúng chất)
- **Độ phân giải / tốc độ khung:** 1080p, **30fps**, tỉ lệ 16:9.
- **Kiểu động:** hoạt hình giới hạn ("limited animation") — nhân vật **cutout phẳng khớp nối**, cử động tiết kiệm (nhún đầu, vung tay, đổi biểu cảm bằng cách thay layer mặt), **không lip-sync chi tiết**.
- **Nền:** vẽ tay phẳng (flat illustration), không đổ bóng thực.
- **Giọng:** 1 người thật tự lồng mọi nhân vật (KHÔNG TTS).
- **Nhạc:** nhạc điện ảnh/giao hưởng thư viện (~95–150 BPM tùy đoạn), cắt cảnh bám **thoại** không bám nhịp.
- **Chữ:** caption thoại/joke **đặt tay** (trắng, viền đen), title card đồ họa.

---

## 1. Công thức cấu trúc (giữ "narrative line", thay nội dung)
Đây là bộ khung khiến video "giống OverSimplified" — bạn giữ khung, thay chủ đề:

1. **Cold open / Hook (0–60s):** bản đồ động hoặc 1 câu hỏi/gag mở màn kéo người xem vào.
2. **Thiết lập bối cảnh bằng bản đồ + lớp học:** 2 nhân vật "giáo viên" cutout đứng trước màn chiếu bản đồ, giải thích tiền đề. (mẫu A)
3. **Giới thiệu nhân vật + mâu thuẫn:** cảnh hội thoại cutout, caption hài, gag thời đại (vật dụng hiện đại trong bối cảnh xưa). (mẫu B/E)
4. **Leo thang → cao trào:** cảnh hành động dàn dựng "epic" bằng cutout (quân đội, tàu, đại bác…), nhại phim (zoom mặt + ánh sáng tối + chuyển cảnh stylized). (mẫu B/C)
5. **Giải quyết:** title card chốt chương ("WAR OF 1812", "JOINT MILITARY OCCUPATION"). (mẫu A/C)
6. **Epilogue hài = lật phong cách:** montage nhanh dùng **media thật** (ảnh stock, footage, screenshot bình luận, film clip, chân dung) để chốt bằng tiếng cười. (mẫu D)

> Mẹo: viết kịch bản (VO) TRƯỚC, mọi hình bám theo VO. OverSimplified là "kịch bản dẫn, hình minh hoạ".

---

## 2. Pipeline dựng cutout 2D (từng bước)

**Công cụ gợi ý (chọn 1 bộ):**
- **After Effects + plugin rig** (RubberHose / DUIK / Joysticks'n Sliders) — sát chất OverSimplified nhất.
- **Toon Boom Harmony** — rig cutout chuyên nghiệp.
- **Cartoon Animator (CrazyTalk Animator)** — rẻ, nhanh cho người mới, auto lip-sync nhẹ.
- Vẽ nhân vật/nền: **Illustrator / Photoshop / Procreate** (xuất layer rời: đầu, thân, tay, các layer mặt biểu cảm).

**Các bước:**
1. **Viết kịch bản + ghi âm VO** (người thật, hoặc nhiều giọng cho từng nhân vật). Dựng timeline theo VO.
2. **Thiết kế nhân vật:** 1 bảng character sheet/nhân vật, đầu tròn mắt chấm, layer rời để rig. Giữ **mỗi nhân vật 1 bộ đồng nhất** xuyên suốt.
3. **Vẽ nền phẳng** cho từng bối cảnh (lớp học, ngoại cảnh, nội thất, chiến trường…).
4. **Rig + animate giới hạn:** nhún/xoay đầu, vung tay, thay layer mặt khi đổi cảm xúc; cảnh "điên" = swap mặt + phủ gradient tối + vignette.
5. **Bản đồ động:** nền ảnh vệ tinh/ bản đồ → phủ **khối màu lãnh thổ** (fill), **mũi tên + nhãn** animate (xem §3).
6. **Title card:** đồ họa starburst/banner pop-in.
7. **Chuyển cảnh stylized:** wipe "lỏng", iris/spotlight, hard cut.
8. **Ghép nhạc + SFX**, rồi **đắp caption** (xem §4–5).
9. Xuất 1080p/30fps.

---

## 3. Công thức từng loại cảnh (đo từ mẫu)

| Loại cảnh | Cách dựng | Mẫu |
|---|---|---|
| Hội thoại nhân vật | Cutout rig trên nền vẽ tay; cử động giới hạn; caption thoại | B, E |
| Lớp học/explainer | 2 "giáo viên" cutout + màn chiếu bản đồ + cờ/kệ sách | A |
| Bản đồ động | Ảnh vệ tinh (NASA/Google Earth/stock) **hoặc** bản đồ lịch sử scan làm nền → phủ fill màu lãnh thổ + mũi tên + nhãn (AE) | A, D |
| Trận chiến "epic" | Cutout tàu/đại bác/đội quân (lính lặp thành hàng); cận cảnh sĩ quan xen caption hài | C |
| Cảnh mood (đêm) | **Ảnh thật** (dải Ngân Hà/phong cảnh) làm nền + cutout foreground | E |
| Nhại phim | Zoom mặt + swap biểu cảm "điên" + gradient tối + vignette + wipe stylized | B |
| Title card | Starburst/banner đồ họa pop-in | A, C |

---

## 4. Âm thanh
- **VO:** thu người thật; làm **nhiều giọng** cho nhân vật (đổi cao độ/nhịp). Đây là linh hồn phong cách — đừng dùng TTS.
- **Nhạc nền:** mua/library nhạc điện ảnh (Epidemic Sound, Artlist, YouTube Audio Library…); đổi track theo đoạn (trầm hùng cho trận chiến, nhẹ cho mood).
- **SFX:** đặt theo sự kiện hình (súng, pop chữ, vật rơi) từ thư viện SFX.
- **Cắt cảnh bám thoại**, không ép bám nhịp nhạc.

## 5. Packaging (đắp lớp cuối, KHÔNG dựng chung với animation)
- **Caption thoại/joke:** chữ trắng viền đen, đặt tay theo từng câu VO (đây là nguồn hài chính).
- **Nhãn bản đồ, title card, infographic** (vd "Population 38tr / 329.5tr") = đồ họa riêng.
- Đắp lớp này **sau cùng** để chữ sắc nét và dễ đổi nội dung.

## 6. Checklist tài sản cần chuẩn bị
- [ ] Kịch bản VO (chủ đề của bạn) + bản ghi âm nhiều giọng.
- [ ] Character sheet từng nhân vật (layer rời để rig).
- [ ] Bộ nền vẽ tay cho từng bối cảnh.
- [ ] Ảnh bản đồ nền (vệ tinh/lịch sử) + bộ fill lãnh thổ + mũi tên/nhãn.
- [ ] **Thư viện media thật cho epilogue:** ảnh stock, footage, screenshot bình luận, film clip, chân dung (chuẩn bị bản quyền/stock license).
- [ ] Nhạc library + bộ SFX.
- [ ] Font + style caption (trắng, viền đen).
