"""cutout34: Sao góc 3/4 từ hình có sẵn, đứng đón gió. Dùng lại bộ cắt lớp + uốn mềm của cutout.py cho một tấm hình khác.

Hình nguồn (704x1248, sửa dáng từ hình gốc bằng Qwen-Image-Edit) để ở cache/refs/, không đưa lên git.
Lớp, từ sau ra trước: chân, tóc sau, thân (có khăn quấn và hai tay), đuôi khăn, đầu (có các lọn trước).

    python cutout34.py layers|still|film out [giây]"""
import importlib.util
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

_s = importlib.util.spec_from_file_location("cutout_34copy", Path(__file__).with_name("cutout.py"))
c = importlib.util.module_from_spec(_s)                      # bản riêng: đổi thông số ở đây không đụng cảnh vẫy tay
sys.modules["cutout_34copy"] = c
_s.loader.exec_module(c)
W, H, FPS, smooth, grow, patch = c.W, c.H, c.FPS, c.smooth, c.grow, c.patch
N = (1252, 704)                                              # hình nguồn đệm thêm 4 hàng cho đúng tỉ lệ 9:16
K = c.K = W / 704
c.Y, c.X = (np.mgrid[:H // c.Q + 12, :W // c.Q + 12].astype(np.float32)) * c.Q / K
c.SHIFT = 46                                                 # chừa khoảng trống phía trái, phía cô bé nhìn tới
c.CAM = (300, 420)
c.FACE, c.MID = (236, 240, 364, 300), 290
c.SKIN, c.ARCH = (203, 226, 248), 3.0
SRC = c.ROOT / "cache/refs/sao_34.png"

# các lọn trước: phía trên lọc theo màu, phần ngọn đè lên khăn áo khoanh tay cho gọn từng lọn
NEAR = [(355, 318), (398, 318), (391, 395), (348, 395), (358, 370)]
FAR = [(180, 270), (252, 270), (262, 345), (246, 394), (180, 394)]
TIPS = [[(354, 391), (349.5, 403), (344, 414), (339, 424), (333.5, 433), (341, 428), (346, 419.5), (352, 409.5), (357.5, 398), (359, 391)],
        [(360, 391), (358.5, 405), (356, 420), (352, 434), (346, 447), (336, 459), (344, 458), (352, 452.5), (362, 441.5), (370, 427), (377.5, 409), (381, 396), (382, 391)],
        [(381, 391), (381, 405), (377.5, 420), (371.5, 433), (365.5, 443), (370.5, 442), (377.5, 432), (383, 419), (387.5, 404), (389.5, 391)],
        [(221, 391), (221.5, 408), (224, 420), (229.5, 436.5), (236, 447), (246, 459), (243.5, 451), (240.5, 440), (237.7, 426), (236.5, 411), (242.6, 423), (241, 410), (241.8, 402), (245.5, 391)],
        [(209.5, 391), (210.5, 405), (212.5, 422), (218.5, 434), (224.5, 443), (225.5, 441.5), (220.5, 432), (216.5, 420), (216, 405), (220.5, 391)]]
JAW = [(170, 80), (560, 80), (560, 290), (476, 306), (430, 337), (393, 337), (380, 372), (322, 385), (296, 378), (262, 366), (254, 372), (247, 391), (180, 394)]
COAT = [(200, 476), (215, 455), (224, 442.5), (230, 437), (237, 434), (243.5, 436), (247.5, 446), (257, 460), (264, 476)]
BACK = [(394, 150), (520, 150), (600, 420), (600, 610), (500, 610), (440, 470), (394, 400)]
TAIL = [(309, 484), (336, 470), (384, 453), (390, 480), (376, 560), (368, 668), (278, 668), (279, 600), (284, 540), (295, 502)]
WRAP = [(250, 372), (275, 358), (300, 372), (362, 345), (366, 340), (422, 340), (456, 425), (388, 452), (340, 466), (290, 484), (250, 458), (240, 420)]
c.EYES = [dict(top=[(243, 269), (246, 260), (250, 256.5), (256, 255), (261, 256), (266, 259.5), (270, 265), (273, 270)],
               low=[(243, 271), (246, 270), (250, 263), (256, 260), (261, 259.5), (266, 262), (270, 267), (273, 272)],
               shut=[(243, 273), (246, 277), (250, 280), (256, 282), (261, 281.5), (266, 279.5), (270, 277), (273, 274)],
               end=[(243, 274), (246, 280), (250, 285), (256, 288.5), (261, 289.5), (266, 288), (270, 285), (273, 280)]),
          dict(top=[(308, 260), (312, 255.5), (318, 253.3), (326, 252.3), (334, 253.6), (342, 257.5), (350, 262), (355, 264), (359, 270)],
               low=[(308, 265), (312, 262), (318, 259), (326, 258), (334, 259), (342, 264), (348, 272), (353, 274), (359, 272)],
               shut=[(308, 270), (312, 274), (318, 278), (326, 281), (334, 281), (342, 279), (350, 275), (355, 272), (359, 270)],
               end=[(308, 275), (312, 283), (318, 287), (326, 289), (334, 289), (342, 286), (350, 281), (355, 276), (359, 273)])]
c.FLICKS = [[(245, 263), (250, 256), (252, 283), (249.5, 281), (245, 272)], [(346, 258), (357.5, 260), (357.5, 281), (346, 281)], [(305, 254), (315, 254), (315, 268), (305, 268)]]


def poly(pts, soft=0):
    m = np.zeros(N, np.uint8)
    cv2.fillPoly(m, [np.int32(np.array(pts, float) * 16)], 1, cv2.LINE_8, 4)
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), soft) if soft else m > 0


def curve(pts, n=40):
    """Đường cong trơn đi qua các điểm."""
    from scipy.interpolate import PchipInterpolator
    p = np.array(pts, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]
    return PchipInterpolator(d, p)(np.linspace(0, d[-1], n * len(p)))


def ribbon(pts, r=1.0, n=40):
    """Mặt nạ mịn của một nét vuốt: pts = (x, y, bề rộng)."""
    q = curve(pts, n)
    m = np.zeros((N[0] * 4, N[1] * 4), np.uint8)
    for x, y, w in q:
        cv2.circle(m, (round(x * 64), round(y * 64)), max(round(w * r * 32), 1), 255, -1, cv2.LINE_AA, 4)
    return cv2.resize(m, N[::-1], interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255


def picture():
    """Hình nguồn, túi áo làm bớt giống miếng dán, khe nền li ti ở cổ tay nhuộm màu áo."""
    a = cv2.imread(str(SRC))
    a = cv2.copyMakeBorder(a, 0, N[0] - len(a), 0, 0, cv2.BORDER_REPLICATE).astype(np.float32)
    yy, xx = np.mgrid[:N[0], :N[1]].astype(np.float32)
    chip = poly([(492, 926), (499.5, 926), (499.5, 939), (492, 939)]) & (a.min(2) > 70) & (a.max(2) - a.min(2) < 40)
    a[chip] = (34, 30, 60)
    m = np.zeros(N, np.uint8)
    cv2.polylines(m, [np.array([(379, 780), (360, 791), (413, 884), (432, 873)], np.int32)], False, 1, 5)
    soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .8)[..., None] * (.35 + .5 * smooth(yy, 800, 884))[..., None]
    return np.uint8(np.clip(a * (1 - soft) + patch(a, m > 0, 5) * soft, 0, 255))


def classes(a):
    f = a.astype(int)
    h, s, v = (cv2.cvtColor(a, cv2.COLOR_BGR2HSV)[..., i].astype(int) for i in range(3))
    d = np.linalg.norm(f - np.array([219, 220, 219]), axis=2)
    keep = poly([(394, 254), (426, 254), (426, 320), (394, 320)]) | poly([(240, 240), (362, 240), (362, 372), (300, 374), (262, 340), (248, 310)]) | poly([(272, 470), (322, 470), (312, 520), (268, 552)]) | poly([(462, 832), (578, 832), (578, 916), (556, 916), (520, 924), (490, 926), (462, 900)]) \
        | poly([(128, 805), (184, 822), (184, 905), (128, 890)])
    pale = (d < 26) | (s < 14) & (v > 170)
    _, lb, st, _ = cv2.connectedComponentsWithStats((pale & ~keep).astype(np.uint8), connectivity=4)
    bg = np.isin(lb, [i for i in range(1, len(st)) if st[i][4] > 5])
    _, lb = cv2.connectedComponents(((d < 9) | bg).astype(np.uint8), connectivity=4)
    bg |= lb == lb[5, 5]                                      # nền ăn sát vào mép cổ tay lông
    bg |= (poly([(448, 780), (472, 780), (469, 833), (454, 833)])) & (s < 60) & (v > 140)      # khe nền rất hẹp giữa tay và áo
    bg |= poly(BACK) & (np.mgrid[:N[0], :N[1]][0] > 322) & (s < 45) & (v > 150)                  # kẽ hở giữa các lọn tóc sau
    bg |= grow(bg, 1) & (s < 45) & (v > 120) & ~keep          # điểm lẫn nền ở sát viền: không để lại chấm nhạt
    return dict(bg=bg, teal=(h > 75) & (h < 105) & (s > 60), red=((h < 6) | (h > 168)) & (s > 120), hair=(h >= 3) & (h < 20) & (s > 75) & (v < 205) & ~bg, dark=v < 95)


def nearest(f, solid):
    """Mỗi điểm mang màu của điểm chắc chắn gần nhất."""
    _, lab = cv2.distanceTransformWithLabels((~solid).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    pick = np.zeros((lab.max() + 1, 3), np.float32)
    pick[lab[solid]] = f[solid]
    return cv2.GaussianBlur(pick[lab], (0, 0), 1.4)


@lru_cache(1)
def layers():
    a = picture()
    q = classes(a)
    f, al = c.matte(a, q["bg"])
    yy, xx = np.mgrid[:N[0], :N[1]]
    on = al > 0
    teal = cv2.morphologyEx(q["teal"].astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    red = cv2.morphologyEx(q["red"].astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    red &= ~(poly(JAW) & (yy < 425)) & ~(poly(NEAR) & (yy < 440)) & ~(poly(BACK) & (q["hair"] & ~grow(red & (xx < 440), 1)) & (cv2.cvtColor(a, cv2.COLOR_BGR2HSV)[..., 1] < 150))
    cloth = teal | red
    hair_zone = poly(NEAR) | poly(FAR)
    front = c.key(q["hair"] & hair_zone, q) & hair_zone & on
    _, lb, st, _ = cv2.connectedComponentsWithStats(front.astype(np.uint8), connectivity=8)
    front = np.isin(lb, [i for i in range(1, len(st)) if st[i][4] > 60])
    for tip in TIPS:
        front |= poly(tip) & on
    jaw = poly(JAW) & on & ~grow(teal, 1) & ~(grow(red, 2) & (yy > 420))
    head = jaw | front
    legs = (yy > 1070) & on & ~grow(red, 2) & (xx > 200) & (xx < 450)
    vest = grow(cloth, 1) | grow(cloth, 3) & (a.max(2) < 78)   # vải kèm đúng nét viền của nó, không kèm mép tóc
    back = poly(BACK) & on & ~vest & ~poly([(494, 563), (506, 564), (522, 583), (537, 594), (537, 640), (494, 640)])
    tail = grow(c.key(q["teal"] & poly(TAIL), q), 1) & grow(poly(TAIL), 1) & on
    body = on & ~(jaw & ~front) & ~front & ~legs & ~(poly(BACK) & ~vest) & ~((yy < 425) & ~grow(teal, 3))
    # vá chỗ sẽ hở khi lớp trên cử động
    under = patch(f, grow(front, 2) | grow(jaw, 2) & (yy > 320), 5)
    hid = poly(WRAP) & (front | jaw)
    spot = grow(tail, 3) & (yy > 484)                   # dưới đuôi khăn: màu vải áo sạch gần nhất, không kéo theo nét mực
    plain = cv2.erode((red & ~spot & (a.max(2) > 105)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    shirt = spot & (xx + .686 * yy < 645)
    coat = nearest(f, plain)
    coat[shirt] = (222, 232, 236)
    lines = [[(294, 513, 1.8), (306, 495.5, 1.8), (319, 476.5, 1.8)], [(273, 585, 2.2), (277.5, 615, 2.4), (281, 650, 2.6), (282, 690, 2.6)], [(275, 588, 1.6), (285, 577.5, 1.8), (300, 566, 1.6)],
             [(341, 600, 1.3), (342, 640, 1.4), (342.5, 680, 1.4)]]
    m = np.max([ribbon(x) for x in lines], 0) * spot[..., None]      # nét ve áo, nẹp cúc, ly áo chạy tiếp vào dưới khăn
    under = np.where(spot[..., None], coat * (1 - m) + np.float32([30, 26, 52]) * m, under)
    hid |= grow(body | hid, 4) & (tail | front | jaw) & (yy > 372)
    hid &= ~(grow(q["bg"], 3) & (yy < 440))
    # vai áo sau lọn tóc trái: nối lại vải và nét vai; bên trái vòng khăn không giữ gì khác
    left = (xx < 262) & (yy > 392) & (yy < 476)
    edge = poly(np.vstack([curve([(254, 399.5), (246.5, 409), (243, 419), (242.6, 430), (244, 437), (248, 447.5), (257, 460), (268, 474)]), [(300, 474), (300, 380), (254, 380)]]))
    fill = left & poly(COAT) & ~edge & grow(front, 3)
    under = np.where(fill[..., None], nearest(f, plain), under)
    ln = ribbon([(226, 441, 1.4), (230, 437, 1.9), (237, 433.8, 1.9), (244, 436.5, 1.7)]) * (~edge)[..., None]
    under = under * (1 - ln) + np.float32([24, 20, 44]) * ln
    seen = edge | poly(COAT) | (ln[..., 0] > .4)
    hid = np.where(left, (hid | fill | (ln[..., 0] > .4)) & seen, hid)
    body = np.where(left, body & seen & ~fill, body)
    _, lb, st, _ = cv2.connectedComponentsWithStats((body | hid).astype(np.uint8), connectivity=4)
    crumb = np.isin(lb, [i for i in range(1, len(st)) if st[i][4] < 400])
    body, hid = body & ~crumb, hid & ~crumb
    hid |= grow(hid, 2) & body                                # chồng mép: hai mặt nạ mềm không để lại khe sáng
    low = 560 + (xx - 505) * .9                               # chân mảng tóc vuốt chéo về phía ngọn
    back &= ~(grow(cloth, 8) & (yy > low))
    ext = grow(back, 3) & grow(cloth, 3) & (yy > 338) & (yy < low) & (xx > 396) & ~q["bg"]
    solid = cv2.erode((back & q["hair"] & ~q["dark"]).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    far = nearest(f, solid) * .9
    bk = np.where((ext | back & grow(cloth, 5))[..., None], far, f)
    bk = np.where((grow(ext, 2) & back & ~grow(cloth, 5))[..., None], f, bk)
    lext = grow(legs, 16) & (yy > 1060) & (yy < 1142) & ~q["bg"] & (xx > 214) & (xx < 436)
    lsolid = cv2.erode(legs.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    lg = np.where((lext & ~lsolid)[..., None], nearest(f, lsolid), f)
    size = (W, H)
    full = lambda m, i=cv2.INTER_CUBIC: cv2.resize(m, (W, round(N[0] * K)), interpolation=i)[:H]
    big, AL = c.matte(full(a), q["bg"])
    big = np.clip(big + .6 * (big - cv2.GaussianBlur(big, (0, 0), 1.5)), 0, 255)
    thin = np.clip((AL - .75) / .22, 0, 1)[..., None]
    big = big * thin + cv2.erode(big, np.ones((5, 5), np.uint8)) * (1 - thin)
    wisp = full(ribbon([(233, 296, 5), (221, 340, 6), (213, 378, 5), (211, 392, 4)])[..., 0])[..., None]
    big = big * (1 - wisp) + np.float32([58, 74, 112]) * wisp      # sợi tóc bay mảnh: giữ một màu tóc suốt chiều dài
    up = lambda m: np.clip(cv2.GaussianBlur(full(np.float32(m)), (0, 0), .8), 0, 1)
    none, done = np.zeros(N, bool), {}
    for n, rgb, own, add in (("legs", lg, legs, lext), ("back", bk, back, ext | grow(ext, 2) & back), ("body", under, body, hid), ("tail", None, tail, none), ("head", None, head, none)):
        m = up(own | grow(own, 3) & q["bg"]) * AL
        col = big
        if rgb is not None:
            ch = up((np.abs(rgb - f).max(2) > 3) & ~q["bg"] | add)[..., None]
            col = big * (1 - ch) + full(np.float32(rgb)) * ch
        m = np.maximum(m, up(add))[..., None]
        done[n] = np.dstack([np.clip(col, 0, 255) * m, m * 255]).astype(np.float32)
    # tóc khuất sau vai: chép chính các lọn thật, dịch vào trong và trầm hơn, nên có sợi và có ngọn
    b, hide = done["back"], (1 - up(q["bg"]))[..., None] * smooth(c.YY, 338 * K, 352 * K)[..., None] * (c.XX > 396 * K)[..., None]
    for dx, dy, k in ((-17, -9, .84), (-34, -20, .72)):
        u = cv2.warpAffine(done["back"], np.float32([[1, 0, dx * K], [0, 1, dy * K]]), (W, H)) * hide * np.float32([k, k, k, 1])
        b = b + u * (1 - b[..., 3:4] / 255)
    done["back"] = np.float32(b)
    assert done["body"].shape[:2] == size[::-1]
    return done


# ------------------------------------------------------------ chuyển động: gió nổi, cô bé khẽ nhắm mắt, rồi lặng
def gust(t, T):
    return float(.30 + .85 * smooth(t, .20 * T, .48 * T) * (1 - smooth(t, .60 * T, .92 * T)))


def rest(t, T):
    return float(smooth(t, .36 * T, .50 * T) * (1 - smooth(t, .64 * T, .82 * T)))


def lid(t, T):
    k = float(smooth(t, .43 * T, .43 * T + .18) * (1 - smooth(t, .60 * T, .60 * T + .24)))
    for b in (.9, T - .85):
        d = t - b
        k = max(k, float(smooth(d, 0, .07) * (1 - smooth(d, .10, .23))))
    return k


def push(t, T):
    u = float(np.clip(t / T, 0, 1))
    return 1 + .035 * u * u * (3 - 2 * u)


def frame_layers(t, T):
    L, g, q = layers(), gust(t, T), rest(t, T)
    w = 2 * np.pi * t / 2.3
    breath = np.sin(2 * np.pi * t / 3.1)

    def hair(x, y):
        """Gió từ trái sang: tóc sau bay nhiều, lọn trước ít hơn; ngọn trễ sau gốc."""
        s = smooth(y, 312, 590) * (.52 + .48 * smooth(x, 385, 450))
        ph = w - (y - 312) / 85
        dx = s * g * (18 + 9.0 * np.sin(ph) + 3.2 * np.sin(2.3 * ph + 1))
        fr = smooth(y, 225, 285) * (1 - smooth(x, 212, 236)) * (1 - smooth(y, 285, 330))      # đuôi mái ngoài cùng
        return dx + fr * g * (3.0 + 2.8 * np.sin(w * 1.3 - y / 40)), -.16 * dx

    def head(x, y):
        dx, dy = c.rot(x, y, 335, 392, (-1.5 * q + .35 * np.sin(2 * np.pi * t / 4.2)) * (1 - .9 * smooth(y, 350, 470)))
        hx, hy = hair(x, y)
        return dx + hx, dy + hy

    def tail(x, y):
        k = smooth(y, 478, 650)
        return c.rot(x, y, 352, 462, -k * g * (4.0 + 2.8 * np.sin(w - .8 - (y - 470) / 95)))

    def body(x, y):
        """Vạt áo lay nhẹ theo gió, hai tay buông đung đưa rất nhỏ."""
        k = smooth(y, 760, 1090) * smooth(x, 165, 235) * (1 - smooth(x, 400, 492))
        arm = smooth(y, 560, 900) * (2.6 * smooth(x, 432, 470) + 1.8 * (1 - smooth(x, 158, 190)))
        return k * g * (6.0 + 6.5 * np.sin(w - 1.2 - x / 70)) + arm * g * (1.0 + np.sin(w - .5)), 0 * y

    def legs(x, y):
        return 0 * x, 0 * y

    def move(base):
        def d(x, y):
            a, b = base(x, y)
            k, s = 1 - smooth(y, 440, 800), 1 - smooth(y, 420, 1230)
            return a + .35 * breath * k + 2.0 * q * s, b - 1.6 * breath * k
        return d

    k = lid(t, T)
    face = c.blink(L["head"], k) if k > .02 else L["head"]
    if q > .01:
        face = face.copy() if face is L["head"] else face
        for cx, cy, r in ((264, 303, 9), (333, 300, 14)):
            x0, x1, y0, y1 = (round(v * K) for v in (cx - 30, cx + 30, cy - 20, cy + 20))
            m = np.exp(-((c.XX[y0:y1, x0:x1] / K - cx) / r) ** 2 - ((c.YY[y0:y1, x0:x1] / K - cy) / 8) ** 2)[..., None] * .4 * q
            p = face[y0:y1, x0:x1, :3]
            face[y0:y1, x0:x1, :3] = p * (1 - m * np.clip((p[..., 2:3] - 175) / 40, 0, 1) * np.float32([.24, .22, .02]))
    if face is not L["head"]:
        c._BOX[id(face)] = c.box(L["head"])
    z = push(t, T)
    return [c.warp(im, move(d), zoom=z) for im, d in ((L["legs"], legs), (L["back"], head), (L["body"], body), (L["tail"], tail), (face, head))]


def snow(im, t, T, near):
    """Tuyết bị gió đẩy xiên: độ dời ngang là tích phân của sức gió."""
    q = c.flakes()
    lay = np.zeros((H, W), np.float32)
    ts = np.linspace(0, t, 40)
    drift = np.trapezoid([gust(u, T) for u in ts], ts) * 250
    for x, y, s, k, p, a in zip(*(q[n] for n in "xyskpa")):
        if (s > 5) != near:
            continue
        xx = (x + drift * (.6 + s / 7) + 14 * np.sin(1.7 * t + p) + 60) % (W + 120) - 60
        yy = (y + (150 + 34 * s) * t + 40) % (H + 80) - 40
        cv2.circle(lay, (int(xx * 16), int(yy * 16)), int(s * 16), float(a), -1, cv2.LINE_AA, 4)
    lay = cv2.GaussianBlur(lay, (0, 0), 3 if near else 1.8)[..., None]
    return im * (1 - lay) + np.array([250, 246, 244], np.float32) * lay


@lru_cache(1)
def tint():
    """Đèn chính ở bên trái: phía trái ấm sáng, phía phải ngả lam và trầm; đèn sau bên phải hắt nhẹ vào mép tóc."""
    side = (1 - smooth(c.XX, 230, 800))[..., None]
    low = 1 - .20 * smooth(c.YY, 850, 1900)[..., None]
    back = np.exp(-((c.XX - 940) / 170) ** 2 - ((c.YY - 860) / 560) ** 2)[..., None] * .75
    base = np.array([.84, .78, .80]) * (1 - side) + np.array([.80, .95, 1.06]) * side
    return np.float32((base * (1 - back) + np.array([.79, .92, 1.02]) * back) * low)


c.layers, c.push, c.frame_layers, c.snow, c.tint = layers, push, frame_layers, snow, tint
frame, film = c.frame, c.film

if __name__ == "__main__":
    cmd, out = sys.argv[1:3]
    T = 6.0
    if cmd == "layers":
        cv2.imwrite(out, c.sheet())
    elif cmd == "still":
        cv2.imwrite(out, frame(float(sys.argv[3]) if len(sys.argv) > 3 else 1.0, T))
    else:
        film(out, float(sys.argv[3]) if len(sys.argv) > 3 else T)
