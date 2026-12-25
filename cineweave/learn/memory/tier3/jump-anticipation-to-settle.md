---
id: jump-anticipation-to-settle
title: Diễn hoạt một cú nhảy - lấy đà, bật, cung bay, tiếp đất, lắng
area: animation
uses: [sk:anim-jump-mechanics, sk:anim-anticipation-before-action, sk:anim-squash-stretch-volume, sk:anim-slow-in-slow-out-spacing, sk:anim-arcs-for-in-betweens, sk:anim-timing-ones-twos-threes, sk:anim-pose-to-pose-keys-breakdowns, sk:anim-overlap-chain-offset, sk:anim-exaggeration-with-restraint, sk:anim-solid-drawing-avoid-twins, sk:anim-follow-through-drag-settle, sk:anim-holds-and-moving-holds, sk:anim-fall-time-sets-scale, sk:anim-fall-spacing-odd-rule, sk:light-ground-shadow-length-and-contact, sk:scene-ground-contact-shadow, co:anticipation, co:squash-and-stretch, co:settle, co:extreme]
status: draft
---
## Khi nào dùng
Nhân vật đứng tại chỗ nhảy lên (với lấy một vật, nhảy mừng) rồi đáp xuống gần chỗ cũ, cần thấy rõ sức nặng: nhún
lấy đà, duỗi bật, treo ở đỉnh, rơi nhanh dần, gối hấp thụ, đứng dậy rồi lắng. Dùng cùng khung dựng dáng của
`block-action-pose-to-pose-timing`. Chưa phủ: nhảy xa có chạy đà, nhảy từ trên cao xuống.

## Các bước
1. Xác định hông là phần dẫn của cú nhảy và không cho nó trễ; tay, đầu, phần mềm đi theo sau.
   (sk:anim-overlap-chain-offset)
2. Chốt đích của cú nhảy trước (bàn tay phải chạm tới đâu ở đỉnh) rồi tính ngược ra độ cao gốc nhân vật. (suy ra)
   — `xmas.build` tính `apex` từ vị trí ngôi sao.
3. Dáng 1 — đứng nghỉ. (sk:anim-jump-mechanics)
4. (Tuỳ chọn) trước khi nhún, nhón người lên một chút: lấy đà cho cú lấy đà. (sk:anim-anticipation-before-action)
5. Dáng 2 — nhún lấy đà: hạ hông, hai bàn chân **vẫn bám đất**, tay kéo ra sau. Đi vào dáng này chậm, rời nó nhanh.
   Nhảy càng cao thì nhún càng sâu / càng lâu. (sk:anim-jump-mechanics, sk:anim-anticipation-before-action,
   co:anticipation)
6. Ép người khi nhún và bù bề ngang để khối không đổi; phần cứng (sọ) biến dạng ít hơn thân.
   (sk:anim-squash-stretch-volume, co:squash-and-stretch)
7. Dáng 3 — bật: người duỗi hết, cao nhất khi chân còn chạm đất, tay vung về trước / lên. Giãn dọc theo hướng đi.
   (sk:anim-jump-mechanics, sk:anim-squash-stretch-volume)
8. Trên không, gốc nhân vật đi theo parabol. (sk:anim-arcs-for-in-betweens, sk:anim-fall-time-sets-scale)
9. Spacing lúc lên: bước lớn nhất ngay sau khi rời đất, nhỏ dần về đỉnh; người treo một thoáng ở đỉnh.
   (sk:anim-slow-in-slow-out-spacing, sk:anim-jump-mechanics)
10. Dáng 4 — đỉnh: cổ chân co lên, tay với về trước; hình trở lại gần trung tính vì ở đây chuyển động chậm. Không để
    hai chân duỗi thõng xuống đất. (sk:anim-jump-mechanics, sk:anim-squash-stretch-volume, co:extreme)
11. Spacing lúc rơi: bước lớn dần cho tới khi chạm đất; bước cuối trước khi chạm là bước lớn nhất, không hãm.
    (sk:anim-slow-in-slow-out-spacing, sk:anim-fall-spacing-odd-rule)
12. Dáng 5 — chạm đất: đặt bàn chân đúng trên vạch đất, dưới thân, **trước** rồi mới tính tới chuyện ép người.
    (sk:anim-jump-mechanics)
13. Dáng 6 — hấp thụ: hạ hông, gập gối, tay hạ xuống; ép mạnh nhưng chỉ giữ rất ngắn.
    (sk:anim-jump-mechanics, sk:anim-squash-stretch-volume)
14. Dáng 7 — hồi: đứng dậy; cho dáng vọt quá một chút (dáng nhấn) rồi lắng về dáng nhẹ hơn và giữ dáng đó.
    (sk:anim-jump-mechanics, sk:anim-exaggeration-with-restraint, co:settle)
15. Nhịp phơi: đoạn từ bật tới hết tiếp đất vẽ on ones; trước và sau đó on twos. (sk:anim-timing-ones-twos-threes)
16. Thêm breakdown cho đúng khung chân rời đất và khung chân chạm đất, và cho độ cong sống lưng lúc bật và lúc đáp;
    giữ ít nhất một dáng do mình đặt mỗi 4 khung. (sk:anim-jump-mechanics, sk:anim-pose-to-pose-keys-breakdowns)
17. Cho hai tay lệch nhau (góc hoặc nhịp), không soi gương. (sk:anim-solid-drawing-avoid-twins)
18. Phần mềm (khăn, tóc, quả bông): bị bỏ lại khi bật, vung quá đà khi đáp, lắng trong lúc giữ dáng cuối — xem
    `follow-through-hair-cloth-staggered-stops`. (sk:anim-follow-through-drag-settle)
19. Giữ dáng cuối đủ lâu để đọc. (sk:anim-holds-and-moving-holds)
20. Bóng dưới chân nhỏ lại và nhạt đi theo độ cao. (suy ra) Bóng tiếp xúc sát chân chỉ có khi chân chạm đất:
    sk:light-ground-shadow-length-and-contact, sk:scene-ground-contact-shadow.

## Tham số khi vẽ bằng mã
Số khung của ba phiên bản (24 fps):

| mốc | bài tập 40 khung (nguồn) | vòng lặp 32 khung (nguồn) | `xmas.py` (mã) |
|---|---|---|---|
| đứng nghỉ / nhón | 1 | 10 (hơi nhổm lên) | 36 (nhón) |
| nhún sâu nhất | 9 | 17 | 43 |
| bật, chân còn chạm đất | 13 | 22 | 46 |
| rời đất | (không nêu) | 24 | sau 46 |
| đỉnh | 20 | 27 | 54 |
| chạm đất | 30 | 33 (= khung 1) | 62 |
| hấp thụ sâu nhất | 33 | 5 (nguồn gọi là lần nhún phụ) | 63, giữ ép tới 65 |
| hồi | 40 | — | 71 vọt quá, 79 lắng |

- Thời lượng từng chặng trong `xmas.py`: nhún 7 khung, bật 3, lên 8, rơi 8, hấp thụ 1–3, vọt lên 6, lắng 8.
- Parabol: `y = H · 4u(1 − u)`, `u = (f − f0) / T`, T = số khung bay (16 trong `xmas.JUMP`). Bước mỗi khung tính theo %
  của H, nửa lên: 23, 20, 17, 14, 11, 8, 5, 2 — giảm đều; nửa rơi là dãy đó đảo lại. Quan hệ H = g·T²/8 (suy ra từ
  rơi tự do): muốn nhảy cao gấp đôi với cùng "trọng lực" thì T dài gấp khoảng 1.4 lần.
- Từ luyện tập (`memory/practice.jsonl`): với 16 khung bay, độ cao 2.16 đơn vị (49% chiều cao nhân vật) trông như
  bay; hạ còn 1.66 đơn vị (38%) thì đạt.
- Ép-giãn dọc `sy` trong `xmas.py`: nhún 0.86, bật 1.15–1.16, đỉnh 1.10, rơi 1.06, chạm đất 0.80 → 0.84, vọt 1.06, về
  1.00. Nguồn không cho con số; thẻ `sk:anim-squash-stretch-volume` nêu khoảng khởi đầu ép 0.75–0.85, giãn 1.15–1.25
  và tự ghi là kinh nghiệm.
- Bù bề ngang: `char.py` dùng `sx = 1/√sy` (giữ thể tích khối tròn xoay); đầu chỉ nhận 45% biến dạng của thân.
- Hạ hông (`crouch`): 0.42 khi nhún (hông từ 1.04 xuống 0.62, tức hạ 40%), 0.34 khi hấp thụ.
- Mũi chân chúc xuống (`toe`): 45° lúc bật, 40° ở đỉnh, 25° khi rơi, 0° khi chạm. Nghiêng người (`lean`): +5° khi nhún,
  −6° khi bật, −13° ở đỉnh, +2° khi đáp.
- Kiểu đi tới từng dáng (`xmas.ease`): tới nhún `out` (vào chậm dần); tới bật `in` (rời nhún không hãm); tới đỉnh
  `out`; tới dáng rơi `in`; tới chạm đất `lin`; tới dáng nhấn `over`; tới dáng lắng `io`.
- Trễ của đầu và tay gần (`xmas.LAG`) bị **tắt** trong cú nhảy (khung 40–64) vì bàn tay phải tới đúng đích.
- On ones: khung 44–66 (từ một khung sau dáng nhún tới hết hấp thụ).
- Bóng dưới chân: tỉ lệ và độ đục nhân với `k = 1/(1 + 0.9·y)`.

## Kiểm tra trước khi coi là xong
- [ ] Suốt lúc nhún, đế giày nằm đúng vạch đất: không nhấc, không trượt.
- [ ] Ở khung bật, người duỗi hết cỡ và mũi chân còn chạm đất.
- [ ] Chồng các hình lúc bay: gốc / hông nằm trên một parabol; hình dồn lại gần đỉnh, thưa dần về phía đất.
- [ ] Bước ngay trước khi chạm đất là bước lớn nhất của nửa rơi.
- [ ] Ở đỉnh, cổ chân co; không khung nào trên không có hai chân duỗi thẳng thõng xuống.
- [ ] Khung chạm đất: bàn chân đúng vạch đất, không lún xuống dưới; chỉ từ khung sau mới ép người.
- [ ] Khi ép, người nở ngang; khi giãn, người thon lại; đầu đổi hình ít hơn thân.
- [ ] Cú nhảy không lềnh bềnh: nhún đủ sâu, bật đủ mạnh, đỉnh chậm, rơi nhanh.
- [ ] Hai tay không soi gương nhau ở bất kỳ dáng chính nào.
- [ ] Sau khi thân đã đứng yên, khăn / tóc còn vung thêm vài khung rồi mới dừng.
- [ ] Dáng cuối giữ ít nhất 6 khung trước khi sang hành động khác.

## Chỗ các nguồn nói khác nhau
- **Hai bảng số khung.** Cả hai đều trong `doc:animation-principles-timing`. Bài tập viết: nhún 8 khung, bật thêm 4,
  lên đỉnh thêm 7, rơi 10, hấp thụ 3, hồi 7 (tổng 40). Vòng lặp của lab: từ lúc rời đất tới đỉnh chỉ 3 khung, từ đỉnh
  tới đáp 6 khung, lại có thêm một lần nhún phụ (khung 5) trước lần nhún chính (khung 17). Không bảng nào là "chuẩn".
- **Lên và rơi có đối xứng không.** Ở cả hai bảng, chặng lên ngắn hơn chặng rơi (7 so với 10; 3 so với 6). Parabol trong
  `xmas.py` thì đối xứng (8 và 8). Một phần chênh lệch là do nguồn tính mốc "bật" khi chân còn trên đất; phần còn lại
  chưa có nguồn nào giải thích. Chưa có lần luyện tập nào so hai cách.
- **Bao nhiêu dáng.** Lab nêu ba dáng vàng (đáp, nhún, đỉnh) + breakdown; bài tập viết nêu bảy dáng.
- **Mức ép-giãn.** Nguồn không cho số. Khoảng 0.75–0.85 / 1.15–1.25 là kinh nghiệm ghi trong thẻ, không phải từ nguồn.
- **Công thức giữ thể tích.** Thẻ `sk:anim-squash-stretch-volume` ghi quy tắc 2D `sx · sy = 1`; `char.py` dùng
  `sx = 1/√sy` (nhẹ tay hơn về bề ngang). Nguồn chỉ nói "giữ thể tích", không nói công thức nào. Ghi cả hai.
- **Tay.** Bài tập viết mô tả một cánh tay (kéo ra sau, vung về trước); lab nói tay vung về trước rồi giơ quá đầu.
  Quy tắc tránh soi gương (`sk:anim-solid-drawing-avoid-twins`) đến từ phần nguyên tắc, không từ bài nhảy.
- **Ones hay twos cho cú nhảy.** Hai bài nhảy không nói; "đoạn nhanh và va chạm thì on ones" là quy tắc chung của
  phần nhịp (`sk:anim-timing-ones-twos-threes`).
