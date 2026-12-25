"""Phim ngắn "Chiếc khăn ấm" (36 giây, 9:16): Sao gặp một người tuyết đang run và quàng cho nó chiếc khăn của mình.

    python short.py still 300 [--draft]        một khung -> out/short_still_0300.png
    python short.py board                      bảng phân cảnh: một khung chính mỗi cảnh -> out/short_board.jpg
    python short.py render [--draft] [--range a b]   render (tự chia đoạn 96 khung, mỗi đoạn một tiến trình) rồi ghép mp4

Nhân vật lấy từ hồ sơ trong memory/cast (cast.py), đi và chạy từ motion.py; cảnh nền theo các playbook
`night-snow-background-depth-planes`, `camera-plan-vertical-short-shot`, `relight-moon-night-to-warm-lamp`.
Kịch bản: short_script.md.
"""
import math
import os
import subprocess
import sys

import numpy as np

import cast
import char
import gpkit as gk
import motion
from xmas import fill_geom, sparkle_points
from shapely.geometry import Polygon
from shapely.ops import unary_union

FPS = 24
SHOTS = [("s1", 1, 108), ("s2", 109, 216), ("s3", 217, 276), ("s4", 277, 360), ("s5", 361, 420), ("s6", 421, 540),
         ("s7", 541, 612), ("s8", 613, 744), ("s9", 745, 864)]
END = SHOTS[-1][2]
SNOW_X, SNOW_Y = 3.3, 0.10            # người tuyết
LAMP_X, LAMP_Y = 5.0, 0.45            # cột đèn, đứng lùi sau người tuyết
SAO_X = 1.55                          # chỗ Sao đứng cạnh người tuyết
WALK_V = motion.speed("walk")
FKEYS = ("eyes", "happy", "mouth", "smile", "brow", "brow_tilt", "eye_wide", "blush")
PROP = cast.read("props", "snowman")
_s = motion._smooth


# ------------------------------------------------------------------ ánh sáng của cảnh
LAMP_TOP = (LAMP_X, LAMP_Y + 6.05)    # bóng đèn
MOON = dict(lit=(0.95, 0.94, 1.00), shade=(0.64, 0.63, 0.90), dir=122.0, front=0.62)
WARM = dict(lit=(1.00, 0.97, 0.90), shade=(0.72, 0.56, 0.68), front=0.42)
SNOW = PROP["palette"]["snow"]
SNOW_SHADE = "#c2cdee"                # bóng trên tuyết lấy màu trời đêm, không ngả tím hồng của bóng đèn
SHADOW_H = 10.0                       # độ cao đèn dùng để chiếu bóng xuống tuyết (cao hơn hình vẽ để bóng không quá dài)


class SceneLight(char.Light):
    """Ánh sáng tại một chỗ của cảnh: ánh trăng (hướng cố định, trên trái) pha với đèn đường. Mức pha và hướng đèn
    tính từ vị trí thật của bóng đèn, nên đứng bên nào cột đèn thì mảng bóng nằm bên kia.

    Ánh trăng ở đây gần trung tính và chiếu hơi chếch từ phía trước: nhân một màu xanh đậm vào da cam sẽ ra xám,
    và hướng sáng quá ngang làm mảng bóng phủ gần nửa mặt."""

    def __init__(self, x, y=2.3):
        dx, dy = LAMP_TOP[0] - x, LAMP_TOP[1] - y
        w = 1.0 - ramp(abs(dx), 3.6, 6.5)        # tròn 1 ở chỗ Sao đứng cạnh người tuyết
        self.w = w
        self.lit_mul = np.array(MOON["lit"]) * (1 - w) + np.array(WARM["lit"]) * w
        self.shade_mul = np.array(MOON["shade"]) * (1 - w) + np.array(WARM["shade"]) * w
        ang = math.radians(MOON["dir"] * (1 - w) + math.degrees(math.atan2(dy, dx)) * w)
        self.dir = np.array([math.cos(ang), math.sin(ang)])
        self.front = MOON["front"] * (1 - w) + WARM["front"] * w
        self.l2 = self.dir * math.sqrt(1.0 - self.front ** 2)

    def shade(self, name):
        if name == SNOW:
            return SNOW_SHADE
        base = char._rgb(char.LOCAL.get(name, name))
        k = char.SOFT.get(name, 0.0) + (0.14 * (1 - self.w) if name == "skin" else 0.0)
        return char._hex(base * (self.shade_mul * (1 - k) + self.lit_mul * k))


def shadow_on_snow(polys, y0, kind):
    """Bóng của các đường bao đổ xuống mặt tuyết ở vạch đất y0. Điểm cao h so với đất:
    "moon": trượt sang phải 0,45·h và về phía máy quay 0,18·h (trăng ở trên trái, phía sau cảnh);
    "lamp": chiếu từ bóng đèn (nguồn điểm) ra xa cột đèn, và về phía máy quay vì cột đèn đứng lùi phía sau.
    Chân chạm đất thì bóng dính vào chân; nhảy lên thì bóng tự tách ra. Trả về một đa giác gộp."""
    out = []
    for p in polys:
        p = np.asarray(p, float)
        h = np.clip(p[:, 1] - y0, 0.0, SHADOW_H * 0.7)
        if kind == "moon":
            q = np.stack([p[:, 0] + 0.45 * h, y0 - 0.02 - 0.18 * h], axis=1)
        else:
            k = h / (SHADOW_H - h)
            q = np.stack([p[:, 0] - k * (LAMP_X - p[:, 0]), y0 - 0.02 - k * (LAMP_Y - y0) - 0.10 * h], axis=1)
        g = Polygon(q).buffer(0)
        if not g.is_empty:
            out.append(g)
    return unary_union(out) if out else None


def ramp(t, a, b):
    return _s((t - a) / (b - a))


def bump(u):
    return math.sin(math.pi * min(max(u, 0.0), 1.0)) ** 2


def ground_y(f):
    """Sao đứng trên vạch y = 0; ở cảnh 8 cô bước chéo ra phía máy quay để chạy vòng trước mặt người tuyết."""
    name, t, _ = shot_at(f)
    return -0.42 * ramp(t, 42, 60) if name == "s8" else 0.0


def shot_at(f):
    for name, a, b in SHOTS:
        if a <= f <= b:
            return name, f - a, b - a + 1
    raise ValueError(f)


# ------------------------------------------------------------------ diễn xuất của Sao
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


SCARF_OFF = 361 + 36                  # khung Sao kéo khăn ra khỏi cổ: từ đây cô mặc bộ không khăn
CHEST_N, CHEST_F = (0.42, 2.05), (0.62, 2.18)      # hai bàn tay chụm trước ngực (so với chỗ đứng), nhìn 3/4
NECK_GRIP = (0.38, 2.36)                           # bàn tay nắm vòng khăn ở trước cổ


def sao_tracks():
    """Mọi dáng của Sao theo khung: {khung: (dáng đã có phần mềm bám theo, tên trang phục)}, và danh sách dấu chân.

    Quy ước tay ở góc nhìn 3/4 (quay mặt sang phải hình): tay xa luôn vẽ SAU thân, chỉ ló ra ngoài mép thân; tay gần
    vẽ trước thân nhưng sau đầu (near_mid), trừ lúc bàn tay cầm khăn trước cổ. Dáng tay đặt bằng điểm đích của bàn
    tay, khuỷu chúc xuống; tay giơ cao thì dang ra ngoài để bàn tay nằm ngoài vành tóc."""
    ch = cast.load("sao", "winter")
    E = ch.emotions["presets"]

    def face(name, **kw):
        d = {k: float(E[name][k]) for k in FKEYS}
        d.update(kw)
        return d

    happy, worried, laugh = face("happy"), face("worried"), face("laugh")
    oh = face("awe", smile=0.25, mouth=0.36)
    kind = face("determined", eyes=1.0, mouth=0.12, smile=0.8, brow=0.25, brow_tilt=-0.25, blush=1.1)
    out, prints = {}, []

    def emit(name, kws, infos, faces, pre, outfit="winter", post=None):
        start = dict((s[0], s[1]) for s in SHOTS)[name]
        poses = motion.soften(ch, [ch.pose(kw, **faces(i - pre)) for i, kw in enumerate(kws)])
        for key, side in (("n", -1), ("f", 1)):            # dấu chân: chỗ mỗi bàn chân đặt xuống
            was = True
            for i, (p, info) in enumerate(zip(poses, infos)):
                on = info["stance_" + key]
                if on and not was and info["v"] > 0.01:
                    fr = start + max(i - pre, 0)
                    prints.append((fr, p["x"] + p["foot_" + key][0] + side * 0.076, ground_y(fr)))
                was = on
        for i in range(pre, len(poses)):
            t, p = i - pre, poses[i]
            if post:
                p = post(t, p)
            out[start + t] = (p, outfit(t) if callable(outfit) else outfit)
        return poses[-1]

    def shifted(kws, x_at, index):
        dx = x_at - kws[index]["x"]
        for kw in kws:
            kw["x"] += dx
        return kws

    def hand(kw, key, dx, dy, bend="down"):
        return reach(ch, kw, key, (kw["x"] + dx, kw.get("y", 0.0) + dy), bend)

    def look_down(kw, w):
        kw["head_tilt"] += -3.0 * w
        kw["pitch"] = -0.45 * w
        kw["gaze"] = (0.8, -0.3 - 0.5 * w)

    def standing(n_, pre_=24):
        ks, inf = motion.travel(pre_ + n_, lambda f: (0.0, 0.0))
        shifted(ks, SAO_X, 0)
        return ks, inf, pre_

    # ---- cảnh 1: đi vào khung, vui vẻ
    pre, n = 48, 108
    kws, infos = motion.travel(pre + n, lambda f: (0.0, 1.0))
    shifted(kws, -11.0, pre)
    for kw in kws:
        kw.update(gaze=(0.3, 0.5), head_tilt=kw["head_tilt"] - 2.0, near_mid=1.0)
    end1 = emit("s1", kws, infos, face_track([(0, 0, happy)], blinks=(50,)), pre)

    # ---- cảnh 2: đi tiếp, chậm lại, đứng sững vì thấy người tuyết
    n = 108
    kws, infos = motion.travel(pre + n, lambda f: (0.0, 1.0 - ramp(f - pre, 40, 54)), phase=0.5)
    shifted(kws, end1["x"] + WALK_V, pre)
    for i, kw in enumerate(kws):
        t = i - pre
        pop = ramp(t, 63, 68)
        kw["crouch"] += 0.07 * bump((t - 57) / 9)                       # lấy đà: nhún xuống, chớp mắt
        kw["head_tilt"] += 4.0 * bump((t - 57) / 8) - 3.0 * pop
        kw["lean"] += -3.5 * pop + 1.5 * bump((t - 66) / 10)            # bật lên, vươn về phía trước, rồi lắng
        up = pop * (1 - 0.3 * ramp(t, 84, 96))
        if up > 0:                                                      # hai tay co lên trước ngực
            kw["arm_n"] = mix_arm(kw["arm_n"], hand(kw, "n", *CHEST_N), up * _s((t - 64) / 5))
            kw["arm_f"] = mix_arm(kw["arm_f"], hand(kw, "f", *CHEST_F), up)
        kw["gaze"] = (0.3 + 0.7 * pop, 0.5 - 1.0 * pop)
        kw["near_mid"] = 1.0
    emit("s2", kws, infos, face_track([(0, 0, happy), (63, 3, oh), (86, 8, worried)], blinks=(60, 84)), pre)

    # ---- cảnh 4: bước lại gần, lo lắng; bàn tay gần đưa lên nắm vòng khăn trước cổ
    n = 84
    kws, infos = motion.travel(pre + n, lambda f: (0.0, 1.0 - ramp(f - pre, 38, 52)))
    shifted(kws, SAO_X, len(kws) - 1)
    for i, kw in enumerate(kws):
        t = i - pre
        look_down(kw, ramp(t, 54, 66))
        w = ramp(t, 66, 80)
        kw["near_mid"] = 0.0 if t >= 64 else 1.0
        if w > 0:
            kw["arm_n"] = mix_arm(kw["arm_n"], hand(kw, "n", *NECK_GRIP), w)
    emit("s4", kws, infos, face_track([(0, 0, worried)], blinks=(30, 70)), pre)

    # ---- cảnh 5: cận mặt; nghĩ một nhịp, quyết định, kéo khăn khỏi cổ và chìa về phía người tuyết
    kws, infos, pre5 = standing(60)
    for i, kw in enumerate(kws):
        t = i - pre5
        look_down(kw, 1.0 - 0.6 * ramp(t, 14, 22))
        kw["pitch"] = kw["pitch"] - 0.5 * bump((t - 24) / 10)           # gật đầu
        kw["head_tilt"] += 3.0 * bump((t - 24) / 10)
        pull = ramp(t, 34, 46)
        kw["lean"] += 2.0 * bump((t - 31) / 8) - 5.0 * pull             # ngả nhẹ ra sau lấy đà rồi đưa người tới
        kw["arm_n"] = hand(kw, "n", NECK_GRIP[0] + 0.46 * pull, NECK_GRIP[1] - 0.14 * pull + 0.10 * bump(pull))
        kw["near_mid"] = 0.0
    rope = {}

    def scarf_in_hand(t, p):
        """Từ lúc khăn rời cổ: chiếc khăn là một dải mềm bị bàn tay kéo đi (mỗi đốt giữ nguyên độ dài, có quán tính)."""
        if t < SCARF_OFF - 361:
            return p
        g = np.array([p["x"], p["y"]])
        sk = ch.skeleton(p)
        h = sk["limbs"]["n"]["hand"] + g
        if not rope:
            k = sk["knot"] + g
            pts = np.array([h, g + (0.05, 2.34), g + (-0.30, 2.40), k, k + (-0.05, -0.30), k + (-0.08, -0.60), k + (-0.06, -0.88)])
            rope.update(pts=pts, prev=pts.copy(), seg=np.linalg.norm(np.diff(pts, axis=0), axis=1))
        pts, prev = rope["pts"], rope["prev"]
        new = pts + (pts - prev) * 0.55 + np.array([0.0, -0.035])
        for _ in range(3):
            new[0] = h
            for i in range(1, len(new)):
                new[i] = new[i - 1] + cast.unit(new[i] - new[i - 1]) * rope["seg"][i - 1]
        rope["prev"], rope["pts"] = pts, new
        return dict(p, ribbon=new.copy())

    emit("s5", kws, infos, face_track([(0, 0, worried), (15, 5, kind)], blinks=(13,)), pre5,
         outfit=lambda t: "winter" if t < SCARF_OFF - 361 else "winter_noscarf", post=scarf_in_hand)

    # ---- cảnh 6: thắt khăn cho người tuyết, lùi tay, chụm tay nhìn nó cười
    kws, infos, pre6 = standing(120)
    neck = np.array([SNOW_X, SNOW_Y + PROP["proportions"]["neck_y"]])
    for i, kw in enumerate(kws):
        t = i - pre6
        tie = 1.0 - ramp(t, 20, 34)                                     # 1: đang cúi thắt khăn
        kw["lean"] += -15.0 * tie + 2.5 * bump((t - 30) / 14)
        kw["crouch"] += 0.14 * tie + 0.05 * bump((t - 84) / 8)
        look_down(kw, 0.4 + 0.6 * tie)
        kw["y"] = 0.04 * bump((t - 88) / 10)                            # nhún một cái khi bật cười
        tug = 0.05 * math.sin(2 * math.pi * t / 8.0) * (1 - ramp(t, 14, 20))
        a_n = reach(ch, kw, "n", neck + (-0.90, -0.10 + tug))             # tay gần kéo đuôi khăn
        a_f = reach(ch, kw, "f", neck + (-0.64, 0.10 - tug))              # tay xa giữ nút khăn
        clasp = ramp(t, 24, 40)
        kw["arm_n"] = mix_arm(a_n, hand(kw, "n", *CHEST_N), clasp)
        kw["arm_f"] = mix_arm(a_f, hand(kw, "f", *CHEST_F), clasp)
        kw["near_mid"] = 1.0
    emit("s6", kws, infos, face_track([(0, 0, kind), (24, 6, happy), (60, 3, oh), (88, 4, laugh)], blinks=(22, 58)), pre6,
         outfit="winter_noscarf")

    # ---- cảnh 7: nhảy lên reo, hai tay dang ra ngoài
    kws, infos, pre7 = standing(72)
    for i, kw in enumerate(kws):
        t = i - pre7
        u = (t - 8) / 12.0
        air = 4 * u * (1 - u) if 0 < u < 1 else 0.0
        kw["y"] = 0.75 * air
        kw["crouch"] += 0.28 * ramp(t, 0, 6) * (1 - ramp(t, 7, 10)) + 0.24 * ramp(t, 19, 22) * (1 - ramp(t, 22, 31))
        kw["crouch"] += 0.03 * (1 - math.cos(2 * math.pi * t / 14.0)) * ramp(t, 40, 46)
        kw["lean"] += 4.0 * bump((t - 3) / 8) - 3.0 * air
        kw["head_tilt"] += 3.0 * math.sin(2 * math.pi * t / 14.0) * ramp(t, 38, 46)
        kw["foot_n"] = (0.0, 0.0, 26.0 * air)
        kw["foot_f"] = (0.0, 0.0, 30.0 * air)
        up = ramp(t, 5, 13) * (1 - ramp(t, 26, 40))
        down = bump(t / 8.0) * 0.8
        wob = 6.0 * math.sin(2 * math.pi * (t - 13) / 9.0) * ramp(t, 13, 16)       # tay rung nhẹ khi đang giơ
        kw["arm_n"] = mix_arm(mix_arm(hand(kw, "n", *CHEST_N), (-128.0, -112.0), down), (160.0 - wob, 150.0 - wob), up)
        kw["arm_f"] = mix_arm(mix_arm(hand(kw, "f", *CHEST_F), (-58.0, -70.0), down), (20.0 + wob, 30.0 + wob), up)
        kw["gaze"] = (0.6, -0.2)
        kw["near_mid"] = 1.0
    emit("s7", kws, infos, face_track([(0, 0, laugh)]), pre7, outfit="winter_noscarf")

    # ---- cảnh 8: vẫy chào người tuyết bằng tay xa, lấy đà rồi chạy về nhà
    pre8, n = 24, 132
    kws, infos = motion.travel(pre8 + n, lambda f: (ramp(f - pre8, 40, 46), ramp(f - pre8, 46, 56)))
    shifted(kws, SAO_X, 0)
    for i, kw in enumerate(kws):
        t = i - pre8
        w = ramp(t, 2, 10) * (1 - ramp(t, 32, 42))
        wave = (4.0 + 6.0 * bump((t - 6) / 8), 36.0 + 18.0 * math.sin(2 * math.pi * (t - 8) / 10.0) * ramp(t, 6, 12))
        kw["arm_f"] = mix_arm(kw["arm_f"], wave, w)
        kw["shoulder_tilt"] += 4.0 * w
        kw["crouch"] += 0.16 * bump((t - 37) / 11)                      # lấy đà trước khi chạy
        kw["lean"] += 3.5 * bump((t - 36) / 9)
        kw["gaze"] = (0.8, -0.4 * (1 - ramp(t, 40, 46)))
        kw["near_mid"] = 1.0
    emit("s8", kws, infos, face_track([(0, 0, happy), (42, 4, laugh)], blinks=(36,)), pre8, outfit="winter_noscarf")
    return out, prints


def draw_ribbon(pen, pts, pal):
    """Chiếc khăn cầm trong tay: dải mềm có sọc và tua, rồi ngón cái đè lên chỗ nắm."""
    L = pen.light
    pts = np.asarray(pts, float)
    pen.shape(char.tube(pts, [0.10, 0.13, 0.14, 0.15, 0.15, 0.16, 0.17]), pal["scarf"], shade_w=0.08)
    for i in (2, 4):
        e = cast.unit(pts[i + 1] - pts[i - 1])
        nrm = np.array([-e[1], e[0]])
        pen.line_open([pts[i] - nrm * 0.13, pts[i] + nrm * 0.13], lw=2.0, taper=(0.9, 0.9), color=L.lit(pal["scarf2"]))
    e = cast.unit(pts[-1] - pts[-2])
    nrm = np.array([-e[1], e[0]])
    for o in (-0.10, 0.0, 0.10):
        a = pts[-1] + nrm * o + e * 0.10
        pen.line_open([a, a + e * 0.13], lw=1.5, taper=(0.9, 0.2), color=L.lit(pal["scarf"]))
    pen.shape(gk.ellipse(pts[0][0] + 0.02, pts[0][1] + 0.01, 0.12, 0.10, n=20), pal["mitt"], shade_w=0.0, lw=0.8)


# ------------------------------------------------------------------ người tuyết
def snowman_state(f):
    name, t, n = shot_at(f)
    st = dict(mood=-1.0, shiver=1.0, scarf=0.0, arms=0.0, wave_l=0.0, wave_r=0.0, blink=0.0, bounce=0.0, blush=0.0,
              gust=0.0, tilt=0.0)
    if name == "s3":
        st["gust"] = bump((t - 12) / 34)
        st["blink"] = 1.0 if 40 <= t <= 42 else 0.0
        st["tilt"] = -3.0 * st["gust"]
    elif name == "s6":
        st.update(scarf=1.0, shiver=1.0 - ramp(t, 10, 34), blink=1.0 if 44 <= t <= 46 else 0.0)
        st["mood"] = -1.0 + 2.2 * ramp(t, 48, 56) - 0.2 * ramp(t, 56, 62)
        st["arms"] = 1.12 * ramp(t, 54, 62) - 0.12 * ramp(t, 62, 68)
        st["blush"] = ramp(t, 54, 64)
        st["bounce"] = 0.10 * bump((t - 50) / 12)
        st["gust"] = 0.5 * bump(t / 16.0)                               # khăn còn đung đưa sau khi thắt
    elif name == "s7":
        st.update(scarf=1.0, shiver=0.0, mood=1.0, arms=1.0, blush=1.0)
        st["bounce"] = 0.07 * bump((t - 21) / 10) + 0.025 * (1 - math.cos(2 * math.pi * t / 14.0)) * ramp(t, 40, 46)
        st["tilt"] = 2.5 * math.sin(2 * math.pi * t / 28.0)
    elif name == "s8":
        st.update(scarf=1.0, shiver=0.0, mood=1.0, arms=1.0, blush=1.0)
        st["wave_l"] = 20.0 * math.sin(2 * math.pi * (t - 12) / 10.0) * ramp(t, 10, 16) * (1 - ramp(t, 36, 44))
        st["wave_r"] = 22.0 * math.sin(2 * math.pi * (t - 62) / 11.0) * ramp(t, 60, 68)
        st["gust"] = 1.2 * bump((t - 58) / 30)
        st["tilt"] = -2.0 * bump((t - 58) / 30)
        st["blink"] = 1.0 if 100 <= t <= 102 else 0.0
    elif name == "s9":
        st.update(scarf=1.0, shiver=0.0, mood=1.0, arms=1.0, blush=1.0)
        st["tilt"] = 1.5 * math.sin(2 * math.pi * t / 60.0)
        st["blink"] = 1.0 if t in (40, 41, 42, 86, 87) else 0.0
        st["gust"] = 0.25 * math.sin(2 * math.pi * t / 48.0) ** 2
    elif name == "s4":
        st["shiver"] = 0.85
    return st


def draw_snowman(pen, st, f):
    P, C = PROP["proportions"], PROP["palette"]
    L = pen.light
    rng = np.random.default_rng(f // 2)
    sh = st["shiver"]
    jit = np.array([0.028 * sh * (1 if (f // 2) % 2 else -1), 0.0])            # run: lắc ngang, đổi bên mỗi 2 khung
    sq = st["bounce"]
    bc, hc = np.array(P["body_c"]), np.array(P["head_c"]) + (0.0, -0.9 * sq)
    tl = st["tilt"]

    def B(pts):
        return np.asarray(pts, float) + jit

    def Hd(pts):                                                               # đầu: nghiêng quanh cổ
        pts = np.atleast_2d(np.asarray(pts, float))
        piv = np.array([0.0, P["neck_y"]])
        return char.rot(pts - piv, tl) + piv + jit * 1.4 + (0.0, -0.9 * sq)

    twig = L.lit(C["twig"])

    def arm(side, wave):                                                       # cành cây: rũ khi buồn, giơ khi vui
        a = st["arms"]
        base = np.array([side * 0.82, P["arm_y"]]) + jit
        down, up = (-132.0, 148.0) if side < 0 else (-48.0, 32.0)
        if side < 0:
            ang = down + ((up - 360.0) - down) * a                             # tay trái hình vòng qua phía ngoài
        else:
            ang = down + (up - down) * a
        ang += wave + 4.0 * sh * (1 if (f // 2) % 2 else -1)
        d = char.d2(ang)
        tip = base + d * P["arm_len"]
        pen.line_open([base, base + d * P["arm_len"] * 0.5 + char.d2(ang + 90) * 0.04, tip], lw=2.6, taper=(0.9, 0.35), color=twig)
        for k, da in ((0.62, 38.0), (0.78, -34.0)):
            q = base + d * P["arm_len"] * k
            pen.line_open([q, q + char.d2(ang + da) * 0.26], lw=1.7, taper=(0.9, 0.2), color=twig)

    arm(1, st["wave_r"])
    arm(-1, st["wave_l"])
    body = gk.ellipse(bc[0], bc[1] - 0.25 * sq, P["body_rx"] * (1 + 0.25 * sq), P["body_ry"] * (1 - 0.3 * sq), n=56)
    pen.shape(B(body), C["snow"], shade_w=0.2, round_=True, flat=0.35)
    for by in (1.16, 0.74):
        pen.shape(B(gk.ellipse(-0.20, by, 0.075, n=14)), C["coal"], shade=False, lw=0.7)
    head = gk.ellipse(hc[0], P["head_c"][1], P["head_r"], n=48)
    head_pts = Hd(head)
    pen.shape(head_pts, C["snow"], shade_w=0.2, round_=True, flat=0.4)
    pen.cast(head_pts, B(body), 0.07, C["snow"])
    fx = P["face_dx"]
    # xô thiếc đội lệch
    bk = char.rot(np.array([(-0.50, 0.0), (0.50, 0.0), (0.38, 0.62), (-0.38, 0.62)]), 10.0) + (0.10, P["head_c"][1] + 0.50)
    pen.shape(Hd(bk), C["bucket"], shade_w=0.10)
    rim = char.rot(np.array([(-0.56, -0.06), (0.56, -0.06), (0.56, 0.07), (-0.56, 0.07)]), 10.0) + (0.10, P["head_c"][1] + 0.50)
    pen.shape(Hd(rim), C["bucket_rim"], shade_w=0.0, lw=0.8)
    if st["blush"] > 0.02:
        for bx in (-0.44, 0.26):
            gk.stroke(pen.d, pen.xf(Hd(gk.ellipse(fx + bx, P["mouth_y"] + 0.14, 0.13, 0.08, n=18))), material=pen.fillmat,
                      cyclic=True, fill_color=L.lit(C["blush"]), fill_opacity=0.75 * st["blush"])
    for ex in (-P["eye_dx"] - 0.05, P["eye_dx"] - 0.02):                       # mắt than
        ry = P["eye_r"] * (0.18 if st["blink"] > 0.5 else 1.0 + 0.15 * max(st["mood"], 0))
        pen.shape(Hd(gk.ellipse(fx + ex, P["eye_y"], P["eye_r"], ry, n=14)), C["coal"], shade=False, lw=0.7)
        if st["mood"] < -0.2 and st["blink"] < 0.5:                            # mày rũ khi buồn
            pen.line_open(Hd([(fx + ex - 0.11, P["eye_y"] + 0.13 + (0.05 if ex > 0 else -0.03)),
                              (fx + ex + 0.11, P["eye_y"] + 0.13 + (-0.03 if ex > 0 else 0.05))]), lw=1.3, color=char.INK)
    m = st["mood"]
    for i in range(5):                                                         # miệng: năm viên than xếp cung
        u = i / 2.0 - 1.0
        mx = fx - 0.12 + u * P["mouth_half"]
        my = P["mouth_y"] + 0.12 * m * (u * u - 0.55)
        pen.shape(Hd(gk.ellipse(mx, my, 0.045, n=10)), C["coal"], shade=False, lw=0.6)
    nb = np.array(P["nose_base"])
    nose = [nb + (0.0, 0.085), nb + (-P["nose_len"], -0.04 + 0.03 * m), nb + (0.0, -0.085)]
    pen.shape(Hd(nose), C["carrot"], shade_w=0.05, lw=0.9)
    if st["scarf"] > 0.5:                                                      # khăn của Sao
        ny = P["neck_y"]
        band = gk.smooth([(-0.66, ny + 0.16), (0.0, ny + 0.06), (0.66, ny + 0.16), (0.70, ny - 0.06), (0.0, ny - 0.20),
                          (-0.70, ny - 0.06)], closed=True, step=0.03)
        sway = -6.0 + 26.0 * st["gust"] + 5.0 * sh * (1 if (f // 2) % 2 else -1)
        k0 = np.array([-0.50, ny - 0.02])
        tail = [k0, k0 + char.d2(-100 - sway * 0.4) * 0.30, k0 + char.d2(-100 - sway * 0.4) * 0.30 + char.d2(-97 - sway) * 0.30,
                k0 + char.d2(-100 - sway * 0.4) * 0.30 + char.d2(-97 - sway) * 0.30 + char.d2(-92 - sway * 1.5) * 0.28]
        tail = np.array(tail)
        pen.shape(B(char.tube(tail, [0.12, 0.15, 0.16, 0.17])), C["scarf"], shade_w=0.07)
        e = cast.unit(tail[-1] - tail[-2])
        nrm = np.array([-e[1], e[0]])
        for o in (-0.10, 0.0, 0.10):
            a = tail[-1] + nrm * o + e * 0.10
            pen.line_open(B([a, a + e * 0.13]), lw=1.5, taper=(0.9, 0.2), color=L.lit(C["scarf"]))
        mid = (tail[2] + tail[3]) / 2
        pen.line_open(B([mid - nrm * 0.14, mid + nrm * 0.14]), lw=2.0, taper=(0.9, 0.9), color=L.lit(C["scarf2"]))
        pen.shape(B(band), C["scarf"], shade_w=0.10)         # khăn quấn ngoài cổ: chỉ có dải bóng ở mép khuất của nó
        for sx in (-0.30, 0.12, 0.44):
            pen.line_open(B([(sx, ny + 0.10 - 0.05 * (1 - abs(sx))), (sx + 0.02, ny - 0.13 - 0.05 * (1 - abs(sx)))]), lw=2.0,
                          taper=(0.9, 0.9), color=L.lit(C["scarf2"]))
        pen.shape(B(gk.ellipse(k0[0], k0[1] + 0.02, 0.15, 0.14, n=18)), C["scarf"], shade_w=0.05)
    if sh > 0.4 and (f // 3) % 2 == 0:                                         # vạch run hai bên
        for side in (-1, 1):
            for k in range(2):
                x0 = side * (1.12 + 0.14 * k)
                y0 = 1.9 - 0.9 * k + 0.1 * rng.random()
                pen.line_open(B([(x0, y0 + 0.16), (x0 + side * 0.05, y0), (x0, y0 - 0.16)]), lw=1.2, color="#c9d5f7")


# ------------------------------------------------------------------ máy quay
def camera_plan(sao):
    """(tâm x, tâm y, chiều cao khung) cho mọi khung; cảnh 2 đi theo Sao nên cần vị trí của cô."""
    def frame(w, gv):
        hgt = w * 16.0 / 9.0
        return (0.5 - gv) * hgt, hgt

    cams = {}
    xs2 = [sao[f][0]["x"] for f in range(109, 217)]
    k = 13
    pad = [xs2[0] - WALK_V * i for i in range(k, 0, -1)] + xs2 + [xs2[-1]] * k
    sm2 = np.convolve(pad, np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
    for f in range(1, END + 1):
        name, t, n = shot_at(f)
        u = t / (n - 1.0)
        if name == "s1":                                  # toàn cảnh, máy trôi chậm theo hướng đi
            cy, h = frame(11.0, 0.30)
            cx = -8.4 + 1.9 * u
        elif name == "s2":                                # trung cảnh đi theo, tiến nhẹ vào lúc sững người
            w = 7.0 - 0.7 * ramp(t, 62, 86)
            cy, h = frame(w, 0.27)
            cx = sm2[t] + 0.9 - 0.5 * ramp(t, 62, 86)
        elif name == "s3":                                # người tuyết dưới cột đèn
            cy, h = frame(6.0, 0.30)
            cx = SNOW_X + 0.25 - 0.15 * u
        elif name == "s4":                                # hai nhân vật
            cy, h = frame(8.5, 0.28)
            cx = 1.75
        elif name == "s5":                                # cận mặt Sao
            h = 3.0 * 16.0 / 9.0 - 0.3 * ramp(t, 14, 40)
            cx, cy = SAO_X + 0.15, 3.12
        elif name == "s6":
            w = 6.4 - 0.4 * ramp(t, 44, 70)
            cy, h = frame(w, 0.30)
            cx = 2.55 + 0.15 * ramp(t, 44, 70)
        elif name == "s7":
            cy, h = frame(7.6, 0.28)
            cx = 2.4
        elif name == "s8":
            cy, h = frame(10.0, 0.30)
            cx = 3.3 + 0.5 * ramp(t, 44, 110)
        else:                                             # cảnh cuối: tiến chậm vào người tuyết
            cy, h = frame(7.0 - 1.4 * _s(u), 0.30)
            cx = 3.7 - 0.3 * _s(u)
        cams[f] = (cx, cy, h)
    return cams


# ------------------------------------------------------------------ nền
def pine(d, mat, x, base, h, col, tiers=3):
    for i in range(tiers):
        y0 = base + h * (0.12 + 0.26 * i)
        hw = h * (0.34 - 0.07 * i)
        top = base + h * (0.55 + 0.22 * i) if i < tiers - 1 else base + h
        gk.stroke(d, [(x - hw, y0), (x + hw, y0), (x + hw * 0.25, top), (x - hw * 0.25, top)] if i < tiers - 1 else
                  [(x - hw, y0), (x + hw, y0), (x, top)], material=mat, cyclic=True, fill_color=col)
    gk.stroke(d, gk.rect(x - h * 0.03, base, x + h * 0.03, base + h * 0.14), material=mat, cyclic=True, fill_color=col)


def build_background():
    """Các lớp nền đứng yên. Trả về {tên: (object, hệ số thị sai)}; 1.0 là mặt phẳng nhân vật, 0 là dính vào máy quay."""
    rng = np.random.default_rng(11)
    mat = gk.material("fill", stroke=None, fill="#ffffff")
    ink = gk.material("ink", stroke=char.INK, fill=None)
    L = {}

    sky = gk.gp_object("sky", depth=30)
    d = gk.frame(gk.layer(sky, "sky"), 0)
    gk.gradient_rect(d, -9, -3, 9, 17, ["#4a61a8", "#2b3d7c", "#161f4d", "#0b1030"], name="skygrad")
    L["sky"] = (sky, 0.0)

    stars = gk.gp_object("stars", depth=29.5)
    d = gk.frame(gk.layer(stars, "stars"), 0)
    for _ in range(90):
        x, y = rng.uniform(-8, 8), rng.uniform(3.5, 16)
        r = rng.choice([0.022, 0.032, 0.05], p=[0.5, 0.35, 0.15])
        gk.stroke(d, gk.ellipse(x, y, float(r), n=8), material=mat, cyclic=True, fill_color="#eef2ff",
                  fill_opacity=float(rng.uniform(0.4, 1.0)))
    L["stars"] = (stars, 0.03)

    moon = gk.gp_object("moon", depth=29)
    d = gk.frame(gk.layer(moon, "moon"), 0)
    mx, my = -2.7, 11.4
    gk.stroke(d, gk.ellipse(mx, my, 0.85, n=64), material=mat, cyclic=True, fill_color="#fbf3cf")
    for cx, cy, r in ((-0.23, 0.23, 0.19), (0.30, -0.30, 0.13), (0.18, 0.41, 0.08)):
        gk.stroke(d, gk.ellipse(mx + cx, my + cy, r, n=20), material=mat, cyclic=True, fill_color="#ece0b4")
    gk.glow(moon, color="#cfd8ff", size=1.1, opacity=0.55, samples=8)
    L["moon"] = (moon, 0.03)

    far = gk.gp_object("far", depth=22)
    d = gk.frame(gk.layer(far, "far"), 0)
    xs = np.arange(-16, 16.1, 2.0)
    ridge = [(x, 3.3 + 0.55 * math.sin(x * 0.55) + 0.3 * math.sin(x * 1.3 + 1)) for x in xs]
    gk.stroke(d, gk.smooth(ridge, step=0.15).tolist() + [(16, -6), (-16, -6)], material=mat, cyclic=True, fill_color="#7a91cf")
    for x in np.arange(-15, 15, 0.62):
        x += float(rng.uniform(-0.2, 0.2))
        base = float(np.interp(x, [p[0] for p in ridge], [p[1] for p in ridge])) - 0.08
        pine(d, mat, x, base, float(rng.uniform(0.6, 1.15)), "#4c61a4", tiers=2)
    L["far"] = (far, 0.15)

    town = gk.gp_object("town", depth=20)
    d = gk.frame(gk.layer(town, "town"), 0)
    win = gk.gp_object("windows", depth=19.9)
    dw = gk.frame(gk.layer(win, "w"), 0)

    def box(pts, col):
        gk.stroke(d, pts, material=mat, cyclic=True, fill_color=col)
        gk.stroke(d, gk.resample(pts, 0.05, closed=True), radius=0.016, material=ink, cyclic=True, color="#27305c")

    hill = [(x, 2.45 + 0.35 * math.sin(x * 0.42 + 2) + 0.18 * math.sin(x * 1.1)) for x in xs]
    gk.stroke(d, gk.smooth(hill, step=0.15).tolist() + [(16, -6), (-16, -6)], material=mat, cyclic=True, fill_color="#8ea2da")
    for hx, s in ((-7.2, 1.0), (-3.4, 1.25), (3.5, 0.9), (7.2, 1.15), (10.8, 1.0)):     # tránh nằm sau đầu nhân vật ở cảnh 4-9
        hy = float(np.interp(hx, [p[0] for p in hill], [p[1] for p in hill])) - 0.10
        box([(hx - 0.8 * s, hy), (hx + 0.8 * s, hy), (hx + 0.8 * s, hy + 0.8 * s), (hx - 0.8 * s, hy + 0.8 * s)], "#4a3f6a")
        box([(hx - 1.02 * s, hy + 0.75 * s), (hx + 1.02 * s, hy + 0.75 * s), (hx + 0.12 * s, hy + 1.55 * s), (hx - 0.12 * s, hy + 1.55 * s)],
            "#e3e9fb")
        box([(hx + 0.40 * s, hy + 1.2 * s), (hx + 0.62 * s, hy + 1.02 * s), (hx + 0.62 * s, hy + 1.62 * s), (hx + 0.40 * s, hy + 1.62 * s)],
            "#4a3f6a")
        box([(hx - 0.15 * s, hy), (hx + 0.15 * s, hy), (hx + 0.15 * s, hy + 0.46 * s), (hx - 0.15 * s, hy + 0.46 * s)], "#3a2f55")
        for wx in (-0.50, 0.48):
            gk.stroke(dw, gk.rect(hx + (wx - 0.14) * s, hy + 0.30 * s, hx + (wx + 0.14) * s, hy + 0.60 * s), material=mat,
                      cyclic=True, fill_color="#ffd27a")
        for px_, ph in ((-1.7, 1.5), (1.6, 1.9), (2.3, 1.3)):
            pine(d, mat, hx + px_ * s, hy - 0.05, ph * s, "#40569c")
    gk.glow(win, color="#ffb648", size=0.3, opacity=0.9, samples=8)
    L["town"], L["windows"] = (town, 0.3), (win, 0.3)

    mid = gk.gp_object("mid", depth=15)
    d = gk.frame(gk.layer(mid, "mid"), 0)
    near = [(x, 1.55 + 0.30 * math.sin(x * 0.5 + 0.6) + 0.14 * math.sin(x * 1.4)) for x in np.arange(-22, 22.1, 2.0)]
    gk.stroke(d, gk.smooth(near, step=0.15).tolist() + [(22, -8), (-22, -8)], material=mat, cyclic=True, fill_color="#a3b5e6")
    for x, h in ((-13.5, 2.6), (-9.6, 3.4), (-8.3, 2.2), (-2.6, 3.0), (5.9, 3.6), (7.2, 2.4), (12.0, 3.1)):
        base = float(np.interp(x, [p[0] for p in near], [p[1] for p in near])) - 0.15
        pine(d, mat, x, base, h, "#36498a", tiers=4)
        gk.stroke(d, gk.ellipse(x, base + 0.02, h * 0.30, 0.07, n=20), material=mat, cyclic=True, fill_color="#8f9fd6")
    L["mid"] = (mid, 0.6)

    ground = gk.gp_object("ground", depth=10)
    d = gk.frame(gk.layer(ground, "snow"), 0)
    gk.gradient_rect(d, -24, -9.5, 24, 1.2, ["#8f9fd6", "#b9c6ee", "#dbe4fb"], name="snowgrad")
    top = [(x, 0.95 + 0.14 * math.sin(x * 0.7 + 1.0) + 0.06 * math.sin(x * 1.9)) for x in np.arange(-24, 24.1, 1.5)]
    edge = gk.smooth(top, step=0.1)
    gk.stroke(d, edge.tolist() + [(24, 0.5), (-24, 0.5)], material=mat, cyclic=True, fill_color="#dbe4fb")
    gk.stroke(d, edge, radius=0.03, material=ink, color="#aebde9")
    for _ in range(26):                                                        # gợn tuyết
        x0, y0, w = rng.uniform(-22, 20), rng.uniform(-4.5, -0.5), rng.uniform(1.0, 2.2)
        c = gk.smooth([(x0, y0), (x0 + w * 0.5, y0 + 0.10), (x0 + w, y0)], step=0.05)
        gk.stroke(d, c, radius=0.035, pressure=gk.taper(len(c), 0.1, 0.1), material=ink, color="#a9b8e6")
    L["ground"] = (ground, 1.0)

    pool = gk.gp_object("pool", depth=9)                                       # ánh đèn hắt xuống tuyết
    d = gk.frame(gk.layer(pool, "pool"), 0)
    gk.radial_spot(d, LAMP_X - 1.2, 0.2, 6.5, [("#ffd28a", 0.60), ("#ffc070", 0.28), ("#ffb060", 0.0)], name="pool")
    pool.scale = (1.0, 1.0, 0.30)
    pool.location.z = 0.2 * (1 - 0.30)
    L["pool"] = (pool, 1.0)

    lamp = gk.gp_object("lamp", depth=6)
    d = gk.frame(gk.layer(lamp, "lamp"), 0)
    lg = gk.gp_object("lampglow", depth=5.9)
    dg = gk.frame(gk.layer(lg, "g"), 0)
    x, y = LAMP_X, LAMP_Y

    def part(pts, col, d_=None):
        gk.stroke(d_ or d, pts, material=mat, cyclic=True, fill_color=col)
        gk.stroke(d_ or d, gk.resample(pts, 0.05, closed=True), radius=0.02, material=ink, cyclic=True, color="#1b2148")

    gk.stroke(d, gk.ellipse(x, y, 0.55, 0.11, n=24), material=mat, cyclic=True, fill_color="#8f9fd6")
    part([(x - 0.20, y), (x + 0.20, y), (x + 0.12, y + 0.5), (x - 0.12, y + 0.5)], "#2f3763")
    part(gk.rect(x - 0.08, y + 0.5, x + 0.08, y + 5.5), "#2f3763")
    part([(x - 0.34, y + 5.5), (x + 0.34, y + 5.5), (x + 0.24, y + 5.68), (x - 0.24, y + 5.68)], "#2f3763")
    part([(x - 0.26, y + 5.68), (x + 0.26, y + 5.68), (x + 0.36, y + 6.42), (x - 0.36, y + 6.42)], "#ffe2a0", dg)
    part([(x - 0.46, y + 6.42), (x + 0.46, y + 6.42), (x + 0.10, y + 6.80), (x - 0.10, y + 6.80)], "#2f3763")
    gk.stroke(d, gk.smooth([(x - 0.48, y + 6.44), (x - 0.20, y + 6.74), (x, y + 6.86), (x + 0.20, y + 6.74), (x + 0.48, y + 6.44),
                            (x, y + 6.56)], closed=True, step=0.03), material=mat, cyclic=True, fill_color="#eef3ff")
    gk.glow(lg, color="#ffb648", size=0.9, opacity=0.9, samples=10)
    L["lamp"], L["lampglow"] = (lamp, 1.0), (lg, 1.0)

    fg = gk.gp_object("foreground", depth=-8)                                  # ụ tuyết tiền cảnh
    d = gk.frame(gk.layer(fg, "fg"), 0)
    back = [(x, -3.3 + 0.22 * math.sin(x * 0.8) + 0.10 * math.sin(x * 2.1 + 1)) for x in np.arange(-30, 30.1, 1.2)]
    drift = [(x, -3.75 + 0.20 * math.sin(x * 0.6 + 2) + 0.10 * math.sin(x * 1.7)) for x in np.arange(-30, 30.1, 1.2)]
    for line, col, hi in ((back, "#a3b0e3", "#dfe6fb"), (drift, "#8696d2", "#c9d5f7")):
        c = gk.smooth(line, step=0.1)
        gk.stroke(d, c.tolist() + [(30, -12), (-30, -12)], material=mat, cyclic=True, fill_color=col)
        gk.stroke(d, c, radius=0.03, material=gk.material("inkw", stroke="#ffffff", fill=None), color=hi)
    L["foreground"] = (fg, 1.35)
    return L


def draw_snow(d, mat, f, cam, k, n, size, speed, seed, opacity=1.0):
    """Tuyết rơi quanh máy quay: lớp xa trôi chậm hơn khi máy đi (hệ số k)."""
    r = np.random.default_rng(seed)
    cx, cy, h = cam
    span, tall = 15.0, 22.0
    x0, y0 = r.uniform(0, span, n), r.uniform(0, tall, n)
    ph, sw, sz = r.uniform(0, 6.28, n), r.uniform(0.1, 0.35, n), size * r.uniform(0.6, 1.3, n)
    t = f / FPS
    y = 15.5 - ((y0 + speed * t) % tall)
    x = cx + ((x0 + sw * np.sin(ph + t * 1.3) + 0.35 * t - cx * k) % span) - span / 2
    for i in range(n):
        if abs(y[i] - cy) < h / 2 + 0.2:
            gk.stroke(d, gk.ellipse(x[i], y[i], sz[i], n=8), material=mat, cyclic=True, fill_color="#f4f7ff",
                      fill_opacity=opacity)


# ------------------------------------------------------------------ dựng và render
# (chữ, khung đầu, khung cuối, vị trí dọc, cỡ chữ, vị trí ngang); chữ kết lệch trái để không cắt ngang cột đèn
TEXTS = [("Chiếc khăn ấm", 10, 84, 0.31, 96, 0.5), ("Giáng Sinh an lành", 781, 864, 0.17, 72, 0.38)]


def build(frames, res=(1080, 1920), samples=8, tight=False):
    import bpy
    frames = list(frames)
    gk.setup_scene(res[0], res[1], fps=FPS, frames=(min(frames), max(frames)), frame_width=9.0, bg="#0b1030", samples=samples)
    sao, prints = sao_tracks()
    cams = camera_plan(sao)
    if tight:                                               # bản soát diễn xuất: máy bám sát nhân vật ở mọi khung
        cams = {f: ((sao[f][0]["x"] + 0.45, 2.3 + ground_y(f), 5.6) if f in sao else (SNOW_X - 0.3, 2.0, 5.6)) for f in cams}
    cam = bpy.context.scene.camera
    layers = build_background()
    for f in frames:
        cx, cy, h = cams[f]
        cam.data.ortho_scale = h
        cam.location = (cx, -50.0, cy)
        cam.data.keyframe_insert("ortho_scale", frame=f)
        cam.keyframe_insert("location", frame=f)
        for ob, k in layers.values():                       # thị sai: lớp xa đi theo máy quay nhiều hơn
            ob.location.x = cx * (1.0 - k)
            ob.keyframe_insert("location", frame=f)
    mat = gk.material("fill", stroke=None, fill="#ffffff")
    mk = lambda name, depth: gk.layer(gk.gp_object(name, depth=depth), name)
    snow_far, pr, shl = mk("snow_far", 14), mk("prints", 9.6), mk("shadows", 8)
    sml = mk("snowman", 3)
    fx_ob = gk.gp_object("fx", depth=2.5)
    fxl = gk.layer(fx_ob, "fx")
    gk.glow(fx_ob, color="#ffe9a8", size=0.35, opacity=0.85, samples=8)
    sal, snow_mid = mk("sao", 0), mk("snow_mid", -2)
    near_ob = gk.gp_object("snow_near", depth=-5)
    snow_near = gk.layer(near_ob, "snow_near")
    gk.blur(near_ob, 0.06)
    chars = {o: cast.load("sao", o) for o in ("winter", "winter_noscarf")}
    snow_light = SceneLight(SNOW_X, SNOW_Y + 1.4)

    for f in frames:
        name, t, n = shot_at(f)
        cx, cy, h = cams[f]
        hw = h * res[0] / res[1] / 2.0
        draw_snow(gk.frame(snow_far, f), mat, f, cams[f], 0.5, 90, 0.035, 1.3, 5, 0.8)
        draw_snow(gk.frame(snow_mid, f), mat, f, cams[f], 1.0, 60, 0.055, 1.9, 6)
        draw_snow(gk.frame(snow_near, f), mat, f, cams[f], 1.5, 16, 0.11, 2.8, 7, 0.9)
        d = gk.frame(pr, f)
        for pf, px_, py_ in prints:                              # dấu chân để lại trên tuyết
            if pf < f and abs(px_ - cx) < hw + 0.5:
                gk.stroke(d, gk.ellipse(px_ + 0.10, py_ - 0.04, 0.30, 0.075, n=16), material=mat, cyclic=True, fill_color="#9aaade",
                          fill_opacity=0.8)
        ds = gk.frame(shl, f)
        # người tuyết
        st = snowman_state(f)
        dm = gk.frame(sml, f)
        gk.stroke(ds, gk.ellipse(SNOW_X - 0.05, SNOW_Y - 0.02, 0.98, 0.13, n=28), material=mat, cyclic=True,
                  fill_color="#6f7ec4", fill_opacity=0.5)       # bóng tiếp đất
        pen = char.Pen(dm, snow_light, lambda q: np.asarray(q, float) + np.array([SNOW_X, SNOW_Y]), seed=f, boil_amp=0.0015,
                       line=0.02)
        pen.sil = []
        draw_snowman(pen, st, f)
        fill_geom(ds, shadow_on_snow(pen.sil, SNOW_Y, "lamp"), mat, "#6f7ec4", 0.55)
        dfx = gk.frame(fxl, f)
        if name == "s3":                                    # gió lạnh: vệt tuyết bay ngang
            for i in range(7):
                u = ((t - 10 - i * 3) / 26.0)
                if 0 < u < 1:
                    y0 = 0.9 + 0.62 * i + 0.3 * math.sin(i * 2.1)
                    x0 = cx - hw - 1 + (2 * hw + 2) * u
                    c = gk.smooth([(x0 - 1.1, y0), (x0 - 0.5, y0 + 0.10 * math.sin(u * 9 + i)), (x0, y0 + 0.03)], step=0.05)
                    gk.stroke(dm, c, radius=0.03, pressure=gk.taper(len(c), 0.05, 0.6), material=gk.material("inkw", stroke="#ffffff",
                              fill=None), color="#e6ecff", opacity=0.75 * bump(u))
        if name == "s6":                                    # lấp lánh ba nhịp khi người tuyết cười
            for i, (ox, oy, t0, r) in enumerate(((-0.95, 2.75, 56, 0.34), (0.95, 2.95, 61, 0.26), (0.25, 3.35, 66, 0.30),
                                                 (-1.15, 1.75, 70, 0.20))):
                u = (t - t0) / 16.0
                if 0 < u < 1:
                    rr = r * (bump(u * 0.8) if u < 0.6 else bump(0.48) * (1 - _s((u - 0.6) / 0.4)))
                    gk.stroke(dfx, sparkle_points((SNOW_X + ox, SNOW_Y + oy), rr, rot_deg=20.0 * u), material=mat, cyclic=True,
                              fill_color="#fff3c4")
        if name == "s9":                                    # một ngôi sao lấp lánh trên trời
            tw = 0.5 + 0.5 * math.sin(2 * math.pi * t / 30.0)
            gk.stroke(dfx, sparkle_points((cx - 1.2, cy + h * 0.26), 0.16 + 0.10 * tw, rot_deg=0.0), material=mat, cyclic=True,
                      fill_color="#fff8dc")
        # Sao
        if f in sao:
            p, outfit = sao[f]
            if abs(p["x"] - cx) < hw + 1.5:
                ch = chars[outfit]
                gy = ground_y(f)
                Lg = SceneLight(p["x"], 2.3 + gy)           # càng gần cột đèn càng ấm, bóng nằm phía xa đèn
                w = Lg.w
                pen = ch.pen(gk.frame(sal, f), Lg, lambda q: np.asarray(q, float) + np.array([0.0, gy]), seed=f)
                pen.sil = []
                ch.draw(pen, p)
                if "ribbon" in p:
                    draw_ribbon(pen, p["ribbon"], ch.palette)
                k = 1.0 / (1.0 + 0.5 * p["y"])
                gk.stroke(ds, gk.ellipse(p["x"] + 0.05, gy - 0.03, 0.55 * k, 0.085 * k, n=24), material=mat, cyclic=True,
                          fill_color="#6f7ec4", fill_opacity=0.40 * k)                # bóng tiếp đất, nhạt dần khi nhảy
                # trong quầng đèn chỉ còn bóng của đèn, ngoài quầng chỉ có bóng trăng: không có hai bóng ngược hướng
                if w < 0.98:
                    fill_geom(ds, shadow_on_snow(pen.sil, gy, "moon"), mat, "#7f8fcb", 0.55 * (1 - w) ** 1.5 * k)
                if w > 0.02:
                    fill_geom(ds, shadow_on_snow(pen.sil, gy, "lamp"), mat, "#6f7ec4", 0.60 * w * k)
            else:
                gk.frame(sal, f)
        else:
            gk.frame(sal, f)
    return cams


def frames_dir(draft):
    return os.path.join("out", "short_draft_frames" if draft else "short_frames")


def render_range(a, b, draft):
    res = (540, 960) if draft else (1080, 1920)
    build(range(a, b + 1), res, 2 if draft else 8)
    os.makedirs(frames_dir(draft), exist_ok=True)
    for f in range(a, b + 1):
        gk.render_still(os.path.join(frames_dir(draft), f"f{f:04d}.png"), f)


def overlay(im, f):
    """Chữ tựa và chữ kết, đặt bằng PIL lên khung đã render."""
    from PIL import Image, ImageDraw, ImageFont
    for text, a, b, v, size, hx in TEXTS:
        if a <= f <= b:
            alpha = ramp(f, a, a + 12) * (1 - ramp(f, b - 12, b) if b < END else 1.0)
            w, h = im.size
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(size * w / 1080))
            lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
            dr = ImageDraw.Draw(lay)
            o = max(2, int(4 * w / 1080))
            dr.text((w * hx + o, h * v + o), text, fill=(11, 16, 48, int(150 * alpha)), font=font, anchor="mm")
            dr.text((w * hx, h * v), text, fill=(255, 244, 214, int(255 * alpha)), font=font, anchor="mm")
            im = Image.alpha_composite(im.convert("RGBA"), lay)
    return im.convert("RGB")


def encode(draft, a=1, b=END):
    from PIL import Image
    src = frames_dir(draft)
    dst = src + "_final"
    os.makedirs(dst, exist_ok=True)
    for f in range(a, b + 1):
        overlay(Image.open(os.path.join(src, f"f{f:04d}.png")), f).save(os.path.join(dst, f"f{f:04d}.png"))
    return gk.encode_frames(dst, os.path.join("out", "short_draft.mp4" if draft else "short.mp4"), FPS, a, b)


BOARD = [(60, "1 · Toàn cảnh (4,5 s)", "Đêm Giáng Sinh. Sao đi về\ntrong tuyết, vui vẻ."),
         (183, "2 · Trung cảnh (4,5 s)", "Sao đi chậm lại rồi đứng sững:\nphía trước có ai đó."),
         (246, "3 · Người tuyết (2,5 s)", "Một người tuyết nhỏ dưới cột đèn,\nmặt buồn, run trong gió."),
         (356, "4 · Hai nhân vật (3,5 s)", "Sao bước lại gần, lo lắng.\nTay đưa lên chiếc khăn của mình."),
         (410, "5 · Cận mặt (2,5 s)", "Nghĩ một nhịp, mỉm cười,\nrồi tháo khăn."),
         (436, "6a · Thắt khăn (5 s)", "Sao quàng khăn cho người tuyết."),
         (500, "6b · Người tuyết cười", "Hết run. Miệng than cong lên,\nmá hồng, lấp lánh."),
         (554, "7 · Reo mừng (3 s)", "Sao nhảy lên reo."),
         (632, "8a · Vẫy chào (5,5 s)", "Sao vẫy tay chào người tuyết..."),
         (676, "8b · Chạy về nhà", "...rồi chạy về nhà.\nNgười tuyết vẫy theo."),
         (840, "9 · Kết (5 s)", "Người tuyết ấm áp dưới đèn.\nChữ: Giáng Sinh an lành.")]


def board():
    """Bảng phân cảnh: mỗi cảnh một khung chính render từ đúng mã phim, kèm lời tả."""
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs("out/short_board", exist_ok=True)
    for f, _, _ in BOARD:
        path = f"out/short_board/f{f:04d}.png"
        if not os.path.exists(path) or "--force" in sys.argv:
            subprocess.run([sys.executable, __file__, "still", str(f), "--to", path], check=True, stdout=subprocess.DEVNULL)
    tw, th, cap, cols = 432, 768, 150, 4
    rows = math.ceil(len(BOARD) / cols)
    W, H = cols * (tw + 24) + 24, rows * (th + cap + 24) + 110
    im = Image.new("RGB", (W, H), "#f3ead8")
    dr = ImageDraw.Draw(im)
    big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
    reg = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 23)
    dr.text((W / 2, 52), "CHIẾC KHĂN ẤM · bảng phân cảnh · 36 giây · 9:16", fill="#3a2030", font=big, anchor="mm")
    for i, (f, title, text) in enumerate(BOARD):
        x, y = 24 + (i % cols) * (tw + 24), 110 + (i // cols) * (th + cap + 24)
        fr = overlay(Image.open(f"out/short_board/f{f:04d}.png"), f).resize((tw, th), Image.LANCZOS)
        im.paste(fr, (x, y))
        dr.rectangle([x, y, x + tw - 1, y + th - 1], outline="#3a2030", width=2)
        dr.text((x + 4, y + th + 10), title, fill="#3a2030", font=bold)
        dr.multiline_text((x + 4, y + th + 46), text, fill="#4a3a40", font=reg, spacing=6)
    im.save("out/short_board.jpg", quality=90)
    return "out/short_board.jpg"


if __name__ == "__main__":
    draft = "--draft" in sys.argv
    cmd = sys.argv[1] if len(sys.argv) > 1 else "board"
    if cmd == "still":
        f = int(sys.argv[2])
        build([f], (540, 960) if draft else (1080, 1920), 2 if draft else 8)
        path = sys.argv[sys.argv.index("--to") + 1] if "--to" in sys.argv else f"out/short_still_{f:04d}.png"
        gk.render_still(path, f)
        print(path)
    elif cmd == "board":
        print(board())
    elif cmd == "review":                                   # khung soát: python short.py review a b bước
        a, b, step = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
        fs = list(range(a, b + 1, step))
        build(fs, (450, 600), 2, tight=True)
        os.makedirs("out/short_review", exist_ok=True)
        for f in fs:
            gk.render_still(f"out/short_review/f{f:04d}.png", f)
    elif cmd == "chunk":
        render_range(int(sys.argv[2]), int(sys.argv[3]), draft)
    elif cmd == "render":
        a, b = (int(sys.argv[sys.argv.index("--range") + 1]), int(sys.argv[sys.argv.index("--range") + 2])) \
            if "--range" in sys.argv else (1, END)
        for c0 in range(a, b + 1, 96):                      # mỗi đoạn một tiến trình: Blender hay sập sau ~140 khung
            c1 = min(c0 + 95, b)
            have = all(os.path.exists(os.path.join(frames_dir(draft), f"f{f:04d}.png")) for f in range(c0, c1 + 1))
            if have and "--force" not in sys.argv:
                continue
            subprocess.run([sys.executable, __file__, "chunk", str(c0), str(c1)] + (["--draft"] if draft else []),
                           stdout=subprocess.DEVNULL)
        missing = [f for f in range(a, b + 1) if not os.path.exists(os.path.join(frames_dir(draft), f"f{f:04d}.png"))]
        print("thiếu khung:", missing[:20]) if missing else print(encode(draft, a, b))
    elif cmd == "encode":
        print(encode(draft))
