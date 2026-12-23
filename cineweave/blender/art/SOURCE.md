# Nguồn tranh

## Phông nền có sẵn (`bg/`)

Lấy từ Open Access của Cleveland Museum of Art (giấy phép CC0), thu nhỏ còn 2600 px bề ngang.

| File | Tác phẩm | Trang gốc |
|---|---|---|
| `farmhouse-behind-trees_nathe-1790.jpg` | Christoph Nathe, *Farmhouse behind Trees*, khoảng 1790 | https://www.clevelandart.org/art/169196 |
| `peasants-cottage_bloemaert-1600.jpg` | Abraham Bloemaert, *Peasant's Cottage*, khoảng 1600 (chưa dùng) | https://www.clevelandart.org/art/119938 |
| `italian-landscape_cozens-1790.jpg` | John Robert Cozens, *Italian Landscape*, khoảng 1790-92 (chưa dùng) | https://www.clevelandart.org/art/159769 |

## Tranh sinh một lần (`ref/`, `ch/`)

Sinh bằng Stable Diffusion XL base 1.0 với LoRA SDXL-Lightning 8 bước, chạy tại chỗ trên CPU (`tools/gen_art.py`),
rồi tách nền bằng rembg (`tools/cutout.py`). Prompt và seed nằm trong `tools/jobs_s1-1_*.json`.

Cách giữ nhân vật nhất quán và đúng dáng:
1. `jobs_s1-1_1-reference.json`: sinh 4 phương án **tấm chuẩn** cho mỗi nhân vật, chọn 1, tách nền, đặt lên nền kem → `ref/<nhân vật>_card.png`.
2. `pose_guides.py`: dựng dáng trên bộ khung 3D rồi xuất **hình khung xương** → `pose/<tên dáng>.png`.
3. `jobs_s1-1_2-poses.json`: sinh từng dáng với tấm chuẩn làm ảnh tham chiếu (IP-Adapter Plus, mức 0.4) và khung xương ép dáng
   (ControlNet OpenPose, mức 0.9); chọn 1 trong 2 seed, tách nền → `ch/`. Cần khoảng 13 GB RAM, 70 giây mỗi tấm trên CPU.

| File | Lấy từ | Lệch so với `elements.md` hoặc so với tấm chuẩn |
|---|---|---|
| `ref/ermyn-1_card.png` | reference, seed 2 | đi ủng thay vì chân trần; váy không vén tới gối; không cầm Chén |
| `ch/ermyn-1_walk.png` | khung `walk_front_cup`, seed 4 | váy nhạt màu hơn tấm chuẩn, mặt khác; vật cầm tay không rõ là chén; tay kia cầm thêm một que gỗ |
| `ch/ermyn-1_beckon.png` | khung `beckon_front`, seed 4 | cùng người với `walk`; ảnh gốc cụt bàn chân |
| `ch/ermyn-1_kneel.png` | khung `kneel_reach_left`, seed 1 | tóc búi thay vì bím; còn sót một mảng nền cạnh cánh tay |
| `ref/gerwin-1_card.png` | reference, seed 1 | tay cầm kiếm tuốt trần; không có sẹo ở lông mày |
| `ch/gerwin-1_stand.png`, `ch/gerwin-1_look.png` | khung `stand_3q_left_*`, seed 1 | áo choàng ngả màu kem thay vì xám; vẫn cầm kiếm; trẻ hơn tấm chuẩn |
| `ref/dale-wife_card.png` | reference, seed 1 | đứa bé nhỏ tuổi hơn mô tả |
| `ch/dale-wife_carry.png` | khung `carry_walk_right`, seed 4 | đứa bé quấn tã như trẻ sơ sinh |
| `ch/dale-wife_kneel.png` | chỉ tham chiếu (không khung), seed 4 | đạt |
| `ch/fell-1_sit.png` | lần sinh đầu, seed 21, không tham chiếu | tai trái không rách |
| `ch/elder-well.png` | props, seed 5 | góc nhìn từ trên xuống, phải ép dẹt khi ghép |

## Cử động

- `ch/<hình>.rig.json`: toạ độ khớp của hình cắt rời. Với hình vẽ theo khung xương thì chép từ `pose/<dáng>.json`
  (`tools/rig_cutouts.py`); `dale-wife_kneel` và `fell-1_sit` không có khung nên toạ độ cổ, đầu, hông đặt bằng tay (`"hand": true`).
- `ch/ermyn-1_beckon__open.png`, `__half.png`, `__blink.png`, `ch/ermyn-1_walk__blink.png`: cùng hình gốc, chỉ vùng miệng hoặc mắt
  được vẽ lại (SDXL inpaint, `tools/jobs_s1-1_3-faces.json`; chọn 1 trong 3 seed).
- `ermyn-1_kneel` (mặt cúi nghiêng): thử vẽ miệng mở nhưng gần như không đổi, nên shot 4 chỉ có gật đầu, không có cử động miệng.

## Giọng đọc (`../audio/`)

Sinh bằng Kokoro-82M (bản ONNX, giấy phép Apache 2.0) chạy tại chỗ, `tools/tts.py`. Người dẫn chuyện: giọng `bm_george`;
Ermyn: `bf_emma`; Gerwin: `bm_lewis`. Lời lấy nguyên văn từ `dung-phim.csv`.
`ch/ermyn-1_walk__open.png`, `__half.png`: miệng mở cho dáng đang đi (inpaint seed 1 và 2).
