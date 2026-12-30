"""Bút vẽ nét-và-mảng theo đúng ngôn ngữ của ba bé gốc: viền nâu sẫm dày đều, mảng phẳng, một dải bóng, vài vệt sáng.

    s = Sheet((x0, y0, x1, y1), scale=4, axis=136.5)      vùng vẽ theo điểm ảnh của tờ mẫu
    s.draw(danh sách lệnh, bảng màu)                      vẽ từ sau ra trước
    s.rgba()                                              ảnh RGBA ở độ phân giải `scale`

Một lệnh là một dict, toạ độ theo tờ mẫu nên đặt thẳng lên thân cắt từ ba bé gốc là khớp:
    op="shape"    path=[[x, y], [x, y, 1]...]   hình kín, đường cong đi qua các điểm; số 1 ở cuối là góc nhọn
    op="ellipse"  c=[x, y] r=[rx, ry] rot=độ
    op="stroke"   path=..., w=[đầu, giữa, cuối]    nét bút thon hai đầu
    op="outline"  of=tên vùng                      viền lại vùng đó, dùng sau khi tô đốm hay vằn đè lên mép
    op="eyes" | "mouth" | "cheeks" | "ears" | "nose"    bộ phận khuôn mặt đo từ tờ mẫu, có scale, dx, dy
    op="gloss"    c=[x, y] colour= side=1|-1    vệt sáng trên tóc kiểu ba bé gốc; viền sáng mép trên tóc thì thêm vào shade [màu, 0, 3.2]
Tuỳ chọn cho shape và ellipse: fill, line (bề dày nét, 0 = không viền), ink, mirror (vẽ thêm bản lật qua trục giữa), name (đặt
tên vùng), clip (chỉ vẽ trong vùng tên đó), shade=[màu, dx, dy] (dải bóng nằm phía ngược hướng dời), cast=[màu, dx, dy, vùng]
(bóng đổ của hình này lên một vùng đã vẽ).
"""
import math

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

INK = (57, 30, 24)
LINE = 3.6
LIMB = 3.1                                                                  # nét tay chân của ba bé gốc mảnh hơn nét đầu; chân thú và đuôi dùng số này


def curve(path, closed=True, step=0.6):
    """Đường cong trơn đi qua các điểm; điểm có số thứ ba khác 0 là góc nhọn."""
    p = [(float(q[0]), float(q[1])) for q in path]
    sharp = [len(q) > 2 and bool(q[2]) for q in path]
    n = len(p)
    out = []
    for i in range(n if closed else n - 1):
        a, b = np.array(p[i]), np.array(p[(i + 1) % n])
        prev = np.array(p[i - 1]) if (closed or i > 0) and not sharp[i] else None
        nxt = np.array(p[(i + 2) % n]) if (closed or i + 2 < n) and not sharp[(i + 1) % n] else None
        d = np.linalg.norm(b - a)
        if d < 1e-6:
            continue

        def tangent(q0, q1, q2):                                            # tiếp tuyến theo dây cung, chia theo độ dài để không vồng ở đoạn ngắn
            u, v = np.linalg.norm(q1 - q0) + 1e-9, np.linalg.norm(q2 - q1) + 1e-9
            return ((q1 - q0) / u * v + (q2 - q1) / v * u) / (u + v)
        ta = tangent(prev, a, b) if prev is not None else None
        tb = tangent(a, b, nxt) if nxt is not None else None
        ta = (1.5 * (b - a) / d - 0.5 * tb) if ta is None and tb is not None else ((b - a) / d if ta is None else ta)
        tb = (1.5 * (b - a) / d - 0.5 * ta) if tb is None else tb
        t = np.linspace(0, 1, max(3, int(d / step)), endpoint=False)[:, None]
        h = (2 * t ** 3 - 3 * t ** 2 + 1) * a + (t ** 3 - 2 * t ** 2 + t) * ta * d + (-2 * t ** 3 + 3 * t ** 2) * b + (t ** 3 - t ** 2) * tb * d
        out.append(h)
    if not closed:
        out.append(np.array([p[-1]]))
    return np.vstack(out)


def ellipse(c, r, rot=0.0, n=120):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    x, y = r[0] * np.cos(t), r[1] * np.sin(t)
    a = math.radians(rot)
    return np.stack([c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a)], 1)


def chain(points, radii, step=0.8):
    """Rải đĩa dọc đường cong trơn qua các khớp, bán kính đổi đều."""
    c = curve([list(p) for p in points], closed=False, step=step)
    at = [int(np.argmin(np.hypot(*(c - p).T))) for p in np.asarray(points, float)]
    s = np.arange(len(c))
    r = np.interp(s, at, radii)
    n = max(3, len(c) // 12)
    r = np.convolve(np.pad(r, n, mode="edge"), np.ones(2 * n + 1) / (2 * n + 1), mode="valid")       # hết gãy ở chỗ đổi bán kính
    return np.column_stack([c, r])


def bend(a, b, l1, l2, side):
    """Khớp giữa của chân hai đốt nối a với b; side = +1 gập ra trước, -1 gập ra sau."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = np.linalg.norm(b - a) + 1e-9
    reach = min(d, (l1 + l2) * 0.999)
    x = (l1 * l1 - l2 * l2 + reach * reach) / (2 * reach)
    h = math.sqrt(max(l1 * l1 - x * x, 0.0))
    u = (b - a) / d
    return a + u * x * d / reach + np.array([u[1], -u[0]]) * h * side


class Sheet:
    SS = 2                                                                  # vẽ to gấp đôi rồi thu lại cho mép mềm

    def __init__(self, box, scale=4, axis=0.0, zoom=1.0, pivot=(0.0, 0.0)):
        """zoom: thu phóng mọi hình quanh pivot mà bề dày nét giữ nguyên (đầu người lớn nhỏ hơn đầu trẻ em)."""
        self.box, self.scale, self.axis, self.zoom, self.pivot = box, scale, axis, zoom, np.array(pivot, float)
        self.q = scale * self.SS
        self.w, self.h = round((box[2] - box[0]) * self.q), round((box[3] - box[1]) * self.q)
        self.rgb = np.zeros((self.h, self.w, 3), np.float32) + np.array(INK, np.float32)
        self.a = np.zeros((self.h, self.w), np.float32)
        self.zones, self.paths = {}, {}

    # ------------------------------------------------ mức thấp
    def _win(self, pts, pad):
        """Ô chữ nhật (theo điểm ảnh) đủ chứa hình."""
        p = (self.pivot + (pts - self.pivot) * self.zoom - self.box[:2]) * self.q
        lo = np.maximum(np.floor(p.min(0) - pad * self.q).astype(int), 0)
        hi = np.minimum(np.ceil(p.max(0) + pad * self.q).astype(int) + 1, (self.w, self.h))
        return p, np.s_[lo[1]:max(hi[1], lo[1] + 1), lo[0]:max(hi[0], lo[0] + 1)], lo

    def _mask(self, pts, pad=8.0):
        p, win, lo = self._win(pts, pad)
        h, w = win[0].stop - win[0].start, win[1].stop - win[1].start
        im = Image.new("1", (w, h))
        ImageDraw.Draw(im).polygon([tuple(v) for v in p - lo], fill=1)
        return np.asarray(im), win

    def _put(self, win, cover, colour):
        """Phủ một màu với độ phủ 0..1 lên vùng win."""
        cover = cover.astype(np.float32)
        a0 = self.a[win]
        a1 = cover + a0 * (1 - cover)
        k = np.where(a1 > 1e-6, cover / np.maximum(a1, 1e-6), 0.0)[..., None]
        self.rgb[win] = self.rgb[win] * (1 - k) + np.array(colour, np.float32) * k
        self.a[win] = a1

    def _clip(self, win, name):
        full = np.zeros((self.h, self.w), bool)
        for n in name if isinstance(name, (list, tuple)) else [name]:
            m, w = self.zones[n]
            full[w] |= m
        return full[win]

    # ------------------------------------------------ hình
    def area(self, pts, fill=None, line=LINE, ink=INK, name=None, clip=None, shade=None, cast=None, soft=0.0):
        mask, win = self._mask(pts)
        keep = self._clip(win, clip) if clip else None
        if cast:                                                            # bóng đổ xuống vùng đã vẽ, nằm dưới hình này
            colour, dx, dy, onto = cast
            big = np.zeros((self.h, self.w), bool)
            big[win] = mask
            sh = ndimage.shift(big.astype(np.float32), (dy * self.q, dx * self.q), order=0) > 0.5
            zone = np.zeros_like(big)
            zone[...] = self._clip(np.s_[0:self.h, 0:self.w], onto)
            both = sh & ndimage.binary_erosion(zone, iterations=round(LINE * self.q / 2))      # bóng dừng ở mép trong của nét, không ăn vào viền
            if both.any():
                self._put(np.s_[0:self.h, 0:self.w], both, colour)
        inner = mask if keep is None else mask & keep
        if fill is not None:
            cover = inner.astype(np.float32)
            if soft:
                cover = np.clip(ndimage.gaussian_filter(cover, soft * self.q), 0, 1) * (1 if keep is None else keep)
            self._put(win, cover, fill)
        for colour, dx, dy in ([shade] if shade and not isinstance(shade[0], (list, tuple)) else shade or []):
            moved = ndimage.shift(mask.astype(np.float32), (dy * self.q, dx * self.q), order=0) > 0.5
            self._put(win, inner & ~moved, colour)
        if name:
            old = self.zones.get(name)
            if old:
                full = np.zeros((self.h, self.w), bool)
                full[old[1]] = old[0]
                full[win] |= inner
                self.zones[name] = (full, np.s_[0:self.h, 0:self.w])
            else:
                self.zones[name] = (inner.copy(), win)
        if line:
            d = np.where(mask, ndimage.distance_transform_edt(mask) - 0.5, ndimage.distance_transform_edt(~mask) - 0.5)
            cover = np.clip(line * self.q / 2 - d + 0.5, 0, 1)
            self._put(win, cover if keep is None else cover * keep, ink)

    def blob(self, discs, fill=None, line=LINE, ink=INK, name=None, clip=None, shade=None, into=None, fade=None, end=None, calm=None, hush=None):
        """Hình mềm ghép từ các đĩa [x, y, r] nằm sát nhau: thân, chân, đuôi. Uốn thế nào viền cũng liền một nét.

        into=vùng, fade=[y0, y1]: phần hình nằm trong vùng đó mất dần nét viền từ y1 lên y0, nên chân mọc ra từ thân chứ không dán lên.
        Thêm x0, x1 vào fade: nét cũng mất dần từ x1 về x0.
        end=(điểm cuối, hướng, bán kính): cắt đầu ống bằng một cung thoải (miệng tay áo), không để tròn như đầu ngón tay.
        shade=[(màu, dx, dy[, độ đậm từng đĩa 0..1])]: độ đậm nhỏ dần thì dải bóng thon lại rồi hết, mép vẫn gọn.
        calm=(x, y, r0, r1): bóng tắt dần khi tới gần điểm đó. hush=[[x, y]...] từ trên xuống: trong vùng into, nét viền ở phía trước đường này bỏ hẳn."""
        d = np.asarray(discs, float)
        p, win, lo = self._win(np.vstack([d[:, :2] - d[:, 2:3], d[:, :2] + d[:, 2:3]]), 8.0)
        h, w = win[0].stop - win[0].start, win[1].stop - win[1].start
        im = Image.new("1", (w, h))
        dr = ImageDraw.Draw(im)
        c, r = (d[:, :2] - self.box[:2]) * self.q - lo, d[:, 2] * self.q
        for (x, y), q in zip(c, r):
            dr.ellipse([x - q, y - q, x + q, y + q], fill=1)
        mask = np.asarray(im)
        if end:
            tip, way, big = (np.asarray(v, float) for v in end)
            y, x = np.mgrid[0:h, 0:w]
            x, y = (x + lo[0]) / self.q + self.box[0] - tip[0], (y + lo[1]) / self.q + self.box[1] - tip[1]
            mask = mask & ((x * way[0] + y * way[1] < -big * 0.4) | (np.hypot(x + way[0] * big, y + way[1] * big) < big))
            r = 1.8 * self.q                                                # bo hai góc của miệng ống
            core = ndimage.distance_transform_edt(mask) > r
            mask = mask & (ndimage.distance_transform_edt(~core) <= r)
        inner = mask & self._clip(win, clip) if clip else mask
        if fill is not None:
            self._put(win, inner, fill)
        there = 1.0
        if fade:
            t = np.clip(((np.arange(h) + lo[1]) / self.q + self.box[1] - fade[0]) / (fade[1] - fade[0]), 0.0, 1.0)
            soft = np.repeat((t * t * (3 - 2 * t))[:, None], w, 1)
            if len(fade) > 2:
                x = np.clip(((np.arange(w) + lo[0]) / self.q + self.box[0] - fade[2]) / (fade[3] - fade[2]), 0.0, 1.0)
                soft = soft * (x * x * (3 - 2 * x))[None]
            if hush is not None:
                q = (np.asarray(hush, float) - self.box[:2]) * self.q - lo
                soft[np.arange(w)[None] > np.interp(np.arange(h), q[:, 1], q[:, 0])[:, None]] = 0.0
            there = np.where(self._clip(win, into), soft, 1.0)
        dark = there
        if calm:
            y, x = np.mgrid[0:h, 0:w]
            u = np.clip((np.hypot((x + lo[0]) / self.q + self.box[0] - calm[0], (y + lo[1]) / self.q + self.box[1] - calm[1]) - calm[2]) / (calm[3] - calm[2]), 0, 1)
            dark = dark * u * u * (3 - 2 * u)
        for colour, dx, dy, *much in shade or []:
            if much:
                im = Image.new("1", (w, h))
                dr = ImageDraw.Draw(im)
                for (x, y), q in zip(c + np.asarray(much[0], float)[:, None] * (dx * self.q, dy * self.q), d[:, 2] * self.q):
                    dr.ellipse([x - q, y - q, x + q, y + q], fill=1)
                moved = np.asarray(im)
            else:
                moved = ndimage.shift(mask.astype(np.float32), (dy * self.q, dx * self.q), order=0) > 0.5
            self._put(win, (inner & ~moved) * (1.0 if much else dark), colour)
        if name:
            self.zones[name] = (mask, win)
        if not line:
            return
        width = line * there
        edge = np.where(mask, ndimage.distance_transform_edt(mask) - 0.5, ndimage.distance_transform_edt(~mask) - 0.5)
        self._put(win, np.clip(width * self.q / 2 - edge + 0.5, 0, 1) * np.greater(width, 0.05), ink)

    def weld(self, names, box, radius, fill, side, line=LINE, ink=INK, wipe=False):
        """Hàn các hình đã vẽ (zones): góc lõm giữa chúng được vuốt tròn, viền ngoài chạy liền một nét, không còn khấc chữ V.

        box [x0, y0, x1, y1]: chỗ tìm. side(x, y) -> bool: phía được sửa. Chỗ lõm có trọng tâm nằm phía đó thì vuốt trọn cả chỗ lõm, không cắt
        ngang, nên hai đầu tự nhập vào viền cũ; viền ngoài chung ở phía đó vẽ lại một lượt để không hở nét.
        wipe: xoá các mẩu nét cũ nằm sát trong viền trước khi vẽ lại (dùng khi hai hình gần như trùng mép)"""
        lo = np.maximum(np.floor((np.array(box[:2], float) - self.box[:2]) * self.q).astype(int), 0)
        hi = np.minimum(np.ceil((np.array(box[2:], float) - self.box[:2]) * self.q).astype(int), (self.w, self.h))
        win = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
        one, r = self._clip(win, names), radius * self.q
        near = ndimage.distance_transform_edt(~one) <= r
        part, n = ndimage.label((one | (ndimage.distance_transform_edt(near) > r)) & ~one)
        place = lambda p: (np.asarray(p[::-1], float) + 0.5 + lo) / self.q + self.box[:2]
        size = np.bincount(part.ravel())[1:] / self.q ** 2
        good = [i + 1 for i, c in enumerate(ndimage.center_of_mass(part > 0, part, range(1, n + 1)) if n else []) if size[i] > 0.05 and side(*place(c))]
        if wipe:                                                            # hai hình vừa khép lại thì còn lỗ kim, vẽ viền quanh nó thành một chấm mực
            hole, n = ndimage.label(ndimage.binary_fill_holes(one) & ~one)
            tiny = np.isin(hole, np.flatnonzero(np.bincount(hole.ravel())[1:] / self.q ** 2 < 14.0) + 1)
            if tiny.any():
                self._put(win, np.clip(line * 1.3 + 1 - ndimage.distance_transform_edt(~tiny) / self.q, 0, 1) * ndimage.binary_fill_holes(one), fill)
                one = one | tiny
                part = np.where(tiny, 0, part)
        add = np.isin(part, good) if good else np.zeros_like(one)
        full = one | add
        if good:
            far = ndimage.distance_transform_edt(~add) / self.q
            old = ndimage.binary_dilation((self.a[win] > 0.05) & (self.rgb[win].sum(-1) < 330), iterations=self.SS) | (self.a[win] < 0.99)
            self._put(win, full * old * np.clip(line * 0.75 + 1 - far, 0, 1), fill)
        y, x = np.mgrid[0:one.shape[0], 0:one.shape[1]]
        ours = (far < line * 1.6 + 1 if good else False) | side((x + 0.5 + lo[0]) / self.q + self.box[0], (y + 0.5 + lo[1]) / self.q + self.box[1])
        depth = ndimage.distance_transform_edt(full)
        if wipe:
            old = ndimage.binary_dilation((self.a[win] > 0.05) & (self.rgb[win].sum(-1) < 330), iterations=self.SS)
            self._put(win, full * old * ours * np.clip(line * 1.5 + 1 - depth / self.q, 0, 1), fill)
            bit, n = ndimage.label((self.a[win] > 0.05) & (self.rgb[win].sum(-1) < 480) & (np.abs(self.rgb[win] - np.array(fill, float)).sum(-1) > 90) & full)
            size = np.bincount(bit.ravel()) / self.q ** 2
            size[np.unique(np.r_[bit[0], bit[-1], bit[:, 0], bit[:, -1]])] = 99.0            # nét chạy ra ngoài cửa sổ là nét thật bị cửa sổ cắt, không phải vụn
            line_ = np.isin(bit, np.flatnonzero(size >= 16.0)) & (bit > 0)
            lone = ndimage.distance_transform_edt(~line_) / self.q if line_.any() else np.full(full.shape, 99.0)
            for i, where in enumerate(ndimage.find_objects(bit)):           # vụn nét cũ nằm sâu bên trong, rời hẳn các nét khác: lau hết
                one_ = bit[where] == i + 1
                if size[i + 1] < 16.0 and depth[where][one_].min() > 0.62 * line * self.q and lone[where][one_].min() > 3.0:
                    self._put(win, np.clip(2.0 - ndimage.distance_transform_edt(bit != i + 1) / self.q, 0, 1) * full, fill)
        edge = np.where(full, depth - 0.5, ndimage.distance_transform_edt(~full) - 0.5)
        self._put(win, np.clip(line * self.q / 2 - edge + 0.5, 0, 1) * ours, ink)
        self.zones["han_trong"] = ((depth > 0.62 * line * self.q) & ours, win)          # phần được sửa, đã trừ viền ngoài: nét mực còn trong đó là nét thừa

    def brush(self, pts, w, colour=INK, clip=None):
        """Nét bút: bề dày đi từ w[0] qua w[1] tới w[2] dọc theo đường."""
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        s = s / max(s[-1], 1e-6)
        w = [w] * 3 if np.isscalar(w) else list(w)
        r = np.interp(s, np.linspace(0, 1, len(w)), w) / 2
        n = np.gradient(pts, axis=0)
        n = np.stack([-n[:, 1], n[:, 0]], 1) / (np.linalg.norm(n, axis=1)[:, None] + 1e-9)
        poly = np.vstack([pts + n * r[:, None], (pts - n * r[:, None])[::-1]])
        for part in (poly, ellipse(pts[0], (r[0], r[0])), ellipse(pts[-1], (r[-1], r[-1]))):
            if np.ptp(part[:, 0]) > 0.2:
                self.area(part, fill=colour, line=0, clip=clip)

    def flip(self, pts):
        return np.stack([2 * self.axis - pts[:, 0], pts[:, 1]], 1)

    # ------------------------------------------------ bộ phận mặt, số đo lấy từ tờ mẫu
    def eyes(self, scale=1.0, dx=0.0, dy=0.0, gap=30.9, lash=True, brow=2.6, brow_dy=0.0, colour=(62, 28, 27), glint=(160, 130, 125), shape=(13.7, 21.2), shut=False):
        cx0, cy = self.axis + dx, 122.5 + dy
        for side in (-1, 1):
            c = np.array([cx0 + side * gap, cy])
            if shut:                                                        # nhắm: một nét cong xuống, thay cả con mắt
                self.brush(c + curve((np.array([[-14.0, 0.0], [-7.5, 6.5], [0.0, 8.5], [7.5, 6.5], [14.0, 0.0]]) * scale).tolist(), closed=False), [2.4, 4.6, 2.4])
                continue
            self.area(ellipse(c, (shape[0] * scale, shape[1] * scale)), fill=colour, line=0)
            self.area(ellipse(c + np.array([3.9, -5.8]) * scale, (5.2 * scale, 6.4 * scale)), fill=(255, 255, 255), line=0)
            self.area(ellipse(c + np.array([-3.8, 10.0]) * scale, (3.1 * scale, 3.4 * scale)), fill=glint, line=0)
            if lash:
                p = np.array([[17.5 * side, -9.5], [12.0 * side, -17.0], [0.0, -21.8], [-9.0 * side, -18.0], [-14.0 * side, -11.5]]) * scale
                self.brush(c + curve(p, closed=False), [0.8, 4.2, 5.0, 4.0, 0.8])
            if brow:
                p = np.array([[13.0 * side, -26.5], [1.0 * side, -32.5], [-11.0 * side, -30.0]])      # đuôi mày thấp hơn đầu mày: mặt hiền
                p = np.stack([p[:, 0] * scale ** 0.5, p[:, 1] * scale + brow_dy], 1)
                self.brush(c + curve(p, closed=False), [brow * 0.45, brow * 1.15, brow * 0.5])

    def gloss(self, c, colour, scale=1.0, side=1, clip=None):
        """Vệt sáng trên tóc như ba bé gốc: ba nhát bút chéo dính nhau rồi hai chấm nhỏ. side = 1 chấm nằm bên phải."""
        c = np.array(c, float)
        for x, y, n, w in ((-13.0, 1.5, 9.0, 7.0), (-6.0, 0.0, 8.0, 6.5), (1.0, 0.5, 6.0, 5.6), (10.0, -1.0, 2.4, 4.4), (17.5, -2.5, 1.6, 3.8)):
            a = np.array([x * side, y])
            d = np.array([0.62 * side, -0.78]) * n / 2
            self.brush(c + np.array([a - d, a, a + d]) * scale, [w * 0.8 * scale, w * scale, w * 0.7 * scale], colour, clip)

    def mouth(self, scale=1.0, dx=0.0, dy=0.0, kind="open", inside=(150, 40, 56), tongue=(244, 128, 132)):
        c = np.array([self.axis + dx, 148.7 + dy])
        if kind == "open":
            p = curve((np.array([[-19.3, 0.0], [-9.0, 2.2], [0.0, 2.8], [9.0, 2.2], [19.3, 0.0], [16.5, 11.5], [8.5, 20.0], [0.0, 22.3], [-8.5, 20.0], [-16.5, 11.5]]) * scale).tolist())
            self.area(c + p, fill=inside, line=0, name="mieng")
            self.area(ellipse(c + np.array([0.0, 21.0]) * scale, (11.5 * scale, 9.0 * scale)), fill=tongue, line=0, clip="mieng")
            self.area(c + p, fill=None, line=LINE)
        elif kind == "smile":
            self.brush(c + curve((np.array([[-15.0, 2.0], [-8.0, 9.0], [0.0, 11.0], [8.0, 9.0], [15.0, 2.0]]) * scale).tolist(), closed=False), [2.4, 3.4, 2.4])

    def cheeks(self, colour=(247, 170, 155), dx=49.5, dy=0.0, r=(13.0, 7.6), clip=None):
        for side in (-1, 1):
            self.area(ellipse((self.axis + side * dx, 144.2 + dy), r), fill=colour, line=0, clip=clip)

    def ears(self, fill, shade, scale=1.0, dy=0.0):
        """Tai người, vẽ trước khuôn mặt để mặt đè lên gốc tai."""
        c = np.array([self.axis - 78.5, 130.0 + dy])
        ear = np.array([[14.0, -16.0], [2.0, -19.5], [-10.5, -13.0], [-14.0, 1.0], [-9.0, 14.0], [2.0, 19.0], [14.0, 17.0]]) * scale
        cup = np.array([[-5.0, -4.0], [1.0, -9.5], [8.0, -9.0], [12.0, 0.0], [9.0, 11.0], [3.0, 10.0]]) * scale
        for f in (lambda p: p, self.flip):
            self.area(f(c + curve(ear.tolist())), fill=fill)
            self.area(f(c + curve(cup.tolist())), fill=shade, line=0)
            self.brush(f(c + curve((np.array([[-6.0, -3.0], [-1.0, -10.0], [7.0, -9.0]]) * scale).tolist(), closed=False)), [1.4, 2.8, 1.6])

    def nose(self, colour=(212, 150, 125), dx=3.6, dy=0.0, scale=1.0):
        c, d = np.array([self.axis + dx, 139.6 + dy]), np.array([2.0, 1.4]) * scale
        self.brush(np.array([c - d, c + d]), [2.6 * scale, 3.4 * scale, 2.2 * scale], colour)

    # ------------------------------------------------ chạy danh sách lệnh
    def draw(self, items, palette=None):
        palette = dict(palette or {}, ink=INK)
        col = lambda c: tuple(palette[c]) if isinstance(c, str) else (tuple(c) if c is not None else None)
        for it in items:
            it = dict(it)
            op = it.pop("op", "shape")
            it.pop("note", None)
            if op == "outline":                                             # viền lại một vùng sau khi đã tô đốm, vằn lên nó
                for q in self.paths[it["of"]]:
                    self.area(q, line=it.get("line", LINE), ink=col(it.get("ink", "ink")))
                continue
            if op in ("eyes", "mouth", "cheeks", "ears", "nose", "gloss"):
                getattr(self, op)(**{k: (col(v) if k in ("colour", "glint", "inside", "tongue", "fill", "shade") else v) for k, v in it.items()})
                continue
            mirror = it.pop("mirror", False)
            if op == "ellipse":
                pts = ellipse(it.pop("c"), it.pop("r"), it.pop("rot", 0.0))
            else:
                pts = curve(it.pop("path"), closed=op == "shape")
            both = [pts] + ([self.flip(pts)] if mirror else [])
            if it.get("name"):
                self.paths.setdefault(it["name"], []).extend(both)
            for i, q in enumerate(both):
                if op == "stroke":
                    self.brush(q, it.get("w", [1.2, LINE, 1.2]), col(it.get("colour", "ink")), it.get("clip"))
                    continue
                a = dict(it)
                a["fill"], a["ink"] = col(a.get("fill")), col(a.get("ink", "ink"))
                s = -1 if i else 1
                if a.get("shade"):
                    many = isinstance(a["shade"][0], (list, tuple)) and len(a["shade"]) > 0 and isinstance(a["shade"][0][0], (list, tuple, str))
                    sh = a["shade"] if many else [a["shade"]]
                    a["shade"] = [(col(c), dx * s, dy) for c, dx, dy in sh]
                if a.get("cast"):
                    c, dx, dy, onto = a["cast"]
                    a["cast"] = (col(c), dx * s, dy, onto)
                self.area(q, **a)
        return self

    def rgba(self):
        n = self.SS
        a = self.a[:self.h // n * n, :self.w // n * n]
        rgb = self.rgb[:a.shape[0], :a.shape[1]]
        cut = lambda v: v.reshape(a.shape[0] // n, n, a.shape[1] // n, n, *v.shape[2:]).mean((1, 3))
        alpha = cut(a)
        colour = cut(rgb * a[..., None]) / np.maximum(alpha, 1e-6)[..., None]
        colour = np.where(alpha[..., None] > 1e-3, colour, np.array(INK, np.float32))
        return np.dstack([np.clip(np.round(colour), 0, 255), np.round(alpha * 255)]).astype(np.uint8)
