---
id: stage-vertical-9x16-shot
title: Dàn cảnh một cảnh quay khung dọc 9:16
area: scene
uses: [sk:anim-staging-one-clear-idea, sk:char-silhouette-test, sk:colour-value-contrast-focal-point, sk:colour-warm-cool-contrast, sk:colour-limited-palette-scheme, sk:anim-secondary-action-supports-main, sk:anim-timing-ones-twos-threes, sk:gp-2d-scene-setup, sk:gp-layer-stack-order-2d-layers, sk:gp-object-transform-keyframes, sk:gp-glow-and-blur-effects, sk:scene-headroom-retilt-on-zoom, sk:scene-balance-negative-space-margins, sk:scene-stage-action-open-silhouette, sk:scene-guide-eye-lines-detail-framing, sk:scene-background-subordinate-to-character, sk:scene-three-plane-layering-overlap, sk:scene-vertical-ui-safe-box, co:silhouette-readability, co:headroom, co:lead-room, co:ui-safe-zone]
status: draft
---
## Khi nào dùng
Trước khi vẽ nền và diễn hoạt một cảnh khung dọc (1080 × 1920): quyết định nhân vật đứng đâu trong khung, to cỡ
nào, mắt ở độ cao nào, chừa trống phía nào, nền xếp mấy lớp, và thứ gì được phép chuyển động. Bằng chứng trong
memory cho khung dọc còn mỏng — đọc mục cuối trước khi tin các con số.

## Các bước
1. Viết ra một ý duy nhất của cảnh và gạch bỏ mọi thứ không phục vụ nó. (sk:anim-staging-one-clear-idea)
2. Ưu tiên một nhân vật đứng hoặc một khuôn mặt cho mỗi cảnh: khung cao hợp với thứ đó.
   (sk:anim-staging-one-clear-idea)
3. Đặt mắt của nhân vật chính ở khoảng một phần ba từ mép trên; cảnh càng cận thì khoảng trống trên đầu càng ít.
   (sk:anim-staging-one-clear-idea, sk:scene-headroom-retilt-on-zoom, co:headroom)
4. Dời nhân vật khỏi trục dọc giữa khung và để phần trống lớn hơn ở phía nó nhìn hoặc sắp di chuyển tới; không để
   nó quay mặt ra mép khung gần. (sk:anim-staging-one-clear-idea, sk:scene-balance-negative-space-margins,
   co:lead-room)
5. Không để đường chân trời hay mặt đất cắt khung đúng làm đôi. (sk:anim-staging-one-clear-idea)
6. Cho các phần tử kích thước và khoảng cách không đều nhau; nếu có nhiều chủ thể thì lấy số lẻ.
   (sk:anim-staging-one-clear-idea)
7. Tính trước vị trí xa nhất mà hành động chạm tới (đỉnh cú nhảy, tầm với của tay) và bảo đảm nó vẫn nằm trong
   khung, không dính mép. (suy ra) Hộp an toàn của video dọc: sk:scene-vertical-ui-safe-box, co:ui-safe-zone.
8. Dáng phải đọc được qua bóng đen ở đúng cỡ sẽ lên hình: tay và đạo cụ tách khỏi khối thân; mặt và cử chỉ cần đọc
   thì ưu tiên góc nghiêng hoặc 3/4. (sk:char-silhouette-test, co:silhouette-readability,
   sk:scene-stage-action-open-silhouette)
9. Dồn tương phản giá trị, độ bão hoà và chi tiết mạnh nhất vào tiêu điểm; hạ cả ba ở nơi khác, nhất là về phía mép
   khung. Kiểm bằng ảnh xám. Cảnh tối: nguồn sáng hoặc thứ nó chiếu là tiêu điểm.
   (sk:colour-value-contrast-focal-point, sk:scene-guide-eye-lines-detail-framing,
   sk:scene-background-subordinate-to-character)
10. Dùng nhiệt độ màu để tách lớp: thứ cần tiến lên thì ấm, thứ cần lùi ra thì lạnh; màu nền phối cùng bảng màu
    nhân vật. (sk:colour-warm-cool-contrast, sk:colour-limited-palette-scheme)
11. Xếp cảnh thành các lớp chiều sâu, mỗi lớp một object ở độ sâu riêng (trời, vật xa, mặt đất, đạo cụ, nhân vật,
    tiền cảnh). (sk:gp-layer-stack-order-2d-layers, sk:gp-object-transform-keyframes,
    sk:scene-three-plane-layering-overlap)
12. Làm mờ lớp ngoài vùng nét (tiền cảnh rất gần, hoặc hậu cảnh) để đẩy mắt về nhân vật; quầng sáng chỉ cho nguồn
    sáng. (sk:gp-glow-and-blur-effects)
13. Mỗi lúc chỉ một thứ chuyển động mạnh; nền và nhân vật phụ yên trong lúc hành động chính diễn ra.
    (sk:anim-staging-one-clear-idea, sk:anim-secondary-action-supports-main)
14. Dùng ánh sáng, bóng và vị trí camera để chỉ vào ý chính. (sk:anim-staging-one-clear-idea)
15. Nếu camera di chuyển: nhân vật on twos trên camera on ones sẽ giật; hoặc vẽ nhân vật on ones trong đoạn đó,
    hoặc cho camera đi cùng nhịp với nhân vật. (sk:anim-timing-ones-twos-threes)
16. Chốt độ phân giải, fps và dải khung trước khi vẽ. (sk:gp-2d-scene-setup)

## Tham số khi vẽ bằng mã
- Khung mặc định của `gpkit`: 9 × 16 đơn vị, x ∈ [-4.5, 4.5], y ∈ [-8, 8]. Đường một phần ba: y = +2.67 và −2.67;
  x = ±1.5. "Mắt ở 1/3 từ trên" = y ≈ +2.67 với camera mặc định.
- Khi đổi camera: bề ngang nhìn thấy W = `ortho_scale · 1080/1920`, bề cao H = `ortho_scale`; vị trí theo tỉ lệ của
  một điểm (x, y): từ trái = (x − cx + W/2) / W, từ trên = (cy + H/2 − y) / H.
- Số đo cảnh trong `xmas.py` ở khung 1 (W = 5.9, H = 10.49, tâm camera (0.40, −1.80)):
  - nhân vật ở 24% từ mép trái, nhìn sang phải; cây (đích của hành động) ở 69% → khoảng trống nằm phía nó nhìn;
  - mắt nhân vật lúc đứng ở **51%** từ mép trên; đỉnh cây + ngôi sao (đích) ở 32%; mặt trăng ở 13% từ trên, 21% từ trái;
  - mép tuyết (đường đất) ở 75% từ trên — không cắt đôi khung (bản 1 để 79,5%);
  - nhân vật cao 42% chiều cao khung (4.4 / 10.49).
- Camera trong `xmas.py` (bản 2, hàm `camera_at`): đứng yên ở khung 1–67 với W 5.9, tâm x 0.33; đẩy vào có hãm hai
  đầu ở khung 68–128 tới W 5.6, tâm x 0.45, tâm y tính sao cho mặt tuyết luôn ở 75% chiều cao khung; rung 7 khung tắt
  dần từ khung chạm đất 62. Camera key mọi khung trong khi nhân vật phần lớn on twos (xem mục cuối). Bản 1 đẩy suốt
  143 khung từ W 5.9 tới 5.5; bỏ vì máy và nhân vật cùng chuyển động.
- `studio/checks.py safebox <thư mục khung>` đo hộp bao của đầu trên khung đã render so với vùng an toàn; bản 2: dải
  dọc đạt ở cả 144 khung, lề trái bị lấn ở 34 khung (xa nhất u 0,045 ở dáng nhún).
- Từ luyện tập (`memory/practice.jsonl`, kết quả "mixed"): bề ngang khung 6.7 đơn vị (nhân vật cao 37% khung) thì
  nhân vật nhỏ, trời trống; siết còn 5.9 rồi 5.5 (42% → 45%) và hạ trăng xuống gần đỉnh cú nhảy. Các số này là tự
  thử; bước kiểm bóng đen bằng render một màu chưa làm.
- Lớp chiều sâu trong `xmas.py` (Y lớn = xa): trời 30, trăng 29, đồi 20, cửa sổ 19, tuyết xa 15, đất 10, vũng sáng 9,
  bóng 8, cây 5, đèn 4, tuyết giữa 3, nhân vật 0, tuyết gần −5.
- Thị sai bằng cỡ và tốc độ (ba lớp tuyết, số của mã): bán kính bông 0.022 / 0.040 / 0.085 đơn vị, tốc độ rơi
  0.9 / 1.5 / 2.4 đơn vị/giây, số bông 70 / 45 / 14; chỉ lớp gần nhất có `gk.blur(ob, 0.05)`.
- Mốc của nguồn về khoảng trống trên đầu: mắt ở 28% từ trên được coi là hơi thiếu khoảng trống; truyền hình chừa
  thêm vì màn hình nhà mất khoảng 5% khung.
- Mờ: `gk.blur(obj, size)` với `size` theo đơn vị thế giới (mép mềm rộng cỡ đó); mỗi object có hiệu ứng tốn thêm
  khoảng 1.3–1.5 s/khung ở 4 mẫu hiệu ứng.

## Kiểm tra trước khi coi là xong
- [ ] Nói được ý của cảnh trong một câu, và chỉ ra nó nằm ở đâu trong khung.
- [ ] Đo trên khung render: mắt nhân vật chính cách mép trên bao nhiêu phần trăm; nếu không ở quanh 1/3 thì ghi lý do.
- [ ] Nhân vật không nằm trên trục dọc giữa khung; phần trống lớn hơn nằm ở phía nó nhìn / đi tới.
- [ ] Đường chân trời / mặt đất không ở 50% chiều cao.
- [ ] Ở khung hành động vươn xa nhất, không bộ phận nào bị mép khung cắt ngoài ý muốn.
- [ ] Thu ảnh còn 1/4 và chuyển xám: mắt vẫn đi tới tiêu điểm trước tiên; không vật nền nào sáng / rực hơn nó.
- [ ] Bóng đen của nhân vật tách khỏi nền phía sau (không trùng giá trị với mảng nền ngay sau nó).
- [ ] Trong lúc hành động chính, không thứ gì khác chuyển động mạnh.
- [ ] Nếu camera di chuyển: xem từng khung đoạn nhân vật on twos, không thấy nhân vật giật so với nền.
- [ ] Các lớp nền chồng đúng thứ tự xa–gần trong suốt cảnh.

## Chỗ các nguồn nói khác nhau
- **Gần như không có quy tắc riêng cho khung dọc.** Bài về video dọc trong `doc:character-sketch-colour` chỉ nói khung
  9:16 hợp với một người / một khuôn mặt và nêu tiền lệ (bích hoạ cao, kính màu). Thẻ `sk:anim-staging-one-clear-idea`
  tự ghi: không có quy tắc cho nhóm người, chuyển động ngang hay phong cảnh rộng trong khung dọc. Các bước 3–6 là
  quy tắc bố cục chung (viết cho khung ngang) đem áp sang.
- **Mắt ở 1/3 so với cảnh toàn thân.** Quy tắc đặt mắt ở 1/3 từ trên; `xmas.py` đặt mắt ở 51% và đặt **đích của hành
  động** (ngôi sao) ở 32%. Các ví dụ về khoảng trống trên đầu trong nguồn là cảnh trung và cận; nguồn không nói gì về
  cảnh toàn thân có vật cao bên cạnh. Chưa có lần luyện tập nào chấm cách nào đúng.
- **Vùng an toàn.** Nguồn chỉ có con số 5% cho màn hình tivi. Không có nguồn nào trong memory về phần khung bị giao
  diện ứng dụng điện thoại che (trên / dưới): chưa có số, đừng tự đặt.
- **Camera đẩy vào trên nhân vật on twos.** `doc:animation-principles-timing` cảnh báo nhân vật on twos trên camera
  on ones sẽ giật. `xmas.py` làm đúng việc đó nhưng với tốc độ chỉ khoảng 0.5 px/khung; nguồn không cho ngưỡng tốc độ
  nào thì còn chấp nhận được.
- **Staging được định nghĩa hai lần.** Hai bộ ghi chú (`doc:animation-principles-timing` và
  `doc:character-sketch-colour`) phát biểu nguyên tắc staging gần như giống hệt; không mâu thuẫn, chỉ bộ thứ hai mới
  thêm các quy tắc bố cục (đường 1/3, khoảng trống phía nhìn, số lẻ).
- **Đơn vị của Blur.** Sổ tay ghi cỡ Blur bằng pixel; `studio/API-NOTES.md` §8 đo ra 1/1000 đơn vị thế giới
  (`gk.blur` đã quy đổi).
