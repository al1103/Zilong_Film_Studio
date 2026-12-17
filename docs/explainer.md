# Thể loại `explainer`: vật cầm tay + chuỗi câu hỏi mở rộng

Thể loại thứ tư, cho video khoa học và cơ chế ẩn (công nghệ, đồ vật hằng ngày, "vì sao nó chạy
được"). Brief ghi `"genre": "explainer"`; các mặc định khác của repo không đổi (`history` vẫn là
mặc định, look `paper`, nhạc `march`). Hợp với look `kinetic` và nhạc `pulse`.

Nguồn nền: bản phân tích cấu trúc video "I Ate Lab-Grown Chicken" (mục 10 và 11) trong
`/mnt/project-files/opuscraft/references/mrbeast-lab-grown-chicken-phan-tich-chi-tiet.md`. Chỉ học
**hệ thống cấu trúc và cách hình ảnh hoá**; không sao chép nhân vật, trang phục, logo, bố cục
thumbnail hay câu chốt của kênh đó. Khi file này khác bản phân tích thì theo file này.

Số liệu máy đọc nằm trong `genres.explainer` của `shotcraft/retention-rules.json`; kiểm bằng
`checkExplainer` trong `tools/retention-rules.mjs` (chạy trong `checkBriefRetention`).

## Khung kể (Shorts 43–65 s)

1. **Vật cầm tay ở giây 0.** Câu đầu đặt người xem trước một vật quen thuộc (`explainer.object`,
   ví dụ "your phone") và nêu nghịch lý của nó. Từ khoá của vật phải có trong câu đầu hoặc thẻ
   hook; beat 1 có event `prop` vẽ vật đó.
2. **Chuỗi câu hỏi.** Mỗi beat trả lời câu hỏi trước rồi mở câu hỏi lớn hơn: trường `ask` (kết
   bằng "?") trên mọi beat trừ beat cuối. Thiếu chuỗi này thì cắt ngắn video, đừng kéo dài.
3. **3–5 bước đánh số.** Cơ chế chia thành các bước (`step` trên beat, tên ở `explainer.steps`),
   mỗi bước một hành động/vật thể trên hình. Bước tăng tối đa 1 mỗi beat. Thanh bước (step rail)
   ở đầu khung cho người xem biết đang ở đâu.
4. **Bước cuối là "trùm cuối" = twist.** Bước cuối đảo ngược hiểu lầm ban đầu; beat twist phải ở
   bước cuối (twist ở 55–80% video với thể loại này).
5. **Biến nghi ngờ thành phép thử nhìn thấy.** Nói thay nghi ngờ của người xem, rồi đặt hai kết
   quả cạnh nhau trong một khung (`test: true`, event `versus`) để người xem tự đoán trước khi lộ.
   Phép thử đứng trước hoặc tại twist.
6. **Trả thưởng bằng kết quả kiểm chứng được**, không bằng lời khẳng định, rồi câu chốt ngắn
   quay về vật cầm tay ở đầu (Shorts loop về hook).

## Hình ảnh và lời

- **Vật chứa cho thứ vô hình:** ổ khoá cho mã hoá, con dấu cho chữ ký số, sóng cho tín hiệu, đồng
  hồ cho thời gian. Vật hiện đúng lúc lời gọi tên khái niệm.
- **Mỗi câu trừu tượng một thay đổi nhìn thấy:** vật hiện, vòng toả, tia chạy, số phóng to.
- **So sánh trong một khung:** hai vật cạnh nhau (`versus`), trước/sau cùng bố cục.
- **Tỉ lệ bằng vật quen trước con số:** mọi số lớn có `compare` đời thường.
- **Lời gánh số và nhân–quả; hình gánh kích thước và cảm xúc.** Chữ trên hình chỉ neo tên, số,
  nhãn; không giải thích dài. **Phụ đề cháy vẫn giữ** (kênh nhỏ, người xem không bật tiếng).
- **Minh hoạ chỉ cho thứ không cho thấy được**, rồi quay lại vật thật.
- **Một neo không đổi** suốt video (vật cầm tay, thanh bước); màu nền đổi theo bước.
- **Nguồn kiểm chứng để trong mô tả** (`publish.description`) và file `.facts.md` cạnh brief.

## Áp dụng cho làn khác

- **Bản đồ lịch sử/địa lý (10.4):** "vật cầm tay" là một khối quân, con dấu đóng xuống bản đồ,
  cánh cổng, đường biên phát sáng; đổi chương bằng thu nhỏ bản đồ + tên địa điểm lớn; so sánh hai
  đạo quân hai màu cạnh nhau kèm số lớn; thước tỉ lệ bằng thành phố quen trước số km; zoom vào điểm
  xung đột ở giữa, thu ra toàn cảnh ở kết để loop. Các luật này đã khớp tầng hình ảnh của
  `history`; brief lịch sử không cần đổi genre.
- **Cơ chế ẩn/công nghệ (10.5):** dùng nguyên thể loại này: ba lớp cơ chế đánh số, mỗi lớp một
  ẩn dụ vật thể, lớp cuối đảo ngược hiểu lầm; phép thử đặt hai kết quả cạnh nhau.

## Trường brief

```json
"genre": "explainer",
"explainer": {"object": "your phone", "steps": ["Time", "Distance", "Einstein"]},
"beats": [
  {"step": 1, "ask": "But how does a satellite tell time?", "...": "..."},
  {"step": 3, "test": true, "ask": "Which clock is ahead?"},
  {"step": 3, "role": "twist"}
]
```

`node tools/title-to-brief.mjs "<tiêu đề>" --genre explainer` sinh brief có sẵn các trường này.

## Event mới của look kinetic (`tools/comic-history/kinetic.py`, `props.py`)

| `do` | fields | Vẽ |
|---|---|---|
| `prop` | `prop` (`phone`, `satellite`, `clock`, `earth`), `x`, `y` (0–1), `size` (phần chiều ngang), `label`, `bob`, `until`; phone: `drift: {at, until, to}` (chấm lệch dần, có dấu X) | Vật vẽ bằng code, nảy vào, nhún nhẹ |
| `ring` | `x`, `y`, `r`, `pulse` (toả lặp) hoặc `grow` (giây), `colour` | Vòng sóng toả ra |
| `beam` | `from`, `to` (`[x, y]`), `period` | Đường nét đứt, chấm chạy dọc |
| `versus` | `left`, `right` (`{label, result}`), `ahead` (`left`/`right`), `reveal` | Hai bảng cạnh nhau, đồng hồ, bên thắng viền đỏ và số đếm lên |

Thanh bước tự vẽ khi brief có `explainer.steps`: ô bước hiện tại to, màu nhấn, ghi "n TÊN"; bước
xong có dấu tick; bước sau xám. Layout check trong `timeline.json` kiểm cả prop và bảng versus
(vùng an toàn, cột nút, 20% đáy).

## Checklist (mục 11)

- Giây đầu đã có vật thật trong khung và nghịch lý của nó?
- Mỗi khái niệm trừu tượng có vật chứa hoặc hệ quả nhìn thấy?
- Quy trình chia 3–5 bước đánh số, mỗi bước một hành động trên hình?
- Có phép thử nhìn thấy thay cho lời khẳng định?
- Trả lời xong có mở câu hỏi lớn hơn, trừ đoạn kết?
- So sánh nằm trong một khung? Tỉ lệ bằng vật quen trước con số?
- Chữ trên hình chỉ neo tên/số? Phụ đề cháy còn?
- Kết đối xứng với mở đầu, câu cuối loop về vật/hook?

Video đầu: `examples/comic-history/gps-einstein.json` ("Your Phone's GPS Only Works Because of
Einstein", sự thật đã kiểm trong `gps-einstein.facts.md`).
