"""Set cut-out people into a painted place, so that the painting model only has to paint once and people stand where we put them."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def cut(sheet):
    """A character sheet on plain paper -> the figure alone, with a clear background."""
    im = sheet.convert("RGB"); w, h = im.size; m = im.copy(); key = (255, 0, 255)
    for p in [(x, y) for x in range(2, w, 40) for y in (2, h - 3)] + [(x, y) for y in range(2, h, 40) for x in (2, w - 3)]:
        if m.getpixel(p) != key: ImageDraw.floodfill(m, p, key, thresh=46)
    a = Image.fromarray(((np.asarray(m) != key).any(2) * 255).astype("uint8")).filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1))
    im.putalpha(a); box = a.point(lambda v: 255 * (v > 128)).getbbox()
    return im.crop(box)


def grade(im, like, amount=1.0):
    """Give a picture the light and colour balance of another one."""
    a, b = (np.asarray(x.convert("RGB").convert("LAB").resize(im.size)).astype(float) for x in (im, like))
    a, b = ((np.dstack([x[..., 0], (x[..., 1] + 128) % 256, (x[..., 2] + 128) % 256])) for x in (a, b))
    k = np.minimum(b.std((0, 1)) / (a.std((0, 1)) + 1e-6), [1.15, 1.0, 1.0])
    c = np.clip(a + amount * ((a - a.mean((0, 1))) * k + b.mean((0, 1)) - a), 0, 255)
    c = np.dstack([c[..., 0], (c[..., 1] - 128) % 256, (c[..., 2] - 128) % 256])
    return Image.fromarray(c.astype("uint8"), "LAB").convert("RGB")


def compose(place, people, cuts, tint=.82, front=None):
    """people: [name, middle x, foot y, height, turned round?], drawn in this order. front: the outline of a thing the first person stands behind."""
    im = place.convert("RGB").copy(); sh = Image.new("L", im.size); d = ImageDraw.Draw(sh)
    for n, x, y, h, _ in people:
        w = cuts[n].width * h / cuts[n].height; d.ellipse((x - w * .55, y - h * .035, x + w * .55, y + h * .03), fill=110)
    im.paste((40, 54, 88), (0, 0), sh.filter(ImageFilter.GaussianBlur(7)))
    for i, (n, x, y, h, turn) in enumerate(people):
        c = cuts[n].resize((int(cuts[n].width * h / cuts[n].height), int(h)), 3)
        if turn: c = c.transpose(Image.FLIP_LEFT_RIGHT)
        a = c.getchannel("A"); r = np.asarray(c.convert("RGB")).astype(float) * np.array([tint * .95, tint * .98, tint * 1.08])
        im.paste(Image.fromarray(np.clip(r, 0, 255).astype("uint8")), (int(x - c.width / 2), int(y - h)), a)
        if front and not i:
            m = Image.new("L", im.size); ImageDraw.Draw(m).polygon([tuple(p) for p in front], fill=255); im.paste(place.convert("RGB"), (0, 0), m.filter(ImageFilter.GaussianBlur(1)))
    return im
