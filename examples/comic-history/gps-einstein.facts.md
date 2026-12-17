# GPS cần Einstein — bảng nguồn

Mỗi con số trong lời dẫn và trên thẻ, kèm nguồn đã đọc (12/2026).

| Trên video | Sự thật | Nguồn |
|---|---|---|
| Điện thoại biết bạn ở đâu "khoảng 5 m" | Điện thoại có GPS thường chính xác trong bán kính 4,9 m khi trời thoáng | gps.gov, GPS Accuracy (https://www.gps.gov/node/70) |
| "Khoảng 30 vệ tinh" | 31 vệ tinh đang hoạt động (tháng 7/2023); chòm 24 vị trí bảo đảm luôn thấy ít nhất 4 vệ tinh | gps.gov, Space Segment (https://www.gps.gov/node/198) |
| "20.000 km", thẻ "20,200 km" | Quỹ đạo cao khoảng 20.200 km | gps.gov, Space Segment |
| "Cao gấp 50 lần Trạm Vũ trụ" | ISS bay ở độ cao trung bình khoảng 250 dặm (~402 km); 20.200 / 402 ≈ 50 | NASA, What is the ISS (https://www.nasa.gov/spot-the-station/what-is-the-international-space-station/) |
| "30 cm mỗi phần tỷ giây" | Tốc độ ánh sáng 299.792.458 m/s → 29,98 cm mỗi nano giây; khoảng cách = tốc độ ánh sáng × độ trễ | Định nghĩa mét (SI); Penn State, Satellite Ranging (https://courses.ems.psu.edu/natureofgeoinfo/web/node/1796) |
| "Ba quả cầu cắt nhau ở một điểm, vệ tinh thứ tư sửa đồng hồ rẻ tiền của điện thoại" | Còn bốn ẩn số: ba tọa độ và sai số đồng hồ máy thu, nên luôn cần tối thiểu 4 vệ tinh; máy thu có đồng hồ rẻ hơn | Penn State GEOG 862, The Navigation Solution (https://courses.ems.psu.edu/geog862/node/1724); Penn State, Satellite Ranging |
| "Trọng lực yếu hơn làm nó chạy nhanh, tốc độ làm nó chậm lại", thẻ "Gravity +45 · speed −7" | Thuyết tương đối hẹp: chậm hơn khoảng 7 µs/ngày; tương đối rộng: nhanh hơn 45 µs/ngày | R. Pogge, Ohio State, Real-World Relativity: The GPS Navigation System (https://www.astronomy.ohio-state.edu/pogge.1/Ast162/Unit5/gps) |
| "38 phần triệu giây mỗi ngày" | Tổng cộng nhanh hơn khoảng 38 µs/ngày | Pogge |
| "Ánh sáng đi 11 km trong thời gian đó" | 38 × 10⁻⁶ s × 299.792 km/s ≈ 11,4 km | Tính từ hai dòng trên |
| "Không sửa thì vị trí trôi khoảng 10 km mỗi ngày" | "errors in global positions would continue to accumulate at a rate of about 10 kilometers each day" | Pogge |
| "Đồng hồ được chỉnh chậm trước khi phóng" | Đồng hồ trên vệ tinh được chế tạo để chạy ở tần số thấp hơn đồng hồ mặt đất, để khi lên quỹ đạo thì khớp | Pogge |

## Đã sửa khi kiểm

- Viết "khoảng 30 vệ tinh" thay vì một con số cố định, vì số vệ tinh hoạt động thay đổi theo năm.
- "Không sửa thì trôi 10 km mỗi ngày" ghi theo đúng câu của Pogge (vị trí trôi), không nói "điện thoại sẽ sai 10 km" vì máy thu bù được một phần sai số chung.
- Thẻ số ghi "20,200 km" đúng nguồn; lời đọc nói tròn "twenty thousand kilometres up".
