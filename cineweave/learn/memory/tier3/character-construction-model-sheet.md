---
id: character-construction-model-sheet
title: Dựng hình nhân vật từ khối cơ bản và lập bảng model bằng mã
area: sketch
uses: [sk:char-shape-language-pick, sk:char-head-height-proportions, sk:char-construct-from-volumes, sk:anim-appeal-readable-design, sk:char-line-of-action-first, sk:char-weight-shift-contrapposto, sk:anim-solid-drawing-avoid-twins, sk:char-silhouette-test, sk:colour-limited-palette-scheme, sk:char-model-sheet-turnaround, sk:char-stay-on-model, sk:age-child-versus-adult-cues, sk:head-ball-brow-and-centre-lines, sk:hand-mitten-block-then-split, sk:foot-wedge-three-blocks-then-boot, sk:torso-two-masses-tilt-lean-twist, sk:anim-balance-cog-over-feet, sk:head-three-quarter-far-side-compression, sk:head-profile-circle-muzzle-neck, co:model-sheet, co:head-unit, co:shape-language, co:off-model]
status: draft
---
## Khi nào dùng
Thiết kế một nhân vật mới, hoặc sửa nhân vật đang có, khi nhân vật được **vẽ lại trọn vẹn ở mỗi hình từ một bộ
tham số dáng** (như `studio/char.py`), và cần một bảng model để mọi hình về sau đều đúng tỉ lệ. Làm trước khi diễn
hoạt. Không dùng để tô màu / đánh bóng (xem `flat-colour-cel-shadow-coloured-line`).

## Các bước
1. Gọi tên tính cách cần truyền đạt rồi chọn một họ hình chủ đạo: tròn = thân thiện, mềm; vuông = vững, khoẻ;
   nhọn = nguy hiểm, nhanh. Dựng cả đầu, thân, khối tóc, đạo cụ theo họ hình đó; chỉ thêm họ thứ hai ở một chỗ.
   (sk:char-shape-language-pick, co:shape-language)
2. Chọn tổng chiều cao tính bằng số đầu và ghi các mốc (cằm, vai, hông, gối) theo đơn vị đầu. Muốn dễ thương hơn:
   sọ và mắt to, mũi miệng hàm nhỏ, tay chân ngắn và mập. (sk:char-head-height-proportions, co:head-unit,
   sk:age-child-versus-adult-cues)
3. Dựng từ khối trước khi có viền: sọ = cầu / bầu dục, thân = trụ hoặc nón, tay chân = ống, bàn tay bàn chân = khối
   đơn giản. Soát khối nào che khối nào. (sk:char-construct-from-volumes, sk:head-ball-brow-and-centre-lines,
   sk:hand-mitten-block-then-split, sk:foot-wedge-three-blocks-then-boot)
4. Trong mã, mỗi khối là một đường kín có tham số (elip, ống qua các khớp, đường cong qua vài điểm mốc), viết theo
   thứ tự từ sau ra trước. (suy ra) — cách làm của `char.draw_girl`.
5. Giữ khuôn mặt đủ đơn giản để đọc trong một cái liếc; bố cục từng dáng rõ, không rối. (sk:anim-appeal-readable-design)
6. Quyết định số đo nào không bao giờ đổi (đặt cứng trong hàm vẽ) và số đo nào được co giãn để diễn (đưa vào dict
   dáng). (sk:char-stay-on-model)
7. Với mỗi dáng: tìm đường hành động trước — một đường cong đơn từ đầu dọc sống lưng xuống chân trụ, cong quá tay
   một chút nếu dáng cứng — rồi mới treo thân, hông, đầu, tay chân lên nó. (sk:char-line-of-action-first)
8. Dáng đứng: chọn chân trụ, nâng hông bên đó, nghiêng vai ngược lại; phá mọi đối xứng gương giữa hai tay, hai
   chân (góc, độ cao hoặc nhịp khác nhau). (sk:char-weight-shift-contrapposto, sk:anim-solid-drawing-avoid-twins,
   sk:torso-two-masses-tilt-lean-twist, sk:anim-balance-cog-over-feet)
9. Thử bóng đen: tô cả hình một màu, bỏ nét trong; hỏi còn nhận ra nhân vật và việc nó đang làm không. Tay hay
   đạo cụ chìm trong thân thì đưa ra ngoài viền. Thử lại ở cỡ nhỏ. (sk:char-silhouette-test)
10. Chốt bảng màu: một hue chủ đạo, vài hue phụ, một điểm nhấn trái nhiệt độ, còn lại là trung tính; ghi **mọi** màu
    nhân vật dùng vào một chỗ duy nhất. (sk:colour-limited-palette-scheme, sk:char-model-sheet-turnaround)
11. Lập bảng model: (a) bảng dựng hình trước + nghiêng có mốc đơn vị đầu; (b) xoay đầu trước / 3/4 / nghiêng / sau,
    nối bằng đường gióng ngang qua tâm mắt, mày, cằm, vai; (c) xoay thân; (d) bảng màu; (e) khoảng sáu biểu cảm;
    (f) bốn–năm dáng toàn thân đặc trưng. (sk:char-model-sheet-turnaround, co:model-sheet,
    sk:head-three-quarter-far-side-compression, sk:head-profile-circle-muzzle-neck)
12. Soát on-model trên hình đã render: đo số đầu và độ cao các mốc, so với bảng dựng; màu chỉ lấy từ bảng màu.
    Soát cả tay, chân, trang phục chứ không chỉ mặt. (sk:char-stay-on-model, co:off-model)

## Tham số khi vẽ bằng mã
Số đo dưới đây là của nhân vật hiện có trong `studio/char.py` (đo từ mã, gốc toạ độ ở giữa hai bàn chân):
- Cao toàn bộ khoảng 4.4 đơn vị (kể cả quả bông mũ); đỉnh sọ 3.94; cằm 2.33; tâm đầu 3.14; vai 2.20; hông 1.04.
- Sọ cao 1.6, rộng 1.72 → **khoảng 2.5 đầu** tới đỉnh sọ (2.75 nếu tính cả mũ): nằm trong khoảng chibi 2–3 đầu
  của nguồn. Chân (hông tới đất) 0.65 đầu; tay (vai tới hết bao tay) khoảng 1 đầu.
- Mắt: tâm thấp hơn tâm đầu 0.20, hai mắt cách trục ±0.335, bán kính 0.15 × 0.215 → mắt cao 27% chiều cao sọ.
- Mốc của nguồn để so: người lớn 7.5 đầu, lý tưởng 8, anh hùng 8.5; cách điệu khoảng 6.75; chân 3.5–4 đầu, tay
  khoảng 3 đầu (cho dáng tả thực); chibi: đầu chiếm 1/3 đến 1/2 chiều cao.
- Dict dáng (`char.REST`): `x, y, sy` (ép-giãn dọc), `lean` (độ), `crouch` (0..0.45), `head_tilt, yaw, pitch`,
  `arm_f, arm_n` (cặp góc cánh tay / cẳng tay, độ; 0 = sang phải, 90 = lên), `toe`, `spread`, `eyes, happy, mouth,
  brow`, `star, front`, `tail, pom`. Mọi số đo khác là hằng trong `draw_girl`.
- Phá "twins" bằng số: hai tay lệch nhau vài độ, ví dụ `AWE`: `arm_f=(-66, 78)`, `arm_n=(-112, 104)` trong `xmas.py`.
- Đường gióng trên bảng xoay: vẽ đường ngang ở y của tâm mắt (2.94), mày (khoảng 3.30), cằm (2.33), vai (2.20).
- Bố cục bảng (`studio/sheet.py`, khung 9 × 16 đơn vị): 4 hình cao 4.4 ở (±2.2, 0.6) và (±2.2, -6.2), tỉ lệ 1.0.
- Thử bóng đen bằng mã: vẽ lại đúng dáng đó với mọi `fill_color` cùng một màu và tắt nét (`line=False`).
- Từ luyện tập (`memory/practice.jsonl`): tay vẽ bằng hai đoạn thẳng thì viền tự cắt nhau ở khuỷu; đổi sang ống cong
  (`gk.bezier` + `char.tube`) thì hết. Bước thử bóng đen bằng render một màu **chưa từng được chạy**.
- Giới hạn hiện tại của `char.py`: chỉ có một góc nhìn (gần chính diện, `yaw` 0–0.4 dịch nét mặt); đã có `hip_shift`
  (hông lệch so với chân) và `shoulder_tilt` (đường vai nghiêng quanh tâm ngực), bên cạnh `lean` và `spread`; `sheet.py` mới có 4 dáng × 2 ánh sáng, chưa có
  bảng xoay, bảng biểu cảm, bảng dựng hình có mốc.

## Kiểm tra trước khi coi là xong
- [ ] Đo trên hình render: số đầu và độ cao cằm / vai / hông khớp bảng dựng ở mọi dáng (trừ dáng ép-giãn có chủ ý).
- [ ] Bóng đen của từng dáng chính vẫn cho biết nhân vật là ai và đang làm gì, kể cả khi thu nhỏ còn 1/4.
- [ ] Một họ hình chủ đạo nhận ra được; không trộn đều cả ba họ.
- [ ] Không dáng nào có hai tay hoặc hai chân soi gương nhau.
- [ ] Dáng đứng: hông cao bên nào thì vai thấp bên đó; đường hành động là một đường cong đơn, không thẳng đơ.
- [ ] Mắt, mày, cằm, vai nằm trên cùng đường gióng ngang ở mọi góc nhìn của bảng xoay.
- [ ] Mọi màu trên hình đều có trong bảng màu; đếm số hue: một hue chiếm ưu thế rõ.
- [ ] Bảng model có đủ: dựng hình, xoay đầu (ít nhất trước, 3/4, nghiêng, sau), màu, khoảng 6 biểu cảm, 4–5 dáng.

## Chỗ các nguồn nói khác nhau
- **Số đầu cho trẻ em / nhân vật hoạt hình thường.** `doc:character-sketch-colour` chỉ cho chibi (2–3 đầu), một ví
  dụ cách điệu (khoảng 6.75) và canon tả thực (7.5 / 8 / 8.5). Khoảng giữa 3 và 6.75 không có số: là lựa chọn thiết kế.
- **Đường hành động chữ C hay chữ S.** Bài về line of action (cùng `doc:character-sketch-colour`) bảo tránh đường
  chính hình S hoặc ngoằn ngoèo; ở chỗ khác trong cùng bộ ghi chú, đường S lại được nêu như một đường cong bố cục
  chung. Thẻ `sk:char-line-of-action-first` ghi cả hai và giữ S cho nhịp phụ.
- **Đối xứng.** `doc:animation-principles-timing` khuyên khuôn mặt cân đối / kiểu em bé để dễ mến (appeal), và cũng
  khuyên phá đối xứng trái-phải của **dáng** (tránh twins). Hai lời khuyên nhằm vào hai thứ khác nhau: thiết kế mặt
  và tư thế; đừng áp cái này lên cái kia.
- **Thử bóng đen.** Bước "đưa tay chân ra khỏi khối thân" là cách hiểu thông dụng trong nghề, các trang đã đọc không
  viết ra; thẻ `sk:char-silhouette-test` tự ghi đó là kinh nghiệm.
- **Mặt sau.** Hai bài hướng dẫn đều dựng mặt sau từ bản lật của mặt trước, và đều nói phải sửa lại (gáy, tư thế,
  ngón tay ngón chân). Chưa có số đo nào cho việc này.
- **Độ "chặt" của model** (được lệch bao nhiêu khi diễn): nguồn coi là quyết định của đạo diễn, không cho con số.
