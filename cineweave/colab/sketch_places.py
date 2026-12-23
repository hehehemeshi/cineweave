"""Rough colour sketches of the places at the Wall, so that the painting model gets the layout from us and not from another page.

  python colab/sketch_places.py <folder>      (needs Pillow and numpy; not used by the pipeline itself)
"""
import math, random, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 1280, 704


def noise(seed, cell, w=W, h=H):
    r = np.random.default_rng(seed).random((h // cell + 2, w // cell + 2)) * 255
    return np.asarray(Image.fromarray(r.astype("uint8")).resize((w, h), 3)).astype(float) / 255 - .5


def ramp(top, bottom, y0=0, y1=H):
    t = np.clip((np.arange(H) - y0) / (y1 - y0), 0, 1)[:, None, None]
    return np.broadcast_to(np.array(top) * (1 - t) + np.array(bottom) * t, (H, W, 3)).copy()


def paint(a, seed, amount=16):
    return a + (noise(seed, 90) * amount * 1.6 + noise(seed + 1, 24) * amount * .8 + noise(seed + 2, 3) * amount * .5)[..., None]


def img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def mask(points, blur=1.2):
    m = Image.new("L", (W, H)); ImageDraw.Draw(m).polygon(points, fill=255)
    return m.filter(ImageFilter.GaussianBlur(blur))


def sky(seed=5):
    im = img(paint(ramp((30, 44, 82), (74, 94, 134), 0, 330), seed, 12)); d = ImageDraw.Draw(im); r = random.Random(seed)
    for _ in range(60):
        x, y = r.randrange(W), r.randrange(260); d.ellipse((x, y, x + 2, y + 2), fill=(190, 204, 226))
    return im


def line(y, bumps, seed):
    r = random.Random(seed); p = [(r.uniform(.002, .012), r.uniform(0, 6)) for _ in range(4)]
    return [(x, y + sum(bumps * math.sin(x * f + q) for f, q in p) / 2) for x in range(-10, W + 11, 10)]


def outline(im, pts, width=3, color=(34, 42, 62)):
    ImageDraw.Draw(im).line(pts, fill=color, width=width, joint="curve")


def ground(im, y, seed):
    pts = line(y, 7, seed)
    im.paste(img(paint(ramp((150, 170, 200), (206, 218, 234), y, H), seed, 20)), (0, 0), mask(pts + [(W + 10, H), (-10, H)]))
    outline(im, pts, 2, (70, 86, 116))


def wall(open_):
    im = sky(); top = line(150, 22, 8)
    face = paint(ramp((186, 200, 222), (118, 140, 176), 140, 540), 11, 34)
    im.paste(img(face), (0, 0), mask(top + [(W + 10, 560), (-10, 560)]))
    im.paste((222, 232, 243), (0, 0), mask(top + [(x, y + 26 + 9 * math.sin(x * .021)) for x, y in reversed(top)]))
    outline(im, top)
    if open_:
        r = random.Random(3)
        L = [(612 - 6 * math.sin(y * .03) + r.uniform(-3, 3), y) for y in range(164, 566, 14)]
        R = [(700 + 7 * math.sin(y * .025 + 1) + r.uniform(-3, 3), y) for y in range(164, 566, 14)]
        gap = mask(L + R[::-1])
        im.paste(img(paint(ramp((52, 66, 100), (158, 168, 184), 150, 540), 21, 14)), (0, 0), gap)
        edge = mask([(x - 26, y) for x, y in L] + L[::-1]); im.paste((98, 118, 156), (0, 0), edge)
        outline(im, L); outline(im, R)
    ground(im, 548, 13)
    return im


def hand(size):
    """An open right hand, palm to the snow, fingers up."""
    s = size / 100; m = Image.new("L", (int(130 * s), int(150 * s))); d = ImageDraw.Draw(m)
    def f(x0, y0, x1, y1, w):
        d.line((x0 * s, y0 * s, x1 * s, y1 * s), fill=255, width=int(w * s))
        for x, y in ((x0, y0), (x1, y1)):
            d.ellipse(((x - w / 2) * s, (y - w / 2) * s, (x + w / 2) * s, (y + w / 2) * s), fill=255)
    d.rounded_rectangle((36 * s, 66 * s, 94 * s, 132 * s), 22 * s, fill=255)
    f(45, 80, 36, 28, 14); f(59, 76, 56, 16, 15); f(74, 76, 77, 20, 15); f(87, 82, 97, 38, 13); f(44, 112, 14, 78, 16)
    return m.filter(ImageFilter.GaussianBlur(1.6 * s))


def press(im, m, x, y, depth):
    big = Image.new("L", (W, H)); big.paste(m, (x, y))
    shade = ImageChops.subtract(big, ImageChops.offset(big, depth, depth)).filter(ImageFilter.GaussianBlur(depth / 3))
    light = ImageChops.subtract(big, ImageChops.offset(big, -depth, -depth)).filter(ImageFilter.GaussianBlur(depth / 3))
    im.paste((112, 134, 172), (0, 0), big); im.paste((58, 76, 116), (0, 0), shade); im.paste((176, 194, 220), (0, 0), light)


def prints():
    im = img(paint(ramp((194, 207, 227), (150, 170, 202)), 31, 34))
    press(im, hand(250), 330, 70, 14); press(im, hand(96), 640, 470, 7)
    r = random.Random(9); L = [(1020 + 16 * math.sin(y * .013) + r.uniform(-4, 4), y) for y in range(-10, H + 20, 18)]
    im.paste((104, 124, 162), (0, 0), mask([(x - 34, y) for x, y in L] + L[::-1]))
    im.paste(img(paint(ramp((46, 60, 94), (130, 142, 164)), 41, 14)), (0, 0), mask(L + [(W + 10, H + 20), (W + 10, -10)]))
    outline(im, L, 4)
    return im


def hedge():
    im = sky(6); far = line(232, 6, 15)
    im.paste(img(paint(ramp((178, 194, 218), (130, 150, 184), 220, 312), 16, 18)), (0, 0), mask(far + [(W + 10, 320), (-10, 320)]))
    outline(im, far, 2); d = ImageDraw.Draw(im); d.line((760, 226, 763, 312), fill=(52, 66, 100), width=5)
    ground(im, 306, 17)
    near = [(-10, 480), (300, 500), (640, 560), (900, 640), (1040, H + 10), (-10, H + 10)]
    im.paste(img(paint(ramp((168, 186, 214), (214, 224, 238), 480, H), 18, 18)), (0, 0), mask(near, 3))
    r = random.Random(4)
    def twig(x, y, a, n, w):
        x1, y1 = x + n * math.cos(a), y - n * math.sin(a); d.line((x, y, x1, y1), fill=(38, 34, 40), width=max(1, int(w)))
        if n > 12:
            for _ in range(2): twig(x1, y1, a + r.uniform(-.8, .8), n * r.uniform(.6, .82), w * .7)
        else: d.line((x1 - 3, y1, x1 + 4, y1), fill=(220, 230, 242), width=3)
    for x in range(0, 640, 22): twig(x, 540 + x * .1, math.pi / 2 + r.uniform(-.5, .5), r.uniform(44, 60) * (1 - x / 1600), 7)
    top = [(x, 556 + x * .1 + 6 * math.sin(x * .05)) for x in range(-10, 660, 12)]
    im.paste((206, 218, 234), (0, 0), mask(top + [(660, 660), (-10, 610)]))
    return im


def even():
    """Just inside the gap: the Evenland before sunrise."""
    im = img(paint(ramp((92, 104, 134), (176, 180, 190), 0, 300), 51, 12)); d = ImageDraw.Draw(im)
    hill = line(272, 26, 52)
    im.paste(img(paint(ramp((128, 138, 156), (150, 158, 172), 250, 360), 53, 14)), (0, 0), mask(hill + [(W + 10, 380), (-10, 380)]))
    im.paste((186, 192, 202), (0, 0), mask([(-10, 344), (W + 10, 338), (W + 10, 372), (-10, 376)]))
    pts = line(372, 8, 54); im.paste(img(paint(ramp((132, 140, 146), (168, 174, 180), 360, H), 55, 22)), (0, 0), mask(pts + [(W + 10, H), (-10, H)]))
    d.polygon([(214, 300), (214, 392), (356, 392), (356, 300)], fill=(108, 112, 122)); d.polygon([(196, 304), (285, 236), (374, 304)], fill=(84, 90, 104)); d.rectangle((268, 330, 302, 392), fill=(66, 58, 56))
    r = random.Random(12)
    def twig(x, y, a, n, w):
        x1, y1 = x + n * math.cos(a), y - n * math.sin(a); d.line((x, y, x1, y1), fill=(48, 48, 56), width=max(1, int(w)))
        if n > 9:
            for _ in range(3): twig(x1, y1, a + r.uniform(-.9, .9), n * r.uniform(.55, .8), w * .66)
    twig(436, 396, math.pi / 2 + .15, 40, 9)
    for side in (0, 1):
        e = [(W - 118 + 14 * math.sin(y * .015) + r.uniform(-4, 4), y) for y in range(-10, H + 20, 18)]
        if side: e = [(W - x, y) for x, y in e]
        o = [(-10, H + 20), (-10, -10)] if side else [(W + 10, H + 20), (W + 10, -10)]
        im.paste(img(paint(ramp((150, 168, 198), (196, 208, 226)), 56 + side, 24)), (0, 0), mask(e + o)); outline(im, e, 4)
    return im


if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for n, im in {"K_wall": wall(True), "K_shut": wall(False), "K_prints": prints(), "K_hedge": hedge(), "K_even": even()}.items():
        im.save(out / f"{n}.jpg", quality=88)
