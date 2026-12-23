"""Cảnh s1-1 dựng 2D kiểu sách tranh: phông nền là tranh có sẵn (phạm vi công cộng), nhân vật sinh một lần.

Khung hình 12 fps. sh1 1-84 | sh2 85-216 | sh3 217-324 | sh4 325-468.
"""
import json
from pathlib import Path

from cwb import flat

NAME = "s1-1"
FPS = 12
ART = Path(__file__).resolve().parents[1] / "art"


def build():
    voice = json.loads((ART.parent / "audio" / f"{NAME}.json").read_text())
    said = {ln["shot"]: ln for ln in voice["lines"] if ln["who"] == "Ermyn"}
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
    end = 468
    sc.frame_start, sc.frame_end = 1, end
    return sc
