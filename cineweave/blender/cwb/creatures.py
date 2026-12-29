"""Con vật. Hiện có: chó săn (dựng sẵn ở thế ngồi, khớp cổ/tai/đuôi cử động được). Hướng mặt: -Y."""
from .toon import joint, new_collection, prim


def build_hound(spec):
    cid = spec["id"]
    c = new_collection(cid)
    coat, dark = spec.get("coat", "#8b8d90"), spec.get("coat_dark", "#6f7175")
    k = spec.get("size", 1.0)

    def n(s):
        return f"{cid}/{s}"

    def P(kind, name, color, parent, loc=(0, 0, 0), scale=(1, 1, 1), **kw):
        return prim(kind, n(name), color, parent=parent, coll=c,
                    loc=tuple(v * k for v in loc), scale=tuple(v * k for v in scale), **kw)

    root = joint(n("root"), coll=c)
    body = joint(n("body"), root, (0, 0.18 * k, 0.33 * k), c)
    body.rotation_euler = (-0.7, 0, 0)          # ngồi: thân dựng chếch lên
    P("sphere", "trunk", coat, body, loc=(0, -0.3, 0), scale=(0.17, 0.42, 0.19), seg=14)
    P("sphere", "chest", coat, body, loc=(0, -0.58, -0.02), scale=(0.19, 0.2, 0.22), seg=14)
    P("sphere", "rump", coat, body, loc=(0, 0.02, -0.02), scale=(0.2, 0.2, 0.21), seg=14)
    # chân sau gập
    for s, x in (("L", 1), ("R", -1)):
        P("sphere", f"haunch.{s}", dark, root, loc=(0.17 * x, 0.12, 0.2), scale=(0.1, 0.2, 0.19), seg=10)
        P("sphere", f"hindpaw.{s}", coat, root, loc=(0.19 * x, -0.12, 0.045), scale=(0.055, 0.14, 0.045), seg=8)
        # chân trước thẳng đứng
        P("cone", f"foreleg.{s}", coat, root, loc=(0.11 * x, -0.33, 0.62), scale=(0.05, 0.05, 0.3), top=True,
          r1=0.8, r2=1, seg=8)
        P("sphere", f"forepaw.{s}", coat, root, loc=(0.11 * x, -0.37, 0.04), scale=(0.055, 0.09, 0.04), seg=8)
    tail = joint(n("tail"), root, (0, 0.38 * k, 0.1 * k), c)
    P("cone", "tailmesh", dark, tail, loc=(0, 0.2, 0.0), scale=(0.035, 0.035, 0.22), rot=(-80, 0, 0), r1=1, r2=0.3,
      seg=8)
    neck = joint(n("neck"), root, (0, -0.33 * k, 0.72 * k), c)
    P("cone", "neckmesh", coat, neck, loc=(0, 0.0, 0.08), scale=(0.1, 0.11, 0.2), rot=(-15, 0, 0), r1=1.3,
      r2=0.8, seg=12)
    P("cone", "collar", spec.get("collar", "#b3261e"), neck, loc=(0, -0.03, 0.12), scale=(0.105, 0.115, 0.025),
      rot=(-15, 0, 0), seg=12)
    P("sphere", "ring", "#c9a13b", neck, loc=(0, -0.15, 0.08), scale=(0.022, 0.012, 0.022), seg=8, lines=False)
    head = joint(n("head"), neck, (0, -0.07 * k, 0.27 * k), c)
    P("sphere", "skull", coat, head, scale=(0.105, 0.13, 0.105), seg=12)
    P("cone", "snout", coat, head, loc=(0, -0.2, -0.025), scale=(0.055, 0.055, 0.12), rot=(90, 0, 0), r1=1, r2=0.6,
      seg=10)
    P("sphere", "nose", "#1d1a1a", head, loc=(0, -0.325, -0.015), scale=(0.03, 0.025, 0.025), seg=8, flat=True,
      lines=False)
    for x in (1, -1):
        P("sphere", f"eye{x}", "#1d1a1a", head, loc=(0.06 * x, -0.105, 0.04), scale=(0.018, 0.012, 0.02), seg=8,
          flat=True, lines=False)
    for s, x, ln in (("L", 1, 0.06), ("R", -1, 0.1)):       # tai trái rách: ngắn hơn
        e = joint(n(f"ear.{s}"), head, (0.075 * x * k, 0.03 * k, 0.07 * k), c)
        P("cone", f"earmesh.{s}", dark, e, loc=(0, 0, ln * 0.8), scale=(0.04, 0.018, ln), r1=1, r2=0.15 if x < 0 else 0.6,
          seg=6, rot=(0, 12 * x, 0))
    return c
