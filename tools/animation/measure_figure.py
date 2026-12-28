"""Đo cấu trúc một hình nhân vật trên nền một màu: bề rộng theo từng hàng, quy về chiều cao toàn thân.
Dùng để so hình mình vẽ với ảnh mẫu bằng số, không bằng cảm giác.

    python tools/animation/measure_figure.py ảnh x0 y0 x1 y1 [tên]
"""
import sys

import numpy as np
from PIL import Image


def measure(path, box, tol=40):
    a = np.asarray(Image.open(path).convert("RGB").crop(box)).astype(int)
    bg = np.median(np.vstack([a[0], a[-1], a[:, 0], a[:, -1]]), axis=0)
    m = np.abs(a - bg).sum(axis=2) > tol
    ys = np.where(m.any(axis=1))[0]
    y0, y1 = ys[0], ys[-1]
    H = y1 - y0 + 1
    rows = []
    for f in np.linspace(0.02, 0.98, 49):
        r = m[int(y0 + f * H)]
        xs = np.where(r)[0]
        # các đoạn liền nhau trên hàng (đầu, tay, thân, chân tách nhau thì thành nhiều đoạn)
        seg = np.split(xs, np.where(np.diff(xs) > 2)[0] + 1) if len(xs) else []
        rows.append((round(float(f), 2), [(round((s[0] - (xs[0] + xs[-1]) / 2) / H, 3), round(len(s) / H, 3)) for s in seg if len(s) > 2]))
    return H, rows


if __name__ == "__main__":
    p, box = sys.argv[1], tuple(int(v) for v in sys.argv[2:6])
    H, rows = measure(p, box)
    print(sys.argv[6] if len(sys.argv) > 6 else p, "cao", H, "px")
    for f, seg in rows:
        print(f"  {f:4.2f}  rộng {sum(w for _, w in seg):.3f}  " + "  ".join(f"[{c:+.2f} {w:.3f}]" for c, w in seg))
