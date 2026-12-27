---
id: dance-loop-groove-layers
title: Vòng nhảy theo nhạc dựng theo lớp (nhịp nhún, bước, thân trên, mặt) với gối đúng hướng
area: animation
uses: [sk:dance-beat-grid-frames-from-tempo, sk:dance-hit-arrive-on-beat-then-hold, sk:dance-groove-bounce-on-beat-or-half-time, sk:dance-knee-points-where-toes-point, sk:dance-front-view-forward-knee-bend, sk:dance-step-touch-and-grapevine, sk:dance-taps-kicks-and-small-jumps, sk:dance-isolation-one-part-moves, sk:dance-wave-high-point-travels, sk:dance-hip-sway-loop-with-offset-arms, sk:dance-choreo-eight-count-phrases-repeat-vary, sk:dance-map-sound-events-to-actions, sk:dance-layer-pulse-steps-upper-face, sk:dance-fault-checklist, sk:anim-lag-delayed-follow-helper, sk:anim-mirror-side-half-cycle-offset, sk:anim-loop-crossfade-tail-into-head, sk:anim-retime-scale-keys-check-true-fps, sk:fx-loop-closure, sk:short-seamless-loop-picture-and-sound]
status: draft
---
## Khi nào dùng
Sao nhảy theo một bản nhạc và phim phải lặp vòng. Đã làm một lần ở `studio/dance.py` (bản đồ nhịp chung, dáng khoá mỗi
phách); playbook này thêm thứ tự dựng theo lớp và luật cho chân mà lần đó chưa có.

## Các bước
1. Lưới phách từ nhịp: chọn nhịp để mỗi phách là số khung nguyên; độ dài phim = số ô nhịp nguyên (4/4), bắt đầu ở
   phách một, khung cuối nối khung đầu. (sk:dance-beat-grid-frames-from-tempo, sk:short-seamless-loop-picture-and-sound)
2. Biên đạo theo câu tám phách: 4–6 động tác, một mô-típ; lặp lại thì đổi đúng một thứ (gương, tay, cao thấp, đảo
   chiều); nhỏ ở đoạn chậm, lớn ở điệp khúc; dáng mạnh nhất để dành cho một đỉnh duy nhất.
   (sk:dance-choreo-eight-count-phrases-repeat-vary, sk:dance-map-sound-events-to-actions)
3. Dựng theo lớp, duyệt từng lớp ở tốc độ thật: (a) nhịp nhún, (b) bước và dồn trọng lượng, (c) ngực và đầu, (d) tay,
   (e) mặt. Thân trên cứng trên đôi chân nhún là lỗi có tên. (sk:dance-layer-pulse-steps-upper-face)
4. Nhịp nhún: gối chùng để thân thấp nhất đúng phách, gót không rời đất (không phải nhảy); mỗi phách hoặc chỉ phách 2
   và 4 (trông điềm hơn). Nhịp này chạy suốt bên dưới các bước. (sk:dance-groove-bounce-on-beat-or-half-time)
5. Gối: gối gập hướng theo mũi bàn chân. Bàn chân hướng thẳng thì gối đi về phía người xem, độ lệch ngang bằng 0; gối
   chỉ mở ngang khi bàn chân xoay ra cùng góc. Nhìn từ trước, gối gập vẽ bằng chân ngắn lại, đùi chồng trước ống chân,
   một nét chồng. (sk:dance-knee-points-where-toes-point, sk:dance-front-view-forward-knee-bend)
6. Trúng phách: động tác khởi hành trước phách và tới nơi đúng phách, rồi giữ; cho hình sớm 1–2 khung, không bao giờ
   trễ. (sk:dance-hit-arrive-on-beat-then-hold)
7. Bước cơ bản có số đếm: chạm bước, đan chân, gõ gót, đá, nhảy nhỏ; cô lập từng phần (chỉ đầu, chỉ vai, chỉ hông),
   sóng tay có điểm cao chạy dọc. (sk:dance-step-touch-and-grapevine, sk:dance-taps-kicks-and-small-jumps,
   sk:dance-isolation-one-part-moves, sk:dance-wave-high-point-travels, sk:dance-hip-sway-loop-with-offset-arms)
8. Một bên dựng, bên kia là gương lệch nửa chu kỳ; phần mềm (chuông mũ, tóc, gấu váy) theo vị trí của thân vài khung
   trước; chỗ nào dùng nhiễu thì trộn đuôi vào đầu để khép vòng. (sk:anim-mirror-side-half-cycle-offset,
   sk:anim-lag-delayed-follow-helper, sk:anim-loop-crossfade-tail-into-head, sk:fx-loop-closure)
9. Soát bằng danh sách lỗi của nhảy, rồi xem vòng lặp ở đúng số hình/giây sẽ phát. (sk:dance-fault-checklist,
   sk:anim-retime-scale-keys-check-true-fps)

## Bẫy
- `studio/char.py` (dòng tính `knee`) cộng độ lệch ngang cố định cho mỗi gối và một phần theo `crouch` không nhân với
  bên trái/phải: đây là nguồn của lỗi gối bè khi nhún. Sửa nó làm đổi khung của phim đã duyệt, nên chỉ sửa trong bản
  nhân vật mới và so lại phim cũ. (suy ra từ mã; chưa sửa)
- Phép soát dáng hiện chỉ đo tay. Cần thêm cho chân: gối trên mũi chân, hai bên đối xứng, chân trụ không trượt, hông
  trên chân trụ, gót chạm đất khi nhún, chiều dài chi không đổi. (suy ra)
- Các con số về độ sâu nhún, góc lắc đầu trong ghi chú là ước lượng, không phải từ nguồn.

## Thử lại
Dựng một vòng 8 ô chỉ có lớp (a) và (b), bảng khung mỗi phách một khung, soát gối ở cỡ thật trước khi thêm tay.
