# Truyện của phim vẽ (định dạng tools/stage-brief.mjs)

Viết lại ngày 24/12. Mỗi phim một `.story.json` (lời kể, ai, ở đâu, chuyện gì) và một `.facts.md`. **Chưa dựng video nào từ các bản này.** Muốn dựng:

```bash
node tools/stage-brief.mjs examples/drawn-stories/<tên>.story.json out/briefs/<tên>.json
cp examples/drawn-stories/<tên>.facts.md out/briefs/<tên>.facts.md
REVIEW=0 bash make-comic.sh out/briefs/<tên>.json
```

Ba phim thử ngày 24/12 (ngỗng, thầy tu, cháy London) trước đây không lưu nguồn trong repo; từ nay phim nào giao cũng lưu.
