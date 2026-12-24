# Luật: Phim dài 16:9

Đọc khi brief có format long. Lời chủ repo giữ nguyên văn.

- **`longform`** (phim lịch sử dài 16:9, 5–25 phút): theo [docs/longform.md](../longform.md). Brief có
  `"format": "long"`, mỗi beat có `scene` T1–T8 và `act`, dàn nhân vật qua `comic.cast` + `who`, cảnh sân
  khấu (`kind: "scene"`, ảnh nền tuỳ chọn). Vẫn giao bản không lời + `.srt`; nhân vật mới dùng tờ có sẵn hoặc vẽ bằng code, để prompt sẵn cho chủ repo;
  kiểm sự thật và ghi chỗ sửa; tư liệu thật chỉ từ file chủ repo đưa kèm giấy phép, không thì vẽ.
  Phim đầu: `examples/longform/emu-war.json` (sự thật đã kiểm: `emu-war.facts.md`).
- **Video dài không có khoảng lặng** (chủ repo, 15/12): mỗi nhịp dài theo lời đọc + ~1 s, giọng mẫu
  ~165–175 từ/phút (chậm hơn Shorts) để tự thu giọng theo `.srt`; màn chiếu lớp học luôn có nội dung;
  QA `silence` trượt nếu lặng quá 3 s giữa hai câu (trừ nhịp `hold`). Chi tiết: docs/longform.md.
