"""Cảnh s1-1 dựng 2D kiểu sách tranh: phông nền là tranh có sẵn (phạm vi công cộng), nhân vật sinh một lần.

Khung hình 12 fps. sh1 1-84 | sh2 85-216 | sh3 217-324 | sh4 325-468 | sh5 469-708 | sh6 709-900 | sh7 901-1056 |
sh8 1057-1224 | sh9 1225-1428 | sh10 1429-1728.
"""
import json
from pathlib import Path

from cwb import flat

NAME = "s1-1"
FPS = 12
ART = Path(__file__).resolve().parents[1] / "art"
# hoàng hôn ở sh9; ánh lửa bập bùng ở sh10
GRADE = ([(1224, (1, 1, 1)), (1225, (1.12, 0.88, 0.70)), (1428, (1.04, 0.74, 0.60)), (1429, (1.0, 0.95, 0.88))]
         + [(f, ((1.04, 0.97, 0.90), (0.96, 0.90, 0.82), (1.0, 0.94, 0.86))[(f // 5) % 3]) for f in range(1434, 1729, 5)])


def build():
    voice = json.loads((ART.parent / "audio" / f"{NAME}.json").read_text())
    said = {ln["shot"]: ln for ln in voice["lines"] if ln["who"] == "Ermyn"}
    gsaid = {ln["shot"]: ln for ln in voice["lines"] if ln["who"] == "Gerwin"}
    sc = flat.new_scene(fps=FPS)
    bg = flat.Plate("meadow", ART / "bg" / "farmhouse-behind-trees_nathe-1790.jpg")
    well = flat.Cutout("elder-well", ART / "ch" / "elder-well.png", bg, 0.060)
    P = lambda n, h, **k: flat.Puppet(n, ART / "ch" / f"{n}.png", bg, h, **k)
    fell = P("fell-1_sit", 0.082, only=("spine", "head"))
    gerwin = P("gerwin-1_stand", 0.158)
    look = P("gerwin-1_look", 0.158)
    wife = P("dale-wife_carry", 0.150)
    walk, beckon = P("ermyn-1_walk", 0.165), P("ermyn-1_beckon", 0.165)
    for pup in (walk, beckon):
        for k in ("blink", "half", "open"):
            pup.variant(k, ART / "ch" / f"{pup.mesh.name}__{k}.png")
    kneel = P("dale-wife_kneel", 0.098, only=("spine", "head"))
    tend = P("ermyn-1_kneel", 0.090)
    well.show(1).at(1, 0.475, 0.895, squash=0.6)

    # sh1 (7s): toàn cảnh, máy hạ chậm từ trời xuống bãi cỏ có cái giếng; chưa có ai
    flat.camera(sc, 1, bg, 0.50, 0.40, 0.95)
    flat.camera(sc, 84, bg, 0.49, 0.65, 0.70)

    # sh2 (11s): Gerwin và Fell bên giếng; người mẹ bế con từ mép trái đi lên
    flat.camera(sc, 85, bg, 0.46, 0.745, 0.62)
    flat.camera(sc, 216, bg, 0.45, 0.755, 0.57)
    gerwin.show(85).at(85, 0.585, 0.905)
    fell.show(85).at(85, 0.535, 0.915)
    for f, d in ((85, 0), (100, 1.2), (118, 0), (134, 1.2), (146, 0)):   # Gerwin thở, đầu hơi đưa
        gerwin.pose(f, spine=d * 0.6, head=-d * 2, arm_L=d, arm_R=-d)
    for f, d in ((85, 0), (104, -3), (118, 2), (124, 9), (140, 9), (150, 6), (176, 8), (200, 5), (216, 7)):
        fell.pose(f, head=d, spine=d * 0.15)                              # Fell nghển đầu lên khi nghe tiếng người
    gerwin.show(146, False)                                               # Gerwin quay đầu nhìn ra đường: đổi dáng
    look.show(146).at(146, 0.585, 0.905)
    for f, d in ((146, 0), (156, 3), (176, 1), (196, 3.5), (216, 2)):
        look.pose(f, head=d, spine=d * 0.3, arm_R=-d * 0.6)
    wife.show(85)
    wife.walk(85, 216, (0.13, 0.925), (0.36, 0.915), step=5, bob=0.003, rock=1.0, stride=7)

    # sh3 (9s): Ermyn từ phía nhà bước lại gần, giơ tay gọi người mẹ
    for c in (look, fell, wife, well):
        c.show(217, False)
    flat.camera(sc, 217, bg, 0.30, 0.705, 0.36)
    flat.camera(sc, 324, bg, 0.31, 0.715, 0.33)
    a, b, n = (0.285, 0.800), (0.320, 0.905), 244
    t = (n - 217) / (324 - 217)
    mid = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    smid = 0.62 + (1.25 - 0.62) * t
    walk.show(217).walk(217, n, a, mid, scale=(0.62, smid), stride=4, swing=4, rock=1.2)
    walk.blink(218)
    walk.show(n, False)
    beckon.show(n).walk(n, 324, mid, b, scale=(smid, 1.25), stride=3, rock=1.0)
    for i, f in enumerate(range(n, 325, 4)):                             # vẫy tay gọi
        d = (-1) ** i
        beckon.pose(f, forearm_R=13 * d, arm_R=4 * d, forearm_L=-3 * d)
    walk.lipsync(voice, said["s1-1-sh3"], f1=n - 1)                       # "Give him here, goodwife..." theo giọng đọc
    beckon.lipsync(voice, said["s1-1-sh3"], f0=n)
    beckon.blink(288, 312)

    # sh4 (12s): cận cảnh trên bãi cỏ. Người mẹ quỳ ôm con; Ermyn quỳ bên cạnh, vươn tay tới đứa bé.
    beckon.show(325, False)
    flat.camera(sc, 325, bg, 0.410, 0.862, 0.25)
    flat.camera(sc, 468, bg, 0.410, 0.858, 0.215)
    kneel.show(325).at(325, 0.372, 0.930)
    tend.show(325).at(325, 0.450, 0.932)
    # Ermyn: tay co lại rồi vươn ra đặt lên đứa bé; đầu gật theo nhịp câu nói
    for f, arm, fore, sp in ((325, -12, -24, -3), (346, 0, 0, 0), (372, 3, 4, 1), (396, 0, -3, 0), (430, 4, 5, 1.5), (468, 2, 2, 1)):
        tend.pose(f, arm_R=arm, forearm_R=fore, spine=sp)
    tend.nod(voice, said["s1-1-sh4"])                                    # mặt cúi nghiêng, không có miệng: gật theo giọng
    # người mẹ: cúi nhìn con, ngẩng lên nhìn Ermyn rồi lại cúi
    for f, hd, sp in ((325, 0, 0), (350, -3, -0.5), (380, 7, 1), (420, 8, 1.2), (446, 0, 0), (468, -2, 0)):
        kneel.pose(f, head=hd, spine=sp)

    # ---------------- sh5 (20s): Ermyn ngồi ghế, đưa Chén cho đứa bé; cơn sốt chuyển sang cô ----------------
    sit = P("ermyn-1_sit", 0.118).variant("open", ART / "ch" / "ermyn-1_sit__open.png")
    gerwin.variant("open", ART / "ch" / "gerwin-1_stand__open.png")
    tend.show(469, False)
    flat.camera(sc, 469, bg, 0.490, 0.832, 0.35)
    flat.camera(sc, 708, bg, 0.500, 0.836, 0.31)
    SEAT, MUM, KNT, DOG = (0.512, 0.936), (0.405, 0.934), (0.607, 0.922), (0.655, 0.930)
    sit.show(469).at(469, *SEAT)
    kneel.cut(469).at(469, *MUM)
    gerwin.show(469).cut(469).at(469, *KNT)
    gerwin.rest(469)
    fell.show(469).cut(469).at(469, *DOG, scale=0.9)
    # đưa Chén tới miệng đứa bé, giữ, rồi hạ xuống
    for f, arm, fore in ((469, -8, -10), (500, 10, 16), (560, 10, 18), (584, -4, -6), (708, -6, -10)):
        sit.pose(f, arm_R=arm, forearm_R=fore)
    # cơn sốt sang Ermyn (lời dẫn "went out of him, and into her" quanh khung 570): gục dần, run
    for f, sp, hd in ((469, 0, 0), (560, 0, -2), (590, 3, 6), (640, 5, 10), (708, 4, 8)):
        sit.pose(f, spine=sp, head=hd)
    for i, f in enumerate(range(588, 708, 2)):
        sit.at(f, SEAT[0] + 0.0009 * (-1) ** i, SEAT[1])
    # người mẹ: nhìn con uống, rồi ngẩng lên mừng rỡ; Gerwin bước lại gần
    for f, hd, sp in ((469, 0, 0), (520, -3, -0.5), (590, 2, 0), (620, 8, 1.5), (660, 5, 1), (708, 8, 1.5)):
        kneel.pose(f, head=hd, spine=sp)
    for f, u in ((469, KNT[0]), (600, KNT[0]), (630, KNT[0] - 0.022), (708, KNT[0] - 0.022)):
        gerwin.at(f, u, KNT[1])
    for f, d in ((600, 0), (630, 4), (708, 3)):
        gerwin.pose(f, head=d, spine=d * 0.4)
    for f, d in ((469, 2), (600, 0), (626, 8), (708, 6)):
        fell.pose(f, head=d)

    # ---------------- sh6 (16s): người mẹ đứng dậy tạ ơn; Ermyn nói giá phải trả ----------------
    kneel.show(709, False)
    wife.show(709).cut(709).at(709, 0.395, 0.940, scale=1.0)
    wife.rest(709)
    flat.camera(sc, 709, bg, 0.485, 0.830, 0.37)
    flat.camera(sc, 900, bg, 0.492, 0.834, 0.33)
    sit.at(709, *SEAT)
    sit.pose(709, spine=3, head=4, arm_R=-6, forearm_R=-10)
    gerwin.at(709, KNT[0] - 0.022, KNT[1])
    for f, d in ((709, 0), (740, 3), (780, -1), (830, 3), (900, 0)):      # người mẹ cúi đầu, đung đưa đứa bé
        wife.pose(f, head=d * 1.5, spine=d * 0.5, arm_L=d, arm_R=-d)
    sit.lipsync(voice, said["s1-1-sh6"])
    sit.nod(voice, said["s1-1-sh6"], amount=3.5)
    for f, d in ((709, 3), (760, 2), (830, 4), (900, 5)):
        sit.pose(f, spine=d)
    for f, d in ((709, 3), (790, 5), (860, 2), (900, 4)):
        gerwin.pose(f, head=d, spine=d * 0.3)

    # ---------------- sh7 (13s): Gerwin hỏi, Ermyn ngẩng lên trả lời ----------------
    wife.show(901, False)
    flat.camera(sc, 901, bg, 0.530, 0.822, 0.30)
    flat.camera(sc, 1056, bg, 0.530, 0.824, 0.285)
    fell.cut(901).at(901, 0.447, 0.940, scale=0.9, flip=True)                       # Fell lại nằm cạnh chân Ermyn
    fell.pose(901, head=-4)
    gerwin.at(901, KNT[0] - 0.022, KNT[1])
    gerwin.lipsync(voice, gsaid["s1-1-sh7"])
    gerwin.nod(voice, gsaid["s1-1-sh7"], amount=3)
    e7 = [ln for ln in voice["lines"] if ln["shot"] == "s1-1-sh7" and ln["who"] == "Ermyn"][0]
    for f, hd, sp in ((901, 8, 5), (938, 8, 5), (952, -2, 2), (1016, 0, 2), (1040, 6, 4), (1056, 6, 4)):
        sit.pose(f, spine=sp)
    sit.pose(901, head=8).pose(938, head=8)
    sit.lipsync(voice, e7)
    sit.nod(voice, e7, amount=3)
    sit.pose(1040, head=6)

    # ---------------- sh8 (14s): Gerwin khắc ba mươi vạch lên cột cửa và thề ----------------
    door = flat.Plate("house-door", ART / "bg" / "s1-1_house-door.png", x0=2.0)
    carve = P("gerwin-1_carve", 0.235)
    carve.plate = door
    carve.variant("open", ART / "ch" / "gerwin-1_carve__open.png")
    flat.camera(sc, 1057, door, 0.50, 0.62, 0.46)
    flat.camera(sc, 1224, door, 0.50, 0.60, 0.34)
    CV = (0.452, 0.845)
    carve.show(1057).at(1057, *CV)
    for i in range(30):                                                   # mỗi nhát dao hiện thêm một vạch
        f = 1060 + i * 3
        flat.mark(door, 0.5065, 0.470 + i * 0.0068, 0.0065, 0.0011, (0.80, 0.74, 0.58), f + 1, name=f"notch{i}")
        carve.pose(f, arm_R=5, forearm_R=7).pose(f + 2, arm_R=-3, forearm_R=-6)
    carve.rest(1154)
    carve.lipsync(voice, gsaid["s1-1-sh8"])
    for f, d in ((1057, 0), (1150, 2), (1170, -6), (1224, -5)):          # thề xong thì ngẩng lên
        carve.pose(f, head=d, spine=d * 0.2)
    carve.show(1225, False)

    # ---------------- sh9 (17s): hoàng hôn; người mẹ đi xuống dốc; Ermyn run, nhìn về phía rừng ----------------
    flat.camera(sc, 1225, bg, 0.47, 0.74, 0.70)
    flat.camera(sc, 1325, bg, 0.47, 0.75, 0.64)
    gerwin.show(1225, False)
    look.show(1225).cut(1225).at(1225, KNT[0], KNT[1])
    fell.cut(1225).at(1225, 0.642, 0.930, scale=0.9, flip=False)
    fell.pose(1225, head=4)
    sit.at(1225, *SEAT)
    sit.pose(1225, spine=5, head=6, arm_R=-10, forearm_R=-16)
    wife.show(1225).cut(1225)
    wife.walk(1225, 1325, (0.34, 0.935), (0.10, 0.965), step=5, bob=0.003, rock=1.0, stride=7, flip=True)
    for f, d in ((1225, 2), (1270, 5), (1325, 3)):
        look.pose(f, head=d)
    # nửa sau: cận Ermyn quay mặt về phía đông (phải), co ro run rẩy
    flat.camera(sc, 1326, bg, 0.535, 0.842, 0.27)
    flat.camera(sc, 1428, bg, 0.545, 0.838, 0.24)
    wife.show(1326, False)
    look.show(1326, False)
    fell.show(1326, False)
    well.show(1326, False)
    sit.cut(1326)
    for i, f in enumerate(range(1326, 1429, 2)):
        sit.at(f, 0.53 + 0.0008 * (-1) ** i, SEAT[1], flip=True)
    for f, hd, sp in ((1326, 6, 5), (1370, -4, 3), (1428, -6, 3)):       # ngẩng dần lên nhìn khu rừng
        sit.pose(f, head=hd, spine=sp)
    sit.show(1429, False)

    # ---------------- sh10 (25s): trong nhà bên bếp lửa; Ermyn sốt, gượng dậy nói với Gerwin ----------------
    room = flat.Plate("house-room", ART / "bg" / "s1-1_house-room.png", x0=4.0)
    bed = P("ermyn-1_bed", 0.30, only=("spine", "head"))
    bed.plate = room
    for k in ("open", "blink"):
        bed.variant(k, ART / "ch" / f"ermyn-1_bed__{k}.png")
    g10 = P("gerwin-1_stand", 0.30)
    g10.plate = room
    flat.camera(sc, 1429, room, 0.50, 0.36, 0.98)
    flat.camera(sc, 1525, room, 0.58, 0.38, 0.70)
    flat.camera(sc, 1728, room, 0.62, 0.37, 0.58)
    BED = (0.74, 0.66)
    bed.show(1429).at(1429, *BED)
    g10.show(1429).walk(1429, 1500, (0.10, 0.64), (0.50, 0.63), step=5, bob=0.004, rock=1.0, stride=5, swing=3)
    for f, d in ((1500, 0), (1530, -3), (1600, -2), (1660, -4), (1728, -3)):   # đứng bên bếp, nghiêng đầu nghe
        g10.pose(f, head=d, spine=d * 0.3)
    for f, sp, hd in ((1429, -5, 5), (1505, -5, 5), (1526, 0, -2), (1640, 1, 0), (1700, -3, 4), (1728, -4, 5)):
        bed.pose(f, spine=sp)                                             # gượng dậy khi nói, rồi lả xuống
    e10 = said["s1-1-sh10"]
    bed.pose(1429, head=5).pose(1505, head=5)
    bed.lipsync(voice, e10)
    bed.nod(voice, e10, amount=3.5)
    bed.pose(1700, head=4)
    bed.blink(1460, 1512, 1650, 1690)
    end = 1728
    sc.frame_start, sc.frame_end = 1, end
    return sc
