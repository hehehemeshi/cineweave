"""sketch_face: khuôn mặt phác chì dựng trên một khối quay thật (không đặt mắt mũi miệng bằng mắt).

Mặt nhìn thẳng có tỉ lệ cho bởi `Face`; mọi điểm nằm trên mặt cong Z(x,y) rồi quay theo trục đứng, nên mắt xa hẹp lại,
trục mũi-miệng-cằm và đường má xa tự khớp nhau. Đơn vị: đỉnh sọ y=0, cằm y=300, trục giữa x=0 khi nhìn thẳng.

    python sketch_face.py out.png [--guides]      bảng bốn tỉ lệ A-D để chọn"""
import sys
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator

from sketch import Paper, curve, lerp


@dataclass
class Face:
    eye_y: float = 163          # tâm mắt
    eye_x: float = 40           # tâm mắt cách trục giữa (nhìn thẳng)
    eye_w: float = 48
    eye_h: float = 34           # độ mở
    brow_y: float = 126
    nose_y: float = 226
    mouth_y: float = 252
    mouth_w: float = 34
    cheek: float = 96           # nửa bề ngang mặt ở gò má
    jaw: float = 1.0            # >1: hàm đầy hơn, <1: thon hơn
    yaw: float = 25
    roll: float = -4


FACES = {
    "A": Face(),
    "B": Face(eye_y=171, eye_x=42, eye_w=53, eye_h=41, brow_y=130, nose_y=229, mouth_y=254, mouth_w=32, cheek=93, jaw=.95),
    "C": Face(eye_y=177, eye_x=43, eye_w=58, eye_h=48, brow_y=132, nose_y=231, mouth_y=256, mouth_w=30, cheek=95, jaw=.93),
    "D": Face(eye_y=165, eye_x=39, eye_w=49, eye_h=35, brow_y=127, nose_y=225, mouth_y=252, mouth_w=34, cheek=86, jaw=.93),
}


class Head:
    def __init__(self, f, at=(0, 0), k=1.0):
        self.f, self.k, self.at = f, k, np.array(at, float)
        c, j = f.cheek, f.jaw
        self.W = PchipInterpolator([0, 90, 140, f.eye_y, 205, 228, 248, 266, 282, 293, 300],
                                   [c, c + 3, c + 2, c - 2, c, c * .955 * j, c * .85 * j, c * .71 * j, c * .53 * j, c * .36 * j, 14])
        self.F = PchipInterpolator([0, 100, 130, f.eye_y, 210, 250, 285, 300], [100, 110, 113, 106, 116, 122, 122, 118])
        self.s, self.c = np.sin(np.radians(f.yaw)), np.cos(np.radians(f.yaw))

    def turn(self, x, y):
        """Điểm (x, y) trên mặt nhìn thẳng -> hoành độ sau khi quay mặt sang trái người xem."""
        x, y = np.asarray(x, float), np.clip(y, 0, 300)
        w = self.W(y)
        z = self.F(y) * np.clip(1 - np.abs(np.clip(x / w, -1, 1)) ** 3.0, 0, 1) ** (1 / 3.0)
        return x * self.c - z * self.s

    def on(self, p):
        """Điểm trên mặt -> khung vẽ."""
        p = curve(p) if isinstance(p, str) else np.asarray(p, float)
        return self.flat(np.stack([self.turn(p[:, 0], p[:, 1]), p[:, 1]], 1))

    def flat(self, p):
        """Điểm đã ở hệ đầu sau khi quay (tóc, cổ, viền) -> khung vẽ."""
        p = curve(p) if isinstance(p, str) else np.asarray(p, float)
        a = np.radians(self.f.roll)
        q = (p - (0, 300)) * self.k
        return q @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + self.at

    def far_edge(self, y0=96, y1=299.6, n=90):
        y = np.linspace(y0, y1, n)
        xs = np.linspace(-1, .6, 200)
        x = np.array([self.turn(xs * self.W(v), np.full(200, v)).min() for v in y])
        e = self.f.eye_y                                      # hốc mắt lõm vào, gò má nhô ra ngay dưới mắt
        bump = 4.0 * np.exp(-((y - e + 6) / 18) ** 2) + 6.5 * np.exp(-((y - e - 42) / 34) ** 2) - 3 * np.exp(-((y - 112) / 16) ** 2)
        return np.stack([x + bump, y], 1)


def fill(P, p, k=.9):
    np.maximum(P.g, P.mask(p) * k, out=P.g)


def draw_eye(P, H, side, look=0.0):
    f, k = H.f, H.k
    cx, w, h, ey = side * f.eye_x, f.eye_w / 2, f.eye_h / 2 * (1 if side > 0 else .93), f.eye_y - (0 if side > 0 else 3)
    if side < 0:
        w, cx = w * .88, cx + 2.5 + (f.eye_w - 46) * .30       # mắt càng to càng lùi vào cho khỏi chạm má xa
    E = lambda q: H.on(np.stack([cx + side * q[:, 0] * w, ey + q[:, 1] * h], 1))
    e = lambda t: E(curve(t))
    up = curve("-1.0,.34 -.80,-.30 -.34,-.86 .22,-.96 .72,-.56 1.02,.20")
    lo = curve("-.92,.46 -.45,.92 .10,1.02 .62,.86 1.0,.26")
    lid = np.vstack([up, lo[::-1]])
    P.erase(E(lid))
    r = h * 1.02
    t = np.linspace(0, 2 * np.pi, 72)
    c0, sq = H.turn(cx + look, ey) + (1.5 if side > 0 else -1.0), (.93 if side > 0 else .74)                                     # tròng giữ gần tròn trên mặt giấy, chỉ hẹp nhẹ ở mắt xa
    ir = lambda a, b, gx=0., gy=0.: H.flat(np.stack([c0 + r * .88 * sq * (gx + a * np.cos(t)), ey + r * (.03 + gy + b * np.sin(t))], 1))
    keep, m = P.g.copy(), P.mask(E(lid))
    fill(P, ir(1, 1), .30)
    P.line(ir(1, 1), 2.0 * k, .85, (0, 0), wob=.15)
    top = np.stack([c0 + r * .88 * sq * np.cos(t), ey + r * (.03 + np.minimum(np.sin(t), -.12 + .16 * np.cos(t) ** 2))], 1)
    fill(P, H.flat(top), .60)
    fill(P, ir(.42, .50, 0, .02), .92)
    P.g *= 1 - .75 * P.mask(ir(.46, .20, .04, .66))
    for gx, gy, a, b in ((-.36, -.42, .25, .24), (.40, .42, .11, .11)):
        P.g *= 1 - P.mask(ir(a, b, gx, gy))
    P.g[:] = keep * (1 - m) + P.g * m
    lash = "-1.02,.30! -.86,-.30 -.38,-.98 .24,-1.16 .82,-.78 1.22,-.12! 1.02,.22! .74,-.50 .22,-.90 -.34,-.84 -.80,-.24"
    fill(P, E(curve(lash, True)), .93)
    P.line(e("1.02,.10 1.16,.16 1.30,.10"), 1.6 * k, .8, (.1, .6), wob=.1)
    P.line(e("1.02,.26 .90,.60 .58,.88 .16,1.03"), 1.7 * k, .8, (.15, .7), wob=.12)
    P.line(e("-.66,-1.18 -.20,-1.46 .32,-1.48 .86,-1.18"), 1.2 * k, .5, (.4, .4), wob=.12)


def draw_brow(P, H, side):
    f = H.f
    b = H.on(curve(f"{side*(f.eye_x-22)},{f.brow_y+5} {side*(f.eye_x-3)},{f.brow_y-4} {side*(f.eye_x+15)},{f.brow_y-5} {side*(f.eye_x+(31 if side > 0 else 22))},{f.brow_y+(5 if side > 0 else 1)}"))
    P.line(b, 2.6 * H.k, .62, (.3, .7), wob=.15)


def draw_head(P, H, guides=True):
    f, k = H.f, H.k
    L = lambda p, w, d, t=(.15, .2), **kw: P.line(p, w * .84 * k, d, t, wob=.3, **kw)
    g = (f.eye_y - f.eye_h * .5) / 146                        # mái dài tới sát mí trên của từng tỉ lệ
    def bang(a, b, w=2.1, d=.85, inner=(.35, .62), t=(.45, .1)):
        A, B = (curve(q) for q in (a, b))
        for q in (A, B):
            q[:, 1] = np.where(q[:, 1] > 0, q[:, 1] * g, q[:, 1])
        A, B = H.flat(A), H.flat(B)
        P.erase(np.vstack([A, B[::-1]]))
        L(A, w, d, t); L(B, w, d, t)
        for i, u in enumerate(inner):
            L(lerp(A, B, u)[6 + 5 * i:44 + 6 * i], w * .5, .42, (.3, .6))
    lock = lambda a, b, w=2.3, d=.88, inner=((.3, .1, .6), (.65, .35, .95)): _lock(P, H, a, b, w, d, inner)
    # tóc sau: khối lớn phía gần, khối nhỏ phía xa
    lock("60,60 134,140 140,250 150,340 184,430 214,520", "0,120 50,300 60,380 74,450 96,520", inner=((.12, .3, .9), (.3, .35, .95), (.5, .4, .9)))
    lock("-92,60 -112,160 -120,250 -138,340 -168,430 -196,520", "-88,120 -102,250 -114,340 -138,430 -162,520", inner=((.4, .4, .9),))
    dn = (96 - f.cheek)
    lock("-60,-10 -100,40 -111,110 -114,190 -108,262 -134,350!", f"-50,10 {-86+dn*.6:.0f},60 {-93+dn:.0f},120 {-92+dn:.0f},190 {-80+dn:.0f},270 -134,350!", 2.0, inner=((.5, .4, .85),))
    # cổ
    P.erase(H.flat("-34,280! 20,230! 78,190! 64,392! -30,392!"))
    L(H.flat("-24,298 -23,340 -30,392"), 2.2, .85, (.1, .3)); L(H.flat("45,284 47,330 53,392"), 2.4, .85, (.1, .3))
    P.hatch(H.flat(curve("-22,300 10,298 40,276 58,250 57,300 30,322 -22,330", True)), 60, 5.5 * k, 1.3 * k, .32)
    # mặt: má xa là đường bao tính từ khối quay, hàm gần vòng tới tai
    far = H.far_edge()
    cx = H.turn(0, 300)
    j = f.jaw
    ear = f.cheek * .745
    X = lambda u: cx + (ear - cx) * u
    near = curve(f"{far[-1,0]:.1f},299.6 {X(.13):.1f},299 {X(.32):.1f},291 {X(.54):.1f},274 {X(.745):.1f},249 {X(.88):.1f},217 {X(.96):.1f},180 {X(1):.1f},90")
    out = np.vstack([far, near])
    P.erase(H.flat(out))
    L(H.flat(far[18:]), 2.5, .92, (.15, .12)); L(H.flat(near[:138]), 2.7, .95, (.06, .3))
    if guides:
        b = dict(layer="b")
        L(H.on(np.array([[0, v] for v in np.linspace(60, 300, 40)])), 1.6, .5, (.05, .05), **b)
        for v in (f.brow_y, f.eye_y, f.nose_y, f.mouth_y):
            u = np.linspace(-.97, .93, 60)
            L(H.on(np.stack([u * H.W(v), np.full(60, v)], 1)), 1.4, .42, (.05, .05), **b)
    for side in (-1, 1):
        draw_eye(P, H, side)
    # mũi: chỉ đầu mũi và một vệt bóng, nhô ra khỏi mặt theo hướng quay
    n = H.turn(0, f.nose_y) - 11
    L(H.flat(f"{n+3},{f.nose_y-9} {n-3},{f.nose_y-2} {n+1},{f.nose_y+2} {n+5},{f.nose_y+2}"), 1.6, .72, (.6, .3))
    # miệng: cười mím, một nét chính nhấn ở hai khoé; bên xa ngắn lại
    mw, my = f.mouth_w / 2, f.mouth_y
    M = lambda q: H.on(curve(q) * (mw, mw) + (-5, my))
    L(M("-1.0,-.24 -.60,.02 -.16,.10 .10,.07 .55,.04 1.04,-.26"), 2.0, .92, (.2, .2), press=lambda u: .75 + .45 * np.abs(2 * u - 1))
    L(M("-.34,.62 0,.70 .34,.62"), 1.2, .36, (.4, .4))
    # lọn bên xa, lọn bên gần (trước tai), mái
    lock("20,-26 96,20 120,96 124,190 122,290 146,400!", "0,-16 58,40 77,110 79,190 80,290 146,400!", inner=((.25, .2, .8), (.5, .1, .6), (.75, .45, .95)))
    lock("6,-20 54,30 78,92 84,160 76,232 58,322!", f"0,-14 38,40 {54-dn*.6:.0f},100 {57-dn*.7:.0f},160 {57-dn*.7:.0f},232 58,322!", 1.9, inner=((.5, .35, .8),))
    bang("-34,-24 -76,10 -101,60 -111,112 -115,158!", "-24,-18 -56,34 -80,84 -95,124 -115,158!", inner=(.5,))
    bang("-6,-20 0,34 0,82 2,110 12,136!", "2,-22 20,30 30,78 26,110 12,136!", inner=())
    bang("-28,-18 -62,30 -84,80 -94,116 -106,146!", "-18,-16 -38,38 -54,84 -74,122 -106,146!", inner=(.6,))
    bang("-12,-18 -22,40 -32,84 -36,112 -36,142!", "-4,-22 4,34 4,78 -10,114 -36,142!", inner=(.45,))
    bang("-20,-16 -42,38 -56,82 -66,114 -82,138!", "-10,-18 -20,40 -30,86 -48,120 -82,138!", inner=(.6,))
    bang("0,-22 18,32 32,84 50,124 80,160!", "12,-26 54,18 76,70 85,116 80,160!", inner=(.3, .65))
    # vỏ tóc
    L(H.flat("-112,124 -115,66 -101,16 -69,-14 -26,-30 14,-32"), 2.7, .92, (.2, .15)); L(H.flat("-6,-32 42,-31 92,-9 130,38 147,100 146,170 140,250"), 2.9, .95, (.15, .3))
    L(H.flat("-8,-31 -13,-20 -18,-6"), 1.3, .5, (.1, .6))
    for side in (-1, 1):
        draw_brow(P, H, side)
    # má hồng: ba nét ngắn
    for x0, s in ((f.eye_x + 4, 1), (-f.eye_x - 2, -1)):
        for i in range(3):
            y = f.eye_y + f.eye_h * .5 + 17
            L(H.on(np.array([[x0 + (i * 7 - 4), y - 4], [x0 + (i * 7 - 8), y + 4]])), 1.1, .32, (.2, .4))


def _lock(P, H, a, b, w, d, inner):
    A, B = H.flat(a), H.flat(b)
    P.erase(np.vstack([A, B[::-1]]))
    P.line(A, w * .84 * H.k, d, (.15, .2), wob=.35)
    P.line(B, w * .84 * H.k, d, (.15, .2), wob=.35)
    for u, i, j in inner:
        q = lerp(A, B, u)
        P.line(q[int(len(q) * i):int(len(q) * j)], w * .5 * H.k, .42, (.3, .55), wob=.3)


def sheet(guides, cell=(700, 860)):
    out = Image.new("RGB", (cell[0] * 2 + 20, cell[1] * 2 + 20), (60, 60, 66))
    ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 72)
    for i, (n, f) in enumerate(FACES.items()):
        P = Paper()
        draw_head(P, Head(f, (330, 690), 1.88), guides)
        im = P.image(False).crop((0, 0) + cell)
        ImageDraw.Draw(im).text((24, 14), n, fill=(60, 60, 66), font=ft)
        out.paste(im, ((cell[0] + 20) * (i % 2), (cell[1] + 20) * (i // 2)))
    return out


if __name__ == "__main__":
    sheet("--guides" in sys.argv).save(sys.argv[1])
