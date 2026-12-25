"""Nhân vật "bé gái áo đỏ" vẽ bằng mã, mỗi hình vẽ lại trọn từ một dáng (pose).

Mọi bộ phận là một hình kín: tô phẳng -> mảng bóng (cel) -> nét viền. Thứ tự vẽ là thứ tự che nhau, nên
cả nhân vật nằm trong một layer. Toạ độ nhân vật: gốc ở giữa hai bàn chân, y hướng lên, cao khoảng 4.4 đơn vị.

Điều đã áp dụng từ memory (cineweave/learn/memory):
- tô nằm dưới nét, cùng dựng từ một bộ điểm (sk:gp-line-over-fill-layers);
- độ dày nét đặt theo từng điểm: mảnh ở phía sáng, dày ở phía khuất và mặt dưới, vuốt nhọn hai đầu nét hở;
- nét rung nhẹ giữa các hình (line boil) với biên độ nhỏ (sk:gp-noise-line-boil).
"""
import math

import numpy as np

import gpkit as gk

INK = "#3a2030"          # nét: nâu tím đậm, không dùng đen thuần

LOCAL = {                # màu gốc của từng chất liệu (sRGB)
    "skin": "#ffd9c4", "hair": "#5a3327", "coat": "#e0473c", "trim": "#fff4e2", "scarf": "#2f9a7f",
    "scarf2": "#7fd0b0", "hat": "#e0473c", "legs": "#3f4672", "boot": "#7a4a38", "mitt": "#2f9a7f",
    "eye": "#3b2420", "mouth": "#9a3344", "tongue": "#f58f96", "star": "#ffd65a", "blush": "#ff8f8f",
}

# hai trạng thái ánh sáng: đêm trăng (lạnh, sáng từ trên-trái) và ánh đèn cây thông (ấm, sáng từ phải)
LIGHTS = {
    "moon": {"lit": (0.88, 0.90, 1.00), "shade": (0.56, 0.55, 0.86), "dir": 130.0},
    "warm": {"lit": (1.00, 0.97, 0.90), "shade": (0.72, 0.56, 0.68), "dir": 35.0},
}


def _rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def _hex(c):
    c = np.clip(c, 0, 1)
    return "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in c)


RIM = "#c4d6ff"                                   # màu đèn ven: xanh nhạt của trăng
MOON_DIR = np.array([math.cos(math.radians(LIGHTS["moon"]["dir"])), math.sin(math.radians(LIGHTS["moon"]["dir"]))])


class Light:
    """Pha giữa hai trạng thái ánh sáng theo w (0 = trăng, 1 = đèn ấm)."""

    def __init__(self, w=0.0):
        a, b = LIGHTS["moon"], LIGHTS["warm"]
        self.w = w
        self.lit_mul = np.array(a["lit"]) * (1 - w) + np.array(b["lit"]) * w
        self.shade_mul = np.array(a["shade"]) * (1 - w) + np.array(b["shade"]) * w
        ang = math.radians(a["dir"] * (1 - w) + b["dir"] * w)
        self.dir = np.array([math.cos(ang), math.sin(ang)])      # hướng TỚI nguồn sáng

    def lit(self, name):
        return _hex(_rgb(LOCAL.get(name, name)) * self.lit_mul)

    def shade(self, name):
        return _hex(_rgb(LOCAL.get(name, name)) * self.shade_mul)


# ---------------------------------------------------------------- hình học

def rot(p, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    p = np.asarray(p, float)
    return np.stack([p[..., 0] * c - p[..., 1] * s, p[..., 0] * s + p[..., 1] * c], axis=-1)


def d2(deg, r=1.0):
    return np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))]) * r


def normals(pts):
    """Pháp tuyến hướng ra ngoài của một đường kín."""
    p = np.asarray(pts, float)
    t = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0)
    n = np.stack([t[:, 1], -t[:, 0]], axis=1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    area = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return n if area > 0 else -n


def weight(pts, light_dir, thin=0.72, thick=1.45):
    """Áp lực nét theo từng điểm của một đường kín: mảnh ở phía hứng sáng, dày ở phía khuất và mặt dưới."""
    n = normals(pts)
    away = np.clip(-(n @ light_dir), 0, 1)
    under = np.clip(-n[:, 1], 0, 1)
    w = thin + (thick - thin) * np.clip(0.75 * away + 0.45 * under, 0, 1)
    k = np.ones(9) / 9                         # làm mượt để độ dày đổi dần, không giật
    return np.convolve(np.concatenate([w[-4:], w, w[:4]]), k, mode="valid")


def crescent(pts, light_dir, width, power=0.8):
    """Mảng bóng hình lưỡi liềm nằm trong một hình kín: mép ngoài là viền phía khuất, mép trong lùi vào
    theo mức pháp tuyến quay lưng với ánh sáng."""
    p = np.asarray(pts, float)
    n = normals(p)
    a = np.clip(-(n @ light_dir) + 0.12, 0, 1) ** power
    k = np.ones(15) / 15
    a = np.convolve(np.concatenate([a[-7:], a, a[:7]]), k, mode="valid")
    if a.max() < 0.05:
        return None
    start = int(np.argmin(a))                  # bắt đầu ở điểm sáng nhất, để lưỡi liềm là một dải liền
    idx = (np.arange(len(p)) + start) % len(p)
    on = a[idx] > 0.03
    # chỉ lấy dải liền dài nhất: hai dải rời nhau sẽ nối bằng một vệt mảnh chạy ngang qua hình
    best, cur = (0, 0), None
    for i, v in enumerate(list(on) + [False]):
        if v and cur is None:
            cur = i
        elif not v and cur is not None:
            if i - cur > best[1] - best[0]:
                best = (cur, i)
            cur = None
    keep = idx[best[0]:best[1]]
    if len(keep) < 6:
        return None
    outer = p[keep] + n[keep] * 0.01
    inner = p[keep] - n[keep] * (width * a[keep])[:, None]
    return np.concatenate([outer, inner[::-1]])


def tube(joints, radii, step=0.04):
    """Viền kín của một ống mềm đi qua các khớp, bán kính đổi dần, hai đầu tròn (tay, chân, đuôi khăn)."""
    joints = np.asarray(joints, float)
    j = gk.resample(joints, step) if len(joints) == 2 or len(joints) > 8 else gk.smooth(joints, step=step)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(j, axis=0), axis=1))])
    s /= s[-1]
    r = np.interp(s, np.linspace(0, 1, len(radii)), radii)
    t = np.gradient(j, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    nrm = np.stack([-t[:, 1], t[:, 0]], axis=1)
    left, right = j + nrm * r[:, None], j - nrm * r[:, None]
    a0 = math.atan2(-t[0, 1], -t[0, 0])
    a1 = math.atan2(t[-1, 1], t[-1, 0])
    th = np.linspace(-math.pi / 2, math.pi / 2, 9)[1:-1]
    cap_end = j[-1] + r[-1] * np.stack([np.cos(a1 + th), np.sin(a1 + th)], axis=1)
    cap_start = j[0] + r[0] * np.stack([np.cos(a0 + th), np.sin(a0 + th)], axis=1)
    return np.concatenate([right, cap_end, left[::-1], cap_start])


def boil(pts, rng, amp):
    """Nét rung: dời các điểm theo một sóng tần số thấp, khác nhau ở mỗi hình vẽ."""
    if amp <= 0:
        return np.asarray(pts, float)
    p = np.asarray(pts, float)
    t = np.linspace(0, 2 * math.pi, len(p), endpoint=False)
    out = p.copy()
    for ax in (0, 1):
        ph = rng.uniform(0, 2 * math.pi, 3)
        out[:, ax] += amp * (np.sin(2 * t + ph[0]) + 0.6 * np.sin(3 * t + ph[1]) + 0.4 * np.sin(5 * t + ph[2])) / 2
    return out


class Pen:
    """Vẽ vào một drawing, qua một phép biến hình (đặt nhân vật vào khung, ép-giãn) và một ánh sáng."""

    def __init__(self, drawing, light, xf, scale=1.0, seed=0, boil_amp=0.006, line=0.024):
        self.d, self.light, self.xf, self.scale = drawing, light, xf, scale
        self.rng = np.random.default_rng(seed)
        self.boil_amp, self.line = boil_amp, line
        self.fillmat = gk.material("fill", stroke=None, fill="#ffffff")
        self.inkmat = gk.material("ink", stroke=INK, fill=None)

    def shape(self, pts, name, shade_w=0.16, line=True, lw=1.0, shade=True, color=None, ink=INK, cres_power=0.8,
              rim=0.0):
        """Một bộ phận: tô phẳng, mảng bóng, nét viền. pts là đường kín trong toạ độ nhân vật.
        rim > 0: thêm viền sáng mảnh (bề rộng rim) ở mép quay về phía trăng, chỉ hiện khi đèn ấm đã lên."""
        pts = boil(np.asarray(pts, float), self.rng, self.boil_amp)
        w = self.xf(pts)
        gk.stroke(self.d, w, material=self.fillmat, cyclic=True, fill_color=color or self.light.lit(name))
        if shade and shade_w > 0:
            c = crescent(pts, self.light.dir, shade_w, cres_power)
            if c is not None:
                gk.stroke(self.d, self.xf(c), material=self.fillmat, cyclic=True, fill_color=self.light.shade(name))
        if rim > 0 and self.light.w > 0.05:
            # Ánh trăng thành đèn ven (rim) ở phía đối diện đèn chính: lưỡi liềm mảnh, màu lấy từ nền trời.
            c = crescent(pts, -MOON_DIR, rim, 1.6)
            if c is not None:
                k = 0.60 * self.light.w
                col = _rgb(self.light.shade(name)) * (1 - k) + _rgb(RIM) * k
                gk.stroke(self.d, self.xf(c), material=self.fillmat, cyclic=True, fill_color=_hex(col))
        if line:
            gk.stroke(self.d, w, radius=self.line * lw * self.scale, pressure=weight(pts, self.light.dir),
                      material=self.inkmat, cyclic=True, color=ink)

    def fill(self, pts, color):
        gk.stroke(self.d, self.xf(np.asarray(pts, float)), material=self.fillmat, cyclic=True, fill_color=color)

    def line_open(self, pts, lw=1.0, taper=(0.2, 0.2), color=INK, peak=0.5):
        p = gk.resample(np.asarray(pts, float), 0.03)
        gk.stroke(self.d, self.xf(p), radius=self.line * lw * self.scale,
                  pressure=gk.taper(len(p), taper[0], taper[1], peak=peak), material=self.inkmat, color=color)


def star_points(cx, cy, r, rot_deg=90.0, inner=0.5, n=5):
    pts = []
    for i in range(2 * n):
        a = math.radians(rot_deg + i * 180.0 / n)
        rr = r if i % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    # bo nhẹ các đỉnh: chèn điểm giữa rồi làm mượt ít
    p = np.array(pts)
    out = []
    for i in range(len(p)):
        a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
        out += [b + (a - b) * 0.12, b + (c - b) * 0.12]
    return np.array(out)


def draw_star(pen, c, r, rot_deg=90.0, glow=0.0):
    """Ngôi sao vàng. Nó tự sáng nên không nhân với màu ánh sáng; glow 0..1 làm nó sáng rực hơn."""
    pts = boil(star_points(c[0], c[1], r, rot_deg), pen.rng, pen.boil_amp)
    base = _rgb("#ffd65a") * (1 - glow) + _rgb("#fff6c4") * glow
    dark = _rgb("#f2a63c") * (1 - glow) + _rgb("#ffe07a") * glow
    gk.stroke(pen.d, pen.xf(pts), material=pen.fillmat, cyclic=True, fill_color=_hex(base))
    cr = crescent(pts, pen.light.dir, r * 0.16)
    if cr is not None:
        gk.stroke(pen.d, pen.xf(cr), material=pen.fillmat, cyclic=True, fill_color=_hex(dark))
    gk.stroke(pen.d, pen.xf(pts), radius=pen.line * pen.scale, pressure=weight(pts, pen.light.dir),
              material=pen.inkmat, cyclic=True, color="#a9651f")


# ---------------------------------------------------------------- dáng

REST = dict(
    x=0.0, y=0.0,            # vị trí giữa hai bàn chân (y = độ cao khỏi mặt đất)
    sy=1.0,                  # ép-giãn theo chiều dọc; chiều ngang tự bù để giữ thể tích
    lean=0.0,                # nghiêng cả người (độ, dương = ngả về bên trái hình)
    crouch=0.0,              # hạ hông (0..0.45)
    head_tilt=0.0, yaw=0.35, pitch=0.0,
    arm_f=(-70.0, -95.0),    # tay xa (phía phải hình): hướng của cánh tay và cẳng tay, độ, 0 = sang phải, 90 = lên
    arm_n=(-110.0, -80.0),   # tay gần
    toe=0.0,                 # mũi chân chúc xuống khi ở trên không (độ)
    spread=0.0,              # hai chân dang ra
    eyes=1.0,                # 1 mở, 0 nhắm
    happy=0.0,               # 1: mắt cười hình cung
    mouth=0.0,               # 0 mỉm cười ... 1 há to
    brow=0.0,                # nhướn mày
    brow_tilt=0.0,           # -1: đầu mày trong chúc xuống (quyết tâm) ... +1: đầu mày trong nhướn lên (ngỡ ngàng, lo)
    eye_wide=0.0,            # 0..1: mắt mở to hơn (ngạc nhiên)
    hip_shift=0.0,           # hông lệch ngang so với hai bàn chân (dồn trọng tâm lên một chân)
    shoulder_tilt=0.0,       # nghiêng đường vai quanh ngực (độ); ngược dấu với hip_shift cho dáng đứng tự nhiên
    star=1.0,                # 1: đang cầm ngôi sao ở tay xa
    front=0.0,               # 1: tay xa vẽ phía trước thân (hai tay ôm ngôi sao trước ngực)
    tail=None, pom=None,     # điểm đuôi khăn và quả bông (từ mô phỏng); None = tư thế nghỉ
)


def anchors(p):
    """Điểm gắn đuôi khăn và quả bông trong toạ độ nhân vật (trước khi đặt vào khung): dùng cho mô phỏng."""
    return _skeleton(p)


def _skeleton(p):
    sy = p["sy"]
    sx = 1.0 / math.sqrt(sy)
    hip_y = 1.04 - p["crouch"]
    lean = p["lean"]

    hip_dx = p.get("hip_shift", 0.0)

    def body(pt):                       # điểm trên thân (gốc ở hông) -> toạ độ nhân vật
        q = rot(np.asarray(pt, float), lean)
        return np.stack([q[..., 0] * sx + hip_dx, (q[..., 1] + hip_y) * sy], axis=-1)

    cpiv = np.array([0.0, 0.95])        # tâm ngực: đường vai, cổ và đầu quay quanh đây

    def chest(pt):                      # điểm thuộc phần vai/cổ: nghiêng thêm theo shoulder_tilt
        return body(rot(np.asarray(pt, float) - cpiv, p.get("shoulder_tilt", 0.0)) + cpiv)

    neck = chest((0.0, 1.36))
    head_c = chest(rot((0.0, 0.74), p["head_tilt"] * 0.5) + np.array([0.0, 1.36]))
    hs = (1 + (sx - 1) * 0.45, 1 + (sy - 1) * 0.45)      # đầu ép-giãn ít hơn thân
    ht = lean + p["head_tilt"]

    def head(pt):
        q = np.asarray(pt, float) * np.array(hs)
        return rot(q, ht) + head_c

    return dict(sx=sx, sy=sy, hip_y=hip_y, body=body, chest=chest, head=head, neck=neck, head_c=head_c,
                hip_dx=hip_dx, knot=chest((-0.40, 1.30)), tip=head((-0.52, 1.02)))


def draw_girl(pen: Pen, p: dict):
    """Vẽ nhân vật ở dáng p (xem REST). pen.xf đưa toạ độ nhân vật vào khung."""
    L = pen.light
    sk = _skeleton(p)
    body, head, sx, sy, hip_y = sk["body"], sk["head"], sk["sx"], sk["sy"], sk["hip_y"]
    yaw, pitch = p["yaw"], p["pitch"]
    gx = np.array([p["x"], p["y"]])

    old_xf = pen.xf
    pen.xf = lambda q: old_xf(np.asarray(q, float) + gx)

    # ---- tóc phía sau
    back = [(-0.92, 0.25), (-0.98, -0.35), (-0.84, -0.86), (-0.40, -1.00), (0.30, -0.98), (0.80, -0.80),
            (0.93, -0.30), (0.88, 0.30), (0.0, 0.62)]
    pen.shape(gk.smooth(head(back), closed=True), "hair", shade_w=0.14, rim=0.05)

    # ---- tay xa (sau thân)
    def arm(sh, angles, near):
        s = sk["chest"](sh)
        e_ = s + d2(angles[0] + p["lean"], 0.60) * np.array([sx, sy])
        h = e_ + d2(angles[1] + p["lean"], 0.56) * np.array([sx, sy])
        hose = gk.bezier(s, s + (e_ - s) * 0.9, h + (e_ - h) * 0.9, h, n=20)
        pen.shape(tube(hose, [0.20, 0.175, 0.15]), "coat", shade_w=0.09)
        dirv = (h - e_) / (np.linalg.norm(h - e_) + 1e-9)
        nv = np.array([-dirv[1], dirv[0]])
        c0 = h - dirv * 0.10
        cuff = np.array([c0 - nv * 0.19, c0 + nv * 0.19, c0 + nv * 0.19 + dirv * 0.16, c0 - nv * 0.19 + dirv * 0.16])
        pen.shape(gk.smooth(cuff, closed=True, step=0.03), "trim", shade_w=0.05)
        m = h + dirv * 0.24
        ang = math.atan2(dirv[1], dirv[0])
        mit = gk.ellipse(m[0], m[1], 0.21, 0.185, n=40, rot=ang)
        pen.shape(mit, "mitt", shade_w=0.07)
        th = m + nv * (0.17 if near else -0.17) - dirv * 0.02       # ngón cái
        pen.shape(gk.ellipse(th[0], th[1], 0.085, 0.07, n=20, rot=ang), "mitt", shade_w=0.0, lw=0.8)
        return m, dirv

    def mitt_at(sh, angles):                 # tâm bao tay, tính trước khi vẽ
        s_ = sk["chest"](sh)
        e_ = s_ + d2(angles[0] + p["lean"], 0.60) * np.array([sx, sy])
        h_ = e_ + d2(angles[1] + p["lean"], 0.56) * np.array([sx, sy])
        return h_ + (h_ - e_) / (np.linalg.norm(h_ - e_) + 1e-9) * 0.24

    def far_arm():
        hand, dirv = arm((0.36, 1.16), p["arm_f"], near=False)
        if p["star"] > 0.5:
            if p["front"] < 0.5:
                sc = hand + dirv * 0.30
            else:                            # hai tay ôm sao trước ngực: sao nằm giữa hai bao tay, nhô lên trên
                sc = (hand + mitt_at((-0.38, 1.16), p["arm_n"])) / 2 + np.array([0.0, 0.20])
            draw_star(pen, sc, 0.40, 90 + p["lean"])
        return hand, dirv

    if p["front"] < 0.5:
        hand_f, dir_f = far_arm()

    # ---- chân và giày
    for side in (-1, 1):
        hip = np.array([side * 0.24 * sx + sk["hip_dx"], hip_y * sy + 0.05])
        foot = np.array([side * (0.27 + p["spread"]), 0.36])
        knee = (hip + foot) / 2 + np.array([side * 0.10 + 0.22 * p["crouch"] / 0.4, 0.0])
        pen.shape(tube([hip, knee, foot], [0.19, 0.17, 0.16]), "legs", shade_w=0.07)
        boot = np.array([(-0.20, 0.34), (-0.25, 0.06), (-0.10, -0.02), (0.34, -0.02), (0.47, 0.08), (0.40, 0.22),
                         (0.20, 0.27), (0.17, 0.36)])
        boot = rot(boot - (0.0, 0.34), -p["toe"]) + (0.0, 0.34) + np.array([foot[0] - 0.0, 0.0])
        pen.shape(gk.smooth(boot, closed=True, step=0.03), "boot", shade_w=0.08)
        cf = np.array([(-0.24, 0.30), (0.22, 0.30), (0.23, 0.44), (-0.25, 0.44)])
        cf = rot(cf - (0.0, 0.34), -p["toe"]) + (0.0, 0.34) + np.array([foot[0], 0.0])
        pen.shape(gk.smooth(cf, closed=True, step=0.03), "trim", shade_w=0.04, lw=0.9)

    # ---- áo khoác hình chuông
    coat = [(-0.40, 1.26), (-0.52, 0.72), (-0.70, 0.20), (-0.84, -0.14), (-0.45, -0.24), (0.0, -0.27), (0.45, -0.24),
            (0.84, -0.14), (0.70, 0.20), (0.52, 0.72), (0.40, 1.26), (0.0, 1.38)]
    cpts = gk.smooth([sk["chest"](q) if q[1] > 1.0 else body(q) for q in coat], closed=True)
    pen.shape(cpts, "coat", shade_w=0.24, rim=0.06)
    hem = [(-0.86, -0.16), (-0.45, -0.27), (0.0, -0.30), (0.45, -0.27), (0.86, -0.16), (0.80, 0.04), (0.42, -0.06),
           (0.0, -0.09), (-0.42, -0.06), (-0.80, 0.04)]
    pen.shape(gk.smooth(body(hem), closed=True), "trim", shade_w=0.07)
    bx = 0.16 * yaw
    pen.line_open(body([(bx, 1.05), (bx + 0.02, 0.5), (bx + 0.03, -0.05)]), lw=0.7, taper=(0.4, 0.3), color=L.shade("coat"))
    for by in (0.78, 0.38):
        b = body((bx + 0.11, by))
        pen.shape(gk.ellipse(b[0], b[1], 0.065, n=20), "trim", shade_w=0.0, lw=0.7)

    # ---- khăn quấn cổ
    wrap = [(-0.56, 1.30), (-0.44, 1.12), (0.0, 1.04), (0.46, 1.12), (0.58, 1.32), (0.40, 1.50), (0.0, 1.56), (-0.40, 1.50)]
    pen.shape(gk.smooth(sk["chest"](wrap), closed=True), "scarf", shade_w=0.10)
    for sxp in (-0.22, 0.06, 0.32):                      # sọc
        pen.line_open(sk["chest"]([(sxp, 1.10), (sxp + 0.03, 1.50)]), lw=2.0, taper=(0.9, 0.9), color=L.lit("scarf2"))
    # ---- đuôi khăn (thả trước áo, bên trái)
    tail = p["tail"]
    if tail is None:
        k = sk["knot"]
        tail = [k, k + (-0.05, -0.30), k + (-0.08, -0.60), k + (-0.06, -0.88)]
    tail = np.asarray(tail, float)
    pen.shape(tube(tail, [0.12, 0.15, 0.16, 0.17]), "scarf", shade_w=0.07)
    e = tail[-1] - tail[-2]
    e /= np.linalg.norm(e) + 1e-9
    nrm = np.array([-e[1], e[0]])
    for o in (-0.09, 0.0, 0.09):                         # tua khăn
        a = tail[-1] + nrm * o + e * 0.12
        pen.line_open([a, a + e * 0.13], lw=0.9, taper=(1.0, 0.3), color=L.shade("scarf"))
    mid = (tail[1] + tail[2]) / 2                        # một sọc sáng trên khăn
    pen.line_open([mid - nrm * 0.11, mid + nrm * 0.11], lw=2.2, taper=(0.9, 0.9), color=L.lit("scarf2"))

    kn = sk["chest"]([(-0.52, 1.36), (-0.50, 1.16), (-0.30, 1.12), (-0.26, 1.34), (-0.38, 1.44)])
    pen.shape(gk.smooth(kn, closed=True, step=0.03), "scarf", shade_w=0.05)

    # ---- đầu
    th = np.linspace(0, 2 * math.pi, 72, endpoint=False)
    deg = np.degrees(th)
    r = np.ones_like(th)
    for c, amp in ((305, 0.07), (235, 0.07), (270, -0.025)):       # hai má phính, cằm hơi phẳng
        dd = np.minimum(np.abs(deg - c), 360 - np.abs(deg - c))
        r += amp * np.exp(-(dd / 30) ** 2)
    hx = 0.86 * r * np.cos(th) + 0.05 * yaw * np.clip(-np.sin(th), 0, 1)
    hy = 0.80 * r * np.sin(th)
    face = head(np.stack([hx, hy], axis=1))
    pen.shape(face, "skin", shade_w=0.20, cres_power=1.0)

    # má hồng (đốm mềm)
    fx = 0.22 * yaw
    fy = 0.05 * pitch
    for side in (-1, 1):
        bl = gk.ellipse(side * 0.53 + fx * 0.8, -0.42 + fy, 0.155 * (1 - 0.25 * yaw * side), 0.085, n=28)
        gk.stroke(pen.d, pen.xf(head(bl)), material=pen.fillmat, cyclic=True, fill_color=L.lit("blush"), fill_opacity=0.55)

    # mắt
    for side in (-1, 1):
        ex = side * 0.335 + fx
        ey = -0.20 + fy
        wide = 1 + 0.14 * p.get("eye_wide", 0.0)
        rx = 0.15 * (1 - 0.28 * yaw * side) * (1 + 0.05 * p.get("eye_wide", 0.0))
        ry = 0.215 * wide
        if p["happy"] > 0.5 or p["eyes"] < 0.15:
            up = 1 if p["happy"] > 0.5 else -1               # mắt cười cong lên, mắt nhắm cong xuống
            arc = [(ex - rx * 1.15, ey - 0.02 * up), (ex, ey + 0.11 * up), (ex + rx * 1.15, ey - 0.02 * up)]
            pen.line_open(gk.smooth(head(arc), step=0.02), lw=1.7, taper=(0.35, 0.35))
        else:
            ry2 = ry * (0.35 + 0.65 * p["eyes"])
            pen.fill(head(gk.ellipse(ex, ey, rx, ry2, n=28)), "#ffffff" if False else L.lit("eye"))
            px_, py_ = 0.03 * yaw + 0.01, 0.05 * pitch + 0.045
            pen.fill(head(gk.ellipse(ex + px_ + 0.035, ey + py_ + 0.03, rx * 0.36, ry2 * 0.30, n=14)), "#ffffff")
            pen.fill(head(gk.ellipse(ex - 0.04, ey - ry2 * 0.42, rx * 0.22, ry2 * 0.16, n=12)), L.lit("#c9a79a"))
            o = side                           # mi trên: từ khoé trong ra khoé ngoài, đuôi mi hơi hất
            lash = [(ex - o * rx * 1.0, ey + ry2 * 0.66), (ex - o * rx * 0.4, ey + ry2 * 1.04), (ex + o * rx * 0.5, ey + ry2 * 1.02),
                    (ex + o * rx * 1.28, ey + ry2 * 0.60)]
            pen.line_open(gk.smooth(head(lash), step=0.02), lw=1.8, taper=(0.3, 0.45), peak=0.6)

    # mũi và miệng
    nx = 0.30 * yaw
    pen.line_open(head([(nx + 0.02, -0.36 + fy), (nx + 0.06, -0.39 + fy)]), lw=0.9, taper=(0.5, 0.5), color=L.shade("skin"))
    mx, my = 0.26 * yaw, -0.52 + fy
    mo = p["mouth"]
    if mo < 0.25:
        w_ = 0.15 + 0.1 * mo
        sm = [(mx - w_, my + 0.03), (mx, my - 0.05), (mx + w_, my + 0.04)]
        pen.line_open(gk.smooth(head(sm), step=0.02), lw=1.3, taper=(0.35, 0.35))
    else:
        w_, h_ = 0.17 + 0.05 * mo, 0.10 + 0.16 * mo
        mouth = [(mx - w_, my + 0.05), (mx, my + 0.02), (mx + w_, my + 0.05), (mx + w_ * 0.72, my - h_ * 0.7),
                 (mx, my - h_), (mx - w_ * 0.72, my - h_ * 0.7)]
        mp = gk.smooth(mouth, closed=True, step=0.02)
        pen.fill(head(mp), L.lit("mouth"))
        tg = gk.ellipse(mx, my - h_ * 0.78, w_ * 0.55, h_ * 0.36, n=20)
        pen.fill(head(tg), L.lit("tongue"))
        gk.stroke(pen.d, pen.xf(head(mp)), radius=pen.line * 1.0 * pen.scale, material=pen.inkmat, cyclic=True)

    # ---- tóc mái
    bangs = [(-0.92, 0.42), (-0.95, -0.10), (-0.85, -0.50), (-0.76, -0.12), (-0.66, 0.10), (-0.42, 0.06), (-0.20, 0.12),
             (0.04, 0.08), (0.28, 0.14), (0.50, 0.10), (0.68, 0.12), (0.78, -0.10), (0.85, -0.46), (0.93, -0.08), (0.90, 0.42),
             (0.0, 0.62)]
    bangs = np.array(bangs) + np.array([0.08 * yaw, 0.0])
    pen.shape(gk.smooth(head(bangs), closed=True, step=0.03), "hair", shade_w=0.05)
    # bóng vành mũ đổ lên tóc mái: dải tối sát dưới vành, không phụ thuộc hướng sáng
    under = [(-0.90, 0.33), (-0.50, 0.27), (0.0, 0.25), (0.50, 0.27), (0.90, 0.33), (0.88, 0.20), (0.50, 0.15), (0.0, 0.13),
             (-0.50, 0.15), (-0.88, 0.20)]
    pen.fill(gk.smooth(head(under), closed=True, step=0.03), _hex(_rgb(L.shade("hair")) * 0.82))
    for side in (-1, 1):                                     # mày vẽ sau tóc mái, nét mảnh
        ex = side * 0.335 + fx
        by = 0.155 + fy + 0.05 * p["brow"]
        bt = p.get("brow_tilt", 0.0)
        inner, outer = -side * 0.12, side * 0.12             # đầu mày trong nằm về phía giữa mặt
        brow = [(ex + inner, by - 0.012 + 0.055 * bt), (ex, by + 0.025 + 0.01 * abs(bt)), (ex + outer, by - 0.012 - 0.035 * bt)]
        brow.sort()
        pen.line_open(gk.smooth(head(brow), step=0.02), lw=1.15, taper=(0.3, 0.3), color=L.lit("#7a4a38"))

    # ---- mũ len
    dome = [(-0.90, 0.44), (-0.88, 0.80), (-0.62, 1.06), (-0.20, 1.12), (0.30, 1.06), (0.70, 0.88), (0.90, 0.50), (0.0, 0.40)]
    pen.shape(gk.smooth(head(dome), closed=True), "hat", shade_w=0.16, rim=0.06)
    brim = [(-0.98, 0.30), (-0.50, 0.24), (0.0, 0.22), (0.50, 0.24), (0.98, 0.30), (0.96, 0.56), (0.50, 0.50), (0.0, 0.48),
            (-0.50, 0.50), (-0.96, 0.56)]
    pen.shape(gk.smooth(head(brim), closed=True), "trim", shade_w=0.07)
    for bxp in np.linspace(-0.72, 0.72, 7):                  # gân len trên vành mũ
        pen.line_open(head([(bxp, 0.27), (bxp * 0.98, 0.48)]), lw=0.6, taper=(0.5, 0.5), color=L.shade("trim"))
    pom = p["pom"]
    if pom is None:
        pom = sk["tip"]
    pom = np.asarray(pom, float)
    a = np.linspace(0, 2 * math.pi, 64, endpoint=False)
    rr = 0.25 * (1 + 0.05 * np.cos(9 * a))                                    # viền gợn của quả bông
    pp = np.stack([pom[0] + rr * np.cos(a), pom[1] + rr * np.sin(a)], axis=1)
    pen.shape(pp, "trim", shade_w=0.09)

    # ---- tay (trước thân)
    if p["front"] >= 0.5:
        hand_f, dir_f = far_arm()
    arm((-0.38, 1.16), p["arm_n"], near=True)

    pen.xf = old_xf
    return {"hand_f": hand_f + gx, "dir_f": dir_f, "head_c": sk["head_c"] + gx}


def star_rel(p):
    """Tâm ngôi sao so với gốc nhân vật khi cầm ở tay xa (front = 0): để đặt cú nhảy sao cho sao chạm đúng đỉnh cây."""
    sk = _skeleton(p)
    sc = np.array([sk["sx"], sk["sy"]])
    s_ = sk["chest"]((0.36, 1.16))
    e_ = s_ + d2(p["arm_f"][0] + p["lean"], 0.60) * sc
    h_ = e_ + d2(p["arm_f"][1] + p["lean"], 0.56) * sc
    dirv = (h_ - e_) / (np.linalg.norm(h_ - e_) + 1e-9)
    return h_ + dirv * 0.54
