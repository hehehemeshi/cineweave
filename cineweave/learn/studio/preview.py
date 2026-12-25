"""preview: xem nhanh một Art bằng PIL (không cần Blender), để soát hình khi đang dựng. Bản phim vẫn render bằng
Grease Pencil trong turn.py; ở đây chỉ là ảnh soát, nét đều."""
import numpy as np
from PIL import Image, ImageDraw


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def colour(pal, key, tone=0):
    v = pal.get(key, "#ff00ff")
    if isinstance(v, str):
        return _hex(v)
    return _hex(v[min(tone, len(v) - 1)])


EXTRA = {"glint": "#ffffff", "brow": "#5a3426"}


def render(art, pal, cam, size=(900, 1600), ss=2, bg="#e9eef5", mode="colour", lw_px=2.4):
    """cam = (cx, cy, width): tâm và bề ngang khung theo đơn vị nhân vật."""
    pal = dict(EXTRA, **pal)
    W, Hh = size[0] * ss, size[1] * ss
    sc = W / cam[2]
    im = Image.new("RGB", (W, Hh), _hex(bg))
    d = ImageDraw.Draw(im)

    def T(p):
        p = np.asarray(p, float)
        return [((x - cam[0]) * sc + W / 2, Hh / 2 - (y - cam[1]) * sc) for x, y in p]

    for it in art.items:
        if it["k"] == "fill":
            d.polygon(T(it["pts"]), fill=colour(pal, it["col"], 0))
            if it["line"]:
                pts = T(it["pts"])
                d.line(pts + pts[:1], fill=colour(pal, it["lcol"]), width=max(1, int(lw_px * it["lw"] * ss)), joint="curve")
        elif it["k"] == "shade":
            d.polygon(T(it["pts"]), fill=colour(pal, it["col"], 1 if it["tone"] == "sh" else 2))
        elif it["k"] == "line":
            pts = T(it["pts"])
            if it.get("closed"):
                pts = pts + pts[:1]
            d.line(pts, fill=colour(pal, it["col"]), width=max(1, int(lw_px * it["lw"] * ss)), joint="curve")
        elif it["k"] == "guide" and mode == "sketch":
            pts = T(it["pts"])
            d.line(pts + (pts[:1] if it["closed"] else []), fill=(120, 160, 230), width=ss)
    return im.resize(size, Image.LANCZOS)
