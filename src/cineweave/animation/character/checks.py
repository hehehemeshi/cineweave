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


def _lin(rgb):
    c = np.asarray(rgb, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lum(hexcol):
    """Độ chói tương đối (tuyến tính, 0..1) của một màu "#rrggbb"."""
    h = hexcol.lstrip("#")
    r, g, b = _lin([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return float(0.2126 * r + 0.7152 * g + 0.0722 * b)


def lstar(y):
    return 116 * y ** (1 / 3) - 16 if y > 0.008856 else 903.3 * y


def ratio(a, b):
    """Tỉ lệ tương phản độ chói giữa hai màu: (sáng + 0,05) / (tối + 0,05)."""
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# Các cặp màu nằm sát nhau trong hình: (tên, màu 1, màu 2, có nét viền đậm ngăn giữa hay không).
# Màu nền: hai màu trời đo trên khung đã render (sau đầu nhân vật, sát đỉnh đồi); đồi và thông là màu tô trong xmas.py.
# Các hằng này và màu cây ở palette() chép tay từ xmas.py: đổi màu ở đó thì phải đổi ở đây.
SKY_HEAD, SKY_HORIZON, FAR_HILL, NEAR_HILL, FAR_PINE = "#263773", "#2b3d7b", "#7a91cf", "#a3b5e6", "#4c61a4"


def palette(min_inked=1.25, min_bare=1.12):
    """Đo tách sáng tối của các cặp màu kề nhau, dưới cả hai kiểu ánh sáng. Cặp có nét viền đậm ngăn giữa cần tỉ
    lệ >= min_inked; cặp nền không viền (lớp xa chồng lên nhau) chỉ cần >= min_bare và đúng thứ tự xa thì nhạt.
    Hai ngưỡng là số tự đặt cho đoạn phim này, không lấy từ một nguồn."""
    from cineweave.animation.core import char
    char.LOCAL.update(pine="#1e6f56", orn1="#f4665c", orn2="#f7cf5c", orn3="#6fbaf0")
    bad = 0
    for state in ("moon", "warm"):
        L = char.Light.state(state)
        pairs = [
            ("mũ / trời sau đầu", L.lit("hat"), SKY_HEAD, True),
            ("mặt / trời sau đầu", L.lit("skin"), SKY_HEAD, True),
            ("áo / đồi gần", L.lit("coat"), NEAR_HILL, True),
            ("áo / đồi xa", L.lit("coat"), FAR_HILL, True),
            ("khăn / áo", L.lit("scarf"), L.lit("coat"), True),
            ("găng / áo", L.lit("mitt"), L.lit("coat"), True),
            ("quả châu đỏ / lá thông", L.lit("orn1"), L.lit("pine"), True),
            ("quả châu vàng / lá thông", L.lit("orn2"), L.lit("pine"), True),
            ("quả châu xanh / lá thông", L.lit("orn3"), L.lit("pine"), True),
            ("da sáng / da bóng", L.lit("skin"), L.shade("skin"), False),
            ("áo sáng / áo bóng", L.lit("coat"), L.shade("coat"), False),
            ("thông xa / trời chân trời", FAR_PINE, SKY_HORIZON, False),
            ("thông xa / đồi xa", FAR_PINE, FAR_HILL, False),
            ("đồi xa / đồi gần", FAR_HILL, NEAR_HILL, False),
        ]
        print(f"[{state}]")
        for name, a, b, inked in pairs:
            r = ratio(a, b)
            ok = r >= (min_inked if inked else min_bare)
            bad += not ok
            print(f"  {'ok ' if ok else 'YẾU'} {name:28s} L* {lstar(lum(a)):5.1f} / {lstar(lum(b)):5.1f}   tỉ lệ {r:4.2f}")
    print("số cặp yếu:", bad)
    return bad


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "palette":
        sys.exit(1 if palette() else 0)
    elif len(sys.argv) >= 3 and sys.argv[1] == "safebox":
        safebox(sys.argv[2])
    elif len(sys.argv) >= 3 and sys.argv[1] == "values":
        values(sys.argv[2])
    else:
        print(__doc__)
