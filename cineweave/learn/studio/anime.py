"""anime: nhân vật tỉ lệ anime (khoảng 6 đầu) dựng bằng khối 2,5D, vẽ ra một danh sách hình (Art).

Khác cast.py (chibi, hình phẳng theo góc nhìn cố định): ở đây đầu, tóc, thân, tay là khối 3D đơn giản (solid.py),
mỗi khung hình chiếu lại rồi mới vẽ nét. Nhờ vậy quay đầu, xoay vai ở góc nào tỉ lệ cũng giữ nguyên: mắt xa tự hẹp
lại, đường giữa mặt tự trượt, tóc phía sau tự hiện ra. Độ dài xương là hằng số vì chỉ có phép quay.

Đơn vị: 1 = chiều cao đầu (cằm tới đỉnh sọ). Gốc toạ độ nhân vật ở mặt đất, giữa hai bàn chân.

Dựng hình: thân là hai khối (hông và lồng ngực) xoắn được với nhau qua eo; tay áo có hai mép phình lệch nhau; áo có
đai, đường may và nếp nằm trên bề mặt khối nên quay theo thân; đuôi khăn là dải vải xoắn trong 3D, lật mặt trái.
Nét: bề dày theo lớp nét (LW) và theo hướng sáng (outline_weight), nét hở thuôn đầu vào và đầu thoát (stroke_weight).

Art là danh sách lệnh vẽ theo thứ tự che nhau (fill, shade, light, line, guide). Cùng một Art được xuất thành
bản phác chì (turn.py: strokes_sketch) hoặc bản tô màu (strokes_colour).
"""
import json
import math
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from shapely.geometry import MultiPoint, LineString, Point, Polygon
from shapely.ops import unary_union
from shapely import affinity

import solid as so
from solid import Xf, rot_x, rot_y, rot_z

CAST = Path(__file__).resolve().parent.parent / "memory" / "cast"


TONE = {"sh": 1, "hi": 2, "sh2": 3}          # tông của một màu: 0 nền, 1 bóng, 2 sáng, 3 bóng sâu (bóng tầng hai)


def _hx(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def _to_hex(c):
    return "#%02x%02x%02x" % tuple(int(round(float(np.clip(v, 0, 255)))) for v in c)


def tones(pal):
    """Mỗi màu có đủ bốn tông [nền, bóng, sáng, bóng sâu]. Tông thiếu được suy ra: sáng = nền pha trắng ấm; bóng sâu =
    tông bóng tối thêm và ngả lạnh (bóng tầng hai nằm ở chỗ khuất hẳn: dưới cằm, khe giữa các lớp, trong ống tay)."""
    out = {}
    for k, v in pal.items():
        if isinstance(v, str):
            out[k] = v
            continue
        v = list(v)
        if len(v) < 2:
            v.append(_to_hex(_hx(v[0]) * (0.80, 0.72, 0.78)))
        if len(v) < 3:
            v.append(_to_hex(_hx(v[0]) + (np.array([255, 250, 240]) - _hx(v[0])) * 0.42))
        if len(v) < 4:
            v.append(_to_hex(_hx(v[1]) * (0.88, 0.83, 0.89)))
        out[k] = v
    return out


def load_spec(char_id="sao_anime", outfit=None):
    """Hồ sơ nhân vật + trang phục: phần khối và màu của trang phục (áo, khăn, găng) nằm ở outfits/<id>.json và được
    trộn vào body và palette của nhân vật, nên đổi trang phục là đổi một file, thân và mặt giữ nguyên."""
    spec = json.loads((CAST / "characters" / f"{char_id}.json").read_text(encoding="utf-8"))
    o = json.loads((CAST / "outfits" / f"{outfit or spec['default_outfit']}.json").read_text(encoding="utf-8"))
    spec["body"].update(o.get("body", {}))
    spec["palette"].update(o.get("palette", {}))
    spec["palette"] = tones(spec["palette"])
    spec["outfit"] = o["id"]
    return spec


# ====================================================================== danh sách hình

class Art:
    """Lệnh vẽ theo thứ tự: cái sau che cái trước. Toạ độ là toạ độ nhân vật (x, y)."""

    def __init__(self):
        self.items = []
        self.light2 = None                    # hướng về nguồn sáng trên khung hình (x, y), để nét viền đậm ở phía khuất

    def fill(self, geom, col, line=True, lw=1.0, soft=0.0, lcol="line", wt=1.0):
        """Mảng màu phẳng (và nét viền kín). geom: shapely hoặc mảng điểm. wt: mức đổi bề dày nét viền theo hướng sáng
        (0 = nét đều)."""
        for p in _polys(geom, soft):
            self.items.append(dict(k="fill", pts=so.ring(p, 0.008), col=col, line=line, lw=lw, lcol=lcol, wt=wt))

    def shade(self, geom, col, within=None, tone="sh"):
        """Mảng bóng (tone='sh'), bóng sâu ('sh2') hoặc mảng sáng ('hi') của màu col, cắt trong hình within."""
        if geom is None or geom.is_empty:
            return
        if within is not None:
            geom = geom.intersection(within.buffer(-0.004))
        for p in _polys(geom, 0.0, min_area=4e-5):
            self.items.append(dict(k="shade", pts=so.ring(p, 0.008), col=col, tone=tone))

    def line(self, pts, lw=1.0, col="line", taper=(0.25, 0.25), clip=None, closed=False, zone=(0.10, 0.20)):
        """Nét hở (hoặc kín). clip: chỉ giữ phần nằm trong hình shapely này."""
        pts = np.asarray(pts, float)[:, :2]
        if len(pts) < 2:
            return
        if clip is not None:
            if clip.is_empty:
                return
            for ln in so.lines(LineString(pts).intersection(clip)):
                self.items.append(dict(k="line", pts=np.asarray(ln.coords), lw=lw, col=col, taper=taper, closed=False, zone=zone))
            return
        self.items.append(dict(k="line", pts=pts, lw=lw, col=col, taper=taper, closed=closed, zone=zone))

    def guide(self, pts, closed=False):
        """Nét dựng hình: chỉ hiện ở bản phác."""
        self.items.append(dict(k="guide", pts=np.asarray(pts, float)[:, :2], closed=closed))


# Bề dày nét. Bảng lớp nét (hệ số của nét bao): nét bao 1,0; nét trong hình là ranh giới thật 0,75; chi tiết (nếp vải,
# sợi tóc, đường may) 0,5; mặt (mũi, miệng, mí dưới) 0,45. Chênh giữa nét bao và chi tiết mảnh nhất không quá 3:1.
# Nét đổi bề dày theo sáng: phim chuyển động giữ tỉ lệ dày nhất / mảnh nhất trong một nét quanh 1,6:1 để không nhấp nháy.
LW = dict(sil=1.0, form=0.75, detail=0.5, face=0.45)
K_DARK, K_LIT = 0.34, 0.21


def _smooth_loop(w, k):
    """Trung bình trượt vòng tròn (nét kín)."""
    if k < 1:
        return w
    ker = np.hanning(2 * k + 3)[1:-1]
    ker = ker / ker.sum()
    ext = np.concatenate([w[-(k + 1):], w, w[:k + 1]])
    return np.convolve(ext, ker, mode="same")[k + 1:-(k + 1)]


def outline_weight(p, light2, wt=1.0):
    """Hệ số bề dày theo từng điểm của một nét viền KÍN (điểm chia đều): đậm ở mép quay lưng với nguồn sáng (mép dưới,
    mép khuất), mảnh ở mép hứng sáng. Đây là quy tắc nét đậm-nhạt theo ánh sáng của nét mực tay."""
    p = np.asarray(p, float)
    n = len(p)
    if light2 is None or n < 6 or wt <= 0:
        return np.ones(n)
    t = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0)
    t = t / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
    x, y = p[:, 0], p[:, 1]
    ccw = float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)) > 0
    nrm = np.stack([t[:, 1], -t[:, 0]], axis=1) * (1 if ccw else -1)        # pháp tuyến chĩa ra ngoài hình
    d = nrm @ np.asarray(light2, float)
    w = 1.0 + wt * (K_DARK * np.clip(-d, 0, 1) ** 1.2 - K_LIT * np.clip(d, 0, 1) ** 1.2)
    return _smooth_loop(w, max(1, n // 28))


def stroke_weight(n, taper=(0.25, 0.25), zone=(0.10, 0.20), span=None):
    """Hệ số bề dày của một nét HỞ: vào nét và thoát nét thuôn (iri-nuki), thoát dài hơn vào. taper = phần bề dày còn
    lại ở đầu và cuối nét (1 = đầu nét tì vào nét khác, không thuôn; không dưới 0,15 để đầu nét không thành chấm).
    zone = phần chiều dài nét dùng để thuôn ở đầu và ở cuối. span = chiều dài nét tính theo bán kính nét: đoạn thuôn
    không dài quá 12 lần (vào) và 24 lần (thoát) bán kính, để nét dài không thuôn lê thê."""
    a, b = max(taper[0], 0.15), max(taper[1], 0.15)
    za, zb = zone
    if span:
        za, zb = min(za, 12.0 / span), min(zb, 24.0 / span)
    t = np.linspace(0, 1, n)
    sm = lambda x: x * x * (3 - 2 * x)
    ea = a + (1 - a) * sm(np.clip(t / max(za, 1e-6), 0, 1))
    eb = b + (1 - b) * sm(np.clip((1 - t) / max(zb, 1e-6), 0, 1))
    return np.minimum(ea, eb)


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
        r = self._relief(np.degrees(np.arctan2(np.abs(s), c)), y)
        x, z = x * (1 + r), zm + (z - zm) * (1 + r)
        if nose:
            z = z + np.where(c > 0, self._bump(x, y), 0.0)
        return np.stack([x, y - self.PIV, z], axis=-1)

    def _relief(self, alon, y):
        """Gồ lõm của mặt bên khuôn mặt, tính theo tỉ lệ bán kính: mỗi dòng [kinh độ, y, độ sâu, bề rộng kinh độ, bề cao]."""
        r = 0.0
        for lon0, y0, d, dl, dy in self.s.get("relief", ()):
            r = r + d * np.exp(-((alon - lon0) / dl) ** 2) * np.exp(-((y - y0) / dy) ** 2)
        return r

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


# Dáng mí mắt mở, tính theo nửa bề cao mắt (x: -1 = khoé trong, +1 = khoé ngoài). Hai mí gặp nhau ở hai khoé nên con
# mắt là hình hạnh nhân có khoé nhọn, không phải bầu dục hai đầu tù. Mí trên vồng hơn mí dưới. Hai khoé gần như cùng mức
# (trục mắt nằm trên đường mắt): khoé ngoài chỉ nhỉnh hơn khoé trong một chút, kẻo ở góc 3/4 mắt bị ép ngang thành xếch.
LID_UP = ((-1.0, -0.10), (-0.84, 0.38), (-0.52, 0.84), (-0.06, 1.02), (0.42, 0.95), (0.78, 0.56), (1.0, -0.05))
LID_LO = ((-1.0, -0.10), (-0.72, -0.50), (-0.28, -0.86), (0.24, -0.92), (0.68, -0.64), (1.0, -0.05))


def _lid(pts, x):
    px, py = zip(*pts)
    return PchipInterpolator(px, py)(np.clip(x, -1, 1))


GAZE_DEG = 60.0      # gaze gx = 1 ứng với nhãn cầu xoay khoảng 60 độ so với hướng mặt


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
    # mặt quay nghiêng: đỉnh vòm mí dịch về phía mặt đang hướng tới (mí ôm nhãn cầu, không phải miếng dán phẳng).
    # turn > 0: phía thái dương của mắt này là phía mặt hướng tới (mắt xa); turn < 0: mắt gần.
    tn = float(np.clip(e.get("turn", 0.0), -1, 1))
    # đỉnh vòm mí trên nằm trên chỗ giác mạc nhô ra: dịch theo hướng mặt quay, và dịch ngược lại theo hướng mắt liếc
    # (đầu quay đi mà mắt nhìn lại máy quay thì hai độ dịch gần triệt nhau, con mắt trông gần như chính diện)
    pk = float(np.clip(0.30 * tn + 0.20 * e.get("gaze", (0.0, 0.0))[0], -0.4, 0.4))
    xu = x - pk * arch
    xl = x - 0.10 * e.get("gaze", (0.0, 0.0))[0] * arch       # điểm thấp nhất của mí dưới nằm dưới tròng mắt
    au, al = np.clip(1 - xu * xu, 0, 1), np.clip(1 - xl * xl, 0, 1)
    tilt = E.get("tilt", 0.02)                      # đuôi mắt cao hơn đầu mắt: tilt * hh ở mỗi đầu
    # mí trên và mí dưới lúc mở: hai đường cong riêng, gặp nhau ở hai khoé
    up_open = hh * _lid(LID_UP, xu) + tilt * hh * x
    lo_open = hh * _lid(LID_LO, xl) + tilt * hh * x + sq * 0.30 * hh * arch
    # nhắm: chớp mắt = đường võng xuống; nhắm cười = vòm cong lên
    blink = -hh * (0.30 + 0.32 * arch) + tilt * hh * x
    smile = hh * (-0.28 + 0.52 * arch) + 0.6 * tilt * hh * x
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
        opening = opening.buffer(-0.0040).buffer(0.0040)           # hai khoé hơi tròn lại, không nhọn như mũi dao
        out["opening"] = opening
        gx, gy = e.get("gaze", (0.0, 0.0))
        c = (gx * hw * 0.24, 0.08 * hh + gy * hh * 0.25)      # tròng hơi cao: mí trên che một phần đỉnh tròng
        # Tròng mắt là một đĩa tròn nhìn theo hướng MẮT nhìn, không theo hướng mặt: mắt nhìn thẳng vào máy quay thì tròng
        # tròn trên khung dù đầu đang quay 3/4. iris_aspect = bề ngang cần có trên khung chia cho độ co ngang của mặt ở chỗ mắt.
        rx, ry = E["iris_rx"] * e.get("iris_aspect", 1.0), E["iris_ry"] * (1 + 0.05 * e.get("wide", 0.0))
        iris = so.poly(so.ellipse2(c, rx, ry, 48))
        out["iris"] = iris.intersection(opening)
        out["pupil"] = so.poly(so.ellipse2((c[0], c[1] - 0.004), rx * 0.42, ry * 0.46, 32)).intersection(opening)
        # nửa trên tròng mắt sẫm hơn (bóng của mí)
        band = so.poly(np.vstack([out["upper"] + (0, 0.02), (out["upper"] - (0, ry * 0.50))[::-1]]))
        out["iris_dark"] = out["iris"].intersection(band)
        # vệt sáng dưới tròng
        low = so.poly(so.ellipse2((c[0], c[1] - ry * 0.62), rx * 0.62, ry * 0.30, 32))
        out["iris_light"] = out["iris"].intersection(low)
        out["white_shade"] = opening.intersection(
            so.poly(np.vstack([out["upper"] + (0, 0.02), (out["upper"] - (0, hh * 0.15))[::-1]])))
        out["c"] = c
        out["rx"], out["ry"] = rx, ry
        # --- chi tiết trong tròng mắt
        # viền tròng sẫm: vành ngoài, dày hơn ở nửa trên
        inner = so.poly(so.ellipse2((c[0], c[1] - ry * 0.04), rx * 0.90, ry * 0.89, 48))
        # (vành kín là hình có lỗ; mảng bóng chỉ giữ đường bao ngoài nên vành kín sẽ tô tối cả tròng: mở vành ở đáy thành hình chữ C)
        slit = so.poly(np.array([[c[0] - 0.0015, c[1] - ry * 1.2], [c[0] + 0.0015, c[1] - ry * 1.2], [c[0] + 0.0015, c[1] - ry * 0.5], [c[0] - 0.0015, c[1] - ry * 0.5]]))
        out["iris_rim"] = out["iris"].difference(inner).difference(slit)
        # quầng tối quanh con ngươi, đậm dần lên phía mí
        out["pupil_halo"] = so.poly(so.ellipse2((c[0], c[1] + ry * 0.10), rx * 0.54, ry * 0.56, 36)).intersection(out["iris"])
        # đáy tròng sáng: lưỡi liềm sáng rộng và một lưỡi liềm rực hơn nằm trong nó (ánh hắt từ dưới lên)
        low = so.poly(so.ellipse2((c[0], c[1] - ry * 0.50), rx * 0.74, ry * 0.44, 36))
        out["iris_light"] = out["iris"].intersection(low).intersection(inner.buffer(-0.002))
        glow = so.poly(so.ellipse2((c[0], c[1] - ry * 0.66), rx * 0.50, ry * 0.22, 28))
        out["iris_glow"] = out["iris"].intersection(glow).intersection(inner.buffer(-0.004))
        # vân tròng: các tia ngắn toả từ mép con ngươi, chỉ ở nửa dưới (nửa trên chìm trong bóng mí)
        rays = []
        for k, a in enumerate(np.radians(np.linspace(200, 340, 9))):
            r0, r1 = 0.50 + 0.05 * (k % 2), 0.78 - 0.07 * ((k + 1) % 3 == 0)
            d = np.array([math.cos(a) * rx, math.sin(a) * ry])
            rays.append(np.array([c + d * r0, c + d * r1]))
        out["iris_rays"] = rays
    # hàng mi trên: một nét đặc mảnh ở khoé trong, dày dần ra ngoài, kết bằng một đuôi mi thuôn chìa khỏi khoé ngoài
    th = E["lash"] * (0.50 + 0.50 * np.clip((x + 1) / 1.35, 0, 1) ** 1.1) * (0.55 + 0.45 * o) * (1 - 0.35 * joy)
    th = th * (1 - 0.45 * np.clip((x - 0.72) / 0.28, 0, 1) ** 1.5)
    th = th * (1 + E.get("lash_closed", 0.0) * (1 - o))       # mắt nhắm: hai hàng mi chập lại thành một cung DÀY, không phải nét chỉ
    top = np.stack([X, up + th], axis=1)
    out["lash_top"] = top
    wing = np.array([hw * (1.17 + 0.03 * o), up[-1] + th[-1] * 0.10 - 0.012 * joy])
    lash = so.poly(np.vstack([out["upper"], [[hw * 1.0, up[-1] - 0.004]], [wing], top[::-1]]))
    # hai sợi mi nhỏ ở phần ba ngoài (không phải hàng gai): một sợi vểnh lên, một sợi ngả ra ngoài dưới đuôi mi
    flick = []
    for fx, ln, ang in ((0.90, 0.34, 1.75),):
        k = int(round((fx + 1) / 2 * 32))
        base = np.array([X[k], up[k] + th[k] * 0.5])
        w = hw * 0.050
        dirv = np.array([math.sin(ang), math.cos(ang) * (1 - 1.7 * joy)])
        tip = base + dirv / np.linalg.norm(dirv) * E["lash"] * 1.5 * ln * (0.45 + 0.55 * max(o, joy))
        flick.append(so.poly(np.array([base + (-w, 0), tip, base + (w, -0.003)])))
    out["lash"] = unary_union([lash] + flick).buffer(0.0010).buffer(-0.0010)
    # mí dưới: một nét nêm, dày ở phần ba ngoài, tắt dần về giữa mắt; không nối tới khoé trong
    if o > 0.5:
        ks = slice(18, 32)
        tl = hh * 0.060 * np.clip((x[ks] - x[18]) / 0.55, 0, 1) ** 1.2 * np.clip((1.0 - x[ks]) / 0.12, 0, 1) ** 0.5
        out["lower_lash"] = so.poly(np.vstack([np.stack([X[ks], lo[ks]], axis=1), np.stack([X[ks], lo[ks] - tl], axis=1)[::-1]]))
    # hai đầu hàng mi ngả nâu đỏ (nét màu): đầu mắt và đuôi mắt
    out["lash_end"] = out["lash"].intersection(so.poly(np.array([[-hw * 1.2, -1], [-hw * 0.74, -1], [-hw * 0.74, 1], [-hw * 1.2, 1]])))
    out["lower_ticks"] = [np.array([[X[k], lo[k] - hh * 0.03], [X[k] + hw * 0.05, lo[k] - hh * 0.13]]) for k in (27,)] if o > 0.5 else []
    out["crease"] = np.stack([X[6:26], up[6:26] + th[6:26] + hh * (0.11 + 0.05 * o)], axis=1)
    out["lower_line"] = out["lower"][12:31]
    return out


def brow_curve(F, e, side):
    B = F["brow"]
    x = np.linspace(0, 1, 15)
    u = B["u0"] + (B["u1"] - B["u0"]) * x
    v = B["v"] + B["arch"] * (np.sin(np.clip(x / 0.62, 0, 1) * math.pi / 2) - 0.55 * np.clip((x - 0.62) / 0.38, 0, 1) ** 1.6) \
        + e.get("brow", 0.0) * 0.03 \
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
        # hàm răng trên: dải trắng mỏng dưới môi trên, hẹp hơn miệng
        tb = np.stack([x * hw * 0.74, top - depth * 0.24 * (1 - x * x) ** 0.5], axis=1)
        out["teeth"] = out["open"].intersection(so.poly(np.vstack([np.stack([x * hw * 0.74, top + 0.004], axis=1), tb[::-1]])))
    low_y = M["v"] - 0.026 - (M["open"] * op * 1.05 if op > 0.05 else 0.0)
    xs = np.linspace(-0.26, 0.26, 9)
    out["lower"] = np.stack([xs * hw, low_y - 0.0035 * (1 - (xs / 0.26) ** 2)], axis=1)
    return out


# ====================================================================== lọn tóc, dải khăn

# Tai trong mặt phẳng của vành tai: a = từ mép gắn vào đầu ra sau (0..1 bề rộng), b = từ dái lên đỉnh (0..1 bề cao).
EAR_RIM = ((0.20, 0.03), (0.38, 0.0), (0.54, 0.07), (0.66, 0.20), (0.80, 0.38), (0.94, 0.58), (1.0, 0.76), (0.94, 0.91), (0.76, 0.99),
           (0.52, 1.0), (0.30, 0.95), (0.13, 0.84), (0.04, 0.68), (0.02, 0.48), (0.06, 0.28), (0.11, 0.12))
EAR_HELIX = ((0.17, 0.74), (0.34, 0.86), (0.62, 0.87), (0.82, 0.74), (0.84, 0.56), (0.72, 0.38), (0.58, 0.24))
EAR_ANTI = ((0.34, 0.66), (0.52, 0.60), (0.60, 0.44), (0.50, 0.28), (0.36, 0.22))
EAR_TRAGUS = ((0.05, 0.54), (0.20, 0.47), (0.17, 0.35))
EAR_CONCHA = ((0.20, 0.61), (0.40, 0.61), (0.52, 0.46), (0.44, 0.30), (0.28, 0.24), (0.17, 0.36), (0.21, 0.47))


# Tóc PHỦ lên tai: mảng tóc che đỉnh vành tai (hai ngọn lọn rủ xuống) và che mép trước, chỗ tai gắn vào đầu. Tai vẽ trọn một
# vòng kín nằm trên tóc thì đọc thành một miếng dán; tai thật ló ra GIỮA các lọn tóc.
EAR_TUCK = ((-0.4, 1.4), (1.5, 1.4), (1.5, 0.80), (1.05, 0.90), (0.80, 0.955), (0.50, 0.96), (0.25, 0.92), (0.05, 0.84), (-0.4, 0.80))
EAR_SHOW = 0.55          # mặt ngoài vành tai phải quay về máy quay chừng này thì tai mới ló ra trên tóc; nhìn từ sau thì tóc che
SKIN_ISLAND = 0.005   # đảo da sau tai, dưới dái tai, nhỏ hơn chừng này (đơn vị đầu vuông) thì phủ tóc
GAP_FILL = 0.018      # phần tô lấp khe giữa mảng tóc trên đầu và gốc lọn tóc chỉ được lấn ra chừng này quanh mép vỏ tóc


def _loop(pts, n=48):
    """Vòng kín trơn qua các điểm mốc."""
    from scipy.interpolate import splev, splprep
    a = np.asarray(pts, float)
    tck, _ = splprep([np.r_[a[:, 0], a[0, 0]], np.r_[a[:, 1], a[0, 1]]], s=0, per=True)
    x, y = splev(np.linspace(0, 1, n, endpoint=False), tck)
    return np.stack([x, y], axis=1)


def ear_shapes(H, xf, side):
    """Tai bên `side` (+1 = bên +x của đầu). Vành tai là một tấm phẳng gắn vào mặt bên của sọ: đỉnh ngang đường mày, dái
    ngang chân mũi, vểnh ra khỏi đầu một góc và ngả đỉnh về sau. Trả về các hình trên khung cùng hai số để xếp lớp:
    `side_z` (mặt bên này của đầu quay về máy quay bao nhiêu) và `front_z` (mặt ngoài của vành tai quay về máy quay bao nhiêu)."""
    E = H.s["ear"]
    lon = side * E["lon"]
    p0, p1 = H.surf(E["y0"], lon, nose=False), H.surf(E["y1"], lon, nose=False)
    O = p0 * (0.97, 1.0, 1.0)
    up = p1 - p0
    hlen = float(np.linalg.norm(up))
    up = up + np.array([0.0, 0.0, -E["tilt"] * hlen])
    ph = math.radians(E["out"])
    back = np.array([side * math.sin(ph), 0.0, -math.cos(ph)]) * E["w"]
    if E.get("tuck"):
        # Hai trục của vành tai phải VUÔNG GÓC trong mặt phẳng tai. Trục dọc lấy theo bề mặt sọ (sọ nở ra phía trên) nên
        # nghiêng so với trục ngang: vành tai bị xô lệch thành hình lá nhọn góc trên. Trực giao hoá, rồi ngả đỉnh tai ra
        # sau `lean` độ bằng một phép quay trong mặt phẳng tai.
        bh = back / np.linalg.norm(back)
        up = p1 - p0
        up = up - (up @ bh) * bh
        uh = up / np.linalg.norm(up)
        t_ = math.radians(E.get("lean", 12.0))
        up = (uh * math.cos(t_) + bh * math.sin(t_)) * hlen
        back = (bh * math.cos(t_) - uh * math.sin(t_)) * E["w"]
    nrm = np.cross(up, back)
    nrm = nrm / np.linalg.norm(nrm)
    if nrm[0] * side < 0:
        nrm = -nrm

    def m(ab):
        ab = np.asarray(ab, float)
        return P2(xf(O[None, :] + ab[:, :1] * back[None, :] + ab[:, 1:2] * up[None, :]))

    return dict(poly=so.poly(m(_loop(EAR_RIM))), helix=m(_spline(EAR_HELIX, 20)), anti=m(_spline(EAR_ANTI, 14)),
                tragus=m(_spline(EAR_TRAGUS, 10)), concha=so.poly(m(_loop(EAR_CONCHA, 24))),
                top=so.poly(m(np.array([[-0.2, 0.72], [1.2, 0.72], [1.2, 1.2], [-0.2, 1.2]]))),
                tuck=so.poly(m(np.array(EAR_TUCK))) if E.get("tuck") else None,
                around=[m(_spline(((-0.30, 0.80), (0.20, 1.10), (0.80, 1.13), (1.20, 0.88), (1.32, 0.45), (1.22, -0.05)), 16)),
                        m(_spline(((0.60, 1.22), (1.22, 1.10), (1.50, 0.62), (1.44, 0.10)), 12))] if E.get("tuck") else None,
                tuck_sh=so.poly(m(np.array(EAR_TUCK) + (0.03, -0.09))) if E.get("tuck") else None,
                side_z=float(xf.dir((side, 0.0, 0.0))[2]), front_z=float(xf.dir(nrm)[2]), out=xf.dir(nrm))


def draw_ear(art, er, L, hair_above=False, hide=None):
    """Vẽ một tai. Nhìn từ phía trước hoặc ngang: có vành trong, gờ đối vành, gờ bình tai và mảng bóng trong hõm tai.
    Nhìn từ phía sau: chỉ là mặt sau của vành tai, không có chi tiết."""
    g = er["poly"]
    if hide is not None and not hide.is_empty:               # tóc nằm trước tai (lọn tóc bên, tóc mái ở thái dương) che nó
        g = g.difference(hide).buffer(-0.003).buffer(0.003)
    tuck = er.get("tuck")
    if tuck is not None:
        g = g.difference(tuck).buffer(-0.002).buffer(0.002)
        if er.get("around") is not None and er["front_z"] > 0.3 and not g.is_empty and g.area > 2e-5:
            for ln_, lw_ in zip(er["around"], (LW["form"], LW["face"])):        # sợi tóc RẼ quanh tai: vòng qua đỉnh rồi vén ra sau vành
                art.line(ln_, lw=lw_, col="line_hair", taper=(0.3, 0.3), zone=(0.2, 0.3))
    if g.is_empty or g.area < 2e-5:
        return
    narrow = tuck is not None and (g.bounds[2] - g.bounds[0]) < 0.075
    art.fill(g, "skin", lw=LW["form"])
    if float(er["out"] @ L) < 0.05:                          # tai nằm ở phía khuất sáng của đầu
        art.shade(g, "skin", within=g)
    if er["front_z"] > 0.18 and narrow:
        # nhìn gần thẳng mặt tai chỉ là một dải hẹp: một nét vành trong là đủ; nhồi cả ba nét vào thì thành nét đôi sát mép má
        art.line(er["helix"], lw=LW["face"], clip=g.buffer(-0.004), taper=(0.35, 0.35), zone=(0.3, 0.3))
    elif er["front_z"] > 0.18:
        art.shade(er["concha"], "skin", within=g)
        clip = g.buffer(-0.003)
        if tuck is not None:
            # rãnh vành tai: một dải bóng mảnh chạy theo vành ngoài (nét mảnh màu da chìm mất ở bản hoàn thiện)
            art.shade(LineString(er["helix"]).buffer(0.0045), "skin", within=clip)
        art.line(er["helix"], lw=LW["detail"], clip=clip, taper=(0.35, 0.35), zone=(0.3, 0.3))
        art.line(er["anti"], lw=LW["face"], clip=clip, taper=(0.35, 0.35), zone=(0.3, 0.3))
        art.line(er["tragus"], lw=LW["face"], clip=clip, taper=(0.35, 0.35), zone=(0.3, 0.3))
    if hair_above and tuck is not None:                      # bóng của mảng tóc phủ: theo đúng hình các ngọn lọn, không phải một dải ngang
        art.shade(er["tuck_sh"], "skin", within=g)
    elif hair_above:                                         # tóc phủ phía trên đổ bóng xuống đỉnh vành tai
        art.shade(er["top"], "skin", within=g)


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


def lock_children(sp, l, li):
    """Lọn mẹ -> hai lọn con toả chữ V ở nửa dưới (ngọn lọn mẹ là ngạnh giữa) và một lọn trong nằm dưới.
    Trả về (children, under): children = [(polygon, mép trái, mép phải, chỉ số bắt đầu tách)], under = polygon."""
    p = P2(sp)
    N = len(p)
    tg = np.gradient(p, axis=0)
    tg = tg / np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-9)
    nr = np.stack([-tg[:, 1], tg[:, 0]], axis=1)
    idx = np.arange(N, dtype=float)
    w0 = l["w"]
    t0 = 0.44 + 0.07 * (li % 3)
    lens = ((0.90, 0.83), (0.81, 0.93), (0.95, 0.86))[li % 3]

    def path(t, off):
        q = np.stack([np.interp(t * (N - 1), idx, p[:, k]) for k in (0, 1)], axis=1)
        n_ = np.stack([np.interp(t * (N - 1), idx, nr[:, k]) for k in (0, 1)], axis=1)
        n_ = n_ / np.maximum(np.linalg.norm(n_, axis=1, keepdims=True), 1e-9)
        return q + n_ * off[:, None]

    def body(t):                                       # bề rộng thân lọn mẹ khi chưa thuôn ngọn
        root = np.clip(t / 0.24, 0, 1)
        return w0 * (0.85 + 0.25 * np.sin(t * math.pi * 0.7)) * (0.15 + 0.85 * root * root * (3 - 2 * root))

    kids = []
    s_ = np.linspace(0, 1, N)
    for sgn, Lk in zip((1.0, -1.0), lens):
        t = s_ * Lk
        u = np.clip((t - t0) / (1 - t0), 0, 1)
        off = sgn * (body(t) * 0.30 * (1 - 0.40 * u) + w0 * 0.13 * u ** 1.6)
        grow = np.clip((t - (t0 - 0.10)) / 0.16, 0, 1) ** 0.7       # lọn con mọc ra từ trong lọn mẹ, không bắt đầu bằng mép vuông
        wc = body(t) * 0.42 * grow * (1 - s_ ** 2.6) ** 0.8 + 0.002
        off = off * (0.80 + 0.20 * grow)
        a0 = max(int(np.searchsorted(t, t0 - 0.10)) - 1, 0)        # bắt đầu từ đốt còn bề rộng bằng không
        g, lf, rt = ribbon(path(t, off)[a0:], wc[a0:])
        kids.append((g, lf, rt, sgn))
    # lọn trong: nằm dưới lọn mẹ, chỉ lệch dần ra ở nửa dưới nên phần trên giấu hẳn trong mảng tóc; hai đầu đều thuôn
    t = np.linspace(0.42, 0.97, N)
    q = np.linspace(0, 1, N)
    sg = 1.0 if li % 2 else -1.0
    under = ribbon(path(t, sg * body(t) * (0.10 + 0.30 * q ** 1.3)),
                   body(t) * 0.50 * np.clip(q / 0.35, 0, 1) ** 0.8 * (1 - q ** 2.4) ** 0.8 + 0.002)[0]
    return kids, under


# ====================================================================== vẽ đầu

def draw_head(art, H, xf, e, light, st=None, parts=("face", "hair"), cover=None, cap=None, cover_up=None, behind=None, keep=None):
    """Vẽ đầu: da mặt, mắt mũi miệng, vỏ tóc, tóc mái. xf: toạ độ đầu -> toạ độ nhân vật.
    e: biểu cảm (open, joy, squint, gaze, smile, mouth, brow, brow_tilt, blush). st: trạng thái tóc mái
    {'bang': [(dlon, dy)...]}. keep: vùng da ngoài khối đầu (cổ sát hàm) mà phần tô lấp khe tóc không được lấn lên. Trả về dict các hình đã dựng (head, cap, bangs) để phần khác dùng làm vật chắn."""
    F, HR = H.face, H.hair
    st = st or {}
    L = np.asarray(light, float)
    cast2 = -L[:2] / max(L[2], 0.35)                           # hướng bóng đổ trên khung hình ứng với 1 đơn vị khe hở
    jd = (F.get("film") or {}).get("jaw_drop", 0.0) * float(np.clip(e.get("mouth", 0.0), 0, 1))
    if jd > 1e-4:
        # Mở miệng là HÀM DƯỚI hạ xuống: cằm tụt, nửa dưới mặt dài ra. Miệng mở trên một cái cằm đứng yên là hình dán.
        gs = np.array(H.skull.g, float)
        yy = gs[..., 1] + H.PIV
        gs[..., 1] -= jd * np.clip((0.19 - yy) / 0.19, 0, 1) ** 0.8
        skull = so.Loft(gs).moved(xf)
    else:
        skull = H.skull.moved(xf)
    head = so.soften(skull.outline(), 0.004)
    fwd = xf.dir((0, 0, 1))
    facing = float(fwd[2])
    H.fcurve = F["curve"] + F.get("curve_side", 2.2) * (1 - max(facing, 0.0)) ** 2
    centre = xf((0, 0.56 - H.PIV, -0.03))
    out = {"head": head, "facing": facing}
    ears = [ear_shapes(H, xf, sd) for sd in (-1, 1)] if "ear" in H.s else []
    out["ears"] = ears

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
            bd = (F.get("film") or {}).get("bang_dark_from")
            if bd and not half.is_empty:
                # Dải bóng chạy suốt từ chân lọn lên gần đỉnh đầu đọc thành VẾT RẠCH trên mũ giấy: khe giữa hai lọn chỉ sẫm ở
                # gần ngọn (chỗ lọn tách nhau, thấy lớp tóc dưới); phía trên các lọn chập lại, chỉ còn nét chia.
                r_ = int(round(bd * (ns - 1)))
                c0_, c1_ = (0, 2) if lit_right else (nw - 1, nw - 3)
                ramp = np.clip(np.arange(ns - r_) / 5.0, 0, 1)[:, None]
                outer_ = g[r_:, c0_, :2]
                inner_ = outer_ + (g[r_:, c1_, :2] - outer_) * ramp
                half = so.poly(np.vstack([outer_, inner_[::-1]])).intersection(pg)
            nmid = xf.dir(H.shell_normal(float(yy[ns // 2]), float((left[ns // 2] + right[ns // 2]) / 2)))
            wide = abs(l1 - l0) >= 14
            col_ = 2 if lit_right else nw - 3                 # nét chia sợi nằm lệch về phía mảng bóng của lọn
            bangs.append(dict(poly=pg, edge=edge, dark=half, z=float(g[ns // 2, nw // 2, 2]), nz=float(nmid[2]),
                              strand=g[7:17, col_, :2] if wide else None, thin=abs(l1 - l0) < 8,
                              tip=so.poly(np.vstack([[g[11 + int(round(4 * abs(j - nw // 2) / (nw // 2))), j, :2] for j in range(nw)],
                                                     g[15:, -1, :2], g[15:, 0, :2][::-1]])) if wide else None,
                              face=abs(b["tip"][0]) < 55))          # lọn mái ở thái dương nằm trên nền tóc: không đánh dải bóng
    out["cap"], out["bangs"] = cap, bangs
    hair_all = unary_union([cap] + [b["poly"] for b in bangs]) if bangs else cap
    out["hair"] = hair_all

    if "face" in parts:
        for er in ears:                                      # tai ở mặt bên quay khỏi máy quay: nằm sau khối đầu
            if er["side_z"] < -0.15:
                draw_ear(art, er, L)
        art.fill(head, "skin", lw=0.95)
        _head_guides(art, H, xf)
        # bóng khối trên mặt: chỉ dải ở mép khuất
        art.shade(so.close(skull.dark(L, k=-0.32), 0.03), "skin", within=head)
        # bóng tóc mái đổ lên trán
        film = F.get("film") or {}
        if film.get("bang_cast"):
            # Tóc mái nằm sát trán nên bóng của nó là một DẢI HẸP ôm theo mép mái, mép dưới mềm: bóng dài thành các tam giác to
            # cứng thì đọc như vệt sơn trên trán chứ không phải bóng của tóc.
            off = cast2 * film["bang_cast"] * xf.s
            bsh = affinity.translate(hair_all, off[0], off[1] - 0.004).intersection(head).difference(hair_all.buffer(-0.002))
            art.shade(so.smooth(bsh, 0.010), "skin", within=head)
        else:
            off = cast2 * 0.05
            art.shade(affinity.translate(hair_all, off[0], off[1] - 0.012).intersection(head).difference(hair_all.buffer(-0.002)),
                      "skin", within=head)
        if facing > -0.30:
            _face(art, H, e, fmap, fpoly, head, xf, L, facing, fwd)
        for er in ears:                                      # tai bên gần nhưng nhìn từ phía sau: nằm dưới tóc
            if er["side_z"] >= -0.15 and er["front_z"] <= EAR_SHOW:
                draw_ear(art, er, L)
    if "hair" in parts:
        # mảng tóc trên đầu liền với các lọn tự do phía trước nó: lấp khe giữa mép vỏ tóc và gốc lọn
        mass = cap
        cl = lambda g: g.buffer(0.07, join_style=1).buffer(-0.07, join_style=1)
        front = cover_up if cover_up is not None else cover
        skin_all = head if keep is None or keep.is_empty else unary_union([head, keep])
        pieces = [cap]
        if front is not None and not front.is_empty:
            pieces.append(cl(unary_union([cap, front])))
        if behind is not None and not behind.is_empty:         # lọn mọc sau đầu vẫn nằm sau: chỉ lấy phần lấp khe, ngoài vùng da mặt
            jb = unary_union([cap, behind])
            pieces.append(jb.buffer(0.11, join_style=1).buffer(-0.11, join_style=1).difference(behind.buffer(-0.003)).difference(head.buffer(0.012)))
        mass = unary_union(pieces).buffer(0.002).buffer(-0.002)
        if front is not None and not front.is_empty:
            # Phép khép kín ở trên lấp khe giữa mép vỏ tóc và gốc lọn (không lấp thì đường bao tóc thành bậc thang). Nhưng trên DA nó
            # còn bắc cầu giữa lọn tóc bên và các lọn sau ở dưới hàm, thành một mảng tóc che cổ ngay dưới tai (cục da tròn lơ lửng
            # dưới tai khi đầu quay ngang). Nên trên da mặt và trên cổ sát hàm chỉ lấp sát mép vỏ tóc, rồi bo mép cho hết răng cưa;
            # ngoài vùng da thì giữ nguyên mảng đã khép kín.
            both = unary_union([cap, front])
            on = unary_union([cap, cl(both).difference(both).intersection(cap.buffer(GAP_FILL))])
            on = unary_union([on, unary_union([on, front]).buffer(0.022, join_style=1).buffer(-0.022, join_style=1).difference(front)])
            on = on.buffer(-0.010, join_style=1).buffer(0.010, join_style=1).union(cap.buffer(-0.018, join_style=1).buffer(0.016, join_style=1))
            zone = skin_all.buffer(0.01)
            mass = unary_union([mass.difference(zone), on.intersection(zone)]).buffer(0.0015).buffer(-0.0015)
        # đảo da nhỏ lọt giữa các lọn tóc ở quanh và sau tai, dưới dái tai (mặt dưới của khối sọ, chỗ thật ra là gáy): phủ tóc. Mảng da lớn
        # dưới tai (hàm nối xuống cổ khi đầu quay ngang) thì giữ.
        fw2 = np.asarray(fwd[:2], float)
        if np.linalg.norm(fw2) > 0.15:
            fw2 = fw2 / np.linalg.norm(fw2)
            low = float(xf((0, 0.30 - H.PIV, 0.0))[1])
            hide = [mass] + ([cover] if cover is not None and not cover.is_empty else []) + [er["poly"] for er in ears]
            for pc in so.polys(head.difference(unary_union(hide).buffer(0.003)), 1e-6):
                c = np.asarray(pc.centroid.coords[0])
                if pc.area < SKIN_ISLAND and (c - centre[:2]) @ fw2 < 0.06 and c[1] < low:
                    mass = mass.union(pc.buffer(0.008, join_style=1))
        # mảnh vụn rời khỏi mảng chính mà nằm trên da (mẩu vỏ tóc thừa dưới chân tóc sau tai) thành một đốm sẫm cạnh góc hàm: bỏ.
        # Mảnh rời nằm ngoài da (lấp góc lõm trên đường bao tóc) thì giữ.
        big = [q for q in so.polys(mass, 1e-6) if q.area > 0.004 or not q.intersects(skin_all)]
        if big:
            mass = unary_union(big)
        for y0, lon0, ln, dlon, w0, peel in (F.get("film") or {}).get("tufts", []):
            # Túm tóc tách khỏi vỏ tóc: dải nhọn mọc trên mặt vỏ tóc, ngọn hơi bong ra. Ở giữa đầu nó lẫn vào mảng tóc; ở mép
            # thì nhô ra phá đường bao trơn như mũ. Gắn vào mặt vỏ tóc (3D) nên quay đầu thì đi theo đầu.
            if xf.dir(H.shell_normal(float(y0), float(lon0)))[2] < -0.45:
                continue
            ss = np.linspace(0, 1, 10)
            sp2 = xf(H.shell(y0 - ln * ss, lon0 + dlon * ss, 0.002 + peel * ss ** 1.4))[:, :2]
            tg = np.gradient(sp2, axis=0)
            tg = tg / np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-9)
            nr = np.stack([-tg[:, 1], tg[:, 0]], axis=1)
            wv_ = (w0 * xf.s * np.sin(math.pi * ss ** 0.55) ** 0.8 * (1 - ss) ** 0.35)[:, None]    # thuôn cả gốc lẫn ngọn: gốc vuông thành bậc trên đường bao
            tuft = so.poly(np.vstack([sp2 + nr * wv_, (sp2 - nr * wv_)[::-1]]))
            if not tuft.is_empty and tuft.area > 1e-6:
                mass = mass.union(tuft.buffer(0.0015))
        art.fill(mass, "hair", line=False)
        dk = so.close(shell.dark(L, k=-0.05), 0.03)
        if H.hair.get("form_shadow") is not None:
            # bóng khối: cả nửa khuất đèn của vỏ tóc, CÙNG một ranh với bóng trên các lọn phủ lên nó (Character.draw: form_zone).
            # Khoét bóng quanh gốc lọn thì gốc lọn tối nằm trên vỏ sáng: đầu lọn vuông và mép răng cưa.
            for pc in so.polys(so.close(shell.dark(L, k=H.hair["form_shadow"]), 0.03).buffer(0.05).intersection(mass), 0.012):
                art.shade(pc.intersection(mass), "hair")
            dk = Polygon()
        elif cover is not None and not cover.is_empty:
            dk = dk.difference(cover.buffer(0.05))
        for pc in so.polys(so.smooth(dk.intersection(cap), 0.03), 0.012):
            art.shade(pc, "hair")
        _crown(art, H, xf, cap, L)
        for pc in so.polys(mass):                         # nét viền: bỏ đoạn mà lọn tóc tự do nối tiếp
            edge = pc.exterior
            for cv in (cover, behind):
                if cv is not None and not cv.is_empty:
                    edge = edge.difference(cv.buffer(0.012))
            for ln in so.lines(edge, 0.12):
                art.line(np.asarray(ln.coords), lw=1.0, col="line_hair", taper=(0.3, 0.3))
        # vệt sáng vòng trên tóc (zigzag), chỉ ở phần quay về máy quay
        order = sorted(bangs, key=lambda b: b["z"])
        for bi, b in enumerate(order):
            art.fill(b["poly"], "hair", line=False)
            if b["nz"] > 0.45 and b["face"] and b["tip"] is not None and not b["tip"].is_empty:
                # ngọn lọn mái nằm trên da: ngả sáng và ấm về phía màu da (tóc mỏng, da hắt lên), mép trên hình chữ V
                art.fill(b["tip"].intersection(b["poly"]).intersection(head.buffer(0.01)), "hair_glow", line=False)
            above = [o["poly"] for o in order[bi + 1:] if o["nz"] > 0.3]
            if above and b["nz"] > 0.45:                  # lọn nằm trên đổ một dải bóng hẹp lên lọn nằm dưới
                off2 = cast2 * 0.022
                sh = affinity.translate(unary_union(above), off2[0], off2[1] - 0.004).intersection(b["poly"]).difference(unary_union(above))
                art.shade(sh, "hair", within=b["poly"])
            if b["nz"] > 0.45 and b["face"] and not b["thin"]:
                art.shade(b["dark"], "hair", within=b["poly"])
            if b["nz"] > 0.5 and b["strand"] is not None:
                art.line(b["strand"], lw=LW["face"], col="line_hair", clip=b["poly"].buffer(-0.004), taper=(0.15, 0.15), zone=(0.35, 0.35))
            if b["nz"] > 0.45:                            # lọn mái nhìn gần như nghiêng cạnh thì không viền (chỉ còn hai nét chập nhau)
                art.line(b["edge"], lw=LW["form"], col="line_hair", clip=b["poly"].buffer(0.004), taper=(0.4, 0.4))
        _hair_shine(art, H, xf, centre, hair_all, L)
    return out


def _crown(art, H, xf, cap, L):
    """Tóc ôm đầu: các nét chia lọn toả ra từ xoáy tóc ở đỉnh sau đầu rồi xuôi theo kinh tuyến xuống chân tóc; nét đi thành
    nhóm, dài ngắn không đều, không chạm nhau ở xoáy. Mọi thứ cố định trên vỏ tóc, đầu quay thì trượt theo."""
    C = H.hair.get("crown", {"y": 0.955, "lon": 180.0})
    W = H.shell(C["y"], C["lon"], 0.004)
    t = np.linspace(0, 1, 26)
    clip = cap.buffer(-0.01)
    lon0, k = 76.0, 0
    while lon0 < 284.0:
        r1, r2, r3 = (math.sin(k * 12.9898 + 2.3) * 0.5 + 0.5), (math.sin(k * 78.233 + 0.7) * 0.5 + 0.5), (math.sin(k * 37.719 + 5.1) * 0.5 + 0.5)
        lon_t = ((lon0 + 180.0) % 360.0) - 180.0
        y1 = max(0.40 + 0.26 * r1, float(H.hairline(lon_t)) + 0.03)
        yy = C["y"] + (y1 - C["y"]) * t
        ll = lon_t + (5.0 if k % 2 else -4.0) * t ** 1.5
        B = H.shell(yy, ll, 0.004)
        p3 = B + (W - B[0])[None, :] * ((1 - t) ** 3)[:, None]              # rời xoáy tóc rồi nhập dần vào kinh tuyến của mình
        nz = xf.dir(H.shell_normal(yy, ll))[:, 2]
        vis = (nz > 0.20) & (t >= 0.05 + 0.10 * r2)
        p2 = P2(xf(p3))
        run = []
        for j in range(len(t) + 1):
            if j < len(t) and vis[j]:
                run.append(p2[j])
                continue
            if len(run) >= 5:
                art.line(np.array(run), lw=LW["face"], col="line_hair", clip=clip, taper=(0.2, 0.2), zone=(0.35, 0.35))
            run = []
        lon0 += 8.0 + 11.0 * r3 + (9.0 if k % 3 == 2 else 0.0)
        k += 1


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
    """Vệt sáng trên tóc: không phải một dải liền mà là nhiều vệt mảnh nằm dọc theo sợi tóc, xếp thành một vòng quanh đầu;
    các vệt đi thành nhóm (dày, mảnh, mảnh) có khe hở giữa các nhóm, dài ngắn không đều, và chỉ hiện ở phần vỏ tóc hướng về
    nguồn sáng. Vệt cố định trên vỏ tóc nên khi đầu quay nó trượt theo khối, không nhấp nháy."""
    S = H.hair["shine"]
    t = np.linspace(0, 1, 13)
    lens = np.sin(t * math.pi) ** 0.7
    k = 0
    lon = -168.0
    while lon < 168.0:
        r1, r2, r3 = (math.sin(k * 12.9898 + 4.1) * 0.5 + 0.5), (math.sin(k * 78.233 + 1.3) * 0.5 + 0.5), (math.sin(k * 37.719) * 0.5 + 0.5)
        big = k % 3 == 0
        dl = (1.7 + 1.0 * r1) if big else (0.8 + 0.6 * r1)              # nửa bề ngang của vệt (độ kinh)
        up, dn = S["h"] * (0.9 + 0.8 * r2), S["h"] * (1.2 + 1.6 * r3) * (1.0 if big else 0.7)
        yc = S["y"] + S["zig"] * 0.5 * math.sin(k * 1.7)
        n = xf.dir(H.shell_normal(yc, lon))
        if float(n @ L) > S["min_dot"] and n[2] > 0.15:
            yy = yc + up - (up + dn) * t
            g = np.stack([xf(H.shell(yy, lon - dl * lens, 0.03)), xf(H.shell(yy, lon + dl * lens * 0.8, 0.03))], axis=1)
            art.shade(sheet_facing(g, centre), "hair", within=hair, tone="hi")
        lon += dl * 2 + (4.5 if k % 3 == 2 else 1.3) + 2.0 * r2
        k += 1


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
        ee["turn"] = side * float(xf.dir((0, 0, 1))[0])   # mắt xa > 0, mắt gần < 0: đỉnh mí dịch theo hướng mặt quay
        d_ = 0.02
        du = fmap(np.array([[side * (c[0] + d_), c[1]], [side * (c[0] - d_), c[1]]]))
        dv = fmap(np.array([[side * c[0], c[1] + d_], [side * c[0], c[1] - d_]]))
        squash = float(np.linalg.norm(du[0] - du[1]) / max(np.linalg.norm(dv[0] - dv[1]), 1e-6))     # độ co ngang của mặt ở chỗ mắt
        look = math.asin(float(np.clip(fwd[0], -1, 1))) + gx * math.radians(GAZE_DEG)                # góc giữa hướng mắt nhìn và máy quay
        ee["iris_aspect"] = float(np.clip(math.cos(look) / max(squash, 0.35), 0.6, 1.55))
        S = eye_shapes(F, ee)
        clipf = head.buffer(-0.010)

        def ep(g):                                          # mảng của mắt, lùi vào trong đường bao mặt
            return fpoly(g, side, c).intersection(clipf)
        if "opening" in S:
            art.fill(ep(S["opening"]), "white", line=False)
            art.shade(ep(S["white_shade"]), "white")
            iris = ep(S["iris"])
            art.fill(iris, "iris", lw=0.6, lcol="lash", wt=0.0)
            art.shade(ep(S["iris_light"]), "iris", tone="hi")
            art.fill(ep(S["iris_glow"]), "iris_glow", line=False)
            for ray in S["iris_rays"]:
                art.line(fmap(np.stack([side * (c[0] + ray[:, 0]), c[1] + ray[:, 1]], axis=1)), lw=0.34, col="iris_ray",
                         clip=iris.buffer(-0.002), taper=(0.9, 0.2), zone=(0.1, 0.6))
            art.shade(ep(S["pupil_halo"]), "iris")
            art.shade(ep(S["iris_rim"]), "iris")
            art.shade(ep(S["iris_dark"]), "iris")
            art.shade(fpoly(S["iris_dark"].intersection(S["iris_rim"].union(S["pupil_halo"])), side, c), "iris", tone="sh2")
            art.fill(ep(S["pupil"]), "pupil", line=False)
            # đốm sáng: về phía nguồn sáng trên khung hình
            sx = side * (1 if L[0] >= 0 else -1)
            cx, cy = S["c"]
            h1 = affinity.rotate(so.poly(so.ellipse2((cx + sx * S["rx"] * 0.36, cy + S["ry"] * 0.40), S["rx"] * 0.27, S["ry"] * 0.20, 22)),
                                 -18 * sx, origin="centroid")
            h2 = so.poly(so.ellipse2((cx - sx * S["rx"] * 0.40, cy - S["ry"] * 0.36), S["rx"] * 0.12, S["ry"] * 0.10, 14))
            art.fill(fpoly(h1.intersection(S["opening"].buffer(0.004)), side, c), "glint", line=False)
            art.fill(ep(h2.intersection(S["opening"])), "glint", line=False)
            for tk in S["lower_ticks"]:
                art.line(fmap(np.stack([side * (c[0] + tk[:, 0]), c[1] + tk[:, 1]], axis=1)), lw=0.4, col="lash", clip=clipf,
                         taper=(1.0, 0.2), zone=(0.1, 0.6))
            art.line(fmap(np.stack([side * (c[0] + S["lower_line"][:, 0]), c[1] + S["lower_line"][:, 1]], axis=1)),
                     lw=0.4, col="lash", clip=clipf, taper=(0.1, 0.9))
            if "lower_lash" in S:
                art.fill(ep(S["lower_lash"]), "lash", line=False)
        art.fill(ep(S["lash"]), "lash", line=False)
        art.fill(ep(S["lash_end"]), "lash_end", line=False)
        if S["open"] > 0.5:
            cr_ = S["crease"]                              # bóng mí: dải hẹp giữa nếp mí và hàng mi (mí trên nhô ra che sáng)
            upy = np.interp(cr_[:, 0], S["lash_top"][:, 0], S["lash_top"][:, 1]) - 0.002      # bóng mí nằm TRÊN nét mi, không đè lên nét mi
            art.shade(fpoly(so.poly(np.vstack([cr_, np.stack([cr_[:, 0], upy], axis=1)[::-1]])), side, c), "skin", within=clipf)
            art.line(fmap(np.stack([side * (c[0] + S["crease"][:, 0]), c[1] + S["crease"][:, 1]], axis=1)),
                     lw=LW["face"], col="line_skin", clip=clipf, taper=(0.2, 0.2), zone=(0.30, 0.45))
    # mũi: vạch nhỏ ở đầu mũi; khi mặt quay nghiêng nhiều thì đường bao đã có mũi
    if facing > 0.45:
        nz = H.nose
        nv = F["nose_v"]
        # Mũi là một khối nhô khỏi mặt: ở góc 3/4 đầu mũi vượt qua đường giữa về phía mặt xa, nét mũi là mép khuất của
        # sống mũi phía xa chạy xuống đầu mũi rồi móc vào chân mũi. Chính diện thì nét co lại thành một vạch nhỏ.
        sgn = 1.0 if fwd[0] >= 0 else -1.0                    # phía mặt xa tính theo u
        t = float(np.clip(abs(fwd[0]) / 0.70, 0, 1))          # 0 = chính diện, 1 = quay khoảng 45 độ trở lên
        vv = np.concatenate([np.linspace(nv - 0.030, nv - 0.006, 6), np.linspace(nv, nv + 0.022 + 0.085 * t, 12)])
        k = np.clip((vv - (nv - 0.030)) / 0.030, 0, 1)        # dưới đầu mũi: nét đi từ chân mũi (lệch về phía gần) ra đầu mũi
        up_ = np.clip((vv - nv) / 0.12, 0, 1)
        uu = sgn * nz["w"] * (-0.38 * t * (1 - k) ** 1.5 + (0.10 + 0.50 * t) * k * (1 - 0.35 * up_))
        ridge = P2(xf(H.feat(uu, vv, H._bump(uu, vv) + 0.002)))
        # mảng bóng mũi: mặt bên của sống mũi ở phía khuất sáng, từ sống mũi ra tới chân cánh mũi
        sxn = -1.0 if (xf.dir((1, 0, 0))[:2] @ L[:2]) >= 0 else 1.0
        wv = np.linspace(nv - 0.016, nv + 0.050 + 0.030 * t, 9)
        wk = np.clip((wv - (nv - 0.016)) / 0.030, 0, 1) * np.clip(((nv + 0.050 + 0.030 * t) - wv) / 0.060, 0, 1) ** 0.8
        u_in = sxn * nz["w"] * 0.06 * np.ones_like(wv)
        film = F.get("film") or {}
        u_out = sxn * nz["w"] * (0.06 + (film.get("nose_side", 0.66)) * wk)
        wedge = np.vstack([P2(xf(H.feat(u_in, wv, H._bump(u_in, wv)))), P2(xf(H.feat(u_out, wv, H._bump(u_out, wv))))[::-1]])
        if film.get("nose_side", 0.66) > 0.05:
            art.shade(so.smooth(so.poly(wedge), 0.004) if film else so.poly(wedge), "skin", within=head)
        if film.get("nose_base"):
            # Mặt dưới của mũi quay xuống nên khuất sáng: một mảng bóng nhỏ hình hạt đậu dưới đầu mũi, lệch về phía khuất sáng,
            # cho mũi có khối ba mặt (sống, mặt bên, mặt dưới) chứ không chỉ là một miếng nêm phẳng.
            bw = nz["w"] * film["nose_base"]
            tb = np.linspace(0, 2 * math.pi, 22)[:-1]
            # hình nêm: dày ở dưới đầu mũi, nhọn dần về phía khuất sáng (bóng đầu mũi đổ chéo xuống môi trên)
            bu = sxn * bw * 0.55 + bw * np.cos(tb) * (1.0 + 0.25 * np.sin(tb))
            bv = nv - 0.022 + (0.0085 * np.sin(tb) - 0.005 * np.cos(tb) ** 2) * (1.0 - 0.45 * sxn * np.cos(tb))
            art.shade(so.poly(P2(xf(H.feat(bu, bv, H._bump(bu, bv))))), "skin", within=head)
        fade = float(np.clip((facing - 0.47) / 0.14, 0, 1))   # quay quá 55 độ: mũi đã thành đường bao, nét trong mờ dần rồi tắt
        if fade > 0.12:
            art.line(ridge, lw=0.5 * fade, col="line_skin", taper=(0.35, 0.85), clip=head.buffer(-0.010), zone=(0.25, 0.55))
    # miệng (ở mặt nghiêng hẳn thì đường bao đã có môi)
    if facing < 0.18:
        return
    M = mouth_shapes(F, e)
    inside = head.buffer(-0.004)
    wrap = F["mouth"].get("wrap", 4.5)
    fmap_face = fmap

    def fmap(uv, lift=0.0):                                 # riêng cho miệng: thêm độ cong của cung hàm
        uv = np.asarray(uv, float)
        return fmap_face(uv, lift - wrap * uv[:, 0] ** 2)
    if "open" in M:
        mo = so.poly(fmap(np.asarray(M["open"].exterior.coords)[:-1])).intersection(head)
        art.fill(mo, "mouth", lw=0.6, wt=0.5)
        if not M["tongue"].is_empty:
            for p in so.polys(M["tongue"], 1e-7):
                art.fill(so.poly(fmap(np.asarray(p.exterior.coords)[:-1])).intersection(head), "tongue", line=False)
        if "teeth" in M and not M["teeth"].is_empty:
            for p in so.polys(M["teeth"], 1e-7):
                art.fill(so.poly(fmap(np.asarray(p.exterior.coords)[:-1])).intersection(mo.buffer(-0.002)), "teeth", line=False)
        art.line(fmap(M["line"]), lw=0.6, col="line", taper=(0.5, 0.5), clip=inside)
    else:
        art.line(fmap(M["line"]), lw=0.6, col="line", taper=(0.6, 0.6), clip=inside, zone=(0.18, 0.30))
    # môi dưới: một nét ngắn màu da bên dưới
    ll = M["lower"]
    lc = ll[len(ll) // 2]                                  # bóng dưới môi dưới: một vệt dẹt ngay dưới nét môi
    art.shade(so.poly(fmap(so.ellipse2((lc[0], lc[1] - 0.010), F["mouth"]["hw"] * 0.36, 0.0050, 16))), "skin", within=inside)
    art.line(fmap(ll), lw=LW["face"], col="line_skin", taper=(0.15, 0.15), clip=inside, zone=(0.4, 0.4))


BROW_LIFT = 0.012                # gờ mày nhô khỏi mặt nạ rất ít: mày phải nằm ngay trên mắt ở mọi góc quay


def draw_brows(art, H, xf, e, head):
    """Lông mày là một mảng thuôn: đầu mày dày, tròn; đuôi mày nhọn dần. Không phải một nét đều."""
    F = H.face
    for side in (-1, 1):
        n = xf.dir((side * 2 * H.fcurve * F["eye"]["u"], 0, 1.0))
        if n[2] / np.linalg.norm(n) < 0.10:
            continue
        uv = brow_curve(F, e, side)
        t = np.linspace(0, 1, len(uv))
        th = 0.0076 * (0.50 + 0.50 * np.sin(np.clip(t / 0.25, 0, 1) * math.pi / 2)) * (1 - t ** 1.8 * 0.88)
        top = P2(xf(H.feat(uv[:, 0], uv[:, 1] + th, BROW_LIFT)))
        bot = P2(xf(H.feat(uv[:, 0], uv[:, 1] - th, BROW_LIFT)))
        g = so.poly(np.vstack([top, bot[::-1]])).intersection(head)
        art.fill(g, "brow", line=False)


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
    arms=None,                  # đặt riêng từng tay: {+1 hoặc -1: dict(w=cổ tay (toạ độ thân), hint=hướng khuỷu chĩa ra,
                                # hd=hướng bàn tay hoặc flop=độ gập cổ tay so với cẳng tay (hd_mix: 0 = hd, 1 = theo cẳng tay),
                                # top=vẽ cả tay trước thân, khăn và đầu, palm=lòng bàn tay quay về máy quay)}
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
        # head_scale < 1: đầu nhỏ lại so với thân (cằm giữ nguyên chỗ): 0,84 cho người cao khoảng 7 đầu
        self.hs = float(self.B.get("head_scale", 1.0))
        self.pivot = np.array([0.0, self.B["chin_y"] + Head.PIV * self.hs, 0.0])   # khớp cổ-sọ trong toạ độ thân
        lv = np.asarray(self.B["coat"], float)
        self._coat_tab = [PchipInterpolator(lv[:, 0], lv[:, k]) for k in (1, 2, 3)]
        self._tw = 0.0
        self.locks = self._rest_locks()
        if self.hs != 1.0:                       # hình nghỉ của lọn nằm trong toạ độ đầu: độ dài đốt và bề rộng co theo đầu
            for l in self.locks:
                l["seg"] = l["seg"] * self.hs
                l["w"] = l["w"] * self.hs
        self.tails = self._rest_tails()

    # ---- khung toạ độ
    def frames(self, p):
        R = rot_z(p["body_roll"]) @ rot_y(p["body_yaw"]) @ rot_x(-p["lean"])
        Xb = Xf(t=(p["pos"][0], p["pos"][1], 0.0)) @ Xf.about(R, self.hip)
        piv = Xb(self.pivot + (0, p["shrug"] * 0.25, 0))
        Rh = rot_z(p["head_roll"]) @ rot_y(p["head_yaw"]) @ rot_x(p["head_pitch"])
        return Xb, Xf(Rh, piv, self.hs)

    TW_Y = (3.35, 4.30)                     # xoắn thân: dưới 3,35 là khối hông, trên 4,30 là khối lồng ngực, giữa là eo

    def chest(self, p, Xb):
        """Khung toạ độ của khối lồng ngực: xoay thêm p['twist'] độ quanh trục thân so với khối hông. Vai, khăn và gốc
        đuôi khăn đi theo khung này; tay nắm sau lưng và vạt áo đi theo hông. Thân là HAI khối nối bằng eo, không phải một ống."""
        return Xb @ Xf(rot_y(p.get("twist", 0.0)))

    def _twist(self, pts, nrm=None):
        """Xoay điểm (toạ độ thân) quanh trục thân theo độ cao: 0 ở hông, đủ p['twist'] ở ngực."""
        pts = np.asarray(pts, float)
        if abs(self._tw) < 1e-6:
            return pts if nrm is None else (pts, nrm)
        y0, y1 = self.TW_Y
        u = np.clip((pts[..., 1] - y0) / (y1 - y0), 0, 1)
        a = np.radians(self._tw) * u * u * (3 - 2 * u)
        c, sn = np.cos(a), np.sin(a)
        rot = lambda v: np.stack([v[..., 0] * c + v[..., 2] * sn, v[..., 1], -v[..., 0] * sn + v[..., 2] * c], axis=-1)
        return rot(pts) if nrm is None else (rot(pts), rot(np.asarray(nrm, float)))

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
            loc = X.inv(pts)                             # về toạ độ riêng của khối
            q = (loc - np.asarray(c)) / np.asarray(r)
            d = np.linalg.norm(q, axis=1)
            inside = d < 1.0
            if inside.any():
                q[inside] = q[inside] / np.maximum(d[inside], 1e-6)[:, None]
                loc[inside] = np.asarray(c) + q[inside] * np.asarray(r)
                pts = X(loc)
        return pts

    def rest_state(self, p):
        """Tóc và khăn ở hình nghỉ cho dáng p (không gió, không trễ)."""
        Xb, Xh = self.frames(p)
        st = {"locks": [self.collide(Xh(l["rest"]), Xb, Xh) for l in self.locks],
              "tails": [self.chest(p, Xb)(t["rest"]) for t in self.tails], "bang": None}
        return st

    # ---- vẽ
    def draw(self, art, p, e, light, st=None):
        B, H = self.B, self.H
        L = np.asarray(light, float)
        art.light2 = L[:2] / max(np.linalg.norm(L[:2]), 1e-9)
        self._skirt_lag = float(p.get("skirt_lag", 0.0))
        self._tw = float(p.get("twist", 0.0))
        Xb, Xh = self.frames(p)
        Xc = self.chest(p, Xb)
        st = st or self.rest_state(p)
        cast2 = -L[:2] / max(L[2], 0.35)
        zaxis = lambda y: float(Xb((0, y, 0))[2])

        # ---- thân áo
        coat = so.stack([(y, 0, 0, rx, zf, zb) for y, rx, zf, zb in B["coat"]], n=48)
        # nội suy thêm tầng cho mép bóng mượt
        coat = so.Loft(self._twist(_densify(coat.g, 4))).moved(Xb)
        torso = so.soften(coat.outline(), 0.006)

        # ---- tay
        arms = []
        for side in (-1, 1):
            sh = rot_y(self._tw) @ np.array([side * B["shoulder"][0], B["shoulder"][1] + p["shrug"], B["shoulder"][2]])
            ov = (p.get("arms") or {}).get(side) or {}
            wr = np.asarray(ov["w"], float) if "w" in ov else np.array([side * 0.07, p["hand_y"], p["hand_z"]])
            if B.get("shoulder_lift"):                      # giơ tay thì đai vai nhấc theo: đầu vai lên cao và vào trong một chút
                up = float(np.clip((wr[1] - sh[1] + 0.35) / 1.3, 0, 1))
                up = up * up * (3 - 2 * up)
                sh = sh + np.array([-side * 0.03 * up, B["shoulder_lift"] * up, 0.0])
            hint = ov.get("hint", (side * 1.0, -0.15, p.get("elbow_back", -0.50)))
            el, wr = so.ik2(sh, wr, B["upper_arm"], B["forearm"], hint)
            hd = np.asarray(ov.get("hd", (-side * 0.80, -0.58, 0.10)), float)
            hd = hd / np.linalg.norm(hd)
            if "flop" in ov:                               # bàn tay đi theo cẳng tay, gập thêm `flop` độ ở cổ tay (trên mặt tranh)
                fa = (wr - el) / max(np.linalg.norm(wr - el), 1e-9)
                c_, s_ = math.cos(math.radians(ov["flop"])), math.sin(math.radians(ov["flop"]))
                hf = np.array([fa[0] * c_ - fa[1] * s_, fa[0] * s_ + fa[1] * c_, fa[2]])
                m_ = float(ov.get("hd_mix", 1.0))
                hd = hd * (1 - m_) + hf * m_
                hd = hd / max(np.linalg.norm(hd), 1e-9)
            arms.append(dict(side=side, S=Xb(sh), E=Xb(el), W=Xb(wr), hd=Xb.dir(hd), top=bool(ov.get("top")),
                             palm=float(ov.get("palm", 0.0)), lift=float(np.clip((wr[1] - sh[1] + 0.9) / 1.3, 0, 1))))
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

        def arm_out(a):
            """Phía ngoài của tay trên khung hình: hướng khuỷu chĩa ra so với đường vai-cổ tay."""
            o = a["E"][:2] - (a["S"][:2] + a["W"][:2]) / 2
            if np.linalg.norm(o) < 0.03:
                d = a["W"][:2] - a["S"][:2]
                o = np.array([-d[1], d[0]]) * a["side"]
            return o / max(np.linalg.norm(o), 1e-9)

        def sleeve(a):
            """MỘT ống tay áo liền từ vai tới cổ tay (hồ sơ có `sleeve2`), thay cho hai ống thuôn gộp lại ở khuỷu.
            - đầu vai: không phải chỏm tròn. Khi bắp tay đưa ngang, mép trên của tay áo chạy tiếp dốc vai về phía cổ.
            - mép ngoài: một đường liền, bo một góc có khối ở mỏm khuỷu.
            - mép trong: vải nặng VÕNG xuống dưới bắp tay; ở mặt trong khuỷu ống cẳng tay dồn thành một nếp phồng CHỒNG lên
              ống bắp tay, làm đường bao gãy ở đó (không phải hai đường thẳng gặp nhau ở một góc hình học)."""
            if "_sl" in a:
                return a["_sl"]
            S2, E2, W2 = a["S"][:2], a["E"][:2], a["W"][:2]
            lU, lF = float(np.linalg.norm(E2 - S2)), float(np.linalg.norm(W2 - E2))
            if lU < 0.08 or lF < 0.08:
                a["_sl"] = None
                return None
            o = arm_out(a)
            uU, uF = (E2 - S2) / lU, (W2 - E2) / lF
            nU = np.array([-uU[1], uU[0]]); nU = nU if nU @ o > 0 else -nU
            nF = np.array([-uF[1], uF[0]]); nF = nF if nF @ o > 0 else -nF
            bis = (nU + nF) / max(np.linalg.norm(nU + nF), 1e-6)
            cb = float(np.clip(bis @ nU, 0.5, 1.0))           # cos nửa góc gập
            bent = cb < 0.985
            rc = r2 * B.get("cuff_wide", 1.15)
            bump = lambda s, pk: np.sin(math.pi * np.clip(s, 0, 1) ** (math.log(0.5) / math.log(pk)))
            rU = lambda s: r0 + (r1 - r0) * s
            rF = lambda t: r1 * 1.03 + (rc - r1 * 1.03) * t
            # mép ngoài
            s = np.linspace(0.0, 0.80, 9)
            sagv = B.get("sleeve_sag", 0.030)
            dO, dI = float(np.clip(-nU[1], 0, 1)), float(np.clip(nU[1], 0, 1))     # mép ngoài / mép trong quay xuống đất bao nhiêu
            outer_u = S2[None, :] + uU[None, :] * (lU * s)[:, None] \
                + nU[None, :] * (rU(s) + 0.016 * bump(s, 0.3) + sagv * dO * np.sin(math.pi * (s / 0.80) ** 0.9))[:, None]
            t = np.linspace(0.22, 1.0, 9)
            outer_f = E2[None, :] + uF[None, :] * (lF * t)[:, None] + nF[None, :] * (rF(t) + 0.020 * bump(t - 0.1, 0.25))[:, None]
            tip = E2 + bis * r1 * min(1.0 / cb, 1.5) * B.get("elbow_tip", 0.90)
            pa, pb = outer_u[-1], outer_f[0]
            c1, c2 = pa + (tip - pa) * 0.80, pb + (tip - pb) * 0.80
            q = np.linspace(0, 1, 12)[1:-1, None]
            corner = (1 - q) ** 3 * pa + 3 * (1 - q) ** 2 * q * c1 + 3 * (1 - q) * q * q * c2 + q ** 3 * pb
            # mép trong
            sag = sagv * dI + 0.006
            if bent:
                dC = r1 * math.sqrt(max(1 - cb * cb, 0.0)) / cb          # từ khuỷu tới chân điểm gập, dọc mỗi khúc
                C = E2 - bis * r1 / cb
                xs = np.linspace(0.0, 1.0, 11)
                base = S2[None, :] + (C + nU * r1 - S2 - 0 * nU)[None, :] * xs[:, None]       # dọc trục bắp tay tới chân điểm gập
                rr = r0 + (r1 - r0) * xs
                inner_u = base - nU[None, :] * (rr + sag * np.sin(math.pi * xs ** 0.85))[:, None]
                inner_u[-1] = C
                qf = np.linspace(0.0, 1.0, 12)
                lenf = max(lF - dC, 0.05)
                fold = B.get("elbow_fold", 0.036) * np.clip((1 - cb) / 0.25, 0.3, 1.0)
                fl_ = B.get("elbow_fold_len", 0.17)
                e_ = fold * np.sin(math.pi * np.clip(qf / fl_, 0, 1)) ** 0.8 + B.get("fore_in2", 0.014) * bump((qf - fl_) / (1 - fl_), 0.35) * (qf > fl_)
                a["_crease"] = np.array([C - uU * 0.01, C + uU * r1 * 0.55 + nU * r1 * 0.10, C + uU * r1 * 0.95 + nU * r1 * 0.34])
                rin = r1 + (rc - r1) * qf
                inner_f = (C + nF * r1)[None, :] + uF[None, :] * (lenf * qf)[:, None] - nF[None, :] * (rin + e_)[:, None]
                inner_f[0] = C
            else:
                xs = np.linspace(0.0, 1.0, 11)
                inner_u = S2[None, :] + uU[None, :] * (lU * xs)[:, None] - nU[None, :] * (rU(xs) + sag * np.sin(math.pi * xs ** 0.85))[:, None]
                qf = np.linspace(0.0, 1.0, 10)[1:]
                inner_f = E2[None, :] + uF[None, :] * (lF * qf)[:, None] - nF[None, :] * (r1 + (rc - r1) * qf)[:, None]
            # đầu vai: nửa elip, kéo dài về phía cổ ở nửa trên khi mép ngoài của bắp tay quay lên trời
            up = abs(float(nU[1]))
            topn = nU if nU[1] > 0 else -nU                    # phía trên của bắp tay trên khung hình
            th_ = np.linspace(0, math.pi, 16)[1:-1]
            cn, cbk = -np.cos(th_), np.sin(th_)                # cn: -1 mép trong .. +1 mép ngoài; cbk: lùi về sau vai
            cap = S2[None, :] + nU[None, :] * (r0 * cn)[:, None] - uU[None, :] * (r0 * cbk)[:, None]
            ring_ = np.vstack([outer_u, corner, outer_f, inner_f[::-1], inner_u[::-1], cap])
            g = Polygon(ring_)
            g = g if g.is_valid else g.buffer(0)
            wy = float(np.clip((up - 0.2) / 0.4, 0, 1))
            wy = wy * wy * (3 - 2 * wy)
            if wy > 0.02 and a.get("top"):
                # DỐC VAI: bắp tay đưa ngang thì mép trên của tay áo nối thẳng lên chân cổ (cơ thang). Chỏm tròn quanh khớp vai
                # nhô lên một mình bên cạnh khăn đọc thành quả cầu khớp búp bê.
                Nk = Xb(np.array([a["side"] * B.get("yoke_x", 0.17), B["neck_base"][1] + B.get("yoke_y", 0.0), 0.0]))[:2]
                T_ = S2 + uU * lU * 0.10 + topn * rU(0.10)
                T2 = S2 + uU * lU * 0.22 + topn * rU(0.22)
                Nw = T_ + (Nk - T_) * wy
                yoke = so.poly(np.array([T2, T_, Nw, Nw + (S2 - Nw) * 0.9, S2]))
                g = unary_union([g, yoke]).buffer(0.012).buffer(-0.012)
            if g.geom_type != "Polygon":
                g = max(so.polys(g, 1e-6), key=lambda x: x.area)
            a["_sl"] = so.soften(g, 0.004)
            return a["_sl"]

        def arm_seg(a, which):
            """(hình, bóng, màu) của khúc tay. Tay áo: mép ngoài phình ở bắp vai và ngay dưới khuỷu, mép trong võng thấp hơn."""
            o = arm_out(a)
            whole = sleeve(a) if B.get("sleeve2") else None
            if whole is not None:
                # mỗi khúc là nửa của CÙNG một ống tay (cắt theo phân giác ở khuỷu, thêm một đầu tròn quanh khuỷu để khi hai
                # khúc nằm ở hai lớp khác nhau mép cắt không lộ thành một đường thẳng); gộp hai nửa lại đúng bằng cả ống tay
                part = unary_union([elbow_half(a, which), Point(a["E"][:2]).buffer(r1 * 1.02)])
                if which == "upper":
                    dk = so.tube_dark(a["S"], a["E"], r0, r1, L, taper=(0.45, 0.32))
                else:
                    dk = so.tube_dark(a["E"], a["W"], r1, r2 * B.get("cuff_wide", 1.15), L, taper=(0.32, 0.40))
                return whole.intersection(part), dk.intersection(elbow_half(a, which)), "coat"
            # dải bóng dọc tay áo: thuôn về không ở vai, ở cổ tay và cả ở khuỷu (hai khúc quay hướng khác nhau nên bề rộng dải
            # bóng không khớp nhau ở khuỷu; cắt ngang ở đó thì thành một miếng chữ nhật)
            ep = B.get("elbow_point", 0.0)
            if which == "upper":
                g = so.limb2(a["S"], a["E"], r0, r1, o, bo=(0.034, 0.24), bi=(0.020, 0.62))
                if ep:
                    # Khuỷu là chỗ ĐỔI KHỐI chứ không phải ống uốn cong: tay gập thì mỏm khuỷu đội vải thành một góc ở mặt
                    # ngoài (hai chỏm tròn của hai khúc ống gộp lại chỉ cho một khuỷu tròn như ống nước).
                    E2, S2, W2 = a["E"][:2], a["S"][:2], a["W"][:2]
                    uS = (S2 - E2) / max(np.linalg.norm(S2 - E2), 1e-6)
                    uW = (W2 - E2) / max(np.linalg.norm(W2 - E2), 1e-6)
                    bend = float(np.clip((1 + uS @ uW) / 1.2, 0, 1))
                    if bend > 0.12 and B.get("elbow_mitre"):
                        # Hai mép ngoài của hai khúc ống kéo dài gặp nhau ở một GÓC cách khuỷu r/cos(nửa góc gập); hai chỏm tròn
                        # gộp lại thì bo mất góc đó (khuỷu ống nước), còn cái nêm cũ ngắn hơn góc ghép nên chỉ thành một cục u.
                        nU = np.array([-uS[1], uS[0]]); nU = nU if nU @ o > 0 else -nU
                        nF = np.array([-uW[1], uW[0]]); nF = nF if nF @ o > 0 else -nF
                        bis = (nU + nF) / max(np.linalg.norm(nU + nF), 1e-6)
                        reach = min(1.0 / max(bis @ nU, 0.55), 1.55) * B["elbow_mitre"]
                        tip = E2 + bis * r1 * reach
                        wedge = so.poly(np.array([E2 - bis * r1 * 0.3, E2 + nU * r1 + uS * r1 * 0.15, tip, E2 + nF * r1 + uW * r1 * 0.15]))
                        rd_ = B.get("elbow_round", 0.010)      # khuỷu là một KHỐI có góc được bo, không phải nếp gấp giấy nhọn
                        g = unary_union([g, wedge.buffer(-rd_).buffer(rd_, 8)])
                    elif bend > 0.12:
                        tip = E2 + o * r1 * (1.0 + ep * min(bend * 1.6, 1.0))
                        wedge = so.poly(np.array([tip, E2 + uS * r1 * 1.25 + o * r1 * 0.80, E2 - o * r1 * 0.2,
                                                  E2 + uW * r1 * 1.25 + o * r1 * 0.80]))
                        g = unary_union([g, wedge.buffer(-0.022).buffer(0.022, 8)])      # góc khuỷu bo nhẹ, không nhọn như gai
                dk = so.tube_dark(a["S"], a["E"], r0, r1, L, taper=(0.45, 0.32))
                return g, dk.intersection(elbow_half(a, "upper")), "coat"
            g = so.limb2(a["E"], a["W"], r1, r2, o, bo=(0.046, 0.20) if ep else (0.032, 0.18),
                         bi=(B.get("fore_in", 0.016), 0.34 if "fore_in" in B else 0.40))
            dk = so.tube_dark(a["E"], a["W"], r1, r2, L, taper=(0.32, 0.40))
            return g, dk.intersection(elbow_half(a, "fore")), "coat"

        def arm_folds(a, g, upper, fore):
            """Nếp tay áo: chữ Y toả từ nếp gấp trong khuỷu (vải bị dồn), nếp kéo ở mặt ngoài khuỷu, đường ráp tay ở vai."""
            if a.get("_crease") is not None and upper and fore:
                # mép trong của bắp tay chạy tiếp VÀO trong ống tay ở chỗ gập: nếp phồng của cẳng tay chồng lên bắp tay
                art.line(_spline(a["_crease"], 10), lw=LW["form"], taper=(0.1, 0.9), clip=g.buffer(0.002), zone=(0.2, 0.3))
            o = arm_out(a)
            E, S, W = a["E"][:2], a["S"][:2], a["W"][:2]
            uS, uW = (S - E) / max(np.linalg.norm(S - E), 1e-6), (W - E) / max(np.linalg.norm(W - E), 1e-6)
            bend = float(np.clip((1 + uS @ uW) / 1.2, 0, 1))            # 0 = tay duỗi thẳng, 1 = gập mạnh
            if bend > 0.08 and B.get("fold_film"):
                # Nếp DỒN ở mặt trong khuỷu: vài nếp dài ngắn khác nhau cùng toả từ điểm gập, mỗi nếp cong, đậm ở gốc rồi tắt;
                # bóng là một lưỡi liềm mảnh nằm dọc nếp dài nhất. (Một tứ giác bóng + chữ Y giống hệt nhau ở mọi khuỷu là ký hiệu.)
                ray = LineString([E, E - o * 0.6]).intersection(g.buffer(0.001))
                far = max((np.asarray(c_) for q_ in getattr(ray, "geoms", [ray]) if not q_.is_empty for c_ in q_.coords),
                          key=lambda c_: np.linalg.norm(c_ - E), default=E - o * r1 * 0.8)
                C = E - o * min(max(np.linalg.norm(far - E) - 0.012, r1 * 0.6), r1 * 1.6)      # sát mép trong của khuỷu
                clip = g.buffer(-0.006)
                k = 0.55 + 0.6 * bend
                tt = np.linspace(0, 1, 7)[:, None]

                def crv(d, ln, sag):
                    d = d / max(np.linalg.norm(d), 1e-6)
                    nn = np.array([-d[1], d[0]])
                    nn = nn if nn @ o > 0 else -nn
                    return C[None, :] + d[None, :] * ln * k * tt + nn[None, :] * sag * ln * k * np.sin(tt * math.pi)

                if upper:
                    # các nếp cùng toả từ điểm gập như nan quạt, không nếp nào cắt nếp nào; mặt ngoài khuỷu (vải căng) để trơn
                    f1 = crv(uS * 0.90 + o * 0.45, 0.25, 0.10)
                    art.line(f1, lw=0.75, taper=(1.0, 0.08), clip=clip, zone=(0.1, 0.5))
                    art.line(crv(uS * 1.0 + o * 0.16, 0.14, 0.06), lw=0.5, taper=(0.9, 0.1), clip=clip, zone=(0.1, 0.5))
                    lens = so.poly(np.vstack([f1, (f1 - o[None, :] * 0.016 * np.sin(tt * math.pi) ** 0.8)[::-1]]))
                    art.shade(lens, "coat", within=g)
                if fore:
                    f2 = crv(uW * 0.88 + o * 0.52, 0.17, -0.10)
                    art.line(f2, lw=0.7, taper=(1.0, 0.08), clip=clip, zone=(0.1, 0.5))
                    art.line(crv(uW * 1.0 + o * 0.18, 0.09, -0.06), lw=0.45, taper=(0.9, 0.1), clip=clip, zone=(0.1, 0.5))
                if upper and fore:
                    art.line(crv((uS + uW) * 0.5 + o * 1.0, 0.09, 0.0), lw=0.5, taper=(0.9, 0.1), clip=clip, zone=(0.1, 0.5))
            elif bend > 0.08:
                C = E - o * r1 * 0.88
                clip = g.buffer(-0.006)
                if fore:
                    d1 = uW * 0.9 + o * 0.55
                    art.line(np.array([C, C + d1 * 0.09 * (0.5 + bend), C + (d1 + o * 0.25) * 0.17 * (0.5 + bend)]),
                             lw=0.55, taper=(0.9, 0.15), clip=clip, zone=(0.1, 0.5))
                if upper:
                    d2 = uS * 0.9 + o * 0.50
                    art.line(np.array([C, C + d2 * 0.10 * (0.5 + bend), C + (d2 + o * 0.30) * 0.20 * (0.5 + bend)]),
                             lw=0.55, taper=(0.9, 0.15), clip=clip, zone=(0.1, 0.5))
                    d3 = uS * 1.0 + o * 0.12
                    C3 = C + uS * 0.07
                    art.line(np.array([C3, C3 + d3 * 0.07, C3 + (d3 + o * 0.10) * 0.13]), lw=LW["detail"], taper=(0.8, 0.15), clip=clip, zone=(0.1, 0.5))
                if upper and fore:                               # mảng bóng nhỏ trong nếp gấp
                    art.shade(so.poly(np.array([C - o * 0.03, C + (uW * 0.9 + o * 0.55) * 0.11 * (0.5 + bend),
                                                C + o * 0.035, C + (uS * 0.9 + o * 0.5) * 0.12 * (0.5 + bend)])), "coat", within=g)
                if fore:                                         # nếp kéo căng ở mặt ngoài khuỷu
                    O = E + o * r1 * 0.55
                    art.line(np.array([O + uW * 0.02, O + uW * 0.08 - o * 0.035, O + uW * 0.15 - o * 0.10]), lw=LW["detail"],
                             taper=(0.15, 0.15), clip=clip, zone=(0.30, 0.45))
            if fore:                                             # tay áo dồn lại trên cổ găng: một nét ngắn cong ngang ống tay
                q0 = W + (E - W) / max(np.linalg.norm(E - W), 1e-6) * 0.15
                art.line(np.array([q0 - o * r2 * 0.95, q0 - o * r2 * 0.45 - uW * 0.018, q0 + o * r2 * 0.05]), lw=LW["detail"],
                         taper=(0.7, 0.15), clip=g.buffer(-0.004), zone=(0.1, 0.5))
            if upper:                                            # đường ráp tay áo: cung ôm đầu vai
                ax = -uS
                nrm = np.array([-ax[1], ax[0]])
                tt = np.linspace(-1, 1, 9)
                seam = S[None, :] + ax[None, :] * (r0 * 0.55 + r0 * 0.38 * (1 - tt ** 2))[:, None] + nrm[None, :] * (tt * r0 * 1.25)[:, None]
                if B.get("shoulder_join"):
                    # Đường ráp là đường GIAO của hai khối: đậm ở đầu nách (chỗ viền tay tách khỏi thân, một ngã ba chữ T) rồi
                    # mờ dần lên đỉnh vai, chỉ vẽ khoảng hai phần ba; vẽ kín cả cung thì lại thành một vòng tròn ở vai.
                    seam = seam if seam[0, 1] < seam[-1, 1] else seam[::-1]
                    if a.get("top") and B.get("top_seam"):
                        # Tay giơ lên: khăn che mất khớp vai nên ống tay đọc như mọc từ cổ và bắp tay dài quá cỡ. Đường ráp vai
                        # vẽ trọn cung, nét đậm: mắt thấy tay BẮT ĐẦU ở đầu vai.
                        art.line(seam, lw=0.95, taper=(0.25, 0.45), clip=g.buffer(-0.004), zone=(0.30, 0.45))
                    else:
                        art.line(seam[:7], lw=0.7, taper=(0.1, 0.95), clip=g.buffer(-0.004), zone=(0.30, 0.45))
                else:
                    art.line(seam, lw=LW["detail"], taper=(0.3, 0.3), clip=g.buffer(-0.004), zone=(0.30, 0.45))

        def hand(a):
            d = a["hd"]
            W = a["W"]
            fa = a["W"] - a["E"]
            fa = fa / max(np.linalg.norm(fa), 1e-9)
            c0, c1 = W - fa * 0.07, W + fa * 0.0
            cuff = so.capsule2(c0, c1, r2 + 0.016, r2 + 0.016)
            # lông cổ tay: đường bao là các túm lông không đều (hàm của góc quanh cổ tay, nên đi theo tay chứ không nhấp nháy)
            cc = (c0 + c1)[:2] / 2
            ring_ = so.ring(cuff, 0.010)
            ang = np.arctan2(ring_[:, 1] - cc[1], ring_[:, 0] - cc[0]) - math.atan2(fa[1], fa[0])
            bump = 0.011 * np.maximum(np.sin(ang * 7 + 0.6), -0.2) + 0.007 * np.sin(ang * 13 + 1.9)
            rad = ring_ - cc
            rad = rad / np.maximum(np.linalg.norm(rad, axis=1, keepdims=True), 1e-9)
            cuff = so.poly(ring_ + rad * bump[:, None]).buffer(0)
            art.fill(cuff, "trim", lw=0.8, lcol="trim_line")
            art.shade(so.tube_dark(c0, c1, r2 + 0.016, r2 + 0.016, L), "trim", within=cuff)
            side2 = np.array([-fa[1], fa[0]])
            for q, ln in ((-0.45, 0.030), (0.05, 0.036), (0.50, 0.028)):        # vài sợi lông trong lòng viền
                b0_ = cc + side2 * q * (r2 + 0.016) + fa[:2] * 0.012
                art.line(np.array([b0_, b0_ - fa[:2] * ln + side2 * 0.008]), lw=0.36, col="trim_line", taper=(0.3, 0.2),
                         clip=cuff.buffer(-0.006), zone=(0.3, 0.5))
            hr = B["hand"]["r"]
            # găng: khối ê-líp dài theo hướng bàn tay
            up = np.cross(d, [0, 0, 1.0])
            up = up / max(np.linalg.norm(up), 1e-6)
            fw = np.cross(up, d)
            R = np.stack([up, d, fw], axis=1)
            # găng dựng theo cấu trúc bàn tay: hộp lòng bàn tay -> khối bốn ngón (hàng khớp ở giữa bàn tay, hơi cụp, đầu tù)
            # + ngón cái là một ống thuôn mọc từ giữa mép lòng bàn tay, chếch khỏi trục bàn tay
            M = B.get("mitt", dict(len=0.54, hw=0.142, ht=0.074, curl=18.0))
            sd = 1.0 if a["side"] > 0 else -1.0
            if a.get("palm", 0.0) > 0.5:                   # lòng bàn tay quay về máy quay: ngón cái về phía thân, ngón cụp về máy
                sd, fw = -sd, -fw
            # thân găng: hẹp ở cổ tay, rộng nhất ở hàng khớp, đầu găng là một vòm tròn (nhiều lát để đường bao không gãy góc)
            prof = [(-0.05, 0.60, 0.66), (0.0, 0.80, 0.84), (0.10, 0.93, 0.97), (0.24, 1.0, 1.0), (0.40, 0.98, 0.90)]
            for u_ in np.linspace(0, 1, 9)[1:]:
                k_ = max((1 - u_ ** 2.2) ** 0.5, 0.05)
                prof.append((0.40 + 0.245 * u_, 0.98 * k_, 0.90 * k_))
            prof = np.array(prof)
            ang = np.linspace(0, 2 * math.pi, 36, endpoint=False)
            sup = lambda v: np.sign(v) * np.abs(v) ** 0.86           # tiết diện gần ê-líp: găng len mềm, không phải hộp
            grid = np.empty((len(prof), 36, 3))
            cr = math.radians(M.get("curl", 18.0))
            for i_, (s_, kw, kt) in enumerate(prof):
                along = s_ / 0.645 * M["len"]
                k0 = 0.27 / 0.645 * M["len"]
                ax_, off_ = d, np.zeros(3)
                if along > k0:                                 # bốn ngón cụp về phía lòng bàn tay quanh hàng khớp
                    ax_ = d * math.cos(cr) - fw * math.sin(cr)
                    cen = W + d * k0 + ax_ * (along - k0)
                else:
                    cen = W + d * along
                thick = np.cross(up, ax_)
                grid[i_] = cen[None, :] + np.outer(sup(np.sin(ang)) * M["hw"] * kw, up) + np.outer(sup(np.cos(ang)) * M["ht"] * kt, thick)
            mit = so.Loft(grid)
            # ngón cái: một múi ngắn, mập, mọc từ mép lòng bàn tay gần cổ tay và chếch nhẹ khỏi thân găng; dài quá thì đọc
            # thành ngón tay đang chỉ
            t0 = W + d * (0.11 / 0.645 * M["len"]) + up * sd * M["hw"] * 0.74
            tdir = d * math.cos(math.radians(30)) + up * sd * math.sin(math.radians(30)) - fw * 0.25
            tdir = tdir / np.linalg.norm(tdir)
            t1 = t0 + tdir * 0.135
            thumb_p = so.capsule2(t0, t1, 0.066, 0.052)
            m = unary_union([mit.outline(), thumb_p])
            m = so.soften(m.buffer(0.03, join_style=1).buffer(-0.03, join_style=1), 0.012)   # màng da giữa ngón cái và thân găng
            art.fill(m, "mitt")
            # mảng bóng rời nhỏ giữa mặt găng (khối ngón cụp tự che một đốm) đọc thành vết bẩn: chỉ giữ mảng bóng lớn
            if M.get("plain"):
                # găng trơn: bóng khối là một vành lưỡi liềm ở phía xa nguồn sáng (khối ngón cụp tự che thành một mảng sẫm rời
                # giữa mặt găng, đọc như vết bẩn)
                l2 = L[:2] / max(np.linalg.norm(L[:2]), 1e-6)
                art.shade(so.smooth(m.difference(affinity.translate(m, l2[0] * 0.045, l2[1] * 0.045)), 0.008), "mitt", within=m)
            else:
                art.shade(so.smooth(mit.dark(L, 0.0), 0.03), "mitt", within=m)
            # găng len: đường tách ngón cái, gân cổ găng, vài hàng gân len ngắn trên mu găng
            tp = thumb_p
            for ln in so.lines(tp.exterior.intersection(mit.outline().buffer(-0.006)), 0.03):
                art.line(np.asarray(ln.coords), lw=LW["detail"], taper=(0.3, 0.3), zone=(0.3, 0.3))
            d2, u2 = d[:2], up[:2]
            # găng liền ngón không có vạch chia ngón: bốn vạch dọc với một vạch ngang đọc thành cái lược
            for q in (() if M.get("plain") else (-0.5, -0.17, 0.17, 0.5)):                 # gân len ở mu găng: mấy nét ngắn chạy dọc theo các ngón
                a0 = (W + d * (M["len"] * (0.40 + 0.06 * abs(q))))[:2] + u2 * q * M["hw"]
                art.line(np.array([a0, a0 + d2 * M["len"] * 0.26]), lw=0.36, col="mitt_rib", taper=(0.2, 0.2), clip=m.buffer(-0.012),
                         zone=(0.3, 0.3))
            kn = np.array([(W + d * (M["len"] * 0.42) + up * q * M["hw"])[:2] for q in (-0.62, 0.0, 0.62)])     # nếp ở hàng khớp
            if not M.get("plain"):
              art.line(kn + d2 * np.array([0.0, 0.012, 0.0])[:, None], lw=0.36, col="mitt_rib", taper=(0.2, 0.2), clip=m.buffer(-0.012))

        def arm_parts(front):
            """front = False (sau thân), True (trước thân), "top" (tay giơ lên: vẽ sau khăn và đầu, trước các lọn tóc trước)."""
            for a in sorted(arms, key=lambda a: a["S"][2]):
                top = front == "top"
                if a.get("top") != top:
                    continue
                fr = True if top else front
                zu = (a["S"][2] + a["E"][2]) / 2 - zaxis(4.0)
                zf = (a["E"][2] + a["W"][2]) / 2 - zaxis(3.3)
                fu, ff = zu > 0.0, zf > 0.0
                # Cẳng tay vắt từ sau thân ra trước thân (tay bên xa khi hai tay chắp sau lưng và thân xoay ngang): không xếp cả
                # khúc theo điểm giữa (cả cẳng tay lẫn bàn tay nhảy ra sau thân trong MỘT khung), mà cắt tại chỗ nó đi qua mặt
                # phẳng trục thân: phần gần cổ tay còn ở trước thân thì vẫn vẽ trước, và ngắn dần theo góc xoay.
                zE, zW = a["E"][2] - zaxis(3.3), a["W"][2] - zaxis(3.3)
                cut = None
                if zE < 0.0 < zW:
                    d2 = a["W"][:2] - a["E"][:2]
                    if np.linalg.norm(d2) > 0.03:
                        d2 = d2 / np.linalg.norm(d2)
                        P = a["E"][:2] + (a["W"][:2] - a["E"][:2]) * (zE / (zE - zW))
                        n2 = np.array([-d2[1], d2[0]])
                        cut = so.poly(np.array([P - n2 * 3, P + n2 * 3, P + n2 * 3 + d2 * 3, P - n2 * 3 + d2 * 3]))
                        cut_edge = LineString([P - n2 * 3, P + n2 * 3]).buffer(0.014)
                hand_front = zW > 0.0 if (cut is not None or zE >= 0.0) else ff
                if top:
                    fu = ff = hand_front = True
                    cut = None
                segs = []
                if fu == fr:
                    segs.append(arm_seg(a, "upper"))
                thru = None
                if cut is None:
                    if ff == fr:
                        segs.append(arm_seg(a, "fore"))
                    elif fr and fu and B.get("elbow_through"):
                        # Bắp tay ở trước thân, cẳng tay vòng ra sau lưng: vẽ hai lớp riêng thì bắp tay kết bằng một đầu tròn
                        # có viền kín đè lên cẳng tay (hai khúc xúc xích). Phần cẳng tay còn ló ra NGOÀI thân nhập vào cùng một
                        # hình với bắp tay: một ống tay liền qua khuỷu, mất sau mép thân.
                        g_, dk_, c_ = arm_seg(a, "fore")
                        vis = g_.difference(torso.buffer(0.004))
                        if not vis.is_empty:
                            segs.append((vis, dk_.intersection(vis), c_))
                            thru = torso.boundary.buffer(0.014).intersection(g_.buffer(0.03))
                else:
                    g_, dk_, c_ = arm_seg(a, "fore")
                    segs.append((g_.intersection(cut), dk_.intersection(cut), c_) if fr else (g_, dk_, c_))
                segs = [x for x in segs if not x[0].is_empty]
                if not segs:
                    if hand_front == fr:
                        hand(a)
                    continue
                g = so.soften(unary_union([x[0] for x in segs]), 0.004)
                join = None
                if B.get("shoulder_join") and fr and fu == fr:
                    # Vai liền với thân: chỏm tròn của bắp tay nằm TRONG thân áo không viền (viền kín chỏm đọc thành khớp búp
                    # bê); chỉ còn đường ráp tay áo. Tay giơ lên vẽ trên khăn: phần gốc tay dưới vòng khăn bị khăn che.
                    root = Point(a["S"][:2]).buffer(r0 * 2.0)
                    hide = [torso.buffer(-0.010).intersection(root)]
                    if thru is not None:
                        hide.append(thru)
                    if top and B.get("armpit_line"):
                        # Tay giơ lên: mép DƯỚI của bắp tay còn chạy một đoạn vào trong thân (nếp nách). Giấu cả đoạn đó thì
                        # mảng bóng sườn áo ngay dưới tay thành một khối có góc vuông không rõ của vật nào.
                        ux_ = (a["E"][:2] - a["S"][:2]) / max(np.linalg.norm(a["E"][:2] - a["S"][:2]), 1e-6)
                        nu_ = np.array([-ux_[1], ux_[0]])
                        nu_ = nu_ if nu_[1] > 0 else -nu_
                        b0_ = a["S"][:2] - nu_ * r0 * 0.3
                        upper_half = so.poly(np.array([b0_ - ux_ * 3, b0_ + ux_ * 3, b0_ + ux_ * 3 + nu_ * 3, b0_ - ux_ * 3 + nu_ * 3]))
                        hide[0] = unary_union([hide[0].intersection(upper_half), torso.buffer(-0.13).intersection(root)])
                    if top:                             # vòng khăn che gốc tay; đầu khăn rủ trước ngực nằm TRƯỚC cả cánh tay
                        over = unary_union([scarf.intersection(root.buffer(0.2))] + [t for t in drawn.get("tails", []) if t is not None])
                        g = so.soften(g.difference(over), 0.002)
                        hide.append(over.buffer(0.006))
                    join = unary_union(hide).buffer(0.004)
                    # gốc tay nằm trên thân áo nhận tông của thân áo ở đó (sáng hay bóng), tới đường ráp tay: không còn một
                    # chỏm tròn sáng nổi trên mảng bóng của thân
                    uax = (a["E"][:2] - a["S"][:2]) / max(np.linalg.norm(a["E"][:2] - a["S"][:2]), 1e-6)
                    nax = np.array([-uax[1], uax[0]])
                    c0 = a["S"][:2] + uax * r0 * 0.55
                    seam_half = so.poly(np.array([c0 - nax * 3, c0 + nax * 3, c0 + nax * 3 - uax * 3, c0 - nax * 3 - uax * 3]))
                    join_dark = drawn.get("torso_under")
                    join_dark = None if join_dark is None else join_dark.intersection(seam_half).intersection(torso)
                    if top and B.get("no_root_disc"):
                        # Tay giơ lên: bóng khăn cắt thẳng tại đường ráp vai thành một NỬA ĐĨA sẫm ở nách, đọc như khớp quay
                        # của con rối. Bóng khăn đổ lên tay do khâu hoàn thiện lo (theo hình khăn), ở đây không tô.
                        join_dark = None
                if fr:                                  # bóng tay đổ lên thân áo: tách tay khỏi thân cùng màu
                    off = cast2 * 0.075
                    cast_ = affinity.translate(g, off[0], off[1]).intersection(torso).difference(g)
                    art.shade(cast_, "coat", within=torso)
                    art.shade(affinity.translate(g, off[0] * 0.35, off[1] * 0.35).intersection(cast_), "coat", within=torso, tone="sh2")
                if fr and cut is not None:              # mép cắt không phải mép tay áo: không viền
                    art.fill(g, "coat", line=False)
                    for gp in so.polys(g, 1e-5):
                        for ln in so.lines(gp.exterior.difference(cut_edge), 0.02):
                            art.line(np.asarray(ln.coords), lw=1.05, taper=(0.12, 0.12))
                elif join is not None and not join.is_empty:
                    art.fill(g, "coat", line=False)
                    for gp in so.polys(g, 1e-5):
                        for ln in so.lines(gp.exterior.difference(join), 0.02):
                            art.line(np.asarray(ln.coords), lw=1.05, taper=(0.25, 0.25))
                else:
                    art.fill(g, "coat", lw=1.05)
                art.shade(unary_union([x[1] for x in segs]), "coat", within=g)
                if join is not None and join_dark is not None and not join_dark.is_empty:
                    art.shade(join_dark, "coat", within=g)
                arm_folds(a, g, fu == fr, ff == fr if cut is None else fr)
                if hand_front == fr:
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
                        parts = []
                        reach = float(np.linalg.norm(np.diff(P2(sp)[:m + 5], axis=0), axis=1).sum())      # tới đốt m + 4 thì lọn không thể xa đầu hơn chừng này
                        for i1 in range(1, m + 5):           # lọn rời dần khỏi mảng tóc trên đầu: nới từng đốt một, không thành bậc
                            grow = 0.004 + reach * float(np.clip((i1 - (m - 7)) / 11.0, 0, 1)) ** 2.6
                            parts.append(ribbon(sp[max(i1 - 2, 0):i1 + 1], w[max(i1 - 2, 0):i1 + 1])[0].intersection(capC.buffer(grow)))
                        parts.append(ribbon(sp[m + 3:], w[m + 3:])[0])
                        g = unary_union(parts).buffer(0.014).buffer(-0.014)
                        ups.append(ribbon(sp[:17], w[:17])[0].intersection(g))
                    else:                                # lọn mọc sau đầu: phần gốc cũng nối liền vào mảng tóc trên đầu
                        backs.append(ribbon(sp[:12], w[:12])[0])
                    geo[name].append((kind, l, sp, g, left, right))
        cover = unary_union([x[3] for x in geo["C"] if x[3] is not None]) if geo["C"] else None

        drawn = {"hair": Polygon(), "over": Polygon(), "neck_top": Polygon()}
        form_zone = None
        if H.hair.get("form_shadow") is not None:
            shl_ = H.cap_loft.moved(Xh)
            ob_ = shl_.outline().bounds
            yb_ = ob_[1] + 0.42 * (ob_[3] - ob_[1])
            form_zone = unary_union([so.close(shl_.dark(L, k=H.hair["form_shadow"]), 0.03).buffer(0.05),
                                     so.poly(np.array([(ob_[0] - 3, yb_), (ob_[2] + 3, yb_), (ob_[2] + 3, yb_ - 6), (ob_[0] - 3, yb_ - 6)]))])

        def draw_slot(name):
            hide = drawn.get("under_arm") if name == "A" else None
            if name in ("A", "B") and drawn.get("far_out") is not None:
                hide = drawn["far_out"] if hide is None else unary_union([hide, drawn["far_out"]])
                if name == "A" and drawn.get("far_up") is not None:      # chỉ tóc SAU LƯNG: lọn tóc bên rủ trước vai vẫn nguyên
                    hide = unary_union([hide, drawn["far_up"]])
            if hide is not None:
                # Ngọn tóc sau ló ra ở khe giữa thân và mép dưới bắp tay đang giơ đọc thành một túm lông nách: giấu phần tóc
                # nằm ngay dưới bắp tay đó.
                geo[name] = [x if x[0] == "tail" else (x[0], x[1], x[2], x[3].difference(hide), x[4], x[5]) for x in geo[name]]
            tails = [x for x in geo[name] if x[0] == "tail"]
            forks = {}
            for kind, l, sp, g, left, right in geo[name]:
                if kind != "tail" and l["kind"] == "back":
                    forks[id(l)] = lock_children(sp, l, self.locks.index(l))
            mass = [x[3] for x in geo[name] if x[0] != "tail"] + [k[0] for f in forks.values() for k in f[0]]
            if mass and name in ("B", "C"):
                # bóng của mảng tóc đổ lên áo và khăn: tóc là lớp nằm trên, phải tách khỏi vải bên dưới
                U = unary_union(mass).buffer(0.0)
                off = cast2 * 0.055
                cast_ = affinity.translate(U, off[0], off[1]).difference(U).difference(drawn["hair"]).difference(drawn["over"])
                if H.hair.get("form_shadow"):             # bóng tóc đổ theo KHỐI lượn của mảng tóc, không theo từng ngọn nhọn
                    cast_ = cast_.buffer(-0.014).buffer(0.014)
                art.shade(cast_.intersection(torso).difference(scarf), "coat", within=torso)
                art.shade(cast_.intersection(scarf), "scarf", within=scarf)
            for f in forks.values():                         # lớp tóc trong: sẫm, lộ ra ở khe giữa các lọn và các ngọn
                # lớp tóc trong không được ló ra trên phần cổ sát dưới hàm: ở đó lọn mẹ còn ôm đầu (bị cắt theo vỏ tóc) nên
                # không che được nó, thành một đốm sẫm cạnh góc hàm
                gu = f[1].difference(drawn["over"]).difference(drawn["neck_top"])
                gu = gu.difference(hide) if hide is not None else gu
                art.fill(gu, "hair", line=False)
                art.shade(gu, "hair", within=gu)
                if not H.hair.get("form_shadow"):         # lớp trong chỉ là tông bóng của tóc: nêm gần đen là tông tối nhất cả hình
                    art.shade(gu, "hair", within=gu, tone="sh2")
            for i, (kind, l, sp, g, left, right) in enumerate(geo[name]):
                if kind == "tail":
                    g = self._tail(art, sp, l, L, st.get("t", 0.0), self.tails.index(l))
                    drawn.setdefault("tails", []).append(g)
                    kspec = B.get("scarf_knot")           # nút khăn riêng của trang phục: ở gốc đuôi khăn số kspec["tail"]
                    if kspec and kspec.get("kind") == "wrap":
                        if l is self.tails[kspec["tail"]]:
                            # Không có cục nút: vòng khăn quấn ĐÈ lên gốc đầu khăn, nên đầu khăn chui ra từ dưới một nếp chéo
                            # của vòng khăn. Vẽ lại phần vòng khăn phía trên nếp (che gốc dải), nét nếp và bóng nếp đổ lên dải.
                            K = Xc(kspec["at"])[:2]
                            u = (sp[3] - sp[0])[:2]
                            u = u / max(np.linalg.norm(u), 1e-6)
                            nn = np.array([-u[1], u[0]])
                            ang = math.radians(kspec.get("tilt", 16.0))
                            d = nn * math.cos(ang) + u * math.sin(ang)
                            dn = np.array([d[1], -d[0]])
                            dn = dn if dn @ u > 0 else -dn                      # phía xuôi theo đầu khăn
                            half = so.poly(np.array([K - d * 2, K + d * 2, K + d * 2 - dn * 2, K - d * 2 - dn * 2]))
                            band = g.buffer(0.03)
                            cover = scarf.intersection(band).intersection(half)
                            if not cover.is_empty and cover.area > 1e-4:
                                art.fill(cover, "scarf", line=False)
                                if drawn.get("scarf_dark") is not None:
                                    art.shade(drawn["scarf_dark"].intersection(cover), "scarf", within=cover)
                                edge = LineString([K - d * 2, K + d * 2]).intersection(scarf.intersection(g.buffer(0.07)))
                                for ln in so.lines(edge, 0.03):
                                    art.line(np.asarray(ln.coords), lw=0.9, taper=(0.55, 0.55))
                                art.shade(so.poly(np.array([K - d * 2, K + d * 2, K + d * 2 + dn * 0.04, K - d * 2 + dn * 0.04]))
                                          .intersection(g), "scarf", within=g)
                                c2 = K - dn * 0.06 + d * 0.02          # một nếp nhỏ song song trên vòng khăn
                                art.line(np.array([c2 - d * 0.10, c2 - dn * 0.012, c2 + d * 0.11]), col="scarf_trace", lw=LW["detail"] * 1.15,
                                         taper=(0.3, 0.3), clip=scarf.buffer(-0.01))
                    elif (l is self.tails[kspec["tail"]]) if kspec else (name == "B" and l is tails[-1][1]):
                        kn = so.ellipsoid(tuple(kspec["at"]) if kspec else (0.0, 4.735, -0.345),
                                          tuple(kspec["r"]) if kspec else (0.15, 0.13, 0.10), ny=18, n=36).moved(Xc)
                        kp = so.soften(kn.outline(), 0.004)
                        band_ = bool(kspec and kspec.get("shape") == "band")
                        if band_:
                            # Nút khăn là một VÒNG DẢI quấn ngang qua bó khăn: hình chữ nhật bo tròn hơi nghiêng, không phải
                            # cái đĩa tròn (đĩa tròn có nếp toả tâm đọc thành cái khuy hay lát chanh).
                            Kc = Xc(kspec["at"])[:2]
                            ta_ = math.radians(kspec.get("tilt", -14.0))
                            ex_, ey_ = np.array([math.cos(ta_), math.sin(ta_)]), np.array([-math.sin(ta_), math.cos(ta_)])
                            tt_ = np.linspace(0, 2 * math.pi, 49)[:-1]
                            sx_ = np.sign(np.cos(tt_)) * np.abs(np.cos(tt_)) ** 0.55 * kspec["r"][0]
                            sy_ = np.sign(np.sin(tt_)) * np.abs(np.sin(tt_)) ** 0.62 * kspec["r"][1] * (1 + 0.10 * np.cos(tt_))
                            kp = so.soften(so.poly(Kc[None, :] + sx_[:, None] * ex_[None, :] + sy_[:, None] * ey_[None, :]), 0.004)
                        if kspec and kspec.get("cast"):     # nút khăn là một CỤC nổi: đổ bóng xuống dải khăn và vòng khăn bên dưới
                            art.shade(affinity.translate(kp, cast2[0] * 0.03, -0.035).difference(kp).intersection(unary_union([g, scarf])),
                                      "scarf", within=unary_union([g, scarf]))
                        art.fill(kp, "scarf", lw=0.9)
                        if band_:
                            art.shade(kp.difference(affinity.translate(kp, -cast2[0] * 0.022, 0.020)), "scarf", within=kp)
                            for q_, bow_ in ((0.42, 0.10), (-0.30, 0.16)):      # nếp chạy DỌC theo vòng dải (chiều quấn), hơi cong
                                xx_ = np.linspace(-0.82, 0.82, 9)
                                yy_ = q_ + bow_ * (1 - xx_ * xx_)
                                art.line(Kc[None, :] + (xx_ * kspec["r"][0])[:, None] * ex_[None, :] + (yy_ * kspec["r"][1])[:, None] * ey_[None, :],
                                         col="scarf_trace", lw=LW["detail"] * 1.15, taper=(0.35, 0.35), clip=kp.buffer(-0.006))
                        else:
                            art.shade(so.smooth(kn.dark(L, 0.0), 0.03), "scarf", within=kp)
                        if kspec and kspec.get("folds") and not band_:    # vải bị thắt: vài nếp ngắn toả ra từ chỗ siết ở giữa nút
                            c_ = np.asarray(kp.centroid.coords[0])
                            bx = kp.bounds
                            rw_, rh_ = (bx[2] - bx[0]) / 2, (bx[3] - bx[1]) / 2
                            for ang_, ln_ in ((70, 0.72), (118, 0.62), (-65, 0.70), (-115, 0.58), (15, 0.5)):
                                d_ = np.array([math.cos(math.radians(ang_)) * rw_, math.sin(math.radians(ang_)) * rh_])
                                art.line(np.array([c_ + d_ * 0.18, c_ + d_ * (0.18 + ln_) * 0.6 + (0.004, 0.0), c_ + d_ * ln_]), col="scarf_trace",
                                         lw=LW["detail"] * 1.15, taper=(0.25, 0.6), clip=kp.buffer(-0.006))
                    continue
                fz_ = None
                if form_zone is not None:
                    # BÓNG KHỐI của mái tóc. Tóc rủ là một bức vách đứng: lọn nào có pháp tuyến NGANG quay khỏi đèn thì ở trong
                    # bóng (xét theo pháp tuyến ở gốc thì lọn mọc trên đỉnh đầu luôn "sáng" dù rủ ở phía khuất). Phần lọn còn
                    # ôm sọ lấy ranh sáng-tối của chính khối đầu (một đường cong liền qua các lọn), phần đã rủ khỏi đầu thì cả lọn.
                    n3_ = np.array(H.shell_normal(l["y"], l["lon"]), float)
                    n3_[1] = 0.0
                    n3_ = n3_ / max(np.linalg.norm(n3_), 1e-6)
                    if name == "A" and l["kind"] == "back":
                        fz_ = True
                    elif float(Xh.dir(n3_) @ L) < H.hair["form_shadow"]:
                        fz_ = form_zone
                if id(l) in forks:                     # hai lọn con toả chữ V hai bên ngọn lọn mẹ
                    for gc, lf, rt, sgn in forks[id(l)][0]:
                        gc = gc.difference(drawn["over"])
                        gc = gc.difference(hide) if hide is not None else gc
                        art.fill(gc, "hair", line=False)
                        if fz_ is not None:
                            art.shade(gc if fz_ is True else gc.intersection(fz_), "hair")
                        dark = lf if (lf[len(lf) // 2] - rt[len(rt) // 2]) @ L[:2] < 0 else rt
                        lite = rt if dark is lf else lf
                        art.shade(so.poly(np.vstack([dark, (dark + (lite - dark) * 0.42)[::-1]])), "hair", within=gc)
                        # ngọn lọn mẹ nằm trên lọn con: đổ một dải bóng hẹp xuống lọn con
                        art.shade(affinity.translate(g, cast2[0] * 0.022, cast2[1] * 0.022).intersection(gc).difference(g), "hair",
                                  within=gc, tone="sh2")
                        clipc = gc.difference(g.buffer(-0.002)).buffer(0.004)
                        for edge in (lf, rt):
                            art.line(edge[3:], lw=LW["form"], col="line_hair", clip=clipc, taper=(0.3, 0.2), zone=(0.1, 0.2))
                if not drawn["hair"].is_empty:             # lọn nằm trên đổ bóng lên các lọn đã vẽ bên dưới
                    rmp = np.clip((np.arange(len(left)) - 17) / 8.0, 0, 1)[17:, None] ** 0.8   # chỉ phần lọn đã rời khỏi đầu mới đổ bóng
                    mid_, half_ = (left[17:] + right[17:]) / 2, (left[17:] - right[17:]) / 2 * rmp
                    free = so.poly(np.vstack([mid_ + half_, (mid_ - half_)[::-1]]))
                    art.shade(affinity.translate(free, cast2[0] * 0.040, cast2[1] * 0.040).difference(g).intersection(drawn["hair"]),
                              "hair", within=drawn["hair"])
                art.fill(g, "hair", line=False)
                if fz_ is not None:        # không thụt mép: thụt 0,004 để lại một sợi màu sáng dọc mép lọn, đọc thành nét viền cam
                    art.shade(g if fz_ is True else g.intersection(fz_), "hair")
                k = (6 + (i * 5) % 7) if l["kind"] == "back" else 8      # dải bóng của lọn sau bắt đầu từ ngang ụ chẩm, mở rất chậm:
                far = left if (left[k] - right[k]) @ L[:2] < 0 else right  # mảng tóc sau đầu thành nhiều lớp lọn chứ không phẳng
                ramp = (np.clip(np.arange(len(sp) - k) / (16.0 if l["kind"] == "back" else 9.0), 0, 1) ** 1.5)[:, None]
                inner = far[k:] + (P2(sp)[k:] - far[k:]) * 0.6 * ramp
                art.shade(so.poly(np.vstack([far[k:], inner[::-1]])), "hair", within=g)
                k1 = k if name == "C" else 2              # lọn mọc sau đầu: viền từ sát gốc, để đường bao sau đầu không hở
                art.line(left[k1:], lw=LW["form"], col="line_hair", clip=g.buffer(0.004), taper=(0.2, 0.2), zone=(0.10, 0.20))
                art.line(right[k1:], lw=LW["form"], col="line_hair", clip=g.buffer(0.004), taper=(0.2, 0.2), zone=(0.10, 0.20))
                if l["kind"] == "back" and l["w"] >= 0.2:       # lọn rộng: thêm một nét chia sợi mảnh, lệch khỏi sống lọn
                    q = 0.30 if i % 2 else 0.68
                    a0, a1 = int(len(sp) * 0.34), int(len(sp) * (0.74 + 0.08 * (i % 3)))
                    art.line(left[a0:a1] + (right[a0:a1] - left[a0:a1]) * q, lw=LW["face"], col="line_hair", clip=g.buffer(-0.004),
                             taper=(0.15, 0.15), zone=(0.30, 0.45))
                    q2 = 0.80 if i % 2 else 0.18             # nét thứ hai ngắn hơn, gần mép: sợi đi thành nhóm 2-3 chứ không cách đều
                    b0, b1 = int(len(sp) * 0.50), int(len(sp) * (0.86 - 0.05 * (i % 2)))
                    art.line(left[b0:b1] + (right[b0:b1] - left[b0:b1]) * q2, lw=0.36, col="line_hair", clip=g.buffer(-0.004),
                             taper=(0.15, 0.15), zone=(0.30, 0.45))
                if l["kind"] == "back" and self.locks.index(l) % 4 == 1 and hide is None:   # sợi tóc bay lẻ: một nét mảnh tách khỏi lọn
                    c0_, c1_ = int(len(sp) * 0.45), int(len(sp) * 0.92)
                    sd = left if self.locks.index(l) % 8 == 1 else right
                    ctr = P2(sp)[c0_:c1_]
                    tt_ = np.linspace(0, 1, c1_ - c0_)[:, None]
                    art.line(sd[c0_:c1_] + (sd[c0_:c1_] - ctr) * (0.9 * tt_ ** 1.4), lw=0.42, col="line_hair", taper=(0.1, 0.1), zone=(0.2, 0.5))
                drawn["hair"] = unary_union([drawn["hair"], g] + ([k[0] for k in forks[id(l)][0]] if id(l) in forks else [])).buffer(0.0)

        byaw_ = float(Xb.dir((0, 0, 1))[0])
        if B.get("hair_in_far_shoulder") and abs(byaw_) > 0.38:
            # Thân quay nghiêng: tóc sau lưng rủ xuống SAU vai xa, không xoè ra ngoài đường bao của vai và bắp tay bên đó.
            far = min(arms, key=lambda a: a["S"][2])
            S2, E2 = far["S"][:2], far["E"][:2]
            u_ = (E2 - S2) / max(np.linalg.norm(E2 - S2), 1e-6)
            sx = -1.0 if byaw_ < 0 else 1.0                  # vai xa nằm về phía này của khung
            n_ = np.array([-u_[1], u_[0]]); n_ = n_ if n_[0] * sx > 0 else -n_
            P_ = S2 + n_ * r0 * 0.85 - u_ * r0 * 0.6
            zone = so.poly(np.array([P_, P_ + u_ * 3, P_ + u_ * 3 + n_ * 3, P_ + n_ * 3]))
            # ...và phía TRÊN đường vai cũng vậy: tóc sau gáy chỉ lộ ra sát cổ, không thành một cái nêm chĩa ngang tới mỏm vai
            x0_, yc_ = S2[0] - sx * B.get("hair_far_keep", 0.16), float(Xb(np.array([0.0, B["chin_y"], 0.0]))[1])
            # mép ngoài của mảng tóc sau gáy là một đường RỦ chéo từ sau hàm xuống vai (không cắt ngang ở ngang cằm)
            hi_, lo_ = np.array([x0_ + sx * 0.24, yc_ + 0.22]), np.array([x0_, S2[1]])
            drawn["far_up"] = so.poly(np.array([hi_, hi_ + (sx * 3, 0), (x0_ + sx * 3, S2[1] - 3), (x0_, S2[1] - 3), lo_]))
            drawn["far_out"] = zone
        if B.get("hair_clear_armpit"):
            for a in arms:
                if a["top"] and a["lift"] > 0.5:
                    S2, E2 = a["S"][:2], a["E"][:2]
                    dn = np.array([0.0, -0.75])
                    z_ = so.poly(np.array([S2 - (E2 - S2) * 0.25, E2 + (E2 - S2) * 0.1, E2 + (E2 - S2) * 0.1 + dn,
                                           S2 - (E2 - S2) * 0.25 + dn]))
                    drawn["under_arm"] = unary_union([z_, drawn["under_arm"]]) if drawn.get("under_arm") is not None else z_
        draw_slot("A")
        # nét dựng: trục thân, đường vai, xương tay và khớp
        art.guide(P2(Xb(np.array([[0, 2.3, 0], [0, 4.7, 0]]))))
        art.guide(P2(np.array([arms[0]["S"], arms[1]["S"]])))
        art.guide(P2(Xb(np.array([[-0.5, 3.05, 0], [0.5, 3.05, 0]]))))          # đường hông, để so với đường vai
        for a in arms:
            art.guide(P2(np.array([a["S"], a["E"], a["W"]])))
            for q in (a["S"], a["E"], a["W"]):
                art.guide(so.ellipse2(q[:2], 0.035, n=12), closed=True)
            for p0, p1, ra, rb in ((a["S"], a["E"], r0, r1), (a["E"], a["W"], r1, r2)):      # vòng tiết diện của ống tay
                ax = p1 - p0
                ax = ax / max(np.linalg.norm(ax), 1e-9)
                u = np.cross(ax, [0.0, 0.0, 1.0])
                if np.linalg.norm(u) < 1e-3:
                    continue
                u = u / np.linalg.norm(u)
                v = np.cross(ax, u)
                ang = np.linspace(0, 2 * math.pi, 20)
                for f in (0.3, 0.7):
                    r = ra + (rb - ra) * f
                    art.guide(P2((p0 + (p1 - p0) * f)[None, :] + r * (np.cos(ang)[:, None] * u[None, :] + np.sin(ang)[:, None] * v[None, :])), closed=True)
        lon = np.arange(0, 360, 10.0)
        for y in (4.05, 3.63, 3.05, 2.45):                      # vòng tiết diện của thân: ngực, eo, hông, vạt áo
            art.guide(P2(Xb(self._coat_surf(np.full(len(lon), y), lon)[0])), closed=True)
        arm_parts(front=False)
        rg = _densify(so.stack([(y, 0, cz, rx, zf, zb) for y, cz, rx, zf, zb in B["scarf"]], n=40).g, 3)
        tilt = B.get("scarf_tilt", -0.26)                  # vòng khăn cao ở gáy, trễ xuống ở ngực
        rg[..., 1] += tilt * (rg[..., 2] - B["scarf"][0][1]) - 0.02
        ring = so.Loft(rg).moved(Xc)
        scarf = so.soften(ring.outline(), 0.008)
        art.fill(torso, "coat", lw=1.1)
        # bóng khối của thân + bóng vòng khăn đổ xuống ngực và vai (lớp vải nằm trên đổ bóng lên lớp dưới)
        off = cast2 * 0.07
        under = affinity.translate(scarf, off[0], off[1]).intersection(torso).difference(scarf)
        form_dark = so.close(coat.dark(L, 0.0), 0.04)
        drawn["torso_dark"] = so.smooth(unary_union([form_dark, under]), 0.012)
        drawn["torso_under"] = so.smooth(under, 0.012)
        art.shade(drawn["torso_dark"], "coat", within=torso)
        # bóng tầng hai: chỉ ở chỗ vừa khuất sáng vừa bị lớp trên che (dưới vòng khăn ở phía tối) -> giữ nhỏ
        art.shade(so.smooth(under.intersection(form_dark), 0.006), "coat", within=torso, tone="sh2")
        if B.get("drag_folds") and Xb.dir((0, 0, 1))[2] > 0.3:
            # Nếp kéo: tay giơ lên kéo vải thân áo, các nếp căng toả từ nách về phía hàng khuy và đai (vải bị kéo giữa hai
            # điểm neo: nách và chỗ đai siết). Tay càng giơ cao nếp càng dài.
            by1 = B["belt"]["y"][1]
            for a in arms:
                if a["lift"] < 0.3:
                    continue
                k = (a["lift"] - 0.3) / 0.7
                A = a["S"][:2] + np.array([-a["side"] * r0 * 0.45, -r0 * 1.05])
                for tgt, ln_, bow, lw_ in (((0.02, by1 + 0.03), 0.86, 0.045, 0.6), ((a["side"] * 0.27, by1 + 0.02), 0.80, -0.035, 0.55),
                                           ((-a["side"] * 0.22, by1 + 0.30), 0.70, 0.04, 0.5)):
                    Tg = Xb(self._coat_surf(tgt[1], 0.0)[0] + (tgt[0], 0, 0))[:2]
                    v = Tg - A
                    dist = max(np.linalg.norm(v), 1e-6)
                    v = v / dist
                    nv = np.array([-v[1], v[0]])
                    q = np.linspace(0.16, min(ln_ * (0.6 + 0.4 * k), 0.9), 9)[:, None] * dist
                    pts = A[None, :] + v[None, :] * q + nv[None, :] * bow * np.sin(np.linspace(0, math.pi, 9))[:, None]
                    art.line(pts, col="coat_trace", lw=lw_, taper=(0.35, 0.1), clip=torso.buffer(-0.012), zone=(0.15, 0.5))
        self._coat_details(art, Xb, torso, L)       # khuy và nẹp vẽ sau nếp kéo: nếp không chạy đè lên khuy
        self._tdark = drawn.get("torso_dark")
        self._belt(art, Xb, L)
        arm_parts(front=True)
        # cổ
        nb, nt = Xb(B["neck_base"]), Xh((0, -0.02, -0.02))
        neck = so.capsule2(nb, nt, B["neck_r"] + B.get("neck_flare", 0.01), B["neck_r"] * B.get("neck_top", 1.0))
        scarf_front = scarf
        if B.get("scarf_open"):
            # Khăn quấn là một ỐNG quanh cổ: nhìn từ trước thấy miệng ống (mép trước thấp, mép sau gáy cao hơn). Thành khăn
            # phía gáy nằm SAU cổ và trong bóng; cổ đi xuống trong ống; mép trước của khăn nằm TRƯỚC cổ. Không vẽ miệng ống
            # thì khăn là một tấm dẹt che ngang cổ.
            hole = so.poly(P2(Xc(rg[-1]))).buffer(0)
            wall = hole.buffer(0.004).intersection(scarf)
            if not wall.is_empty and wall.area > 2e-4:
                art.fill(wall, "scarf", lw=1.05)
                art.shade(wall, "scarf", within=wall)
                art.shade(wall, "scarf", within=wall, tone="sh2")
                front = [q for q in so.polys(scarf.difference(hole.buffer(0.010)), 1e-5)]
                if front:
                    scarf_front = max(front, key=lambda q: q.area)
        art.fill(neck, "skin", lw=LW["form"])
        jaw = so.soften(H.skull.moved(Xh).outline(), 0.004)
        if B.get("neck_light"):
            # Cổ là một trụ tròn: bên khuất sáng có dải bóng khối, cằm đổ xuống một bóng có mép dưới cong theo hàm; phần cổ
            # còn lại ở bên nguồn sáng vẫn sáng. Tô bóng kín cả cổ thì cổ đọc thành một khối hộp xám.
            sgn = -1.0 if L[0] >= 0 else 1.0
            mid = (nb[:2] + nt[:2]) / 2
            ax = (nt[:2] - nb[:2]) / max(np.linalg.norm(nt[:2] - nb[:2]), 1e-6)
            nx = np.array([ax[1], -ax[0]]) * (1.0 if ax[1] >= 0 else -1.0)      # ngang cổ, chiều +x của khung hình
            e0 = mid + nx * sgn * B["neck_r"] * 0.22
            strip = so.poly(np.array([e0 - ax * 2, e0 + ax * 2, e0 + ax * 2 + nx * sgn * 2, e0 - ax * 2 + nx * sgn * 2]))
            drop = affinity.translate(jaw, cast2[0] * 0.05, -B["neck_light"] * self.hs)
            if B.get("neck_round"):
                # Bóng cằm rơi lên một TRỤ: mép dưới võng xuống ở giữa cổ (chỗ trụ nhô ra gần cằm nhất) và lượn vào dải bóng
                # khối ở bên khuất; hai mảng chữ nhật gặp nhau ở góc vuông là bóng trên một cái hộp.
                jb = jaw.intersection(neck.buffer(0.05))
                yb = (jb.bounds[1] if not jb.is_empty else nt[1]) - B["neck_light"] * self.hs * 0.45
                P0 = nt[:2] + ax * ((yb - nt[1]) / max(ax[1], 0.3))
                rr = B["neck_r"]
                uu = np.linspace(-1.5 * rr, 1.5 * rr, 41)
                tq = np.clip((uu * sgn - 0.05 * rr) / rr, 0, 1.6)
                turn_ = abs(float(Xh.dir((0, 0, 1))[0]))
                vv = -(0.020 + 0.028 * turn_) * self.hs * np.clip(1 - (uu / rr) ** 2, 0, 1) - 0.34 * tq * tq   # mép bóng lượn dần xuống bên khuất
                low = P0[None, :] + nx[None, :] * uu[:, None] + ax[None, :] * vv[:, None]
                sh_ = so.poly(np.vstack([low, [low[-1] + ax * 3.0, low[0] + ax * 3.0]])).intersection(neck)
                art.shade(sh_, "skin", within=neck)
            else:
                art.shade(so.smooth(unary_union([strip, drop]).intersection(neck), 0.006), "skin", within=neck)
            art.shade(affinity.translate(jaw, cast2[0] * 0.02, -0.035 * self.hs).intersection(neck), "skin", within=neck, tone="sh2")
        else:
            art.shade(neck, "skin")
            # bóng tầng hai sát dưới hàm: chỗ cổ gặp cằm khuất hẳn, tối hơn phần cổ còn lại
            art.shade(affinity.translate(jaw, -L[0] * 0.02, -0.075).intersection(neck), "skin", within=neck, tone="sh2")
        fx_ = float(Xh.dir((0, 0, 1))[0])
        if B.get("neck_scm") and abs(fx_) > 0.30:
            # Đầu quay sang bên thì cơ ức đòn chũm nổi lên: một đường chéo từ sau tai xuống hõm cổ. Thiếu nó, cổ ở góc ba phần
            # tư là một cái cột hai mép song song.
            sg = 1.0 if fx_ > 0 else -1.0                    # phía mặt quay tới trên khung
            ax_ = (nt[:2] - nb[:2]) / max(np.linalg.norm(nt[:2] - nb[:2]), 1e-6)
            nx_ = np.array([ax_[1], -ax_[0]]) * (1.0 if ax_[1] >= 0 else -1.0)
            rr_ = B["neck_r"]
            a_, b_ = nt[:2] - nx_ * sg * rr_ * 0.72, nb[:2] + nx_ * sg * rr_ * 0.30
            mid_ = (a_ + b_) / 2 - nx_ * sg * rr_ * 0.10
            art.line(_spline(np.array([a_, mid_, b_]), 12), lw=LW["face"], clip=neck.buffer(-0.006), taper=(0.5, 0.2), zone=(0.3, 0.3))
        drawn["neck_top"] = neck.intersection(jaw.buffer(0.12))
        # khăn quàng: vòng quanh cổ
        art.fill(scarf_front, "scarf", lw=1.05)
        drawn["scarf_dark"] = unary_union(so.polys(so.smooth(ring.dark(L, 0.0), 0.035), 0.012))
        art.shade(drawn["scarf_dark"], "scarf", within=scarf_front)
        if B.get("scarf_turn"):
            self._scarf_turn(art, Xc, scarf_front, cast2)
        self._scarf_folds(art, Xc, scarf_front)
        draw_slot("B")
        # đầu
        o = draw_head(art, H, Xh, e, L, {"bang": st.get("bang")}, cover=cover, cap=capC, cover_up=unary_union(ups) if ups else None,
                      behind=unary_union(backs) if backs else None, keep=drawn["neck_top"])
        drawn["over"] = o["head"]
        arm_parts(front="top")
        draw_slot("C")
        # tai bên gần, nhìn từ trước hoặc ngang: tóc sau vén ra sau tai nên tai nằm trên các lọn tóc sau; lọn tóc bên và tóc
        # mái ở thái dương mọc phía trước tai thì vẫn che nó
        front_hair = unary_union([x[3] for x in geo["C"] if x[0] != "tail" and x[1]["kind"] == "side"] + [b["poly"] for b in o["bangs"]])
        for er in o["ears"]:
            if er["side_z"] >= -0.15 and er["front_z"] > EAR_SHOW:
                draw_ear(art, er, L, hair_above=True, hide=front_hair)
        if o["facing"] > 0.12:
            draw_brows(art, H, Xh, e, o["head"])
        return dict(o, torso=torso, Xb=Xb, Xh=Xh)

    def _tail(self, art, sp, t, L, time=0.0, idx=0):
        """Đuôi khăn là một dải vải trong 3D chứ không phải tấm ván: bề ngang dải xoay quanh sống dải theo một sóng chạy
        dọc đuôi (gió), nên chỗ dải nghiêng đi thì hẹp lại trên hình và hứng ít sáng hơn -> mảng bóng nằm theo nhịp sóng."""
        sp = np.asarray(sp, float)
        if self.B.get("tail_smooth"):
            # Chín điểm mô phỏng bị các khối va chạm đẩy lệch qua lại ở ngọn: sống dải gãy khúc thì mép cuối dải xoay một
            # góc khác hẳn hai sọc và tua, đầu khăn đọc là bị XÔ LỆCH. Khớp sống dải bằng một đường cong bậc hai qua gốc dải
            # rồi lấy 17 điểm: mép cuối, sọc và tua cùng vuông góc với một tiếp tuyến.
            s0 = np.linspace(0, 1, len(sp))
            A_ = np.stack([s0, s0 * s0], axis=1)
            co = np.linalg.lstsq(A_, sp - sp[:1], rcond=None)[0]
            s1 = np.linspace(0, 1, 17)
            sp = sp[:1] + np.stack([s1, s1 * s1], axis=1) @ co
        n = len(sp)
        s = np.linspace(0, 1, n)
        T = np.gradient(sp, axis=0)
        T = T / np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        b0 = np.cross(T, [0.0, 0.0, 1.0])
        for k in range(n):                                   # đoạn nào chĩa thẳng vào máy quay thì mượn hướng của đoạn bên cạnh
            if np.linalg.norm(b0[k]) < 0.2:
                b0[k] = b0[k - 1] if k else b0[min(k + 1, n - 1)]
        b0 = b0 / np.maximum(np.linalg.norm(b0, axis=1, keepdims=True), 1e-9)
        c0 = np.cross(b0, T)
        flip = (0.56, 0.74)[idx % 2] + 0.05 * math.sin(0.9 * time + 2.0 * idx)       # chỗ dải lật mặt, mỗi đuôi một chỗ, trôi chậm
        turn_ = np.clip((s - flip + 0.11) / 0.22, 0, 1)
        # tail_flip = 0: đuôi khăn rủ yên, không lật mặt giữa chừng (chỗ lật thắt dải lại như khúc xúc xích khi trời lặng gió)
        th = np.radians(self.B.get("tail_wave", 46.0)) * s ** 0.8 * np.sin(2 * math.pi * (1.15 * s - 1.1 * time) + 1.7 * idx) \
            + np.radians(10.0) + np.radians(self.B.get("tail_flip", 168.0)) * turn_ * turn_ * (3 - 2 * turn_)
        b = b0 * np.cos(th)[:, None] + c0 * np.sin(th)[:, None]
        nrm = c0 * np.cos(th)[:, None] - b0 * np.sin(th)[:, None]
        back = nrm[:, 2] < 0                                  # mặt trái của dải quay về máy quay
        nrm = np.where(back[:, None], -nrm, nrm)
        g0_, g1_ = self.B.get("tail_gather", (0.80, 0.22))
        gather = np.clip(s / g1_, 0, 1)
        w = t["w"] * (g0_ + (1 - g0_) * gather * gather * (3 - 2 * gather))        # sát nút khăn dải bị túm lại
        # nhìn nghiêng cạnh vẫn còn bề dày len: chỉ nới thành phần nằm ngang khung (b0) lên tối thiểu 0,045. Không chia cho cos:
        # dải gần nghiêng cạnh mà sống dải chĩa về máy quay thì phép chia đẩy mép dải ra xa thành một cái gai dài.
        cth = np.cos(th)
        wide = np.where(cth >= 0, 1.0, -1.0) * np.maximum(w * np.abs(cth), 0.045)
        off = (b0 * wide[:, None] + c0 * (w * np.sin(th))[:, None]) / 2
        left, right = P2(sp + off), P2(sp - off)
        quads = []
        for k in range(n - 1):
            q = so.poly(np.array([left[k], left[k + 1], right[k + 1], right[k]]))
            if q.is_empty or q.area < 1e-7:
                q = MultiPoint(np.array([left[k], left[k + 1], right[k + 1], right[k]])).convex_hull
            quads.append(q)
        g = unary_union([q.buffer(0.003) for q in quads if not q.is_empty]).buffer(-0.003)
        g = so.soften(g, 0.004)
        if g.is_empty:
            return
        # tua khăn: vẽ trước để mép cuối dải đè lên chân tua
        e0, e1, Te = left[-1], right[-1], P2(T)[-1] / max(np.linalg.norm(P2(T)[-1]), 1e-6)
        plumb = self.B.get("tail_fringe_plumb")
        m = 9 if plumb else 6
        for j in range(m):
            if plumb:
                # tua là các sợi len mảnh, dài ngắn không đều, RỦ THẲNG theo trọng lực dù mép khăn nghiêng thế nào
                a0, a1 = e0 + (e1 - e0) * (j + 0.30) / m, e0 + (e1 - e0) * (j + 0.70) / m
                dn_ = np.array([0.045 * math.sin(2.3 * time + 1.7 * j), -1.0])
                ln_ = 0.050 + 0.022 * ((j * 5 + 2) % 4) / 3
                tip = (a0 + a1) / 2 + dn_ * ln_
                hw = (a1 - a0) * 0.16
                art.fill(np.array([a0 - Te * 0.01, tip - hw, tip + hw, a1 - Te * 0.01]), "scarf", lw=0.4, wt=0.3)
                continue
            a0, a1 = e0 + (e1 - e0) * (j + 0.2) / m, e0 + (e1 - e0) * (j + 0.8) / m
            fan = (j - (m - 1) / 2) / m * 0.35
            tip = (a0 + a1) / 2 + (Te + np.array([-Te[1], Te[0]]) * fan) * (0.060 + 0.010 * math.sin(7.0 * time + j))
            hw = (a1 - a0) * 0.22                                # tua: dải ngắn đầu tù, không phải răng nhọn
            art.fill(np.array([a0 - Te * 0.01, tip - hw, tip + hw, a1 - Te * 0.01]), "scarf", lw=0.5, wt=0.3)
        art.fill(g, "scarf", lw=1.0)
        lit = nrm @ L
        dark = [quads[k] for k in range(n - 1) if (back[k] and back[k + 1]) or (lit[k] + lit[k + 1]) / 2 < 0.36]
        dark = [q for q in dark if not q.is_empty]
        if dark:
            art.shade(so.smooth(unary_union(dark).buffer(0.002), 0.02), "scarf", within=g)
        # hai sọc ngang gần cuối
        kd = int(0.85 * (n - 1))
        sd_ = (left[kd] - right[kd]) / max(np.linalg.norm(left[kd] - right[kd]), 1e-6)     # hai sọc SONG SONG: cùng một hướng ngang dải
        if self.B.get("tail_smooth"):                        # sọc dệt SONG SONG VỚI MÉP CÓ TUA: đầu khăn là một hình chữ nhật cứng
            sd_ = (left[-1] - right[-1]) / max(np.linalg.norm(left[-1] - right[-1]), 1e-6)
        for f in (0.80, 0.90):
            k = int(f * (n - 1))
            if self.B.get("tail_smooth"):                    # sọc dệt vuông góc với mép dọc của dải NGAY TẠI chỗ nó nằm
                sd_ = (left[k] - right[k]) / max(np.linalg.norm(left[k] - right[k]), 1e-6)
            if abs(math.cos(th[k])) > 0.45:
                mid_, hl_ = (left[k] + right[k]) / 2, np.linalg.norm(left[k] - right[k]) * 0.6
                art.line(np.vstack([mid_ + sd_ * hl_, mid_ - sd_ * hl_]), lw=2.2, col="scarf_stripe", taper=(1, 1), clip=g.buffer(-0.006))
        # một nếp dọc ngắn ở chỗ dải bị túm sát nút
        if "tail_gather" in self.B:
            # dải bị TÚM ở chỗ chui ra khỏi vòng khăn: ba nếp toả từ chỗ túm, xoè dần xuống dưới (không phải các nét dọc song song)
            for q_, k1_ in ((-0.27, 0.50), (0.04, 0.36), (0.29, 0.44)):
                kk = np.arange(0, max(int(k1_ * (n - 1)), 3))
                art.line(P2(sp[kk] + b[kk] * (w[kk, None] * q_)), lw=LW["detail"], taper=(0.75, 0.1), clip=g.buffer(-0.008), zone=(0.30, 0.45))
        else:
            art.line(P2(sp[1:9] + b[1:9] * (w[1:9, None] * 0.12)), lw=LW["detail"], taper=(0.6, 0.15), clip=g.buffer(-0.008),
                     zone=(0.30, 0.45))
        # vân len: vài hàng gân chạy dọc dải, mỗi hàng chỉ vẽ từng quãng (không phủ kín), và bỏ chỗ dải nghiêng cạnh
        face = np.abs(np.cos(th)) > 0.55
        for j, (q, a0, a1) in enumerate(((-0.30, 0.16, 0.46), (0.02, 0.30, 0.62), (0.30, 0.12, 0.40), (-0.14, 0.58, 0.78), (0.20, 0.64, 0.80))):
            k0, k1 = int(a0 * (n - 1)), int(a1 * (n - 1))
            run = [k for k in range(k0, k1) if face[k]]
            if len(run) >= 4 and run[-1] - run[0] == len(run) - 1:
                art.line(P2(sp[run] + b[run] * (w[run, None] * q)), lw=0.36, col="scarf_rib", taper=(0.2, 0.2), clip=g.buffer(-0.008),
                         zone=(0.3, 0.3))
        return g

    def _scarf_turn(self, art, Xb, scarf, cast2, dark=None):
        """Khăn quấn HAI LỚP: vòng trên chồng lên vòng dưới theo một mép chéo chạy quanh cổ. Mép đó có nét riêng và đổ một
        dải bóng hẹp xuống vòng dưới (bề dày len). Một vòng trơn đều bề rộng đọc thành cái vòng cứng, không phải khăn quấn."""
        T = self.B["scarf_turn"]
        lv = np.asarray(self.B["scarf"], float)
        lon = np.radians(np.arange(-180, 181, 5.0))
        y = T["y"] + T["amp"] * np.sin(lon + math.radians(T.get("phase", 20.0)))
        rx, zf, zb = (np.interp(y, lv[:, 0], lv[:, k]) for k in (2, 3, 4))
        cs = np.cos(lon)
        zz = np.where(cs >= 0, zf, zb) * cs * 1.01
        pts = np.stack([rx * np.sin(lon) * 1.01, y + self.B.get("scarf_tilt", -0.26) * zz, lv[0, 1] + zz], axis=1)
        nrm = Xb.dir(np.stack([np.sin(lon) / rx, 0 * lon, cs / np.where(cs >= 0, zf, zb)], axis=1))
        w = Xb(pts)[:, :2]
        vis = np.nonzero(nrm[:, 2] > -0.05)[0]
        if len(vis) < 6:
            return None
        run = w[vis[0]:vis[-1] + 1]
        run = run if run[0, 0] < run[-1, 0] else run[::-1]
        ext = np.vstack([[run[0] + (-0.2, 0.02)], run, [run[-1] + (0.2, 0.02)]])
        upper = so.poly(np.vstack([ext, [ext[-1] + (0, 0.8), ext[0] + (0, 0.8)]])).intersection(scarf)
        if upper.is_empty or upper.area < 1e-4:
            return None
        off = np.array([cast2[0] * 0.012, -0.020])
        art.shade(affinity.translate(upper, off[0], off[1]).difference(upper).intersection(scarf), "scarf", within=scarf)
        for ln in so.lines(LineString(ext).intersection(scarf.buffer(-0.002)), 0.03):
            art.line(np.asarray(ln.coords), lw=0.95, taper=(0.3, 0.3), zone=(0.2, 0.2))
        return upper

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
                    art.line(np.array(run), col="scarf_trace", lw=LW["detail"] * 1.15, taper=(0.2, 0.2), clip=scarf.buffer(-0.012), zone=(0.30, 0.45))
                if not vis[k]:
                    run = []
        # vân len trên vòng khăn: các hàng gân song song với nếp quấn, mỗi hàng chỉ vài quãng ngắn (cố định trên bề mặt)
        for j, (y0, amp, ph) in enumerate(((4.86, 0.05, 0.4), (4.765, 0.05, 0.9), (4.74, 0.045, 1.6), (4.655, 0.04, 2.3), (4.62, 0.035, 2.6))):
            y = y0 + amp * np.sin(lon + ph)
            rx, zf, zb = (np.interp(y, lv[:, 0], lv[:, k]) for k in (2, 3, 4))
            cs = np.cos(lon)
            zz = np.where(cs >= 0, zf, zb) * cs * 1.01
            pts = np.stack([rx * np.sin(lon) * 1.01, y + self.B.get("scarf_tilt", -0.26) * zz - 0.02, lv[0, 1] + zz], axis=1)
            nrm = Xb.dir(np.stack([np.sin(lon) / rx, 0 * lon, cs / np.where(cs >= 0, zf, zb)], axis=1))
            w = Xb(pts)
            seg = 7
            for k0 in range(j * 2 % seg, len(lon) - 4, seg):
                idx = np.arange(k0, min(k0 + 4, len(lon)))
                if (nrm[idx, 2] > 0.25).all():
                    art.line(w[idx, :2], lw=0.36, col="scarf_rib", taper=(0.2, 0.2), clip=scarf.buffer(-0.014), zone=(0.3, 0.3))

    def _coat_surf(self, y, lon, grow=0.0):
        """Điểm và pháp tuyến trên mặt áo (toạ độ thân) ở độ cao y, kinh độ lon (độ; 0 = trước ngực, 180 = lưng)."""
        y, lon = np.broadcast_arrays(np.asarray(y, float), np.radians(np.asarray(lon, float)))
        rx, zf, zb = (self._coat_tab[k](y) + grow for k in range(3))
        cs = np.cos(lon)
        rz = np.where(cs >= 0, zf, zb)
        pts = np.stack([rx * np.sin(lon), y, rz * cs], axis=-1)
        nrm = np.stack([np.sin(lon) / rx, 0 * y, cs / rz], axis=-1)
        return self._twist(pts, nrm / np.linalg.norm(nrm, axis=-1, keepdims=True))

    @staticmethod
    def _runs(Xb, pts, nrm, min_z=0.04, min_n=3):
        """Các đoạn của một đường trên bề mặt còn quay về phía máy quay (toạ độ khung hình)."""
        w, n = Xb(pts), Xb.dir(nrm)
        out, run = [], []
        for k in range(len(w)):
            if n[k, 2] > min_z:
                run.append(w[k, :2])
            if (n[k, 2] <= min_z or k == len(w) - 1) and run:
                if len(run) >= min_n:
                    out.append(np.array(run))
                run = []
        return out

    def _coat_details(self, art, Xb, torso, L):
        """Thiết kế áo: sống lưng và xẻ sau, nẹp trước và khuy, nếp rủ từ đai xuống gấu (nếp ống), nếp phồng trên đai."""
        B = self.B
        clip = torso.buffer(-0.012)
        l2 = art.light2
        by0, by1 = B["belt"]["y"]
        for ys, lon, off in ((np.linspace(by0 - 0.02, 2.2, 24), 180.0, 0.0), (np.linspace(by1 + 0.02, 4.5, 12), 180.0, 0.0),
                             (np.linspace(2.2, 4.55, 30), 0.0, 0.03)):
            pts, nrm = self._coat_surf(ys, lon)
            pts[:, 0] += off
            for r in self._runs(Xb, pts, nrm, 0.15):
                art.line(r, col="coat_trace", lw=LW["detail"], taper=(0.5, 0.2), clip=clip, zone=(0.30, 0.45))
        if Xb.dir((0, 0, 1))[2] > 0.15:                       # ba khuy
            for by in (3.25, 3.95, 4.25):
                c = Xb(self._coat_surf(by, 0.0)[0] + (0.11, 0, 0))
                bw_ = 0.045 * max(Xb.dir((0, 0, 1))[2], 0.3)
                art.fill(so.poly(so.ellipse2(c[:2], bw_, 0.045, 16)).intersection(torso), "trim", lw=LW["detail"], wt=0.4)
                if B.get("button_detail"):                    # khuy là một vật có vành và lỗ xỏ chỉ, không phải một chấm tròn
                    # bốn lỗ xỏ chỉ, không vẽ vành trong: hai chấm với một cung vành lộ ở dưới đọc thành mặt cười
                    for sx_ in (-1, 1):
                        for sy_ in (-1, 1):
                            art.fill(so.poly(so.ellipse2((c[0] + sx_ * bw_ * 0.22, c[1] + sy_ * 0.010), bw_ * 0.10, 0.0048, 8)),
                                     "trim_line", line=False)
        for f in B["coat_folds"]["skirt"]:                    # nếp ống: bắt đầu dưới đai, rộng dần về gấu
            s = np.linspace(0, 1, 22)
            ys = f["y"][0] + (f["y"][1] - f["y"][0]) * s
            lon = f["lon"] + f["drift"] * np.sin(s * math.pi * 0.9) + self._skirt_lag * s ** 1.3   # vạt áo đi sau thân khi xoay
            pts, nrm = self._coat_surf(ys, lon)
            for r in self._runs(Xb, pts, nrm, 0.10):
                art.line(r, col="coat_trace", lw=0.55, taper=(0.5, 0.15), clip=clip, zone=(0.15, 0.5))
            if f.get("sh"):                                   # mảng bóng thuôn của nếp, nằm ở phía khuất sáng của sống nếp
                best = None
                for sg in (1, -1):
                    p2, n2 = self._coat_surf(ys, lon + sg * f["sh"] * np.sin(s * math.pi) ** 0.8 * (0.35 + 0.65 * s))
                    side = float((Xb(p2[11])[:2] - Xb(pts[11])[:2]) @ l2)
                    if best is None or side < best[0]:
                        best = (side, p2)
                vis = Xb.dir(nrm)[:, 2] > 0.10
                if vis.sum() >= 4:
                    a, b_ = P2(Xb(pts))[vis], P2(Xb(best[1]))[vis]
                    art.shade(so.poly(np.vstack([a, b_[::-1]])), "coat", within=torso)
        # cầu vai sau: đường may cong ngang lưng trên, võng nhẹ ở giữa
        lon = np.linspace(108, 252, 30)
        pts, nrm = self._coat_surf(4.30 - 0.05 * np.cos(np.radians(lon - 180)) ** 2, lon)
        for r in self._runs(Xb, pts, nrm, 0.12):
            art.line(r, col="coat_trace", lw=LW["detail"], taper=(0.25, 0.25), clip=clip, zone=(0.25, 0.25))
        # xẻ sau: mép vạt đè lên nhau, lệch khỏi sống lưng, có đường diễu chéo ở đầu xẻ
        ys = np.linspace(3.02, 2.2, 14)
        pts, nrm = self._coat_surf(ys, 180.0 + 5.5 * np.clip((3.02 - ys) / 0.10, 0, 1))
        for r in self._runs(Xb, pts, nrm, 0.15):
            art.line(r, col="coat_trace", lw=LW["detail"], taper=(0.9, 0.2), clip=clip, zone=(0.1, 0.4))
        # túi có nắp ở hai bên hông: nắp là một hình chữ nhật bo góc nằm trên mặt áo, có bóng mỏng bên dưới
        for sg in (-1, 1):
            la = np.array([58, 90, 90, 86, 62, 58, 58.0]) * sg
            ya = np.array([3.04, 3.07, 2.95, 2.925, 2.895, 2.92, 3.04])
            pts, nrm = self._coat_surf(ya, la, 0.006)
            if (Xb.dir(nrm)[:, 2] > 0.12).all():
                flap = so.poly(P2(Xb(pts))).intersection(torso)
                sh = affinity.translate(flap, -l2[0] * 0.012, -l2[1] * 0.012 - 0.008).difference(flap)
                art.shade(sh, "coat", within=torso)
                art.fill(flap, "coat", lw=LW["detail"], wt=0.6)
                pts2, _ = self._coat_surf(ya[[0, 1]] - 0.018, la[[0, 1]], 0.006)       # đường diễu trên nắp túi
                art.line(P2(Xb(pts2)), lw=0.36, col="coat_stitch", taper=(0.3, 0.3), clip=flap.buffer(-0.004))
        for f in B["coat_folds"]["blouse"]:                   # nếp phồng ngắn phía trên đai
            ys = np.linspace(f["y"][0], f["y"][1], 8)
            pts, nrm = self._coat_surf(ys, f["lon"] + 3.0 * np.linspace(0, 1, 8) ** 2 * np.sign(f["lon"]))
            for r in self._runs(Xb, pts, nrm, 0.10):
                art.line(r, col="coat_trace", lw=LW["detail"], taper=(0.5, 0.15), clip=clip, zone=(0.15, 0.5))

    def _belt(self, art, Xb, L):
        """Đai áo: một vòng ôm eo, nổi hơn mặt áo một chút nên có nét viền riêng và che chân các nếp."""
        B = self.B
        y0, y1 = B["belt"]["y"]
        g = B["belt"]["grow"]
        lv = []
        for y in np.linspace(y0, y1, 5):
            rx, zf, zb = (float(self._coat_tab[k](y)) for k in range(3))
            e = g * (0.55 + 0.45 * math.sin(math.pi * (y - y0) / (y1 - y0)))
            lv.append((y, 0, 0, rx + e, zf + e, zb + e))
        belt = so.Loft(self._twist(so.stack(lv, n=48).g)).moved(Xb)
        bp = so.soften(belt.outline(), 0.004)
        if B.get("belt_front_band"):
            # Đường bao của một vành nghiêng gồm NỬA SAU của vòng mép trên và nửa trước của vòng mép dưới: hai mép cong ngược
            # nhau, đai thành hình thấu kính. Nửa sau bị thân che: bỏ phần nằm trong vòng mép trên (nhìn từ trên xuống) hoặc
            # vòng mép dưới (nhìn từ dưới lên), còn lại dải trước có hai mép cong CÙNG chiều.
            gb = np.asarray(belt.g, float)
            top, bot = P2(gb[-1]), P2(gb[0])
            zt = gb[-1][:, 2]
            from_above = top[np.argmax(zt), 1] < top[np.argmin(zt), 1]
            cap = so.poly(top if from_above else bot).buffer(0)
            front = bp.difference(cap.buffer(-0.002))
            if not front.is_empty:
                bp = so.soften(max(so.polys(front, 1e-6), key=lambda q: q.area), 0.003)
        art.fill(bp, "coat", lw=LW["form"])
        td = getattr(self, "_tdark", None)
        if td is not None and self.B.get("belt_same_dark"):
            # Đai ôm sát thân nên ranh sáng tối của nó trùng ranh của thân áo: tự tính riêng thì bóng đai lệch vào trong
            # thành một cục sẫm lồi ở đầu đai, đọc như vết bẩn.
            art.shade(td.buffer(0.012).intersection(bp), "coat", within=bp)
        else:
            art.shade(so.smooth(belt.dark(L, 0.0), 0.02), "coat", within=bp)
        if self.B.get("belt_gathers"):
            # Đai SIẾT áo: vải dồn thành các nếp ngắn toả ra trên và dưới đai, dày ở sát đai rồi tắt dần. Không có nếp thì đai
            # là một dải băng dán ngang thân.
            for k_, lo_ in enumerate((-66, -47, -30, -17, 19, 33, 49, 68)):
                for up_ in (1, -1):
                    ln_ = 0.075 + 0.035 * ((k_ * 7 + (3 if up_ > 0 else 0)) % 5) / 4
                    yb = (y1 + 0.012) if up_ > 0 else (y0 - 0.012)
                    ya_ = yb + up_ * np.linspace(0, ln_, 6)
                    la_ = lo_ + np.linspace(0, 1, 6) ** 1.5 * (5.0 if lo_ > 0 else -5.0) * up_
                    pts_, nrm_ = self._coat_surf(ya_, la_, 0.004)
                    if (Xb.dir(nrm_)[:, 2] > 0.25).all():
                        art.line(P2(Xb(pts_)), lw=0.62, taper=(1.0, 0.08), zone=(0.25, 0.35))
        # đường diễu chạy sát hai mép đai (mép vải dày có hai đường), đỉa đai ở hai bên hông sau, hai khuy trên đai lưng
        lon = np.arange(0, 361, 5.0)
        for yy in (y0 + 0.028, y1 - 0.028):
            pts, nrm = self._coat_surf(np.full(len(lon), yy), lon, g + 0.004)
            for r in self._runs(Xb, pts, nrm, 0.18):
                art.line(r, lw=0.36, col="coat_stitch", taper=(0.3, 0.3), clip=bp.buffer(-0.006), zone=(0.2, 0.2))
        for lo_ in (128.0, 232.0, 52.0, 308.0):
            la = np.array([lo_ - 4.5, lo_ + 4.5, lo_ + 4.5, lo_ - 4.5])
            ya = np.array([y1 + 0.03, y1 + 0.03, y0 - 0.03, y0 - 0.03])
            pts, nrm = self._coat_surf(ya, la, g + 0.012)
            if (Xb.dir(nrm)[:, 2] > 0.2).all():
                art.fill(so.poly(P2(Xb(pts))), "coat", lw=LW["detail"], wt=0.5)
        la = np.array([-9.0, 9.0, 9.0, -9.0])               # khoá đai phía trước: khung chữ nhật, lòng khung thấy lại màu đai
        ya = np.array([y1 + 0.025, y1 + 0.025, y0 - 0.025, y0 - 0.025])
        pts, nrm = self._coat_surf(ya, la, g + 0.014)
        if (Xb.dir(nrm)[:, 2] > 0.2).all():
            bk = so.poly(P2(Xb(pts)))
            art.fill(bk, "button", lw=LW["detail"], wt=0.6)
            pts2, _ = self._coat_surf(y0 + (ya - y0) * 0.62 + (y1 - y0) * 0.19, la * 0.55, g + 0.014)
            art.fill(so.poly(P2(Xb(pts2))), "coat", lw=0.36, wt=0.3)
            if self.B.get("buckle_prong"):                    # chốt khoá: một thanh ngang từ cạnh khoá vào giữa lòng khoá
                pr, _ = self._coat_surf(np.full(2, (y0 + y1) / 2), np.array([-9.0, 1.5]), g + 0.016)
                art.line(P2(Xb(pr)), lw=1.5, col="button", taper=(0.0, 0.6))
            c_ = np.asarray(bk.centroid.coords[0]) + L[:2] * 0.03
            art.fill(so.poly(so.ellipse2(c_, 0.009, 0.009, 8)).intersection(bk), "glint", line=False)
        for lo_ in (166.0, 194.0):
            pt, nrm = self._coat_surf((y0 + y1) / 2, lo_, g + 0.012)
            nz = float(Xb.dir(nrm)[2])
            if nz > 0.3:
                c = Xb(pt)[:2]
                btn = so.poly(so.ellipse2(c, 0.036 * max(nz, 0.35), 0.036, 16))
                art.fill(btn, "button", lw=LW["detail"], wt=0.6)
                art.shade(affinity.translate(btn, -L[0] * 0.012, -L[1] * 0.012).intersection(btn).difference(
                    affinity.translate(btn, L[0] * 0.010, L[1] * 0.010)), "button")
                art.fill(so.poly(so.ellipse2(c + L[:2] * 0.014, 0.008, 0.008, 8)), "glint", line=False)
        return bp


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
