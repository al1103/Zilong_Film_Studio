# Thiết kế: đưa 99 style Lemo-Opuscar vào Opuscraft

**Trạng thái:** Chờ người dùng duyệt.

## Mục tiêu

Để Opuscraft tra cứu được toàn bộ 99 hướng dẫn style Lemo-Opuscar trong repo của mình, và đẩy chúng lên `origin/main` cùng với bản render Shazam mới đang chờ commit.

## Phạm vi

- Chép nguyên văn `STYLE.md` của 99 style thật từ upstream, loại trừ `styles/_template/`.
- Đặt chúng dưới `shotcraft/lemo-opuscar/styles/<slug>/STYLE.md`.
- Thêm mục lục có link tới upstream, tên chủ thể quyền, giấy phép CC BY-NC 4.0, ghi rõ nội dung được giữ nguyên, và commit upstream đã lấy (`439b98af08b04400f8fd8a8dd19cd773c0c96532`). Phạm vi này có giấy phép riêng; MIT ở gốc repo không bao phủ các tệp đó.
- Không chép DEMO.md, mã demo, hình, âm thanh, video hay thư viện phụ thuộc; không đưa các style vào thuật toán picker ở bước này.
- Giữ thay đổi hiện có ở `src/Teardown.jsx` và `out/shazam-lemo-opuscar.mp4`; không sửa lịch sử Git. Sau kiểm tra, tạo commit và push nhánh `main`.

## Các cách đã cân nhắc

1. **Chỉ nhập 99 STYLE.md — chọn:** nhẹ, đúng phần hướng dẫn để tra cứu/dùng cho phim, phạm vi giấy phép rõ và không kéo theo tài nguyên bên thứ ba.
2. **Chép toàn bộ `styles/`:** khoảng 3.000 tệp và 100 MB, gồm code và tài nguyên có điều khoản khác nhau; dư so với mục tiêu hiện tại.
3. **Submodule:** không sao chép style vào repo Opuscraft nên không đáp ứng yêu cầu đưa nội dung lên GitHub này.

## Giấy phép và giới hạn

Upstream cấp CC BY-NC 4.0 cho tài liệu. Bản sao công khai phải giữ attribution và giấy phép riêng, không được hiểu là MIT. Điều khoản bổ sung cho phép đọc, làm theo, sao chép và điều chỉnh tài liệu để làm phim (kể cả phim thương mại/cho khách hàng) và đưa tài liệu vào project files giao cùng phim. Chia sẻ/bán tài liệu hoặc bản điều chỉnh trong sản phẩm/dịch vụ nhằm lợi thế thương mại cần giấy phép thương mại từ chủ thể quyền. Repo này chỉ nhận nội dung để chia sẻ phi thương mại.

## Kiểm chứng dự kiến

- Đối chiếu 99 thư mục với `styles/README.md`, xác nhận có đúng một `STYLE.md` mỗi style và không có `_template`.
- Xác nhận attribution, ranh giới giấy phép, và commit nguồn được ghi trong mục lục.
- `git diff --check`, kiểm tra không có DEMO/assets bị thêm, sau đó xác nhận hash commit trên `origin/main` trùng commit vừa push.
