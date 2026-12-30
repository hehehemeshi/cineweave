"""Ba bàn tay của người lớn, vẽ bằng bút theo đúng ba bàn tay trên tờ mẫu mà người dùng đã duyệt: xoè, buông, chống hông.

    at = hand("up", q)         các trường khoảng cách của một bàn tay, q điểm lưới cho mỗi đơn vị
    skin, shade, line = at(x, y)

Bản trước ghép bàn tay từ khối và ngón rồi xoay cổ tay ở từng khung; ngón nào cũng đủ mà nhìn vào vẫn "dị tật": cổ tay thắt lại, ngón song song
như răng lược. Ở đây mỗi bàn tay là một viền da vẽ sẵn, chỉ dời và xoay theo cổ tay; mỗi động tác dùng một bàn tay suốt vòng lặp nên không có khung nào đổi hình.

Hệ toạ độ: gốc ở giữa cổ tay, y đi về phía ngón, x về một bên (tay xoè và tay chống hông: phía ngón cái hoặc ngón trỏ; tay buông: phía mu bàn tay). 28 đơn vị =
từ cổ tay tới đầu ngón giữa lúc xoè. Điểm có số thứ ba là góc nhọn. Viền da kéo lấn vào trong tay áo cho kín cổ tay. Nét viền không nằm trong
hình: upper.py tô mực rộng một nét ra ngoài viền da, nên kẽ ngón hẹp tự đầy mực và nét dày như nhau ở mọi cỡ tay.
more: các mảng da rời nằm trong kẽ, như ngón cong thấy một phần.
"""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from cineweave.animation.character import ink

HANDS = {
    "up": dict(                                                             # xoè: lòng bàn tay tròn, bốn ngón cùng hướng theo cẳng tay, ngón cái mở
        skin=[(7.2, -0.1), (9.7, 2.5), (13.0, 6.3), (16.3, 9.0), (17.3, 10.6), (17.1, 11.7), (16.0, 12.1), (13.8, 11.9), (11.1, 11.1), (8.2, 9.9, 1), (8.5, 12.9),
              (9.4, 16.8), (10.3, 21.0), (11.1, 24.4), (10.9, 26.2), (9.5, 26.7), (7.7, 25.0), (6.3, 22.3), (5.6, 19.7), (5.0, 17.8), (3.7, 17.1), (2.5, 17.6),
              (2.5, 19.5), (3.1, 23.5), (3.3, 27.9), (2.8, 30.1), (1.3, 30.6), (0.1, 28.9), (-0.8, 25.7), (-1.1, 21.9), (-1.0, 19.1), (-1.7, 17.7), (-3.1, 17.4),
              (-4.0, 18.4), (-4.2, 21.5), (-4.4, 25.5), (-5.1, 27.7), (-6.4, 28.5), (-7.6, 27.0), (-7.6, 24.0), (-7.2, 20.2), (-7.0, 17.6), (-7.6, 16.3),
              (-8.8, 16.1), (-9.7, 17.1), (-10.7, 19.7), (-11.9, 22.0), (-13.2, 23.1), (-14.3, 22.4), (-14.3, 20.2), (-13.3, 17.3), (-12.1, 14.3), (-12.0, 10.9),
              (-11.6, 5.7), (-10.0, 2.3), (-7.5, -0.0), (-7.5, -7.9, 1), (7.5, -7.8, 1)],
        shade=[(1.8, -0.9), (-4.8, 1.0), (-8.1, 4.0), (-9.7, 7.9), (-10.5, 12.3), (-11.9, 16.4), (-14.3, 18.7), (-17.5, 6.9), (-6.7, -5.4)],
        lines=[([(6.9, 9.8), (3.9, 9.2), (1.1, 8.0), (-0.1, 6.4), (-0.9, 5.0)], (1.0, 1.3, 1.3, 1.1, 0.8))]),
    "down": dict(                                                           # buông thả lỏng, đồ theo tay buông đã duyệt của ba bé: ngón cái ngắn, ngón trỏ cong lấp trong kẽ (more), ngón giữa dài nhất, hai ngón ngoài gợi bằng một nét
        skin=[(-5.3, -9.2, 1), (-8.4, -2.8), (-8.9, 2.1), (-9.7, 6.4), (-10.2, 10.4), (-10.2, 13.5), (-9.1, 15.2), (-7.7, 14.7), (-6.3, 12.0),
              (-4.7, 9.2), (-2.9, 7.3), (-1.7, 8.3), (-0.6, 10.6), (-0.3, 14.1), (-0.8, 17.9), (-1.9, 21.4), (-3.1, 24.5), (-3.0, 26.2),
              (-2.1, 26.9), (-0.2, 26.7), (2.3, 25.5), (4.6, 23.2), (6.4, 20.3), (7.8, 17.4), (8.8, 13.7), (9.3, 9.9), (9.1, 5.3),
              (8.0, 0.7), (6.0, -8.8, 1)],
        more=[[(-2.7, 11.1), (-4.4, 13.5), (-5.4, 16.3), (-5.6, 19.4), (-5.5, 22.4), (-4.4, 20.9), (-3.3, 18.1), (-2.5, 15.0), (-2.4, 12.3)]],
        shade=[(-12.1, -9.8), (-7.8, -0.9), (-8.4, 5.6), (-9.0, 10.6), (-9.2, 13.3), (-10.5, 18.5), (-15.5, 14.6), (-14.2, -2.0)],
        lines=[([(1.6, 25.5), (3.2, 21.7), (4.3, 18.2), (4.8, 14.6)], (1.5, 1.4, 1.25, 0.8))]),
    "hip": dict(                                                            # nắm hờ đặt trên hông, thò ra khỏi cổ tay áo
        skin=[(-8.2, 5.1), (-6.5, 2.6), (-4.3, 1.1), (-0.2, 0.2), (4.4, -0.1), (8.5, 0.3), (11.2, 2.1), (12.9, 4.5), (13.1, 7.5), (12.3, 9.9), (10.8, 12.1),
              (10.6, 13.6), (10.3, 15.2), (9.5, 16.0), (8.2, 15.5), (7.6, 14.0), (7.6, 11.8), (7.6, 9.9), (7.2, 9.1), (6.4, 9.6), (6.1, 11.0), (5.8, 13.1),
              (5.5, 15.1), (4.4, 16.3), (3.1, 16.3), (2.2, 15.1), (2.0, 13.2), (2.3, 10.8), (2.4, 8.9), (1.9, 8.0), (1.1, 8.2), (0.8, 9.7), (0.6, 11.7), (0.6, 14.0),
              (0.2, 15.4), (-1.1, 15.6), (-2.4, 14.5), (-3.3, 12.3), (-3.4, 9.6), (-3.0, 7.3), (-3.1, 6.1), (-3.9, 5.8), (-4.5, 6.9), (-5.3, 9.5), (-6.3, 11.8),
              (-7.2, 12.7), (-8.2, 11.9), (-8.9, 9.8), (-8.9, 7.3)],
        shade=[(6.5, 0.1), (9.6, 3.2), (10.8, 6.3), (10.1, 9.6), (10.3, 13.8), (13.5, 10.9), (15.1, 4.1), (9.9, -0.9)],
        lines=[]),
}
# xương của ba bàn tay trên, để vẽ những khung đang đổi từ hình này sang hình kia. palm: tâm, nửa ngang, nửa cao của lòng bàn tay, mép trên của cổ tay;
# fingers: năm ngón xếp theo vị trí TRÊN HÌNH, mỗi ngón ba khớp và bề dày ở gốc, ở đầu ngón. Không đi theo tên ngón: tay buông nhìn từ phía mu, tay xoè nhìn từ phía
# lòng, nối đúng tên thì năm ngón phải bắt chéo nhau giữa chừng, nhìn như móng vuốt; seams: nửa bề dày nét giữa ngón thứ i và ngón kế nó
BONES = {
    "up": dict(palm=(-0.6, 8.6, 10.8, 9.2, -8.0), fingers=[([(-9.2, 12.0), (-11.1, 17.2), (-13.0, 21.4)], (2.6, 1.7)), ([(-4.4, 14.0), (-5.7, 21.0), (-6.2, 26.6)], (2.6, 1.8)),
               ([(0.6, 14.0), (0.9, 21.0), (1.5, 28.3)], (2.6, 2.1)), ([(6.0, 13.0), (7.5, 19.0), (9.5, 24.6)], (2.9, 2.0)), ([(4.5, 4.5), (11.0, 7.6), (15.2, 10.3)], (3.4, 1.8))],
               seams=(0.7, 0.7, 0.7, 0.0)),
    "down": dict(palm=(0.1, 5.5, 8.9, 10.5, -9.0), fingers=[([(-5.0, 2.0), (-8.0, 8.4), (-8.7, 13.2)], (2.8, 1.8)), ([(-1.8, 9.5), (-3.7, 15.0), (-4.8, 20.4)], (1.9, 1.1)),
                 ([(0.6, 12.0), (0.9, 19.0), (-1.2, 24.4)], (3.6, 2.5)), ([(5.6, 12.0), (6.2, 17.6), (4.4, 22.4)], (2.4, 1.8)), ([(6.0, 9.0), (6.8, 14.0), (5.8, 18.6)], (2.8, 1.9))],
                 seams=(0.8, 0.8, 0.8, 0.0)),
    "hip": dict(palm=(2.0, 5.2, 10.8, 5.3, -1.0), fingers=[([(-5.8, 5.0), (-6.7, 8.2), (-7.2, 10.8)], (2.2, 1.7)), ([(-0.4, 7.0), (-0.9, 10.4), (-1.1, 13.6)], (2.2, 2.0)),
                ([(4.4, 7.0), (4.2, 11.0), (3.9, 14.2)], (2.2, 2.0)), ([(8.4, 7.0), (8.9, 11.0), (9.0, 13.9)], (2.2, 1.9)), ([(8.6, 3.4), (10.8, 5.6), (11.0, 8.6)], (2.4, 1.8))],
                seams=(0.7, 0.7, 0.7, 0.0)),
}
# hai bàn tay cắt của ba bé (cùng một dáng, lật ngang so với người lớn), đơn vị là điểm ảnh của tờ mẫu
KID_BONES = {
    "up": dict(palm=(0.2, 8.6, 9.6, 9.6, -7.0), fingers=[([(7.0, 12.0), (8.9, 18.5), (10.3, 23.9)], (2.6, 1.6)), ([(3.0, 15.0), (3.2, 23.0), (4.1, 29.8)], (2.4, 1.7)),
               ([(-2.2, 15.0), (-2.5, 24.0), (-2.4, 31.6)], (2.4, 1.6)), ([(-6.6, 14.0), (-7.9, 21.5), (-9.7, 28.0)], (2.6, 1.7)), ([(-3.5, 4.5), (-10.5, 8.6), (-15.2, 11.9)], (3.6, 1.8))],
               seams=(0.7, 0.7, 0.7, 0.0)),
    "down": dict(palm=(0.2, 4.8, 9.4, 8.2, -7.0), fingers=[([(6.4, 3.0), (7.6, 7.6), (7.9, 11.6)], (2.8, 1.7)), ([(1.6, 9.0), (2.9, 13.4), (4.1, 17.4)], (1.8, 0.9)),
                 ([(-2.0, 9.0), (-1.8, 16.0), (1.0, 22.4)], (3.6, 2.4)), ([(-6.2, 9.0), (-5.6, 14.0), (-3.9, 19.0)], (2.0, 1.5)), ([(-6.8, 6.0), (-6.8, 10.5), (-5.6, 15.0)], (2.2, 1.4))],
                 seams=(0.8, 0.8, 0.8, 0.0)),
}
LAYERS = (1, 4, 3, 0, 2)                                                    # ngón vẽ từ sau ra trước
EASE = 0.3                                                                  # phần đầu và phần cuối của lúc đổi: viền chuyển từ hình vẽ sẵn sang bàn tay có xương
LONG = {n: max(p[1] for p in a["skin"]) for n, a in HANDS.items()}             # cổ tay tới đầu ngón dài nhất
BOX = (-22.0, -18.0, 26.0, 36.0)                                            # khung chứa mọi bàn tay kể cả nét viền


def _signed(paths, q):
    """Khoảng cách có dấu tới viền (âm = bên trong) trên lưới q điểm mỗi đơn vị; vẽ to gấp ba rồi lấy trung bình cho trơn."""
    n, (x0, y0, x1, y1) = 3, BOX
    w, h = round((x1 - x0) * q), round((y1 - y0) * q)
    im = Image.new("1", (w * n, h * n))
    for p in paths:
        ImageDraw.Draw(im).polygon([((x - x0) * q * n, (y - y0) * q * n) for x, y in p], fill=1)
    M = np.asarray(im)
    d = np.where(M, 0.5 - ndimage.distance_transform_edt(M), ndimage.distance_transform_edt(~M) - 0.5) / (q * n)
    return d.reshape(h, n, w, n).mean((1, 3)).astype(np.float32)


def _stroke(path, widths, q):
    """Khoảng cách tới một nét bút thuôn: âm = trong nét."""
    x0, y0, x1, y1 = BOX
    w, h = round((x1 - x0) * q), round((y1 - y0) * q)
    X, Y = np.meshgrid((np.arange(w) + 0.5) / q + x0, (np.arange(h) + 0.5) / q + y0)
    c = ink.curve(path, closed=False, step=0.3)
    r = np.interp(np.linspace(0, 1, len(c)), np.linspace(0, 1, len(widths)), widths) / 2
    d = np.full(X.shape, 99.0)
    for (cx, cy), e in zip(c, r):
        np.minimum(d, np.hypot(X - cx, Y - cy) - e, out=d)
    return d.astype(np.float32)


@lru_cache(maxsize=None)
def _fields(name, q):
    """Ba trường khoảng cách của một bàn tay trên lưới BOX: viền da, mép mảng bóng, nét trong tay."""
    art = HANDS[name]
    skin = _signed([ink.curve(p, step=0.3) for p in [art["skin"]] + art.get("more", [])], q)
    shade = _signed([ink.curve(art["shade"], step=0.3)], q)
    line = np.min([_stroke(p, w, q) for p, w in art["lines"]] or [np.full(skin.shape, 99.0, np.float32)], axis=0)
    return skin, shade, line


def _capsule(X, Y, path, radii):
    """Khoảng cách tới một ngón: đường gấp khúc có bề dày thuôn dần. Trả về (khoảng cách, đang ở đâu dọc ngón 0..1)."""
    d, at = np.full(X.shape, 99.0), np.zeros(X.shape)
    n = len(path) - 1
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(path, path[1:])):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy), 0.0, 1.0)
        u = (i + t) / n
        e = np.hypot(X - x0 - t * dx, Y - y0 - t * dy) - (radii[0] + (radii[1] - radii[0]) * u)
        near = e < d
        d, at = np.where(near, e, d), np.where(near, u, at)
    return d, at


def turned(A, B, w, X, Y):
    """Bàn tay đang đổi từ bộ xương A sang bộ xương B, tính trên lưới X, Y: các khớp đi thẳng từ chỗ của hình này sang chỗ của hình kia nên khung nào cũng đếm được
    ngón. Trộn thẳng hai viền thì các ngón chảy thành một cục rồi mọc lại. Trả về (viền da, nét giữa hai ngón nằm sát nhau)."""
    go = lambda p, r: np.asarray(p, float) * (1.0 - w) + np.asarray(r, float) * w
    cx, cy, hw, hh, top = go(A["palm"], B["palm"])
    r = 0.8 * min(hw, hh)
    ex, ey = np.abs(X - cx) - hw + r, np.abs(Y - cy) - hh + r
    palm = np.hypot(np.maximum(ex, 0.0), np.maximum(ey, 0.0)) + np.minimum(np.maximum(ex, ey), 0.0) - r
    wrist = np.maximum(np.abs(X - 0.3 * cx) - min(7.4, hw), np.abs(Y - (top + cy) / 2.0) - (cy - top) / 2.0)            # cổ tay chui vào trong tay áo
    skin, line = _smin(palm, wrist, 2.0), np.full(X.shape, 99.0)
    F = [(go(pa, pb), go(ra, rb)) for (pa, ra), (pb, rb) in zip(A["fingers"], B["fingers"])]
    for i in LAYERS:
        skin = _smin(skin, _capsule(X, Y, *F[i])[0], 1.4)                   # kẽ ngón tròn
    for (p, a), (o, b), wide in zip(F, F[1:], go(A["seams"], B["seams"])):  # hai ngón xoè ra thì nét này nằm lẫn trong kẽ, hai ngón khép lại thì nó giữ cho vẫn đếm được
        if wide > 0.05:
            t = np.linspace(0.0, 1.0, len(p))[:, None]
            at = p + (o - p) * (a[0] + (a[1] - a[0]) * t) / (a[0] + b[0] + (a[1] + b[1] - a[0] - b[0]) * t)
            d, u = _capsule(X, Y, at, (0.0, 0.0))
            line = np.minimum(line, d - wide * np.clip((u - 0.2) / 0.3, 0.0, 1.0) + 9.0 * (u < 0.2))
    return skin, line


def between(A, B, a, b, w, X, Y):
    """Viền da và nét của bàn tay giữa hai hình vẽ. A, B: (viền, nét) của hai hình vẽ; a, b: hai bộ xương. Hai đầu dính vào hình vẽ sẵn, ở giữa là bàn tay có xương."""
    skin, line = turned(a, b, w, X, Y)
    for (s, l), e in ((A, 1.0 - w / EASE), (B, 1.0 - (1.0 - w) / EASE)):
        if e > 0.0:
            e = e * e * (3.0 - 2.0 * e)
            skin = skin + (s - skin) * e
            line = np.minimum(line + 1.4 * e, l + 1.4 * (1.0 - e))          # nét cũ mảnh dần, nét mới đậm dần
    return skin.astype(np.float32), line.astype(np.float32)


def _smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (a - b) / k, 0.0, 1.0)
    return a + (b - a) * h - k * h * (1.0 - h)


@lru_cache(maxsize=96)
def _between(a, b, w, q):
    """Ba trường của bàn tay đang hoá từ hình vẽ a sang hình vẽ b."""
    A, B = _fields(a, q), _fields(b, q)
    x0, y0, x1, y1 = BOX
    X, Y = np.meshgrid((np.arange(round((x1 - x0) * q)) + 0.5) / q + x0, (np.arange(round((y1 - y0) * q)) + 0.5) / q + y0)
    skin, line = between(A[::2], B[::2], BONES[a], BONES[b], w, X, Y)
    return skin, A[1] * (1.0 - w) + B[1] * w, line


def hand(name, q, to=None, w=0.0):
    """Hàm (x, y) -> khoảng cách tới viền da, tới mép mảng bóng, tới nét trong lòng bàn tay (đơn vị của bàn tay). to, w: đang hoá sang hình khác, w từ 0 tới 1."""
    w = round(w * 48) / 48.0
    skin, shade, line = _fields(name, q) if to is None or w <= 0.0 else _fields(to, q) if w >= 1.0 else _between(name, to, w, q)

    def at(x, y):
        x, y = np.broadcast_arrays(x, y)
        c = [(y - BOX[1]) * q - 0.5, (x - BOX[0]) * q - 0.5]
        return [ndimage.map_coordinates(f, c, order=1, mode="nearest") for f in (skin, shade, line)]
    return at
