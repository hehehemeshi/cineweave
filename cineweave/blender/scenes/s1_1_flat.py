"""Cảnh s1-1 dựng 2D kiểu sách tranh: phông nền là tranh có sẵn (phạm vi công cộng), nhân vật sinh một lần.

Khung hình 12 fps. sh1 1-84 | sh2 85-216 | sh3 217-324 | sh4 325-468.
"""
from pathlib import Path

from cwb import flat

NAME = "s1-1"
FPS = 12
ART = Path(__file__).resolve().parents[1] / "art"


def build():
    sc = flat.new_scene(fps=FPS)
    bg = flat.Plate("meadow", ART / "bg" / "farmhouse-behind-trees_nathe-1790.jpg")
    well = flat.Cutout("elder-well", ART / "ch" / "elder-well.png", bg, 0.060)
    fell = flat.Cutout("fell-1", ART / "ch" / "fell-1_sit.png", bg, 0.082)
    gerwin = flat.Cutout("gerwin-1_stand", ART / "ch" / "gerwin-1_stand.png", bg, 0.158)
    look = flat.Cutout("gerwin-1_look", ART / "ch" / "gerwin-1_look.png", bg, 0.158)
    wife = flat.Cutout("dale-wife_carry", ART / "ch" / "dale-wife_carry.png", bg, 0.150)
    walk = flat.Cutout("ermyn-1_walk", ART / "ch" / "ermyn-1_walk.png", bg, 0.165)
    beckon = flat.Cutout("ermyn-1_beckon", ART / "ch" / "ermyn-1_beckon.png", bg, 0.165)
    kneel = flat.Cutout("dale-wife_kneel", ART / "ch" / "dale-wife_kneel.png", bg, 0.098)
    tend = flat.Cutout("ermyn-1_kneel", ART / "ch" / "ermyn-1_kneel.png", bg, 0.090)
    well.show(1).at(1, 0.475, 0.895, squash=0.6)

    # sh1 (7s): toàn cảnh, máy hạ chậm từ trời xuống bãi cỏ có cái giếng; chưa có ai
    flat.camera(sc, 1, bg, 0.50, 0.40, 0.95)
    flat.camera(sc, 84, bg, 0.49, 0.65, 0.70)

    # sh2 (11s): Gerwin và Fell bên giếng; người mẹ bế con từ mép trái đi lên
    flat.camera(sc, 85, bg, 0.46, 0.745, 0.62)
    flat.camera(sc, 216, bg, 0.45, 0.755, 0.57)
    gerwin.show(85).at(85, 0.585, 0.905)
    fell.show(85).at(85, 0.535, 0.915)
    for f, t in ((120, 0), (126, -2.5), (140, -2.5), (148, 0)):          # Fell nghển lên khi nghe tiếng người
        fell.at(f, 0.535, 0.915, tilt=t, lift=0.002 * (t != 0))
    gerwin.show(146, False)                                               # Gerwin quay đầu nhìn ra đường: đổi dáng
    look.show(146).at(146, 0.585, 0.905)
    wife.show(85)
    wife.walk(85, 216, (0.13, 0.925), (0.36, 0.915), step=5, bob=0.003, rock=1.2)

    # sh3 (9s): Ermyn từ phía nhà bước lại gần, giơ tay gọi người mẹ
    for c in (look, fell, wife, well):
        c.show(217, False)
    flat.camera(sc, 217, bg, 0.30, 0.705, 0.36)
    flat.camera(sc, 324, bg, 0.31, 0.715, 0.33)
    a, b, n = (0.285, 0.800), (0.320, 0.905), 262
    t = (n - 217) / (324 - 217)
    mid = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    smid = 0.62 + (1.25 - 0.62) * t
    walk.show(217).walk(217, n, a, mid, scale=(0.62, smid))
    walk.show(n, False)
    beckon.show(n).walk(n, 324, mid, b, scale=(smid, 1.25))

    # sh4 (12s): cận cảnh trên bãi cỏ. Người mẹ quỳ ôm con; Ermyn quỳ bên cạnh, vươn tay tới đứa bé.
    beckon.show(325, False)
    flat.camera(sc, 325, bg, 0.410, 0.862, 0.25)
    flat.camera(sc, 468, bg, 0.410, 0.858, 0.215)
    kneel.show(325).at(325, 0.372, 0.930)
    tend.show(325)
    for f, u, t in ((325, 0.462, 4), (340, 0.448, 0), (392, 0.448, -1.5), (410, 0.450, 1), (468, 0.450, 1)):
        tend.at(f, u, 0.932, tilt=t)                                      # Ermyn quỳ xuống, vươn tay tới đứa bé
    for f, t in ((325, 0), (360, 0.8), (400, 0), (440, 0.8), (468, 0)):   # người mẹ đung đưa rất nhẹ
        kneel.at(f, 0.372, 0.930, tilt=t)
    end = 468
    sc.frame_start, sc.frame_end = 1, end
    return sc
