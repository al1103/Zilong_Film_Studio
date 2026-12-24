# Agent tự duyệt (`video-approver`)

Chủ repo 18/12, sau khi có [agent chấm video](video-reviewer.md): "có 1 con agent nữa tự duyệt". Đây là một Claude
Code subagent thứ hai ([.claude/agents/video-approver.md](../.claude/agents/video-approver.md)) thay chủ repo ở các
bước duyệt trước khi dựng bản đầy đủ: duyệt mô tả hình (`see`), duyệt mạch kể (beat list) và duyệt bản xem trước
(`preview/sheet.jpg`, trước đây là `LOOK_APPROVED=1`).

Nó tách riêng với `video-reviewer` để không ai tự chấm bài của mình: reviewer chấm 10 mục và đề xuất sửa; approver
đọc bảng chấm đó như lời khai, tự kiểm lại 8 cổng cứng trên khung hình đủ cỡ, rồi ghi **DUYỆT** hoặc **TỪ CHỐI**.
Mặc định là TỪ CHỐI: chỉ duyệt khi mọi cổng qua và nó tự thấy bằng chứng.

## Tám cổng cứng

1. Có bảng chấm của `video-reviewer` cho đúng bản này.
2. Mười mục đều ≥ 8 (bản xem trước chưa có tiếng thì để Âm thanh cho bản cuối).
3. Không còn lỗi chặn.
4. Chất lượng hình tự kiểm: `tools/frame-quality.py` + mở PNG đủ cỡ khung 0, khung cuối, body3d, split, biểu đồ,
   khung bị cờ (khung trống, lưới vỡ, cháy trắng, chữ đè mặt hay tiêu đề biểu đồ, sai cỡ, khung 0 tối).
5. Không lặp (`variety-check`, `series-check`, tình huống lúc khó và bối cảnh khác video cùng loạt và gần đây).
6. Nguồn: mọi số và câu "how" có trong `.facts.md`; lịch sử qua `flatcast.py --check`.
7. Mạch truyện và chi tiết hình (chủ repo 23/12): `node tools/brief-gate.mjs BRIEF` và `--frames PREVIEW_DIR` đều đạt, và tự kể
   lại được phim trong một câu.
8. Luật máy của repo qua (`tools/retention-rules.mjs`; bản cuối thêm `qa-video.mjs`, `policy-check.mjs`).

## Quy trình

```
bản xem trước ──► video-reviewer (bảng chấm) ──► video-approver ──► approval.md
                        ▲                               │
                        └──── sửa theo danh sách ◄── TỪ CHỐI (tối đa 3 vòng, rồi đạo diễn tự quyết)
DUYỆT ──► chạy lại make-habit.sh: đọc approval.md và dựng bản đầy đủ
```

Trong Claude Code ở thư mục repo:

```
> dùng video-reviewer chấm out/100-days/work/jog-7-min/preview với brief .../jog-7-min-100-days.json
> dùng video-approver duyệt out/100-days/work/jog-7-min (bảng chấm ở out/reviews/...)
```

`make-habit.sh` (cũng như `make-blocky.sh`, `make-blink.sh` với `<out>/approval.md`) coi `$WORK/approval.md` là duyệt khi `node tools/approval-check.mjs "$WORK/approval.md"
"$WORK/preview"` trả 0: có dòng `Kết luận: DUYỆT` và dòng `preview-sha256:` khớp mã băm các `shot-NN.png` +
`sheet.jpg` hiện tại. Dựng lại bản xem trước thì mã băm đổi, phải duyệt lại. `LOOK_APPROVED=1` vẫn dùng được khi
chủ repo tự duyệt.

## Những gì vẫn là của chủ repo

Agent duyệt khâu dựng và không chờ chủ repo (chủ repo 18/12: "tự duyệt chọn phương án tốt nhất trong đống và render
không cần sự can thiệp của tôi"). DUYỆT thì dựng bản đầy đủ ngay. 3 vòng vẫn TỪ CHỐI thì đạo diễn tự chọn cách sửa tốt
nhất và đi tiếp (`studio.afterMaxRounds`), không hạ ngưỡng. Video cần nhân vật mới thì dùng tờ có sẵn hoặc vẽ bằng
code, prompt để sẵn cho chủ repo thay khi muốn. Vẫn chờ chủ repo chỉ: tải lên YouTube (chọn AI use, Made for kids),
việc tốn tiền hay đăng công khai, tài khoản/bảo mật, xoá không lấy lại được.
Có agent duyệt không có nghĩa là làm video hàng loạt: luật "không sản xuất hàng loạt" trong
[youtube-policy.md](youtube-policy.md) vẫn giữ, và cổng 5 chặn video lặp.
