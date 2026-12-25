---
id: line-quality-weight-taper-boil
title: Chất lượng nét - độ dày, vuốt đầu nét và rung nét (line boil)
area: sketch
uses: [sk:line-weight-hierarchy-cleanup, sk:gp-brush-radius-strength, sk:rotoscope-simplify-silhouette, sk:gp-data-model-points-strokes-layers, sk:gp-stroke-shape-controls, sk:gp-subdivide-smooth-coded-strokes, sk:gp-closed-stroke-flat-fill, sk:colour-coloured-line-art, sk:gp-noise-line-boil, sk:gp-modifier-stack-and-influence-filters, sk:gp-pass-index-targeting, sk:gp-thickness-opacity-modifiers, sk:gp-outline-envelope-multistroke-generators, sk:anim-holds-and-moving-holds, sk:gp-uniform-and-scaled-thickness, co:line-weight, co:line-boil, co:gp-point]
status: draft
---
## Khi nào dùng
Nét vẽ bằng mã trông máy móc: bề rộng đều tăm tắp, đầu nét cụt, hình giữ lâu thì đứng chết. Dùng để định một sơ đồ
độ dày lặp lại được ở mọi hình (viền ngoài / nét trong / mặt dưới / chỗ tiếp xúc), vuốt đầu nét, và thêm rung nét
nhẹ giữa các hình. Áp cho hàm vẽ nét dùng chung của nhân vật và đạo cụ. Màu nét xem
`flat-colour-cel-shadow-coloured-line`.

## Các bước
1. Chọn kiểu độ dày ngay từ đầu, theo vẻ cuối cùng muốn có: (a) gần đều, viền ngoài chỉ hơi dày hơn; (b) dày về
   phía đáy mỗi khối; (c) như (b) và nét mảnh dần rồi mất ở chỗ hai khối chạm nhau.
   (sk:line-weight-hierarchy-cleanup, co:line-weight)
2. Nét mực sạch thì đục hoàn toàn (opacity 1); chỉ nét phác, nét đánh bóng, nét nền mới hạ độ đục.
   (sk:gp-brush-radius-strength)
3. Ít nét, nét dài và dứt khoát; bỏ các gợn nhỏ ngẫu nhiên; dồn phần lớn nét cho viền ngoài, bên trong chỉ vài nét
   nhấn; trộn hình lớn – vừa – nhỏ. Chi tiết vụn đổi ngẫu nhiên giữa các hình sẽ thành nhiễu.
   (sk:rotoscope-simplify-silhouette)
4. Cho nét đủ điểm để cong mượt: chọn kiểu đường cong đi qua các điểm mốc, hoặc chia nhỏ rồi mới làm mượt (làm mượt
   một đa giác 6 điểm gần như không đổi gì). (sk:gp-stroke-shape-controls, sk:gp-subdivide-smooth-coded-strokes)
5. Ghi độ dày theo **từng điểm** của nét: đó là nơi biến thiên độ dày sống. (sk:gp-data-model-points-strokes-layers,
   co:gp-point)
6. Viền ngoài dày hơn nét bên trong. (sk:line-weight-hierarchy-cleanup)
7. Dày lên ở mặt dưới của mỗi khối (nét kiêm luôn vai bóng), mảnh ở phía hứng sáng.
   (sk:line-weight-hierarchy-cleanup)
8. Ở chỗ hai khối chạm hoặc tì lên nhau, cho nét mảnh dần rồi mất, để vật không trông như lơ lửng.
   (sk:line-weight-hierarchy-cleanup)
9. Độ dày đổi **mượt** dọc theo nét (phồng rồi vuốt), không giật cục. (sk:line-weight-hierarchy-cleanup)
10. Nét hở: vuốt nhọn hai đầu bằng một biên dạng áp lực; nét kín: dùng áp lực tuần hoàn quanh vòng, không dùng biên
    dạng vuốt (hai đầu mảnh sẽ gặp nhau ở mối nối). (suy ra) — `gk.taper`, `studio/API-NOTES.md` §10.
11. Đầu nét tròn là mặc định; đổi sang phẳng ở nơi nét phải cắt vuông. (sk:gp-stroke-shape-controls,
    sk:gp-closed-stroke-flat-fill)
12. Giữ sơ đồ đủ đơn giản để lặp y hệt ở mọi hình: viết nó thành một hàm tính áp lực từ hình và hướng sáng.
    (sk:line-weight-hierarchy-cleanup)
13. Nét mang màu của vùng nó bao; nét đậm nhất dành cho tiêu điểm (mắt). (sk:colour-coloured-line-art)
14. Rung nét, cách A (vẽ lại): ở mỗi hình vẽ mới, dời các điểm theo một nhiễu biên độ nhỏ, tần số thấp, khác nhau
    giữa các hình — tương đương việc vẽ tay đồ lại cùng một hình vài lần. (suy ra) — `char.boil`; ý gốc ở
    sk:gp-noise-line-boil.
15. Rung nét, cách B (modifier Noise): Position nhỏ, thêm chút Thickness, Noise Scale rất thấp, bật Randomize kiểu
    Steps với Step = số khung mỗi hình (2 cho on twos), và lọc chỉ layer / vật liệu nét.
    (sk:gp-noise-line-boil, sk:gp-modifier-stack-and-influence-filters, sk:gp-pass-index-targeting, co:line-boil)
16. Dù cách nào, tô và nét phải rung **cùng nhau**: rung riêng nét sẽ hở khe giữa nét và màu.
    (sk:gp-noise-line-boil)
17. Hình giữ lâu: tối thiểu là hai bản vẽ gần giống nhau phơi xen kẽ. (sk:anim-holds-and-moving-holds)
18. Muốn đổi độ dày cả một lượt nét mà giữ nguyên chỗ phồng / vuốt: nhân bằng hệ số (modifier Thickness, không bật
    Uniform), hoặc đổi tham số bề rộng gốc của hàm vẽ. (sk:gp-thickness-opacity-modifiers,
    sk:gp-uniform-and-scaled-thickness)
19. (Tuỳ chọn) vẻ phác thảo: nhân đôi nét lệch nhẹ hoặc kéo dài đầu nét quá góc bằng modifier sinh nét, lọc theo
    layer nét. (sk:gp-outline-envelope-multistroke-generators)

## Tham số khi vẽ bằng mã
- Bề rộng nét: `radius` là nửa bề rộng. `char.Pen(line=0.024)` → nét danh định rộng 0.048 đơn vị: 5.8 px ở camera mặc
  định (120 px/đơn vị), 8.8 px với camera của `xmas.py` (0.8% bề ngang khung 1080 px).
- Áp lực nét kín (`char.weight(pts, light_dir, thin=0.72, thick=1.45)`): hệ số = 0.72 + 0.73 · clip(0.75·a + 0.45·u),
  a = mức pháp tuyến quay lưng với ánh sáng, u = mức pháp tuyến chúc xuống; làm mượt bằng cửa sổ 9 điểm. Tỉ lệ dày nhất
  / mảnh nhất = **2.0** (số của mã; nguồn không cho tỉ lệ).
- Thứ bậc bề rộng theo hệ số `lw` trong `char.py` (viền khối = 1.0): nét trong 0.6–0.9 (gân len 0.6, hàng khuy 0.7,
  mũi và mày 0.9); nét nhấn ở mắt 1.7–1.8; miệng cười 1.3. Tức viền : nét trong ≈ 1 : 0.6–0.9 (kinh nghiệm).
- Vuốt nét hở: `gk.taper(n, start, end, power, peak)` — bề rộng ở hai đầu tính theo phần của chỗ dày nhất. Mặc định
  0.15 / 0.15; trong `char.py`: mi mắt (0.3, 0.45) với `peak=0.6`, miệng (0.35, 0.35), mũi (0.5, 0.5), tua khăn (1.0, 0.3).
- Áp lực tuần hoàn cho nét kín đơn giản (demo): `0.75 − 0.35·sin(góc)` → 0.40 ở đỉnh, 1.10 ở đáy.
- Mật độ điểm: nét hở lấy mẫu lại mỗi 0.03 đơn vị; viền kín 0.03–0.05; 0.05 (6 px) là mượt, 0.15 tạm, 0.5 lộ góc.
- Rung nét cách A (`char.boil(pts, rng, amp)`): `amp = 0.006` đơn vị = 1/8 bề rộng nét danh định (0.7 px ở 120
  px/đơn vị; 1.1 px trong `xmas.py`); nhiễu là tổng ba sóng sin 2, 3 và 5 chu kỳ quanh đường viền (trọng số 1, 0.6,
  0.4); pha mới cho mỗi bộ phận ở mỗi hình (`seed = số khung`) → on twos thì đổi mỗi 2 khung. Nhiễu áp lên bộ điểm
  **trước** khi sinh cả tô lẫn nét, nên không hở khe.
- Rung nét cách B, số từ video (giao diện Blender cũ): Position 0.10–0.15 (mặc định 0.50 là quá mạnh), Thickness 0.08,
  Noise Scale 0.015 (tới 0.27 thì viền nhàu), Strength và UV 0, Randomize bật. Từ sổ tay: Randomize kiểu Steps, Step 2
  cho on twos; kiểu Keyframes nếu muốn chỉ đổi khi hình đổi; đổi Seed cho object nhân bản. Chưa thử trong bpy 5.3.
- Vẽ tay tương đương: 3–5 hình đồ lại xoay vòng (video).
- Từ luyện tập (`memory/practice.jsonl`): mực `#3a2030` + áp lực 0.72–1.45 được chấm đạt; dáng giữ lâu vẫn sống nhờ
  rung 0.006 cộng với đầu nghiêng chậm.
- Cỡ bút trong video: Ink Pen Radius 39 px, Strength 1.0 trên khung 3840 × 2160; bút phác 60 px; Pencil mặc định 20 px,
  Strength 0.6 (cho nét xám mảnh — không dùng cho nét cuối).

## Kiểm tra trước khi coi là xong
- [ ] Phóng 400%: mỗi viền khối có chỗ dày, chỗ mảnh, chuyển tiếp mượt; không đoạn nào bề rộng nhảy bậc.
- [ ] Chỗ dày nằm ở mặt dưới / phía khuất sáng của khối, nhất quán trên mọi bộ phận và mọi hình.
- [ ] Nét hở (mi, miệng, nếp, tua) vuốt nhọn ở đầu; không đầu nét nào cụt tròn như đầu que.
- [ ] Nét kín không có "eo" mảnh ở mối nối đầu–cuối.
- [ ] Nét bên trong mảnh hơn viền ngoài; nét đậm và dày nhất của hình nằm ở mắt.
- [ ] Ở chỗ hai khối tì lên nhau (chân trên giày, tay trên thân) nét không dày lên thành cục.
- [ ] Không thấy góc đa giác trên đường cong; không có chi tiết vụn nhấp nháy giữa các hình.
- [ ] Xem vòng lặp một đoạn hold: nét "thở" nhẹ, biên độ rung dưới bề rộng nét, hình không méo, không khe hở giữa nét
      và màu, nền / mảng tô phẳng không rung riêng.
- [ ] Tắt rung rồi bật lại: hình dáng nhân vật vẫn đúng model ở cả hai.

## Chỗ các nguồn nói khác nhau
- **Nét đều hay nét biến thiên.** `doc:character-sketch-colour` so ba cách: nét gần đều là phổ biến trong hoạt hình vì
  dễ lặp lại từng khung nhưng đẩy hết chiều sâu sang màu; nét dày đáy tự mang khối; thêm mất nét ở chỗ tiếp xúc thì hết
  lơ lửng. Cùng nguồn lại chê nét vector không đổi bề rộng là máy móc. Với mã, việc lặp lại không tốn công, nên lý do
  chọn nét đều không còn; `char.py` theo cách dày đáy / dày phía khuất, **chưa** có mất nét ở chỗ tiếp xúc.
- **Tỉ lệ viền / nét trong.** Nguồn chỉ nói "hơi dày hơn", không có số. Mọi tỉ lệ ở trên là số của mã.
- **Rung bằng mấy hình.** `yt:ZkqZRe9IXQ8`: đồ lại 3–5 hình rồi xoay vòng. `doc:animation-principles-timing`: đồ thêm
  **một** bản rồi phơi xen kẽ hai bản. Cách A trong mã sinh hình mới ở mọi lần vẽ (không lặp lại chu kỳ nào).
- **Số của modifier Noise.** Các con số Position / Thickness / Noise Scale chỉ đến từ video, trên giao diện Blender
  trước 5.x; `doc:gp-manual-modifiers-effects` mô tả các tham số nhưng không khuyên độ lớn nào. Đơn vị của Position
  không được nguồn nào nói, nên không so được với `amp` tính bằng đơn vị thế giới của cách A.
- **Cỡ bút.** Video ghi "Radius 39 px" trên khung rộng 3840 px: là 1.0% bề ngang nếu đó là bề rộng nét, 2.0% nếu là bán
  kính; nguồn không nói rõ. Nét trong `xmas.py` là 0.8% bề ngang.
- **Làm mượt.** Sổ tay: Smooth kéo góc vào và làm hình co lại, viền tô kín có thể lệch khỏi nét. `studio/` làm mượt
  ngay trên bộ điểm (`gk.smooth`) trước khi sinh tô và nét nên tránh được; modifier Subdivide / Smooth chưa thử.
- **Uniform Thickness.** Sổ tay: bật Uniform là mất chỗ vuốt đã ghi trong điểm — trái với mục tiêu của playbook này;
  chỉ dùng hệ số nhân.
