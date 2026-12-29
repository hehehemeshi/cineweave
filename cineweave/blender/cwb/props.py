"""Đạo cụ. Gốc toạ độ đặt ở chỗ tay cầm."""
from .toon import new_collection, prim


def build_cup(spec):
    """Chén Cơm Cháy: gỗ cơm cháy sẫm, vành bọc bạc."""
    cid = spec["id"]
    c = new_collection(cid)
    wood, silver = spec.get("wood", "#4a3326"), spec.get("rim", "#d9dde2")
    prim("cone", f"{cid}/bowl", wood, coll=c, loc=(0, 0, 0.045), scale=(0.05, 0.05, 0.04), r1=0.62, r2=1, seg=14)
    prim("cone", f"{cid}/rim", silver, coll=c, loc=(0, 0, 0.09), scale=(0.053, 0.053, 0.009), seg=14)
    prim("cone", f"{cid}/inside", "#2a1c15", coll=c, loc=(0, 0, 0.0995), scale=(0.045, 0.045, 0.001), seg=14,
         flat=True, lines=False)
    prim("cone", f"{cid}/foot", wood, coll=c, loc=(0, 0, 0.004), scale=(0.03, 0.03, 0.006), seg=12)
    return c
