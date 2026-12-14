# SHOT PICKER

Chọn card/style video-shotcraft cho từng video, tự động, dựa trên brief và kịch bản.

## Hai tầng

| Tầng | Nguồn | Dùng khi |
|---|---|---|
| **Card** (34 card tuyển) | `shotcraft/catalog.json` | cần chốt nhanh 4 vai Mở / Hero / Chuyển / Kết cho một video ngắn |
| **Style** (đủ 150) | `shotcraft/library.json` | cần quét cả thư viện và chấm theo từng beat của kịch bản |

## Tầng 1 — card, 4 vai

```bash
npm run shot:pick -- --name <slug> --subject data --archetype explainer \
  --rhythm vo --duration 45 --shot 4.5 --energy mid
```

Kết quả: `shotcraft/picks/<slug>.md`. Điểm < 3 thì không chọn card nào.

## Tầng 2 — toàn bộ 150 style

`shotcraft/source-library.json` là bản chụp `gallery/api/library.json` của video-shotcraft (124 card / 150 style, revision `bdd94be16d60fa8f`). `shotcraft/library.json` là bản chuẩn hoá để chấm điểm.

```bash
npm run shot:build          # source-library.json -> library.json
npm run shot:style -- --script shotcraft/scripts/shazam.json --top 3
```

Kịch bản là một file JSON:

```json
{
  "name": "shazam",
  "brief": { "subject": "data", "archetype": "explainer", "rhythm": "vo", "shot": 4.5, "energy": "mid" },
  "beats": [
    { "id": "03-pho", "title": "Vẽ phổ tần số",
      "focus": ["phổ", "tần số", "sóng"],
      "categories": ["data", "interaction"],
      "energy": "mid" }
  ]
}
```

- `focus`: khái niệm tiếng Việt, được ánh xạ sang từ khoá trong card (phổ → 波形/声纹…).
- `categories`: nhóm card được phép thắng beat đó (data, interaction, typography, opening…).

Cách chấm: chủ thể 2,5 · thể loại 1,5 · đúng nhóm 3 · năng lượng 1 · nhịp 0,5 · độ dài 0,5 · phạt 9:16 −1 · mỗi từ khoá khớp cộng theo **IDF** (từ hiếm như 声纹 nặng hơn từ chung như 数据), tối đa 3 từ khoá mỗi beat. Từ khoá khớp trong mô tả riêng của style tính đủ điểm; khớp chỉ nhờ văn bản chung của card tính nửa điểm (tránh 3 style cùng card ra điểm y hệt).

Mỗi beat lấy top N, ghi ra `shotcraft/picks/<name>-styles.md`.

## So sánh hai thư viện cho cùng kịch bản

```bash
npm run shot:dual -- --script shotcraft/scripts/shazam.json --top 3
```

Lệnh chạy picker hiện có của Craft trên đủ 150 style và scorer Lemo trên đủ 99 `STYLE.md`, sau đó ghi hai báo cáo riêng:

- `shotcraft/picks/<name>-craft-styles.md`
- `shotcraft/picks/<name>-lemo-styles.md`

Có thể dùng `--format 16:9`, `--craft-out <path>` hoặc `--lemo-out <path>`. Nếu focus của beat không có trong từ điển Việt–Anh, thêm `"lemoFocus": ["frequency spectrum"]` vào beat. Thang điểm Lemo là heuristic riêng; không so trực tiếp với điểm Craft. Nó đọc phần tiêu đề, essence, suitability/native moves và ngữ pháp camera trong hướng dẫn, không thay thế việc đọc style trước khi dựng. Lệnh này **chỉ chấm và ghi kế hoạch, không render video**; mỗi style thắng cần có scene code riêng trước khi render được hai bản phim.

## Luật dựng

- Style là đơn vị **một shot** (3–8s), không phải cả phim. Một phim 40–45s cần 6–8 beat, mỗi beat một style.
- Lặp lại một style cho các beat cùng bản chất (ví dụ mọi beat về âm thanh dùng `voice-waveform-live`) là hợp lệ — đó là motif, không phải trùng lặp.
- Đọc card gốc trước khi dựng: `references/shots/<category>/<id>.md`; tham số px trong card là điểm khởi đầu, phải block lại cho 9:16.
- Đổi style giữa đường thì ghi lý do vào file pick của video.

## Đã chốt

- `shazam` (card): `dataviz-landscape-open` · `chart-live-moves` · `line-carry-transition` · `gradient-word-sweep`
- `shazam-teardown` (card): `basic-3d-scene` · `crane-rise-reveal` · `glow-flyline-moves` · `cloner-depth-echo`
- `opuscraft` (card): `fracture` · `impact-feedback` · `gradient-transition` · `cloner-depth-echo`
- `shazam` (150 style, theo beat): `voice-waveform-live` ×4, `oscilloscope-stream`, `countdown-arc-scatter`, `row-embed`, `glitch-cycle` — xem `shotcraft/picks/shazam-styles.md`
- `shazam` (toàn phim): `voice-waveform-live` 11,5 — xem `shotcraft/picks/shazam-film-styles.md`

## Giới hạn đã biết

- Chấm theo từ khoá + IDF, không hiểu ngữ nghĩa. Top 1 luôn phải đọc card gốc xác nhận; 3 dòng đầu của một beat có thể là 3 biến thể của cùng một card.
- 19 card nhiều style dùng chung feature gốc (chủ thể/thể loại/năng lượng), nên chênh lệch giữa các biến thể chỉ đến từ mô tả riêng — đúng ý đồ nhưng dễ ra top-N trùng card.
- 8 style không có thời lượng trong nguồn ("n/a") nên không bao giờ được điểm độ dài; 5 style không gắn được chủ thể.
- `focus` là từ tiếng Việt ánh xạ sang từ khoá tiếng Trung; thêm khái niệm mới thì sửa bảng `FOCUS` trong `tools/pick-style.mjs`.
