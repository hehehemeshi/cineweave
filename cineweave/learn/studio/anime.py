"""anime: nhân vật tỉ lệ anime (khoảng 6 đầu) dựng bằng khối 2,5D, vẽ ra một danh sách hình (Art).

Khác cast.py (chibi, hình phẳng theo góc nhìn cố định): ở đây đầu, tóc, thân, tay là khối 3D đơn giản (solid.py),
mỗi khung hình chiếu lại rồi mới vẽ nét. Nhờ vậy quay đầu, xoay vai ở góc nào tỉ lệ cũng giữ nguyên: mắt xa tự hẹp
lại, đường giữa mặt tự trượt, tóc phía sau tự hiện ra. Độ dài xương là hằng số vì chỉ có phép quay.

Đơn vị: 1 = chiều cao đầu (cằm tới đỉnh sọ). Gốc toạ độ nhân vật ở mặt đất, giữa hai bàn chân.

Art là danh sách lệnh vẽ theo thứ tự che nhau (fill, shade, light, line, guide). Cùng một Art được xuất thành
bản phác chì (turn.py: strokes_sketch) hoặc bản tô màu (strokes_colour).
"""
import json
import math
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from shapely import affinity

import solid as so
from solid import Xf, rot_x, rot_y, rot_z

CAST = Path(__file__).resolve().parent.parent / "memory" / "cast"


def load_spec(char_id="sao_anime", outfit=None):
    """Hồ sơ nhân vật + trang phục: phần khối và màu của trang phục (áo, khăn, găng) nằm ở outfits/<id>.json và được
    trộn vào body và palette của nhân vật, nên đổi trang phục là đổi một file, thân và mặt giữ nguyên."""
    spec = json.loads((CAST / "characters" / f"{char_id}.json").read_text(encoding="utf-8"))
    o = json.loads((CAST / "outfits" / f"{outfit or spec['default_outfit']}.json").read_text(encoding="utf-8"))
    spec["body"].update(o.get("body", {}))
    spec["palette"].update(o.get("palette", {}))
    spec["outfit"] = o["id"]
    return spec


# ====================================================================== danh sách hình

class Art:
    """Lệnh vẽ theo thứ tự: cái sau che cái trước. Toạ độ là toạ độ nhân vật (x, y)."""

    def __init__(self):
        self.items = []

    def fill(self, geom, col, line=True, lw=1.0, soft=0.0, lcol="line"):
        """Mảng màu phẳng (và nét viền kín). geom: shapely hoặc mảng điểm."""
        for p in _polys(geom, soft):
            self.items.append(dict(k="fill", pts=so.ring(p, 0.008), col=col, line=line, lw=lw, lcol=lcol))

    def shade(self, geom, col, within=None, tone="sh"):
        """Mảng bóng (tone='sh') hoặc mảng sáng (tone='hi') của màu col, cắt trong hình within."""
        if geom is None or geom.is_empty:
            return
        if within is not None:
            geom = geom.intersection(within.buffer(-0.004))
        for p in _polys(geom, 0.0, min_area=4e-5):
            self.items.append(dict(k="shade", pts=so.ring(p, 0.008), col=col, tone=tone))

    def line(self, pts, lw=1.0, col="line", taper=(0.25, 0.25), clip=None, closed=False):
        """Nét hở (hoặc kín). clip: chỉ giữ phần nằm trong hình shapely này."""
        pts = np.asarray(pts, float)[:, :2]
        if len(pts) < 2:
            return
        if clip is not None:
            if clip.is_empty:
                return
            for ln in so.lines(LineString(pts).intersection(clip)):
                self.items.append(dict(k="line", pts=np.asarray(ln.coords), lw=lw, col=col, taper=taper, closed=False))
            return
        self.items.append(dict(k="line", pts=pts, lw=lw, col=col, taper=taper, closed=closed))

    def guide(self, pts, closed=False):
        """Nét dựng hình: chỉ hiện ở bản phác."""
        self.items.append(dict(k="guide", pts=np.asarray(pts, float)[:, :2], closed=closed))


def _polys(geom, soft=0.0, min_area=2e-5):
    if isinstance(geom, np.ndarray) or isinstance(geom, (list, tuple)):
        geom = so.poly(geom)
    if soft > 0:
        geom = so.soften(geom, soft)
    return so.polys(geom, min_area)


def P2(p):
    return np.asarray(p, float)[..., :2]


# ====================================================================== đầu

def _tab(pairs):
    a = np.asarray(pairs, float)
    return PchipInterpolator(a[:, 0], a[:, 1])


class Head:
    """Khối đầu. Toạ độ đầu: gốc ở khớp cổ-sọ (ngang dái tai), y lên, z ra trước mặt; cằm ở y = -PIV."""

    PIV = 0.20                                    # khớp cổ nằm trên cằm bấy nhiêu

    def __init__(self, spec):
        h = spec["head"]
        self.s = h
        self.A, self.ZF, self.ZB = _tab(h["half_width"]), _tab(h["front"]), _tab(h["back"])
        self.nose = h["nose"]
        self.face = spec["face"]
        self.fcurve = self.face["curve"]
        self.hair = spec["hair"]
        ny, n = 60, 72
        t = np.linspace(0, 1, ny)
        self.ys = 0.5 - 0.5 * np.cos(t * math.pi)                         # dày ở cằm và đỉnh
        self.lon = np.linspace(-180, 180, n, endpoint=False)
        Y, LON = np.meshgrid(self.ys, self.lon, indexing="ij")
        self.skull = so.Loft(self.surf(Y, LON))
        # vỏ tóc: sọ nới ra. Lưới chạy từ chân tóc lên đỉnh nên mép dưới của mảng tóc là đúng đường chân tóc
        nt = 40
        t = np.sin(np.linspace(0, 1, nt) * math.pi / 2)[:, None]
        lon_h = np.linspace(-180, 180, 120, endpoint=False)
        hl = self.hairline(lon_h)[None, :]
        Yh = hl + (1.0 - hl) * t
        self.cap_loft = so.Loft(self.shell(Yh, np.repeat(lon_h[None, :], nt, axis=0)))

    # ---- bề mặt sọ: (y tính từ cằm, kinh độ: 0 = trước mặt, 90 = bên +x) -> điểm 3D trong toạ độ đầu
    def _zmid(self, y):
        zf, zb = self.ZF(y), self.ZB(y)
        return np.maximum(-0.02, zb + 0.45 * (zf - zb))

    def surf(self, y, lon, nose=True):
        y, lon = np.asarray(y, float), np.asarray(lon, float)
        a, zf, zb, zm = self.A(y), self.ZF(y), self.ZB(y), self._zmid(y)
        s, c = np.sin(np.radians(lon)), np.cos(np.radians(lon))
        p = np.clip(2.0 + (self.s["flat"] - 2.0) * np.clip((0.78 - y) / 0.25, 0, 1), 2.0, None)   # mặt phẳng hơn sọ
        e = np.where(c >= 0, 2.0 / p, 1.0)
        x = a * np.sign(s) * np.abs(s) ** e
        z = np.where(c >= 0, zm + (zf - zm) * np.abs(c) ** e, zm - (zm - zb) * np.abs(c))
        if nose:
            z = z + np.where(c > 0, self._bump(x, y), 0.0)
        return np.stack([x, y - self.PIV, z], axis=-1)

    def _bump(self, x, y):
        nz = self.nose
        up = np.where(y >= nz["y"], nz["up"], nz["down"])
        b = nz["h"] * np.exp(-((y - nz["y"]) / up) ** 2) * np.exp(-(x / nz["w"]) ** 2)
        for ly, lh in nz["lips"]:
            b = b + lh * np.exp(-((y - ly) / 0.022) ** 2) * np.exp(-(x / 0.07) ** 2)
        return b

    def feat(self, u, v, lift=0.0):
        """Điểm trên 'mặt nạ' khuôn mặt (phẳng hơn bề mặt thật, để mắt xa không bị ép quá): (u ngang, v từ cằm)."""
        u, v = np.asarray(u, float), np.asarray(v, float)
        z = self.ZF(v) - self.fcurve * u * u + lift
        return np.stack([u, v - self.PIV, z], axis=-1)

    # ---- vỏ tóc
    def shell(self, y, lon, lift=0.0):
        y, lon = np.asarray(y, float), np.asarray(lon, float)
        H = self.hair
        p = self.surf(np.clip(y, 0.0, 1.0), lon, nose=False)
        cy = 0.56 - self.PIV
        k = H["off"] + lift
        back = np.clip(-np.cos(np.radians(lon)), 0, 1)
        out = p.copy()
        out[..., 0] = p[..., 0] * (1 + k * 2.4)
        out[..., 2] = -0.03 + (p[..., 2] + 0.03) * (1 + k * 2.2 + H["back_extra"] * back)
        out[..., 1] = np.where(p[..., 1] > cy, cy + (p[..., 1] - cy) * (1 + k * 2.6), p[..., 1])
        return out

    def hairline(self, lon):
        a = np.abs(((np.asarray(lon, float) + 180) % 360) - 180)
        return np.interp(a, *zip(*self.hair["hairline"]))

    def shell_normal(self, y, lon):
        d = 0.5
        p0 = self.shell(y, lon)
        ty = self.shell(y + 0.004, lon) - p0
        tl = self.shell(y, lon + d) - p0
        n = np.cross(tl, ty)
        return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


# ====================================================================== mắt, mày, miệng (toạ độ mặt u, v)

def _spline(pts, n=24):
    a = np.asarray(pts, float)
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))])
    tt = np.linspace(0, t[-1], n)
    return np.stack([PchipInterpolator(t, a[:, 0])(tt), PchipInterpolator(t, a[:, 1])(tt)], axis=1)


def eye_shapes(F, e):
    """Hình một con mắt trong toạ độ riêng (x ra phía thái dương, y lên; tâm ở giữa mắt).
    e: open 0..1, joy 0..1 (nhắm cười cong lên), squint, gaze (gx, gy), wide."""
    E = F["eye"]
    hw, hh = E["hw"], E["hh"] * (1 + 0.10 * e.get("wide", 0.0))
    o = float(np.clip(e.get("open", 1.0), 0, 1))
    joy = float(np.clip(e.get("joy", 0.0), 0, 1))
    sq = e.get("squint", 0.0)
    x = np.linspace(-1, 1, 33)
    arch = (1 - x * x)
    # mí trên lúc mở: đỉnh lệch về phía trong; đuôi mắt cao hơn đầu mắt một chút
    up_open = hh * (0.16 + 0.92 * arch ** 0.62 * (1 - 0.10 * x)) + 0.10 * hh * x
    lo_open = -hh * (0.12 + 0.88 * arch ** 0.80) + 0.10 * hh * x + sq * 0.30 * hh * arch
    # nhắm: chớp mắt = đường võng xuống; nhắm cười = vòm cong lên
    blink = -hh * (0.30 + 0.32 * arch) + 0.10 * hh * x
    smile = hh * (-0.28 + 0.52 * arch) + 0.06 * hh * x
    closed = blink * (1 - joy) + smile * joy
    up = closed + (up_open - closed) * o
    # mắt hé nửa chừng (đang chớp): mí trên gần thẳng mà đuôi mắt cao sẽ đọc thành lườm; hạ đuôi mí ở giữa hành trình
    up = up - 0.17 * hh * x * math.sin(math.pi * o)
    lo = np.minimum(lo_open, up - 1e-4) if o > 0.02 else up - 1e-4
    X = x * hw
    out = {"hw": hw, "open": o, "joy": joy}
    out["upper"] = np.stack([X, up], axis=1)
    out["lower"] = np.stack([X, lo], axis=1)
    if o > 0.04:
        opening = so.poly(np.vstack([out["upper"], out["lower"][::-1]]))
        out["opening"] = opening
        gx, gy = e.get("gaze", (0.0, 0.0))
        c = (gx * hw * 0.36, -0.03 * hh + gy * hh * 0.25)
        rx, ry = E["iris_rx"], E["iris_ry"] * (1 + 0.05 * e.get("wide", 0.0))
        iris = so.poly(so.ellipse2(c, rx, ry, 48))
        out["iris"] = iris.intersection(opening)
        out["pupil"] = so.poly(so.ellipse2((c[0], c[1] - 0.004), rx * 0.42, ry * 0.46, 32)).intersection(opening)
        # nửa trên tròng mắt sẫm hơn (bóng của mí)
        band = so.poly(np.vstack([out["upper"] + (0, 0.02), (out["upper"] - (0, ry * 0.85))[::-1]]))
        out["iris_dark"] = out["iris"].intersection(band)
        # vệt sáng dưới tròng
        low = so.poly(so.ellipse2((c[0], c[1] - ry * 0.62), rx * 0.62, ry * 0.30, 32))
        out["iris_light"] = out["iris"].intersection(low)
        out["white_shade"] = opening.intersection(
            so.poly(np.vstack([out["upper"] + (0, 0.02), (out["upper"] - (0, hh * 0.30))[::-1]])))
        out["c"] = c
        out["rx"], out["ry"] = rx, ry
    # hàng mi trên: mảng đặc, dày nhất ở hai phần ba ngoài, có đuôi
    th = E["lash"] * (0.35 + 0.65 * np.clip((x + 1) / 1.2, 0, 1) ** 0.8) * (0.55 + 0.45 * o) * (1 - 0.35 * joy)
    top = np.stack([X, up + th], axis=1)
    tail = np.array([[hw * (1.14 + 0.05 * o), up[-1] + th[-1] * 0.9 + 0.012 * o], [hw * 1.02, up[-1] - 0.012]])
    out["lash"] = so.poly(np.vstack([out["upper"], tail[::-1][:1], tail[:1], top[::-1]]))
    out["crease"] = np.stack([X[6:25], up[6:25] + th[6:25] + hh * (0.16 + 0.06 * o)], axis=1)
    out["lower_line"] = out["lower"][15:31]
    return out


def brow_curve(F, e, side):
    B = F["brow"]
    x = np.linspace(0, 1, 15)
    u = B["u0"] + (B["u1"] - B["u0"]) * x
    v = B["v"] + B["arch"] * np.sin(x * math.pi * 0.9) + e.get("brow", 0.0) * 0.03 \
        + e.get("brow_tilt", 0.0) * 0.03 * (1 - 2 * x)
    return np.stack([side * u, v], axis=1)


def mouth_shapes(F, e):
    M = F["mouth"]
    sm, op = e.get("smile", 0.0), e.get("mouth", 0.0)
    hw = M["hw"] * (1 + 0.55 * sm + 0.15 * op)
    x = np.linspace(-1, 1, 21)
    top = M["v"] + M["rise"] * sm * (x * x - 0.35)
    out = {"line": np.stack([x * hw, top], axis=1)}
    if op > 0.05:
        depth = M["open"] * op
        bot = top - depth * (1 - x * x) ** 0.7
        out["open"] = so.poly(np.vstack([np.stack([x * hw, top], axis=1), np.stack([x * hw, bot], axis=1)[::-1]]))
        tv = top.min() - depth * 0.62
        out["tongue"] = out["open"].intersection(so.poly(so.ellipse2((0, tv - depth * 0.3), hw * 0.62, depth * 0.55, 24)))
    return out


# ====================================================================== lọn tóc, dải khăn

def sheet_facing(grid, centre):
    """Phần quay về máy quay của một mảnh lưới hở (ns, nw, 3) nằm trên bề mặt; centre: tâm khối để định hướng."""
    a, b = grid[:-1, :-1], grid[1:, :-1]
    a2, b2 = grid[:-1, 1:], grid[1:, 1:]
    nrm = np.cross(a2 - a, b - a)
    cen = (a + b + a2 + b2) / 4
    flip = np.sum(nrm * (cen - centre), axis=2) < 0
    nrm[flip] *= -1
    out = []
    for i, j in zip(*np.nonzero(nrm[..., 2] > 0)):
        q = Polygon([a[i, j, :2], a2[i, j, :2], b2[i, j, :2], b[i, j, :2]])
        if q.is_valid and q.area > 1e-10:
            out.append(q)
    if not out:
        return Polygon()
    return unary_union(out).buffer(2e-4).buffer(-2e-4)


def ribbon(spine, width, round_root=False):
    """Hình 2D của một lọn/dải: sống lưng (n, 2 hoặc 3) và bề rộng theo từng điểm. Trả về (polygon, mép trái, mép phải)."""
    p = P2(spine)
    t = np.gradient(p, axis=0)
    t = t / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    nrm = np.stack([-t[:, 1], t[:, 0]], axis=1)
    w = np.asarray(width, float)[:, None] / 2
    left, right = p + nrm * w, p - nrm * w
    return so.poly(np.vstack([left, right[::-1]])), left, right


def chain_resample(pts, n):
    p = np.asarray(pts, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    s = np.linspace(0, d[-1], n)
    return np.stack([np.interp(s, d, p[:, k]) for k in range(p.shape[1])], axis=1)


def smooth_chain(pts, n=28):
    """Chuỗi đốt -> đường cong mượt qua các đốt (Catmull-Rom), n điểm."""
    p = np.asarray(pts, float)
    t = np.arange(len(p))
    tt = np.linspace(0, len(p) - 1, n)
    from scipy.interpolate import CubicSpline
    return CubicSpline(t, p, bc_type="natural")(tt)


def lock_width(n, w0, kind="hair"):
    s = np.linspace(0, 1, n)
    root = np.clip(s / 0.24, 0, 1)
    root = root * root * (3 - 2 * root)                   # gốc lọn thuôn dần để chìm vào mảng tóc trên đầu, không thành bậc
    if kind == "hair":                                # lọn tóc: phình nhẹ rồi nhọn dần
        return w0 * (0.85 + 0.25 * np.sin(s * math.pi * 0.7)) * (1 - s ** 2.4) ** 0.75 * (0.15 + 0.85 * root) + 0.004
    if kind == "side":
        return w0 * (0.9 + 0.2 * np.sin(s * math.pi * 0.6)) * (1 - s ** 2.6) ** 0.8 * (0.35 + 0.65 * root) + 0.003
    return np.full(n, w0)                              # dải khăn: rộng đều


# ====================================================================== vẽ đầu

def draw_head(art, H, xf, e, light, st=None, parts=("face", "hair"), cover=None, cap=None, cover_up=None, behind=None):
    """Vẽ đầu: da mặt, mắt mũi miệng, vỏ tóc, tóc mái. xf: toạ độ đầu -> toạ độ nhân vật.
    e: biểu cảm (open, joy, squint, gaze, smile, mouth, brow, brow_tilt, blush). st: trạng thái tóc mái
    {'bang': [(dlon, dy)...]}. Trả về dict các hình đã dựng (head, cap, bangs) để phần khác dùng làm vật chắn."""
    F, HR = H.face, H.hair
    st = st or {}
    L = np.asarray(light, float)
    cast2 = -L[:2] / max(L[2], 0.35)                           # hướng bóng đổ trên khung hình ứng với 1 đơn vị khe hở
    skull = H.skull.moved(xf)
    head = so.soften(skull.outline(), 0.004)
    fwd = xf.dir((0, 0, 1))
    facing = float(fwd[2])
    H.fcurve = F["curve"] + F.get("curve_side", 2.2) * (1 - max(facing, 0.0)) ** 2
    out = {"head": head, "facing": facing}
    centre = xf((0, 0.56 - H.PIV, -0.03))

    def fmap(uv, lift=0.0):
        uv = np.asarray(uv, float)
        return P2(xf(H.feat(uv[:, 0], uv[:, 1], lift)))

    def fpoly(g, side, c, lift=0.0):
        """Hình trong toạ độ riêng của mắt -> hình trên khung, cắt trong mặt."""
        res = []
        for p in so.polys(g, 1e-7):
            xy = np.asarray(p.exterior.coords)[:-1]
            q = so.poly(fmap(np.stack([side * (c[0] + xy[:, 0]), c[1] + xy[:, 1]], axis=1), lift))
            res.append(q)
        return unary_union(res).intersection(head) if res else Polygon()

    shell = H.cap_loft.moved(xf)
    if cap is None:
        cap = so.soften(shell.facing(), 0.008)
    # ---- tóc mái: mảnh trên vỏ tóc, gốc ở chân tóc
    bangs = []
    ns, nw = 22, 7
    s = np.linspace(0, 1, ns)
    for i, b in enumerate(HR["bangs"]):
        dlon, dy = (st.get("bang") or [(0, 0)] * len(HR["bangs"]))[i]
        l0, l1 = b["lon"]
        lt, yt = b["tip"][0] + dlon, b["tip"][1] + dy
        k = s ** b["bend"]
        yy = HR["root_y"] + (yt - HR["root_y"]) * s
        left, right = l0 + (lt - l0) * k, l1 + (lt - l1) * k
        belly = 2.2 * np.sin(s * math.pi) * (1 - s)                # lọn phình nhẹ ở giữa
        left, right = left - belly, right + belly
        w = np.linspace(0, 1, nw)
        LON = left[:, None] + (right - left)[:, None] * w[None, :]
        Y = np.repeat(yy[:, None], nw, axis=1)
        lift = 0.012 + 0.03 * s[:, None] ** 1.5 + 0.0 * LON
        g = xf(H.shell(Y, LON, lift))
        pg = sheet_facing(g, centre)
        if not pg.is_empty:
            edge = np.vstack([g[5:, 0, :2], g[5:, -1, :2][::-1]])
            lit_right = L[0] >= 0
            half = sheet_facing(g[:, :2] if lit_right else g[:, -2:], centre)
            nmid = xf.dir(H.shell_normal(float(yy[ns // 2]), float((left[ns // 2] + right[ns // 2]) / 2)))
            bangs.append(dict(poly=pg, edge=edge, dark=half, z=float(g[ns // 2, nw // 2, 2]), nz=float(nmid[2]),
                              face=abs(b["tip"][0]) < 55))          # lọn mái ở thái dương nằm trên nền tóc: không đánh dải bóng
    out["cap"], out["bangs"] = cap, bangs
    hair_all = unary_union([cap] + [b["poly"] for b in bangs]) if bangs else cap
    out["hair"] = hair_all

    if "face" in parts:
        art.fill(head, "skin", lw=1.0)
        _head_guides(art, H, xf)
        # bóng khối trên mặt: chỉ dải ở mép khuất
        art.shade(so.close(skull.dark(L, k=-0.32), 0.03), "skin", within=head)
        # bóng tóc mái đổ lên trán
        off = cast2 * 0.05
        art.shade(affinity.translate(hair_all, off[0], off[1] - 0.012).intersection(head).difference(hair_all.buffer(-0.002)),
                  "skin", within=head)
        if facing > -0.30:
            _face(art, H, e, fmap, fpoly, head, xf, L, facing, fwd)
    if "hair" in parts:
        # mảng tóc trên đầu liền với các lọn tự do phía trước nó: lấp khe giữa mép vỏ tóc và gốc lọn
        mass = cap
        cl = lambda g: g.buffer(0.07, join_style=1).buffer(-0.07, join_style=1)
        front = cover_up if cover_up is not None else cover
        pieces = [cap]
        if front is not None and not front.is_empty:
            pieces.append(cl(unary_union([cap, front])))
        if behind is not None and not behind.is_empty:         # lọn mọc sau đầu vẫn nằm sau: chỉ lấy phần lấp khe, ngoài vùng da mặt
            jb = unary_union([cap, behind])
            pieces.append(jb.buffer(0.11, join_style=1).buffer(-0.11, join_style=1).difference(behind.buffer(-0.003)).difference(head.buffer(0.012)))
        mass = unary_union(pieces).buffer(0.002).buffer(-0.002)
        art.fill(mass, "hair", line=False)
        dk = so.close(shell.dark(L, k=-0.05), 0.03)
        if cover is not None and not cover.is_empty:
            dk = dk.difference(cover.buffer(0.05))
        for pc in so.polys(so.smooth(dk.intersection(cap), 0.03), 0.012):
            art.shade(pc, "hair")
        for pc in so.polys(mass):                         # nét viền: bỏ đoạn mà lọn tóc tự do nối tiếp
            edge = pc.exterior
            for cv in (cover, behind):
                if cv is not None and not cv.is_empty:
                    edge = edge.difference(cv.buffer(0.012))
            for ln in so.lines(edge, 0.12):
                art.line(np.asarray(ln.coords), lw=1.0, col="line_hair", taper=(0.5, 0.5))
        # vệt sáng vòng trên tóc (zigzag), chỉ ở phần quay về máy quay
        for b in sorted(bangs, key=lambda b: b["z"]):
            art.fill(b["poly"], "hair", line=False)
            if b["nz"] > 0.45 and b["face"]:
                art.shade(b["dark"], "hair", within=b["poly"])
            if b["nz"] > 0.45:                            # lọn mái nhìn gần như nghiêng cạnh thì không viền (chỉ còn hai nét chập nhau)
                art.line(b["edge"], lw=0.9, col="line_hair", clip=b["poly"].buffer(0.004), taper=(0.4, 0.4))
        _hair_shine(art, H, xf, centre, hair_all, L)
    return out


def _head_guides(art, H, xf):
    """Nét dựng: quả cầu sọ, đường mày vòng quanh, đường giữa mặt (chỉ phần quay về máy quay)."""
    c = xf((0, 0.58 - H.PIV, -0.03))
    art.guide(so.ellipse2(c[:2], 0.435, n=40), closed=True)
    lon = np.arange(-180, 181, 6.0)
    for pts, nrm in ((H.surf(np.full_like(lon, 0.60), lon, nose=False), None),
                     (H.surf(np.linspace(0.02, 0.98, 40), np.zeros(40), nose=False), None)):
        w = xf(pts)
        ctr = xf((0, 0.5 - H.PIV, -0.03))
        vis = (w - ctr)[:, 2] > 0.0
        run = []
        for k in range(len(w)):
            if vis[k]:
                run.append(w[k, :2])
            if (not vis[k] or k == len(w) - 1) and len(run) > 2:
                art.guide(np.array(run))
            if not vis[k]:
                run = []


def _hair_shine(art, H, xf, centre, hair, L):
    """Vệt sáng trên tóc: một dải zigzag chạy ngang quanh đầu, chỉ hiện ở phần vỏ tóc hướng về nguồn sáng."""
    S = H.hair["shine"]
    lon = np.arange(-170, 171, 5.0)
    i = np.arange(len(lon))
    lo = S["y"] - S["h"] / 2 - S["zig"] * (i % 2)
    hi = S["y"] + S["h"] / 2 + S["zig"] * 0.6 * ((i + 1) % 2)
    n = xf.dir(H.shell_normal(np.full_like(lon, S["y"]), lon))
    keep = (n @ L) > S["min_dot"]
    runs, cur = [], []
    for k in range(len(lon)):
        if keep[k]:
            cur.append(k)
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    for r in runs:
        if len(r) < 3:
            continue
        r = np.array(r)
        g = np.stack([xf(H.shell(lo[r], lon[r], 0.03)), xf(H.shell(hi[r], lon[r], 0.03))], axis=0)
        # thuôn hai đầu dải
        m = (g[0] + g[1]) / 2
        for k, f in ((0, 1.0), (-1, 1.0), (1, 0.55), (-2, 0.55)):
            if len(r) > 5 or f == 1.0:
                g[0][k] = g[0][k] + (m[k] - g[0][k]) * f
                g[1][k] = g[1][k] + (m[k] - g[1][k]) * f
        art.shade(sheet_facing(g, centre), "hair", within=hair, tone="hi")


def _face(art, H, e, fmap, fpoly, head, xf, L, facing, fwd):
    F = H.face
    E = F["eye"]
    c = (E["u"], E["v"])
    # má hồng
    bl = F["blush"]
    if e.get("blush", 1.0) > 0.05:
        for side in (-1, 1):
            n = xf.dir((side * 2 * H.fcurve * bl["u"], 0, 1.0))
            if n[2] > 0.25:
                q = so.poly(fmap(so.ellipse2((side * bl["u"], bl["v"]), bl["rx"], bl["ry"], 28)))
                art.fill(q.intersection(head.buffer(-0.01)), "blush", line=False)
    for side in (-1, 1):
        n = xf.dir((side * 2 * H.fcurve * E["u"], 0, 1.0))
        n = n / np.linalg.norm(n)
        if n[2] < 0.10:
            continue
        ee = dict(e)
        gx, gy = e.get("gaze", (0.0, 0.0))
        ee["gaze"] = (gx * side, gy)                      # gaze gx > 0 = nhìn về bên phải khung hình
        S = eye_shapes(F, ee)
        clipf = head.buffer(-0.006)
        if "opening" in S:
            art.fill(fpoly(S["opening"], side, c), "white", line=False)
            art.shade(fpoly(S["white_shade"], side, c), "white")
            iris = fpoly(S["iris"], side, c)
            art.fill(iris, "iris", line=False)
            art.shade(fpoly(S["iris_dark"], side, c), "iris")
            art.shade(fpoly(S["iris_light"], side, c), "iris", tone="hi")
            art.fill(fpoly(S["pupil"], side, c), "pupil", line=False)
            # đốm sáng: về phía nguồn sáng trên khung hình
            sx = side * (1 if L[0] >= 0 else -1)
            cx, cy = S["c"]
            h1 = so.poly(so.ellipse2((cx + sx * S["rx"] * 0.40, cy + S["ry"] * 0.42), S["rx"] * 0.34, S["ry"] * 0.26, 20))
            h2 = so.poly(so.ellipse2((cx - sx * S["rx"] * 0.42, cy - S["ry"] * 0.40), S["rx"] * 0.15, S["ry"] * 0.12, 14))
            art.fill(fpoly(h1.intersection(S["opening"].buffer(0.01)), side, c), "glint", line=False)
            art.fill(fpoly(h2.intersection(S["opening"]), side, c), "glint", line=False)
            art.line(fmap(np.stack([side * (c[0] + S["lower_line"][:, 0]), c[1] + S["lower_line"][:, 1]], axis=1)),
                     lw=0.75, col="lash", clip=clipf, taper=(0.2, 0.9))
        art.fill(fpoly(S["lash"], side, c), "lash", line=False)
        if S["open"] > 0.5:
            art.line(fmap(np.stack([side * (c[0] + S["crease"][:, 0]), c[1] + S["crease"][:, 1]], axis=1)),
                     lw=0.55, col="line_skin", clip=clipf, taper=(0.2, 0.2))
    # mũi: vạch nhỏ ở đầu mũi; khi mặt quay nghiêng nhiều thì đường bao đã có mũi
    if facing > 0.45:
        nz = H.nose
        tip = np.array([[0.0, F["nose_v"] + 0.022], [0.004, F["nose_v"] - 0.004]])
        art.line(P2(xf(H.feat(tip[:, 0], tip[:, 1], nz["h"] * 0.9))), lw=0.8, col="line_skin", taper=(0.5, 0.9), clip=head)
    # miệng (ở mặt nghiêng hẳn thì đường bao đã có môi)
    if facing < 0.18:
        return
    M = mouth_shapes(F, e)
    if "open" in M:
        art.fill(so.poly(fmap(np.asarray(M["open"].exterior.coords)[:-1])).intersection(head), "mouth", lw=0.8)
        if not M["tongue"].is_empty:
            for p in so.polys(M["tongue"], 1e-7):
                art.fill(so.poly(fmap(np.asarray(p.exterior.coords)[:-1])).intersection(head), "tongue", line=False)
    else:
        art.line(fmap(M["line"]), lw=0.9, col="line", taper=(0.35, 0.35), clip=head.buffer(-0.004))


def draw_brows(art, H, xf, e, head):
    F = H.face
    for side in (-1, 1):
        n = xf.dir((side * 2 * H.fcurve * F["eye"]["u"], 0, 1.0))
        if n[2] / np.linalg.norm(n) < 0.10:
            continue
        uv = brow_curve(F, e, side)
        art.line(P2(xf(H.feat(uv[:, 0], uv[:, 1], 0.05))), lw=1.25, col="brow", taper=(0.75, 0.25), clip=head)


# ====================================================================== cả nhân vật

POSE = dict(
    pos=(0.0, 0.0),             # dời cả người trên khung (x, y)
    body_yaw=0.0,               # thân quay quanh trục đứng: 0 = đối diện máy quay, 180 = quay lưng
    lean=0.0,                   # thân ngả về phía trước mặt của chính nó (độ), quay quanh hông
    body_roll=0.0,              # thân nghiêng sang bên trên khung hình
    shrug=0.0,                  # hai vai nhấc lên (đơn vị đầu)
    head_yaw=0.0, head_pitch=0.0, head_roll=0.0,     # đầu, tính theo máy quay (không theo thân)
    hands="behind",             # hai tay chắp sau lưng
    hand_y=3.22, hand_z=-0.47,
)
EXPR = dict(open=1.0, joy=0.0, squint=0.0, wide=0.0, gaze=(0.0, 0.0), smile=0.0, mouth=0.0, brow=0.0, brow_tilt=0.0,
            blush=1.0)


class Character:
    def __init__(self, char_id="sao_anime", outfit=None):
        self.spec = load_spec(char_id, outfit)
        self.H = Head(self.spec)
        self.B = self.spec["body"]
        self.pal = self.spec["palette"]
        self.hip = np.array([0.0, 3.0, 0.0])
        self.pivot = np.array([0.0, self.B["chin_y"] + Head.PIV, 0.0])       # khớp cổ-sọ trong toạ độ thân
        self.locks = self._rest_locks()
        self.tails = self._rest_tails()

    # ---- khung toạ độ
    def frames(self, p):
        R = rot_z(p["body_roll"]) @ rot_y(p["body_yaw"]) @ rot_x(-p["lean"])
        Xb = Xf(t=(p["pos"][0], p["pos"][1], 0.0)) @ Xf.about(R, self.hip)
        piv = Xb(self.pivot + (0, p["shrug"] * 0.25, 0))
        Rh = rot_z(p["head_roll"]) @ rot_y(p["head_yaw"]) @ rot_x(p["head_pitch"])
        return Xb, Xf(Rh, piv)

    # ---- hình nghỉ của các lọn tóc tự do (toạ độ đầu) và đuôi khăn (toạ độ thân)
    def _rest_locks(self, n=10):
        """Lọn tóc sau mọc từ cao trên vỏ tóc, ôm theo vỏ tóc xuống tới điểm buông (y của lọn) rồi mới rủ tự do."""
        H, out = self.H, []
        sm = lambda a: np.clip(a, 0, 1) ** 2 * (3 - 2 * np.clip(a, 0, 1))
        for kind in ("side", "back"):
            for i, d in enumerate(H.hair[kind]):
                rise = d.get("rise", 0.30 if kind == "back" else 0.16)
                ytop = np.linspace(min(d["y"] + rise, 0.93), d["y"], 6)
                on = H.shell(ytop, np.full(6, float(d["lon"])), -0.015)
                s = np.linspace(0, 1, 14)[1:, None]
                hang = on[-1][None, :] + np.array([0.0, -1.0, 0.0])[None, :] * d["len"] * s
                if kind == "back":
                    r = 1 - 0.07 * sm(s / 0.4) + 0.10 * sm((s - 0.45) / 0.55)
                    hang[:, 0] *= r[:, 0]
                    hang[:, 2] = -0.03 + (hang[:, 2] + 0.03) * r[:, 0]
                else:
                    hang[:, 0] *= (1 - 0.10 * sm(s / 0.5))[:, 0]
                    hang[:, 2] += 0.05 * sm(s / 0.6)[:, 0]
                pts = chain_resample(np.vstack([on, hang]), n)
                out.append(dict(kind=kind, lon=d["lon"], y=d["y"], w=d["w"], rest=pts,
                                seg=np.linalg.norm(np.diff(pts, axis=0), axis=1)))
        return out

    def _rest_tails(self, n=9):
        out = []
        for d in self.B["scarf_tails"]:
            s = np.linspace(0, 1, n)[:, None]
            pts = np.asarray(d["at"], float)[None, :] + np.array([0.0, -1.0, -0.12])[None, :] * d["len"] * s
            out.append(dict(kind="tail", w=d["w"], rest=pts, seg=np.linalg.norm(np.diff(pts, axis=0), axis=1)))
        return out

    def collide(self, pts, Xb, Xh):
        """Đẩy các điểm (toạ độ nhân vật) ra khỏi đầu, cổ-khăn và thân trên."""
        pts = np.array(pts, float)
        for X, c, r in ((Xh, (0, 0.36, -0.03), (0.44, 0.52, 0.50)), (Xb, (0, 4.78, 0.0), (0.40, 0.30, 0.38)),
                        (Xb, (0, 4.22, -0.02), (0.66, 0.50, 0.37)), (Xb, (0, 3.45, 0.0), (0.56, 0.75, 0.42))):
            loc = (pts - X.t) @ X.R                      # về toạ độ riêng của khối
            q = (loc - np.asarray(c)) / np.asarray(r)
            d = np.linalg.norm(q, axis=1)
            inside = d < 1.0
            if inside.any():
                q[inside] = q[inside] / np.maximum(d[inside], 1e-6)[:, None]
                loc[inside] = np.asarray(c) + q[inside] * np.asarray(r)
                pts = loc @ X.R.T + X.t
        return pts

    def rest_state(self, p):
        """Tóc và khăn ở hình nghỉ cho dáng p (không gió, không trễ)."""
        Xb, Xh = self.frames(p)
        st = {"locks": [self.collide(Xh(l["rest"]), Xb, Xh) for l in self.locks],
              "tails": [Xb(t["rest"]) for t in self.tails], "bang": None}
        return st

    # ---- vẽ
    def draw(self, art, p, e, light, st=None):
        B, H = self.B, self.H
        L = np.asarray(light, float)
        Xb, Xh = self.frames(p)
        st = st or self.rest_state(p)
        cast2 = -L[:2] / max(L[2], 0.35)
        zaxis = lambda y: float(Xb((0, y, 0))[2])

        # ---- thân áo
        coat = so.stack([(y, 0, 0, rx, zf, zb) for y, rx, zf, zb in B["coat"]], n=48)
        # nội suy thêm tầng cho mép bóng mượt
        coat = so.Loft(_densify(coat.g, 4)).moved(Xb)
        torso = so.soften(coat.outline(), 0.006)

        # ---- tay
        arms = []
        for side in (-1, 1):
            sh = np.array([side * B["shoulder"][0], B["shoulder"][1] + p["shrug"], B["shoulder"][2]])
            wr = np.array([side * 0.07, p["hand_y"], p["hand_z"]])
            el, wr = so.ik2(sh, wr, B["upper_arm"], B["forearm"], (side * 1.0, -0.15, p.get("elbow_back", -0.50)))
            hd = np.array([-side * 0.80, -0.58, 0.10])
            hd = hd / np.linalg.norm(hd)
            arms.append(dict(side=side, S=Xb(sh), E=Xb(el), W=Xb(wr), hd=Xb.dir(hd)))
        r0, r1, r2 = B["arm_r"]

        def elbow_half(a, which):
            """Nửa mặt phẳng về phía khúc tay `which`, biên là đường phân giác ở khuỷu: bóng hai khúc gặp nhau ở một nếp gấp thẳng."""
            E = a["E"][:2]
            u = a["S"][:2] - E
            f = a["W"][:2] - E
            u, f = u / max(np.linalg.norm(u), 1e-6), f / max(np.linalg.norm(f), 1e-6)
            d = u - f
            if np.linalg.norm(d) < 1e-3:
                d = u
            d = d / np.linalg.norm(d) * (1 if which == "upper" else -1)
            t = np.array([-d[1], d[0]])
            return so.poly(np.array([E - t * 3, E + t * 3, E + t * 3 + d * 3, E - t * 3 + d * 3]))

        def arm_seg(a, which):
            """(hình, bóng, màu) của khúc tay."""
            if which == "upper":
                g = so.capsule2(a["S"], a["E"], r0, r1)
                return g, so.tube_dark(a["S"], a["E"], r0, r1, L).intersection(elbow_half(a, "upper")), "coat"
            g = so.capsule2(a["E"], a["W"], r1, r2)
            return g, so.tube_dark(a["E"], a["W"], r1, r2, L).intersection(elbow_half(a, "fore")), "coat"

        def hand(a):
            d = a["hd"]
            W = a["W"]
            fa = a["W"] - a["E"]
            fa = fa / max(np.linalg.norm(fa), 1e-9)
            c0, c1 = W - fa * 0.07, W + fa * 0.0
            cuff = so.capsule2(c0, c1, r2 + 0.016, r2 + 0.016)
            art.fill(cuff, "trim")
            art.shade(so.tube_dark(c0, c1, r2 + 0.016, r2 + 0.016, L), "trim", within=cuff)
            hr = B["hand"]["r"]
            # găng: khối ê-líp dài theo hướng bàn tay
            up = np.cross(d, [0, 0, 1.0])
            up = up / max(np.linalg.norm(up), 1e-6)
            fw = np.cross(up, d)
            R = np.stack([up, d, fw], axis=1)
            c = W + d * (hr[1] * 0.92)
            mit = so.ellipsoid((0, 0, 0), hr, ny=18, n=36).moved(Xf(R, c))
            thumb = so.ellipsoid((0, 0, 0), (0.05, 0.10, 0.05), ny=8, n=16).moved(
                Xf(R, W + d * 0.12 + up * (hr[0] * 0.95) * (1 if a["side"] > 0 else -1)))
            m = so.soften(unary_union([mit.outline(), thumb.outline()]), 0.004)
            art.fill(m, "mitt")
            art.shade(so.smooth(mit.dark(L, 0.0), 0.03), "mitt", within=m)

        def arm_parts(front):
            for a in sorted(arms, key=lambda a: a["S"][2]):
                zu = (a["S"][2] + a["E"][2]) / 2 - zaxis(4.0)
                zf = (a["E"][2] + a["W"][2]) / 2 - zaxis(3.3)
                fu, ff = zu > 0.0, zf > 0.0
                segs = []
                if fu == front:
                    segs.append(arm_seg(a, "upper"))
                if ff == front:
                    segs.append(arm_seg(a, "fore"))
                if not segs:
                    continue
                g = so.soften(unary_union([x[0] for x in segs]), 0.004)
                if front:                                  # bóng tay đổ lên thân áo: tách tay khỏi thân cùng màu
                    off = cast2 * 0.075
                    art.shade(affinity.translate(g, off[0], off[1]).intersection(torso).difference(g), "coat", within=torso)
                art.fill(g, "coat")
                art.shade(unary_union([x[1] for x in segs]), "coat", within=g)
                if ff == front:
                    hand(a)

        # ---- lọn tóc tự do và đuôi khăn: xếp lớp theo chân lọn quay về hay quay khỏi máy quay
        slots = {"A": [], "B": [], "C": []}
        for l, pts in zip(self.locks, st["locks"]):
            n = Xh.dir(H.shell_normal(l["y"], l["lon"]))
            mid = pts[len(pts) // 2]
            if n[2] > 0.0:
                slot = "C"
            else:
                slot = "B" if mid[2] > zaxis(4.3) else "A"
            slots[slot].append((mid[2], "lock", l, pts))
        for t, pts in zip(self.tails, st["tails"]):
            mid = pts[len(pts) // 2]
            slots["B" if pts[0][2] > zaxis(4.7) else "A"].append((mid[2] - 0.5, "tail", t, pts))

        capC = so.soften(H.cap_loft.moved(Xh).facing(), 0.008)
        geo, ups, backs = {}, [], []
        for name in slots:
            geo[name] = []
            for _, kind, l, pts in sorted(slots[name], key=lambda x: x[0]):
                sp = smooth_chain(pts, 34)
                if kind == "tail":
                    geo[name].append((kind, l, sp, None, None, None))
                else:
                    w = lock_width(len(sp), l["w"], "hair" if l["kind"] == "back" else "side")
                    g, left, right = ribbon(sp, w)
                    if name == "C":                      # phần lọn còn ôm vỏ tóc không được lòi ra ngoài mảng tóc trên đầu
                        m = 12 if l["kind"] == "back" else 7
                        parts, i0 = [], 0
                        for i1, grow in ((m - 6, 0.004), (m - 5, 0.012), (m - 4, 0.025), (m - 3, 0.045), (m - 2, 0.07), (m - 1, 0.10)):
                            if i1 - i0 >= 1:                 # lọn rời dần khỏi mảng tóc trên đầu, không bật ra thành bậc
                                parts.append(ribbon(sp[max(i0 - 1, 0):i1 + 1], w[max(i0 - 1, 0):i1 + 1])[0].intersection(capC.buffer(grow)))
                                i0 = i1
                        parts.append(ribbon(sp[i0 - 1:], w[i0 - 1:])[0])
                        g = unary_union(parts).buffer(0.002).buffer(-0.002)
                        ups.append(ribbon(sp[:17], w[:17])[0].intersection(g))
                    else:                                # lọn mọc sau đầu: phần gốc cũng nối liền vào mảng tóc trên đầu
                        backs.append(ribbon(sp[:12], w[:12])[0])
                    geo[name].append((kind, l, sp, g, left, right))
        cover = unary_union([x[3] for x in geo["C"] if x[3] is not None]) if geo["C"] else None

        def draw_slot(name):
            tails = [x for x in geo[name] if x[0] == "tail"]
            for i, (kind, l, sp, g, left, right) in enumerate(geo[name]):
                if kind == "tail":
                    self._tail(art, sp, l, L)
                    if name == "B" and l is tails[-1][1]:
                        kn = so.ellipsoid((0.0, 4.735, -0.345), (0.15, 0.13, 0.10), ny=18, n=36).moved(Xb)
                        kp = so.soften(kn.outline(), 0.004)
                        art.fill(kp, "scarf")
                        art.shade(so.smooth(kn.dark(L, 0.0), 0.03), "scarf", within=kp)
                    continue
                art.fill(g, "hair", line=False)
                k = (12 + (i * 5) % 7) if l["kind"] == "back" else 8
                far = left if (left[k] - right[k]) @ L[:2] < 0 else right
                ramp = np.clip(np.arange(len(sp) - k) / 9.0, 0, 1)[:, None]      # dải bóng mở dần, không bắt đầu bằng mép vuông
                inner = far[k:] + (P2(sp)[k:] - far[k:]) * 0.6 * ramp
                art.shade(so.poly(np.vstack([far[k:], inner[::-1]])), "hair", within=g)
                k1 = k if name == "C" else 2              # lọn mọc sau đầu: viền từ sát gốc, để đường bao sau đầu không hở
                art.line(left[k1:], lw=0.9, col="line_hair", clip=g.buffer(0.004), taper=(0.15, 0.5))
                art.line(right[k1:], lw=0.9, col="line_hair", clip=g.buffer(0.004), taper=(0.15, 0.5))

        draw_slot("A")
        # nét dựng: trục thân, đường vai, xương tay và khớp
        art.guide(P2(Xb(np.array([[0, 2.3, 0], [0, 4.7, 0]]))))
        art.guide(P2(np.array([arms[0]["S"], arms[1]["S"]])))
        for a in arms:
            art.guide(P2(np.array([a["S"], a["E"], a["W"]])))
            for q in (a["S"], a["E"], a["W"]):
                art.guide(so.ellipse2(q[:2], 0.035, n=12), closed=True)
        arm_parts(front=False)
        art.fill(torso, "coat")
        art.shade(so.close(coat.dark(L, 0.0), 0.04), "coat", within=torso)
        self._coat_details(art, Xb, torso)
        arm_parts(front=True)
        # cổ
        nb, nt = Xb(B["neck_base"]), Xh((0, -0.02, -0.02))
        neck = so.capsule2(nb, nt, B["neck_r"] + 0.01, B["neck_r"])
        art.fill(neck, "skin")
        art.shade(neck, "skin")
        # khăn quàng: vòng quanh cổ
        rg = _densify(so.stack([(y, 0, cz, rx, zf, zb) for y, cz, rx, zf, zb in B["scarf"]], n=40).g, 3)
        tilt = B.get("scarf_tilt", -0.26)                  # vòng khăn cao ở gáy, trễ xuống ở ngực
        rg[..., 1] += tilt * (rg[..., 2] - B["scarf"][0][1]) - 0.02
        ring = so.Loft(rg).moved(Xb)
        scarf = so.soften(ring.outline(), 0.008)
        art.fill(scarf, "scarf")
        art.shade(unary_union(so.polys(so.smooth(ring.dark(L, 0.0), 0.035), 0.012)), "scarf", within=scarf)
        self._scarf_folds(art, Xb, scarf)
        draw_slot("B")
        # đầu
        o = draw_head(art, H, Xh, e, L, {"bang": st.get("bang")}, cover=cover, cap=capC, cover_up=unary_union(ups) if ups else None,
                      behind=unary_union(backs) if backs else None)
        draw_slot("C")
        if o["facing"] > 0.12:
            draw_brows(art, H, Xh, e, o["head"])
        return dict(o, torso=torso, Xb=Xb, Xh=Xh)

    def _tail(self, art, sp, t, L):
        n = len(sp)
        g, left, right = ribbon(sp, np.full(n, t["w"]))
        art.fill(g, "scarf")
        far = left if (left[n // 2] - right[n // 2]) @ L[:2] < 0 else right
        art.shade(so.poly(np.vstack([far, (far * 0.45 + P2(sp) * 0.55)[::-1]])), "scarf", within=g)
        # hai sọc ngang gần cuối và tua khăn
        for f in (0.78, 0.88):
            k = int(f * (n - 1))
            art.line(np.vstack([left[k], right[k]]), lw=2.2, col="scarf_stripe", taper=(1, 1), clip=g.buffer(-0.006))

    def _scarf_folds(self, art, Xb, scarf):
        """Hai nếp quấn chéo quanh vòng khăn: đường trên bề mặt vòng khăn, chỉ vẽ phần quay về máy quay."""
        lv = np.asarray(self.B["scarf"], float)
        lon = np.radians(np.arange(0, 361, 6.0))
        for y0, amp, ph in ((4.80, 0.055, 0.4), (4.70, 0.04, 2.3)):
            y = y0 + amp * np.sin(lon + ph)
            rx, zf, zb = (np.interp(y, lv[:, 0], lv[:, k]) for k in (2, 3, 4))
            cs = np.cos(lon)
            zz = np.where(cs >= 0, zf, zb) * cs * 1.01
            pts = np.stack([rx * np.sin(lon) * 1.01, y + self.B.get("scarf_tilt", -0.26) * zz - 0.02, lv[0, 1] + zz], axis=1)
            nrm = Xb.dir(np.stack([np.sin(lon) / rx, 0 * lon, cs / np.where(cs >= 0, zf, zb)], axis=1))
            vis = nrm[:, 2] > 0.02
            w = Xb(pts)
            run = []
            for k in range(len(lon)):
                if vis[k]:
                    run.append(w[k, :2])
                if (not vis[k] or k == len(lon) - 1) and len(run) > 3:
                    art.line(np.array(run), lw=0.8, taper=(0.3, 0.3), clip=scarf.buffer(-0.012))
                if not vis[k]:
                    run = []

    def _coat_details(self, art, Xb, torso):
        B = self.B
        ys = np.linspace(2.2, 4.55, 30)
        lv = np.asarray(B["coat"], float)
        zb = np.interp(ys, lv[:, 0], lv[:, 3])
        zf = np.interp(ys, lv[:, 0], lv[:, 2])
        back = Xb.dir((0, 0, -1))
        if back[2] > 0.15:                                   # sống lưng áo
            art.line(P2(Xb(np.stack([0 * ys, ys, -zb], axis=1))), lw=0.8, taper=(0.6, 0.3), clip=torso.buffer(-0.01))
        if -back[2] > 0.15:                                  # nẹp áo trước và ba khuy
            art.line(P2(Xb(np.stack([0 * ys + 0.03, ys, zf], axis=1))), lw=0.8, taper=(0.6, 0.3), clip=torso.buffer(-0.01))
            for by in (3.3, 3.75, 4.2):
                c = Xb((0.11, by, float(np.interp(by, lv[:, 0], lv[:, 2]))))
                art.fill(so.poly(so.ellipse2(c[:2], 0.045 * max(-back[2], 0.3), 0.045, 16)).intersection(torso), "trim", lw=0.7)


def _densify(g, k):
    """Chèn thêm tầng giữa các vòng tiết diện (nội suy mượt theo trục) để mép bóng không bậc thang."""
    ny = len(g)
    t = np.arange(ny)
    tt = np.linspace(0, ny - 1, (ny - 1) * k + 1)
    out = np.empty((len(tt),) + g.shape[1:])
    for j in range(g.shape[1]):
        for c in range(3):
            out[:, j, c] = PchipInterpolator(t, g[:, j, c])(tt)
    return out
