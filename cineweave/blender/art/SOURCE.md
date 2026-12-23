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

Cách giữ nhân vật nhất quán:
1. `jobs_s1-1_1-reference.json`: sinh 4 phương án **tấm chuẩn** cho mỗi nhân vật, chọn 1, tách nền, đặt lên nền kem → `ref/<nhân vật>_card.png`.
2. `jobs_s1-1_2-poses.json`: sinh các dáng khác với tấm chuẩn làm ảnh tham chiếu (IP-Adapter Plus, mức bám 0.4), chọn 1 trong 2 seed, tách nền → `ch/`.

| File | Lấy từ | Lệch so với `elements.md` hoặc so với dáng yêu cầu |
|---|---|---|
| `ref/ermyn-1_card.png` | reference, seed 2 | đi ủng thay vì chân trần; váy không vén tới gối; không cầm Chén |
| `ch/ermyn-1_walk.png` | poses, `ermyn-1_walk` seed 1 | khuôn mặt hơi khác tấm chuẩn; không cầm Chén |
| `ch/ermyn-1_beckon.png` | poses, `ermyn-1_beckon` seed 1 | tay đưa ngang chứ không giơ cao vẫy |
| `ch/ermyn-1_tend.png` | poses, `ermyn-1_kneel` seed 4 | model không vẽ được dáng quỳ: đây là dáng đứng cúi đầu, cắt ngang đùi |
| `ref/gerwin-1_card.png` | reference, seed 1 | tay cầm kiếm tuốt trần; không có sẹo ở lông mày |
| `ch/gerwin-1_stand.png`, `ch/gerwin-1_look.png` | poses, seed 1 | vẫn cầm kiếm dù prompt yêu cầu tay không |
| `ref/dale-wife_card.png` | reference, seed 1 | đứa bé nhỏ tuổi hơn mô tả |
| `ch/dale-wife_carry.png` | poses, seed 1 | nhìn chính diện thay vì nghiêng sang phải |
| `ch/dale-wife_kneel.png` | poses, seed 4 | đạt |
| `ch/fell-1_sit.png` | lần sinh đầu, seed 21, không tham chiếu | tai trái không rách |
| `ch/elder-well.png` | props, seed 5 | góc nhìn từ trên xuống, phải ép dẹt khi ghép |
