"""Phép soát bố cục đo trên khung đã render (không cần Blender).

    python checks.py safebox out/xmas_frames          # nhân vật có nằm trong vùng an toàn của khung dọc không
    python checks.py values out/xmas_frames/f0001.png # dải sáng tối theo ba băng ngang của một khung

Vùng an toàn cho video dọc 1080x1920 (theo ghi chú doc-camera-staging-composition): chừa 288 px trên, 672 px
dưới, 120 px trái, 300 px phải cho giao diện của các nền tảng; tức u trong 0,111..0,722 và v trong 0,15..0,65.
Các con số đó lấy từ hai trang bên thứ ba, không phải từ tài liệu gốc của nền tảng: coi là mốc tham khảo.
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

SAFE = dict(u0=0.111, u1=0.722, v0=0.15, v1=0.65)


def _mask_red(rgb):
    """Điểm ảnh màu đỏ của mũ và áo: dấu nhận ra nhân vật trên nền xanh tím."""
    r, g, b = (rgb[..., i].astype(np.int16) for i in range(3))
    return (r > 150) & (r - g > 70) & (r - b > 60)


def _head_box(rgb):
    """Hộp bao của đầu và mũ: lấy cụm đỏ phía trên (mũ) rồi nới xuống một chiều cao mũ cho khuôn mặt."""
    m = _mask_red(rgb)
    rows = np.where(m.sum(axis=1) > 3)[0]
    if len(rows) == 0:
        return None
    top = rows[0]
    gap = np.where(np.diff(rows) > 4)[0]                   # khoảng hở giữa mũ và áo là khuôn mặt
    hat_bottom = rows[gap[0]] if len(gap) else rows[min(len(rows) - 1, 40)]
    cols = np.where(m[top:hat_bottom + 1].sum(axis=0) > 0)[0]
    h = hat_bottom - top
    return cols[0], top, cols[-1], hat_bottom + int(1.5 * h)


def safebox(frames_dir):
    files = sorted(glob.glob(os.path.join(frames_dir, "f*.png")))
    bad, worst = [], dict(u0=1.0, u1=0.0, v0=1.0, v1=0.0)
    for path in files:
        rgb = np.asarray(Image.open(path).convert("RGB"))
        box = _head_box(rgb)
        if box is None:
            continue
        hgt, wid = rgb.shape[:2]
        u0, v0, u1, v1 = box[0] / wid, box[1] / hgt, box[2] / wid, box[3] / hgt
        worst = dict(u0=min(worst["u0"], u0), u1=max(worst["u1"], u1), v0=min(worst["v0"], v0), v1=max(worst["v1"], v1))
        if u0 < SAFE["u0"] or u1 > SAFE["u1"] or v0 < SAFE["v0"] or v1 > SAFE["v1"]:
            bad.append((os.path.basename(path), round(u0, 3), round(v0, 3), round(u1, 3), round(v1, 3)))
    print(f"{len(files)} khung; đầu nhân vật chiếm u {worst['u0']:.3f}..{worst['u1']:.3f}, v {worst['v0']:.3f}..{worst['v1']:.3f}")
    print(f"vùng an toàn: u {SAFE['u0']}..{SAFE['u1']}, v {SAFE['v0']}..{SAFE['v1']}")
    print(f"{len(bad)} khung có đầu ra ngoài vùng an toàn")
    for row in bad[:12]:
        print("  ", row)
    return bad


def values(path):
    """Độ sáng trung bình và độ tương phản (p95 - p5) của ba băng: trời, vùng nhân vật, tuyết tiền cảnh."""
    g = np.asarray(Image.open(path).convert("L")).astype(float) / 255.0
    h = g.shape[0]
    for name, a, b in (("trời", 0.0, 0.30), ("nhân vật và cây", 0.30, 0.75), ("tuyết tiền cảnh", 0.75, 1.0)):
        band = g[int(a * h):int(b * h)]
        print(f"{name:16s} sáng trung bình {band.mean():.2f}, tương phản {np.percentile(band, 95) - np.percentile(band, 5):.2f}")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "safebox":
        safebox(sys.argv[2])
    elif len(sys.argv) >= 3 and sys.argv[1] == "values":
        values(sys.argv[2])
    else:
        print(__doc__)
