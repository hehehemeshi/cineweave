"""Đoạn hoạt hình Giáng Sinh 6 giây, khung dọc 9:16: cô bé nhảy lên gắn ngôi sao, cây thông sáng đèn.

Chạy:  python xmas.py --still 54      một khung -> out/xmas_0054.png
       python xmas.py --draft         cả đoạn, nét nháp (nhanh)
       python xmas.py                 cả đoạn, chất lượng cuối -> out/xmas.mp4

Cách diễn hoạt: mỗi hình của nhân vật được vẽ lại trọn từ một dáng (char.draw_girl). Dáng ở từng khung nội suy từ
các dáng chính (KEYS). Nhân vật vẽ "on twos" (2 khung một hình), riêng lúc bật nhảy và tiếp đất vẽ từng khung.
Đuôi khăn và quả bông mũ không đặt tay: chúng được mô phỏng lò xo bám theo thân, nên tự trễ và tự vung quá đà.
"""
import math
import os
import sys
import time

import bpy
from shapely.geometry import Polygon
from shapely.ops import unary_union
import numpy as np

from cineweave.animation.core import char
from cineweave.animation.core import gpkit as gk
from cineweave.animation import paths

FPS, END = 24, 144
GROUND = -4.9
GIRL_X0 = -1.15
TREE_X = 1.5
rng = np.random.default_rng(7)


# ------------------------------------------------------------------ dáng chính và nội suy

def ease(u, kind="io"):
    u = min(max(u, 0.0), 1.0)
    if kind == "lin":
        return u
    if kind == "in":                 # chậm lúc đầu, nhanh dần
        return u * u
    if kind == "out":                # nhanh lúc đầu, chậm dần
        return 1 - (1 - u) ** 2
    if kind == "over":               # vọt quá rồi trở lại
        return 1 + 1.7 * (u - 1) ** 3 + 0.7 * (u - 1) ** 2
    return u * u * (3 - 2 * u)       # chậm hai đầu


R = char.REST
# Đứng ôm sao: dồn trọng tâm sang một chân, đường vai nghiêng ngược lại.
HOLD = dict(front=1, arm_f=(-80, 150), arm_n=(-100, 30), pitch=0.55, yaw=0.38, hip_shift=0.07, shoulder_tilt=-3.0, brow_tilt=0.45)
# Quyết tâm: đầu mày trong chúc xuống, miệng mím.
ANTIC = dict(front=0, crouch=0.42, sy=0.86, lean=5, arm_f=(-62, -48), arm_n=(-118, -100), pitch=0.9, brow=0.2, brow_tilt=-1.0,
             mouth=0.1)
REACH = dict(front=0, crouch=0.0, sy=1.10, lean=-13, arm_f=(42, 50), arm_n=(-125, -110), pitch=1.0, toe=40, brow=0.6,
             brow_tilt=-0.4, eye_wide=0.3, mouth=0.5)
FALL = dict(sy=1.06, lean=-3, arm_f=(75, 95), arm_n=(-160, 150), toe=25, mouth=0.4, pitch=0.7, star=0)
LAND = dict(star=0, sy=0.80, crouch=0.34, lean=2, arm_f=(-20, -50), arm_n=(-160, -130), toe=0, mouth=0.2, pitch=0.6, spread=0.06)
# Hai tay không soi gương nhau (tránh "twins"): mỗi bên lệch vài độ.
# Ngỡ ngàng: mày nhướn cao, mắt mở to, miệng tròn nhỏ; người đứng yên, đầu ngửa về phía cây.
AWE = dict(star=0, sy=1.0, crouch=0.0, lean=-2, arm_f=(-66, 78), arm_n=(-112, 104), pitch=1.0, brow=1, brow_tilt=0.5,
           eye_wide=0.75, mouth=0.42, yaw=0.42, spread=0.03, head_tilt=-3)
CHEER = dict(star=0, sy=1.04, arm_f=(34, 78), arm_n=(148, 100), happy=1, mouth=1.0, pitch=0.4, yaw=0.2, head_tilt=-5, lean=0)
CHEER2 = dict(CHEER, sy=1.0, arm_f=(46, 60), arm_n=(136, 120), head_tilt=5)
# Bật nhảy: duỗi hết người, mũi chân còn chạm đất (dáng "push-off" trước khi rời đất).
PUSH = dict(REACH, sy=1.15, lean=-6, toe=45, arm_f=(-25, 15), arm_n=(-120, -105))

# (khung, dáng, cách đi TỚI dáng này)
KEYS = [
    (1, HOLD, "io"),
    (14, dict(HOLD, sy=1.015, head_tilt=2), "io"),
    (30, dict(HOLD, sy=1.0, head_tilt=0, pitch=0.8), "io"),
    (36, dict(HOLD, front=0, arm_f=(-70, 40), arm_n=(-130, -90), sy=1.03, pitch=0.9), "io"),   # nhón lên trước khi nhún
    (43, ANTIC, "out"),                      # lấy đà: vào chậm, rồi rời dáng này không hãm
    (46, PUSH, "in"),
    (48, dict(REACH, arm_f=(5, 40), sy=1.16), "lin"),
    (54, REACH, "out"),                      # lên tới đỉnh thì chậm lại
    (57, dict(REACH, star=0, arm_f=(50, 60), mouth=0.6), "io"),
    (61, FALL, "in"),                        # rơi nhanh dần, không hãm trước khi chạm đất
    (63, LAND, "lin"),
    (65, dict(LAND, sy=0.84, crouch=0.30), "lin"),      # giữ dáng ép thêm một nhịp
    (71, dict(AWE, sy=1.06, eye_wide=1.0, brow_tilt=0.8), "over"),        # dáng nhấn: vọt quá
    (79, AWE, "io"),                         # rồi lắng xuống
    (94, dict(AWE, head_tilt=3, mouth=0.7), "io"),
    (98, dict(AWE, crouch=0.24, sy=0.90, arm_f=(-80, -40), arm_n=(-100, -140), mouth=0.8), "io"),
    (104, dict(CHEER, sy=1.10, toe=30), "out"),
    (110, dict(CHEER, sy=0.93, crouch=0.12), "in"),
    (116, CHEER2, "over"),
    (130, CHEER, "io"),
    (144, CHEER2, "io"),
]
# Chớp mắt: (khung bắt đầu nhắm, số khung nhắm). Nhắm ngay, mở ra qua một hình hé nửa.
# Lần ở khung 62 là mắt nhắm lúc chạm đất, trước dáng nhấn "ngỡ ngàng".
BLINKS = [(17, 4), (62, 3), (85, 4)]
# Đầu và tay gần tới đích trễ hơn thân vài khung (các phần không dừng cùng lúc). Không trễ trong cú nhảy:
# lúc đó tay phải ở đúng chỗ để gắn sao.
# Mặt cũng không đổi cùng một khung: mắt đi trước, rồi mày, rồi miệng, rồi đầu.
LAG = dict(brow=1.0, brow_tilt=1.0, mouth=2.0, head_tilt=3.0, pitch=2.0, yaw=2.0, arm_n=2.0, shoulder_tilt=1.0)


def _lag_scale(f):
    return max(0.0, min(1.0, (40 - f) / 6.0)) + max(0.0, min(1.0, (f - 64) / 6.0))


def _pose_raw(f):
    """Dáng ở khung f (số thực): nội suy từng tham số giữa hai dáng chính kề nhau (chưa có trễ, chưa chớp mắt)."""
    f = min(max(f, KEYS[0][0]), KEYS[-1][0])
    for (fa, pa, _), (fb, pb, kind) in zip(KEYS, KEYS[1:]):
        if fa <= f <= fb:
            u = ease((f - fa) / (fb - fa), kind)
            a, b = dict(R, **pa), dict(R, **pb)
            out = {}
            for k in R:
                if k in ("tail", "pom"):
                    out[k] = None
                elif isinstance(a[k], tuple):
                    # góc khớp: quay theo đường ngắn nhất, không vòng ngược qua thân
                    out[k] = tuple(x + ((y - x + 180.0) % 360.0 - 180.0) * u for x, y in zip(a[k], b[k]))
                elif k in ("front", "star", "happy"):
                    out[k] = b[k] if u >= 0.5 else a[k]            # công tắc: đổi ở giữa chặng
                else:
                    out[k] = a[k] + (b[k] - a[k]) * u
            break
    return out


def pose_at(f):
    out = _pose_raw(f)
    k = _lag_scale(f)
    if k > 0:
        for name, d in LAG.items():
            out[name] = _pose_raw(f - d * k)[name]
    if f >= 118:                                            # cười: hai dáng cao/thấp, mỗi dáng giữ 2 khung
        low = (int(f) // 2) % 2 == 1
        out["sy"] *= 0.975 if low else 1.012
        out["mouth"] = 0.82 if low else 1.0
        out["pitch"] -= 0.12 if low else 0.0
    for b0, n in BLINKS:
        if b0 <= f < b0 + n:
            out["eyes"] = 0.0
        elif b0 + n <= f < b0 + n + 2:
            out["eyes"] = min(out["eyes"], 0.5)
    return out


# cú nhảy: parabol từ khung 46 tới 62, đỉnh ở 54. Độ cao tính ra từ chỗ ngôi sao phải chạm.
JUMP = (46, 62)
HOP2 = (100, 110, 0.32)


def root_at(f, apex):
    x, y = GIRL_X0, 0.0
    j0, j1 = JUMP
    if f >= j0:
        u = min(1.0, (f - j0) / (j1 - j0))
        # tới sát cây ở đỉnh nhảy rồi lùi lại một chút khi rơi, để lúc đứng không che cây
        x = GIRL_X0 + (apex[0] - GIRL_X0) * ease(min(1.0, u * 2), "out") - 0.34 * ease(max(0.0, u * 2 - 1), "io")
        y = apex[1] * 4 * u * (1 - u)
    h0, h1, hh = HOP2
    if h0 <= f <= h1:
        u = (f - h0) / (h1 - h0)
        y = hh * 4 * u * (1 - u)
    return x, y


# ------------------------------------------------------------------ máy quay
# Một cú máy duy nhất. Đứng yên trong lúc nhân vật hành động; chỉ đẩy vào (có hãm hai đầu) khi cô bé đã đứng lại
# ngắm cây, để mỗi lúc chỉ có một thứ chuyển động. Lúc chạm đất khung hình rung vài khung rồi tắt hẳn.
GROUND_V = 0.75                           # mặt tuyết nằm ở 75% chiều cao khung, tính từ trên xuống
PUSH = (68, 128)                          # khung bắt đầu và kết thúc cú đẩy vào
SHAKE = [-1.0, 0.7, -0.5, 0.34, -0.2, 0.1, -0.04]      # rung tắt dần sau khung chạm đất; khung cuối về đúng 0


def camera_at(f):
    """(tâm x, tâm y, chiều cao khung nhìn) của máy quay trực giao ở khung f."""
    u = ease((f - PUSH[0]) / (PUSH[1] - PUSH[0]))
    width = 5.9 - 0.3 * u
    hgt = width * 1920 / 1080
    cx = 0.33 + 0.12 * u
    cy = GROUND + (GROUND_V - 0.5) * hgt                    # giữ mặt tuyết ở cùng độ cao trong khung khi đẩy vào
    k = f - 62                                              # 62: khung chân chạm tuyết
    if 0 <= k < len(SHAKE):
        cy += 0.011 * hgt * SHAKE[k]
        cx += 0.005 * hgt * SHAKE[(k + 2) % len(SHAKE)] * (1 - k / len(SHAKE))
    return cx, cy, hgt


# ------------------------------------------------------------------ bóng trên tuyết
MOON_L, WARM_L = char.Light.state("moon"), char.Light.state("warm")
SHADOW_FLAT = 0.16                        # mặt tuyết nhìn gần như ngang: chiều sâu của bóng bị ép còn 16%


def ground_shadow(polys, light, y0=None):
    """Hình chiếu của các đường bao xuống mặt tuyết theo hướng sáng: điểm cao h trượt ngang -h·Lx/Ly (ra xa nguồn)
    và lùi ra sau s·h·Lz/Ly. Bóng dính vào chân khi đứng và tự tách ra khi nhân vật rời đất. Trả về một đa giác
    gộp (shapely), để các bóng chồng nhau không bị đậm gấp đôi."""
    y0 = GROUND if y0 is None else y0
    (lx, ly), lz = light.l2, light.front
    out = []
    for p in polys:
        p = np.asarray(p, float)
        h = np.maximum(p[:, 1] - y0, 0.0)
        q = np.stack([p[:, 0] - h * lx / ly, y0 + 0.02 + SHADOW_FLAT * h * lz / ly], axis=1)
        g = Polygon(q).buffer(0)
        if not g.is_empty:
            out.append(g)
    return unary_union(out) if out else None


def fill_geom(d, geom, mat, color, opacity):
    if geom is None or geom.is_empty:
        return
    geoms = [geom] if geom.geom_type == "Polygon" else [g for g in geom.geoms if g.geom_type == "Polygon"]
    for g in geoms:
        if g.area > 0.004:
            gk.stroke(d, np.asarray(g.exterior.coords)[:-1], material=mat, cyclic=True, fill_color=color, fill_opacity=opacity)


# ------------------------------------------------------------------ cây thông

TREE_H = 4.7
TIERS = [  # (y đáy, y đỉnh, nửa bề rộng đáy) tính từ gốc cây, theo tỉ lệ chiều cao
    (0.10, 0.50, 0.31), (0.30, 0.68, 0.25), (0.50, 0.84, 0.19), (0.68, 1.00, 0.13)]


def tier_shape(y0, y1, hw, n=5):
    """Một tầng lá: tam giác bo đầu, mép dưới lượn sóng."""
    pts = [(0.0, y1)]
    pts.append((hw * 0.45, y0 + (y1 - y0) * 0.45))
    pts.append((hw * 1.0, y0 + 0.01))
    for i in range(n):
        x = hw * (1 - 2 * (i + 0.5) / n)
        pts.append((x + hw / n * 0.5, y0 - 0.035 * TREE_H / 5))
        if i < n - 1:
            pts.append((hw * (1 - 2 * (i + 1) / n), y0 + 0.012))
    pts.append((-hw * 1.0, y0 + 0.01))
    pts.append((-hw * 0.45, y0 + (y1 - y0) * 0.45))
    p = np.array(pts) * np.array([TREE_H, TREE_H])
    return gk.smooth(p + np.array([TREE_X, GROUND]), closed=True, step=0.05)


def bulbs():
    """Vị trí các bóng đèn trên dây, theo thứ tự từ trên xuống."""
    out = []
    for k, (y0, y1, hw) in enumerate(reversed(TIERS)):
        yy = (y0 + (y1 - y0) * 0.30) * TREE_H
        w = hw * TREE_H * 0.72
        n = 3 + (3 - k) if k < 3 else 6
        n = [3, 4, 5, 6][k]
        for i in range(n):
            u = (i + 0.5) / n
            x = -w + 2 * w * u
            sag = -0.16 * math.sin(math.pi * u) - 0.10 * (u - 0.5)
            out.append((TREE_X + x, GROUND + yy + sag, k))
    return out


BULBS = bulbs()
BULB_COL = ["#ffd75e", "#ff7a6b", "#7fe3ff", "#b6f58a", "#ffb0e0"]
STAR_C = (TREE_X, GROUND + TREE_H + 0.30)


def draw_tree(d, L, sil=None):
    pen = char.Pen(d, L, lambda q: np.asarray(q, float), boil_amp=0.0, line=0.026)
    pen.sil = sil
    # lá thông sẫm, quả châu sáng: hai thứ tách nhau bằng sáng tối chứ không chỉ bằng sắc đỏ / lục
    char.LOCAL.update(pine="#1e6f56", trunk="#7a5138", snow="#f4f7ff", orn1="#f4665c", orn2="#f7cf5c", orn3="#6fbaf0")
    tr = gk.rect(TREE_X - 0.22, GROUND - 0.05, TREE_X + 0.22, GROUND + 0.75)
    pen.shape(gk.smooth(tr, closed=True, step=0.05), "trunk", shade_w=0.1)
    for (y0, y1, hw) in TIERS:
        pen.shape(tier_shape(y0, y1, hw), "pine", shade_w=0.42, cres_power=0.6)
    for ti, (y0, y1, hw) in enumerate(TIERS):                # dải tuyết nằm dọc hai mép nghiêng của từng tầng
        tip_y, sh_y = GROUND + (y0 + 0.012) * TREE_H, GROUND + (y0 + (y1 - y0) * 0.45) * TREE_H
        for side in (-1, 1):
            tip = np.array([TREE_X + side * hw * TREE_H, tip_y])
            sh = np.array([TREE_X + side * hw * 0.45 * TREE_H, sh_y])
            top_u = 0.92 if ti < len(TIERS) - 1 else 1.0
            u = np.linspace(0.0, top_u, 16)[:, None]
            e = tip + (sh - tip) * u
            t = (sh - tip) / np.linalg.norm(sh - tip)
            out = np.array([t[1], -t[0]]) * side              # hướng ra ngoài tán lá
            thick = (0.10 + 0.08 * np.sin(u[:, 0] * math.pi * 3.0 + ti)) * np.sin(np.clip(u[:, 0] / top_u, 0, 1) * math.pi) ** 0.5 + 0.02
            strip = np.concatenate([e + out * 0.035, (e - out * thick[:, None])[::-1]])
            pen.shape(gk.smooth(strip[::2], closed=True, step=0.04), "snow", shade_w=0.04, lw=0.75)
    yt = GROUND + TREE_H
    capt = [(TREE_X, yt + 0.03), (TREE_X + 0.20, yt - 0.42), (TREE_X + 0.06, yt - 0.34), (TREE_X - 0.05, yt - 0.48), (TREE_X - 0.22, yt - 0.44)]
    pen.shape(gk.smooth(capt, closed=True, step=0.03), "snow", shade_w=0.04, lw=0.75)
    # dây đèn
    for k in range(4):
        row = [(x, y) for x, y, kk in BULBS if kk == k]
        pen.line_open(gk.smooth(row, step=0.05), lw=0.7, taper=(0.8, 0.8), color=L.shade("pine"))
    # quả châu
    for i, (ox, oy) in enumerate([(-0.55, 0.9), (0.62, 1.25), (-0.15, 1.85), (0.38, 2.55), (-0.30, 3.05), (0.12, 3.75)]):
        c = (TREE_X + ox, GROUND + oy)
        pen.shape(gk.ellipse(c[0], c[1], 0.15, n=28), f"orn{i % 3 + 1}", shade_w=0.06, lw=0.8, round_=True)
        hl = L.dir * 0.075                                    # đốm bóng loáng: bên trong khối, lệch về phía đèn
        pen.fill(gk.ellipse(c[0] + hl[0], c[1] + hl[1], 0.036, n=10), "#ffffff")


def draw_gifts(d, L, sil=None):
    pen = char.Pen(d, L, lambda q: np.asarray(q, float), boil_amp=0.0, line=0.024)
    pen.sil = sil
    for x, w, h, col, rib in ((2.35, 0.62, 0.50, "#5aa9e6", "#ffd75e"), (2.95, 0.46, 0.66, "#e8504a", "#fff4e2")):
        y = GROUND - 0.12
        pen.shape(gk.resample(gk.rect(x - w / 2, y, x + w / 2, y + h), 0.05, closed=True), col, shade_w=0.10)
        pen.shape(gk.resample(gk.rect(x - 0.06, y, x + 0.06, y + h), 0.05, closed=True), rib, shade_w=0.0, lw=0.7)
        for sgn in (-1, 1):                                   # nơ
            bow = [(x, y + h), (x + sgn * 0.20, y + h + 0.16), (x + sgn * 0.24, y + h + 0.03)]
            pen.shape(gk.smooth(bow, closed=True, step=0.03), rib, shade_w=0.0, lw=0.7)


def bulb_on_frame(i):
    """Khung bóng đèn thứ i (tính từ trên xuống) bật sáng: đèn chạy dần từ ngọn xuống gốc trong 20 khung."""
    return 57 + int(math.ceil(20.0 * (i + 0.5) / len(BULBS)))


def draw_bulbs(d, f):
    """Bóng đèn: bóng nào tới khung bật của nó thì sáng."""
    mat = gk.material("fill", stroke=None, fill="#ffffff")
    for i, (x, y, k) in enumerate(BULBS):
        on = f >= bulb_on_frame(i)
        if on:
            col = BULB_COL[i % len(BULB_COL)]
            r = bulb_radius(i, f, bulb_on_frame(i))
        else:
            col, r = "#5a668f", 0.07
        gk.stroke(d, gk.ellipse(x, y, r, n=16), material=mat, cyclic=True, fill_color=col)
        if on:
            gk.stroke(d, gk.ellipse(x - 0.02, y + 0.025, r * 0.35, n=8), material=mat, cyclic=True, fill_color="#ffffff")


# ------------------------------------------------------------------ hiệu ứng
# Mỗi hiệu ứng là một hàm của số khung: không có trạng thái, vẽ lại từ tham số, và hết đời thì không vẽ gì.

STARS = []                                # (x, y, bán kính, độ sáng gốc), điền ở build_background
FX_RNG = np.random.default_rng(21)
STAR_FX = [(int(FX_RNG.choice([24, 36, 48, 72, 96])), float(FX_RNG.uniform(0, 1)), int(FX_RNG.choice([36, 60, 84])))
           for _ in range(70)]            # mỗi sao: chu kỳ sáng, pha, chu kỳ cỡ (khác nhau để không lặp y hệt)
BULB_FX = [(int(FX_RNG.choice([24, 36, 48])), float(FX_RNG.uniform(0, 1))) for _ in range(len(BULBS))]


def sparkle_points(c, r, rot_deg=0.0, thin=0.16):
    """Tia sáng bốn cánh, cánh lõm và mảnh."""
    pts = []
    for i in range(8):
        a = math.radians(rot_deg + i * 45.0)
        rr = r if i % 2 == 0 else r * thin
        pts.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a)))
    return np.array(pts)


def draw_stars(d, f):
    """Sao lấp lánh: mỗi sao một chu kỳ và pha riêng; sao thấp gần chân trời nháy mạnh hơn sao trên cao."""
    mat = gk.material("fill", stroke=None, fill="#ffffff")
    for (x, y, r, base), (per, ph, per2) in zip(STARS, STAR_FX):
        amp = 0.45 * (1.0 - 0.5 * min(1.0, max(0.0, (y - 1.0) / 6.0)))
        b = 1.0 - amp + amp * math.sin(2 * math.pi * (f / per + ph))
        k = 1.0 + 0.25 * (0.5 + 0.5 * math.sin(2 * math.pi * (f / per2 + ph * 1.7)))
        if r > 0.035 and base > 0.8:                        # vài ngôi sao lớn: tia bốn cánh
            gk.stroke(d, sparkle_points((x, y), r * 2.6 * k, 0.0, 0.22), material=mat, cyclic=True, fill_color="#eef2ff",
                      fill_opacity=min(1.0, base * b))
        else:
            gk.stroke(d, gk.ellipse(x, y, r * k, n=8), material=mat, cyclic=True, fill_color="#dfe7ff",
                      fill_opacity=min(1.0, base * b))


def bulb_radius(i, f, on_frame):
    """Bán kính lõi bóng đèn i ở khung f: nảy to lúc vừa bật, rồi thở nhẹ theo chu kỳ riêng."""
    per, ph = BULB_FX[i]
    b = 0.5 + 0.5 * math.sin(2 * math.pi * (f / per + ph))
    pop = {0: 1.45, 1: 1.25, 2: 1.1}.get(f - on_frame, 1.0)
    return (0.078 + 0.026 * b) * pop


TADA = 57                                 # khung ngôi sao được gắn lên đỉnh cây
GLINTS = [  # (góc bay ra, quãng bay, cỡ, khung bắt đầu trễ, số khung sống, tốc độ xoay): cố ý không đều
    (78, 1.25, 0.20, 0, 20, 7), (128, 1.05, 0.13, 1, 16, -9), (25, 1.15, 0.16, 0, 18, 6), (158, 0.80, 0.09, 2, 14, 10),
    (52, 0.85, 0.08, 2, 13, -8), (104, 1.50, 0.11, 1, 22, 5), (-8, 0.90, 0.12, 3, 15, -6), (190, 1.00, 0.10, 3, 16, 8)]
DUST = [(float(FX_RNG.uniform(0, 360)), float(FX_RNG.uniform(0.4, 1.1)), int(FX_RNG.integers(0, 4)),
         int(FX_RNG.integers(12, 22))) for _ in range(14)]


def draw_tada(d, f):
    """Lúc gắn sao: vài vệt sáng hút vào, một khung loé, vòng sáng bung ra rồi đứt, tia sáng bay ra, xoay, nhỏ dần."""
    mat = gk.material("fill", stroke=None, fill="#ffffff")
    ink = gk.material("ink", stroke="#ffffff", fill=None)
    c = np.array(STAR_C)
    a = f - TADA
    if -3 <= a < 0:                                         # lấy đà: vệt sáng hút về tâm, càng gần càng nhanh
        u = (a + 3) / 3.0
        for ang in (35, 100, 160, 215, 290):
            dv = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
            r0, r1 = 1.5 - 0.9 * u * u, 1.15 - 0.85 * u * u
            gk.stroke(d, [c + dv * r0, c + dv * r1], radius=0.02, pressure=[0.2, 1.0], material=ink, color="#fff3c0")
    if a == 0:                                              # loé: đúng một khung
        gk.stroke(d, gk.ellipse(c[0], c[1], 0.62, n=40), material=mat, cyclic=True, fill_color="#fffbe6", fill_opacity=0.95)
        gk.stroke(d, sparkle_points(c, 1.25, 0.0, 0.10), material=mat, cyclic=True, fill_color="#ffffff")
    if 1 <= a <= 5:                                         # vòng sáng: bung nhanh rồi chậm, mảnh dần, đứt thành đoạn
        u = a / 5.0
        rad = 0.50 + 0.80 * (1 - (1 - u) ** 3)
        gaps = 4 + a
        for k in range(gaps):
            a0 = 2 * math.pi * (k / gaps) + 0.3 * a
            span = 2 * math.pi / gaps * (0.78 - 0.11 * a)
            if span <= 0.05:
                continue
            arc = [c + rad * np.array([math.cos(a0 + span * t), math.sin(a0 + span * t)]) for t in np.linspace(0, 1, 8)]
            gk.stroke(d, arc, radius=0.030 * (1 - u) + 0.006, pressure=gk.taper(8, 0.3, 0.3), material=ink, color="#ffe9a0")
    for ang, dist, size, delay, life, spin in GLINTS:       # tia sáng: bay ra có hãm, xoay, co lại tới hết
        g = a - 1 - delay
        if 0 <= g < life:
            u = g / life
            pos = c + dist * (1 - (1 - u) ** 3) * np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
            pos[1] -= 0.25 * u * u                          # rơi nhẹ
            grow = min(1.0, (g + 1) / 2.5)
            shrink = 1.0 if u < 0.45 else max(0.0, 1 - (u - 0.45) / 0.55)
            col = "#ffffff" if u < 0.3 else ("#fff0b0" if u < 0.65 else "#ffcf70")
            gk.stroke(d, sparkle_points(pos, size * grow * shrink, 20 + spin * g), material=mat, cyclic=True, fill_color=col)
    for ang, dist, delay, life in DUST:                     # bụi sáng: hạt nhỏ, rơi theo trọng lực
        g = a - 2 - delay
        if 0 <= g < life:
            u = g / life
            pos = c + dist * (1 - (1 - u) ** 2) * np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
            pos[1] -= 0.9 * u * u
            gk.stroke(d, gk.ellipse(pos[0], pos[1], 0.022 * (1 - u) + 0.004, n=8), material=mat, cyclic=True,
                      fill_color="#ffe9a0", fill_opacity=1.0 - 0.5 * u)


LAND_F = 62                                 # khung chân chạm tuyết
PUFF = [  # (bên: -1 trái, +1 phải; quãng trôi ngang; bán kính cuối; khung bắt đầu trễ; số khung sống)
    (-1, 0.55, 0.27, 0, 13), (-1, 0.90, 0.20, 1, 12), (-1, 0.32, 0.17, 1, 10),
    (1, 0.60, 0.26, 0, 13), (1, 0.95, 0.19, 1, 11), (1, 0.36, 0.16, 2, 10)]
CLUMPS = [(-1, 0.75, 0.55, 0.045), (-1, 0.45, 0.80, 0.035), (1, 0.70, 0.60, 0.045), (1, 0.42, 0.85, 0.03), (1, 1.0, 0.38, 0.03)]


def draw_puff(d, f, x):
    """Tuyết bung khi chạm đất: 2-3 khung đầu là vệt nhọn bắn sát mặt tuyết, sau đó là cụm tròn nở ra, tách rồi tan."""
    mat = gk.material("fill", stroke=None, fill="#ffffff")
    a = f - LAND_F
    if a < 0 or a > 15:
        return
    y0 = GROUND + 0.03
    if a <= 2:                                              # vệt nhọn, bám đất, bắn ra hai bên
        for side in (-1, 1):
            for k, (ln, up) in enumerate(((0.55, 0.10), (0.38, 0.20))):
                reach = (0.35 + 0.30 * a) * (1 - 0.25 * k)
                base = x + side * (0.30 + 0.10 * a)
                tri = [(base, y0), (base + side * reach * ln * 2, y0 + up * (0.6 + 0.3 * a)), (base + side * reach * 0.5, y0)]
                gk.stroke(d, gk.smooth(tri, closed=True, step=0.03), material=mat, cyclic=True, fill_color="#f2f6ff",
                          fill_opacity=0.95)
    for side, drift, rad, delay, life in PUFF:              # cụm tròn: nở có hãm, ôm mặt đất, co về tâm riêng rồi hết
        g = a - 2 - delay
        if 0 <= g < life:
            u = g / life
            e = 1 - (1 - u) ** 3
            cx = x + side * (0.40 + drift * e)
            cy = y0 + rad * 0.55 + 0.10 * e
            r = rad * (0.45 + 0.55 * e) * (1.0 if u < 0.5 else max(0.0, 1 - (u - 0.5) / 0.5) ** 0.7)
            if r > 0.01:
                gk.stroke(d, gk.ellipse(cx + side * 0.04, cy + 0.03, r * 1.18, r * 1.05, n=20), material=mat, cyclic=True,
                          fill_color="#c9d6f7", fill_opacity=0.55 * (1 - u))          # lớp sau nhạt hơn cho có khối
                gk.stroke(d, gk.ellipse(cx, cy, r, r * 0.88, n=20), material=mat, cyclic=True, fill_color="#f4f7ff",
                          fill_opacity=0.95 - 0.35 * u)
    for side, vx, vy, r in CLUMPS:                          # vài cục tuyết văng theo cung rồi rơi lại
        u = a / 11.0
        if 0 < u <= 1:
            cx = x + side * (0.35 + vx * u)
            cy = y0 + vy * 4 * u * (1 - u)
            gk.stroke(d, gk.ellipse(cx, cy, r, n=10), material=mat, cyclic=True, fill_color="#ffffff")


# ------------------------------------------------------------------ phông nền

def build_background():
    sky = gk.gp_object("sky", depth=30)
    d = gk.frame(gk.layer(sky, "sky"), 1)
    gk.gradient_rect(d, -8, -9, 8, 10, ["#4a61a8", "#2b3d7c", "#161f4d", "#0b1030"], name="skygrad")
    mat = gk.material("fill", stroke=None, fill="#ffffff")
    STARS.clear()
    for _ in range(70):                                   # sao trời: chỉ ghi vị trí, vẽ theo khung ở draw_stars
        x, y = rng.uniform(-5, 5), rng.uniform(-1.5, 9)
        r = rng.choice([0.018, 0.025, 0.04], p=[0.5, 0.35, 0.15])
        STARS.append((x, y, float(r), float(rng.uniform(0.4, 1.0))))

    moon = gk.gp_object("moon", depth=29)
    d = gk.frame(gk.layer(moon, "moon"), 1)
    mx, my = -1.50, 1.50
    gk.stroke(d, gk.ellipse(mx, my, 0.62, n=64), material=mat, cyclic=True, fill_color="#fbf3cf")
    for cx, cy, r in ((-0.17, 0.17, 0.14), (0.22, -0.22, 0.095), (0.13, 0.30, 0.06)):
        gk.stroke(d, gk.ellipse(mx + cx, my + cy, r, n=20), material=mat, cyclic=True, fill_color="#ece0b4")
    gk.glow(moon, color="#cfd8ff", size=0.9, opacity=0.55, samples=8)

    hills = gk.gp_object("hills", depth=20)
    d = gk.frame(gk.layer(hills, "hills"), 1)
    # Đỉnh đồi xa hạ xuống ngang vai ở sau lưng nhân vật: sau đầu chỉ còn trời đêm phẳng, mũ đỏ và khuôn mặt nổi lên
    # bằng sáng tối; đường đồi không còn cắt ngang tầm mắt.
    far = [(-8, -2.5), (-5, -2.3), (-3.3, -2.95), (-1.2, -3.2), (0.5, -3.0), (2.0, -2.45), (3.6, -2.0), (8, -1.7), (8, -9), (-8, -9)]
    gk.stroke(d, gk.smooth(far[:8], step=0.1).tolist() + far[8:], material=mat, cyclic=True, fill_color="#7a91cf")
    for x in np.linspace(-4.6, 4.8, 17):                  # rặng thông xa: nhạt dần về màu trời, chừa trống sau đầu nhân vật
        base = float(np.interp(x, [p[0] for p in far[:8]], [p[1] for p in far[:8]])) - 0.05
        h = float(rng.uniform(0.5, 1.0))
        x += float(rng.uniform(-0.15, 0.15))
        if -2.9 < x < 0.7:
            continue
        tri = [(x, base + h), (x + h * 0.26, base + h * 0.35), (x + h * 0.16, base + h * 0.35), (x + h * 0.36, base),
               (x - h * 0.36, base), (x - h * 0.16, base + h * 0.35), (x - h * 0.26, base + h * 0.35)]
        gk.stroke(d, tri, material=mat, cyclic=True, fill_color="#4c61a4")
    near = [(-8, -3.4), (-4.5, -3.0), (-2.5, -3.5), (-0.5, -3.9), (2.0, -3.6), (4.5, -3.1), (8, -3.5), (8, -9), (-8, -9)]
    gk.stroke(d, gk.smooth(near[:7], step=0.1).tolist() + near[7:], material=mat, cyclic=True, fill_color="#a3b5e6")

    # căn nhà nhỏ có cửa sổ sáng đèn
    hx, hy = -2.25, -3.30
    ink = gk.material("ink", stroke=char.INK, fill=None)
    def box(pts, col, line=True):
        gk.stroke(d, pts, material=mat, cyclic=True, fill_color=col)
        if line:
            gk.stroke(d, gk.resample(pts, 0.05, closed=True), radius=0.014, material=ink, cyclic=True, color="#27305c")
    box([(hx - 0.62, hy), (hx + 0.62, hy), (hx + 0.62, hy + 0.62), (hx - 0.62, hy + 0.62)], "#4a3f6a")
    box([(hx - 0.80, hy + 0.58), (hx + 0.80, hy + 0.58), (hx + 0.10, hy + 1.22), (hx - 0.10, hy + 1.22)], "#e3e9fb")
    box([(hx + 0.30, hy + 0.95), (hx + 0.48, hy + 0.80), (hx + 0.48, hy + 1.28), (hx + 0.30, hy + 1.28)], "#4a3f6a")
    box([(hx - 0.12, hy), (hx + 0.12, hy), (hx + 0.12, hy + 0.36), (hx - 0.12, hy + 0.36)], "#3a2f55")
    win = gk.gp_object("windows", depth=19)
    dw = gk.frame(gk.layer(win, "w"), 1)
    for wx in (-0.40, 0.38):
        gk.stroke(dw, gk.rect(hx + wx - 0.11, hy + 0.24, hx + wx + 0.11, hy + 0.48), material=mat, cyclic=True, fill_color="#ffd27a")
    gk.glow(win, color="#ffb648", size=0.28, opacity=0.9, samples=8)

    ground = gk.gp_object("ground", depth=10)
    d = gk.frame(gk.layer(ground, "snow"), 1)
    gk.gradient_rect(d, -8, -9.5, 8, GROUND + 0.75, ["#8f9fd6", "#b9c6ee", "#dbe4fb"], name="snowgrad")
    top = [(-8, GROUND + 0.55), (-4.5, GROUND + 0.75), (-1.5, GROUND + 0.62), (1.5, GROUND + 0.78), (4.5, GROUND + 0.60), (8, GROUND + 0.8)]
    edge = gk.smooth(top, step=0.1)
    gk.stroke(d, edge.tolist() + [(8, GROUND + 0.2), (-8, GROUND + 0.2)], material=mat, cyclic=True, fill_color="#dbe4fb")
    gk.stroke(d, edge, radius=0.03, pressure=gk.taper(len(edge), 0.3, 0.3), material=ink, color="#aebde9")
    for x0, y0, w in ((-3.4, GROUND - 1.2, 1.4), (2.6, GROUND - 2.0, 1.8), (-1.0, GROUND - 2.6, 1.1)):   # gợn tuyết
        c = gk.smooth([(x0, y0), (x0 + w * 0.5, y0 + 0.10), (x0 + w, y0)], step=0.05)
        gk.stroke(d, c, radius=0.035, pressure=gk.taper(len(c), 0.1, 0.1), material=ink, color="#a9b8e6")
    for i, (fx_, fy_) in enumerate([(-2.75, -6.9), (-2.35, -6.5), (-2.45, -6.05), (-2.05, -5.72), (-2.10, -5.38), (-1.75, -5.15)]):
        k = 1.0 - i * 0.09                                    # dấu chân nhỏ dần khi ra xa
        gk.stroke(d, gk.ellipse(fx_, fy_, 0.20 * k, 0.085 * k, n=24, rot=0.25), material=mat, cyclic=True, fill_color="#9aaade")
    return ground


def add_snow(name, depth, n, size, speed, blur=0.0, seed=1, opacity=1.0):
    """Một lớp tuyết rơi: mỗi khung một hình (vẽ từng khung để rơi mượt)."""
    r = np.random.default_rng(seed)
    ob = gk.gp_object(name, depth=depth)
    lay = gk.layer(ob, name, opacity=opacity)
    mat = gk.material("fill", stroke=None, fill="#ffffff")
    x0, y0 = r.uniform(-5, 5, n), r.uniform(0, 19, n)
    ph, sw, sz = r.uniform(0, 6.28, n), r.uniform(0.1, 0.35, n), size * r.uniform(0.6, 1.3, n)
    for f in range(1, END + 1):
        d = gk.frame(lay, f)
        t = (f - 1) / FPS
        y = 10 - ((y0 + speed * t) % 19)
        x = x0 + sw * np.sin(ph + t * 1.3) + 0.25 * t
        for i in range(n):
            gk.stroke(d, gk.ellipse(x[i], y[i], sz[i], n=10), material=mat, cyclic=True, fill_color="#f4f7ff")
    if blur:
        gk.blur(ob, blur)
    return ob


# ------------------------------------------------------------------ mô phỏng phần mềm (khăn, quả bông)

def simulate(poses, roots):
    """Đuôi khăn: chuỗi 3 đoạn (Verlet) treo ở nút khăn. Quả bông: lò xo bám đỉnh mũ. Trả về theo từng khung."""
    seg, n = 0.30, 4
    tails, poms = {}, {}
    pts = prev = None
    pom = pv = None
    for f in range(1, END + 1):
        p = poses[f]
        sk = char.anchors(p)
        g = np.array(roots[f])
        knot, tip = sk["knot"] + g, sk["tip"] + g
        if pts is None:
            pts = np.array([knot + (-0.03 * i, -seg * i) for i in range(n)])
            prev = pts.copy()
            pom, pv = tip.copy(), np.zeros(2)
        for _ in range(2):                                  # 2 bước con mỗi khung
            vel = (pts - prev) * 0.90
            prev = pts.copy()
            wind = np.array([0.004 * math.sin(f * 0.21) - 0.002, 0.0])
            pts = pts + vel + np.array([0.0, -0.016]) + wind
            pts[0] = knot
            for _ in range(8):
                for i in range(1, n):
                    dv = pts[i] - pts[i - 1]
                    L = np.linalg.norm(dv) + 1e-9
                    pts[i] = pts[i - 1] + dv / L * seg
            pts[1:, 0] = np.minimum(pts[1:, 0], knot[0] + 0.25)     # khăn không xuyên qua thân sang phải
        pv = pv * 0.78 + (tip - pom) * 0.30                 # mỗi nhịp lắc còn khoảng một nửa nhịp trước
        pom = pom + pv
        off = pom - tip
        if np.linalg.norm(off) > 0.22:                      # quả bông không rời khỏi mũ
            pom = tip + off / np.linalg.norm(off) * 0.22
        tails[f], poms[f] = pts - g, pom - g
    return tails, poms


# ------------------------------------------------------------------ dựng cảnh

def build(samples=8, only=None):
    gk.setup_scene(1080, 1920, fps=FPS, frames=(1, END), frame_width=9.0, bg="#0b1030", samples=samples)
    sc = bpy.context.scene
    cam = sc.camera
    for f in range(1, END + 1):                             # máy quay key từng khung (on ones), không xoay
        cx, cy, hgt = camera_at(f)
        cam.data.ortho_scale = hgt
        cam.location = (cx, -50.0, cy)
        cam.data.keyframe_insert("ortho_scale", frame=f)
        cam.keyframe_insert("location", frame=f)

    build_background()

    # đỉnh cú nhảy: đặt gốc nhân vật sao cho ngôi sao trên tay chạm đúng đỉnh cây
    reach = dict(R, **REACH)
    rel = char.star_rel(reach)
    apex = (STAR_C[0] - rel[0], STAR_C[1] - rel[1] - GROUND)
    print(f"đỉnh nhảy: x={apex[0]:.2f}, cao {apex[1]:.2f}")

    frames = list(range(1, END + 1))
    poses = {f: pose_at(f) for f in frames}
    roots = {f: root_at(f, apex) for f in frames}
    for f in frames:                                        # tiếp đất: chân không lún dưới mặt tuyết
        poses[f]["x"], poses[f]["y"] = roots[f]
    tails, poms = simulate(poses, roots)                    # khăn và quả bông bị kéo theo cả quãng bay của cú nhảy

    def light_w(f):
        return ease((f - 55) / 14.0)

    # ánh đèn hắt xuống tuyết
    pool = gk.gp_object("pool", depth=9)
    pl = gk.layer(pool, "pool")
    d = gk.frame(pl, 1)
    gk.radial_spot(d, TREE_X - 0.3, GROUND + 0.1, 4.2, [("#ffd28a", 0.55), ("#ffc070", 0.25), ("#ffb060", 0.0)], name="pool")
    pool.scale = (1.0, 1.0, 0.33)
    pool.location.z = (GROUND + 0.1) * (1 - 0.33)
    gk.key(pl, 1, opacity=0.0)
    gk.key(pl, 55, opacity=0.0)
    gk.key(pl, 72, opacity=1.0)

    # bóng trên tuyết
    sh = gk.gp_object("shadows", depth=8)
    sl = gk.layer(sh, "sh")
    mat = gk.material("fill", stroke=None, fill="#ffffff")

    # cây thông: thân lá đổi màu dần khi đèn sáng; bóng đèn bật từ trên xuống
    tree = gk.gp_object("tree", depth=5)
    tl, bl = gk.layer(tree, "tree"), gk.layer(tree, "bulbs")
    lights = gk.gp_object("lights", depth=4)                # phần phát sáng: bóng đèn đã bật và ngôi sao
    ll = gk.layer(lights, "glow")
    gk.glow(lights, color="#ffd27a", size=0.34, opacity=0.85, samples=12)

    girl = gk.gp_object("girl", depth=0)
    gl = gk.layer(girl, "girl")
    fg = gk.gp_object("foreground", depth=-8)               # ụ tuyết tiền cảnh, tối hơn: neo đáy khung, thêm một lớp sâu
    dfg = gk.frame(gk.layer(fg, "fg"), 1)
    back = [(-6, -6.95), (-3.2, -6.75), (-1.6, -6.95), (0.2, -6.70), (1.6, -6.62), (3.0, -6.85), (6, -6.7)]
    gk.stroke(dfg, gk.smooth(back, step=0.08).tolist() + [(6, -10), (-6, -10)], material=mat, cyclic=True,
              fill_color="#a3b0e3")
    drift = [(-6, -7.25), (-3.4, -7.10), (-2.2, -6.92), (-1.0, -7.15), (0.4, -7.42), (1.8, -7.30), (3.0, -7.02), (4.2, -7.12),
             (6, -7.4)]
    gk.stroke(dfg, gk.smooth(drift, step=0.08).tolist() + [(6, -10), (-6, -10)], material=mat, cyclic=True,
              fill_color="#8696d2")
    for line, col in ((back, "#dfe6fb"), (drift, "#c9d5f7")):
        gk.stroke(dfg, gk.smooth(line, step=0.08), radius=0.03, material=gk.material("ink", stroke="#ffffff", fill=None),
                  color=col)
    stars = gk.gp_object("stars", depth=29.5)               # sao lấp lánh, sau trăng
    stl = gk.layer(stars, "stars")
    puff = gk.gp_object("puff", depth=1)                    # tuyết bung lúc chạm đất, sau chân nhân vật
    pfl = gk.layer(puff, "puff")

    def drawing_frames():
        out = []
        for f in frames:
            fast = 44 <= f <= 66 or 98 <= f <= 112
            if fast or f % 2 == 1:
                out.append(f)
        return out

    dfs = drawing_frames() if only is None else [only]
    last_tree_w = None
    for f in dfs:
        w = light_w(f)
        L = char.Light(w)
        # cây
        if last_tree_w is None or abs(w - last_tree_w) > 1e-3:
            tree_sil = []
            draw_tree(gk.frame(tl, f), L, tree_sil)
            draw_gifts(gk.frame(tl, f), L, tree_sil)
            last_tree_w = w
        draw_bulbs(gk.frame(bl, f), f)
        dg = gk.frame(ll, f)
        for i, (x, y, k) in enumerate(BULBS):
            if f >= bulb_on_frame(i):
                gk.stroke(dg, gk.ellipse(x, y, bulb_radius(i, f, bulb_on_frame(i)), n=16), material=mat, cyclic=True,
                          fill_color=BULB_COL[i % len(BULB_COL)])
        draw_tada(dg, f)
        draw_stars(gk.frame(stl, f), f)
        draw_puff(gk.frame(pfl, f), f, roots[LAND_F][0])
        if f >= 56:                                         # ngôi sao đã gắn: nảy lên rồi yên, sáng dần
            pop = {56: 0.85, 57: 1.05, 58: 1.28, 59: 1.2, 60: 1.08}.get(f, 1.0 + 0.04 * math.sin(f * 0.5))
            pen = char.Pen(dg, L, lambda q: np.asarray(q, float), seed=f)
            char.draw_star(pen, STAR_C, 0.42 * pop, 90.0, glow=min(1.0, (f - 55) / 6.0))
        # nhân vật
        p = dict(poses[f], tail=tails[f], pom=poms[f])
        pen = char.Pen(gk.frame(gl, f), L, lambda q: np.asarray(q, float) + np.array([0.0, GROUND]), seed=f)
        pen.sil = []
        char.draw_girl(pen, p)
        # Bóng trên tuyết là hình chiếu của dáng theo từng nguồn sáng. Bóng trăng (cô bé, cây, hộp quà, cùng một hướng)
        # nhạt đi khi đèn cây lên; bóng do đèn cây đổ ra xa cây thì hiện dần. Hai bóng mờ chéo nhau chứ không xoay.
        ds = gk.frame(sl, f)
        k = 1.0 / (1.0 + 0.5 * p["y"])                      # rời đất: bóng của nhân vật nhạt bớt
        fill_geom(ds, ground_shadow(tree_sil, MOON_L), mat, "#7f8fcb", 0.62 * (1 - 0.75 * w))
        fill_geom(ds, ground_shadow(pen.sil, MOON_L), mat, "#7f8fcb", 0.62 * (1 - 0.75 * w) * k)
        if w > 0.02:
            fill_geom(ds, ground_shadow(pen.sil, WARM_L), mat, "#6f7ec4", 0.70 * w * k)
        gk.stroke(ds, gk.ellipse(TREE_X, GROUND + 0.0, 1.25, 0.17, n=48), material=mat, cyclic=True,
                  fill_color="#6f7ec4", fill_opacity=0.75)   # dưới tán cây: vệt tiếp xúc, không theo hướng đèn
        if p["y"] < 0.02:                                   # vệt tiếp xúc dưới chân: chỉ khi chân chạm đất
            for side in (-1, 1):
                gk.stroke(ds, gk.ellipse(p["x"] + side * (0.27 + p["spread"]) + 0.10, GROUND + 0.015, 0.34, 0.07, n=24),
                          material=mat, cyclic=True, fill_color="#5d6bb0", fill_opacity=0.85)

    if only is None:
        add_snow("snow_far", 15, 70, 0.022, 0.9, seed=1, opacity=0.8)
        add_snow("snow_mid", 3, 45, 0.040, 1.5, seed=2, opacity=0.95)
        add_snow("snow_near", -5, 14, 0.085, 2.4, blur=0.05, seed=3, opacity=0.85)
    else:
        for nm, dep, n, sz, sp, bl_, sd in (("snow_far", 15, 70, 0.022, 0.9, 0, 1), ("snow_mid", 3, 45, 0.040, 1.5, 0, 2),
                                            ("snow_near", -5, 14, 0.085, 2.4, 0.05, 3)):
            pass
    return sc


if __name__ == "__main__":
    if "--still" in sys.argv:
        f = int(sys.argv[sys.argv.index("--still") + 1])
        build(samples=8, only=f)
        bpy.context.scene.frame_set(f)
        print(gk.render_still(paths.out(f"xmas_{f:04d}.png"), f))
    else:
        draft = "--draft" in sys.argv                     # nửa độ phân giải, ít mẫu khử răng cưa: để soát chuyển động
        a, b = 1, END
        if "--range" in sys.argv:                         # chỉ render lại một đoạn; các khung khác giữ nguyên trên đĩa
            i = sys.argv.index("--range")
            a, b = int(sys.argv[i + 1]), int(sys.argv[i + 2])
        build(samples=2 if draft else 8)
        if draft:
            bpy.context.scene.render.resolution_percentage = 50
        name = "xmas_draft" if draft else "xmas"
        t0 = time.time()
        for f in range(a, b + 1):
            gk.render_still(paths.out(f"{name}_frames/f{f:04d}.png"), f)
        print(f"{(time.time() - t0) / (b - a + 1):.2f} giây/khung")
        if all(os.path.exists(paths.out(f"{name}_frames/f{f:04d}.png")) for f in range(1, END + 1)):
            print(gk.encode_frames(paths.out(f"{name}_frames"), paths.out(f"{name}.mp4"), FPS, 1, END))
