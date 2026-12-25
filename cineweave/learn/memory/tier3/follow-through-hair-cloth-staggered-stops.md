---
id: follow-through-hair-cloth-staggered-stops
title: Follow-through cho tóc và vải, các bộ phận dừng so le
area: animation
uses: [sk:anim-follow-through-drag-settle, sk:anim-overlap-chain-offset, sk:anim-pose-to-pose-keys-breakdowns, sk:anim-holds-and-moving-holds, sk:anim-secondary-action-supports-main, sk:anim-arcs-for-in-betweens, sk:gp-layer-transform-and-parent-cutout, sk:gp-cutout-rig-armature-lattice-hook, co:follow-through, co:drag, co:overlapping-action, co:settle, co:moving-hold]
status: practiced
---
## Khi nào dùng
Thân nhân vật đã diễn xong và đã khoá, nhưng trông như một khối cứng: mọi thứ khởi động và dừng cùng một khung. Dùng
để thêm (a) phần mềm gắn lỏng — tóc, đuôi khăn, vạt áo, quả bông, tai dài, đuôi — bị bỏ lại lúc đi, vung quá lúc
dừng rồi lắng; và (b) các bộ phận của chính cơ thể (đầu, tay) tới đích lệch nhau vài khung.

## Các bước
1. Diễn xong và khoá thân trước; phần mềm làm sau cùng, chồng lên trên. (sk:anim-follow-through-drag-settle,
   sk:anim-pose-to-pose-keys-breakdowns)
2. Với mỗi động tác, gọi tên phần dẫn (hông khi nhảy, bàn tay khi với, mắt khi quay) và cho nó độ trễ bằng 0.
   (sk:anim-overlap-chain-offset)
3. Xếp các phần còn lại theo độ lỏng: phần cứng (sọ, lồng ngực) gần như không trễ; đầu, cánh tay trễ ít; tóc, vải
   trễ nhiều; đầu mút của chuỗi trễ nhất và dao động lâu nhất. (sk:anim-overlap-chain-offset, co:overlapping-action)
4. Dừng so le: cho mỗi phần tới đích muộn hơn phần dẫn một số khung **khác nhau**; cùng một độ trễ cho mọi phần chỉ
   trông như cả khối bị chậm. (sk:anim-overlap-chain-offset)
5. Giữ các dáng extreme sạch: độ lệch thời gian nằm ở breakdown và in-between, không nhét vào dáng chính.
   (sk:anim-follow-through-drag-settle)
6. Lúc khởi động (drag): phần mềm ở lại vài khung, cong ngược hướng đi. Có vung quá lúc dừng thì phải có drag lúc
   đi. (sk:anim-follow-through-drag-settle, co:drag)
7. Trong lúc đi: phần mềm kéo lê sau điểm gắn; với chuỗi khớp, mỗi khớp trễ hơn khớp cha và biên độ **lớn dần** về
   phía đầu mút (không chỉ chép cùng một đường cong rồi dịch thời gian). (sk:anim-overlap-chain-offset)
8. Lúc thân dừng: phần mềm đi tiếp theo hướng cũ một hai khung quá tư thế nghỉ, vung ngược lại quá tư thế nghỉ, rồi
   lần nữa; mỗi nhịp nhỏ khoảng một nửa nhịp trước và ngắn hơn về thời gian; dừng sau hai ba nhịp, đúng ở tư thế
   nghỉ. (sk:anim-follow-through-drag-settle, co:follow-through, co:settle)
9. Chất liệu cứng hơn hoặc ngắn hơn: trễ ít hơn, ít nhịp hơn. Mức vung nói cho người xem biết vật làm bằng gì.
   (sk:anim-follow-through-drag-settle)
10. Cách làm A (mô phỏng): cho phần mềm là một lò xo hay một chuỗi đoạn bám theo điểm gắn trên thân, chạy từng khung
    từ đầu tới cuối cảnh; trễ và vung quá tự sinh ra. (suy ra) — `xmas.simulate`; đây là bản tự động của bước
    "straight-ahead chồng lên thân" trong sk:anim-pose-to-pose-keys-breakdowns.
11. Cách làm B (lệch thời gian): bộ phận của cơ thể lấy tham số của nó ở khung `f − d` thay vì khung `f`, mỗi bộ phận
    một `d`. (suy ra) — `xmas.LAG`; dựa trên bảng trễ của sk:anim-overlap-chain-offset.
12. Cách làm C (cut-out): bộ phận nằm trên layer riêng gắn vào pivot, hoặc bị kéo bởi hook / lattice; đặt key cho
    pivot lệch vài khung. (sk:gp-layer-transform-and-parent-cutout, sk:gp-cutout-rig-armature-lattice-hook)
13. Vật phấp phới liên tục (cờ, khăn trong gió): giữ cố định gốc, vẽ một đường cong chữ S, mỗi khung dịch đỉnh sóng
    về phía đầu mút. (sk:anim-overlap-chain-offset)
14. Để phần mềm lắng nốt **trong** lúc thân giữ dáng: đó cũng là thứ làm hold không chết.
    (sk:anim-holds-and-moving-holds, co:moving-hold)
15. Giữ biên độ của phần mềm dưới hành động chính; nếu mắt bị kéo về phía khăn / tóc thì giảm bớt.
    (sk:anim-secondary-action-supports-main)
16. Chấm vị trí đầu mút ở mọi khung và soát nó nằm trên cung trơn. (sk:anim-arcs-for-in-betweens)

## Tham số khi vẽ bằng mã
- Bảng trễ khởi đầu so với hông, cho một cú dừng tốc độ vừa. Nguồn phát biểu bảng này **theo 12 hình/giây**:
  ngực 1, đầu 1–2, cánh tay 2, bàn tay 2–3, tóc / vải 3–4, mút đuôi 4–5 (hình). Ở 24 fps vẽ mọi khung thì nhân đôi
  (phép đổi là của người ghi chú). Động tác chậm: chia đôi; động tác mạnh: tăng lên.
- Chuỗi khớp: mỗi khớp trễ 1–3 khung sau khớp cha (24 fps). Sóng liên tục: 8–12 khung một chu kỳ.
- Lắng: 2–3 nhịp vung; mỗi nhịp khoảng 1/2 nhịp trước. Ví dụ của nguồn: thân dừng ở khung 10, tóc xa nhất ở 12, quay
  về ở 13, nghỉ ở 14. Bài tập của nguồn: thân dừng ở khung 48, đuôi lắng hẳn trước khung 72 (24 khung).
- Lệch thời gian trong `xmas.py` (khung ở 24 fps): `LAG = {head_tilt: 2.0, pitch: 1.5, yaw: 1.5, arm_n: 2.0}`; tắt hẳn
  trong cú nhảy (khung 40–64), mở dần trong 6 khung ở hai đầu.
- Quả bông mũ (`xmas.simulate`): `v = 0.62·v + 0.30·(đích − vị trí)`, mỗi khung một bước; lệch tối đa 0.22 đơn vị.
  Tính từ hai hệ số này (không phải từ nguồn): chu kỳ khoảng 11 khung, lần vung quá đầu tiên sau 5 khung, mỗi nhịp
  còn khoảng 0.27 lần nhịp trước → thấy được chừng 2 nhịp. Muốn đúng "mỗi nhịp một nửa" thì hệ số giữ vận tốc khoảng
  0.78 thay cho 0.62 (tính ra 0.51; chưa render thử).
- Đuôi khăn: chuỗi 4 điểm, 3 đoạn dài 0.30; 2 bước con mỗi khung; giữ vận tốc 0.90 mỗi bước con; trọng lực −0.016
  đơn vị mỗi bước con; 8 vòng ép độ dài; gió ngang `0.004·sin(0.21·f) − 0.002`; chặn không cho xuyên qua thân
  (x ≤ x nút + 0.25).
- Từ luyện tập (`memory/practice.jsonl`, kết quả "mixed"): gió 0.012 (gần bằng trọng lực 0.016) làm khăn bay ngang
  lúc đứng yên; hạ còn 0.004 (1/4 trọng lực) thì ổn. Việc khăn có lắng trong 2–3 nhịp hay không **chưa được kiểm bằng
  mắt** trên video.
- Mô phỏng chạy trong toạ độ nhân vật với gốc đặt ở (0, 0): chuyển động của gốc (cú nhảy) **không** truyền vào khăn,
  chỉ có nghiêng, nhún và ép-giãn của thân truyền vào. Muốn khăn bị bỏ lại khi nhảy thì truyền `roots` thật vào.
- Cut-out: `gk.pivot(name, at=(x, y), layers=[...])` rồi `gk.key(pivot, f, rot=..., interp=...)`; quay ngược chiều kim
  đồng hồ là góc dương; chuỗi pivot qua tham số `parent`.

## Kiểm tra trước khi coi là xong
- [ ] Liệt kê khung dừng của từng phần (hông, ngực, đầu, tay, tóc / khăn): không có hai phần nào dừng cùng một khung,
      và phần dẫn dừng trước tiên.
- [ ] Lúc bắt đầu chuyển động, phần mềm cong ngược hướng đi trong vài khung đầu.
- [ ] Lúc dừng, phần mềm vượt quá tư thế nghỉ rồi quay lại: đếm được 2–3 nhịp, nhịp sau nhỏ hơn nhịp trước rõ rệt.
- [ ] Phần mềm dừng hẳn, đúng tư thế nghỉ; không rung mãi và không khựng lại đột ngột.
- [ ] Đầu mút vung rộng hơn gốc; cả dải không đi như một tấm ván.
- [ ] Phần cứng (sọ, thân trên) không bị lỏng theo.
- [ ] Các dáng chính của thân vẫn đọc được y như trước khi thêm trễ.
- [ ] Phần mềm không xuyên qua thân.
- [ ] Xem cả cảnh: mắt vẫn theo hành động chính, không bị khăn / tóc kéo đi.

## Chỗ các nguồn nói khác nhau
- **Một nhịp hay hai ba nhịp.** Cùng trong `doc:animation-principles-timing`: quy tắc lắng nói 2–3 lần vung quá, năm
  sáu lần là như thạch; nhưng ví dụ tóc (dừng 10, xa nhất 12, về 13, nghỉ 14) chỉ có **một** lần vung quá trong 4
  khung. Hiểu hợp lý: ví dụ là tóc ngắn / cú dừng nhẹ; nguồn không nói rõ.
- **Đơn vị của bảng trễ.** Bảng trễ theo bộ phận được phát biểu cho 12 hình/giây; quy tắc "mỗi khớp trễ 1–3 khung"
  thì cho 24 fps. Dùng lẫn mà không đổi đơn vị sẽ sai gấp đôi. Nguồn gọi bảng là thứ bậc khởi đầu, không phải công thức.
- **Nhịp sau ngắn hơn về thời gian.** Nguồn yêu cầu mỗi nhịp vung vừa nhỏ hơn vừa **nhanh** hơn nhịp trước. Lò xo
  tuyến tính (cách A) cho biên độ nhỏ dần nhưng chu kỳ không đổi. Chưa có lần luyện tập nào đánh giá mắt có thấy khác
  không; nếu cần đúng nguồn thì phải tăng độ cứng theo thời gian hoặc đặt tay các khung.
- **Mức tắt dần.** Nguồn: khoảng một nửa mỗi nhịp. Mã hiện tại (quả bông): khoảng 0.27 — tắt nhanh hơn nguồn.
- **Lắng trong hold hay hold sạch.** Một mặt, phần mềm được lắng nốt trong lúc giữ dáng; mặt khác, hold phải kết thúc
  dứt khoát, không hãm sang hành động sau (`sk:anim-holds-and-moving-holds`). Hai ý không loại nhau nếu phần mềm đã
  yên trước khi hành động kế tiếp bắt đầu.
- **Điểm xoay của layer.** `doc:gp-manual-materials-layers` không mô tả tâm quay của biến đổi layer;
  `studio/API-NOTES.md` §7 đo: layer quay quanh gốc object, còn gắn layer vào một Empty thì quay quanh Empty đó.
