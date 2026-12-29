"""Thân trên của người lớn, vẽ bằng bút ở từng khung: áo, vai, bắp tay, khuỷu, cẳng tay, cổ tay, bàn tay.

    g = Grown(pack)            gói con rối có meta["upper"] (derive.py ghi vào); dùng y như Puppet: g.render(pose), g.layers(pose)

Tay cắt từ hình trẻ em rồi kéo dài ra thì không có vai, không có khuỷu và bàn tay bé xíu, người dùng nhìn vào là thấy "bị tật".
Ở đây cánh tay có hai đốt xương thật: bề dày và độ dài mỗi đốt không đổi ở mọi góc, vai áo và tay áo là một mảng liền, nét viền
tính thẳng từ khoảng cách nên trơn ở mọi cỡ. Bàn tay là một hình duy nhất xoè, khép, xoay dần, không có lúc nào phải đổi hình.

meta["upper"], độ dài theo điểm ảnh tờ mẫu:
    torso        nửa viền áo bên phải [[x tính từ trục, y, 1 nếu là góc nhọn]...] từ cổ xuống gấu
    collar       [bán kính ngang, bán kính dọc, y tâm, bề rộng cổ áo]
    hem          bề cao của bo gấu áo
    armpit       hoành độ y mà nét sườn áo bắt đầu hiện ra trên cánh tay
    shoulder     [x tính từ trục, y] tâm khớp vai;  bones [bắp tay, cẳng tay tới hết cổ tay áo]
    r            bán kính tay [[u, bán kính]...], u = 0 ở vai, 1 ở hết cổ tay áo;  cuff: bề cao bo cổ tay
    hand         cỡ bàn tay (1 = dài khoảng 31 điểm khi xoè)
    cloth, cloth_shade, skin, skin_shade     màu
Tư thế một tay (góc tính bằng độ):
    up      bắp tay so với phương thẳng đứng: 0 buông thẳng, 90 ngang vai, 180 giơ thẳng
    elbow   cẳng tay gập thêm so với bắp tay: dương = gập lên, âm = gập vào phía thân
    hand    cổ tay gập thêm, cùng chiều với elbow
    roll    xoay cổ tay: 1 = lòng bàn tay hướng ra trước, ngón cái ở phía trên; -1 = mu bàn tay hướng ra trước; 0 = nhìn cạnh bàn tay
    open    0 = các ngón khép, thả lỏng; 1 = xoè;  curl  0 = ngón duỗi, 1 = co lại;  thumb  0 = ngón cái khuất, 1 = thấy đủ
    front   true: cẳng tay và bàn tay nằm trước thân áo
"""
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from cineweave.animation.character import ink
from cineweave.animation.character.puppet import Puppet, _smoothstep

REST = dict(up=24.0, elbow=-10.0, hand=-4.0, roll=-0.85, open=0.0, curl=0.0, thumb=1.0, front=False)


def smin(a, b, r):
    """Hợp hai hình có góc lõm vuốt tròn bán kính r."""
    h = np.maximum(r - np.abs(a - b), 0.0) / r
    return np.minimum(a, b) - h * h * r * 0.25


def smax(a, b, r):
    return -smin(-a, -b, r)


def true(d, k):
    """Sau khi vuốt tròn, số đo ở góc lõm không còn là khoảng cách thật nên nét viền ở đó phình ra: chia cho độ dốc để nét dày đều trở lại."""
    gy, gx = np.gradient(d)
    return np.where(np.abs(d) < 4.0, d / np.clip(np.hypot(gx, gy) * k, 0.03, 1.0), d)


def capsule(x, y, a, b, ra, rb):
    """Khoảng cách tới viền một ngón: hai đầu tròn bán kính ra, rb."""
    d = np.subtract(b, a).astype(np.float32)
    t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / max(float(d @ d), 1e-6), 0.0, 1.0)
    return np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1]) - (ra + (rb - ra) * t), t


class Canvas:
    """Một lớp trong suốt; mọi hình phủ lên bằng độ phủ 0..1 nên mép tự mềm đúng một điểm ảnh."""

    def __init__(self, shape):
        self.rgb = np.zeros((*shape, 3), np.float32) + np.array(ink.INK, np.float32)
        self.a = np.zeros(shape, np.float32)

    def put(self, cover, colour, win=np.s_[:, :]):
        rows = np.flatnonzero(cover.any(1))
        if not len(rows):
            return
        cover = cover[rows[0]:rows[-1] + 1]                                 # chỉ đụng tới ô có hình: nhanh hơn nhiều, ảnh ra y hệt
        cols = np.flatnonzero(cover.any(0))
        cover = cover[:, cols[0]:cols[-1] + 1]
        y, x = (win[0].start or 0) + rows[0], (win[1].start or 0) + cols[0]
        win = np.s_[y:y + cover.shape[0], x:x + cover.shape[1]]
        a0 = self.a[win]
        a1 = cover + a0 * (1.0 - cover)
        k = np.where(a1 > 1e-5, cover / np.maximum(a1, 1e-5), 0.0)[..., None]
        self.rgb[win] = self.rgb[win] * (1.0 - k) + np.array(colour, np.float32) * k
        self.a[win] = a1

    def rgba(self):
        return np.dstack([np.clip(np.round(self.rgb), 0, 255), np.round(np.clip(self.a, 0, 1) * 255)]).astype(np.uint8)


def figure(pack):
    """Con rối đúng loại cho một gói: người lớn có thân trên vẽ bằng bút, trẻ em là hình cắt."""
    return (Grown if "upper" in pack["meta"] else Puppet)(pack)


class Grown(Puppet):
    def __init__(self, pack):
        super().__init__(pack)
        u = self.u = self.meta["upper"]
        ax, m, k = self.meta["axis_x"], self.margin, self.k
        reach = sum(u["bones"]) + 42.0 * u["hand"]                          # vùng vẽ vừa đủ cho cánh tay duỗi hết về mọi phía
        half = min(u["shoulder"][0] + reach, ax + m, self.W / k - m - ax)
        self.box = (ax - half, max(u["shoulder"][1] - 5.0 - reach, -m), ax + half, max(max(p[1] for p in u["torso"]) + 14.0, u["shoulder"][1] + reach))
        x0, y0 = round((self.box[0] + m) * k), round((self.box[1] + m) * k)
        w, h = round((self.box[2] - self.box[0]) * k), min(round((self.box[3] - self.box[1]) * k), self.H - y0)
        self.at, self.shape = (x0, y0), (h, w)
        self.gx = ((np.arange(w) + x0 + 0.5) / k - m - ax).astype(np.float32)[None, :]                    # tính từ trục
        self.gy = ((np.arange(h) + y0 + 0.5) / k - m).astype(np.float32)[:, None]
        self.torso = self._torso(u["torso"])

    # ------------------------------------------------ hình học
    def _torso(self, half):
        """Khoảng cách tới viền áo (âm = bên trong), đo trên lưới mịn gấp ba rồi lấy trung bình cho trơn."""
        c = ink.curve([list(p) for p in half], closed=False, step=0.4)
        pts = np.vstack([c, (c * (-1, 1))[::-1]])
        n, (h, w) = 3, self.shape
        q = self.k * n
        px = (pts[:, 0] - (self.gx[0, 0] - 0.5 / self.k)) * q, (pts[:, 1] - (self.gy[0, 0] - 0.5 / self.k)) * q
        im = Image.new("1", (w * n, h * n))
        ImageDraw.Draw(im).polygon(list(zip(*px)), fill=1)
        M = np.asarray(im)
        d = np.where(M, 0.5 - ndimage.distance_transform_edt(M), ndimage.distance_transform_edt(~M) - 0.5) / q
        return d.reshape(h, n, w, n).mean((1, 3)).astype(np.float32)

    def bones(self, **arm):
        """Vai, khuỷu, cổ tay, đầu ngón giữa của một tay, x tính từ trục ra ngoài."""
        a = dict(REST, **{k: v for k, v in arm.items() if v is not None})
        u = self.u
        q = min(max((a["up"] - 26.0) / 104.0, 0.0), 1.0)
        rise = q ** 3 * (q * (6.0 * q - 15.0) + 10.0)                       # gia tốc cũng liền, nên không khựng; giơ tay thì vai nhấc lên và khép vào, như người thật
        S = np.array(u["shoulder"], float) + np.array([-2.0, -8.0]) * rise
        way = lambda deg: np.array([math.sin(math.radians(deg)), math.cos(math.radians(deg))])
        E = S + u["bones"][0] * way(a["up"])
        W = E + u["bones"][1] * way(a["up"] + a["elbow"])
        out = way(a["up"] + a["elbow"] + a["hand"])
        return dict(S=S, E=E, W=W, tip=W + out * 28.0 * u["hand"], fore=way(a["up"] + a["elbow"]), palm=out, pose=a)

    @staticmethod
    def _soft(b):
        """Bán kính vuốt tròn chỗ tay nối với thân: buông tay thì nách gọn, giơ tay thì vai và nách thoải hơn."""
        return 8.0 + 7.0 * _smoothstep(np.float64(b["pose"]["up"]), 45.0, 85.0) + 9.0 * _smoothstep(np.float64(b["pose"]["up"]), 85.0, 135.0)

    def _limb(self, b):
        """Khoảng cách tới viền tay áo trong một ô vừa đủ, kèm vị trí dọc tay u và lệch ngang lat (-1..1, dương = phía nách)."""
        S, E, W, k = b["S"], b["E"], b["W"], self.k
        d0, d1 = (E - S) / np.linalg.norm(E - S), b["fore"]
        rho = 9.0                                                           # khuỷu bo tròn vừa phải: thấy chỗ gập mà không gãy góc
        t = np.linspace(0, 1, 13)[1:-1, None]
        e0, e1 = E - rho * d0, E + rho * d1
        run = lambda p, q: p + (q - p) * np.linspace(0, 1, max(2, int(np.linalg.norm(q - p) / 1.3)))[:, None]
        c = np.vstack([run(S, e0), (1 - t) ** 2 * e0 + 2 * t * (1 - t) * E + t ** 2 * e1, run(e1, W)])
        s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
        even = np.linspace(0, s[-1], round(s[-1] / 1.2))                      # mốc cách đều nhau
        c, s = np.stack([np.interp(even, s, c[:, j]) for j in (0, 1)], -1).astype(np.float32), even
        u = (s / s[-1]).astype(np.float32)
        r = ndimage.gaussian_filter1d(np.interp(np.linspace(0, 1, 101), *np.array(self.u["r"], float).T), 5.0, mode="nearest")
        r = np.interp(u, np.linspace(0, 1, 101), r).astype(np.float32)
        tan = np.gradient(c, axis=0)
        tan /= np.linalg.norm(tan, axis=1)[:, None]
        pad = float(r.max()) + self._soft(b) + 2.0                             # ô phải rộng hơn chỗ vuốt tròn ở nách, không thì viền bị bậc
        lo, hi = c.min(0) - pad, c.max(0) + pad
        return dict(c=c, u=u, r=r, tan=tan.astype(np.float32), lo=lo, hi=hi, gap=float(s[-1]) / (len(c) - 1))

    def _cols(self, sign, lo, hi):
        """Ô ảnh chứa vùng lo..hi (x tính ra ngoài) của bên sign, cùng toạ độ từng điểm trong ô."""
        k, (h, w) = self.k, self.shape
        xs = sorted((sign * lo[0], sign * hi[0]))
        c0, c1 = (int(np.clip((x - self.gx[0, 0]) * k, 0, w)) for x in xs)
        r0, r1 = (int(np.clip((y - self.gy[0, 0]) * k, 0, h)) for y in (lo[1], hi[1]))
        win = np.s_[r0:max(r1, r0 + 1), c0:max(c1, c0 + 1)]
        return win, sign * self.gx[:, win[1]], self.gy[win[0]]

    def _sleeve(self, sign, b):
        L = self._limb(b)
        win, X, Y = self._cols(sign, L["lo"], L["hi"])
        shape = np.broadcast_shapes(X.shape, Y.shape)
        half = [np.full(shape, 1e6, np.float32) for _ in range(2)]           # bắp tay, cẳng tay
        best, idx = half[0].copy(), np.zeros(shape, np.int16)
        away = np.linalg.norm(L["c"] - b["E"], axis=1)
        elbow = int(np.argmin(away))
        for i, ((cx, cy), r) in enumerate(zip(L["c"], L["r"])):
            d = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2) - r
            if away[i] > 8.5:                                               # đoạn cong ở khuỷu không tính vào hai nửa, không thì góc bo có mấu
                np.minimum(half[i > elbow], d, out=half[i > elbow])
            near = d < best
            best[near], idx[near] = d[near], i
        bend = 14.0 * float(_smoothstep(np.float64(abs(b["pose"]["elbow"])), 25.0, 60.0))
        if bend > 0.1:                                                      # khuỷu gập: góc trong bo tròn như vải áo, không nhọn
            mid = (b["S"] - b["E"]) / np.linalg.norm(b["S"] - b["E"]) + b["fore"]
            into = ((X - b["E"][0]) * mid[0] + (Y - b["E"][1]) * mid[1]) / np.linalg.norm(mid)
            best = best + (np.minimum(best, smin(*half, bend)) - best) * _smoothstep(into, 0.0, 9.0)      # chỉ góc trong; góc ngoài giữ nguyên bề dày
        P, t = L["c"][idx], L["tan"][idx]                                   # điểm gần nhất nằm giữa hai mốc: nội suy cho dải bóng không gợn
        f = np.clip(idx + ((X - P[..., 0]) * t[..., 0] + (Y - P[..., 1]) * t[..., 1]) / L["gap"], 0, len(L["c"]) - 1.001)
        i, f = f.astype(np.int16), f - np.floor(f)
        at = lambda v: v[i] + (v[i + 1] - v[i]) * (f[..., None] if v.ndim > 1 else f)
        P, t, thick, u = at(L["c"]), at(L["tan"]), at(L["r"]), at(L["u"])
        lat = (X - P[..., 0]) * t[..., 1] - (Y - P[..., 1]) * t[..., 0]
        fore, W = b["fore"], b["W"]
        along = (X - W[0]) * fore[0] + (Y - W[1]) * fore[1]
        side = (X - W[0]) * fore[1] - (Y - W[1]) * fore[0]
        raw = smax(best, along - 0.012 * side ** 2, 5.0)                   # miệng tay áo hơi cong, hai góc bo nhẹ
        return dict(win=win, d=true(raw, self.k).astype(np.float32), raw=raw, deep=-best, u=u, lat=-lat, r=thick, along=along, side=side, X=X, Y=Y)

    # ------------------------------------------------ vẽ
    def _line(self, d, w):
        return np.clip((w / 2 - np.abs(d)) * self.k + 0.5, 0.0, 1.0)

    def _fill(self, d):
        return np.clip(0.5 - d * self.k, 0.0, 1.0)

    def _paint_sleeve(self, cv, s, b, start=None):
        """Mảng, dải bóng phía dưới nách, viền, bo cổ tay. start: chỉ vẽ từ tỉ lệ u này trở ra (phần nằm trước thân)."""
        u, win, col = s["u"], s["win"], self.u
        part = 1.0 if start is None else (u >= start).astype(np.float32)       # hình bên dưới y hệt nên cắt thẳng, hoà dần thì viền bị nhạt
        inside = self._fill(s["d"]) * part
        cv.put(inside, col["cloth"], win)
        start_at = lambda v, lo, hi: float(_smoothstep(np.float64(v), lo, hi))
        from_u = 0.10 + 0.22 * start_at(b["pose"]["up"], 28.0, 60.0) + 0.27 * start_at(-b["pose"]["elbow"], 55.0, 80.0)      # tay giơ thì bóng bắt đầu ngoài chỗ nối với thân, tay chống hông thì từ khuỷu
        edge = 1.02 - 0.62 * _smoothstep(u, from_u, from_u + 0.32)           # bóng thuôn dần lên vai, không cắt ngang
        cv.put(inside * np.clip(((1.0 - edge) * s["r"] - s["deep"]) * self.k + 0.5, 0, 1) * (s["lat"] > 0), col["cloth_shade"], win)
        seam = s["along"] + col["cuff"] - 0.012 * s["side"] ** 2
        cv.put(inside * self._line(seam, 2.2), ink.INK, win)
        cv.put(self._line(s["d"], ink.LIMB) * part, ink.INK, win)

    def _paint_hand(self, cv, sign, b):
        """Bàn tay: gan tay, bốn ngón, ngón cái. Mọi số đo đi liền theo roll, open, curl nên không có khung nào đổi hình đột ngột."""
        a, z, col = b["pose"], self.u["hand"], self.u
        W, v = b["W"], b["palm"]
        h = np.array([v[1], -v[0]])                                         # phía trên khi tay ngang (phía ngón cái lúc roll = 1)
        reach = 50.0 * z
        win, X, Y = self._cols(sign, W - reach, W + reach)
        x = ((X - W[0]) * h[0] + (Y - W[1]) * h[1]) / z
        y = ((X - W[0]) * v[0] + (Y - W[1]) * v[1]) / z
        roll = math.tanh(4.0 * a["roll"]) / math.tanh(4.0)                   # lúc nhìn cạnh trôi qua thật nhanh
        flat = _smoothstep(np.float64(abs(roll)), 0.15, 0.85)               # 1 = thấy trọn mặt bàn tay, 0 = lật nghiêng: bàn tay hẹp lại một chút, ngón cái đi ngang trước gan tay từ bên này sang bên kia
        wide, op, curl, k = 0.86 + 0.14 * flat, a["open"] * flat, a["curl"], self.k * z
        fill = lambda d: np.clip(0.5 - d * k, 0, 1)
        line = lambda d, w: np.clip((w / z / 2 - np.abs(d)) * k + 0.5, 0, 1)
        slim, side = 0.72 + 0.28 * wide, 1.0 if roll >= 0 else -1.0
        palm = capsule(x / wide, y, (0.0, -5.0), (0.0, 9.0), 8.6, 11.2)[0] * (0.5 + 0.5 * wide)
        fingers = []
        for at, long, fan in ((-7.6, 9.5, -50.0), (-2.5, 13.2, -17.0), (2.5, 13.8, 14.0), (7.6, 11.0, 44.0)):                     # út, áp út, giữa, trỏ
            long += (12.6 - long) * (1.0 - flat) * 0.8 + 2.6 * (1.0 - op)                       # nhìn cạnh thì các ngón gần bằng nhau, nên lật tay qua lại không thấy ngón nhảy
            g = math.radians(fan * op * (0.4 + 0.6 * wide)) * side
            root = np.array([at * side * wide * (1 - op), 12.0 - 0.05 * at * at]) * (1 - op) + (np.array([0.0, 8.5]) + 7.0 * np.array([math.sin(g) * wide, math.cos(g)])) * op
            way = math.radians((-0.75 * at * (1 - op) + 0.84 * fan * op) * side)
            end = root + np.array([math.sin(way), math.cos(way)]) * (long + 1.5 + 0.7 * op) * (1.0 - 0.55 * curl)
            fingers.append(capsule(x, y, root, end, 4.5 * slim, (4.4 - 0.2 * op) * slim))
        body = palm
        for d, _ in fingers:
            body = smin(body, d, 1.5 + 4.0 * (1 - op))
        g = math.radians((16.0 + 32.0 * op) * roll)
        root = np.array([(8.0 - 2.0 * op) * roll, 1.5 + 0.5 * op])
        axis = np.array([math.sin(g) + 0.22 * roll, math.cos(g)])
        thumb, along = capsule(x, y, root, root + axis * (9.0 + 4.5 * flat + 3.0 * op) * a["thumb"], 4.8 + 0.6 * op, 4.2 + 0.2 * op)
        shown = a["thumb"] > 0.05
        across = (1.0 - _smoothstep(flat, 0.35, 0.8)) * shown
        full = true(smin(body, thumb, 2.0 + 3.0 * op) if shown else body, k)
        cv.put(fill(full), col["skin"], win)
        cv.put(fill(full) * np.clip((3.0 - y) * k + 0.5, 0, 1) * np.clip((y + 6) * k, 0, 1), col["skin_shade"], win)       # bóng miệng tay áo
        span = np.hypot(x, y - 8.5)
        for (d, u), (e, v) in zip(fingers, fingers[1:]):                              # kẽ ngón: nét mảnh giữa hai ngón kề nhau, thuôn về gan tay
            deep = _smoothstep(span, 5.0 + 5.0 * max(op, curl), 13.0 + 2.0 * max(op, curl)) * _smoothstep(np.minimum(u, v), 0.0, 0.12)
            cv.put(line((d - e) * 0.5, (1.4 + 0.6 * op) * deep) * _smoothstep(deep, 0.2, 0.5) * fill(full) * (1.0 - across * fill(thumb)), ink.INK, win)
        if shown:
            inner = ((y - root[1]) * axis[0] - (x - root[0]) * axis[1]) * side                             # phía ngón trỏ của ngón cái
            hide = 1.1 * _smoothstep(np.float64(op), 0.0, 0.3)                                     # ngón cái nằm bên cạnh: một nét ở kẽ; xoè tay thì nét rút dần về đầu ngón
            edge = _smoothstep(inner, 0.0, 1.5) * _smoothstep(along, 0.15 + hide, 0.75 + hide)
            edge = np.maximum(edge, across * _smoothstep(along, 0.0, 0.45) * _smoothstep(-full, 2.0, 4.0))       # đang lật: ngón cái vắt ngang trước gan tay, thấy cả hai mép; sát viền bàn tay thì nhường cho viền
            cv.put(line(thumb, (1.6 + 0.4 * op) * edge) * _smoothstep(edge, 0.2, 0.5) * fill(full), ink.INK, win)
        cv.put(line(full, ink.LIMB), ink.INK, win)

    def _paint_body(self, cv, sleeves):
        """Áo: thân và hai vai là một mảng liền; nét sườn chỉ hiện từ nách xuống, thuôn ở đầu trên."""
        u, T, x, y = self.u, self.torso, self.gx, self.gy
        U, weld, under = T.copy(), np.zeros_like(T), np.zeros_like(T)
        cover, keep, near = np.zeros_like(T), np.zeros_like(T), np.zeros_like(T)
        for sign, s in sleeves:
            win, low = s["win"], 1.0 - _smoothstep(np.float64(s["up"]), 34.0, 52.0)
            here = true(smin(T[win], s["raw"], s["soft"]), self.k)
            U[win] = np.minimum(U[win], here)
            weld[win] = np.maximum(weld[win], self._fill(here) * self._fill(-s["d"] - 2.4) * (1.0 - _smoothstep(T[win], s["soft"] - 2.0, s["soft"])))              # chỗ vải nối tay với thân, phủ lên mẩu viền tay cũ
            under[win] = np.maximum(under[win], (1.0 - _smoothstep(np.float64(s["up"]), 26.0, 38.0)) * _smoothstep(y[win[0]], u["armpit"], u["armpit"] + 12.0))
            cover[win] = np.maximum(cover[win], self._fill(here + 0.4))
            keep = np.where(sign * x > 0, low, keep)
            near = np.where(sign * x > 0, 1.0 - _smoothstep(T, s["soft"] - 2.0, s["soft"] + 2.0), near)
        cv.put(weld, u["cloth"])
        cv.put(weld * under, u["cloth_shade"])
        cv.put(self._fill(T), u["cloth"])
        hem = max(p[1] for p in u["torso"])
        band = 6.5 * _smoothstep(y, hem - 74.0, hem - 26.0)
        cv.put(self._fill(T) * np.clip((T + band) * self.k + 0.5, 0, 1) * (band > 0.05), u["cloth_shade"])
        cx, cy, c0, rib = u["collar"]

        def ring(e):                                                        # khoảng cách tới viền miệng áo (hình bầu dục), chia cho độ dốc để nét đều
            a, b = cx + e, cy + e
            q = np.maximum(np.sqrt((x / a) ** 2 + ((y - c0) / b) ** 2), 1e-3)
            return (q - 1.0) * q / np.maximum(np.sqrt((x / a ** 2) ** 2 + ((y - c0) / b ** 2) ** 2), 1e-4)
        chin = (np.sqrt((x / (cx + 17.0)) ** 2 + ((y - c0 + 2.0) / (cy + 7.0)) ** 2) - 1.0) * (cy + 7.0)       # đầu đổ bóng xuống vai
        cv.put(self._fill(U) * self._fill(chin), u["cloth_shade"])
        bow = 0.0011 * x * x
        cv.put(self._fill(T) * self._line(y + bow - (hem - u["hem"]), 2.2), ink.INK)
        cv.put(self._line(U, ink.LIMB) * near, ink.INK)
        flank = ink.LIMB * _smoothstep(y, u["armpit"], u["armpit"] + 34.0) * keep                         # tay giơ lên thì nét sườn áo ở nách mảnh dần rồi hết
        cv.put(np.clip((flank / 2 - np.abs(T)) * self.k + 0.5, 0, 1) * (flank > 1.0) * cover, ink.INK)
        band = self._fill(ring(0.0)) * self._fill(T)
        cv.put(band * self._fill(chin + 9.0), u["cloth_shade"])
        cv.put(np.maximum(self._line(ring(0.0), 2.8) * self._fill(T - 1.6), self._line(T, ink.LIMB) * self._fill(ring(0.0))), ink.INK)       # vòng cổ áo che mất nửa trong của viền áo: tô lại cho đủ bề dày
        throat = np.where(y < c0, np.abs(x) - (cx - rib), ring(-rib))         # cổ: cột da từ cằm xuống, đáy tròn theo miệng áo; cổ áo ôm chân cổ
        below = self._fill(-(y - c0 + 26.0))
        cv.put(self._fill(throat) * below, u["skin_shade"])
        cv.put(self._line(throat, ink.LIMB) * below, ink.INK)

    def drawn(self, pose):
        """Các lớp vẽ bằng bút của một tư thế, trong hệ toạ độ của thân (chưa dời, chưa nghiêng): {chỗ trong thứ tự: [(tên lớp, ảnh)...]}."""
        back, front, sleeves = [], [], []
        for side, sign in (("l", -1), ("r", 1)):
            b = self.bones(**(pose.get(f"arm_{side}") or {}))
            s = self._sleeve(sign, b)
            s.update(up=b["pose"]["up"], soft=self._soft(b))
            sleeves.append((sign, s))
            hand, sleeve = Canvas(self.shape), Canvas(self.shape)
            self._paint_hand(hand, sign, b)
            self._paint_sleeve(sleeve, s, b)
            back += [(f"hand_{side}", hand), (f"sleeve_{side}", sleeve)]
            if b["pose"]["front"] or b["pose"]["up"] + b["pose"]["elbow"] > 60.0:
                over = Canvas(self.shape)
                self._paint_sleeve(over, s, b, 0.53)
                front += [(f"hand_{side}", hand), (f"sleeve_{side}", over)]
        body = Canvas(self.shape)
        self._paint_body(body, sleeves)
        full = {}

        def place(c):
            if id(c) not in full:
                out = np.zeros((self.H, self.W, 4), np.uint8)
                out[..., :3] = ink.INK
                x, y = self.at
                out[y:y + self.shape[0], x:x + self.shape[1]] = c.rgba()
                full[id(c)] = out
            return full[id(c)]
        return {"arms": [(n, place(c)) for n, c in back], "body": [("body", place(body))], "arms_front": [(n, place(c)) for n, c in front]}
