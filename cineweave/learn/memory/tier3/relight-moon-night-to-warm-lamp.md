---
id: relight-moon-night-to-warm-lamp
title: Đổi ánh sáng giữa đêm trăng và đèn ấm, có viền sáng và quầng sáng
area: color
uses: [sk:colour-light-vs-local-night-lamp, sk:colour-warm-cool-contrast, sk:colour-cel-shadow-one-tone, sk:colour-highlight-and-rim-light, sk:colour-value-contrast-focal-point, sk:colour-coloured-line-art, sk:gp-glow-and-blur-effects, sk:gp-shadow-and-rim-effects, sk:gp-visual-effects-scope, sk:gp-gradient-fill-color-ramp, sk:gp-tint-hue-saturation-recolour, sk:gp-layer-blend-opacity-tint, sk:light-local-source-facing-and-falloff-bands, sk:fx-glow-core-halo, sk:comp-glare-node-threshold-glow, sk:colour-skin-under-coloured-light, sk:light-ground-shadow-length-and-contact, sk:scene-ground-contact-shadow, co:local-colour, co:rim-light, co:visual-effect]
status: draft
---
## Khi nào dùng
Cùng một nhân vật và cùng một cảnh phải hiện dưới hai trạng thái ánh sáng — đêm trăng lạnh và ánh đèn ấm (đèn cây
thông, cửa sổ, nến) — hoặc chuyển từ trạng thái này sang trạng thái kia trong một cảnh, mà không vẽ lại thiết kế.
Cần đã có tô phẳng + một tông bóng (`flat-colour-cel-shadow-coloured-line`).

## Các bước
1. Giữ bảng màu là màu gốc (màu dưới ánh trắng trung tính); mọi trạng thái sáng đều suy ra từ đó, không sửa bảng.
   (sk:colour-light-vs-local-night-lamp, co:local-colour)
2. Mô tả mỗi trạng thái sáng bằng ba thứ: màu nhân cho phần sáng, màu nhân cho phần bóng, hướng tới nguồn sáng.
   (suy ra) — cấu trúc `char.LIGHTS`; dựa trên ý "mỗi nguồn một palette, một hướng" của nguồn.
3. Trạng thái đêm: đẩy mọi màu gốc về phía xanh lam, hạ value, tăng tương phản; màu đỏ phải tối đi nhiều hơn xanh
   lam và xanh lục. Đêm không phải "ban ngày tối hơn". (sk:colour-light-vs-local-night-lamp)
4. Trạng thái đèn: chỉ nơi ánh đèn với tới mới dùng palette ấm; phần còn lại vẫn ở palette đêm. Tầm với của đèn
   ngắn — đừng chiếu ấm đều cả cảnh. (sk:colour-light-vs-local-night-lamp,
   sk:light-local-source-facing-and-falloff-bands)
5. Bóng mang nhiệt độ ngược ánh sáng: dưới đèn ấm bóng ngả lam-tím; để một bên áp đảo, bên kia làm điểm nhấn.
   (sk:colour-warm-cool-contrast, sk:colour-cel-shadow-one-tone)
6. Mỗi nguồn một hướng: bóng do đèn đổ ra xa đèn; ánh trăng lúc này lùi về phía sau làm đèn ven.
   (sk:colour-light-vs-local-night-lamp)
7. Viền sáng (rim): một dải sáng mảnh ở mép **đối diện** đèn chính, nằm trong vùng bóng, lấy màu từ nền (xanh nhạt
   của trời đêm); chỉ đặt ở vài mép như đầu, vai, tay áo. (sk:colour-highlight-and-rim-light, co:rim-light)
8. Vẽ viền sáng thành hình (dải lưỡi liềm mảnh) chứ không trông vào hiệu ứng Rim của Grease Pencil. (suy ra) —
   `char.Pen.shape(rim=...)`; hiệu ứng Rim (sk:gp-shadow-and-rim-effects) chưa cho kết quả trong thử nghiệm.
9. Nguồn sáng là thứ sáng nhất trong khung và có quầng; mọi thứ khác ở mức trung bình đến tối.
   (sk:colour-light-vs-local-night-lamp, sk:colour-value-contrast-focal-point)
10. Đặt phần phát sáng (bóng đèn đã bật, ngôi sao, mặt trăng, ô cửa sổ) vào object riêng rồi gắn Glow cho object
    đó; hiệu ứng tác động cả object nên không để chung với thứ không được toả sáng.
    (sk:gp-glow-and-blur-effects, sk:gp-visual-effects-scope, co:visual-effect, sk:fx-glow-core-halo,
    sk:comp-glare-node-threshold-glow)
11. Vũng sáng hắt xuống nền: một mảng gradient toả tròn, mép trong suốt dần. (sk:gp-gradient-fill-color-ramp)
12. Chuyển trạng thái: dùng một trọng số w chạy 0 → 1 theo thời gian; ở mỗi hình vẽ, pha màu nhân và hướng sáng
    theo w rồi vẽ lại màu. (suy ra) — `char.Light(w)`, `xmas.light_w`.
13. Với thứ không vẽ lại mỗi hình (nền tĩnh): đổi màu cả lớp bằng tint của layer hoặc modifier Tint /
    Hue-Saturation, đặt key cho hệ số. (sk:gp-layer-blend-opacity-tint, sk:gp-tint-hue-saturation-recolour)
14. Trình tự bật đèn: nguồn sáng xuất hiện trước, quầng và vũng sáng lớn dần, màu trên nhân vật đổi theo sau.
    (suy ra)
15. Buộc nhân vật vào cảnh: phủ màu môi trường của cảnh lên nhân vật ở mức một phần.
    (sk:colour-light-vs-local-night-lamp, sk:colour-skin-under-coloured-light)
16. Tính lại màu nét sau khi đổi ánh sáng (nét suy ra từ tô thì tự theo; nét đặt tay thì không).
    (sk:colour-coloured-line-art)
17. Bóng đổ dưới chân: một hình bầu dục riêng trên nền, nhỏ và nhạt đi khi nhân vật rời đất. (suy ra) — cách khác:
    hiệu ứng Shadow lấy luôn bóng dáng của object (sk:gp-shadow-and-rim-effects). Độ dài bóng theo góc đèn và bóng
    tiếp xúc: sk:light-ground-shadow-length-and-contact, sk:scene-ground-contact-shadow.

## Tham số khi vẽ bằng mã
- `char.LIGHTS` (nhân trên giá trị sRGB): trăng — sáng (0.88, 0.90, 1.00), bóng (0.56, 0.55, 0.86), hướng 130°;
  đèn ấm — sáng (1.00, 0.97, 0.90), bóng (0.72, 0.56, 0.68), hướng 35°. `char.Light(w)` pha tuyến tính cả ba theo w.
- Chuyển trạng thái trong `xmas.py`: w = smoothstep((f − 55) / 14) → 14 khung (0.58 s) ở 24 fps. Bóng đèn bật từ trên
  xuống trong 20 khung kể từ khung 57; vũng sáng trên tuyết đặt key opacity 0 ở khung 55 → 1 ở khung 72; độ rực của
  ngôi sao tăng trong 6 khung. Nguồn không cho thời lượng nào: đây là số của mã.
- Viền sáng: màu `#c4d6ff`, pha vào màu bóng của vùng theo hệ số 0.60·w, chỉ hiện khi w > 0.05; bề rộng 0.05–0.06 đơn
  vị (khoảng 1/4 bề rộng dải bóng 0.24 của áo); đặt ở 3 hình: tóc sau, áo, mũ. Hướng: mép quay về phía trăng (130°),
  tức đối diện đèn ấm (35°).
- Mức tối của đêm: nguồn nêu khoảng 2 stop (công thức quay phim day-for-night). Trong mã, phần sáng của nhân vật dưới
  trăng chỉ tối hơn màu gốc 0.25–0.38 stop; độ tối của cảnh do nền gánh (gradient trời từ `#4a61a8` tới `#0b1030`). Xem mục cuối.
- Từ luyện tập (`memory/practice.jsonl`): hệ số đêm ban đầu (tối hơn) làm da xám xịt nên đã nâng lên; vật tự phát
  sáng (ngôi sao) không nhân với hệ số ánh sáng, nếu không sẽ bị ánh trăng làm xỉn; gom các thứ phát sáng vào ít
  object vì mỗi object có glow / blur cộng thêm 1.3–1.5 s/khung.
- Đỏ tối trước: hệ số kênh đỏ của trăng 0.88 (sáng) / 0.56 (bóng) so với kênh lam 1.00 / 0.86.
- Glow (`gk.glow(obj, color, size, opacity, samples)`, `size` theo đơn vị thế giới, quy ra pixel theo độ phân giải):
  trăng `#cfd8ff` size 0.9 opacity 0.55, 8 mẫu; cửa sổ `#ffb648` size 0.28 opacity 0.9, 8 mẫu; đèn cây + sao
  `#ffd27a` size 0.34 opacity 0.85, 12 mẫu. Hình nhỏ quầng rộng: 16 mẫu, 4 mẫu sẽ lộ lưới chấm. `under=True` giữ nguyên
  màu của hình; `False` phủ màu quầng lên cả hình.
- Giá mỗi object có glow (1080x1920, 8 mẫu nét): khoảng +1.3–1.5 s/khung với 4 mẫu hiệu ứng, +2.3 s với 8, +4 s với 16.
- Vũng sáng: `gk.radial_spot(d, x, y, 4.2, [("#ffd28a", 0.55), ("#ffc070", 0.25), ("#ffb060", 0.0)])`, object ép dẹt
  theo chiều dọc còn 0.33 để thành hình bầu dục nằm trên mặt đất.
- Bóng dưới chân: `k = 1 / (1 + 0.9·y)` (y = độ cao khỏi đất); bầu dục phụ thuộc trạng thái
  sáng `w`: tâm lệch `(0.22·(1−w) − 0.80·w)·k` (dưới trăng lệch phải, dưới đèn cây dài sang trái), bán trục
  `(0.95 + 0.55·w)·k` × `(0.16 + 0.02·w)·k`, `fill_opacity = (0.70 + 0.15·w)·k`; thêm hai bầu dục tiếp xúc dưới chân
  khi `y < 0.02`. Vẫn là bầu dục cách điệu, ngắn hơn độ dài hình học `h·cot(góc cao)`.
- Ngưỡng của nguồn: đèn ven mạnh khoảng 16 lần đèn chính thì nhân vật thành bóng đen (chỉ dùng khi cố ý).
- Đèn chính: lệch 30–45° sang bên, cao 30–45° (nguồn). 35° của đèn ấm nằm trong khoảng; trăng ở 130° thì cao 50°.

## Kiểm tra trước khi coi là xong
- [ ] Đặt hai khung (đêm / đèn) cạnh nhau: cùng một thiết kế, chỉ khác màu nhân và phía có bóng.
- [ ] Khung đêm: tổng thể ngả lam; màu đỏ (áo) tối và kém rực hơn rõ so với khung đèn; vẫn thấy nguồn sáng (trăng).
- [ ] Khung đèn: phần nhân vật và nền xa đèn vẫn lạnh; phần ấm chỉ ở gần đèn và ở phía hướng về đèn.
- [ ] Bóng trên nhân vật nằm ở phía xa đèn; viền sáng nằm ở phía xa đèn, bên trong vùng bóng, và chỉ ở vài mép.
- [ ] Ảnh xám: thứ sáng nhất là nguồn sáng (hoặc thứ nó chiếu); không có vật nền nào sáng hơn mặt nhân vật.
- [ ] Quầng sáng tròn mượt, không lộ lưới chấm; hình phát sáng giữ màu riêng, không bị quầng phủ bạc.
- [ ] Trong đoạn chuyển: không khung nào màu nhảy bậc; nguồn sáng bật trước, màu nhân vật đổi sau.
- [ ] Màu nét đã đổi theo ánh sáng (không còn nét của trạng thái cũ).
- [ ] Bóng dưới chân nhỏ và nhạt đi khi nhân vật rời mặt đất.

## Chỗ các nguồn nói khác nhau
- **Đêm có phủ lam hay không.** Trong `doc:character-sketch-colour`: công thức điện ảnh phủ lam, tăng tương phản, tối
  khoảng 2 stop; bưu thiếp đêm tô tay lại là quy ước khác — không phủ lam, màu ấm hơn, quầng đèn vẽ tay. Nguồn coi cả
  hai là hợp lệ: chọn một và giữ. Mã đang theo hướng phủ lam.
- **Tối bao nhiêu.** Nguồn: khoảng 2 stop. `char.py`: nhân vật chỉ tối 0.25–0.38 stop, nền mới tối hẳn. Lần luyện
  tập ghi rằng hệ số tối hơn làm da xám xịt nên đã bỏ, nhưng không ghi con số đã thử; ghi nhận là lệch khỏi nguồn.
- **Trăng có xanh không.** Cùng nguồn nói ánh trăng không xanh về vật lý; mắt cảm nhận xanh khi sáng yếu (dịch
  Purkinje, đỉnh nhạy khoảng 555 → 507 nm). Vẽ lam là theo cảm nhận, không phải theo vật lý.
- **Hiệu ứng Rim.** `doc:gp-manual-modifiers-effects` mô tả Rim (blend Add, Mask Color đen) là dùng được.
  `studio/API-NOTES.md` §8: `FX_RIM` không cho thay đổi nhìn thấy trong thử nghiệm headless, chưa rõ vì sao.
- **Đơn vị cỡ hiệu ứng.** Sổ tay: cỡ Glow, Blur và độ lệch Shadow đều tính bằng pixel. API-NOTES §8 đo: Glow đúng là
  pixel; Blur và Shadow tính theo 1/1000 đơn vị thế giới (Blur 300 cho mép mềm 37 px ở 120 px/đơn vị).
- **Điểm sáng (highlight).** Một bài dùng lớp Screen khoảng 75% màu vàng nhạt ấm; bài khác dùng Overlay / Soft Light
  với lam nhạt rồi trắng. Cả hai trong `doc:character-sketch-colour`.
- **Cách làm quầng.** Bài vẽ đêm dùng lớp Add / Glow Dodge; bài ánh nến dùng Screen, Soft Light, Overlay; bài tô anime
  dùng bản sao làm mờ của cả hình (giảm opacity 20–40%). Trong Blender có hiệu ứng Glow theo object, và sổ tay
  khuyên Compositor khi cần chính xác. Mã đang dùng Glow theo object.
- **Điểm trung tính của Hue.** Thẻ `sk:gp-tint-hue-saturation-recolour` suy luận rằng giá trị giữa thang 0–1 là
  "không đổi"; sổ tay không nói thẳng. Kiểm mặc định trước khi dùng.
- **Không có số:** thời lượng chuyển sáng, bề rộng viền sáng, cỡ quầng — nguồn không cho.
