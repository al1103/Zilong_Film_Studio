# Thiết kế: chấm style Craft và Lemo cho cùng kịch bản

**Trạng thái:** Được người dùng yêu cầu triển khai và đẩy lên Git.

## Mục tiêu

Với một file kịch bản, tạo hai bảng lựa chọn độc lập: video-shotcraft (Craft, 150 styles) và Lemo-Opuscar (99 styles), mỗi bảng xếp hạng style theo từng beat và ghi riêng lý do/điểm.

## Hướng được chọn

1. **Từ khóa trực tiếp trên toàn bộ văn bản STYLE:** nhanh nhưng độ dài/ngôn ngữ của tài liệu làm lệch điểm — không chọn.
2. **Hồ sơ trích có kiểm soát từ mỗi STYLE:** dùng tiêu đề, essence, đoạn “suits” đầu trang, native moves và ngữ pháp shot/camera; ánh xạ focus tiếng Việt sang từ khóa Anh có chủ đích, cộng role/subject/format cues — chọn vì giữ nguyên 99 nguồn và có thể giải thích điểm.
3. **Gán tay metadata mới cho 99 style:** dễ chấm sạch nhưng trùng lặp và tốn duy trì; để sau khi có dữ liệu sử dụng thực tế.

## Hành vi

- Lệnh `npm run shot:dual -- --script <file.json> [--top N]` chạy picker Craft hiện có và picker Lemo, tạo `shotcraft/picks/<name>-craft-styles.md` cùng `shotcraft/picks/<name>-lemo-styles.md`.
- Hai thang điểm độc lập, không đối chiếu trị số với nhau. Báo top N từng beat và giải thích các tín hiệu khớp.
- Picker Lemo duyệt đủ 99 `STYLE.md`; không sửa bản gốc. Cho phép `beat.lemoFocus` để bổ sung cụm từ tiếng Anh khi focus tiếng Việt ngoài từ điển.
- Không render: các STYLE.md là chỉ dẫn sáng tạo, không phải 99 component Remotion. Việc render hai video cần dựng/ánh xạ shot thắng sang scene code ở công việc sau.

## Giới hạn

Đây là heuristic từ các đoạn được trích và từ điển thuật ngữ, không phải hiểu ngữ nghĩa/LLM. Điểm Lemo chỉ hữu ích trong bảng Lemo; cần xem brief gốc trước khi dựng. Không thêm dependency.
