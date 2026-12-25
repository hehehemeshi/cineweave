---
id: camera-plan-vertical-short-shot
title: Kế hoạch máy quay cho một cảnh dọc 9:16 dài 5-6 giây - cỡ cảnh, vùng an toàn, máy đứng yên hay một cú máy có hãm, rung khi va chạm
area: scene
uses: [sk:scene-thumbnail-board-animatic, sk:scene-shot-size-by-purpose, sk:cam-one-shot-or-cut-short-piece, sk:scene-vertical-ui-safe-box, sk:cam-safe-areas-and-guide-lines-in-code, sk:scene-stage-action-open-silhouette, sk:scene-headroom-retilt-on-zoom, sk:scene-balance-negative-space-margins, sk:scene-guide-eye-lines-detail-framing, sk:cam-motivated-move-or-lock-off, sk:cam-2d-move-vocabulary-ortho, sk:cam-lens-settings-ortho-shift-clip, sk:scene-vertical-moves-along-tall-axis, sk:cam-ease-camera-keys, sk:cam-impact-shake-decay, sk:cam-cut-with-marker-bound-cameras, sk:scene-screen-direction-axis, sk:anim-timing-ones-twos-threes, sk:scene-ortho-camera-manual-parallax-overscan, co:shot-size, co:headroom, co:lead-room, co:ui-safe-zone, co:motivated-camera-move, co:animatic, co:rule-of-thirds, co:negative-space, co:screen-direction, co:match-on-action, co:jump-cut]
status: draft
---
## Khi nào dùng
Trước khi dựng một đoạn phim dọc 1080x1920 dài 5–6 giây (120–144 khung ở 24 fps): quyết định khung hình cắt nhân
vật ở đâu, mọi thứ quan trọng nằm ở đâu để giao diện ứng dụng không che, máy quay đứng yên hay có đúng một cú di
chuyển, có rung lúc va chạm không, một cảnh liền hay cắt hai cảnh. Kết quả là một bảng số: tâm khung, bề rộng
khung, khung key của máy quay. Sắp xếp nhân vật và đạo cụ bên trong khung thuộc `stage-vertical-9x16-shot`; nền và
thị sai thuộc `night-snow-background-depth-planes`; dựng scene và camera trong Blender thuộc
`gp-scripted-scene-flat-render`.

## Các bước
**Lên bảng trước**
1. Viết một ý duy nhất cho mỗi cảnh và thứ người xem phải đọc được; vẽ thumbnail đúng tỉ lệ 9:16 bằng mảng lớn,
   thử vài bản; ghi cỡ cảnh, mũi tên cho cú máy (khung đầu, khung cuối) và lý do của nó.
   (sk:scene-thumbnail-board-animatic)
2. Ghép animatic: giữ mỗi thumbnail đúng số khung dự tính, thêm lia và zoom bằng biến đổi đơn giản, phát đúng tốc
   độ; chỉnh tới khi mỗi dáng đọc được một lần rồi mới khoá số khung. (sk:scene-thumbnail-board-animatic,
   co:animatic)

**Cỡ cảnh và số cảnh**
3. Chọn cỡ cảnh theo thứ cần đọc: nơi chốn (rộng), hành động cả người như cú nhảy (toàn thân, có chỗ trống trên
   đầu và dưới chân), cử chỉ và nét mặt (trung, cắt quanh eo), cảm xúc (cận). Lưu cỡ cảnh bằng chỗ khung cắt nhân
   vật, không bằng khoảng cách máy. Trong 9:16 mọi cỡ lùi một bậc về phía chặt hơn. (sk:scene-shot-size-by-purpose,
   co:shot-size)
4. Một cảnh liền hay cắt: nếu một khung hình cho thấy đủ nơi chốn, hành động và phản ứng thì dùng một cảnh liền,
   dẫn mắt bằng dàn cảnh hoặc một cú tiến máy có hãm vào lúc phản ứng. Chỉ cắt khi hai khung hình cần thiết khác
   nhau quá xa. (sk:cam-one-shot-or-cut-short-piece)
5. Nếu cắt: đổi hẳn ít nhất một bậc cỡ cảnh hoặc đổi góc rõ rệt; cắt giữa một chuyển động và tiếp tục nó ở cảnh
   sau; mỗi cảnh đủ dài để đọc; giữ hướng nhìn và phía khung của nhân vật qua chỗ cắt.
   (sk:cam-one-shot-or-cut-short-piece, sk:scene-screen-direction-axis, co:match-on-action, co:jump-cut,
   co:screen-direction)
6. Trong Blender, mỗi cảnh một camera riêng, gắn vào marker ở khung đầu của cảnh; dời chỗ cắt bằng cách dời
   marker. (sk:cam-cut-with-marker-bound-cameras)

**Khung hình**
7. Dựng hộp an toàn nghiêm ngặt trên 1080x1920 rồi đặt mặt và hành động chính vào trong; tâm hộp lệch trái so với
   tâm khung nên đẩy chủ thể hơi sang trái. Dải 35% dưới cùng chỉ để cảnh vật (mặt đất, bàn chân, tiền cảnh); cột
   bên phải ở tầm giữa coi như bị che. Nền thì vẫn phủ hết khung. (sk:scene-vertical-ui-safe-box, co:ui-safe-zone)
8. Đưa hộp an toàn và các đường chia ba vào mã thành con số, rồi kiểm ở từng dáng chính rằng mắt, bàn tay cầm đạo
   cụ nằm trong hộp; báo dáng nào trượt. (sk:cam-safe-areas-and-guide-lines-in-code)
9. Đóng khung theo lúc hành động **rộng và cao nhất** của cả cảnh (đỉnh cú nhảy, tay vươn hết) cộng lề, không theo
   dáng mở đầu. (sk:scene-stage-action-open-silhouette)
10. Đặt đường mắt theo một quy ước và giữ suốt phim (xem mục cuối: một phần ba từ trên xuống, hoặc thấp hơn theo
    hướng dẫn riêng cho phim dọc). Khoảng trống trên đầu co lại theo cỡ cảnh: rộng rãi ở toàn thân, ít ở cận.
    (sk:scene-headroom-retilt-on-zoom, co:headroom, co:rule-of-thirds)
11. Chủ thể lệch khỏi trục giữa, khoảng trống lớn hơn nằm phía trước mặt hoặc hướng di chuyển; đối trọng bằng một
    hai thứ nhỏ và lặng hơn ở phía kia; đường mặt đất không nằm đúng giữa khung; vùng sát quanh đường bao chủ thể
    để trơn. (sk:scene-balance-negative-space-margins, co:lead-room, co:negative-space)
12. Dẫn mắt: chỗ sáng nhất, tương phản và chi tiết nhiều nhất thuộc về tâm điểm; các đường của nền (đường mòn, mép
    mái, dây đèn) chỉ về phía chủ thể; có thể thêm một mảng tiền cảnh tối ôm lấy chủ thể.
    (sk:scene-guide-eye-lines-detail-framing)

**Máy đứng yên hay một cú máy**
13. Mặc định là khung tĩnh. Chỉ thêm cú máy khi nó làm một việc: bám chủ thể sắp ra khỏi khung, hé lộ, dồn chú ý
    vào một khoảnh khắc vỡ lẽ (tiến chậm), cho thấy sự nhỏ bé (lùi), nhấn một cú va (rung ngắn). Viết lý do cạnh
    cú máy; không viết được thì bỏ. (sk:cam-motivated-move-or-lock-off, co:motivated-camera-move)
14. Mỗi cảnh một cú máy và một thứ chuyển động áp đảo: hoặc máy quay, hoặc nhân vật. Cú máy bắt đầu cùng lúc hoặc
    ngay sau hành động sinh ra nó và kết thúc ở dáng mà cảnh muốn nói. (sk:cam-motivated-move-or-lock-off)
15. Trong khung dọc ưu tiên tiến vào, lùi ra, lia dọc; giữ quãng lia dọc nhỏ (nó đọc lớn hơn thực tế); tránh lia
    ngang nhanh. (sk:scene-vertical-moves-along-tall-axis)
16. Với máy quay trực giao chỉ có hai kênh: lia = vị trí máy trong mặt phẳng vẽ (hoặc Lens Shift), zoom =
    Orthographic Scale (nhỏ hơn = gần hơn). Không xoay máy trực giao để "lia".
    (sk:cam-2d-move-vocabulary-ortho, sk:cam-lens-settings-ortho-shift-clip)
17. Khi zoom, tính riêng tâm khung cho khung hình đầu và khung hình cuối sao cho điểm neo đã chọn (đường mắt)
    đứng đúng chỗ, rồi đặt key vị trí cùng lúc với key tỉ lệ; chỉ phóng quanh tâm thì mặt trôi về giữa khung.
    (sk:scene-headroom-retilt-on-zoom)
18. Hãm cú máy: chỉ key đầu và cuối; mọi kênh đang chạy (vị trí, tỉ lệ) dùng cùng một kiểu nội suy; mặc định hãm cả
    hai đầu; cú máy đã chạy sẵn từ khung đầu cảnh thì chỉ hãm ra, cú máy chạy vào chỗ cắt thì chỉ hãm vào. Máy quay
    dừng sau nhân vật vài khung, không dừng trước. (sk:cam-ease-camera-keys)
19. Máy quay chạy on ones kể cả khi nhân vật on twos; nhân vật vẽ lại on ones trong lúc máy chạy nếu thấy giật.
    (sk:cam-ease-camera-keys, sk:anim-timing-ones-twos-threes)
20. Cú zoom hay lia thuần không cho cảm giác chiều sâu: muốn cảm giác đi vào không gian thì cho lớp gần trượt và
    phóng nhiều hơn lớp xa. (sk:cam-2d-move-vocabulary-ortho, sk:scene-ortho-camera-manual-parallax-overscan)

**Rung khi va chạm**
21. Bắt đầu rung đúng khung chạm, không sớm hơn; cường độ lên đỉnh ở khung đó rồi rơi về 0 trong một phần giây.
    (sk:cam-impact-shake-decay)
22. Độ lệch = lệch tối đa × cường độ bình phương (hoặc lập phương) × một giá trị nhiễu mượt trong −1..1, lấy riêng
    cho X và Y; cú đáp thì thành phần dọc áp đảo. Các lệch cuối rất nhỏ và trở về đúng khung hình gốc.
    (sk:cam-impact-shake-decay)
23. Dùng một hai lần là nhiều trong một đoạn ngắn; nền phải rộng hơn khung đủ để rung không lộ mép.
    (sk:cam-impact-shake-decay, sk:scene-ortho-camera-manual-parallax-overscan)

## Tham số khi vẽ bằng mã
- Hộp an toàn nghiêm ngặt trên 1080x1920: x 120–780, y 288–1248 tính từ góc trên trái (chừa trên 288, dưới 672,
  trái 120, phải 300), tức u 11.1%–72.2%, v 15%–65%; tâm hộp lệch trái khoảng 8% bề rộng. Theo từng ứng dụng:
  TikTok trên 240 / dưới 660 / trái 120 / phải 120 (300 ở đoạn y 840–1260); Reels 269 / 672 / hai bên 65; Shorts
  288 / 672 / trái 48 / phải 192. Các con số lấy từ mẫu quảng cáo không ghi ngày, khác nhau theo ứng dụng.
- Lề an toàn chung trong mã: action-safe khoảng 5% mỗi cạnh, title-safe khoảng 10% (cả hai heuristic, not from
  source); đường chia ba ở 1/3 và 2/3; đường tỉ lệ vàng ở 0.618.
- Cỡ cảnh (chỗ khung cắt): toàn thân = đầu tới chân cộng lề trên dưới; trung rộng = quanh gối; trung = quanh eo;
  trung cận = ngực hoặc vai tới đầu; cận = vai tới trán, trong 9:16 chiếm khoảng hai phần ba trên.
- Lề quanh tầm xa nhất của hành động: ít nhất 8–10% chiều cao khung ở trên và dưới (heuristic, not from source).
  Khoảng trống phía trước mặt khoảng 60%, phía sau 40% phần bề rộng còn trống (heuristic, not from source).
- Đường mắt: khoảng 33% từ đỉnh khung (28% bị coi là hơi thiếu khoảng trống trên đầu); một hướng dẫn phim dọc: 40–45%.
- Thời lượng: 5–6 s = 120–144 khung; 1 cảnh, hoặc 2 cảnh (khoảng 2 s rộng + 3–4 s gần hơn), 3 cảnh chỉ cho một
  miếng hài nhanh (heuristic, not from source). Mốc: cảnh mở khoảng 2 s, cảnh chèn hay phản ứng tối thiểu 1.5 s,
  cú tiến máy khoảng 3 s, cảnh giữ 4–5 s.
- Hãm: Bezier / Ease In Out; đoạn hãm khoảng một phần tư đầu và một phần tư cuối cú máy, tối thiểu 4–6 khung
  (heuristic, not from source). Tiến nhẹ: `ortho_scale` × 0.85–0.9 trong cả cảnh (heuristic, not from source).
- Rung: cường độ giảm 0.8 mỗi giây trong công thức gốc (của game); khoảng ba nhịp lắc nhỏ dần; biên độ 1–2% chiều
  cao khung cho một cú đáp (heuristic, not from source); dài 6–10 khung (heuristic, not from source).
- `xmas.py` (`camera_at`, 144 khung, một cảnh liền, máy trực giao không xoay, key từng khung): `ortho_scale` là
  chiều cao khung = bề rộng × 16/9. Khung 1–67 đứng yên: rộng 5.9, tâm x 0.33. Khung 68–128 (`PUSH`, 60 khung =
  2.5 s): rộng 5.9 → 5.6 (× 0.949), tâm x 0.33 → 0.45, cả hai theo cùng một smoothstep; tâm y luôn tính lại bằng
  `GROUND + (0.75 − 0.5)·cao` để đường tuyết đứng ở 75% từ đỉnh khung. Sau 128 đứng yên.
- `xmas.py`, rung (`SHAKE`, từ khung chạm đất 62, 7 khung): bảng `[−1.0, 0.7, −0.5, 0.34, −0.2, 0.1, −0.04]`; dọc
  `0.011 · cao · SHAKE[k]` (đỉnh 1.1% chiều cao khung ≈ 21 px), ngang `0.005 · cao · SHAKE[(k+2) mod 7] · (1 − k/7)`.
- Vị trí trong khung tính từ mã (dáng đứng đầu cảnh → cuối cảnh): đường mắt 47% → 45% từ đỉnh; đỉnh mũ 34% → 32%;
  bàn chân 75%; ở đỉnh cú nhảy đỉnh mũ lên 16%, mắt 29%. Đầu chiếm u 0.105–0.437 lúc đứng; ở dáng lấy đà (khung 43)
  mép trái của đầu ra tới u 0.040. Ngôi sao trên cây ở u 0.70, v 0.27.
- `studio/checks.py safebox`: đo hộp bao của đầu (cụm đỏ của mũ) trên từng khung đã render so với u 0.111–0.722,
  v 0.15–0.65; không đo bàn chân hay đạo cụ.

## Kiểm tra trước khi coi là xong
- [ ] Chồng hộp an toàn lên khung đầu, khung đỉnh hành động, khung cuối: mặt và bàn tay cầm đạo cụ nằm trong hộp ở
      cả ba; `checks.py safebox` báo 0 khung có đầu ra ngoài.
- [ ] Không có thứ gì câu chuyện cần (cú tiếp đất, đạo cụ dưới đất, chữ) nằm trong dải 35% dưới cùng.
- [ ] Ở khung hành động rộng nhất: còn lề ít nhất 8–10% chiều cao khung phía trên điểm cao nhất.
- [ ] Đường mắt ở khung đầu và khung cuối cú máy nằm cùng một chỗ theo quy ước đã chọn (đo bằng phần trăm).
- [ ] Phát đúng tốc độ: cú máy không giật lúc bắt đầu và lúc dừng; chủ thể không trôi ngang dọc trong lúc zoom.
- [ ] Cảnh chỉ có một cú máy; viết được một câu lý do cho nó; máy dừng sau khi nhân vật vào dáng cuối.
- [ ] Bước từng khung quanh cú va: khung ngay trước khung chạm chưa rung; sau khoảng 6–10 khung khung hình trùng
      lại vị trí chưa rung; không khung nào lộ mép nền.
- [ ] Xem ở cỡ điện thoại, tốt nhất dưới ảnh chụp giao diện ứng dụng: mắt rơi vào chủ thể ngay từ đầu.
- [ ] Nếu có cắt: hai cảnh khác nhau ít nhất một bậc cỡ cảnh; nhân vật vẫn ở cùng phía khung và nhìn cùng hướng.

## Chỗ các nguồn nói khác nhau
- **Đường mắt cao bao nhiêu trong khung dọc.** `doc:camera-staging-composition`: quy tắc chung đặt mắt ở khoảng một
  phần ba từ đỉnh (28% đã bị coi là hơi thiếu khoảng trống trên đầu); một hướng dẫn riêng cho phim dọc lại đặt
  40–45% từ đỉnh. Chọn một quy ước cho cả phim. `xmas.py` ở 47% → 45%: gần quy ước thứ hai, và thấp hơn cả hai ở
  khung đầu.
- **Neo cái gì khi zoom.** Thẻ `sk:scene-headroom-retilt-on-zoom` neo đường mắt; `camera_at` neo **đường mặt đất**
  (75% từ đỉnh) nên mắt chỉ nhích lên 1.5% trong cú tiến. Với cảnh toàn thân có cú nhảy, neo mặt đất giữ được chỗ
  cho đỉnh nhảy; ghi nhận là lệch khỏi thẻ.
- **Dải dưới cùng phải chừa bao nhiêu.** Các trang được đọc cho 20%, 25% và 35%; thẻ lấy mức chặt nhất (35%).
  Trong `xmas.py` bàn chân, cú tiếp đất và đám tuyết bung ở 73–75% từ đỉnh, tức nằm trong dải bị che theo mức 35%,
  ngoài dải theo mức 20–25%.
- **Số liệu vùng an toàn.** Khác nhau theo ứng dụng (TikTok, Reels, Shorts) và đều từ mẫu quảng cáo của bên thứ
  ba, không ghi ngày; `checks.py` cũng ghi chú như vậy. Coi là mốc tham khảo, kiểm lại trước khi tin.
- **Quy tắc một phần ba.** Cùng nguồn dùng đường chia ba để đặt mắt và đường đất, nhưng cũng ghi rằng bằng chứng
  cho việc nó dự đoán chất lượng là yếu: không coi là luật.
- **Rung.** Công thức (cường độ bình phương × nhiễu mượt, giảm 0.8 mỗi giây) đến từ một công thức làm game; ví dụ
  hoạt hình chỉ nói "khoảng ba nhịp lắc nhỏ dần". Biên độ và thời lượng cho khung 1080x1920 là số người đọc tự ước.
  Mã dùng một bảng 7 giá trị đổi dấu mỗi khung, giảm dần — nằm trong khoảng gợi ý nhưng không phải nhiễu mượt; thẻ
  cảnh báo lệch ngẫu nhiên từng khung trông như lỗi hình, nên cần xem trên video chạy thật.
- **Một cảnh hay cắt cho 5–6 giây.** Nguồn không nói thẳng; "1 hoặc 2 cảnh" là suy luận của người đọc từ các mốc
  thời lượng từng loại cảnh (heuristic, not from source).
- **Một cú máy mỗi cảnh.** `xmas.py` có rung (khung 62–68) rồi tiến vào (68–128) trong cùng một cảnh. Thẻ kể rung
  là một trong các "việc" của cú máy và cũng khuyên một cú mỗi cảnh; hai thứ ở đây nối tiếp nhau, không chồng lên
  nhau.
- **Cỡ cảnh trong 9:16.** Thẻ nói cảnh toàn thân nên giữ ngắn trong khung dọc; `xmas.py` là một cảnh toàn thân
  suốt 6 giây (nhân vật cao khoảng 41% khung), chỉ siết 5%.
- **Tên cỡ cảnh.** Các nguồn vạch ranh giới giữa các cỡ khác nhau; lưu bằng chỗ cắt nhân vật thay vì bằng tên.
