# SHOT PICK — shazam-teardown

Brief: 3d · teardown · vo · 40s · shot ~5s · 9:16

| Vai | Card | Nhóm | Điểm | Vì sao |
|---|---|---|---|---|
| Mở | `basic-3d-scene` | camera | 8.0 | chủ thể 3d, thể loại teardown, năng lượng mid, nhịp vo, vừa độ dài shot |
| Hero | `crane-rise-reveal` | camera | 9.5 | chủ thể 3d, thể loại teardown, năng lượng mid, nhịp vo, vừa độ dài shot |
| Chuyển | `glow-flyline-moves` | effects | 6.0 | thể loại teardown, năng lượng mid, nhịp vo, vừa độ dài shot |
| Kết | `cloner-depth-echo` | camera | 8.0 | chủ thể 3d, thể loại teardown, nhịp vo |

- **Mở — basic-3d-scene**: card đặt ở các tư thế 3D rải rác, camera bay khớp từng cái rồi lùi ra tổng thể
  - Cần block lại cho 9:16: safe area, cỡ chữ, khoảng cách.
  - Dự phòng: `carousel-3d` (8.0).
- **Hero — crane-rise-reveal**: bắt đầu cận một hàng dữ liệu, nâng lên và lùi ra thành cả dashboard
  - Cần block lại cho 9:16: safe area, cỡ chữ, khoảng cách.
  - Dự phòng: `impact-feedback` (6.0).
- **Chuyển — glow-flyline-moves**: orb phát sáng, cung bay nối các điểm, relay orb-to-line đồng bộ
  - Dự phòng: `bottom-push-stack-wipe` (5.0).
- **Kết — cloner-depth-echo**: một card nhân thành vệt sâu theo đường chéo rồi thu về bản gốc
  - Dự phòng: `fracture` (5.5).

Nguồn card: https://vincentwei1021.github.io/video-shotcraft/#library
Đọc card gốc trước khi dựng: `references/shots/<category>/<id>.md`.
