# Luật: Phim giả thuyết ("nếu một người...") kiểu 2D trên map 3D

Chủ repo 25/12, sau khi xem đoạn mẫu nhân vật phẳng đi trong làng 3D: "đúng dạng này", "config để sau này làm dạng như thế". Cách
dựng: [docs/world25.md](../world25.md). Hồ sơ studio: `whatif`.

## Truyện là phần quyết định

Chủ repo 25/12: "quan trọng là cốt truyện mỗi 1 video". Nhân vật và kiểu hình giữ nguyên qua các tập, nên **truyện phải mới mỗi tập**.

- Viết trước khi dựng: một người, một việc phải làm ngay, và chính kiến thức hiện đại gây rắc rối. Không liệt kê "bạn sẽ phát minh
  ra...". Không ai mất gì thì chưa phải truyện.
- Brief ghi `whatif`: `knows` (biết điều gì), `needs` (phải làm gì ngay), `backfires` (kiến thức gây hại ra sao), `pays` (cuối cùng mất
  gì), `duel` (bản kia kể ra sao, vì sao người đọc mù chọn bản này). Kèm `shape`, `spine`, `link`, `ask` như mọi phim.
- Tập mới không được trùng từ hai mục `whatif` với tập cũ: đổi thời đại mà giữ khung truyện là làm hàng loạt.
- `brief-gate` chặn khi thiếu hoặc trùng; `run.py` từ chối dựng phim khi truyện chưa qua cổng, chỉ cho xem khung (`--stills`).
- Luật chung: [noi-dung.md](noi-dung.md) và mục story trong [retention-rules.md](../retention-rules.md).

## Hình và sự thật

- **Hình mặc định:** nhân vật 2D nét dày viền trắng đi trong thế giới 3D thật có nắng và bóng; khung dọc. Mở từ trên cao như nhìn bản
  đồ rồi bay xuống mặt nhân vật. Brief ghi `"genre": "story"`, `"look": "world25"`.
- **Nhân vật chính giữ nguyên qua các tập** (áo cam, balo xanh, điện thoại): đổi thời đại thì đổi bối cảnh và dân ở đó.
- **Nhân vật hư cấu, thế giới phải thật:** luôn qua A0. Nơi, năm, nhà cửa, trang phục, tiếng nói, y học thời đó có nguồn trong
  `.facts.md`; mô tả ghi rõ đây là giả thuyết. Bối cảnh `village` là làng Trung cổ chung chung, chưa tra nguồn: phim đặt năm và nơi
  thì tra rồi chỉnh trước khi dựng.
- **Không hứa chuyện sức khoẻ:** cách chữa trong phim phải có nguồn y tế và "not medical advice" trong mô tả.
- **Duyệt hình:** chạy `--stills` xem khung trước khi dựng đủ. Máy báo nhân vật bị cắt mép; nửa dưới khung không để trống.
