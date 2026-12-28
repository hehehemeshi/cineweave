"""Bảng soát nhân vật kiểu kid: bốn dáng (đứng, vẫy, giơ hai tay, chống hông) và bóng đen của chúng.

    python tools/animation/kid_sheet.py [sao_kid] [tệp_ra.jpg]
"""
import json
import sys

import numpy as np
from PIL import Image

from cineweave.animation import paths
from cineweave.animation.character import kid
from cineweave.animation.core import gpkit as gk

POSES = [{}, dict(arm_r=(36.0, 42.0, "open")), dict(arm_l=(35.0, 40.0, "open"), arm_r=(37.0, 43.0, "open")),
         dict(arm_l=(-49.5, -131.0, "fist", (1.15, 1.2), (-0.03, 0.135)), arm_r=(-49.5, -131.0, "fist", (1.15, 1.2), (-0.03, 0.135)))]
BG = "#f4ecd9"


def main(cid="sao_kid", out=None):
    spec = json.loads((paths.CAST / "kid" / f"{cid}.json").read_text())
    W, H, FW = 2400, 1000, 14.4
    gk.setup_scene(W, H, frames=(1, 1), frame_width=FW, bg=BG, samples=8)
    d = gk.frame(gk.layer(gk.gp_object("kid"), "kid"), 1)
    for i, pose in enumerate(POSES):
        kid.draw(d, spec, pose, at=((-5.55, -2.35, 1.75, 5.5)[i], -2.72), scale=1.2)
    png = paths.out(f"kid_{cid}.png")
    gk.render_still(png)
    im = Image.open(png).convert("RGB")
    a = np.asarray(im).astype(int)
    from scipy import ndimage
    ink = np.abs(a - a[5, 5]).sum(axis=2) > 24
    solid = ndimage.binary_fill_holes(ink)
    lab, n = ndimage.label(solid & ~ink)                                     # lỗ màu nền bên trong hình
    big = [k + 1 for k, area in enumerate(ndimage.sum(solid & ~ink, lab, range(1, n + 1))) if area >= 60]
    solid &= ~np.isin(lab, big)                                              # lỗ lớn là khoảng hở thật (tam giác giữa tay chống hông và thân); lỗ vụn thì lấp
    sil = np.where(solid[..., None], 30, 245).astype(np.uint8).repeat(3, axis=2)
    sheet = Image.new("RGB", (W, 2 * H))
    sheet.paste(im, (0, 0))
    sheet.paste(Image.fromarray(sil), (0, H))
    out = out or paths.out(f"kid_{cid}.jpg")
    sheet.save(out, quality=92)
    return out


if __name__ == "__main__":
    print(main(*sys.argv[1:]))
