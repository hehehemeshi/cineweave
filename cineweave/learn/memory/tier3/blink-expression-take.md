---
id: blink-expression-take
title: Chớp mắt, đổi biểu cảm và phản ứng (take)
area: animation
uses: [sk:anim-blink-timing, sk:anim-take-anticipation-accent-settle, sk:anim-anticipation-before-action, sk:anim-holds-and-moving-holds, sk:anim-secondary-action-supports-main, sk:anim-exaggeration-with-restraint, sk:anim-overlap-chain-offset, sk:anim-appeal-readable-design, sk:char-model-sheet-turnaround, sk:colour-value-contrast-focal-point, sk:colour-coloured-line-art, sk:gp-time-offset-loops-and-pose-switching, sk:face-expression-recipes-eight-emotions, sk:acting-expression-change-staggered, sk:acting-eyes-lead-the-head-turn, co:moving-hold, co:anticipation, co:settle, co:gaze-lead]
status: draft
---
## Khi nào dùng
Làm cho khuôn mặt sống trong một cảnh diễn xuất: (a) chớp mắt tự nhiên trong lúc nhân vật đứng yên hoặc đang diễn;
(b) đổi từ biểu cảm này sang biểu cảm khác sao cho người xem kịp đọc; (c) một phản ứng rõ rệt (ngạc nhiên, vỡ lẽ,
mừng rỡ) theo nhịp lấy đà – nhấn – lắng. Thân đã được dựng theo `block-action-pose-to-pose-timing`.

## Các bước
**Biểu cảm**
1. Lập bảng biểu cảm trước: khoảng sáu khuôn mặt (vui, buồn, giận, ngạc nhiên, nghi ngờ, chán) trên cùng một cấu
   trúc đầu, chỉ đổi mắt, mày, miệng. (sk:char-model-sheet-turnaround, sk:face-expression-recipes-eight-emotions)
2. Giữ khuôn mặt đủ đơn giản để đọc trong một cái liếc. (sk:anim-appeal-readable-design)
3. Mỗi biểu cảm cần người xem đọc được thì giữ khoảng nửa giây trở lên; giữ bằng moving hold, không đứng hình.
   (sk:anim-holds-and-moving-holds, co:moving-hold)
4. Đặt lúc đổi biểu cảm **trước hoặc sau** một động tác lớn của thân, không đặt giữa động tác.
   (sk:anim-secondary-action-supports-main, sk:acting-expression-change-staggered)
5. Giữ nét đậm nhất và tương phản mạnh nhất của cả hình ở mắt. (sk:colour-value-contrast-focal-point,
   sk:colour-coloured-line-art)

**Chớp mắt**
6. Chuẩn bị ba trạng thái mắt cùng vị trí: mở, nhắm, hé (hơi nheo). (sk:anim-blink-timing)
7. Mắt nhắm suy ra từ mắt mở để đường mi nằm đúng chỗ; bỏ tròng trắng, con ngươi, đốm sáng. (sk:anim-blink-timing)
8. Thứ tự phơi hình: mở → nhắm → hé → mở. Nhắm thẳng, không có hình trung gian; mở ra qua một hình hé.
   (sk:anim-blink-timing)
9. Hình nhắm và hình hé mỗi hình chỉ giữ vài khung; nhắm lâu sẽ thành buồn ngủ. (sk:anim-blink-timing)
10. Rải các lần chớp không đều nhau, cách nhau vài giây. (sk:anim-blink-timing)
11. Chớp có diễn xuất: đầu cúi nhẹ khi mi khép, ngẩng nhẹ và mắt mở to hơn bình thường một chút sau đó. Khi quay
    đầu, đặt một lần chớp ở giữa cú quay; mắt tới đích trước, rồi đầu, vai. (sk:anim-blink-timing,
    sk:anim-overlap-chain-offset, sk:acting-eyes-lead-the-head-turn, co:gaze-lead)
12. Nếu mắt / miệng là một kho hình vẽ sẵn thay vì tham số: lưu mỗi trạng thái ở một keyframe và chọn hình theo số
    bằng Time Offset kiểu Fixed Frame. (sk:gp-time-offset-loops-and-pose-switching)

**Phản ứng (take)**
13. Dáng đầu: nhân vật vừa nhận ra điều gì đó. (sk:anim-take-anticipation-accent-settle)
14. Lấy đà: một động tác nhỏ hơn và **ngược hướng** với cái sắp tới — đầu cúi, vai nhô, mắt nhắm; hãm mạnh cả lúc vào
    lẫn lúc ra. (sk:anim-take-anticipation-accent-settle, sk:anim-anticipation-before-action, co:anticipation)
15. Nhấn (accent): dáng cực đoan nhất — đầu ngẩng, vai hạ, mắt mở to; đi tới đó không hãm, hoặc bật thẳng trong một
    khung. (sk:anim-take-anticipation-accent-settle, sk:anim-exaggeration-with-restraint)
16. Lắng: hãm dần về một bản nhẹ hơn của dáng nhấn và **giữ bản này** — đây mới là dáng người xem đọc.
    (sk:anim-take-anticipation-accent-settle, sk:anim-holds-and-moving-holds, co:settle)
17. (Tuỳ chọn) kéo dài nhịp nhấn bằng cách xen kẽ hai dáng nhấn gần giống nhau; hoặc thêm một nhịp "lấy đà cho lấy
    đà" phía trước. (sk:anim-take-anticipation-accent-settle)

## Tham số khi vẽ bằng mã
- Tham số mặt trong dict dáng của `char.py`: `eyes` (1 mở … 0 nhắm), `happy` (1 = mắt cười hình cung), `mouth`
  (0 mỉm … 1 há to), `brow` (0 … 1 nhướn), `pitch`, `yaw` (dịch nét mặt theo hướng nhìn), `head_tilt` (độ).
- Ba trạng thái mắt bằng số: mở `eyes=1`; hé `eyes=0.5` → mắt cao 0.35 + 0.65·0.5 = 67.5% lúc mở; nhắm `eyes<0.15` →
  thay cả con mắt bằng một cung cong xuống, nét dày ×1.7. Mắt cười (`happy`) là cung cong lên.
- Chớp trong `xmas.py`: `BLINKS = [(khung bắt đầu, số khung nhắm)] = [(17, 4), (62, 3), (85, 4)]`, sau đó 2 khung hé.
  Khớp số của bài hướng dẫn nguồn: nhắm 4 khung, hé 2 khung ở 24 fps (cả lần chớp 6 khung = 0.25 s).
- Khi nhân vật on twos, đặt khung bắt đầu chớp trùng khung có hình mới (khung lẻ trong `xmas.py`), nếu không hình
  nhắm sẽ bị rút ngắn hoặc mất.
- Khoảng cách giữa các lần chớp theo nguồn: 2–10 s lúc nghỉ (khoảng 17 lần/phút). Trong `xmas.py`: 45 và 23 khung
  (1.9 s và 1.0 s) — dày hơn nguồn; lần ở khung 62 là chớp diễn xuất lúc chạm đất.
- Mày: `brow=1` nâng mày 0.05 đơn vị (khoảng 3% chiều cao sọ). Miệng: dưới 0.25 là một nét cười; từ 0.25 là hình miệng
  há cao `0.10 + 0.16·mouth` đơn vị, có lưỡi.
- Take của nguồn (24 fps): bản cơ bản lấy đà 4 khung / nhấn 7 khung không hãm / lắng 7 khung; bản gắt lấy đà 6 khung /
  nhấn bật trong 1 khung / lắng 7 khung; lấy đà phụ phía trước 12 khung; nhấn kéo dài = hai dáng xen kẽ mỗi 2 khung,
  ít nhất 4 lần.
- Take trong `xmas.py` (sau khi tiếp đất): khung 62–64 mắt nhắm + người ép (`sy` 0.80) làm lấy đà; khung 71 dáng
  nhấn `AWE` với `sy=1.06`, đi tới bằng kiểu `over` (6 khung); khung 79 lắng về `AWE` (`sy=1.0`, 8 khung); giữ tới
  khung 94 (15 khung) với `head_tilt` 0 → 3°, `mouth` 0.55 → 0.7.
- Hold cho biểu cảm: 12 khung là vừa đủ, 16–18 thoải mái, từ 24 là dài.
- Giới hạn hiện tại của `char.py`: đã có `brow_tilt` (−1 quyết tâm … +1 ngỡ ngàng, lo) và `eye_wide`; chưa có miệng
  trễ xuống, chưa có mi trên che nửa mắt (nghi ngờ / chán), chưa có hướng nhìn của con ngươi, hai mày luôn đối xứng
  → làm được vui, ngạc nhiên, ngỡ ngàng, quyết tâm và mặt nghỉ.

## Kiểm tra trước khi coi là xong
- [ ] Ba hình mắt chồng lên nhau khít vị trí: đường mi của mắt nhắm nằm trong phạm vi con mắt mở.
- [ ] Mi và hình hai mắt đối xứng nhau qua trục mặt (từ luyện tập: mi lệch nhau làm mặt trông cáu).
- [ ] Xem từng khung một lần chớp: mở → nhắm ngay (không hình trung gian) → một hình hé → mở.
- [ ] Mỗi lần chớp dài tổng cộng không quá khoảng 10 khung; không lần nào mắt nhắm quá lâu thành buồn ngủ.
- [ ] Khoảng cách giữa các lần chớp không đều nhau.
- [ ] Trong cảnh diễn, lần chớp đi kèm một nhịp cúi / ngẩng đầu nhỏ, không chỉ riêng mi mắt động.
- [ ] Mỗi biểu cảm mới được giữ từ 12 khung trở lên và không rơi vào giữa một động tác lớn của thân.
- [ ] Take: thấy rõ nhịp ngược hướng trước dáng nhấn; từ lấy đà sang nhấn không có khung nào hãm lại.
- [ ] Dáng được giữ sau cùng là dáng lắng (nhẹ hơn), không phải dáng nhấn cực đoan.
- [ ] Trong lúc giữ, mặt không đứng chết: có thay đổi nhỏ giữa các hình.
- [ ] Ở cỡ thu nhỏ còn 1/4, vẫn đọc được biểu cảm; mắt là chỗ tương phản mạnh nhất của hình.

## Chỗ các nguồn nói khác nhau
- **Một lần chớp dài bao lâu.** `doc:animation-principles-timing` dẫn hai số đo: 100–150 ms và 100–400 ms (đổi ra
  2.5–10 khung ở 24 fps; phép đổi là của người ghi chú). Bài hướng dẫn vẽ trong cùng nguồn dùng nhắm 4 + hé 2 = 6
  khung (250 ms): nằm trong số đo thứ hai, dài hơn số đo thứ nhất.
- **Thứ tự hình.** Thứ tự mở → nhắm → hé → mở là cách người ghi chú đọc thứ tự cel của bài hướng dẫn, có ghi chú
  "theo tôi hiểu"; chưa được đối chiếu lần hai.
- **Chớp bao lâu một lần.** Khoảng 17 lần/phút lúc nghỉ, cách nhau 2–10 s; khi đọc chỉ 4–5 lần/phút. Nguồn không cho
  số cho nhân vật đang phấn khích; `xmas.py` chớp dày hơn mức lúc nghỉ.
- **Tới dáng nhấn bao nhanh.** Cùng một bài: 7 khung không hãm (bản cơ bản) hoặc bật trong 1 khung (bản gắt); lấy đà
  4 khung ở bản này và 6 khung ở bản kia. Chọn theo độ mạnh của cảm xúc.
- **Giữ biểu cảm bao lâu.** 12 khung là "vừa đủ", 16–18 là "thoải mái"; cả hai số cùng một chương. Thẻ
  `sk:anim-secondary-action-supports-main` chỉ ghi 12.
- **Đọc dáng nào.** Nguồn nói dáng nhấn được "cảm" nhiều hơn được đọc, dáng lắng mới được đọc; phần phóng đại
  (`sk:anim-exaggeration-with-restraint`) cũng đặt dáng cực đoan nhất ở nhịp nhấn. Hai thẻ khớp nhau; ghi lại vì dễ
  làm ngược (giữ dáng cực đoan).
- **Time Offset.** `doc:gp-manual-modifiers-effects` mô tả Fixed Frame để chọn hình theo số, nhưng không nói rõ tổ hợp
  tuỳ chọn; chưa được thử trong `studio/`, nơi mắt và miệng đang là tham số chứ không phải kho hình.
