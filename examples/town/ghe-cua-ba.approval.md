# Duyệt: Ghế của bà, "Ở thị trấn này" (bản xem trước), vòng 2/3
Kết luận: DUYỆT
preview-sha256: f993a5c6d297bfd7c46784ffcbb4d27b2636dc56f7a5c723128a9464d798e0be

Người duyệt: `video-approver`, 18/12. Bản xem trước lần 5, ảnh `preview/` có giờ 19:21. Vòng 1 (mã băm 68f6ed82…) TỪ CHỐI.
Mã băm ở trên do tôi chạy `node tools/approval-check.mjs --hash …/preview` ngay trước khi ghi. Đạo diễn báo mã băm a52ed32e…1b26, khác mã băm này; có thể các khung đã được dựng lại sau lúc đạo diễn tính. Lần duyệt này chỉ có giá trị cho các khung có mã f993a5c6…e0be.
Lưu ý: cùng một phiên đóng cả hai vai `video-reviewer` và `video-approver` theo yêu cầu của đạo diễn. Hai vai không tách người, nên tôi tự kiểm lại từng cổng trên ảnh đủ cỡ, không dựa vào điểm của bảng chấm.

| Cổng | Qua? | Bằng chứng tôi tự thấy |
|---|---|---|
| 1. Có bảng chấm của video-reviewer cho đúng bản này | Qua | `preview-review.md` (lần 5) chấm đúng 47 ảnh `preview/` giờ 19:21, kết luận ĐĂNG, 0 lỗi chặn. |
| 2. Mười mục đều ≥ 8 | Qua | Điểm 9, 9, 8, 8, 8, không chấm được, 9, 8, 9, 8. Mục 6 (âm thanh) không chấm được vì bản xem trước không có tiếng: đúng lý do, để dành cho bản cuối. Mục 4 và 5 lên 8: shot 40 thấy rõ ghế xanh trong chỗ trống (6.889 điểm ảnh xanh lá), shot 41 lộ mép ghế xanh dưới đầu gối Bi (6.073, vòng 1 là 0), shot 43 lộ dải ghế xanh dưới Bi (3.482), shot 45 Na quay mặt cười, không che bác Lâm, shot 36 thấy chỗ trống và cột loa đã dời, shot 34–36 nhạt màu ngả nâu rõ (độ bão hoà 18–33, so với 82 ở shot 47). |
| 3. Không còn lỗi chặn | Qua | Không lưới vỡ, không khung trống, không số thiếu nguồn. Hook "CẤM NGỒI" không lộ đáp án. Shot 33 (bác Lâm khóc) cận mặt, phụ đề đặt ở 24% chiều cao nên không đè mặt. Không chữ hay logo Roblox trong 47 khung. An toàn trẻ em: `episode.mjs` ✓. |
| 4. Chất lượng hình trên khung đủ cỡ | Qua | Chạy lại `frame-quality.py`: 15/47 khung bị cờ, đều cố ý (biển, lịch, trời, áo trắng cháy sáng; shot 33 tương phản thấp ban đêm), không khung trống. Khung 0 sáng 142,8/255. Cỡ 540×960 đúng `blocky.town.res`; `compose.py` phóng lên 1080×1920. Đã mở đủ cỡ cả 47 khung và cắt phóng 16, 20, 36, 41, 43: không mặt cắt cháy trắng, không chữ đè mặt, chữ không cùng màu nền. Khối xám ở shot 16 và khối vàng ở shot 27 đã hết. |
| 5. Không lặp | Qua | Tập town đầu tiên. `variety-check` không áp dụng ("not a 100-day 3D brief"). `series-check` cần ≥ 2 brief, mới có 1. Luật "không ngồi" không có trong `avoid` của bible; không dùng nhận diện của kênh khác. |
| 6. Nguồn | Qua | Truyện hư cấu. 14.610 = 40 × 365,25 ✓; 99 + 1 = 100 ✓. Dòng `different` khớp brief. |
| 7. Luật máy của repo | Qua (theo cổng của khuôn town) | `episode.mjs` ✓ (ba câu hỏi luật, 7 nhịp, manh mối, an toàn trẻ em, nhịp shot). `checkLook`, `checkOpening`, `checkVisual` trả `[]`. `checkBriefRetention` và `checkArc` không đọc được `beat` của khuôn town, như vòng 1. Bản cuối phải thêm `qa-video.mjs` và `policy-check.mjs`. |

## Việc nên làm khi dựng bản đầy đủ (không chặn)

1. Shot 7, 19, 24: sửa `see` cho khớp hình (không thấy đan len; không thấy tay chỉ và Bi; không thấy tiệm tạp hoá), hoặc dựng lại cho khớp.
2. Shot 16: tư thế `run` cầm loa ngang ngực, không chúc đất.
3. Shot 41: kéo dài ≥ 1,6 s cho khoảnh khắc chính.
4. Shot 43: trên mp4, kiểm rằng xích rơi khỏi mép ghế trong 1,76 s. Nếu không thấy rơi thì phải sửa trước khi đăng.
5. Moiré tay áo (shot 24, 40), cụm tay bị cắt ở mép trái shot 46, ghế xanh cầm tay ở shot 32 to hơn ghế ở shot 34 và 39: sửa nếu còn thấy ở 1080p.
6. Bản cuối: dựng lại `.srt`, kit, 3 thumbnail; chạy `qa-video.mjs` (−14 LUFS ±1, phụ đề ngoài 20% dưới cùng) và `policy-check.mjs`; chạy lại `video-reviewer` và `video-approver` trên mp4.

Chủ repo vẫn làm: tải lên YouTube, chọn AI use và Made for kids.

## Chỗ không đồng ý với video-reviewer

Không có chỗ bất đồng về điểm. Một điểm nói thêm: mục 5 được 8 ở mức vừa đủ. Shot 41 và 43 chỉ lộ mép ghế xanh. Người xem vẫn theo được mạch truyện vì shot 40 cho thấy ghế xanh rõ ngay trước đó, và phụ đề nói Bi đặt ghế rồi ngồi. Nếu mp4 cho thấy xích không rơi ở shot 43, mục 5 phải chấm lại.
