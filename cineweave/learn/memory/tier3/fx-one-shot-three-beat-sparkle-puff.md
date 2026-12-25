---
id: fx-one-shot-three-beat-sparkle-puff
title: Hiệu ứng một lần chia ba nhịp - chùm tia lấp lánh lúc phép màu xảy ra, tuyết bung lúc tiếp đất
area: animation
uses: [sk:fx-three-beat-timing, sk:fx-design-clusters-no-popcorn, sk:anim-timing-ones-twos-threes, sk:fx-sparkle-pop-swell-shrink, sk:fx-magic-tada-burst, sk:fx-glow-core-halo, sk:gp-glow-and-blur-effects, sk:comp-glare-node-threshold-glow, sk:colour-hold-by-depth-and-effect, sk:fx-impact-puff-landing, sk:fx-smoke-puff-expand-breakup, sk:fx-breath-vapour-wisp, sk:anim-jump-mechanics, sk:anim-secondary-action-supports-main, co:fx-dissipation, co:dissipation-vs-dispersion, co:shape-hold, co:popcorn-edge, co:one-shot-vs-loop, co:stagger]
status: practiced
---
## Khi nào dùng
Một hiệu ứng chỉ xảy ra một lần, gắn vào một khung sự kiện của nhân vật: chùm sáng "ta-da" lúc ngôi sao được gắn
lên cây hay đèn bật sáng, một tia lấp lánh đơn lẻ, đám bụi hoặc tuyết bung lên lúc chân chạm đất, hơi thở trong
trời lạnh. Dáng và khung sự kiện đã có từ `block-action-pose-to-pose-timing` và `jump-anticipation-to-settle`.
Hiệu ứng lặp mãi (sao nhấp nháy, đèn dây, tuyết rơi) thuộc `fx-ambient-loops-stars-lights-snow`; hai loại dựng
khác nhau: loại một lần phải kết thúc bằng khung trống, loại lặp phải khép vòng (co:one-shot-vs-loop).

## Các bước
**Chia thời gian (chung cho mọi hiệu ứng một lần)**
1. Lấy khung sự kiện từ bảng dáng của nhân vật (khung chạm đất, khung vật được gắn vào chỗ). Phần bùng nổ của hiệu
   ứng nằm đúng khung đó; chỉ phần lấy đà được phép đi trước. (sk:fx-impact-puff-landing, sk:anim-jump-mechanics)
2. Định tổng thời lượng bằng giây trước rồi mới đổi ra khung: tia nhỏ ngắn nhất, cú va nặng dài hơn, chùm có khói
   hay bụi dài nhất. (sk:fx-three-beat-timing)
3. Chia ba nhịp lấy đà – bùng nổ – tan dần, đầu ngắn đuôi dài: lấy đà cộng bùng nổ không quá một phần ba; hình bùng
   nổ là hình sáng nhất và lớn nhất, chỉ 1–2 khung; có thể giữ đỉnh vài khung (bật lên đủ cỡ, đứng, rồi co).
   (sk:fx-three-beat-timing, co:shape-hold)
4. Đuôi chậm dần: bước dịch lớn ngay sau bùng nổ, bước rất nhỏ ở cuối; khung cuối cùng của hiệu ứng là khung
   trống, không để lại một hình rồi tắt phụt. (sk:fx-three-beat-timing, co:fx-dissipation)
5. Hiệu ứng nhiều phần (chớp, vòng, tia, bụi) thì cho các phần bắt đầu lệch nhau một hai khung để không cùng lên
   đỉnh. (sk:fx-three-beat-timing, co:stagger)
6. Nhịp phơi hình: hình bùng nổ on ones, đoạn cuộn nở on twos, đoạn tan giữ lâu dần. Lớp hiệu ứng được phép chạy
   nhịp khác lớp nhân vật; chỉ khung hai bên chạm nhau phải khớp. (sk:anim-timing-ones-twos-threes)
7. Dựng hình khối từ 3–6 đốm tròn to nhỏ khác nhau, mỗi đốm có đường đi, lớn lên và tắt riêng; vẽ hình lớn nhất
   trước; đường bao quanh cụm có múi to – vừa – nhỏ, không lặp một cung suốt vòng. Tắt glow và độ trong suốt để
   kiểm: hình không đọc được thì sửa hình, không sửa glow. (sk:fx-design-clusters-no-popcorn, co:popcorn-edge)

**Chùm sáng "ta-da" và tia lấp lánh**
8. Lấy đà: vài vệt hoặc đốm hút về điểm sáng, càng tới gần càng nhanh. (sk:fx-magic-tada-burst)
9. Chớp: đúng một khung, một đĩa trắng hoặc gradient toả tròn đơn giản tại điểm đó. (sk:fx-magic-tada-burst)
10. Bung: ngay các khung sau, một vòng tròn nở nhanh, mảnh dần rồi đứt thành từng đoạn cung.
    (sk:fx-magic-tada-burst)
11. Tia lấp lánh bay ra: mỗi tia là ngôi sao bốn cánh mảnh, lõi trắng; hiện nhỏ ở hình đầu, đủ cỡ trong hai ba
    hình, xoay nhẹ khi còn thấy, rồi **co lại tới hết** chứ không mờ dần. Bay ra chậm dần; bụi mịn rơi nhẹ theo
    trọng lực. (sk:fx-sparkle-pop-swell-shrink, sk:fx-magic-tada-burst)
12. Rải các tia lệch giờ, khác cỡ, khác góc; vài tia to lẫn nhiều tia nhỏ; không đối xứng toả tròn đều.
    (sk:fx-sparkle-pop-swell-shrink, co:stagger)
13. Màu tia: trắng lúc sinh, ngả vàng ấm rồi cam lúc tàn; nét của hiệu ứng mang màu của chính nó, không dùng màu
    mực của nhân vật. (sk:fx-sparkle-pop-swell-shrink, sk:colour-hold-by-depth-and-effect)
14. Quầng sáng: lõi trắng, màu nằm ở quầng (màu đậm, không nhạt), 2–3 quầng lồng nhau trên nền tối. Đặt phần phát
    sáng vào object riêng có Glow; cần chính xác hơn thì dùng nút Glare có ngưỡng trong Compositor.
    (sk:fx-glow-core-halo, sk:gp-glow-and-blur-effects, sk:comp-glare-node-threshold-glow)
15. Dư quang: quầng lớn chậm dần rồi lắng về mức sáng thường trực của vật; từ khung chớp trở đi, nhân vật và bề mặt
    gần đó nhận màu của ánh sáng mới (xem `relight-moon-night-to-warm-lamp`). (sk:fx-magic-tada-burst)

**Tuyết hoặc bụi bung lúc tiếp đất**
16. Bắt đầu đúng khung chạm đất, tại điểm chạm, nằm sau hoặc bên cạnh bàn chân; không sớm hơn một khung nào.
    (sk:fx-impact-puff-landing)
17. Một đến ba khung đầu, on ones: hình nhọn, có hướng, bắn ra hai bên sát mặt đất. Hình tròn mềm ở các khung này
    làm mất độ gắt. (sk:fx-impact-puff-landing)
18. Sau đó cuộn nở: vài quả cầu (không quá sáu) lớn dần, bám đất hoặc sát đất, lớn nhanh lúc đầu rồi chậm lại.
    (sk:fx-impact-puff-landing, sk:fx-smoke-puff-expand-breakup)
19. Vỡ và tan: mở khe hở từ giữa đám, để khe lớn dần ra ngoài; kết thúc bằng cách co từng mảnh tới hết
    (dissipation) hoặc làm mờ cả khối (dispersion) — chọn một; chuyển sang twos rồi giữ lâu hơn.
    (sk:fx-smoke-puff-expand-breakup, co:dissipation-vs-dispersion)
20. Thêm một lớp nhạt hơn phía sau cho có khối. Với tuyết: vài cục nhỏ văng theo cung rồi rơi lại trong cùng
    khoảng thời gian; giữ màu sáng và lạnh. (sk:fx-impact-puff-landing)
21. Độ gắt và cỡ của đám bung tỉ lệ với lực va: cú đáp nhẹ thì ít tia nhọn và đám thấp; không cho đám bung cao lên
    như khói. (sk:fx-impact-puff-landing)

**Hơi thở (tuỳ chọn)**
22. Hơi thở lạnh: một vệt mỏng dài, đầu tả tơi, hiện cách miệng một khoảng, đi tới và hơi lên; mỗi lần thở ra một
    lần, lần rõ lần nhạt, nhuộm màu ánh sáng của cảnh ở độ đục thấp. (sk:fx-breath-vapour-wisp)

**Soát**
23. Hiệu ứng là hành động phụ: phải tắt hẳn trước nhịp diễn kế tiếp và không che mặt nhân vật ở khung cần đọc
    biểu cảm. (sk:anim-secondary-action-supports-main, sk:fx-magic-tada-burst)

## Tham số khi vẽ bằng mã
- Tổng thời lượng: tia nhỏ 0.2–0.5 s; cú va nặng 0.5–1 s; chùm có khói 0.8–2 s. Ở 24 fps: lấy đà 2–6 khung, bùng
  nổ 1–2 khung, giữ đỉnh 1–4 khung, nở 2–7 khung, tan 7–24 khung; lấy đà + bùng nổ ≤ 1/3 tổng.
- Một tia lấp lánh: khoảng 2 khung hiện, 2–4 khung giữ và xoay, 4–6 khung co (heuristic, not from source). Các
  lớp trong một chùm lệch nhau 0.02–0.14 s (khoảng 0.5–3 khung).
- "Ta-da": chớp 1 khung (tối đa 2); tổng khoảng 1–1.5 s cho phần bung, dư quang lắng thêm chừng 1 s (heuristic,
  not from source). Tia lấp lánh đứng yên trên vật: 4 dáng tia on twos = vòng 8 khung.
- Quầng: 3 lớp, lớp ngoài khoảng 50%, pha Add hoặc Screen; bán kính lõi : quầng trong : quầng ngoài khoảng
  1 : 2 : 4 (heuristic, not from source).
- Đám bung tiếp đất: tia nhọn 1–3 khung; không quá 6 quả cầu; cú đáp nhỏ tổng khoảng 12–16 khung (heuristic, not
  from source); tuyết thêm 3–5 cục văng theo cung (heuristic, not from source). Múi to : vừa : nhỏ khoảng
  1 : 0.6 : 0.35 (heuristic, not from source); ít nhất 2 lớp.
- Hơi thở: cách miệng khoảng một phần ba bề rộng đầu, dài 16–24 khung on twos, độ đục đỉnh 30–50% (cả ba đều là
  heuristic, not from source).
- `xmas.py`, chùm sáng (`TADA = 57`, `draw_tada`): 3 khung vệt hút vào (54–56, nhanh dần), chớp đúng 1 khung (đĩa
  r 0.62 + tia bốn cánh 1.25), vòng nở 5 khung (58–62) mảnh dần và đứt thành cung, 8 tia (trễ 0–3 khung, sống
  13–22 khung, lớn trong 2.5 khung, co từ 45% đời, trắng → `#fff0b0` → `#ffcf70`), 14 hạt bụi rơi (sống 12–22
  khung). Tổng khoảng 30 khung = 1.25 s; phần đầu 4/30 = 13%. Ngôi sao nảy theo bảng {56: 0.85, 57: 1.05, 58: 1.28,
  59: 1.2, 60: 1.08}, độ rực tăng trong 6 khung.
- `xmas.py`, tuyết bung (`LAND_F = 62`, `draw_puff`): khung 0–2 là tam giác nhọn sát đất hai bên; 6 quả cầu (trễ
  0–2, sống 10–13 khung, lớn theo ease-out bậc ba, co ở nửa sau); lớp sau `#c9d6f7` độ đục 0.55·(1 − u); 5 cục
  tuyết văng theo cung trong 11 khung; hết ở khung thứ 15. Object `puff` ở độ sâu 1, ngay sau chân (nhân vật 0).
- Nhịp phơi trong `xmas.py`: mọi lớp vẽ lại cùng danh sách khung với nhân vật — on ones ở 44–66 và 98–112, còn
  lại on twos. Vì vậy chớp và tia nhọn rơi vào đoạn on ones, đuôi của cả hai hiệu ứng on twos; chưa có đoạn giữ
  lâu hơn hai khung ở cuối.

## Kiểm tra trước khi coi là xong
- [ ] Bước từng khung: khung ngay trước khung chạm đất không có hình bụi nào; hình chớp chỉ có ở 1 khung (nhiều
      nhất 2).
- [ ] Đếm khung: lấy đà + bùng nổ không quá một phần ba tổng; phần tan dài hơn phần nở.
- [ ] Khung cuối của hiệu ứng trống hoàn toàn; không có hình nào biến mất khi còn to.
- [ ] Tắt Glow rồi render lại một khung giữa chùm: vòng, tia và đám bụi vẫn đọc được bằng hình.
- [ ] Các tia không cùng cỡ, không cùng lên đỉnh một khung, không xếp đều quanh tâm.
- [ ] Ba khung đầu của đám bung là hình nhọn sát đất; đám bung không cao quá đầu gối nhân vật.
- [ ] Đường bao đám bụi không phải một dãy múi bằng nhau.
- [ ] Ở khung cần đọc biểu cảm, hiệu ứng không che mắt và miệng; hiệu ứng trước đã tắt khi nhịp diễn sau bắt đầu.
- [ ] Từ khung chớp, màu trên nhân vật bắt đầu đổi theo ánh sáng mới.

## Chỗ các nguồn nói khác nhau
- **Lấy đà dài bao nhiêu.** Trong `doc:fx-animation-loops`: một bài dạy cho phần hút vào kéo khoảng 25 khung với
  nhịp phơi nhanh dần; quy tắc ba nhịp chung cho 2–6 khung. Mã đang dùng 3 khung vì cú gắn sao đã có lấy đà của
  nhân vật (cú nhảy).
- **Tan bằng cách nào.** Cùng nguồn: tia lấp lánh phải co tới hết, không mờ dần; khói và bụi thì được chọn giữa co
  từng mảnh và mờ cả khối. `draw_puff` làm cả hai (quả cầu co, lớp sau mờ).
- **Nhịp phơi của đuôi.** Thẻ nói đuôi giãn dần sang giữ 4, 8, 16 khung; `xmas.py` chỉ có ones và twos chung với
  nhân vật.
- **Tia bay ra bao lâu.** Một ví dụ trong nguồn cho 1.2–1.8 s; tổng chùm trong một preset là 1.2 s. Mã: tia sống
  13–22 khung (0.54–0.92 s).
- **Không có số trong nguồn:** thời lượng một tia đơn, tổng thời lượng "ta-da", tổng khung của đám bung nhỏ, số
  cục tuyết, tỉ lệ bán kính quầng — đều là số người đọc tự ước, đã ghi nhãn ở trên.
- **Hiệu ứng Glow hay Compositor.** `doc:gp-manual-modifiers-effects` khuyên Compositor khi cần chính xác;
  `doc:gp-manual-draw-edit-animate` mô tả nút Glare có ngưỡng. Mã đang dùng Glow theo object (xem
  `relight-moon-night-to-warm-lamp` về giá render).
