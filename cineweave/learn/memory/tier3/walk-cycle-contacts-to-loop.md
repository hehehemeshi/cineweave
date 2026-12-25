---
id: walk-cycle-contacts-to-loop
title: Vòng bước đi từ dáng chạm đất tới vòng lặp sạch (và chạy khác đi ở đâu)
area: animation
uses: [sk:anim-walk-step-timing-by-mood, sk:anim-walk-four-poses-per-step, sk:anim-walk-cycle-frame-layout, sk:anim-walk-hip-bounce-and-sway, sk:anim-walk-foot-roll-heel-to-toe, sk:anim-walk-foot-plant-no-slide, sk:anim-walk-hip-shoulder-counter-rotation, sk:anim-walk-arm-swing-opposition-drag, sk:anim-walk-in-place-vs-travelling, sk:fx-loop-closure, sk:anim-walk-personality-levers, sk:anim-walk-sneak-tiptoe, sk:anim-jump-mechanics, sk:anim-run-lean-arms-airborne, sk:anim-skip-step-hop-cycle, sk:anim-walk-cycle-fault-checklist, sk:anim-track-point-check-spacing, sk:anim-balance-cog-over-feet, sk:anim-overlap-chain-offset, sk:gp-frames-api-retime-reuse-tag, sk:gp-time-offset-loops-and-pose-switching, co:walk-cycle, co:contact-pose, co:down-pose, co:passing-pose, co:up-pose, co:foot-roll, co:foot-slide, co:walk-in-place, co:stride-length, co:counter-rotation, co:flight-phase, co:double-bounce-walk]
status: practiced
---
## Khi nào dùng
Nhân vật phải đi bộ (hoặc chạy, rón rén, nhảy chân sáo) trong nhiều hơn một hai bước, nên đáng dựng một vòng hai
bước lặp lại được: đặt dáng chạm đất, thêm dáng xuống – qua – lên, đường đi của hông, bàn chân lăn và không
trượt, tay vung, rồi khép vòng và cho vòng chạy tại chỗ hoặc tiến tới. Dáng của thân dùng cách dựng của
`block-action-pose-to-pose-timing`; phần mềm bám theo (tóc, khăn) để sau, theo
`follow-through-hair-cloth-staggered-stops`. Một cú nhảy tại chỗ thuộc `jump-anticipation-to-settle`.

## Các bước
**Chọn nhịp trước khi vẽ**
1. Chọn thái độ (vội, đĩnh đạc, thong thả, mệt, rón rén, chạy) rồi đọc số khung mỗi bước từ bảng; vòng dài gấp
   đôi. Muốn nặng thì dồn thời gian về quanh dáng xuống, muốn nhẹ thì dồn về quanh dáng lên.
   (sk:anim-walk-step-timing-by-mood)
2. Quyết định vòng sẽ chạy tại chỗ (nền trượt lùi) hay nhân vật tiến tới; cả hai đều dựng tại chỗ trước.
   (sk:anim-walk-in-place-vs-travelling, co:walk-in-place)

**Bốn dáng của một bước**
3. Dáng chạm đất: hai chân dang rộng nhất; gót chân trước chạm đất, mũi vểnh; chân sau trên mũi, gót nhấc; chân
   trước thẳng, chân sau hơi gập; hông ở độ cao giữa; tay ngược bên với chân trước đưa ra trước.
   (sk:anim-walk-four-poses-per-step, co:contact-pose)
4. Dáng xuống: hông thấp nhất; gối trước gập nhận trọng lượng, bàn chân trước đặt phẳng; mũi chân sau còn chạm
   nhẹ; tay ở hoặc gần chỗ rộng nhất. (sk:anim-walk-four-poses-per-step, co:down-pose)
5. Dáng qua: chân trụ thẳng dưới thân; chân tự do gập, gối dẫn, bàn chân vừa hở đất cạnh mắt cá chân trụ; hông
   nằm trên bàn chân trụ; tay buông cạnh thân. (sk:anim-walk-four-poses-per-step, co:passing-pose,
   sk:anim-balance-cog-over-feet)
6. Dáng lên: gót chân trụ nhấc, thân lăn lên ức bàn chân; hông cao nhất; chân tự do vươn tới chỗ gót sẽ chạm.
   Thân hơi đổ về trước suốt cả bốn dáng. (sk:anim-walk-four-poses-per-step, co:up-pose)

**Xếp lên dòng thời gian và dựng theo lượt**
7. Với S khung mỗi bước: dáng chạm ở khung 1, S + 1 và 2S + 1 (khung cuối là bản sao của khung 1, chỉ làm đích nội
   suy); dáng xuống ở một phần tư bước, dáng qua ở giữa, dáng lên ở ba phần tư. (sk:anim-walk-cycle-frame-layout,
   co:walk-cycle)
8. Dựng theo lượt: hông và chân trước — dáng chạm, rồi dáng qua, rồi xuống và lên; tạo bước thứ hai từ bước thứ
   nhất bằng cách đổi bên rồi so hai dáng chạm; thêm cột sống và đầu; rồi tay; rồi phần lỏng. Lượt đầu đẩy dáng
   hơi quá tay, cuối cùng mới hạ bớt. Gối và ngón chân sửa sau khi đường hông đã chốt.
   (sk:anim-walk-cycle-frame-layout)

**Hông dẫn cả bước đi**
9. Đường hông theo chiều dọc là một làn sóng hai nhịp mỗi vòng: thấp ở mỗi dáng xuống, cao ở mỗi dáng lên; đi
   nhanh vào điểm thấp, chậm qua điểm cao. Tốc độ tiến của gốc giữ đều. (sk:anim-walk-hip-bounce-and-sway)
10. Ở góc nhìn thấy được: dịch hông về phía chân trụ qua dáng xuống và dáng qua, rồi sang bên kia cho bước sau —
    trọng tâm phải nằm trên bàn chân đang chịu lực. (sk:anim-walk-hip-bounce-and-sway,
    sk:anim-balance-cog-over-feet)
11. Ở mỗi dáng chạm, xoay hông về phía chân vừa bước tới và xoay ngực ngược lại một góc nhỏ hơn; cả hai qua trung
    tính quanh dáng qua. Ngực trễ sau hông một hai khung, đầu trễ thêm và gần như đứng yên.
    (sk:anim-walk-hip-shoulder-counter-rotation, co:counter-rotation, sk:anim-overlap-chain-offset)
12. Soát đường đi của đầu: hai lần nhô đều mỗi vòng, nhỏ hơn chuyển động của hông. (sk:anim-walk-hip-bounce-and-sway)

**Bàn chân**
13. Lăn bàn chân gót – phẳng – ức – mũi: gót chạm ở dáng chạm, phẳng ở dáng xuống và giữ phẳng qua dáng qua, gót
    nhấc từ dáng qua tới dáng lên, mũi rời đất ngay trước khi chân kia chạm. Xoay quanh điểm đang chạm đất.
    (sk:anim-walk-foot-roll-heel-to-toe, co:foot-roll)
14. Khoá bàn chân đang chịu lực: từ lúc gót chạm tới lúc mũi rời, bàn chân không dịch so với mặt đất (vòng tại chỗ
    thì lùi đều mỗi khung một quãng bằng nhau). Mỗi bước thân tiến đúng bằng khoảng cách hai bàn chân ở dáng chạm.
    Soát lại sau mỗi lần làm mượt hay đổi nhịp. (sk:anim-walk-foot-plant-no-slide, co:foot-slide, co:stride-length)

**Tay**
15. Tay ngược chân: ở mỗi dáng chạm, tay bên chân sau ở phía trước; cả hai tay xuôi cạnh thân ở dáng qua. Khuỷu
    hơi gập khi vung tới, duỗi khi vung về. (sk:anim-walk-arm-swing-opposition-drag)
16. Dời key của tay muộn hơn key của chân một hai khung; cẳng tay trễ sau cánh tay, bàn tay trễ thêm; đường đi của
    cổ tay là cung mượt không có góc. (sk:anim-walk-arm-swing-opposition-drag, sk:anim-overlap-chain-offset)

**Khép vòng**
17. Đặt key dáng khép ở khung 2S + 1 và chỉ phát khung 1 tới 2S; không render khung khép. Hai bước cùng số khung.
    (sk:fx-loop-closure, sk:anim-walk-cycle-frame-layout)
18. Chồng hai dáng chạm lên nhau (một dáng lật gương) và so hông, bàn chân sau, độ cao đầu; so từng giá trị ở mối
    nối chứ không chỉ bóng dáng. Lật gương **dáng**, không lật gương đường cong. (sk:fx-loop-closure)
19. Phát chậm, mỗi lượt xem một bộ phận, rồi phát đúng tốc độ, rồi phát ngược. Lỗi xuất hiện mỗi vòng một lần là
    ở chỗ nối; mỗi vòng hai lần là hai nửa lệch nhau. (sk:fx-loop-closure)
20. Trên Grease Pencil vẽ từng hình: mỗi dáng một drawing, lặp vòng bằng key dùng chung drawing hoặc modifier Time
    Offset; ghi loại key (extreme, breakdown) để lọc khi soát. (sk:gp-frames-api-retime-reuse-tag,
    sk:gp-time-offset-loops-and-pose-switching)

**Cho vòng di chuyển**
21. Đo sải bước trên dáng chạm. Chạy tại chỗ: giữ nhân vật giữa khung, trượt đất và nền lùi một sải mỗi bước. Tiến
    tới: dịch gốc nhân vật một sải mỗi bước, cộng dồn qua từng vòng, mọi kênh khác lặp nguyên. Soát một bàn chân
    đang trụ so với một mốc cố định trên đất suốt một bước. (sk:anim-walk-in-place-vs-travelling)

**Đổi tính cách**
22. Giữ bốn dáng, đổi từng cần một: số khung mỗi bước, sải, biên độ lên xuống, độ đổ của thân, độ vung tay, tư thế
    đầu. Vui: nảy hơn, dáng lên cao hơn, vung rộng, bước nhanh. Buồn hay mệt: dáng lên và xuống gần bằng nhau, bước
    chậm và ngắn, thân đổ trước, tay buông. Trẻ con: ngực dẫn, tay vung tự do, thêm độ nhấc ở dáng lên. Nặng: dáng
    xuống sâu hơn, hồi lại chậm hơn. (sk:anim-walk-personality-levers)
23. Rón rén: kéo bước dài ra, mũi chân chạm trước, gối chân tự do nhấc cao và đặt nhẹ, thân ngả sau khi chân vươn
    và đổ trước khi dồn trọng lượng, tay thu vào. (sk:anim-walk-sneak-tiptoe)
24. Nhảy chân sáo: bước lên chân dẫn, nhún rồi bật từ chính chân đó, đáp lại cùng chân, rồi mới đổi bên; nhịp cố ý
    không đều; vòng dài hơn vòng đi. (sk:anim-skip-step-hop-cycle)

**Chạy khác đi ở đâu**
25. Chạy không phải là đi tua nhanh: phải có quãng cả hai chân rời đất. Bốn dáng của một bước chạy: chạm (chân
    trước vươn, thân đổ trước), xuống (thấp nhất, gối trước gập dưới trọng lượng), qua–đạp (chân trụ duỗi, gối kia
    lao tới), lên (cao nhất, hai chân rời đất). (sk:anim-jump-mechanics, sk:anim-walk-step-timing-by-mood,
    co:flight-phase)
26. Ba dấu hiệu của chạy: cả người đổ về trước (lúc chạm, trán ở khoảng trên mũi chân); khuỷu gập vuông hoặc chặt
    hơn và giữ gập suốt nhịp vung; tay duỗi hết ở dáng **trên không**, không phải ở dáng chạm. Chân sau rời đất
    trước khi chân trước chạm. (sk:anim-run-lean-arms-airborne)

**Soát**
27. Soát lỗi theo thứ tự: bàn chân có trượt không → có dáng xuống rõ sau mỗi dáng chạm không → đường hông có phẳng
    (lướt) hay nảy quá không → tay chân cùng bên có ra trước cùng lúc không → mọi phần có tới dáng cùng một khung
    không → hai bước có lệch thành khập khiễng không → gối có khựng không → mối nối vòng lặp.
    (sk:anim-walk-cycle-fault-checklist)
28. Vẽ vết của cổ tay, đầu, hông qua từng khung (bắt đầu từ hông rồi ra ngoài): bỏ mọi chỗ gãy góc và zigzag.
    (sk:anim-track-point-check-spacing, sk:anim-walk-cycle-fault-checklist)

## Tham số khi vẽ bằng mã
- Số khung mỗi bước ở 24 fps: 4 chạy rất nhanh; 6 chạy; 8 chạy chậm hoặc đi kiểu hoạt hình nảy; 12 đi tự nhiên
  nhanh nhẹn; 16 thong thả; 20 mệt hoặc già; 24 bước chậm, rón rén; 32 rất chậm. Đi nhanh 8–10, đi chậm 14–18. Diễu
  hành 12 khung mỗi bước, nhảy chân sáo vòng 32 khung (heuristic, not from source). Ở 30 fps nhân số khung với 1.25.
- Vòng 24 khung (S = 12): chạm 1, xuống 4, qua 7, lên 10, chạm 13, xuống 16, qua 19, lên 22, (25 = 1).
- Hông: ví dụ trên rig — cao 62.0 ở dáng chạm và dáng qua, 59.8 ở dáng xuống, 64.2 ở dáng lên (khoảng ±3.5%); đi
  kiểu hoạt hình nảy: tụt nửa đầu tới một đầu.
- Xoay: hông 5–10° mỗi bên ở dáng chạm; ngực 3–8° ngược chiều; cực trị của ngực khoảng 2 khung sau dáng của chân,
  đầu ít nhất thêm 1 khung.
- Tay: key muộn hơn chân 1–2 khung; khuỷu +2, bàn tay +4 khung sau cánh tay; cánh tay quét khoảng 60° trong ví dụ
  trên rig.
- Chân trụ: khoảng 60% vòng cho mỗi bàn chân ở bước đi thật (khoảng 14 trên 24 khung; phép đổi là của người ghi
  chép). Tốc độ nền = sải / số khung mỗi bước. Trong Blender: kênh tiến của gốc dùng "Repeat with Offset", mọi kênh
  khác "Repeat Motion".
- Chạy: 8 khung mỗi bước (vòng 16), nhanh hơn thì 6 hoặc 4; chạm 1, xuống 3, qua–đạp 5, lên (trên không) 7, 9–15
  đổi bên; ít nhất 2 khung mỗi bước không chân nào chạm đất; khuỷu khoảng 90° hoặc chặt hơn; bàn tay đi giữa ngang
  hông và giữa ngực; cánh tay ra sau tới khoảng 45°.
- Rón rén: 24 khung mỗi bước; ví dụ vòng 48: chạm ở 1 và 25, nhún thêm và thân đổ trước ở 9 và 33, chân cao thân
  ngả sau ở 21 và 45.
- Lặp bằng key dùng chung drawing: vòng 4 hình on twos = key ở 1, 3, 5, 7 rồi bản dùng chung ở 9, 11, 13, 15
  (heuristic layout, not from source).
- **Đã làm trong `studio/motion.py`** (bộ xương cứng của `cast.py`, góc 3/4): bước sinh từ pha, không vẽ tay từng dáng.
  Đi: vòng 24 khung, chân trụ 60% vòng, sải 0.70, hông hạ 0.10 ± 0.04 (thấp nhất ở pha 0.25 của bước), nhấc chân
  0.15, thân đổ 3°, tay quét ±28° quanh −92°, khuỷu 10–38°. Chạy (bản 2, sau khi bản 16 khung bị người dùng
  chê chân sai, máy móc, chậm): vòng 12 khung, chân trụ 30% vòng (4 khung trên không mỗi vòng), sải 0.84, thân đổ
  14°, tay quét ±46° quanh −96°, khuỷu 60–78°. Hông không đi theo sóng sin mà theo đường đạn đạo: nén nửa sóng sin
  lúc có chân chạm đất, bay theo parabol cao 0.04, biên độ nén chọn để vận tốc liền nhau ở lúc rời và lúc chạm.
  Bàn chân vung đi theo đường cong S trong toạ độ thế giới (rời đất và chạm đất không có bước nhảy vận tốc); gót
  đá cao 0.42 khi chân còn ở sau (đỉnh ở 27% pha vung), mũi chân chúc tới 67°, rồi gối đưa lên trước. Nhấc chân
  cao hơn 0.5 hoặc đỉnh muộn hơn 40% pha vung thì đùi bật 50–88° trong một khung và trông giật. Cánh
  tay trễ 1.5 khung sau chân, cẳng tay trễ 3.5 khung, vai nghiêng trễ 2 khung. Tốc độ thân = sải / (phần trụ × số
  khung một vòng): 0.049 và 0.233 đơn vị mỗi khung.
- **Vật mềm bám theo** (`motion.soften`): đuôi tóc bám theo đầu, gấu váy và gấu áo bám theo hông bằng lò xo có giảm
  chấn (0.72 / 0.32), độ trễ bão hoà ở 0.17 và 0.13; thiếu nó thì người chạy mà tóc váy đứng im, trông máy móc.
- **Đi trong cảnh** (`motion.travel`): mỗi bàn chân nhớ chỗ đặt xuống trong toạ độ thế giới và ở yên đó suốt pha
  trụ, kể cả khi đang đổi tốc độ hoặc đổi từ đi sang chạy; chân vung đi từ chỗ nhấc tới chỗ sẽ đặt (thân lúc chạm
  + nửa sải). Thân đổ thêm −700 × gia tốc (độ, chặn ±9, lọc 0.7/0.3), gối nhún thêm 0.014 × độ đổ đó. Bước ngắn
  thì nhấc chân thấp theo căn của (quãng / sải). Đo trên cảnh thử 192 khung: mắt cá chân trụ xê dịch 0.0000.
- Chưa làm: xoay hông và ngực (rig 2D chỉ nghiêng vai), đổi tính cách bước đi, đi về phía trái, đi lên dốc.

## Kiểm tra trước khi coi là xong
- [ ] Đặt một mốc trên đất, bước từng khung: bàn chân đang trụ không rời mốc từ lúc gót chạm tới lúc mũi rời.
- [ ] Sau mỗi dáng chạm có một dáng xuống thấy được (hông thấp hơn, gối trước gập); vết của hông là làn sóng hai
      nhịp mỗi vòng, không phẳng.
- [ ] Ở mọi dáng chạm: tay ra trước là tay ngược bên với chân ra trước.
- [ ] Ở dáng qua: bàn chân tự do hở đất, gối gập; chân không xuyên qua chân trụ.
- [ ] Tay, ngực, đầu không tới cực trị cùng khung với chân (lệch 1–2 khung).
- [ ] Vết của cổ tay, đầu, hông là đường cong mượt, không góc.
- [ ] Phát lặp 30 s: không có khung đứng, không giật ở mối nối; khung khép (2S + 1) không nằm trong dải render.
- [ ] Vòng tiến tới: quãng thân đi mỗi bước bằng sải đo trên dáng chạm; nền hoặc gốc không làm chân trượt.
- [ ] Chạy: mỗi bước có ít nhất 2 khung không chân nào chạm đất; khuỷu gập; thân đổ trước.
- [ ] Đổi tính cách: so với vòng trung tính, khác ở ít nhất hai cần (không chỉ tốc độ).

## Chỗ các nguồn nói khác nhau
- **Xương chậu nghiêng về bên nào ở dáng qua.** Trong `doc:walk-run-cycles`, một bài nâng hông ở bên chân đang nhấc,
  bài khác hạ xương chậu về phía chân tự do; không trang nào cho số cho độ dịch ngang. Thẻ
  `sk:anim-walk-hip-bounce-and-sway` khuyên thử cả hai trên chính nhân vật thay vì giả định.
- **Điểm cao nhất của thân ở đâu.** Cơ thể thật cao nhất ở giữa pha trụ (quanh dáng qua); quy ước hoạt hình đặt
  điểm cao nhất ở dáng lên, lúc đạp rời. Playbook theo quy ước hoạt hình (bước 6, 9).
- **Bảng nhịp bước.** Cột "bước mỗi giây" trên hai trang được đọc có lỗi số học; chỉ tin cột số khung mỗi bước.
- **Sải bước.** Con số 1.0–1.5 chiều dài bàn chân chỉ đến từ một nguồn; đo sải trên dáng chạm của chính nhân vật.
- **Xếp khung.** Lối 24 khung chia đều (1, 4, 7, 10) so với lối 12 hình mỗi giây (chạm 1, giật xuống 2, điểm cao 5,
  chạm 7… không có in-between từ chạm tới giật xuống); thẻ cũng nhắc các quãng trong một bước không nhất thiết
  bằng nhau. Một cách xếp nghiệp dư đặt dáng qua của kiểu rón rén ở khung 20.
- **"Double bounce" (co:double-bounce-walk).** Chỉ có một cách xếp nghiệp dư (key mỗi 6 khung: 1, 7, 13, 19, 25); "hai
  lần nảy mỗi bước" chỉ suy ra từ cái tên — độ tin thấp.
- **Nhảy chân sáo.** Thẻ `sk:anim-skip-step-hop-cycle` độ tin thấp: vòng khoảng 32 khung từ một nguồn không chính
  thức, không trang nào cho vị trí khung.
- **Thẻ bị gộp ở tầng 2.** Các dáng chính của vòng chạy nằm trong thẻ `sk:anim-jump-mechanics` (bước 10–17), và
  trình tự nhấc vật nặng nằm trong `sk:anim-walk-hip-bounce-and-sway` (bước 8–15) do bước gộp thẻ; khi tra cứu
  chạy thì đọc thẻ nhảy.
- **Mã chưa có gì để đối chiếu.** `char.py` và `xmas.py` không có bước đi; mọi con số ở trên là của nguồn, chưa
  qua luyện tập.
