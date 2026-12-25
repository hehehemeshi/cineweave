"""Hai khung chèn nhìn xuống nền cỏ phủ sương giá của s2-1, vẽ bằng mã, cùng nét với phần nền nối thêm của các phông
(nền hai sắc thành mảng, bụi cỏ nét mực):

    tracks   dấu vó ngựa giẫm qua sương dẫn đi xa dần về góc trên bên phải, vệt máu khô ở gần (sh5). Nhìn từ tầm người
             đứng, chếch xuống; phông cao hơn khung 9:16 để máy ngước dần theo lối ngựa đi.
    map      tấm bản đồ Gerwin vạch bằng que trên sương (sh7), nhìn thẳng xuống: ngôi nhà ở dưới, toà tháp trên đồi ở trên,
             khu rừng ở giữa. Phông chỉ có ba thứ ấy; con đường vòng quanh rừng và lối đi thẳng xuyên rừng là các đoạn nét rời
             (map_road_*, map_way_*) cùng cây que (map_stick) để lúc dựng cho nét hiện dần theo đầu que.

    python tools/comic_ground.py [tracks] [map]      # -> art/comic/bg/<tên>.jpg, <tên>_soft.jpg, plates.json;
                                                     #    art/comic/ch/map_*.png, props.json (chỗ đặt từng đoạn nét)

Vẽ ở cỡ gấp đôi rồi thu lại cho nét mượt. Màu nền lấy theo phông door_dawn (sương giá lúc rạng đông).
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parents[1]
BG, CH = HERE / "art" / "comic" / "bg", HERE / "art" / "comic" / "ch"
K = 2                                                                     # vẽ ở cỡ gấp K lần
SOFT = 0.004                                                              # độ mờ của bản _soft (theo bề ngang), như comic_plates
# màu BGR, đo trên phông door_dawn / yard_dawn
LIGHT, SHADE, INK = (215, 205, 187), (196, 181, 163), (30, 26, 28)
EARTH, EARTH_HI = (84, 82, 78), (112, 108, 100)                           # chỗ sương bị cào/giẫm mất: cỏ úa và đất sẫm, lạnh
TROD = (181, 166, 149)                                                    # sương bị giẫm bết lại dọc lối ngựa đi
RIM = (247, 245, 240)                                                     # sương bị gạt dồn lên hai bên nét cào
BLOOD, BLOOD_HI = (30, 32, 62), (40, 42, 84)                              # máu khô
WOOD, WOOD_HI = (74, 104, 138), (104, 138, 172)                           # cây que


class Sheet:
    """Tờ giấy vẽ: toạ độ tính theo điểm ảnh của tranh ra (số thực), bên trong vẽ ở cỡ gấp K."""

    def __init__(self, w, h, rgba=False):
        self.w, self.h = w, h
        self.im = np.zeros((h * K, w * K, 3), np.uint8)
        self.a = np.zeros((h * K, w * K), np.uint8) if rgba else None

    def _pts(self, pts):
        return np.round(np.asarray(pts, np.float32) * K * 16).astype(np.int32)

    def poly(self, pts, colour):
        cv2.fillPoly(self.im, [self._pts(pts)], colour, cv2.LINE_AA, 4)
        if self.a is not None:
            cv2.fillPoly(self.a, [self._pts(pts)], 255, cv2.LINE_AA, 4)

    def line(self, pts, colour, width, closed=False):
        t = max(1, int(round(width * K)))
        cv2.polylines(self.im, [self._pts(pts)], closed, colour, t, cv2.LINE_AA, 4)
        if self.a is not None:
            cv2.polylines(self.a, [self._pts(pts)], closed, 255, t, cv2.LINE_AA, 4)

    def out(self):
        im = cv2.resize(self.im, (self.w, self.h), interpolation=cv2.INTER_AREA)
        if self.a is None:
            return im
        return np.dstack([im, cv2.resize(self.a, (self.w, self.h), interpolation=cv2.INTER_AREA)])


def smooth(pts, n=3):
    """Bo tròn một đường gấp khúc (Chaikin)."""
    p = np.asarray(pts, np.float32)
    for _ in range(n):
        q, r = 0.75 * p[:-1] + 0.25 * p[1:], 0.25 * p[:-1] + 0.75 * p[1:]
        p = np.vstack([p[:1], np.stack([q, r], 1).reshape(-1, 2), p[-1:]])
    return p


def resample(pts, step):
    """Chia lại đường thành các điểm cách đều step."""
    p = np.asarray(pts, np.float32)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    t = np.arange(0, d[-1] + step * 0.5, step)
    return np.stack([np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])], 1)


def shaky(pts, rng, amp, every=6):
    """Nét tay: lệch ngang hướng đi một chút, đổi chậm dọc đường (pts đã chia đều)."""
    p = np.asarray(pts, np.float32)
    n = len(p)
    k = max(3, n // every + 2)
    off = np.interp(np.arange(n), np.linspace(0, n - 1, k), rng.uniform(-amp, amp, k))
    d = np.gradient(p, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
    return p + nrm * off[:, None]


def ribbon(pts, half):
    """Dải có bề rộng thay đổi dọc đường pts (half: nửa bề rộng tại từng điểm) -> đa giác."""
    p = np.asarray(pts, np.float32)
    d = np.gradient(p, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
    half = np.broadcast_to(np.asarray(half, np.float32), (len(p),))[:, None]
    return np.vstack([p + nrm * half, (p - nrm * half)[::-1]])


def frost(w, h, rng, cell, squash=1.0, share=0.42):
    """Nền sương hai sắc thành mảng mềm (như grass_below của comic_plates). cell: cỡ mảng (px); squash < 1: mảng dẹt ngang."""
    def field(c):
        gh, gw = int(h / (c * squash)) + 3, int(w / c) + 3
        return cv2.resize(rng.standard_normal((gh, gw)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    n = field(cell) + 0.45 * field(cell * 0.47)
    m = 1 / (1 + np.exp(-(n - np.quantile(n, 1 - share)) / 0.03))
    return m                                                                 # 0 = sáng, 1 = sẫm


def tuft(sh, x, y, s, rng, colour=INK):
    """Một bụi cỏ nét mực: vài ngọn cỏ mảnh, hơi cong, xoè ra từ gốc (x, y), cao cỡ s."""
    n = rng.integers(4, 8)
    for i in range(n):
        k = (i - (n - 1) / 2) / max(1, (n - 1) / 2)                          # -1 (ngọn ngoài cùng bên trái) .. 1
        a = math.radians(-90 + k * rng.uniform(30, 46) + rng.uniform(-5, 5))
        ln = s * rng.uniform(0.55, 1.0) * (1 - 0.25 * abs(k))
        bx = x + k * s * 0.20
        bend = 0.30 * k + rng.uniform(-0.12, 0.12)
        t = np.linspace(0, 1, 8)
        px = bx + math.cos(a) * ln * t + bend * ln * t * t * 0.45
        py = y + math.sin(a) * ln * t
        sh.poly(ribbon(np.stack([px, py], 1), s * 0.026 * (1 - t) ** 0.7 + 0.5), colour)


def ground(sh, m):
    """Tô nền hai sắc theo mặt nạ m (cỡ tranh ra)."""
    m = cv2.resize(m, (sh.w * K, sh.h * K), interpolation=cv2.INTER_CUBIC)[..., None]
    sh.im[:] = np.clip(np.array(LIGHT, np.float32) * (1 - m) + np.array(SHADE, np.float32) * m, 0, 255).astype(np.uint8)


def save_plate(name, im, meta):
    cv2.imwrite(str(BG / f"{name}.jpg"), im, [cv2.IMWRITE_JPEG_QUALITY, 92])
    soft = cv2.GaussianBlur(cv2.resize(im, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA), (0, 0), SOFT * im.shape[1] / 2)
    cv2.imwrite(str(BG / f"{name}_soft.jpg"), soft, [cv2.IMWRITE_JPEG_QUALITY, 88])
    h, w = im.shape[:2]
    meta[name] = dict(base=h / w, top=0.0, bottom=0.0)
    print(name, w, h)


# ---------------------------------------------------------------- dấu vó ngựa
class View:
    """Máy nhìn chếch xuống mặt đất từ độ cao hc (mét): điểm (x ngang, d ra xa) trên mặt đất -> điểm ảnh."""

    def __init__(self, w, h, hc=2.0, near=1.25, far=13.0):
        self.w, self.h, self.hc = w, h, hc
        a0, a1 = math.atan(hc / near), math.atan(hc / far)                   # góc dưới đường chân trời của mép dưới, mép trên
        self.p = (a0 + a1) / 2
        self.F = (h / 2) / math.tan((a0 - a1) / 2)

    def __call__(self, x, d):
        x, d = np.asarray(x, np.float32), np.asarray(d, np.float32)
        zc = d * math.cos(self.p) + self.hc * math.sin(self.p)
        up = d * math.sin(self.p) - self.hc * math.cos(self.p)
        return np.stack([self.w / 2 + self.F * x / zc, self.h / 2 - self.F * up / zc], -1)

    def px(self, d):
        """Một mét ngang ở khoảng cách d dài bao nhiêu điểm ảnh."""
        return self.F / (d * math.cos(self.p) + self.hc * math.sin(self.p))

    def back(self, sx, sy):
        """Điểm ảnh -> điểm trên mặt đất."""
        ty = (self.h / 2 - sy) / self.F                                      # = up / zc
        d = self.hc * (math.cos(self.p) + ty * math.sin(self.p)) / (math.sin(self.p) - ty * math.cos(self.p))
        zc = d * math.cos(self.p) + self.hc * math.sin(self.p)
        return (sx - self.w / 2) * zc / self.F, d


def hoof(size, rng):
    """Một dấu móng ngựa trên mặt đất (mét), mũi móng hướng +d: mảng tròn bầu, khuyết một khe chữ V ở gót (chỗ lòng móng
    không chạm đất nên sương còn nguyên)."""
    L, Wd = size, size * rng.uniform(0.86, 0.96)
    gap = math.radians(rng.uniform(17, 24))                                  # nửa góc mở của khe ở gót
    t = np.linspace(-math.pi / 2 + gap, 3 * math.pi / 2 - gap, 30)
    outer = np.stack([Wd / 2 * np.cos(t), L / 2 * np.sin(t)], 1)
    tip = L * rng.uniform(0.02, 0.10)                                        # khe ăn sâu tới gần giữa móng
    notch = np.array([(-Wd * 0.035, tip - L * 0.03), (0, tip), (Wd * 0.035, tip - L * 0.03)])
    return np.vstack([outer, notch])


def tracks(seed=21, w=2160, h=4800):
    rng = np.random.default_rng(seed)
    sh, V = Sheet(w, h), View(w, h)
    # nền: vẽ mảng sương trên mặt đất rồi chiếu lên ảnh, để mảng xa thì nhỏ và dẹt
    gs = 96                                                                  # px cho mỗi mét của tấm nền phẳng
    xs, ys = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    gx, gd = V.back(xs, ys)
    flat = frost(int(16 * gs), int(15 * gs), rng, cell=0.62 * gs, share=0.40)
    m = cv2.remap(flat, ((gx + 8) * gs).astype(np.float32), (gd * gs).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    ground(sh, cv2.GaussianBlur(m, (0, 0), 1.2))

    # lối ngựa đi: từ sát chân người nhìn, chếch dần sang phải rồi xa hút về góc trên bên phải
    path = smooth([(-0.42, 0.9), (-0.30, 2.0), (-0.05, 3.3), (0.45, 5.0), (1.15, 7.2), (2.0, 9.8), (3.1, 13.5)], 4)
    path = resample(path, 0.05)
    dist = np.r_[0, np.cumsum(np.hypot(*np.diff(path, axis=0).T))]
    head = np.gradient(path, axis=0)
    head /= np.hypot(head[:, 0], head[:, 1])[:, None]
    side = np.stack([head[:, 1], -head[:, 0]], 1)                            # sang phải của hướng đi

    def at(s, off):
        """Điểm cách đầu lối đi s mét, lệch ngang off mét; kèm hướng đi (rad, 0 = +d)."""
        i = min(len(path) - 1, int(np.searchsorted(dist, s)))
        return path[i] + side[i] * off, math.atan2(head[i, 0], head[i, 1])

    # sương bị giẫm bết lại thành một dải sẫm hơn dọc lối đi, mép lượn không đều
    n = len(path)
    wob = lambda amp, k: cv2.GaussianBlur(np.interp(np.arange(n), np.linspace(0, n - 1, k), rng.uniform(-amp, amp, k))[None].astype(np.float32),
                                          (0, 0), n / k / 3)[0]            # lượn mềm, không gãy góc
    left = path - side * (0.60 + wob(0.13, 26))[:, None]
    right = path + side * (0.60 + wob(0.13, 26))[:, None]
    band = np.vstack([left, right[::-1]])
    sh.poly(V(band[:, 0], band[:, 1]), TROD)

    # dấu móng: mỗi con ngựa một hàng, bước đều; xa dần thì nhỏ lại và dày thành một vệt
    prints = []
    for horse in range(7):
        off = rng.uniform(-0.44, 0.44)
        s = rng.uniform(0.0, 0.7)
        stride = rng.uniform(0.62, 0.80)
        k = 0
        while s < dist[-1]:
            (x, d), th = at(s, off + (0.075 if k % 2 else -0.075) + rng.uniform(-0.03, 0.03))
            prints.append((d, x, th + rng.uniform(-0.22, 0.22), rng.uniform(0.125, 0.145)))
            s += stride * rng.uniform(0.42, 0.58)
            k += 1
    def put(pts, x, d, th):
        """Hình trên mặt đất (mét, quanh gốc, mũi hướng +d) xoay theo hướng th, đặt tại (x, d) -> điểm ảnh."""
        c, s_ = math.cos(th), math.sin(th)
        return V(x + pts[:, 0] * c + pts[:, 1] * s_, d - pts[:, 0] * s_ + pts[:, 1] * c)

    def blob(r, m=10, rough=0.3, fine=4):
        """Mảng tròn méo, mép lượn mềm: m điểm mốc lệch ngẫu nhiên, nội suy thành m * fine điểm."""
        k = rng.uniform(1 - rough, 1 + rough, m)
        t = np.linspace(0, 2 * np.pi, m * fine, endpoint=False)
        rr = np.interp(t, np.linspace(0, 2 * np.pi, m + 1), np.r_[k, k[0]])
        rr = np.convolve(np.r_[rr[-fine:], rr, rr[:fine]], np.ones(fine) / fine, "same")[fine:-fine]
        return np.stack([np.cos(t), np.sin(t)], 1) * (r * rr)[:, None]

    # vụn đất, vụn sương và nét cỏ rạp rải trong lối đi (vẽ trước dấu móng)
    for _ in range(420):
        sdist, off = rng.uniform(0, dist[-1]), rng.uniform(-0.62, 0.62)
        (x, d), th = at(sdist, off)
        k = V.px(d)
        if k < 150:                                                          # xa quá thì không thấy nữa
            continue
        kind = rng.random()
        if kind < 0.28:                                                      # mấy ngọn cỏ bị giẫm rạp theo hướng ngựa đi
            n = rng.integers(2, 4)
            turn = th + rng.uniform(-0.6, 0.6)
            for j in range(n):
                ln, sx = rng.uniform(0.035, 0.065), (j - (n - 1) / 2) * 0.016
                tt = np.linspace(0, 1, 6)
                seg = np.stack([sx + 0.012 * (j - 1) * tt * tt, ln * tt], 1)
                sh.poly(put(ribbon(seg, 0.0045 * (1 - tt) ** 0.7 + 0.0008), x, d, turn), INK)
        elif kind < 0.62:                                                    # cục đất nhỏ văng ra
            pg = put(blob(rng.uniform(0.010, 0.022), 7), x, d, 0)
            sh.poly(pg, EARTH)
            sh.line(pg, INK, float(np.clip(k * 0.005, 1.2, 3.2)), closed=True)
        else:                                                                # mảng sương còn sót, trắng hơn
            pg = put(blob(rng.uniform(0.03, 0.07), 9, 0.30) * (1.6, 1.0), x, d, 0)
            sh.poly(pg, LIGHT)

    kept = []
    for d, x, th, size in sorted(prints, reverse=True):                      # xa vẽ trước
        if np.hypot(x - 0.30, d - 2.05) < 0.27:                              # chừa chỗ cho vệt máu
            continue
        if any(abs(d - d2) < 0.15 and abs(x - x2) < 0.15 for d2, x2 in kept):
            continue                                                         # hai dấu chồng lên nhau thì bỏ bớt một
        kept.append((d, x))
        u = hoof(size, rng)
        m = len(u) - 3                                                       # nét tay: không tròn đều (lệch chậm dọc viền)
        u[:m] *= np.interp(np.arange(m), np.linspace(0, m - 1, 6), rng.uniform(0.94, 1.06, 6))[:, None]
        p = put(u, x, d, th)
        if not (-200 < p[:, 0].mean() < w + 200 and -200 < p[:, 1].mean() < h + 200):
            continue
        lw = V.px(d) * 0.0105                                                # nét mực: gần thì đậm
        if lw < 2.0:                                                         # xa: chỉ còn một chấm sẫm, không viền
            sh.poly(p, tuple(int(0.6 * e + 0.4 * i) for e, i in zip(EARTH, INK)))
            continue
        if lw > 2.6:                                                         # sương bị dồn lên thành gờ trắng trước mũi móng
            t = np.linspace(math.radians(18), math.radians(162), 14)
            lip = np.vstack([np.stack([size * 0.50 * np.cos(t), size * 0.52 * np.sin(t)], 1),
                             np.stack([size * 0.60 * np.cos(t[::-1]), size * (0.60 + 0.06 * np.sin(t[::-1])) * np.sin(t[::-1])], 1)])
            pl = put(lip, x, d, th)
            sh.poly(pl, RIM)
            sh.line(pl, INK, min(lw * 0.5, 3.0), closed=True)
        sh.poly(p, EARTH)
        sh.line(p, INK, min(lw, 7.0), closed=True)
        if lw > 3.2:                                                         # gần: vành móng in sâu hơn ở phía mũi, vài nét gạch trong lòng dấu
            t = np.linspace(math.radians(25), math.radians(155), 12)
            sh.line(put(np.stack([size * 0.33 * np.cos(t), size * 0.36 * np.sin(t)], 1), x, d, th), INK, lw * 0.55)
            for sx in (-0.26, 0.24):
                sh.line(put(np.array([(size * sx, -size * 0.16), (size * (sx + 0.03), size * 0.05)]), x, d, th), INK, lw * 0.4)

    # bụi cỏ phủ sương hai bên lối đi (gần thì to); trong lối đi cỏ đã bị giẫm rạp nên không vẽ
    spots = []
    for _ in range(900):
        sx, sy = rng.uniform(0, w), rng.uniform(0, h)
        x, d = V.back(sx, sy)
        i = int(np.argmin(np.hypot(path[:, 0] - x, path[:, 1] - d)))
        size = float(np.clip(V.px(d) * 0.115, 14, 130))
        if np.hypot(path[i, 0] - x, path[i, 1] - d) < 0.80 or any(np.hypot(sx - a, sy - b) < 2.6 * max(size, c) for a, b, c in spots):
            continue
        if np.hypot(x - 0.30, d - 2.05) < 0.34:                              # chừa chỗ cho vệt máu
            continue
        spots.append((sx, sy, size))
    for sx, sy, size in sorted(spots, key=lambda t: t[1]):
        tuft(sh, sx, sy, size, rng)

    # vệt máu khô bên lối đi, ngay gần: một mảng loang không đều và vài giọt quanh nó
    bx, bd = 0.30, 2.05
    for (ox, od, r) in [(0, 0, 0.100), (0.125, 0.085, 0.026), (-0.105, 0.115, 0.019), (0.045, -0.140, 0.016), (0.175, -0.035, 0.012),
                        (-0.150, -0.050, 0.010)]:
        m = 36 if r > 0.05 else 14
        t = np.linspace(0, 2 * np.pi, m, endpoint=False)
        k = 13 if r > 0.05 else 6
        rr = r * (1 + (0.30 if r > 0.05 else 0.18) * np.interp(t, np.linspace(0, 2 * np.pi, k), np.r_[(q := rng.uniform(-1, 1, k - 1)), q[0]]))
        g = np.stack([bx + ox + rr * np.cos(t) * 1.18, bd + od + rr * np.sin(t)], 1)
        p = V(g[:, 0], g[:, 1])
        sh.poly(p, BLOOD)
        sh.line(p, INK, 4.5 if r > 0.05 else 3.0, closed=True)
        if r > 0.05:                                                         # chỗ máu đọng dày: mảng sáng hơn bên trong
            g2 = np.stack([bx + ox - 0.014 + rr * 0.52 * np.cos(t) * 1.18, bd + od + 0.014 + rr * 0.46 * np.sin(t)], 1)
            sh.poly(V(g2[:, 0], g2[:, 1]), BLOOD_HI)
    return sh.out()


# ---------------------------------------------------------------- tấm bản đồ vạch trên sương
def groove(sh, p, half, rng, caps=(True, True), crumbs=True):
    """Vẽ rãnh cào theo đường p (điểm cách đều) với nửa bề rộng half: vành sương trắng bị gạt dồn hai bên, hai mép viền mực,
    lòng rãnh sẫm. caps: có viền ngang ở đầu/cuối không (các đoạn nối tiếp nhau thì không, để rãnh liền một mạch)."""
    width = float(np.mean(half)) * 2
    ink = max(3.0, width * 0.20)
    d = np.gradient(p, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
    lft, rgt = p + nrm * half[:, None], p - nrm * half[:, None]
    sh.poly(ribbon(p, half + width * 0.42), RIM)
    for side in (lft, rgt):
        sh.line(side, INK, ink)
    for on, i in zip(caps, (0, -1)):
        if on:
            sh.line([lft[i], rgt[i]], INK, ink)
    sh.poly(np.vstack([lft, rgt[::-1]]), EARTH)
    if len(p) > 4:
        sh.poly(ribbon(p[1:-1] + (width * 0.10, -width * 0.10), half[1:-1] * 0.30), EARTH_HI)   # vệt sáng trong lòng rãnh
    if crumbs:                                                               # vụn sương văng ra hai bên
        for i in range(1, len(p) - 1):
            if rng.random() < 0.80:
                continue
            c = p[i] + nrm[i] * (half[i] + width * rng.uniform(0.75, 1.5)) * rng.choice((-1, 1))
            r = width * rng.uniform(0.12, 0.24)
            t = np.linspace(0, 2 * np.pi, 9, endpoint=False)
            blob = c + np.stack([np.cos(t), np.sin(t)], 1) * r * rng.uniform(0.75, 1.25, (9, 1))
            sh.poly(blob, RIM)
            sh.line(blob, INK, 2.2, closed=True)


def hand(pts, rng, width):
    """Đường vạch tay: chia đều, lệch nhẹ, bề rộng đổi dọc đường (que ấn nặng nhẹ khác nhau), hai đầu thon lại.
    -> (điểm, nửa bề rộng)."""
    p = shaky(resample(pts, 9), rng, width * 0.20, every=5)
    n = len(p)
    slow = np.interp(np.arange(n), np.linspace(0, n - 1, max(3, n // 9 + 2)), rng.uniform(0.74, 1.12, max(3, n // 9 + 2)))
    half = width / 2 * slow * (1 + rng.uniform(-0.07, 0.07, n))
    k = min(3, n // 2)
    half[:k] *= np.linspace(0.5, 0.95, k)
    half[-k:] *= np.linspace(0.95, 0.5, k)
    return p, half


def scratch(sh, pts, rng, width, crumbs=True):
    """Một nét que cào qua lớp sương."""
    p, half = hand(pts, rng, width)
    groove(sh, p, half, rng, crumbs=crumbs)
    return p


def crop(rgba, pad=6):
    """Cắt sát phần có nét; trả về (ảnh, x0, y0)."""
    ys, xs = np.where(rgba[..., 3] > 8)
    x0, x1, y0, y1 = max(0, xs.min() - pad), xs.max() + pad + 1, max(0, ys.min() - pad), ys.max() + pad + 1
    return rgba[y0:y1, x0:x1], x0, y0


def map_(seed=8, w=2160, h=3840, parts=14):
    rng = np.random.default_rng(seed)
    sh = Sheet(w, h)
    ground(sh, frost(w, h, rng, cell=560, share=0.36))
    X, Y = lambda u: u * w, lambda v: v * h
    P = lambda *uv: [(X(u), Y(v)) for u, v in uv]
    W1 = 30                                                                  # bề rộng nét que
    # Bố cục: tấm bản đồ nằm ở hai phần ba trên của khung; phần dưới để trống cho phụ đề và cây que đi vào.
    hx, hy, hs = 0.50, 0.690, 0.055                                          # ngôi nhà: một ô vuông có mái nhọn
    tx, ty = 0.53, 0.190                                                     # toà tháp trên đồi
    road = smooth(P((hx - hs - 0.02, hy + 0.012), (0.300, 0.655), (0.150, 0.560), (0.095, 0.420), (0.130, 0.285), (0.250, 0.215),
                    (tx - 0.135, ty + 0.040)), 4)
    way = P((hx + 0.004, hy - hs * 0.95 - 0.020), (0.512, 0.520), (0.520, 0.350), (tx - 0.004, ty + 0.014))
    woods = [(0.42, 0.420, 1.0), (0.57, 0.405, 1.1), (0.70, 0.430, 0.95), (0.36, 0.515, 0.95), (0.64, 0.520, 1.05),
             (0.76, 0.530, 0.9), (0.46, 0.320, 0.9), (0.65, 0.325, 0.95), (0.33, 0.345, 0.85)]
    marks = []                                                               # mọi nét đã vạch, để bụi cỏ tránh ra

    def draw(pts, width, crumbs=True):
        marks.append(scratch(sh, pts, rng, width, crumbs))

    lines = {name: hand(pts, np.random.default_rng(seed * 10 + i), W1 * 1.12) for i, (name, pts) in enumerate((("map_road", road), ("map_way", way)))}
    # bụi cỏ: quanh rìa to, trong lòng bản đồ vài bụi nhỏ; không bụi nào chạm vào nét vạch
    keep_off = np.vstack([resample(P((hx - hs, hy - hs), (hx + hs, hy - hs), (hx + hs, hy + hs), (hx - hs, hy + hs)), 30),
                          resample(P((tx - 0.17, ty + 0.045), (tx, ty - 0.11), (tx + 0.17, ty + 0.045)), 30)]
                         + [np.array(P((u, v))) for u, v, _ in woods] + [pp for pp, _ in lines.values()])
    spots = []
    for _ in range(600):
        u, v = rng.uniform(0.02, 0.98), rng.uniform(0.03, 0.99)
        inner = 0.06 < u < 0.94 and 0.10 < v < 0.76
        size = rng.uniform(70, 105) if inner else rng.uniform(120, 185)
        x, y = X(u), Y(v)
        if np.hypot(keep_off[:, 0] - x, keep_off[:, 1] - y).min() < size * 1.9 or any(np.hypot(x - a, y - b) < 3.0 * max(size, c) for a, b, c in spots):
            continue
        if inner and len([1 for a, b, c in spots if c < 110]) >= 5:
            continue
        spots.append((x, y, size))
    for x, y, size in sorted(spots, key=lambda t: t[1]):
        tuft(sh, x, y, size, rng)
    # ngôi nhà
    draw(P((hx - hs, hy + hs * 0.5), (hx - hs, hy - hs * 0.35), (hx, hy - hs * 0.95), (hx + hs, hy - hs * 0.35),
           (hx + hs, hy + hs * 0.5), (hx - hs, hy + hs * 0.5)), W1)
    # toà tháp có lỗ châu mai, đứng trên một quả đồi
    draw(smooth(P((tx - 0.17, ty + 0.045), (tx - 0.09, ty + 0.006), (tx, ty - 0.008), (tx + 0.09, ty + 0.006), (tx + 0.17, ty + 0.045)), 3), W1)
    a, b, c = 0.050, 0.122, 0.098                                            # nửa bề ngang tháp, đỉnh tường, đáy khe châu mai
    draw(P((tx - a, ty - 0.016), (tx - a, ty - b), (tx - a * 0.36, ty - b), (tx - a * 0.36, ty - c), (tx + a * 0.36, ty - c),
           (tx + a * 0.36, ty - b), (tx + a, ty - b), (tx + a, ty - 0.016)), W1 * 0.85)
    # khu rừng: một cụm cây vạch vội (thân + hai tầng lá chữ V ngược)
    for (u, v, k) in woods:
        u += rng.uniform(-0.01, 0.01)
        a = 0.034 * k
        draw(P((u, v + a * 1.1), (u, v - a * 1.2)), W1 * 0.8, crumbs=False)
        for dv, wd in ((-0.75, 0.75), (0.15, 1.0)):
            draw(P((u - a * wd, v + a * (dv + 0.55)), (u, v + a * (dv - 0.35)), (u + a * wd, v + a * (dv + 0.55))), W1 * 0.8, crumbs=False)
    base = sh.out()

    # hai nét đường: mỗi nét là một đường vạch liền, cắt thành nhiều đoạn nối tiếp (hình cắt rời) để lúc dựng cho hiện dần
    props, pieces = {}, []
    for name, n in (("map_road", parts), ("map_way", max(6, parts * 2 // 3))):
        line, half = lines[name]
        cuts = np.linspace(0, len(line) - 1, n + 1).astype(int)
        ends = []
        for i in range(n):
            layer = Sheet(w, h, rgba=True)
            sl = slice(max(0, cuts[i] - 1), cuts[i + 1] + 1)
            groove(layer, line[sl], half[sl], np.random.default_rng(seed * 100 + i), caps=(i == 0, i == n - 1))
            im, x0, y0 = crop(layer.out())
            key = f"{name}_{i + 1}"
            cv2.imwrite(str(CH / f"{key}.png"), im)
            props[key] = dict(plate="map", u=round((x0 + im.shape[1] / 2) / w, 5), v=round((y0 + im.shape[0]) / h, 5), h=round(im.shape[0] / w, 5))
            ends.append([round(float(line[cuts[i + 1]][0]) / w, 5), round(float(line[cuts[i + 1]][1]) / h, 5)])
            pieces.append((im, x0, y0))
        props[name] = dict(plate="map", n=n, start=[round(float(line[0][0]) / w, 5), round(float(line[0][1]) / h, 5)], ends=ends)

    # cây que: thẳng đứng, đầu que ở giữa đáy ảnh (gốc xoay của hình cắt), dài quá khung để bàn tay nằm ngoài khung
    sw, shh = 120, 4000
    st = Sheet(sw, shh, rgba=True)
    yy = np.linspace(shh - 4, 0, 64)
    xx = sw / 2 + 9 * np.sin(yy / 310.0) + 5 * np.sin(yy / 97.0 + 1.0)
    half = np.interp(yy, [0, shh - 220, shh - 4], [14, 10, 2.5])
    body = ribbon(np.stack([xx, yy], 1), half)
    st.line(body, INK, 5.0, closed=True)
    st.poly(body, WOOD)
    st.poly(ribbon(np.stack([xx - 3, yy], 1)[2:-1], half[2:-1] * 0.30), WOOD_HI)
    for y in (shh - 700, shh - 1500, shh - 2150, shh - 2900, shh - 3500):    # mấu que
        i = int(np.argmin(np.abs(yy - y)))
        st.line([(xx[i] - half[i], y), (xx[i] + half[i] * 0.2, y + 9)], INK, 3.0)
    cv2.imwrite(str(CH / "map_stick.png"), st.out())
    props["map_stick"] = dict(plate="map", h=round(shh / w, 5))

    full = base.copy()                                                       # bản xem thử: phông + mọi đoạn nét
    for im, x0, y0 in pieces:
        a = im[..., 3:4].astype(np.float32) / 255
        roi = full[y0:y0 + im.shape[0], x0:x0 + im.shape[1]]
        roi[:] = (roi * (1 - a) + im[..., :3] * a).astype(np.uint8)
    return base, props, full


def main():
    args = sys.argv[1:]
    names = [a for a in args if a in ("tracks", "map")] or ["tracks", "map"]
    meta = json.loads((BG / "plates.json").read_text())
    props = json.loads((CH / "props.json").read_text())
    if "tracks" in names:
        save_plate("tracks", tracks(), meta)
    if "map" in names:
        base, pr, full = map_()
        save_plate("map", base, meta)
        props.update(pr)
        if "--preview" in args:
            cv2.imwrite(args[args.index("--preview") + 1], cv2.resize(full, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA))
    (BG / "plates.json").write_text(json.dumps(meta, indent=1))
    (CH / "props.json").write_text(json.dumps(props, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
