"""Cảnh s1-1 "The Thirtieth Morning": 4 shot đầu (G001-G004), 39 giây.

Đây là phần duy nhất phải viết MỚI cho mỗi cảnh: ai đứng đâu, làm gì, máy đặt ở đâu.
Mọi hình khối lấy từ library/ (dựng một lần bằng build_assets.py).
Khung hình: 12 fps. sh1 1-84 | sh2 85-216 | sh3 217-324 | sh4 325-468.
"""
import bpy
from mathutils import Vector

from cwb import stage
from cwb.sets import g_height

NAME = "s1-1"
FPS = 12
SHOTS = [("sh1", 1, 84), ("sh2", 85, 216), ("sh3", 217, 324), ("sh4", 325, 468)]
LIGHT = "afternoon"


def build(light=LIGHT):
    sc = stage.new_scene(fps=FPS)
    sc.frame_start, sc.frame_end = 1, SHOTS[-1][2]
    stage.light(sc, light)
    stage.link_set(sc, "the-elder-well")

    gerwin = stage.Actor(sc, "gerwin-1")
    fell = stage.Actor(sc, "fell-1")
    ermyn = stage.Actor(sc, "ermyn-1")
    wife = stage.Actor(sc, "dale-wife")
    boy = stage.Actor(sc, "dale-boy-sick")
    stage.attach(sc, "elder-cup", ermyn.o["hand.L"], loc=(0, -0.045, -0.05), rot=(90, 0, 0))
    # đứa bé nằm trong tay mẹ suốt cảnh: người rũ, gối gập, tay buông
    boy.carry(wife.o["spine"], loc=(-0.38, -0.25, 0.03), z_axis=(0.85, 0, 0.5), front=(0, -0.6, 0.8))
    boy.key(1, hip_L=(-50, 0, 0), hip_R=(-58, 0, 0), knee_L=(75, 0, 0), knee_R=(80, 0, 0), neck=(12, 0, 18),
            shoulder_L=(10, -8, 0), shoulder_R=(-25, 6, 0))
    for f in range(325, 469, 6):                           # ngực giật ngắn theo nhịp thở
        boy.key(f, spine=(-4, 0, 0))
        boy.key(f + 2, spine=(2, 0, 0))
    hold = dict(shoulder_L=(-32, -10, 0), shoulder_R=(-38, 10, 0), elbow_L=(-88, 0, 0), elbow_R=(-80, 0, 0))
    for a in (gerwin, fell, ermyn, wife):
        a.key(1)                                           # sh1: chưa có ai trong khung

    # ---------- sh1 (7s): toàn cảnh rất rộng, góc cao, cần cẩu hạ chậm xuống bãi cỏ
    c1 = stage.Camera(sc, "sh1", lens=26).start(1)
    c1.key(1, (-5.5, -27, 13.5), (1.5, 4, 1.8))
    c1.key(84, (-4.5, -22.5, 8.2), (1.2, 3.2, 1.4), linear=True)

    # ---------- sh2 (11s): rộng, ngang tầm mắt, máy tĩnh. Gerwin đứng bên giếng, tay đặt lên cổ Fell;
    # người đàn bà bế con hiện ra ở mép trái, leo dốc lên phía giếng.
    c2 = stage.Camera(sc, "sh2", lens=27).start(85)
    c2.key(85, (4.6, -8.6, 1.55), (-1.6, 0.2, 1.35))
    gerwin.cut(85, loc=(1.35, -0.95), heading=22, shoulder_R=(-6, 20, 0), elbow_R=(-14, 0, 0), neck=(0, 0, -12))
    fell.cut(85, loc=(1.02, -0.62), heading=-28, neck=(0, 0, 10), ear_L=(-25, 0, 0), ear_R=(-25, 0, 0))
    fell.key(120)
    fell.key(128, neck=(0, 0, -42), ear_L=(8, 0, 0), ear_R=(8, 0, 0))       # chó nghe thấy trước, vểnh tai
    gerwin.key(132)
    gerwin.key(146, neck=(4, 0, -62), spine=(0, 0, -10))                    # rồi Gerwin nhìn ra phía đường
    gerwin.key(216)
    fell.key(170, tail=(0, 0, 14))
    fell.key(176, tail=(0, 0, -14))
    fell.key(182, tail=(0, 0, 10))
    fell.key(216, tail=(0, 0, 0))
    gerwin.blink(100, 141, 190)
    wife.cut(85, loc=(-13.2, -3.2, g_height(-13.2, -3.2)), spine=(8, 0, 0), neck=(-6, 0, 0), **hold)
    wife.walk(85, 150, (-9.0, -2.6, 0.0), stride=0.5, swing=22, stop=False)
    wife.walk(150, 216, (-4.6, -2.0, 0.0), stride=0.5, swing=22)

    # ---------- sh3 (9s): trung cảnh, dolly lùi. Ermyn bước ra khỏi cửa nhà, Chén trong tay trái,
    # giơ tay phải vẫy người đàn bà lại gần trong lúc nói.
    c3 = stage.Camera(sc, "sh3", lens=42, fstop=2.0).start(217)
    cup = dict(shoulder_L=(-18, -6, 0), elbow_L=(-78, 0, 0))
    ermyn.cut(217, loc=(5.45, 8.85), neck=(6, 0, 0), **cup)
    ermyn._phase = 0.0
    p0, p3 = (5.45, 8.85), (2.1, 3.45)

    def at(f):                                             # đi đều từ cửa nhà về phía giếng
        t = (f - 217) / (324 - 217)
        return (p0[0] + (p3[0] - p0[0]) * t, p0[1] + (p3[1] - p0[1]) * t)
    ermyn.walk(217, 250, at(250), stride=0.66, stop=False)
    ermyn.set(shoulder_R=(-45, 14, 0), elbow_R=(-35, 0, 0))
    ermyn.walk(250, 256, at(256), stride=0.66, stop=False)
    ermyn.set(shoulder_R=(-78, 48, 0), elbow_R=(-45, 0, 0))
    ermyn.walk(256, 274, at(274), stride=0.66, stop=False)
    ermyn.set(elbow_R=(-90, 0, 0))                                          # vẫy: gập khuỷu về phía mình
    ermyn.walk(274, 286, at(286), stride=0.66, stop=False)
    ermyn.set(elbow_R=(-50, 0, 0))
    ermyn.walk(286, 298, at(298), stride=0.66, stop=False)
    ermyn.set(shoulder_R=(-30, 10, 0), elbow_R=(-30, 0, 0))
    ermyn.walk(298, 324, p3, stride=0.66)
    ermyn.talk(262, 318, seed=3)
    ermyn.blink(240, 290)

    def ahead(p, d=3.1):                                   # máy lùi trước mặt cô, dọc lối đi
        ux, uy = p3[0] - p0[0], p3[1] - p0[1]
        n = (ux * ux + uy * uy) ** 0.5
        return (p[0] + ux / n * d + 0.35, p[1] + uy / n * d - 0.1, 1.42)
    c3.key(217, ahead(p0), (p0[0], p0[1], 1.5))
    c3.key(324, ahead(p3, 2.6), (p3[0], p3[1], 1.5), linear=True)

    # ---------- sh4 (12s): cận, góc cao, máy tĩnh. Ermyn quỳ, áp lòng bàn tay phải lên ngực đứa bé,
    # mắt xa đi như đang lắng nghe; rồi nét mặt định lại, cô ngẩng lên nói với người mẹ.
    c4 = stage.Camera(sc, "sh4", lens=50, fstop=4.0).start(325)
    mx, my = -2.6, -2.4
    c4.key(325, (mx + 0.75, my - 3.1, 2.15), (mx + 0.3, my - 0.3, 0.82))
    kneel = dict(knee_L=(92, 0, 0), knee_R=(92, 0, 0), hip_L=(0, 0, 0), hip_R=(0, 0, 0))
    wife.cut(325, loc=(mx, my), heading=0, drop=0.36, spine=(8, 0, 0), neck=(24, 0, 14), **kneel, **hold)
    wife.key(468)
    bpy.context.view_layer.update()
    sc.frame_set(325)
    bs = boy.o["spine"].matrix_world
    chest = bs @ Vector((0.0, -0.105, 0.17))                # điểm giữa ngực đứa bé (tính từ chính asset)
    ermyn.cut(325, loc=(mx + 0.82, my - 0.32), heading=-90, drop=0.40, spine=(20, 0, 0), neck=(20, 0, 0),
              **kneel, **cup)
    ermyn.reach("R", chest + Vector((0.12, -0.05, 0.22))).key(325)
    ermyn.reach("R", chest).key(334)
    ermyn.eyes(336, 1.0)
    ermyn.eyes(344, 0.45)                                  # mắt xa đi
    ermyn.key(392)
    ermyn.eyes(388, 0.45)
    ermyn.eyes(394, 1.0)
    ermyn.key(402, neck=(-6, 0, -22), spine=(16, 0, 0))      # ngẩng lên nhìn người mẹ
    ermyn.reach("R", chest).key(402)
    ermyn.key(468)
    ermyn.talk(398, 462, seed=5)
    wife.blink(350, 420)
    return sc
