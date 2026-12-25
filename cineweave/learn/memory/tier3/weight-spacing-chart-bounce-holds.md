---
id: weight-spacing-chart-bounce-holds
title: Sức nặng và spacing - từ timing chart ra phân số vị trí, bóng nảy, nặng với nhẹ, moving hold, soát cung
area: animation
uses: [sk:anim-timing-first-then-spacing, sk:anim-timing-chart-read-write, sk:anim-chart-to-position-fractions, sk:anim-slow-in-slow-out-spacing, sk:anim-fall-spacing-odd-rule, sk:anim-fall-time-sets-scale, sk:anim-bounce-plan-arcs-and-frames, sk:anim-bounce-decay-restitution, sk:anim-ball-material-by-bounce, sk:anim-squash-stretch-volume, sk:anim-holds-and-moving-holds, sk:anim-follow-through-drag-settle, sk:anim-overlap-chain-offset, sk:anim-tail-c-s-reversal, sk:anim-balance-cog-over-feet, sk:anim-walk-hip-bounce-and-sway, sk:anim-flour-sack-attitude, sk:anim-smear-multiples-fast-action, sk:anim-track-point-check-spacing, sk:anim-arcs-for-in-betweens, sk:anim-timing-ones-twos-threes, co:timing-vs-spacing, co:timing-chart, co:halves-and-quarters, co:thirds, co:favour, co:odd-rule, co:fourth-down-at-half-time, co:coefficient-of-restitution, co:squash-and-stretch, co:moving-hold, co:centre-of-gravity, co:base-of-support, co:smear-frame, co:successive-breaking-of-joints, co:wave-principle]
status: draft
---
## Khi nào dùng
Một chuyển động đã có dáng chính nhưng trông không có trọng lượng, trôi, máy móc hoặc "sai cỡ": cần quyết định số
khung, rồi đặt từng hình giữa hai dáng theo một quy luật chia quãng gọi được tên. Dùng cho bài tập bóng nảy, mọi
cú rơi và nảy của nhân vật hay đạo cụ, cách phân biệt vật nặng với vật nhẹ, dáng giữ còn sống, và bước soát cung
bằng cách dò một điểm. Khung dựng dáng ở `block-action-pose-to-pose-timing`; áp vào một cú nhảy của nhân vật ở
`jump-anticipation-to-settle`; phần mềm bám theo ở `follow-through-hair-cloth-staggered-stops`.

## Các bước
**Timing trước, spacing sau**
1. Cho hành động một số khung lấy từ ngân sách (quay đầu, với tay nhanh, va chạm, lắng của vật nặng, giữ dáng), rồi
   chọn ones hay twos — thế là chốt số hình. (sk:anim-timing-first-then-spacing, sk:anim-timing-ones-twos-threes,
   co:timing-vs-spacing)
2. Với mỗi cặp dáng chính chọn một kiểu chia quãng: đều, chậm lúc rời, chậm lúc tới, hoặc chậm cả hai đầu. Để một
   đầu của chuyển động dứt khoát hơn đầu kia thay vì hãm mạnh cả hai đầu ở mọi nơi.
   (sk:anim-timing-first-then-spacing, sk:anim-slow-in-slow-out-spacing)
3. Xem ở đúng tốc độ. Thấy sai thì **đổi spacing trước**; chỉ đổi số khung khi chính thời lượng sai.
   (sk:anim-timing-first-then-spacing)

**Timing chart và phân số vị trí**
4. Ghi chart trên mỗi dáng chính: một đoạn thẳng giữa hai số key, mỗi vạch là một hình. Đặt vạch bằng cách chia
   đôi lồng nhau (hình giữa trước, rồi nửa của các quãng còn lại), dồn vạch về phía key nào thì chậm ở phía đó.
   (sk:anim-timing-chart-read-write, co:timing-chart, co:halves-and-quarters)
5. Chia ba khi cần nhịp đều nằm giữa "một in-between" và "ba in-between"; đánh dấu "favour" khi một in-between
   duy nhất phải nằm sát một key để đệm cho nó; bỏ trống một số để chỉ hình trước được giữ.
   (sk:anim-timing-chart-read-write, co:thirds, co:favour)
6. Vẽ in-between theo thứ tự của chart (hình giữa trước), không theo thứ tự số. (sk:anim-timing-chart-read-write)
7. Khi vẽ bằng mã, đổi chart thành phân số vị trí (0 = key đầu, 1 = key sau): đều k/N; chậm lúc tới bằng cách chia
   đôi dần về key sau; chậm lúc rời thì ngược lại; chậm hai đầu bằng đường bậc hai trên mỗi nửa; trọng lực u² khi
   rơi, 1 − (1 − u)² khi lên. Nhân phân số với hiệu hai giá trị key cho **mọi** tham số được diễn.
   (sk:anim-chart-to-position-fractions)
8. Không dùng một danh sách hãm cho mọi chuyển động; cú rơi xuống đất dùng danh sách trọng lực, không có hãm lúc
   tới. (sk:anim-chart-to-position-fractions)

**Rơi và nảy**
9. Chia quãng một cú rơi theo quy tắc số lẻ: các khoảng cách lớn dần 1, 3, 5, 7… tính từ đỉnh; sau k trong N bước
   vật đã rơi (k/N)² quãng. Khi dựng pose-to-pose: breakdown ở nửa thời gian chỉ nằm một phần tư quãng tính từ
   đỉnh. Quãng lên là quãng rơi đảo ngược. Chiều ngang chia đều. (sk:anim-fall-spacing-odd-rule, co:odd-rule,
   co:fourth-down-at-half-time)
10. Lấy thời gian rơi để định cỡ thế giới: quyết định độ cao thật rồi tính số khung từ đỉnh tới đất; một cú nhảy
    lên rồi xuống dài gấp đôi. Rơi lâu từ độ cao thấp đọc thành trọng lực mặt trăng; rơi nhanh quá thì vật trông
    nhỏ như đồ chơi. (sk:anim-fall-time-sets-scale)
11. Lên kế hoạch chuỗi nảy trước khi vẽ: đường đất, một chuỗi cung thấp dần và ngắn dần; đánh dấu mọi điểm chạm và
    mọi đỉnh; cho lần nảy đầu một số khung, các lần sau ít dần; đỉnh nằm giữa hai lần chạm về thời gian.
    (sk:anim-bounce-plan-arcs-and-frames)
12. Diễn quãng tiến ngang tách khỏi độ cao. Đồ thị độ cao phải nhọn ở điểm chạm, tròn ở đỉnh; đáy tròn (hãm vào mặt
    đất) làm bóng trôi. (sk:anim-bounce-plan-arcs-and-frames)
13. Cho chuỗi nảy tắt dần bằng một hệ số e theo chất liệu: độ cao lần sau = e² × lần trước, số khung lần sau = e ×
    lần trước; quãng ngang rút theo số khung; dừng khi một lần nảy quá ngắn, cho lăn hoặc nằm yên.
    (sk:anim-bounce-decay-restitution, co:coefficient-of-restitution)

**Nặng với nhẹ**
14. Mọi vật rơi theo cùng spacing trọng lực; sức nặng hiện ra **sau** cú chạm: nặng và cứng — nảy một lần vài phân,
    không ép, dừng nhanh; nhẹ và nảy — nhiều lần, cao, nhịp nhanh; cao su mềm — ép rõ lúc chạm, nảy vừa; rất nhẹ và
    to — lơ lửng, nhiều lần nảy mềm. (sk:anim-ball-material-by-bounce)
15. Với nhân vật: vật nặng cần nhiều khung hơn để khởi động và dừng, lắng lâu hơn; vật nhẹ dừng gọn.
    (sk:anim-timing-first-then-spacing, sk:anim-follow-through-drag-settle)
16. Ép–giãn giữ thể tích: giãn dọc hướng đi ở hình cuối trước khi chạm và hình đầu sau khi chạm; ép **chỉ ở hình
    chạm**, đáy nằm trên đường đất; tròn lại ở đỉnh và các hình chậm quanh đỉnh. Đặt một key tròn hoặc giãn ngay
    trước khi chạm để nội suy không ép sớm. Vật cứng không ép. (sk:anim-squash-stretch-volume,
    co:squash-and-stretch)
17. Thăng bằng ở dáng giữ: đường dọi từ trọng tâm (hơi trên khớp háng, lệch về phía tay giơ, thân gập hay vật đang
    mang) phải rơi trong chân đế; mang nặng phía trước thì ngả sau; muốn nhấc một chân thì dời hông sang chân kia
    trước. Chỉ khi đang chuyển động đường dọi mới được ra ngoài. (sk:anim-balance-cog-over-feet,
    co:centre-of-gravity, co:base-of-support)
18. Nhấc vật nặng: dồn chân vào dưới vật, hạ người cuộn thành chữ C quanh vật, nhún thêm một chút làm lấy đà, hông
    đi trước rồi chuyển động truyền dọc sống lưng ra tay, đạp chân lên và lưng lật từ C sang cong ngược; bàn tay
    dính vào vật ở mọi hình. (sk:anim-walk-hip-bounce-and-sway)
19. Thử "bao bột": rút nhân vật về một khối mềm không mặt, cho làm một hành động đơn 3–5 giây; nếu thái độ và sức
    nặng không đọc được từ khối đó thì lỗi ở dáng và nhịp, không ở mặt. (sk:anim-flour-sack-attitude)

**Dừng, giữ, phần đi theo**
20. Tới một dáng quan trọng rồi thì giữ đủ lâu để đọc, dưới dạng moving hold: đặt một key "gần tới" vài khung
    trước khung tới F, chép dáng cực sang khoảng F + 20, và cho các phần trôi rất nhẹ giữa hai key ấy **cùng
    chiều** với chuyển động vừa dẫn vào; lệch độ trôi theo từng phần. (sk:anim-holds-and-moving-holds,
    co:moving-hold)
21. Dừng có vọt quá bằng ba key: dáng cực hơi quá đích theo chiều đang đi, một lần quay về nhỏ hơn dừng hụt trước
    đích, rồi đích, hãm vào. Các phần tới đích so le từ lõi ra ngoài. (sk:anim-follow-through-drag-settle,
    sk:anim-overlap-chain-offset, co:successive-breaking-of-joints)
22. Đuôi, khăn, tóc đuôi ngựa trên thân đang nảy: thân lên thì đuôi kéo lê phía dưới thành chữ C; thân ở đỉnh thì
    gốc đã theo thân còn ngọn vẫn đi lên — chữ S; thân rơi thì lật thành C ngược; trước khi chạm đất đuôi quất;
    ngọn đi lại đường của gốc, muộn vài khung. (sk:anim-tail-c-s-reversal, co:wave-principle)

**Chuyển động rất nhanh**
23. Một cú di chuyển chỉ một tới ba khung mà nhảy hình thì thêm **một** hình nối: hình kéo dài (smear) nằm trên
    cung, hoặc vài bản sao không biến dạng xoè dọc đường đi; hiện một khung rồi vào thẳng dáng tới sạch.
    (sk:anim-smear-multiples-fast-action, co:smear-frame)

**Soát cung và quãng**
24. Chọn một điểm đại diện (tâm bóng, chóp mũi, hông, cổ tay, bàn chân, ngọn đuôi, vật đang mang) và đánh dấu vị
    trí của nó ở **mọi** khung. Đường đi phải là một đường cong sạch, chỉ gãy góc ở chỗ va chạm; các khoảng cách
    phải lớn dần, nhỏ dần hoặc đều đúng như chart nói, không khoảng nào lạc nhịp.
    (sk:anim-track-point-check-spacing, sk:anim-arcs-for-in-betweens)
25. Khung nào lệch đường thì dời hình đó; quãng sai thì chia lại các hình sẵn có trước khi thêm hình. Làm từ hông ra
    ngoài: hông, ngực, đầu, rồi tay chân. (sk:anim-track-point-check-spacing)

## Tham số khi vẽ bằng mã
- Ngân sách ở 24 fps: quay đầu 10–16 khung; với tay nhanh 6–10; va chạm 2–4; lắng của vật nặng 10–20+; giữ 4–8
  khung quanh một dáng kể chuyện. Giữ tối thiểu 6 khung (2–5 khung trông như lỗi); biểu cảm 12, thoải mái 16–18.
- Chart → thời lượng: số hình × nhịp phơi (7 hình on twos = 14 khung). Thứ tự vẽ ví dụ: key 40 và 46 → 42, 41,
  43, 44, 45.
- Phân số: đều k/N; chậm lúc tới 1/2, 3/4, 7/8; chậm hai đầu 2u² (u ≤ 1/2) và 1 − 2(1 − u)² (sau đó) — 8 bước: 0,
  .031, .125, .281, .5, .719, .875, .969, 1; trọng lực u² và 1 − (1 − u)²; favour ở khoảng 1/4–1/3 hoặc 2/3–3/4
  (heuristic, not from source).
- Rơi: tỉ lệ khoảng cách từ đỉnh 1 : 3 : 5 : 7 : 9; rơi 4 bước = 1/16, 4/16, 9/16, 16/16; nửa thời gian = 1/4 quãng.
- Thời gian rơi: số khung từ đỉnh tới đất = 24 × √(2 × độ cao / 9.8): 0.3 m = 6 khung; 1.2 m = 12 khung; khoảng 5 m
  = 24 khung. Sai nhịp 20% đã đủ đổi cỡ cảm nhận.
- Nảy: lần đầu 12–16 khung cho bóng nhỏ nhanh, tới 24 cho lần nảy một giây; chuỗi ví dụ 14, 11, 8 khung. Hệ số e:
  khoảng 0.75 cho bóng tennis hay bóng rổ, khoảng 0.9 cho bóng bàn, gần 0 cho bóng bowling; với e = 0.75: độ cao
  100, 56, 32, 18%, số khung 24, 18, 13.5, 10 (số học của người ghi chép). Dừng khi một lần nảy ngắn hơn khoảng 4
  khung (heuristic, not from source). Bóng rất nhẹ: thêm hình quanh đỉnh cho nó treo (heuristic, not from source).
- Ép–giãn 2D: sx · sy = 1 (ví dụ rộng × 1.25, cao × 0.8); mức ép sy 0.75–0.85, giãn 1.15–1.25 (heuristic, not from
  source).
- Moving hold: key "gần tới" khoảng 3 khung trước F; chép dáng sang khoảng F + 20. Tới đích so le, ví dụ hông khung
  20, ngực 22, đầu 23–24, tóc 30. Lắng của vật nặng 10–20+ khung; mỗi nhịp vung khoảng nửa nhịp trước, 2–3 nhịp.
- Đuôi: ngọn trễ sau gốc 2–4 khung cho cái đuôi dài bằng thân; lắng qua 2–3 lần đổi C/S (cả hai heuristic, not from
  source). Chuỗi khớp: mỗi khớp trễ 1–3 khung sau khớp mẹ.
- Smear: 1 khung, tối đa 2; bản sao 2–4 (heuristic, not from source). Bao bột — cú nhảy: khung 1 bắt đầu, 9 lấy
  đà, 13 rời đất, 17 đỉnh có treo ngắn.
- Trọng tâm: khoảng 10 cm trên khớp háng ở người lớn đứng.
- `xmas.ease`: "lin" = u; "in" = u²; "out" = 1 − (1 − u)²; "io" = u²(3 − 2u) (smoothstep); "over" = 1 + 1.7(u − 1)³ +
  0.7(u − 1)², đỉnh 1.018 ở u ≈ 0.72 (vọt quá 1.8% rồi về). Mỗi chặng trong `KEYS` ghi kiểu đi **tới** dáng đó: chặng
  vào dáng lấy đà "out", vào dáng bật "in", lên đỉnh "out", rơi "in", chạm đất "lin", dáng nhấn "over".
- `xmas.root_at`: cú nhảy `JUMP = (46, 62)`, 16 khung, `y = apex · 4u(1 − u)` với apex 1.66 đơn vị — đúng danh sách
  trọng lực (8 khung lên, 8 khung rơi, không hãm trước khi chạm). Quãng ngang: tới sát cây theo "out" ở nửa đầu,
  lùi 0.34 theo "io" ở nửa sau. Cú nhún mừng `HOP2 = (100, 110, 0.32)`: 10 khung cho độ cao 0.32.
- Quy ra cỡ thật: rơi 8 khung ứng với 0.54 m; nếu 1.66 đơn vị = 0.54 m thì 1 đơn vị ≈ 0.33 m và nhân vật (4.26 đơn
  vị tới đỉnh mũ) cao khoảng 1.4 m — hợp một đứa trẻ. Cùng thang đó, cú nhún 0.32 đơn vị (≈ 0.10 m) chỉ cần khoảng
  7 khung cả lên lẫn xuống.
- `char._skeleton`: `sx = 1/√sy` (giữ thể tích khối tròn xoay, không phải diện tích 2D); đầu chỉ nhận 45% biến dạng.
  Trong `xmas.KEYS`: lấy đà sy 0.86, bật 1.15–1.16, đỉnh 1.10, rơi 1.06 (khung 61), chạm đất 0.80 (khung 63) giữ
  0.84 tới 65, dáng nhấn 1.06.
- Giữ dáng trong `xmas.py`: HOLD 1 → 14 → 30 (sy 1.0 → 1.015 → 1.0, đầu nghiêng 0 → 2° → 0); AWE 79 → 94 (15 khung,
  đầu nghiêng −3° → 3°, miệng 0.42 → 0.7); cộng nét rung nhẹ (boil 0.006).
- Nhịp phơi: on twos, riêng 44–66 và 98–112 on ones.

## Kiểm tra trước khi coi là xong
- [ ] Dò tâm vật (hoặc hông) qua mọi khung của cú rơi: các khoảng cách dọc lớn dần đều tới tận khung chạm; khoảng
      lớn nhất là khoảng kết thúc ở điểm chạm.
- [ ] Đồ thị độ cao: nhọn ở mỗi điểm chạm, tròn ở mỗi đỉnh; các khoảng cách ngang bằng nhau.
- [ ] Chuỗi nảy: mỗi lần thấp hơn và ít khung hơn lần trước theo cùng một tỉ lệ; không có hai lần bằng nhau.
- [ ] Hình ép chỉ có ở khung chạm (và khung giữ ngay sau nếu cố ý); khung ngay trước khung chạm còn giãn hoặc
      tròn; đáy hình ép nằm trên đường đất.
- [ ] Đo diện tích (hoặc sx · sy) ở hình ép và hình giãn: không phồng, không teo thấy được.
- [ ] Đặt hai phiên bản nặng và nhẹ cạnh nhau: người xem chỉ ra được cái nào nặng mà không cần chú thích.
- [ ] Số khung từ đỉnh tới đất khớp với độ cao thật định cho cảnh (lệch dưới 20%).
- [ ] Mỗi dáng giữ: ít nhất 6 khung, có trôi nhẹ cùng chiều chuyển động trước đó, không phần nào đứng im tuyệt đối,
      không trôi nhiều tới mức hết là một dáng.
- [ ] Ở mỗi dáng giữ, đường dọi từ trọng tâm rơi giữa hai mép ngoài bàn chân.
- [ ] Vết của hông, đầu, cổ tay là đường cong sạch; không in-between nào nằm trên dây cung thẳng giữa hai key.
- [ ] Smear (nếu có): đúng một khung, nằm trên cung, khung sau là dáng sạch.

## Chỗ các nguồn nói khác nhau
- **"Slow in" và "slow out" gọi ngược nhau.** `doc:weight-spacing-exercises` nhắc rằng cách gọi cổ điển (chậm lúc
  **rời** key = slow out) ngược với cách phần mềm đặt tên ease in / ease out. Trong mã nên gọi theo hành vi ("chậm
  lúc rời", "chậm lúc tới"); `xmas.ease` dùng "in" = chậm lúc đầu, "out" = chậm lúc cuối.
- **Đường hãm hai đầu.** Thẻ cho đường bậc hai ghép (2u², 1 − 2(1 − u)²); `xmas.ease("io")` dùng smoothstep
  (ở u = 0.25 cho 0.156 thay vì 0.125): khởi động nhanh hơn một chút, khác biệt nhỏ.
- **Giữ thể tích.** Thẻ: trong 2D giữ diện tích, sx · sy = 1. `char._skeleton` dùng `sx = 1/√sy`, tức sx² · sy = 1:
  ở sy 0.80 bề ngang chỉ ×1.12 thay vì ×1.25, diện tích hình còn 89%. Playbook `jump-anticipation-to-settle` đã
  ghi cả hai công thức; theo quy tắc 2D của thẻ thì hình trong mã hơi teo lúc ép.
- **Ép kéo dài bao lâu.** Thẻ: ép chỉ ở hình chạm, rất ngắn. `xmas.py`: chân chạm ở khung 62 (sy đã 0.93), ép sâu
  nhất 0.80 ở khung 63 và còn 0.84 tới khung 65 — ba bốn khung, vì ở nhân vật nó gộp cả việc gối hấp thụ.
- **Cú nhún thứ hai trôi hơn cú nhảy chính.** Tính theo thang của cú nhảy chính, cú nhún 0.32 đơn vị nên dài
  khoảng 7 khung; mã cho 10 khung (dài hơn 43%). Thẻ `sk:anim-fall-time-sets-scale` nói lệch 20% đã đổi cảm nhận
  về cỡ, nhưng cũng nói đây là mốc để phán đoán chứ không phải luật.
- **Moving hold dài bao nhiêu.** Thẻ: chép dáng sang khoảng F + 20; giữ quá một giây thì dài trừ khi gây cười. Mã:
  15–16 khung mỗi chặng giữ. Cùng thẻ lại nói biểu cảm 12 khung, 16–18 là thoải mái, 24+ là quá dài.
- **Số nhịp lắng theo chất liệu.** Bảng "nặng cứng: biên độ nhỏ, một nhịp; nhẹ lỏng: biên độ lớn, hai ba nhịp" là
  của người đọc (heuristic, not from source).
- **Chuỗi nảy mẫu không đúng một hệ số.** Chuỗi 14, 11, 8 khung của bài dạy cho tỉ lệ 0.79 rồi 0.73, không phải
  một e cố định; con số e lấy từ vật lý, bài dạy làm bằng mắt.
- **Không có số trong nguồn:** vị trí "favour", mức ép và giãn, độ trễ của ngọn đuôi, số bản sao của multiples,
  ngưỡng dừng nảy, độ ngả người khi mang nặng.
