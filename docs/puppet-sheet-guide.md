# Cách vẽ tờ nhân vật giấy (puppet sheet) cho comic-history

Mỗi phe trong một trận cần **một tờ ảnh riêng**, vẽ **một nhân vật** đã tách thành từng mảnh.
Bước cắt (tools/comic-history/extract.py) tự tách nền xanh, đánh số từng mảnh, đoán mảnh nào là đầu, thân, tay, chân, rồi tự tính khớp xoay. Bạn **không cần** vẽ dấu khớp.

## Yêu cầu bắt buộc cho mỗi tờ

| Mục | Yêu cầu |
|---|---|
| Nền | Một màu xanh lá phẳng tuyệt đối **#00FF00**. Không vân, không chuyển màu, không bóng đổ. |
| Màu nhân vật | **Không dùng màu xanh lá** trên áo, mũ, da (phần xanh sẽ bị cắt mất cùng nền). Xanh dương, xanh navy thì được. |
| Kích thước | Ảnh vuông, 1024 x 1024 trở lên (2048 càng tốt). Định dạng PNG. |
| Số mảnh | 9 mảnh, mỗi mảnh vẽ **đúng một lần**, cách nhau rộng, không chạm, không chồng lên nhau. |
| Không có | Chữ, số, cờ, huy hiệu, biểu tượng chính trị, ghim, hình người đã ráp sẵn, khuôn mặt người thật. |

## Bố cục (3 hàng)

1. **Hàng trên:** 4 cái đầu to, tròn, cùng một nhân vật, nhìn thẳng. Từ trái sang phải: bình thường, giận, vui, hoảng.
2. **Hàng giữa:** mũ (hoặc mũ sắt) đứng riêng; thân người đứng riêng (nhìn thẳng, không đầu, không tay, không chân).
3. **Hàng dưới, từ trái sang phải:** cánh tay trên (vai ở trên), cẳng tay kèm bàn tay (khuỷu ở trên), một chân kèm giày (hông ở trên). Mỗi mảnh dựng đứng, **đầu khớp hướng lên trên**.

Nếu app vẽ lệch bố cục một chút cũng không sao: mình xem ảnh đánh số (debug.png) rồi ghi tay vai trò từng mảnh.

## Đặt tên file

Tên file là mã phe trong brief: `A.png`, `B.png`, `C.png`. Gửi kèm tên trận, ví dụ "Cannae A.png".

| Trận | A | B | C |
|---|---|---|---|
| Waterloo | Pháp | Anh | Phổ |
| Cannae | La Mã | Carthage | |
| Hastings | Anh (Saxon) | Norman | Na Uy |
| Midway | Mỹ | Nhật | |

## Mẹo

- Dán nguyên prompt bên dưới (tiếng Anh) vào app vẽ ảnh. Nếu app thêm chữ hay vẽ nhân vật ráp sẵn, bảo nó vẽ lại và nhắc "parts only, no text".
- Các phe trong một trận nên dùng cùng một app để nét vẽ giống nhau.
- Nếu một phe không có ảnh, video vẫn dựng được, chỉ phe đó không có nhân vật.

## Prompt dán sẵn

Mỗi prompt đã gồm phong cách, nhân vật và bố cục. Phần giống nhau ở đầu và cuối được giữ nguyên để các tờ đồng bộ.

### 1. Waterloo

**A.png (Pháp)**
```
A character parts sheet for cut-out paper animation. The background is one perfectly flat, pure chroma green (#00FF00) with no texture, no gradient and no shadows. Each piece looks like hand-painted card cut out with scissors: flat printed colours in a warm, muted print palette, a thin warm-black ink outline, a little paper texture. Comic proportions: an oversized round head, a short body. No text, no letters, no numbers, no flags, no emblems or political symbols, no brass pins, no assembled figure. The character personifies a country or an army, not any real person. Do not use any green on the character. The character: a moustached French infantryman of 1815 in a dark blue coat with white lapels and red cuffs, white trousers, black gaiters and a tall black shako, personifying France. Lay the pieces out as a parts sheet with wide green space between them, nothing touching or overlapping: top row, four large round heads of the same character facing the viewer, expressions from left to right: calm, angry, happy, shocked. Middle row: the hat or helmet on its own, and the torso on its own (front view, with no head, no arms and no legs). Bottom row, left to right, each drawn upright with the joint end at the top: one upper arm (shoulder at the top), one forearm with its hand (elbow at the top), one leg with its boot (hip at the top). Draw each piece only once.
```

**B.png (Anh)**
```
A character parts sheet for cut-out paper animation. The background is one perfectly flat, pure chroma green (#00FF00) with no texture, no gradient and no shadows. Each piece looks like hand-painted card cut out with scissors: flat printed colours in a warm, muted print palette, a thin warm-black ink outline, a little paper texture. Comic proportions: an oversized round head, a short body. No text, no letters, no numbers, no flags, no emblems or political symbols, no brass pins, no assembled figure. The character personifies a country or an army, not any real person. Do not use any green on the character. The character: a stiff British redcoat of 1815 in a red coat with white cross belts, grey trousers, black boots and a black stovepipe shako, personifying Britain. Lay the pieces out as a parts sheet with wide green space between them, nothing touching or overlapping: top row, four large round heads of the same character facing the viewer, expressions from left to right: calm, angry, happy, shocked. Middle row: the hat or helmet on its own, and the torso on its own (front view, with no head, no arms and no legs). Bottom row, left to right, each drawn upright with the joint end at the top: one upper arm (shoulder at the top), one forearm with its hand (elbow at the top), one leg with its boot (hip at the top). Draw each piece only once.
```

**C.png (Phổ)**
```
A character parts sheet for cut-out paper animation. The background is one perfectly flat, pure chroma green (#00FF00) with no texture, no gradient and no shadows. Each piece looks like hand-painted card cut out with scissors: flat printed colours in a warm, muted print palette, a thin warm-black ink outline, a little paper texture. Comic proportions: an oversized round head, a short body. No text, no letters, no numbers, no flags, no emblems or political symbols, no brass pins, no assembled figure. The character personifies a country or an army, not any real person. Do not use any green on the character. The character: a determined Prussian soldier of 1815 in a dark navy coat with red collar, grey trousers, black boots and a plain black peaked cap, personifying Prussia. Lay the pieces out as a parts sheet with wide green space between them, nothing touching or overlapping: top row, four large round heads of the same character facing the viewer, expressions from left to right: calm, angry, happy, shocked. Middle row: the hat or helmet on its own, and the torso on its own (front view, with no head, no arms and no legs). Bottom row, left to right, each drawn upright with the joint end at the top: one upper arm (shoulder at the top), one forearm with its hand (elbow at the top), one leg with its boot (hip at the top). Draw each piece only once.
```

### 2. Cannae

**A.png (La Mã)**
```
A character parts sheet for cut-out paper animation. The background is one perfectly flat, pure chroma green (#00FF00) with no texture, no gradient and no shadows. Each piece looks like hand-painted card cut out with scissors: flat printed colours in a warm, muted print palette, a thin warm-black ink outline, a little paper texture. Comic proportions: an oversized round head, a short body. No text, no letters, no numbers, no flags, no emblems or political symbols, no brass pins, no assembled figure. The character personifies a country or an army, not any real person. Do not use any green on the character. The character: a stout Roman legionary in a red wool tunic, a bronze helmet with a red horsehair crest, leather sandals, personifying Rome. Lay the pieces out as a parts sheet with wide green space between them, nothing touching or overlapping: top row, four large round heads of the same character facing the viewer, expressions from left to right: calm, angry, happy, shocked. Middle row: the hat or helmet on its own, and the torso on its own (front view, with no head, no arms and no legs). Bottom row, left to right, each drawn upright with the joint end at the top: one upper arm (shoulder at the top), one forearm with its hand (elbow at the top), one leg with its boot (hip at the top). Draw each piece only once.
```

**B.png (Carthage)**
```
A character parts sheet for cut-out paper animation. The background is one perfectly flat, pure chroma green (#00FF00) with no texture, no gradient and no shadows. Each piece looks like hand-painted card cut out with scissors: flat printed colours in a warm, muted print palette, a thin warm-black ink outline, a little paper texture. Comic proportions: an oversized round head, a short body. No text, no letters, no numbers, no flags, no emblems or political symbols, no brass pins, no assembled figure. The character personifies a country or an army, not any real person. Do not use any green on the character. The character: a wiry Carthaginian soldier in a cream and purple striped tunic, a round bronze helmet, a short cape, sandals, personifying Carthage. Lay the pieces out as a parts sheet with wide green space between them, nothing touching or overlapping: top row, four large round heads of the same character facing the viewer, expressions from left to right: calm, angry, happy, shocked. Middle row: the hat or helmet on its own, and the torso on its own (front view, with no head, no arms and no legs). Bottom row, left to right, each drawn upright with the joint end at the top: one upper arm (shoulder at the top), one forearm with its hand (elbow at the top), one leg with its boot (hip at the top). Draw each piece only once.
```

### 3. Hastings

**A.png (Anh, Saxon)**
```
A character parts sheet for cut-out paper animation. The background is one perfectly flat, pure chroma green (#00FF00) with no texture, no gradient and no shadows. Each piece looks like hand-painted card cut out with scissors: flat printed colours in a warm, muted print palette, a thin warm-black ink outline, a little paper texture. Comic proportions: an oversized round head, a short body. No text, no letters, no numbers, no flags, no emblems or political symbols, no brass pins, no assembled figure. The character personifies a country or an army, not any real person. Do not use any green on the character. The character: a bearded Anglo-Saxon housecarl of 1066 in a long mail shirt over a rust-red tunic, a conical iron helmet with a nose guard, brown leg wraps and leather shoes, personifying the English. Lay the pieces out as a parts sheet with wide green space between them, nothing touching or overlapping: top row, four large round heads of the same character facing the viewer, expressions from left to right: calm, angry, happy, shocked. Middle row: the hat or helmet on its own, and the torso on its own (front view, with no head, no arms and no legs). Bottom row, left to right, each drawn upright with the joint end at the top: one upper arm (shoulder at the top), one forearm with its hand (elbow at the top), one leg with its boot (hip at the top). Draw each piece only once.
```

**B.png (Norman)**
```
A character parts sheet for cut-out paper animation. The background is one perfectly flat, pure chroma green (#00FF00) with no texture, no gradient and no shadows. Each piece looks like hand-painted card cut out with scissors: flat printed colours in a warm, muted print palette, a thin warm-black ink outline, a little paper texture. Comic proportions: an oversized round head, a short body. No text, no letters, no numbers, no flags, no emblems or political symbols, no brass pins, no assembled figure. The character personifies a country or an army, not any real person. Do not use any green on the character. The character: a clean-shaven Norman knight of 1066 with a shaved back of the head, a knee-length mail coat over a blue tunic, a conical steel helmet with a nose guard, tall riding boots, personifying the Normans. Lay the pieces out as a parts sheet with wide green space between them, nothing touching or overlapping: top row, four large round heads of the same character facing the viewer, expressions from left to right: calm, angry, happy, shocked. Middle row: the hat or helmet on its own, and the torso on its own (front view, with no head, no arms and no legs). Bottom row, left to right, each drawn upright with the joint end at the top: one upper arm (shoulder at the top), one forearm with its hand (elbow at the top), one leg with its boot (hip at the top). Draw each piece only once.
```

**C.png (Na Uy)**
```
A character parts sheet for cut-out paper animation. The background is one perfectly flat, pure chroma green (#00FF00) with no texture, no gradient and no shadows. Each piece looks like hand-painted card cut out with scissors: flat printed colours in a warm, muted print palette, a thin warm-black ink outline, a little paper texture. Comic proportions: an oversized round head, a short body. No text, no letters, no numbers, no flags, no emblems or political symbols, no brass pins, no assembled figure. The character personifies a country or an army, not any real person. Do not use any green on the character. The character: a big blond Norse warrior of 1066 with braided beard, a grey wool tunic and fur-trimmed cloak, a plain rounded iron helmet with no horns, wrapped trousers and leather boots, personifying the Norwegians. Lay the pieces out as a parts sheet with wide green space between them, nothing touching or overlapping: top row, four large round heads of the same character facing the viewer, expressions from left to right: calm, angry, happy, shocked. Middle row: the hat or helmet on its own, and the torso on its own (front view, with no head, no arms and no legs). Bottom row, left to right, each drawn upright with the joint end at the top: one upper arm (shoulder at the top), one forearm with its hand (elbow at the top), one leg with its boot (hip at the top). Draw each piece only once.
```

### 4. Midway

**A.png (Mỹ)**
```
A character parts sheet for cut-out paper animation. The background is one perfectly flat, pure chroma green (#00FF00) with no texture, no gradient and no shadows. Each piece looks like hand-painted card cut out with scissors: flat printed colours in a warm, muted print palette, a thin warm-black ink outline, a little paper texture. Comic proportions: an oversized round head, a short body. No text, no letters, no numbers, no flags, no emblems or political symbols, no brass pins, no assembled figure. The character personifies a country or an army, not any real person. Do not use any green on the character. The character: a cheerful 1942 navy dive-bomber pilot in a tan flight suit, a brown leather flying helmet with goggles pushed up, a yellow life vest and brown boots, personifying the United States Navy. Lay the pieces out as a parts sheet with wide green space between them, nothing touching or overlapping: top row, four large round heads of the same character facing the viewer, expressions from left to right: calm, angry, happy, shocked. Middle row: the hat or helmet on its own, and the torso on its own (front view, with no head, no arms and no legs). Bottom row, left to right, each drawn upright with the joint end at the top: one upper arm (shoulder at the top), one forearm with its hand (elbow at the top), one leg with its boot (hip at the top). Draw each piece only once.
```

**B.png (Nhật)**
```
A character parts sheet for cut-out paper animation. The background is one perfectly flat, pure chroma green (#00FF00) with no texture, no gradient and no shadows. Each piece looks like hand-painted card cut out with scissors: flat printed colours in a warm, muted print palette, a thin warm-black ink outline, a little paper texture. Comic proportions: an oversized round head, a short body. No text, no letters, no numbers, no flags, no emblems or political symbols, no brass pins, no assembled figure. The character personifies a country or an army, not any real person. Do not use any green on the character. The character: a proud 1942 carrier pilot in a dark brown flight suit, a brown leather flying helmet with goggles and a white scarf, black boots, personifying the Japanese navy, with no rising-sun or other emblem anywhere. Lay the pieces out as a parts sheet with wide green space between them, nothing touching or overlapping: top row, four large round heads of the same character facing the viewer, expressions from left to right: calm, angry, happy, shocked. Middle row: the hat or helmet on its own, and the torso on its own (front view, with no head, no arms and no legs). Bottom row, left to right, each drawn upright with the joint end at the top: one upper arm (shoulder at the top), one forearm with its hand (elbow at the top), one leg with its boot (hip at the top). Draw each piece only once.
```
