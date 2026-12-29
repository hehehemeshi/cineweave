"""Ghép khẩu hình miệng vào hình cắt rời, để nhân vật nhép miệng theo giọng đọc.

Mỗi bản vẽ có lời thoại cần ba khẩu hình: khép, hé, mở. Một trong ba là chính bản vẽ gốc. Khẩu hình ngược lại do model
vẽ lại trên một ô cắt quanh đầu (samples/thiet-ke/comic-mouths/<hình>__open_a.jpg, ...__shut_b.jpg; việc vẽ khai trong
design/colab/run.py). Model không giữ nguyên tỉ lệ khuôn mặt, nên ở đây chỉ lấy đúng cái miệng của bản model vẽ:

  1. so khớp vùng mắt-mũi để biết bản model vẽ to/nhỏ và lệch bao nhiêu so với bản gốc;
  2. tách cái miệng ở cả hai bản: mọi nét không phải màu da nằm trọn trong vùng miệng;
  3. xoá miệng cũ trên bản gốc bằng màu da rồi đặt miệng mới vào, neo ở mép trên của môi trên.

Hàm, cằm và đường viền mặt giữ nguyên, nên khi đổi khẩu hình chỉ có cái miệng động. Khẩu hình hé = miệng mở ép dẹt lại.
Mặt nghiêng thì miệng dính vào đường viền mặt, bước 2 không tách tự động được: khoanh tay hai đa giác (xem bảng M).

Hai cách không cần model vẽ lại:
  * mượn (borrow): cái miệng lấy từ một bản vẽ khác của cùng nhân vật, cùng góc mặt (thay cho bản model vẽ);
  * xoay hàm (turn): mặt nhìn nghiêng. Cả phần hàm dưới (môi dưới, cằm, râu) xoay quanh khoé miệng: xoay xuống thì miệng
    mở ra, khe hở tô màu mực; xoay lên thì miệng đang mở khép lại. Chỉ là một phép nắn hình trên chính bản vẽ gốc (kể cả
    đường viền hình cắt), nên nét vẽ không lệch đi đâu được, và làm được ngay trên máy.
  * nâng hàm (lift): bản gốc đang há miệng (quát, ra lệnh) mà cần một cái miệng KHÉP HẲN cho lúc nghỉ giữa câu và các âm
    m, b, p. Xoay hàm không khép nổi: răng vẫn lộ. Ở đây cả mảng môi dưới (và cằm) trượt thẳng lên, chui xuống dưới môi
    trên cho tới khi mép trên của môi dưới chạm mép dưới của môi trên; răng và khoang miệng bị che hết, nét môi trên của
    bản gốc thành nét miệng khép. Xem lift() và bảng M.

    python tools/comic_mouths.py [tên hình ...] [--sheet bảng_kiểm_tra.png] [--src thư_mục_ảnh_model]
    python tools/comic_mouths.py --grid <hình> lưới.png     # vùng miệng phóng to kèm lưới toạ độ, để khoanh đa giác

Ghi art/comic/ch/<hình>__open.png + __half.png (bản gốc khép miệng) hoặc __shut.png + __half.png (bản gốc mở miệng).
Bản vẽ có thoại mà không khai trong M (ermyn_kneel: mặt nghiêng hẳn, model vẽ miệng mở gần như không khác miệng khép) thì
không có biến thể; lúc nói hình đó chỉ gật nhẹ theo giọng.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comic_cutouts import CH, OUT, SRC, load2x  # noqa: E402
from comic_retouch import paint, retouch, stroke  # noqa: E402
from upscale4x import up4  # noqa: E402

MOUTHS = SRC / "comic-mouths"
# Toạ độ tính theo ảnh gốc (chưa phóng). kind: khẩu hình model vẽ (bản gốc là khẩu hình ngược lại).
# head: góc trên-trái ô cắt đã đưa cho model (bản a, cạnh crop = 256 px; bản b là ô 384 px cùng tâm). pick: dùng bản a hay b.
# anchor: vùng mắt-mũi để so khớp. patch: elip (tâm x, tâm y, bán kính x, bán kính y) quanh cái miệng của bản gốc.
# reach: cửa sổ tìm miệng trong bản model vẽ rộng/cao gấp mấy lần patch (miệng mở thì thấp hơn miệng khép).
# size: thu/phóng thêm cái miệng lấy về. drop: dời xuống (phần của chiều cao patch). seek: dời cửa sổ tìm (theo patch).
# tint: đổi môi đỏ sẫm của bản model vẽ sang màu này (BGR), cho hợp với môi ở các bản vẽ khác của nhân vật.
#
# Mặt nghiêng (miệng dính vào đường viền mặt nên không tách tự động được) thì khoanh tay, toạ độ theo hình đã phóng 2 lần:
# wipe: đa giác phủ cái miệng của bản gốc, chừa đường viền mặt. take: đa giác quanh cái miệng trong bản model vẽ (sau khi
# so khớp; xem bằng --grid). at: chỗ đặt góc trên-phải của miệng mới, sát vào đường viền mặt.
#
# Mượn miệng: borrow = (tên bản vẽ cho mượn, góc trên-trái ô cắt 256 px quanh đầu nó); ô cắt được ghi vào thư mục ảnh model
# vẽ dưới tên <hình>__<kind>_a.png rồi dùng như bản model vẽ. half="squash" (đi với blend): khẩu hình hé = miệng mở của
# bản gốc ép dẹt một nửa.
#
# Xoay hàm: pivot = khoé miệng (tâm xoay). line = đường gãy khúc từ khoé miệng ra tới quá mép mặt, chạy dọc khe miệng:
# phía dưới nó là hàm dưới. jaw = đa giác (mép hoà dần, feather) quanh môi dưới, cằm, râu: vùng được xoay. turn = góc xoay
# (độ) của khẩu hình xa bản gốc nhất: dương là há ra (bản gốc khép miệng, kind="open"), âm là khép lại (bản gốc há miệng,
# kind="shut"); khẩu hình hé xoay một nửa. ink: màu khoang miệng lộ ra khi há.
# Hạ môi dưới (miệng nằm trọn trong mặt hay trong râu, không chạy ra mép mặt): line đi từ khoé miệng này tới khoé miệng kia,
# drop = độ hạ ở giữa miệng (px ảnh gốc; âm là nâng lên, cho bản gốc há miệng), không cần pivot. even=True: cả hàm dời
# đều một khoảng (chỉ hợp khi quanh miệng là râu đen, chỗ nối không lộ).
#
# Nâng hàm (lift), toạ độ theo ảnh gốc, mỗi đường là một đường gãy khúc đi ngang qua mặt (kéo dài ngang ra hai phía):
# line = mép trên của mảng môi dưới (ngay dưới răng dưới): phía dưới nó là phần được nâng. seam = mép dưới của môi trên
# (mép trong của nét viền trên khoang miệng): phía trên nó giữ nguyên và che lên phần được nâng. Mỗi cột được nâng đúng
# bằng khoảng cách line - seam ở cột đó, nên miệng khép kín suốt chiều ngang; ở sau khoé miệng hai đường trùng nhau (không
# nâng). keep, fade (px): từ nét môi xuống keep px mảng da đi nguyên khối (môi dưới, mảng da dưới môi), fade px tiếp theo độ
# nâng giảm dần (chỉ đặt trong vùng một màu: râu đen, da phẳng). jaw = [(x, độ nâng)]: cả hàm dưới cũng đi lên chừng ấy
# (mặt không râu: cằm và nét viền hàm phải lên theo, nếu không mặt dài ra); floor = mép dưới của hàm (nét đen dưới cằm):
# dưới nó là cổ áo, đứng yên. Khoảng trống hàm bỏ lại tô màu fill trong đa giác neck (bóng dưới cằm), ngoài neck để trong suốt.
# sink (thay cho floor và neck) = mép dưới của hàm khi ngay dưới hàm là cổ, cổ áo (không phải nền, cũng không phải một mảng
# bóng đen): hàm vẫn đi lên theo jaw, còn phía dưới đường sink thì độ dời giảm dần về 0 trong ebb px, tức vùng cổ giãn ra
# lấp chỗ hàm bỏ lại, không có mép cắt nào và không phải tô gì.
# erase = các đa giác (thuộc mảng được nâng) tô màu fill khi miệng khép hẳn: nét lẻ của mép miệng há, khép rồi thì thành thừa.
# ink = các đa giác tô màu fill ở mọi khẩu hình khác bản gốc: đốm sáng nằm trong nét miệng, miệng mở ra thì thành một sọc lạ.
# Chiều ngược lại (bản gốc khép miệng, kind="open"), cũng trong lift: line = mép dưới của nét miệng; open = [(x, độ mở)] từ
# khoé miệng (0) ra tới mép mặt; jaw = [(x, độ hạ của hàm)]; floor = mép dưới của hàm; neck = vùng khoang miệng (khe lộ ra
# được tô fill trong vùng này, ngoài nó là nền); teeth = (x đầu, x cuối, độ dày) của hàm răng trên, ivory = màu răng.
M = {
    "ermyn_walk_cup": dict(kind="open", head=(247, 100), pick="a", anchor=(340, 190, 422, 242), patch=(381, 259, 24, 17)),
    "ermyn_beckon": dict(kind="shut", head=(264, 112), pick="a", anchor=(358, 200, 440, 252), patch=(400, 273, 24, 19), tint=(110, 125, 222)),
    "ermyn_sit_look": dict(kind="open", head=(232, 134), pick="a", anchor=(350, 235, 425, 288), patch=(398, 304, 20, 15), size=0.75,
                           tint=(125, 145, 215), at=(822, 586.5),
                           wipe=[(768, 598), (780, 590), (793, 584), (806, 582), (816.5, 585.5), (818.5, 596), (817.3, 604), (815, 611),
                                 (812.8, 620), (804, 621), (792, 617), (778, 610), (768, 606)],
                           take=[(769, 600.5), (779.5, 586), (791.5, 576.5), (801, 572), (810, 572.3), (817, 574.5), (819.5, 580),
                                 (818.5, 588), (817.3, 592), (815.5, 599), (814, 606), (813.5, 613), (812, 620), (807, 626.5),
                                 (797, 629.5), (785, 627), (776, 620), (770, 609)]),
    "gerwin_talk": dict(kind="shut", head=(277, 62), pick="a", anchor=(345, 150, 420, 205), patch=(386, 233, 26, 24)),
    "gerwin_carve": dict(kind="open", head=(230, 110), pick="a", anchor=(318, 212, 392, 260), patch=(355, 277, 22, 15)),
    "ermyn_bed": dict(kind="shut", head=(169, 120), pick="a", anchor=(262, 215, 345, 270), patch=(300, 294, 28, 21)),
    # cảnh s1-2
    "ermyn_bed_plead": dict(kind="shut", borrow=("ermyn_bed_sleep", (170, 110)), pick="a", anchor=(240, 296, 352, 340),
                            blend=(301, 290, 20, 13), patch=(300, 290, 19, 12), half="squash"),
    "gerwin_guard": dict(kind="open", patch=(412, 216, 20, 20), lift=dict(
        line=[(340, 213.6), (405.0, 213.6), (410, 212.6), (416, 211.4), (421, 210.5), (424, 210.6), (427.5, 211.2), (440, 211.2)],
        open=[(405, 0), (409, 2.0), (414, 4.6), (420, 7.0), (426, 8.6), (440, 8.6)],
        jaw=[(368, 0), (385, 3.0), (400, 5.8), (412, 7.3), (424, 8.0), (440, 8.0)], fade=9,
        floor=[(355, 206), (364, 214.3), (371, 220.5), (380, 226.0), (390, 234.0), (397, 241.5), (402, 236.9), (410, 236.9), (420.5, 236.6),
               (422.5, 235.2), (424.5, 232), (440, 225)],
        neck=[(398, 203), (426.3, 203), (426.0, 212), (425.2, 228), (398, 228)], fill=(10, 8, 12), teeth=(413.0, 423.6, 2.6))),
    "gerwin_defy": dict(kind="shut", patch=(412, 218, 20, 20), lift=dict(
        line=[(340, 224.6), (400.5, 224.6), (402.5, 224.0), (405, 222.9), (410, 222.6), (420.5, 222.4), (422.5, 221.6), (424.2, 220.6), (440, 220.6)],
        seam=[(340, 224.6), (392, 224.6), (398, 219.5), (402, 216.3), (405.5, 215.6), (407, 214.9), (410, 211.2), (412, 209.3), (414, 208.1),
              (419, 207.8), (423.5, 207.9), (425.6, 208.6), (440, 208.6)],
        jaw=[(372, 0), (392, 6), (406, 10.5), (416, 13), (440, 13)], fade=9,
        floor=[(360, 220), (372, 227.5), (382, 232.6), (386, 234.5), (390, 236.8), (394, 238.8), (398, 240.7), (402, 242.3), (406, 243.3),
               (410, 243.9), (414, 243.8), (418, 243.0), (421, 241.6), (423.5, 239.5), (426, 236), (440, 228)],
        neck=[(360, 215), (416.5, 215), (416.5, 230), (421, 244.5), (416, 247), (400, 249), (360, 249)], fill=(3, 3, 3))),
    "ragnald_talk": dict(kind="shut", patch=(327, 177, 20, 20), lift=dict(
        line=[(300, 186.0), (330.0, 186.0), (331.5, 184.2), (334, 182.7), (336, 181.8), (338.1, 180.7), (360, 180.7)],
        seam=[(300, 169.6), (313.8, 169.6), (315.5, 167.6), (318, 167.2), (322, 167.2), (327.6, 168.6), (330.5, 170.6), (333.1, 173.0),
              (336.4, 177.5), (338.1, 180.7), (360, 180.7)],
        keep=15, fade=20, fill=(1, 1, 1), erase=[[(314.5, 186.2), (319.4, 186.2), (319.4, 198), (314.5, 198)]])),
    "ragnald_order": dict(kind="shut", patch=(420, 204, 20, 20), lift=dict(
        line=[(395, 213.4), (430.2, 213.4), (433.0, 212.2), (434.6, 211.3), (450, 211.3)],
        seam=[(395, 192.4), (407.0, 192.4), (408.5, 191.5), (413, 191.1), (419.7, 191.3), (423, 193.4), (427.4, 199.0), (431.9, 206.2),
              (433.6, 210.4), (434.6, 211.3), (450, 211.3)],
        keep=10, fade=24, fill=(1, 1, 1), erase=[[(413.0, 217.8), (416, 217.8), (416, 224.5), (413.0, 224.5)]])),
    "odric_mule": dict(kind="open", line=[(411.5, 296.8), (407, 300.2), (400, 301.2), (394, 300.6), (389.5, 299.4)],
                       jaw=[(414, 294), (386, 295), (384, 322), (408, 324), (416, 306)], drop=4.5, patch=(400, 300, 20, 20)),
    # cảnh s2-1 (các bản vẽ Gerwin bị thương; mặt quay sang trái thì mép mặt ở phía x nhỏ)
    # Gerwin đứng trong nhà, mặt quay 3/4 sang trái, miệng hé thấy răng. Miệng mở có 5 px nên cằm đứng yên, chỉ mảng môi dưới
    # trượt lên (cho hàm lên theo thì nét viền cằm phải tách khỏi cổ áo xanh ngay dưới nó, lộ một vệt tô).
    "gerwin_gone": dict(kind="shut", patch=(358, 262, 20, 20), lift=dict(
        line=[(330, 261.2), (345, 261.2), (346.5, 261.0), (352, 260.6), (358, 260.3), (364, 260.0), (368.3, 259.7), (400, 259.7)],
        seam=[(330, 261.2), (345, 261.2), (346.5, 256.6), (350, 255.7), (355, 255.4), (358, 255.7), (362, 257.0), (365, 258.4),
              (367, 259.2), (368.3, 259.7), (400, 259.7)],
        keep=7, fade=10, fill=(8, 6, 10))),
    # Gerwin khía cột, mặt nghiêng hẳn sang trái, nhe răng. Khép miệng: môi dưới và cằm trượt lên chui dưới môi trên; dưới cằm
    # là nền nên chỗ cằm bỏ lại để trong suốt (không cần neck).
    "gerwin_notch": dict(kind="shut", patch=(383, 287, 20, 20), lift=dict(
        line=[(350, 284.3), (374.5, 284.3), (376, 284.3), (378, 283.9), (380, 283.4), (382, 282.8), (384, 282.0), (386, 281.3),
              (388, 280.6), (390.5, 279.6), (420, 279.6)],
        seam=[(350, 284.3), (374.5, 284.3), (376, 277.3), (378, 276.6), (380, 276.1), (382, 276.1), (384, 276.5), (386, 277.2),
              (388, 278.1), (390.5, 279.6), (420, 279.6)],
        keep=5, fade=8, jaw=[(370, 5.8), (388, 5.8), (396, 3.8), (404, 1.6), (410, 0)],
        floor=[(370, 309), (384, 309), (386, 310.6), (389, 311.8), (393, 312.0), (397, 311.1), (400, 309.2), (403, 306.3), (406, 303.3),
               (410, 299.3), (420, 289.8)], fill=(8, 6, 10))),      # mép dưới của hàm đặt hẳn trong vùng nền, kẻo sót một vệt mờ
    # Gerwin quỳ vạch đường đi, mặt nghiêng sang trái, miệng há rộng (thấy răng trên, lưỡi, răng dưới). line đặt ở mép DƯỚI của
    # nét đen dưới hàm răng dưới: nét ấy bị mảng da môi dưới che đi khi khép, nét miệng khép chỉ còn nét môi trên. Cả hàm đi
    # lên gần bằng độ há (10 px); dưới hàm là cổ và cổ áo nên dùng sink: vùng cổ giãn ra lấp chỗ hàm bỏ lại.
    "gerwin_plan": dict(kind="shut", patch=(422, 224, 20, 20), lift=dict(
        line=[(380, 222.3), (407, 222.3), (414, 222.2), (420, 222.1), (426, 222.0), (432, 221.9), (434.5, 221.9), (480, 221.9)],
        seam=[(380, 222.3), (407, 222.3), (408, 210.6), (412, 210.0), (416, 209.8), (420, 210.0), (424, 211.5), (426, 212.8),
              (428, 214.6), (430, 216.8), (432, 219.4), (433.5, 221.2), (434.5, 221.9), (480, 221.9)],
        keep=9, fade=8, jaw=[(400, 10.0), (414, 10.0), (426, 9.5), (436, 7.5), (446, 5.0), (456, 2.5), (466, 0)],
        sink=[(400, 245), (412, 245), (415.5, 247.8), (420, 249.2), (426, 249.6), (431, 248.8), (434, 249.2), (437, 248.6),
              (440, 247.5), (445, 244.5), (450, 241.5), (455, 238.8), (460, 236), (466, 232.5), (480, 225)], ebb=12,
        fill=(8, 6, 10))),
    # Gerwin quỳ vuốt Fell, mặt nghiêng sang phải, cúi xuống, miệng khép. Mở miệng: môi dưới và cằm hạ xuống; dưới cằm là nền.
    "gerwin_pat": dict(kind="open", patch=(402, 226, 20, 20), lift=dict(
        line=[(340, 224.0), (391.8, 224.0), (393.5, 223.1), (395, 222.65), (398, 222.6), (402, 222.55), (404, 222.75), (405, 223.1),
              (408.5, 223.3), (440, 223.3)],
        open=[(391.8, 0), (396, 1.8), (400, 3.4), (404, 4.8), (408, 5.5), (440, 5.5)],
        jaw=[(364, 0), (374, 1.0), (384, 2.6), (394, 4.2), (402, 5.0), (440, 5.0)], fade=9,
        floor=[(350, 230), (366, 233), (372, 237), (380, 243), (388, 247.5), (394, 249), (400, 248), (404, 243), (408, 237), (440, 237)],
        neck=[(388, 216), (408.4, 216), (408.4, 231), (388, 231)], fill=(10, 8, 12), teeth=(400.5, 405.4, 2.0),
        ink=[[(403.6, 221.7), (408.3, 221.9), (408.3, 223.3), (403.6, 223.0)]])),
    # cảnh s2-2. wider = một bảng lift thứ hai theo chiều ngược lại: bản gốc chỉ hé miệng, nên lift cho miệng khép, wider cho miệng
    # mở, còn bản gốc là khẩu hình hé (đủ cả ba file shut, half, open).
    "ragnald_bag": dict(kind="shut", patch=(327, 178, 20, 20), lift=dict(
        line=[(300, 183.7), (332, 183.7), (334, 183.1), (336, 182.0), (338, 180.3), (339, 179.5), (360, 179.5)],
        seam=[(300, 169.6), (314.4, 169.6), (316, 168.2), (319, 168.0), (325, 168.2), (329, 169.2), (332, 171.0), (334.5, 174.0),
              (337, 177.3), (339, 179.5), (360, 179.5)], keep=15, fade=20, fill=(1, 1, 1),
        erase=[[(313.6, 182.6), (319.8, 182.6), (319.8, 199), (313.6, 199)]])),
    "ragnald_hope": dict(kind="shut", patch=(346, 180, 20, 20), lift=dict(
        line=[(300, 180.2), (336, 180.2), (352, 180.1), (356, 179.3), (358.5, 177.4), (380, 177.4)],
        seam=[(300, 174.6), (335, 174.6), (337.5, 173.9), (345, 173.9), (352, 174.8), (356, 176.0), (358.5, 177.4), (380, 177.4)],
        keep=12, fade=20, fill=(1, 1, 1)), wider=dict(
        line=[(300, 178.3), (336, 178.3), (352, 178.4), (356, 177.3), (358.5, 176.6), (380, 176.6)],
        open=[(334.5, 0), (338, 3.4), (344, 5.2), (351, 5.0), (355, 3.0), (358.5, 0)], keep=10, fade=20,
        neck=[(333, 172), (361, 172), (361, 192), (333, 192)], fill=(10, 8, 14))),
    "ermyn_cold": dict(kind="shut", patch=(415, 240, 20, 20), lift=dict(
        line=[(380, 239.6), (404, 239.6), (409, 240.7), (412, 241.4), (416, 241.7), (420, 241.0), (422.5, 240.0), (424, 238.5), (440, 238.5)],
        seam=[(380, 239.6), (404, 239.6), (409, 238.4), (411, 237.3), (414, 236.6), (419, 236.5), (421.5, 237.3), (423, 238.0),
              (424, 238.5), (440, 238.5)], keep=7, fade=9, fill=(8, 6, 10))),
    "ermyn_tell": dict(kind="shut", patch=(418, 228, 20, 20), lift=dict(
        line=[(380, 227.3), (407, 227.3), (410, 227.4), (426, 227.4), (427.5, 226.5), (429, 225.0), (450, 225.0)],
        seam=[(380, 227.3), (407, 227.3), (410, 226.6), (413, 226.0), (418, 225.7), (426, 225.4), (429, 225.0), (450, 225.0)],
        keep=7, fade=9, fill=(8, 6, 10)), wider=dict(
        line=[(380, 226.3), (411, 226.3), (426, 226.2), (429, 225.0), (450, 225.0)],
        open=[(408, 0), (412, 2.0), (416, 3.6), (421, 4.4), (425, 3.8), (428.5, 0)], keep=7, fade=9,
        neck=[(400, 222), (429, 222), (429, 236), (400, 236)], fill=(8, 6, 10))),
    "odric_offer": dict(kind="shut", patch=(305, 330, 20, 20), lift=dict(
        line=[(270, 336.5), (296.5, 336.5), (298, 337.4), (301, 338.2), (305, 337.4), (309, 335.0), (312, 331.8), (314.5, 328.2),
              (316, 325.2), (340, 325.2)],
        seam=[(270, 328.8), (294, 328.8), (296.5, 326.6), (301, 326.0), (304, 325.7), (308, 325.9), (312, 325.7), (316, 325.2), (340, 325.2)],
        keep=8, fade=22, fill=(8, 6, 10))),
    "wulfric_bed": dict(kind="open", patch=(343, 254, 20, 20), lift=dict(
        line=[(310, 255.6), (334.5, 255.6), (337, 254.6), (340, 252.4), (344, 251.0), (350, 250.2), (380, 250.2)],
        open=[(334.5, 0), (337.5, 1.6), (341, 4.0), (345, 5.2), (348, 4.0), (350.3, 0)], keep=8, fade=10,
        neck=[(332, 246), (350.6, 246), (350.6, 264), (332, 264)], fill=(24, 16, 44))),
    # cảnh s2-3
    "gerwin_urge": dict(kind="shut", patch=(358, 262, 20, 20), lift=dict(
        line=[(320, 264.6), (346.2, 264.6), (349, 267.0), (355, 266.2), (360, 265.0), (365, 263.7), (370.5, 262.0), (400, 262.0)],
        seam=[(320, 256.8), (346.2, 256.8), (349, 255.6), (352, 254.7), (356, 254.4), (360, 255.4), (363, 256.9), (366, 259.0), (369, 261.2),
              (370.5, 262.0), (400, 262.0)], keep=6, fade=20, fill=(8, 6, 10))),
    "gerwin_bitter": dict(kind="shut", patch=(362, 262, 20, 20), lift=dict(
        line=[(320, 264.6), (346.6, 264.6), (349, 266.4), (352, 266.2), (360, 265.9), (368, 266.0), (373, 266.6), (376.8, 266.8), (400, 266.8)],
        seam=[(320, 257.4), (346.6, 257.4), (349, 254.7), (353, 253.3), (358, 252.6), (363, 253.0), (367, 254.7), (371, 258.4), (374, 262.6),
              (376.8, 266.8), (400, 266.8)], keep=5, fade=16, fill=(8, 6, 10))),
    # Gerwin quỳ dặn Fell, mặt cúi nghiêng sang phải, miệng khép: chỉ môi dưới hạ xuống
    "gerwin_crouch": dict(kind="open", patch=(606, 324, 20, 20), lift=dict(
        line=[(560, 319.0), (591, 319.0), (597, 320.4), (603, 323.0), (608, 325.6), (613, 328.0), (618, 328.8), (640, 328.8)],
        open=[(592, 0), (597, 2.6), (603, 5.4), (609, 7.0), (613, 7.2), (640, 7.2)], keep=4, fade=12,
        neck=[(588, 314), (612.5, 322), (612.5, 340), (588, 340)], fill=(10, 8, 12))),
    "odric_murmur": dict(kind="shut", patch=(280, 300, 20, 20), lift=dict(
        line=[(240, 303.0), (265, 303.0), (267, 304.2), (272, 304.0), (276, 303.2), (282, 302.6), (288, 302.3), (292, 303.0), (294, 304.0), (330, 304.0)],
        seam=[(240, 303.0), (265, 303.0), (267, 295.0), (270, 294.2), (280, 293.4), (286, 295.0), (290, 298.5), (294, 304.0), (330, 304.0)],
        keep=6, fade=18, fill=(8, 6, 10))),
    # Ermyn van xin: miệng há to nên khẩu hình khép ghép cái miệng khép của ermyn_grief (cùng nét, cùng góc mặt) và nâng cằm lên
    "ermyn_beg": dict(kind="shut", patch=(437, 284, 17, 19), graft=dict(old=[(423.3, 285), (427, 276.5), (433, 269.5), (437, 266.7), (447, 266.7), (452, 273), (451.5, 281), (447.3, 294),
                                                                         (443.5, 300.3), (438, 300), (430.5, 301.3), (424, 296)], donor="ermyn_grief", box=(404, 217, 430, 234), at=(438.5, 280),
                                                                    chin=(289, 301, 313, 338), across=(396, 424, 446, 464), up=9)),
    # cảnh s3-1
    "ragnald_torn": dict(kind="shut", patch=(327, 178, 20, 20), lift=dict(
        line=[(300, 183.6), (333, 183.6), (336, 183.0), (338, 181.8), (339.5, 180.0), (360, 180.0)],
        seam=[(300, 167.6), (314, 167.6), (324, 167.6), (328, 169.2), (331, 171.0), (335, 174.5), (338, 178.0), (339.5, 180.0), (360, 180.0)],
        keep=14, fade=20, fill=(1, 1, 1), erase=[[(313, 168), (320.5, 168), (320.5, 200), (313, 200)]])),
    "ragnald_give": dict(kind="shut", patch=(307, 284, 20, 20), lift=dict(
        line=[(280, 288.0), (298, 288.0), (305, 287.5), (310, 285.8), (314, 283.3), (315.5, 281.5), (340, 281.5)],
        seam=[(280, 284.4), (296, 284.4), (299, 283.6), (302, 282.6), (306, 281.0), (309, 280.3), (313, 279.8), (315.5, 281.5), (340, 281.5)],
        keep=5, fade=12, fill=(1, 1, 1)), wider=dict(
        line=[(280, 287.2), (298, 287.2), (305, 286.8), (310, 285.0), (314, 282.6), (315.5, 281.4), (340, 281.4)],
        open=[(280, 4.2), (300, 4.2), (306, 4.0), (311, 2.4), (315.5, 0)], keep=4, fade=14,
        neck=[(298.6, 280), (316, 280), (316, 294), (300.5, 294)], fill=(10, 8, 14))),
    "ermyn_cup": dict(kind="shut", patch=(429, 298), swap=dict(
        shut=("ermyn_hide", [(725, 232), (785, 226), (791, 240), (783, 262), (775, 280), (755, 285), (730, 282)], (-3, 2)),
        half=("ermyn_fright", [(722, 234), (782, 226), (788, 242), (780, 264), (772, 282), (752, 287), (727, 284)], (0, 0)))),
    "ermyn_verdict": dict(kind="shut", patch=(437, 383), old=[(707, 221), (718, 207), (735, 194), (748, 191), (758, 200), (762, 212), (757, 228), (752, 240),
                                                              (742, 246), (728, 246), (718, 238)], swap=dict(
        shut=("ermyn_hide", [(728, 246), (738, 242), (752, 233), (766, 230), (780, 236), (780, 248), (773, 262), (765, 270), (748, 270), (738, 262), (732, 256)], (-24, -39)),
        half=("ermyn_fright", [(729, 252), (745, 238), (760, 229), (772, 228), (780, 240), (777, 252), (771, 262), (760, 271), (748, 271), (736, 262)], (-22, -36)))),
    "wulfric_sour": dict(kind="half", wider=True, patch=(342, 253), old=[(534, 208), (545, 186), (560, 180), (573, 186), (573, 198), (570, 208), (553, 218), (543, 212)], swap=dict(
        shut=("wulfric_bed", [(535, 193), (560, 178), (568, 178), (576, 190), (570, 206), (550, 208), (537, 202)], (1, 4)),
        open=("wulfric_bed__open", [(535, 193), (560, 178), (568, 178), (576, 190), (570, 212), (550, 216), (537, 203)], (1, 4)))),
    # cảnh s3-2: ermyn_accuse vẽ lại từ ermyn_tell nên hai khuôn mặt trùng khít, chỉ lệch chỗ
    "ermyn_accuse": dict(kind="shut", patch=(380, 243), old=[(427, 224), (434, 206), (452, 196), (464, 191), (475, 195), (477, 212), (471, 234), (465, 248), (450, 253), (431, 245)], swap=dict(
        shut=("ermyn_tell__shut", [(403, 220), (412, 207), (430, 199), (452, 203), (452, 222), (444, 235), (426, 237), (411, 231)], (25, -7)),
        half=("ermyn_tell__open", [(403, 220), (412, 207), (430, 199), (452, 203), (452, 224), (444, 239), (426, 242), (411, 234)], (25, -7)))),
    "gerwin_give": dict(kind="shut", patch=(488, 356), lift=dict(
        line=[(450, 360.0), (473.5, 360.0), (478.5, 358.2), (491, 358.2), (499, 357.0), (502.5, 358.5), (540, 358.5)],
        seam=[(450, 360.0), (473.5, 360.0), (478.5, 356.0), (483.5, 353.0), (488.5, 351.7), (499, 351.4), (500.3, 356.0), (502.5, 358.5), (540, 358.5)],
        keep=3, fade=8, fill=(8, 6, 10))),
    # cậu bé cười đòi bánh: miệng khép vẫn phải là nụ cười, nên vẽ bằng nét chứ không mượn
    "wulfric_bread": dict(kind="shut", patch=(341, 252), old=[(629, 194), (634, 182), (640, 174), (644, 175), (645, 180), (660, 182), (674, 175), (683, 180), (682, 190), (679, 210), (672, 215), (656, 213), (640, 202)], swap=dict(
        shut=[([(632, 190), (635, 184), (640, 177)], 4), ([(635, 186), (645, 192), (657, 194), (669, 190), (679, 181)], 4.5), ([(655, 204), (663, 204), (671, 200)], 3.5)],
        half=[([(632, 190), (635, 184), (640, 177)], 4), ([(635, 185), (645, 188), (657, 189), (669, 186), (679, 179)], 4),
              [(637, 187), (647, 189.5), (657, 190), (669, 187), (678, 181), (673, 193), (661, 198), (649, 196)], ([(657, 208), (665, 207.5), (673, 203)], 3.5)])),
    "ermyn_pardon": dict(kind="shut", patch=(330, 230), old=[(364, 232), (378, 228), (395, 236), (420, 244), (432, 246), (425, 266), (412, 270), (396, 265), (380, 252), (368, 246)], swap=dict(
        shut=[([(370, 243), (374, 237), (379, 232)], 3), ([(373, 238), (388, 248), (406, 253), (426, 250)], 4.5), ([(437, 243), (429, 250), (423, 259), (419, 271)], 6)],
        half=[([(370, 243), (374, 237), (379, 232)], 3), ([(373, 237), (390, 243), (410, 247), (427, 247)], 4),
              [(378, 240), (394, 245), (412, 248), (426, 248), (420, 257), (408, 259), (393, 253)], ([(437, 243), (429, 250), (423, 259), (419, 271)], 6)])),
    "wulfric_well": dict(kind="shut", patch=(300, 330), old=[(315, 283), (326, 273), (345, 270), (365, 266), (390, 262), (393, 275), (386, 300), (378, 324), (360, 331), (338, 328), (322, 310)], swap=dict(
        shut=[([(326, 280), (340, 293), (358, 297), (374, 291), (386, 277)], 4.5), ([(322, 285), (327, 277)], 3.5)],
        half=[[(327, 281), (345, 281), (366, 279), (386, 274), (383, 286), (375, 296), (362, 302), (349, 301), (337, 294)], ([(322, 285), (327, 277)], 3.5)])),
    "ragnald_kneel": dict(kind="shut", patch=(560, 130), old=[(504, 143), (520, 142), (535, 150), (547, 168), (548, 180), (540, 191), (525, 191), (510, 187), (503, 178)], swap=dict(
        shut=[[(500, 138), (522, 138), (540, 148), (553, 180), (545, 176), (530, 166), (514, 164), (503, 169)], ([(508, 176), (522, 180), (536, 180), (545, 177)], 4)],
        half=[[(500, 138), (522, 138), (540, 148), (553, 178), (546, 172), (532, 158), (514, 155), (503, 160)], [(509, 168), (524, 166), (540, 172), (537, 182), (524, 185), (512, 181)]])),
    "gerwin_glad": dict(kind="shut", patch=(440, 200), old=[(476, 208), (500, 213), (530, 214), (551, 212), (551, 232), (545, 244), (520, 243), (500, 235), (482, 224)], swap=dict(
        shut=[([(480, 211), (495, 220), (515, 225), (535, 224), (549, 217)], 4.5), ([(554, 213), (550, 222), (546, 234), (547, 246)], 5.5)],
        half=[[(481, 211), (505, 216), (530, 217), (550, 214), (546, 226), (532, 233), (514, 232), (496, 224)], ([(554, 213), (550, 222), (546, 234), (547, 246)], 5.5)])),
    "ragnald_box": dict(kind="shut", patch=(384, 296), black=[(364, 512), (372, 507), (392, 508), (408, 522), (418, 545), (418, 568), (404, 577), (378, 574), (371, 568)], swap=dict(
        shut=("ragnald_order__shut", [(701, 185), (706, 178), (728, 177), (742, 188), (752, 208), (756, 232), (745, 248), (712, 248), (706, 230), (704, 200)], (-333, 329)),
        half=("ragnald_order__half", [(701, 185), (706, 178), (728, 177), (742, 188), (752, 208), (756, 232), (745, 248), (712, 248), (708, 230), (704, 200)], (-333, 329)))),
    "ragnald_bind": dict(kind="shut", patch=(346, 300), lift=dict(
        line=[(300, 301.6), (334, 301.6), (356, 301.6), (359, 300.8), (361.8, 299.3), (400, 299.3)],
        seam=[(300, 297.4), (334, 297.4), (350, 297.2), (356, 297.6), (361.8, 299.3), (400, 299.3)], keep=5, fade=14, fill=(1, 1, 1)), wider=dict(
        line=[(300, 302.3), (334, 302.3), (352, 302.2), (358, 301.0), (362, 299.6), (400, 299.6)],
        open=[(333.4, 0), (336.5, 3.6), (345, 4.2), (355, 2.6), (362, 0)], keep=5, fade=16, neck=[(333.8, 296), (362, 296), (362, 312), (335.5, 312)], fill=(10, 8, 14))),
    "odric_rage": dict(kind="shut", patch=(275, 415), bearded=dict(
        beard=(222, 249, 255), lip=(140, 172, 222), thick=17,
        mouth=[(343, 800), (340, 835), (322, 870), (300, 884), (262, 874), (215, 862), (170, 852), (146, 856), (146, 800), (138, 750), (130, 715), (124, 690)],
        shut=[(128, 682), (160, 681), (200, 682), (240, 690), (280, 712), (315, 748), (338, 792)],
        half=[(142, 730), (170, 748), (205, 758), (245, 766), (285, 774), (318, 782), (341, 794)],
        hairs=[(178, 728, 104), (214, 752, 120), (243, 790, 74), (270, 742, 110), (298, 800, 66), (160, 800, 60), (196, 822, 48), (318, 822, 44), (230, 716, 30)])),
    # Odric nằm ngửa: hàm dưới nâng về phía môi trên
    "odric_pinned": dict(kind="shut", patch=(225, 460), layers=dict(
        shut=[((222, 249, 255), [(198, 717), (208, 713), (235, 716), (265, 728), (274, 745), (268, 768), (244, 783), (222, 776), (205, 755)]),
              ((140, 172, 222), [(204, 717), (218, 715), (224, 740), (236, 770), (226, 774), (212, 748)]),
              (6, [(204, 712), (208, 742), (228, 778)]), (4, [(218, 716), (224, 740), (236, 768)]),
              (6, [(200, 716), (216, 712), (240, 717), (264, 728), (282, 726)]), (4, [(246, 734), (258, 740)])],
        half=[((222, 249, 255), [(228, 730), (240, 722), (265, 728), (274, 745), (268, 768), (252, 779), (240, 772), (230, 756)]),
              ((140, 172, 222), [(226, 732), (238, 728), (240, 750), (250, 774), (242, 778), (230, 757)]),
              (4, [(238, 728), (241, 750), (251, 772)]), (6, [(228, 734), (240, 724), (264, 727), (282, 726)])])),
}
TOL = 38                                                           # lệch màu so với da quá mức này là nét vẽ (môi, răng, mực)


def grey(im):
    return cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)


def crop_of(name, pick, shape):
    """Ô cắt (x0, y0, cạnh) đã đưa cho model, theo ảnh gốc."""
    x0, y0 = M[name].get("head", (0, 0))
    if pick == "a":
        return x0, y0, M[name].get("crop", 256)
    h, w = shape[0] // 2, shape[1] // 2
    return min(max(x0 - 64, 0), w - 384), min(max(y0 - 64, 0), h - 384), 384


def register(S2, path, crop, anchor, sharp=True):
    """Đưa bản model vẽ về toạ độ bản gốc đã phóng 2 lần: thử nhiều độ phóng, lấy chỗ vùng mắt-mũi khớp nhất.
    Trả về (ảnh cùng cỡ S2, (độ phóng của model so với bản gốc, điểm khớp 0..1))."""
    x0, y0, c = crop
    ax0, ay0, ax1, ay1 = (2 * t for t in anchor)
    tpl = grey(S2[ay0:ay1, ax0:ax1])
    v = cv2.imread(str(path))
    best = (-1.0, 1.0, (0, 0))
    for z in np.geomspace(0.6, 1.7, 43):
        k = 2 * c / v.shape[0] / z
        vz = cv2.resize(grey(v), None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        if vz.shape[0] <= tpl.shape[0] or vz.shape[1] <= tpl.shape[1]:
            continue
        _, score, _, loc = cv2.minMaxLoc(cv2.matchTemplate(vz, tpl, cv2.TM_CCOEFF_NORMED))
        if score > best[0]:
            best = (score, z, loc)
    score, z, (lx, ly) = best
    k = 2 * c / v.shape[0] / z
    big = up4(path) if sharp else v                                  # làm nét như bản gốc rồi mới thu về đúng cỡ
    vz = cv2.resize(big, (round(v.shape[1] * k), round(v.shape[0] * k)), interpolation=cv2.INTER_AREA)
    out = np.zeros_like(S2)
    out[:] = np.median(vz.reshape(-1, 3), axis=0)
    ox, oy = ax0 - lx, ay0 - ly
    sx0, sy0 = max(-ox, 0), max(-oy, 0)
    dx0, dy0 = max(ox, 0), max(oy, 0)
    w, h = min(vz.shape[1] - sx0, S2.shape[1] - dx0), min(vz.shape[0] - sy0, S2.shape[0] - dy0)
    out[dy0:dy0 + h, dx0:dx0 + w] = vz[sy0:sy0 + h, sx0:sx0 + w]
    return out, (round(float(z), 2), round(float(score), 2))


def oval(shape, cx, cy, rx, ry):
    m = np.zeros(shape[:2], np.uint8)
    cv2.ellipse(m, (int(round(cx)), int(round(cy))), (int(round(rx)), int(round(ry))), 0, 0, 360, 1, -1)
    return m


def poly(shape, pts):
    m = np.zeros(shape[:2], np.uint8)
    cv2.fillPoly(m, [np.int32(np.round(np.float32(pts) * 8))], 1, shift=3)
    return m


def skin_of(im, win, guess=None):
    """Màu da trong vùng win: trung vị, lấy lại vài lần chỉ trên phần gần màu da."""
    px = im[win > 0].astype(np.float32)
    skin = np.median(px, axis=0) if guess is None else np.asarray(guess, np.float32)
    for _ in range(2):
        near = px[np.abs(px - skin).max(axis=1) < TOL * 1.3]
        if len(near) > 50:
            skin = np.median(near, axis=0)
    return skin


def inked(im, skin):
    """Nét vẽ của cái miệng: mực, môi đỏ hơn da, răng trắng. Bóng xám trên da (dưới mũi, dưới môi) không tính."""
    f = im.astype(np.float32)
    lum = f @ np.float32([0.114, 0.587, 0.299])
    kind = (lum < 120) | (f[..., 2] - f[..., 1] > skin[2] - skin[1] + 22) | (f.min(axis=2) > 232)
    return (np.abs(f - skin).max(axis=2) > TOL) & kind


def mouth(im, where, skin=None):
    """Cái miệng trong elip where = (tâm x, tâm y, bán kính x, bán kính y): mảng nét lớn nhất nằm trọn trong elip, cùng
    các mảng nằm trong hoặc ngay dưới nó (răng, nét môi dưới). Mảng chạm mép elip là đường viền mặt, cằm, mũi nên bỏ; mảng
    nằm lệch hẳn sang bên hay ở phía trên (nét nhân trung) là nét khác của mặt. skin: màu da ước chừng (mặc định lấy trung vị trong elip).
    Trả về (mặt nạ, màu da quanh đó)."""
    cx, cy, rx, ry = where
    win = oval(im.shape, cx, cy, rx, ry)
    skin = skin_of(im, win, skin)
    n, lab, st, cen = cv2.connectedComponentsWithStats((inked(im, skin) & (win > 0)).astype(np.uint8), connectivity=8)
    rim = (win > 0) & (cv2.erode(win, np.ones((3, 3), np.uint8)) == 0)
    cut = set(np.unique(lab[rim]).tolist())
    ok = [i for i in range(1, n) if i not in cut and st[i, cv2.CC_STAT_AREA] >= 8]
    if not ok:
        return np.zeros(im.shape[:2], bool), skin
    big = max(ok, key=lambda i: st[i, cv2.CC_STAT_AREA])
    x0, w, top = st[big, cv2.CC_STAT_LEFT], st[big, cv2.CC_STAT_WIDTH], st[big, cv2.CC_STAT_TOP]
    keep = [i for i in ok if x0 - 0.15 * w <= cen[i][0] <= x0 + 1.15 * w and cen[i][1] > top]
    return np.isin(lab, keep), skin


def sprite(im, mask, skin_from, skin_to, hang="mid"):
    """Cắt cái miệng thành một miếng rời (BGR đã chỉnh về màu da của bản gốc, độ đậm 0..1), kèm một viền da mỏng.
    Điểm neo: giữa mép trên của môi trên (hang="mid") hoặc góc trên-phải (hang="right")."""
    ys, xs = np.where(mask)
    x0, x1, y0, y1 = xs.min() - 6, xs.max() + 7, ys.min() - 6, ys.max() + 7
    soft = cv2.GaussianBlur(cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))).astype(np.float32), (0, 0), 1.0)
    near = cv2.dilate(mask.astype(np.uint8), np.ones((3, 3), np.uint8))[y0:y1, x0:x1, None] > 0
    rgb = np.clip(im[y0:y1, x0:x1].astype(np.float32) + (skin_to - skin_from), 0, 255)
    rgb = np.where(mask[y0:y1, x0:x1, None], rgb, np.minimum(rgb, np.float32(skin_to)))      # quanh nét: không sáng hơn da
    rgb = np.where(near, rgb, np.float32(skin_to))                                           # xa nét: da phẳng
    return rgb, soft[y0:y1, x0:x1], ((xs.max() if hang == "right" else (xs.min() + xs.max()) / 2) - x0, ys.min() - y0)


def tint(spr, to):
    """Đổi phần môi đỏ của miếng miệng sang màu to (BGR), giữ đậm nhạt; mực đen và răng trắng giữ nguyên."""
    rgb, a, hook = spr
    lum = rgb @ np.float32([0.114, 0.587, 0.299])
    red = np.clip(((rgb[..., 2] - rgb[..., 1]) / np.maximum(rgb[..., 2], 30.0) - 0.3) / 0.15, 0, 1)
    mid = np.median(lum[(red > 0.8) & (lum > 40)])
    new = np.float32(to) * np.minimum(lum / mid, 1.15)[..., None]
    return rgb * (1 - red[..., None]) + new * red[..., None], a, hook


def scaled(spr, k):
    rgb, a, (hx, hy) = spr
    return (cv2.resize(rgb, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), (hx * k, hy * k))


def wipe(im, mask, skin, grow=11, soft=1.5):
    """Xoá cái miệng cũ: tô màu da lên nó."""
    if grow:
        mask = cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (grow, grow)))
    e = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), soft)[..., None]
    return im.astype(np.float32) * (1 - e) + skin * e


def place(face, spr, at, sx=1.0, sy=1.0):
    """Đặt miếng miệng lên mặt, điểm neo của nó trùng at = (x, y); sx, sy: co giãn ngang, dọc quanh điểm neo."""
    rgb, a, (ax, ay) = spr
    w, h = max(int(round(rgb.shape[1] * sx)), 2), max(int(round(rgb.shape[0] * sy)), 2)
    rgb = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_AREA)
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)[..., None]
    x0, y0 = int(round(at[0] - ax * sx)), int(round(at[1] - ay * sy))
    out = face.copy()
    under = out[y0:y0 + h, x0:x0 + w]
    lum = np.float32([0.114, 0.587, 0.299])
    a = a * ~((under @ lum < 120) & (rgb @ lum > under @ lum))[..., None]      # không tô màu sáng đè lên nét mực của bản gốc
    out[y0:y0 + h, x0:x0 + w] = under * (1 - a) + rgb * a
    hit = np.zeros(face.shape[:2], bool)
    hit[y0:y0 + h, x0:x0 + w] = a[..., 0] > 0.5
    return out, hit


def fit(face, spr, at, skin, sy=1.0):
    """Đặt miệng sao cho không đè lên nét nào khác của mặt (cằm, viền má): thu nhỏ dần tới khi lọt."""
    other = cv2.dilate((np.abs(face - skin).max(axis=2) > TOL).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    for s in (1.0, 0.92, 0.85, 0.78, 0.72, 0.66, 0.6):
        out, hit = place(face, spr, at, s, s * sy)
        if (hit & other).sum() < 12:
            break
    return out, s


def blend(cfg, S, V):
    """Cách ghép thứ hai, cho mặt có râu (miệng lẫn trong râu, không tách riêng được) hoặc khi cách tách miệng không ăn:
    lấy nguyên vùng miệng-cằm của bản model vẽ trong elip blend = (tâm x, tâm y, bán kính x, bán kính y), mép hoà dần ra
    ngoài (feather). Khẩu hình hé chỉ làm khi có gap, và chỉ hợp với mặt có râu (râu che đường viền hàm): bản mở miệng
    với môi dưới kéo lên che bớt khoang miệng: mảng jaw = (tâm x, tâm y, bán kính x, bán kính y) nằm dưới mép trên môi
    dưới (gap = y) dời lên (1 - half) lần độ mở miệng (từ lip = y mép dưới môi trên tới gap); mép trên của mảng là nét
    môi (sắc), hai bên và phía dưới hoà dần. Không có gap thì chỉ có hai khẩu hình (khép, mở): lúc dựng, miệng khép mở
    theo từng tiếng. Trả về (khép, hé hoặc None, mở)."""
    cx, cy, rx, ry = (2 * t for t in cfg["blend"])
    m = cv2.GaussianBlur(oval(S.shape, cx, cy, rx, ry).astype(np.float32), (0, 0), cfg.get("feather", 2.5))[..., None]
    base = S.astype(np.float32)
    other = base * (1 - m) + V.astype(np.float32) * m
    shut, wide = (base, other) if cfg["kind"] == "open" else (other, base)
    if "gap" not in cfg:
        return shut, None, wide
    lip, gap = 2 * cfg["lip"], 2 * cfg["gap"]
    jx, jy, jrx, jry = (2 * t for t in cfg["jaw"]) if "jaw" in cfg else (cx, gap + 0.45 * (cy + ry - gap), 0.8 * rx, 0.6 * (cy + ry - gap))
    d = int(round((gap - lip) * (1 - cfg.get("half", 0.5))))
    jm = oval(S.shape, jx, jy, jrx, jry).astype(np.float32)
    jm[:int(gap)] = 0
    soft = cv2.GaussianBlur(jm, (0, 0), cfg.get("jaw_feather", 3.0))
    soft[:int(gap)] = 0                                                  # mép trên: nét môi dưới, không hoà
    soft = cv2.GaussianBlur(soft, (0, 0), 0.7)[..., None]
    half = wide.copy()
    half[:-d] = wide[:-d] * (1 - soft[d:]) + wide[d:] * soft[d:]
    return shut, half, wide


def turn(cfg, S, A, part):
    """Nắn hàm dưới một phần part (0..1) của độ mở tối đa. S: hình (đã phóng 2 lần), A: độ đậm 0..1. Trả về (hình, độ đậm).

    Hai kiểu: turn (độ) xoay cả hàm dưới quanh khoé miệng, cho mặt nhìn nghiêng có khe miệng chạy ra tới mép mặt; drop
    (px ảnh gốc) hạ môi dưới xuống, nhiều nhất ở giữa và bằng 0 ở hai khoé miệng, cho cái miệng nằm trọn trong mặt (hoặc
    trong râu). Mỗi điểm của hình mới lấy màu từ đúng một điểm của hình cũ (không pha hai hình vào nhau), nên nét mực vẫn
    sắc; chỗ đứt duy nhất là dọc khe miệng, ở đó khi há ra lộ khoang miệng màu ink."""
    jaw = np.float32([(2 * x, 2 * y) for x, y in cfg["jaw"]])
    line = [(2 * x, 2 * y) for x, y in cfg["line"]]
    m = 48                                                             # chỉ tính trong một ô quanh vùng hàm
    x0, y0 = max(int(jaw[:, 0].min()) - m, 0), max(int(jaw[:, 1].min()) - m, 0)
    x1, y1 = min(int(jaw[:, 0].max()) + m, S.shape[1]), min(int(jaw[:, 1].max()) + m, S.shape[0])
    s_, a_ = S[y0:y1, x0:x1].astype(np.float32), A[y0:y1, x0:x1].astype(np.float32)
    h, w = s_.shape[:2]
    jaw -= (x0, y0)
    line = [(x - x0, y - y0) for x, y in line]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    soft = cv2.GaussianBlur(poly(s_.shape, jaw).astype(np.float32), (0, 0), 2 * cfg.get("feather", 2.5))
    if "turn" in cfg:
        px, py = 2 * cfg["pivot"][0] - x0, 2 * cfg["pivot"][1] - y0
        face = 1.0 if line[-1][0] > px else -1.0                     # mặt quay sang phải (+1) hay trái (-1)
        th = np.radians(cfg["turn"] * part) * face
        c, s = np.cos(th), np.sin(th)
        dx, dy = xx - px, yy - py
        # phía sau khoé miệng (má): độ xoay giảm dần về 0 khi tới ngang khoé miệng, để má không bị xé
        back = np.degrees(np.arctan2(dy, -face * dx))                # 0 = ngang khoé miệng về phía sau, 90 = thẳng xuống
        fade = np.where(face * dx >= 0, 1.0, np.clip(back / 60.0, 0, 1))
        wt = soft * fade * fade * (3 - 2 * fade)
        qx = xx + wt * (px + c * dx + s * dy - xx)                    # điểm nguồn: xoay ngược lại
        qy = yy + wt * (py - s * dx + c * dy - yy)
        ends = [(px - face * 4000, py)] + line + [(line[-1][0], line[-1][1] + 4000), (px - face * 4000, py + 4000)]
    else:
        (ax, ay), (bx, by) = line[0], line[-1]
        t = np.clip((xx - ax) / (bx - ax), 0, 1)
        wt = soft if cfg.get("even") else soft * 4 * t * (1 - t)       # 0 ở hai khoé miệng, 1 ở giữa (even: dời đều cả hàm)
        qx, qy = xx, yy - wt * 2 * cfg["drop"] * part
        far = 4000 if bx > ax else -4000
        ends = [(ax - far, ay)] + line + [(bx + far, by), (bx + far, by + 4000), (ax - far, ay + 4000)]
    qx, qy = qx.astype(np.float32), qy.astype(np.float32)
    # hàm dưới = phía dưới khe miệng; khoảng cách có dấu tới khe miệng tính trên lưới mịn gấp 4 cho mép khe khỏi răng cưa
    under = np.zeros((4 * h, 4 * w), np.uint8)
    cv2.fillPoly(under, [np.int32(np.round((np.float32(ends) * 4 + 1.5) * 8))], 1, shift=3)
    sd = cv2.distanceTransform(under, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - under, cv2.DIST_L2, 5)
    sd = cv2.resize(sd, (w, h), interpolation=cv2.INTER_AREA) / 4
    a = np.clip(0.5 + cv2.remap(sd, qx, qy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) / 1.2, 0, 1)   # điểm nguồn thuộc hàm dưới
    b = np.clip(0.5 + sd / 1.2, 0, 1)                                                                           # điểm đích nằm dưới khe miệng
    moved = cv2.remap(s_, qx, qy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    moved_a = cv2.remap(a_, qx, qy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    gap = (b * np.clip(wt * 50, 0, 1))[..., None]                    # khe hở: dưới khe miệng mà điểm nguồn lại ở phía trên
    rest = s_ * (1 - gap) + np.float32(cfg.get("ink", (22, 16, 18))) * gap
    out, alpha = S.astype(np.float32), A.astype(np.float32).copy()
    out[y0:y1, x0:x1] = np.clip(moved * a[..., None] + rest * (1 - a[..., None]), 0, 255)
    alpha[y0:y1, x0:x1] = np.clip(moved_a * a + a_ * (1 - a), 0, 1)
    return out, alpha


def below(shape, pts, soft=1.2):
    """1 ở phía dưới đường gãy khúc pts (kéo dài ngang ra hai phía), 0 ở phía trên, mép mềm; tính trên lưới mịn gấp 4."""
    h, w = shape
    pts = sorted(pts)
    ends = [(-4000, pts[0][1])] + pts + [(4000, pts[-1][1]), (4000, 8000), (-4000, 8000)]
    m = np.zeros((4 * h, 4 * w), np.uint8)
    cv2.fillPoly(m, [np.int32(np.round((np.float32(ends) * 4 + 1.5) * 8))], 1, shift=3)
    sd = cv2.distanceTransform(m, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
    return np.clip(0.5 + cv2.resize(sd, (w, h), interpolation=cv2.INTER_AREA) / 4 / soft, 0, 1)


def lift(cfg, S, A, part):
    """Dời mảng môi dưới (và hàm) theo chiều dọc, một phần part (0..1) của cả quãng. S: hình (đã phóng 2 lần), A: độ đậm
    0..1. Trả về (hình, độ đậm). Xem bảng M.

    Bản gốc há miệng (có seam): nâng lên cho tới khi môi dưới chạm môi trên; môi trên che lên trên. Bản gốc khép miệng
    (có open): hạ xuống, khe hở lộ ra là khoang miệng (tô màu fill, thêm hàm răng trên nếu có teeth); cằm đè lên cổ áo.
    Mỗi điểm của mảng được dời lấy màu từ đúng một điểm của hình cũ, cùng cột."""
    c = cfg["lift"]
    two = lambda pts: [(2 * x, 2 * y) for x, y in pts]
    down = "open" in c                                                             # hạ hàm (bản gốc khép miệng)
    line = sorted(two(c["line"]))
    seam = line if down else sorted(two(c["seam"]))
    floor = sorted(two(c["floor"])) if "floor" in c else None
    most = 2 * max(d for _, d in c["open"]) if down else max(y for _, y in line) - min(y for _, y in seam)   # quãng dời lớn nhất
    xs = [x for x, _ in line[1:-1] + seam[1:-1]] + [2 * x for x, _ in c.get("jaw", [])]   # cả quãng hàm còn dời, kẻo cắt ngang nó
    ys = [y for _, y in line + seam + (floor or [])]
    m = 40
    x0, x1 = max(int(min(xs)) - m, 0), min(int(max(xs)) + m, S.shape[1])
    y0 = max(int(min(ys) - m), 0)
    y1 = min(int(max(ys) + most + 2 * (c.get("keep", 0) + c.get("fade", 9)) + m), S.shape[0])
    s_, a_ = S[y0:y1, x0:x1].astype(np.float32), A[y0:y1, x0:x1].astype(np.float32)
    h, w = s_.shape[:2]
    loc = lambda pts: [(x - x0, y - y0) for x, y in pts]
    for pg in c.get("ink", ()) if part > 0 else ():                                   # đốm sáng trong nét miệng: tô kín trước khi dời
        k = cv2.GaussianBlur(poly((h, w), loc(two(pg))).astype(np.float32), (0, 0), 0.7)[..., None]
        s_ = s_ * (1 - k) + np.float32(c.get("fill", (22, 16, 18))) * k
    line, seam = loc(line), loc(seam)
    col = np.arange(w, dtype=np.float32)
    at = lambda pts: np.interp(col, [x for x, _ in pts], [y for _, y in pts]).astype(np.float32)
    span = lambda pts: np.interp(col + x0, [2 * x for x, _ in pts], [2 * d for _, d in pts]).astype(np.float32)
    if down:
        rise = -span(c["open"])                                                       # âm: đi xuống
    else:
        rise = np.maximum(at(line) - at(seam) + 0.4, 0.0)                             # môi dưới: lên tới sát mép môi trên
        rise[rise < 0.5] = 0.0
    jaw = (-1 if down else 1) * span(c["jaw"]) if "jaw" in c else 0 * col
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = (yy - (at(line) - part * rise)[None]) / 2                                     # dưới nét môi (sau khi nâng) bao nhiêu px gốc
    keep = np.clip(1 - (t - c.get("keep", 0)) / c.get("fade", 9), 0, 1)
    move = part * (jaw[None] + (rise - jaw)[None] * keep)                             # dời bao nhiêu (px đã phóng), dương là đi lên
    if "sink" in c:                                                                   # dưới hàm không cắt: giãn dần cho tới chỗ đứng yên
        low_y = at(loc(sorted(two(c["sink"]))))[None]                                  # mép dưới của hàm, trước khi dời
        far, ebb = part * jaw[None], 2.0 * c.get("ebb", 12)
        ease = np.clip(1 - (yy - (low_y - far)) / np.maximum(ebb + far, 1.0), 0, 1)
        move = np.where(yy > low_y - far, far * ease, move)
    qy = yy + move
    piece = below((h, w), line)                                                       # mảng được nâng: dưới nét môi dưới...
    if floor is not None:
        piece = piece * (1 - below((h, w), loc(floor)))                               # ...và trên mép dưới của hàm
    up = 1 - below((h, w), seam)                                                      # môi trên, má: đứng yên, che lên trên
    re = lambda im, how: cv2.remap(im, xx, qy, how, borderMode=cv2.BORDER_REPLICATE)
    got = re(piece, cv2.INTER_LINEAR)                                                 # điểm nguồn thuộc mảng được nâng
    # chỗ mảng ấy bỏ lại; nơi gần như không dời (má, sau khoé miệng) thì không có chỗ trống nào, kẻo thành một vệt mờ
    gone = np.clip(piece - got, 0, 1) * np.clip((np.abs(move) - 0.6) / 0.8, 0, 1)
    neck = cv2.GaussianBlur(poly((h, w), loc(two(c["neck"]))).astype(np.float32), (0, 0), 0.7) if "neck" in c else 0 * got
    fill = np.float32(c.get("fill", (22, 16, 18)))
    src = s_
    if part >= 1 and "erase" in c:                                                    # nét lẻ của mép miệng há, khép rồi thì thừa
        for pg in c["erase"]:
            k = cv2.GaussianBlur(poly((h, w), loc(two(pg))).astype(np.float32), (0, 0), 0.7)[..., None]
            src = src * (1 - k) + fill * k
    mv, ma = re(src, cv2.INTER_CUBIC), re(a_, cv2.INTER_LINEAR)
    # trong vùng mảng ấy quét qua (từ mép môi trên xuống mép dưới của hàm): nó thay hẳn chỗ cũ, kể cả chỗ nó trong suốt
    # (khoang miệng, mép môi phía xa không còn); ngoài vùng ấy (cằm hạ xuống đè lên cổ áo): chồng lên theo độ đậm của nó
    zone = 1 - up
    if floor is not None:
        zone = zone * (1 - below((h, w), loc(floor)))
    k = got * (zone + (1 - zone) * ma)
    low = mv * k[..., None] + (1 - k[..., None]) * (s_ * (1 - gone[..., None]) + fill * gone[..., None])
    low_a = ma * k + (1 - k) * (a_ * (1 - gone) + neck * gone)
    if "teeth" in c and part >= 0.75:                                                 # hàm răng trên: dải trắng ngay dưới nét môi trên
        ta, tb, thick = 2 * c["teeth"][0], 2 * c["teeth"][1], 2 * c["teeth"][2]
        top = at(line)[None] + 0.6
        band = np.clip(yy - top + 0.5, 0, 1) * np.clip(top + thick - yy + 0.5, 0, 1)
        ends = np.clip((xx + x0 - ta) / 2.0, 0, 1) * np.clip((tb - xx - x0) / 2.0, 0, 1)
        room = np.clip((-part * rise[None] - thick - 3.0) / 2.0, 0, 1)                # chỉ chỗ khe đủ cao: dưới răng còn khoang miệng
        tk = (band * ends * room * gone * neck)[..., None]
        low = low * (1 - tk) + np.float32(c.get("ivory", (238, 246, 250))) * tk
    out, alpha = S.astype(np.float32), A.astype(np.float32).copy()
    out[y0:y1, x0:x1] = np.clip(s_ * up[..., None] + low * (1 - up[..., None]), 0, 255)
    alpha[y0:y1, x0:x1] = np.clip(a_ * up + low_a * (1 - up), 0, 1)
    return out, alpha


def graft(cfg, S, alpha):
    """Miệng há to không khép lại bằng cách nâng hàm được: xoá miệng, đặt cái miệng khép của bản vẽ donor (ô box) vào tâm at, rồi
    nâng cằm lên up px. chin = (hết đứng yên, dời đủ, vẫn dời đủ, lại đứng yên) theo chiều dọc; across: như thế theo chiều ngang."""
    c = cfg["graft"]
    old = poly(S.shape, [(2 * x, 2 * y) for x, y in c["old"]]) > 0
    f, lum = S.astype(np.float32), S.astype(np.float32) @ np.float32([0.114, 0.587, 0.299])
    skin = np.median(f[2 * 262:2 * 300, 2 * 424:2 * 432][lum[2 * 262:2 * 300, 2 * 424:2 * 432] > 170], axis=0)
    face = old
    clean = wipe(S, face, skin, grow=0, soft=0.8)
    D = load2x(SRC / CH[c["donor"]][0])
    x0, y0, x1, y1 = (2 * t for t in c["box"])
    piece = D[y0:y1, x0:x1].astype(np.float32)
    tone = np.median(piece[(piece @ np.float32([0.114, 0.587, 0.299])) > 170], axis=0)
    mask = np.zeros(D.shape[:2], bool)
    mask[y0:y1, x0:x1] = np.abs(piece - tone).max(axis=2) > 24
    shut, _ = place(clean, sprite(D, mask, tone, skin), (2 * c["at"][0], 2 * (c["at"][1] - (y1 - y0) / 4)))
    ys, xs = np.where(face)
    half, _ = place(clean, sprite(S, face, skin, skin), ((xs.min() + xs.max()) / 2, ys.min()), 0.94, 0.5)
    yy, xx = np.mgrid[0:S.shape[0], 0:S.shape[1]].astype(np.float32) / 2
    ease = lambda v, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
    (a, b, d, e), (l, m, n, r) = c["chin"], c["across"]
    w = ease(yy, a, b) * (1 - ease(yy, d, e)) * ease(xx, l, m) * (1 - ease(xx, n, r))
    lifted = lambda im, k: cv2.remap(im, 2 * xx, 2 * (yy + k * c["up"] * w), cv2.INTER_CUBIC)
    return [np.dstack([np.clip(im, 0, 255), alpha * 255.0]).astype(np.uint8) for im in (lifted(shut, 1.0), lifted(half, 0.5), f)]


def swap(cfg, S, alpha, box):
    """Chép miệng từ hình cắt khác có khuôn mặt cùng cỡ, cùng góc. swap[khẩu hình] = (hình cho, đa giác quanh miệng nó, độ dời), old = đa
    giác quanh miệng cũ cần xoá trước (bỏ trống khi hai khuôn mặt trùng khít); toạ độ đều theo điểm ảnh hình cắt."""
    c, (bx, by) = cfg["swap"], box[:2]
    clean = S.copy()
    if "old" in cfg:
        m = cv2.dilate((poly(S.shape, [(x + bx, y + by) for x, y in cfg["old"]]) > 0).astype(np.uint8), np.ones((3, 3), np.uint8))
        ink = cv2.dilate(((S.min(axis=2) < 110) & (cv2.dilate(m, np.ones((61, 61), np.uint8)) > 0)).astype(np.uint8), np.ones((5, 5), np.uint8))
        full = cv2.inpaint(np.clip(clean, 0, 255).astype(np.uint8), m | ink, 9, cv2.INPAINT_TELEA)      # nét mực gần đó không được lem vào
        soft = cv2.GaussianBlur(full, (0, 0), 5)
        clean[m > 0] = soft[m > 0]
    if "black" in cfg:                                                             # miệng nằm trong râu đen: tô kín miệng cũ rồi mới chép
        clean = clean.astype(np.float32)
        k = cv2.GaussianBlur(poly(S.shape, [(x + bx, y + by) for x, y in cfg["black"]]).astype(np.float32).reshape(S.shape[:2]), (0, 0), 0.7)[..., None]
        clean = clean * (1 - k) + 1.0 * k
    out = []
    for key in ("shut", "half", "open"):
        im = (S if key not in c else clean).astype(np.float32)
        if key in c and isinstance(c[key], list):                                  # vẽ bằng nét: (các điểm, độ dày) là nét, dãy điểm là mảng đen
            im = np.dstack([im, np.full(im.shape[:2], 255, np.float32)])
            for g in c[key]:
                if isinstance(g, tuple):
                    stroke(im, [(x + bx, y + by) for x, y in g[0]], g[1], True)
                else:
                    paint(im, [(x + bx, y + by) for x, y in g], (6, 6, 8))
            im = im[..., :3]
        elif key in c:
            donor, pts, (dx, dy) = c[key]
            D = cv2.imread(str(OUT / "ch" / f"{donor}.png"), cv2.IMREAD_UNCHANGED)[..., :3].astype(np.float32)
            dx, dy = dx + bx, dy + by
            D = cv2.warpAffine(D, np.float32([[1, 0, dx], [0, 1, dy]]), (S.shape[1], S.shape[0]))
            a = np.zeros(S.shape[:2], np.float32)
            cv2.fillPoly(a, [np.int32([(x + dx, y + dy) for x, y in pts])], 1.0)
            ring = (cv2.dilate(a, np.ones((9, 9))) > 0) & (a == 0) & (D.min(axis=2) > 120) & (im.min(axis=2) > 120)
            D = D * np.clip(np.median(im[ring], axis=0) / np.median(D[ring], axis=0), 0.85, 1.15)         # màu da hai bản vẽ lệch nhau chút ít
            if donor == "ermyn_hide":                                                                  # môi vẽ cam hơn hai bản kia: đưa về hồng đỏ
                D[..., 1] *= 1 - 0.20 * np.clip((D[..., 2] - D[..., 1] - 55) / 25, 0, 1)
            a = cv2.GaussianBlur(a, (0, 0), 1.6)[..., None]
            im = im * (1 - a) + D * a
        out.append(np.dstack([np.clip(im, 0, 255), alpha * 255.0]).astype(np.uint8))
    return out


def bearded(c, base, lip):
    """Miệng gào giữa bộ râu bạc: phần miệng nằm dưới đường môi lip được phủ bằng râu, kèm môi dưới và vài sợi râu.
    lip: các điểm của đường môi dưới (px của hình cắt), từ khoé này sang khoé kia."""
    im = base.astype(np.float32).copy()
    x0, x1 = lip[0][0], lip[-1][0]
    low = [(x, y) for x, y in c["mouth"]]
    paint(im, lip + low, c["beard"])
    d = c["thick"]
    mid = [(x, y + d * np.sin(np.pi * (i + 0.5) / len(lip)) ** 0.7) for i, (x, y) in enumerate(lip)]
    paint(im, lip + mid[::-1], c["lip"])
    stroke(im, mid[1:-1], 4, True)
    stroke(im, lip, c.get("ink", 8), True)
    for x, y, n in c["hairs"]:
        top = np.interp(x, [q[0] for q in lip], [q[1] for q in lip]) + d + 12
        if y > top:
            stroke(im, [(x + 7, y), (x + 2, y + n / 2), (x - 9, y + n)], 4, True)
    return im.clip(0, 255).astype(np.uint8)


def layered(base, layers):
    """Miệng nhỏ vẽ đè bằng tay: lần lượt các mảng (màu, đa giác) và nét mực (bề dày, các điểm), px của hình cắt."""
    im = base.astype(np.float32).copy()
    for how, pts in layers:
        if isinstance(how, tuple):
            paint(im, pts, how)
        else:
            stroke(im, pts, how, True)
    return im.clip(0, 255).astype(np.uint8)


def build(name, cfg, S2, base, box, src):
    """Trả về (ba khẩu hình BGRA trên cả khổ giấy theo thứ tự khép, hé, mở; ghi chú; các bản model vẽ đã so khớp)."""
    if "bearded" in cfg or "layers" in cfg:
        out = []
        make = (lambda k: bearded(cfg["bearded"], base, cfg["bearded"][k])) if "bearded" in cfg else (lambda k: layered(base, cfg["layers"][k]))
        for im in (make("shut"), make("half"), base):
            full = np.zeros((*S2.shape[:2], 4), np.uint8)
            full[box[1]:box[3], box[0]:box[2]] = im
            out.append(full)
        return out, "phủ râu lên miệng gào", {}
    x0, y0, x1, y1 = box
    alpha = np.zeros(S2.shape[:2], np.float32)
    alpha[y0:y1, x0:x1] = base[..., 3] / 255.0
    S = S2.copy()
    S[y0:y1, x0:x1] = base[..., :3]                                  # màu lấy từ hình cắt đã xử lý, để ngoài miệng không đổi gì
    if "swap" in cfg:
        return swap(cfg, S, alpha, box), "chép miệng của bản vẽ khác", {}
    if "graft" in cfg:
        return graft(cfg, S, alpha), f"ghép miệng khép của {cfg['graft']['donor']}", {}
    if "turn" in cfg or "drop" in cfg or "lift" in cfg:              # nắn hàm dưới trên chính bản gốc
        warp = lift if "lift" in cfg else turn
        far, mid = warp(cfg, S, alpha, 1.0), warp(cfg, S, alpha, cfg.get("half", 0.5))
        same = (S.astype(np.float32), alpha)
        if "wider" in cfg:
            mid, same = same, lift({"lift": cfg["wider"]}, S, alpha, 1.0)
        trio = (same, mid, far) if cfg["kind"] == "open" else (far, mid, same)
        rgba = [np.dstack([im, al * 255.0]).astype(np.uint8) for im, al in trio]
        how = ("hạ hàm cho miệng mở" if "open" in cfg["lift"] else "nâng hàm cho miệng khép hẳn") if "lift" in cfg else \
            f"xoay hàm {cfg['turn']} độ" if "turn" in cfg else f"hạ môi dưới {cfg['drop']} px"
        return rgba, how, {}
    if "borrow" in cfg:                                              # mượn miệng của một bản vẽ khác: ô cắt quanh đầu nó
        donor, (bx, by) = cfg["borrow"]
        f = src / f"{name}__{cfg['kind']}_a.png"
        if not f.exists():
            cv2.imwrite(str(f), cv2.imread(str(SRC / CH[donor][0]))[by:by + 256, bx:bx + 256])
    drawn = {}
    for p in "ab":
        f = next((q for q in (src / f"{name}__{cfg['kind']}_{p}{e}" for e in (".png", ".jpg")) if q.exists()), None)
        if f is not None:
            drawn[p] = register(S2, f, crop_of(name, p, S2.shape), cfg["anchor"], sharp=p == cfg["pick"])
    if cfg["pick"] not in drawn:
        return None, "chưa có ảnh model vẽ", drawn
    V, how = drawn[cfg["pick"]]
    if "blend" in cfg:
        shut, half, wide = blend(cfg, S, V)
        if cfg.get("half") == "squash":                              # khẩu hình hé: cái miệng mở của bản gốc ép dẹt một nửa
            old, skin = mouth(S, tuple(2 * t for t in cfg["patch"]))
            if old.any():
                ys, xs = np.where(old)
                half, _ = place(wipe(S, old, skin), sprite(S, old, skin, skin), ((xs.min() + xs.max()) / 2, ys.min()), 1.0, 0.5)
        rgba = [None if im is None else np.dstack([np.clip(im, 0, 255), alpha * 255.0]).astype(np.uint8) for im in (shut, half, wide)]
        return rgba, f"bản {cfg['pick']} phóng/khớp {how}, ghép cả vùng miệng" + ("" if rgba[1] is not None else ", hai khẩu hình"), drawn
    cx, cy, rx, ry = (2 * t for t in cfg["patch"])
    if "take" in cfg:                                                # mặt nghiêng: vùng miệng khoanh tay
        zone = poly(S.shape, cfg["wipe"])
        skin = skin_of(S, zone)
        clean = wipe(S, zone, skin, grow=0, soft=0.7)
        zone = poly(S.shape, cfg["take"])
        tone = skin_of(V, cv2.dilate(zone, np.ones((15, 15), np.uint8)), skin)
        old, new, at = None, inked(V, tone) & (zone > 0), cfg["at"]
    else:
        kx, ky = cfg.get("reach", (1.5, 2.3) if cfg["kind"] == "open" else (1.3, 1.0))
        mx, my = cfg.get("seek", (0.0, 0.0))
        old, skin = mouth(S, (cx, cy, rx, ry))
        new, tone = mouth(V, (cx + mx * rx, cy + my * ry + (ky - 1) * ry * (0.75 if cfg["kind"] == "open" else 0), rx * kx, ry * ky), skin)
        if not old.any():
            return None, "không tách được miệng của bản gốc", drawn
        ys, xs = np.where(old)
        at = ((xs.min() + xs.max()) / 2, ys.min() + cfg.get("drop", 0.0) * 2 * ry)
        clean = wipe(S, old, skin)
    if not new.any():
        return None, "không tách được miệng của bản model vẽ", drawn
    theirs = sprite(V, new, tone, skin, "right" if old is None else "mid")
    if "tint" in cfg:
        theirs = tint(theirs, cfg["tint"])
    if cfg.get("size", 1.0) != 1.0:
        theirs = scaled(theirs, cfg["size"])
    if old is None:
        s = 1.0
        other, _ = place(clean, theirs, at)
    else:
        other, s = fit(clean, theirs, at, skin)
    if cfg["kind"] == "open":
        half, _ = place(clean, theirs, at, s, s * 0.5)
    else:
        half, _ = place(clean, sprite(S, old, skin, skin), at, 1.0, 0.5)
    full = S.astype(np.float32)
    shut, wide = (full, other) if cfg["kind"] == "open" else (other, full)
    rgba = [np.dstack([np.clip(im, 0, 255), alpha * 255.0]).astype(np.uint8) for im in (shut, half, wide)]
    return rgba, f"bản {cfg['pick']} phóng/khớp {how}, miệng thu {s}", drawn


def grid(name, src, out, r=90, k=6):
    """Vùng miệng phóng to kèm lưới toạ độ (theo hình đã phóng 2 lần): bản gốc | bản model vẽ đã so khớp."""
    cfg = M[name]
    S2 = load2x(SRC / CH[name][0])
    f = next(q for q in (src / f"{name}__{cfg['kind']}_{cfg['pick']}{e}" for e in (".png", ".jpg")) if q.exists())
    V, _ = register(S2, f, crop_of(name, cfg["pick"], S2.shape), cfg["anchor"])
    cx, cy = 2 * cfg["patch"][0], 2 * cfg["patch"][1]
    tiles = []
    for im in (S2, V):
        c = cv2.resize(im[cy - r:cy + r, cx - r:cx + r], None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        for g in range((cx - r) // 20 * 20 + 20, cx + r, 20):
            x = (g - cx + r) * k
            cv2.line(c, (x, 0), (x, c.shape[0]), (255, 0, 255) if g % 100 == 0 else (255, 200, 255), 1)
            cv2.putText(c, str(g), (x + 2, 12), 0, 0.4, (160, 0, 160), 1)
        for g in range((cy - r) // 20 * 20 + 20, cy + r, 20):
            y = (g - cy + r) * k
            cv2.line(c, (0, y), (c.shape[1], y), (255, 0, 255) if g % 100 == 0 else (255, 200, 255), 1)
            cv2.putText(c, str(g), (2, y - 2), 0, 0.4, (160, 0, 160), 1)
        tiles.append(c)
    cv2.imwrite(str(out), np.hstack(tiles))


def main():
    src = Path(sys.argv[sys.argv.index("--src") + 1]) if "--src" in sys.argv else MOUTHS
    if "--grid" in sys.argv:
        i = sys.argv.index("--grid")
        return grid(sys.argv[i + 1], src, sys.argv[i + 2])
    sheet = Path(sys.argv[sys.argv.index("--sheet") + 1]) if "--sheet" in sys.argv else None
    boxes = json.loads((OUT / "ch" / "boxes.json").read_text())
    rows = []
    only = [a for a in sys.argv[1:] if a in M]
    for name, cfg in M.items():
        if only and name not in only:
            continue
        cfg.setdefault("patch", cfg.get("blend") or (*cfg.get("pivot", (0, 0)), 20, 20))
        S2 = load2x(SRC / CH[name][0])
        x0, y0, x1, y1 = boxes[name]
        base = cv2.imread(str(OUT / "ch" / f"{name}.png"), cv2.IMREAD_UNCHANGED)
        rgba, note, drawn = build(name, cfg, S2, base, boxes[name], src)
        print(name, note, {p: d[1] for p, d in drawn.items()})
        if rgba is None:
            continue
        shut, half, wide = rgba
        for key, im in (("shut", shut), ("half", half), ("open", wide)):
            if "wider" in cfg or key != ("open" if cfg["kind"] == "shut" else "shut"):   # khẩu hình còn lại chính là bản gốc
                if im is None:
                    (OUT / "ch" / f"{name}__{key}.png").unlink(missing_ok=True)
                else:
                    cv2.imwrite(str(OUT / "ch" / f"{name}__{key}.png"), retouch(f"{name}__{key}", im[y0:y1, x0:x1], boxes[name])[0])
        if half is None:
            half = wide
        if sheet:                                  # bảng kiểm tra: model vẽ a, b | khép, hé, mở (phóng to) | khép, hé, mở (cả đầu)
            cx, cy = int(2 * cfg["patch"][0]), int(2 * cfg["patch"][1])

            def win(im, r, side):
                im = np.ascontiguousarray(im[max(cy - r, 0):cy + r, max(cx - r, 0):cx + r])
                if im.shape[2] == 4:
                    a = im[..., 3:] / 255.0
                    im = im[..., :3] * a + np.array([96, 158, 150], np.float32) * (1 - a)
                return cv2.resize(im.astype(np.uint8), (side, side), interpolation=cv2.INTER_CUBIC)

            tiles = [win(drawn[p][0], 110, 330) if p in drawn else np.zeros((330, 330, 3), np.uint8) for p in "ab"]
            tiles += [win(im, 110, 330) for im in (shut, half, wide)] + [win(im, 230, 330) for im in (shut, half, wide)]
            cv2.putText(tiles[0], name, (4, 14), 0, 0.45, (0, 0, 200), 1)
            rows.append(np.hstack(tiles))
    if sheet and rows:
        cv2.imwrite(str(sheet), np.vstack(rows))


if __name__ == "__main__":
    main()
