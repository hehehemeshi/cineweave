---
id: chibi-look-upgrade-pass
title: Nâng nét vẽ và ánh sáng của một nhân vật chibi vẽ bằng mã (tỷ lệ, mắt, tóc, nét, bóng hai tầng, lớp hoàn thiện)
area: character
uses: [sk:char-head-height-proportions, sk:chibi-limb-length-caps, sk:head-ball-brow-and-centre-lines, sk:eye-iris-layer-stack, sk:eye-lash-taper-and-lid-crop-by-mood, sk:chibi-blush-and-mouth-placement, sk:hair-chibi-locks-tones-shine-band, sk:chibi-costume-three-tier-simplify, sk:appeal-contrast-and-asymmetry-audit, sk:line-weight-hierarchy-cleanup, sk:colour-coloured-line-art, sk:colour-cel-shadow-one-tone, sk:colour-highlight-and-rim-light, sk:finish-gradient-bloom-vignette-pass, sk:scene-background-subordinate-to-character, sk:char-model-sheet-turnaround, sk:char-cute-vs-imposing-head-eye-scale, sk:colour-near-black-off-white-extremes, sk:colour-tonal-ramp-fixed-hue, sk:colour-distinct-identity-set-min-distance, sk:comp-value-hole-echoed-accent-focus, sk:pipeline-standard-view-transform-for-flat-colour, sk:gp-data-model-points-strokes-layers, sk:gp-taper-stroke-end-to-zero-radius]
status: draft
---
## Khi nào dùng
Nhân vật đã có hồ sơ và dựng được phim, giờ cần một bản đẹp hơn mà vẫn là cùng một người. Làm trên bảng nhân vật
(`cast.py sheet`), không làm trên phim; người dùng duyệt bảng cũ cạnh bảng mới rồi mới dùng.

## Các bước
1. Đo lại theo đơn vị đầu: với thân 2,5 đầu, đầu rộng hơn cao một chút, thân hẹp hơn đầu, chân ngắn, tay dừng ở ngang
   hông; không vẽ khuỷu hay gối rõ, chỗ gập là một đường cong mềm. Sửa chân trước khi sửa thứ khác.
   (sk:char-head-height-proportions, sk:chibi-limb-length-caps)
2. Mặt đặt thấp và đo được: mắt dưới đường giữa đầu, mũi miệng tối giản, má hồng và miệng có vị trí cố định theo mắt.
   (sk:head-ball-brow-and-centre-lines, sk:chibi-blush-and-mouth-placement, sk:char-cute-vs-imposing-head-eye-scale)
3. Mắt là một chồng lớp cố định: nền mống mắt, phần ba trên tối và lạnh hơn, dải bóng mí vắt qua lòng trắng và mống
   mắt, vũng sáng ấm ở phần ba dưới, rồi đốm sáng trên cùng (một đốm chính cùng bên ở hai mắt và một chấm phụ). Mi trên
   một nét thuôn; mi và viền mắt lấy màu tối nhất của mống mắt hoặc tóc, không dùng đen. (sk:eye-iris-layer-stack)
4. Cảm xúc bằng mức mí che mống mắt và cỡ đốm sáng, ghi thành bảng trong `emotions.json`.
   (sk:eye-lash-taper-and-lid-crop-by-mood)
5. Tóc: 5–8 lọn không đều, mái khoảng ba hình, ba tông; dải bóng là một dải cong theo hộp sọ, đứt đoạn, màu sáng hơn
   nền chứ không trắng. (sk:hair-chibi-locks-tones-shine-band)
6. Trang phục cắt theo ba tầng (mảng tạo dáng, món cần có, một hai điểm nhấn), hai màu chính, đạo cụ ngắn và mập hơn.
   (sk:chibi-costume-three-tier-simplify, sk:appeal-contrast-and-asymmetry-audit)
7. Nét: viền ngoài dày, nét trong mảnh, dày lên thành nêm ở chỗ hai nét gặp nhau, mảnh hoặc hở ở phía sáng, đầu nét
   tròn và thuôn về 0. Màu nét lấy từ mảng tô kề bên, tối và đậm hơn. (sk:line-weight-hierarchy-cleanup,
   sk:colour-coloured-line-art, sk:gp-taper-stroke-end-to-zero-radius)
8. Bóng hai tầng có nguyên nhân: vài mảng lớn, mỗi mảng do một bộ phận đổ; tầng tối thứ hai chỉ ở chỗ kín (dưới tóc ở
   cổ, dưới hàm, chỗ vải chồng). Bóng ngả tím lạnh dưới đèn ấm, không xám; một viền cam mảnh ở ranh sáng–tối trên mặt;
   viền sáng có màu, không trắng. (sk:colour-cel-shadow-one-tone, sk:colour-highlight-and-rim-light)
9. Luật màu kiểm bằng mã: không đen/trắng tuyệt đối, bậc sáng tối giữ sắc độ, các màu nhận diện đủ xa nhau.
   (sk:colour-near-black-off-white-extremes, sk:colour-tonal-ramp-fixed-hue,
   sk:colour-distinct-identity-set-min-distance)
10. Lớp hoàn thiện của cảnh: phủ chuyển sắc mạnh trên nền, nhẹ trên nhân vật; toả sáng chỉ ở vùng sáng; vài đĩa sáng
    mờ sau nhân vật, hạt ở trước; tối góc nhẹ; một quầng tối mờ sau nhân vật để tách khỏi nền.
    (sk:finish-gradient-bloom-vignette-pass, sk:scene-background-subordinate-to-character,
    sk:comp-value-hole-echoed-accent-focus)
11. Bảng nhân vật có đường gióng và mọi trang phục trên cùng một thân trần; render bảng cũ và bảng mới cạnh nhau.
    (sk:char-model-sheet-turnaround)

## Bẫy
- Màu ra xỉn khi render thường do chế độ chuyển màu của cảnh, không phải do bảng màu: kiểm trước khi sửa màu.
  (sk:pipeline-standard-view-transform-for-flat-colour)
- Bảng "mí che bao nhiêu phần trăm" chỉ có một nguồn; tỷ lệ độ dày nét là ước lượng. Phải nhìn bằng mắt trên bảng.
- Sửa `cast.py`/`char.py` làm đổi phim đã duyệt: bản mới là hồ sơ nhân vật mới (phiên bản), phim cũ giữ bản cũ.
- Người dùng từng chê tay dài hơn thân và thân như cao su: mọi thay đổi tỷ lệ phải qua `pose_issues` và bảng nhân vật.

## Thử lại
`python cast.py sheet` cho bản cũ và bản mới, ghép cạnh nhau ở cỡ thật, gửi người dùng duyệt.
