---
id: flat-colour-cel-shadow-coloured-line
title: Tô phẳng, một tông bóng cel và nét có màu
area: color
uses: [sk:colour-limited-palette-scheme, sk:two-tone-analogous-palette, sk:gp-line-over-fill-layers, sk:gp-closed-stroke-flat-fill, sk:gp-layer-stack-order-2d-layers, sk:gp-material-stroke-and-fill-components, sk:gp-stroke-fill-materials, sk:gp-per-stroke-colour-override, sk:colour-cel-shadow-one-tone, sk:gp-layer-mask-clip-shading, sk:gp-layer-blend-opacity-tint, sk:colour-warm-cool-contrast, sk:colour-highlight-and-rim-light, sk:colour-coloured-line-art, sk:colour-value-contrast-focal-point, sk:gp-fill-watertight-gap-closure, sk:light-terminator-ellipse-on-round-forms, sk:light-terminator-cylinder-and-box, sk:light-cast-shadow-part-onto-part, sk:light-core-band-and-bounce-second-tone, sk:light-specular-spot-placement-by-material, sk:colour-hold-by-depth-and-effect, sk:colour-squint-and-greyscale-check, co:flats, co:cel-shading, co:layer-mask]
status: draft
---
## Khi nào dùng
Lên màu một nhân vật hay đạo cụ đã có hình: mỗi vùng một màu phẳng nằm dưới nét, thêm đúng một tông bóng mép cứng
theo một hướng sáng, và nét viền mang màu thay vì đen thuần. Dùng cho mọi hình vẽ của nhân vật (hàm tô chạy lại ở
mỗi hình). Đổi giữa hai trạng thái ánh sáng thì xem `relight-moon-night-to-warm-lamp`.

## Các bước
1. Lấy màu từ bảng màu đã chốt: một hue chủ đạo, các hue khác giữ vai phụ, một điểm nhấn trái nhiệt độ, phần còn lại
   là trung tính. Bản tối giản: nét đậm + một màu tô cùng họ hue, sáng hơn hẳn. (sk:colour-limited-palette-scheme,
   sk:two-tone-analogous-palette)
2. Tô phẳng trước mọi thứ khác: mỗi vùng là một nét kín có fill, dựng từ **chính bộ điểm của nét viền**, để màu ăn
   tới giữa nét và không hở quầng sáng. (sk:gp-line-over-fill-layers, sk:gp-closed-stroke-flat-fill, co:flats,
   sk:gp-fill-watertight-gap-closure)
3. Tô nằm dưới nét: layer tô ở dưới layer nét; hoặc trong cùng một layer thì viết mảng tô trước, nét viền sau.
   (sk:gp-line-over-fill-layers, sk:gp-layer-stack-order-2d-layers)
4. Dùng một vật liệu tô chung và ghi màu lên từng nét; giữ mỗi vai màu (da, áo, tóc...) tách được để đổi về sau.
   (sk:gp-material-stroke-and-fill-components, sk:gp-stroke-fill-materials, sk:gp-per-stroke-colour-override)
5. Chọn **một** hướng sáng cho cả cảnh và giữ nó cho mọi bộ phận, mọi nhân vật. (sk:colour-cel-shadow-one-tone)
6. Đánh dấu vùng bóng: các mặt quay lưng với nguồn sáng, cộng các chỗ gần như luôn tối — dưới mày, dưới mũi, dưới
   cằm, mặt xa của mũi và của từng chi. Bóng đi theo mặt khối, không phải một đường viền đều quanh hình.
   (sk:colour-cel-shadow-one-tone, sk:light-terminator-ellipse-on-round-forms, sk:light-terminator-cylinder-and-box,
   sk:light-cast-shadow-part-onto-part)
7. Vẽ bóng thành hình kín mép cứng, nằm trên mảng tô và dưới nét. Cách layer: vẽ lố ra ngoài rồi mask layer bóng
   theo layer tô; độ đậm của cả lớp bóng chỉnh bằng blend mode và opacity của layer đó.
   (sk:colour-cel-shadow-one-tone, sk:gp-layer-mask-clip-shading, sk:gp-layer-blend-opacity-tint, co:layer-mask)
8. Cách không cần mask: tính hình bóng nằm gọn trong đường kín của bộ phận (dải lưỡi liềm dọc mép khuất sáng, lùi
   vào trong theo mức pháp tuyến quay lưng với ánh sáng). (suy ra) — `char.crescent`.
9. Màu bóng: một tông duy nhất cho cả hình, suy ra từ màu gốc của từng vùng bằng cùng một phép nhân, để mọi chất
   liệu trông như chung một nguồn sáng. Bóng mang nhiệt độ ngược với ánh sáng; làm tối bằng cách ngả về màu bù /
   xanh-tím, không pha đen. (sk:colour-cel-shadow-one-tone, sk:colour-warm-cool-contrast, co:cel-shading)
10. Dừng ở một tông bóng; chỉ thêm tông thứ hai sâu hơn ở nơi thật cần. (sk:colour-cel-shadow-one-tone,
    sk:light-core-band-and-bounce-second-tone)
11. (Tuỳ chọn) điểm sáng nhỏ trên mặt hứng sáng thẳng nhất, cùng nhiệt độ với ánh sáng, nằm trên lớp bóng.
    (sk:colour-highlight-and-rim-light, sk:light-specular-spot-placement-by-material)
12. Nét có màu: mỗi vùng lấy nét là bản tối hơn, kém bão hoà hơn của màu tô vùng đó; giữ nét đậm nhất (gần đen) cho
    tiêu điểm như viền mắt. (sk:colour-coloured-line-art, sk:colour-hold-by-depth-and-effect)
13. Nét nằm giữa hai vùng màu: gán cho một bên theo một quy tắc cố định và áp dụng nhất quán. (sk:colour-coloured-line-art)
14. Soát giá trị: xem ảnh xám, chỗ sáng nhất gặp tối nhất phải nằm ở tiêu điểm (thường là mặt); hạ tương phản và
    bão hoà ở chỗ khác. (sk:colour-value-contrast-focal-point, sk:colour-squint-and-greyscale-check)
15. Mỗi khi đổi ánh sáng, tính lại màu nét cùng với màu tô. (sk:colour-coloured-line-art)

## Tham số khi vẽ bằng mã
- Một bộ phận = ba lượt trên cùng bộ điểm (`char.Pen.shape`): fill màu sáng → lưỡi liềm màu bóng → nét viền. Vì tô
  và nét chung điểm nên tô chạm đúng tâm nét (nguồn: tô lấn dưới nét khoảng 2 px hoặc tới tâm nét).
- Hướng sáng 2D là một góc trong mặt tranh (hướng **tới** nguồn): `char.LIGHTS` dùng 35° (đèn ấm, phải-trên) và
  130° (trăng, trái-trên). Nguồn: đèn chính lệch 30–45° sang một bên và cao 30–45°.
- Phép nhân bóng (trên giá trị sRGB, từng kênh), đang dùng trong `char.py`: ánh ấm sáng × (1.00, 0.97, 0.90), bóng
  × (0.72, 0.56, 0.68); ánh trăng sáng × (0.88, 0.90, 1.00), bóng × (0.56, 0.55, 0.86). Đây là số chọn bằng mắt.
- Đối chiếu với công thức của nguồn (một màu xanh / tím tối, Multiply khoảng 50%): hệ số tương đương mỗi kênh là
  `0.5 + 0.5·c`; với c = `#3a2f55` (màu ví dụ do tôi chọn) ra (0.61, 0.59, 0.67) — cùng cỡ với số trong mã.
- Kết quả đo được của các hệ số trên với bảng màu `char.LOCAL`: value của bóng = 0.58–0.86 lần phần sáng; độ chói
  thấp hơn 1.1–1.6 stop; hue của màu ấm (da, áo đỏ, tóc nâu) lệch 6°–37° về phía tím-hồng (riêng da dưới ánh trăng
  lệch tới 90° vì phần sáng của nó gần trung tính), hue của màu lạnh (khăn xanh, quần chàm) lệch 5°–25° về phía
  xanh lam. Nguồn không cho số lệch hue nào: coi đây là điểm xuất phát.
- Bề rộng lớn nhất của dải bóng (`shade_w`): mặt 0.20, áo 0.24, tóc 0.14, mũ 0.16, tay 0.09, chân 0.07 đơn vị — tức
  khoảng 12–22% bề ngang bộ phận (kinh nghiệm trong mã, chưa có nguồn).
- Mép ngoài dải bóng đẩy ra 0.01 đơn vị để nằm dưới nét (nguồn: co mask vào khoảng 2 px cho cùng mục đích).
- Nét: `INK = #3a2030` (nâu tím, value 0.23), không dùng đen thuần. `Pen.shape(..., ink=màu)` cho nét riêng từng
  vùng; hiện mới dùng cho vài nét trong (hàng khuy áo lấy `L.shade("coat")`, mũi lấy `L.shade("skin")`) và viền sao
  `#a9651f`. Quy tắc gợi ý cho nét theo vùng: màu bóng của vùng đó nhân thêm khoảng 0.6 (kinh nghiệm, chưa thử).
- Mảng mềm (má hồng): fill trong suốt một phần, `fill_opacity=0.55`. Từ luyện tập (`memory/practice.jsonl`): má hồng
  bằng gradient toả tròn lộ đường nối trên mặt, nên đã đổi sang elip phẳng bán trong suốt.
- Từ luyện tập (kết quả "mixed"): không dùng mask layer cho bóng vì mask tính theo object, mỗi bộ phận một mask thì
  nặng. Với dải lưỡi liềm: khi vùng khuất tách làm hai dải, đa giác nối chúng bằng một vệt mảnh chạy ngang hình →
  chỉ giữ dải liền dài nhất.
- Nếu đi theo cách layer: `gk.mask(shade_layer, fill_layer)`; layer `blend="MULTIPLY"` có render, nhưng nó làm tối cả
  nền phía sau layer — vì thế `char.py` tính sẵn màu bóng thay vì nhân bằng layer.

## Kiểm tra trước khi coi là xong
- [ ] Phóng to mép mọi vùng: không có quầng sáng giữa tô và nét, không đốm hở ở chỗ nét giao nhau.
- [ ] Mọi mảng bóng trên mọi bộ phận nằm cùng một phía so với hướng sáng đã chọn.
- [ ] Bóng không tràn ra ngoài viền hình; mép bóng cứng, nằm khuất dưới nét.
- [ ] Đếm tông: mỗi màu gốc chỉ có sáng + một bóng (nhiều nhất hai bóng).
- [ ] Có bóng ở dưới cằm / dưới vành mũ / mặt khuất của tay chân; bóng không phải một viền đều quanh hình.
- [ ] Màu bóng không xám bẩn, không ngả lục: so hue của bóng với hue phần sáng, độ lệch đi về phía xanh-tím.
- [ ] Ảnh xám: tương phản mạnh nhất ở mặt / tiêu điểm; nét đậm nhất là viền mắt.
- [ ] Nét không vùng nào đen thuần trừ chỗ cố ý; nét trong vẫn tách khỏi màu tô (không chìm mất).
- [ ] Mọi màu sáng đều suy ra từ bảng màu gốc bằng cùng một phép nhân (không có màu "lạc" tự pha).

## Chỗ các nguồn nói khác nhau
- **Bóng là lớp nhân hay mảng đục.** Trong `doc:character-sketch-colour`, hai bài dùng một màu xanh / tím tối trên
  lớp Multiply khoảng 50% (mỗi màu gốc tự ra màu bóng riêng); một bài tô anime khác vẽ bóng thành mảng **đục** mép
  cứng bằng bút đặc trên lớp mới. Mã hiện tại theo kết quả của cách thứ nhất nhưng tính màu trực tiếp.
- **Số tông bóng.** Một bài dừng ở hai lớp bóng và cho phép ba khi bóng rất sâu; thẻ kỹ năng ghi quá 2–3 nấc là hết
  còn đọc ra cel. Playbook này lấy mặc định một.
- **Blend mode trong Grease Pencil.** `doc:gp-manual-materials-layers` chỉ nêu Regular và Hard Light, không liệt kê
  Multiply; `studio/API-NOTES.md` §8 đo được `MULTIPLY` render được và làm tối cả nền sau layer.
- **Mask vô hình.** Sổ tay: layer chỉ dùng làm mask thì đặt Opacity 0. API-NOTES §5: layer mask bị **ẩn** thì mất tác
  dụng cắt. Trường hợp Opacity 0 trong bpy 5.3 chưa được đo — thử trước khi dựa vào.
- **Nét đen hay nét màu.** `doc:character-sketch-colour` tô nét theo màu vùng và giữ đen cho viền mắt;
  `yt:ZkqZRe9IXQ8` dùng một màu nét tối duy nhất (xanh navy) cho cả hình hai tông. Cả hai đều tránh đen thuần cho
  toàn bộ; khác nhau ở chỗ có tách màu nét theo vùng hay không.
- **Đổ màu bằng xô.** Video dùng công cụ Fill rồi nhận xét nó không đáng tin; sổ tay mô tả nét kín có fill. Với mã,
  chỉ cách thứ hai dùng được.
- **Sáng ấm – bóng lạnh.** Nguồn nêu cặp này như thói quen của các bài hướng dẫn, không phải quy luật vật lý; chiều
  ngược lại (sáng lạnh – bóng ấm) cũng được nêu.
- **Không có số:** độ lệch hue của bóng, bề rộng dải bóng, độ tối của nét so với màu tô — nguồn không cho; mọi số ở
  mục tham số là số của mã hoặc kinh nghiệm, đã ghi rõ.
