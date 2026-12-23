# Nguồn tranh

## Phông nền có sẵn (`bg/`)

Lấy từ Open Access của Cleveland Museum of Art (giấy phép CC0), thu nhỏ còn 2600 px bề ngang.

| File | Tác phẩm | Trang gốc |
|---|---|---|
| `farmhouse-behind-trees_nathe-1790.jpg` | Christoph Nathe, *Farmhouse behind Trees*, khoảng 1790 | https://www.clevelandart.org/art/169196 |
| `peasants-cottage_bloemaert-1600.jpg` | Abraham Bloemaert, *Peasant's Cottage*, khoảng 1600 (chưa dùng) | https://www.clevelandart.org/art/119938 |
| `italian-landscape_cozens-1790.jpg` | John Robert Cozens, *Italian Landscape*, khoảng 1790-92 (chưa dùng) | https://www.clevelandart.org/art/159769 |

## Tranh sinh một lần (`ch/` và `bg/s1-1_sh4.png`)

Sinh bằng Stable Diffusion XL base 1.0 với LoRA SDXL-Lightning 8 bước, chạy tại chỗ trên CPU (`tools/gen_art.py`),
rồi tách nền bằng rembg (`tools/cutout.py`). Prompt và seed nằm trong `tools/jobs_s1-1_*.json`.

| File | Lấy từ job | Lệch so với mô tả trong `elements.md` |
|---|---|---|
| `ch/ermyn-1_walk.png` | `ermyn-1_walk`, seed 3 | tóc xoã thay vì một bím; không cầm Chén |
| `ch/ermyn-1_beckon.png` | `ermyn-1_walk`, seed 21 | khuôn mặt và kiểu áo khác tấm `walk`; không cầm Chén |
| `ch/gerwin-1_stand.png` | `gerwin-1_stand`, seed 42 | giáp tấm thay vì áo giáp lưới dưới áo choàng xám; áo khoác lót đỏ; không có sẹo |
| `ch/fell-1_sit.png` | `fell-1_sit`, seed 21 | tai trái không rách |
| `ch/dale-wife_carry.png` | `dale-wife_carry`, seed 21 | trùm mũ nâu thay vì khăn trắng; đứa bé là trẻ sơ sinh |
| `ch/elder-well.png` | `well`, seed 5 | góc nhìn từ trên xuống, phải ép dẹt khi ghép |
| `bg/s1-1_sh4.png` | `sh4`, seed 4 | thiếu người mẹ; không có bàn tay đặt trên ngực đứa bé |
