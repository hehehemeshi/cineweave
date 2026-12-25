---
id: gp-scripted-scene-flat-render
title: Dựng cảnh 2D Grease Pencil bằng mã và render màu phẳng
area: pipeline
uses: [sk:gp-2d-scene-setup, sk:gp-2d-template-scene-defaults, sk:gp-data-model-points-strokes-layers, sk:gp-layer-stack-order-2d-layers, sk:gp-material-stroke-and-fill-components, sk:gp-closed-stroke-flat-fill, sk:gp-per-stroke-colour-override, sk:gp-stroke-shape-controls, sk:gp-frame-by-frame-keys, sk:gp-object-transform-keyframes, sk:gp-visual-effects-scope, sk:gp-flat-unlit-render-and-antialiasing, sk:gp-export-png-sequence-alpha, sk:gp-frames-api-retime-reuse-tag, sk:gp-fill-watertight-gap-closure, sk:gp-drawing-stroke-buffer-api, sk:gp-primitive-shape-helpers, sk:pipeline-video-colour-range-and-tags, sk:cam-lens-settings-ortho-shift-clip, co:stroke-depth-order, co:gp-keyframe]
status: draft
---
## Khi nào dùng
Bắt đầu một cảnh mới vẽ hoàn toàn bằng Python (`bpy`, không mở giao diện): cần một "tờ giấy" phẳng nhìn qua
camera, màu render ra đúng mã hex đã chọn, nét sạch, thứ tự che nhau đoán trước được, rồi xuất PNG / mp4.
Làm việc này trước mọi playbook khác. Không phủ cảnh có vật 3D thật cần sinh nét bằng Line Art (chưa có playbook).

## Các bước
1. Chốt định dạng trước khi vẽ nét nào: độ phân giải, fps, khung đầu và khung cuối. Khung cuối sai là render thiếu
   hoặc thừa khung. (sk:gp-2d-scene-setup)
2. Tái tạo các mặc định của template "2D Animation" bằng mã: nền world đúng màu giấy, view transform `Standard`,
   mọi điểm nằm trên mặt phẳng Front (X-Z), nhìn qua camera. (sk:gp-2d-template-scene-defaults)
3. Dùng camera trực giao nhìn dọc trục +Y, để 1 đơn vị thế giới luôn bằng một số pixel cố định. (suy ra) — nguồn chỉ
   nói "nhìn qua camera"; lựa chọn trực giao là của `gpkit.setup_scene`, đã kiểm trong `studio/API-NOTES.md` §1.
   Thiết lập ống kính trực giao bằng mã: sk:cam-lens-settings-ortho-shift-clip.
4. Tách cảnh thành nhiều GP object: mỗi thứ phải đi trước/sau thứ khác, hoặc cần hiệu ứng riêng (glow, blur), là một
   object; đặt mỗi object một độ sâu Y khác nhau. Hiệu ứng tác động cả object, không lọc được theo layer.
   (sk:gp-layer-stack-order-2d-layers, sk:gp-visual-effects-scope, sk:gp-object-transform-keyframes)
5. Trong mỗi object: đặt thứ tự chồng theo layer (`2D Layers`), tạo layer từ dưới lên theo đúng thứ tự che nhau:
   tô → bóng → nét. Giữ object phẳng trên mặt của nó. (sk:gp-layer-stack-order-2d-layers, co:stroke-depth-order)
6. Tạo keyframe cho layer ở khung đầu tiên nó phải hiện; nét chỉ tồn tại bên trong keyframe, và một hình hiện cho
   tới keyframe kế tiếp của layer đó. (sk:gp-data-model-points-strokes-layers, sk:gp-frame-by-frame-keys,
   co:gp-keyframe, sk:gp-frames-api-retime-reuse-tag)
7. Tạo vật liệu theo vai: một vật liệu nét (ink), một vật liệu tô (fill). Đổi màu về sau bằng cách sửa vật liệu.
   (sk:gp-material-stroke-and-fill-components)
8. Cần nhiều màu tô thì ghi màu lên từng nét (colour attribute) thay vì nhân số vật liệu.
   (sk:gp-per-stroke-colour-override)
9. Mỗi mảng màu là một nét kín (cyclic) có fill, không dùng công cụ đổ màu tương tác. (sk:gp-closed-stroke-flat-fill,
   sk:gp-fill-watertight-gap-closure)
10. Viết mỗi nét là một dãy điểm có thứ tự; độ dày và độ đục ghi theo từng điểm, vật liệu theo từng nét. Chọn kiểu
    đường cong / mật độ điểm đủ để không thấy góc gãy. (sk:gp-data-model-points-strokes-layers,
    sk:gp-stroke-shape-controls, sk:gp-drawing-stroke-buffer-api, sk:gp-primitive-shape-helpers)
11. Tắt ánh sáng trên cả object lẫn layer để màu không bị đèn cảnh làm đổi. (sk:gp-flat-unlit-render-and-antialiasing)
12. Chỉnh khử răng cưa riêng của Grease Pencil (số mẫu siêu lấy mẫu), không phải số mẫu của engine.
    (sk:gp-flat-unlit-render-and-antialiasing)
13. Render thử một khung, đọc lại pixel ở giữa một mảng phẳng và so với mã hex đã đặt, trước khi vẽ tiếp. (suy ra)
14. Vật chỉ trượt / phóng to cả khối (lớp nền, vũng sáng) thì đặt key biến đổi cho object hoặc layer, không vẽ lại.
    (sk:gp-object-transform-keyframes)
15. Xuất chuỗi PNG rồi ghép mp4. Cần nền trong suốt thì bật film transparent và ghi RGBA.
    (sk:gp-export-png-sequence-alpha, sk:pipeline-video-colour-range-and-tags)

## Tham số khi vẽ bằng mã
- `gk.setup_scene(1080, 1920, fps=24, frames=(1, N), frame_width=9.0, bg=..., samples=8)`: khung nhìn x ∈ [-4.5, 4.5],
  y ∈ [-8, 8]; **1 đơn vị = 120 px**; điểm 2D `(x, y)` = thế giới `(x, 0, y)`; camera ở `(0, -50, 0)`.
- `radius` là **nửa** bề rộng nét, tính bằng đơn vị thế giới: `radius=gk.px(10)` đo được nét rộng 19–20 px.
- Độ sâu: `gk.gp_object(name, depth=Y)`, Y lớn hơn = xa camera hơn = nằm sau. Hai object cùng độ sâu không có thứ tự
  đáng tin: mỗi object một `depth` riêng. Ví dụ `xmas.py`: trời 30, đồi 20, đất 10, cây 5, nhân vật 0, tuyết gần -5.
- Thứ tự trong object: layer tạo sau nằm trên; trong một layer, nét viết sau nằm trên, và fill của nét sau che cả
  nét viền của nét trước. Ngăn xếp mẫu: `fill` → `shade` (mask theo `fill`) → `line` → `face`.
- Tô: một nét chỉ có fill khi thuộc tính `fill_id > 0`; tắt nét viền bằng `hide_stroke` theo từng nét
  (`gk.stroke(..., material=fillmat, cyclic=True, fill_color="#rrggbb")` làm sẵn cả hai).
- Thuộc tính mới và điểm mới khởi tạo bằng 0: nét chưa ghi `opacity` / `radius` là vô hình. `gk.stroke()` ghi đủ.
- Mật độ điểm: bước 0.05 đơn vị (6 px) là mượt; 0.15 tạm được; 0.5 thấy góc. `gk.smooth(pts, step=0.05)`.
- Màu: thuộc tính màu là số tuyến tính, đổi từ hex bằng `gk.hex_rgba`. Với `view_transform='Standard'`, `look='None'`,
  `dither_intensity=0`, tắt đèn GP: PNG ra đúng mã hex. Để mặc định (AgX) thì `#ff8822` thành `#d28345`; để đèn GP
  bật mà không có đèn nào thì thành `#333319`.
- Khử răng cưa: `scene.grease_pencil_settings.aa_samples` = 8 cho bản cuối, 1–2 cho bản nháp (8 và 32 khác nhau
  khoảng 0.5/255). `antialias_threshold_render` để mặc định 0.25.
- Thời gian (1080x1920, 200 nét / 13.4k điểm, Workbench, 4 lõi): 0.32 s/khung ở 1 mẫu, 1.37 s ở 8 mẫu; thêm một object
  có glow khoảng +1.3 đến +4 s tuỳ số mẫu của hiệu ứng. Thời gian đi theo pixel × mẫu, ít phụ thuộc số nét.
- Từ luyện tập (`memory/practice.jsonl`): cả cảnh `xmas.py` ở bản đủ nét (8 mẫu) mất khoảng 12 s/khung trên CPU; bản
  nháp nửa độ phân giải, 2 mẫu chỉ 0.85 s/khung và đủ để soát chuyển động → render nháp trước, bản đủ nét sau cùng.
- Hình giữ nguyên qua nhiều khung: `gk.hold(layer, src, dst)` dùng lại một drawing (không chép).
- Xuất: `gk.render_animation("out/x.mp4", keep_frames=True)`; `step=2` chỉ đúng khi **mọi thứ** trong cảnh on twos.
  PNG trong suốt: `render.film_transparent = True` + `color_mode = 'RGBA'`.
- Cẩn thận: `gk.px()` và cỡ `gk.glow()` tính theo `frame_width` lúc `setup_scene`. Nếu sau đó đổi `ortho_scale` của
  camera (như `xmas.py`: bề ngang khung 5.9 → 5.5 đơn vị) thì 1 đơn vị không còn là 120 px (ở đó là 183–196 px).

## Kiểm tra trước khi coi là xong
- [ ] Một mảng phẳng trong PNG có đúng một giá trị màu và đúng mã hex đã đặt (không lệch vì AgX, đèn, dither).
- [ ] Màu nền đúng ở engine đang dùng (Workbench và EEVEE đọc màu nền ở hai chỗ khác nhau).
- [ ] Không có nét nào "mất tích" (opacity / radius bằng 0) và không mảng nào thiếu fill.
- [ ] Nét nằm trên tô ở mọi chỗ; không mảng tô nào che mất nét viền của hình vẽ trước nó ngoài ý muốn.
- [ ] Thứ tự trước/sau giữa các object đúng trong suốt đoạn phim (không nhấp nháy đổi thứ tự).
- [ ] Phóng 400% một nét cong: mép mượt, không bậc thang, không thấy đa giác.
- [ ] Số file PNG = số khung định xuất; khung đầu và khung cuối không rỗng.
- [ ] mp4 giải mã ra không lệch màu so với PNG (cho phép khoảng 2/255).

## Chỗ các nguồn nói khác nhau
- **Bật/tắt nét và tô trên vật liệu.** `doc:gp-manual-materials-layers` (qua `sk:gp-material-stroke-and-fill-components`)
  mô tả bật Stroke / Fill trong vật liệu. `studio/API-NOTES.md` §3 đo trong bpy 5.3.1: `show_stroke` / `show_fill` bị bỏ
  qua khi render; thứ quyết định là `fill_id` và `hide_stroke` trên từng nét. Khi viết mã, theo số đo.
- **Số mẫu render.** `yt:ZkqZRe9IXQ8` (giao diện Blender cũ) xuất bằng Eevee 64 mẫu. API-NOTES §9 đo: số mẫu của
  EEVEE / Workbench không đổi pixel của Grease Pencil (1 và 64 mẫu giống hệt), chỉ `aa_samples` có tác dụng.
  `doc:gp-manual-materials-layers` thì nói tới SSAA / SMAA riêng của GP — khớp với số đo.
- **Loại camera.** Video cho thấy chế độ xem "Camera Perspective" của template nhưng không nói camera trực giao hay
  phối cảnh; `gpkit` chọn trực giao. Đây là lựa chọn của mã, chưa có nguồn nào đỡ.
- **Định dạng khung.** Video dùng 1920x1080 @ 24 fps và 3840x2160 @ 15 / 30 fps (khung ngang). `gpkit` mặc định
  1080x1920 @ 24 fps (khung dọc). Không nguồn nào trong memory bàn về độ phân giải cho khung dọc.
- **Tên giá trị.** Sổ tay ghi "2D Layers"; trong bpy 5.3 là `stroke_depth_order = '2D'`. Sổ tay chỉ nêu tên hai blend
  mode của layer (Regular, Hard Light); API-NOTES §8 đã thấy `ADD` và `MULTIPLY` render được, các mode khác chưa kiểm.
- **Chưa có số đo:** `Motion Blur Steps = 0` và ngưỡng SMAA "vừa phải" (sổ tay) chưa được thử trong `studio/`.
