# Luật: Chính sách YouTube

A9, A10 và người chấm đọc; mọi video phải qua. Lời chủ repo giữ nguyên văn.

Chi tiết và checklist: [docs/youtube-policy.md](../youtube-policy.md). `node tools/policy-check.mjs <video.mp4>`
chấm kit (make-habit.sh, make-comic.sh tự chạy, ghi `<tên>.policy.md`, dừng khi FAIL). Những điều phải giữ:

- **Không sản xuất hàng loạt:** mỗi video một ý, góc kể, cảnh mở, twist riêng; nhạc khác nhau giữa các video.
- **Cổng "làm bằng khuôn" (chủ repo 23/12: "cải thiện để khong bị dính"):** `brief-gate.mjs` chạy `tools/sameness.mjs` (câu
  trùng video cũ) và đòi "Sources:" trong mô tả; `variety-check.mjs` so thứ tự cảnh. Trượt thì viết lại, không đổi vài chữ
  cho qua, không thêm vào danh sách brief cũ.
- **Nhịp dựng (chủ repo 23/12: "Giảm còn 1 video"):** routine hằng ngày dựng đúng 1 video, ngày lịch sử, ngày 100 ngày
  xen kẽ (xem ngày trước trong `daily/topics-used.md`).
- **Công bố AI:** kit ghi câu trả lời cho mục AI use (hoạt hình vẽ bằng code: No). Có ảnh/video AI trông thật về
  người, nơi, sự kiện thật thì đặt `publish.realistic: true` để kit ghi Yes.
- **Sức khoẻ:** mọi số có trong `.facts.md` (kể cả số tự tính), không hứa chữa/bảo đảm, không xưng bác sĩ,
  mô tả có "not medical advice", cận cảnh cơ thể không máu me.
- **Lịch sử:** năm và nơi nằm trên màn hình; không cảnh máu, xác, tra tấn; thumbnail không chữ bạo lực.
- **Tiêu đề/thumbnail đúng với phim**, không clickbait; nhạc và tiếng động tự làm bằng code, không nhạc thương mại.
- Không đăng bản giọng máy. Khi tải lên, chủ repo chọn AI use theo kit; Made for kids: No, trừ `town`, `counter`, Blink (chủ kênh tự chọn, COPPA).
