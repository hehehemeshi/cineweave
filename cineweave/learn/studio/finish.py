"""finish: khâu "quay phim" (satsuei) cho bản tô màu, đưa khung hình phẳng lên mức hoàn thiện của phim nhựa.

Vào: ảnh nhân vật RGBA do Grease Pencil render trên nền trong suốt, danh sách hình (anime.Art) của khung đó, máy quay.
Ra: khung RGB đã ghép với phông nền vẽ bằng mã, có ánh sáng viền, bóng mềm chồng lên bóng cel, ánh hắt của nền lên
mép nhân vật, tuyết nhiều lớp theo chiều sâu, nhoè sáng và hạt phim.

Mọi bước là hàm của (khung, dáng, hướng sáng): không có ngẫu nhiên đổi theo khung ngoài hạt phim và tuyết (tuyết
chạy theo thời gian bằng công thức, không gieo lại). Thứ tự các lớp:

    trời -> mây -> núi xa -> rừng xa -> đồi và thông giữa -> tuyết sau lưng -> NHÂN VẬT (bóng mềm, sáng viền,
    ánh hắt) -> tuyết gần -> nhoè sáng -> chỉnh màu, tối góc, hạt phim
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

FPS = 24
TONE = {"sh": 1, "hi": 2, "sh2": 3}
PXU = 230.0                                   # điểm ảnh trên một đơn vị nhân vật của "tấm phông" (phông luôn bị nhoè)
X0, X1, Y0, Y1 = -4.0, 4.0, 0.8, 9.6          # vùng thế giới mà tấm phông phủ
HORIZON = 3.62                                # tầm mắt máy quay
SUN = np.array([0.82, 0.57])                  # hướng về phía mặt trời trên mặt tranh (phải, hơi cao): nắng chiều mùa đông
_CACHE = {}


def _rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


def _mix(a, b, t):
    t = np.asarray(t, np.float32)[..., None]
    return a * (1 - t) + b * t


def _smooth(x, a, b):
    t = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fbm(shape, cell, seed, octaves=4, gain=0.5):
    """Nhiễu mượt nhiều tầng trong 0..1; cell = cỡ ô lớn nhất (điểm ảnh). Tất định theo seed."""
    h, w = shape
    out, amp, tot = np.zeros(shape, np.float32), 1.0, 0.0
    rng = np.random.default_rng(seed)
    for o in range(octaves):
        c = max(cell / (2 ** o), 2.0)
        g = rng.random((int(h / c) + 3, int(w / c) + 3), dtype=np.float32)
        z = ndi.zoom(g, (h / (g.shape[0] - 2), w / (g.shape[1] - 2)), order=3, mode="reflect")[:h, :w]
        out += amp * z
        tot += amp
        amp *= gain
    out /= tot
    return np.clip((out - 0.5) * 1.6 + 0.5, 0, 1)


def _blur(a, r):
    if r <= 0.05:
        return a
    if a.ndim == 3:
        return np.stack([ndi.gaussian_filter(a[..., i], r, mode="nearest") for i in range(a.shape[2])], axis=-1)
    return ndi.gaussian_filter(a, r, mode="nearest")


def _poly_mask(size, polys, ss=2):
    w, h = size
    im = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(im)
    for p in polys:
        d.polygon([(float(x) * ss, float(y) * ss) for x, y in p], fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255.0


# ====================================================================== phông nền vẽ bằng mã

def _wpx(x, y):
    """Toạ độ thế giới -> điểm ảnh trên tấm phông."""
    return (np.asarray(x) - X0) * PXU, (Y1 - np.asarray(y)) * PXU


def _fir(cx, base, height, rng, lean=0.0):
    """Một cây thông phủ tuyết: trả về (đa giác tán lá, đa giác mảng tuyết) theo toạ độ thế giới. Tán gồm các tầng
    cành rủ, mép dưới lởm chởm; tuyết nằm trên lưng mỗi tầng, dày hơn về phía ngược gió."""
    tiers = int(rng.integers(6, 9))
    leaf, snow = [], []
    for i in range(tiers):
        u0, u1 = i / tiers, (i + 1.35) / tiers
        yb, yt = base + height * (0.10 + 0.90 * u0), base + height * min(0.10 + 0.90 * u1, 1.0)
        w = height * 0.27 * (1 - u0) ** 0.85 * rng.uniform(0.86, 1.12) + height * 0.012
        x = cx + lean * (yb - base)
        n = int(rng.integers(5, 8))
        xs = np.linspace(-w, w, 2 * n + 1)
        low = []
        for j, xx in enumerate(xs):                       # mép dưới răng cưa, hai đầu cành chúc xuống
            droop = 0.26 * (abs(xx) / w) ** 1.6 * (yt - yb)
            tooth = (0.10 if j % 2 else -0.03) * (yt - yb) * rng.uniform(0.6, 1.4)
            low.append((x + xx, yb - droop + tooth))
        leaf.append(np.array(low + [(x + w * 0.10, yt), (x - w * 0.10, yt)]))
        # tuyết: dải bám trên lưng tầng cành, mép dưới gợn tròn
        m = 9
        t = np.linspace(-1, 1, m)
        top = np.stack([x + t * w * 0.74, yb + (yt - yb) * (0.66 - 0.44 * np.abs(t) ** 1.5)], axis=1)
        bot = np.stack([x + t[::-1] * w * 0.84,
                        yb + (yt - yb) * (0.36 - 0.34 * np.abs(t[::-1]) ** 1.5 + 0.06 * np.sin(t[::-1] * 7 + i))], axis=1)
        snow.append(np.vstack([top, bot]))
    return leaf, snow


def _ridge(x, y0, amp, seed, rough=1.0):
    rng = np.random.default_rng(seed)
    y = np.full_like(x, y0)
    for k in range(1, 6):
        y += amp / k ** rough * np.sin(x * (0.55 * 1.9 ** k) + rng.uniform(0, 6.28)) * rng.uniform(0.6, 1.0)
    return y


def paint_world():
    """Vẽ các lớp phông một lần cho cả cảnh. Mỗi lớp: dict(rgba float32 HxWx4, k = độ gần (0 = vô cực, 1 = mặt
    phẳng nhân vật), blur = độ nhoè vùng nét tính theo phần của chiều cao khung)."""
    if "world" in _CACHE:
        return _CACHE["world"]
    W, H = int((X1 - X0) * PXU), int((Y1 - Y0) * PXU)
    yy = Y1 - (np.arange(H, dtype=np.float32) + 0.5) / PXU          # y thế giới của từng hàng
    xx = X0 + (np.arange(W, dtype=np.float32) + 0.5) / PXU
    Xg, Yg = np.meshgrid(xx, yy)
    layers = []

    # ---- trời: xanh sâu ở đỉnh, nhạt dần, ấm lên gần chân trời và về phía mặt trời (bên phải)
    t = _smooth(Yg, HORIZON - 0.2, Y1 - 0.4)
    sky = _mix(_mix(_rgb("#fbe6d3"), _rgb("#bcd6f2"), _smooth(t, 0.0, 0.34)), _rgb("#6c9bd6"), _smooth(t, 0.30, 1.0))
    sun = np.exp(-(((Xg - 3.1) / 2.6) ** 2 + ((Yg - HORIZON - 0.5) / 1.5) ** 2))
    sky = _mix(sky, _rgb("#ffe9c9"), 0.55 * sun)
    # mây: nhiễu kéo dài theo chiều ngang, thưa dần lên cao; mép phía mặt trời sáng ấm, bụng mây xám xanh
    n1 = fbm((H, W), 260, 3, 5)
    n1 = ndi.zoom(fbm((H, W // 4 + 1), 120, 4, 5), (1, 4), order=1)[:H, :W] * 0.7 + n1 * 0.3      # mây dẹt, kéo ngang
    band = _smooth(Yg, HORIZON + 1.3, HORIZON + 2.2) * (1 - 0.75 * _smooth(Yg, 6.4, 8.6))
    cov = _smooth(n1 + 0.10 * band, 0.56, 0.70) * band
    lit = np.clip((n1 - np.roll(np.roll(n1, -14, axis=1), 8, axis=0)) * 7.0 + 0.62, 0, 1)   # sáng ở mép quay về mặt trời
    cloud = _mix(_rgb("#9fb6dc"), _rgb("#fff4e6"), lit)
    sky = _mix(sky, cloud, cov * 0.88)
    _CACHE["cloud"] = (cov, lit)
    layers.append(dict(name="sky", rgba=np.dstack([sky, np.ones((H, W), np.float32)]), k=0.04, blur=0.004))

    def shape_layer(polys_rgb, k, blur, tex_seed=None, tex=0.0, haze=0.0, haze_col="#c9daf0"):
        """Ghép nhiều (đa giác thế giới, màu) thành một lớp; phủ nhẹ chất cọ và sương theo chiều cao."""
        rgb = np.zeros((H, W, 3), np.float32)
        a = np.zeros((H, W), np.float32)
        for polys, col in polys_rgb:
            pp = [np.stack(_wpx(p[:, 0], p[:, 1]), axis=1) for p in polys]
            m = _poly_mask((W, H), pp, ss=2)
            c = col(Xg, Yg) if callable(col) else np.broadcast_to(_rgb(col), (H, W, 3))
            rgb = rgb * (1 - m[..., None]) + c * m[..., None]
            a = np.maximum(a, m)
        if tex_seed is not None:
            n = fbm((H, W), 26, tex_seed, 3)[..., None]
            rgb = rgb * (1 - tex + 2 * tex * n)
        if haze:
            rgb = _mix(rgb, _rgb(haze_col), haze * np.ones((H, W), np.float32))
        return dict(rgba=np.dstack([np.clip(rgb, 0, 1) * a[..., None], a]), k=k, blur=blur)       # màu đã nhân alpha

    xs = np.linspace(X0, X1, 260)
    close = lambda y: np.vstack([np.stack([xs, y], axis=1), [[X1, Y0], [X0, Y0]]])

    # ---- núi xa: hai dãy, sườn phía mặt trời hồng ấm, sườn khuất xanh tím; sương dày
    def mount(seed, y0, amp, base_col, lit_col):
        ridge = _ridge(xs, y0, amp, seed, 1.15)
        slope = np.gradient(ridge, xs)
        def col(Xw, Yw):
            s = np.interp(Xw[0], xs, slope)[None, :]
            litm = _smooth(-s, -0.25, 0.45) * _smooth(Yw, y0 - amp * 1.2, y0 + amp)     # sườn dốc xuống về bên phải: đón nắng
            litm = ndi.gaussian_filter(np.broadcast_to(litm, (H, W)).astype(np.float32), (10, 34))
            n = fbm((H, W), 60, seed + 50, 4)
            return _mix(np.broadcast_to(_rgb(base_col), (H, W, 3)), _rgb(lit_col), np.clip(litm * (0.55 + 0.7 * n), 0, 1))
        return ([close(ridge)], col)

    layers.append(dict(shape_layer([mount(21, HORIZON + 1.25, 0.42, "#a9bde2", "#f7e6e2")], 0.10, 0.006, haze=0.30), name="mount1"))
    layers.append(dict(shape_layer([mount(22, HORIZON + 0.80, 0.30, "#93aad6", "#f3dedd")], 0.16, 0.006, haze=0.18), name="mount2"))

    # ---- rừng xa: một dải thông nhỏ chồng lên nhau, chìm trong sương xanh
    rng = np.random.default_rng(31)
    leaf, snow = [], []
    hill = _ridge(xs, HORIZON + 0.16, 0.07, 33)
    for cx in np.sort(rng.uniform(X0, X1, 70)):
        h = rng.uniform(0.28, 0.62)
        lf, sn = _fir(cx, np.interp(cx, xs, hill) - 0.05, h, rng)
        leaf += lf
        snow += sn
    layers.append(dict(shape_layer([([close(hill)], "#c4d5ee"), (leaf, "#7f98bd"), (snow, "#dbe6f6")], 0.24, 0.010,
                                   tex_seed=34, tex=0.05, haze=0.22), name="forest_far"))

    # ---- đồi giữa và hàng thông giữa: tán xanh thẫm, tuyết trên cành sáng ấm ở phía nắng, xanh ở phía khuất
    rng = np.random.default_rng(41)
    hill2 = _ridge(xs, HORIZON - 0.04, 0.10, 43)
    leaf, snow = [], []
    for cx in (-3.3, -2.45, -1.78, -1.22, 0.72, 1.36, 2.05, 2.8, 3.5, -0.62):
        h = rng.uniform(1.05, 1.9) * (0.72 if cx == -0.62 else 1.0)
        lf, sn = _fir(cx + rng.uniform(-0.1, 0.1), np.interp(cx, xs, hill2) - 0.10, h, rng, lean=rng.uniform(-0.02, 0.02))
        leaf += lf
        snow += sn

    def leaf_col(Xw, Yw):
        n = fbm((H, W), 18, 44, 3)
        side = _smooth(fbm((H, W), 90, 48, 2), 0.3, 0.7)
        return _mix(np.broadcast_to(_rgb("#24405a"), (H, W, 3)), _rgb("#4f7286"), np.clip(0.6 * n + 0.4 * side, 0, 1))

    def snow_col(Xw, Yw):
        n = fbm((H, W), 40, 45, 3)
        side = fbm((H, W), 120, 46, 2)
        return _mix(np.broadcast_to(_rgb("#b7cbea"), (H, W, 3)), _rgb("#fff7ee"), np.clip(0.25 + 0.9 * side + 0.25 * n - 0.2, 0, 1))

    def hill_col(Xw, Yw):
        n = fbm((H, W), 150, 47, 3)
        return _mix(np.broadcast_to(_rgb("#c9d9f1"), (H, W, 3)), _rgb("#f4f1f2"), np.clip(n * 1.2 - 0.1, 0, 1))

    layers.append(dict(shape_layer([([close(hill2)], hill_col), (leaf, leaf_col), (snow, snow_col)], 0.42, 0.012,
                                   haze=0.10), name="trees_mid"))

    # ---- mặt tuyết gần: gò tuyết lượn, bóng xanh tím đổ dài về bên trái, vệt nắng ấm
    g1 = _ridge(xs, HORIZON - 0.42, 0.09, 51, 1.4)

    def ground_col(Xw, Yw):
        n = fbm((H, W), 220, 52, 4)
        streak = ndi.zoom(fbm((H // 6 + 1, W), 260, 53, 3), (6, 1), order=1)[:H, :W]
        depth = _smooth(Yw, Y0, HORIZON - 0.3)
        lit = np.clip(0.30 + 0.9 * streak + 0.3 * n - 0.25 + 0.25 * depth, 0, 1)
        c = _mix(np.broadcast_to(_rgb("#a9bde8"), (H, W, 3)), _rgb("#fdf6ee"), _smooth(lit, 0.42, 0.74))
        return _mix(c, _rgb("#8fa6dc"), 0.55 * (1 - depth) ** 1.3)               # gần máy quay: tối và lạnh hơn
    layers.append(dict(shape_layer([([close(g1)], ground_col)], 0.78, 0.007), name="ground"))
    _CACHE["world"] = layers
    return layers


LAMPS = ((-1.42, 4.95, 0.150), (-0.86, 4.72, 0.125), (-0.50, 4.22, 0.075), (-0.16, 4.02, 0.050), (1.22, 4.16, 0.070),
         (1.56, 4.86, 0.140), (2.10, 5.05, 0.160), (0.62, 3.98, 0.045))       # đèn đường: (x, y, bán kính đốm sáng) thế giới
GARLANDS = (((-1.42, 4.95), (-0.86, 4.72), 9), ((-0.86, 4.72), (-0.50, 4.22), 7), ((1.22, 4.16), (1.56, 4.86), 7),
            ((1.56, 4.86), (2.10, 5.05), 8))                                 # dây đèn nhỏ chùng giữa hai cột


def paint_world_dusk():
    """Phông chiều tối: cùng núi, rừng, thông và mặt tuyết của phông ngày, phối lại theo trời chạng vạng (bóng xanh tím,
    chân trời còn ráng cam), thêm đèn đường và dây đèn ấm là các đốm sáng ngoài vùng nét, và vũng sáng ấm trên tuyết."""
    if "world_dusk" in _CACHE:
        return _CACHE["world_dusk"]
    day = paint_world()
    W, H = int((X1 - X0) * PXU), int((Y1 - Y0) * PXU)
    yy = Y1 - (np.arange(H, dtype=np.float32) + 0.5) / PXU
    xx = X0 + (np.arange(W, dtype=np.float32) + 0.5) / PXU
    Xg, Yg = np.meshgrid(xx, yy)
    one = np.ones((H, W), np.float32)
    layers = []
    # ---- trời: chàm sâu ở đỉnh, tím ở giữa, ráng cam hồng sát chân trời, đậm hơn về bên phải (mặt trời vừa lặn)
    t = _smooth(Yg, HORIZON - 0.2, Y1 - 0.4)
    sky = _mix(_mix(_rgb("#f0a47c"), _rgb("#8468ac"), _smooth(t, 0.0, 0.22)), _rgb("#1f2a62"), _smooth(t, 0.14, 0.66))
    glow = np.exp(-(((Xg - 2.4) / 3.0) ** 2 + ((Yg - HORIZON - 0.2) / 1.0) ** 2))
    sky = _mix(sky, _rgb("#ffc08a"), 0.60 * glow)
    cov, lit = _CACHE["cloud"]
    under = _smooth(Yg, 8.4, HORIZON + 0.9)                               # mây thấp còn hứng ráng chiều ở bụng
    cloud = _mix(np.broadcast_to(_rgb("#353a78"), (H, W, 3)), _rgb("#f29a8c"), np.clip(lit * under * 1.1, 0, 1))
    sky = _mix(sky, cloud, cov * 0.85)
    layers.append(dict(name="sky", rgba=np.dstack([sky, one]), k=0.04, blur=0.004))
    grade = dict(mount1=((0.46, 0.44, 0.70), 1.30, 0.34, "#9a78ae"), mount2=((0.38, 0.38, 0.66), 1.35, 0.24, "#8a70ac"),
                 forest_far=((0.30, 0.33, 0.60), 1.40, 0.20, "#6f68a6"), trees_mid=((0.25, 0.29, 0.52), 1.45, 0.08, "#5d5f9c"),
                 ground=((0.40, 0.45, 0.80), 1.30, 0.0, "#5d5f9c"))

    def disc(x, y, r, edge=0.012):
        d = np.sqrt((Xg - x) ** 2 + (Yg - y) ** 2)
        m = 1 - _smooth(d, r - edge, r + edge)
        return m * (0.72 + 0.28 * _smooth(d, r * 0.55, r))                # đốm sáng ngoài vùng nét: mép sáng hơn lòng

    for L in day[1:]:
        a = L["rgba"][..., 3:4]
        rgb = np.clip(L["rgba"][..., :3] / np.maximum(a, 1e-4), 0, 1)
        tint, gam, haze, hcol = grade[L["name"]]
        g = rgb ** gam * np.asarray(tint, np.float32)
        if haze:
            g = _mix(g, _rgb(hcol), haze * one)
        if L["name"] == "trees_mid":                                      # tuyết trên cành phía có đèn bắt sáng ấm
            lum = rgb @ np.array([0.30, 0.59, 0.11], np.float32)
            near = sum(np.exp(-(((Xg - x) / 0.75) ** 2 + ((Yg - y + 0.25) / 0.9) ** 2)) for x, y, r in LAMPS)
            g = g + (_smooth(lum, 0.55, 0.9) * np.clip(near, 0, 1))[..., None] * _rgb("#ffb070") * 0.55
        if L["name"] == "ground":                                         # vũng sáng ấm dưới chân đèn và ánh đèn từ bên phải
            pool = sum(np.exp(-(((Xg - x) / (0.30 + 2.0 * r)) ** 2 + ((Yg - (HORIZON - 0.60)) / 0.11) ** 2)) * (0.35 + 3.0 * r)
                       for x, y, r in LAMPS)
            key = np.exp(-(((Xg - 2.6) / 2.2) ** 2 + ((Yg - 2.3) / 1.2) ** 2))
            g = g + np.clip(pool, 0, 1.0)[..., None] * _rgb("#ffa860") * 0.30 + key[..., None] * _rgb("#ffb070") * 0.30
        layers.append(dict(name=L["name"], rgba=np.dstack([np.clip(g, 0, 1) * a, a[..., 0]]), k=L["k"], blur=L["blur"]))
        if L["name"] == "trees_mid":                                      # đèn, đứng ngang hàng thông giữa: quầng là lớp CỘNG sáng,
            halo = np.zeros((H, W, 3), np.float32)                        # lõi đèn là lớp che (cộng sáng thì lõi cháy trắng trên trời tím)
            core = np.zeros((H, W, 3), np.float32)
            ca = np.zeros((H, W), np.float32)

            def put(m, col, a):
                nonlocal core, ca
                m = m * a
                core = core * (1 - m[..., None]) + _rgb(col) * m[..., None]
                ca = ca * (1 - m) + m

            for x, y, r in LAMPS:
                d2 = ((Xg - x) ** 2 + (Yg - y) ** 2)
                halo += np.exp(-d2 / (2 * (3.0 * r) ** 2))[..., None] * _rgb("#ff8a3c") * 0.30
                put(disc(x, y, r), "#ffdc9c", 0.94)
            cols = ("#ffd596", "#ff9c66", "#ffe6b4", "#ffb060")
            i = 0
            for (x0, y0), (x1, y1), n in GARLANDS:
                for u in np.linspace(0, 1, n + 2)[1:-1]:
                    x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u - 0.16 * math.sin(math.pi * u)
                    put(disc(x, y, 0.030 + 0.006 * (i % 3), 0.008), cols[i % 4], 0.88)
                    halo += np.exp(-((Xg - x) ** 2 + (Yg - y) ** 2) / (2 * 0.07 ** 2))[..., None] * _rgb("#ff8a3c") * 0.10
                    i += 1
            layers.append(dict(name="lamp_halo", rgba=np.clip(halo, 0, 1), add=True, k=0.45, blur=0.0018))
            layers.append(dict(name="lamps", rgba=np.dstack([core, ca]), k=0.45, blur=0.0018))
    _CACHE["world_dusk"] = layers
    return layers


NEAR_LAMP = dict(pos=(-0.60, 6.26, 0.95), glass=(0.060, 0.085))      # đèn lồng treo gần máy quay, góc trên bên trái khung


def paint_near_lamp():
    """Đèn lồng treo ở góc trên bên trái, gần máy quay hơn nhân vật: NGUỒN SÁNG CHÍNH nhìn thấy được của cảnh chiều tối.
    Hai lớp: quầng (cộng sáng) và thân đèn (che)."""
    if "near_lamp" in _CACHE:
        return _CACHE["near_lamp"]
    W, H = int((X1 - X0) * PXU), int((Y1 - Y0) * PXU)
    yy = Y1 - (np.arange(H, dtype=np.float32) + 0.5) / PXU
    xx = X0 + (np.arange(W, dtype=np.float32) + 0.5) / PXU
    Xg, Yg = np.meshgrid(xx, yy)
    lx, ly, _ = NEAR_LAMP["pos"]
    gw, gh = NEAR_LAMP["glass"]
    d2 = (Xg - lx) ** 2 + (Yg - ly) ** 2
    halo = (np.exp(-d2 / (2 * 0.13 ** 2)) * 0.95 + np.exp(-d2 / (2 * 0.42 ** 2)) * 0.36 + np.exp(-d2 / (2 * 1.2 ** 2)) * 0.12)
    halo = halo[..., None] * _rgb("#ff9a4c")
    S = 3
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    big = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    px = lambda x, y: ((x - X0) * PXU * S, (Y1 - y) * PXU * S)
    dark = (24, 24, 46, 255)
    # tay treo cong từ mép trái vào, móc, nắp, khung và đế đèn
    arm = [px(lx - 1.2 + 1.2 * u, ly + gh + 0.20 + 0.16 * math.sin(math.pi * u * 0.5)) for u in np.linspace(0, 1, 24)]
    d.line(arm, fill=dark, width=int(0.026 * PXU * S))
    d.line([px(lx, ly + gh + 0.36), px(lx, ly + gh + 0.05)], fill=dark, width=int(0.012 * PXU * S))
    d.polygon([px(lx - gw * 1.55, ly + gh), px(lx + gw * 1.55, ly + gh), px(lx + gw * 0.5, ly + gh + 0.075),
               px(lx - gw * 0.5, ly + gh + 0.075)], fill=dark)
    d.polygon([px(lx - gw * 0.80, ly - gh), px(lx + gw * 0.80, ly - gh), px(lx + gw * 0.55, ly - gh - 0.035),
               px(lx - gw * 0.55, ly - gh - 0.035)], fill=dark)
    d.polygon([px(lx - gw * 1.25, ly + gh), px(lx + gw * 1.25, ly + gh), px(lx + gw * 0.80, ly - gh), px(lx - gw * 0.80, ly - gh)],
              fill=(255, 236, 190, 255))
    for sx in (-1, 0, 1):                                              # ba nan khung
        d.line([px(lx + sx * gw * 1.25, ly + gh), px(lx + sx * gw * 0.80, ly - gh)], fill=dark, width=int(0.009 * PXU * S))
    im = big.resize((W, H), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255.0
    rgb = a[..., :3]
    glass = (rgb[..., 0] > 0.6).astype(np.float32)
    core = np.exp(-(((Xg - lx) / (gw * 0.9)) ** 2 + ((Yg - ly) / (gh * 0.9)) ** 2))
    rgb = rgb * (1 - glass[..., None]) + _mix(_rgb("#ffd88f"), _rgb("#fffdf2"), np.clip(core * 1.7, 0, 1)) * glass[..., None]
    layers = [dict(name="near_halo", rgba=np.clip(halo, 0, 1), add=True, k=1.0, blur=0.0015),
              dict(name="near_lamp", rgba=np.dstack([rgb * a[..., 3:4], a[..., 3]]), k=1.0, blur=0.0012)]
    _CACHE["near_lamp"] = layers
    return layers


def _view(rgba, k, cam, cam0, res):
    """Cắt một lớp phông theo máy quay. k nhỏ = ở xa: dịch và phóng ít hơn mặt phẳng nhân vật (thị sai)."""
    W, Hh = res
    cx = cam0[0] + (cam[0] - cam0[0]) * k
    cy = cam0[1] + (cam[1] - cam0[1]) * k
    w = cam0[2] * (cam[2] / cam0[2]) ** k
    sc = W / w
    a = PXU / sc
    coef = (a, 0, (cx - W / (2 * sc) - X0) * PXU, 0, a, (Y1 - cy - Hh / (2 * sc)) * PXU)
    key = id(rgba)
    if key not in _CACHE:                              # lớp cộng sáng chỉ có RGB (PIL nhân alpha trước khi nội suy ảnh RGBA)
        _CACHE[key] = Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA" if rgba.shape[2] == 4 else "RGB")
    out = _CACHE[key].transform((W, Hh), Image.AFFINE, coef, resample=Image.BICUBIC)
    return np.asarray(out, np.float32) / 255.0


def background(cam, cam0, res, world="day"):
    """Phông nền đã ghép cho một khung (RGB float 0..1). world: 'day' (ngày tuyết) hoặc 'dusk' (chiều tối đèn ấm)."""
    H = res[1]
    out = np.zeros((res[1], res[0], 3), np.float32)
    layers = paint_world() if world == "day" else paint_world_dusk()
    if world == "dusk_lamp":
        layers = list(layers) + paint_near_lamp()
    for L in layers:
        v = _view(L["rgba"], L["k"], cam, cam0, res)
        v = _blur(v, L["blur"] * H)
        if L.get("add"):
            out = out + v[..., :3]
            continue
        out = out * (1 - v[..., 3:4]) + v[..., :3]                    # các lớp lưu màu đã nhân alpha
    return np.clip(out, 0, 1)


# ====================================================================== mặt nạ chất liệu từ danh sách hình

def mattes(art, cam, res):
    """Bản đồ chất liệu của khung: với mỗi điểm ảnh, khoá màu của mảng nằm trên cùng (skin, hair, coat, ...) và tông
    (0 nền, 1 bóng, 2 sáng). Vẽ lại danh sách hình bằng PIL theo đúng thứ tự che nhau."""
    W, Hh = res
    sc = W / cam[2]
    keys = []
    im = Image.new("L", (W, Hh), 0)
    tone = Image.new("L", (W, Hh), 0)
    d, dt = ImageDraw.Draw(im), ImageDraw.Draw(tone)
    for it in art.items:
        if it["k"] not in ("fill", "shade") or it["col"] == "blush":
            continue
        if it["col"] not in keys:
            keys.append(it["col"])
        p = np.asarray(it["pts"], float)
        xy = list(zip(((p[:, 0] - cam[0]) * sc + W / 2).tolist(), (Hh / 2 - (p[:, 1] - cam[1]) * sc).tolist()))
        if len(xy) < 3:
            continue
        d.polygon(xy, fill=keys.index(it["col"]) + 1)
        dt.polygon(xy, fill=0 if it["k"] == "fill" else TONE[it["tone"]])
    idm, tn = np.asarray(im), np.asarray(tone)
    return {k: (idm == i + 1) for i, k in enumerate(keys)}, tn


def order_map(art, cam, res):
    """Với mỗi điểm ảnh: số thứ tự vẽ (từ 1) của mảng tô nằm trên cùng. Mảng vẽ sau che mảng vẽ trước, nên số lớn hơn
    nghĩa là nằm gần người xem hơn."""
    W, Hh = res
    sc = W / cam[2]
    im = Image.new("I", (W, Hh), 0)
    d = ImageDraw.Draw(im)
    n = 0
    for it in art.items:
        if it["k"] != "fill" or it["col"] == "blush":
            continue
        p = np.asarray(it["pts"], float)
        if len(p) < 3:
            continue
        n += 1
        d.polygon(list(zip(((p[:, 0] - cam[0]) * sc + W / 2).tolist(), (Hh / 2 - (p[:, 1] - cam[1]) * sc).tolist())), fill=n)
    return np.asarray(im, np.int32)


def _shift(a, dx, dy):
    """a dịch đi (dx, dy) điểm ảnh (x sang phải, y xuống dưới), nội suy tuyến tính, ngoài biên = 0."""
    return ndi.shift(a, (dy, dx), order=1, mode="constant", cval=0.0)


def _screen(a, b):
    return 1 - (1 - a) * (1 - b)


# ====================================================================== tuyết theo chiều sâu

def _snow_layer(f, res, cam, n, size, speed, seed, blur, k):
    """Một lớp bông tuyết (ảnh xám 0..1). Vị trí là hàm của thời gian, lặp vòng trong vùng thế giới cố định."""
    W, Hh = res
    rng = np.random.default_rng(seed)
    bx0, by0, bw, bh = -2.6, 1.4, 5.2, 7.0
    bx, by = rng.uniform(0, bw, n), rng.uniform(0, bh, n)
    sp = rng.uniform(0.75, 1.25, n) * speed
    ph = rng.uniform(0, 2 * math.pi, n)
    sz = rng.uniform(0.55, 1.35, n) * size
    tw = rng.uniform(0.55, 1.0, n)
    t = f / FPS
    x = bx0 + (bx - sp * 0.60 * t + 0.06 * np.sin(1.7 * t + ph)) % bw
    y = by0 + (by - sp * t + 0.02 * np.sin(2.3 * t + ph * 1.7)) % bh
    sc = W / cam[2]
    ss = 2
    im = Image.new("L", (W * ss, Hh * ss), 0)
    d = ImageDraw.Draw(im)
    X = ((x - cam[0]) * sc * (0.6 + 0.4 * k) + W / 2) * ss
    Y = (Hh / 2 - (y - cam[1]) * sc * (0.6 + 0.4 * k)) * ss
    R = sz * sc * ss
    for xi, yi, ri, ti in zip(X, Y, R, tw):
        if -ri < xi < W * ss + ri and -ri < yi < Hh * ss + ri:
            d.ellipse([xi - ri, yi - ri * 1.08, xi + ri, yi + ri * 1.08], fill=int(255 * ti))
    a = np.asarray(im.resize((W, Hh), Image.LANCZOS), np.float32) / 255.0
    return _blur(a, blur * Hh)


# ====================================================================== ghép khung

DEFAULT = dict(rim=0.80, rim_w=0.0036, soft=0.20, wrap=0.10, diffusion=0.09, bloom=0.30, grain=0.0035, vignette=0.14,
               hair_glow=0.20, blush=0.55, grade=1.0,
               hair_grad=0.30, ambient=0.14, glow=0.8)
DEFAULT.update(cast=0.0, deep=0.0, wrap_lit=0.0, pal=None)
# Màu của ánh sáng trong cảnh (mặc định: ngày tuyết). Một cảnh khác thay các màu này, không sửa các bước ghép.
DEFAULT.update(world="day", soft_col="#8f9bd6", warm_col="#ffe2b8", warm=0.35, rim_col="#fff3dc", hair_glow_col="#ffc7ad",
               hair_cool="#c9bfe0", hair_warm="#ffd9b0", snow_far="#ffffff", snow_near="#f4f8ff", snow_gain=1.0,
               key_wash=0.0, key_col="#ffb877")
# Chiều tối dưới đèn ấm: đèn chính màu cam ở phía nguồn sáng của hình vẽ, bóng xanh tím, viền sáng cam, tuyết bắt ánh đèn.
DUSK = dict(world="dusk", soft_col="#6a70c4", soft=0.26, warm_col="#ffb26a", warm=0.45, rim_col="#ffc98a", rim=0.55,
            hair_glow_col="#ffb48c", hair_cool="#a9a4e0", hair_warm="#ffc890", snow_far="#c8cdf6", snow_near="#ffe3bd",
            snow_gain=0.80, ambient=0.08, key_wash=0.30, key_col="#ffad66", bloom=0.60, vignette=0.24, glow=0.9)
DEFAULT.update(lamp=None, rims=None, edge=0.0, lift=0.0, lift_col="#b7a6e8")
# Chiều tối, ĐÈN LỒNG GẦN bên trái là đèn chính (nhìn thấy trong khung): sáng giảm theo khoảng cách tới đèn, bóng đổ về
# bên phải và xuống dưới; các đèn đường sau lưng chỉ cho một viền sáng mảnh ở mép phải.
DUSK_LAMP = dict(DUSK, world="dusk_lamp", key_wash=0.0, warm=0.0, rim=0.0, soft=0.22,
                 lamp=dict(pos=NEAR_LAMP["pos"], d0=1.75, power=1.55, floor=0.16, gain=0.86, col="#ffb469"),
                 rims=(((-0.74, 0.67), 0.55, "#ffd9a6", 0.0026),), edge=0.6,     # CHỈ mép quay về đèn lồng: viền sáng cả phía khuất đọc thành viền hình cắt
                 cast_edge=(1.5, 1.8), cast_soft=0.8)
# Chiều tối, NGƯỢC SÁNG: không có đèn nào phía trước, nhân vật nằm trong ánh trời; đèn sau lưng bên phải cho mảng sáng
# hẹp ở mép phải, đèn bên trái cho viền mảnh. Không đổ bóng thêm ở khâu ghép (bóng rơi về phía máy quay).
DUSK_BACK = dict(DUSK, key_wash=0.0, warm=0.25, rim=0.0, soft=0.16, cast=0.0, wrap=0.22, wrap_lit=0.0,
                 rims=(((0.93, 0.36), 0.85, "#ffb46c", 0.0042), ((-0.92, 0.38), 0.55, "#ffc890", 0.0030)), edge=0.6,
                 lift=0.34)
# Bộ màu ngược sáng: phần bóng là tông chính của hình (ánh trời tím + tuyết hắt), sáng hơn bóng của cảnh có đèn chính
DUSK_BACK_SET = dict(lit=(1.0, 0.80, 0.58), shade=(0.64, 0.62, 0.86), line=(0.56, 0.52, 0.76),
                     lit_keys=dict(white=(0.98, 0.93, 0.86), teeth=(0.98, 0.93, 0.86), iris=(1.0, 0.90, 0.78), skin=(1.0, 0.86, 0.70)),
                     shade_keys=dict(skin=(0.78, 0.69, 0.82), blush=(0.84, 0.70, 0.80), scarf=(0.74, 0.80, 0.88),
                                     mitt=(0.74, 0.80, 0.88), white=(0.78, 0.78, 0.94), trim=(0.74, 0.73, 0.92),
                                     mouth=(0.78, 0.66, 0.78), tongue=(0.82, 0.70, 0.82), coat=(0.66, 0.60, 0.84)),
                     keep=("glint", "iris_glow"))
# Bộ màu theo cảnh (không phủ một lớp màu lên cả khung): phần sáng nhân màu đèn, phần bóng đổi sang xanh tím và tối hơn.
DUSK_SET = dict(lit=(0.97, 0.84, 0.69), shade=(0.56, 0.56, 0.82), line=(0.60, 0.56, 0.80),
                # viền lông trắng nhân màu đèn thì ra đúng màu da: cổ găng đọc thành cổ tay trần. Giữ nó gần trắng.
                lit_keys=dict(white=(0.98, 0.93, 0.86), teeth=(0.98, 0.93, 0.86), iris=(1.0, 0.90, 0.78), skin=(0.99, 0.89, 0.79),
                              trim=(0.99, 0.95, 0.92)),
                # bóng trên da giữ sắc hồng (xanh tím đậm trên mặt đọc thành vết bầm); bóng của vải xanh vẫn là xanh
                shade_keys=dict(skin=(0.72, 0.64, 0.78), blush=(0.80, 0.66, 0.76), scarf=(0.70, 0.76, 0.82),
                                mitt=(0.70, 0.76, 0.82), white=(0.72, 0.72, 0.90), trim=(0.68, 0.67, 0.88),
                                mouth=(0.74, 0.62, 0.74), tongue=(0.78, 0.66, 0.78),
                                # bóng của tóc nâu: giữ ấm và sáng hơn mặc định. Nhân màu bóng chung thì ra gần đen, là tông tối
                                # nhất cả khung, và một mảng bóng khối lớn trên tóc thành cái lỗ đen.
                                hair=(0.80, 0.70, 0.84)),
                keep=("glint", "iris_glow"))


def scene_palette(pal, st):
    """Bộ màu theo cảnh từ bảng màu gốc (màu dưới ánh trắng). Mục là danh sách [nền, bóng, sáng, bóng sâu]: nền và sáng
    nhân màu đèn; bóng lấy giữa màu nền và màu bóng gốc rồi nhân màu bóng của cảnh. Mục là một màu (nét, gân, mi...):
    nhân màu nét của cảnh. Bảng gốc không bị sửa."""
    hx = lambda h: np.array([int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], float)
    to = lambda v: "#" + "".join(f"{int(round(min(max(c, 0), 255))):02x}" for c in v)
    lit, shade, line = (np.asarray(st[k], float) for k in ("lit", "shade", "line"))
    out = {}
    for k, v in pal.items():
        if k in st.get("keep", ()):
            out[k] = v
        elif isinstance(v, str):
            out[k] = to(hx(v) * (lit if k in ("scarf_stripe", "hair_glow", "teeth") else line))
        else:
            lk = np.asarray(st.get("lit_keys", {}).get(k, lit), float)
            sk = np.asarray(st.get("shade_keys", {}).get(k, shade), float)
            new = [to(hx(v[0]) * lk)]
            if len(v) > 1:
                new.append(to((hx(v[0]) * 0.45 + hx(v[1]) * 0.55) * sk))
            if len(v) > 2:
                new.append(to(hx(v[2]) * lk * 1.03))
            if len(v) > 3:
                new.append(to(hx(v[3]) * sk * 0.88))
            out[k] = new
    return out
# Các bước thêm của bản hoàn thiện (lớp 'refine'): bóng đổ của chất liệu nằm trên lên chất liệu nằm dưới (tóc lên mặt và
# khăn, khăn lên áo, mặt lên khăn, găng và viền lông lên áo), một tầng bóng sâu hẹp sát mép vật che, ánh hắt của nền chỉ
# còn ở phía đón nắng (hết viền nhạt quanh cả người như hình dán). pal = bảng màu, để bóng thêm đúng màu bóng của hồ sơ.
REFINE = dict(cast=1.0, deep=0.45, wrap_lit=1.0, rim=0.70)
# (chất liệu đổ bóng, chất liệu nhận bóng, khoảng đổ theo chiều cao khung). Tóc KHÔNG đổ thêm lên da: bóng tóc mái trên
# trán và bóng cằm trên cổ đã được dựng trong hình vẽ, đổ thêm lần nữa sinh ra các vệt mảnh cạnh bóng cũ.
CAST = ((("hair", "hair_glow"), ("coat", "scarf", "mitt", "trim"), 0.0125),
        (("scarf", "scarf_stripe"), ("coat", "mitt", "trim"), 0.0105),
        (("skin",), ("scarf", "coat"), 0.0070), (("mitt",), ("coat", "trim"), 0.0075), (("trim",), ("mitt", "coat"), 0.0045))
SHADOW_TINT = dict(skin="#f1c2b4", coat="#c56a7c", scarf="#a7c4d8", mitt="#a7c4d8", trim="#d9d0e6", hair="#a995b8")


def composite(ch_rgba, art, cam, f, cam0=None, light2=None, opts=None):
    """Ghép một khung. ch_rgba: ảnh nhân vật uint8 HxWx4 (alpha thẳng) do Grease Pencil render với nền trong suốt.
    Trả về ảnh uint8 HxWx3."""
    o = dict(DEFAULT, **(opts or {}))
    ch = np.asarray(ch_rgba, np.float32) / 255.0
    Hh, W = ch.shape[:2]
    res = (W, Hh)
    cam0 = cam0 or cam
    A = ch[..., 3]
    C = ch[..., :3].copy()
    L = np.asarray(light2 if light2 is not None else art.light2, float)
    L = L / (np.linalg.norm(L) + 1e-9)
    Lp = np.array([L[0], -L[1]])                                   # trong ảnh trục y hướng xuống
    M, tone = mattes(art, cam, res)
    get = lambda k: M.get(k, np.zeros((Hh, W), bool)).astype(np.float32)

    bg = background(cam, cam0, res, o["world"])

    # ---- 1. má hồng mềm: vệt má vẽ cứng được thay bằng vệt nhoè (mảng 'blush' không vẽ ở bản phim)
    skin = get("skin")
    cheeks = [it["pts"] for it in art.items if it["k"] == "fill" and it["col"] == "blush"]
    if cheeks:
        sc = W / cam[2]
        bm = Image.new("L", (W, Hh), 0)
        d = ImageDraw.Draw(bm)
        for p in cheeks:
            p = np.asarray(p, float)
            d.polygon(list(zip(((p[:, 0] - cam[0]) * sc + W / 2).tolist(), (Hh / 2 - (p[:, 1] - cam[1]) * sc).tolist())), fill=255)
        b = _blur(np.asarray(bm, np.float32) / 255.0, 0.0065 * Hh) * _blur(skin, 1.2)
        C = _mix(C, C * _rgb("#ffb0a6") * 1.0 + 0.0, np.clip(b * 1.5, 0, 1) * o["blush"])

    # ---- 2. tóc sát mặt ngả màu da (tóc mái trông mỏng, trong), tóc xa mặt giữ nguyên
    hair = get("hair")
    if o["hair_glow"] and hair.any() and skin.any():
        near = _blur(skin, 0.016 * Hh)
        g = np.clip(near * 2.2, 0, 1) * hair * (tone != 1)
        C = _mix(C, _screen(C, _rgb(o["hair_glow_col"]) * 0.55), g * o["hair_glow"] * 2.0)

    # ---- 2b. tóc: sáng hơn một chút ở đỉnh đầu, sẫm và lạnh dần về ngọn (khối tóc dài không còn là một mảng phẳng)
    hair_all = np.clip(hair + get("hair_glow"), 0, 1)
    if o["hair_grad"] and hair_all.any():
        rows = np.where(hair_all.any(axis=1))[0]
        t = np.clip((np.arange(Hh, dtype=np.float32)[:, None] - rows[0]) / max(rows[-1] - rows[0], 1), 0, 1)
        C = _mix(C, C * _rgb(o["hair_cool"]), hair_all * _smooth(t, 0.30, 1.0) * o["hair_grad"])
        C = _mix(C, _screen(C, _rgb(o["hair_warm"]) * 0.22), hair_all * (1 - _smooth(t, 0.0, 0.30)) * o["hair_grad"])

    # ---- 2c. nhân vật nhận màu của không khí quanh nó: nhân nhẹ với màu trung bình của phông
    if o["ambient"]:
        amb = bg.reshape(-1, 3).mean(axis=0)
        amb = amb / amb.max()
        C = _mix(C, C * amb, np.full((Hh, W), o["ambient"], np.float32))

    # ---- 2d. bản hoàn thiện: bóng đổ thêm ở khâu ghép, mép cứng như bóng cel vẽ tay. Một chất liệu chỉ đổ bóng lên
    #          chất liệu KHÁC nằm SAU nó (thứ tự vẽ), nên tóc sau gáy không đổ bóng lên cổ hay khăn che nó.
    if o["cast"]:
        ordm = order_map(art, cam, res)
        pal = o["pal"] or {}

        def ratio(k, power=1.0):
            v = pal.get(k)
            if isinstance(v, (list, tuple)) and len(v) > 1:
                return (_rgb(v[1]) / np.maximum(_rgb(v[0]), 1e-3)) ** power
            return _rgb(SHADOW_TINT.get(k, "#b8a8c8")) ** power

        for src, onto, dist in CAST:
            cm = np.clip(sum(get(k) for k in src), 0, 1) > 0.5
            if not cm.any():
                continue
            for frac, deep in ((1.0, False), (0.28, True)):
                if deep and not o["deep"]:
                    continue
                d = dist * Hh * frac
                sh = ndi.shift(np.where(cm, ordm, 0), (Lp[1] * -d, Lp[0] * -d), order=0, mode="constant", cval=0)
                # mép bóng đổ: nhoè rồi kéo tương phản vừa phải. Kéo mạnh (x4) trả lại mép bậc thang của mặt nạ dịch theo điểm ảnh.
                es = o.get("cast_edge", (0.8, 4.0))
                m = _blur(((sh > ordm) & ~cm).astype(np.float32), es[0])
                m = np.clip((m - 0.5) * es[1] + 0.5, 0, 1)
                for k in onto:
                    w = m * get(k)
                    if not w.any():
                        continue
                    if o.get("cast_soft"):
                        # Mặt nạ chất liệu và tông là nhị phân theo điểm ảnh: bóng đổ dừng ở ranh của chúng theo bậc thang
                        # trong khi nét vẽ của Blender đã khử răng cưa. Làm mềm ranh nửa điểm ảnh.
                        w = m * _blur(get(k).astype(np.float32), o["cast_soft"])
                        t0s = _blur((tone == 0).astype(np.float32), o["cast_soft"])
                    else:
                        t0s = (tone == 0)
                    if deep:
                        C = _mix(C, C * ratio(k, 0.55), w * o["deep"])
                    else:
                        C = _mix(C, C * ratio(k), w * t0s * o["cast"])

    # ---- 3. bóng mềm chồng lên bóng cel: tối và lạnh dần về mép khuất sáng và về phía dưới khung
    d2 = 0.020 * Hh
    inner = _blur(_shift(A, Lp[0] * d2, Lp[1] * d2), 0.012 * Hh)   # chỗ còn "thịt" ở phía khuất sáng
    edge_dark = np.clip(A - inner, 0, 1)                            # dải mép phía khuất sáng
    yy = np.linspace(0, 1, Hh, dtype=np.float32)[:, None]
    grad = 0.55 * edge_dark + 0.45 * _smooth(yy, 0.45, 1.0) * np.ones((1, W), np.float32)
    C = _mix(C, C * _rgb(o["soft_col"]), np.clip(grad, 0, 1) * o["soft"] * 2.0)
    # phía đón nắng ấm lên một chút
    d3 = 0.030 * Hh
    warm = np.clip(A - _blur(_shift(A, -Lp[0] * d3, -Lp[1] * d3), 0.016 * Hh), 0, 1)
    C = _mix(C, _screen(C, _rgb(o["warm_col"]) * 0.5), warm * o["warm"])
    if o["key_wash"]:                               # đèn gần: phần nhân vật ở phía nguồn sáng ấm và sáng hơn, tắt dần sang phía kia
        xg = np.linspace(-1, 1, W, dtype=np.float32)[None, :] * Lp[0]
        yg = np.linspace(-1, 1, Hh, dtype=np.float32)[:, None] * Lp[1]
        fall = _smooth(-(xg + 0.55 * yg), -0.75, 0.55)
        C = _mix(C, _screen(C, _rgb(o["key_col"]) * 0.42), fall * (tone != 1) * (tone != 3) * o["key_wash"])

    if o["lamp"]:                                   # đèn gần: độ sáng của phần ĐƯỢC CHIẾU giảm theo khoảng cách tới đèn
        lp = o["lamp"]
        sc = W / cam[2]
        Xw = cam[0] + (np.arange(W, dtype=np.float32)[None, :] + 0.5 - W / 2) / sc
        Yw = cam[1] - (np.arange(Hh, dtype=np.float32)[:, None] + 0.5 - Hh / 2) / sc
        dist = np.sqrt((Xw - lp["pos"][0]) ** 2 + (Yw - lp["pos"][1]) ** 2 + lp["pos"][2] ** 2)
        inten = np.clip((lp["d0"] / dist) ** lp["power"], lp["floor"], 1.0)
        pal = o["pal"] or {}
        litm = ((tone == 0) | (tone == 2)).astype(np.float32) * (1 - inten) * lp["gain"]
        done = np.zeros((Hh, W), np.float32)
        for k, mk in M.items():
            v = pal.get(k)
            if not (isinstance(v, (list, tuple)) and len(v) > 1):
                continue
            r = _rgb(v[1]) / np.maximum(_rgb(v[0]), 1e-3)
            C = _mix(C, C * r, litm * mk)
            done = np.maximum(done, mk)
        C = _mix(C, C * _rgb("#9a94c8"), litm * (1 - done) * 0.8)
        C = _mix(C, _screen(C, _rgb(lp["col"]) * 0.30), ((tone == 0) | (tone == 2)) * _smooth(inten, 0.55, 1.0) * 0.55)
    if o["lift"]:                                   # ngược sáng: ánh trời và tuyết hắt nâng phần bóng, mạnh ở trên, tắt dần xuống
        yy2 = np.linspace(0, 1, Hh, dtype=np.float32)[:, None]
        C = _mix(C, _screen(C, _rgb(o["lift_col"]) * 0.42), A * (1 - _smooth(yy2, 0.25, 0.95)) * o["lift"])

    # ---- 4. ánh hắt của nền lên mép nhân vật
    if o["wrap"]:
        wrapm = np.clip(_blur(1 - A, 0.005 * Hh) * 1.4, 0, 1) * A
        if o["wrap_lit"]:                           # chỉ mép quay về nguồn sáng mới nhận ánh hắt
            ab = _blur(A, 0.006 * Hh)
            gy, gx = np.gradient(ab)
            nn = np.sqrt(gx * gx + gy * gy) + 1e-6
            facing = np.clip(-(gx * Lp[0] + gy * Lp[1]) / nn, 0, 1)
            wrapm = wrapm * (1 - o["wrap_lit"] + o["wrap_lit"] * (0.15 + 0.85 * facing))
        C = _mix(C, _screen(C, _blur(bg, 0.03 * Hh)), wrapm * o["wrap"])

    # ---- 5. ánh sáng viền ở mép quay về mặt trời
    for dv, amt, colr, wr in (o["rims"] or ((Lp * (1, -1), o["rim"], o["rim_col"], o["rim_w"]),)):
        if not amt:
            continue
        dv = np.asarray(dv, float) / np.linalg.norm(dv)                # hướng về đèn trên khung (x phải, y lên)
        dr = wr * Hh
        rim = np.clip(A - _shift(A, -dv[0] * dr, dv[1] * dr), 0, 1) * A
        rim = np.clip(_blur(rim, 0.9) * 1.25, 0, 1)
        C = _mix(C, _screen(C, np.broadcast_to(_rgb(colr), C.shape)), rim * amt)

    # ---- 5b. quầng của các điểm sáng được vẽ sẵn (đốm sáng mắt, vệt bóng tóc, đáy tròng mắt): lõi giữ nguyên,
    #          thêm một thân sáng hẹp và một quầng rộng màu ấm (mặt nạ "ánh sáng xuyên")
    if o["glow"]:
        gm = get("glint") + 0.45 * hair * (tone == 2) + 0.5 * get("iris_glow")
        gm = np.clip(gm, 0, 1) * A
        if gm.any():
            body = _blur(gm, 0.003 * Hh)
            halo = _blur(gm, 0.016 * Hh)
            C = np.clip(C + (body[..., None] * 0.45 * _rgb("#fff2d8") + halo[..., None] * 0.55 * _rgb("#ffc9a0")) * o["glow"], 0, 1)

    # ---- 6. ghép lên phông; tuyết xa nằm sau nhân vật
    far = _snow_layer(f, res, cam, 150, 0.0065, 0.50, 61, 0.0006, 0.5)
    lampg = 0.0
    if o["lamp"]:                                   # bông tuyết bay quanh đèn bắt ánh đèn: sáng và ấm hơn
        lampg = np.exp(-((Xw - o["lamp"]["pos"][0]) ** 2 + (Yw - o["lamp"]["pos"][1]) ** 2) / (2 * 0.75 ** 2))
        far = np.clip(far * (1 + 1.6 * lampg), 0, 1)
    snow_far = _mix(np.broadcast_to(_rgb(o["snow_far"]), bg.shape), _rgb("#ffd7a0"), np.clip(lampg * 1.3, 0, 1)) if o["lamp"] \
        else _rgb(o["snow_far"])
    bgs = _screen(bg, far[..., None] * 0.85 * o["snow_gain"] * snow_far)
    if o["edge"]:                                   # mép hình mềm đi nửa điểm ảnh, hết vẻ "hình dán" trên phông nhoè
        A = _blur(A, o["edge"])
        C = _mix(C, _blur(C, o["edge"]), np.full((Hh, W), 0.5, np.float32))
    out = bgs * (1 - A[..., None]) + C * A[..., None]

    # ---- 7. tuyết giữa và tuyết sát ống kính (to, nhoè)
    mid = _snow_layer(f, res, cam, 60, 0.012, 0.85, 62, 0.0012, 1.0)
    near = _snow_layer(f, res, cam, 11, 0.045, 1.35, 63, 0.011, 1.6)
    if o["lamp"]:
        mid = np.clip(mid * (1 + 1.4 * lampg), 0, 1)
        out = _screen(out, mid[..., None] * 0.92 * o["snow_gain"] * _mix(snow_far, _rgb(o["snow_near"]), 0.5))
    else:
        out = _screen(out, mid[..., None] * 0.92 * o["snow_gain"] * _mix(_rgb(o["snow_far"]), _rgb(o["snow_near"]), 0.5))
    out = _screen(out, near[..., None] * 0.55 * _rgb(o["snow_near"]))

    # ---- 8. nhoè sáng: lớp khuếch tán cả khung + quầng quanh vùng sáng nhất
    if o["diffusion"]:
        out = _mix(out, _screen(out, _blur(out, 0.014 * Hh)), np.full((Hh, W), o["diffusion"], np.float32))
    if o["bloom"]:
        lum = out @ np.array([0.30, 0.59, 0.11], np.float32)
        hot = np.clip((lum - 0.93) / 0.07, 0, 1)[..., None] * out
        out = np.clip(out + _blur(hot, 0.022 * Hh) * o["bloom"] * 0.5, 0, 1)

    # ---- 9. chỉnh màu, tối góc, hạt phim
    if o["grade"]:
        out = np.clip(out, 0, 1)
        out = _mix(out, out * out * (3 - 2 * out), np.full((Hh, W), 0.22 * o["grade"], np.float32))   # đường cong chữ S nhẹ
    if o["vignette"]:
        xg = (np.linspace(-1, 1, W, dtype=np.float32)[None, :]) ** 2
        yg = (np.linspace(-1, 1, Hh, dtype=np.float32)[:, None]) ** 2
        out = out * (1 - o["vignette"] * _smooth(xg * 0.55 + yg * 0.75, 0.35, 1.25))[..., None]
    if o["grain"]:
        seed = 9000 + int(f) if float(f).is_integer() else 9000 + int(round(f * 1000))      # khung lẻ (60 fps): hạt riêng từng khung
        g = np.random.default_rng(seed).normal(0, o["grain"], (Hh, W)).astype(np.float32)
        out = out + _blur(g, 0.6)[..., None] * 1.6
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


def finish_file(ch_path, art, cam, f, out_path, cam0=None, opts=None):
    im = np.asarray(Image.open(ch_path).convert("RGBA"))
    Image.fromarray(composite(im, art, cam, f, cam0=cam0, opts=opts)).save(out_path)
    return out_path


if __name__ == "__main__":                       # xem riêng phông nền: python finish.py out/bg.png
    import sys
    cam = (-0.20, 4.56, 2.42)
    Image.fromarray((background(cam, cam, (1080, 1920)) * 255).astype(np.uint8)).save(sys.argv[1] if len(sys.argv) > 1 else "bg.png")
