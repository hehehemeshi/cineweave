"""Con vật đổi tư thế thì từng chân nhấc lên bước tới chỗ mới, không trượt. Dùng trong motion.follow.mix; tách riêng vì chỉ con vật cần.

Thứ tự khi ngồi xuống: hai chân sau bước lên hết rồi mông mới hạ (mông hạ trước thì nuốt mất cẳng chân); chân sau bên kia đi trước, nấp sau
chân bên này. Đứng dậy thì ngược lại: nhổm mông trước rồi mới lùi chân. Mỗi lúc nhiều nhất một chân sau và một chân trước rời đất.
"""
import numpy as np

UP = 8.0                                                                    # nhấc cao nhất
HOLD = 2.4                                                                  # ngồi: mông chờ chân; đứng: mông đi trước. Càng lớn càng cách xa
WALK = {"hn": (0.0, 0.5), "ff": (0.0, 0.5), "hf": (0.5, 0.5), "fn": (0.5, 0.5)}            # (bắt đầu, kéo dài) theo phần của chỗ nối: từng cặp chéo
SIT = {"hf": (0.0, 0.36), "fn": (0.0, 0.36), "hn": (0.34, 0.36), "ff": (0.34, 0.36)}
STAND = {"hn": (0.25, 0.38), "ff": (0.25, 0.38), "hf": (0.62, 0.38), "fn": (0.62, 0.38)}


def tread(a, b, t, ease):
    """Khoá feet, plant, sit của tư thế hoà từ a sang b ở phần t. plant: chân đó đã theo chỗ đứng lúc ngồi bao nhiêu phần. ease: hàm êm 0..1."""
    out = dict(feet={}, plant={})
    sa, sb = (q.get("sit", 0.0) for q in (a, b))
    if sa or sb:
        out["sit"] = sa + (sb - sa) * (t ** HOLD if sb > sa else 1.0 - (1.0 - t) ** HOLD)
    old, new = 1.0 - ease(t / 0.4), ease((t - 0.4) / 0.6)                   # chân còn nhấc dở của động tác cũ thì đặt xuống trước, động tác mới nhấc sau
    for n, (late, step) in (SIT if sb > sa else STAND if sb < sa else WALK).items():
        (xa, ha, ra), (xb, hb, rb) = (q.get("feet", {}).get(n, (0.0, 0.0, 0.0)) for q in (a, b))
        pa, pb = (q.get("plant", {}).get(n, s) for q, s in ((a, sa), (b, sb)))
        v = min(1.0, max(0.0, (t - late) / step))
        u = ease((v - 0.12) / 0.76)                                         # nhấc lên rồi mới đi, hạ xuống thẳng: không quệt trên đất
        far = abs(xb - xa) + (45.0 * abs(pb - pa) if n[0] == "h" else 0.0)  # ngồi xuống thì hai chân sau bước lên, hai chân trước đứng yên
        hop = np.sin(np.pi * v) ** 2 * min(1.0, far / 16.0)
        out["feet"][n] = (xa + (xb - xa) * u, ha * old + hb * new + UP * hop, ra * old + rb * new + 16.0 * hop)
        out["plant"][n] = pa + (pb - pa) * u
    return out
