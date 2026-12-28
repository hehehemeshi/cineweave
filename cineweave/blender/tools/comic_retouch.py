"""Sửa lỗi của model trên hình cắt rời: tay thừa, tay lơ lửng, giấy sót trong khe. comic_cutouts.py gọi retouch() sau khi tách nền.

Mọi hình phải được soát ở cỡ lớn trước khi vào phim: đếm tay, chân, ngón; tay nào cũng phải lần được về đúng một vai. Lỗi nào sửa
được bằng cách xoá hay ghép từ chính bản vẽ thì khai ở đây (toạ độ theo điểm ảnh của hình cắt), không thì vẽ lại.
"""
import cv2
import numpy as np

INK = (8, 8, 10)
# tên hình -> các điểm nằm trong mảng giấy bị nét mực vây kín (khe giữa cánh tay và thân, trong vòng dây cương...): cho trong suốt
PAPER = {"ashild_embrace": [(235, 610), (961, 1456), (326, 1423), (301, 275), (335, 250), (1054, 301)], "ride_home": [(698, 998), (221, 526)], "clasp": [(882, 1261)], "ragnald_sword": [(573, 841)], "home_pair": [(312, 378), (349, 660), (399, 1429), (563, 1394), (209, 1455), (314, 1481), (122, 651)], "ragnald_boy": [(165, 470)], "ermyn_home": [(263, 1689), (386, 288), (459, 736)], "ermyn_listen": [(243, 1755), (263, 587)],
         "ermyn_pardon": [(148, 620)], "ermyn_niche": [(238, 745)], "ashild": [(700, 325), (800, 750), (485, 725), (680, 1722), (700, 1743), (852, 1722)], "wulfric_fall": [(260, 980), (980, 1100)], "gerwin_bound": [(618, 1385)], "wulfric_bed": [(1755, 787)], "ermyn_kneel": [(709, 534), (114, 758)], "ermyn_weak": [(563, 608)], "ermyn_walk_cup": [(143, 618), (456, 618)],
         "ermyn_stool": [(661, 1553)], "ermyn_smell": [(660, 1539)], "ermyn_touch": [(601, 1282), (565, 1307)],
         "soldier": [(865, 909)], "soldier_b": [(865, 910)], "soldier_d": [(866, 912)], "soldier_club": [(240, 421)],
         "odric_lamp": [(93, 216), (925, 1589)], "odric_mule": [(515, 657), (228, 839), (266, 880)],
         "rider_ermyn": [(725, 139), (590, 468), (523, 473), (206, 510)], "wife_away": [(115, 555), (75, 669), (709, 1285)],
         "fell_sit": [(646, 956), (648, 1115)],
         "gerwin_bitter": [(199, 1437)], "gerwin_baffled": [(208, 1409)], "gerwin_crouch": [(1303, 949), (1242, 1120)], "ermyn_glad": [(1240, 408)],
         "ermyn_beg": [(316, 1587), (306, 1601)], "ermyn_grief": [(512, 1766)], "gerwin_bow": [(701, 1107)],
         "gerwin_hold": [(846, 407)], "gerwin_laydown": [(1020, 503), (849, 1098)], "embrace": [(197, 1495)], "odric_murmur": [(360, 1613)],
         "ragnald_go": [(770, 1005)], "odric_powder": [(159, 393), (140, 442), (454, 524)], "hands_powder": [(892, 185)],
         "odric_leave": [(136, 791), (114, 835), (754, 642), (826, 1577)], "lantern": [(360, 124), (358, 261)],
         "odric_slack": [(353, 1608)], "ermyn_cup": [(695, 1555)], "ermyn_fright": [(692, 1555)], "ermyn_doze": [(692, 1440), (916, 752)], "ermyn_hide": [(701, 1553)],
         "ermyn_verdict": [(608, 1300), (581, 1321)],
         "hanging": [(773, 51), (192, 51), (273, 48), (333, 54), (506, 54), (585, 48), (662, 55), (717, 48)]}


def poly(shape, pts):
    m = np.zeros(shape[:2], np.uint8)
    cv2.fillPoly(m, [np.round(np.array(pts) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    return m.astype(np.float32)[..., None] / 255


def paint(im, pts, colour):
    """Tô kín đa giác (đục hẳn)."""
    a = poly(im.shape, pts)
    im[:] = im * (1 - a) + np.array((*colour, 255), np.float32) * a


def wipe(im, pts):
    im[..., 3:] = im[..., 3:] * (1 - poly(im.shape, pts))


def stroke(im, pts, width, taper=False):
    """Nét mực đi qua các điểm; taper: nhọn dần về hai đầu."""
    p = np.array(pts, np.float32)
    t = np.linspace(0, 1, 60)
    if len(p) == 2:
        q = p[0] + (p[1] - p[0]) * t[:, None]
    else:
        s = np.linspace(0, 1, len(p))
        q = np.stack([np.interp(t, s, p[:, i]) for i in (0, 1)], axis=1)
        q = cv2.GaussianBlur(np.pad(q, ((8, 8), (0, 0)), mode="reflect", reflect_type="odd"), (1, 9), 0)[8:-8]
    n = np.gradient(q, axis=0)[:, ::-1] * (1, -1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-6
    w = width / 2 * (np.sin(np.pi * t) ** 0.6 if taper else np.ones_like(t))
    paint(im, np.concatenate([q + n * w[:, None], (q - n * w[:, None])[::-1]]), INK)


def fur(im, pts, step=15, size=22):
    """Mép chăn lông: dọc đường gấp khúc, các chùm lông đen nhọn chìa ra ngoài (bên trái của hướng đi)."""
    p = np.array(pts, np.float32)
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    d = np.concatenate([[0], np.cumsum(seg)])
    stroke(im, pts, 5)
    for k, s in enumerate(np.arange(4, d[-1], step)):
        a, b = (np.array([np.interp(min(v, d[-1]), d, p[:, i]) for i in (0, 1)]) for v in (s, s + step))
        u = (b - a) / (np.linalg.norm(b - a) + 1e-6)
        out = np.array([u[1], -u[0]])
        paint(im, [a - out * 5, a + out * size * (0.45 + 0.12 * (k % 3)) + u * size * 0.5, b - out * 5], INK)


def ermyn_walk(im):
    """Model vẽ ba tay: hai tay nắm áo choàng ở cổ và một tay chìa ra. Bỏ tay chìa; ống tay lùi vào sau vạt áo choàng."""
    edge = [(838, 440), (850, 478), (866, 520), (877, 560), (880, 610), (879, 660), (875, 720), (869, 800)]
    wipe(im, [*edge[2:], (872, 900), (1148, 900), (1148, 520)])
    paint(im, [(841, 455), *edge[1:], (846, 800), (850, 700), (853, 640), (852, 585), (846, 530), (838, 490)], (152, 152, 152))
    stroke(im, [(838, 488), (846, 530), (852, 585), (853, 640), (850, 700), (845, 800)], 6, True)
    stroke(im, edge, 7)
    xs = np.where(im[..., 3].max(axis=0) > 128)[0]                            # hết tay chìa thì hình hẹp lại
    return im[:, :xs.max() + 7], (0, 0)


def gerwin_notch(im):
    """Model vẽ hai cẳng tay mọc ra từ cùng một vai. Giữ một tay: cẳng tay gần xoay lên quanh khuỷu cho cổ tay gặp bàn tay cầm dao;
    bàn tay chống cột bỏ đi (tay bên kia khuất sau thân)."""
    pad = 170
    im = cv2.copyMakeBorder(im, 0, 0, pad, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
    src = im.copy()
    X = lambda pts: [(x + pad, y) for x, y in pts]
    E, turn = np.array((495.0 + pad, 638.0)), 25.0
    h, w = im.shape[:2]
    # cẳng tay áo lưới, và bàn tay cầm dao (không lấy khúc cổ tay áo lưới của nó)
    arm = src.copy()
    keep = poly(im.shape, X([(203, 716), (330, 660), (404, 622), (440, 590), (520, 590), (585, 640), (500, 712), (470, 738), (330, 772), (225, 792), (208, 770)]))
    arm[..., 3:] *= keep
    hand = src.copy()
    hand[..., 3:] *= poly(im.shape, X([(60, 500), (250, 530), (379, 545), (377, 625), (240, 640), (60, 540)]))
    # xoá cả hai cẳng tay cũ khỏi thân
    wipe(im, X([(-pad, 480), (432, 540), (424, 562), (470, 575), (470, 690), (495, 712), (478, 738), (472, 800), (-pad, 800)]))
    wipe(im, X([(55, 480), (446, 510), (424, 562), (300, 640), (55, 640)]))
    rot = cv2.getRotationMatrix2D(tuple(E), -turn, 1.0)                       # dương của OpenCV là ngược chiều kim đồng hồ
    fly = cv2.warpAffine(pre(arm), rot, (w, h), flags=cv2.INTER_CUBIC)
    wrist = rot @ np.array((206.0 + pad, 742.0, 1.0))
    k, wrist = 1.08, wrist + (7, 5)
    a = np.deg2rad(0.0)
    spin = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    M = np.hstack([spin * k, (wrist - spin @ (k * np.array((372.0 + pad, 576.0))))[:, None]]).astype(np.float32)
    grip = cv2.warpAffine(pre(hand), M, (w, h), flags=cv2.INTER_CUBIC)
    top = src.copy()                                                          # miếng giáp vai nằm trên cẳng tay
    top[..., 3:] *= poly(im.shape, X([(430, 566), (445, 562), (500, 575), (566, 618), (640, 520), (640, 300), (400, 300), (400, 530), (437, 545)]))
    for layer in (grip, fly, pre(top)):
        over(im, layer)
    # khuỷu tay: vá vạt áo trước ngực lộ ra dưới cẳng tay, rồi khép viền
    paint(im, [(652, 704), (690, 686), (742, 660), (752, 680), (690, 712), (664, 730), (650, 730)], np.median(im[740:770, 780:830, :3].reshape(-1, 3), axis=0))
    stroke(im, [(658, 700), (652, 716), (648, 736), (648, 752)], 7, True)
    stroke(im, [(604, 712), (636, 703), (672, 690), (708, 672), (738, 654), (746, 636)], 8)
    tip = M @ np.array((74.0 + pad, 512.0, 1.0))
    gerwin_notch.tip = (float(tip[0]), float(tip[1]))
    return im, (pad, 0)


def pre(im):
    out = im.astype(np.float32).copy()
    out[..., :3] *= out[..., 3:] / 255
    return out


def over(im, layer):
    """Chồng một lớp (đã nhân alpha) lên im."""
    layer = np.clip(layer, 0, 255)
    a, b = layer[..., 3:] / 255, im[..., 3:] / 255
    c = a + b * (1 - a)
    im[..., :3] = np.where(c > 0, (layer[..., :3] + im[..., :3] * b * (1 - a)) / np.maximum(c, 1e-4), im[..., :3])
    im[..., 3:] = c * 255


def wulfric_bed(im):
    """Hai tay cậu bé để trên chăn: ở khung hẹp thành những bàn tay lơ lửng, cạnh người khác thì như tay thừa. Kéo chăn phủ cả hai."""
    brown = np.median(im[600:680, 720:1000, :3].reshape(-1, 3), axis=0)
    wipe(im, [(822, 303), (860, 270), (950, 270), (985, 320), (968, 334), (900, 320)])                       # tay xa: phần nhô trên mép chăn
    paint(im, [(826, 306), (900, 316), (970, 330), (975, 352), (940, 372), (915, 366), (870, 344), (826, 330)], brown)
    fur(im, [(822, 304), (870, 311), (920, 321), (975, 333)], 14, 14)
    paint(im, [(584, 470), (572, 497), (545, 525), (515, 550), (478, 566), (500, 600), (600, 590), (700, 575), (740, 588), (778, 588), (812, 572),
               (816, 548), (798, 512), (770, 496), (640, 494), (604, 488)], brown)
    fur(im, [(584, 468), (573, 494), (550, 520), (518, 546), (474, 564)][::-1], 15, 22)
    for x, y in ((610, 520), (628, 524), (646, 521), (705, 545), (722, 548), (739, 544)):
        stroke(im, [(x, y), (x - 3, y + 30)], 4, True)
    stroke(im, [(590, 560), (660, 541), (720, 512), (775, 470)], 5, True)
    return im, (0, 0)


def wulfric_sleep(im):
    brown = np.median(im[400:470, 700:790, :3].reshape(-1, 3), axis=0)
    paint(im, [(692, 280), (688, 320), (674, 352), (642, 392), (660, 412), (760, 400), (850, 408), (900, 402), (922, 392), (912, 360), (888, 340),
               (800, 330), (740, 318), (722, 296)], brown)
    fur(im, [(692, 276), (688, 318), (673, 352), (640, 394)][::-1], 15, 22)
    for x, y in ((722, 340), (738, 346), (755, 342), (820, 362), (838, 366), (856, 362)):
        stroke(im, [(x, y), (x - 2, y + 28)], 4, True)
    stroke(im, [(842, 326), (900, 340), (960, 352)], 5)
    under = im[650:738, 96:1757]                                              # gầm giường: vệt giấy sót trong mảng tối
    n, lab, st, _ = cv2.connectedComponentsWithStats((under[..., 2] > 45).astype(np.uint8), connectivity=8)
    speck = (st[:, cv2.CC_STAT_AREA] < 200) | (np.bincount(lab.ravel(), under[..., 0].ravel()) / st[:, cv2.CC_STAT_AREA] > 150)
    speck[0] = False
    under[speck[lab]] = (26, 20, 24, 255)
    im[746:, 96:1757, 3] = 0
    return im, (0, 0)


def gerwin_talk__shut(im):
    """Khẩu hình "khép" model vẽ vẫn hở răng và lưỡi: tô da kín, vẽ lại một nét miệng khép."""
    skin = np.median(im[262:275, 590:620, :3].reshape(-1, 3), axis=0)
    paint(im, [(574, 224), (585, 222), (600, 222), (616, 230), (631, 247), (629, 252), (612, 249), (590, 247), (573, 251)], skin)
    line = [(578, 235), (588, 233), (600, 234), (612, 238), (624, 246)]
    stroke(im, line, 6, True)
    stroke(im, [(610, 237), (618, 241), (625, 247)], 5, True)
    return im, (0, 0)


def gerwin_crouch(im):
    """Model vẽ ba tay: tay chạm đất, tay chống gối, và một tay nữa vươn ra trên lưỡi rìu. Bỏ tay thứ ba; mép vát của lưỡi rìu bị tách nhầm thành nền: trả lại."""
    knee = [(1250, 588), (1294, 611), (1301, 650), (1311, 697), (1292, 737), (1294, 758), (1288, 780)]
    wipe(im, [(1274, 540), (1271, 556), (1256, 580), (1252, 586), *[(x + 3, y - 1) for x, y in knee[1:]], (1300, 800), (1360, 930), (1373, 930),
              (1440, 932), (1509, 950), (1515, 960), (1586, 975), (1586, 560), (1400, 540)])
    stroke(im, knee, 7)
    stroke(im, [(1372, 932), (1440, 935), (1510, 953)], 7)
    blade = poly(im.shape, [(1291, 1148), (1250, 1192), (1308, 1235), (1360, 1254), (1418, 1265), (1425, 1200), (1432, 1148)]) * (1 - im[..., 3:] / 255)
    im[..., :3] = im[..., :3] * (1 - blade) + np.array((232, 236, 238), np.float32) * blade
    im[..., 3:] = np.maximum(im[..., 3:], 255 * blade + im[..., 3:] * (1 - blade))
    return im[:, :1518], (0, 0)


def odric_cry(im):
    """Quầng sáng vẽ liền trên giấy quanh đèn: bỏ (quầng sáng thật do flat.Glow thêm lúc dựng)."""
    lit = ((im[..., :3].max(axis=2) > 120) & (im[..., 3] > 0)).astype(np.uint8)
    lab = cv2.connectedComponents(lit, connectivity=4)[1]
    for x, y in ((12, 240), (70, 145), (170, 140), (90, 110), (190, 290)):
        if lab[y, x]:
            im[..., 3] = np.where(cv2.dilate((lab == lab[y, x]).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2) > 0, 0, im[..., 3])
    return im, (0, 0)


def ermyn_glad(im):
    """Bỏ bóng gạch dưới đất: hình này chạy và nhún, bóng vẽ liền sẽ nhún theo."""
    wipe(im, [(0, 1380), (862, 1380), (899, 1452), (908, 1505), (910, 1531), (922, 1549), (940, 1553), (959, 1549), (1004, 1518), (1032, 1513), (1062, 1489),
              (1092, 1456), (1160, 1456), (1160, 1600), (0, 1600)])
    return im[:1556], (0, 0)


def gerwin_climb(im):
    """Bỏ các bậc thang vẽ kèm: chỉ giữ mảng có màu cùng nét mực viền sát nó, và vạt áo trắng trong đa giác."""
    f = im[..., :3]
    paper = np.abs(f - (222, 240, 250)).max(axis=2) < 46
    body = (~paper & (f.max(axis=2) > 34) & (im[..., 3] > 128)).astype(np.uint8)
    body = cv2.morphologyEx(body, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    shirt = poly(im.shape, [(858, 756), (950, 824), (905, 905), (885, 912), (822, 968), (812, 955), (846, 800)])[..., 0] > 0.5
    keep = cv2.dilate(cv2.morphologyEx(body, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8)), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))) > 0
    keep = (keep & ~paper) | shirt
    keep[:500] = True
    keep[:1330, :450] = True                                                  # rìu và tay áo bên trái: không có bậc thang nào ở đó
    n, lab, st, _ = cv2.connectedComponentsWithStats(keep.astype(np.uint8), connectivity=8)
    keep &= st[lab, cv2.CC_STAT_AREA] > 3000
    im[..., 3] *= cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 0.8)
    ys, xs = np.where(im[..., 3] > 128)
    return im[:ys.max() + 6, :xs.max() + 6], (0, 0)


def gerwin_laydown(im):
    """Vệt sáng trên lưỡi rìu bị tách nhầm thành nền: trả lại."""
    a = poly(im.shape, [(1402, 1062), (1488, 1050), (1530, 1096), (1648, 1184), (1555, 1206), (1450, 1208), (1356, 1200), (1408, 1178),
                        (1468, 1150), (1448, 1090)]) * (1 - im[..., 3:] / 255)
    im[..., :3] = im[..., :3] * (1 - a) + np.array((232, 236, 238), np.float32) * a
    im[..., 3:] = np.maximum(im[..., 3:], 255 * a + im[..., 3:] * (1 - a))
    return im, (0, 0)


def embrace(im):
    """Vết máu model vẽ thành một chấm tròn: vẽ lại thành mảng loang như các hình khác."""
    paint(im, [(300, 62), (314, 52), (310, 38), (326, 44), (336, 30), (348, 40), (364, 32), (368, 46), (388, 46), (376, 58), (392, 68), (375, 72),
               (380, 90), (364, 80), (357, 100), (346, 82), (332, 94), (328, 78), (310, 82), (316, 68)], np.median(im[50:75, 325:355, :3].reshape(-1, 3), axis=0))
    return im, (0, 0)


def wulfric_cry(im):
    """Bàn tay xa nằm lạc trên chăn, không thấy cánh tay: cho chăn che đi. Gầm giường tô kín thành bóng tối."""
    brown = np.median(im[430:480, 960:1010, :3].reshape(-1, 3), axis=0)
    wipe(im, [(797, 299), (850, 311), (900, 319), (950, 326), (992, 333), (985, 300), (976, 262), (797, 262)])
    paint(im, [(800, 301), (850, 311), (900, 319), (950, 326), (992, 333), (972, 352), (930, 372), (880, 352), (820, 330)], brown)
    fur(im, [(797, 300), (850, 311), (900, 319), (950, 326), (992, 333)], 17, 11)
    for area in ([(88, 820), (430, 836), (1100, 862), (1486, 890), (1486, 988), (800, 962), (88, 918)], [(1583, 925), (1650, 822), (1776, 764), (1800, 772), (1812, 824), (1583, 966)]):
        a = poly(im.shape, area)[..., 0]
        wood = (im[..., 2] - im[..., 0] > 22) & (im[..., 2] > 60) & (im[..., 2] < 200) & (im[..., 3] > 128)
        wood = cv2.morphologyEx(wood.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
        im[(a > 0.5) & ~wood] = (26, 20, 24, 255)
    return im, (0, 0)


def hanging(im):
    """Giấy kem sót thành vệt mảnh giữa mép rèm và thanh treo: cho trong suốt."""
    top = im[20:75]
    top[(top[..., :3].min(axis=2) > 95) & (top[..., 2] > top[..., 0] - 4)] = 0
    return im, (0, 0)


def wake(im):
    """Cậu bé ngủ -> cậu bé nằm mở hé mắt: khe mắt giữa mi trên (vẽ mới) và nét mi dưới có sẵn, con ngươi đen to bị mi che nửa."""
    im = im.astype(np.float32)
    for low, up, (cx, cy, rx, ry), w in (
            ([(410, 116), (418, 121), (421, 134), (416, 149), (406, 162)], [(410, 116), (406.5, 125), (404.5, 138), (404.5, 151), (406, 162)], (411.5, 137, 9.5, 10), 6),
            ([(446, 57), (449, 65), (446, 76), (439, 84), (431, 88)], [(446, 57), (439, 60), (434, 67), (431, 77), (431, 88)], (438.5, 72.5, 8, 9), 5)):
        lens = low + up[::-1]
        paint(im, lens, (226, 236, 240))
        a = poly(im.shape, lens)
        t = np.linspace(0, 2 * np.pi, 40)
        a = a * poly(im.shape, np.stack([cx + rx * np.cos(t), cy + ry * np.sin(t)], 1))
        im[:] = im * (1 - a) + np.array((18, 14, 16, 255), np.float32) * a
        paint(im, [(cx - 1 + 2 * np.cos(k), cy - 5 + 2 * np.sin(k)) for k in t], (240, 244, 246))
        stroke(im, up, w, True)
        stroke(im, low, 3, True)
    return np.clip(np.round(im), 0, 255).astype(np.uint8)


def ermyn_window(im):
    """Model bỏ trắng mặt và cổ (lời dặn "mặt trắng bệch"): tô da nhợt, chừa lòng trắng mắt; môi hồng nhạt."""
    face = poly(im.shape, [(312, 30), (470, 30), (466, 200), (448, 262), (408, 280), (420, 345), (400, 362), (345, 362), (316, 300), (308, 190)])
    for eye in ([(372, 138), (384, 131), (404, 132), (414, 143), (402, 149), (388, 148), (378, 143)], [(446, 139), (451, 130), (462, 128), (462, 146), (454, 147)]):
        face = face * (1 - poly(im.shape, eye))
    a = face * np.clip((im[..., :3].min(axis=2, keepdims=True) - 170) / 45, 0, 1)            # mũ áo choàng xám, tóc, nét mực: chừa ra
    im[..., :3] = im[..., :3] * (1 - a) + im[..., :3] * np.array((0.735, 0.845, 0.965), np.float32) * a
    lips = poly(im.shape, [(408, 213), (422, 206), (434, 200), (447, 203), (449, 210), (445, 217), (440, 222), (430, 222), (421, 217)])
    im[..., :3] = im[..., :3] * (1 - lips) + im[..., :3] * np.array((0.80, 0.78, 0.93), np.float32) * lips
    return im, (0, 0)


def wulfric_sour(im):
    """Bàn tay xa thò lên sau chăn trông như tay lạc, lại kèm chùm tia nhỏ: xoá tia, kéo chăn phủ bàn tay."""
    brown = np.median(im[400:440, 760:800, :3].reshape(-1, 3), axis=0)
    edge = [(808, 303), (845, 309), (885, 314), (930, 323), (976, 331)]
    wipe(im, [(800, 220), *edge, (985, 326), (985, 220)])
    paint(im, [*edge, (972, 350), (945, 371), (925, 368), (905, 350), (840, 330)], brown)
    fur(im, edge, 17, 9)
    stroke(im, [(860, 344), (910, 352), (950, 362), (1000, 356)], 4, True)
    under = poly(im.shape, [(1650, 838), (1690, 812), (1778, 764), (1780, 800), (1700, 832), (1660, 846)])[..., 0] * np.clip((im[..., 0] - 90) / 60, 0, 1)
    im[..., :3] = im[..., :3] * (1 - under[..., None]) + np.array((26, 20, 24), np.float32) * under[..., None]            # giấy sót dưới gầm giường
    return im, (0, 0)


def toe(im):
    """Hai ngón chân bị tách nhầm thành nền: lót da xuống dưới."""
    a = np.maximum(poly(im.shape, [(956, 1656), (966, 1653), (977, 1662), (978, 1670), (972, 1677), (958, 1677)]),
                   poly(im.shape, [(934, 1660), (943, 1654), (951, 1668), (950, 1678), (938, 1680)]))
    out = np.dstack([np.full_like(im[..., :3], (160, 205, 245)), a[..., 0] * 255])
    out = pre(out)
    over(out, pre(im))
    return out, (0, 0)


def fell_head(im):
    """Model vẽ Fell tai dựng, mõm trơn như chó sói: thay bằng cái đầu xù, tai cụp của fell_sit (lấy cả vòng cổ), đặt khớp vòng cổ cũ."""
    from pathlib import Path
    sit = cv2.imread(str(Path(__file__).resolve().parents[1] / "art" / "comic" / "ch" / "fell_sit.png"), cv2.IMREAD_UNCHANGED).astype(np.float32)
    sit[..., 3:] *= poly(sit.shape, [(0, 0), (1020, 0), (1020, 400), (850, 395), (824, 440), (800, 478), (768, 497), (730, 502), (680, 492), (630, 468),
                                     (580, 430), (545, 390), (524, 352), (522, 322), (500, 300), (0, 300)])
    lo, hi = im[..., :3].min(axis=2), im[..., :3].max(axis=2)
    white = (np.clip((lo - 90) / 110, 0, 1) * (hi - lo < 60))[..., None]
    im[..., :3] *= 1 - white * (1 - np.array((178, 195, 199), np.float32) / (225, 245, 254))
    wipe(im, [(985, 0), (1000, 340), (1012, 392), (1050, 460), (1130, 530), (1200, 560), (1288, 548), (1350, 530), (1685, 500), (1685, 0)])
    a, b, c, d = (np.array(v, np.float64) for v in ((523, 335), (822, 438), (1000, 352), (1290, 545)))
    z = complex(*(d - c)) / complex(*(b - a))
    R = np.array([[z.real, -z.imag], [z.imag, z.real]])
    M = np.hstack([R, (c - R @ a)[:, None]]).astype(np.float32)
    over(im, cv2.warpAffine(pre(sit), M, (im.shape[1], im.shape[0]), flags=cv2.INTER_CUBIC))
    return im, (0, 0)


def gerwin_give(im):
    """Vòng khăn trắng vẽ thừa dưới bàn tay chống đất: xoá, chừa lại các ngón."""
    wipe(im, [(280, 1378), (345, 1352), (453, 1350), (457, 1384), (461, 1395), (456, 1408), (441, 1417), (435, 1432), (436, 1449), (449, 1457), (455, 1466), (470, 1473),
              (489, 1472), (503, 1465), (514, 1444), (526, 1420), (537, 1394), (541, 1394), (534, 1428), (522, 1448), (523, 1460), (533, 1470), (547, 1471),
              (558, 1466), (571, 1452), (582, 1428), (600, 1406), (640, 1413), (682, 1408), (686, 1385), (740, 1385), (740, 1491), (260, 1491)])
    near = im[1390:, 420:600]
    paper = (np.abs(near[..., :3] - np.array((222, 240, 250), np.float32)).max(2) < 34).astype(np.uint8)
    near[..., 3] *= 1 - cv2.GaussianBlur(paper.astype(np.float32), (0, 0), 0.5)
    wipe(im, [(425, 1461), (600, 1461), (600, 1491), (425, 1491)])
    stroke(im, [(541, 1392), (537, 1412), (533, 1432), (526, 1445)], 5)
    return im, (0, 0)


def ermyn_sink(im):
    """Model phun một mảng xám như vết bầm lên mặt: trả về màu da, giữ nguyên nét mực."""
    skin = np.array((184, 212, 246), np.float32)
    m = cv2.GaussianBlur(poly(im.shape, [(722, 205), (742, 178), (780, 158), (930, 160), (935, 235), (912, 265), (880, 300), (838, 345), (800, 350), (770, 330), (728, 262)]), (0, 0), 1.2)
    y = im[..., :3].mean(2)
    grey = np.clip((66 - (im[..., 2] - im[..., 0])) / 22, 0, 1)
    new = skin * np.clip(y / 128, 0, 1)[..., None]
    a = (grey * m)[..., None]
    im[..., :3] = im[..., :3] * (1 - a) + new * a
    return im, (0, 0)


def gerwin_hurt(im):
    """Vết thương trên vai: bỏ các giọt máu chảy, chỉ để một vết thấm sẫm."""
    cloth = im[700, 470, :3].copy()
    paint(im, [(434, 480), (456, 462), (556, 462), (556, 650), (425, 690)], cloth)
    paint(im, [(412, 546), (436, 546), (436, 572), (412, 572)], cloth)
    t = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    r = 1 + 0.10 * np.sin(3 * t + 1) + 0.07 * np.sin(5 * t) + 0.04 * np.sin(9 * t + 2)
    for k, colour in ((1.0, (48, 50, 128)), (0.72, (28, 30, 92))):
        paint(im, np.stack([484 + 50 * k * r * np.cos(t), 545 + 62 * k * r * np.sin(t)], 1), colour)
    return im, (0, 0)


def odric_seize(im):
    """Bàn tay thứ ba trên vai cậu bé (Odric đã một tay cầm dao, một tay ôm ngực cậu): xoá, vẽ lại đường vai áo. Vết bẩn trên lưỡi dao: xoá."""
    top = [(421, 560), (429, 542), (444, 527), (464, 515), (484, 508), (500, 505)]
    cloth = im[600, 460, :3].copy()
    wipe(im, [(420, 560), (418, 545), (432, 521), (452, 504), (470, 495), (500, 497), *top[::-1]])
    paint(im, [*top, (498, 512), (503, 526), (514, 541), (502, 555), (482, 559), (470, 568), (449, 582), (436, 576), (424, 562)], cloth)
    stroke(im, [(448, 584), (449, 566), (455, 548)], 6, True)
    stroke(im, [(418, 568), *top[1:], (503, 505)], 5)
    paint(im, [(71, 507), (80, 505), (101, 520), (99, 534), (92, 540), (84, 530), (72, 516)], (216, 230, 232))
    return im, (0, 0)


def locks(im, lock):
    """Lấp mái tóc bạc bị khoét thủng: trong đa giác lock (theo viền tóc), chỗ trong suốt thành màu tóc sáng, nét vẽ giữ nguyên."""
    m = np.zeros(im.shape[:2], np.uint8)
    cv2.fillPoly(m, [np.array(lock, np.int32)], 255, cv2.LINE_AA)
    m = m.astype(np.float32)[..., None] / 255
    a = im[..., 3:].astype(np.float32) / 255
    full = im[..., :3] * a + np.array([222, 249, 255], np.float32) * (1 - a)                # chỗ thủng: màu tóc sáng
    out = im.astype(np.float32)
    na = np.maximum(a, m)
    out[..., :3] = np.where(m > 0.02, full, out[..., :3])
    out[..., 3:] = na * 255
    im[:] = out.clip(0, 255).astype(np.uint8)


def odric_strike(im):
    """Mái tóc bay cùng màu giấy, viền có chỗ hở nên bị khoét thủng khi tách nền: lấp lại bằng màu tóc trong đường viền tóc."""
    lock = [(340, 383), (325, 366), (328, 347), (345, 331), (365, 314), (385, 300), (398, 285), (393, 302), (380, 320), (400, 312), (420, 300), (445, 287),
            (470, 281), (490, 279), (520, 282), (545, 285), (556, 281), (548, 288), (525, 293), (500, 300), (482, 310), (505, 312), (530, 320), (545, 320),
            (565, 312), (585, 295), (605, 277), (625, 266), (650, 261), (675, 264), (694, 276), (675, 268), (655, 264), (635, 274), (615, 293), (600, 315),
            (640, 297), (670, 294), (700, 298), (740, 312), (775, 314), (795, 301), (785, 318), (760, 330), (720, 330), (697, 332), (720, 345), (750, 362),
            (780, 369), (811, 361), (795, 374), (770, 378), (752, 375), (762, 386), (790, 394), (820, 385), (843, 370), (830, 392), (805, 410), (780, 415),
            (758, 411), (741, 407), (763, 425), (800, 437), (825, 430), (844, 414), (835, 435), (815, 455), (797, 467), (820, 463), (840, 468), (854, 479),
            (830, 473), (800, 480), (775, 500), (750, 512), (725, 512), (705, 507), (690, 498), (702, 518), (720, 530), (745, 528), (725, 537), (700, 538),
            (675, 532), (655, 515), (635, 509), (610, 511), (585, 520), (540, 526), (505, 505), (500, 470), (485, 455), (440, 440), (430, 415), (427, 392), (400, 372), (370, 380)]
    locks(im, lock)
    return im, (0, 0)


def odric_rage(im):
    """Cận mặt Odric gào: mái tóc bị khoét thủng như odric_strike."""
    locks(im, [(152, 195), (136, 165), (133, 130), (145, 100), (168, 76), (190, 64), (172, 105), (166, 134), (190, 105), (222, 74), (260, 60), (300, 47),
               (360, 40), (412, 42), (375, 58), (400, 58), (450, 65), (500, 78), (550, 88), (600, 112), (640, 140), (680, 180), (715, 225), (730, 258),
               (760, 270), (800, 268), (820, 252), (805, 271), (770, 285), (728, 281), (728, 310), (745, 345), (756, 400), (755, 470), (765, 505), (785, 522),
               (810, 529), (840, 517), (825, 535), (800, 540), (823, 545), (800, 557), (818, 560), (790, 578), (747, 573), (770, 592), (800, 605), (750, 625),
               (790, 620), (812, 635), (810, 652), (795, 635), (770, 632), (782, 655), (773, 684), (760, 660), (730, 650), (700, 668), (660, 655), (620, 610),
               (640, 590), (640, 440), (560, 450), (520, 475), (470, 460), (425, 400), (410, 340), (420, 200), (390, 180), (340, 165), (250, 185), (180, 200)])
    return im, (0, 0)


def wulfric_fall(im):
    """Đầu các ngón chân gần vẽ thành những chấm như con mắt: tô da phủ đi. Tóc vàng nhạt hơn các hình khác của cậu bé: đưa về cùng màu."""
    skin = (160, 192, 232)
    for x, y, rx, ry in ((1068, 1090, 11, 13), (1050, 1112, 6, 6), (1041, 1133, 8, 8), (1029, 1156, 7, 9)):
        t = np.linspace(0, 2 * np.pi, 20)[:-1]
        paint(im, [(x + rx * np.cos(k), y + ry * np.sin(k)) for k in t], skin)
    for q in ([(80, 1085), (200, 1055), (354, 1045), (372, 1072), (400, 1093), (450, 1105), (485, 1112), (500, 1130), (120, 1130)], [(905, 1124), (960, 1080), (1030, 1118), (990, 1140), (955, 1156)],
              [(780, 1185), (900, 1245), (985, 1290), (960, 1297), (780, 1230)]):   # giấy sót giữa các vạch bóng dưới đất: cho thành bóng
        m = (poly(im.shape, q)[..., 0] > 0) & (im[..., :3].min(axis=2) > 200)
        m = (cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ((im[..., 2] - im[..., 0] < 45) | m)
        m &= poly(im.shape, q)[..., 0] > 0
        im[m, :3] = (6, 6, 8)
    h = im[:340, 400:780, :3]
    r = h[..., 2] + 1
    a = np.clip((0.70 - h[..., 0] / r) / 0.05, 0, 1) * np.clip((h[..., 1] / r - 0.84) / 0.02, 0, 1)
    a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 0.8)[..., None]
    h[:] = h * (1 - a) + h * np.array(HAIR_FALL, np.float32) * a
    return im, (0, 0)


def ermyn_home(im):
    """Đường về nhà: model vẽ khoé miệng trễ xuống; vẽ lại thành nụ cười nhẹ, mệt mà vui."""
    paint(im, [(219, 214), (232, 212), (252, 213), (276, 222), (290, 226), (287, 244), (262, 242), (240, 241), (221, 242)], (165, 203, 246))
    paint(im, [(226, 229), (232, 223), (240, 225), (250, 222), (264, 227), (258, 235), (242, 236)], (140, 172, 222))
    stroke(im, [(223, 228), (232, 233), (246, 236), (262, 234), (282, 223)], 4, True)
    stroke(im, [(278, 217), (284, 222), (286, 229)], 3, True)
    return im, (0, 0)


def ermyn_pardon(im):
    """Lời tha thứ phải hiền: chân mày xếch như cười mỉa, vẽ lại thành một nét cong nhẹ."""
    paint(im, [(366, 146), (372, 136), (385, 134), (402, 136), (424, 145), (441, 156), (438, 167), (424, 165), (405, 152), (388, 147), (377, 148)], (165, 203, 246))
    stroke(im, [(380, 153), (394, 143), (412, 140), (428, 143), (439, 150)], 7, True)
    return im, (0, 0)


def fell_drink(im):
    """Model vẽ thêm một góc bệ đá cụt dưới mõm Fell: bỏ đi, thay bằng chậu gỗ đựng nước."""
    wipe(im, [(880, 705), (897, 725), (905, 742), (950, 772), (1010, 784), (1050, 784), (1078, 776), (1092, 760), (1092, 700), (1400, 690), (1400, 1100), (880, 1100)])
    im[:] = np.where(im[..., 3:] > 0, im, 0)
    h, w = im.shape[:2]
    c, rx, ry, base = (985, 768), 158, 34, 925
    ang = np.linspace(0, np.pi, 40)
    front = [(c[0] + rx * np.cos(a), c[1] + ry * np.sin(a)) for a in ang]
    muzzle = im.copy()
    ring = lambda k=1.0: [(c[0] + rx * k * np.cos(a), c[1] + ry * k * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 80)]
    ink, wood, dark, water = (8, 6, 6), (66, 98, 150), (44, 66, 106), (176, 150, 112)
    paint(im, ring(1.03), ink)
    paint(im, ring(0.98), wood)
    paint(im, [(c[0] + 138 * np.cos(a), c[1] + 6 + 24 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 80)], ink)
    paint(im, [(c[0] + 134 * np.cos(a), c[1] + 7 + 21 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 80)], water)
    a = muzzle[..., 3:] / 255 * poly(im.shape, [(0, 0), (1400, 0), (1400, 779), (0, 779)])
    im[:] = im * (1 - a) + muzzle * a                                       # mõm chạm mặt nước
    im[..., 3] = np.maximum(im[..., 3], muzzle[..., 3] * a[..., 0])
    stroke(im, [(1000, 790), (1040, 793), (1085, 786)], 4, True)
    side = [(x, y) for x, y in front] + [(c[0] - 118, base - 18), (c[0] - 60, base), (c[0] + 60, base), (c[0] + 118, base - 18)]
    paint(im, side, wood)
    for x in (-104, -52, 4, 60, 108):                                       # các thanh gỗ
        y0 = c[1] + ry * (1 - (x / rx) ** 2) ** 0.5
        stroke(im, [(c[0] + x, y0 + 3), (c[0] + x * 0.80, base - 4)], 4)
    band = lambda t: [(c[0] + (rx - 40 * t) * np.cos(a), c[1] + (base - c[1] - 34) * t + ry * np.sin(a)) for a in ang]
    paint(im, band(0.42) + band(0.58)[::-1], dark)
    stroke(im, band(0.42), 4)
    stroke(im, band(0.58), 4)
    stroke(im, side[39:] + side[:1], 7)
    stroke(im, front, 7)
    return im[:962, :1160], (0, 0)


def ragnald_boy(im):
    """Nét thớ trắng trên áo choàng đen dày hơn hẳn các hình Ragnald khác: dìm xuống xám đậm."""
    a = poly(im.shape, [(580, 185), (640, 100), (760, 145), (785, 300), (700, 385), (715, 560), (835, 600), (895, 500), (960, 440), (1295, 640), (1105, 692), (1075, 672), (960, 727), (860, 708), (775, 768), (680, 640), (604, 402), (575, 335)])
    v = im[..., :3]
    a = a * ((v.max(2) - v.min(2)) < 45)[..., None]
    im[..., :3] = v * (1 - a) + v * 0.30 * a
    return im, (0, 0)


def wulfric_well(im):
    """Má hồng loè loẹt hơn các hình khác của cậu bé: đưa gần về màu da."""
    skin = np.array((165, 203, 246), np.float32)
    v = im[..., :3]
    for c, r in (((276, 262), 78), ((408, 262), 44)):
        yy, xx = np.mgrid[:im.shape[0], :im.shape[1]]
        a = ((xx - c[0]) ** 2 + (yy - c[1]) ** 2 < r * r) & (v[..., 2] > 222) & (v[..., 1] > 135) & (v[..., 0] < 190)
        a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1.2)[..., None] * 0.8
        im[..., :3] = v = v * (1 - a) + skin * a
    paint(im, [(189, 321), (207, 317), (210, 331), (195, 335)], (165, 203, 246))
    return im, (0, 0)


def ashild_embrace(im):
    """Hai chỗ còn màu giấy: đầu ngón tay trên má và khe dưới cằm Ermyn -> màu da."""
    for x0, y0, x1, y1 in ((886, 222, 914, 280), (944, 332, 980, 370)):
        part = im[y0:y1, x0:x1]
        paper = (part[..., :3].min(2) > 195) & (part[..., 3] > 128)
        part[paper, :3] = (150, 190, 238)
    return im, (0, 0)


def ride_home(im):
    """Chân ngựa còn sót màu nâu của ảnh mẫu -> xám; áo cậu bé và tóc Gerwin về đúng màu các cảnh khác; bỏ cụm bụi sau vó."""
    b, g, r = im[..., 0], im[..., 1], im[..., 2]
    h, w = b.shape
    yy, xx = np.mgrid[0:h, 0:w]
    y = im[..., :3].mean(2)
    legs = (yy > 850) & (r - b > 8) & (y < 185)
    grey = np.clip(y * 1.75, 0, 178)[..., None] * np.array((0.97, 1.0, 1.0))
    im[legs, :3] = grey[legs]
    boy = np.zeros((h, w), np.uint8)
    cv2.fillPoly(boy, [np.array([(570, 335), (640, 335), (680, 340), (712, 372), (640, 392), (650, 452), (704, 440), (700, 480), (640, 530), (560, 520)], np.int32)], 1)
    blue = (boy > 0) & (b - r > 45)
    im[blue, :3] = np.clip(im[blue, :3] * np.array((1.38, 1.62, 2.9)), 0, 255)
    hair = (yy < 200) & (r > 170) & (g - b > 80)
    im[hair, 1] *= 0.87
    im[hair, 0] *= 0.75
    im[(yy > 1100) & ((xx > 1196) | ((yy > 1175) & (xx > 1169))), 3] = 0
    return im, (0, 0)


def ragnald_tell(im):
    """Ragnald kể về mộ của Wynna (s3-3) = ragnald_hope bỏ cái túi (cảnh sau không đeo túi): phủ vạt áo đen, nối thắt lưng."""
    cloth, belt = np.median(im[1120:1180, 440:540, :3].reshape(-1, 3), axis=0), np.median(im[862:884, 396:408, :3].reshape(-1, 3), axis=0)
    paint(im, [(412, 846), (580, 840), (608, 842), (616, 900), (622, 1040), (590, 1070), (450, 1085), (412, 1060)], cloth)
    paint(im, [(396, 849), (470, 846), (573, 838), (574, 886), (470, 896), (396, 897)], belt)
    stroke(im, [(396, 848), (470, 845), (574, 837)], 5)
    stroke(im, [(396, 897), (470, 897), (574, 887)], 5)
    paint(im, [(574, 836), (612, 800), (624, 860), (628, 1030), (612, 1046), (590, 1000), (582, 900)], (4, 4, 4))
    for pts in ([(450, 900), (452, 1000), (458, 1130)], [(520, 895), (530, 1010), (552, 1160)]):
        stroke(im, pts, 5, True)
    return im, (0, 0)


def linen(im, dx=0):
    """Dải vải lanh đỡ cánh tay bị thương của Gerwin (model chỉ vẽ dải vắt vai, cẳng tay để trần): bọc khuỷu và cẳng tay, chừa bàn tay."""
    q = lambda pts: [(x + dx, y) for x, y in pts]
    edge = [(171, 664), (196, 632), (240, 608), (290, 602), (350, 610), (425, 604), (452, 588), (466, 616), (470, 655), (460, 694), (418, 708), (340, 736), (250, 752), (190, 744), (173, 712)]
    paint(im, q(edge), (206, 226, 236))
    paint(im, q([(176, 706), (250, 722), (340, 706), (420, 680), (466, 668), (460, 694), (418, 708), (340, 736), (250, 752), (190, 744)]), (176, 198, 210))
    for a, b, c in (((190, 694), (290, 694), (404, 642)), ((246, 644), (350, 646), (448, 606)), ((290, 718), (380, 702), (458, 662)), ((194, 664), (232, 662), (266, 640))):
        t = np.linspace(0, 1, 12)[:, None]
        a, b, c = (np.array(v, float) for v in (a, b, c))
        stroke(im, q([tuple(v) for v in a * (1 - t) ** 2 + 2 * b * t * (1 - t) + c * t * t]), 4.5, True)
    stroke(im, q(edge + edge[:1]), 7)


def gerwin_glad(im):
    """Bọc vải cánh tay đau; lông mày cau (Gerwin vui, giao hoà với bạn) vẽ lại thành cong lên."""
    linen(im)
    skin = (150, 190, 246)
    skin = tuple(np.median(im[150:185, 500:520, :3].reshape(-1, 3), axis=0))
    paint(im, [(449, 130), (460, 118), (482, 112), (505, 116), (524, 126), (529, 112), (540, 112), (544, 128), (538, 147), (528, 158), (512, 157), (510, 146), (505, 139), (480, 137), (456, 139)], skin)
    paint(im, [(541, 133), (556, 120), (571, 113), (575, 121), (566, 133), (552, 140), (545, 142)], skin)
    stroke(im, [(464, 147), (476, 140), (490, 138), (502, 140), (511, 148)], 5, True)
    stroke(im, [(546, 143), (555, 137), (566, 137)], 4, True)
    stroke(im, [(457, 124), (470, 112), (488, 107), (505, 110), (518, 119)], 9, True)
    stroke(im, [(546, 116), (555, 107), (566, 107)], 7, True)
    return im, (0, 0)


def gerwin_pare(im):
    linen(im, -18)
    return im, (0, 0)


HAIR_FALL = (0.70, 0.79, 0.87)

FIX = {f.__name__: f for f in (ashild_embrace, ride_home, gerwin_glad, gerwin_pare, fell_drink, ragnald_boy, wulfric_well, ermyn_home, ermyn_pardon, wulfric_fall, odric_strike, odric_rage, odric_seize, gerwin_give, ermyn_sink, gerwin_hurt, ermyn_window, wulfric_sour, fell_head, hanging, gerwin_climb, gerwin_laydown, embrace, wulfric_cry, gerwin_crouch, odric_cry, ermyn_glad, ermyn_walk, gerwin_notch, wulfric_bed, wulfric_sleep, gerwin_talk__shut)}


FIX.update(dict.fromkeys(("ermyn_cup", "ermyn_fright"), toe))


def retouch(name, im, box):
    """im: BGRA vừa tách nền; trả về (im đã sửa, khung cắt đã dời theo)."""
    for x, y in PAPER.get(name, ()):
        f = im[..., :3].astype(np.int16)
        paper = ((np.abs(f - (222, 240, 250)).max(axis=2) < 40) & (im[..., 3] > 240)).astype(np.uint8)
        lab = cv2.connectedComponents(paper, connectivity=4)[1]
        if lab[y, x] == 0:
            print(f"  {name}: điểm ({x}, {y}) không nằm trên giấy")
            continue
        hole = cv2.dilate((lab == lab[y, x]).astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2)
        im[..., 3] = np.where(hole > 0, 0, im[..., 3])
    if name in FIX:
        out, (px, py) = FIX[name](im.astype(np.float32).copy())
        box = [box[0] - px, box[1] - py, box[0] - px + out.shape[1], box[1] - py + out.shape[0]]
        im = np.clip(np.round(out), 0, 255).astype(np.uint8)
    return im, box


def stand():
    """gerwin_sling = thân gerwin_glad giấu tay lành dưới áo choàng + cái đầu nghiêm của bản vẽ gerwin_sling (bản ấy băng nhầm tay)."""
    from pathlib import Path
    ch = Path(__file__).resolve().parents[1] / "art" / "comic" / "ch"
    raw = ch / "gerwin_sling_raw.png"
    if not raw.exists():
        (ch / "gerwin_sling.png").rename(raw)
    im = cv2.imread(str(ch / "gerwin_glad.png"), -1).astype(np.float32)
    head = cv2.imread(str(raw), -1).astype(np.float32)
    cloak = np.median(im[850:950, 100:140, :3].reshape(-1, 3), axis=0)
    wipe(im, [(664, 560), (680, 540), (1100, 480), (1100, 720), (656, 700)])
    paint(im, [(566, 505), (600, 512), (640, 530), (664, 565), (657, 900), (640, 900), (560, 700), (566, 600)], cloak)
    stroke(im, [(647, 490), (656, 525), (664, 565), (663, 700), (657, 905)], 7)
    for pts in ([(585, 470), (600, 600), (598, 820)], [(615, 500), (628, 640), (626, 860)], [(570, 520), (574, 640), (562, 740)]):
        stroke(im, pts, 6, True)
    area = [(320, 0), (640, 0), (640, 301), (520, 304), (470, 287), (430, 252), (410, 236), (398, 232), (392, 212), (320, 206)]
    wipe(im, area)
    M = np.array([[1, 0, -28], [0, 1, -16]], np.float32)
    layer = cv2.warpAffine(pre(head), M, (im.shape[1], im.shape[0]))
    over(im, layer * poly(im.shape, area))
    im = im[:, :700]
    cv2.imwrite(str(ch / "gerwin_sling.png"), np.clip(im, 0, 255).astype(np.uint8))


def tell():
    """python tools/comic_retouch.py: tạo ragnald_tell cùng các khẩu hình từ ragnald_hope."""
    import json
    from pathlib import Path
    ch = Path(__file__).resolve().parents[1] / "art" / "comic" / "ch"
    for v in ("", "__half", "__shut", "__open"):
        im = cv2.imread(str(ch / f"ragnald_hope{v}.png"), -1).astype(np.float32)
        cv2.imwrite(str(ch / f"ragnald_tell{v}.png"), np.clip(ragnald_tell(im)[0], 0, 255).astype(np.uint8))
    boxes = json.loads((ch / "boxes.json").read_text())
    boxes["ragnald_tell"] = boxes["ragnald_hope"]
    (ch / "boxes.json").write_text(json.dumps(boxes, indent=1))


def raw(ch, name):
    """Bản vừa tách nền (giữ lại thành <name>_raw.png ở lần chạy đầu)."""
    if not (ch / f"{name}_raw.png").exists():
        (ch / f"{name}.png").rename(ch / f"{name}_raw.png")
    return cv2.imread(str(ch / f"{name}_raw.png"), -1)


def gift():
    """ragnald_sword: model vẽ vỏ gươm nhọn cả hai đầu; phần bên phải chắn tay thành chuôi có núm tròn."""
    from pathlib import Path
    ch = Path(__file__).resolve().parents[1] / "art" / "comic" / "ch"
    im = raw(ch, "ragnald_sword")
    y0, y1, up, down = 850, 912, im[848].astype(np.float32), im[914].astype(np.float32)
    for y in range(y0, y1):                                                  # áo choàng phía sau: nối nếp gấp ở trên với ở dưới
        t = (y - y0) / (y1 - y0)
        im[y, 1070:] = (up * (1 - t) + down * t)[1070:]
        edge = round(1207 + 6 * t)
        im[y, edge - 6:edge] = (8, 6, 6, 255)
        im[y, edge:] = 0
    b, g, r = (im[..., i].astype(int) for i in range(3))
    red = (r > 70) & (r > g * 2)
    red[:, :800] = False
    im[red] = np.dstack([np.full(red.shape, 38), np.full(red.shape, 58), np.full(red.shape, 92), np.full(red.shape, 255)])[red]
    cv2.rectangle(im, (1060, 860), (1080, 902), (8, 6, 6, 255), -1)
    cv2.circle(im, (1086, 881), 30, (160, 156, 150, 255), -1, cv2.LINE_AA)
    cv2.circle(im, (1086, 881), 30, (8, 6, 6, 255), 9, cv2.LINE_AA)
    pale = im[820:1300, 1096:1110]
    pale[..., :3] = np.minimum(pale[..., :3], 22)
    cv2.imwrite(str(ch / "ragnald_sword.png"), im)


def hands():
    """clasp: model cho Gerwin bắt bằng chính cánh tay bị thương, bỏ mất dây treo. Ghép Ragnald và hai bàn tay đang nắm với hình gerwin_glad."""
    import json
    from pathlib import Path
    ch = Path(__file__).resolve().parents[1] / "art" / "comic" / "ch"
    im = raw(ch, "clasp")
    pts = lambda p: [np.array(p, np.int32)]
    ink, cloth = (6, 5, 5, 255), (24, 23, 23, 255)
    cv2.fillPoly(im, pts([(1086, 885), (1179, 885), (1179, 1100), (1100, 1100)]), (0, 0, 0, 0))          # bao gươm thò sau áo choàng
    cv2.fillPoly(im, pts([(770, 533), (806, 533), (806, 560), (840, 562), (900, 606), (924, 612), (922, 690), (912, 706), (894, 734), (850, 720),
                          (806, 700), (800, 612), (776, 612)]), cloth)                                   # chuôi gươm trên thắt lưng (trao gươm rồi)
    for a, b in (((766, 561), (926, 557)), ((768, 602), (926, 598))):
        cv2.line(im, a, b, ink, 4, cv2.LINE_AA)
    cv2.rectangle(im, (786, 566), (834, 598), (40, 190, 235, 255), 6, cv2.LINE_AA)
    cv2.line(im, (788, 582), (812, 582), (40, 190, 235, 255), 5, cv2.LINE_AA)
    for a, b in (((806, 610), (800, 712)), ((848, 608), (842, 715)), ((880, 606), (868, 725)), ((924, 606), (915, 704)), ((915, 704), (893, 742))):
        cv2.line(im, a, b, ink, 4, cv2.LINE_AA)
    im[:, :478] = 0
    man = cv2.imread(str(ch / "gerwin_glad__shut.png"), -1)
    man[480:700, 853:] = 0
    k, off = 1.362, (851 - 480 * 1.362, 620 - 546 * 1.362)
    up = 124
    w, h = int(im.shape[1] * k + off[0]) + 2, int(im.shape[0] * k + off[1]) + up + 2
    f = im.astype(np.float32)
    f[..., :3] *= f[..., 3:] / 255
    lord = cv2.warpAffine(f, np.array([[k, 0, off[0]], [0, k, off[1] + up]], np.float32), (w, h), flags=cv2.INTER_CUBIC)
    lord = np.clip(lord, 0, 255)
    base = np.zeros((h, w, 4), np.float32)
    m = man.astype(np.float32)
    m[..., :3] *= m[..., 3:] / 255
    base[up:up + m.shape[0], :m.shape[1]] = m[:h - up]
    a = base[..., 3:] / 255                                                  # Gerwin đè lên cổ tay: mép ống tay che chỗ nối
    out = base + lord * (1 - a)
    out[..., :3] /= np.maximum(out[..., 3:], 1) / 255
    out = np.clip(out, 0, 255).astype(np.uint8)
    ys, xs = np.where(out[..., 3] > 20)
    out = out[ys.min():ys.max() + 1, xs.min():xs.max() + 1].copy()
    for p in ([(848, 692), (846, 702), (842, 716)], [(842, 746), (846, 758), (850, 772)]):                 # khép viền ống tay ở cổ tay
        cv2.polylines(out, pts(p), False, ink, 6, cv2.LINE_AA)
    cv2.imwrite(str(ch / "clasp.png"), out)


if __name__ == "__main__":
    tell()
    stand()
    gift()
    hands()
