"""preview: xem nhanh một Art bằng PIL (không cần Blender), để soát hình khi đang dựng. Bản phim vẫn render bằng
Grease Pencil trong turn.py; ở đây chỉ là ảnh soát, nét đều."""
import numpy as np
from PIL import Image, ImageDraw

import anime as an


def _even(p, step, closed=False):
    p = np.asarray(p, float)
    if closed:
        p = np.vstack([p, p[:1]])
    dist = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    if dist[-1] < 1e-6:
        return p[:1]
    m = max(3, int(round(dist[-1] / step)) + 1)
    s = np.linspace(0, dist[-1], m)
    out = np.stack([np.interp(s, dist, p[:, 0]), np.interp(s, dist, p[:, 1])], axis=1)
    return out[:-1] if closed else out


def _hex(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def colour(pal, key, tone=0):
    v = pal.get(key, "#ff00ff")
    if isinstance(v, str):
        return _hex(v)
    return _hex(v[min(tone, len(v) - 1)])


EXTRA = {"glint": "#ffffff", "brow": "#5a3426", "iris_glow": "#ffc27a", "iris_ray": "#7a3d20", "lash_end": "#8a4634",
         "teeth": "#fffaf4", "hair_glow": "#93614a", "scarf_rib": "#2c8a7a", "mitt_rib": "#2c8a7a", "coat_stitch": "#a8283a",
         "trim_line": "#b9a6a4", "coat_trace": "#7a1c2c", "scarf_trace": "#1f6a60", "button": ["#5a2a2c", "#3a1a20", "#8a4a48", "#2a1218"]}


def render(art, pal, cam, size=(900, 1600), ss=2, bg="#e9eef5", mode="colour", lw_px=2.0):
    """cam = (cx, cy, width): tâm và bề ngang khung theo đơn vị nhân vật."""
    pal = dict(EXTRA, **pal)
    W, Hh = size[0] * ss, size[1] * ss
    sc = W / cam[2]
    im = Image.new("RGB", (W, Hh), _hex(bg))
    d = ImageDraw.Draw(im)

    def T(p):
        p = np.asarray(p, float)
        return [((x - cam[0]) * sc + W / 2, Hh / 2 - (y - cam[1]) * sc) for x, y in p]

    def stroke(p, w, col, closed):
        """Nét có bề dày đổi theo điểm: chấm tròn dày đặc dọc nét (đủ cho ảnh soát)."""
        p = np.asarray(T(p), float)
        if closed:
            p, w = np.vstack([p, p[:1]]), np.append(w, w[0])
        seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
        dist = np.concatenate([[0], np.cumsum(seg)])
        if dist[-1] < 1e-6:
            return
        m = int(dist[-1] / 1.0) + 2
        s = np.linspace(0, dist[-1], m)
        x, y, r = np.interp(s, dist, p[:, 0]), np.interp(s, dist, p[:, 1]), np.interp(s, dist, w) * lw_px * ss / 2
        for xi, yi, ri in zip(x, y, r):
            d.ellipse([xi - ri, yi - ri, xi + ri, yi + ri], fill=col)

    for it in art.items:
        if it["k"] == "fill":
            d.polygon(T(it["pts"]), fill=colour(pal, it["col"], 0))
            if it["line"]:
                q = _even(it["pts"], 0.012, True)
                stroke(q, it["lw"] * an.outline_weight(q, art.light2, it.get("wt", 1.0)), colour(pal, it["lcol"]), True)
        elif it["k"] == "shade":
            d.polygon(T(it["pts"]), fill=colour(pal, it["col"], an.TONE[it["tone"]]))
        elif it["k"] == "line":
            closed = it.get("closed", False)
            q = _even(it["pts"], 0.012, closed)
            if len(q) < 2:
                continue
            span = len(q) * 0.012 / (lw_px / 2 * cam[2] / size[0] * it["lw"])
            w = np.ones(len(q)) if closed else an.stroke_weight(len(q), it["taper"], it.get("zone", (0.1, 0.2)), span)
            stroke(q, it["lw"] * w, colour(pal, it["col"]), closed)
        elif it["k"] == "guide" and mode == "sketch":
            pts = T(it["pts"])
            d.line(pts + (pts[:1] if it["closed"] else []), fill=(120, 160, 230), width=ss)
    return im.resize(size, Image.LANCZOS)
