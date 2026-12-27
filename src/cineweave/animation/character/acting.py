"""Công cụ diễn xuất dùng chung cho mọi phim: đặt tay bằng điểm đích, pha góc tay, đổi nét mặt theo thời gian, dấu
chân, tia lấp lánh. Dáng người và bước đi lấy từ cast.py và motion.py; file này chỉ thêm phần "diễn".

    reach(ch, kw, "n", (x, y))          góc tay để bàn tay tới một điểm, xương không đổi dài
    mix_arm(a, b, w)                    pha hai bộ góc tay theo đường ngắn nhất
    face_track([(t, số khung, mặt)], blinks=(...))   nét mặt đổi dần, có chớp mắt
    footprints(poses, infos, start, pre)             chỗ mỗi bàn chân đặt xuống
    bump(u), ramp(t, a, b)              đường cong nhịp: nhô lên rồi về 0; chuyển mượt từ 0 tới 1
"""
import math

import numpy as np

from cineweave.animation.character import cast
from cineweave.animation.motion import motion

FKEYS = ("eyes", "happy", "mouth", "smile", "brow", "brow_tilt", "eye_wide", "blush")
_s = motion._smooth


def ramp(t, a, b):
    return _s((t - a) / (b - a))


def bump(u):
    return math.sin(math.pi * min(max(u, 0.0), 1.0)) ** 2


def face(ch, name, **kw):
    """Bộ tham số mặt của một biểu cảm có tên trong memory/cast/emotions.json, có thể chỉnh vài tham số."""
    d = {k: float(ch.emotions["presets"][name][k]) for k in FKEYS}
    d.update(kw)
    return d


def footprints(poses, infos, start, pre=0, ground=lambda f: 0.0):
    """[(khung, x, y)] chỗ mỗi bàn chân đặt xuống khi đang đi; start: khung phim của dáng thứ `pre`."""
    prints = []
    for key, side in (("n", -1), ("f", 1)):
        was = True
        for i, (p, info) in enumerate(zip(poses, infos)):
            on = info["stance_" + key]
            if on and not was and info["v"] > 0.01:
                fr = start + max(i - pre, 0)
                prints.append((fr, p["x"] + p["foot_" + key][0] + side * 0.076, ground(fr)))
            was = on
    return prints


def reach(ch, kw, key, target, bend="down"):
    """Góc (cánh tay, cẳng tay) để TÂM BÀN TAY của tay `key` tới điểm `target` (toạ độ thế giới); xương không đổi dài.
    bend: "down" khuỷu chúc xuống (tay với ra trước), "up" khuỷu hướng lên."""
    p = ch.pose(kw)
    s = ch.skeleton(p)["limbs"][key]["shoulder"]
    tgt = np.asarray(target, float) - np.array([p["x"], p["y"]])
    l1, l2, off = ch.P["upper_arm"], ch.P["forearm"], ch.P["hand_offset"]
    fore = cast.unit(tgt - s)
    for _ in range(4):                                     # bàn tay nằm ngoài cổ tay một đoạn theo hướng cẳng tay
        sols = [cast.ik(s, tgt - fore * off, l1, l2, side) for side in (1, -1)]
        el, wr = (min if bend == "down" else max)(sols, key=lambda q: q[0][1])
        fore = cast.unit(wr - el)
    ang = lambda a, b: math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) - p["lean"]
    return ang(s, el), ang(el, wr)


def mix_arm(a, b, w, direct=False):
    """Pha hai bộ góc tay; mặc định đi theo đường ngắn nhất, direct=True thì nội suy thẳng trên số."""
    out = []
    for u, v in zip(a, b):
        if not direct:
            v = u + ((v - u + 180.0) % 360.0 - 180.0)
        out.append(u + (v - u) * w)
    return tuple(out)


def face_track(keys, blinks=()):
    """keys: [(t bắt đầu, số khung chuyển, bộ tham số mặt)], theo thứ tự. Trả về hàm t -> bộ tham số mặt.
    Mặt đổi dần trong vài khung và thường kèm một cái chớp mắt, không nhảy trong một khung."""
    def at(t):
        cur = dict(keys[0][2])
        for t0, dur, tgt in keys[1:]:
            w = ramp(t, t0, t0 + max(dur, 1e-6)) if t >= t0 else 0.0
            cur = {k: cur[k] + (tgt[k] - cur[k]) * w for k in FKEYS}
        for b in blinks:                                   # chớp: 1 khung khép, 2 khung nhắm, 1 khung mở
            d = t - b
            if -1 <= d <= 2:
                cur["eyes"] *= (0.45, 0.05, 0.05, 0.5)[int(d) + 1]
        return cur
    return at


def sparkle_points(c, r, rot_deg=0.0, thin=0.16):
    """Tia sáng bốn cánh, cánh lõm và mảnh."""
    pts = []
    for i in range(8):
        a = math.radians(rot_deg + i * 45.0)
        rr = r if i % 2 == 0 else r * thin
        pts.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a)))
    return np.array(pts)
