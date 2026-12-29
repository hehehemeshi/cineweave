"""cutout: cho một tấm hình nhân vật có sẵn cử động (cắt lớp + uốn mềm), không vẽ lại nét nào của hình.

Hình nguồn để ở cache/refs/ (không đưa lên git). Lớp, từ sau ra trước: tóc sau, thân, đuôi khăn, đầu, tay vẫy.
Chớp mắt: tách hàng mi trượt xuống, mí là da nối trên-dưới; đừng kéo giãn điểm ảnh của mắt (méo mí).
Mỗi lớp uốn bằng một trường dịch chuyển trơn: gốc bằng 0 nên chỗ nối không hở; phần bị che được vá ở lớp dưới.

    python cutout.py layers out.png            soi từng lớp
    python cutout.py still out.png [giây]      một khung
    python cutout.py film out.mp4 [số giây]    60 hình/giây"""
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "cache/refs/sao_wave.png"
W, H, FPS = 1080, 1920, 60
K = W / 756                                                  # hình nguồn 756x1344 -> khung phim
cv2.setNumThreads(1)


def poly(pts, soft=0):
    m = np.zeros((1344, 756), np.uint8)
    cv2.fillPoly(m, [np.array(pts, np.int32)], 255)
    m = m.astype(np.float32) / 255
    return cv2.GaussianBlur(m, (0, 0), soft) if soft else m


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grow(m, r):
    return cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))) > 0


def classes(a):
    """Nền, tóc, da, len xanh, áo đỏ theo màu."""
    lab = cv2.cvtColor(a, cv2.COLOR_BGR2LAB).astype(np.float32)
    d = np.linalg.norm(lab - lab[5:60, 5:200].reshape(-1, 3).mean(0), axis=2)
    _, lb, st, _ = cv2.connectedComponentsWithStats((d < 7).astype(np.uint8), connectivity=4)
    fur = (poly([(545, 500), (675, 500), (675, 620), (545, 620)]) + poly([(75, 920), (203, 920), (203, 1035), (75, 1035)])) > 0
    keep = fur | (poly([(270, 230), (480, 230), (480, 400), (270, 400)]) > 0) | (poly([(330, 505), (420, 505), (390, 600), (370, 600)]) > 0)
    bg = np.isin(lb, [i for i in range(1, len(st)) if st[i][4] > 5]) & ~keep | (lb == lb[5, 5])
    near = grow(bg, 2) & (d < 16) & ~keep                    # khe hẹp giữa hai nét: nền bị nhiễm màu viền
    bg |= near & (d < 11)
    bg[1190:1260, 606:665] |= d[1190:1260, 606:665] < 60     # dấu của công cụ tạo hình nằm trên nền: thay cùng với nền
    h, s, v = (cv2.cvtColor(a, cv2.COLOR_BGR2HSV)[..., i].astype(int) for i in range(3))
    bg |= (s < 32) & (v > 160) & ~keep                       # vụn nền còn kẹt giữa ngón tay, lọn tóc, khe tay áo
    return dict(bg=bg, teal=(h > 70) & (h < 105) & (s > 45), red=((h < 6) | (h > 168)) & (s > 120),
                hair=(h >= 6) & (h < 20) & (s > 75) & (v < 200) & ~bg, dark=v < 105)


G = np.array([215, 215, 215], np.float32)


def up(m):
    return cv2.resize(m.astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)


def matte(a, bg, rng=150):
    """Độ đục và màu thật ở mép (gỡ phần xám nền đã trộn vào viền). Phóng to rồi mới gỡ thì mép mịn, không răng cưa."""
    f = a.astype(np.float32)
    al = np.clip((np.linalg.norm(f - G, axis=2) - 12) / rng, 0, 1)
    k = a.shape[0] / 1344
    near = cv2.resize(bg.astype(np.float32), a.shape[1::-1], interpolation=cv2.INTER_LINEAR)
    near = np.clip(cv2.GaussianBlur(cv2.dilate(near, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(4 * k) | 1,) * 2)), (0, 0), .7) * 1.3, 0, 1)
    al = 1 - near * (1 - al)
    t = al[..., None]
    return np.clip((f - G * (1 - t)) / np.maximum(t, .2), 0, 255), al.astype(np.float32)


def key(mask, c, ink=2):
    """Lớp = các điểm cùng màu + viền sẫm sát cạnh."""
    m = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
    return m | (grow(m, ink) & c["dark"]) | grow(m, 1)


def patch(f, hole, r=4):
    return cv2.inpaint(np.uint8(np.clip(f, 0, 255)), hole.astype(np.uint8) * 255, r, cv2.INPAINT_TELEA).astype(np.float32)


LOCKS = [[(272, 285), (310, 285), (306, 370), (312, 420), (325, 470), (326, 500), (308, 498), (276, 486), (266, 420)],
         [(458, 318), (508, 318), (508, 392), (510, 455), (500, 495), (447, 512), (462, 425), (467, 373)]]
TAIL = [(400, 512), (436, 506), (466, 488), (494, 462), (504, 480), (514, 600), (516, 735), (412, 735)]
CREASE = [(551, 583), (549, 600), (548, 621), (540, 640), (533, 652), (531, 668), (532, 712), (536, 742)]
ARM = CREASE + [(548, 775), (640, 780), (690, 600), (720, 340), (548, 340), (556, 430), (564, 498), (561, 512), (557, 526), (553, 540), (547, 556), (545, 572)]
BACK = [[(330, 225), (330, 425), (262, 440), (238, 452), (212, 462), (186, 480), (176, 520), (168, 570), (162, 625), (100, 640), (100, 480), (150, 380), (215, 225)],
        [(436, 225), (575, 225), (560, 330), (545, 478), (522, 464), (498, 440), (436, 425)]]


@lru_cache(1)
def layers():
    a = cv2.imread(str(SRC))
    c = classes(a)
    f, al = matte(a, c["bg"])
    lock = np.maximum(poly(LOCKS[0]), poly(LOCKS[1])) > 0
    front = grow(key(c["hair"] & lock, c) & grow(lock, 2), 2) & ~c["bg"]          # mang theo 2 điểm vải sát mép: không rơi mẩu viền xuống lớp dưới
    yy, xx = np.mgrid[:1344, :756]
    # đầu: mọi thứ phía trên đường khăn/cằm, cộng hai lọn trước
    jaw = poly([(200, 60), (560, 60), (560, 300), (508, 330), (470, 352), (452, 356), (440, 372), (414, 396), (376, 405), (352, 396), (326, 378), (308, 352),
                (272, 352), (240, 300), (200, 300)]) > 0
    head = (jaw | front) & ~c["bg"]
    head |= jaw & (al > 0)
    arm = (poly(ARM) > 0) & (al > 0)
    tail = key(c["teal"] & (poly(TAIL) > 0), c) & grow(poly(TAIL) > 0, 1)
    tail = grow(tail, 2) & (poly(TAIL) + (yy > 520) > 0) & ~c["bg"]
    zone = np.maximum(poly(BACK[0]), poly(BACK[1])) > 0
    cloth = cv2.morphologyEx((c["red"] | c["teal"]).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    back = zone & (al > 0) & ~grow(cloth, 3)                 # vùng khoanh trừ vải: không sót lỗ ở chỗ tóc sáng
    # thân: vá dưới lọn tóc, dưới cằm, dưới đuôi khăn, dưới tay
    behind = back & ~grow(front, 1)
    body_a = al * ~arm * ~(behind | (jaw & ~front))
    body_a *= ~((yy < 440) & ~(c["teal"] | grow(c["teal"], 3) | front | (poly([(312, 378), (446, 378), (446, 430), (312, 430)]) > 0)))
    neck = jaw & (yy > 345) & (xx > 300) & (xx < 470)
    body = patch(f, grow(front, 2) & (yy > 340) | grow(jaw, 2) & (yy > 335))
    hid = (front & (yy > 375)) | neck
    body_a = np.where(hid, 1, body_a)
    under = patch(body, grow(tail, 3), 6)
    # ống tay phía sau cẳng tay: vải đỏ kéo dài dưới lớp tay, có đường viền ngoài
    sl = poly([(550, 526), (555, 548), (559, 572), (563, 600), (567, 640), (570, 700), (569, 752), (536, 745), (520, 700), (530, 640), (545, 580), (546, 540)], .7)
    fill = patch(under, grow(arm, 5), 9)
    sf = cv2.GaussianBlur((sl * grow(arm, 4)).astype(np.float32), (0, 0), .8)[..., None]
    under = under * (1 - sf) + fill * sf
    body_a = np.where(grow(arm, 6) & (sl < .5) & (xx > 550) & (yy < 748), 0, body_a)          # lông gấu áo không sót lại ở lớp thân
    own_body = (body_a > .3) & ~hid & ~(grow(arm, 2) & (sl > .5))
    hid_body = np.maximum(hid, sl * grow(arm, 2))
    hid_body = np.maximum(hid_body, grow(own_body, 5) & ~own_body & (arm & (xx < 546) | tail | front | jaw) & ~grow(c["bg"], 2) & (yy > 375))      # lấn dưới lớp trên: nối không hở
    hid_body = np.maximum(hid_body, grow(hid_body > .5, 3) & own_body)
    ln = np.zeros((1344, 756), np.uint8)
    cv2.polylines(ln, [np.array([(551, 528), (555, 548), (559, 572), (563, 600), (567, 640), (570, 700), (569, 750)], np.int32) * 8], False, 255, 2, cv2.LINE_AA, 3)
    ln = cv2.GaussianBlur(ln / 255 * grow(arm, 2), (0, 0), .5)[..., None]
    under = under * (1 - ln) + np.array([40, 28, 62]) * ln
    # tóc sau kéo dài vào dưới khăn và áo
    solid = cv2.erode((back & c["hair"]).astype(np.uint8), np.ones((3, 3))) > 0
    near_cloth = grow(cloth & ~arm, 5)
    ext = grow(back, 18) & near_cloth & (yy > 330) & ((xx < 330) | (xx > 436)) & ~arm
    ext &= ~((yy > 470) & (xx > 250)) & (yy < 596)
    _, lab = cv2.distanceTransformWithLabels((~solid).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    pick = np.zeros((lab.max() + 1, 3), np.float32)
    pick[lab[solid]] = f[solid]
    far = cv2.GaussianBlur(pick[lab], (0, 0), 1.6)           # mỗi điểm lấn vào dưới áo mang màu lọn tóc gần nhất
    use = ext & (~(back & c["hair"]) | c["dark"] & grow(cloth, 9))          # nét viền áo dính vào tóc cũng thay bằng màu tóc
    bk = np.where(use[..., None], far, f)
    big, AL = matte(cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC), c["bg"])
    big = np.clip(big + .6 * (big - cv2.GaussianBlur(big, (0, 0), 1.4)), 0, 255)     # bù độ mềm do phóng 1,43 lần
    none = np.zeros_like(al)
    done = {}
    for n, rgb, own, add in (("back", bk, back, ext), ("body", under, own_body, hid_body), ("tail", None, tail, none), ("head", None, head, none), ("arm", None, arm, none)):
        own = own.astype(bool)
        own = own | (grow(own, 3) & c["bg"])                  # mặt nạ lấn ra nền để không xén mất viền ngoài
        m = np.clip(cv2.GaussianBlur(up(own), (0, 0), .8), 0, 1) * AL
        col = big
        if rgb is not None:                                   # chỗ đã vá lấy màu vá, còn lại lấy hình gốc
            ch = np.clip(cv2.GaussianBlur(up((np.abs(rgb - f).max(2) > 3) & ~c["bg"] | add.astype(bool)), (0, 0), .8), 0, 1)[..., None]
            col = big * (1 - ch) + cv2.resize(np.float32(rgb), (W, H), interpolation=cv2.INTER_CUBIC) * ch
        m = np.maximum(m, np.clip(cv2.GaussianBlur(up(add), (0, 0), .8), 0, 1))[..., None]
        done[n] = np.dstack([np.clip(col, 0, 255) * m, m * 255]).astype(np.float32)
    return done


# ------------------------------------------------------------ chuyển động
YY, XX = np.mgrid[:H, :W].astype(np.float32)
Q = 8                                                        # trường uốn trơn nên tính trên lưới thưa rồi phóng lên
Y, X = (np.mgrid[:H // Q + 12, :W // Q + 12].astype(np.float32)) * Q / K       # toạ độ theo hình nguồn


SHIFT = -26                                                  # dịch cả nhân vật (điểm ảnh khung phim)


def warp(img, disp, it=5):
    """disp(x, y) -> (dx, dy) theo điểm ảnh nguồn; lấy ảnh ngược bằng lặp điểm bất động."""
    qx, qy = X.copy(), Y.copy()
    for _ in range(it):
        dx, dy = disp(qx, qy)
        qx, qy = X - dx, Y - dy
    y0, y1, x0, x1 = box(img)
    gx, gy = np.meshgrid(np.arange(x0, x1, dtype=np.float32) / Q, np.arange(y0, y1, dtype=np.float32) / Q)
    mx, my = (cv2.remap((q * K).astype(np.float32), gx, gy, cv2.INTER_LINEAR) for q in (qx, qy))
    p = cv2.remap(img, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    a, b = x0 + SHIFT, x1 + SHIFT
    return (y0, y1, max(a, 0), min(b, W)), p[:, max(-a, 0):p.shape[1] - max(b - W, 0)]


_BOX = {}


def box(img, pad=90):
    """Khung bao của lớp, chừa chỗ cho phần uốn ra ngoài."""
    if id(img) not in _BOX:
        ys, xs = np.where(img[..., 3] > 2)
        _BOX[id(img)] = max(ys.min() - pad, 0), min(ys.max() + pad, H), max(xs.min() - pad, 0), min(xs.max() + pad, W - SHIFT)
    return _BOX[id(img)]


def rot(x, y, cx, cy, deg):
    """Độ dời do quay quanh (cx, cy); deg có thể là trường (quay từng phần)."""
    a = np.radians(deg)
    u, v = x - cx, y - cy
    c, s = np.cos(a), np.sin(a)
    return u * c - v * s - u, u * s + v * c - v


def pose(t, T):
    """Các góc theo thời gian. Vẫy: vào chậm, ba nhịp, tắt dần; đầu nghiêng theo, tóc và khăn trễ sau."""
    a, b = .25, T - .45
    u = np.clip((t - a) / (b - a), 0, 1)
    beats = max(round((b - a) * 1.25), 1)
    env = smooth(t, a, a + .5) * (1 - smooth(t, b - .9, b)) * (1 + .16 * np.sin(2 * np.pi * u * 1.5 + .6) - .22 * u)
    ph = 2 * np.pi * beats * (u + .035 * np.sin(2 * np.pi * u))                 # nhịp không đều tăm tắp
    beat = lambda lag: env * np.sin(ph - lag)
    return dict(fore=8.6 * beat(0) - 1.5 * env, hand=6.5 * beat(.7), tips=4.5 * beat(1.25), sway=beat(.35),
                head=1.5 * smooth(t, .1, .9) * (1 - smooth(t, T - .9, T - .1)) + .5 * beat(1.0),
                breath=np.sin(2 * np.pi * t / T * round(T / 3.2)), wind=2 * np.pi * t / T, n=max(round(T / 2.6), 1))


# mỗi mắt: mép trên hàng mi, mép dưới hàng mi, đường mi khi nhắm, mép dưới mắt (toạ độ hình nguồn)
EYES = [dict(top=[(304, 275), (311, 275), (315, 270), (320, 266.5), (330, 262), (340, 261.3), (350, 263.3), (357, 267), (363, 273)],
             low=[(304, 278), (311, 280), (315, 283), (318, 276), (326, 271), (334, 270), (346, 270), (352, 272), (358, 277), (363, 281)],
             shut=[(304, 281), (311, 284), (320, 290), (330, 294), (340, 295), (350, 293), (357, 289), (363, 284)],
             end=[(304, 283), (313, 288), (320, 295), (328, 300), (340, 301.5), (350, 299), (358, 292), (363, 284)]),
        dict(top=[(414, 287), (419, 282), (427, 278), (436, 276.5), (445, 279), (452, 284), (457, 288.5), (460, 296), (465, 299)],
             low=[(414, 292), (420, 286), (426, 284), (436, 284), (443, 286), (449, 292), (452, 306), (456, 304), (460, 302), (465, 302)],
             shut=[(414, 294), (420, 301), (428, 306), (436, 308), (445, 307), (453, 303), (460, 298), (465, 295)],
             end=[(410, 300), (414, 306), (418, 312), (428, 315), (436, 316.5), (446, 316), (454, 310), (460, 303), (465, 299)])]


@lru_cache(1)
def eyes():
    """Chuẩn bị chớp mắt: hàng mi tách riêng từ hình, và mí (da nối từ phía trên xuống phía dưới mắt)."""
    big = layers()["head"][..., :3]
    out = []
    for e in EYES:
        x0, x1 = e["top"][0][0] + (3 if e is EYES[0] else -3), e["top"][-1][0] + (3 if e is EYES[0] else -2)
        a, b = round(x0 * K), round(x1 * K)
        y0 = round((min(p[1] for p in e["top"]) - 8) * K)
        y1 = round((max(p[1] for p in e["end"]) + 8) * K)
        xs = np.arange(a, b)
        c = {k: np.interp(xs / K, *zip(*e[k])) * K - y0 for k in ("top", "low", "shut", "end")}
        c = {k: cv2.GaussianBlur(np.float32(v)[None], (0, 0), 4.5)[0] for k, v in c.items()}
        im = big[y0:y1, a:b].copy()
        yy = np.arange(y1 - y0, dtype=np.float32)[:, None]
        n = np.arange(b - a)
        t = np.clip((yy - (c["top"] - 3)) / (c["end"] - c["top"] + 6), 0, 1)
        # màu da: lấy trung vị da sạch ngay trên mí và ngay dưới mắt, không dính nét mí hay tóc
        def clean(y, d):
            v = np.concatenate([im[np.clip((y + d * k).astype(int), 0, len(im) - 1), n] for k in range(1, 7)])
            m = v.sum(1)
            return np.median(v[m > np.percentile(m, 45)], 0)
        skin = clean(c["top"] - 3, -1) * (1 - t[..., None]) + clean(c["end"] + 2, 1) * t[..., None]
        lum = im.mean(2)
        ink = np.clip((165 - lum) / 70, 0, 1) * np.clip(yy - c["top"] + 3, 0, 1) * np.clip(c["low"] - yy + 1.5, 0, 1)
        u = (n / (b - a - 1) * 2 - 1)
        side = 1 if x0 > 380 else -1                          # khoé ngoài: che cao hơn để không sót sợi mi lẻ
        cover = c["top"] - 4 - 9 * smooth(side * u, .45, .95)
        shape = np.float32(1.2 + 4.6 * np.clip(1 - np.abs(u) ** 2.4, 0, 1)) * K / 1.43
        out.append(dict(at=(y0, y1, a, b), c=c, im=im, skin=np.float32(skin), ink=np.float32(ink), yy=yy, cover=np.float32(cover), shape=shape, u=u))
    return out


def blink(img, k):
    """Khép mắt k (0 mở, 1 nhắm): hàng mi của hình trượt xuống, mí che phía trên; không kéo giãn điểm ảnh nào của mặt."""
    img = img.copy()
    for e in eyes():
        y0, y1, a, b = e["at"]
        c, yy = e["c"], e["yy"]
        mid = (c["top"] + c["low"]) / 2
        now = mid + k * (c["shut"] - mid)
        bot = c["end"] - k * (c["end"] - c["shut"])
        see = np.clip(yy - now + .5, 0, 1) * np.clip(bot - yy + 1.5, 0, 1)          # phần mắt còn thấy
        zone = np.clip((yy - e["cover"]) / 2, 0, 1) * np.clip(c["end"] + 2 - yy, 0, 1)
        x = np.arange(b - a, dtype=np.float32)
        zone = zone * np.clip(np.minimum(x, b - a - 1 - x) / 6, 0, 1)
        wide = np.maximum(c["low"] - c["top"], 3)
        wide = wide + smooth(k, 0, .6) * (e["shape"] - wide)     # hàng mi mảnh dần và gọn hai đầu khi khép
        wide = wide * np.clip((1.02 - np.abs(e["u"])) / .22, .18, 1)
        ink = np.clip((wide / 2 - np.abs(yy - now)) / 1.3 + .5, 0, 1) * np.clip((.93 - np.abs(e["u"])) / .06, 0, 1)
        ink = np.float32(ink)[..., None]
        lash = np.array([24, 30, 50], np.float32)
        lid = e["skin"] * (1 - .05 * np.clip(1 - np.abs(yy - now) / 14, 0, 1)[..., None])
        out = e["im"] * see[..., None] + lid * (1 - see[..., None])
        out = e["im"] * (1 - zone[..., None]) + out * zone[..., None]
        out = out * (1 - ink) + lash * ink
        q = float(smooth(k, 0, .14))
        out = e["im"] * (1 - q) + out * q
        img[y0:y1, a:b, :3] = out
    return img


def lid(t, T):
    """Chớp: khép nhanh 0,07 s, giữ 0,03 s, mở chậm hơn 0,13 s."""
    k = 0.0
    for b in np.arange(1.15, T - .4, 2.9):
        d = t - b
        k = max(k, float(smooth(d, 0, .07) * (1 - smooth(d, .10, .23))))
    return k


def frame_layers(t, T):
    L, p = layers(), pose(t, T)

    def hair_sway(x, y):
        s = smooth(y, 330, 620) * (1 + .5 * (x < 230))
        ph = p["wind"] * p["n"] - (y - 330) / 110
        return s * (6.5 * np.sin(ph) + 2.0 * np.sin(2 * ph + 1)), 0 * y

    def head(x, y):
        k = 1 - .85 * smooth(y, 385, 520)
        dx, dy = rot(x, y, 372, 418, p["head"] * k)
        hx, hy = hair_sway(x, y)
        return dx + hx, dy + hy

    def tail(x, y):
        k = smooth(y, 505, 725)
        dx, dy = rot(x, y, 458, 500, 2.1 * k * np.sin(p["wind"] * p["n"] - .9 - (y - 500) / 130))
        return dx, dy

    def arm(x, y):
        dx, dy = rot(x, y, 566, 722, p["fore"] * (1 - smooth(y, 628, 752)))
        hx, hy = rot(x, y, 612, 548, p["hand"] * (1 - smooth(y, 512, 556)))
        fx, fy = rot(x, y, 612, 470, p["tips"] * (1 - smooth(y, 390, 480)))
        return dx + hx + fx, dy + hy + fy

    def body(x, y):
        """Thân: vai theo tay một chút ở phía tay vẫy."""
        return 0 * x, -.10 * p["fore"] * smooth(x, 470, 540) * smooth(y, 760, 640) * smooth(y, 440, 480)

    def move(base, extra):
        def d(x, y):
            a, b = base(x, y)
            e, g = extra(x, y)
            return a + e, b + g
        return d

    def breathe(x, y):
        k = 1 - smooth(y, 470, 800)
        s = 1 - smooth(y, 420, 1330)                         # cả người nghiêng rất nhẹ ngược phía tay, chân đứng yên
        return .35 * p["breath"] * k - 3.2 * p["sway"] * s, -1.7 * p["breath"] * k

    k = lid(t, T)
    face = blink(L["head"], k) if k > .02 else L["head"]
    if face is not L["head"]:
        _BOX[id(face)] = box(L["head"])
    return [warp(L["back"], move(head, breathe)), warp(L["body"], move(body, breathe)), warp(L["tail"], move(tail, breathe)),
            warp(face, move(head, breathe)), warp(L["arm"], move(arm, breathe))]


@lru_cache(1)
def backdrop():
    """Phố chiều tối, đèn ấm, nhoè sâu: chỉ mảng màu mềm, không cạnh tranh với nhân vật."""
    r = np.random.default_rng(11)
    v = (YY / H)[..., None]
    sky = np.array([96, 62, 58], np.float32) * (1 - v) + np.array([120, 112, 158], np.float32) * v          # BGR: lam tím -> hồng tro
    im = sky.copy()
    y0 = int(H * .60)
    x = -60
    while x < W + 60:                                         # dãy nhà
        bw, top = int(r.integers(170, 300)), int(r.integers(int(H * .20), int(H * .38)))
        c = np.array([70, 52, 62], np.float32) * r.uniform(.85, 1.2)
        im[top:y0 + 60, max(x, 0):max(x + bw, 0)] = c
        for wy in range(top + 60, y0 - 60, 120):
            for wx in range(x + 34, x + bw - 50, 78):
                if r.random() < .55 and wx > 0:
                    im[wy:wy + 62, wx:min(wx + 40, W)] = np.array([84, 150, 225], np.float32) * r.uniform(.6, .95)
        x += bw + int(r.integers(0, 24))
    g = np.clip((YY - y0 - 40) / (H - y0), 0, 1)[..., None]
    im = np.where((YY > y0 + 40)[..., None], np.array([150, 128, 132], np.float32) * (1 - g) + np.array([176, 160, 158], np.float32) * g, im)
    im = cv2.GaussianBlur(im, (0, 0), 26)
    soft = cv2.GaussianBlur(im, (0, 0), 70)
    q = np.exp(-((YY - y0 - 40) / 110) ** 2)[..., None]
    im = im * (1 - q) + soft * q
    glow = np.zeros_like(im)
    for px, py, s in ((96, 470, 1.0), (985, 300, .8), (215, 760, .5), (905, 820, .5), (1010, 700, .35)):
        rad = 46 * s + 10
        disk = np.clip((rad - np.hypot(XX - px, YY - py)) / 16, 0, 1) * .62
        halo = np.exp(-((XX - px) ** 2 + (YY - py) ** 2) / (2 * (190 * s) ** 2))
        pool = np.exp(-((XX - px) / (230 * s)) ** 2 - ((YY - (y0 + 230 * s + 60)) / (60 * s)) ** 2)
        glow += (disk * .75 + halo * .55 + pool * .30)[..., None] * np.array([86, 160, 245], np.float32)
    im = 255 - (255 - im) * (1 - np.clip(glow / 255, 0, .86))
    return im.astype(np.float32)


@lru_cache(1)
def flakes():
    r = np.random.default_rng(5)
    n = 70
    return dict(x=r.uniform(0, W, n), y=r.uniform(0, H, n), s=r.uniform(2.2, 6.5, n), k=r.integers(1, 3, n), p=r.uniform(0, 6.28, n), a=r.uniform(.35, .85, n))


def snow(im, t, T, near):
    q = flakes()
    lay = np.zeros((H, W), np.float32)
    for x, y, s, k, p, a in zip(*(q[c] for c in "xyskpa")):
        if (s > 5) != near:
            continue
        yy = (y + k * H * t / T) % H
        xx = x + 22 * np.sin(2 * np.pi * t / T * k + p)
        cv2.circle(lay, (int(xx * 16), int(yy * 16)), int(s * 16), float(a), -1, cv2.LINE_AA, 4)
    lay = cv2.GaussianBlur(lay, (9, 9) if not near else (13, 13), 1.8 if not near else 3)[..., None]
    return im * (1 - lay) + np.array([250, 246, 244], np.float32) * lay


@lru_cache(1)
def tint():
    side = (1 - smooth(XX, 200, 860))[..., None]
    right = np.exp(-((XX - 960) / 210) ** 2 - ((YY - 640) / 330) ** 2)[..., None]
    base = np.array([.87, .85, .89]) * (1 - side) + np.array([.80, .92, 1.0]) * side
    low = 1 - .16 * smooth(YY, 900, 1900)[..., None]         # xa đèn thì trầm dần xuống chân
    return np.float32((base * (1 - .8 * right) + np.array([.80, .94, 1.04]) * .8 * right) * low)


def frame(t, T):
    im = snow(backdrop().copy(), t, T, False)
    ch = np.zeros((H, W, 4), np.float32)
    for (y0, y1, x0, x1), p in frame_layers(t, T):
        c = ch[y0:y1, x0:x1]
        c *= 1 - np.clip(p[..., 3:4], 0, 255) / 255
        c += p
    np.clip(ch, 0, 255, out=ch)
    A = ch[..., 3:4] / 255
    # ánh sáng cảnh: hơi trầm về chiều tối, ấm phía đèn bên trái, viền sáng mỏng theo mép
    c = ch[..., :3] * tint()
    m = A[..., 0]
    rim = np.clip(m - cv2.GaussianBlur(np.roll(m, 9, 1), (0, 0), 5), 0, 1)[..., None] * m[..., None] * .55
    c = c + (np.array([120, 190, 255], np.float32) * A - c) * rim * .6
    rr = np.clip(m - cv2.GaussianBlur(np.roll(m, -7, 1), (0, 0), 5), 0, 1)[..., None] * m[..., None] * smooth(XX, 640, 860)[..., None]
    c = c + (np.array([110, 180, 250], np.float32) * A - c) * rr * .34
    im = im * (1 - A) + c
    return np.uint8(np.clip(snow(im, t, T, True), 0, 255))


def _part(a):
    out, T, i0, i1 = a
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for i in range(i0, i1):
        ff.stdin.write(frame(i / FPS, T).tobytes())
    ff.stdin.close()
    if ff.wait():
        raise RuntimeError(out)
    return out


def film(out, T=4.0, jobs=4):
    from multiprocessing import Pool
    n = round(T * FPS)
    cut = np.linspace(0, n, jobs + 1).astype(int)
    parts = [(f"{out}.{j}.mp4", T, cut[j], cut[j + 1]) for j in range(jobs)]
    with Pool(jobs) as p:
        fs = p.map(_part, parts)
    lst = Path(out + ".txt")
    lst.write_text("".join(f"file '{Path(f).resolve()}'\n" for f in fs))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", out], check=True)
    for f in [*fs, lst]:
        Path(f).unlink()


def sheet():
    g = np.zeros((H, W, 3), np.float32) + np.array([200, 60, 200], np.float32)
    return np.hstack([cv2.resize(np.uint8(np.clip(p[..., :3] + g * (1 - p[..., 3:4] / 255), 0, 255)), (405, 720)) for p in layers().values()])


if __name__ == "__main__":
    cmd, out = sys.argv[1:3]
    if cmd == "layers":
        cv2.imwrite(out, sheet())
    elif cmd == "still":
        cv2.imwrite(out, frame(float(sys.argv[3]) if len(sys.argv) > 3 else 1.0, 4.0))
    else:
        film(out, float(sys.argv[3]) if len(sys.argv) > 3 else 4.0)
