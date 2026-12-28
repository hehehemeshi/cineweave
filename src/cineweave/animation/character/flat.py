"""Nhân vật PHẲNG cho hoạt hình mẫu giáo: vài hình đóng tô một màu, viền màu đậm cùng tông và đều nét,
tay chân là một nét, không bóng, không khớp, không giải phẫu. Quy tắc: notes/doc-preschool-flat-cartoon-design.json.

Một nhân vật là một bảng số (dict): hình đầu, hình thân, màu, một đặc điểm nhận diện (tai, tóc, đuôi...).
Dáng là vài con số: nhún, nghiêng, góc hai tay, bước chân, miệng, mắt. Vẽ lại mỗi khung hình.

    draw(drawing, spec, pose, at=(x, y), scale=1.0)
    shape_count(spec)        số hình đóng của nhân vật (mục tiêu 6-10, không tính nét tay chân)
"""
import colorsys
import math

import numpy as np

from cineweave.animation.core import gpkit as gk

POSE = dict(bounce=0.0, lean=0.0, arm_l=-70.0, arm_r=-110.0, step=0.0, mouth="smile", eyes="open", look=0.0)
_MATS = {}


def _mat(fill=None):
    key = fill or "line"
    if key not in _MATS or _MATS[key].name not in __import__("bpy").data.materials:
        _MATS[key] = gk.material("flat_" + key.strip("#"), stroke="#000000", fill=fill)
    return _MATS[key]


def darker(hex_, k=0.62, sat=1.25):
    """Màu viền: cùng tông với màu tô, đậm hơn. Không dùng nét đen."""
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    r, g, b = colorsys.hsv_to_rgb(h, min(1.0, s * sat + 0.05), v * k)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


def blob(kind, w, h, n=48):
    """Hình đóng cơ bản quanh gốc toạ độ, rộng w cao h."""
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    if kind == "round":
        return np.stack([c * w / 2, s * h / 2], 1)
    if kind == "squircle":                      # vuông bo tròn
        e = 0.55
        return np.stack([np.sign(c) * np.abs(c) ** e * w / 2, np.sign(s) * np.abs(s) ** e * h / 2], 1)
    if kind == "egg":                           # đáy rộng, đỉnh thon
        return np.stack([c * w / 2 * (1 - 0.22 * s), s * h / 2], 1)
    if kind == "bean":                          # đỉnh rộng, đáy thon
        return np.stack([c * w / 2 * (1 + 0.20 * s), s * h / 2], 1)
    if kind == "bell":                          # váy chuông: đáy phẳng rộng
        e = np.where(s < 0, 0.45, 1.0)
        return np.stack([c * w / 2 * (1 - 0.30 * np.clip(s, 0, 1)), np.sign(s) * np.abs(s) ** e * h / 2], 1)
    if kind == "dress":                         # váy chữ A: vai hẹp, gấu xoè, đáy gần phẳng
        base = np.array([(-0.30, 0.50), (0.0, 0.52), (0.30, 0.50), (0.42, 0.0), (0.52, -0.40), (0.46, -0.50), (0.0, -0.52),
                         (-0.46, -0.50), (-0.52, -0.40), (-0.42, 0.0)]) * [w, h]
        return gk.resample(gk.smooth(base, closed=True, step=0.03), 0.03, closed=True)
    raise ValueError(kind)


def rot(pts, deg, about=(0.0, 0.0)):
    a = math.radians(deg)
    m = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
    return (np.asarray(pts, float) - about) @ m.T + about


class Flat:
    def __init__(self, drawing, at=(0.0, 0.0), scale=1.0, line=0.045):
        self.d, self.at, self.s, self.line = drawing, np.asarray(at, float), scale, line
        self.shapes = 0

    def xf(self, pts):
        return np.asarray(pts, float) * self.s + self.at

    def fill(self, pts, colour, outline=True):
        gk.stroke(self.d, self.xf(pts), radius=self.line * self.s if outline else 0.001, material=_mat(colour), cyclic=True,
                  fill=True, line=True, color=darker(colour) if outline else colour, fill_color=colour)
        self.shapes += 1

    def stick(self, pts, colour, width):
        gk.stroke(self.d, self.xf(gk.smooth(pts, step=0.04)), radius=width * self.s, material=_mat(), color=colour)

    def dot(self, c, r, colour):
        gk.stroke(self.d, self.xf(blob("round", 2 * r, 2 * r, 20) + c), radius=0.001, material=_mat(colour), cyclic=True,
                  fill=True, line=True, color=colour, fill_color=colour)


def _pts(part):
    pts = np.array(part["pts"], float)
    return gk.smooth(pts, closed=True, step=0.04) if part.get("smooth") else pts


def draw(drawing, spec, pose=None, at=(0.0, 0.0), scale=1.0):
    """Vẽ một nhân vật phẳng. Gốc (0, 0) là mặt đất giữa hai chân. Trả về số hình đóng đã vẽ."""
    p = dict(POSE, **(pose or {}))
    S, f = spec, Flat(drawing, at, scale, spec.get("line", 0.045))
    hw, hh = S["head"][1], S["head"][2]
    bw, bh = S["body"][1], S["body"][2]
    leg = S["leg"]
    squash = 1.0 - 0.10 * max(0.0, -p["bounce"])             # nhún xuống thì thân bè ra một chút
    ground = np.array([0.0, max(0.0, p["bounce"]) * 0.5])
    body_c = ground + np.array([0.0, leg * squash + bh / 2 * squash])
    head_c = body_c + rot([0.0, bh / 2 * squash + hh * S.get("head_sit", 0.36)], p["lean"] * 0.6)
    skin, cloth, ink = S["skin"], S["cloth"], darker(S["skin"], 0.45)
    limb_c, lw = darker(S.get("limb", S["skin"]), 0.80, 1.1), S.get("limb_w", 0.07)

    # chân: một nét, bàn chân là một hình bầu
    for side in (-1, 1):
        hip = body_c + np.array([side * bw * 0.20, -bh / 2 * squash + 0.06])
        foot = ground + np.array([side * (bw * 0.20 + 0.02) + side * p["step"] * 0.25, 0.07 + (0.16 if side * p["step"] > 0.5 else 0)])
        f.stick([hip, (hip + foot) / 2 + np.array([side * 0.02, 0.0]), foot], limb_c, lw)
        f.fill(blob("round", 0.42, 0.22) + foot + np.array([side * 0.06, -0.02]), S.get("shoe", cloth))
    # đặc điểm phía sau (đuôi, tóc sau)
    for part in S.get("behind", []):
        f.fill(rot(_pts(part), p["lean"] * 0.6) + (head_c if part.get("on", "head") == "head" else body_c), part["colour"])
    # tay: một nét, bàn tay là một hình tròn. Tay buông vẽ sau thân; tay giơ lên vẽ sau cùng để không bị đầu che
    def arm(side, key):
        sh = body_c + rot([side * bw * 0.36, bh * 0.22 * squash], p["lean"])
        a = math.radians(p[key])
        hand = sh + np.array([math.cos(a), math.sin(a)]) * S["arm"]
        mid = (sh + hand) / 2 + np.array([-math.sin(a), math.cos(a)]) * 0.05 * side
        f.stick([sh, mid, hand], limb_c, lw)
        f.fill(blob("round", 0.30, 0.30, 24) + hand, skin)

    raised = [(sd, k) for sd, k in ((1, "arm_l"), (-1, "arm_r")) if math.sin(math.radians(p[k])) > 0.2]
    for sd, k in ((1, "arm_l"), (-1, "arm_r")):
        if (sd, k) not in raised:
            arm(sd, k)
    # thân rồi đầu
    f.fill(rot(blob(S["body"][0], bw / squash, bh * squash), p["lean"]) + body_c, cloth)
    for part in S.get("on_body", []):
        if "below" in part:                      # một dải của chính hình thân, từ đường cắt trở xuống (váy, gấu áo)
            bp = blob(S["body"][0], bw / squash, bh * squash, 96)
            cut = part["below"] * bh * squash
            low = bp[bp[:, 1] <= cut]
            low = low[np.argsort(np.arctan2(low[:, 1] - cut, low[:, 0]))]
            f.fill(rot(low, p["lean"]) + body_c, part["colour"])
        else:
            f.fill(rot(_pts(part), p["lean"]) + body_c, part["colour"])
    f.fill(rot(blob(S["head"][0], hw, hh), p["lean"] * 0.6) + head_c, skin)
    for part in S.get("front", []):
        f.fill(rot(_pts(part), p["lean"] * 0.6) + head_c, part["colour"])
    # mặt: hai mắt tròn, má, miệng. Không mũi, không môi, không lông mày (trừ khi hồ sơ có)
    ey, ex, er = hh * S.get("eye_y", 0.02), hw * S.get("eye_x", 0.20), S.get("eye_r", 0.075)
    face = lambda q: rot(q, p["lean"] * 0.6) + head_c
    big = S.get("eye")                        # mắt to kiểu "ngọt": bầu dục đứng, hai đốm sáng (giữ nét của cô bé ban đầu)
    for side in (-1, 1):
        c = face([side * ex + p["look"] * 0.03, ey])
        if p["eyes"] == "open" and big:
            f.fill(rot(blob("round", 2 * big["rx"], 2 * big["ry"], 28), p["lean"] * 0.6) + c, S.get("eye_colour", "#3b2420"), outline=False)
            f.dot(c + np.array([0.035, big["ry"] * 0.42]), big["rx"] * 0.36, "#ffffff")
            f.dot(c + np.array([-0.045, -big["ry"] * 0.40]), big["rx"] * 0.20, "#ffffff")
        elif p["eyes"] == "open":
            f.dot(c, er, ink)
            f.dot(c + np.array([0.022, 0.026]), er * 0.30, "#ffffff")
        else:                                    # nhắm / cười: một cung
            r_ = big["rx"] * 1.05 if big else er * 1.1
            t = np.linspace(0.15, math.pi - 0.15, 12)
            arc = np.stack([np.cos(t) * r_, np.sin(t) * r_ * 0.75 - r_ * 0.3], 1) * (1 if p["eyes"] == "happy" else [1, -1])
            f.stick(arc + c, ink, 0.030 if big else 0.022)
        if big:
            bl = blob("round", 2 * hw * 0.10, 2 * hw * 0.055, 20)
            gk.stroke(f.d, f.xf(bl + face([side * (ex + hw * 0.13), ey - hh * 0.17])), radius=0.001, material=_mat(S.get("cheek", "#ff9aa2")),
                      cyclic=True, fill=True, color=S.get("cheek", "#ff9aa2"), fill_color=S.get("cheek", "#ff9aa2"), fill_opacity=0.6, opacity=0.0)
        else:
            f.dot(face([side * (ex + hw * 0.13), ey - hh * 0.16]), hw * 0.065, S.get("cheek", "#ff9aa2"))
    my = ey - hh * 0.25
    if p["mouth"] == "open":
        t = np.linspace(math.pi, 2 * math.pi, 16)
        m = np.stack([np.cos(t) * 0.13, np.sin(t) * 0.14], 1)
        f.fill(face(m + [0.0, my + 0.03]), S.get("mouth", "#c8434f"))
        if big:                                  # lưỡi hồng trong miệng cười
            f.dot(face([0.0, my - 0.055]), 0.05, "#f58f96")
    elif p["mouth"] == "o":
        f.fill(face(blob("round", 0.11, 0.13, 18) + [0.0, my - 0.02]), S.get("mouth", "#c8434f"))
    else:
        t = np.linspace(math.pi + 0.35, 2 * math.pi - 0.35, 14)
        f.stick(face(np.stack([np.cos(t) * 0.13, np.sin(t) * 0.09 + my + 0.05], 1)), ink, 0.024)
    for sd, k in raised:
        arm(sd, k)
    return f.shapes


def shape_count(spec):
    """Số hình đóng: thân, đầu, 2 bàn chân, 2 bàn tay và các đặc điểm. Nên nằm trong 6-10."""
    return 6 + sum(len(spec.get(k, [])) for k in ("behind", "on_body", "front"))


def head_share(spec):
    """Đầu chiếm bao nhiêu phần chiều cao (mục tiêu 0,33-0,50)."""
    total = spec["leg"] + spec["body"][2] + spec["head"][2] * (0.5 + spec.get("head_sit", 0.36))
    return spec["head"][2] / total
