"""Nhân vật trẻ em dựng theo số đo cấu trúc (không sao chép nhân vật nào): đầu tròn to, vai dốc liền thân, tay áo là một ống
đều bề rộng có khuỷu rõ, bàn tay nhỏ, chân thẳng tách nhau, tất ngắn, giày nhìn thẳng. Tô phẳng, một cỡ nét nâu ấm, không bóng.
Quy tắc: notes/doc-constructional-drawing-style-spec.json. Cao 4.0 đơn vị, gốc (0, 0) là mặt đất giữa hai chân.

    draw(drawing, spec, pose, at=(x, y), scale=1.0)
    pose: arm_l / arm_r = (góc bắp tay, góc cẳng tay, "fist" | "open"), độ, 0 = chĩa ra ngoài, 90 = lên, -90 = xuống.
"""
import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from cineweave.animation.core import gpkit as gk

INK = "#4a2a22"
POSE = dict(arm_l=(-76.0, -84.0, "fist"), arm_r=(-76.0, -84.0, "fist"), mouth="open")
_M = {}


def _mat(fill=None):
    key = fill or "line"
    if key not in _M or _M[key].name not in __import__("bpy").data.materials:
        _M[key] = gk.material("kid_" + key.strip("#"), stroke="#000000", fill=fill)
    return _M[key]


def _ring(geom, step=0.012):
    return gk.resample(np.array(geom.exterior.coords)[:-1], step, closed=True)


def _dir(deg):
    return np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])


class _Pen:
    def __init__(self, d, at, s, line):
        self.d, self.at, self.s, self.r = d, np.asarray(at, float), s, line

    def xf(self, p):
        return np.asarray(p, float) * self.s + self.at

    def fill(self, pts, colour, outline=True):
        if not isinstance(pts, np.ndarray):
            pts = _ring(pts)
        gk.stroke(self.d, self.xf(pts), radius=self.r * self.s if outline else 0.0008, material=_mat(colour), cyclic=True, fill=True,
                  line=True, color=INK if outline else colour, fill_color=colour)

    def line(self, pts, w=1.0, colour=INK, smooth=True):
        p = gk.smooth(np.asarray(pts, float), step=0.02) if smooth else np.asarray(pts, float)
        gk.stroke(self.d, self.xf(p), radius=self.r * w * self.s, material=_mat(), color=colour)


def joints(spec, pose=None):
    """Toạ độ vai, khuỷu, cổ tay, tâm bàn tay của hai tay (side -1 = bên trái hình)."""
    p, S, out = dict(POSE, **(pose or {})), spec, {}
    for side, key in ((-1, "arm_l"), (1, "arm_r")):
        up, fo, hand = p[key]
        mir = np.array([side, 1.0])
        sh = np.array([S["shoulder"][0], S["shoulder"][1]]) * mir
        el = sh + _dir(up) * S["upper_arm"] * mir
        wr = el + _dir(fo) * S["forearm"] * mir
        out[key] = dict(side=side, shoulder=sh, elbow=el, wrist=wr, hand=wr + _dir(fo) * S["hand_off"] * mir, dir=_dir(fo) * mir, kind=hand)
    return out


def draw(drawing, spec, pose=None, at=(0.0, 0.0), scale=1.0):
    S, p = spec, dict(POSE, **(pose or {}))
    C, pen = S["colours"], _Pen(drawing, at, scale, S.get("line", 0.017))
    hc, (hrx, hry) = np.array(S["head_c"]), S["head_r"]
    J = joints(S, p)

    # 1. tóc sau (bob ngang cằm, không trùm vai)
    bob = gk.smooth(np.array([(-0.72, 0.76), (-0.96, 0.32), (-1.0, -0.10), (-0.97, -0.40), (-0.85, -0.58), (-0.66, -0.56), (-0.52, -0.40), (0.52, -0.40),
                              (0.66, -0.56), (0.85, -0.58), (0.97, -0.40), (1.0, -0.10), (0.96, 0.32), (0.72, 0.76), (0.0, 0.96)]) * [hrx / 0.92, hry / 0.84] + hc, closed=True, step=0.02)
    pen.fill(bob, C["hair"])
    # 2. chân, tất, giày
    lx, lr = S["leg_x"], S["leg_r"]
    for side in (-1, 1):
        x = side * lx
        leg = [(lr * 1.0, 1.0), (lr * 1.0, 0.78), (lr * 0.95, 0.55), (lr * 0.88, 0.30), (lr * 0.85, 0.16)]
        pen.fill(gk.smooth(np.array([(x + a_, b_) for a_, b_ in leg] + [(x - a_, b_) for a_, b_ in reversed(leg)]), closed=True, step=0.02), C["skin"])
        sock = [(0.0, 0.565), (lr * 0.55, 0.558), (lr * 0.95, 0.535), (lr * 0.90, 0.30), (lr * 0.87, 0.16)]
        pen.fill(gk.smooth(np.array([(x + a_, b_) for a_, b_ in sock] + [(x - a_, b_) for a_, b_ in reversed(sock[1:])]), closed=True, step=0.02), C["sock"])
        shoe = np.array([(-0.17, 0.27), (-0.20, 0.12), (-0.16, 0.02), (0.0, 0.0), (0.19, 0.02), (0.26, 0.11), (0.23, 0.25), (0.12, 0.30),
                         (-0.09, 0.31)]) * [side, 1.0] @ _R(side) + [x + side * 0.02, 0.0]
        pen.fill(gk.smooth(shoe, closed=True, step=0.02), C["shoe"])
        cut = np.array([(-0.11, 0.305), (-0.08, 0.255), (0.02, 0.24), (0.11, 0.255), (0.13, 0.30)]) * [side, 1.0] @ _R(side) + [x + side * 0.02, 0.0]
        pen.fill(gk.smooth(np.vstack([cut, [(x + side * 0.02, 0.33)]]), closed=True, step=0.02), C["sock"])       # miệng giày thấy tất
        pen.line(np.array([(-0.16, 0.19), (0.0, 0.215), (0.20, 0.19)]) * [side, 1.0] @ _R(side) + [x + side * 0.02, 0.0], 1.6)   # quai
        pen.line(np.array([(-0.17, 0.075), (0.0, 0.05), (0.22, 0.075)]) * [side, 1.0] @ _R(side) + [x + side * 0.02, 0.0], 0.8)    # đế
    # 3. váy
    sk = S["skirt"]
    hy = sk[3]
    half = [(sk[0] * 0.5, sk[2] + 0.01), (sk[0], sk[2]), (sk[0] + (sk[1] - sk[0]) * 0.45, sk[2] - (sk[2] - hy) * 0.38), (sk[1] * 0.96, hy + 0.14),
            (sk[1], hy + 0.04), (sk[1] * 0.86, hy - 0.03), (sk[1] * 0.60, hy - 0.012), (sk[1] * 0.34, hy - 0.05), (sk[1] * 0.10, hy - 0.03)]
    skirt = gk.smooth(np.array(half + [(-x_, y_) for x_, y_ in reversed(half)]), closed=True, step=0.02)
    pen.fill(skirt, C["skirt"])
    for fx in (-0.60, -0.20, 0.20, 0.60):
        pen.line([(fx * sk[0] * 0.9, sk[2] - 0.13), (fx * (sk[0] + sk[1]) * 0.48, (sk[2] + hy) / 2 - 0.03), (fx * sk[1] * 0.98, hy + 0.02)], 0.65)
    # 4. thân: vai dốc từ cổ, liền với tay áo
    sx, sy = S["shoulder"]
    ar = S["arm_r"]
    tw, th = S["torso"]                                              # nửa rộng ở gấu, cao độ gấu
    half = [(0.12, sy + 0.21), (sx * 0.55, sy + 0.17), (sx + ar * 0.30, sy + 0.07), (sx + ar * 0.78, sy - 0.16), (tw + 0.005, th + (sy - th) * 0.55),
            (tw + 0.015, th + (sy - th) * 0.28), (tw + 0.035, th + 0.10), (tw - 0.03, th - 0.015), (tw * 0.5, th - 0.03)]
    body = Polygon(gk.smooth(np.array(half + [(-x_, y_) for x_, y_ in reversed(half)]), closed=True, step=0.02)).buffer(0)
    arms = {}
    for key, j in J.items():
        s0, e0, w0 = j["shoulder"], j["elbow"], j["wrist"] + j["dir"] * 0.02
        k = 0.55 * min(np.linalg.norm(e0 - s0), np.linalg.norm(w0 - e0))                     # khuỷu là một cung mềm
        a0, b0 = e0 + (s0 - e0) / np.linalg.norm(s0 - e0) * k, e0 + (w0 - e0) / np.linalg.norm(w0 - e0) * k
        tt = np.linspace(0, 1, 15)[:, None]
        path = gk.resample(np.vstack([s0, (1 - tt) ** 2 * a0 + 2 * tt * (1 - tt) * e0 + tt ** 2 * b0, w0]), 0.02)
        rr = np.linspace(ar * 1.10, ar * 0.90, len(path))                                     # thon nhẹ về cổ tay
        arms[key] = unary_union([Point(*q).buffer(r_, 24) for q, r_ in zip(path, rr)]).buffer(0.03).buffer(-0.03).simplify(0.002)
    pen.fill(body, C["top"])
    pen.line([(-tw - 0.02, th + 0.125), (0.0, th + 0.10), (tw + 0.02, th + 0.125)], 0.75)                           # bo gấu áo
    for key, j in J.items():
        pen.fill(arms[key], C["top"])
        cap = Point(*(j["shoulder"] + np.array([-j["side"] * ar * 0.75, 0.0]))).buffer(ar * 1.12).intersection(body.buffer(-pen.r * 0.9))
        if not cap.is_empty and cap.geom_type == "Polygon":
            pen.fill(cap, C["top"], outline=False)                    # xoá nét ở vai: tay áo và thân là một khối
        n = np.array([-j["dir"][1], j["dir"][0]])
        c0 = j["wrist"] - j["dir"] * 0.09
        pen.line([c0 - n * ar * 0.86, c0 + j["dir"] * 0.018, c0 + n * ar * 0.86], 0.75)                                     # bo tay áo: một nét
    # 5. cổ áo
    for side in (-1, 1):
        pen.fill(gk.smooth(np.array([(side * 0.01, sy + 0.21), (side * 0.16, sy + 0.27), (side * 0.30, sy + 0.22), (side * 0.31, sy + 0.09),
                                     (side * 0.20, sy + 0.0), (side * 0.07, sy + 0.04)]), closed=True, step=0.015), C["collar"])   # cổ lá sen bo tròn
    # 6. bàn tay
    for key, j in J.items():
        h, r, dv, side = j["hand"], S["hand_r"], j["dir"], j["side"]
        nv = np.array([-dv[1], dv[0]])
        if j["kind"] == "open":
            parts = [Point(*h).buffer(r * 0.95)]
            for a_, ln in ((-30.0, 1.7), (0.0, 1.95), (29.0, 1.75)):
                fd = _rot(dv, a_ * -side)
                parts.append(LineString([h + fd * r * 0.5, h + fd * r * ln]).buffer(r * 0.31))
            td = _rot(dv, 72.0 * side)
            parts.append(LineString([h - dv * r * 0.3 + td * r * 0.5, h - dv * r * 0.2 + td * r * 1.45]).buffer(r * 0.31))
            pen.fill(unary_union(parts).buffer(0.006).buffer(-0.006), C["skin"])
        else:
            inward = -side if abs(dv[0]) < 0.5 else -np.sign(dv[0]) * (1 if nv[1] * -np.sign(dv[0]) > 0 else -1)
            fist = unary_union([Point(*h).buffer(r, 32), Point(*(h + nv * inward * r * 0.72 - dv * r * 0.2)).buffer(r * 0.45, 24)])
            pen.fill(fist.buffer(0.03).buffer(-0.03), C["skin"])
            for k in (-0.35, 0.15):
                q = h + dv * r * 0.45 + nv * k * r
                pen.line([q, q + dv * r * 0.42], 0.6, smooth=False)                                               # nếp ngón
    # 7. tai, đầu, mặt
    for side in (-1, 1):
        pen.fill(gk.ellipse(hc[0] + side * (hrx - 0.03), hc[1] - 0.20, 0.13, 0.15, n=24), C["skin"])
    pen.fill(gk.ellipse(hc[0], hc[1], hrx, hry, n=72), C["skin"])
    ex, ey = S["eye"]
    for side in (-1, 1):
        e = hc + np.array([side * ex, ey])
        pen.fill(gk.ellipse(e[0] + side * 0.20, e[1] - 0.30, 0.17, 0.10, n=24), C["blush"], outline=False)
        pen.fill(gk.ellipse(e[0], e[1], 0.135, 0.175, n=32), C["eye"], outline=False)
        pen.fill(gk.ellipse(e[0] - 0.045, e[1] + 0.07, 0.052, 0.06, n=16), "#ffffff", outline=False)
        pen.fill(gk.ellipse(e[0] + 0.05, e[1] - 0.075, 0.026, n=12), "#ffffff", outline=False)
        pen.line([e + (-0.15 * side, 0.30), e + (0.0, 0.335), e + (0.13 * side, 0.31)], 0.9)                       # lông mày
    m = hc + np.array([0.0, ey - 0.34])
    if p["mouth"] == "open":
        mouth = gk.smooth(np.array([(-0.21, 0.06), (0.0, 0.035), (0.21, 0.06), (0.16, -0.10), (0.0, -0.17), (-0.16, -0.10)]) + m, closed=True, step=0.02)
        pen.fill(mouth, C["mouth"])
        tongue = Point(m[0], m[1] - 0.16).buffer(0.13).intersection(Polygon(mouth).buffer(-0.02))
        if not tongue.is_empty:
            pen.fill(tongue, C["tongue"], outline=False)
    else:
        pen.line([m + (-0.17, 0.02), m + (0.0, -0.07), m + (0.17, 0.02)], 1.1)
    # 8. tóc mái và nơ
    fr = np.array([(-0.93, -0.30), (-0.97, 0.20), (-0.78, 0.66), (-0.40, 0.90), (0.0, 0.97), (0.40, 0.90), (0.78, 0.66), (0.97, 0.20), (0.93, -0.30),
                   (0.82, -0.06), (0.74, 0.20), (0.50, 0.36), (0.18, 0.43), (-0.16, 0.41), (-0.46, 0.32), (-0.68, 0.18), (-0.80, -0.04)])
    frp = fr * [hrx / 0.92 * 1.0, hry / 0.84 * 0.875] + hc
    pen.fill(gk.smooth(frp, closed=True, step=0.025), C["hair"], outline=False)
    pen.line(np.vstack([frp[8:], frp[:1]]), 1.0)                      # chỉ viền mép mái, không viền đỉnh đầu lần hai
    b = hc + np.array([-0.52, hry * 0.90])
    for sgn in (-1, 1):
        lobe = np.array([(0.0, 0.0), (0.26, 0.17), (0.33, 0.0), (0.26, -0.15)]) * [sgn, 1.0]
        pen.fill(gk.smooth(_rotp(lobe, 14.0) + b, closed=True, step=0.02), C["bow"])
    pen.fill(gk.ellipse(b[0], b[1], 0.075, n=20), C["bow"])


def _R(side, deg=9.0):
    a = math.radians(deg * side)
    return np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]).T


def _rot(v, deg):
    a = math.radians(deg)
    return np.array([v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)])


def _rotp(pts, deg):
    return np.array([_rot(q, deg) for q in np.asarray(pts, float)])
