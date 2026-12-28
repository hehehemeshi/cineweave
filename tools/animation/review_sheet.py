"""Bảng soát cho người chấm độc lập: bốn dáng của một hồ sơ nhân vật, và ngay bên dưới là bóng đen của đúng các dáng đó
(phép thử đọc dáng). Người chấm chỉ nhận ảnh này, ảnh mẫu và bảng tiêu chí; không nhận mã vẽ hay lời giải thích.

    python tools/animation/review_sheet.py sao7 [tên_tệp_ra]
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

from cineweave.animation import paths

HERE = os.path.dirname(os.path.abspath(__file__))


def main(cid, out=None):
    out = out or paths.out(f"review_{cid}.jpg")
    png = paths.out(f"review_{cid}.png")
    subprocess.run([sys.executable, os.path.join(HERE, "sao_closeup.py"), cid, png], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    im = Image.open(png).convert("RGB").crop((0, 180, 2400, 1180))
    a = np.asarray(im).astype(int)
    bg = a[5, 5]
    sil = np.where((np.abs(a - bg).sum(axis=2) > 24)[..., None], 30, 245).astype(np.uint8).repeat(3, axis=2)
    sheet = Image.new("RGB", (2400, 2000))
    sheet.paste(im, (0, 0))
    sheet.paste(Image.fromarray(sil), (0, 1000))
    sheet.save(out, quality=90)
    return out


if __name__ == "__main__":
    print(main(*sys.argv[1:]))
