---
id: shadows-follow-light-form-cast-ground
title: Bóng đi theo nguồn sáng - mép bóng trên khối tròn và tay chân, bóng bộ phận đổ lên bộ phận, bóng trên đất, dải sáng của nguồn gần
area: color
uses: [sk:colour-cel-shadow-one-tone, sk:light-terminator-ellipse-on-round-forms, sk:light-terminator-cylinder-and-box, sk:light-cast-shadow-part-onto-part, sk:light-figure-standing-shadow-checklist, sk:light-face-shadow-pattern-by-key-angle, sk:light-ground-shadow-length-and-contact, sk:scene-ground-contact-shadow, sk:light-occlusion-contact-accents, sk:light-shadow-edge-hard-or-soft, sk:light-core-band-and-bounce-second-tone, sk:light-local-source-facing-and-falloff-bands, sk:light-below-and-behind-directions, sk:light-diffuse-overcast-mode, sk:light-specular-spot-placement-by-material, sk:light-eye-catch-light, sk:colour-warm-cool-contrast, sk:gp-layer-mask-clip-shading, co:terminator, co:form-shadow, co:cast-shadow, co:core-shadow, co:reflected-light, co:occlusion-shadow, co:contact-shadow, co:penumbra, co:hard-and-soft-light, co:lighting-ratio, co:specular-highlight, co:catch-light, co:center-light]
status: practiced
---
## Khi nào dùng
Đã có tô phẳng và một tông bóng (`flat-colour-cel-shadow-coloured-line`), giờ cần các mảng bóng nằm **đúng chỗ**
theo một nguồn sáng có hướng: mép bóng trên đầu, thân, găng, quả châu; dải bóng trên tay chân; bóng của đầu lên
cổ, tay lên thân, vành mũ lên trán; bóng nhân vật trên mặt đất; và ánh sáng của một nguồn gần trong cảnh (cây
thông sáng đèn, cửa sổ, nến) lên những thứ quanh nó. Màu nhân của từng trạng thái sáng và việc chuyển trạng thái
thuộc `relight-moon-night-to-warm-lamp`.

## Các bước
**Xếp hạng ánh sáng**
1. Xếp hạng: một đèn chính (mạnh nhất), một ánh sáng lấp (trời, ánh hắt, nguồn yếu), nhiều nhất một đèn ven. Chỉ
   đèn chính quyết định hình của mọi mảng bóng; ánh sáng lấp chỉ hiện ra ở màu và độ tối của tông bóng. Không để hai
   nguồn mạnh ngang nhau chiếu từ hai phía. (sk:colour-cel-shadow-one-tone, co:lighting-ratio)
2. Cho đèn chính một hướng **ba chiều**: lệch sang bên bao nhiêu, cao bao nhiêu, và ngả về phía người xem hay ra
   sau nhân vật bao nhiêu. Giữ hướng đó cho mọi vật trong cảnh. (sk:light-terminator-ellipse-on-round-forms,
   sk:colour-cel-shadow-one-tone)
3. Phân loại nguồn: nhỏ hoặc xa và trần (mặt trời, trăng, bóng đèn trần) cho mép cứng; lớn, gần hoặc khuếch tán
   cho mép mềm. Trong lối cel phẳng giữ mọi mép cứng và diễn "ánh sáng mềm" bằng ít mảng bóng hơn, nhỏ hơn, tương
   phản thấp hơn. (sk:light-shadow-edge-hard-or-soft, co:hard-and-soft-light, co:penumbra)

**Bóng trên chính khối (form shadow)**
4. Khối tròn (đầu, thân, găng, quả châu): mép bóng là nửa elip có trục dài bằng cả đường kính, vuông góc với hướng
   sáng trên hình, gặp đường bao tại hai đầu đường kính ấy; nửa trục ngắn = bán kính × cos của góc giữa tia sáng và
   hướng nhìn. Mảng bóng = nửa elip đó khép bằng nửa đường bao phía khuất.
   (sk:light-terminator-ellipse-on-round-forms, co:terminator, co:form-shadow)
5. Sáng từ đúng bên cạnh thì mép bóng là đường thẳng qua tâm; sáng càng về phía người xem thì mép bóng càng dạt ra
   mép xa và lưỡi liềm càng mảnh; sáng từ phía sau thì chỉ còn một lưỡi liềm **sáng** mảnh ở phía nguồn — đó chính
   là đèn ven. (sk:light-terminator-ellipse-on-round-forms, sk:light-below-and-behind-directions)
6. Khối hình trứng hay hạt đậu: dựng trên hình tròn rồi kéo giãn theo khối.
   (sk:light-terminator-ellipse-on-round-forms)
7. Tay, chân, cổ, thân cây (hình trụ): mép bóng là một đường thẳng chạy dọc khối, song song với trục; vị trí ngang
   tìm như ở xích đạo quả cầu. Mép bóng cong hay gợn trên một chi thẳng làm chi trông sần.
   (sk:light-terminator-cylinder-and-box)
8. Hộp (hộp quà, nhà): mỗi mặt phẳng hoặc sáng cả hoặc tối cả, mép bóng chạy theo cạnh; ba tông cho ba mặt.
   (sk:light-terminator-cylinder-and-box)
9. Mặt: chọn kiểu bóng mũi theo góc đèn chính — đèn lệch 30–45° cho bóng mũi ngắn chếch về khoé miệng xa (mặc
   định tự nhiên); thêm các bóng cố định: bóng mái tóc trên trán, bóng mi trên vắt ngang đỉnh mắt, bóng dưới môi
   dưới. Với nhân vật dễ thương không để mép bóng cắt đôi mắt. (sk:light-face-shadow-pattern-by-key-angle)

**Bóng đổ từ bộ phận lên bộ phận**
10. Với mỗi bóng, gọi tên vật chắn và vật nhận; không có vật chắn thì không có bóng. Lấy đường bao của vật chắn,
    trượt nó ra xa nguồn sáng trên vật nhận; khe hở chiều sâu giữa hai thứ càng lớn và sáng càng xiên thì trượt
    càng xa; hai thứ chạm nhau thì bóng bắt đầu ngay chỗ chạm. (sk:light-cast-shadow-part-onto-part, co:cast-shadow)
11. Cắt bóng theo vật nhận và uốn theo khối của nó; mép cứng; trong lối hai tông thì dùng cùng tông với bóng khối
    để hai thứ nhập thành một mảng. Trên GP: mảng bóng vẽ tràn ra rồi cắt bằng mask của hình nền, hoặc tính sẵn
    hình đã cắt. (sk:light-cast-shadow-part-onto-part, sk:gp-layer-mask-clip-shading)
12. Bóng đầu trên cổ là một mảng thật từ hàm xuống phía xương đòn, không phải một sợi chỉ dưới cằm.
    (sk:light-cast-shadow-part-onto-part)
13. Chạy danh sách cho người mặc quần áo dưới ánh sáng từ trên: dưới hàm và trên cổ; dưới cánh tay; dưới mỗi cổ tay
    áo; dưới gấu áo; giữa hai chân; dưới khăn hay cổ áo gập; bên trong mọi ống hở (cổ tay áo, miệng ủng). Tô bóng
    khối của thân trước, bóng quần áo sau. (sk:light-figure-standing-shadow-checklist)

**Vệt tối chỗ tiếp xúc**
14. Ở mọi chỗ hai khối chạm hoặc gập (chân trên đất, cằm trên khăn, tay áp thân, mũ trên tóc, nếp gấp): một nét
    tối mảnh hoặc cái nêm nhỏ, đậm nhất ở điểm chạm, tắt trong quãng ngắn; dùng tông tối nhất của họ bóng. Chúng
    không phụ thuộc hướng đèn: đổi đèn vẫn giữ. (sk:light-occlusion-contact-accents, co:occlusion-shadow)

**Bóng trên mặt đất**
15. Bóng bắt đầu đúng ở mọi điểm chạm đất và chỉ ra xa nguồn; chiều dài = chiều cao vật × cot(độ cao của nguồn).
    Nguồn xa (trăng) chiếu tia song song; đèn gần thì chiếu toả từ điểm trên đất ngay dưới đèn.
    (sk:light-ground-shadow-length-and-contact)
16. Dưới mỗi bàn chân một vệt tiếp xúc nhỏ, đậm, mép cứng; bóng đổ lớn hơn thì nhạt và mềm dần khi xa chân; màu là
    bản tối và lạnh hơn của mặt đất. Mọi vật đứng trong cảnh đổ bóng cùng hướng. (sk:scene-ground-contact-shadow,
    co:contact-shadow)
17. Nhân vật rời đất: bỏ vệt tiếp xúc, thu nhỏ và làm nhạt bóng đổ; khe hở giữa chân và bóng đọc là đang lơ lửng.
    (sk:scene-ground-contact-shadow, sk:light-ground-shadow-length-and-contact)

**Màu và tông thứ hai**
18. Màu bóng = màu gốc làm tối và nhuốm về màu môi trường (thứ còn chiếu vào bóng khi đèn chính bị chắn), không
    kéo về đen; đèn ấm thì bóng ngả lam tím, đèn lạnh thì bóng có thể ngả ấm. Mức hạ value đặt theo không khí của
    cảnh. (sk:colour-warm-cool-contrast, sk:colour-cel-shadow-one-tone)
19. Nếu được dùng tông bóng thứ hai, chỉ trên vài khối lớn: một dải lõi tối hơn nằm ngay trong mép bóng, và phần
    bóng gần mặt đất hay bề mặt sáng bên cạnh giữ ở tông nhạt hơn (ánh hắt), nhuốm màu bề mặt đó. Thứ tự: ánh hắt
    tối hơn mọi tông sáng, lõi tối hơn ánh hắt, vệt tiếp xúc tối nhất. (sk:light-core-band-and-bounce-second-tone,
    co:core-shadow, co:reflected-light)

**Nguồn sáng gần trong cảnh**
20. Đặt ánh sáng nền trước; nguồn gần là thứ sáng nhất hình. Với mỗi bề mặt quanh nó hỏi hai câu: có quay mặt về
    nguồn không, và cách bao xa. Quay mặt và gần thì nhuốm mạnh, xa hơn thì yếu, quay lưng hoặc bị che thì không.
    (sk:light-local-source-facing-and-falloff-bands)
21. Cho ánh sáng rơi nhanh ở gần nguồn, chậm ở xa, hiện thành 2–3 dải bậc thang chứ không phải một vệt loang; dừng
    ở một bán kính giới hạn. Bóng do nguồn này đổ ra chỉ thẳng ra xa nó (toả tròn).
    (sk:light-local-source-facing-and-falloff-bands)
22. Nguồn thấp hơn mặt (đèn dưới thấp, nền phát sáng): mặt dưới các khối sáng, bóng đổ ngược lên — đọc là ma quái
    hoặc hài; cảnh thân thiện thì giữ nó yếu và để đèn chính cao hơn áp đảo. Nguồn sau lưng: mặt hướng về người
    xem thuộc họ bóng, bóng trên đất chạy về phía người xem. (sk:light-below-and-behind-directions)
23. Trời u ám hoặc không có đèn chính rõ: bỏ chia sáng–tối hai bên; mặt nào ngửa lên trời thì sáng hơn, mặt đứng
    và mặt úp thì tối một bậc; khối do các vệt tiếp xúc gánh; bóng đất là một vũng mềm ngay dưới chân.
    (sk:light-diffuse-overcast-mode)

**Điểm sáng**
24. Đốm bóng loáng nằm **bên trong** khối, giữa tâm và điểm sáng nhất, không nằm sát đường bao; cỡ và độ sắc theo
    chất liệu: thuỷ tinh, quả châu, mắt thì nhỏ và sắc; nhựa, da thuộc lớn và mềm hơn; vải, len, da người gần như
    không. (sk:light-specular-spot-placement-by-material, co:specular-highlight, co:center-light)
25. Mỗi mắt một đốm sáng chính ở phần trên tròng, lệch về phía đèn chính, cùng một phía ở cả hai mắt, hình theo
    nguồn; có thể thêm một đốm nhỏ mờ ở dưới phía đối diện cho ánh hắt. Mi khép thì giấu đốm.
    (sk:light-eye-catch-light, co:catch-light)

## Tham số khi vẽ bằng mã
- Đèn chính: lệch 30–45° sang bên, cao 30–45°. Mức hạ value của bóng: 20–30% cho cảnh nhẹ, 40–60% cho nắng gắt hoặc
  kịch tính. Bóng cel: lam hoặc tím tối, kém bão hoà, Multiply khoảng 50%; tối đa hai lượt bóng.
- Bề rộng lớn nhất của lưỡi liềm trên quả cầu bán kính r: r·(1 − cos a), a = góc giữa tia sáng và hướng nhìn —
  lệch 30°/cao 30° → 0.25 r; 45°/30° → 0.39 r; 60°/30° → 0.57 r; đúng bên cạnh → 1.0 r (người ghi chép tự suy ra từ
  hình học được dẫn, nguồn không nêu). Dải bóng trên hình trụ: r·(1 − cos b), b tính sau khi bỏ thành phần của tia
  sáng dọc theo trục (cũng tự suy ra).
- Độ trượt của bóng bộ phận: khe hở chiều sâu × (thành phần ngang-dọc của tia sáng) / (thành phần hướng về người
  xem), chiều ra xa nguồn (tự suy ra từ hình học, nguồn không nêu). Trường hợp vành mũ là heuristic, not from source.
- Bóng đất: dài = h·cot(độ cao nguồn): 60° → 0.58 h; 45° → 1.0 h; 30° → 1.73 h. Vệt tiếp xúc 60–80%, bóng đổ 20–35%
  độ đục của một màu đất tối lạnh (heuristic, not from source).
- Dải lõi: khoảng 15–25% bề rộng mảng bóng (heuristic, not from source).
- Nguồn gần: cường độ theo 1/d² (xa gấp đôi còn 1/4; xa gấp 1.4 còn 1/2); 2–3 dải; nhuốm đủ tới khoảng 1 bề rộng
  nguồn, một nửa tới khoảng 2–3, mờ tới khoảng 5 (heuristic, not from source).
- Đốm bóng loáng trên quả cầu: lệch khỏi tâm về phía đèn khoảng 0.5 r khi đèn lệch 60° so với trục nhìn (điểm
  hướng thẳng về đèn ở 0.87 r) (tự suy ra từ hình học); bán kính đốm 0.12–0.2 r cho đồ bóng (heuristic, not from
  source). Đốm sáng ở mắt: cùng phía hai mắt (heuristic, not from source); cỡ 20–30% đường kính tròng cho lối dễ
  thương (heuristic, not from source).
- `char.py` (bản phim 3): hướng sáng **ba chiều**. `LIGHTS`: trăng góc 122° trong mặt phẳng hình, `front` 0.48;
  đèn ấm 35°, `front` 0.42 (`front` = thành phần của tia sáng hướng về người xem). `Light(w)` pha hai trạng thái;
  `Light.l2` là hai thành phần đầu của vectơ sáng đơn vị; `Light.cast_offset(gap) = −gap · l2 / max(front, 0.25)`.
- `terminator(pts, light, flat)` cho khối tròn (`pen.shape(..., round_=True)`): với mỗi điểm đường bao quay lưng với
  đèn (`a = −n·l2 > 0`, chỉ giữ dải liền dài nhất), mép bóng nằm ở tỉ lệ `rho = f / sqrt(a² + f²)` từ trọng tâm ra
  viền, `f = front + flat·(1 − front)`. Trên hình tròn đó là nửa elip của bước 4, rộng nhất `r·(1 − f)`. `flat` làm
  khối dẹt hơn quả cầu (tự đặt, không từ nguồn): mặt 0.62 (bóng rộng nhất ≈ 0.20 r, không chạm mắt), áo 0.15
  (≈ 0.44 r), mũ 0.2, găng / quả bông / quả châu 0 (≈ 0.52 r dưới trăng).
- Ống tay chân, khăn, viền lông, tóc: vẫn dùng `crescent` (dải dọc mép khuất), bề rộng `shade_w × (1 − front) / 0.5`.
  `shade_w`: tóc sau 0.14, khăn 0.10, ống tay 0.09, chân 0.07, ủng 0.08, viền lông 0.04–0.07.
- Bóng bộ phận đổ lên bộ phận: `pen.cast(blocker, receiver, gap, tên_chất_liệu)` = đường bao vật chắn trượt đi
  `cast_offset(gap)`, cắt theo vật nhận thu vào 0.022 (thư viện `shapely`), tô bằng tông bóng của vật nhận nên nhập
  làm một với bóng khối. Khe hở `GAPS` (đơn vị nhân vật, đầu rộng ≈ 1.7; số tự chọn, thử trên bảng nhân vật):
  đầu → khăn và áo 0.17; ống tay → áo 0.11; khăn → áo 0.06; gấu áo → chân 0.12; vành mũ → tóc mái 0.10; tóc mái →
  trán 0.035; cổ tay áo → găng 0.05. Thử 0.06 cho tóc mái → trán thì bóng phủ tới mày: quá tay.
- Tông bóng của da pha lại 38% màu sáng (`SOFT = {"skin": 0.38}`): tỉ lệ da sáng / da bóng 1.66 thay vì 2.3, mặt không
  tối sầm khi mảng bóng rộng (heuristic, not from source).
- Dưới vành mũ: bóng đổ theo hướng đèn (`× 0.82`) cộng một vệt tiếp xúc mảnh cố định (`shade("hair") × 0.74`).
- Đốm sáng ở mắt: lệch `0.042 · clip(2.5 · Lx, −1, 1)` về phía đèn chính, cùng phía hai mắt (trăng: trên-trái; đèn
  cây: trên-phải); đốm phụ nằm phía đối diện, dưới. Đốm bóng loáng của quả châu: `L.dir × 0.075` từ tâm (0.5 r).
- `xmas.py`, bóng trên tuyết (object `shadows`, độ sâu 8): `ground_shadow(polys, light)` chiếu mọi đường bao đã vẽ
  (`pen.sil`) xuống mặt tuyết: điểm cao h → `(x − h·Lx/Ly, GROUND + 0.02 + SHADOW_FLAT·h·Lz/Ly)`, `SHADOW_FLAT`
  0.16 (mặt tuyết nhìn gần ngang; số tự chọn), gộp thành một đa giác để không đậm gấp đôi. Trăng: trượt phải
  0.63 h, bóng cô bé, cây và hộp quà cùng hướng, `#7f8fcb`, độ đục `0.62·(1 − 0.75·w)`. Đèn cây: trượt trái 1.43 h,
  chỉ bóng cô bé, `#6f7ec4`, độ đục `0.70·w`. Hai bóng mờ chéo nhau khi đèn lên chứ không xoay. Rời đất: bóng tự
  tách khỏi chân (h tính từ mặt tuyết) và nhạt đi theo `k = 1/(1 + 0.5·y)`.
- Vệt tiếp xúc: hai elip 0.34 × 0.07 dưới hai bàn chân, `#5d6bb0`, độ đục 0.85, chỉ vẽ khi `y < 0.02`; dưới tán cây
  một elip 1.25 × 0.17, `#6f7ec4`, độ đục 0.75. Cả hai không theo hướng đèn.
- Chưa làm: bóng của cô bé đổ lên cây và ngược lại; dải lõi và tông thứ hai; bóng mềm dần theo khoảng cách; đèn cây
  là nguồn gần nhưng đang tính như nguồn xa (tia song song).
- Vũng sáng của cây trên tuyết: gradient toả tròn ba điểm dừng, key độ đục 0 ở khung 55 → 1 ở khung 72 (xem
  `relight-moon-night-to-warm-lamp`).

## Kiểm tra trước khi coi là xong
- [ ] Trên mỗi khối tròn lớn: mép bóng gặp đường bao ở hai đầu một đường kính vuông góc với hướng sáng; mảng bóng
      không phải một dải đều bám quanh đường bao.
- [ ] Trên tay chân thẳng: mép bóng thẳng và song song với trục chi.
- [ ] Mọi mảng bóng khối trên nhân vật và đạo cụ nằm cùng một phía (phía xa đèn chính).
- [ ] Với mỗi bóng đổ chỉ ra được vật chắn; bóng bắt đầu ngay chỗ hai khối chạm nhau; hướng của nó khớp với bóng
      khối.
- [ ] Dưới cằm có một mảng bóng thật trên cổ hoặc trên khăn; có bóng dưới gấu áo, cổ tay áo, giữa hai chân.
- [ ] Bóng trên đất dính vào chân khi đứng, tách ra và nhỏ nhạt đi khi nhảy; mọi vật đứng đổ bóng cùng hướng.
- [ ] Đổi đèn (trăng → đèn ấm): bóng khối đổi phía, bóng đất đổi hướng và chiều dài, vệt tiếp xúc giữ nguyên.
- [ ] Quanh nguồn gần phân biệt được ba thứ: cái phát sáng, cái được nó chiếu, cái vẫn ở trong bóng; ánh ấm không
      bọc sang mặt quay lưng với nguồn.
- [ ] Ảnh đen trắng thu nhỏ: các mảng bóng vẫn nối thành một hoạ tiết liền, mặt vẫn là tâm điểm.
- [ ] Đốm sáng ở hai mắt cùng phía và về phía đèn chính; đốm bóng loáng không nằm sát đường bao; len và vải không
      có đốm.

## Chỗ các nguồn nói khác nhau
- **Bóng bão hoà hơn hay kém hơn phần sáng.** Trong `doc:light-shadow-forms` đây là câu hỏi còn mở: chỉ một trang
  (một hướng dẫn pixel art) cho con số — đèn ấm: màu bóng xoay 15–25° về đỏ/tím, bão hoà +10–15%, độ sáng −15–20%;
  đèn lạnh: xoay 15–25° về lam/lục lam, bão hoà +5–10%, sáng −10–15%; trung tính: 5–10°, +5%, −20% — và phần chữ
  với bảng số của chính trang đó nói ngược nhau về chiều xoay dưới đèn ấm. Hai trang khác thì một bên tăng, một
  bên giảm bão hoà. Thẻ `sk:colour-warm-cool-contrast` chọn: họ bóng kém bão hoà hơn họ sáng nói chung, chừa một
  dải hẹp bão hoà hơn ngay mép bóng trên da và vật mỏng; thẻ `sk:colour-cel-shadow-one-tone` nói "lam hoặc tím tối,
  kém bão hoà". `char.LIGHTS` nhân từng kênh (bóng trăng 0.56, 0.55, 0.86) nên bóng của màu ấm kém bão hoà đi, bóng
  của màu lam bão hoà lên.
- **Hướng sáng hai chiều hay ba chiều.** Thẻ mép bóng đòi hướng 3D và cảnh báo: chỉ dùng hướng 2D thì bề rộng lưỡi
  liềm không đổi được khi đèn ra trước hay ra sau. `char.py` chỉ có góc 2D và bề rộng cố định theo bộ phận: khi đèn
  quay 130° → 35° bóng đổi phía nhưng không đổi bề rộng.
- **Bóng bộ phận lên bộ phận.** Nguồn coi bóng đầu trên cổ, tay trên thân là thứ buộc các bộ phận lại. `char.py`
  không có mảng nào như vậy (khăn che cổ; không có bóng tay trên áo, không có bóng dưới gấu áo); chỉ có dải bóng
  vành mũ trên tóc mái và nó không theo đèn. Không có vệt tiếp xúc nào trên người, chỉ có dưới bàn chân.
- **Bóng trên đất.** Theo công thức, trăng ở độ cao 50° (góc 130° trong mặt phẳng hình) cho bóng dài 0.84 chiều
  cao; đèn cây là nguồn gần và thấp nên bóng phải toả ra từ chân cây và rất dài. Mã vẽ một elip dài 0.3 → 0.5
  chiều cao: đúng chiều (ngắn lệch phải → dài sang trái, đậm hơn) nhưng không theo con số, và là một đốm bầu dục
  chứ không phải hình chiếu của dáng. Thẻ chê "cùng một đốm tròn dưới mọi nhân vật bất kể hướng sáng"; ở đây đốm
  có đổi theo đèn. Bóng cây thông thì không: elip nằm giữa gốc, trong khi thẻ đòi mọi bóng cùng một hướng.
- **Trăng nằm trong khung.** Trong `xmas.py` mặt trăng được vẽ trên trời phía sau nhân vật, gần như ngay trên đầu
  cô bé (tâm (−1.50, 1.50), nhân vật ở x −1.15), trong khi `char.LIGHTS` chiếu trăng như đèn chính từ trên-trái
  130° lên mặt trước. Theo thẻ `sk:light-below-and-behind-directions`, nguồn ở sau lưng thì mặt hướng về người xem
  thuộc họ bóng và bóng đất chạy về phía người xem. Mã theo quy ước "đèn chính lệch bên" cho dễ đọc mặt; ghi nhận
  là lệch khỏi hình học của chính cảnh.
- **Độ đục của bóng đất.** Số gợi ý 60–80% / 20–35% tính trên một màu đất **tối**; mã dùng màu sáng hơn (`#8090cc`,
  `#5d6bb0`) với độ đục cao (0.70–0.85): không so trực tiếp được, phải đo value trên khung đã render.
- **Đốm sáng ở mắt.** Quy tắc "cùng phía ở hai mắt" là suy luận của người đọc từ hình học phản xạ, các trang được
  đọc không nói thẳng. Mã đặt đốm ở trên-phải trong mọi trạng thái: hợp với đèn ấm (35°), ngược phía với trăng
  (130°, trên-trái) ở nửa đầu cảnh.
- **Đèn ven trong tranh phẳng.** Hình học cho đèn ven là lưỡi liềm sáng mảnh ở phía nguồn khi nguồn ở sau; cách
  vẽ quy ước trong hoạt hình 2D phẳng còn là câu hỏi mở của `doc:light-shadow-forms`. `char.Pen.shape(rim=...)` vẽ
  lưỡi liềm lam nhạt ở mép phía trăng, bên trong vùng bóng.
- **Mép mềm.** Nguồn: nguồn có bề rộng thì bóng sắc ở gần vật chắn, mềm dần khi xa. Lối cel của `studio` giữ mọi
  mép cứng (kể cả bóng đất), đúng với lựa chọn "cel phẳng" của thẻ nhưng bỏ qua quy tắc mềm dần.
- **Không có số trong nguồn:** bề rộng dải lõi, bán kính các dải của nguồn gần, cỡ đốm bóng loáng, cỡ đốm sáng mắt,
  bề rộng vệt tiếp xúc; công thức bề rộng lưỡi liềm và độ trượt bóng là người ghi chép tự suy ra.
