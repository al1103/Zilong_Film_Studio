# Người vẽ mực 2D trên nền 3D thật (`tools/ink3d/`)

Chủ repo 25/12, sau phim "Giữ lửa" 60 giây: "Thêm kiểu này vào repo". Nhân vật phẳng, nét mực dày mỏng, **vẽ lại từng khung** như
hoạt hình vẽ tay; nền là cảnh 3D có ánh sáng nướng sẵn, sân ướt phản chiếu, trăng to sau lưng. Cú đòn có vệt vung, sao nổ, và hai
khung chớp mực đen rồi đỏ ở đòn quyết định.

Có hai cách làm phim, chung một lệnh dựng:

| Cách | Khi nào | Bắt đầu từ |
|---|---|---|
| **File cảnh JSON**, cùng khuôn với [anime3d](anime3d.md) | trận 2 đến 20 giây bằng động tác có sẵn; DeepSeek viết được | `examples/ink3d/canh-tre-luc-rang-dong.json` |
| **Thư mục viết tay** (`film.py`) | động tác riêng, vật riêng (chụp sắt trên xích, chổi cháy), phim cả phút | `examples/ink3d/giu-lua/` |

**Mới là công cụ dựng cảnh, chưa phải khuôn giao:** ra mp4 có tiếng động, chưa có lời, `.srt`, kit, thumbnail và chưa nối
`brief-gate`, `giao-check`. Muốn đăng thì cảnh này là một đoạn trong phim đi đủ [quy-trinh.md](quy-trinh.md).

## Cài một lần

`ffmpeg` trong PATH, Python 3 và bảy thư viện:

```bash
python3 -m pip install numpy numba scipy scikit-image opencv-python-headless skia-python moderngl
```

Thêm Blender để nướng sáng, mỗi bối cảnh một lần: đã cài Blender thì đặt biến `BLENDER_BIN` tới file chạy của nó; không thì
`python3 -m pip install bpy` (thường chỉ có cho đúng một bản Python). Kết quả nướng nằm ở `out/cache/ink3d/`, không vào git; máy khác
không có Blender thì chép thư mục đó sang là dựng được.

Nền vẽ bằng OpenGL 4.1, không cần card đồ hoạ. Linux không màn hình cần `libegl1` và `libgl1-mesa-dri`.

## Chạy

```bash
python3 tools/ink3d/run.py examples/ink3d/canh-tre-luc-rang-dong.json --check   # chỉ kiểm file cảnh
python3 tools/ink3d/run.py examples/ink3d/canh-tre-luc-rang-dong.json --beats   # một khung mỗi cảnh, mỗi cú đòn: sheet.jpg
python3 tools/ink3d/run.py examples/ink3d/canh-tre-luc-rang-dong.json --draft   # cả phim cỡ nhỏ, kèm strip*.jpg để soi chuyển động
python3 tools/ink3d/run.py examples/ink3d/canh-tre-luc-rang-dong.json           # 1080p, xong tự chạy render-check
python3 tools/ink3d/run.py examples/ink3d/giu-lua                               # phim viết tay; --music thêm trống và đàn
python3 tools/ink3d/run.py --place bamboo-grove --light dusk                    # xem một bối cảnh trống từ bốn góc
```

Ra `out/work/ink3d/<tên>/`. Mức mặc định ở `opuscraft.config.json` → `ink3d`. Sửa một đoạn thì `--frames 120-160` chỉ vẽ các khung đó.
Luôn đi theo thứ tự `--check`, `--beats`, `--draft`, rồi mới dựng đủ. Bản nháp vẽ nền răng cưa và nướng thưa: đừng chấm nét ở đó.

Đo trên máy cloud 4 nhân CPU, không card đồ hoạ, 1920x1080: cảnh mẫu 16 giây (389 khung) vẽ hết 3 phút 14 giây, chưa tính nén; "Giữ lửa"
60 giây vẽ hết 15 phút bằng bản code trước khi gom vào repo. Nướng sáng ở mức đủ, chỉ lần đầu: `bamboo-grove`
khoảng 4 phút; `temple` của "Giữ lửa" lâu hơn nhiều vì tám đèn nướng riêng để tắt được từng cái. Bản nháp cảnh mẫu chưa tới 2 phút.

## Để DeepSeek viết cảnh

```bash
node tools/write-anime3d.mjs --style ink3d "Hai kiếm khách chặn đường cô gái nón lá, cô hạ từng người" --seconds 16
node tools/write-anime3d.mjs --style ink3d "<tả cảnh>" --look        # thêm bước đọc ảnh nháp, sửa tối đa 2 vòng
node tools/write-anime3d.mjs --style ink3d --review <cảnh.json>      # chỉ xem khung của file cảnh có sẵn
```

Cùng đường đi với anime3d: model chỉ chọn trong danh sách, `check.py` dàn thử rồi trả lỗi kèm con số, sai quá 3 lần thì dừng. Model
không vẽ hình nên hình không xấu đi theo model; cái phụ thuộc model là truyện và góc máy. **Chưa chạy với key DeepSeek thật**, mới thử
bằng câu trả lời giả trong `test/ink3d.test.mjs`.

## File cảnh JSON

Trường, động tác, kết quả đòn, máy quay: đọc bảng ở [anime3d.md](anime3d.md#file-cảnh). Riêng của ink3d (`tools/ink3d/catalog.json`):

- **Nơi (`set`):** `lamp-court` (sân đền ngập nước, đèn giấy, bệ lửa ở cuối sân), `bamboo-grove` (bãi đất giữa rừng tre).
- **Trời (`light`):** `night`, `dusk`, `dawn`.
- **Người (`cast`):** `sweeper` (áo vàng, chổi), `wanderer` (nón lá, gậy tre), `swordsman` (áo chàm, kiếm), `red-guard` (áo đỏ, kiếm),
  `snuffer` (khổng lồ áo tơi, mặt nạ sáp; `shatter` thì áo rách tung).

Hai điều học được khi dựng cảnh mẫu: đòn đánh cần `profile` hoặc `low` nhìn ngang (`side` là `left`, `right`); nhìn dọc theo đường đánh thì
hai người chồng lên nhau. Và giữ một người luôn ở cùng phía màn hình qua các cảnh liền nhau.

## Phim viết tay

Chép `examples/ink3d/giu-lua/` rồi sửa. `film.py` cần `SHOTS` (danh sách `Shot`), có thể có `FORMAT` (`16:9` mặc định, `9:16`); `sound.py` có
`mix(mixer, music)` thì phim có tiếng. Thứ tự: `places.use(nơi, trời)`, `cast(tên, ...)`, rồi mới tạo `Track`.

```python
from dien_vien import *          # use + cast

b = [(0, dict(B0, p=(0, -2)), 'lin'), (12, dict(z=0.6, tw=-60, d=(160, 40)), 'io'), (16, dict(tw=50, d=(-20, 10)), 'whip')]
SHOTS = [Shot(40, [(0, (3, -5, 0.6), (0, -1, 1.2), 42, 0)], dict(bac=Track('bac', b)), time=[(0, 0), (16, 16), (24, 17), (40, 33)])]
```

- **Toạ độ mét:** x phải, y vào trong, z lên. Tư thế ghi đè dần: khoá sau chỉ ghi điều đổi.
- **Tư thế:** `p` chỗ đứng, `h` hướng (độ), `z` cao hông, `lean`, `bend`, `side`, `tw` xoay ngực, `g` tay phải, `d` hướng vũ khí so với
  ngực (ngang, đứng), `two` hai tay cầm, `lh` tay trái, `fl`/`fr` bàn chân, `air` độ cao khi bay, `flip` lộn vòng, `hd` đầu, `ex` nét mặt.
- **Kiểu đi tới khoá:** `lin`, `io`, `in`, `out`, `snap`, `whip` (vung), cộng `arc` để đi vòng.
- **Đòn đánh ra lực:** lấy đà lâu, vung 3 đến 5 khung (`whip`, thêm `ones`), chạm rồi khựng 6 đến 10 khung bằng `time`, `mono` đúng khung
  chạm, `shake`, `star`. Trước khi dựng đủ, in vị trí đầu vũ khí và chỗ trúng ở khung chạm: bản đầu của "Giữ lửa" có đòn kết đi qua trên
  đầu mặt nạ mà nhìn nháp không thấy.
- Các biến ánh sáng của `state`: `lamps` (tám đèn 0..1), `c` lửa giữa sân, `amb`, `moon`, `dyn` [(chỗ, màu)] nguồn sáng động, `rip` gợn nước.
  Mẫu sẵn trong `shots.py`: `run`, `walk`, `lamps`, `splash`, `star`, `puff`, `shards`, `flame`, `rips`.

Phim đã gửi chủ kênh dùng tiếng thật từ [earshot](https://github.com/Leonxlnx/earshot); repo không kèm và không cần nó, `sound.py` mẫu tổng hợp
bằng code. Muốn dùng earshot thì ghép tiếng riêng theo các số khung ở `sound.py` rồi gắn vào bản dựng `--silent`.

## Thêm người, nơi, vũ khí

| Muốn thêm | Sửa ở | Ghi tên vào `catalog.json` |
|---|---|---|
| người mặc màu khác, đổi tóc, nón, vũ khí | không cần code | `cast`: `kind`, `weapon` (`staff` hoặc `sword`, để tính tầm đòn), `looks`, `look` |
| kiểu tóc, nón, dáng áo | `people.py` (`HAIR_AT`, `head_person`, `leaf_hat`, `draw_person`) | `look` của người dùng nó |
| vũ khí | một hàm vẽ và một dòng `WEAPONS` trong `weapons.py` | `look.weapon` |
| nơi | hàm dựng bằng `Kit` và một dòng `PLACES` trong `places.py`; mặt sân mới ở `floors.py` | `sets` |
| màu trời | `SKIES` trong `places.py` | `lights` |
| động tác | `tools/anime3d/moves.py` (chung cho hai kiểu) | `tools/anime3d/catalog.json` |

`look.colors` nhận `robe`, `trim`, `trousers`, `sash`, `wrap`, `hair`, `skin` (đỏ, lục, lam 0..255). Xem ngay bằng `--beats`.

`bones.py` khớp xương và khoá, `pen.py` nét mực, `people.py` thân người, `spray.py` hiệu ứng, `compose.py` ghép một khung, `shots.py` phim viết
tay, `fight.py` phim JSON, `glview.py` và `shaders.py` nền 3D, `bake.py` nướng sáng.

## Chưa làm được

- Hai dáng người: người thường và khổng lồ. Mọi người thường chung khuôn mặt, khác nhau ở tóc, nón, màu áo, vũ khí.
- **Đã dựng đủ nét mới có hai phim:** "Giữ lửa" (đền) và cảnh mẫu 16 giây (rừng tre, ba người). `lamp-court`, `snuffer`, `sweeper` trong file
  JSON, `dusk` mới xem ở khung nháp: dùng lần đầu thì soi kỹ.
- Hai nơi, đều ngoài trời; không mưa, không đám đông, không thú. Không nói, không nhép miệng, không vật nhau (viết tay thì được một phần).
- Nơi mới hay kiểu dáng mới phải viết code và duyệt bằng mắt; model rẻ không nên tự làm việc này.
- Trăng luôn đứng sau người được quay ở mọi góc máy: chủ ý cho đẹp, không đúng hướng thật.
- Phim JSON chưa có nhạc. Tiếng tổng hợp mới đo mức, chưa ai nghe duyệt. Chưa chấm theo [output-rubric.md](output-rubric.md).
- **Chưa thử trên Windows và macOS.** Đã thử: Linux không màn hình, Python 3.13, bpy 5.3.
