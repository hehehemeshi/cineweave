"""Bảng so sánh hai bản của một nhân vật: cùng dáng, cùng trang phục, cùng ánh sáng, bản cũ bên trái.

    python sao_compare.py [cũ=sao] [mới=sao3]   -> out/compare_<cũ>_<mới>.jpg

Dùng trước khi cho phim dùng hồ sơ nhân vật mới: người dùng duyệt bảng này (playbook chibi-look-upgrade-pass).
"""
import sys

import numpy as np

import cast
import char
import gpkit as gk
from dance_idea import FRONT

BG = "#27306a"
POSES = [
    ("đứng", "elf", dict(FRONT, arm_f=(-60, -75), arm_n=(-120, -105))),
    ("nhún nhẹ", "elf", dict(FRONT, crouch=0.22, arm_f=(-22, 60), arm_n=(-158, 120))),
    ("nhún sâu", "party", dict(FRONT, crouch=0.42, arm_f=(-30, 40), arm_n=(-150, 140))),
    ("ngồi xổm", "winter_noscarf", dict(FRONT, crouch=0.60, spread=0.08, arm_f=(-70, -30), arm_n=(-110, -150))),
    ("dang chân", "daily", dict(FRONT, crouch=0.12, spread=0.22, arm_f=(30, 55), arm_n=(150, 125))),
]


def main(old="sao", new="sao3"):
    from PIL import Image, ImageDraw, ImageFont
    W, H, FW = 2700, 2000, 18.0
    gk.setup_scene(W, H, frames=(1, 1), frame_width=FW, bg=BG, samples=8)
    d = gk.frame(gk.layer(gk.gp_object("cast"), "cast"), 1)
    light = char.Light(1.0)
    xs = np.linspace(-7.0, 7.0, len(POSES))
    rows = {old: 1.2, new: -5.6}
    for cid, y in rows.items():
        for (name, outfit, kw), x in zip(POSES, xs):
            ch = cast.load(cid, outfit)
            ch.draw(ch.pen(d, light, lambda q, x=x, y=y: np.asarray(q, float) + np.array([x, y]), boil_amp=0.0),
                    ch.pose(emotion="happy", **kw))
    path = f"out/compare_{old}_{new}.png"
    gk.render_still(path)
    im = Image.open(path).convert("RGB")
    dr = ImageDraw.Draw(im)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 34)
    for cid, y in rows.items():
        v = cast.read("characters", cid)["version"]
        px, py = cast._to_px((-8.6, y + 4.6), im.size, FW)
        dr.text((px, py), f"Bản {v} ({cid})", fill="#fff4d6", font=font, anchor="la")
        for (name, outfit, kw), x in zip(POSES, xs):
            ch = cast.load(cid, outfit)
            bad = cast.leg_issues(ch, ch.pose(**kw))
            px, py = cast._to_px((x, y - 0.35), im.size, FW)
            dr.text((px, py), name + ("  ✗ gối bè" if bad else ""), fill="#ffb0a0" if bad else "#cfd6ff", font=small, anchor="ma")
    out = path.replace(".png", ".jpg")
    im.save(out, quality=92)
    return out


if __name__ == "__main__":
    print(main(*sys.argv[1:3]))
