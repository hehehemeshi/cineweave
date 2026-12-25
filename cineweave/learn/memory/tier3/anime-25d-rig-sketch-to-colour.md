---
id: anime-25d-rig-sketch-to-colour
title: Nhân vật anime dựng khối 2,5D - từ hồ sơ nhân vật tới một cảnh có bản phác chì và bản tô màu
area: pipeline
uses: [sk:char-head-height-proportions, sk:body-six-head-landmark-ladder, sk:body-teen-girl-width-set, sk:body-anime-short-torso-long-legs, sk:design-anime-read-vs-chibi-vs-western, sk:design-detail-budget-seventy-thirty, sk:costume-outfit-palette-and-signature-item, sk:char-construct-from-volumes, sk:char-model-sheet-turnaround, sk:char-stay-on-model, sk:head-ball-brow-and-centre-lines, sk:head-three-quarter-far-side-compression, sk:head-profile-circle-muzzle-neck, sk:eye-anime-part-stack, sk:eye-anime-size-tilt-and-brow-params, sk:eye-anime-flat-colour-stack, sk:face-nose-dot-mouth-line-by-view, sk:neck-anime-slim-set-back, sk:hair-hairline-parting-big-masses, sk:hair-volume-offset-above-skull, sk:hair-lock-tapered-big-front-small-edge, sk:hair-anime-shade-shapes-and-gloss-band, sk:hair-long-wind-shape-rules, sk:pipeline-rough-key-then-clean-key, sk:pipeline-drawing-budget-for-a-cut, sk:colour-shadow-highlight-boundary-lines, sk:colour-model-chart-per-character, sk:colour-cel-shadow-one-tone, sk:colour-coloured-line-art, sk:light-cast-shadow-part-onto-part, sk:light-terminator-cylinder-and-box, sk:anim-head-turn-three-poses-arc, sk:acting-eyes-lead-the-head-turn, sk:anim-follow-through-drag-settle, sk:anim-overlap-chain-offset, sk:anim-timing-ones-twos-threes, sk:anim-blink-timing, sk:cam-ease-camera-keys, sk:scene-headroom-retilt-on-zoom]
status: draft
---
## Khi nào dùng
Cần một nhân vật **tỉ lệ anime** (khoảng 6 đầu) quay đầu, xoay vai được ở mọi góc mà vẫn là một người, và cần hai
bản của cùng một cảnh: bản **phác chì** (nét dựng, ranh bóng) và bản **tô màu phẳng** (chưa làm sạch nét). Mã ở
`studio/anime.py`, `studio/solid.py`, cảnh mẫu `studio/turn.py`; hồ sơ ở `memory/cast/characters/sao_anime.json`
và `memory/cast/outfits/winter_anime.json`. Nhân vật chibi 2,5 đầu vẫn theo
`character-construction-model-sheet`; đi và chạy theo `walk-cycle-contacts-to-loop`.

## Các bước
**Chốt tỉ lệ và lưu thành hồ sơ**
1. Chọn số đầu theo tuổi: chibi 3, trẻ con 4, thiếu niên nhỏ 5, **thiếu nữ 6**, người lớn 7; trên 7 đọc thành tả
   thực. (sk:char-head-height-proportions, sk:design-anime-read-vs-chibi-vs-western)
2. Đổi "6 đầu" thành thang độ cao dùng lại ở mọi dáng: đỉnh 6,0; cằm 5,0; đáy chậu 3,0 (đúng nửa người); vai tới eo
   bằng eo tới đáy chậu; khuỷu ngang eo; cổ tay ngang đáy chậu; gối ở giữa đáy chậu và mắt cá.
   (sk:body-six-head-landmark-ladder, sk:body-anime-short-torso-long-legs)
3. Bề ngang: vai khoảng 1,5 bề ngang đầu, hông nhỉnh hơn ngực một chút; cổ mảnh, dài khoảng 1/3 đầu, đặt dưới nửa
   sau hộp sọ. (sk:body-teen-girl-width-set, sk:neck-anime-slim-set-back)
4. Ghi tất cả vào một file hồ sơ: bảng tiết diện sọ, vị trí mắt mày miệng, chân tóc, từng lọn mái và lọn sau, độ
   dài xương, bảng màu mỗi màu hai tông (nền, bóng) và tông sáng cho tóc. Trang phục là file riêng (khối áo, khăn,
   màu của chúng). Từ đây không có con số nào nằm trong mã vẽ. (sk:colour-model-chart-per-character,
   sk:costume-outfit-palette-and-signature-item, sk:char-stay-on-model)

**Dựng khối thay vì vẽ từng góc**
5. Đầu, vỏ tóc, thân áo, vòng khăn là khối xếp từ các tiết diện; mỗi khung chiếu lại khối đó: đường bao là hợp các
   dải lồi, mảng bóng là phần bề mặt quay về máy quay mà quay khỏi nguồn sáng. Chỉ có phép quay, không co giãn.
   (sk:char-construct-from-volumes, sk:head-ball-brow-and-centre-lines, sk:char-model-sheet-turnaround)
6. Mắt, mày, miệng nằm trên một **mặt nạ phẳng hơn bề mặt sọ**; độ cong của mặt nạ tăng dần khi đầu quay về phía
   nghiêng. Nhờ vậy ở góc ba phần tư mắt xa hẹp còn khoảng 0,7 mắt gần mà không bị ép dẹt, và ở góc nghiêng khuôn
   mặt không trượt khỏi đầu. (sk:head-three-quarter-far-side-compression)
7. Mắt là một chồng bộ phận cố định: lòng trắng (không viền hai bên), tròng ba tông, con ngươi, hai đốm sáng (đốm
   lớn ở trên phía đèn), mi trên dày có đuôi, mi dưới dài bằng nửa mi trên. Mũi là một vạch nhỏ ở mặt chính diện
   và là chỗ nhô của đường bao ở mặt nghiêng; miệng lệch về nửa mặt xa, nửa xa bằng nửa nửa gần.
   (sk:eye-anime-part-stack, sk:eye-anime-size-tilt-and-brow-params, sk:eye-anime-flat-colour-stack,
   sk:face-nose-dot-mouth-line-by-view, sk:head-profile-circle-muzzle-neck)
8. Tóc: vỏ tóc nới ra khỏi sọ một khoảng đều; mái là các mảnh mọc từ chân tóc, lớn nhỏ không đều; tóc sau là các
   lọn thuôn, gốc ôm vỏ tóc rồi mới rủ. Mảng tóc trên đầu và các lọn phải đọc thành **một khối**.
   (sk:hair-hairline-parting-big-masses, sk:hair-volume-offset-above-skull,
   sk:hair-lock-tapered-big-front-small-edge)
9. Tay là hai khúc ống thuôn, khuỷu tìm bằng IK hai xương với độ dài xương cố định; xếp lớp từng khúc theo chiều
   sâu so với trục thân. (suy ra)

**Diễn một cảnh**
10. Viết cảnh bằng các rãnh khoá có gia giảm tốc: đầu, thân, mắt, miệng, mày, máy quay. Quay đầu là ba dáng chính
    trên một cung võng xuống; mắt đi trước, chớp mắt nằm **trong** lúc quay; đầu vượt đích 5–8° rồi lắng; thân quay
    sau và ít hơn. (sk:anim-head-turn-three-poses-arc, sk:acting-eyes-lead-the-head-turn, sk:anim-blink-timing)
11. Vẽ on twos; chỉ đoạn quay nhanh mới on ones. (sk:anim-timing-ones-twos-threes,
    sk:pipeline-drawing-budget-for-a-cut)
12. Tóc sau và đuôi khăn là chuỗi đốt dài cố định, mỗi đốt đuổi theo hình nghỉ cộng gió bằng lò xo tắt dần, càng
    về ngọn càng mềm: ngọn bị bỏ lại, vượt một lần, rồi lắng sau đầu vài khung. Gió thổi tóc thì cũng phải thổi
    khăn. (sk:anim-follow-through-drag-settle, sk:anim-overlap-chain-offset, sk:hair-long-wind-shape-rules)
13. Máy quay đứng yên khi nhân vật đang quay; đẩy chậm vào sau khi ánh nhìn đã tới, và nâng tâm khung theo để giữ
    khoảng trống trên đầu. (sk:cam-ease-camera-keys, sk:scene-headroom-retilt-on-zoom)

**Hai bản từ một danh sách hình**
14. Mỗi khung sinh một danh sách hình có thứ tự (mảng màu, mảng bóng, nét, nét dựng). Bản phác và bản tô đọc cùng
    danh sách đó, nên không bao giờ lệch dáng hay lệch nhịp. (sk:pipeline-rough-key-then-clean-key)
15. Bản phác: nền giấy, nét chì hơi run, nét dựng xanh (quả cầu sọ, đường mày, đường giữa mặt, trục thân, xương
    tay); ranh bóng gạch chéo **xanh**, ranh mảng sáng **đỏ** — đúng quy ước đánh dấu của hoạ sĩ nguyên hoạ.
    (sk:colour-shadow-highlight-boundary-lines)
16. Bản tô: mảng phẳng, mỗi màu một tông bóng mép sắc, nét mảnh cùng họ màu với mảng nó viền; dải sáng trên tóc là
    một dải gãy khúc ôm theo đầu, màu là tông sáng của màu tóc chứ không phải trắng. (sk:colour-cel-shadow-one-tone,
    sk:colour-coloured-line-art, sk:hair-anime-shade-shapes-and-gloss-band)
17. Bộ phận cùng màu với thân (tay áo trên áo) phải có **bóng đổ lên thân**; bóng trên ống tay chia ở khuỷu theo
    đường phân giác. (sk:light-cast-shadow-part-onto-part, sk:light-terminator-cylinder-and-box)

## Tham số khi vẽ bằng mã
- Đơn vị = chiều cao đầu. Gốc ở mặt đất; cằm 5,0; đỉnh sọ 6,0; hông 3,0. Góc quay dương = quay về bên phải khung.
- Mắt: tâm ở v = 0,425 (đo từ cằm, 0–1), cách đường giữa 0,185; nửa bề ngang 0,102; nửa bề cao 0,112.
- Tỉ lệ mắt xa / mắt gần đo trên khối: 0,82 ở 25°, 0,72 ở 35°, 0,67 ở 39°, 0,57 ở 45°. Nguồn viết nêu khoảng 0,7.
- Mặt nạ khuôn mặt: z = z_trước(v) − k·u², k = 0,55 + 2,2·(1 − hướng mặt về máy quay)².
- Vỏ tóc nới 0,07 so với sọ; lọn tóc thuôn từ 15% bề rộng ở gốc lên đủ rộng trong 24% đầu của chiều dài.
- Nối tóc: lấp khe bằng phép đóng bán kính 0,07 (lọn phía trước) và 0,11 (lọn mọc sau đầu, trừ vùng da mặt).
- Mép bóng của lưới: nới 0,03–0,035 rồi thu 2 lần rồi nới lại; bỏ mảnh nhỏ hơn 0,012 đơn vị vuông.
- Bóng tay đổ lên thân: dịch hình tay theo hướng ngược sáng 0,075 × (−Lx, −Ly)/Lz, cắt trong thân.
- Lọn mái: bỏ nét viền và dải bóng khi pháp tuyến hướng về máy quay dưới 0,45.
- Cảnh quay đầu 10 giây, 24 khung/giây: đầu 150° → 156° (lấy đà, khung 60–66) → 36° (khung 78) → 43° (khung 90)
  → 39°; thân 150° → 109°; chớp mắt khung 66–81; on ones trong khung 60–96, còn lại on twos: 139 hình vẽ.
- Lò xo tóc: tần số góc 30 ở gốc giảm còn 10 ở ngọn, hệ số tắt 0,5; đuôi khăn 22 → 9, tắt 0,42; 4 bước con mỗi
  khung; chạy trước 48 khung cho tóc yên vị.
- Thời gian: xem trước bằng PIL 0,4 giây/khung; Blender 1080x1920 bản phác khoảng 2 giây, bản tô khoảng 8 giây.

## Kiểm tra trước khi coi là xong
- [ ] Xem khung cỡ đầy đủ, không xem ảnh thu nhỏ; đoạn quay nhanh xem dày từng 2–3 khung.
- [ ] Cùng một người ở mọi góc: cỡ mắt, chân tóc, số lọn mái, tỉ lệ đầu/thân.
- [ ] Mắt xa hẹp hơn mắt gần, hai mắt trên cùng một đường; miệng lệch về nửa xa.
- [ ] Đường bao tóc không có bậc, lỗ thủng, nét rời ở bất kỳ khung nào; không mảng tóc nào lấn lên mặt.
- [ ] Mọi mảng bóng ở phía khuất đèn, một tông, mép sạch.
- [ ] Độ dài xương tay không đổi; khuỷu gập đúng chiều; bàn tay không bị thân nuốt.
- [ ] Tóc và khăn trễ sau đầu, vượt một lần, lắng; không giãn dài.
- [ ] Không gì quan trọng chạm mép khung ở khung tóc và khăn bay rộng nhất; không khung nào mặt bị trống.
- [ ] Bản phác và bản tô cùng một hình ở cùng một khung.

## Chỗ các nguồn nói khác nhau
- **Số đầu của thiếu nữ**: 6 (justcolor), 5–6 (MediBang), 6,5 (painterartist). Hồ sơ đang dùng 6.
- **Độ dài tay**: thang 6 đầu đặt cổ tay ngang đáy chậu (3,0) và đường vai khoảng 4,67. Hồ sơ `sao_anime` bản 2 có
  vai ở 4,52 và cánh tay + cẳng tay = 1,82, nên cổ tay buông thẳng ở 2,70: **dài hơn nguồn khoảng 0,3 đầu**. Chưa
  sửa; cần sửa trước khi vẽ dáng tay buông.
- **Vị trí miệng**: phần tư trên của đoạn mũi–cằm (bài Clip Studio tiếng Nhật) hay gần cằm hơn (trang khác).
- **Nhịp vẽ**: anime truyền hình mặc định on threes (8 hình/giây) và một cảnh 10 giây thường chỉ 22–36 hình; cảnh
  mẫu dùng 139 hình vì sinh bằng mã không tốn công vẽ. Muốn đúng chất hoạt hình giới hạn thì phải giữ dáng lâu hơn.
- **Đầu quay cần bao nhiêu hình**: 8–12 là đọc được, 10–15 là mượt (một nguồn, độ tin trung bình). Cảnh mẫu dùng
  18 khung cho phần quay chính.
