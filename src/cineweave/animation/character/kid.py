"""Nhân vật trẻ em dựng theo cấu trúc đo được trên ảnh tham khảo của người dùng (chỉ lấy cách dựng, nhân vật là của dự án):

  - khối tóc to hơn hộp sọ, mặt hẹp hơn khối tóc, mắt nằm ở 2/3 chiều cao đầu tính từ đỉnh, hai mắt gần nhau;
  - có cổ ngắn; thân hình quả lê: vai hẹp và dốc, rộng nhất ở gấu áo;
  - tay áo to, nằm SAU thân: mép thân là nét ngăn tay với thân, bắt đầu từ nách; vai không có nét (thân và tay một khối);
  - cẳng tay chỉ nằm trước thân khi bàn tay đặt lên thân (chống hông);
  - chân là hai cột thẳng tách nhau, tất ngắn, giày nhìn 3/4 mũi chĩa ra ngoài;
  - mỗi màu có một tông tối thứ hai ở vài chỗ cố định, tóc và giày có vệt sáng; một cỡ nét nâu ấm.

Cao 3.96 đơn vị, gốc (0, 0) là mặt đất giữa hai chân.

    draw(drawing, spec, pose, at=(x, y), scale=1.0)
    pose: arm_l / arm_r = (góc bắp tay, góc cẳng tay, "relaxed" | "fist" | "open"[, hệ số co giãn hoặc (bắp tay, cẳng tay)[, (nhún vai ra, lên)]]); độ, 0 = chĩa ra ngoài, 90 = lên, -90 = xuống.
"""
import math

import numpy as np
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

from cineweave.animation.core import gpkit as gk

HAND_LINE = 0.82     # bàn tay nhỏ nên viền mảnh hơn viền thân một chút, để kẽ ngón không bị bít
POSE = dict(arm_l=(-62.0, -86.0, "relaxed"), arm_r=(-62.0, -86.0, "relaxed"), mouth="open")
_M = {}


def _mat(fill=None):
    key = fill or "line"
    if key not in _M or _M[key].name not in __import__("bpy").data.materials:
        _M[key] = gk.material("kid_" + key.strip("#"), stroke="#000000", fill=fill)
    return _M[key]


def _dir(deg):
    return np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg))])


def _rot(v, deg):
    a = math.radians(deg)
    return np.array([v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)])


def seg(*pts, step=0.012):
    """Một đoạn cong mở đi qua các điểm."""
    return gk.smooth(np.array(pts, float), step=step) if len(pts) > 2 else np.array(pts, float)


def ring(*segs):
    """Nối các đoạn thành một đường kín; chỗ nối giữa hai đoạn là góc nhọn (đầu lọn tóc, khoé miệng)."""
    out = []
    for s in segs:
        for q in np.asarray(s, float):
            if not out or np.linalg.norm(q - out[-1]) > 1e-6:
                out.append(q)
    if np.linalg.norm(out[0] - out[-1]) < 1e-6:
        out.pop()
    return np.array(out)


def mirror(pts):
    return (np.asarray(pts, float) * [-1.0, 1.0])[::-1]


def _polys(g):
    if g.is_empty:
        return []
    gs = [g] if g.geom_type == "Polygon" else [q for q in getattr(g, "geoms", []) if q.geom_type == "Polygon"]
    return [q for q in gs if q.area > 2e-4]


def _lines(g):
    if g.is_empty:
        return []
    gs = [g] if g.geom_type == "LineString" else list(getattr(g, "geoms", []))
    return [np.array(q.coords) for q in gs if q.geom_type == "LineString" and q.length > 0.02]


def _ell(c, rx, ry, rot=0.0):
    return affinity.rotate(affinity.scale(Point(*c).buffer(1.0, 24), rx, ry), rot)


class _Pen:
    def __init__(self, d, at, s, line, ink):
        self.d, self.at, self.s, self.r, self.ink = d, np.asarray(at, float), s, line, ink

    def xf(self, p):
        return np.asarray(p, float) * self.s + self.at

    def fill(self, shape, colour, outline=True, w=1.0):
        for pts in ([shape] if isinstance(shape, np.ndarray) else [np.array(q.exterior.coords)[:-1] for q in _polys(shape)]):
            gk.stroke(self.d, self.xf(pts), radius=self.r * w * self.s if outline else 0.0008, material=_mat(colour), cyclic=True, fill=True,
                      line=True, color=self.ink if outline else colour, fill_color=colour)

    def line(self, pts, w=1.0, colour=None, smooth=True, closed=False, taper=None):
        p = gk.smooth(np.asarray(pts, float), step=0.012) if smooth and len(pts) > 2 else np.asarray(pts, float)
        pr = None if taper is None else gk.taper(len(p), taper[0], taper[1])
        gk.stroke(self.d, self.xf(p), radius=self.r * w * self.s, pressure=pr, material=_mat(), color=colour or self.ink, cyclic=closed)

    def rim(self, geom, w=1.0):
        """Nét viền của một hình (kể cả lỗ thủng, ví dụ khoảng hở giữa tay chống hông và thân)."""
        for q in _polys(geom):
            for r_ in [q.exterior] + list(q.interiors):
                self.line(np.array(r_.coords)[:-1], w, smooth=False, closed=True)

    def shade(self, shape, colour, dx=-0.04, dy=0.045):
        """Tông tối thứ hai: phần của hình không còn được phủ khi dịch hình về phía nguồn sáng (trên, trái)."""
        g = shape if not isinstance(shape, np.ndarray) else Polygon(shape).buffer(0)
        self.fill(g.buffer(-self.r * 0.9).difference(affinity.translate(g, dx, dy)), colour, outline=False)


def joints(spec, pose=None):
    """Toạ độ vai, khuỷu, cổ tay, tâm bàn tay của hai tay (side -1 = bên trái hình)."""
    p, S, out = dict(POSE, **(pose or {})), spec, {}
    for side, key in ((-1, "arm_l"), (1, "arm_r")):
        up, fo, hand = p[key][:3]
        k = p[key][3] if len(p[key]) > 3 else 1.0                         # co giãn theo phối cảnh: một số, hoặc (bắp tay, cẳng tay)
        ku, kf = (k, k) if np.isscalar(k) else k
        mir = np.array([side, 1.0])
        lift = min(1.0, max(0.0, (up + 62.0) / 40.0))                      # vai nhô lên và ra ngoài khi tay rời tư thế buông
        shrug = np.array(p[key][4]) if len(p[key]) > 4 else 0.0           # nhún vai thêm (chống hông): (ra ngoài, lên trên)
        sh = (np.array([S["shoulder"][0], S["shoulder"][1]]) + lift * np.array(S.get("shoulder_lift", [0.07, 0.07])) + shrug) * mir
        el = sh + _dir(up) * S["upper_arm"] * ku * mir
        wr = el + _dir(fo) * S["forearm"] * kf * mir
        out[key] = dict(side=side, shoulder=sh, elbow=el, wrist=wr, hand=wr + _dir(fo) * S["hand_off"] * mir, dir=_dir(fo) * mir, kind=hand)
    return out


def _arm(j, r):
    """Ống tay áo: (bắp tay, cẳng tay) là hai hình chồng nhau ở khuỷu; khuỷu là một cung mềm, thon dần về cổ tay."""
    s0, e0, w0 = j["shoulder"], j["elbow"], j["wrist"] - j["dir"] * r[2]
    k = 0.5 * min(np.linalg.norm(e0 - s0), np.linalg.norm(w0 - e0))
    a0, b0 = e0 + (s0 - e0) / np.linalg.norm(s0 - e0) * k, e0 + (w0 - e0) / np.linalg.norm(w0 - e0) * k
    tt = np.linspace(0, 1, 15)[:, None]
    path = gk.resample(np.vstack([s0, (1 - tt) ** 2 * a0 + 2 * tt * (1 - tt) * e0 + tt ** 2 * b0, w0]), 0.012)
    mid = 0.25 * a0 + 0.5 * e0 + 0.25 * b0
    ie = int(np.argmin(np.linalg.norm(path - mid, axis=1)))
    rr = np.concatenate([np.linspace(r[0], r[1], ie + 1), np.linspace(r[1], r[2], len(path) - ie)[1:]])
    disc = lambda i0, i1: unary_union([Point(*q).buffer(r_, 40) for q, r_ in zip(path[i0:i1], rr[i0:i1])]).buffer(0.02, 32).buffer(-0.02, 32).simplify(0.0015)
    return disc(0, ie + 1), disc(ie, len(path))


def draw(drawing, spec, pose=None, at=(0.0, 0.0), scale=1.0):
    S, p = spec, dict(POSE, **(pose or {}))
    C = S["colours"]
    pen = _Pen(drawing, at, scale, S.get("line", 0.0145), C["ink"])
    J = joints(S, p)
    lr = pen.r

    # ---------- 1. tóc sau (khối tóc to hơn mặt; bob ôm vào ngang cằm, đuôi nhọn)
    half = seg((0.0, 3.965), (0.26, 3.945), (0.49, 3.865), (0.69, 3.69), (0.82, 3.43), (0.872, 3.10), (0.87, 2.85), (0.83, 2.64), (0.755, 2.50),
               (0.70, 2.405), (0.61, 2.45))
    outer = np.vstack([mirror(half)[:-1], half])                       # từ đuôi tóc trái, vòng qua đỉnh, tới đuôi tóc phải
    pen.fill(ring(outer), C["hair"])

    # ---------- 2. chân, tất, giày
    lx, lw_ = S["leg_x"], S["leg_r"]
    hem_y = S["skirt"][3]
    for side in (-1, 1):
        x = side * lx
        leg = Polygon([(x - lw_, hem_y + 0.2), (x + lw_, hem_y + 0.2), (x + lw_ * 0.95, 0.18), (x - lw_ * 0.95, 0.18)])
        pen.fill(leg, C["skin"])
        pen.fill(leg.buffer(-lr * 0.9).intersection(box(x - 1, hem_y - 0.085, x + 1, hem_y + 0.2)), C["skin_shade"], outline=False)   # bóng váy
        st = S["sock_top"]
        sock = ring(seg((x - lw_ - 0.006, st - 0.012), (x, st + 0.012), (x + lw_ + 0.006, st - 0.012)), [(x + lw_ * 0.97, 0.16), (x - lw_ * 0.97, 0.16)])
        pen.fill(sock, C["sock"])
        pen.shade(sock, C["sock_shade"], -0.03, 0.0)
        # giày 3/4: mũi tròn chĩa ra ngoài, gót ôm cổ chân, miệng giày lộ tất, một vệt sáng ở mũi
        T = lambda pts: np.asarray(pts, float) * [side, 1.0] + [x, 0.0]
        shoe = T(seg((-0.175, 0.255), (-0.19, 0.13), (-0.16, 0.035), (-0.03, 0.0), (0.15, 0.0), (0.27, 0.035), (0.315, 0.105), (0.285, 0.175),
                     (0.19, 0.215), (0.09, 0.25), (0.03, 0.285), (-0.08, 0.292), (-0.175, 0.255)))
        shoe = shoe if side > 0 else shoe[::-1]
        pen.fill(ring(shoe), C["shoe"])
        pen.shade(ring(shoe), C["shoe_shade"], -0.02, 0.05)
        vamp = T(ring(seg((-0.05, 0.255), (0.04, 0.226), (0.13, 0.198), (0.20, 0.17)), seg((0.20, 0.17), (0.13, 0.135), (0.03, 0.135), (-0.04, 0.19), (-0.05, 0.255))))
        pen.fill(vamp, C["sock"])
        pen.fill(_ell(T([(0.215, 0.092)])[0], 0.045, 0.024, -18.0 * side), C["shoe_light"], outline=False)

    # ---------- 3. váy xếp li
    w0, w1, y0, y1 = S["skirt"]
    n = 6
    xs1, xs0 = np.linspace(-w1, w1, n + 1), np.linspace(-w0, w0, n + 1)
    hem = []
    for k in range(n + 1):
        hem.append((xs1[k], y1 + (0.014 if k % 2 == 0 else -0.022)))
    skirt = ring(seg((-w0, y0), (-(w0 + w1) / 2 - 0.02, (y0 + y1) / 2 + 0.03), (-w1, y1 + 0.014)), hem,
                 seg((w1, y1 + 0.014), ((w0 + w1) / 2 + 0.02, (y0 + y1) / 2 + 0.03), (w0, y0)))
    pen.fill(skirt, C["skirt"])
    sk = Polygon(skirt).buffer(0)
    for k in range(1, n):
        sg = 1.0 if k % 2 else -1.0
        strip = Polygon([(xs0[k], y0), (xs0[k] + 0.03 * sg, y0), (xs1[k] + 0.065 * sg, y1 - 0.04), (xs1[k], y1 - 0.04)])
        pen.fill(strip.intersection(sk.buffer(-lr * 0.9)), C["skirt_shade"], outline=False)
        pen.line([(xs0[k], y0 - 0.02), (xs1[k], y1 + (0.014 if k % 2 == 0 else -0.022))], 0.65, smooth=False)

    # ---------- 4. tay áo (sau thân) và thân quả lê: tô riêng, viền chung một khối nên vai không có nét
    sx, sy = S["shoulder"]
    ar = S["arm_r"]
    tw, th = S["torso"]
    ny, cw = S.get("neck_y", sy + 0.32), S.get("chest", tw - 0.11)
    nk = np.array(S.get("neck_root", [0.125, ny]))                      # chân đường vai: nằm khuất sau má, vai bắt đầu ngay dưới cằm
    ay, by = S.get("armpit_y", sy - 0.09), th + 0.2                                       # nách và chỗ thân rộng nhất; giữa hai điểm mép thân gần như thẳng

    def half_of(sh):
        """Nửa thân bên phải; đường vai là tiếp tuyến từ chân cổ tới khối vai thật của tay áo (vai có thể đang nhô lên)."""
        dv = np.array([abs(sh[0]), sh[1]]) - nk
        L, r_t = np.linalg.norm(dv), ar[0] - lr * 0.3
        ang = math.atan2(dv[1], dv[0]) + math.asin(min(0.999, r_t / L))
        tp = nk + np.array([math.cos(ang), math.sin(ang)]) * math.sqrt(max(L * L - r_t ** 2, 1e-6))
        side_r = seg(tp, (sx - 0.02, sy + 0.02), (cw, ay), (cw + (tw - cw) * 0.36, ay + (by - ay) * 0.36), (cw + (tw - cw) * 0.72, ay + (by - ay) * 0.72),
                     (tw - 0.004, by), (tw, th + 0.12), (tw - 0.035, th + 0.04), (tw * 0.55, th + 0.012), (0.0, th))
        return np.vstack([[nk], side_r])

    torso = ring(mirror(half_of(J["arm_l"]["shoulder"])), half_of(J["arm_r"]["shoulder"])[:-1])       # bỏ điểm giữa gấu bị lặp, giữ đủ hai chân vai
    tg = Polygon(torso).buffer(0)
    arms = {}
    for key, j in J.items():
        U, F = _arm(j, ar)
        # mép trên của ống tay chạy thẳng từ chân vai (khuất dưới má) tới khuỷu: vai và bắp tay là một mảng, dày nhất ở vai
        U = unary_union([U, unary_union([Point(*(nk * [j["side"], 1.0])).buffer(0.012, 12), U]).convex_hull]).buffer(0)
        arms[key] = (U, F, unary_union([U, F]))
    # một khối chung: góc lõm (nách, mặt trong khuỷu, tam giác hở khi chống hông) được bo tròn
    mass = unary_union([tg] + [a[2] for a in arms.values()]).buffer(0.02, 32).buffer(-0.032, 32).buffer(0.012, 32)
    for part in [a[2] for a in arms.values()] + [mass.difference(unary_union([tg] + [a[2] for a in arms.values()]))]:
        pen.fill(part, C["top"], outline=False)                         # tô từng mảnh: khoảng hở giữa tay và thân vẫn là nền
    for key, j in J.items():
        A = arms[key][2]
        V = A.difference(tg)                                               # phần tay áo lộ ra ngoài thân
        # tông tối, hai bên như nhau: dải sát mép thân từ nách xuống, và mặt dưới ống tay
        tone = unary_union([V.difference(affinity.translate(V, j["side"] * 0.065, 0.0)).intersection(box(-9, 0, 9, ay + 0.06)),
                            A.difference(affinity.translate(A, 0.0, 0.065))])
        pen.fill(V.buffer(-lr * 0.5).intersection(tone).intersection(mass).buffer(-0.018).buffer(0.018), C["top_shade"], outline=False)
    pen.fill(torso, C["top"], outline=False)
    pen.fill(tg.buffer(-lr * 0.5).intersection(box(-9, 0, 9, th + 0.062)), C["top_shade"], outline=False)       # nửa dưới bo gấu
    pen.rim(mass)
    hide = unary_union([a[2].intersection(box(-9, ay + 0.08, 9, 9)).buffer(lr) for a in arms.values()])
    for ln in _lines(LineString(np.vstack([torso, torso[:1]])).difference(hide).intersection(mass.buffer(-lr * 1.5))):
        ln = ln if ln[0][1] > ln[-1][1] else ln[::-1]
        pen.line(ln, 1.0, smooth=False, taper=(0.1, 1.0))             # mép thân từ nách xuống: nét ngăn tay áo với thân, thon dần ở nách
    pen.line([(-tw + 0.004, th + 0.13), (-tw * 0.5, th + 0.106), (0.0, th + 0.098), (tw * 0.5, th + 0.106), (tw - 0.004, th + 0.13)], 0.75)   # bo gấu áo

    # ---------- 6. cẳng tay nằm trước thân khi bàn tay đặt lên thân (chống hông)
    def forearm_front(key):
        U, F, _ = arms[key]
        pen.fill(F, C["top"])
        pen.fill(F.buffer(-lr * 0.5).difference(affinity.translate(F, 0.0, 0.07)), C["top_shade"], outline=False)
        pen.fill(F.buffer(lr * 1.6).intersection(U.buffer(-lr * 1.2)), C["top"], outline=False)                   # xoá nét ở khuỷu

    raised = [key for key, j in J.items() if j["wrist"][1] > sy + 0.3]      # tay giơ cao: cẳng tay và bàn tay vẽ sau cùng, nằm trước tóc
    for key, j in J.items():
        if tg.contains(Point(*j["hand"])) and j["dir"][0] * j["side"] < 0:   # bàn tay đặt lên thân (chống hông, ôm bụng): cẳng tay và bo tay nằm trước thân
            forearm_front(key)

    # ---------- 7. cổ ngắn (tông tối: bóng cằm) và cổ áo lá sen, có bóng đổ xuống áo
    cy = ny - 0.045
    pen.fill(np.array([(-0.115, ny + 0.25), (0.115, ny + 0.25), (0.115, ny - 0.02), (-0.115, ny - 0.02)]), C["skin_shade"], outline=False)
    cols = [ring(seg((0.0, cy + 0.03), (0.10, cy + 0.052), (0.215, cy + 0.04), (0.292, cy - 0.022), (0.285, cy - 0.105), (0.20, cy - 0.15),
                     (0.075, cy - 0.155)), [(0.075, cy - 0.155), (0.0, cy + 0.03)]) * [side, 1.0] for side in (-1, 1)]   # hai ve áo chụm ở cằm, mở dần xuống
    cg = unary_union([Polygon(q).buffer(0) for q in cols])
    pen.fill(affinity.translate(cg, 0.0, -0.045).buffer(0.01).intersection(tg.buffer(-lr * 0.5)).difference(cg), C["top_shade"], outline=False)
    for q in cols:
        pen.fill(q, C["collar"])
        pen.shade(Polygon(q).buffer(0), C["collar_shade"], 0.0, 0.03)

    # ---------- 8. bàn tay rồi bo tay áo
    def hand(key):
        j = J[key]
        fd, side, w = j["dir"], j["side"], j["wrist"]
        fn = np.array([-fd[1], fd[0]])
        d = _rot(fd, -6.0 * side) if j["kind"] == "fist" else (_rot(fd, 14.0 * side) if j["kind"] == "open" else fd)   # cổ tay: nắm tay gập nhẹ vào, tay xoè dựng lên
        nrm = np.array([-d[1], d[0]])
        nin = nrm if nrm[0] * -side + 0.3 * nrm[1] > 0 else -nrm            # phía ngón cái: hướng vào thân
        ang_d = math.degrees(math.atan2(d[1], d[0]))
        if j["kind"] == "open":
            # bàn tay xoè: lòng bàn tay, bốn ngón là bốn ống tròn đầu xoè nhẹ, ngón cái tách hẳn; kẽ ngón là nét kéo vào lòng bàn tay
            sg = 1.0 if nin is nrm else -1.0
            c = w + d * 0.10
            palm = _ell(c, 0.105, 0.125, ang_d)
            parts, bases = [palm], []
            for off, a_, ln in ((0.098, 25.0, 0.105), (0.034, 8.0, 0.135), (-0.032, -8.0, 0.125), (-0.094, -25.0, 0.095)):
                f = _rot(d, a_ * sg)
                b0_ = c + nin * off + d * 0.07
                bases.append((b0_, f))
                parts.append(LineString([b0_ - f * 0.04, b0_ + f * ln]).buffer(0.034, 16))
            t = _rot(d, 64.0 * sg)
            tb = c + nin * 0.095 - d * 0.04
            parts.append(LineString([tb, tb + t * 0.105]).buffer(0.042, 16))
            fan = unary_union(parts).buffer(0.006, 16).buffer(-0.006, 16)
            pen.fill(fan, C["skin"], w=HAND_LINE)
            pen.fill(fan.buffer(-lr * 1.2).difference(affinity.translate(fan, 0.0, 0.045)), C["skin_shade"], outline=False)
            for (b1, f1), (b2, f2) in zip(bases[:-1], bases[1:]):
                bis, m = (f1 + f2) / np.linalg.norm(f1 + f2), (b1 + b2) / 2
                pen.line([m + bis * 0.03, m - bis * 0.022], 0.6, smooth=False)      # kẽ ngón kéo một đoạn ngắn vào lòng bàn tay
            pen.line([c + nin * 0.078 + d * 0.03, c + nin * 0.03 - d * 0.012, c + nin * 0.036 - d * 0.075], 0.6, taper=(0.3, 0.3))   # nếp gốc ngón cái
        elif j["kind"] == "fist":
            # nắm tay chống hông: mu bàn tay tròn, ba đốt ngón gồ lên ở đầu bàn tay, ngón cái nằm phía trên
            up_n = nrm if nrm[1] > 0 else -nrm
            c = w + d * 0.105
            bumps = [c + d * 0.082 + up_n * o for o in (0.058, 0.0, -0.058)]
            fistg = unary_union([_ell(c, 0.112, 0.108, ang_d)] + [Point(*q).buffer(0.047, 16) for q in bumps]
                                + [LineString([c - d * 0.03 + up_n * 0.075, c + d * 0.055 + up_n * 0.098]).buffer(0.04, 16)]).buffer(0.004, 16)
            pen.fill(fistg, C["skin"], w=HAND_LINE)
            pen.fill(fistg.buffer(-lr * 1.2).difference(affinity.translate(fistg, 0.0, 0.04)), C["skin_shade"], outline=False)
            for o in (0.029, -0.029):
                q = c + d * 0.118 + up_n * o
                pen.line([q, q - d * 0.07], 0.6, smooth=False)                 # kẽ giữa các đốt ngón
            pen.line([c + d * 0.075 + up_n * 0.062, c + d * 0.0 + up_n * 0.045, c - d * 0.045 + up_n * 0.052], 0.6)   # mép dưới ngón cái
        else:
            # bàn tay buông: bầu ngón dài chĩa xuống, ngón cái là bầu nhỏ ngắn hơn ở phía thân, giữa hai bầu là một khe
            P = lambda u, v: w + d * u + nin * v
            fingers = unary_union([LineString([P(0.03, -0.022), P(0.16, -0.03)]).buffer(0.094, 24),
                                   LineString([P(0.16, -0.03), P(0.222, -0.038)]).buffer(0.073, 24)])
            thumb = LineString([P(0.03, 0.06), P(0.158, 0.094)]).buffer(0.041, 24)
            mitt = unary_union([fingers, thumb]).buffer(0.008, 16).buffer(-0.008, 16)
            pen.fill(mitt, C["skin"], w=HAND_LINE)
            pen.fill(mitt.buffer(-lr * 1.2).difference(affinity.translate(mitt, 0.0, 0.04)), C["skin_shade"], outline=False)
            pen.line([P(0.208, 0.05), P(0.152, 0.047), P(0.098, 0.064)], 0.6, taper=(1.0, 0.3))    # khe giữa ngón cái và các ngón
            pen.line([P(0.287, -0.066), P(0.243, -0.058)], 0.6, smooth=False)                      # hai kẽ ngón ngắn ở đầu bàn tay
            pen.line([P(0.29, -0.022), P(0.25, -0.02)], 0.6, smooth=False)
        c0 = w - fd * 0.045
        hw, hl = ar[2] - 0.004, 0.044
        cuff = Polygon([c0 - fn * hw - fd * hl, c0 + fn * hw - fd * hl, c0 + fn * hw + fd * hl, c0 - fn * hw + fd * hl]).buffer(-0.022).buffer(0.022)
        tube = arms[key][2]                                                # bo tay không thò ra ngoài ống tay khi khuỷu gập gắt
        cuff = cuff.intersection(unary_union([tube, affinity.translate(tube, *(fd * 0.07))]).buffer(0.016, 16))
        pen.fill(cuff, C["top"])
        pen.shade(cuff, C["top_shade"])

    for key in J:
        if key not in raised:
            hand(key)

    # ---------- 9. mặt: bầu, rộng nhất ở má, cằm phẳng tròn
    fh = seg((0.0, 2.305), (0.27, 2.328), (0.51, 2.415), (0.68, 2.575), (0.75, 2.80), (0.735, 3.05), (0.65, 3.35), (0.47, 3.60), (0.20, 3.72), (0.0, 3.74))
    pen.fill(ring(fh, mirror(fh)), C["skin"])
    ex, ey = S["eye"]
    for side in (-1, 1):
        e = np.array([side * ex, ey])
        pen.fill(_ell((side * 0.515, ey - 0.232), 0.122, 0.066), C["blush"], outline=False)
        pen.fill(_ell(e, 0.122, 0.195), C["eye"], outline=False)
        pen.fill(_ell(e + (0.022, 0.082), 0.05, 0.056), "#ffffff", outline=False)
        pen.fill(_ell(e + (-0.045, -0.092), 0.025, 0.025), C["eye_light"], outline=False)
        lid = [e + (-0.12 * side, 0.108), e + (-0.072 * side, 0.176), e + (0.0, 0.203), e + (0.092 * side, 0.168), e + (0.178 * side, 0.084)]
        pen.line(lid, 1.55, colour=C["eye"], taper=(0.3, 0.3))             # mí trên: nằm sát đỉnh mắt, hai đầu thon, dài hơn về khoé ngoài
    pen.line([(0.02, ey - 0.20), (0.045, ey - 0.215)], 1.0, colour=C["skin_line"], smooth=False)                  # mũi
    my = ey - 0.30
    if p["mouth"] == "open":
        mouth = gk.smooth(np.array([(-0.178, my + 0.022), (-0.09, my + 0.004), (0.0, my), (0.09, my + 0.004), (0.178, my + 0.022), (0.176, my - 0.055),
                                    (0.12, my - 0.15), (0.0, my - 0.19), (-0.12, my - 0.15), (-0.176, my - 0.055)]), closed=True, step=0.012)
        pen.fill(mouth, C["mouth"])
        pen.fill(_ell((0.0, my - 0.175), 0.105, 0.07).intersection(Polygon(mouth).buffer(-lr)), C["tongue"], outline=False)
    else:
        pen.line([(-0.17, my + 0.02), (0.0, my - 0.06), (0.17, my + 0.02)], 1.2)

    # ---------- 10. tóc trước: mái chia lọn nhọn và hai lọn ôm má, liền một mảng hình móng ngựa với viền ngoài
    # mái chải lệch về một phía: mỗi lọn là một dấu phẩy, cạnh dài phồng xuống mặt, cạnh ngắn lõm vào tóc nên đầu lọn nhọn
    bang = [(0.74, 3.00), (0.66, 3.36), (0.52, 3.18), (0.33, 3.52), (0.04, 3.17), (-0.10, 3.50), (-0.45, 3.18), (-0.585, 3.40), (-0.74, 3.00)]
    locks = []
    for k, (a_, b_) in enumerate(zip(bang[:-1], bang[1:])):
        a_, b_ = np.array(a_), np.array(b_)
        t = (b_ - a_) / np.linalg.norm(b_ - a_)
        down = np.array([-t[1], t[0]]) if -t[0] < 0 else np.array([t[1], -t[0]])          # pháp tuyến chĩa xuống mặt
        short = b_[1] > a_[1] and 0 < k < len(bang) - 2
        locks.append(seg(a_, (a_ + b_) / 2 + down * (-0.10 if short else 0.12) * np.linalg.norm(b_ - a_), b_))
    front = ring(outer, seg((0.61, 2.45), (0.65, 2.60), (0.70, 2.82), (0.74, 3.00)), *locks, seg((-0.74, 3.00), (-0.70, 2.82), (-0.65, 2.60), (-0.61, 2.45)))
    face_g = Polygon(ring(fh, mirror(fh))).buffer(0)
    # dưới thái dương mép tóc đi đúng theo viền mặt, nên má vẫn tròn và lộ ra trước tóc
    fg = Polygon(front).buffer(0).difference(face_g.intersection(box(-9, 0, 9, 3.0))).buffer(-0.02, 24).buffer(0.02, 24)
    pen.fill(affinity.translate(fg, 0.012, -0.05).intersection(face_g.buffer(-lr * 0.9)).difference(fg), C["skin_shade"], outline=False)   # bóng mái tóc đổ lên trán
    pen.fill(fg, C["hair"])
    low = box(-9, 0, 9, 2.97)
    pen.fill(fg.buffer(-lr * 0.6).intersection(low).intersection(unary_union([face_g.buffer(0.06), fg.difference(affinity.translate(fg, 0.0, 0.075))])),
             C["hair_shade"], outline=False)                                # tông tối: dải tóc sát má và mép dưới
    for q in ([(0.33, 3.52), (0.355, 3.62), (0.43, 3.72)], [(-0.10, 3.50), (-0.03, 3.62), (0.10, 3.73)], [(0.66, 3.36), (0.66, 3.46), (0.605, 3.56)],
              [(-0.585, 3.40), (-0.58, 3.49), (-0.52, 3.58)]):
        pen.line(q, 0.7, taper=(1.0, 0.15))                                 # nét lọn tóc: từ mỗi khe mái chạy về phía đường ngôi lệch
    for blob in (_ell((0.50, 3.715), 0.115, 0.034, -38.0), _ell((0.668, 3.535), 0.034, 0.023, -60.0), _ell((-0.688, 3.49), 0.085, 0.03, 66.0),
                 _ell((-0.748, 3.325), 0.03, 0.021, 80.0), _ell((0.22, 3.865), 0.04, 0.02, -14.0)):
        pen.fill(blob, C["hair_light"], outline=False)                      # vệt bóng đứt quãng chạy theo vòm đỉnh đầu: mỗi bên một mảng dài kèm một chấm
    for side in (-1, 1):                                                # lông mày vẽ trên tóc, cong hiền
        e = np.array([side * ex, ey])
        pen.line([e + (-0.07 * side, 0.272), e + (0.02 * side, 0.292), e + (0.108 * side, 0.254)], 1.55, taper=(0.4, 0.4))
    for key in raised:
        forearm_front(key)
        hand(key)

    # ---------- 11. nơ
    b0 = np.array(S.get("bow", [-0.57, 3.83]))
    place = lambda pts, sgn: np.array([_rot(q, 16.0) for q in np.asarray(pts, float) * [sgn, 1.0]]) + b0
    for sgn in (-1, 1):
        loop = ring(seg((0.0, 0.03), (0.13, 0.15), (0.27, 0.15), (0.30, 0.0), (0.26, -0.14), (0.12, -0.13), (0.0, -0.03)))
        pen.fill(place(loop, sgn), C["bow"])
        pen.shade(Polygon(place(loop, sgn)).buffer(0), C["bow_shade"], -0.02, 0.035)
        pen.line(place([(0.06, 0.0), (0.19, 0.03)], sgn), 0.7, smooth=False)
    pen.fill(_ell(b0, 0.07, 0.08, 16.0), C["bow"])
