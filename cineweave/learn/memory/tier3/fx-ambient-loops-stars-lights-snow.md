---
id: fx-ambient-loops-stars-lights-snow
title: Hiệu ứng nền lặp vòng - sao nhấp nháy, đèn dây, tuyết rơi theo lớp sâu, khép vòng và làm lệch pha
area: animation
uses: [sk:fx-loop-closure, sk:fx-desync-instances, sk:fx-star-twinkle, sk:scene-night-sky-gradient-stars-moon, sk:fx-fairy-lights-patterns, sk:fx-glow-core-halo, sk:gp-glow-and-blur-effects, sk:fx-snow-depth-layers, sk:scene-falling-snow-depth-tiers, sk:fx-snow-wrap-loop, sk:fx-candle-flame-flicker, sk:fx-chimney-smoke-stream, sk:fx-fire-cycle-bubble-guide, sk:anim-timing-ones-twos-threes, sk:gp-time-offset-loops-and-pose-switching, sk:gp-frames-api-retime-reuse-tag, sk:scene-parallax-layer-speeds, co:one-shot-vs-loop, co:phase-offset, co:wrap-around-loop, co:scintillation, co:chase-sequence, co:bloom, co:time-offset]
status: practiced
---
## Khi nào dùng
Những thứ chuyển động suốt cảnh mà không gắn với khung sự kiện nào: bầu trời sao nhấp nháy, dây đèn trên cây
thông, tuyết rơi trước và sau nhân vật, ngọn nến, cột khói ống khói. Mỗi thứ là một vòng ngắn được nhân ra nhiều
bản; việc chính là (a) khép vòng không lộ mối nối và (b) làm các bản lệch nhau để không thấy cả đám cùng đập một
nhịp. Hiệu ứng nổ một lần thuộc `fx-one-shot-three-beat-sparkle-puff`; nền tĩnh thuộc
`night-snow-background-depth-planes`.

## Các bước
**Quyết định trước**
1. Cảnh có phải lặp lại (video chạy vòng) không? Nếu có, lấy độ dài vòng N của cả cảnh làm mốc: mọi chu kỳ bên
   trong phải chia hết N. Nếu cảnh chỉ chạy một lần thì chu kỳ tuỳ ý, nhưng từng bản vẫn phải tự khép vòng.
   (sk:fx-loop-closure, sk:fx-desync-instances, co:one-shot-vs-loop)
2. Viết mỗi hiệu ứng thành hàm của số khung, không giữ trạng thái: vị trí, cỡ, độ sáng tính thẳng từ f, pha và
   chu kỳ của từng bản. (suy ra) — cách `xmas.py` làm (`draw_stars`, `bulb_radius`, `add_snow`).
3. Mọi số ngẫu nhiên (vị trí, pha, chu kỳ, cỡ) rút từ một bộ sinh có hạt giống cố định để lần render nào cũng
   giống nhau. (sk:fx-desync-instances)
4. Nhịp phơi: vòng nền (lửa, khói, tia lấp lánh đứng yên) on twos; thứ trượt đều (tuyết rơi, thứ đi theo máy
   quay) on ones. (sk:anim-timing-ones-twos-threes)

**Khép vòng**
5. Không để hình cuối trùng hình đầu: khung sau khung cuối chính là khung 1. Với giá trị đặt key (độ đục, cỡ) thì
   key đầu và key cuối cùng giá trị, key cuối nằm ở khung N + 1 và chỉ phát tới khung N. (sk:fx-loop-closure)
6. Khớp cả tốc độ ở mối nối, không chỉ hình: bước dịch từ hình cuối sang hình đầu bằng các bước lân cận; không hãm
   vào khung cuối của một chuyển động đều. (sk:fx-loop-closure)
7. Không cho vòng "lớn dần": không thứ gì kết thúc to hơn, cao hơn hay sáng hơn lúc bắt đầu. (sk:fx-loop-closure)
8. Vòng vẽ tay (lửa, khói): vẽ một lần trên các key liền nhau rồi lặp bằng modifier Time Offset, hoặc chép key
   dùng chung một drawing; mỗi bản một Frame Offset khác. (sk:gp-time-offset-loops-and-pose-switching,
   sk:gp-frames-api-retime-reuse-tag, co:time-offset)

**Làm lệch các bản**
9. Mỗi bản bắt đầu ở một điểm khác trong chu kỳ của nó (pha từ 0 tới một chu kỳ) để khung 1 đã đầy sẵn.
   (sk:fx-desync-instances, co:phase-offset)
10. Chu kỳ mỗi bản lấy trong một khoảng, không dùng chung một số. (sk:fx-desync-instances)
11. Chồng hai chu kỳ khác độ dài lên cùng một bản (ví dụ cỡ và độ sáng) để tổ hợp hiếm khi lặp lại.
    (sk:fx-desync-instances)
12. Đổi cỡ, góc xoay, lật gương, vị trí theo từng bản; trong cùng một lớp sâu thì giữ độ lệch tốc độ nhỏ, nếu
    không sẽ mất cảm giác lớp. (sk:fx-desync-instances)

**Sao nhấp nháy**
13. Rải nhiều chấm nhỏ, vài cỡ, đa số rất nhỏ; gom thành cụm ba bốn ngôi và để khoảng trống; thưa và mờ dần ở gần
    chân trời và gần quầng trăng. (sk:fx-star-twinkle, sk:scene-night-sky-gradient-stars-moon)
14. Mỗi sao: độ sáng đi lên xuống giữa mức đầy và mức thấp, cỡ thay đổi ít, mỗi sao một chu kỳ và pha riêng; cỡ
    và độ sáng chạy hai chu kỳ khác nhau. (sk:fx-star-twinkle, co:scintillation)
15. Sao thấp gần chân trời nháy mạnh hơn sao trên cao; mặt trăng đứng yên. Chỉ vài sao sáng nhất có quầng hoặc tia
    bốn cánh. (sk:fx-star-twinkle)

**Đèn dây**
16. Gán cho mỗi bóng một số kênh (chỉ số bóng chia lấy dư cho số kênh) rồi chọn kiểu: chạy đuổi (mỗi lúc một
    kênh), bật dồn (bật dần rồi giữ, đủ thì tắt hết làm lại), chạy đi rồi chạy về, hoặc nháy rời (mỗi bóng một bộ
    hẹn giờ chậm, trôi lệch nhau). (sk:fx-fairy-lights-patterns, co:chase-sequence)
17. Tắt bật gắt thì dùng nội suy kiểu giữ (hold); muốn "sáng dần" thì một dốc ngắn. Quầng và lõi của một bóng ăn
    theo cùng một giá trị bật/tắt. (sk:fx-fairy-lights-patterns)
18. Bóng đang sáng: lõi trắng hoặc gần trắng, màu nằm ở quầng; nhiều bóng nhỏ thì quầng hẹp và mạnh. Gom mọi bóng
    đang sáng vào một object có Glow. (sk:fx-glow-core-halo, sk:gp-glow-and-blur-effects, co:bloom)

**Tuyết rơi theo lớp sâu**
19. Ba lớp, mỗi lớp một object: xa (sau trung cảnh), giữa (quanh nhân vật), gần (trước nhân vật).
    (sk:fx-snow-depth-layers, sk:scene-falling-snow-depth-tiers)
20. Cỡ, độ đục và tốc độ rơi cùng tăng từ xa tới gần; lớp xa nhiều bông nhất, lớp gần ít nhất; lớp gần có thể làm
    mềm mép, lớp xa là chấm sắc. (sk:fx-snow-depth-layers, sk:scene-falling-snow-depth-tiers)
21. Mỗi bông lắc ngang nhẹ theo pha riêng, bông gần lắc rộng hơn (biên độ tỉ lệ với cỡ bông); gió là một vận tốc
    ngang chung cho cả lớp. (sk:fx-snow-depth-layers, sk:scene-falling-snow-depth-tiers)
22. Rơi tốc độ đều. Đường rơi cao hơn khung: chiều cao khung cộng một lề lớn hơn bông to nhất, vị trí tính theo
    phép chia lấy dư trên đường rơi, mỗi bông bắt đầu ở một phần khác của đường nên khung 1 đã đầy.
    (sk:fx-snow-wrap-loop, co:wrap-around-loop)
23. Nếu cảnh lặp N khung: chọn tốc độ để mỗi bông đi trọn một số nguyên lượt trong N khung và lắc trọn một số
    nguyên nhịp. (sk:fx-snow-wrap-loop)
24. Máy quay lia thì mỗi lớp tuyết nhận hệ số thị sai của độ sâu của nó. Giữ bông lớp gần khỏi mặt nhân vật ở
    các dáng giữ lâu, hoặc hạ độ đục. (sk:scene-falling-snow-depth-tiers, sk:scene-parallax-layer-speeds)

**Nến, lửa, khói (tuỳ chọn)**
25. Ngọn nến: hình giọt nước, đáy gần như không đổi bề rộng, chỉ đầu ngọn nghiêng; ít nhất ba hình, giữ mỗi hình
    dài ngắn lệch nhau; hình lõi sáng bên trong động ít hơn đường bao. (sk:fx-candle-flame-flicker)
26. Lửa lớn: theo một "bong bóng" dâng từ đáy, phình, tách ra rồi co mất; đáy cố định và không lớn quá hình đầu.
    (sk:fx-fire-cycle-bubble-guide)
27. Cột khói: một vòng "một cụm khói sinh ra nhỏ, bay lên, lớn dần, mỏng tới hết", nhân nhiều bản trên cùng đường
    đi, giờ bắt đầu lệch nhau vài khung; đời một cụm bằng số nguyên lần khoảng lệch thì dòng khói tự khép vòng.
    (sk:fx-chimney-smoke-stream)

## Tham số khi vẽ bằng mã
- Vòng nền thường dài 1–4 s. Kiểm vòng: phát lặp khoảng 30 s và bước từng khung qua mối nối.
- Lệch pha: 0 tới một chu kỳ; hai chu kỳ chồng ví dụ 5 s (cỡ) với 2 s (độ đục); lệch tốc độ trong một lớp
  ×0.85–1.15; các cụm khói cách nhau 4–5 khung.
- Sao: cỡ ×1.0–1.5; độ đục 1.0 xuống 0.1 (bản dịu: 100% xuống khoảng 23%); chu kỳ 1–5 s mỗi sao; dưới 1 s đọc
  thành đèn chớp. Tỉ lệ cỡ chừng 50% rất nhỏ, 35% nhỏ, 15% lớn hơn, độ đục gốc 0.4–1.0 (heuristic, not from source).
- Đèn dây: 3–4 kênh cho kiểu chạy đuổi (2 kênh chỉ đọc thành nhấp nháy); mặc định ấm cúng 4 kênh, 12 khung mỗi
  bước, vòng 48 khung (heuristic, not from source). Nhịp thở của quầng: cỡ 100% → 105% rồi về.
- Quầng: 3 lớp lồng nhau, lớp ngoài khoảng 50%, pha Add hoặc Screen; bán kính 1 : 2 : 4 (heuristic, not from source).
- Tuyết, từ xa tới gần: cỡ 3 : 5 : 8 (khoảng 1 : 1.7 : 2.7); độ đục 0.6 / 0.85 / 1.0; thời gian rơi hết một chiều
  cao khung 15 / 10.5 / 7.5 s (tốc độ 1 : 1.4 : 2); chu kỳ lắc 4.2 / 3.4 / 2.7 s; biên độ lắc khoảng 1.6 bề rộng
  bông mỗi bên; mờ vào trong 10% đầu đường rơi, mờ ra sau 88%; số nguyên lượt: tốc độ = k · đường rơi / N với
  k = 1, 2, 3 theo lớp (heuristic, not from source).
- Nến: 3 hình tối thiểu, 4 (trái, giữa, phải, giữa) hoặc 6 khi thêm cao thấp; mỗi hình giữ 2–3 khung không đều
  (heuristic, not from source); quầng đổi cỡ khoảng 5% theo ngọn lửa (heuristic, not from source). Lửa lớn: 8–12
  hình on twos. Khói: đời một cụm 48 khung, 8 khung một cụm mới, 6 cụm cùng sống, on twos (heuristic, not from
  source).
- `xmas.py`, sao (`STAR_FX`, `draw_stars`): 70 sao; chu kỳ sáng chọn trong [24, 36, 48, 72, 96] khung (1–4 s), pha
  0–1, chu kỳ cỡ chọn trong [36, 60, 84]; biên độ `amp = 0.45·(1 − 0.5·clamp((y − 1)/6))`, tức sao thấp sáng
  0.1–1.0 lần mức gốc, sao cao 0.55–1.0; cỡ ×1.0–1.25; sao lớn vẽ thành tia bốn cánh. Vẽ lại theo danh sách khung
  của nhân vật (on twos, on ones lúc nhanh).
- `xmas.py`, đèn cây: 18 bóng (3 + 4 + 5 + 6); `bulb_on_frame(i) = 57 + ceil(20·(i + 0.5)/18)` — bật dồn từ ngọn
  xuống gốc trong 20 khung rồi **sáng luôn**, không chạy đuổi; mỗi bóng nảy ×1.45, ×1.25, ×1.1 ở ba khung đầu rồi
  "thở" bán kính 0.078–0.104 theo chu kỳ riêng chọn trong [24, 36, 48] khung. Bóng chưa bật: `#5a668f`, r 0.07.
- `xmas.py`, tuyết (`add_snow`): xa / giữa / gần = 70 / 45 / 14 bông; bán kính 0.022 / 0.040 / 0.085 (×0.6–1.3
  mỗi bông; khoảng 4 / 7 / 16 px); tốc độ 0.9 / 1.5 / 2.4 đơn vị/s (rơi hết chiều cao khung trong 11.7 / 7.0 /
  4.4 s); độ đục lớp 0.8 / 0.95 / 0.85; lớp gần blur 0.05; độ sâu 15 / 3 / −5. Đường rơi 19 đơn vị (khung cao
  10.5): `y = 10 − ((y0 + speed·t) mod 19)`; lắc `sw·sin(ph + 1.3t)` với sw 0.1–0.35; gió chung 0.25 đơn vị/s.
  Mỗi khung một hình (on ones).

## Kiểm tra trước khi coi là xong
- [ ] Khung 1 đã có tuyết ở mọi độ cao và sao ở mọi mức sáng; không có "trời trống rồi tuyết mới rơi vào".
- [ ] Bước từng khung qua mối nối của mỗi vòng: không khung nào đứng lại, không hình nào nhảy.
- [ ] Nếu cảnh lặp: đặt khung N + 1 cạnh khung 1 — vị trí từng bông và độ sáng từng sao trùng nhau.
- [ ] Không có hai sao hay hai bóng đèn nào lên đỉnh và xuống đáy cùng khung trong suốt 3 s liền.
- [ ] Không sao nào nháy nhanh hơn 1 s một chu kỳ; mặt trăng không đổi sáng.
- [ ] Ảnh tĩnh: ba lớp tuyết phân biệt được bằng cỡ; so hai khung cách nhau 12 khung: bông gần đi xa hơn bông xa.
- [ ] Không bông tuyết nào biến mất hay hiện ra bên trong khung.
- [ ] Ở các dáng giữ lâu, không bông lớp gần nào che mắt hay miệng nhân vật.
- [ ] Tắt Glow: bóng đèn và sao vẫn đọc được bằng hình; bật lại: quầng không phủ bạc màu bóng đèn.
- [ ] Đèn dây kiểu chạy đuổi: nhìn ra hướng chạy (không chỉ nhấp nháy tại chỗ).

## Chỗ các nguồn nói khác nhau
- **Số bông mỗi lớp.** `doc:fx-animation-loops` cho 150/105/40 hoặc 240/120/60, tức khoảng 4 : 2 : 1.
  `doc:backgrounds-depth-parallax` nói nguồn không có số và đề nghị khoảng 6 : 3 : 1 (heuristic, not from source).
  `xmas.py`: 70/45/14, khoảng 5 : 3.2 : 1.
- **Lệch tốc độ từng bông.** ×0.85–1.15 (`doc:fx-animation-loops`) so với ×0.88–1.17
  (`doc:backgrounds-depth-parallax`). `add_snow` không có lệch tốc độ theo bông: cả lớp rơi cùng tốc độ, chỉ khác
  pha lắc và cỡ.
- **Chu kỳ nháy của sao.** 1–5 s mỗi sao so với một ví dụ khác 0.6–1.8 s mỗi chiều; cùng `doc:fx-animation-loops`,
  và cùng thẻ lại cảnh báo dưới 1 s là chớp.
- **Tỉ lệ giữa các lớp tuyết.** Nguồn: cỡ 1 : 1.7 : 2.7, tốc độ 1 : 1.4 : 2, độ đục tăng dần tới 1.0 ở lớp gần.
  `xmas.py`: cỡ 1 : 1.8 : 3.9, tốc độ 1 : 1.67 : 2.67, và lớp gần (0.85) lại kém đục hơn lớp giữa (0.95) — hạ
  độ đục lớp gần để khỏi che nhân vật là điều thẻ `sk:scene-falling-snow-depth-tiers` cho phép, nhưng lệch khỏi
  dãy 0.6/0.85/1.0.
- **Lắc ngang.** Nguồn: biên độ tỉ lệ với cỡ bông (khoảng 1.6 bề rộng bông), chu kỳ ngắn dần 4.2/3.4/2.7 s từ xa
  tới gần. `add_snow`: biên độ 0.1–0.35 đơn vị không phụ thuộc cỡ (bông xa lắc 2–8 bề rộng của nó, bông gần
  0.6–2), cùng một chu kỳ 4.8 s cho cả ba lớp.
- **Số nguyên lượt trong một vòng.** Công thức `k · đường rơi / N` là của người đọc (heuristic, not from source).
  `xmas.py` không thoả (0.28 / 0.47 / 0.76 lượt trong 6 s) và chu kỳ sao 96 khung, 60, 84 không chia hết 144: chấp
  nhận được vì cảnh không chạy vòng; phải sửa nếu video được đặt lặp.
- **Đèn dây.** Nguồn mô tả đèn theo kênh (chạy đuổi, bật dồn rồi tắt làm lại). Mã chỉ bật dồn một lần rồi để từng
  bóng "thở" lệch pha, với biên độ bán kính khoảng ±14% — lớn hơn nhịp 100% → 105% của thẻ quầng.
- **Time Offset.** Thẻ `sk:gp-time-offset-loops-and-pose-switching` ghi sổ tay không nói rõ tổ hợp tuỳ chọn nào
  cho vòng liền mạch (Custom Range + Keep Loop cần thử); `studio` chưa dùng modifier này, mọi vòng đang là hàm
  của số khung.
