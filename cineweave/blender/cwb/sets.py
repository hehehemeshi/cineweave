"""Bối cảnh. Một bối cảnh = một collection hình học; giờ trong ngày là preset ánh sáng (stage.LIGHTS)."""
import math
import random

import bpy

from .toon import joint, loop, new_collection, prim


def build_elder_well(spec):
    """Giếng Cơm Cháy: giếng ở gốc toạ độ, nhà phía đông bắc, rừng phía đông/bắc, đường cái phía tây."""
    cid = spec["id"]
    c = new_collection(cid)
    rnd = random.Random(7)

    def P(kind, name, color, **kw):
        return prim(kind, f"{cid}/{name}", color, coll=c, **kw)

    # --- mặt đất: phẳng quanh giếng, gợn dần ra xa, thấp dần về phía đường (tây)
    g = P("grid", "ground", "#86b254", seg=70, scale=(60, 60, 1), lines=False, smooth=True)
    for v in g.data.vertices:
        x, y = v.co.x * 60, v.co.y * 60
        d = math.hypot(x, y)
        far = max(0.0, min(1.0, (d - 14) / 22))
        h = far * (1.6 * math.sin(x * 0.11 + 1.3) * math.cos(y * 0.09) + 0.8 * math.sin(x * 0.31) * math.sin(y * 0.27))
        h -= max(0.0, (-x - 9)) * 0.09                      # dốc xuống đường
        v.co.z = h
    road = P("grid", "road", "#e3d6ae", seg=40, lines=False)
    for v in road.data.vertices:                            # dải đường ôm theo mặt đất
        x, y = -15.5 + v.co.x * 1.6 + 1.2 * math.sin(v.co.y * 3.0), v.co.y * 60
        v.co = (x, y, g_height(x, y) + 0.05)
    P("cube", "path", "#cbbd8d", loc=(3.6, 3.9, 0.012), scale=(0.45, 4.6, 0.01), rot=(0, 0, -38), lines=False)
    # cụm cỏ, hoa
    tuft = flower = None
    for i in range(170):
        x, y = rnd.uniform(-13, 13), rnd.uniform(-15, 9)
        if math.hypot(x, y) < 1.5 or (5 < x < 10 and y > 6):
            continue
        s = rnd.uniform(0.07, 0.16)
        t = prim("cone", f"{cid}/tuft{i}", "#5f9440", coll=c, loc=(x, y, s), scale=(s * 0.9, s * 0.9, s), r1=1, r2=0.05,
                 seg=5, lines=False, mesh=tuft and tuft.data)
        tuft = tuft or t
        if i % 4 == 0:
            f = prim("ico", f"{cid}/flower{i}", "#fbf6dc", coll=c, loc=(x + 0.2, y - 0.15, 0.06), scale=(0.04,) * 3,
                     lines=False, flat=True, mesh=flower and flower.data)
            flower = flower or f
    # --- giếng: vành đá phủ rêu, mặt nước, ghế đá
    for row, (z, rad, k) in enumerate(((0.14, 0.98, 13), (0.37, 0.93, 12))):
        for i in range(k):
            a = (i + 0.5 * row) / k * math.tau
            P("ico", f"stone{row}_{i}", ("#9a9c98", "#8a8f86", "#7f9a63")[(i + row * 2) % 3],
              loc=(rad * math.cos(a), rad * math.sin(a), z),
              scale=(0.2, 0.26, 0.16), rot=(rnd.uniform(-8, 8), rnd.uniform(-8, 8), math.degrees(a)))
    P("cone", "water", "#6fb6c9", loc=(0, 0, 0.33), scale=(0.86, 0.86, 0.02), seg=20, flat=True, lines=False)
    P("sphere", "water_glint", "#d7f1f2", loc=(-0.2, -0.25, 0.352), scale=(0.3, 0.12, 0.005), seg=10, flat=True,
      lines=False)
    P("cube", "seat", "#a3a49f", loc=(1.75, -0.35, 0.21), scale=(0.5, 0.26, 0.21), rot=(0, 0, 12))
    P("cube", "seat_moss", "#7f9a63", loc=(1.75, -0.35, 0.425), scale=(0.44, 0.2, 0.012), rot=(0, 0, 12), lines=False)
    # --- cây cơm cháy già, lá non
    tx, ty = -1.7, 1.5
    P("cone", "trunk", "#6b5340", loc=(tx, ty, 1.15), scale=(0.3, 0.3, 1.2), rot=(4, 7, 0), r1=1, r2=0.6, seg=9)
    for i, (dx, dy, dz, rx, ry) in enumerate(((0.75, -0.2, 2.7, 10, 42), (-0.65, 0.25, 2.75, -8, -40),
                                               (0.1, -0.75, 2.8, 40, 5))):
        P("cone", f"branch{i}", "#6b5340", loc=(tx + dx, ty + dy, dz), scale=(0.11, 0.11, 0.75), rot=(rx, ry, 0),
          r1=1, r2=0.55, seg=7)
    crown = joint(f"{cid}/crown", None, (tx, ty, 3.2), c)   # tán lá lay nhẹ theo gió (lặp vô hạn)
    for i, (dx, dy, dz, s) in enumerate(((0, 0, 1.2, 1.5), (1.5, -0.4, 0.5, 1.2), (-1.4, 0.3, 0.6, 1.25),
                                          (0.3, -1.4, 0.55, 1.1), (0.2, 1.2, 0.7, 1.2), (1.0, 0.9, 1.0, 1.0),
                                          (-0.9, -0.9, 1.0, 1.05), (2.2, -1.1, 0.1, 0.8), (-2.1, -0.5, 0.1, 0.8))):
        P("ico", f"leaf{i}", ("#9ccb5b", "#8abf4f", "#a9d468")[i % 3], parent=crown, loc=(dx, dy, dz),
          scale=(s, s, s * 0.78), rot=(rnd.uniform(0, 90),) * 3)
    for f, a in ((1, -1.2), (25, 1.2), (49, -1.2)):
        crown.rotation_euler = (math.radians(a), math.radians(a * 0.6), 0)
        crown.keyframe_insert("rotation_euler", frame=f)
    loop(crown)
    # --- nhà người giữ giếng: đá xám, mái cỏ, cột cửa gỗ sồi; chuồng bò phía sau
    hx, hy = 7.5, 10.5
    house = joint(f"{cid}/house", None, (hx, hy, 0), c)
    house.rotation_euler = (0, 0, math.radians(-38))        # cửa quay về phía giếng

    def Hs(kind, name, color, **kw):
        return P(kind, name, color, parent=house, **kw)

    Hs("cube", "walls", "#a7a8a3", loc=(0, 0, 1.0), scale=(3.6, 2.3, 1.0))
    Hs("cone", "roof", "#7da24b", loc=(0, 0, 2.75), scale=(4.3, 2.9, 0.8), rot=(0, 0, 45), seg=4, r1=1.0, r2=0.32,
       smooth=False)
    for i in range(9):
        Hs("cube", f"wallstone{i}", "#94958f", lines=False,
           loc=(rnd.uniform(-3.2, 3.2), -2.31, rnd.uniform(0.2, 1.8)), scale=(rnd.uniform(0.2, 0.4), 0.01, 0.13))
    Hs("cube", "door_dark", "#2c2520", loc=(-0.6, -2.31, 0.85), scale=(0.48, 0.03, 0.85), flat=True, lines=False)
    for x in (-1.15, -0.05):
        Hs("cube", f"post{x}", "#8a6a45", loc=(x, -2.36, 0.9), scale=(0.09, 0.08, 0.9))
    Hs("cube", "lintel", "#8a6a45", loc=(-0.6, -2.36, 1.8), scale=(0.68, 0.08, 0.09))
    Hs("cube", "window", "#2c2520", loc=(1.8, -2.31, 1.2), scale=(0.3, 0.02, 0.25), flat=True, lines=False)
    Hs("cube", "chimney", "#94958f", loc=(1.6, 0, 3.4), scale=(0.3, 0.3, 0.45))
    for i in range(5):                                     # khói: bay lên, lớn dần, lặp vô hạn
        s = P("ico", f"smoke{i}", "#eef0ee", parent=house, flat=True, lines=False)
        f0 = 1 - i * 14
        for f, z, sc, dx in ((f0, 3.9, 0.1, 0), (f0 + 70, 6.8, 0.42, 0.9)):
            s.location, s.scale = (1.6 + dx, 0, z), (sc,) * 3
            s.keyframe_insert("location", frame=f)
            s.keyframe_insert("scale", frame=f)
        for fc in __import__("cwb.toon", fromlist=["fcurves"]).fcurves(s):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
        loop(s)
    Hs("cube", "byre", "#9c9d98", loc=(2.2, 4.0, 0.8), scale=(2.0, 1.5, 0.8))
    Hs("cone", "byre_roof", "#73994a", loc=(2.2, 4.0, 2.1), scale=(2.5, 2.0, 0.55), rot=(0, 0, 45), seg=4, r1=1,
       r2=0.3, smooth=False)
    # --- rừng Ashenleigh: bức tường cây sẫm phía đông và bắc (dùng chung mesh)
    tm = lm = None
    k = 0
    for i in range(110):
        if i % 2:
            x, y = rnd.uniform(15, 34), rnd.uniform(-22, 34)
        else:
            x, y = rnd.uniform(-10, 34), rnd.uniform(19, 36)
        s = rnd.uniform(0.85, 1.35)
        z = g_height(x, y)
        t = prim("cone", f"{cid}/wtrunk{i}", "#4d3d30", coll=c, loc=(x, y, z + 1.3 * s), scale=(0.22 * s, 0.22 * s, 1.4 * s),
                 seg=6, lines=False, mesh=tm and tm.data)
        tm = tm or t
        for j, (dz, r_) in enumerate(((3.6, 2.0), (5.0, 1.45))):
            lf = prim("ico", f"{cid}/wleaf{i}_{j}", ("#3f6b3a", "#356034")[0], coll=c,
                      loc=(x + rnd.uniform(-.3, .3), y, z + dz * s), scale=(r_ * s, r_ * s, r_ * s * 0.9),
                      rot=(0, 0, rnd.uniform(0, 90)), mesh=lm and lm.data)
            lm = lm or lf
            if (i + j) % 3 == 0:
                lf2 = bpy.data.meshes.get(f"{cid}/wleaf_dark")
                if lf2 is None:
                    lf2 = lf.data.copy()
                    lf2.name = f"{cid}/wleaf_dark"
                    lf2.materials.clear()
                    lf2.materials.append(__import__("cwb.toon", fromlist=["mat"]).mat("#2f5630"))
                lf.data = lf2
        k += 1
    # --- đồi xa, mây
    for i, (x, y, sx, sz, col) in enumerate(((-30, 75, 45, 9, "#7fa58f"), (35, 80, 50, 13, "#6f9a8a"),
                                              (95, 20, 40, 11, "#74a08c"), (-90, 30, 50, 8, "#8bb39a"),
                                              (-70, -60, 45, 7, "#8bb39a"), (60, -70, 50, 9, "#7fa58f"))):
        P("sphere", f"hill{i}", col, loc=(x, y, -2), scale=(sx, sx * 0.6, sz), seg=24, flat=True)
    for i in range(9):
        a = rnd.uniform(0, math.tau)
        d = rnd.uniform(90, 130)
        cx, cy, cz = d * math.cos(a), d * math.sin(a), rnd.uniform(28, 55)
        for j in range(3):
            P("sphere", f"cloud{i}_{j}", "#ffffff", loc=(cx + j * 7 * math.cos(a + 1.57), cy + j * 7 * math.sin(a + 1.57), cz + (j == 1) * 2),
              scale=(9, 9, 3.2), seg=12, flat=True, lines=False)
    return c


def g_height(x, y):
    d = math.hypot(x, y)
    far = max(0.0, min(1.0, (d - 14) / 22))
    h = far * (1.6 * math.sin(x * 0.11 + 1.3) * math.cos(y * 0.09) + 0.8 * math.sin(x * 0.31) * math.sin(y * 0.27))
    return h - max(0.0, (-x - 9)) * 0.09
