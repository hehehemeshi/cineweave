---
id: anime-25d-rig-sketch-to-colour
title: Nhân vật anime dựng khối 2,5D - từ hồ sơ nhân vật tới một cảnh có bản phác chì và bản tô màu
area: pipeline
uses: [sk:char-head-height-proportions, sk:body-six-head-landmark-ladder, sk:body-teen-girl-width-set, sk:body-anime-short-torso-long-legs, sk:design-anime-read-vs-chibi-vs-western, sk:design-detail-budget-seventy-thirty, sk:costume-outfit-palette-and-signature-item, sk:char-construct-from-volumes, sk:char-model-sheet-turnaround, sk:char-stay-on-model, sk:head-ball-brow-and-centre-lines, sk:head-three-quarter-far-side-compression, sk:head-profile-circle-muzzle-neck, sk:eye-anime-part-stack, sk:eye-anime-size-tilt-and-brow-params, sk:eye-anime-flat-colour-stack, sk:face-nose-dot-mouth-line-by-view, sk:neck-anime-slim-set-back, sk:hair-hairline-parting-big-masses, sk:hair-volume-offset-above-skull, sk:hair-lock-tapered-big-front-small-edge, sk:hair-anime-shade-shapes-and-gloss-band, sk:hair-long-wind-shape-rules, sk:pipeline-rough-key-then-clean-key, sk:pipeline-drawing-budget-for-a-cut, sk:colour-shadow-highlight-boundary-lines, sk:colour-model-chart-per-character, sk:colour-cel-shadow-one-tone, sk:colour-coloured-line-art, sk:light-cast-shadow-part-onto-part, sk:light-terminator-cylinder-and-box, sk:anim-head-turn-three-poses-arc, sk:acting-eyes-lead-the-head-turn, sk:anim-follow-through-drag-settle, sk:anim-overlap-chain-offset, sk:anim-timing-ones-twos-threes, sk:anim-blink-timing, sk:cam-ease-camera-keys, sk:scene-headroom-retilt-on-zoom, sk:construction-box-torso-rib-cage-and-pelvis, sk:construction-limb-offset-apexes, sk:construction-draw-through-then-keep-visible, sk:construction-centre-line-through-landmarks, sk:construction-shoulder-girdle-floats-on-rib-cage, sk:construction-ellipse-minor-axis-along-the-limb, sk:construction-stiff-figure-fault-check, sk:line-three-weight-classes-by-role, sk:line-light-side-thin-shadow-side-thick, sk:line-iri-nuki-entry-exit-taper, sk:line-animation-width-budget, sk:line-face-thin-lines-and-filled-accents, sk:line-hair-gap-accent-and-whorl-taper, sk:sketch-search-light-commit-dark, sk:cloth-fold-budget-by-thickness-and-stiffness, sk:cloth-half-lock-at-bent-elbow, sk:cloth-pipe-drop-folds-from-wavy-edge, sk:cloth-fold-marks-three-per-zone-x-y-v, sk:cloth-ribbon-tail-twist-shows-back-face, sk:cloth-scarf-knot-overlaps-uneven-tails, sk:cloth-thick-garment-offset-silhouette, sk:cloth-folds-from-tension-points, sk:colour-cloth-overlap-and-lining-shadows, sk:eye-iris-zones-shapes-and-sizes, sk:eye-highlight-dark-bed-and-accent-dots, sk:eye-white-shadow-band-and-pink-corners, sk:eye-upper-lash-wedge-three-sections-outer-tufts, sk:eye-crease-thin-tinted-line-by-lid-type, sk:brow-head-peak-tail-landmarks-and-through-hair, sk:nose-under-tip-mark-shadow-and-tip-highlight, sk:mouth-line-corner-weights-and-lower-lip-mark, sk:mouth-interior-teeth-band-tongue-mound-dark-back, sk:face-skin-restrained-shadow-set-and-blush, sk:hair-three-level-block-clump-strand, sk:hair-clump-fork-joined-root-open-tip, sk:hair-stray-strand-budget-and-placement, sk:hair-interior-line-placement-budget, sk:hair-cel-shadow-map-recess-overlap-fork, sk:hair-highlight-band-carve-per-clump, sk:hair-face-glow-and-tip-gradient, sk:anatomy-mitten-as-hand-palm-box-gusset-thumb-finger-block, sk:anatomy-hand-halving-ladder-back-two-palm-three, sk:anatomy-trapezius-kite-spine-curve-and-back-relief, sk:costume-coat-seams-pockets-belt-hardware, sk:material-knit-rib-lines-follow-form, sk:material-fur-closed-tuft-silhouette-terminator-ticks, sk:colour-four-step-tone-ladder-by-threshold, sk:colour-second-shadow-in-unlit-pockets, sk:colour-highlight-shapes-fixed-in-settei, sk:line-partial-colour-trace-by-part-and-light, sk:design-density-ring-around-quiet-focal, sk:comp-character-finish-stack, sk:comp-integrate-ambient-multiply-and-edge-add, sk:comp-para-gradients-over-flat-cel, sk:comp-backlight-rim-soft-then-crisp, sk:comp-highlight-mask-three-layer-glow, sk:comp-diffusion-bright-weighted-soft-glow, sk:comp-lens-pass-focus-fringe-vignette-grain, sk:scene-painted-background-base-coat-to-detail, sk:scene-snow-loaded-conifers-by-distance, sk:comp-falling-snow-blend-blur-and-glow]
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

**Dựng hình cho ra dáng người mặc áo (bản 2, sau nhận xét "chưa đạt chuẩn" ngày 2026-12-26)**
18. Thân là **hai khối**: khối hông và khối lồng ngực, mỗi khối một khung toạ độ, nối bằng eo. Vai, khăn, gốc đuôi
    khăn đi theo lồng ngực; đai, vạt áo, bàn tay nắm sau lưng đi theo hông. Khi ngoái lại lồng ngực xoay trước hông
    (xoắn 9–15°), nên đường vai và đường hông không còn song song. Một ống thân duy nhất luôn cho dáng cứng.
    (sk:construction-box-torso-rib-cage-and-pelvis, sk:construction-shoulder-girdle-floats-on-rib-cage,
    sk:construction-stiff-figure-fault-check)
19. Ống tay có **hai mép phình lệch nhau**: mép ngoài phình sớm, mép trong phình muộn; không vẽ hai mép đối xứng.
    (sk:construction-limb-offset-apexes)
20. Áo là vỏ nới ra khỏi thân, có **chỗ gãy ở eo** (đai), đường sống lưng, nẹp trước và khuy. Nếp, đường may, khuy
    lưu bằng toạ độ **trên bề mặt khối** (độ cao, kinh độ) và bị ẩn theo pháp tuyến, nên quay theo thân chứ không
    trượt trên hình. (sk:cloth-thick-garment-offset-silhouette, sk:construction-centre-line-through-landmarks)
21. Nếp vải chỉ đặt ở chỗ có nguyên nhân, **2–3 nét mỗi vùng**: chùm chữ Y ở mặt trong khuỷu, một nét kéo ở mỏm
    khuỷu, nét dồn trên cổ tay, vài nếp ống rủ từ đai xuống vạt, nếp ngắn phía trên đai. Áo len dày: cả người
    khoảng 8–10 nét. (sk:cloth-folds-from-tension-points, sk:cloth-half-lock-at-bent-elbow,
    sk:cloth-pipe-drop-folds-from-wavy-edge, sk:cloth-fold-marks-three-per-zone-x-y-v,
    sk:cloth-fold-budget-by-thickness-and-stiffness)
22. Đuôi khăn là **dải vải trong 3D** có góc cuộn: gợn theo sóng chạy dọc dải và lật một lần, chỗ lật lộ mặt trái
    bằng tông bóng; tua ở đầu dải; sọc chỉ vẽ khi mặt dải quay về máy quay. Vòng khăn đổ bóng xuống áo.
    (sk:cloth-ribbon-tail-twist-shows-back-face, sk:cloth-scarf-knot-overlaps-uneven-tails,
    sk:colour-cloth-overlap-and-lining-shadows)
23. Trong bản phác, giữ lại nét dựng xuyên khối: các vòng tiết diện trên tay và thân, đường vai và đường hông.
    (sk:construction-draw-through-then-keep-visible, sk:construction-ellipse-minor-axis-along-the-limb)

**Nét có sức nặng**
24. Bề dày theo **lớp nét**, không một cỡ cho tất cả: nét bao 1,0; ranh giới thật bên trong hình 0,75; chi tiết
    (nếp, đường may, sợi tóc) 0,5; nét mặt 0,45. Nét bao dày nhất không quá 3 lần nét mảnh nhất.
    (sk:line-three-weight-classes-by-role, sk:line-face-thin-lines-and-filled-accents)
25. Nét bao **dày ở phía khuất sáng, mảnh ở phía sáng**, tính từ pháp tuyến của đường bao so với hướng đèn; phải là
    hàm của dáng và đèn, không có ngẫu nhiên theo khung, và với phim chỉ chênh khoảng 1,6:1 để không nhấp nháy.
    (sk:line-light-side-thin-shadow-side-thick, sk:line-animation-width-budget)
26. Nét hở **thuôn ở đầu tự do** (vào ngắn, thoát dài); đầu nét tì vào nét khác thì giữ nguyên bề dày; đầu nét
    không mảnh hơn 15% để không thành chấm. Mép lọn tóc và sợi tóc thuôn dài cả hai đầu.
    (sk:line-iri-nuki-entry-exit-taper, sk:line-hair-gap-accent-and-whorl-taper)
27. Bản phác có **ba mức nét**: nét dựng nhạt đi hai lượt hơi lệch; nét hình chính cắt thành từng nét ở góc, đè tay
    ở phía khuất sáng, có nét nhấc bút sớm ở phía sáng; nét nhấn đậm đi lại ở chỗ quay hẳn về phía tối.
    (sk:sketch-search-light-commit-dark)

28. **Mắt nhiều lớp** (bản 3), tất cả là mảng phẳng khép kín cắt trong tròng và trong khe mắt, xếp từ dưới lên: lòng
    trắng, dải bóng mí trên lòng trắng, tròng, lưỡi liềm sáng ở đáy tròng và một lưỡi liềm rực hơn trong nó, vân
    tròng (vài tia ngắn, chỉ ở nửa dưới), quầng tối quanh con ngươi, viền tròng sẫm, dải bóng mí trên tròng (chỗ
    chồng lên viền và quầng thì xuống tông bóng sâu), con ngươi, ba đốm sáng (lớn về phía đèn, nhỏ đối diện, một
    chấm). (sk:eye-iris-zones-shapes-and-sizes, sk:eye-highlight-dark-bed-and-accent-dots,
    sk:eye-white-shadow-band-and-pink-corners)
29. **Hàng mi là một mảng**, dày dần về đuôi, có ba gai mi vểnh ra ở phần ba ngoài; hai đầu hàng mi ngả nâu đỏ;
    hai sợi mi dưới ở đuôi mắt; nếp mí mảnh màu da, giữa nếp mí và hàng mi có một dải bóng hẹp. **Lông mày là mảng
    thuôn** (đầu dày tròn, đuôi nhọn), không phải một nét đều.
    (sk:eye-upper-lash-wedge-three-sections-outer-tufts, sk:eye-crease-thin-tinted-line-by-lid-type,
    sk:brow-head-peak-tail-landmarks-and-through-hair)
30. **Mũi, miệng, bóng da tiết chế**: vạch dưới đầu mũi + một tam giác bóng nhỏ ở phía khuất sáng của sống mũi;
    nét miệng có hai chấm khoé, nét môi dưới ngắn màu da và một vệt bóng dẹt dưới nó; miệng mở có dải răng trên;
    dưới hàm có bóng tầng hai sát cằm. Da chỉ có: bóng tóc mái, bóng mép khuất, bóng mũi, bóng mí, bóng dưới môi,
    bóng cổ. (sk:nose-under-tip-mark-shadow-and-tip-highlight, sk:mouth-line-corner-weights-and-lower-lip-mark,
    sk:mouth-interior-teeth-band-tongue-mound-dark-back, sk:face-skin-restrained-shadow-set-and-blush)
31. **Tóc ba cấp: khối → lọn → sợi.** Khối giữ mô phỏng; trên nó thêm: lọn mái mảnh chen giữa các lọn rộng, ngọn
    lọn sau tách đôi (một nhánh mảnh rẽ ra ở phần ba cuối), nét chia sợi đi thành nhóm hai (một dài, một ngắn gần
    mép), vài nét chia sợi trên vỏ tóc theo hướng tóc mọc, 3 sợi bay lẻ. Lọn nằm trên đổ một dải bóng hẹp lên lọn
    nằm dưới. Mọi thứ cố định trên khối nên không nhấp nháy.
    (sk:hair-three-level-block-clump-strand, sk:hair-clump-fork-joined-root-open-tip,
    sk:hair-interior-line-placement-budget, sk:hair-stray-strand-budget-and-placement,
    sk:hair-cel-shadow-map-recess-overlap-fork)
32. **Vệt sáng tóc theo sợi**: không vẽ một dải zigzag liền mà nhiều vệt mảnh nằm dọc sợi, xếp thành vòng quanh
    đầu theo nhóm (dày, mảnh, mảnh) có khe giữa các nhóm; chỉ ở phía vỏ tóc hướng về đèn. Ngọn lọn mái nằm trên
    da ngả về màu da, mép trên hình chữ V. (sk:hair-highlight-band-carve-per-clump,
    sk:hair-face-glow-and-tip-gradient)
33. **Găng tay dựng theo cấu trúc bàn tay**: hộp lòng bàn tay → khối bốn ngón gập ở hàng khớp (giữa bàn tay), đầu
    tù → ngón cái là ống thuôn mọc từ giữa mép lòng bàn tay, chếch 34°. Bàn tay dài 0,52; găng 0,54 × 0,284 × 0,148.
    Lưng áo nhô nhất ở ngang đáy xương bả vai (y 4,22) và hõm ở eo.
    (sk:anatomy-mitten-as-hand-palm-box-gusset-thumb-finger-block,
    sk:anatomy-hand-halving-ladder-back-two-palm-three, sk:anatomy-trapezius-kite-spine-curve-and-back-relief)
34. **Chi tiết trang phục nằm trên bề mặt khối** (vải dày ít nếp nên đường may phải gánh chi tiết): cầu vai sau, xẻ
    sau lệch khỏi sống lưng, túi có nắp và đường diễu, đỉa đai, đường diễu hai mép đai, hai khuy đai lưng có đốm
    sáng cố định, khoá đai phía trước. Len: vài hàng gân đứt quãng chạy theo khối (khăn, găng). Lông cổ tay: đường
    bao khép kín gồm các túm không đều, viền màu nhạt. Không vẽ đốm sáng trên len và lông; chỉ khuy, khoá, mắt, tóc.
    (sk:costume-coat-seams-pockets-belt-hardware, sk:material-knit-rib-lines-follow-form,
    sk:material-fur-closed-tuft-silhouette-terminator-ticks, sk:colour-highlight-shapes-fixed-in-settei,
    sk:design-density-ring-around-quiet-focal)
35. **Bốn tông cho mỗi màu** [nền, bóng, sáng, bóng sâu]. Bóng sâu chỉ đặt ở chỗ vừa khuất đèn vừa bị lớp trên
    che: dưới vòng khăn ở phía tối, sát mép tay đè lên thân, dưới hàm, trên tròng mắt dưới mí. Giữ nhỏ. Nét trong
    lòng áo và khăn (đường may, nếp, gân) vẽ bằng màu bóng sâu của chính mảng đó; nét bao và hàng mi giữ màu sẫm.
    (sk:colour-four-step-tone-ladder-by-threshold, sk:colour-second-shadow-in-unlit-pockets,
    sk:line-partial-colour-trace-by-part-and-light)
36. **Lớp hoàn thiện kiểu phim** (`studio/finish.py`, `turn.py --pass film`): Grease Pencil chỉ render nhân vật
    trên nền trong suốt; phần còn lại làm bằng numpy theo thứ tự: má hồng nhoè → tóc sát mặt ngả màu da → chuyển
    sắc tóc (đỉnh sáng, ngọn sẫm lạnh) → nhân nhẹ màu trung bình của phông → bóng mềm xanh tím ở mép khuất và về
    đáy khung → phía đón nắng ấm lên → ánh hắt của phông lên mép → sáng viền ở mép quay về mặt trời → quầng ba lớp
    cho các điểm sáng đã vẽ (đốm mắt, vệt tóc, đáy tròng) → ghép lên phông → tuyết ba lớp theo chiều sâu → khuếch
    tán, quầng vùng cháy → đường cong chữ S, tối góc, hạt phim. (sk:comp-character-finish-stack,
    sk:comp-integrate-ambient-multiply-and-edge-add, sk:comp-para-gradients-over-flat-cel,
    sk:comp-backlight-rim-soft-then-crisp, sk:comp-highlight-mask-three-layer-glow,
    sk:comp-diffusion-bright-weighted-soft-glow, sk:comp-lens-pass-focus-fringe-vignette-grain,
    sk:comp-falling-snow-blend-blur-and-glow)
37. **Phông là tranh vẽ, không phải hình khối**: lớp lót mềm mang mọi chuyển sắc (trời ba dải, quầng ấm ở chân
    trời, mây kéo ngang), rồi núi hai lớp, rặng thông xa, thông giữa có tuyết đọng trên tán, mặt tuyết có bóng
    xanh; mỗi lớp có hệ số thị sai và độ nhoè riêng theo khoảng cách, nhân vật là thứ duy nhất nét.
    (sk:scene-painted-background-base-coat-to-detail, sk:scene-snow-loaded-conifers-by-distance)
38. **Dựng mặt theo đường giữa trước khi thêm chi tiết**: đặt mày, chân mũi, cằm thành ba phần đều, khe miệng ở
    một phần ba từ mũi xuống cằm, mắt rộng hơn cao và cách nhau một con mắt. Ở góc 3/4 mọi bộ phận bám đường
    giữa: đầu mũi vượt đường giữa về phía mặt xa và nét mũi là mép khuất của sống mũi; miệng uốn quanh cung hàm
    nên nửa xa ngắn hơn nửa gần; đỉnh vòm mí dịch về phía mặt hướng tới, dịch ngược lại theo hướng liếc; mày nằm
    sát mặt nạ để luôn ở ngay trên mắt; mặt bên có hõm hốc mắt và gò má. Soát bằng ảnh có vẽ đè đường dựng ở
    chính diện, 25 độ, 43 độ trước khi xuất khung.
    (sk:head-three-quarter-far-side-compression, sk:head-ball-brow-and-centre-lines,
    sk:face-nose-dot-mouth-line-by-view)
39. **Tóc dài là lọn mẹ tách thành lọn con**: mỗi lọn sau giữ nguyên thân, tới nửa dưới thì hai lọn con mọc ra từ
    trong thân và toả chữ V hai bên ngọn lọn mẹ, dài ngắn khác nhau, để chân tóc là hàng ngọn so le chứ không phải
    một mũi nhọn. Vẽ trước một lớp lọn trong tông sẫm, chỉ lộ ở khe giữa các ngọn. Lọn nằm trên đổ một dải bóng
    hẹp lên lọn dưới; cả mảng tóc đổ bóng lên áo và khăn. Mọi hình phụ (lọn con, lọn trong, bóng) phải bắt đầu
    thuôn từ số không: mép cắt vuông sẽ hiện thành bậc thang ở đường bao.
40. **Con mắt là hình hạnh nhân có khoé, không phải bầu dục**: mí trên và mí dưới là hai đường cong riêng gặp nhau ở
    khoé trong và khoé ngoài (mí trên vồng hơn, khoé ngoài hơi cao hơn); mí trên che một phần đỉnh tròng. Hàng mi
    trên là một nét đặc mảnh ở khoé trong, dày dần ra ngoài, kết bằng một đuôi mi thuôn và nhiều nhất hai sợi mi
    nhỏ; mí dưới là một nét nêm chỉ ở phần ba ngoài. Lông mày là nét mảnh có vòm, đỉnh vòm ở khoảng 60% bề dài,
    đầu mày hơi dày, đuôi mày thuôn. Cằm nằm trên đường giữa mặt; mắt xa giữ khoảng 0,7 bề ngang mắt gần.
    (sk:head-three-quarter-far-side-compression)
41. **Mắt anime điện ảnh, không phải mắt moe truyền hình**: khe mắt dẹt (bề cao khoảng 0,55 đến 0,6 bề ngang), hai mắt
    cách nhau một con mắt, tròng mắt TRÒN và chiếm khoảng 60% bề ngang mắt, mí trên che đỉnh tròng, đáy tròng chạm
    mí dưới, lòng trắng lộ ở cả hai bên tròng. Tròng mắt là đĩa tròn quay theo hướng MẮT nhìn chứ không theo hướng
    mặt: nhân vật quay đầu 3/4 mà nhìn vào máy quay thì tròng vẫn tròn trên khung (`iris_aspect` = cos góc nhìn chia
    cho độ co ngang của mặt ở chỗ mắt). Nét mi trên là nét đậm nhất của khuôn mặt; tối đa hai đốm sáng trong tròng.
    Mọi mảng của mắt cắt lùi vào trong đường bao mặt. Mảng bóng không được là hình có lỗ (vành tròng kín sẽ tô tối
    cả tròng): mở vành thành hình chữ C.
42. **Khuôn mặt phải khớp với cỡ mắt mũi miệng**: thu mắt mà giữ khuôn mặt cũ thì mặt thành bè và nửa dưới dài. Số đo
    đang dùng: bề ngang đầu khoảng 0,73 chiều cao đầu; mặt ở ngang mắt rộng khoảng 4 con mắt (mỗi bên mắt còn nửa con
    mắt tới mép mặt); chân mũi tới cằm dài khoảng 1,4 lần mắt tới chân mũi; mày tới chân mũi bằng chân mũi tới cằm;
    khe miệng ở một phần ba từ chân mũi xuống cằm. Đường hàm cong lồi dáng quả trứng (xuống gần thẳng tới góc hàm
    rồi mới thu vào cằm), không phải hai cạnh thẳng chụm thành chữ V. Mặt trước của mặt là một mặt phẳng bẻ gấp ở
    thái dương (`head.flat` 3,8) để khoé ngoài mắt xa nằm trong đường bao ở góc 3/4.
43. **Tai là một tấm phẳng gắn vào mặt bên của sọ, xếp lớp theo hướng nhìn**: đỉnh ngang đường mày, dái ngang chân mũi,
    bề ngang khoảng nửa bề cao, gắn ngay sau điểm giữa của đầu nhìn ngang (`head.ear`: kinh độ 88, vểnh 18 độ). Vành
    ngoài rộng ở trên, thu về dái; bên trong chỉ cần vành trong, gờ đối vành, gờ bình tai và một mảng bóng ở hõm tai.
    Thứ tự vẽ quyết định nó có giống tai không: tai ở mặt bên quay khỏi máy quay vẽ trước khối đầu; tai bên gần mà
    nhìn từ sau thì vẽ dưới tóc; tai bên gần nhìn từ trước hoặc ngang (`front_z` trên `EAR_SHOW`) vẽ sau các lọn tóc
    sau, tức tóc vén ra sau tai, nhưng trừ đi lọn tóc bên và tóc mái thái dương vì chúng mọc trước tai. Tóc dài mà để
    lọn sau phủ qua tai thì tai không bao giờ thấy được và góc nhìn ngang chỉ còn một mảng tóc với cái hàm thò ra.
44. **Tóc ôm đầu cần một xoáy tóc**: các nét chia lọn xuất phát quanh một điểm ở đỉnh sau đầu (`hair.crown`), rời xoáy
    rồi nhập dần vào kinh tuyến của mình, đi thành nhóm, dài ngắn không đều và không chạm nhau ở xoáy. Dải bóng của
    từng lọn tóc sau bắt đầu từ ngang ụ chẩm và mở rất chậm. Đã thử và bỏ: một mảng bóng lớn dưới gáy cắt ngang các
    lọn (thành một khối đen chữ nhật, viền răng cưa thì giống con sâu) và các mảng bóng hình nêm ở đỉnh đầu (thành
    vết đen lốm đốm cạnh vệt sáng). Bóng trên tóc phải đi theo từng lọn, không cắt ngang chúng.
45. **Găng tay liền ngón là một thân tròn với một múi ngón cái ngắn**: thân hẹp ở cổ tay, rộng nhất ở hàng khớp, đầu găng
    là một vòm tròn dựng bằng nhiều lát (ít lát thì đường bao gãy thành lục giác); tiết diện gần ê-líp. Ngón cái mọc từ
    mép lòng bàn tay gần cổ tay, chếch khoảng 30 độ, dài chừng một phần tư thân găng, nối với thân bằng một màng cong.
    Ngón cái dài và thẳng đọc thành ngón tay đang chỉ.
46. **Dải bóng dọc ống tay phải thuôn ở các đầu**: bóng của một khúc tay là dải dọc mép khuất sáng; để nó cắt ngang ở
    khuỷu hay cổ tay thì thành một miếng chữ nhật dán lên tay áo. Cho dải thuôn về không ở vai, khuỷu và cổ tay
    (`solid.tube_dark(..., taper=(đầu, cuối))`).
47. **Da dưới tai phải liền từ hàm xuống cổ khi đầu quay ngang**: chân tóc sau tai giữ ngang dái tai tới kinh độ ~125 rồi
    mới hạ xuống gáy (hạ sớm thì tóc mọc vòng xuống dưới hàm). Phép khép kín lấp khe giữa vỏ tóc và gốc lọn chỉ dùng
    nguyên vẹn ở ngoài vùng da (giữ đường bao tóc mượt); trên da mặt và trên cổ sát hàm chỉ lấp sát mép vỏ tóc
    (`GAP_FILL`), nếu không nó bắc cầu giữa lọn tóc bên và các lọn sau, che cổ, và góc hàm thành một cục da lơ lửng dưới
    tai. Mảnh tóc vụn rời nằm trên da thì bỏ; đảo da nhỏ sau tai (`SKIN_ISLAND`) thì phủ tóc. Soát bằng cách tô khác màu
    từng lớp tóc (vẽ trước đầu, trên đầu, sau đầu) và bằng cách ẩn hẳn tóc để nhìn khối đầu và cổ.
48. **Khung mở mắt nửa chừng không được đọc thành cái lườm**: mày nhấc và mắt mở to bắt đầu TRƯỚC khi mí nhấc; mí mở
    trong hai khung (0 → ~0,6 → 1), không kéo dài bốn khung với mày còn hạ.
49. **Một khúc tay vắt từ sau thân ra trước thân thì cắt theo từng điểm, không xếp cả khúc theo điểm giữa**: hai tay chắp
    sau lưng, thân xoay ngang, cẳng tay bên xa có khuỷu sau trục thân và cổ tay trước trục thân. Xếp cả khúc theo điểm
    giữa thì cẳng tay lẫn bàn tay nhảy ra sau thân trong MỘT khung. Cắt khúc tay tại chỗ nó đi qua mặt phẳng trục thân:
    phần gần cổ tay vẫn vẽ trước thân và ngắn dần; bàn tay theo cổ tay; mép cắt không viền nét. Soát chuyển động: đo phần
    nhìn thấy của từng bộ phận (sau khi các hình vẽ sau che) qua từng khung, chỗ tụt đột ngột là chỗ nhảy lớp.
50. **Bản hoàn thiện là lớp thứ ba, không sửa hình đã duyệt** (`--pass refine`, sau phác và tô màu): cùng danh sách hình,
    cùng chuyển động; chỉ đổi nét và bóng. (a) Nét màu: nét bao của một mảng lấy màu bóng của chính chất liệu, kéo sẫm
    và đậm lên (`trace_colours`), nét mảnh hơn (`REFINE_LINE`); nét da pha nửa màu nét chung để nét hàm còn đọc rõ.
    (b) Bóng đổ giữa các chất liệu thêm ở khâu ghép: vật đổ bóng phải là chất liệu KHÁC và được VẼ SAU vật nhận bóng
    (`finish.order_map`), nếu không tóc sau gáy đổ bóng lên cổ và khăn. Màu bóng lấy từ hồ sơ (tỉ số màu bóng / màu nền)
    để khớp bóng cel đã vẽ. (c) Một tầng bóng sâu hẹp sát mép vật che. (d) Ánh hắt của nền chỉ ở mép đón nắng, hết viền
    nhạt quanh cả người. Hai cách đã thử và bỏ: bóng mép theo từng MẢNG tô (các mảng dựng hình ẩn hiện ra thành khối
    vuông trên tóc) và tóc đổ thêm bóng lên da (sinh vệt mảnh cạnh bóng tóc mái đã vẽ sẵn).
51. **Cảnh thứ hai dùng lại máy của cảnh đầu, không chép tệp**: `greet.py` nạp một BẢN RIÊNG của `turn.py`
    (`importlib`, tên mô-đun khác) rồi thay phần diễn (`T`, `pose_at`, `gust`, `ONES`), hướng gió, `NAME`, `SCRIPT`, bộ
    màu theo cảnh (`PAL_LOOK`) và màu ánh sáng của khâu ghép (`LOOK`). Thay thẳng trên `turn` thì cảnh cũ và kiểm thử
    của nó đổi theo. Đừng đặt tên tệp trùng thư viện chuẩn (`wave`).
52. **Tay giơ lên là một tay đặt riêng** (`POSE["arms"]`): cổ tay và hướng khuỷu theo toạ độ thân, `top=True` để cả tay
    vẽ sau khăn và đầu nhưng trước các lọn tóc trước, `palm=1` khi lòng bàn tay quay về máy (ngón cái đổi sang phía
    thân). Vung tay từ sau lưng lên: cổ tay đi vòng ra bên hông rồi mới lên (ba mốc), khuỷu dẫn, bàn tay rủ theo cẳng
    tay (`flop`) rồi bật thẳng ở đỉnh, vượt quá đích một nhịp rồi lắng; đổi lớp vẽ lúc tay đang ở ngoài mép thân. Khuỷu
    thấp hơn vai chừng 35 độ: bắp tay nằm ngang đọc thành dáng chữ T cứng.
53. **Vẫy tay**: cổ tay đi theo cung quanh khuỷu (biên độ ~21 độ, 16 khung một nhịp, vẽ on twos), bàn tay nghiêng 1,75
    lần góc vẫy của ba khung trước (đi sau và văng quá), thân nghiêng ngược lại trễ hai khung, đầu nghiêng theo một
    phần mười; biên độ vào dần rồi tắt dần. Mắt liếc về phía người quen TRƯỚC khi đầu quay (mắt dẫn đầu 5 khung).
54. **Chiều tối đèn ấm là một BỘ MÀU theo cảnh, không phải một lớp phủ** (`finish.scene_palette`, `DUSK_SET`): phần
    sáng nhân màu đèn, phần bóng đổi sang xanh tím và tối hơn, nét nhân màu riêng. Bóng trên DA phải giữ sắc hồng
    (xanh tím đậm trên trán đọc thành vết bầm), bóng của vải xanh vẫn là xanh. Phông: phối lại phông ngày theo trời
    chạng vạng, đèn và dây đèn là đốm sáng ngoài vùng nét; lõi đèn là lớp CHE, quầng là lớp cộng (cộng cả lõi thì cháy
    trắng). PIL nhân alpha trước khi nội suy ảnh RGBA nên lớp cộng sáng phải là ảnh RGB. Gió đổi hướng theo cảnh: mặt
    quay ngược chiều gió để tóc bay ra sau, không vắt ngang mặt.
55. **Đèn chính của hình vẽ phải là một nguồn sáng CÓ TRONG CẢNH** (bản vẫy tay đầu tiên bị trả lại 2026-12-28: "hơi
    giả, đổ bóng không khớp thực tế"). Lỗi: phông chỉ có đèn SAU LƯNG nhân vật nhưng hình vẽ được chiếu từ phía máy quay
    bên phải, sáng đều từ đầu tới gấu áo như ban ngày. Trước khi vẽ bóng: liệt kê các nguồn sáng nhìn thấy trong khung
    và vị trí của chúng so với nhân vật; hướng `LIGHT` = (vị trí đèn - mặt nhân vật). Muốn mặt được chiếu thì đặt một đèn
    nhìn thấy được ở phía trước (đèn lồng `finish.NEAR_LAMP`, lớp phông `world="dusk_lamp"`), không bịa một nguồn vô hình.
56. **Đèn gần thì sáng giảm theo khoảng cách** (`finish.DUSK_LAMP["lamp"]`): phần ĐƯỢC CHIẾU của mỗi chất liệu trộn dần
    về màu bóng của chính nó theo (d0/d)^power tính từ vị trí đèn, nên mặt và vai sáng nhất, gấu áo chìm vào ánh trời.
    Mảng màu lớn không còn phẳng đều. Đèn sau lưng chỉ cho VIỀN mảnh ở mép quay về chúng (`rims`: hướng, độ mạnh,
    màu, bề rộng cho từng đèn). Tuyết bay quanh đèn sáng và ấm hơn. Kính đèn là chỗ sáng nhất khung.
    Ngược sáng thuần (không có đèn trước) đúng vật lý nhưng mặt xám tím, không hợp cảnh chào vui: đã thử và bỏ.
57. **Xuất 60 khung/giây**: `python greet.py render --pass refine --jobs 4 --fps 60`. Khung xuất n lấy thời điểm
    `tf(n) = 1 + (n-1)*24/60` trên trục 24 của cảnh; mỗi khung là một hình vẽ riêng (không on twos), tóc và khăn nội
    suy giữa hai bước mô phỏng (`sim_state`). Thư mục và tệp có đuôi `_60fps`. Số đo trên máy 4 vCPU: Blender 1,4
    giây/khung, khâu ghép `finish.composite` 13 giây/khung (một luồng), 2,7 GB RAM mỗi tiến trình; không dùng GPU.
58. **"Người vẫn không giống người lắm" (2026-12-28) = tỉ lệ và chỗ nối các khối, không phải nét vẽ**. Người dùng chọn
    cả bốn vùng (cổ và khăn, vai và thân, tay, mặt và tóc) và "tỉ lệ thực hơn". Bản 6 đầu có đầu cao gần bằng bề ngang
    vai. Sửa trong hồ sơ mới `sao_film` + `winter_film` (bản `sao_anime` của cảnh quay đầu không đổi):
    - `head_scale` 0,84: khung đầu `Xf(R, t, s)` co quanh khớp cổ, cằm giữ nguyên, người cao khoảng 7 đầu; độ dài đốt và
      bề rộng lọn tóc co theo.
    - Vai: chỏm tròn của bắp tay viền kín trên thân áo đọc thành KHỚP BÚP BÊ. `shoulder_join`: chỏm nằm trong thân không
      viền, nhận tông sáng/bóng của thân tới đường ráp tay; mép trên thân áo kéo ra tới đầu vai để chỏm không nhô thành
      tay bồng; `shoulder_lift`: giơ tay thì đầu vai nhấc lên.
    - Khăn: vòng khăn tròn đều như phao và che hết cổ. Làm dẹt (thành ngoài gần thẳng), hạ thấp cho lộ cổ dưới cằm, cho
      MỘT ĐẦU KHĂN RỦ TRƯỚC NGỰC có nút ở gốc (`scarf_knot`); đầu khăn nằm trước cả cánh tay giơ lên.
59. **Tự soi bằng công cụ, không bằng cảm giác (`studio/review.py`, 2026-12-28)**. Vòng lặp: xuất khung tĩnh -> ĐO SỐ
    theo bảng chuẩn `memory/cast/style_spec.json` (đơn vị chiều cao đầu) -> cắt TỪNG VÙNG ở cỡ điểm ảnh gốc (cổ-khăn,
    vai-thân, tay-bàn tay, mặt-tóc, cả khung) -> mở từng ảnh, trả lời các câu hỏi của vùng đó -> ghi `verdict` ->
    `review.py close` (mã thoát 1 nếu còn số đo trượt, vùng chưa soi hoặc vùng trượt). Người dùng vẫn là người duyệt
    cuối; vùng nào mình chấm trượt thì nói rõ khi gửi.
    - Lần đầu dùng đã lộ ba lỗi của bản 3 mà xem cả khung không thấy: nút khăn là một CỤC TRÒN, một mảng bóng hình
      mũi tên lạc trên bắp tay (dải bóng khối của thân bị cắt vào gốc tay), thân áo không có nếp kéo.
    - Sửa (bản 4, trang phục `winter_film` v2): `scarf_knot.kind = "wrap"`: không có cục nút, vòng khăn quấn ĐÈ lên gốc
      đầu khăn (vẽ lại phần vòng khăn phía trên một nếp chéo, nét nếp, bóng nếp); gốc tay chỉ nhận bóng khăn đổ xuống
      vai; `drag_folds`: ba nếp căng toả từ nách tay giơ về hàng khuy và đai, vẽ TRƯỚC khuy.
    - Bản 5: vùng tay tự chấm trượt ở bản 4 ("ống tròn đều"). Khuỷu là chỗ ĐỔI KHỐI: `elbow_point` thêm một góc bo nhẹ ở
      mặt ngoài khuỷu khi tay gập (hai chỏm tròn của hai khúc ống chỉ cho khuỷu tròn như ống nước), cẳng tay phình hơn ở
      gần khuỷu rồi thuôn về cổ tay.
60. **Học từ danh sách khoá người dùng gửi (2026-12-28)**: năm ghi chú `notes/doc-agent-vision-critique-loop`,
    `doc-agent-memory-reusable-skills`, `doc-gp-rigging-bones-scripting`, `doc-vector-rig-state-machine-code-video`,
    `doc-drawabox-construction-style-spec`. Bài giảng video/trả phí không mở; drawabox.com, docs.blender.org, Udemy từ
    chối trình đọc (403) nên hai ghi chú sau học cùng chủ đề từ nguồn viết khác. Đã áp dụng: vòng tự soi (bước 59, skill
    `self-review`), nhật ký duyệt `memory/reviews.jsonl`, bảng chuẩn có tên lỗi và danh sách khối bị cấm, đường ráp vai
    đậm ở nách rồi mờ dần (đường giao của hai khối, không vẽ kín), đo độ dốc vai. CHƯA làm (ứng viên cho vòng sau):
    - tay là loft có bảng tiết diện (rộng x sâu theo trạm) thay cho ống tròn ba bán kính;
    - so với tỉ lệ theo chiều cao cả người, `sao_film` còn ngắn từ khuỷu tới đầu ngón (~12%) và vai còn hẹp; thử cẳng
      tay 0,82–0,84, bàn tay 0,56–0,60, vai x 0,50–0,53 (số ước lượng của ghi chú, chưa thử);
    - bóng đổ bằng tia lên bề mặt nhận; góc nhìn có độ cao mắt để các vòng (gấu áo, đai) mở dần theo chiều sâu;
    - miệng theo bảng khẩu hình lái bằng mốc âm thanh (Rhubarb) khi có lời thoại; phim dài viết bằng máy trạng thái
      nhiều lớp (thân, mặt, chớp mắt, tóc) và khung hình thuần theo số khung để chia máy render;
    - gắn xương Grease Pencil KHÔNG làm render nhanh hơn (dựng nét 0,16 s cho 600 khung, render 1,4 s/khung): giữ cách
      vẽ lại mỗi khung cho thân.
    - Bảng chuẩn lớn dần: mỗi lỗi người duyệt chê thành một câu hỏi mới trong vùng tương ứng. Hình 6 đầu cũ trượt 5 số
      đo (cao 6,0 đầu, vai 1,30 đầu, găng 0,54 đầu, tay không thuôn, cổ hẹp).

61. **Mặt và tóc của hình điện ảnh (bản 6 cảnh vẫy tay, 2026-12-28; chưa được duyệt)**. Người dùng chỉ nói "Sửa mặt và
    tóc". Soi khung cỡ gốc phóng 2 lần thấy bốn chỗ làm mặt trông như dán: (a) bóng tóc mái là các tam giác to cứng phủ nửa
    trán: tóc mái nằm sát trán nên bóng phải là DẢI HẸP ôm mép mái (`face.film.bang_cast` 0,024 nhân tỉ lệ đầu, thay cho độ
    lệch 0,05 cố định không co theo `head_scale`); (b) cổ tô bóng kín thành khối hộp xám: cổ là trụ tròn, bên phía đèn sáng,
    bên khuất có dải bóng khối, cằm đổ bóng có mép cong theo hàm (`body.neck_light`); (c) mũi chỉ có một miếng nêm bên
    sống mũi: thu nhỏ (`nose_side`) và thêm mặt dưới mũi (`nose_base`); (d) đường bao tóc là một vòm trơn như mũ: túm
    tóc gắn trên mặt vỏ tóc 3D (`tufts`: y, kinh độ, dài, lệch kinh độ, rộng, độ bong), thuôn cả gốc lẫn ngọn. Bài học
    khi làm: túm tóc đối xứng hai bên đỉnh đầu đọc thành hai cái sừng, phải lệch nhau về vị trí, độ dài và độ bong; túm
    gốc vuông thành bậc trên đường bao. Mọi khoá nằm trong `face.film`, hồ sơ `sao_anime` không có nên cảnh quay đầu
    đã duyệt không đổi.

62. **Cổ quá dài (bản 7, 2026-12-28; chưa được duyệt)**. Người dùng: "tỉ lệ cổ quá dài nối đầu và thân". Nguyên nhân: khi thu
    đầu còn 0,84 quanh khớp cổ, cằm vẫn ở y 5,0 trong khi đỉnh vai ở 4,58, nên từ cằm xuống đỉnh vai là 0,50 đầu; người
    thật khoảng 1/3 đầu (thang 8 đầu đặt đường vai ở 1 1/3 đầu). Vòng tự soi đã cho qua vì (a) bảng chuẩn không có số đo
    cằm–vai, (b) khoảng cho "đỉnh vai dưới đỉnh đầu" rộng tới 1,6, (c) số đo "cổ lộ trên khăn" chỉ đo phần da nhìn thấy,
    còn khăn cao che phần cổ dài. Sửa: hạ `chin_y` còn 4,87 (0,34 đầu), cổ dày hơn chút, khăn dẹt lại. Bài học: đổi
    `head_scale` thì phải đo lại khoảng cằm–vai; một số đo "lộ ra bao nhiêu" không thay được số đo chiều dài; mỗi lời
    chê của người duyệt mà vòng tự soi không bắt được phải thành một số đo mới trong `style_spec.json`.

63. **Người chấm độc lập bắt được cái vòng tự soi bỏ sót (2026-12-28)**. Video bản 7 qua hết số đo và từng vùng tôi tự chấm đạt,
    người dùng vẫn chê "sai lỗi vẽ cơ bản" và bảo đưa cho mô hình khác chấm. Một phiên phụ chỉ nhận bốn khung, không nhận giả
    thuyết của tôi, phải tự cắt phóng 2 lần rồi liệt kê lỗi trước, nêu 21 lỗi có toạ độ (`samples/anime_greet_v7_critic_report.md`):
    thân không có dáng, tay là ống gắn bằng khớp tròn, khăn là tấm dẹt, dải da ngoài nét hàm, nếp vải là ký hiệu lặp lại, tóc như
    mũ, quầng sáng đều quanh người. Vòng tự soi của tôi chỉ hỏi "có lỗi mới không" trên thứ tôi vừa sửa nên không thấy các lỗi
    nền này. Quy tắc: trước khi gửi khung để duyệt hay xuất video, chạy người chấm độc lập (giao hình, không giao kết luận; bắt
    viết báo cáo trong số lần gọi công cụ có hạn, lần đầu nó hết giờ trước khi viết); sửa các mục nặng nhất; nói rõ mục nào còn.
    Đợt sửa đầu (bản 8): thân nghiêng theo tay giơ; miệng ống khăn vẽ theo thứ tự thành sau gáy -> cổ -> mép trước (vẽ lỗ đè lên
    khăn rồi tô lại cổ thì thành một khe chữ nhật); bóng khăn cắt thẳng ở đường ráp vai thành nửa đĩa như khớp rối: bỏ; bóng đai
    lấy cùng ranh sáng tối với thân áo; hai viền sáng ngược hướng cộng lại thành quầng quanh cả người: chỉ giữ viền phía đèn.
    Mở miệng khăn làm lộ thêm cổ nên phải nâng vòng khăn và giảm độ nghiêng để cổ không dài trở lại.

64. **Đợt hai và ba theo danh sách người chấm (2026-12-28, bản 9 và 10)**. (a) Rig chiếu thẳng góc thì mọi vòng ngang (đai, gấu
    áo, miệng khăn) thành đường thẳng như thước kẻ, hình đọc là hình cắt phẳng: cho thân ngả 10° về máy quay là các vòng thành
    cung và khoá đai, khuy co lại đúng phối cảnh. (b) Ngả thân làm miệng ống khăn mở rộng: số đo "cổ lộ ra" đo tới thành khăn sau
    gáy nên báo 0 dù hình đúng; đo tới mép TRƯỚC, và thêm cận trên để cổ không dài trở lại. (c) Đuôi khăn lật mặt giữa chừng
    (dựng cho cảnh có gió) thắt dải lại như khúc xúc xích khi trời lặng: `tail_flip` 0. (d) Nếp khuỷu: một tứ giác bóng với chữ Y
    giống hệt ở mọi khuỷu là ký hiệu; thay bằng vài nếp cong dài ngắn khác nhau cùng toả từ điểm gập, bóng là lưỡi liềm mảnh dọc
    nếp dài nhất. (e) Găng liền ngón: bỏ vạch chia ngón; bóng lấy từ khối ngón cụp sinh ra một đốm sẫm rời giữa mặt găng, thay
    bằng vành lưỡi liềm phía xa đèn. (f) Mở miệng thì hạ lưới hàm dưới của khối đầu, không chỉ vẽ miệng to ra. (g) Mắt nhắm: nhân
    bề dày hàng mi khi độ mở về 0, nếu không chỉ còn nét chỉ.

65. **Lần chấm độc lập thứ hai vẫn trượt (2026-12-28, bản 10 -> 11)**. Sau ba đợt sửa từng mục, người chấm mới (không biết bản
    trước) vẫn kết luận "con rối cắt ghép" và nêu 25 lỗi (`samples/anime_greet_v10_critic_report.md`). Bài học: sửa từng nét xoá
    được lỗi đã nêu nhưng không đổi kết luận khi lỗi nằm ở CÁCH DỰNG: tay là hai ống gặp nhau ở khuỷu, khăn là vòng cộng dải rời,
    tóc là các dải gắn vào điểm cố định trên vai. Những thứ sửa được ngay trong lần này: đường bao của một vành nghiêng gồm nửa
    sau của vòng mép trên và nửa trước của vòng mép dưới nên hai mép đai cong ngược nhau (thấu kính): trừ đi đĩa của vòng mép trên,
    còn dải trước có hai mép cùng chiều; hai sọc ở đuôi khăn vẽ theo từng mặt cắt riêng thì chụm thành tam giác: vẽ cùng một
    hướng; viền lông trắng nhân màu đèn ấm ra đúng màu da, cổ găng đọc thành cổ tay trần: cho nó hệ số sáng riêng gần trắng.

66. **Sửa tiếp từng mục sau lần chấm hai (2026-12-28, bản 12 và 13)**. (a) Bắp tay vẽ trước thân, cẳng tay vẽ sau thân: hai lớp
    riêng nên bắp tay kết bằng một đầu tròn có viền kín đè lên cẳng tay. Phần cẳng tay còn ló ra NGOÀI đường bao thân thì gộp vào
    cùng một hình với bắp tay (một viền), và giấu đoạn viền chạy dọc mép thân. (b) Nếp khuỷu: lấy gốc quạt ở đúng mép trong của
    khuỷu (bắn tia từ tâm khuỷu ngược hướng mỏm khuỷu tới mép hình), các nếp toả như nan quạt, không nếp nào cắt nếp nào. (c) Dải
    bóng của lọn mái chạy suốt từ chân tới ngọn đọc thành vết rạch: chỉ bắt đầu từ giữa lọn và rộng dần. (d) Bóng trên cổ: một
    đường cong đi từ bóng cằm (võng xuống ở giữa trụ) lượn sang dải bóng khối bên khuất; cộng hai hình chữ nhật thì ra góc vuông,
    cộng thêm một elip thì ra cục lồi. (e) Mép bóng đổ ở khâu ghép: nhoè 0,8 rồi kéo tương phản x4 trả lại bậc thang; nhoè 1,5,
    kéo x1,8. (f) Giấu cả mép dưới của bắp tay giơ lên trong thân thì mảng bóng sườn áo có một góc vuông vô cớ: để lại đoạn nếp
    nách.

67. **Tay giơ và khăn (2026-12-28/29, bản 14)**. Người chấm lần ba đo "bắp tay dài 1,4-1,6 lần cẳng tay" trong khi số trong hồ sơ là
    0,88 so với 0,76: nó đo từ chỗ ống tay ló ra khỏi khăn, vì vòng khăn rộng 2,5 lần cổ che mất đầu vai. Lỗi là KHÔNG THẤY tay bắt
    đầu ở đâu, không phải độ dài. Sửa: vòng khăn còn khoảng 1,9 lần cổ (ôm cổ, lộ dốc vai áo), đường ráp vai vẽ trọn cung cho tay
    giơ. Đuôi khăn nằm chéo 30-38° ở mọi khung và tóc kéo xiên về một phía là do gió nền thổi ngang 0,26 của cảnh, không phải do
    hình vẽ: trong cảnh không có gì khác cho thấy gió nên mắt đọc thành "khăn cứng, tóc ghim vào vai". Hạ gió nền gần về không,
    chỉ giữ hai cơn nhẹ. Đuôi khăn đặt đè lên hàng khuy thì khuy ló nửa ở mép khăn (tiếp tuyến) và che cả nách tay giơ: chuyển
    sang bên ngực kia. Trước khi tin một con số của người chấm, so nó với số trong hồ sơ nhân vật.

68. **Sau lần chấm bốn (bản 15)**. Bản 14 vẫn trượt nhưng lần đầu không còn mục mức 3. Ba mục của nhóm tay và khăn: (a) hai sọc
    của đầu khăn lệch 60-70° so với mép có tua: sọc lấy hướng ở 85% chiều dài, mép cuối lấy ở điểm chót, mà chín điểm mô phỏng gãy
    khúc ở ngọn nên hai hướng khác hẳn nhau. Khớp sống dải bằng một đường bậc hai và cho sọc lấy đúng hướng của mép cuối; đầu khăn
    là một hình chữ nhật cứng, mọi thứ trên nó xoay cùng nhau. Tua là sợi mảnh dài ngắn không đều, rủ thẳng theo trọng lực.
    (b) dải khăn chui ra khỏi vòng khăn với nguyên bề rộng: thu còn 0,58 bề rộng ở gốc, nở dần tới 40% chiều dài, nếp toả từ chỗ
    túm. (c) khuỷu tròn như ống: hai mép ngoài của hai khúc gặp nhau ở góc cách khuỷu r/cos(nửa góc gập); cái nêm cũ ngắn hơn
    khoảng đó nên chỉ thành một cục u trên đường bao. Ngọn tóc sau ló ở khe giữa thân và bắp tay giơ đọc thành túm lông nách:
    giấu tóc trong vùng ngay dưới bắp tay.

69. **Khung quay nghiêng và tóc (2026-12-29, bản 16)**. Tai "hình lá nhọn như tai yêu tinh, nghiêng 45°": trục dọc của vành tai
    lấy theo bề mặt sọ (sọ nở ra phía trên) nên KHÔNG vuông góc với trục ngang; vành tai bị xô lệch ngay trong mặt phẳng của nó,
    nhìn góc nào cũng nhọn. Trực giao hoá hai trục rồi ngả đỉnh ra sau bằng một phép quay trong mặt phẳng tai. Thử cắt tai theo
    hình các ngọn tóc phủ lên (răng cưa) thì tai thành cánh dơi: tóc chỉ phủ đỉnh tai bằng một đường cong thoải. Nét trong tai
    màu da chìm mất ở bản hoàn thiện: rãnh vành tai vẽ bằng một dải bóng mảnh. Tai nhìn gần thẳng mặt là một dải hẹp: một nét
    là đủ, ba nét thành nét đôi sát má. Viền sáng thứ hai ở mép khuất đèn (dù chỉ 0,14) cộng với viền chính làm cả khối tóc có
    viền đều: bỏ, chỉ giữ mép quay về đèn. Tóc sau xoè ra ngoài vai xa khi thân quay: giấu phần nằm ngoài mép ngoài của bắp
    tay bên xa.

70. **Sau lần chấm năm (bản 17): sửa từng mục đổi lỗi này lấy lỗi kia**. Lần chấm năm trượt bản 16 và gọi tên ba thứ do bản 14-15
    sinh ra: đường ráp vai vẽ trọn cung (để thấy tay bắt đầu ở vai) cộng với chỏm tròn của ống tay thành "vai quả cầu" (mức 3);
    góc ghép khuỷu 0,93 thành "nếp gấp giấy nhọn"; sọc khăn song song với mép cuối nhưng mép cuối lại lệch với hai mép dọc vì dải
    còn xoay 24° quanh sống. Gỡ: cung ráp vai chỉ vẽ một đoạn, góc khuỷu bo bán kính 0,03, dải không xoay khi lặng gió và mỗi sọc
    vuông góc với mép dọc ngay tại chỗ nó nằm. Bài học: mỗi sửa đổi trên hình phải được xem lại bằng câu hỏi "nó có tạo ra một
    hình học lộ liễu khác không" (cung tròn, góc nhọn, đường thẳng tắp); và năm lần chấm cùng một nhận định "các mảng cứng ghép
    lại" là dấu hiệu cách dựng (hai ống tay, vòng khăn, mảng tóc phẳng) chứ không phải từng mục.

71. **Dựng lại tay, khăn, tóc (2026-12-29, bản 18; người dùng chọn "Dựng lại tay khăn tóc")**. Ba cách dựng thay cho ba
    nhóm lỗi lặp lại qua năm lần chấm. (a) Ống tay áo là MỘT đa giác (`sleeve2`, hàm `sleeve`): mép ngoài bắp tay, góc khuỷu
    bo bằng đường cong Bézier, mép ngoài cẳng tay; mép trong đi qua điểm gập thật (giao hai mép trong) rồi phồng một nếp chồng
    ngay sau chỗ gập; phía nào của bắp tay quay xuống đất thì phía đó võng (đo bằng dấu của pháp tuyến trên khung, không gán
    cứng "mép trong"); tay đưa ngang thì thêm một mảng dốc vai nối mép trên ống tay lên chân cổ. Hai ống ghép ở khuỷu luôn lộ
    hai đoạn thẳng và một góc ghép, bo thế nào cũng đọc thành ống cứng. (b) Khăn: một mép chéo chạy quanh vòng khăn tách hai
    lớp quấn và đổ dải bóng hẹp xuống lớp dưới (`_scarf_turn`); nút là vòng dải bo tròn hơi nghiêng với nếp chạy dọc theo
    chiều quấn (đĩa tròn có nếp toả tâm đọc thành cái khuy); hai đầu khăn dài ngắn khác nhau chui ra dưới vòng dải. (c) Tóc
    có bóng khối: tóc rủ là bức vách đứng nên xét pháp tuyến NGANG của lọn (xét pháp tuyến ở gốc thì lọn mọc trên đỉnh đầu
    luôn "sáng"); phần lọn còn ôm sọ lấy ranh sáng-tối của chính vỏ tóc, và vỏ tóc được tô bóng bằng CÙNG ranh đó (khoét bóng
    quanh gốc lọn thì gốc lọn tối nằm trên vỏ sáng: đầu lọn vuông, mép răng cưa); mảng bóng không thụt mép (thụt 0,004 để lại
    một sợi màu sáng dọc mép lọn, đọc thành nét viền cam). Màu bóng của tóc trong `finish.DUSK_SET` có hệ số riêng: nhân màu
    bóng chung ra gần đen, một mảng bóng khối lớn thành lỗ đen. Sai lầm trên đường làm: tô bóng cả lọn theo pháp tuyến gốc
    (mảng tối vuông đầu); cắt tóc sau gáy bằng một đường ngang ở ngang cằm (thành tóc cắt bằng); kiểm thử cũ khẳng định
    "không có nút khăn" phải viết lại theo thiết kế mới chứ không xoá.

72. **Lần chấm sáu trên bản 18: dựng lại cũng trượt, và sinh lỗi mức 3 mới**. Bóng khối tô theo TỪNG LỌN (lọn này tối,
    lọn kia sáng) cho ranh sáng-tối thẳng đứng chạy theo mép lọn, có bậc, trong khi đỉnh đầu sáng suốt bề ngang: người xem
    đọc thành tóc nhuộm hai màu chứ không phải bóng. Ranh bóng trên một khối tròn phải là MỘT đường cong ôm khối, cắt ngang
    qua các lọn, và đi liền từ đỉnh đầu xuống phần tóc rủ. Dốc vai nối mép trên ống tay thẳng lên chân cổ xoá mất mỏm vai:
    thành một đường dốc thẳng từ cổ tới khuỷu. Vai phải có chỏm (cơ delta) nhô lên rồi mới xuôi xuống bắp tay, và khi tay
    giơ thì mỏm vai nâng lên. Bài học về cách làm: bản xem nhanh phẳng màu và mắt của chính người dựng đã cho cả hai thứ
    này là "khá hơn"; chỉ người chấm chưa xem bản cũ mới thấy nó đọc thành gì. Sáu lần trượt cùng một nhận định nghĩa là
    giới hạn nằm ở phương pháp (ghép hình học thủ tục), không phải ở số vòng sửa; phải hỏi người dùng về hướng đi.

73. **Thử quy ước nét của phim chiếu rạp bằng khung khoá vẽ tay (2026-12-29; người dùng: "Bạn tìm Anime Yourname và thử xem nét
    vẽ từ đó")**. Nguồn: ảnh kèm bài ghi chép sản xuất trên blog.sakugabooru.com (2017-07-28); các quy ước dưới đây là tự quan
    sát từ ảnh, bài viết không mô tả kỹ thuật nét; ảnh phim không đưa vào kho, nhân vật vẫn là Sao. (a) Tóc một mảng một tông,
    2-4 nét sợi ngắn, 4-7 vệt sáng nhỏ, mái là vài mảng to nhỏ không đều. (b) Chiều tối ngược sáng: TÔNG BÓNG là nền của cả
    người, ánh đèn là một mảng mỏng có hình ở mép quay về đèn (bản 18 làm ngược lại). (c) Ống tay là đoạn gần thẳng gãy ở nếp,
    vai có chỏm, ít nét nếp. (d) Nét mảnh, màu tối của chất liệu; mũi chỉ là một nét. Cách làm: `studio/keydraw.py`, mỗi hình là
    một đường viền đặt điểm bằng mắt trên khung 1080x1920 (dấu `!` = góc nhọn), mảng sáng và mảng bóng cũng vẽ tay rồi cắt theo
    hình; mặt lấy nguyên từ bộ khung. Nền và mặt lưu đệm nên mỗi lần sửa xem lại mất khoảng 1,6 giây thay vì 72 giây. Ba người
    chấm mới, mỗi người một bản, đều đánh TRƯỢT ở mức chiếu rạp và xếp mức "truyền hình thường": mặt khá, ánh sáng hợp cảnh, nhưng thân
    không có đường động tác, tay giơ như ống nhồi, tóc trái như tấm rèm, găng phẳng. Bản cuối sửa thêm màu da, nét vai và bỏ
    sáng dưới cằm, chưa được chấm lại. Sai lầm trên đường làm: sợi tóc lẻ vẽ rời đọc thành vết xước; bề rộng mảng sáng đều
    tăm tắp đọc thành viền dịch chỗ chứ không phải ánh sáng (phải nở ở mặt ngửa lên, tắt ở chỗ lõm).

74. **Khung vẽ tay bản B2 (2026-12-29; người dùng chọn "Theo nét bản B")**. Thứ đổi nhiều nhất là DÁNG, không phải nét: lồng ngực
    đẩy về phía tay giơ, hông trụ nhô về phía kia và cao hơn, đai dốc ngược đường vai (`pose_warp`); trước đó hông đẩy nhầm về
    phía tay giơ nên thân đứng như ma-nơ-canh. Tay giơ: đường trên vai lồi từ cổ tới giữa bắp tay, nách là đường cong vải nối
    sườn lên mặt dưới tay (không phải góc vuông), bắp tay thon dần, khuỷu tù, cẳng tay ngả ra ngoài. Bóng tiếp xúc (`Sheet.cast`:
    dịch hình phía trên theo hướng khuất đèn, cắt theo hình phía dưới, nhân tối) của tóc, khăn, nút, đai lên áo gỡ được cảm giác
    giấy cắt xếp chồng. Sáng phải kiểm vật cản: mái tóc dày nằm giữa đèn và cổ thì cổ không có mảng sáng. Sai lầm trên đường
    làm: khe tối giữa hai chân rộng đọc thành ống quần; vệt bóng tóc có giọt đọc thành kem chảy; lọn tóc vẽ rời phải có gốc
    nhọn hoặc giấu dưới mảng khác. Ba người chấm mới trên ba bản liên tiếp vẫn đánh trượt mức chiếu rạp ("truyền hình thường"),
    mục mức 3 còn một (tay giơ); bản cuối sửa thêm tay, bóng, đai sau lần chấm đó nên chưa được chấm lại.
75. **Phác chì trước, màu sau (2026-12-29; người dùng bác B2: "gớm chết này mà đòi pair với yourname à. Vẽ lại sketch trc
    đã")**. Màu và đổ bóng che lỗi hình của chính mình; đưa bản màu khi hình chưa đứng được là đi ngược thứ tự. Phác bằng
    `studio/sketch.py`, không mượn hình của bộ khung cũ. Những thứ đổi được nhận định "ống ghép lại" nhiều nhất:
    (a) tay giơ có nếp gập ở trong khuỷu THẤP hơn vai rõ rệt, bắp tay vồng qua nếp, khuỷu hai góc chứ không phải chữ U;
    (b) bàn tay năm ngón: rễ ngón cao dần tới ngón giữa, ngón út và áp út hơi gập vào, cả bàn nghiêng ra ngoài so với cẳng
    tay, lòng bàn tay dài gần bằng ngón giữa; (c) tay đút túi: vẽ cẳng tay TRƯỚC đai, miệng túi là một khe chéo cắt ngang gấu
    tay, dưới khe chỉ có khối khớp ngón đội vải; vẽ thành túi có viền kín thì đọc ra cái bao treo ở cổ tay; (d) hông đẩy lệch
    bằng một hàm cong trơn (PCHIP), nội suy thẳng để lại gãy khúc cùng độ cao trên mọi nét; (e) mái tóc: mọi lọn đi từ một
    đường ngôi ngắn, chân nhẹ ngọn đậm; chân rải đều theo hàng ngang đọc ra rèm. Khi người dùng đã bác, không so với tên
    phim nào nữa.
76. **Mặt ba phần tư phải tính từ một khối quay (2026-12-29; người dùng về phác chì: "vẫn gớm chết cái tỉ lệ mặt")**. Đặt mắt,
    mũi, miệng, viền má bằng mắt cho ra mặt nhìn thẳng dán lên đầu quay: má gần rộng trống, cằm nhọn, mắt xa to bằng mắt gần.
    `studio/sketch_face.py`: khai tỉ lệ ở mặt nhìn thẳng (`Face`), quay 25° trên mặt cong rồi mới vẽ; viền má xa là đường bao của
    khối, cộng hốc mắt lõm nhẹ. Chỗ phải chỉnh tay sau khi quay: mắt xa hẹp còn khoảng 0,88 và thấp độ mở 0,93, tròng xa hẹp
    0,74, nhấc 3 đơn vị; mũi nhô về phía quay; hàm gần cong đều từ tai tới cằm (dốc thẳng đọc ra cái khiên); lọn tóc xa nằm SAU
    má, đè lên trước là mất viền mặt; mày vẽ đè lên mái. Miệng mím một nét nhấn hai khoé; mảng xám hình bán nguyệt đọc ra lưỡi.
77. **Khi nét sinh bằng mã không đạt, làm từ hình có sẵn (2026-12-29; người dùng chọn "Làm từ hình có sẵn" và gửi hình)**.
    `studio/cutout.py`, chưa duyệt. Hình nên có: nền phẳng một màu, tay giơ không chạm mặt và tóc. Cách cắt đã chạy được:
    (a) phóng hình lên cỡ khung TRƯỚC rồi mới tách nền và gỡ màu nền khỏi viền; tách ở cỡ nhỏ rồi phóng thì mép răng cưa;
    (b) lớp trên mang theo 2 điểm vải sát mép, lớp dưới lấn 3–5 điểm vào dưới lớp trên; hai mép mềm chỉ chạm nhau là hở khe;
    (c) tóc sau phải lấn sâu dưới áo bằng màu lọn tóc gần nhất, nếu không tóc đung đưa là rách khỏi vai;
    (d) cử động = trường dịch chuyển trơn, bằng 0 ở gốc; tính trên lưới thưa 8 điểm, 4 giây 60 hình/giây mất 40 giây;
    (e) chớp mắt: hàng mi tách riêng trượt xuống đường mi nhắm, phía trên là màu da sạch; kéo giãn điểm ảnh mắt thì méo;
    (f) nhịp vẫy đều tăm tắp đọc ra máy móc: đổi biên độ và tốc độ từng nhịp, bàn tay rồi ngón tay trễ sau, thân nghiêng ngược.
78. **Từ đoạn thử lên 10 giây (2026-12-29; người dùng: "Làm đủ 10 giây"; bản 10 giây chưa duyệt)**. Kéo dài một động tác thì
    máy móc: chia hai đợt vẫy, giữa có quãng dừng (nghiêng đầu, nhắm mắt, gió mạnh hơn), đợt sau chỉ còn nửa biên độ, máy
    quay tiến 4%. Đầu nghiêng nhiều hơn thì lộ lỗi cắt mà đoạn thử giấu: đầu lọn tóc mảnh phải khoanh tay (`TIPS`), vùng có
    vải sau lọn tóc phải khai rõ (`SCARF`). Chấm sáng ở viền = ngưỡng độ đục thấp hơn độ đậm thật của nét mực. Phần tóc vá
    phải kết thúc bằng đuôi vuốt chéo, không cắt ngang. Sửa xong một mép phải soi lại cả chín vùng: hai lần sửa đã làm hỏng chỗ khác.
79. **Đổi góc nhìn mà không đổi nhân vật (2026-12-30; người dùng xem hình 3/4 trả lời "Đúng là Sao"; xem đoạn phim 6 giây trả lời "Đoạn này đạt")**.
    Luôn sửa từ MỘT hình gốc đã duyệt bằng model sửa ảnh (Qwen-Image-Edit trên kernel Kaggle có sẵn), không tạo lại từ chữ,
    không sửa tiếp từ hình vừa ra. Lời nhắc: nêu góc mới, rồi liệt kê những thứ phải giữ (mặt, mắt, mái, khăn, số nút, cổ tay,
    nét, tỉ lệ, khung). Vẽ 4 hạt giống, đo màu tóc/khăn/áo so với hình gốc (lệch dưới 4 là cùng nhân vật), nhìn tay và tai rồi
    mới chọn; tay hỏng thì ghép tay của hạt giống khác. Dấu mờ ở góc hình gốc bị chép theo: phải soi góc.
80. **Cắt lớp hình 3/4 (`studio/cutout34.py`)**. Ngọn lọn tóc đè lên khăn áo: khoanh tay từng lọn trên lưới phóng 12 lần, đừng lọc
    theo màu (lần lọc màu để lại mẩu tóc đứt và vụn đỏ). Tóc khuất sau vai: chép chính lọn tóc thật, dịch vào trong và tối đi, thay
    vì tô màu nhoè. Dưới đuôi khăn: màu vải sạch gần nhất rồi vẽ nối các nét ve áo, nẹp cúc. Da mí lấy một màu cố định khi quanh
    mắt có tóc. Mí khép nửa chừng phải còn cong lên (`ARCH`), mí thẳng trông như lườm. ĐỪNG sửa thêm hình đã được duyệt: tóc tôi vẽ
    phủ tai làm hỏng tai, phải trả lại. Gió chỉ thật khi tóc, khăn, vạt áo, tay áo và tuyết cùng nghiêng một phía.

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
- Xoắn thân: 0 dưới y = 3,35, đủ góc trên y = 4,30, chuyển mượt ở giữa; cảnh mẫu 0° → −15° (khung 80) → −9° →
  −12°. Vạt áo trễ theo thân 3 khung (`skirt_lag`).
- Tay áo: cánh tay phình ngoài 0,026 tại 26% chiều dài, phình trong 0,016 tại 66%; cẳng tay 0,024 tại 20% và
  0,012 tại 42%. Xương: cánh tay 0,88, cẳng tay 0,76.
- Đai áo: y 3,545–3,72, nới 0,022 khỏi áo. Eo gãy vào khoảng 10% so với ngực.
- Nét: bán kính nét bao 1,5 đơn vị điểm ảnh (nét rộng 3 px ở 1080x1920). Hệ số theo sáng: +0,34 ở phía tối,
  −0,21 ở phía sáng, làm mượt dọc đường bao. Thuôn: vào 10% chiều dài, thoát 20%, trần 12 và 24 lần bán kính;
  nếp và sợi tóc thuôn 30% và 45%.
- Dải khăn: gợn 46° × s^0,8 theo sóng chạy, cộng một lần lật 168° ở 56% và 74% chiều dài (hai đuôi khác nhau);
  bề dày nhìn thấy tối thiểu 0,045; vùng có n·L < 0,36 hoặc mặt trái tô tông bóng.
- Bản phác: nét dựng bán kính 0,6, hai lượt độ đục 0,34 và 0,22; nét hình chính 0,82; nét nhấn 1,0.
- Thời gian: xem trước bằng PIL 0,4 giây/khung; Blender 1080x1920 bản phác khoảng 2 giây, bản tô khoảng 8 giây.
- Mắt bản 3: viền tròng = tròng trừ e-líp 0,90 × 0,89; quầng con ngươi 0,54 × 0,56 bán trục tròng; đáy sáng e-líp
  0,74 × 0,44 đặt thấp 0,50; lõi rực 0,50 × 0,22 đặt thấp 0,66; 9 tia vân trong cung 200°–340°; dải bóng mí cao 0,50
  bán trục đứng của tròng; gai mi ở 75%, 86%, 95% bề ngang, dài 0,42 / 0,60 / 0,75 × 1,55 × `lash`.
- Tóc bản 3: lọn mái mảnh rộng 5° kinh độ; nhánh tách ngọn bắt đầu ở 52–64% chiều dài, rộng 24% lọn; vệt sáng: nửa
  bề ngang 1,7–2,7° (vệt dày) và 0,8–1,4° (vệt mảnh), khe giữa nhóm 4,5°.
- Bóng sâu suy từ tông bóng × (0,88; 0,83; 0,89); tông sáng suy từ nền pha 42% trắng ấm.
- Lớp hoàn thiện (tỉ lệ theo chiều cao khung): má nhoè 0,65%; bóng mềm dịch 2,0% nhoè 1,2%, cường độ 0,20; ánh hắt
  phông 0,10; viền sáng rộng 0,36%, cường độ 0,80; quầng điểm sáng: thân 0,3%, quầng 1,6%; khuếch tán nhoè 1,4% ở
  0,09; quầng vùng cháy ngưỡng 0,93; hạt 0,0035; tối góc 0,14; chuyển sắc tóc 0,30; màu môi trường 0,14.
- Phông: vẽ ở 230 px mỗi đơn vị trên vùng x −4…4, y 0,8…9,6; đường chân trời y 3,62; tuyết ba lớp 150 / 60 / 11 hạt.
- Thời gian bản phim: Grease Pencil nhân vật nền trong suốt khoảng 5 giây + ghép khoảng 2 giây mỗi khung 1080x1920.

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
- [ ] Đường vai và đường hông không song song ở dáng ngoái lại; áo có eo; tay áo hai mép không đối xứng.
- [ ] Nếp vải đếm được, đúng chỗ gập và chỗ kéo, quay theo thân; không nếp nào trôi trên hình.
- [ ] Nét bao dày mỏng theo đèn, nét mặt mảnh nhất, đầu nét thuôn; không nét nào đổi bề dày giữa hai khung liền.
- [ ] Dải khăn đọc ra hai mặt, tua không thành răng cưa.
- [ ] Mắt: mọi lớp trong tròng nằm trong tròng và trong khe mắt; đốm sáng lớn ở cùng một phía trên hai mắt; hai
      tròng bị mí cắt bằng nhau.
- [ ] Bóng sâu chỉ chiếm phần nhỏ của mảng bóng; không mảng lớn nào trống trơn, mặt là chỗ yên nhất.
- [ ] Mặt 3/4: miệng không đối xứng qua đường giữa (nửa xa ngắn hơn), đầu mũi nằm lệch về phía mặt xa, mày nằm
      ngay trên mắt, hai mắt cùng một mức, khe miệng ở một phần ba mũi–cằm.
- [ ] Bản phim: mặt không cháy sáng, viền sáng chỉ ở phía mặt trời, không có quầng trắng quanh cả người, phông nhoè
      hơn nhân vật, hạt và tuyết giống hệt khi ghép lại cùng một khung.

## Chưa làm được ở bản 3c
- Người dùng chưa duyệt bản nào (2026-12-26); đích cô ấy nêu là mức anime điện ảnh, bản 3c chưa tới đó.
- Tóc: lọn sau đã có lọn con và lớp tóc trong, nhưng mảng tóc trên đỉnh đầu vẫn phẳng, tóc mái chưa gom thành ba
  khối theo đường ngôi, lọn chưa xoắn.
- Chưa có tai, ngón tay, chân; vai chưa có khối cơ delta và cơ thang (khăn đang che); hai bàn tay chắp sau lưng
  chưa phân vai tay nắm – tay được nắm.
- Chưa chọn mức chi tiết theo cỡ mắt trên khung.
- Bóng vẫn là hình tính từ khối, chưa "thiết kế" thành mảng có đảo sáng; màu bóng chưa xoay sắc độ theo từng màu.
- Phông vẽ bằng nhiễu và hình cơ bản, nhoè mạnh để che: chưa chịu được khi đứng nét. Chưa tính ghép trong không
  gian tuyến tính, chưa có viền sáng hai tầng, chưa có lệch màu ở rìa ống kính.
- Chưa có chỗ nét tụ mực ở góc khuất và nét bao phía sáng đứt quãng.
- Chưa xuất lại cả 10 giây ở bản 3c: mới có bốn khung chính; chưa soát nhấp nháy khi chuyển động.

## Chỗ các nguồn nói khác nhau
- **Số đầu của thiếu nữ**: 6 (justcolor), 5–6 (MediBang), 6,5 (painterartist). Hồ sơ đang dùng 6.
- **Độ dài tay**: thang 6 đầu đặt cổ tay ngang đáy chậu (3,0) và đường vai khoảng 4,67. Hồ sơ `sao_anime` bản 3 có
  vai ở 4,52 và cánh tay + cẳng tay = 1,64 (bản 2 là 1,82), cổ tay buông thẳng ở 2,88: còn dài hơn nguồn khoảng
  0,1 đầu. Một nguồn dựng hình cho tỉ lệ cánh tay : cẳng tay : bàn tay là 5 : 4 : 3.
- **Vị trí miệng**: phần tư trên của đoạn mũi–cằm (bài Clip Studio tiếng Nhật) hay gần cằm hơn (trang khác).
- **Nhịp vẽ**: anime truyền hình mặc định on threes (8 hình/giây) và một cảnh 10 giây thường chỉ 22–36 hình; cảnh
  mẫu dùng 139 hình vì sinh bằng mã không tốn công vẽ. Muốn đúng chất hoạt hình giới hạn thì phải giữ dáng lâu hơn.
- **Đầu quay cần bao nhiêu hình**: 8–12 là đọc được, 10–15 là mượt (một nguồn, độ tin trung bình). Cảnh mẫu dùng
  18 khung cho phần quay chính.
