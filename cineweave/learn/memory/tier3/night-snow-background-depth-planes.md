---
id: night-snow-background-depth-planes
title: Nền đêm tuyết theo các lớp sâu - trời, đồi, thông, nhà, mặt tuyết, và thị sai với máy quay trực giao
area: scene
uses: [sk:scene-value-grouping-thumbnail, sk:scene-three-plane-layering-overlap, sk:scene-horizon-at-eye-level, sk:scene-figure-scale-on-ground-plane, sk:scene-perspective-one-or-two-point, sk:scene-atmospheric-perspective-per-plane, sk:scene-night-sky-gradient-stars-moon, sk:scene-hills-overlapping-silhouettes, sk:scene-pine-tree-tiers, sk:scene-small-house-box-and-roof, sk:scene-snow-ground-values, sk:scene-ground-contact-shadow, sk:scene-background-subordinate-to-character, sk:scene-tangent-check-pass, sk:scene-parallax-layer-speeds, sk:scene-ortho-camera-manual-parallax-overscan, sk:colour-hold-by-depth-and-effect, sk:gp-gradient-fill-color-ramp, sk:gp-glow-and-blur-effects, sk:gp-layer-stack-order-2d-layers, sk:gp-object-transform-keyframes, co:aerial-perspective, co:horizon-line-eye-level, co:ground-plane, co:value-massing, co:tangent, co:contact-shadow, co:motion-parallax, co:parallax-factor, co:overscan, co:multiplane-camera]
status: draft
---
## Khi nào dùng
Dựng phần nền của một cảnh ngoài trời đêm có tuyết: trời chuyển sắc có trăng sao, vài dải đồi, rặng thông, một căn
nhà nhỏ sáng đèn, mặt tuyết nhân vật đứng lên, ụ tuyết tiền cảnh — sao cho có chiều sâu mà nhân vật vẫn là thứ
được đọc trước. Khung hình và máy quay đã chốt ở `camera-plan-vertical-short-shot`; dàn cảnh nhân vật ở
`stage-vertical-9x16-shot`; bảng màu cả đoạn ở `colour-script-short-piece-values-first`; sao nhấp nháy và tuyết
rơi ở `fx-ambient-loops-stars-lights-snow`; bóng đổ theo hướng sáng ở `shadows-follow-light-form-cast-ground`.

## Các bước
**Lên kế hoạch**
1. Rút cảnh về vài mảng lớn (trời, đất xa, mặt đất, vật đứng: cây và nhà, bóng dáng nhân vật) và gán cho mỗi mảng
   một trong 3–4 nhóm sáng tối. Ngoại lệ của đêm tuyết: trời tối, mặt tuyết và mặt trăng là vùng sáng. Vẽ hai ba
   bản nhỏ xíu rồi chọn bản mà chỗ nhảy sáng tối lớn nhất nằm ở nhân vật. (sk:scene-value-grouping-thumbnail,
   co:value-massing)
2. Chia ba lớp: hậu cảnh (trời, đồi xa, rặng cây xa), trung cảnh (mặt phẳng nhân vật đứng và diễn, tương phản cao
   nhất), tiền cảnh (một hai mảng lớn sát máy quay, ở mép khung, không cắt ngang nhân vật). Máy quay có di chuyển
   thì 4–6 lớp. (sk:scene-three-plane-layering-overlap)
3. Lớp nào cũng che một phần lớp sau nó: mép đồi, nhóm cây, mái nhà đều cắt ngang một thứ ở xa hơn; vật càng xa
   càng nhỏ, càng cao lên phía chân trời, càng ít chi tiết. (sk:scene-three-plane-layering-overlap)
4. Chốt một đường chân trời cho cả cảnh theo độ cao mắt của máy quay (nó tồn tại cả khi đồi che mất); đường đỉnh
   đồi là địa hình, không phải chân trời. (sk:scene-horizon-at-eye-level, co:horizon-line-eye-level)
5. Đặt mọi vật bằng điểm chân trên mặt đất: thấp trong khung là gần, sát chân trời là xa; chiều cao trên hình =
   chiều cao vật mẫu × (khoảng chân-tới-chân-trời của vật mới / của vật mẫu). (sk:scene-figure-scale-on-ground-plane,
   co:ground-plane)
6. Chọn một lối phối cảnh và giữ: kiểu truyện tranh phẳng (hình chính diện, nhỏ dần và cao dần theo khoảng cách)
   hoặc một/hai điểm tụ trên đường chân trời. Không trộn nhà phối cảnh thật với cảnh phẳng.
   (sk:scene-perspective-one-or-two-point)

**Vẽ từ sau ra trước**
7. Trời: gradient dọc toàn màu lam tối, tối nhất ở đỉnh, sáng hơn về phía chân trời, nhiều điểm dừng để không
   lộ bậc; không dùng đen tuyệt đối. (sk:scene-night-sky-gradient-stars-moon, sk:gp-gradient-fill-color-ramp)
8. Trăng: dựng quầng trước (mềm, nhạt dần ra ngoài), đĩa trăng mép sắc nằm trên quầng; object riêng có Glow.
   (sk:scene-night-sky-gradient-stars-moon, sk:gp-glow-and-blur-effects)
9. Sao vẽ sau cùng, trên lớp riêng nằm sau trăng và sau đồi: đa số chấm rất nhỏ và mờ, ít chấm vừa, rất ít chấm
   sáng; gom cụm ba bốn ngôi, chừa khoảng trống; thưa và mờ đi ở gần chân trời và gần quầng trăng.
   (sk:scene-night-sky-gradient-stars-moon)
10. Đồi: 2–4 dải, mỗi dải một hình kín mép trên cong mềm, dải nào cũng che dải sau, đỉnh lệch nhau, nhịp không
    đều. Dải ngay sau nhân vật để trống chi tiết, mép trên của nó không cắt qua đầu hay cổ nhân vật.
    (sk:scene-hills-overlapping-silhouettes)
11. Màu từng lớp theo không khí: chọn màu không khí là màu trời sát chân trời; mỗi lớp chỉ hai màu (sáng, bóng);
    lùi một lớp thì màu bóng kéo mạnh về màu không khí, màu sáng kéo ít, bão hoà giảm, khoảng cách sáng–bóng hẹp
    lại; lớp xa nhất gần bằng value của trời. Trên tuyết ban đêm, dải xa tối và lam hơn dải gần nhưng vẫn gần màu
    trời hơn. (sk:scene-atmospheric-perspective-per-plane, sk:scene-hills-overlapping-silhouettes,
    co:aerial-perspective)
12. Thông: tầng lá xếp dọc trục, hẹp ở ngọn, rộng dần, mép dưới rủ và lởm chởm; phá đối xứng (lệch trái phải, bề
    rộng và khoảng cách tầng khác nhau). Thông gần: ba value, thấy rõ tầng; thông giữa: ít tầng, hai value; thông
    xa: một hình phẳng kiểu tam giác mang màu của lớp xa. Trồng thành nhóm cao thấp chồng nhau, có khoảng trống.
    (sk:scene-pine-tree-tiers)
13. Nhà: đặt đường chân nhà ở độ sâu đã chọn rồi lấy cỡ theo thước nhân vật (cửa cao hơn người lớn một chút ở độ
    sâu đó); vẽ hộp tường trước, mái là mặt dốc có mái hiên chìa ra; ít cửa. Tường thuộc nhóm tối, mái phủ tuyết
    thuộc nhóm sáng nhất. (sk:scene-small-house-box-and-roof, sk:scene-figure-scale-on-ground-plane)
14. Cửa sổ sáng đèn: màu ấm có quầng nhỏ, là nốt ấm bão hoà duy nhất của nền, đặt xa bóng dáng nhân vật.
    (sk:scene-small-house-box-and-roof, sk:gp-glow-and-blur-effects)
15. Mặt tuyết: phần sáng thấp hơn trắng tuyệt đối một bậc và nhuốm màu ánh sáng (lam nhạt dưới trăng); phần bóng là
    value trung bình cao, nhuốm màu trời (lam tới lam tím, hơi xám). Dựng bằng vài đường ụ tuyết chồng nhau: sống
    ụ sắc trên nền ụ sau, bóng mép mềm ở phía khuất sáng. Trắng gần tuyệt đối để dành cho vài điểm sáng trên sống
    ụ. (sk:scene-snow-ground-values, sk:gp-gradient-fill-color-ramp)
16. Thêm vài nét tối nhỏ cho có tỉ lệ (dấu chân, gợn tuyết); phủ tuyết dày lên mái và mặt trên cành, mỗi mảng có
    mặt dưới màu lạnh. (sk:scene-snow-ground-values)
17. Neo mọi vật đứng xuống đất, cùng một hướng sáng: vệt bóng tiếp xúc nhỏ, đậm, mép cứng ngay dưới chân hoặc chân
    tường; bóng đổ lớn hơn chỉ ra xa nguồn sáng, nhạt và mềm dần; màu là bản tối và lạnh hơn của mặt đất, không
    xám không đen. (sk:scene-ground-contact-shadow, co:contact-shadow)
18. Tiền cảnh: một hai ụ tuyết lớn, tối hơn hoặc nét đậm hơn, neo đáy khung. (sk:scene-three-plane-layering-overlap)
19. Nét của nền: vật xa dùng nét ngả về màu không khí và sáng hơn, càng xa càng nhạt hoặc bỏ nét; chỉ dải gần nhất
    có nét đậm. Hai mảng tô đã khác value rõ thì bỏ nét giữa chúng. (sk:colour-hold-by-depth-and-effect,
    sk:scene-hills-overlapping-silhouettes)

**Nền phải lùi sau nhân vật**
20. Quyết quan hệ sáng tối trước (nhân vật sáng trên nền tối hơn, hoặc ngược lại) và giữ suốt vùng nhân vật đi
    qua; dải sáng tối bên trong nền hẹp hơn bên trong nhân vật; màu bão hoà nhất khung thuộc về nhân vật hoặc đạo
    cụ; chi tiết và hoạ tiết dồn về mép khung và nền gần. (sk:scene-background-subordinate-to-character)
21. Soát tiếp tuyến trên từng dáng giữ lâu: đường đồi không đi đúng qua cổ, đỉnh đầu, đường mắt, eo, bàn chân;
    không thân cây, nóc nhà nào mọc lên từ đỉnh đầu; không thứ gì quan trọng vừa chạm mép khung hoặc bị mép khung
    cắt đôi. Sửa bằng cách dời một thứ cho chồng hẳn hoặc hở hẳn. (sk:scene-tangent-check-pass, co:tangent)

**Thị sai khi máy quay di chuyển**
22. Máy quay trực giao: độ sâu chỉ quyết định thứ tự che, không tự sinh thị sai. Mỗi lớp một object ở một độ sâu
    riêng theo thứ tự xa → gần. (sk:scene-ortho-camera-manual-parallax-overscan, sk:gp-layer-stack-order-2d-layers)
23. Gán hệ số cho mỗi lớp = khoảng cách mặt phẳng nhân vật / khoảng cách lớp: lớp nhân vật 1, xa gấp đôi 0.5,
    trước nhân vật thì lớn hơn 1; trời, trăng, sao hệ số 0. Giãn các hệ số xa nhau.
    (sk:scene-parallax-layer-speeds, co:parallax-factor, co:motion-parallax)
24. Đặt key từng lớp: máy quay đứng yên thì mỗi lớp dịch −(quãng lia × hệ số); máy quay chạy thì mỗi lớp dịch
    +(quãng lia × (1 − hệ số)). Mọi lớp cùng một đường cong hãm và cùng khung key.
    (sk:scene-ortho-camera-manual-parallax-overscan, sk:scene-parallax-layer-speeds,
    sk:gp-object-transform-keyframes, co:multiplane-camera)
25. Trước khi vẽ, tính bề rộng từng lớp cho đủ quãng nó trượt, rồi render khung đầu và khung cuối, xem cả hai mép
    của mọi lớp. Khi máy quay tiến vào: lớp gần phóng to nhiều hơn lớp xa, trăng và trời không phóng.
    (sk:scene-ortho-camera-manual-parallax-overscan, sk:scene-parallax-layer-speeds, co:overscan)

## Tham số khi vẽ bằng mã
- Số lớp: tối thiểu 3; 3–4 là đủ, quá 4–6 không thêm được gì. Bộ hệ số mẫu: 0.2 / 0.5 / 1.0 / 1.8 (bốn lớp) và
  0.15 / 0.3 / 0.6 / 1.0 / 1.5 (năm lớp), 1.0 là mặt phẳng nhân vật.
- Bề rộng lớp = bề rộng khung + |quãng lia × hệ số| + lề; lề 5–10% bề rộng khung (heuristic, not from source).
- Pha màu theo không khí, mỗi lớp lùi: màu bóng 25–35% về màu trời sát chân trời, màu sáng 10–15% (heuristic, not
  from source).
- Mắt máy quay: người lớn đứng khoảng 160 cm, ngồi khoảng 120 cm. Tỉ lệ cao: trẻ sáu tuổi 2/3, trẻ nhỏ 1/2, người
  lớn ngồi 3/4 người lớn đứng. Gấp đôi khoảng cách thì chiều cao còn một nửa.
- Nền lùi sau nhân vật: dải value trong nền ≤ một nửa dải trong nhân vật; bão hoà nền 60–80% của nhân vật
  (heuristic, not from source).
- Tiếp tuyến: hở dưới khoảng 2 bề rộng nét coi là chạm; đã chồng thì chồng ít nhất khoảng 5% bề rộng hình nhỏ hơn
  (heuristic, not from source); hai mép có thể chạy song song thì lệch nhau ít nhất 45°.
- Bóng trên đất: bóng tiếp xúc 60–80%, bóng đổ 20–35% độ đục của một màu đất tối và lạnh (heuristic, not from
  source).
- Tuyết: ngày — sáng `#f2f5fb`, bóng `#b9c6e8`; đêm trăng — sáng `#dbe4fb`, bóng `#8f9fd6` (heuristic, not from
  source).
- Thông: đáy rộng 0.5–0.7 chiều cao; 4–6 tầng cho cây gần, 2–3 cho cây giữa; lệch bề rộng tầng 10–20% (heuristic,
  not from source). Sao: khoảng 50% rất nhỏ, 35% nhỏ, 15% lớn hơn, độ đục 0.4–1.0 (heuristic, not from source).
- Cửa nhà cao khoảng 2 m, tức chừng 1.15 lần một người 1.75 m ở cùng độ sâu (heuristic, not from source).
- `xmas.build_background` — độ sâu object (số lớn = xa): trời 30, sao 29.5, trăng 29, đồi + rặng thông xa + nhà 20
  (cửa sổ 19), tuyết xa 15, mặt tuyết 10, vũng sáng 9, bóng đổ 8, cây thông 5, đèn 4, tuyết giữa 3, tuyết bung 1,
  nhân vật 0, tuyết gần −5, ụ tuyết tiền cảnh −8.
- Màu và độ sáng L* (tính từ mã hex): trời `#4a61a8` (43, sát chân trời) → `#2b3d7c` (28) → `#161f4d` (14) →
  `#0b1030` (6, đỉnh); đồi xa `#5f75b8` (50); rặng thông xa `#33477f` (31); đồi gần `#93a6dc` (68); mặt tuyết
  gradient `#8f9fd6` → `#b9c6ee` → `#dbe4fb` (66 → 91); dấu chân `#9aaade`; ụ tiền cảnh `#a3b0e3` (72) và `#8696d2`
  (63); tường nhà `#4a3f6a` (30), mái tuyết `#e3e9fb` (92), cửa sổ `#ffd27a` (86) có glow `#ffb648` cỡ 0.28.
- Trăng: tâm (−1.50, 1.50), bán kính 0.62, `#fbf3cf`, glow `#cfd8ff` cỡ 0.9 độ đục 0.55. Sao: 70 ngôi, bán kính
  0.018 / 0.025 / 0.04 với xác suất 0.5 / 0.35 / 0.15, độ sáng gốc 0.4–1.0, vị trí rải đều ngẫu nhiên.
- Đồi: 2 dải (xa, gần) trên cùng một layer; 17 cây thông xa là tam giác phẳng cao 0.5–1.0, lệch ngang ±0.15. Cây
  thông chính: cao 4.7, 4 tầng, nửa bề rộng đáy 0.31 × chiều cao (đáy rộng 0.62 chiều cao), tầng đối xứng qua trục.
- Nhà: nhìn chính diện, tường 1.24 × 0.62 tại (−2.25, −3.30), cửa 0.24 × 0.36, hai cửa sổ 0.22 × 0.24, ống khói;
  nét viền `#27305c` bán kính 0.014 (nhạt và mảnh hơn mực nhân vật `#3a2030`).
- Thị sai: `xmas.py` không có. Cú tiến vào ở khung 68–128 chỉ đổi `ortho_scale` (rộng 5.9 → 5.6) và tâm khung, nên
  mọi lớp — kể cả trăng, sao, trời — cùng phóng 5.4% và cùng trượt.

## Kiểm tra trước khi coi là xong
- [ ] Ảnh xám thu nhỏ còn khoảng 300 px: đếm được 3–4 nhóm sáng tối; chỗ nhảy sáng tối lớn nhất nằm ở nhân vật.
- [ ] Mỗi lớp che một phần lớp sau nó; không có hai lớp chỉ chạm mép nhau.
- [ ] Trời sáng nhất ở sát chân trời, không có vùng đen tuyệt đối, không thấy bậc màu.
- [ ] Không ngôi sao nào nằm trước trăng hay trước đồi; sao không xếp thành hàng hay lưới.
- [ ] Đo value: dải đồi xa nằm gần value của trời sát chân trời hơn dải gần; rặng cây xa không sắc và không tối
      bằng cây gần.
- [ ] Cửa nhà so với nhân vật quy về cùng độ sâu: cửa cao hơn một người lớn một chút; chân tường có vệt tiếp xúc.
- [ ] Mặt tuyết không có mảng lớn trắng tuyệt đối; bóng trên tuyết màu lam hơi xám, mọi bóng đổ cùng một hướng.
- [ ] Dưới mỗi bàn chân và gốc cây có vệt tiếp xúc đậm; không hình nào ở gần che mất chỗ chân chạm đất.
- [ ] Ở từng dáng giữ lâu: không đường đồi nào đi qua cổ, đường mắt, eo, bàn chân; không có rặng cây hay vật sáng
      ngay sau đầu; không có vật quan trọng bị mép khung cắt đôi — kiểm cả khung đầu lẫn khung cuối của cú máy.
- [ ] Màu bão hoà nhất và chỗ tương phản cao nhất của khung không nằm trong nền.
- [ ] Có lia máy: so khung đầu và khung cuối — lớp gần trượt nhiều hơn lớp xa, trăng đứng yên trong khung, không
      mép lớp nào lọt vào khung.

## Chỗ các nguồn nói khác nhau
- **Thứ tự sáng tối của đêm tuyết.** `doc:backgrounds-depth-parallax`: ban ngày vật càng xa càng sáng dần về màu
  trời; trên tuyết ban đêm thì dải xa lại tối và lam hơn dải gần. Hai quy tắc ngược chiều về value nhưng cùng một
  nguyên tắc (xa thì tiến về màu trời). Mã theo ngoại lệ đêm: L* 91 (tuyết gần) → 68 → 50 → 43 (trời).
- **Rặng thông xa.** Thẻ nói thông xa mang màu của lớp xa, không tối và sắc như cây gần. Trong mã, rặng thông xa
  `#33477f` (L* 31) tối hơn cả dải đồi nó đứng (50) và trời sau nó (43), mép sắc — đọc được như bóng cây ngược
  sáng, nhưng lệch khỏi quy tắc lớp xa.
- **Sao.** Nguồn: gom cụm ba bốn ngôi, thưa dần gần chân trời và gần trăng. `xmas.py` rải đều ngẫu nhiên, không gom
  cụm, không làm thưa; tỉ lệ cỡ và độ sáng thì đúng theo số gợi ý (số đó là heuristic, not from source).
- **Thông đối xứng.** Nguồn cảnh báo cây đối xứng gương, tầng cách đều trông như con dấu thiệp mừng. Cây thông
  chính trong mã đối xứng qua trục và tầng cách đều (đây là cây trang trí, đạo cụ của cảnh; ghi nhận là lệch).
- **Thị sai và cú tiến máy.** Nguồn: khi tiến vào, lớp gần phóng nhiều hơn lớp xa, trăng và trời không phóng. Mã
  phóng đều mọi lớp qua `ortho_scale` (5.4% trong 60 khung), không lớp nào có key riêng.
- **Mép khung và căn nhà.** Tính từ toạ độ trong mã (chưa soát trên khung render): mép trái khung ở x = −2.62 lúc
  đầu và −2.35 lúc cuối, nên cửa sổ trái (x −2.76…−2.54) bị mép cắt ngang ở khung 1, và cuối cú máy mép khung đi
  qua cửa ra vào (−2.37…−2.13), nhà chỉ còn thấy khoảng 58%. Thẻ `sk:scene-tangent-check-pass` coi đó là lỗi.
- **Đường đồi và đầu nhân vật.** Cũng tính từ toạ độ: đỉnh dải đồi xa ở chỗ nhân vật đứng (y ≈ −2.4) rơi vào giữa
  đường mắt và cằm, rặng thông xa nằm ngay sau đầu và mũ; đỉnh dải đồi gần (y ≈ −3.8) cắt ngang vạt áo gần hông.
  Thẻ đồi yêu cầu mép dải không cắt đầu, cổ và để trống sau nhân vật.
- **Bóng cây.** Bóng của nhân vật trong mã có hướng và đổi theo đèn; bóng cây thông là một elip 1.7 × 0.24 nằm
  ngay dưới gốc, không chỉ hướng nào. Thẻ yêu cầu mọi vật đứng đổ bóng cùng hướng từ cùng một nguồn.
- **Không có số trong nguồn:** lượng pha màu theo lớp, tỉ lệ sao, tỉ lệ thông, độ đục bóng, mã màu tuyết, lề bề
  rộng lớp, tỉ lệ cửa — đều là số gợi ý của người đọc, đã ghi nhãn.
