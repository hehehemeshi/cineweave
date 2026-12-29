"""Đạo cụ nhỏ vẽ bằng mã, đặt lên phông như một hình cắt (art/comic/ch/<tên>.png, chỗ đặt ghi trong props.json).

    python tools/comic_props.py [tên ...] [--sheet file.png]

door_shut: cánh cửa gỗ đóng kín của ngôi nhà trên phông yard_night, ánh bếp hắt qua khe cửa (đầu cảnh s1-2: nửa đêm, cửa
còn đóng). Hình cắt phủ đúng ô cửa tối của tranh: mặt nạ lấy từ chính phông ban ngày (các điểm đen trong ô cửa), nên nét
mực của khung cửa và phiến đá ngưỡng cửa giữ nguyên.

bed_shade: bóng tối dưới gầm giường loang ra nền nhà phía trước cái giường của Ermyn (s1-2). Gầm giường trong hình cắt là
một dải tối mép thẳng; ở cận cảnh, dải ấy trông như một thanh đen cắt ngang khung hình. Đặt dải bóng này ngay dưới hình cắt
cái giường thì mép dưới của gầm giường tan dần vào nền nhà.

mist_1..3: ba làn hơi nước bốc lên từ miệng giếng (s2-1: rạng đông sương giá).

cup_shelf: kệ gỗ trên lò sưởi, chỗ cũ của Chén (s3-3).

notches_30, notches_29: cột vết khía trên cột cửa (ba mươi vết Gerwin khắc ở s1-1; bản 29 đã gọt đi một vết ở tầm tay cầm
dao của Gerwin đứng trước cột, PARED; props.json ghi thêm pared_v = chỗ của vết ấy trên phông, để cảnh đặt mũi dao vào).
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parents[1]
BG = HERE / "art" / "comic" / "bg"
OUT = HERE / "art" / "comic" / "ch"

INK = (12, 8, 8)                                                                         # BGR
WOOD = ((66, 46, 40), (56, 38, 33))                                                      # ván cửa dưới trăng: hai sắc
BAND = (78, 56, 48)                                                                      # thanh nẹp ngang
LIGHT = (96, 182, 255)                                                                   # khe sáng
HALO = (40, 118, 255)                                                                    # quầng quanh khe


def wobble(n, rng, amp, step=40):
    """Độ lệch mềm dọc một nét dài n điểm ảnh (nét vẽ tay không thẳng tuyệt đối)."""
    k = max(2, n // step + 2)
    return np.interp(np.arange(n), np.linspace(0, n - 1, k), rng.uniform(-amp, amp, k))


def door_shut(plate="yard", rect=(0.270, 0.585, 0.330, 0.725), seed=4):
    """rect = (u0, v0, u1, v1) bao quanh ô cửa trên phông (v theo chiều cao tranh gốc)."""
    meta = json.loads((BG / "plates.json").read_text())[plate]
    day = cv2.imread(str(BG / f"{plate}.jpg"))
    W = day.shape[1]
    top, H = meta["top"] * W, meta["base"] * W
    x0, x1 = int(rect[0] * W), int(rect[2] * W)
    y0, y1 = int(top + rect[1] * H), int(top + rect[3] * H)
    crop = day[y0:y1, x0:x1]
    dark = (crop.max(2) < 26).astype(np.uint8)
    dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((31, 31), np.uint8))           # bỏ nét mực (mảnh), giữ mảng tối của ô cửa
    n, lab, stats, _ = cv2.connectedComponentsWithStats(dark)
    hole = (lab == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)       # mảng đen lớn nhất = ô cửa
    hole = cv2.morphologyEx(hole, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    ys, xs = np.nonzero(hole)
    bx0, bx1, by0, by1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    hole = hole[by0:by1, bx0:bx1]
    h, w = hole.shape
    rng = np.random.default_rng(seed)

    # ván dọc: bốn tấm, mỗi tấm một sắc, vài vệt thớ gỗ
    im = np.zeros((h, w, 3), np.float32)
    seams = [round(w * t) for t in (0.0, 0.26, 0.50, 0.76, 1.0)]
    yy = np.arange(h)
    for i in range(4):
        a, b = seams[i], seams[i + 1]
        im[:, a:b] = WOOD[i % 2]
        for _ in range(3):                                                               # thớ gỗ: nét mảnh, ngắn
            gx = rng.integers(a + 8, b - 8)
            g0 = rng.integers(10, h - 90)
            g1 = g0 + rng.integers(40, 80)
            xs_ = (gx + wobble(g1 - g0, rng, 1.5, 20)).astype(int)
            for y, x in zip(range(g0, g1), xs_):
                im[y, x:x + 2] = im[y, x:x + 2] * 0.55
    ink = np.zeros((h, w), np.float32)
    for s in seams[1:-1]:                                                                # khe giữa các tấm ván
        xs_ = (s + wobble(h, rng, 1.6)).astype(int)
        for y, x in zip(yy, xs_):
            ink[y, max(x - 3, 0):x + 3] = 1
    for t in (0.20, 0.72):                                                               # hai thanh nẹp ngang
        c0, c1 = round(h * t), round(h * (t + 0.085))
        im[c0:c1] = BAND
        for c in (c0, c1):
            ys_ = (c + wobble(w, rng, 1.2, 30)).astype(int)
            for x, y in zip(range(w), ys_):
                ink[max(y - 3, 0):y + 3, x] = 1
        for s in seams[:-1]:                                                             # đầu đinh
            cv2.circle(ink, (s + (seams[1] - seams[0]) // 2, (c0 + c1) // 2), 4, 1, -1)
    ink = cv2.GaussianBlur(ink, (0, 0), 0.9)[..., None]
    im = im * (1 - ink) + np.array(INK, np.float32) * ink

    # khe sáng: dưới chân cửa, dọc mép phải (bên then cài), một đoạn giữa hai tấm ván
    chink = np.zeros((h, w), np.float32)
    foot = np.array([np.nonzero(hole[:, x])[0].max() if hole[:, x].any() else h - 1 for x in range(w)])
    for x in range(int(w * 0.06), int(w * 0.95)):
        t = (x - w * 0.06) / (w * 0.89)
        thick = 2 + 4 * max(np.sin(np.pi * min(max(t, 0.0), 1.0)), 0.0) ** 0.6
        chink[int(foot[x] - 3 - thick):foot[x] - 3, x] = 1
    edge = np.array([np.nonzero(hole[y])[0].max() if hole[y].any() else w - 1 for y in range(h)])
    for a, b in ((0.09, 0.17), (0.31, 0.68), (0.82, 0.93)):
        for y in range(int(h * a), int(h * b)):
            chink[y, edge[y] - 7:edge[y] - 3] = 1
    xs_ = (seams[2] + wobble(h, rng, 1.6)).astype(int)
    for y in range(int(h * 0.82), int(h * 0.95)):
        chink[y, xs_[y] - 1:xs_[y] + 2] = 0.85
    chink = cv2.GaussianBlur(chink, (0, 0), 0.8)
    halo = np.clip(cv2.GaussianBlur(chink, (0, 0), 9) * 2.2 + cv2.GaussianBlur(chink, (0, 0), 26) * 1.6, 0, 1)[..., None]
    im = im + np.array(HALO, np.float32) * halo * 0.55
    c = np.clip(chink * 1.25, 0, 1)[..., None]
    im = im * (1 - c) + np.array(LIGHT, np.float32) * c

    alpha = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 0.8)
    rgba = np.dstack([np.clip(im, 0, 255), alpha * 255]).astype(np.uint8)
    place = dict(plate=plate, u=round(float(x0 + bx0 + w / 2) / W, 5), v=round(float(y0 + by1 - top) / H, 5), h=round(h / W, 5))
    return rgba, place


GLOOM = (26, 20, 24)                                                                     # màu gầm giường (DARK của tools/comic_cutouts.py)


def bed_shade(bed="ermyn_bed_plead", drop=0.30, lap=0.02, side=0.04):
    """Dải bóng rộng bằng hình cắt cái giường (thêm mỗi bên một đoạn side cho bóng tan dần ở hai đầu giường), cao drop lần
    chiều cao hình cắt ấy: đặc ở mép trên (chồng lên đáy hình cắt một đoạn lap), tan dần xuống dưới."""
    src = cv2.imread(str(OUT / f"{bed}.png"), cv2.IMREAD_UNCHANGED)
    hb, wb = src.shape[:2]
    m = round(wb * side)
    foot = src[hb - 14:hb - 6, :, 3].astype(np.float32).mean(0) / 255                     # chỗ nào dưới đáy hình có giường
    foot = cv2.GaussianBlur(np.pad(foot, m)[None], (0, 0), m / 2.5)[0]
    h = round(hb * drop)
    t = np.clip((np.arange(h) - hb * lap) / (h - hb * lap), 0, 1)
    fall = (np.cos(np.pi * t) + 1) / 2                                                    # đặc -> tan, hai đầu đều êm
    alpha = fall[:, None] * foot[None]
    rgba = np.dstack([np.full((h, wb + 2 * m, 3), GLOOM, np.float32), alpha * 255]).astype(np.uint8)
    return rgba, dict(of=bed, h=drop, lap=lap)


MIST = (252, 246, 240)                                                                   # BGR: hơi nước trong ánh sáng sớm


def mist(seed=1, size=(360, 900)):
    """Một làn hơi nước mỏng bốc lên từ miệng giếng trong buổi sáng sương giá (s2-1): mấy dải trắng mềm uốn lượn, đậm ở gần
    gốc (đáy ảnh), loãng dần lên ngọn. Không có nét mực: đây là hơi nước, đặt lên phông như một lớp mờ (cwb.flat.Cutout,
    cho bay lên và tan dần bằng fade())."""
    w, h = size
    rng = np.random.default_rng(seed)
    t = 1 - np.arange(h, dtype=np.float32) / (h - 1)                                     # 0 ở gốc, 1 ở ngọn
    x = np.arange(w, dtype=np.float32)[None]
    a = np.zeros((h, w), np.float32)
    for _ in range(3):
        ph, amp, freq = rng.uniform(0, 6.28), rng.uniform(0.06, 0.13) * w, rng.uniform(0.7, 1.3)
        cx = w / 2 + amp * t ** 0.8 * np.sin(freq * t * 2 * np.pi + ph) + rng.uniform(-0.05, 0.05) * w * t
        wid = w * (0.07 + 0.15 * np.clip(np.sin(np.pi * np.clip(t * 1.1, 0, 1)), 0, 1) ** 0.8) * rng.uniform(0.7, 1.1)
        dens = np.clip(t / 0.10, 0, 1) * np.clip((1 - t) / 0.65, 0, 1) ** 1.4 * rng.uniform(0.5, 0.9)
        a += dens[:, None] * np.exp(-((x - cx[:, None]) / wid[:, None]) ** 2)
    a = np.clip(cv2.GaussianBlur(a, (0, 0), 11) * 0.50, 0, 0.55)
    rgba = np.dstack([np.full((h, w, 3), MIST, np.float32), a * 255]).astype(np.uint8)
    return rgba, dict(seed=seed)


NOTCH = dict(u=0.356, v=0.345, step=0.0125, wide=0.030)                                   # như các vạch của s1-1 (scenes/s1_1_comic.py)
CUT, LIP, FRESH = (30, 24, 26), (176, 186, 196), (150, 200, 236)                         # BGR: rãnh khía, mép sáng của rãnh, gỗ mới gọt


LAST = 10                                                                                # s3-3: vết cuối cùng còn lại, ngang mũi dao
PARED = 12                                                                               # vết bị gọt ở s2-1 (đếm từ trên xuống, từ 0)


def notches(pared=(), n=30, plate="door", seed=6):
    """Cột n vết khía Gerwin khắc trên cột cửa (s1-1), vẽ kiểu nét mực: mỗi vết một rãnh ngắn hơi lượn, mép dưới bắt sáng.
    Các vết có số thứ tự trong pared đã bị gọt đi (s2-1: mỗi sáng gọt một vết), chỗ ấy còn một mảng gỗ mới, sáng màu. Đặt
    lên phông cửa bằng một hình cắt: tâm ngang u, đáy ở v (ghi trong props.json)."""
    meta = json.loads((BG / "plates.json").read_text())[plate]
    W = cv2.imread(str(BG / f"{plate}.jpg")).shape[1]
    K = 2                                                                                # vẽ ở cỡ gấp đôi rồi thu lại cho mượt
    step, wide = NOTCH["step"] * meta["base"] * W * K, NOTCH["wide"] * W * K
    w, h = int(wide * 1.35), int(step * (n + 1))
    rng = np.random.default_rng(seed)
    bgr = np.zeros((h, w, 3), np.float32)
    a = np.zeros((h, w), np.float32)

    def stroke(pts, colour, thick):
        m = np.zeros((h, w), np.uint8)
        cv2.polylines(m, [np.array(pts, np.int32)], False, 255, thick, cv2.LINE_AA)
        m = m.astype(np.float32)[..., None] / 255
        bgr[:] = bgr * (1 - m) + np.array(colour, np.float32) * m
        a[:] = np.maximum(a, m[..., 0])

    for i in range(n):
        cy = step * (i + 0.75)
        half = wide / 2 * rng.uniform(0.80, 1.0)
        cx = w / 2 + rng.uniform(-0.04, 0.04) * wide
        tilt = rng.uniform(-0.035, 0.035)
        xs = np.linspace(cx - half, cx + half, 9)
        ys = cy + (xs - cx) * tilt + wobble(9, rng, step * 0.035, 3)
        if i in pared:                                                                   # vết đã gọt: mảng gỗ mới, viền mực, vài thớ gỗ
            L_, R_, top_, low_ = cx - half * 1.10, cx + half * 1.06, step * 0.40, step * 0.46
            t = np.linspace(0, 1, 25)
            jag = wobble(25, rng, step * 0.05, 4)
            edge = [(L_ + (R_ - L_) * q, cy - top_ * np.sin(np.pi * q) ** 0.45 + j) for q, j in zip(t, jag)]          # mép trên
            edge += [(L_ + (R_ - L_) * q, cy + low_ * np.sin(np.pi * q) ** 0.55 - j) for q, j in zip(t[::-1], jag)]    # mép dưới
            m = np.zeros((h, w), np.uint8)
            cv2.fillPoly(m, [np.array(edge, np.int32)], 255, cv2.LINE_AA)
            m = m.astype(np.float32)[..., None] / 255
            bgr[:] = bgr * (1 - m) + np.array(FRESH, np.float32) * m
            a[:] = np.maximum(a, m[..., 0])
            stroke(edge + edge[:1], CUT, max(3, int(step * 0.12)))
            for q0, q1, dy in ((0.20, 0.55, -0.10), (0.48, 0.82, 0.14)):                  # thớ gỗ trên mặt vừa gọt
                stroke([(L_ + (R_ - L_) * q0, cy + step * dy), (L_ + (R_ - L_) * q1, cy + step * (dy + 0.03))], CUT, max(2, int(step * 0.07)))
            continue
        stroke(list(zip(xs, ys + step * 0.21)), LIP, max(2, int(step * 0.15)))           # mép dưới của rãnh bắt sáng
        stroke(list(zip(xs, ys)), CUT, max(3, int(step * 0.27)))                         # rãnh khía, đậm ngang nét mực của phông
    rgba = np.dstack([bgr, a * 255]).astype(np.uint8)
    rgba = cv2.resize(rgba, (w // K, h // K), interpolation=cv2.INTER_AREA)
    place = dict(plate=plate, u=NOTCH["u"], v=round(NOTCH["v"] + NOTCH["step"] * (n - 0.5), 5), h=round(h / K / W, 5))
    if pared:                                                                            # chỗ của vết bị gọt (v trên phông)
        place["pared_v"] = round(place["v"] - NOTCH["step"] * (n + 1) + NOTCH["step"] * (min(pared) + 0.75), 5)
    return rgba, place


def cup_shelf(w=1150, h=300, seed=11):
    """Kệ gỗ trên lò sưởi, chỗ cũ của Chén (s3-3): tấm ván dày trên hai con sơn, nét mực và gỗ như xà nhà của phông room."""
    rng = np.random.default_rng(seed)
    im = np.zeros((h, w, 4), np.uint8)
    dark, mid, top = (44, 62, 108, 255), (62, 88, 146, 255), (92, 124, 186, 255)

    def poly(pts, colour):
        pts = [np.array(pts, np.int32)]
        cv2.fillPoly(im, pts, colour, cv2.LINE_AA)
        cv2.polylines(im, pts, True, (8, 6, 6, 255), 9, cv2.LINE_AA)

    for x in (0.20, 0.72):                                                               # con sơn: miếng gỗ vát dưới ván
        a = int(x * w)
        poly([(a, 100), (a + 90, 100), (a + 84, 190), (a + 52, 262), (a + 14, 284), (a + 4, 200)], dark)
    poly([(26, 14), (w - 34, 10), (w - 12, 44), (10, 48)], top)                          # mặt trên của ván
    poly([(10, 48), (w - 12, 44), (w - 16, 112), (14, 118)], mid)                        # cạnh trước
    for _ in range(9):                                                                   # thớ gỗ
        x0, y0 = int(rng.integers(40, w - 260)), int(rng.integers(62, 102))
        cv2.polylines(im, [np.array([(x0, y0), (x0 + 70, y0 + 3), (x0 + int(rng.integers(120, 220)), y0 - 1)], np.int32)], False, (24, 30, 50, 255), 4, cv2.LINE_AA)
    return im, dict(plate="room")


PROPS = {"cup_shelf": cup_shelf, "door_shut": door_shut, "bed_shade": bed_shade, "mist_1": lambda: mist(1), "mist_2": lambda: mist(2), "mist_3": lambda: mist(5),
         "notches_30": lambda: notches(), "notches_29": lambda: notches((PARED,)),
         "notches_1": lambda: notches([i for i in range(30) if i != LAST])}


def main():
    args = sys.argv[1:]
    sheet = args[args.index("--sheet") + 1] if "--sheet" in args else None
    meta = json.loads((OUT / "props.json").read_text()) if (OUT / "props.json").exists() else {}
    only = [a for a in args if a in PROPS]
    for name, make in PROPS.items():
        if only and name not in only:
            continue
        rgba, meta[name] = make()
        print(name, rgba.shape[1], rgba.shape[0], meta[name])
        if sheet:
            cv2.imwrite(sheet, rgba)
        else:
            cv2.imwrite(str(OUT / f"{name}.png"), rgba)
    if not sheet:
        (OUT / "props.json").write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
