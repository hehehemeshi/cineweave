---
id: lip-sync-minimal-mouth-chart
title: Nhép miệng tối giản - bảng miệng sáu hình, canh giờ theo tiếng, lớp diễn xuất phủ lên lời
area: animation
uses: [sk:lipsync-mouth-chart-minimal-set, sk:lipsync-timing-hold-lead-skip, sk:lipsync-acting-layer-over-speech, sk:char-model-sheet-turnaround, sk:char-stay-on-model, sk:gp-time-offset-loops-and-pose-switching, sk:gp-frames-api-retime-reuse-tag, sk:anim-timing-ones-twos-threes, sk:acting-expression-change-staggered, sk:acting-head-tilt-and-body-attitude, sk:anim-blink-timing, sk:face-acting-fault-checklist, sk:face-chibi-readable-simplification, co:viseme, co:mouth-chart, co:dropped-jaw-mouth, co:on-twos]
status: draft
---
## Khi nào dùng
Nhân vật nói một câu ngắn, reo, hoặc hét, và miệng phải trông như khoá vào tiếng mà không lắp bắp. Cần đã có bảng
mẫu của nhân vật (`character-construction-model-sheet`) và các nhịp diễn của câu
(`facial-acting-expression-gaze-laugh`). Playbook này chỉ có một nguồn viết (`doc:facial-expressions-acting`) và
chưa qua luyện tập: `studio` chưa có bảng miệng. Tiếng cười không lời thuộc playbook diễn xuất khuôn mặt.

## Các bước
**Bảng miệng**
1. Vẽ miệng nghỉ trước; mọi hình khác dựng từ nó để vị trí, bề rộng và độ đậm nét khớp nhau.
   (sk:lipsync-mouth-chart-minimal-set, co:mouth-chart)
2. Sáu hình: Khép (môi mím cho M, B, P); Răng (hé, hai hàm sát nhau — phần lớn phụ âm và âm "i"); Mở (hàm hạ cho
   các âm "a"); Rộng (khoé kéo ngang cho nguyên âm mở rộng nhất); Tròn (vòng chữ O, không bao giờ mở to hơn hình
   Mở); Chúm (môi nhỏ đưa ra trước cho "u", "w"). (sk:lipsync-mouth-chart-minimal-set, co:viseme)
3. Chỉ thêm khi lối vẽ có thấy răng lưỡi: răng trên môi dưới cho F, V; lưỡi lên cho L, Th; một hình hàm trễ hết cỡ
   cho tiếng hét. (sk:lipsync-mouth-chart-minimal-set, co:dropped-jaw-mouth)
4. Mỗi tâm trạng nhân vật nói thì vẽ một bộ nữa của cùng các hình (bộ cười, bộ giận), khoé miệng lệch theo tâm
   trạng. (sk:lipsync-mouth-chart-minimal-set, sk:lipsync-acting-layer-over-speech)
5. Phát thử hai chuỗi Khép–Mở–Rộng và Mở–Tròn–Chúm: phải chảy như một chuyển động; răng trên không nhảy giữa các
   hình. Đưa bảng miệng vào bảng mẫu. (sk:lipsync-mouth-chart-minimal-set, sk:char-model-sheet-turnaround,
   sk:char-stay-on-model)
6. Trên Grease Pencil: mỗi hình miệng một drawing trên một layer riêng, đánh số; chọn hình theo số bằng Time Offset
   chế độ Fixed Frame (đặt key cho `Frame`), hoặc chép key dùng chung drawing; khi vẽ bằng mã thì một tham số rời
   rạc chọn hình. (sk:gp-time-offset-loops-and-pose-switching, sk:gp-frames-api-retime-reuse-tag)

**Canh giờ**
7. Nghe câu nhiều lần; chép nó ra theo **âm** chứ không theo chữ, đánh dấu trọng âm và chỗ lấy hơi.
   (sk:lipsync-timing-hold-lead-skip)
8. Đặt key các hình lớn trước: nguyên âm mở ở âm tiết có trọng âm, hình Khép ở mọi M, B, P.
   (sk:lipsync-timing-hold-lead-skip)
9. Mỗi hình miệng giữ ít nhất hai khung, lâu hơn ở nguyên âm có trọng âm. Phụ âm thì bật nhanh, nguyên âm thì giữ;
   nói nhanh chỉ giữ lại nguyên âm và các lần khép. (sk:lipsync-timing-hold-lead-skip,
   sk:anim-timing-ones-twos-threes, co:on-twos)
10. Dời mỗi hình sớm hơn tiếng của nó một hai khung; lần khép môi phải xong trước khi nghe thấy phụ âm. So bản sớm
    với bản đúng giờ khi phát lại, giữ bản trông khoá hơn. (sk:lipsync-timing-hold-lead-skip)
11. Đi qua hình Mở giữa Khép và Rộng. Trở về miệng nghỉ giữa các cụm từ và im trong chỗ ngắt.
    (sk:lipsync-timing-hold-lead-skip)

**Lớp diễn xuất phủ lên lời**
12. Dựng thái độ của thân và biểu cảm cho từng nhịp của câu **trước** khi đụng tới miệng; giữ biểu cảm suốt các từ,
    chỉ đổi khi ý nghĩ đổi. (sk:lipsync-acting-layer-over-speech, sk:acting-expression-change-staggered,
    sk:acting-head-tilt-and-body-attitude)
13. Cảm xúc nằm ở mày, mi và ánh nhìn; miệng chỉ lệch theo tâm trạng mà không mất các lần khép (nụ cười rộng quá
    làm môi không khép được ở M, B). (sk:lipsync-acting-layer-over-speech)
14. Nhấn từ có trọng âm: gật đầu, nhướn mày lên đỉnh ngay trước âm tiết, hàm mở rộng hơn một chút. Quay đầu và cử
    chỉ bắt đầu vài khung trước câu chúng thuộc về. (sk:lipsync-acting-layer-over-speech)
15. Chớp mắt trước một câu lớn; đứng yên ở nhịp quan trọng nhất. (sk:lipsync-acting-layer-over-speech,
    sk:anim-blink-timing)
16. Tiếng hét: hàm trễ rộng, mày và mắt hết cường độ, vài in-between đi vào dáng cực.
    (sk:lipsync-acting-layer-over-speech)
17. Soát: miệng có há hết cỡ ở mọi âm tiết không, có bao giờ nghỉ không; mặt và đầu có đứng im quanh cái miệng đang
    chạy không; thử tắt tiếng xem câu còn đọc được thái độ không. (sk:face-acting-fault-checklist)

## Tham số khi vẽ bằng mã
- Số hình: tối thiểu 6 + nghỉ; bảng đầy đủ 9–10; lối rất đơn giản 5–6. Các nhóm trông giống nhau: p/b/m; t/d/n/l;
  k/g/ng.
- Giữ tối thiểu 2 khung mỗi hình (on twos); đi trước tiếng 1–2 khung; lần khép có thể chỉ 1–2 khung nhưng phải có.
  Ví dụ ở 24 fps, câu "Hello, my friend": hình Tròn giữ khoảng 6 khung, M khép 2 khung; một từ hai âm chiếm 2–6
  khung tuỳ tốc độ.
- Nhấn: mày hoặc tay 6–12 khung, đỉnh 1–2 khung trước âm tiết có trọng âm; ý nghĩ đi trước câu vài khung.
- `char.py` hiện chỉ có **một** tham số `mouth` (0…1): dưới 0.25 là một nét cười (rộng `0.15 + 0.1·mouth`), từ 0.25
  là hình miệng há có lưỡi (rộng `0.17 + 0.05·mouth`, cao `0.10 + 0.16·mouth`), đặt ở (0.26·yaw, −0.52) so với tâm
  đầu. Quy ra bảng miệng thì mới có: nghỉ (0), Mở vừa (0.4–0.5), Mở to / hét (1.0). Chưa có Khép mím, Răng, Rộng,
  Tròn, Chúm; bề rộng gần như không đổi (0.17–0.22) nên không tách được Rộng khỏi Tròn.
- `xmas.py` không có lời thoại; `mouth` chỉ đi theo biểu cảm (0.1 quyết tâm, 0.42 ngỡ ngàng, 1.0 reo) và nhịp cười
  0.82 ↔ 1.0 mỗi 2 khung, với độ trễ `LAG["mouth"] = 2` khung so với mắt.

## Kiểm tra trước khi coi là xong
- [ ] Bảng miệng: xếp chồng các hình lên miệng nghỉ — tâm, bề rộng gốc và độ đậm nét trùng nhau.
- [ ] Bước từng khung: không hình miệng nào chỉ hiện một khung (trừ lần khép cố ý ngắn); không có hai hình Mở to
      liền nhau cho hai âm tiết liền nhau nếu câu nói nhanh.
- [ ] Ở mọi âm M, B, P có một hình Khép, và nó xuất hiện trước tiếng 1–2 khung.
- [ ] Giữa hai cụm từ miệng trở về hình nghỉ; trong chỗ ngắt miệng đứng yên.
- [ ] Phát có tiếng: miệng không trễ sau tiếng; phát bản dời sớm và bản đúng giờ để so.
- [ ] Tắt tiếng: vẫn đọc được thái độ của câu từ mày, mắt, đầu; biểu cảm không đổi theo từng từ.
- [ ] Từ có trọng âm có một cú nhấn (đầu, mày hoặc hàm) lên đỉnh trước âm tiết, không sau.

## Chỗ các nguồn nói khác nhau
- **Bao nhiêu hình miệng.** Trong `doc:facial-expressions-acting`: 6 + nghỉ là tối thiểu, 9–10 cho bảng đầy đủ, 5–6
  cho lối rất đơn giản; nguồn cũng cảnh báo quá nhiều hình thì nhoè và tốn công, và miệng chi tiết không hợp với
  mặt rất đơn giản. Với mặt chibi của `char.py`, thẻ `sk:face-chibi-readable-simplification` còn dặn miệng chỉ há to
  khi cười hay hét — nên bắt đầu ở mức 5–6 hình.
- **Sớm bao nhiêu.** Thẻ cho 1–2 khung trước tiếng và bảo so bản sớm với bản đúng giờ rồi chọn bằng mắt: nguồn
  không coi một con số là luật.
- **Chưa có gì trong mã để đối chiếu.** `char.py` không có bảng miệng, `xmas.py` không có tiếng. Mọi con số ở trên
  là của một nguồn duy nhất và chưa được thử trong `studio`.
- **Time Offset.** Thẻ `sk:gp-time-offset-loops-and-pose-switching` ghi: ở chế độ Fixed Frame không có gì đổi khi
  phát trừ khi đặt key cho `Frame`; `studio` chưa dùng modifier này nên cách chọn hình bằng nó chưa được kiểm.
