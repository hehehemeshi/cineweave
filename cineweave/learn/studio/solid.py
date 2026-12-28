"""solid: khối 3D đơn giản chiếu thành hình 2D để vẽ nét (dựng hình 2,5D cho nhân vật xoay được).

Hệ trục: x sang phải khung hình, y lên trên, z về phía máy quay. Máy quay trực giao nhìn dọc trục z, nên hình chiếu
của một điểm là (x, y) và z là độ gần. Góc quay đầu/thân (yaw) dương = quay mặt về bên phải khung hình.

Một khối (Loft) là lưới điểm: các vòng tiết diện xếp dọc một trục. Từ lưới ấy lấy ra:
  outline()  đường bao trên hình chiếu (hợp các bao lồi của từng dải giữa hai vòng liền nhau)
  facing()   phần bề mặt quay về máy quay, có thể lọc theo cờ của từng ô (vùng da đầu có tóc...)
  dark()     phần quay về máy quay nhưng khuất nguồn sáng: mảng bóng cel, mép bóng đi theo khối
Mọi phép cắt, hợp hình dùng shapely; không có gì ở đây phụ thuộc Blender.
"""
import math

import numpy as np
from shapely.geometry import LineString, MultiPoint, MultiPolygon, Polygon
from shapely.ops import unary_union

VIEW = np.array([0.0, 0.0, 1.0])


# ---------- phép quay ----------

def rot_y(deg):
    """Yaw: mặt (0,0,1) quay về +x khi góc dương."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_x(deg):
    """Pitch: dương = ngửa lên (điểm phía trước đi lên)."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0], [0, c, s], [0, -s, c]])


def rot_z(deg):
    """Roll: dương = nghiêng ngược chiều kim đồng hồ trên khung hình."""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


class Xf:
    """Phép dời hình có tỉ lệ đều: p -> s R p + t (s = 1 là phép dời hình thuần). R luôn là ma trận quay, nên dir() giữ
    nguyên độ dài của hướng."""

    def __init__(self, R=None, t=(0, 0, 0), s=1.0):
        self.R = np.eye(3) if R is None else np.asarray(R, float)
        self.t = np.asarray(t, float)
        self.s = float(s)

    def __call__(self, p):
        return np.asarray(p, float) @ self.R.T * self.s + self.t

    def inv(self, p):
        """Điểm thế giới -> toạ độ riêng của khung."""
        return (np.asarray(p, float) - self.t) @ self.R / self.s

    def dir(self, v):
        return np.asarray(v, float) @ self.R.T

    def __matmul__(self, other):
        """(a @ b)(p) = a(b(p))."""
        return Xf(self.R @ other.R, self.s * (self.R @ other.t) + self.t, self.s * other.s)

    @staticmethod
    def about(R, pivot):
        """Quay quanh một điểm."""
        pivot = np.asarray(pivot, float)
        return Xf(R, pivot - R @ pivot)


# ---------- shapely tiện ích ----------

def polys(geom, min_area=1e-6):
    """Mọi Polygon trong một hình shapely bất kỳ, bỏ mảnh vụn."""
    if geom is None or geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom] if geom.area > min_area else []
    out = []
    for g in getattr(geom, "geoms", []):
        out += polys(g, min_area)
    return out


def lines(geom, min_len=1e-3):
    if geom is None or geom.is_empty:
        return []
    if isinstance(geom, LineString):
        return [geom] if geom.length > min_len else []
    out = []
    for g in getattr(geom, "geoms", []):
        out += lines(g, min_len)
    return out


def poly(pts):
    """Polygon từ mảng điểm; tự sửa hình tự cắt."""
    p = Polygon(np.asarray(pts, float)[:, :2])
    if not p.is_valid:
        p = p.buffer(0)
    return p


def soften(geom, r):
    """Bo các góc lồi lõm nhỏ hơn r (khép rồi mở): xoá răng cưa của lưới, giữ hình lớn."""
    if geom is None or geom.is_empty or r <= 0:
        return geom
    return geom.buffer(r, join_style=1).buffer(-2 * r, join_style=1).buffer(r, join_style=1)


def smooth(geom, r):
    """Làm mượt mép một mảng: lấp khía rồi gọt gờ nhỏ hơn r (mép bóng của lưới ô vuông khỏi bậc thang)."""
    if geom is None or geom.is_empty or r <= 0:
        return geom
    g = geom.buffer(r, join_style=1).buffer(-2 * r, join_style=1).buffer(r, join_style=1)
    return g.simplify(r * 0.15)


def close(geom, r):
    """Lấp các khía nhỏ hơn r (nới ra rồi thu lại) mà không xoá dải mảnh: dùng cho mép bóng bậc thang của lưới."""
    if geom is None or geom.is_empty or r <= 0:
        return geom
    return geom.buffer(r, join_style=1).buffer(-r, join_style=1).simplify(r * 0.4)


def ring(p, step=0.012):
    """Đường bao ngoài của một Polygon thành mảng điểm cách đều, bỏ điểm khép lặp."""
    c = np.asarray(p.exterior.coords)[:-1]
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([c, c[:1]]), axis=0), axis=1))])
    n = max(8, int(d[-1] / step))
    s = np.linspace(0, d[-1], n, endpoint=False)
    cc = np.vstack([c, c[:1]])
    return np.stack([np.interp(s, d, cc[:, 0]), np.interp(s, d, cc[:, 1])], axis=1)


def ellipse2(c, rx, ry=None, n=40, rot=0.0):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    x, y = rx * np.cos(a), (ry if ry is not None else rx) * np.sin(a)
    cr, sr = math.cos(rot), math.sin(rot)
    return np.stack([c[0] + x * cr - y * sr, c[1] + x * sr + y * cr], axis=1)


# ---------- khối ----------

class Loft:
    """Lưới (ny, n, 3): ny vòng tiết diện, mỗi vòng n điểm khép kín. flags (ny-1, n): cờ theo ô."""

    def __init__(self, grid, flags=None):
        self.g = np.asarray(grid, float)
        self.flags = flags

    def moved(self, xf):
        return Loft(xf(self.g), self.flags)

    def outline(self):
        g = self.g
        hulls = [MultiPoint(np.vstack([g[i, :, :2], g[i + 1, :, :2]])).convex_hull for i in range(len(g) - 1)]
        return unary_union([h for h in hulls if h.area > 1e-9])

    def _quads(self):
        g = self.g
        a, b = g[:-1], g[1:]
        a2, b2 = np.roll(a, -1, axis=1), np.roll(b, -1, axis=1)
        nrm = np.cross(b2 - a, b - a2)
        cen = (a + b + a2 + b2) / 4
        axis = (a.mean(axis=1, keepdims=True) + b.mean(axis=1, keepdims=True)) / 2
        flip = np.sum(nrm * (cen - axis), axis=2) < 0
        nrm[flip] *= -1
        ln = np.linalg.norm(nrm, axis=2, keepdims=True)
        nrm = nrm / np.maximum(ln, 1e-12)
        return a, a2, b2, b, nrm

    def _union(self, sel):
        a, a2, b2, b, _ = self._quads()
        out = []
        for i, j in zip(*np.nonzero(sel)):
            q = Polygon([a[i, j, :2], a2[i, j, :2], b2[i, j, :2], b[i, j, :2]])
            if q.is_valid and q.area > 1e-10:
                out.append(q)
        if not out:
            return Polygon()
        return unary_union(out).buffer(1e-4).buffer(-1e-4)

    def facing(self, flag=None, min_dot=0.0):
        """Hợp các ô quay về máy quay (và có cờ, nếu lọc theo cờ)."""
        nrm = self._quads()[4]
        sel = nrm[..., 2] > min_dot
        if flag is not None:
            sel &= self.flags == flag if not callable(flag) else flag(self.flags)
        return self._union(sel)

    def dark(self, light, k=0.0):
        """Phần quay về máy quay mà pháp tuyến lệch khỏi nguồn sáng (n.L < k)."""
        nrm = self._quads()[4]
        sel = (nrm[..., 2] > 0.0) & (nrm @ np.asarray(light, float) < k)
        return self._union(sel)


def ellipsoid(c, r, ny=14, n=28):
    """Khối ê-líp tâm c, bán trục r = (rx, ry, rz)."""
    t = np.linspace(-math.pi / 2, math.pi / 2, ny)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    g = np.empty((ny, n, 3))
    g[..., 0] = c[0] + r[0] * np.cos(t)[:, None] * np.sin(a)[None, :]
    g[..., 1] = c[1] + r[1] * np.sin(t)[:, None]
    g[..., 2] = c[2] + r[2] * np.cos(t)[:, None] * np.cos(a)[None, :]
    return Loft(g)


def stack(levels, n=40):
    """Khối xếp từ các tiết diện ê-líp nằm ngang: mỗi tầng (y, cx, cz, rx, rz_trước, rz_sau)."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    g = np.empty((len(levels), n, 3))
    for i, (y, cx, cz, rx, rzf, rzb) in enumerate(levels):
        cs = np.cos(a)
        g[i, :, 0] = cx + rx * np.sin(a)
        g[i, :, 1] = y
        g[i, :, 2] = cz + np.where(cs >= 0, rzf, rzb) * cs
    return Loft(g)


def capsule2(a, b, ra, rb, n=20):
    """Hình chiếu của một đoạn ống thuôn (hai đầu tròn): bao lồi của hai hình tròn. a, b là điểm 3D hoặc 2D."""
    pts = np.vstack([ellipse2(a[:2], ra, n=n), ellipse2(b[:2], rb, n=n)])
    return MultiPoint(pts).convex_hull


def limb2(a, b, ra, rb, out, bo=(0.0, 0.3), bi=(0.0, 0.5), n=18):
    """Hình chiếu của một khúc tay/chân có hai mép KHÔNG đối xứng (ống thuôn đều hai bên đọc thành ống nước).
    out: vectơ 2D chỉ phía "ngoài" của khúc (phía khuỷu/gối chĩa ra). bo, bi = (độ phình, vị trí đỉnh 0..1 tính từ a)
    của mép ngoài và mép trong: đỉnh phình hai mép lệch nhau thì khúc tay có nhịp cong chứ không phải hai đường song song."""
    a2, b2 = np.asarray(a, float)[:2], np.asarray(b, float)[:2]
    d = b2 - a2
    ln = float(np.linalg.norm(d))
    if ln < 1e-6:
        return Polygon(ellipse2(a2, max(ra, rb), n=24))
    d = d / ln
    nrm = np.array([-d[1], d[0]])
    if nrm @ np.asarray(out, float)[:2] < 0:
        nrm = -nrm
    s = np.linspace(0, 1, n)
    r = ra + (rb - ra) * s
    bump = lambda pk: np.sin(math.pi * s ** (math.log(0.5) / math.log(min(max(pk, 0.05), 0.95))))
    c = a2[None, :] + d[None, :] * (ln * s)[:, None]
    outer = c + nrm[None, :] * (r + bo[0] * bump(bo[1]))[:, None]
    inner = c - nrm[None, :] * (r + bi[0] * bump(bi[1]))[:, None]
    t = np.linspace(0, math.pi, 12)[1:-1]
    cap_b = b2[None, :] + rb * (np.cos(t)[:, None] * nrm[None, :] + np.sin(t)[:, None] * d[None, :])
    cap_a = a2[None, :] + ra * (-np.cos(t)[:, None] * nrm[None, :] - np.sin(t)[:, None] * d[None, :])
    g = Polygon(np.vstack([outer, cap_b, inner[::-1], cap_a]))
    return g if g.is_valid else g.buffer(0)


def tube_dark(a, b, ra, rb, light, taper=(0.0, 0.0)):
    """Mảng bóng trên một ống thuôn nhìn từ máy quay: dải dọc mép khuất sáng. Trả về Polygon (có thể rỗng).
    taper = (đầu a, đầu b): phần chiều dài ống mà dải bóng thuôn dần về không ở mỗi đầu (0 = cắt ngang). Dải bóng của một
    khúc tay đứng riêng mà cắt ngang ở hai đầu thì đọc thành một miếng chữ nhật dán lên tay áo.
    Tiết diện tròn: phần thấy được trải từ -r tới r theo chiều ngang ống; bóng chiếm từ mép xa đèn tới -r.cos(alpha),
    alpha là góc giữa hướng sáng và hướng nhìn sau khi bỏ thành phần dọc trục."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ax = b - a
    ln = np.linalg.norm(ax)
    if ln < 1e-6:
        return Polygon()
    ax = ax / ln
    L = np.asarray(light, float)
    lp = L - ax * (L @ ax)
    vp = VIEW - ax * (VIEW @ ax)
    if np.linalg.norm(lp) < 1e-6 or np.linalg.norm(vp) < 1e-6:
        return Polygon()
    lp, vp = lp / np.linalg.norm(lp), vp / np.linalg.norm(vp)
    side = np.cross(ax, vp)                      # hướng ngang ống trên khung hình
    cosa, sina = float(lp @ vp), float(lp @ side)
    body = capsule2(a, b, ra, rb)
    if cosa <= -0.98:
        return body
    s2 = side[:2] / max(np.linalg.norm(side[:2]), 1e-9)
    sign = -1.0 if sina > 0 else 1.0             # bóng nằm ở phía ngược với thành phần ngang của ánh sáng
    cut = max(cosa, -1.0)                        # mép bóng ở sign * r * cos(alpha) tính từ trục... phía khuất
    # nửa mặt phẳng phía khuất, biên là đường song song trục, lệch sign * r * cosa
    off_a, off_b = sign * ra * cut, sign * rb * cut
    pa, pb = a[:2] + s2 * off_a, b[:2] + s2 * off_b
    d2 = (pb - pa) / max(np.linalg.norm(pb - pa), 1e-9)
    far = s2 * sign * 4.0
    half = Polygon([pa - d2 * 4, pb + d2 * 4, pb + d2 * 4 + far, pa - d2 * 4 + far])
    if taper[0] <= 0 and taper[1] <= 0:
        return body.intersection(half)
    s = np.linspace(0, 1, 28)
    sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    env = np.ones_like(s)
    if taper[0] > 0:
        env = env * sm(s / taper[0])
    if taper[1] > 0:
        env = env * sm((1 - s) / taper[1])
    r = ra + (rb - ra) * s
    c = a[:2][None, :] + (b[:2] - a[:2])[None, :] * s[:, None]
    inner = c + s2[None, :] * (sign * r * (cut + (1 - cut) * (1 - env)))[:, None]
    outer = c + s2[None, :] * (sign * r * 1.8)[:, None]
    return body.intersection(Polygon(np.vstack([inner, outer[::-1]])).buffer(0))


def ik2(root, target, l1, l2, pole):
    """Khớp giữa của chuỗi hai khúc xương cứng trong 3D: gốc, đích, hai độ dài, hướng khớp chĩa ra (pole)."""
    root, target = np.asarray(root, float), np.asarray(target, float)
    d = target - root
    dist = np.linalg.norm(d)
    dist = min(max(dist, abs(l1 - l2) + 1e-6), l1 + l2 - 1e-6)
    u = d / max(np.linalg.norm(d), 1e-9)
    target = root + u * dist
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = np.asarray(pole, float)
    p = p - u * (p @ u)
    p = p / max(np.linalg.norm(p), 1e-9)
    return root + u * a + p * h, target
