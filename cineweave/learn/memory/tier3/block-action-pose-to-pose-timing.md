---
id: block-action-pose-to-pose-timing
title: Dựng một hành động ngắn theo lối pose-to-pose, định nhịp on ones và on twos
area: animation
uses: [sk:anim-staging-one-clear-idea, sk:anim-pose-to-pose-keys-breakdowns, sk:anim-timing-ones-twos-threes, sk:char-line-of-action-first, sk:char-silhouette-test, sk:anim-anticipation-before-action, sk:anim-exaggeration-with-restraint, sk:anim-arcs-for-in-betweens, sk:anim-slow-in-slow-out-spacing, sk:anim-holds-and-moving-holds, sk:anim-secondary-action-supports-main, sk:gp-frame-by-frame-keys, sk:gp-keyframe-operators-and-multiframe, sk:gp-interpolate-breakdowns, sk:gp-onion-skin-setup, sk:gp-onion-skinning, sk:anim-timing-first-then-spacing, sk:anim-timing-chart-read-write, sk:anim-chart-to-position-fractions, sk:anim-fall-spacing-odd-rule, sk:gp-frames-api-retime-reuse-tag, sk:anim-track-point-check-spacing, co:timing-vs-spacing, co:on-twos, co:extreme, co:breakdown, co:slow-in-slow-out]
status: draft
---
## Khi nào dùng
Lên kế hoạch và dựng một hành động 2–8 giây của một nhân vật (với lấy, quay người, nhún nhảy, reo mừng) khi mỗi hình
được sinh ra từ một bộ tham số dáng: chốt dáng và nhịp trước, làm mượt sau. Đây là khung chung; cú nhảy, phần mềm
(tóc, khăn) và chớp mắt / phản ứng có playbook riêng dựa trên khung này.

## Các bước
1. Viết ra một ý duy nhất của cảnh (một hành động, một biểu cảm hay một không khí); bỏ thứ không phục vụ nó.
   (sk:anim-staging-one-clear-idea)
2. Định thời lượng trước: diễn thử, đếm, đổi giây ra khung. Tách hai câu hỏi: bao nhiêu khung (timing) và mỗi khung
   đi bao xa (spacing). (sk:anim-pose-to-pose-keys-breakdowns, co:timing-vs-spacing,
   sk:anim-timing-first-then-spacing)
3. Chọn nhịp phơi hình: mặc định on twos; chuyển on ones cho đoạn rất nhanh, va chạm, và bất cứ gì gắn với camera hay
   nền đang di chuyển; on threes cho diễn xuất chậm. Được trộn nhịp trong một cảnh. Ghi bảng phơi: hình nào, khung bắt
   đầu, giữ mấy khung. (sk:anim-timing-ones-twos-threes, co:on-twos)
4. Đặt vài dáng vàng kể hết câu chuyện của cảnh. Mỗi dáng bắt đầu từ đường hành động và phải qua phép thử bóng đen.
   (sk:anim-pose-to-pose-keys-breakdowns, sk:char-line-of-action-first, sk:char-silhouette-test)
5. Thêm dáng chính ở đầu và cuối mỗi chuyển động, gồm cả lấy đà (ngược hướng hành động) và phản ứng; extreme là nơi
   một bộ phận đổi hướng. (sk:anim-pose-to-pose-keys-breakdowns, sk:anim-anticipation-before-action, co:extreme)
6. Đẩy các dáng extreme đi xa hơn dọc đường hành động của chúng; dáng cực đoan nhất đặt ở nhịp nhấn rồi lắng về một
   dáng nhẹ hơn để giữ. Chỉ phóng đại một hai thứ. (sk:anim-exaggeration-with-restraint)
7. Xem lại ở dạng bậc thang (mỗi dáng giữ nguyên tới dáng sau): chỉ chấm dáng và nhịp, chưa có chuyển động nào để
   che lỗi. Sửa số khung ở bước này vì còn rẻ. (sk:anim-pose-to-pose-keys-breakdowns)
8. Thêm breakdown: quyết định đường đi giữa hai dáng, bộ phận nào dẫn, bộ phận nào trễ. Breakdown không phải trung
   điểm cơ học. (sk:anim-pose-to-pose-keys-breakdowns, co:breakdown)
9. Đầu mút (tay, chân, đầu) đi theo cung: nội suy **góc khớp**, không nội suy thẳng vị trí điểm; vật bay tự do đi
   parabol. (sk:anim-arcs-for-in-betweens)
10. Thêm hold ở dáng quan trọng và giữ cho nó sống bằng moving hold (hai hình gần giống xen kẽ, hoặc trôi rất nhẹ).
    (sk:anim-holds-and-moving-holds)
11. In-between sau cùng, theo spacing: dồn hình gần hai dáng, thưa ở giữa; chuyển động chỉ tăng tốc (rơi) thì khoảng
    cách lớn dần tới cuối; **không hãm** ở phía tới của va chạm và ở nhịp nhấn. (sk:anim-slow-in-slow-out-spacing,
    co:slow-in-slow-out, sk:anim-timing-chart-read-write, sk:anim-chart-to-position-fractions,
    sk:anim-fall-spacing-odd-rule)
12. Không để khoảng trống dài cho nội suy tự động: cứ khoảng 4 khung phải có một dáng do mình quyết định.
    (sk:anim-pose-to-pose-keys-breakdowns)
13. Đưa lên timeline: mỗi hình một keyframe của layer, chỉ thêm keyframe ở khung hình đổi; on twos = keyframe cách
    khung. Layer cần biến mất thì chèn keyframe rỗng. (sk:gp-frame-by-frame-keys,
    sk:gp-keyframe-operators-and-multiframe, sk:gp-frames-api-retime-reuse-tag)
14. Hành động phụ (vung tay, đổi biểu cảm) chỉ thêm sau khi hành động chính đã đọc được, biên độ nhỏ hơn hẳn; đổi
    biểu cảm đặt trước hoặc sau động tác lớn, không đặt giữa. (sk:anim-secondary-action-supports-main)
15. Phần mềm (tóc, vải) làm cuối cùng, kiểu straight-ahead, chồng lên thân đã khoá.
    (sk:anim-pose-to-pose-keys-breakdowns)
16. Soát spacing bằng số và bằng hình: in khoảng cách giữa các khung liên tiếp của từng đầu mút; render một ảnh chồng
    các hình kề nhau (bóng ma) để xem cung và độ dồn. (sk:anim-slow-in-slow-out-spacing, sk:gp-onion-skin-setup,
    sk:gp-onion-skinning, sk:anim-track-point-check-spacing)
17. Nếu định dùng công cụ Interpolate của Blender thay cho tự nội suy: hai hình chính phải cùng số nét, cùng thứ tự,
    cùng chiều nét. (sk:gp-interpolate-breakdowns)
18. Trạng thái của đạo cụ (đang cầm / đã đặt xuống) là thứ **kéo theo thời gian**: đổi một lần ở đúng khung rồi giữ,
    không để làm giá trị mặc định của từng dáng. (suy ra) — bài học từ một lần luyện tập thất bại trong
    `memory/practice.jsonl`: ngôi sao đã gắn lên cây hiện lại trong tay ở các dáng sau.

## Tham số khi vẽ bằng mã
- 24 fps. Ones = 24 hình/giây, twos = 12, threes = 8; dưới khoảng 4 hình/giây thì không còn đọc ra chuyển động.
- Hold: tối thiểu 6 khung (4–5 khung trông như lỗi); biểu cảm 12 khung, thoải mái 16–18, từ 24 là dài (trừ khi gây
  cười). Trên twos, 2 khung chỉ là một lần phơi hình, không phải hold.
- Khoảng trống tối đa giữa hai dáng có chủ ý: khoảng 4 khung.
- Bảng spacing mẫu (% quãng đường qua 5 vị trí): đều 0, 25, 50, 75, 100; tăng tốc 0, 5, 20, 50, 100; giảm tốc
  0, 50, 80, 95, 100.
- Lấy đà: 4–6 khung cho một phản ứng; 8 khung cho nhún trước khi nhảy (ví dụ của nguồn).
- Cấu trúc trong `xmas.py`: `KEYS = [(khung, dáng, cách đi TỚI dáng này), ...]`; `pose_at(f)` nội suy từng tham số;
  góc tay quay theo đường ngắn nhất (từ luyện tập: nội suy thẳng giá trị góc làm tay quay vòng ngược qua thân); công tắc (`front`, `star`, `happy`) đổi ở giữa chặng.
- Các kiểu đi tới dáng (`xmas.ease`, u ∈ [0, 1]): `lin` = u; `in` = u² (chậm đầu, nhanh dần — dùng khi rơi);
  `out` = 1 − (1 − u)² (nhanh đầu, chậm dần — lên tới đỉnh); `io` = u²(3 − 2u) (chậm hai đầu); `over` vọt quá
  khoảng 2% ở u ≈ 0.73 rồi về (dùng cho nhịp nhấn). Gọi tên theo **hành vi**, vì "ease-in" mỗi nơi hiểu một kiểu.
- Nhịp phơi trong `xmas.py` (144 khung = 6 s): vẽ ở khung lẻ (on twos), riêng khung 44–66 và 98–112 vẽ mọi khung
  (on ones) → 92 hình cho 144 khung.
- Moving hold bằng tham số: khung 1 → 14 → 30 đổi rất ít — `sy` 1.0 → 1.015 → 1.0, `head_tilt` 0 → 2° → 0, rồi
  `pitch` 0.55 → 0.8 (thở nhẹ, ngước dần).
- Xem bậc thang: chỉ vẽ hình ở các khung có trong `KEYS` (mỗi hình tự giữ tới keyframe sau). Với thứ chạy bằng
  f-curve (pivot, layer, camera): `gk.key(..., interp="CONSTANT")`.
- Giữ một hình qua nhiều khung không tốn hình mới: `gk.hold(layer, src, dst)`. F-curve muốn đi on twos:
  `gk.on_twos(idblock, step=2)`.
- `gk.render_animation(step=2)` chỉ đúng khi toàn cảnh on twos; cảnh trộn nhịp phải render mọi khung.
- Bước chân tham khảo của nguồn (khung mỗi bước): chạy 8 (nhanh 6), đi bộ 16, đi chậm 24 — chưa có playbook đi bộ.

## Kiểm tra trước khi coi là xong
- [ ] Chỉ xem các dáng chính ở dạng bậc thang, người ngoài vẫn kể lại được chuyện gì xảy ra.
- [ ] Mỗi dáng chính qua phép thử bóng đen; không dáng nào đối xứng gương.
- [ ] Trước mỗi hành động chính có một dáng lấy đà ngược hướng (trừ khi cố ý gây bất ngờ).
- [ ] In bước đi của đầu mút qua từng khung: nhỏ gần hai dáng, lớn ở giữa; bước ngay trước va chạm không nhỏ lại.
- [ ] Chồng các hình kề nhau: bàn tay, bàn chân, đầu nằm trên cung trơn; không hình nào lệch cung; tay chân không
      ngắn lại giữa chặng.
- [ ] Không hold nào 3–5 khung; mỗi biểu cảm cần đọc được giữ từ 12 khung.
- [ ] Không có khoảng nào quá 4 khung mà giữa đó không có dáng do mình đặt.
- [ ] Đoạn nhanh và va chạm là on ones; nếu camera hay nền di chuyển thì nhân vật không on twos trên nền on ones.
- [ ] Hold không đứng chết: vẫn có thay đổi nhỏ giữa các hình.
- [ ] Mắt người xem không bị hành động phụ kéo đi; đổi biểu cảm không rơi vào giữa động tác lớn.
- [ ] Đạo cụ đã rời tay không hiện lại ở bất kỳ dáng nào về sau.

## Chỗ các nguồn nói khác nhau
- **"Ease-in" nghĩa là gì.** `doc:animation-principles-timing` lưu ý: phần mềm gọi ease-in là bắt đầu chậm, còn nguyên
  tắc cổ điển nói "chậm vào và chậm ra khỏi dáng". Playbook này vì thế luôn mô tả hành vi.
- **"On twos" trong sổ tay Blender.** `doc:gp-manual-materials-layers` không dùng từ này; nó chỉ nói một keyframe phủ
  một khung hoặc một dải khung. Công thức "keyframe cách khung" là suy luận của thẻ `sk:gp-frame-by-frame-keys`;
  `studio/API-NOTES.md` §7 đã kiểm hành vi giữ hình.
- **Bao nhiêu dáng vàng.** Cùng `doc:animation-principles-timing`: bài lab đại học coi cú nhảy chỉ cần ba dáng vàng
  (đáp, nhún, đỉnh); bài tập viết thì liệt kê bảy dáng. Ba là tối thiểu để kể chuyện, bảy là đủ để diễn.
- **Lên kế hoạch bằng gì.** Một trang khuyên bấm đồng hồ, vẽ thumbnail, viết bảng nhịp và chụp thử; trang lab khuyên
  dựng thẳng trong phần mềm với nội suy bậc thang. Hai lối cùng mục đích; với mã, lối thứ hai là tự nhiên.
- **Mật độ dáng.** Lab: một dáng ít nhất mỗi 4 khung (nói cho hoạt hình máy tính, để tránh trôi lềnh bềnh). Nguồn
  không nói quy tắc này có áp dụng cho đoạn hold hay không; ở đây hiểu là chỉ cho đoạn đang chuyển động.
- **Công cụ Interpolate.** `doc:gp-manual-modifiers-effects` nói nó hợp với hình đơn giản và cần nét khớp nhau; thẻ kỹ
  năng ghi thêm rằng mã có thể tự tính phép pha. `studio/` đi lối tự tính trên tham số dáng, chưa thử công cụ này.
- **Kiểu nội suy f-curve.** API-NOTES §7 mới kiểm `CONSTANT`, `LINEAR`, `BEZIER`; `BACK`, `SINE` chạy được nhưng chưa
  đo hình dạng đường cong; các kiểu còn lại chưa kiểm.
- **Onion skin trong bản render.** Sổ tay coi đó là lớp phủ của viewport và không nói có render ra được không; vì vậy
  bước 16 dựng ảnh chồng bằng cách vẽ nhiều hình vào một khung, không trông vào tính năng onion skin.
