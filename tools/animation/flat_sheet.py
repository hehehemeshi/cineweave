"""Bảng mẫu nhân vật phẳng để chọn: mỗi mẫu một hàng dáng (đứng, vẫy, nhảy, cười, ngạc nhiên) trên nền một màu.

    python tools/animation/flat_sheet.py   -> learn/studio/out/flat_candidates.jpg
"""
import json

from cineweave.animation import paths
from cineweave.animation.character import flat
from cineweave.animation.core import gpkit as gk

POSES = [("đứng", {}), ("vẫy", dict(arm_l=60, lean=-4, mouth="open")), ("nhảy", dict(bounce=1.0, arm_l=50, arm_r=130, mouth="open", eyes="happy")),
         ("cười", dict(eyes="happy", mouth="open", arm_l=-40, arm_r=-140, bounce=-0.6)), ("ồ!", dict(mouth="o", arm_l=20, arm_r=160, lean=3))]
BG = ["#bfe6f5", "#fde9a9", "#d7f0c2", "#fbd3dc"]


def main():
    from PIL import Image, ImageDraw, ImageFont
    import sys
    specs = [json.loads(p.read_text()) for p in sorted((paths.CAST / "flat").glob("*.json")) if not sys.argv[1:] or p.stem in sys.argv[1:]]
    W, H, FW = 2400, 660 * len(specs), 15.0
    gk.setup_scene(W, H, frames=(1, 1), frame_width=FW, bg="#ffffff", samples=8)
    d = gk.frame(gk.layer(gk.gp_object("flat"), "flat"), 1)
    hh = FW / 2 * H / W
    row = 2 * hh / len(specs)
    for i, s in enumerate(specs):
        y0 = hh - (i + 1) * row
        gk.stroke(d, gk.rect(-FW / 2, y0, FW / 2, y0 + row), radius=0.001, material=flat._mat(BG[i % 4]), cyclic=True, fill=True,
                  color=BG[i % 4], fill_color=BG[i % 4])
        gk.stroke(d, gk.rect(-FW / 2, y0, FW / 2, y0 + row * 0.24), radius=0.001, material=flat._mat("#9bd47a"), cyclic=True,
                  fill=True, color="#9bd47a", fill_color="#9bd47a")
        for j, (_, pose) in enumerate(POSES):
            flat.draw(d, s, pose, at=(-3.9 + j * 2.55, y0 + row * 0.19), scale=0.82)
    png = paths.out("flat_" + ("_".join(sys.argv[1:]) or "candidates") + ".png")
    gk.render_still(png)
    im = Image.open(png).convert("RGB")
    dr = ImageDraw.Draw(im)
    big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
    small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)
    for i, s in enumerate(specs):
        y = i * H / len(specs)
        dr.text((40, y + 30), f"{'ABCD'[i]}  {s['name']}", fill="#3a3340", font=big)
        dr.text((40, y + 100), f"{flat.shape_count(s)} hình · đầu {flat.head_share(s):.0%} chiều cao", fill="#5a5360", font=small)
    out = png.replace(".png", ".jpg")
    im.save(out, quality=92)
    return out


if __name__ == "__main__":
    print(main())
