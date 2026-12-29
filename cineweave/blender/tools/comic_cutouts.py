"""Tách nền giấy kem của các bản vẽ truyện tranh thành hình cắt rời trong suốt (art/comic/ch).

python tools/comic_cutouts.py [tên hình ...]     không nêu tên: làm lại tất cả     (phông nền: tools/comic_plates.py)

Bảng TONE: các hình lính đổi màu râu tóc (đen, hoa râm, vàng rơm, nâu), làm từ hình cắt đã có. Bảng EYES: hình có mắt nhắm lại.
Bảng BLOOD: hình có mảng tóc dính máu khô.
"""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comic_retouch import retouch, wake  # noqa: E402
from upscale4x import up4  # noqa: E402

HERE = Path(__file__).resolve().parents[1]
SRC = HERE / "samples" / "thiet-ke"
OUT = HERE / "art" / "comic"
# tên hình cắt -> (file nguồn, các vùng chữ nhật cần xoá tính theo tỉ lệ ảnh (x0, y0, x1, y1))
CH = {
    "ermyn_stand": ("comic-v4/ermyn.png", []), "ermyn_walk_cup": ("comic-v5/ermyn_walk_cup.jpg", []),
    "ermyn_beckon": ("comic-v5/ermyn_beckon.jpg", []), "ermyn_kneel": ("comic-v5/ermyn_kneel_well.jpg", []),
    "ermyn_sit_look": ("comic-v5/ermyn_sit_look.jpg", []), "ermyn_sit_cup": ("comic-v6/ermyn_sit_cup.png", []),
    "ermyn_weak": ("comic-v6/ermyn_weak.png", []), "ermyn_bed": ("comic-v6/ermyn_bed.png", []),   # gầm giường: xem SHADE
    "gerwin_stand": ("comic-v2/gerwin.png", []), "gerwin_carve": ("comic-v2/gerwin_carve.png", []),
    "gerwin_look": ("comic-v5/gerwin_look.jpg", []), "gerwin_walk": ("comic-v5/gerwin_walk.jpg", []),
    "gerwin_talk": ("comic-v5/gerwin_talk.jpg", []), "gerwin_gifts": ("comic-v5/gerwin_gifts.jpg", []),
    "carry": ("comic-v5/carry.jpg", [(0.0, 0.80, 0.28, 1.0)]),
    "wife_stand": ("comic-v2/wife.png", []), "wife_carry": ("comic-v6/wife_carry.png", []),
    "wife_kneel_child": ("comic-v6/wife_kneel_child.png", []), "wife_kneel_joy": ("comic-v5/wife_kneel_joy.jpg", []),
    "wife_thanks": ("comic-v5/wife_thanks.jpg", []), "wife_away": ("comic-v6/wife_away.png", []),
    "child_stand": ("comic-v6/child.png", []), "child_reach": ("comic-v6/child_reach.png", []),
    "fell_sit": ("comic-v3/fell.png", []), "fell_stand": ("comic-v5/fell_stand.jpg", []), "fell_lie": ("comic-v5/fell_lie.jpg", []),
    # cảnh s1-2 (nửa đêm, Ragnald tới bắt người giữ giếng)
    "ragnald": ("comic-v7/ragnald.png", []), "ragnald_talk": ("comic-v7/ragnald_talk.png", []),
    "ragnald_order": ("comic-v7/ragnald_order.png", []), "ragnald_cup": ("comic-v7/ragnald_cup.png", []),
    "odric": ("comic-v7/odric.png", []), "odric_mule": ("comic-v7/odric_mule.png", []),
    "soldier": ("comic-v7/soldier.png", []), "soldier_b": ("comic-v7/soldier_b.png", []), "soldier_c": ("comic-v7/soldier_c.png", []),
    "soldier_club": ("comic-v7/soldier_club.png", []), "soldier_hit": ("comic-v7/soldier_hit.png", []),
    "decoy": ("comic-v7/decoy.png", []),
    "rider_ermyn": ("comic-v7/rider_ermyn.png", [(0.735, 0.835, 0.84, 0.97)]),          # cụm bụi vẽ sau vó ngựa
    "gerwin_sit": ("comic-v7/gerwin_sit.png", []), "gerwin_guard": ("comic-v7/gerwin_guard.png", []),
    "gerwin_defy": ("comic-v7/gerwin_defy.png", []), "gerwin_strike": ("comic-v7/gerwin_strike.png", []),
    "gerwin_down": ("comic-v7/gerwin_down.png", []),
    "ermyn_bed_sleep": ("comic-v7/ermyn_bed_sleep.png", []), "ermyn_bed_plead": ("comic-v7/ermyn_bed_plead.png", []),
    "fell_leap": ("comic-v7/fell_leap.png", []),
    # đợt vẽ bổ sung của s1-2: thêm một người lính khác hẳn (mũ vành, râu đen) và Ermyn nằm hẳn xuống ngủ
    "soldier_d": ("comic-v8/soldier_d.png", []), "ermyn_bed_sleep2": ("comic-v8/ermyn_bed_sleep2.png", []),
    # cảnh s2-1 (sáng hôm sau: Gerwin tỉnh dậy trên ngưỡng cửa, đầu dính máu khô, không còn kiếm)
    "gerwin_wake": ("comic-v9/gerwin_wake.jpg", []), "gerwin_gone": ("comic-v9/gerwin_gone.jpg", []),
    "gerwin_plan": ("comic-v9/gerwin_plan.jpg", [(0.15, 0.845, 0.2055, 0.905), (0.2140, 0.845, 0.2612, 0.905),
                                                (0.15, 0.8825, 0.2612, 0.905)]),       # mấy nét toé quanh đầu que
    # Gerwin quỳ, tay đặt lên cổ Fell: bản vẽ đôi, nhưng con chó trong đó tai dựng và to quá cỡ (Fell ở các bản khác tai cụp,
    # ngồi cao 0,37 thân người), nên chỉ lấy phần Gerwin (gerwin_pat: xoá con chó, mấy ngón tay bị cắt ngang ở chỗ chui vào
    # lông cổ chó; lúc dựng đặt hình Fell ngồi có sẵn đè lên chỗ ấy).
    "gerwin_pat": ("comic-v9/gerwin_fell.jpg", [(0.4883, 0.0, 1.0, 0.4362), (0.5830, 0.4362, 1.0, 0.4596), (0.5947, 0.4596, 1.0, 0.5104),
                                                (0.5859, 0.5104, 1.0, 0.5339), (0.5469, 0.5339, 1.0, 1.0)]),
    "gerwin_kneel": ("comic-v9/gerwin_kneel.jpg", []), "gerwin_axe_walk": ("comic-v9/gerwin_axe_walk.jpg", []),
    "gerwin_notch": ("comic-v9/gerwin_notch.jpg", [(0.07, 0.045, 0.42, 0.095)]),         # hàng vạch model vẽ thừa phía trên
    "gerwin_axe": ("comic-v9/gerwin_axe.jpg", [(0.8724, 0.50, 1.0, 0.70), (0.835, 0.50, 0.8724, 0.574),
                                                (0.8620, 0.6125, 1.0, 0.70)]),   # lưỡi rìu thứ hai ở đuôi cán
    "fell_nuzzle": ("comic-v9/fell_nuzzle.jpg", []), "fell_limp": ("comic-v9/fell_limp.jpg", []),
    # cảnh s2-2 (chập tối, thành Greyhallow, buồng trên tháp): Ermyn khoác áo xám của Odric; Ragnald đeo túi da đựng Chén
    **{n: (f"comic-v10/{n}.jpg", []) for n in ("ermyn_walk", "ermyn_cold", "ermyn_tell", "ermyn_stool", "ermyn_smell", "ermyn_touch",
                                              "ragnald_bag", "ragnald_hope", "odric_lamp", "odric_offer", "odric_stair", "wulfric_bed", "wulfric_sleep",
                                              "soldier_ride", "odric_proud", "odric_box", "ermyn_know")},
    # cảnh s2-3 (nửa đêm, buồng tháp): Gerwin mang rìu
    **{n: (f"comic-v11/{n}.jpg", []) for n in ("gerwin_urge", "gerwin_bitter", "gerwin_baffled", "gerwin_crouch",
                                              "ermyn_glad", "ermyn_beg", "ermyn_grief", "odric_cry", "gerwin_bow",
                                              "gerwin_climb", "gerwin_freeze", "gerwin_hold", "gerwin_laydown", "gerwin_held", "embrace", "odric_murmur",
                                              "soldier_grip", "wulfric_cry", "gateward")},
    # cảnh s3-1 (chập tối tới rạng sáng ngày cuối, buồng tháp)
    **{n: (f"comic-v13/{n}.jpg", []) for n in ("gerwin_bound", "gerwin_block", "gerwin_lunge", "gerwin_hurt", "gerwin_give", "wulfric_pallet", "wulfric_bread",
                                               "ermyn_kneel_cup", "ermyn_accuse", "ermyn_palm", "ermyn_give", "ermyn_call", "ermyn_sink", "ragnald_box", "ragnald_bind", "ragnald_weep", "soldier_rest",
                                               "odric_slack", "odric_seize", "odric_strike", "odric_pinned", "odric_rage",
                                               # cảnh s3-3 (buổi trưa trong đại sảnh, rồi đường về và làng Fallbrook)
                                               "wulfric_fall", "folk_old", "folk_man", "ashild", "ermyn_home", "ermyn_listen", "ermyn_pardon", "ermyn_niche",
                                               "fell_drink", "ragnald_bow", "ragnald_boy", "ragnald_kneel", "wulfric_well",
                                               "gerwin_sling", "gerwin_glad", "gerwin_pare", "home_pair", "clasp", "ragnald_sword", "ashild_embrace", "ride_home")},
    **{n: (f"comic-v12/{n}.jpg", []) for n in ("ragnald_give", "ragnald_torn", "ragnald_go", "odric_powder", "odric_leave", "hands_powder",
                                              "lantern", "hanging", "ermyn_cup", "ermyn_doze", "ermyn_fright", "ermyn_hide", "ermyn_verdict",
                                              "ermyn_window", "wulfric_sour", "fell_howl", "fell_growl", "fell_head")},
    "ragnald_ride": ("comic-v10/ragnald_ride.jpg", [(0.745, 0.745, 0.85, 0.856)]),      # đám bụi nhỏ sau vó ngựa: bỏ
}


# tên hình -> (đa giác theo điểm ảnh bản vẽ gốc, cỡ bản vẽ): bóng gạch ngang dưới chân chó, bỏ hết (cạnh trên của đa giác men theo viền
# ngoài các bàn chân và mõm)
CLEAR = {"odric_stair": ([(229, 233), (292, 236), (294, 273), (270, 269), (241, 256.5), (234, 253), (229.5, 250.5)], (768, 1152)),   # model vẽ thêm cái tù và ở tay cầm đèn
         "fell_nuzzle": ([(250, 570), (305, 570), (306, 576), (309, 582), (313, 588), (318, 592), (326, 595), (340, 597), (352, 595.5),
                          (364, 594), (369, 591), (370, 584), (367, 576), (361, 570.5), (354, 567.5), (360, 564), (370, 563), (374, 570),
                          (380, 576), (395, 578), (412, 578), (425, 574.5), (431, 570), (431, 564), (470, 558), (540, 558), (555, 560),
                          (560, 569), (566, 573), (572, 573), (577, 580), (582, 587), (585, 592), (592, 599), (600, 603), (615, 604.5),
                          (630, 603.5), (641, 602), (647, 598), (648, 590), (644, 582), (637, 575.5), (629, 572), (625, 569), (632, 566),
                          (638, 571), (645, 579), (655, 583.5), (675, 585.5), (690, 583.5), (700, 581), (702, 575), (702, 566), (715, 570),
                          (731, 574), (735, 579), (741, 582), (745, 585), (760, 593), (772, 599), (785, 600.5), (800, 600), (813, 597),
                          (816, 590), (815, 581), (825, 575), (915, 570), (915, 620), (250, 620)], (1152, 768)),
         "fell_limp": ([(225, 560), (283, 575), (286, 582), (290, 588), (297, 593), (305, 596), (318, 596), (330, 595.5), (342, 594),
                        (347, 589), (347, 583), (343, 577), (338, 571), (331, 567.5), (345, 563), (420, 562), (447, 561), (451, 567),
                        (457, 574), (465, 579), (475, 581), (490, 581), (500, 579.5), (508, 576.5), (512, 571), (513, 565), (545, 569),
                        (556, 574), (562, 577), (565, 580), (569, 586), (574, 593), (580, 600), (588, 603.5), (603, 605.5), (618, 605),
                        (628, 603), (635, 600), (637, 594), (635, 586), (630, 579.5), (623, 575), (640, 571), (700, 570), (790, 575),
                        (790, 620), (225, 620)], (1152, 768))}


# tên hình -> (các vùng (x0, y0, x1, y1) có một vật vẽ kèm cần bỏ, các đa giác giữ nguyên, cỡ bản vẽ gốc (rộng, cao)).
# Vật cần bỏ là tấm ván model vẽ thay cho cột cửa (trong phim, cột cửa là của phông, hàng vết khía là đạo cụ). Trong các vùng
# ấy chỉ giữ phần có màu (da tay, cán dao) cùng nét mực viền sát chúng, và những gì nằm trong đa giác (lưỡi dao: thép xám
# và mép vát trắng, không tách được khỏi ván bằng màu; toạ độ theo điểm ảnh bản vẽ gốc); còn lại (ván, vân gỗ, viền ván,
# vết khía vẽ sẵn) coi như giấy.
STRIP = {"gerwin_notch": ([(0.13, 0.085, 0.325, 0.95)],
                         [[(202.3, 402.9), (216.4, 403.2), (222, 403.8), (232, 405.4), (237, 406.5), (247, 409.0), (257, 411.6), (267, 414.3),
                           (277, 417.9), (287, 420.8), (292, 422), (292, 443), (286, 443.2), (280.3, 442.6), (272, 440.2), (262, 437.3),
                           (252, 434.0), (242, 430.8), (232, 428.1), (227, 426.5), (222, 424.2), (218.1, 422), (210.3, 414.2), (202.6, 404)]],
                         (768, 1152)),
         # chân trước lông trắng, viền là các nét lông rời: không giữ thì nền tràn vào giữa các nét, xoá mất cả chân
         "fell_nuzzle": ([], [[(539, 433), (546, 463), (551, 498), (559, 528), (566, 548), (581, 573), (596, 595), (614, 599), (639, 595),
                               (644, 585), (636, 575), (624, 570), (609, 553), (604, 528), (604, 478), (609, 448), (574, 438), (554, 425)]],
                         (1152, 768))}


# tên hình -> các vùng (x0, y0, x1, y1) tô kín thành bóng tối: nét gạch chéo dưới gầm giường nhìn như mã vạch khi vào phim
SHADE = {"ermyn_bed": [(0.113, 0.772, 0.887, 0.868)], "ermyn_bed_sleep": [(0.113, 0.772, 0.893, 0.868)],
         "ermyn_bed_plead": [(0.108, 0.772, 0.893, 0.868)], "ermyn_bed_sleep2": [(0.119, 0.750, 0.893, 0.826)]}
# giường của Wulfric nhìn chếch: mảng tối là hai đa giác (toạ độ ảnh gốc 1056x704), mép trên men theo mép chăn lông
SHADE.update({f"wulfric_{n}": [[(104, 564), (283, 570), (286, 583), (436, 570), (566, 585), (666, 592), (766, 597), (806, 602), (806, 648.5),
                                (110, 618.5)], [(858, 625), (866, 605), (885, 588), (975, 535), (972, 574), (858, 638)]]
              for n in ("bed", "bed_b", "ask", "up", "drink", "sour")})
SHADE["wulfric_sleep"] = [[(110, 553), (400, 553), (430, 574), (470, 572), (560, 549), (680, 562), (760, 546), (948, 557), (946, 603), (111, 606)]]
DARK = (26, 20, 24)


def shade(im, rects):
    h, w = im.shape[:2]
    paper = np.median(np.concatenate([im[:8].reshape(-1, 3), im[-8:].reshape(-1, 3)]), axis=0)
    for box in rects:
        inside = None
        if len(box) > 4:                                                              # đa giác thay cho ô chữ nhật
            inside = np.zeros((h, w), np.uint8)
            cv2.fillPoly(inside, [np.round(np.array(box) * (w / 1056, h / 704)).astype(np.int32)], 1)
            box = (min(x for x, _ in box) / 1056, min(y for _, y in box) / 704, max(x for x, _ in box) / 1056, max(y for _, y in box) / 704)
        x0, y0, x1, y1 = box
        sl = np.s_[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
        roi = im[sl]
        lum = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        blank = (np.abs(roi.astype(np.float32) - paper).max(axis=2) < 46) | (lum < 105)     # giấy trắng và nét gạch
        blank = cv2.morphologyEx(blank.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) > 0
        f = roi.astype(np.float32)
        brown = (np.abs(f - paper).max(axis=2) >= 46) & (f[..., 2] - f[..., 0] > 26)          # gỗ, chăn lông nâu sẫm: giữ nguyên
        blank &= ~cv2.erode(brown.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        if inside is not None:
            blank &= inside[sl] > 0
        roi[blank] = DARK
    return im


FOOT = 0.14                                                    # phần dưới cùng của hình (theo chiều cao) có thể có bóng gạch dưới chân
PLAIN = {"fell_nuzzle", "fell_limp", "fell_sit", "fell_stand", "fell_lie", "fell_leap", "fell_howl", "fell_growl", "fell_head"}                 # lông trắng gần màu giấy, không có bóng gạch: không lọc dải chân


# tên hình -> các vùng (x0, y0, x1, y1) quanh ngọn đuốc: model tô một quầng cam nhạt lên giấy quanh lửa; trong vùng này giấy
# ngả cam cũng tính là nền (ngọn lửa có viền mực kín nên không bị ăn vào). Quầng sáng thật do flat.Glow thêm lúc dựng.
GLOW = {"odric_cry": [(0.0, 0.10, 0.34, 0.42)], "odric_lamp": [(0.0, 0.12, 0.42, 0.45)], "odric_stair": [(0.0, 0.06, 0.52, 0.45)],
        "odric_leave": [(0.0, 0.38, 0.46, 0.66)], "lantern": [(0.0, 0.0, 1.0, 1.0)],     # quầng sáng vẽ quanh đèn
        "gerwin_axe": [(0.6139, 0.1706, 0.6243, 0.1840)],
        "gerwin_kneel": [(0.7252, 0.2915, 0.7333, 0.3039)],
        "gerwin_notch": [(0.4395, 0.1870, 0.4521, 0.2015)],                             # giấy ngả vàng sau lọn tóc trước trán
        "soldier": [(0.02, 0.02, 0.34, 0.27)], "soldier_b": [(0.02, 0.02, 0.34, 0.27)]}


# tên hình -> các điểm (x, y) nằm trong mảng giấy bị nét mực vây kín (khoảng giữa bốn chân ngựa và bóng gạch dưới đất): mảng
# giấy chứa điểm đó cũng là nền
HOLES = {"odric_pinned": [(0.4796, 0.6321), (0.5791, 0.6605), (0.3617, 0.6186), (0.4706, 0.6449), (0.5350, 0.6548), (0.4882, 0.4801), (0.7301, 0.6662), (0.6918, 0.5774)], "ragnald_ride": [(0.330, 0.74), (0.476, 0.74), (0.647, 0.768), (0.2355, 0.4465), (0.6094, 0.4333), (0.4029, 0.4153), (0.6652, 0.4513), (0.4012, 0.4069), (0.4096, 0.4159), (0.433, 0.4147), (0.4475, 0.4062), (0.7121, 0.4597)], "soldier_ride": [(0.357, 0.768), (0.489, 0.768), (0.667, 0.768), (0.2656, 0.4681), (0.4442, 0.387), (0.4554, 0.4321), (0.4213, 0.4333), (0.4275, 0.4435), (0.4676, 0.4333)],
         "ermyn_walk": [(0.5221, 0.8294)], "ermyn_stool": [(0.4915, 0.8355)], "ermyn_smell": [(0.4922, 0.8372)],
         **{n: [(0.4915, 0.8355)] for n in ("ermyn_cup", "ermyn_doze", "ermyn_fright", "ermyn_hide")}, "ermyn_verdict": [(0.4837, 0.8077)],
         "ermyn_touch": [(0.4837, 0.8077)],                                  # giấy kẹt dưới gấu váy
         "fell_nuzzle": [(0.3056, 0.690), (0.4167, 0.651), (0.6076, 0.703)], "fell_limp": [(0.3299, 0.677), (0.4600, 0.677)],
         "rider_ermyn": [(0.48, 0.80), (0.635, 0.80)],
         "gerwin_plan": [(0.4364, 0.7543)],                                  # giấy kẹt giữa ống giày chân trước và vạt áo choàng
         "gerwin_wake": [(0.3987, 0.6897), (0.4860, 0.2947)],                # giấy kẹt dưới khoeo chân co; giữa cánh tay ôm đầu và mặt
         "gerwin_notch": [(0.3854, 0.3872), (0.4453, 0.1953)],               # giấy kẹt giữa chắn dao và ngón cái; sau lọn tóc trước trán
         "gerwin_axe_walk": [(0.638, 0.334)]}                                # giấy kẹt giữa cán rìu, vai và cánh tay


# hình mới -> (hình gốc, vùng đầu (x0, y0, x1, y1) theo tỉ lệ hình cắt, màu râu tóc mới). Cùng một bản vẽ, chỉ đổi màu râu
# tóc: để một đoàn lính không toàn những người giống hệt nhau mà nét vẽ vẫn là một.
TONE = {"soldier_k": ("soldier", (0.35, 0.03, 0.80, 0.215), "black"), "soldier_g": ("soldier", (0.35, 0.03, 0.80, 0.215), "grey"),
        "soldier_b_y": ("soldier_b", (0.35, 0.03, 0.80, 0.22), "fair"), "soldier_c_n": ("soldier_c", (0.24, 0.207, 0.625, 0.285), "brown"),
        "soldier_club_k": ("soldier_club", (0.35, 0.235, 0.56, 0.32), "black"),
        "soldier_club_g": ("soldier_club", (0.35, 0.235, 0.56, 0.32), "grey")}


# hình mới -> (hình gốc, các con mắt cần khép: (tâm, bán kính ngang dọc) tính bằng điểm ảnh của hình cắt)
EYES = {"fell_down": ("fell_lie", [((1082, 311), (22, 12))])}                # Fell bị đánh gục: mắt nhắm


WAKE = {"wulfric_weak": "wulfric_sleep"}                                    # cậu bé nằm yếu: chính hình ngủ, vẽ mắt hé mở


# hình mới -> (hình gốc, đa giác [(x, y), ...] theo điểm ảnh của hình cắt): mảng tóc vàng trong đa giác dính máu đã khô
# (s2-1: Gerwin nằm trên ngưỡng cửa sau đêm bị đánh; các dáng mới của cảnh ấy thì model vẽ sẵn vết máu theo tấm mẫu)
BLOOD = {"gerwin_down_hurt": ("gerwin_down", [(1716, 136), (1760, 130), (1796, 158), (1812, 196), (1800, 236), (1778, 226),
                                              (1772, 204), (1744, 206), (1722, 180)])}
# tên hình -> [(màu BGR, đa giác theo điểm ảnh của hình cắt)]: tô lại một mảng nhỏ model bỏ trắng, nét mực giữ nguyên
FILL = {"ragnald_ride": [((22, 22, 24), [(449, 414), (505, 376), (508, 384), (456, 416)]), ((22, 22, 24), [(512, 412), (545, 388), (545, 430), (522, 430)]),
                          ((22, 22, 24), [(1018, 468), (1050, 468), (1050, 492), (1018, 492)])],      # khe giấy hẹp giữa dây cương, dưới gấu áo choàng
        "soldier_ride": [((22, 22, 24), [(446, 615), (474, 595), (476, 601), (450, 618)])],
        "ragnald_bag": [((1, 1, 1), [(218, 254), (231, 254), (231, 281), (219, 281)], True)],                      # vệt da dưới mép trái: trông như răng nanh
        "ragnald_torn": [((1, 1, 1), [(218, 226), (220, 225), (223, 227), (233, 227), (233, 250), (231, 254), (231, 273), (220, 273), (218, 243)], True)],      # vệt giấy dọc mép miệng
        "odric_stair": [((138, 206, 249), [(154, 235), (191, 243), (193, 278), (154, 257)], True),   # cái tù và lạ cắt ngang cổ tay
                         ((8, 8, 10), [(191, 239), (194, 239), (197, 280), (193, 280)], True)],
        "gerwin_axe": [((6, 8, 10), [(1277, 1128), (1285, 1130), (1285, 1194), (1277, 1190)], True),
                       ((8, 8, 10), [(791, 170), (803, 170), (803, 188), (793, 188)])],                 # con ngươi;     # viền mực đầu cán rìu
        "gerwin_kneel": [((8, 8, 10), [(1215, 251), (1224, 250), (1230, 262), (1222, 268)])],                    # con ngươi
        "gerwin_wake": [((8, 8, 10), [(883, 181), (893, 181), (895, 186), (892, 191), (883, 191)]),                # con ngươi
                        ((92, 200, 248), [(1000, 14), (1030, 20), (1050, 50), (1040, 52), (1015, 34), (1000, 26)])]}   # lọn tóc trên đỉnh đầu


def fill(im, parts):
    """Tô các mảng của bảng FILL: nhân màu vào chỗ sáng (mảng bỏ trắng), nét mực quanh đó vẫn đen."""
    for colour, poly, *solid in parts:
        big = np.zeros((im.shape[0], im.shape[1]), np.uint8)
        cv2.fillPoly(big, [np.array(poly, np.int32)], 255, cv2.LINE_AA)
        a = (big / 255.0 * np.clip((im[..., :3].min(axis=2).astype(np.float32) - 20) / 160, 0, 1))[..., None]
        if solid:                                                           # nét mực: phủ hẳn lên trên
            a = (big / 255.0)[..., None]
        im[..., :3] = im[..., :3] * (1 - a) + np.array(colour, np.float32) * a
    return im


# tên hình -> (tâm mắt, bán kính): lông trắng của Fell trong các bản vẽ mới trắng hơn bản Fell ngồi, mắt đỏ hơn; đưa về cùng màu
# tên hình -> (ô quanh đầu theo tỉ lệ ảnh gốc, hệ số nhân màu BGR): tóc vàng vẽ tươi hơn bản wulfric_bed, đưa về cùng màu
HAIR = {n: ((0.18, 0.31, 0.32, 0.48), (0.743, 0.768, 0.812)) for n in ("wulfric_sleep", "wulfric_pallet")}


def hair(im, box, where, k):
    """Nhân màu k vào riêng tóc vàng (ít xanh lam hơn da) trong ô where; box: khung cắt của hình trong ảnh đã phóng 2 lần."""
    w, h = 2112, 1408
    x0, y0, x1, y1 = (round(where[0] * w) - box[0], round(where[1] * h) - box[1], round(where[2] * w) - box[0], round(where[3] * h) - box[1])
    roi = im[max(y0, 0):y1, max(x0, 0):x1, :3].astype(np.float32)
    a = np.clip((0.70 - roi[..., 0] / np.maximum(roi[..., 2], 1)) / 0.05, 0, 1)
    tone = cv2.medianBlur(np.clip(255 * roi[..., 1] / np.maximum(roi[..., 2], 1), 0, 255).astype(np.uint8), 5) / 255.0
    a *= np.clip((tone - 0.832) / 0.025, 0, 1)                              # da mặt đỏ hơn tóc (lục/đỏ 0,82 so với 0,84 trở lên): chừa ra
    a = cv2.GaussianBlur(cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), (0, 0), 0.8)[..., None]
    im[max(y0, 0):y1, max(x0, 0):x1, :3] = np.clip(roi * (1 - a) + roi * np.array(k, np.float32) * a, 0, 255)
    return im


FUR = {"fell_howl": ((0, 0), 1), "fell_growl": ((0, 0), 1), "fell_nuzzle": ((1160, 560), 34), "fell_limp": ((1228, 250), 34)}
PALE = (178, 195, 199)                                                      # BGR: lông sáng của fell_sit


def fur(im, eye):
    f = im[..., :3].astype(np.float32)
    lo = f.min(axis=2)
    white = np.clip((lo - 90) / 110, 0, 1) * (f.max(axis=2) - lo < 60)
    f *= 1 - white[..., None] * (1 - np.array(PALE, np.float32) / (225, 245, 254))
    (cx, cy), r = eye
    yy, xx = np.mgrid[0:f.shape[0], 0:f.shape[1]]
    red = (np.hypot(xx - cx, yy - cy) < r) & (f[..., 2] - f[..., 1] > 40)
    f[red] = f[red] * (1.0, 0.75, 0.45)
    im[..., :3] = np.clip(f, 0, 255).astype(np.uint8)
    return im


GORE = (22, 30, 92)                                                         # BGR: máu khô, nâu đỏ sẫm


def bleed(im, poly, seed=3):
    """Nhuộm màu máu khô lên tóc vàng trong đa giác poly của hình cắt im (BGRA). Chỉ đổi màu các điểm là tóc vàng: nét mực,
    da mặt giữ nguyên; mép mảng máu lởm chởm theo một lớp nhiễu mềm, không theo cạnh đa giác."""
    h, w = im.shape[:2]
    m = np.zeros((h, w), np.float32)
    cv2.fillPoly(m, [np.array(poly, np.int32)], 1.0)
    rng = np.random.default_rng(seed)
    noise = cv2.resize(rng.standard_normal((h // 14 + 2, w // 14 + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    m = np.clip((cv2.GaussianBlur(m, (0, 0), 6) + 0.22 * noise - 0.45) / 0.12, 0, 1)
    f = im[..., :3].astype(np.float32)
    b, g, r = f[..., 0], f[..., 1], f[..., 2]
    hair = cv2.GaussianBlur(((r > 150) & (g > 120) & (b < 150) & (r - b > 60)).astype(np.float32), (0, 0), 0.7)
    a = (m * hair)[..., None]
    lum = np.clip(f.mean(2, keepdims=True) / 200.0, 0.6, 1.1)
    im[..., :3] = np.clip(f * (1 - a) + np.array(GORE, np.float32) * lum * a, 0, 255).astype(np.uint8)
    return im


def shut_eyes(im, eyes):
    """Khép các con mắt trong hình cắt im (BGRA): phủ lông quanh mắt lên con ngươi rồi kẻ một nét mi cong."""
    for (cx, cy), (rx, ry) in eyes:
        ring = np.zeros(im.shape[:2], np.uint8)
        cv2.ellipse(ring, (cx, cy + ry), (rx + 8, ry + 8), 0, 0, 180, 255, -1)       # lấy màu lông ngay dưới mắt
        cv2.ellipse(ring, (cx, cy), (rx, ry), 0, 0, 360, 0, -1)
        px = im[..., :3][ring > 0]
        fur = np.median(px[px.sum(1) > 150], axis=0)
        m = np.zeros(im.shape[:2], np.float32)
        cv2.ellipse(m, (cx, cy), (rx, ry), 0, 0, 360, 1.0, -1)
        m = cv2.GaussianBlur(m, (0, 0), 1.6)[..., None]
        im[..., :3] = (im[..., :3] * (1 - m) + fur * m).astype(np.uint8)
        cv2.ellipse(im, (cx, cy - ry // 3), (rx - 2, ry - 2), 0, 12, 168, (18, 14, 14, 255), 4, cv2.LINE_AA)
    return im


def tone(im, box, how):
    """Đổi màu râu tóc trong vùng đầu box của hình cắt im (BGRA): nâu sang đen, hoa râm hoặc vàng rơm; hoa râm sang nâu.
    Nét mực giữ nguyên."""
    h, w = im.shape[:2]
    x0, y0, x1, y1 = int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)
    roi = im[y0:y1, x0:x1, :3]
    H, S, V = cv2.split(cv2.cvtColor(roi, cv2.COLOR_BGR2HSV).astype(np.float32))
    hair = (H >= 2) & (H <= 17) & (S > 95) & (V > 45) & (V < 190)     # nâu, nâu đỏ: da thì sáng hơn, mực thì tối hơn
    if how == "brown":                                                # râu hoa râm -> nâu
        hair = (S < 62) & (V > 75) & (V < 228)
    m = cv2.GaussianBlur(cv2.medianBlur(hair.astype(np.uint8), 5).astype(np.float32), (0, 0), 0.8)[..., None]
    if how == "brown":
        H, S, V = np.full_like(H, 9.0), np.full_like(S, 150.0), V * 0.62
    elif how == "black":
        S, V = S * 0.30, V * 0.40
    elif how == "grey":
        S, V = S * 0.10, np.clip(V * 1.12, 0, 255)
    else:
        H, S, V = np.full_like(H, 21.0), S * 0.80, np.clip(V * 1.45 + 12, 0, 255)
    new = cv2.cvtColor(cv2.merge([H, S, V]).astype(np.uint8), cv2.COLOR_HSV2BGR)
    roi[:] = (roi * (1 - m) + new * m).astype(np.uint8)
    return im


def flood(im, erase=(), glow=(), holes=(), strip=(), clear=()):
    """Nền giấy kem nối với mép ảnh. Trả về (giống giấy, nền, độ trong suốt 0..1) của một bản vẽ đã phóng 2 lần."""
    h, w = im.shape[:2]
    paper = np.median(np.concatenate([im[:8].reshape(-1, 3), im[-8:].reshape(-1, 3), im[:, :8].reshape(-1, 3)]), axis=0)
    # giấy, và cả phần sáng hơn giấy: máy làm nét đẩy giấy sát nét mực lên thành trắng tinh
    like = (im.astype(np.float32) >= paper - 26).all(axis=2).astype(np.uint8)
    for x0, y0, x1, y1 in glow:
        roi = im[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)].astype(np.float32)
        like[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] |= (roi >= paper - (80, 40, 14)).all(axis=2).astype(np.uint8)
    for x0, y0, x1, y1 in erase:
        like[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 1
    force = np.zeros_like(like)
    if strip:
        rects, polys, (sw, sh) = strip
        solid = np.zeros_like(like)
        for poly in polys:
            cv2.fillPoly(solid, [np.round(np.array(poly) * (w / sw, h / sh)).astype(np.int32)], 1)
        for x0, y0, x1, y1 in rects:
            sl = np.s_[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
            roi = im[sl].astype(np.float32)
            hue = cv2.morphologyEx(((roi.max(axis=2) - roi.min(axis=2)) > 70).astype(np.uint8), cv2.MORPH_OPEN,
                                   cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
            keep = cv2.dilate(hue, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) | solid[sl]
            # ván kẹt giữa các kẽ ngón tay cũng bỏ, dù nền không tràn tới
            force[sl] = ((like[sl] > 0) & (solid[sl] == 0)) | (keep == 0)
            like[sl][keep == 0] = 1
        like[solid > 0] = 0
    if clear:
        poly, (sw, sh) = clear
        cv2.fillPoly(force, [np.round(np.array(poly) * (w / sw, h / sh)).astype(np.int32)], 1)
        like |= force
    inner = cv2.erode(like, np.ones((5, 5), np.uint8))             # khe hở nhỏ giữa các nét mực không cho nền tràn vào trong hình
    n, lab = cv2.connectedComponents(inner)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]] + [[lab[int(y * h), int(x * w)]] for x, y in holes]))
    bg = np.isin(lab, edge[edge > 0]).astype(np.uint8)
    bg = cv2.dilate(bg, np.ones((7, 7), np.uint8)) & like
    bg |= force
    alpha = cv2.GaussianBlur((1 - bg).astype(np.float32), (0, 0), 1.2)
    alpha = np.clip((alpha - 0.35) / 0.4, 0, 1)
    n, lab, st, _ = cv2.connectedComponentsWithStats((alpha > 0.5).astype(np.uint8))
    keep = np.isin(lab, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 0.0004 * h * w])   # bỏ các đốm lẻ
    return like, bg, alpha * cv2.dilate(keep.astype(np.uint8), np.ones((5, 5), np.uint8))


def hatch(im, like, bg, alpha, foot=FOOT):
    """Bóng gạch chéo dưới chân: giấy kẹt giữa các nét gạch sát nhau thành vệt trắng khi hình đặt lên phông.

    Trong dải sát chân, vệt giấy mảnh mà nền không tràn vào được thì cho trong suốt, trừ khi quanh nó có da, vải (móng
    chân, móng tay) hoặc nó dính vào một mảng trắng thật (áo, lông). Trả về (độ trong suốt, các điểm mép nét gạch cần tô
    lại bằng màu mực: chúng là mực pha giấy, để nguyên sẽ thành viền xám quanh từng nét)."""
    h, w = im.shape[:2]
    ys = np.where(alpha.max(axis=1) > 0.5)[0]
    top = int(ys.max() - foot * (ys.max() - ys.min()))
    lum = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
    f = im.astype(np.float32)
    grey = (f.max(axis=2) - f.min(axis=2)) < 40                    # giấy, mực và phần pha giữa hai thứ; da, vải thì có màu
    hue = cv2.medianBlur(((like == 0) & ~grey).astype(np.uint8), 3)
    inside = like & (1 - bg)                                         # giấy mà nền không tràn tới
    wide = cv2.morphologyEx(inside, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))   # mảng trắng thật
    cand = (inside > 0) & (wide == 0)
    cand[:top] = False
    n, lab, st, _ = cv2.connectedComponentsWithStats(cand.astype(np.uint8), connectivity=8)
    gap = np.zeros((h, w), bool)
    r = 9
    for i in range(1, n):
        x, y, bw, bh, _ = st[i]
        x0, y0, x1, y1 = max(x - r, 0), max(y - r, 0), min(x + bw + r, w), min(y + bh + r, h)
        m = (lab[y0:y1, x0:x1] == i).astype(np.uint8)
        ring = (cv2.dilate(m, np.ones((2 * r + 1, 2 * r + 1), np.uint8)) > 0) & (m == 0)
        # vệt giữa các nét gạch: quanh nó gần như không có màu (đo được 0..0,05); móng chân, vệt sáng trên da: từ 0,2 trở lên
        if hue[y0:y1, x0:x1][ring].mean() < 0.15 and wide[y0:y1, x0:x1][ring].mean() < 0.08:
            gap[y0:y1, x0:x1] |= m > 0
    near = cv2.dilate(gap.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    soft = np.clip((cv2.GaussianBlur(1 - gap.astype(np.float32), (0, 0), 0.8) - 0.3) / 0.4, 0, 1)
    cover = np.clip((245 - lum) / 215, 0, 1)                       # phần mực trong một điểm ảnh
    alpha = np.where(near, np.minimum(alpha, np.where(grey, cover, soft)), alpha)
    return alpha, near & grey


def matte(im, erase=()):
    """Độ trong suốt (0..1) của một bản vẽ đã phóng 2 lần: nền giấy kem nối với mép ảnh thì trong suốt."""
    like, bg, alpha = flood(im, erase)
    return hatch(im, like, bg, alpha)[0]


# tóc đen dựng: giữa các ngọn tóc còn kẹt những đốm giấy nhỏ, lên phông đêm thành chấm sáng quanh đầu
SPECKS = ("ragnald_box", "ragnald_bind", "ragnald_weep", "ragnald", "ragnald_give", "ragnald_torn", "ragnald_go", "ragnald_bag", "ragnald_hope", "ragnald_ride", "ragnald_talk", "ragnald_order", "ragnald_cup")


def defringe(im, specks=False, reach=4):
    """Điểm ảnh ở mép hình (bán trong suốt) là mực pha giấy: để nguyên thì lên phông tối thành một viền xám lấm tấm quanh
    tóc, quanh áo đen. Cho chúng lấy lại màu của điểm đặc gần nhất (gần như luôn là nét mực viền hình); độ trong suốt giữ
    nguyên. specks: đốm giấy nhỏ kẹt giữa các nét mực ngay sát mép hình mà nền không tràn vào được thì cho trong suốt (chỉ
    bật cho hình trong SPECKS: với lông chó, râu tóc bạc thì những đốm ấy lại chính là lông, tóc). im: BGRA. Làm lại lần
    nữa gần như không đổi gì thêm (có specks thì vài lần mới hết hẳn)."""
    if specks:
        f = im[..., :3].astype(np.int16)
        # giấy, và giấy pha mực (xám nhạt, không có màu); da, vải thì có màu nên không dính
        paper = ((f.mean(axis=2) > 110) & (f.max(axis=2) - f.min(axis=2) < 60) & (im[..., 3] >= 250)).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(paper, connectivity=8)
        rim = cv2.dilate((im[..., 3] < 250).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        speck = (np.bincount(lab[rim], minlength=n) > 0) & (st[:, cv2.CC_STAT_AREA] <= 70)
        speck[0] = False
        if speck.any():
            im = im.copy()
            im[..., 3][speck[lab]] = 0
    a = im[..., 3]
    solid = a >= 250
    if not solid.any():
        return im
    dist, lab = cv2.distanceTransformWithLabels((~solid).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    todo = (a > 0) & ~solid & (dist <= reach)
    at = np.zeros(int(lab.max()) + 1, np.int64)
    at[lab[solid]] = np.flatnonzero(solid)
    out = im.copy()
    out[..., :3][todo] = im[..., :3].reshape(-1, 3)[at[lab[todo]]]
    return out


def load2x(src):
    """Bản vẽ phóng 2 lần: làm nét 4 lần bằng Real-ESRGAN rồi thu còn một nửa, nét mực sắc hơn phóng thường. Bản đã phóng được
    giữ ở out/.cache2x (gần một phút mỗi bản trên CPU), để sửa bảng rồi cắt lại thì không phải phóng lại."""
    src = Path(src)
    keep = HERE / "out" / ".cache2x" / f"{hashlib.md5(src.read_bytes()).hexdigest()}.png"
    if keep.exists():
        return cv2.imread(str(keep))
    im = cv2.resize(up4(src), None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    keep.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(keep), im)
    return im


def cutout(src, erase, dark=(), feet=True, glow=(), holes=(), strip=(), clear=()):
    """Trả về (hình cắt BGRA, khung cắt [x0, y0, x1, y1] trong ảnh đã phóng 2 lần)."""
    im = shade(load2x(src), dark)
    h, w = im.shape[:2]
    like, bg, alpha = flood(im, erase, glow, holes, strip, clear)
    if feet:
        alpha, inked = hatch(im, like, bg, alpha)
        im[inked] = np.median(im[cv2.cvtColor(im, cv2.COLOR_BGR2GRAY) < 30], axis=0)
    ys, xs = np.where(alpha > 0.5)
    x0, x1, y0, y1 = max(xs.min() - 6, 0), min(xs.max() + 6, w), max(ys.min() - 6, 0), min(ys.max() + 2, h)
    return np.dstack([im, (alpha * 255).astype(np.uint8)])[y0:y1, x0:x1], [int(x0), int(y0), int(x1), int(y1)]


def main():
    (OUT / "ch").mkdir(parents=True, exist_ok=True)
    if "--defringe" in sys.argv:                                            # sửa mép cho mọi hình đã có (kể cả các khẩu hình)
        for f in sorted((OUT / "ch").glob("*.png")):
            im = cv2.imread(str(f), cv2.IMREAD_UNCHANGED)
            new = defringe(im, f.stem.split("__")[0] in SPECKS)
            n = int((new != im).any(axis=2).sum())
            if n:
                cv2.imwrite(str(f), new)
            print(f.name, n, flush=True)
        return
    only = sys.argv[1:]
    known = OUT / "ch" / "boxes.json"
    boxes = json.loads(known.read_text()) if only and known.exists() else {}
    for name in only or list(CH) + list(TONE) + list(EYES) + list(WAKE) + list(BLOOD):
        if name in TONE:                                                    # biến thể màu râu tóc của một hình cắt đã có
            base, box, how = TONE[name]
            im, boxes[name] = tone(cv2.imread(str(OUT / "ch" / f"{base}.png"), cv2.IMREAD_UNCHANGED), box, how), boxes[base]
        elif name in BLOOD:                                                 # cùng hình, tóc dính máu khô
            base, poly = BLOOD[name]
            im, boxes[name] = bleed(cv2.imread(str(OUT / "ch" / f"{base}.png"), cv2.IMREAD_UNCHANGED), poly), boxes[base]
        elif name in WAKE:
            base = WAKE[name]
            im, boxes[name] = wake(cv2.imread(str(OUT / "ch" / f"{base}.png"), cv2.IMREAD_UNCHANGED)), boxes[base]
        elif name in EYES:                                                  # cùng hình, mắt nhắm
            base, eyes = EYES[name]
            im, boxes[name] = shut_eyes(cv2.imread(str(OUT / "ch" / f"{base}.png"), cv2.IMREAD_UNCHANGED), eyes), boxes[base]
        else:
            src, erase = CH[name]
            im, boxes[name] = cutout(SRC / src, erase, SHADE.get(name, ()), name not in PLAIN, GLOW.get(name, ()), HOLES.get(name, ()),
                                    STRIP.get(name, ()), CLEAR.get(name, ()))
            im = fill(im, FILL.get(name, ()))
            im = fur(im, FUR[name]) if name in FUR else im
            im = hair(im, boxes[name], *HAIR[name]) if name in HAIR else im
            im, boxes[name] = retouch(name, im, boxes[name])             # tay thừa, giấy sót trong khe
        cv2.imwrite(str(OUT / "ch" / f"{name}.png"), defringe(im, name in SPECKS))
        print(name, im.shape[1], im.shape[0], flush=True)
    known.write_text(json.dumps(boxes, indent=0))                           # tools/comic_mouths.py cần khung cắt để ghép miệng


if __name__ == "__main__":
    main()
