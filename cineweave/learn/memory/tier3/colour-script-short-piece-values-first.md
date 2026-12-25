---
id: colour-script-short-piece-values-first
title: Colour script cho một đoạn ngắn - nhóm sáng tối trước, đêm vẫn đọc được, tách nhân vật khỏi nền, ngân sách bão hoà
area: color
uses: [sk:colour-script-beat-strip, sk:colour-saturation-arc-over-sequence, sk:colour-gamut-mask-per-sequence, sk:colour-palette-ownership-per-scene, sk:colour-key-from-grey-map, sk:colour-value-groups-three-plus-accents, sk:scene-value-grouping-thumbnail, sk:colour-measure-value-by-luminance, sk:colour-squint-and-greyscale-check, sk:colour-light-vs-local-night-lamp, sk:colour-character-background-separation, sk:colour-value-contrast-focal-point, sk:colour-60-30-10-area-budget, sk:colour-simultaneous-contrast-compensate, sk:colour-festive-red-green-separation, sk:colour-skin-under-coloured-light, sk:colour-contrast-ratio-for-small-screens, sk:colour-hold-by-depth-and-effect, sk:colour-limited-palette-scheme, sk:pipeline-video-colour-range-and-tags, co:colour-script, co:colour-key, co:value-group, co:notan, co:squint-test, co:relative-luminance, co:contrast-ratio, co:simultaneous-contrast, co:helmholtz-kohlrausch-effect, co:gamut-mask, co:colour-hold, co:limited-range, co:local-colour]
status: practiced
---
## Khi nào dùng
Trước khi tô bất cứ cảnh nào của một đoạn ngắn (vài giây tới vài chục giây): quyết định màu thay đổi thế nào qua các
nhịp truyện, mỗi cảnh có cấu trúc sáng tối gì, nhân vật tách khỏi nền bằng cái gì, màu rực nhất dành cho đâu — rồi
kiểm bằng con số trên khung đã render và trên file mp4. Bảng màu gốc của nhân vật và cách tô phẳng thuộc
`flat-colour-cel-shadow-coloured-line`; công thức hai trạng thái sáng thuộc `relight-moon-night-to-warm-lamp`; cách
vẽ nền thuộc `night-snow-background-depth-planes`.

## Các bước
**Colour script cho cả đoạn**
1. Liệt kê các nhịp truyện theo thứ tự trên màn hình, mỗi nhịp một hai chữ về cảm xúc. Mỗi nhịp một ô nhỏ chỉ gồm
   3–5 mảng phẳng (nền, đất, nhân vật, điểm nhấn); chọn nhiệt độ và cường độ của ô theo cảm xúc, bỏ hết chi tiết.
   (sk:colour-script-beat-strip, co:colour-script)
2. Xếp các ô thành một dải và đọc cả dải: chỗ nào giữ một nhiệt độ quá lâu, hai ô cạnh nhau có giống nhau khi
   không nên giống. Khoảnh khắc chính phải là ô tương phản mạnh nhất (cả value lẫn bão hoà).
   (sk:colour-script-beat-strip)
3. Tiêu bão hoà theo đường truyện: đánh dấu điểm thấp và điểm cao; ở điểm thấp rút bảng màu về các màu trầm gần
   nhau; trả bão hoà và độ ấm lại theo từng bậc; ô rực và tương phản nhất dành cho điểm cao.
   (sk:colour-saturation-arc-over-sequence)
4. Giới hạn mỗi đoạn trong một vùng của vòng màu (gamut mask): vẽ vùng được phép, mọi màu tô, nét, ánh sáng của
   đoạn lấy từ trong vùng; dời vùng giữa các đoạn chính là colour script. Mask chỉ nói về sắc và độ rực; value vẫn
   phải thiết kế riêng. (sk:colour-gamut-mask-per-sequence, sk:colour-limited-palette-scheme, co:gamut-mask)
5. Nếu truyện có hai phe hay hai "thế giới": mỗi bên một bảng màu nhỏ, cảnh nào ai làm chủ thì ánh sáng, trời và nền
   lấy bảng của bên đó; đổi bảng đúng lúc quyền chủ động đổi tay. (sk:colour-palette-ownership-per-scene)

**Colour key cho từng cảnh: xám trước, màu sau**
6. Lấy khung dựng thô của cảnh, tách từng thành phần (kể cả trời và nền), tô mỗi thành phần một màu xám phẳng để
   cảnh đọc được bằng đen trắng trước. (sk:colour-key-from-grey-map, co:colour-key)
7. Xếp mọi hình vào ba nhóm: tối, trung, sáng. Gộp bóng của một vùng thành một mảng liền, sáng cũng vậy; một nhóm
   áp đảo về diện tích (thường là trung); nhóm sáng nhỏ hơn nhóm trung. Chỉ ở cuối mới thêm gần-đen và gần-trắng
   làm hai ba điểm nhấn tại tâm điểm. (sk:colour-value-groups-three-plus-accents, sk:scene-value-grouping-thumbnail,
   co:value-group, co:notan)
8. Dựng bảng màu thành một hàng ô vuông, ô to nhỏ theo diện tích màu đó chiếm trong khung; tô từng thành phần từ
   bảng, giữ mỗi màu trong value của nhóm nó. Thêm thông tin ánh sáng tối thiểu: sáng chính trên nhân vật, màu
   bóng, một ánh hắt hoặc viền. (sk:colour-key-from-grey-map)
9. Làm ít nhất ba key cho cùng một khung (khác phối màu, giờ trong ngày hay không khí) rồi chọn một. Cảnh xong thì
   đối chiếu lại với key. (sk:colour-key-from-grey-map)
10. Ngân sách diện tích: một màu chủ đạo định không khí, một màu phụ đỡ và tạo tương phản, một màu nhấn tương phản
    cao chỉ ở chi tiết tâm điểm, cộng một hai màu trung tính. Tính cả nền: trên màn hình nền thường là phần lớn
    nhất. (sk:colour-60-30-10-area-budget)

**Đo, không ước**
11. Đo value bằng độ chói tương đối hoặc L*: tuyến tính hoá từng kênh sRGB rồi cộng có trọng số; không dùng V của
    HSV hay L của HSL. Màu rất bão hoà (đỏ, hồng, lam) trông sáng hơn con số của nó, nhất là trên nền tối.
    (sk:colour-measure-value-by-luminance, co:relative-luminance, co:helmholtz-kohlrausch-effect)
12. Soát "nheo mắt" trên mọi khung chính: thu nhỏ, đổi sang xám bằng độ chói, đếm mảng; hỏi ba câu — tìm nhân vật
    có dễ không, bóng dáng có tách khỏi nền ở đâu đó không, chỗ sáng-tối gặp nhau mạnh nhất có ở tâm điểm không.
    Sửa value trước, sắc sau; soát lại sau khi tô. (sk:colour-squint-and-greyscale-check, co:squint-test)
13. Với mỗi hình người xem buộc phải thấy (mắt, đạo cụ, chữ): tính tỉ lệ tương phản với màu nằm ngay cạnh nó; nền
    chuyển sắc thì thử ở chỗ bất lợi nhất; hai thứ cần phân biệt thì khác nhau cả về độ sáng hoặc hình, không chỉ
    về sắc. (sk:colour-contrast-ratio-for-small-screens, co:contrast-ratio)

**Đêm mà vẫn đọc được**
14. Không chép value của đêm thật: tô cả cảnh sáng hơn đêm, rồi phóng đại nhẹ các tương phản còn lại. Khối chính
    của hình là lam xám và lam lục ở độ bão hoà vừa phải. (sk:colour-light-vs-local-night-lamp)
15. Gộp bóng thành vài mảng phẳng gần như đục, không chi tiết bên trong; chi tiết nằm ở vùng sáng. Bóng không chạm
    đen tuyệt đối; chỗ value sát nhau thì để chênh lệch bão hoà tách hình. (sk:colour-light-vs-local-night-lamp,
    sk:colour-value-contrast-focal-point)
16. Thêm một vùng ánh ấm rất nhỏ (cửa sổ, đèn) và bao quanh nó bằng những mảng tối nhất; nguồn sáng hoặc thứ nó
    chiếu là tâm điểm của cảnh tối. (sk:colour-light-vs-local-night-lamp, sk:colour-value-contrast-focal-point)
17. Da dưới ánh sáng có màu: phía sáng là màu gốc dịch về sắc của đèn (không chỉ thêm trắng); phía bóng là bản tối
    hơn của sắc da dịch về màu môi trường, không xám không đen; dải sáng gặp bóng là chỗ bão hoà nhất. Soát mặt
    bằng ảnh xám so với nền sau khi đổi sáng. (sk:colour-skin-under-coloured-light, co:local-colour)

**Tách nhân vật khỏi nền**
18. Nén nền vào một nhóm value để nó đọc như một hình; đặt nhân vật cách một bậc rõ: tối hơn trên nền sáng, sáng
    hơn trên nền tối. Chỗ sáng nhất và tối nhất của khung đặt cạnh nhau trên mặt, tay hoặc đạo cụ chính.
    (sk:colour-character-background-separation)
19. Hạ bão hoà của nền và kéo sắc nền về màu không khí, càng xa càng nhiều. Value chưa đủ thì thêm một loại tương
    phản thứ hai: nhiệt độ ngược, quầng mờ hay mảng sáng ngay sau nhân vật, viền sáng, đường bao ngoài dày hơn.
    (sk:colour-character-background-separation, sk:colour-hold-by-depth-and-effect, co:colour-hold)
20. Thử bảng màu trên chính các nền thật, bằng ảnh xám cỡ thumbnail; nhân vật chìm thì đổi **khoá value** của nó
    cho cảnh đó chứ không đổi sắc. (sk:colour-character-background-separation)

**Ngân sách bão hoà**
21. Ba tầng: tầng 1 (rực nhất) là một chi tiết tâm điểm nhỏ — mắt, đạo cụ phát sáng, cái khăn; tầng 2 là phần còn
    lại của nhân vật và đạo cụ quan trọng; tầng 3 là nền, vật xa, trời — về phía xám và màu không khí. Lấy mẫu
    những điểm ảnh bão hoà nhất của khung: nếu chúng không ở tâm điểm thì hạ chúng hoặc dời điểm nhấn.
    (sk:colour-value-contrast-focal-point)
22. Chỉnh màu theo hàng xóm: một màu trông sáng hơn trên nền tối và tối hơn trên nền sáng; màu trung tính nhuốm sắc
    đối nghịch với nền mạnh quanh nó; điểm nhấn nhỏ chọn màu bù của nền thì có thể nhỏ và kém rực hơn tưởng. Giữ
    màu trung tính (tuyết, vải trắng) hơi nhuốm về màu ánh sáng. (sk:colour-simultaneous-contrast-compensate,
    co:simultaneous-contrast)
23. Đỏ và lục đi cùng nhau (Giáng sinh): chọn một màu nền chiếm phần lớn (kem, lục đậm hoặc lam mùa đông); đỏ và
    lục diện tích không bằng nhau; một trong hai tối hơn hẳn; đặt kem, tuyết trắng hoặc vàng kim vào giữa nơi hai
    màu sẽ chạm; làm trầm ít nhất một màu, đỏ thuần nhất chỉ cho điểm nhấn nhỏ.
    (sk:colour-festive-red-green-separation)

**Ra file**
24. Render PNG sRGB dải đầy với view transform không đổi màu đã chọn; trong ffmpeg đổi RGB sang Y'CbCr bằng ma trận
    BT.709 dải giới hạn, xuất yuv420p, **và** gắn nhãn ma trận, primaries, transfer BT.709, range tv — đổi mà không
    nhãn hoặc nhãn mà không đổi đều sai. Kiểm bằng ffprobe; giải mã một khung về PNG và so vài mảng phẳng với khung
    gốc. Tránh nét mảnh và chấm nhỏ bão hoà: sắc độ lưu ở nửa độ phân giải.
    (sk:pipeline-video-colour-range-and-tags, co:limited-range)

## Tham số khi vẽ bằng mã
- Ô colour script: khoảng 200 × 120 px, 3–5 mảng phẳng. Ít nhất 3 key cho một cảnh mở.
- Nhóm value (độ sáng HSB, bão hoà 0): tối khoảng 25, trung 50, sáng 80; điểm nhấn gần-đen khoảng 10% và gần-trắng
  khoảng 95%, hai ba chỗ; nheo mắt đếm được 3–5 mảng.
- Soát nheo mắt: zoom 10–15% hoặc bản thử khoảng 300 px cạnh dài; thumbnail nhân vật 100–150 px.
- Độ chói: Y = 0.2126 R + 0.7152 G + 0.0722 B trên kênh đã tuyến tính hoá (c ≤ 0.04045: c/12.92; còn lại
  ((c + 0.055)/1.055)^2.4). Tỉ lệ tương phản = (Y1 + 0.05)/(Y2 + 0.05). Ngưỡng: hình và chữ lớn 3:1, chữ nhỏ 4.5:1;
  nét mảnh cần cao hơn.
- Tách nhân vật: cách nền một bậc value đầy, ít nhất khoảng 20 L* (heuristic, not from source); bão hoà của phần
  không phải tâm điểm giảm 20–40%.
- Diện tích: 60 / 30 / 10; cặp màu bù 70 / 30. Bảng 3 màu chính + 1–2 trung tính (tối đa 3–5 màu chính); 8–12 ô
  màu làm việc kể cả màu bóng.
- Đường bão hoà: hệ số 0.35–0.5 ở nhịp thấp, lên 1.0 ở cao trào (heuristic, not from source).
- Da dưới đèn màu: phía sáng pha 30–50% về màu đèn (heuristic, not from source).
- Bảng Giáng sinh cổ điển: đỏ `#B3202A`, lục `#1E5631`, vàng kim `#C9A227`, kem `#F7F1E3`; cặp đỏ-trên-lục này chỉ
  khoảng 1.3:1. Vàng kim khoảng 10% và dùng cho hình, không cho chữ (vàng kim trên kem khoảng 2.2:1).
- Xuất video: `-vf scale=out_color_matrix=bt709:out_range=tv -pix_fmt yuv420p -colorspace bt709 -color_primaries
  bt709 -color_trc bt709 -color_range tv`; dải giới hạn 8 bit: luma 16–235, chroma 16–240.
- `gpkit.setup_scene`: view transform "Standard", look "None" (hex sRGB vào = hex trong PNG). `gpkit.encode_frames`
  đã có cả phép đổi (`scale=out_color_matrix=bt709:out_range=tv`) lẫn bốn nhãn BT.709/tv, libx264, yuv420p.
- `studio/checks.py values <khung.png>`: độ sáng trung bình và tương phản (p95 − p5) của ba băng ngang — trời
  (0–30%), nhân vật và cây (30–75%), tuyết tiền cảnh (75–100%); đổi xám bằng chế độ "L" của PIL (luma trên giá trị
  đã mã hoá gamma, không phải độ chói tuyến tính).
- `studio/checks.py palette`: tỉ lệ tương phản độ chói (tuyến tính) của 14 cặp màu kề nhau dưới cả hai kiểu ánh
  sáng; cặp có nét viền đậm ngăn giữa cần ≥ 1.25, cặp nền không viền ≥ 1.12 (hai ngưỡng tự đặt, không từ nguồn);
  thoát mã 1 nếu có cặp yếu. Màu nền và màu cây trong lệnh này chép tay từ `xmas.py`.
- Bản phim 3, sau khi sửa (trăng / đèn ấm): áo / đồi xa 1.62 / 1.34 (trước 1.13 / 1.07); khăn / áo 1.60 / 1.50
  (trước 1.22); quả châu đỏ / lá thông 1.86 / 2.04 (trước 1.10 / 1.20); mũ / trời sau đầu 2.70; áo / đồi gần 2.47;
  rặng thông xa / trời 1.73, / đồi xa 1.91; đồi xa / đồi gần 1.52.
- Cách sửa: không đổi màu đỏ của áo (màu nhận diện nhân vật) mà đổi thứ đứng cạnh nó — đồi xa `#5f75b8` → `#7a91cf`
  (L* 50 → 61), đồi gần `#93a6dc` → `#a3b5e6`, rặng thông xa `#33477f` → `#4c61a4` (nay nằm giữa trời và đồi, xa thì
  nhạt), lá thông `#2a8a68` → `#1e6f56` (L* 52 → 38), quả châu sáng lên (`#f4665c`, `#f7cf5c`, `#6fbaf0`), khăn và
  găng `#2f9a7f` → `#3fb394`. Đỉnh đồi xa hạ xuống ngang vai và rặng thông chừa trống sau đầu: sau đầu chỉ còn trời.
- L* (trạng thái trăng, phần sáng): trời sau đầu 24, rặng thông xa 42, đồi xa 61, đồi gần 74; da 81, áo và mũ 47,
  khăn 60, lá thông 38, quả châu đỏ 55, vàng 77, xanh 67.
- Độ rực C* (Lab), tính ở bản 2 và chưa tính lại sau khi đổi màu: áo 62 (trăng) – 71 (gốc), ngôi sao 65, bóng đèn 59–63, cửa sổ 49, trời sát chân trời 43, đồi xa
  39, lá thông 38, khăn 37, đồi gần 30, mặt tuyết 12.

## Kiểm tra trước khi coi là xong
- [ ] Dải colour script: ô của khoảnh khắc chính có chênh lệch value và bão hoà lớn nhất dải; không có ba ô liền
      nhau cùng nhiệt độ và cùng cường độ trừ khi cố ý.
- [ ] Mỗi khung chính, bản xám khoảng 300 px: đếm được 3–5 mảng; tìm thấy nhân vật ngay; chỗ sáng-tối gặp nhau mạnh
      nhất nằm ở tâm điểm.
- [ ] Đo L*: nhân vật cách vùng nền ngay sau nó ít nhất một bậc ở phần lớn đường bao (không cần toàn bộ).
- [ ] Mắt, miệng, đạo cụ chính: tỉ lệ tương phản với màu ngay cạnh ≥ 3:1.
- [ ] Lấy 1% điểm ảnh rực nhất của khung: chúng nằm trên nhân vật, đạo cụ chính hoặc nguồn sáng, không nằm trên nền.
- [ ] Khung đêm: không có vùng đen tuyệt đối; khối chính ngả lam; vùng ấm nhỏ và nằm cạnh vùng tối.
- [ ] Mặt nhân vật ở trạng thái đêm không xám: phần bóng của da vẫn còn sắc.
- [ ] Chỗ đỏ chạm lục: hai màu khác nhau rõ về độ sáng hoặc có một màu sáng trung tính chen giữa.
- [ ] `ffprobe` trên mp4: `color_range=tv`, `color_space`, `color_primaries`, `color_transfer` đều `bt709`; một khung
      giải mã lại lệch không quá vài mức so với PNG gốc ở các mảng phẳng.
- [ ] Xem trên điện thoại, độ sáng màn hình thấp: vẫn đọc được mặt và hành động chính.

## Chỗ các nguồn nói khác nhau
- **Bão hoà của bóng.** `doc:colour-script-palette-values` (da dưới đèn màu) muốn dải sáng-gặp-bóng là chỗ bão hoà
  nhất và bóng không xám; `doc:light-shadow-forms` để ngỏ câu hỏi bóng nên tăng hay giảm bão hoà, các trang nó đọc
  nói ngược nhau (chi tiết ở `shadows-follow-light-form-cast-ground`). Thẻ bóng cel thì nói "lam tím tối, kém bão
  hoà". Chọn một cách cho cả phim.
- **Đêm tối bao nhiêu.** `doc:character-sketch-colour`: công thức quay phim hạ khoảng 2 stop;
  `doc:colour-script-palette-values`:
  đừng chép value đêm thật, tô sáng hơn và phóng đại tương phản còn lại. `char.LIGHTS` theo cách thứ hai (nhân vật
  chỉ tối đi ít, nền gánh phần tối) — xem `relight-moon-night-to-warm-lamp`.
- **Nền một nhóm value hay cả dải.** Thẻ tách nhân vật muốn nền nén vào một nhóm; thẻ nhóm value của nền cho ngoại
  lệ đêm tuyết: trời tối, tuyết và trăng là vùng sáng. Nền của `xmas.py` trải gần hết thang (L* 6 → 96), tức "nền có
  cả dải value của riêng nó" mà thẻ cảnh báo; nhân vật phải tách bằng thứ khác ở từng vùng.
- **Áo đỏ trên đồi lam.** Tính từ mã màu: áo và mũ (L* 47) gần như bằng value của dải đồi xa (50) và trời sát chân
  trời (43) — tỉ lệ 1.13:1 và 1.17:1; chỉ tách bằng sắc và độ rực (C* 62 so với 39–43). Theo thẻ, nhân vật cần một
  bậc value đầy; theo thẻ tâm điểm, đêm được phép để bão hoà làm việc value không làm nổi. Người mù màu đỏ-lục và
  màn hình tối sẽ thấy áo chìm; cần soát trên khung render bằng ảnh xám.
- **Đỏ cạnh lục cùng độ sáng.** Thẻ Giáng sinh: không để đỏ bão hoà nằm ngay trên lục cùng độ sáng, chen kem hoặc
  vàng vào giữa. Trong mã: quả châu đỏ `#e8504a` trên lá thông `#2a8a68` chỉ 1.1–1.2:1; khăn lục `#2f9a7f` chạm áo đỏ
  `#e0473c` ở 1.22:1, không có dải kem chen giữa (viền lông kem chỉ ở gấu áo, cổ tay và vành mũ). Tuyết trên tán
  cây có làm việc chen giữa cho một phần quả châu.
- **Ngưỡng tương phản.** 3:1 và 4.5:1 là ngưỡng của chuẩn tiếp cận web cho hình và chữ; thẻ dặn chỉ dùng làm sàn
  cho các hình thiết yếu, không làm quy tắc thẩm mỹ cho cả tranh. Da trên đồi xa (2.7:1) và áo trên đồi gần
  (2.1:1) dưới sàn đó nhưng là mảng lớn có viền mực tối bao quanh.
- **Đo xám kiểu nào.** Thẻ: độ chói tuyến tính hoặc L*, không lấy trung bình kênh hay khử bão hoà. `checks.py` dùng
  luma của PIL trên giá trị gamma — lệch với màu bão hoà; đủ cho so sánh thô giữa ba băng, không đủ để tính tỉ lệ
  tương phản.
- **Không có số trong nguồn:** hệ số bão hoà theo nhịp, khoảng cách L* tối thiểu, lượng pha màu đèn lên da; tỉ lệ
  60/30/10 chỉ là điểm xuất phát, thẻ dặn đừng coi là chính xác.
