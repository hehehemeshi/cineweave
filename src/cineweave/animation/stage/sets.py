"""Bối cảnh dùng lại được. Mỗi bối cảnh có một hồ sơ ở memory/cast/sets/<id>.json (màu, vị trí, thông số ánh sáng,
quy tắc) và một lớp ở đây biết dựng nền, cho ánh sáng tại một chỗ, và đổ bóng xuống đất.

    from cineweave.animation.stage import sets
    S = sets.load("winter_night")            # hoặc sets.load("winter_night", lamp=(2.0, 0.45)), lamp=None: không có cột đèn
    layers = S.build_background()            # {tên lớp: (object, hệ số thị sai)}
    L = S.light(x, y)                        # ánh sáng tại chỗ nhân vật đứng: trăng pha đèn đường
    g = S.shadow_on_snow(pen.sil, y0, "lamp")

    python sets.py                           # liệt kê các bối cảnh đã có

Phim dùng bối cảnh qua film.Stage, ít khi gọi thẳng các hàm này.
"""
import math

import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

from cineweave.animation.character import cast
from cineweave.animation.core import char
from cineweave.animation.core import gpkit as gk
from cineweave.animation.motion import motion
from cineweave.animation.stage import props

_s = motion._smooth


def ramp(t, a, b):
    return _s((t - a) / (b - a))


def fill_geom(d, geom, mat, color, opacity):
    """Tô một đa giác shapely (hoặc nhiều mảnh) thành nét tô Grease Pencil."""
    if geom is None or geom.is_empty:
        return
    geoms = [geom] if geom.geom_type == "Polygon" else [g for g in geom.geoms if g.geom_type == "Polygon"]
    for g in geoms:
        if g.area > 0.004:
            gk.stroke(d, np.asarray(g.exterior.coords)[:-1], material=mat, cyclic=True, fill_color=color, fill_opacity=opacity)


def pine(d, mat, x, base, h, col, tiers=3):
    for i in range(tiers):
        y0 = base + h * (0.12 + 0.26 * i)
        hw = h * (0.34 - 0.07 * i)
        top = base + h * (0.55 + 0.22 * i) if i < tiers - 1 else base + h
        gk.stroke(d, [(x - hw, y0), (x + hw, y0), (x + hw * 0.25, top), (x - hw * 0.25, top)] if i < tiers - 1 else
                  [(x - hw, y0), (x + hw, y0), (x, top)], material=mat, cyclic=True, fill_color=col)
    gk.stroke(d, gk.rect(x - h * 0.03, base, x + h * 0.03, base + h * 0.14), material=mat, cyclic=True, fill_color=col)


class SetLight(char.Light):
    """Ánh sáng tại một chỗ của cảnh: ánh trăng (hướng cố định, trên trái) pha với đèn đường. Mức pha và hướng đèn
    tính từ vị trí thật của bóng đèn, nên đứng bên nào cột đèn thì mảng bóng nằm bên kia.

    Ánh trăng ở đây gần trung tính và chiếu hơi chếch từ phía trước: nhân một màu xanh đậm vào da cam sẽ ra xám,
    và hướng sáng quá ngang làm mảng bóng phủ gần nửa mặt."""

    def __init__(self, set_, x, y=2.3):
        moon, warm = set_.moon, set_.warm
        if set_.lamp:
            dx, dy = set_.lamp_top[0] - x, set_.lamp_top[1] - y
            w = 1.0 - ramp(abs(dx), *set_.rec["light"]["pool"])      # tròn 1 ở giữa quầng đèn
        else:
            dx, dy, w = 1.0, 1.0, 0.0
        self.w = w
        self.snow, self.snow_shade = set_.rec["snow"], set_.rec["snow_shade"]
        self.lit_mul = np.array(moon["lit"]) * (1 - w) + np.array(warm["lit"]) * w
        self.shade_mul = np.array(moon["shade"]) * (1 - w) + np.array(warm["shade"]) * w
        ang = math.radians(moon["dir"] * (1 - w) + math.degrees(math.atan2(dy, dx)) * w)
        self.dir = np.array([math.cos(ang), math.sin(ang)])
        self.front = moon["front"] * (1 - w) + warm["front"] * w
        self.l2 = self.dir * math.sqrt(1.0 - self.front ** 2)

    def shade(self, name):
        if name == self.snow:                 # bóng trên tuyết lấy màu trời đêm, không ngả tím hồng của bóng đèn
            return self.snow_shade
        base = char._rgb(char.LOCAL.get(name, name))
        k = char.SOFT.get(name, 0.0) + (0.14 * (1 - self.w) if name == "skin" else 0.0)
        return char._hex(base * (self.shade_mul * (1 - k) + self.lit_mul * k))


class Set:
    def __init__(self, rec, lamp="default"):
        self.rec = rec
        lamp = rec.get("lamp") if lamp == "default" else lamp
        self.lamp = tuple(lamp) if lamp else None
        self.lamp_top = (self.lamp[0], self.lamp[1] + props.LAMP["proportions"]["bulb_h"]) if self.lamp else None
        self.moon, self.warm = rec["light"]["moon"], rec["light"]["warm"]
        self.shadow_h = rec["light"]["shadow_h"]     # độ cao đèn dùng để chiếu bóng (cao hơn hình vẽ để bóng không quá dài)
        self.bg = rec["sky"][-1]

    def light(self, x, y=2.3):
        return SetLight(self, x, y)

    def shadow_on_snow(self, polys, y0, kind):
        """Bóng của các đường bao đổ xuống mặt tuyết ở vạch đất y0. Điểm cao h so với đất:
        "moon": trượt sang phải 0,45·h và về phía máy quay 0,18·h (trăng ở trên trái, phía sau cảnh);
        "lamp": chiếu từ bóng đèn (nguồn điểm) ra xa cột đèn, và về phía máy quay vì cột đèn đứng lùi phía sau.
        Chân chạm đất thì bóng dính vào chân; nhảy lên thì bóng tự tách ra. Trả về một đa giác gộp."""
        out = []
        for p in polys:
            p = np.asarray(p, float)
            h = np.clip(p[:, 1] - y0, 0.0, self.shadow_h * 0.7)
            if kind == "moon":
                q = np.stack([p[:, 0] + 0.45 * h, y0 - 0.02 - 0.18 * h], axis=1)
            else:
                k = h / (self.shadow_h - h)
                q = np.stack([p[:, 0] - k * (self.lamp[0] - p[:, 0]), y0 - 0.02 - k * (self.lamp[1] - y0) - 0.10 * h], axis=1)
            g = Polygon(q).buffer(0)
            if not g.is_empty:
                out.append(g)
        return unary_union(out) if out else None

    def build_background(self):
        """Các lớp nền đứng yên. Trả về {tên: (object, hệ số thị sai)}; 1.0 là mặt phẳng nhân vật, 0 là dính vào máy quay."""
        R = self.rec
        rng = np.random.default_rng(R["seed"])
        mat = gk.material("fill", stroke=None, fill="#ffffff")
        ink = gk.material("ink", stroke=char.INK, fill=None)
        L = {}

        sky = gk.gp_object("sky", depth=30)
        d = gk.frame(gk.layer(sky, "sky"), 0)
        gk.gradient_rect(d, -9, -3, 9, 17, R["sky"], name="skygrad")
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
        mx, my = R["moon_at"]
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
        for hx, s in R["houses"]:                                  # (x, cỡ); đặt tránh sau đầu nhân vật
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
        for x, h in R["pines"]:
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

        if self.lamp:
            pool = gk.gp_object("pool", depth=9)                                   # ánh đèn hắt xuống tuyết
            d = gk.frame(gk.layer(pool, "pool"), 0)
            gk.radial_spot(d, self.lamp[0] - 1.2, 0.2, 6.5, [("#ffd28a", 0.60), ("#ffc070", 0.28), ("#ffb060", 0.0)], name="pool")
            pool.scale = (1.0, 1.0, 0.30)
            pool.location.z = 0.2 * (1 - 0.30)
            L["pool"] = (pool, 1.0)
            lamp = gk.gp_object("lamp", depth=6)
            lg = gk.gp_object("lampglow", depth=5.9)
            props.draw_lamp(gk.frame(gk.layer(lamp, "lamp"), 0), gk.frame(gk.layer(lg, "g"), 0), self.lamp[0], self.lamp[1], mat, ink)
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

    def draw_snow(self, d, mat, f, cam, k, n, size, speed, seed, opacity=1.0, fps=24):
        """Tuyết rơi quanh máy quay: lớp xa trôi chậm hơn khi máy đi (hệ số k)."""
        r = np.random.default_rng(seed)
        cx, cy, h = cam
        span, tall = 15.0, 22.0
        x0, y0 = r.uniform(0, span, n), r.uniform(0, tall, n)
        ph, sw, sz = r.uniform(0, 6.28, n), r.uniform(0.1, 0.35, n), size * r.uniform(0.6, 1.3, n)
        t = f / fps
        y = 15.5 - ((y0 + speed * t) % tall)
        x = cx + ((x0 + sw * np.sin(ph + t * 1.3) + 0.35 * t - cx * k) % span) - span / 2
        for i in range(n):
            if abs(y[i] - cy) < h / 2 + 0.2:
                gk.stroke(d, gk.ellipse(x[i], y[i], sz[i], n=8), material=mat, cyclic=True, fill_color="#f4f7ff",
                          fill_opacity=opacity)


def load(set_id, lamp="default"):
    return Set(cast.read("sets", set_id), lamp)


if __name__ == "__main__":
    for p in sorted((cast.CAST / "sets").glob("*.json")):
        r = cast.read("sets", p.stem)
        print(f"{r['id']}: {r['name']}\n    {r['summary']}")
