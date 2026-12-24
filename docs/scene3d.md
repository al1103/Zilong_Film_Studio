# Cảnh 3D có bóng đổ thật, nhân vật là tờ rối 2D (`tools/scene3d/`)

Chủ repo 23/12 muốn cảnh chi tiết và truyện cuốn như kênh youtube.com/@TOI-Histoire, xem bản thử rồi chọn đưa cách dựng
vào repo (24/12, "Đưa vào"). Chỉ học cách làm (bối cảnh 3D có nắng và bóng, nhân vật phẳng viền dày đặt vào trong);
không chép kịch bản, nhân vật, hình của họ.

**Đây là công cụ dựng cảnh, chưa phải khuôn giao video:** chưa tự làm kit, thumbnail, `policy-check`, `giao-check`.

## Chạy

```bash
python3 tools/scene3d/run.py examples/scene3d/cai-bong-den-muon --sheet <walker.png> --stills   # xem khung từng cảnh tĩnh
python3 tools/scene3d/run.py examples/scene3d/cai-bong-den-muon --sheet <walker.png> --draft    # bản nháp 960x540
python3 tools/scene3d/run.py examples/scene3d/cai-bong-den-muon --sheet <walker.png>            # 1920x1080
```

- Cần `numpy`, `pillow`, `scipy`, `ffmpeg` và Blender (`BLENDER=...`, `blender` trong `PATH`, hoặc `pip install bpy`).
- `--sheet` là tờ nhân vật của chủ repo (khuôn của `comic-history/sheetwalker.py`, 4 đầu calm/tired/happy/shocked);
  đã cắt rồi thì `--parts <thư mục>`. Tờ nhân vật không nằm trong git.
- Ra `out/work/scene3d/<phim>/`: mp4 (ambience + foley + hard SFX, không lời, không nhạc) và `.srt`; cuối cùng
  `render-check.py` tự chạy. Dựng lại đúng phim này khi thư viện đã có bản cũ thì mục "bản sao" sẽ báo trượt, đúng việc của nó.
- Đo trên máy 4 CPU không GPU: bản nháp của phim mẫu 30 giây mất khoảng 7 phút; bản đầy đủ khoảng 1 giờ (ước từ thời gian
  từng bước ở bản thử, chưa đo trọn một lần sau khi tách thành công cụ).

## Cách nó dựng (vì sao không render cả phim)

1. Mỗi cảnh tĩnh chỉ render **hai tấm nền** từ Blender: có nắng và tắt nắng.
2. Nhân vật dán lên nền bằng 2D; **bóng** tính bằng phép chiếu viền nhân vật theo hướng nắng lên tường và sàn, chỗ có bóng
   lấy từ tấm tắt nắng. Bóng vì thế điều khiển riêng được (trễ, đi trước, tự chạy).
3. Máy quay đẩy/lia bằng phóng to tấm nền.
4. Chỉ những giây **bối cảnh tự chuyển động** (`story.FULL`, ví dụ chậu hoa rơi) mới render từng khung.

## Làm phim mới: một thư mục `examples/scene3d/<tên>/`

| File | Nội dung |
|---|---|
| `story.py` | Python thuần: `DUR`, `TRIM`, `HEIGHT`, `actor(t)`, `shadow(t)`, `CAPTIONS`, `SHOTS`, `FULL`, `SHAKE` |
| `set.py` | `build(k, story)` dựng bối cảnh bằng `tools/scene3d/blocks.py`, trả về `animate(t)` |
| `sound.py` | `mix(a, story)`: đặt tiếng bằng `a.step`, `a.thud`, `a.whoosh`, `a.chirp`, `a.noise`, `a.put` |
| `brief.json` | bắt buộc nếu định đăng: phải qua `tools/brief-gate.mjs` (chạy tự động trước khi dựng) |

- Toạ độ (mét): tường là mặt `y=0`, sàn `z=0`, nhân vật đi ở `y=-0.85`; máy quay ở phía `y` âm.
- `actor(t)`/`shadow(t)` trả về `x, y` (độ cao), `walk, phase, run, crouch, arm, tilt, head, flip` như trong phim mẫu.
- Mỗi cảnh trong `SHOTS`: `t`, `frm`, `to`, `look`, `lens`; thêm `look_to`, `fstop`, `plate_t` (tấm nền chụp bối cảnh ở giây
  nào), `plate_w` (tấm nền to hơn khi đẩy máy sâu). Máy quay ở cảnh tĩnh là phóng tấm nền nên chỉ đẩy và lia nhẹ.

## Truyện

Luật cốt truyện của repo đi trước ([retention-rules.md](retention-rules.md), "Cốt truyện giữ người xem"; viết hai bản rồi
để người đọc mù chọn). Vài thủ pháp thấy ở kiểu phim này, **dùng khi hợp, không phải luật** (bắt buộc một vật gài sớm đã
thử ở kịch bản Short và không đưa vào luật):

- một luật lạ được cho thấy bằng việc làm, rồi luật đó đổi (bóng trễ 3 giây, sau đó đi trước 3 giây);
- chi tiết đã thấy trên hình quay lại đúng lúc nguy (chậu hoa treo);
- phim dài: một tín hiệu lặp giữa hai nhân vật, và một lần bỏ phần đang thắng vì người khác.

## Giới hạn hiện tại

Một bối cảnh, một nhân vật đi bộ, không nhép miệng, chưa có nhiều người trong khung. Chưa chấm theo
[output-rubric.md](output-rubric.md) và chưa ai nghe tiếng của phim mẫu.
