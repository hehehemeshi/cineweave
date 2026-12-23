"""Nhân vật dạng rối khớp: mỗi bộ phận là một khối, nối bằng khớp (empty). Hướng mặt: -Y."""
from .toon import joint, new_collection, prim

JOINTS = ["spine", "neck", "shoulder.L", "shoulder.R", "elbow.L", "elbow.R",
          "hip.L", "hip.R", "knee.L", "knee.R"]


def build(spec):
    """spec: xem elements.json. Trả về collection tên = id của Element."""
    cid = spec["id"]
    c = new_collection(cid)
    H = spec.get("height", 1.7)
    sw = 0.24 * H * spec.get("shoulders", 1.0)
    skin = spec.get("skin", "#e8b99a")
    g = spec["garment"]
    sleeve = spec.get("sleeves", g["color"])
    legc = spec.get("legs", "#4a3f38")
    feet = spec.get("feet", {"type": "boots", "color": "#5a3d28"})
    extras = spec.get("extras", {})
    L = 0.5 * H                      # chiều dài chân
    T = 0.30 * H                     # thân
    r = 0.096 * H * spec.get("head_scale", 1.0)

    def n(s):
        return f"{cid}/{s}"

    def P(kind, name, color, parent, **kw):
        return prim(kind, n(name), color, parent=parent, coll=c, **kw)

    root = joint(n("root"), coll=c)
    hips = joint(n("hips"), root, (0, 0, L), c)
    spine = joint(n("spine"), hips, (0, 0, 0), c)
    # thân
    P("cone", "torso", g["color"], spine, loc=(0, 0, T / 2), scale=(sw / 2 * 1.05, 0.085 * H, T / 2),
      r1=0.85, r2=0.86, seg=14)
    P("sphere", "shoulders", g["color"], spine, loc=(0, 0, T * 0.9), scale=(sw / 2 * 1.02, 0.08 * H, 0.055 * H), seg=14,
      lines=False)
    P("sphere", "pelvis", g["color"], hips, scale=(sw * 0.43, 0.085 * H, 0.07 * H))
    # váy / vạt áo
    hem = g.get("hem", 0.0)          # 0 = không có vạt; 0.5 = tới gối; 0.8 = giữa ống chân
    if hem:
        hl = hem * L
        P("cone", "skirt", g["color"], hips, loc=(0, 0, 0.02 * H), scale=(1, 0.8, hl / 2), top=True,
          r1=sw * (0.5 + 0.45 * hem), r2=sw * 0.42, seg=16)
    # cổ, đầu
    neck = joint(n("neck"), spine, (0, 0, T), c)
    P("cone", "neckmesh", skin, neck, loc=(0, 0, 0.015 * H), scale=(0.028 * H, 0.028 * H, 0.03 * H))
    head = P("sphere", "head", skin, neck, loc=(0, 0, 0.03 * H + r), scale=(r * 0.92, r * 0.95, r * 1.05), seg=20)
    hs = (1 / (r * 0.92), 1 / (r * 0.95), 1 / (r * 1.05))   # khử scale của đầu cho các chi tiết con

    def F(kind, name, color, loc, scale, **kw):
        loc = tuple(l * s * r for l, s in zip(loc, hs))
        scale = tuple(v * s * r for v, s in zip(scale, hs))
        return P(kind, name, color, head, loc=loc, scale=scale, **kw)

    eye = spec.get("eyes", "#2a2420")
    for s, x in (("L", 1), ("R", -1)):
        F("sphere", f"eye.{s}", eye, (0.36 * x, -0.86, 0.08), (0.11, 0.06, 0.15), flat=True, seg=10, lines=False)
        F("cube", f"brow.{s}", spec["hair"]["color"], (0.36 * x, -0.9, 0.36), (0.17, 0.04, 0.035), lines=False,
          rot=(0, 7 * x, 0))
    F("sphere", "nose", skin, (0, -1.0, -0.12), (0.1, 0.12, 0.13), seg=8)
    F("sphere", "mouth", spec.get("mouth", "#8a3b34"), (0, -0.88, -0.5), (0.22, 0.07, 0.045), flat=True, seg=10,
      lines=False)
    if spec.get("cheeks"):
        for x in (1, -1):
            F("sphere", f"cheek{x}", spec["cheeks"], (0.55 * x, -0.72, -0.25), (0.22, 0.1, 0.16), flat=True,
              seg=8, lines=False)
    if "scar_brow" in extras:
        F("cube", "scar", "#fff6ee", (0.36, -0.93, 0.33), (0.03, 0.03, 0.2), rot=(0, 20, 0), lines=False, flat=True)
    # tóc / khăn
    hair = spec["hair"]
    hc = hair["color"]
    style = hair.get("style", "short")
    if style == "kerchief":
        F("sphere", "kerchief", hc, (0, 0.18, 0.12), (1.12, 1.1, 1.12), seg=16)
        F("cone", "kerchief_tail", hc, (0, 0.75, -0.75), (0.75, 0.5, 0.5), r1=1, r2=0.6, seg=10)
    else:
        F("sphere", "hair", hc, (0, 0.33, 0.22), (1.04, 0.98, 1.02), seg=16)
        if style == "plait":
            F("sphere", "hair_side", hc, (0, 0.45, -0.25), (0.98, 0.75, 0.9), seg=12)
            # bím tóc vắt qua vai trái ra trước ngực (gắn vào thân để không xuyên khi quay đầu)
            for i in range(7):
                t = i / 6
                P("sphere", f"plait{i}", hc, spine,
                  loc=(sw * 0.33 - 0.01 * H * t, -0.075 * H - 0.012 * H * min(t * 3, 1), T * 0.98 - t * 0.2 * H),
                  scale=(0.022 * H, 0.022 * H, 0.03 * H), seg=8)
    # tay
    ua, fa = 0.17 * H, 0.15 * H
    for s, x in (("L", 1), ("R", -1)):
        sh = joint(n(f"shoulder.{s}"), spine, (x * sw / 2, 0, T * 0.93), c)
        P("sphere", f"shoulderball.{s}", sleeve, sh, scale=(0.037 * H,) * 3, seg=10)
        P("cone", f"upperarm.{s}", sleeve, sh, scale=(0.033 * H, 0.033 * H, ua / 2), top=True, r1=0.85, r2=1, seg=10)
        el = joint(n(f"elbow.{s}"), sh, (0, 0, -ua), c)
        P("sphere", f"elbowball.{s}", sleeve, el, scale=(0.029 * H,) * 3, seg=10)
        P("cone", f"forearm.{s}", sleeve, el, scale=(0.028 * H, 0.028 * H, fa / 2), top=True, r1=0.8, r2=1, seg=10)
        hand = joint(n(f"hand.{s}"), el, (0, 0, -fa), c)
        P("sphere", f"palm.{s}", skin, hand, loc=(0, 0, -0.022 * H), scale=(0.016 * H, 0.03 * H, 0.04 * H), seg=10)
        P("sphere", f"thumb.{s}", skin, hand, loc=(0, -0.03 * H, -0.012 * H), scale=(0.011 * H, 0.012 * H, 0.022 * H),
          seg=8, lines=False)
    # chân
    th = L / 2
    for s, x in (("L", 1), ("R", -1)):
        hp = joint(n(f"hip.{s}"), hips, (x * 0.055 * H, 0, 0), c)
        P("cone", f"thigh.{s}", legc, hp, scale=(0.05 * H, 0.05 * H, th / 2), top=True, r1=0.75, r2=1, seg=10)
        kn = joint(n(f"knee.{s}"), hp, (0, 0, -th), c)
        P("sphere", f"kneeball.{s}", legc, kn, scale=(0.038 * H,) * 3, seg=10)
        P("cone", f"shin.{s}", legc if feet["type"] != "bare" else skin, kn,
          scale=(0.036 * H, 0.036 * H, (th - 0.03 * H) / 2), top=True, r1=0.7, r2=1, seg=10)
        P("sphere", f"foot.{s}", feet.get("color", skin) if feet["type"] != "bare" else skin, kn,
          loc=(0, -0.035 * H, -th + 0.022 * H), scale=(0.035 * H, 0.07 * H, 0.024 * H), seg=10)
    # phụ kiện
    if "cloak" in extras:
        P("cone", "cloak", extras["cloak"], spine, loc=(0, 0.06 * H, T * 0.97), scale=(sw * 0.62, 0.07 * H, 0.21 * H),
          top=True, r1=1.25, r2=0.8, seg=14, rot=(-6, 0, 0))
        P("sphere", "cloak_collar", extras["cloak"], spine, loc=(0, 0.01 * H, T * 0.97),
          scale=(sw * 0.5, 0.075 * H, 0.03 * H), seg=12)
    if "hood" in extras:
        P("sphere", "hood_collar", extras["hood"], spine, loc=(0, 0.015 * H, T * 0.96),
          scale=(sw * 0.47, 0.085 * H, 0.035 * H), seg=12)
        P("sphere", "hood_back", extras["hood"], spine, loc=(0, 0.085 * H, T * 0.9),
          scale=(0.06 * H, 0.04 * H, 0.07 * H), seg=10)
    if "patch" in extras:
        P("cube", "patch", extras["patch"], spine, loc=(0, -0.083 * H, T * 0.62),
          scale=(0.035 * H, 0.006 * H, 0.045 * H), lines=False)
    if "belt" in extras:
        P("cone", "belt", extras["belt"], hips, loc=(0, 0, 0.035 * H), scale=(sw * 0.45, 0.088 * H, 0.012 * H), seg=14)
    if "sword" in extras:
        sj = joint(n("sword"), hips, (sw * 0.47, 0.0, 0.03 * H), c)
        sj.rotation_euler = (0.5, 0.12, 0)
        P("cube", "scabbard", extras["sword"], sj, loc=(0, 0, -0.38), scale=(0.012, 0.03, 0.38))
        P("cube", "guard", "#8d8f96", sj, loc=(0, 0, 0.01), scale=(0.015, 0.09, 0.012))
        P("cone", "hilt", "#3a2a20", sj, loc=(0, 0, 0.09), scale=(0.014, 0.014, 0.075), seg=8)
        P("sphere", "pommel", "#8d8f96", sj, loc=(0, 0, 0.175), scale=(0.022,) * 3, seg=8)
    return c
